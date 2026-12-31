"""ART PROVIDER DISPATCH: the request that would hand drawing jobs to a provider, and the refusal of everything else.

NOTHING HERE CALLS A PROVIDER. This module reads records, judges them and returns data. It opens no network connection, starts no
process, reads no credential and writes no file. The only adapters are `dry_run` (a deterministic plan of what would be sent, and
nothing else) and `not_enrolled` (a slot that refuses). The adapter interface has one method, `plan`. There is no `send`.

WHERE A REAL CALL WOULD LATER GO, AND WHAT IT NEEDS FIRST
  A real provider is a new class beside DryRun, with a new method (say `launch`) that this file does not have, entered in ADAPTERS
  under its own name. Before that is written or merged, all of these must exist, and none of them is a thing a tool may grant itself:
    1. the owner's signed art authorisation naming that adapter, provider, model and version (authorization_evidence below);
    2. a provider that studio/provider_guard.py accepts with the PINNED trust registry (status ELIGIBLE_TO_RESERVE, never the fixture
       status), which also means the owner enrolled a key and the lead turned code-only mode off;
    3. a durable manager that reserves the attempt atomically in the provider ledger before the launch, and keeps the dispatch ledger
       returned here under its own lock (this module only returns the next ledger; it cannot stop two processes that both ignore it);
    4. a guarded launch boundary of the adapter's own (isolated environment, no key in the environment, the exact pinned executable);
    5. review of that adapter by the lead and by Dot. A human artist or a local model is the same: provider_guard knows neither today,
       so both are refused until its provider table is extended by its owner.

WHAT MUST HOLD, ALL OF IT, NOW (missing or stale is BLOCKED with every reason listed; there is no degraded mode)
  ARD-01  the job set and everything it was made from are the registered bytes, and the jobs are exactly what finish/cel_on_record.py
          derives again from the current exposure sheet, layer plan, movement, camera and packs
  ARD-02  the owner's design approval: every pack passes assets/pack_gate.py PAC-01 and PAC-02 in this process (signed sheet and catalog)
  ARD-03  the owner's art authorisation for this scope: a verdict on the job set, gate `art-dispatch`, signed with the owner's key,
          for this version and fingerprint, naming these jobs, this provider, model, version and adapter, a cost ceiling and attempts
  ARD-04  source permission: the owner's signed release permission on the manifest's source record
  ARD-05  the provider passes studio/provider_guard.py (signed budget, preflight and readiness; no overage; spend cap), for the exact
          registered inputs, and a budget entry exists
  ARD-06  one dispatch per piece of work: the same inputs give the same idempotency key, a repeat is answered DUPLICATE and changes
          nothing, a further attempt is allowed only after a recorded retryable failure, after the backoff, inside the attempt limit
  ARD-07  the adapter is one of ADAPTERS and is enrolled; this build has only the dry run

REQUEST  art-dispatch-request-1
  {format, version, project, job_set:{id,kind,version,fp,sha256}, inputs:[the same five fields for every direct input],
   closure_sha256 (every ancestor's id, version, fingerprint and bytes),
   jobs:[{id, actor, side, part, layer, pose:{drawing, drawn_i}, camera_sha256, clock:{hz, shot, i, uses:[{rate, frame, i, shot}]},
          canvas:[w,h], state, guide_sha256, design:{pack pin}, job_sha256}],
   provider:{id, model, version, adapter, auth_channel, scope_sha256},
   cost:{currency:"USD", ceiling_micro:int}, attempt:int, max_attempts:int, idempotency_key,
   approvals:{design:[{pack, rule, units}], art:{by, key_id, event, time}, source:{by, key_id, event},
              guard:{status, budget_id, budget_version, budget_sha256, preflight_sha256, readiness_sha256, signed_events, trust_sha256}},
   retry:{max_attempts, base_ms, cap_ms, seed}, fixture:bool, may_dispatch:false, provider_invoked:false, authority}
Its sha256 over canonical JSON is the request id. Nothing in it depends on the time of day, so the same inputs give the same request.

LEDGER  art-dispatch-ledger-1: {format, project, rows:[{seq, prev, kind:"dispatched|failed|received", key, attempt, request_sha256,
  receipt_sha256, outcome, adapter, time_ns, who, run_id, hash}], head}. Each row carries the hash of the one before. The caller keeps
  the head somewhere else and hands both in; a ledger that does not match its head is refused.
AUDIT   art-audit-1: {format, action, who, run_id, time_utc, time_ns, before:{ledger_head, rows}, after:{ledger_head, rows}, subject}.
  One per change of the ledger, returned to the caller. This module writes nothing: the runner stores ledger and audit entries."""
import copy, datetime, hashlib, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
for _d in (ROOT, ROOT / 'studio', ROOT / 'finish', ROOT / 'gates'):
    if str(_d) not in sys.path: sys.path.insert(0, str(_d))
from manifest import Manifest
from studio import provider_guard as GUARD

VERSION = RULES = 'art-dispatch-1'
REQUEST = 'art-dispatch-request-1'; LEDGER = 'art-dispatch-ledger-1'; AUDIT = 'art-audit-1'; PLAN = 'art-dispatch-plan-1'
AUTH_GATE = 'art-dispatch'; AUTH_RULES = 'owner-art-dispatch-1'; AUTH_RULE = 'ARD-AUTH'
JOB_KIND = 'cel-job-set'; OPERATION = 'generate-image'; STAGE = 'art-dispatch'; ROLE = 'painter'
HARD_MAX_ATTEMPTS = 5
RETRYABLE = ('delivery-rejected', 'transient-error')                      # a further attempt may follow, after the backoff
HANDOFF = ('cap', 'timeout', 'refused', 'cost-over-ceiling', 'stale-approval', 'replay')      # a person decides; never retried by a tool
ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:@-]{0,127}\Z'); HEX = re.compile(r'[0-9a-f]{64}\Z')
AUTH_SCOPE = ('jobs', 'provider', 'model', 'provider_version', 'adapter', 'scope_sha256', 'currency', 'max_ceiling_micro', 'max_attempts')
EARLY = ('UNREGISTERED', 'MISSING FILE', 'CHANGED', 'RECORD CHANGED')     # manifest.own stops at these, before it judges a signature


class Refused(ValueError):
    def __init__(self, code, detail): self.code = code; super().__init__(detail)


def need(ok, code, detail):
    if not ok: raise Refused(code, detail)
def canon(o): return json.dumps(o, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode()
def digest(o): return hashlib.sha256(canon(o)).hexdigest()
def whole(v, lo=0): return type(v) is int and v >= lo
def ident(v): return isinstance(v, str) and bool(ID.fullmatch(v))
def pin(a): return {k: a[k] for k in ('id', 'kind', 'version', 'fp', 'sha256')}
def ref(a): return dict(id=a['id'], version=a['version'], fingerprint=a['fp'], sha256=a['sha256'], kind=a['kind'], draft=bool(a.get('draft')))
def utc(ns): return datetime.datetime.fromtimestamp(ns // 10**9, datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S') + f'.{ns % 10**9:09d}Z'


# ---------------------------------------------------------------- adapters: one interface, and no way to make a call
class Adapter:
    """what a provider adapter is here: a name, whether it is enrolled, and a plan. There is deliberately no method that sends."""
    name = ''; enrolled = False
    def plan(self, request, request_sha256): raise Refused('NOT_ENROLLED', 'this adapter cannot plan')


class DryRun(Adapter):
    """the deterministic plan of what would be handed over and what is expected back. It touches nothing."""
    name = 'dry_run'; enrolled = True
    def plan(self, request, request_sha256):
        steps = [dict(n=n, job=j['id'], send=dict(guide_sha256=j['guide_sha256'], design=j['design'], camera_sha256=j['camera_sha256'], clock=j['clock'], pose=j['pose']),
                      expect=dict(path=f"cels/{j['id']}.png", canvas=j['canvas'], channels=4, alpha=True)) for n, j in enumerate(request['jobs'], 1)]
        body = dict(format=PLAN, adapter=self.name, request_sha256=request_sha256, steps=steps, provider_invoked=False, says='a plan only: nothing was sent, drawn, charged or reserved')
        return dict(body, plan_sha256=digest(body))


class NotEnrolled(Adapter):
    """the place a real provider would take. It refuses, whatever it is asked."""
    name = 'not_enrolled'; enrolled = False
    def plan(self, request, request_sha256): raise Refused('NOT_ENROLLED', 'no provider is enrolled in this slot: nothing is planned and nothing is sent')


ADAPTERS = {a.name: a for a in (DryRun(), NotEnrolled())}


# ---------------------------------------------------------------- retry: bounded, exponential, jitter from a seed
def retry_policy(max_attempts=3, base_ms=1000, cap_ms=60000, seed=0):
    need(whole(max_attempts, 1) and max_attempts <= HARD_MAX_ATTEMPTS, 'BAD_RETRY', f'attempts are 1 to {HARD_MAX_ATTEMPTS}')
    need(whole(base_ms, 1) and whole(cap_ms, 1) and base_ms <= cap_ms <= 3_600_000 and whole(seed), 'BAD_RETRY', 'the backoff needs whole milliseconds, base no more than the cap, the cap no more than an hour, and a whole seed')
    return dict(max_attempts=max_attempts, base_ms=base_ms, cap_ms=cap_ms, seed=seed)


def backoff_ms(failed_attempt, key, policy):
    """the wait after attempt n failed: half of min(cap, base * 2^(n-1)) plus a share of the other half taken from the seed, the key and n.
    Always inside [d/2, d], never above the cap, and the same for the same seed."""
    policy = retry_policy(**policy); need(whole(failed_attempt, 1) and failed_attempt <= HARD_MAX_ATTEMPTS, 'BAD_RETRY', 'the attempt number is out of range')
    d = min(policy['cap_ms'], policy['base_ms'] * 2 ** (failed_attempt - 1)); half = d // 2
    r = int.from_bytes(hashlib.sha256(f"{policy['seed']}|{key}|{failed_attempt}".encode()).digest()[:8], 'big')
    return half + r % (d - half + 1)


# ---------------------------------------------------------------- the dispatch ledger and the audit entries (data, held by the caller)
def new_ledger(project): return dict(format=LEDGER, project=project, rows=[], head=digest([LEDGER, project]))


def check_ledger(ledger, project, head):
    need(type(ledger) is dict and set(ledger) == {'format', 'project', 'rows', 'head'} and ledger['format'] == LEDGER and type(ledger['rows']) is list, 'LEDGER', 'the dispatch ledger is not readable')
    need(ledger['project'] == project, 'LEDGER', 'the dispatch ledger belongs to another project')
    h = digest([LEDGER, project])
    for n, r in enumerate(ledger['rows'], 1):
        need(type(r) is dict and set(r) == {'seq', 'prev', 'kind', 'key', 'attempt', 'request_sha256', 'receipt_sha256', 'outcome', 'adapter', 'time_ns', 'who', 'run_id', 'hash'}, 'LEDGER', f'row {n} of the dispatch ledger is not a row')
        need(r['seq'] == n and r['prev'] == h and r['hash'] == digest({k: v for k, v in r.items() if k != 'hash'}), 'LEDGER', f'row {n} of the dispatch ledger was edited, removed or put in another order')
        need(r['kind'] in ('dispatched', 'failed', 'received') and whole(r['attempt'], 1) and whole(r['time_ns']), 'LEDGER', f'row {n} of the dispatch ledger says something no tool writes')
        h = r['hash']
    need(ledger['head'] == h and isinstance(head, str) and head == h, 'LEDGER', 'the dispatch ledger is not the one the caller pinned: rows were added, dropped or changed since')
    return ledger


def _append(ledger, **row):
    body = dict(seq=len(ledger['rows']) + 1, prev=ledger['head'], **row); body['hash'] = digest(body)
    return dict(ledger, rows=copy.deepcopy(ledger['rows']) + [body], head=body['hash'])


def audit(action, who, run_id, now_ns, before, after, subject):
    """one entry for one change: who, what, the ledger before and after, the time in UTC, and the run it belongs to"""
    need(ident(who) and ident(run_id) and whole(now_ns), 'BAD_AUDIT', 'an audit entry names who acted, the run and a whole UTC time')
    side = lambda l: dict(ledger_head=l['head'], rows=len(l['rows']))
    return dict(format=AUDIT, action=action, who=who, run_id=run_id, time_utc=utc(now_ns), time_ns=now_ns, before=side(before), after=side(after), subject=subject)


def history(ledger, key):
    """{attempt: {dispatched, failed, received}} of one piece of work"""
    H = {}
    for r in ledger['rows']:
        if r['key'] == key: H.setdefault(r['attempt'], {})[r['kind']] = r
    return H


def retry_decision(ledger, key, policy, limit=None):
    """after the last attempt of this work: may another follow, which number, and not before when"""
    policy = retry_policy(**policy); H = history(ledger, key); top = min(policy['max_attempts'], HARD_MAX_ATTEMPTS, limit if whole(limit, 1) else HARD_MAX_ATTEMPTS)
    no = lambda why: dict(retry=False, next_attempt=None, not_before_ns=None, delay_ms=None, reason=why)
    if not H: return no('nothing was dispatched for this work')
    n = max(H); last = H[n]
    if 'received' in last: return no('the work was delivered')
    if 'failed' not in last: return no(f'attempt {n} is still out: its end is not on record')
    if last['failed']['outcome'] not in RETRYABLE: return no(f"attempt {n} ended as {last['failed']['outcome']}: a person decides what happens next, no tool retries it")
    if n + 1 > top: return no(f'attempt {n} was the last of {top} allowed')
    d = backoff_ms(n, key, policy)
    return dict(retry=True, next_attempt=n + 1, not_before_ns=last['failed']['time_ns'] + d * 10**6, delay_ms=d, reason=f"attempt {n} ended as {last['failed']['outcome']}")


def fail(ledger, ledger_head, project, key, attempt, outcome, *, who, run_id, now_ns, retry, limit=None):
    """write down that an attempt ended without an accepted delivery. Returns the next ledger, its audit entry and the retry decision."""
    check_ledger(ledger, project, ledger_head); need(outcome in RETRYABLE + HANDOFF, 'BAD_OUTCOME', 'the outcome is not one this ledger knows')
    row = history(ledger, key).get(attempt, {})
    need('dispatched' in row and 'failed' not in row and 'received' not in row, 'NOT_OPEN', 'only an attempt that is out, with no end on record, can be closed as failed')
    need(whole(now_ns) and now_ns >= row['dispatched']['time_ns'], 'BAD_CLOCK', 'an attempt cannot end before it was dispatched')
    new = _append(ledger, kind='failed', key=key, attempt=attempt, request_sha256=row['dispatched']['request_sha256'], receipt_sha256=None, outcome=outcome, adapter=row['dispatched']['adapter'], time_ns=now_ns, who=who, run_id=run_id)
    entry = audit('art-attempt-failed', who, run_id, now_ns, ledger, new, dict(key=key, attempt=attempt, request_sha256=row['dispatched']['request_sha256'], outcome=outcome))
    return dict(ledger=new, ledger_head=new['head'], audit=[entry], retry=retry_decision(new, key, retry, limit))


# ---------------------------------------------------------------- the owner's art authorisation: its one form
def authorization_evidence(*, jobs, provider, model, provider_version, adapter, scope_sha256, max_ceiling_micro, max_attempts, currency='USD'):
    """the evidence of the verdict the OWNER signs on the job set:  m.record(job_set, 'art-dispatch', 'PASS', evidence=this,
    rule_version=AUTH_RULES, by=<the owner's Signer>). This function signs nothing and no tool may sign it for the owner."""
    jobs = sorted(jobs)
    need(jobs and len(set(jobs)) == len(jobs) and all(isinstance(j, str) and HEX.fullmatch(j) for j in jobs), 'BAD_SCOPE', 'an authorisation names the exact jobs')
    need(all(isinstance(v, str) and v.strip() for v in (provider, model, provider_version, adapter)) and isinstance(scope_sha256, str) and HEX.fullmatch(scope_sha256), 'BAD_SCOPE', 'an authorisation names provider, model, version, adapter and the provider scope')
    need(whole(max_ceiling_micro) and whole(max_attempts, 1) and max_attempts <= HARD_MAX_ATTEMPTS and currency == 'USD', 'BAD_SCOPE', 'an authorisation states a whole cost ceiling in micro USD and 1 to 5 attempts')
    scope = dict(jobs=jobs, provider=provider, model=model, provider_version=provider_version, adapter=adapter, scope_sha256=scope_sha256, currency=currency, max_ceiling_micro=max_ceiling_micro, max_attempts=max_attempts)
    return [dict(rule=AUTH_RULE, verdict='PASS', shot='all', frames=None, expected='the owner decides whether these jobs may be handed to this provider',
                 observed=f'the owner authorises {len(jobs)} drawing jobs for {provider} {model} {provider_version} through {adapter}, at most {max_ceiling_micro} micro {currency} an attempt, {max_attempts} attempts', scope=scope)]


def auth_policy(): return dict(gates={JOB_KIND: {AUTH_GATE: AUTH_RULES}}, human={AUTH_GATE: 'owner'})


# ---------------------------------------------------------------- what stands on the record now
def closure(m, start):
    seen = set(); todo = [start]
    while todo:
        i = todo.pop()
        if i in seen: continue
        seen.add(i); entry=m.d['artifacts'].get(i)
        need(entry is not None,'RECORD_STALE','missing registered ancestor '+i)
        from manifest import dependency_refs
        todo += [p['id'] for p in dependency_refs(entry)]
    return sorted(seen)


def identity(m, i):
    """the manifest's own judgement of one record as a file: registered, present, unchanged, made from unchanged inputs, not a draft"""
    a = m.d['artifacts'].get(i)
    return m.own(i, dict(gates={}, raw=[a['kind']] if a else []))


def standing(m, job_set_id, root, project, job_ids, want=None):
    """Everything about the record that must hold for these jobs, judged NOW on the manifest as it is on disk. Used at dispatch and
    again when work comes back. want: {provider, model, version, adapter, scope_sha256, ceiling_micro, attempt} or None.
    Returns (reasons, facts). Any reason blocks."""
    R = []; add = lambda code, detail: R.append(dict(code=code, detail=str(detail)[:300])); facts = {}
    from gateset import Ctx
    from assets import pack_gate as PG
    from finish import cel_on_record as CEL
    m = Manifest(m.path, project=m.project, trust=m.trust); A = m.d['artifacts']; a = A.get(job_set_id)
    if not a or a.get('kind') != JOB_KIND: add('RECORD_STALE', f'{job_set_id} is not a registered {JOB_KIND}'); return R, facts
    # ARD-01: every ancestor is the registered bytes
    ids = closure(m, job_set_id); clean = True
    for i in ids:
        for p in identity(m, i): clean = False; add('RECORD_STALE', f"{p['artifact']}: {p['code']}: {p['detail']}")
    facts.update(job_set=pin(a), inputs=sorted((pin(A[p['id']]) for p in a['parents'] if p['id'] in A), key=lambda x: x['id']),
                 closure_sha256=closure_digest(m, job_set_id), closure_ids=ids)
    ctx = lambda i: Ctx(root, project, m.file(i), m=m, id=i)
    # ARD-02: the owner's design approval, through the pack gate, found in this process
    packs = [p['id'] for p in a['parents'] if p['id'] in A and A[p['id']]['kind'] == 'asset-pack']; design = []
    if not packs: add('DESIGN_NOT_APPROVED', 'the job set is made from no asset pack, so no approved design stands behind it')
    for i in packs:
        try: F = {f['rule']: f for f in PG.gate(ctx(i))}
        except (Exception, SystemExit) as x: F = {}; add('DESIGN_NOT_APPROVED', f'{i}: the pack gate stopped: {type(x).__name__}: {x}')
        for rule in ('PAC-01', 'PAC-02'):
            f = F.get(rule)
            if not f or f['verdict'] != 'PASS' or (f.get('evidence') or {}).get('kind') != 'measured': add('DESIGN_NOT_APPROVED', f"{i} {rule}: {(f or {}).get('verdict', 'no finding')}: {(f or {}).get('observed', 'the pack gate gave no such finding')}")
            else: design.append(dict(pack=pin(A[i]), rule=rule, units=len(f['units'])))
    facts['design'] = design
    # ARD-01: the jobs are what the current sheet, plan, movement, camera and packs give
    derived = None
    try:
        derived = CEL.make_jobs(ctx(job_set_id)); need(CEL.same(CEL.read(m.file(job_set_id)), derived), 'JOBS_NOT_CURRENT', 'the job file differs from what its inputs give now')
    except (Exception, SystemExit) as x: derived = None; add('JOBS_NOT_CURRENT', f'{type(x).__name__}: {x}')
    chosen = []
    if derived is not None:
        by = {j['id']: j for j in derived['jobs']}; ask = list(job_ids) if isinstance(job_ids, (list, tuple)) else []
        if not ask: add('BAD_JOBS', 'no job was asked for')
        if len(set(ask)) != len(ask): add('BAD_JOBS', 'a job is asked for twice')
        for j in sorted(set(ask)):
            if j not in by: add('BAD_JOBS', f'{j} is not a job of this job set')
            elif by[j]['disposition'] != 'PAINT_CANDIDATE': add('BAD_JOBS', f"{j} is {by[j]['disposition']}: there is nothing for a provider to draw")
            else: chosen.append(by[j])
        try:
            hz = CEL.read(m.file(derived['inputs']['motion']['id']))['hz']; model = CEL.read(m.file(derived['painter_model']['id']))
            facts.update(hz=hz, model={k: model[k] for k in ('provider', 'model', 'version', 'adapter')}, model_pin=derived['painter_model'])
            if want is not None and (model['provider'], model['model'], model['version'], model['adapter']) != (want['provider'], want['model'], want['version'], want['adapter']):
                add('PROVIDER_MISMATCH', f"the job set was prepared for {model['provider']} {model['model']} {model['version']} through {model['adapter']}; the request names {want['provider']} {want['model']} {want['version']} through {want['adapter']}")
        except (Exception, SystemExit) as x: add('JOBS_NOT_CURRENT', f'the movement or painter model record cannot be read: {type(x).__name__}')
    facts['jobs'] = chosen
    # ARD-03: the owner's art authorisation, signed, for this version, and covering this scope
    probs = m.own(job_set_id, auth_policy()); v = m.verdict(job_set_id, AUTH_GATE, AUTH_RULES)
    bad = [p for p in probs if p.get('gate') == AUTH_GATE or p['code'] in EARLY]
    if bad or not v or v['verdict'] != 'PASS':
        add('ART_NOT_AUTHORISED', '; '.join(f"{p['code']}: {p['detail']}" for p in bad) or f"the owner's signed decision on record is {v['verdict'] if v else 'missing'}, not an authorisation")
    else:
        E = v['evidence']; s = E[0].get('scope') if len(E) == 1 and E[0].get('rule') == AUTH_RULE and E[0].get('verdict') == 'PASS' else None
        if type(s) is not dict or set(s) != set(AUTH_SCOPE) or type(s['jobs']) is not list: add('ART_NOT_AUTHORISED', 'the signed decision does not state a scope in the one form an authorisation has')
        else:
            out = sorted(j['id'] for j in chosen if j['id'] not in s['jobs'])
            if out: add('ART_SCOPE', f'{len(out)} of the jobs asked for are outside what the owner authorised, first {out[0]}')
            if want is not None:
                if (s['provider'], s['model'], s['provider_version'], s['adapter'], s['scope_sha256']) != (want['provider'], want['model'], want['version'], want['adapter'], want['scope_sha256']): add('ART_SCOPE', 'the owner authorised another provider, model, version, adapter or provider scope')
                if not whole(want['ceiling_micro']) or not whole(s['max_ceiling_micro']) or want['ceiling_micro'] > s['max_ceiling_micro']: add('ART_SCOPE', f"the cost ceiling asked for ({want['ceiling_micro']}) is above the {s['max_ceiling_micro']} micro {s['currency']} the owner authorised")
                if not whole(want['attempt'], 1) or not whole(s['max_attempts'], 1) or want['attempt'] > s['max_attempts']: add('ART_SCOPE', f"attempt {want['attempt']} is beyond the {s['max_attempts']} the owner authorised")
            facts['auth'] = dict(by=v.get('by'), key_id=v.get('key_id'), event=v.get('event'), time=v.get('time'), max_attempts=s['max_attempts'], max_ceiling_micro=s['max_ceiling_micro'])
    # ARD-04: source permission
    if not m.source_ok(): add('SOURCE_NOT_PERMITTED', "no release permission signed by the owner is on record for the source material")
    else: z = m.d['source']; facts['source'] = dict(by=z.get('by'), key_id=z.get('key_id'), event=z.get('event'))
    facts['records'] = {i: ref(A[i]) for i in ids if i in A} if clean else {}
    return R, facts


def closure_digest(m, job_set_id):
    A = m.d['artifacts']; return digest([[i, A[i]['version'], A[i]['fp'], A[i]['sha256']] for i in closure(m, job_set_id) if i in A])


def key_for(m, job_set_id, job_ids, scope, adapter):
    """the idempotency key of this work as the record stands on disk now, for a caller that has to name the attempt before it asks"""
    m = Manifest(m.path, project=m.project, trust=m.trust)
    return work_key(m.d.get('project', ''), pin(m.d['artifacts'][job_set_id]), job_ids, closure_digest(m, job_set_id), GUARD.digest(scope), adapter)


def work_key(project, job_set_pin, job_ids, closure_sha256, scope_sha256, adapter):
    """the idempotency key: the same work on the same inputs for the same provider is the same key, whatever the attempt, the hour or the price"""
    return digest(dict(format='art-idempotency-1', project=project, job_set=job_set_pin, jobs=sorted(job_ids), closure_sha256=closure_sha256, scope_sha256=scope_sha256, adapter=adapter))


def attempt_id(key, attempt): return f'art-{key[:40]}-{attempt}'


def _refs_named(*docs):
    """ids of registered records that the provider documents point at"""
    ids = set()
    def walk(o):
        if type(o) is dict:
            if {'id', 'version', 'fingerprint', 'sha256', 'kind', 'draft'} <= set(o) and isinstance(o['id'], str): ids.add(o['id'])
            for v in o.values(): walk(v)
        elif type(o) is list:
            for v in o: walk(v)
    for d in docs: walk(d)
    return ids


def _loose(raw):
    try: return json.loads(raw.decode('utf-8')) if type(raw) is bytes else None
    except (UnicodeError, ValueError): return None


# ---------------------------------------------------------------- the dispatch request
def build(m, job_set_id, job_ids, *, root, project, adapter, attempt, guard, ledger, ledger_head, retry, who, run_id, now_ns, code_only=True):
    """Judge everything and, if all of it holds, return the request and the adapter's plan. Uses the pinned trust registry only.
    guard: {request, budget, preflight, readiness, ledger: the exact bytes provider_guard reads, pins: their independent sha256}."""
    return _build(m, job_set_id, job_ids, root, project, adapter, attempt, guard, ledger, ledger_head, retry, who, run_id, now_ns, code_only, None)


def build_fixture(m, job_set_id, job_ids, *, root, project, adapter, attempt, guard, ledger, ledger_head, retry, who, run_id, now_ns, test_trust, code_only=True):
    """The same judgement with throwaway test keys. Whatever it returns is marked fixture and is never a dispatch."""
    return _build(m, job_set_id, job_ids, root, project, adapter, attempt, guard, ledger, ledger_head, retry, who, run_id, now_ns, code_only, test_trust)


def _build(m, job_set_id, job_ids, root, project, adapter, attempt, guard, ledger, ledger_head, retry, who, run_id, now_ns, code_only, test_trust):
    fixture = test_trust is not None
    out = dict(format='art-dispatch-result-1', version=VERSION, status='BLOCKED', reasons=[], request=None, request_sha256=None, idempotency_key=None, plan=None, guard=None,
               ledger=ledger, ledger_head=ledger_head, audit=[], fixture=fixture, may_dispatch=False, provider_invoked=False)
    R = out['reasons']; add = lambda code, detail, **k: R.append(dict(code=code, detail=str(detail)[:300], **k))
    try:
        need(ident(who) and ident(run_id) and whole(now_ns) and type(code_only) is bool, 'BAD_CALL', 'who acts, the run id, a whole UTC clock and the code-only flag are required')
        name = m.d.get('project', ''); check_ledger(ledger, name, ledger_head); retry = retry_policy(**retry) if type(retry) is dict else need(False, 'BAD_RETRY', 'a retry policy is required')
        A = ADAPTERS.get(adapter)
        if A is None: add('UNKNOWN_ADAPTER', f'{adapter!r} is not an adapter of this build ({", ".join(sorted(ADAPTERS))})')
        elif not A.enrolled: add('NOT_ENROLLED', f'adapter {adapter} is an empty slot: no provider is enrolled in it')
        G = guard if type(guard) is dict else {}; pins = G.get('pins')
        if not G.get('budget'): add('NO_BUDGET', 'no budget entry was supplied: nothing is dispatched without the owner\'s signed budget')
        q = _loose(G.get('request')); want = None
        try:
            s = q['scope']; want = dict(provider=s['provider'], model=s['model'], version=s['executable_version'], adapter=adapter, scope_sha256=GUARD.digest(s), ceiling_micro=q['quote_micro'], attempt=attempt)
        except (TypeError, KeyError, ValueError): add('GUARD_REQUEST', 'the provider request cannot be read, so its scope and cost ceiling are unknown')
        reasons, F = standing(m, job_set_id, root, project, job_ids, want); R += reasons
        if want is None or 'job_set' not in F: return out
        key = work_key(name, F['job_set'], job_ids if isinstance(job_ids, (list, tuple)) else [], F['closure_sha256'], want['scope_sha256'], adapter); out['idempotency_key'] = key
        # ARD-06: a repeat never dispatches twice, and it is answered before anything else is spent on it
        H = history(ledger, key); last = max(H) if H else 0
        if H and 'failed' not in H[last] and 'received' not in H[last]:
            d = H[last]['dispatched']; out.update(status='DUPLICATE', reasons=[dict(code='DUPLICATE', detail=f'attempt {last} of this work is already out (ledger row {d["seq"]}); nothing was planned or sent again')], request_sha256=d['request_sha256'], duplicate_of=dict(seq=d['seq'], attempt=last, request_sha256=d['request_sha256']))
            return out
        if any('received' in h for h in H.values()): add('ALREADY_DELIVERED', 'this work was delivered and received; a new delivery needs new inputs or a new authorisation')
        limit = min(retry['max_attempts'], (F.get('auth') or {}).get('max_attempts', 1), HARD_MAX_ATTEMPTS)
        if attempt != last + 1 or not whole(attempt, 1): add('ATTEMPT_ORDER', f'the next attempt of this work is {last + 1}, not {attempt!r}')
        elif last:
            rd = retry_decision(ledger, key, retry, limit)
            if not rd['retry']: add('RETRY_EXHAUSTED' if 'allowed' in rd['reason'] else 'RETRY_HANDOFF', rd['reason'])
            elif now_ns < rd['not_before_ns']: add('RETRY_TOO_SOON', f"attempt {attempt} may not start before {utc(rd['not_before_ns'])} (backoff {rd['delay_ms']} ms)")
        elif attempt > limit: add('RETRY_EXHAUSTED', f'attempt {attempt} is beyond the {limit} allowed')
        # ARD-05: the provider guard, on the exact registered records
        s = q['scope']
        if (s.get('operation'), s.get('stage'), s.get('role'), s.get('project')) != (OPERATION, STAGE, ROLE, name): add('PROVIDER_SCOPE', f'the provider scope must be {OPERATION} / {STAGE} / {ROLE} for project {name}')
        direct = sorted([F['job_set']['id']] + [p['id'] for p in F['inputs']])
        if sorted(r.get('id') for r in s.get('source_refs') or [] if type(r) is dict) != direct: add('PROVIDER_SCOPE', 'what the provider would be shown is not exactly the job set and its direct inputs')
        if q.get('attempt_id') != attempt_id(key, attempt): add('PROVIDER_SCOPE', 'the provider request is for another piece of work or another attempt')
        docs = [_loose(G.get(k)) for k in ('budget', 'preflight', 'readiness', 'ledger')]; A2 = Manifest(m.path, project=m.project, trust=m.trust).d['artifacts']
        current = [ref(A2[i]) for i in sorted(_refs_named(q, *docs) | set(F['records'])) if i in A2 and (i in F['records'] or not identity(m, i) or all(p['code'] == 'DRAFT' for p in identity(m, i)))]
        if G.get('budget'):
            args = [G.get(k) for k in ('request', 'budget', 'preflight', 'readiness', 'ledger')]
            dec = GUARD.evaluate_fixture(*args, pins, current, now_ns=now_ns, test_trust=test_trust, code_only=code_only) if fixture else GUARD.evaluate(*args, pins, current, now_ns=now_ns, code_only=code_only)
            out['guard'] = dec; ok = dec.get('status') == ('FIXTURE_ELIGIBLE' if fixture else 'ELIGIBLE_TO_RESERVE') and dec.get('provider_invoked') is False
            if not ok: add('PROVIDER_GUARD', f"{dec.get('code', dec.get('status'))}: {dec.get('detail', 'the provider guard did not find this attempt eligible')}", guard_code=dec.get('code'))
            elif dec['reservation']['reserved_micro'] != want['ceiling_micro'] or dec['scope_sha256'] != want['scope_sha256']: add('PROVIDER_GUARD', 'the guard judged another scope or amount than the request states')
        if R: return out
        request = dict(format=REQUEST, version=VERSION, project=name, job_set=F['job_set'], inputs=F['inputs'], closure_sha256=F['closure_sha256'],
            jobs=[dict(id=j['id'], actor=j['actor'], side=j['side'], part=j['part'], layer=j['layer'], pose=dict(drawing=j['drawing'], drawn_i=j['drawn_i']), camera_sha256=digest(j['camera']),
                       clock=dict(hz=F['hz'], shot=j['shot'], i=j['i'], uses=j['uses']), canvas=j['canvas'], state=j['state'], guide_sha256=digest(j['geometry']), design=j['design'], job_sha256=digest(j)) for j in sorted(F['jobs'], key=lambda j: j['id'])],
            provider=dict(id=want['provider'], model=want['model'], version=want['version'], adapter=adapter, auth_channel=s['auth_channel'], scope_sha256=want['scope_sha256']),
            cost=dict(currency='USD', ceiling_micro=want['ceiling_micro']), attempt=attempt, max_attempts=limit, idempotency_key=key,
            approvals=dict(design=F['design'], art={k: F['auth'][k] for k in ('by', 'key_id', 'event', 'time')}, source=F['source'],
                           guard={k: dec[k] for k in ('status', 'budget_id', 'budget_version', 'budget_sha256', 'preflight_sha256', 'readiness_sha256', 'signed_events', 'trust_sha256')}),
            retry=retry, fixture=fixture, may_dispatch=False, provider_invoked=False,
            authority='FIXTURE_ONLY_NOT_A_DISPATCH' if fixture else 'PLAN_ONLY_NO_PROVIDER_ADAPTER_IN_THIS_BUILD')
        h = digest(request); plan = A.plan(request, h)
        new = _append(ledger, kind='dispatched', key=key, attempt=attempt, request_sha256=h, receipt_sha256=None, outcome=None, adapter=adapter, time_ns=now_ns, who=who, run_id=run_id)
        out.update(status='DRY_RUN_PLANNED', request=request, request_sha256=h, plan=plan, ledger=new, ledger_head=new['head'],
                   audit=[audit('art-dispatch-planned', who, run_id, now_ns, ledger, new, dict(key=key, attempt=attempt, request_sha256=h, adapter=adapter, jobs=len(request['jobs'])))])
    except Refused as x: add(x.code, x)
    except (Exception, SystemExit) as x: add('INVALID', f'{type(x).__name__}: {x}')
    if R and out['status'] != 'DUPLICATE': out.update(status='BLOCKED', request=None, request_sha256=None, plan=None, ledger=ledger, ledger_head=ledger_head, audit=[])
    return out


def _r(id, purpose, inputs, unit, tolerance, source, controls, faults):
    return dict(id=id, family='art-dispatch', purpose=purpose, applies_to=['studio'], inputs=inputs, unit=unit, tolerance=tolerance, tolerance_source=source, department='drawing', severity='blocking',
                controls=['c4_art_dispatch:' + c for c in controls], faults=['c4_art_dispatch:' + f for f in faults], checker='finish/art_dispatch.py:build')


REGISTRY = [
    _r('ARD-01', 'the job set and every ancestor are the registered bytes, and the jobs are what the current sheet, plan, movement, camera and packs give', ['cel-job-set', 'xsheet', 'picture-plan', 'motion', 'camera', 'asset-pack'], 'job', 'exact', 'manifest fingerprints and deterministic replay', ['test_d01_control'], ['test_d07_stale_parent', 'test_d08_bad_jobs']),
    _r('ARD-02', "the owner's design approval stands behind every pack, found in this process", ['asset-pack', 'character-sheet', 'asset-catalog'], 'asset', 'exact', 'assets/pack_gate.py PAC-01 and PAC-02', ['test_d01_control'], ['test_d02_design_not_witnessed']),
    _r('ARD-03', "the owner's signed art authorisation is for this version of the job set and covers these jobs, this provider and this cost", ['cel-job-set', 'signed verdict'], 'job', 'exact', "the owner's signature through studio/signer.py", ['test_d01_control'], ['test_d03_no_authorisation', 'test_d03_stale_authorisation', 'test_d03_reviewer_cannot_authorise', 'test_d03_scope']),
    _r('ARD-04', "the owner's signed source permission is on record", ['manifest source record'], 'project', 'exact', "the owner's signature through studio/signer.py", ['test_d01_control'], ['test_d04_no_source_permission']),
    _r('ARD-05', 'the provider passes the provider guard for the exact registered inputs: signed budget, no overage, spend cap', ['provider-request-1', 'provider-budget-1', 'provider-preflight-1', 'provider-readiness-1', 'provider-ledger-1'], 'attempt', 'exact, whole micro USD', 'studio/provider_guard.py', ['test_d01_control'], ['test_d05_guard_unsigned_budget', 'test_d05_guard_overage', 'test_d05_guard_spend_cap', 'test_d05_code_only_and_pinned_trust', 'test_d06_no_budget']),
    _r('ARD-06', 'one dispatch per piece of work; a further attempt only after a recorded retryable failure, after the backoff, inside the limit', ['art-dispatch-ledger-1'], 'attempt', 'exact', 'hash-chained ledger pinned by the caller', ['test_d09_idempotent', 'test_d10_retry_control'], ['test_d09_idempotent', 'test_d10_retry_refusals', 'test_d11_ledger_tamper']),
    _r('ARD-07', 'only an enrolled adapter of this build plans, and no code path makes a real call', ['finish/art_dispatch.py', 'finish/art_receipt.py'], 'adapter', 'exact', 'the adapter table and the imports of both files', ['test_d01_control', 'test_d13_no_real_call'], ['test_d12_adapters']),
]
