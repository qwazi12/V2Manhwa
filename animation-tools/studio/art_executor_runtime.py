"""Art execution lifecycle contracts; no transport, subprocess or provider call.

BEGIN binds a durable launch intent before an enrolled executor may do anything.
STARTED records independently observed isolated process identity; TERMINAL
requires independent process-group reaping evidence. A crash before either
record leaves the reservation active and unreconciled. No execution authority
is returned by this module; current production executor registry is empty.
"""
from pathlib import Path
from studio import provider_guard as G,manager as M
from finish import art_dispatch as AD
class Refused(ValueError):pass
def need(x,msg):
    if not x:raise Refused(msg)
def exact(o,f):need(type(o) is dict and set(o)==set(f.split()),'inexact runtime evidence schema')
def digest(x):return AD.digest(x)
BACKEND='art-executor-backend-1';BEGIN='art-executor-begin-1';START='art-executor-started-1';TERMINAL='art-executor-terminal-1'
TERMINAL_OUTCOMES=('completed','failed','refused','cap','timeout','unknown')
class FixtureBackend:
    """Explicit simulated evidence verifier. Cannot be selected for live mode."""
    fixture=True
    def __init__(self,identity):self.identity=identity
    def verify_backend(self,m,a,b):return b==self.identity
    def verify_started(self,m,a,b,receipt):return True
    def verify_terminal(self,m,a,b,started,receipt):return True

def registered(m,pin,kind,gate=None,rule=None):
    need(type(pin) is dict and isinstance(pin.get('id'),str),'missing current evidence pin');i=pin['id'];M.read_tree(m,[i]);a=m.d['artifacts'][i];need(AD.ref(a)==pin and a['kind']==kind and not a.get('draft'),'wrong/stale/draft runtime evidence pin')
    if gate:
        v=m.verdict(i,gate,rule);need(v and v['verdict']=='PASS' and v['sha256']==a['sha256'] and not m._signed(v,'reviewer',action='verdict',i=i,gate=gate,rule_version=rule,finding='',decision='PASS',evidence=v['evidence']),'current independent signed reviewer runtime attestation missing')
    return m.file(i)
def backend_scope(m,a,b,mode,fixture_backend=None):
    exact(b,'format adapter executor_id code_sha256 executable_sha256 command_sha256 isolation_sha256 attestation fixture')
    need(b['format']==BACKEND and AD.ident(b['executor_id']) and b['adapter']==a['adapter'] and all(G.hash_ok(b[k]) for k in ('code_sha256','executable_sha256','command_sha256','isolation_sha256')),'foreign executor identity')
    need(b['executable_sha256']==a.get('executable_sha256') and b['command_sha256']==a.get('command_sha256'),'backend executable/command differs from authorization')
    if mode=='fixture':
        need(b['fixture'] is True and isinstance(fixture_backend,FixtureBackend) and b['attestation'] is None and fixture_backend.verify_backend(m,a,b),'not a mock isolated executor');return fixture_backend
    need(mode=='live' and b['fixture'] is False and fixture_backend is None,'fixture/dry-run cannot be a live backend')
    from finish import art_execution as AE
    entry=AE.EXECUTOR_ENROLLED.get(a['adapter']);need(type(entry) is dict and set(entry)=={'identity','backend'} and entry['identity']==b,'no enrolled immutable isolated executor')
    registered(m,b['attestation'],'provider-executor-attestation','executor-isolation','executor-isolation-1')
    # Future explicit enrollment must verify the real current signed isolation
    # proof; presence in the dictionary or a typed claim is never enough.
    verifier=entry['backend'];need(getattr(verifier,'fixture',True) is False and callable(getattr(verifier,'verify_backend',None)) and verifier.verify_backend(m,a,b) is True,'independent enrollment/isolation proof absent');return verifier

def begin_scope(a,b,event,attempt,now,lease):
    need(G.hash_ok(event) and G.hash_ok(lease) and attempt['status']=='reserved' and attempt['started_ns']<=now<attempt['deadline_ns'] and a['reservation']['attempt_id']==attempt['attempt_id'],'reservation expired/not reserved or bad lease')
    return dict(format=BEGIN,authorization_sha256=a['authorization_sha256'],reservation_event_sha256=event,attempt_id=attempt['attempt_id'],backend= b,lease_sha256=lease,started_intent_ns=now,deadline_ns=attempt['deadline_ns'],may_launch=False,provider_invoked=False)

_FACTS = ('format authorization_sha256 attempt_id lease_sha256 backend_sha256 process_id '
          'process_group boot_sha256 process_start_ns observed_ns isolation_verified')


def _observed(a,begin,p,now):
    exact(p,_FACTS)
    need(p['format']==START and p['authorization_sha256']==a['authorization_sha256'] and p['attempt_id']==begin['attempt_id'] and p['lease_sha256']==begin['lease_sha256'] and p['backend_sha256']==digest(begin['backend']) and type(p['process_id']) is int and p['process_id']>0 and type(p['process_group']) is int and p['process_group']>0 and G.hash_ok(p['boot_sha256']) and p['isolation_verified'] is True and AD.whole(p['process_start_ns']) and AD.whole(p['observed_ns']) and begin['started_intent_ns']<=p['process_start_ns']<=p['observed_ns']<=now and p['process_start_ns']<begin['deadline_ns'],'process witness wrong attempt/lease/time/isolation')


def process_scope(a,begin,p,now):
    exact(p,_FACTS+' receipt_sha256 receipt')
    need(G.hash_ok(p['receipt_sha256']),'process witness wrong attempt/lease/time/isolation')
    _observed(a,begin,{k:p[k] for k in _FACTS.split()},now)
    return p

def terminal_scope(a,begin,started,p,now):
    exact(p,'format authorization_sha256 attempt_id lease_sha256 backend_sha256 process_sha256 outcome observed_ns receipt_sha256 receipt group_reaped independent_reconciliation')
    need(p['format']==TERMINAL and p['authorization_sha256']==a['authorization_sha256'] and p['attempt_id']==begin['attempt_id'] and p['lease_sha256']==begin['lease_sha256'] and p['backend_sha256']==digest(begin['backend']) and p['process_sha256']==(digest(started) if started else None) and p['outcome'] in TERMINAL_OUTCOMES and G.hash_ok(p['receipt_sha256']) and AD.whole(p['observed_ns']) and (started['observed_ns'] if started else begin['started_intent_ns'])<=p['observed_ns']<=now and type(p['group_reaped']) is bool and type(p['independent_reconciliation']) is bool,'terminal process/receipt scope mismatch')
    # No start witness, timeout or cap needs explicit independent reconciliation.
    # A report of unknown or an unreaped group is never terminal settlement.
    if p['outcome']=='unknown' or not p['group_reaped']:return False
    need(started is not None or p['independent_reconciliation'],'no observed process; exact independent no-launch/reconciliation proof required')
    need(p['outcome'] not in ('cap','timeout') or p['independent_reconciliation'],'cap/timeout must reconcile independently')
    need(p['outcome']!='completed' or started is not None,'cannot complete a process never independently observed')
    return True

def receipt_scope(m,p,mode,kind,gate,rule):
    if mode=='fixture':need(p['receipt'] is None,'fixture cannot masquerade as registered live receipt');return
    need(mode=='live' and type(p['receipt']) is dict and p['receipt']['sha256']==p['receipt_sha256'],'exact current independent process receipt required')
    registered(m,p['receipt'],kind,gate,rule)


# The starter cannot accept its own observations. An independent, conditional
# issuance on the authorization supplies the observed facts. record_started
# requires the resulting reviewed artifact, so the machine gate separately
# requires that exact receipt in the durable STARTED event. Neither step here
# changes the journal, makes a transport call or retries a consumed BEGIN.
ROOT = Path(__file__).resolve().parents[1]
MODE = 'provider-start'
GATE = 'provider-start-stage'
RULES = VERSION = GATE+'-1'
KIND = 'provider-process-start-attestation'
WORKER = 'studio/art_executor_runtime.py'
ISSUE = 'provider-start-input'
ISSUE_RULES = ISSUE+'-1'
REVIEW = 'executor-started'
CODE = [WORKER,'studio/provider_readiness_stage.py','studio/provider_request_input.py',
        'studio/provider_attestation.py','studio/provider_request_stage.py','studio/provider_guard.py',
        'studio/art_terminal_verifier.py','studio/art_transport.py','studio/role_output.py',
        'studio/character_code_guards.py','studio/code_closure.py','studio/production_contract.py',
        'studio/run.py','studio/lineage.py','finish/art_dispatch.py','finish/art_dispatch_store.py',
        'finish/art_execution.py','finish/production_cels.py','finish/production_cel_worker.py']


def lane(role):
    from finish import art_execution as AE
    key,sep,actor = role.partition('@')
    if key.endswith('-started'):
        return AE.lane(key.removesuffix('started')+'authorization'+sep+actor)


def bind_contract(req):
    from dataclasses import replace
    from finish import art_execution as AE
    from studio import provider_readiness_stage as RD
    parents = tuple(sorted(((AE.KIND,1),(RD.EXECUTOR,1))))
    for key,r in req.items():
        if not any(k==KIND for k,n in r.kinds):
            continue
        name = lane(key)
        auth = key.replace('-started','-authorization',1)
        need(name in req and name!=RD.AUX and r.kinds==((KIND,1),)
             and r.mode=='production' and r.department==req[name].department and r.many
             and r.workers==(WORKER,) and not (r.direct or r.guard_direct or r.per_request)
             and r.any_direct==(auth,RD.roles(name)[0]) and r.exact_parent_kinds in (None,parents),
             'unexpected provider start contract '+key)
        req[key] = replace(r,exact_parent_kinds=parents)


def dg_declaration(mode,sid,params):
    from studio import provider_request_stage as PR, role_output as RO
    need(mode==MODE and type(params) is dict and set(params)=={'request_id','request_role'}
         and G.ident(params['request_id']) and sid==MODE+'-'+G.digest(params)[:24],
         'one start declaration per request required')
    o = dict(id=sid,kind=KIND,path=RO.scoped(sid,KIND+'.json'),**params)
    return WORKER,PR.profile(o['request_role']).department,[o]


def proposal(auth_stage,executor_stage):
    from finish import art_execution as AE
    from studio import provider_readiness_stage as RD
    AE.validate_stage(auth_stage)
    RD.validate_stage(executor_stage)
    ao, = auth_stage['makes']
    ex, = executor_stage['makes']
    params = {k:ao[k] for k in ('request_id','request_role')}
    need(ex['kind']==RD.EXECUTOR and all(ex[k]==v for k,v in params.items()),
         'authorization and executor must cover the same request')
    return dict(mode=MODE,id=MODE+'-'+G.digest(params)[:24],params=params,
                needs=[auth_stage['id'],executor_stage['id']],inputs=[ao['id'],ex['id']])


def validate_stage(st):
    from finish import art_execution as AE
    from studio import provider_readiness_stage as RD
    makes = st.get('makes')
    need(type(makes) is list and len(makes)==1 and type(makes[0]) is dict,'one start output required')
    o, = makes
    params = {k:o.get(k) for k in ('request_id','request_role')}
    worker,dept,expected = dg_declaration(MODE,st['id'],params)
    parents = [AE.MODE+'-'+G.digest(params)[:24],RD._id(o['request_role'],o['request_id'],RD.EXECUTOR)]
    need(set(st)<={'id','department','run','cwd','diagnostic','needs','inputs','guard_inputs','makes','retries'}
         and st.get('run')==['{py}',worker,MODE] and st.get('department')==dept and makes==expected
         and st.get('diagnostic',False) is False and st.get('cwd','.')=='.' and st.get('guard_inputs',[])==[]
         and type(st.get('retries',0)) is int and st.get('retries',0)==0
         and st.get('inputs')==parents and st.get('needs')==parents,
         'wrong authorization, executor, worker, retry or start output')
    return MODE


def validate_inputs(st,stages,chosen,home,*,signed=None):
    from finish import art_execution as AE
    from studio import provider_readiness_stage as RD
    validate_stage(st)
    seq = list(stages.values()) if isinstance(stages,dict) else stages
    by = {s['id']:s for s in seq}
    o, = st['makes']
    need(len(seq)==len(by) and by.get(st['id'],st)==st and list(chosen)==st['inputs']
         and set(st['needs'])<=by.keys() and not any(
             s['id']!=st['id'] and any(x['kind']==KIND and x.get('request_id')==o['request_id']
                                       for x in s.get('makes',())) for s in seq),
         'foreign, duplicate or missing process start inputs')
    auth,ex = (by[sid] for sid in st['needs'])
    q = proposal(auth,ex)
    need(all(st[k]==q[k] for k in ('id','inputs','needs'))
         and AE.validate_inputs(auth,by,auth['inputs'],home,signed=signed)
         and RD._chain(ex,by,ex['inputs'])==by[auth['needs'][1]],
         'wrong executor or authorization behind start')
    return True


def verify_declaration(project,st):
    from studio import typed_design_requests as TD
    by = {s['id']:s for s in project['stages']}
    need(st in project['stages'] and st['makes'][0]['request_role']==TD.ROLE,
         'outside shared design declaration scope')
    validate_inputs(st,project['stages'],st['inputs'],TD._home(by))
    return TD.verify_declaration(project,by[by[st['needs'][0]]['needs'][1]])


def _groups(req,bound,graph,scope):
    from finish import art_execution as AE
    from studio import provider_readiness_stage as RD
    mapped,groups = AE._groups(req,bound,graph,scope)
    starts = {}
    for auth,(_,name,docs) in groups.items():
        key = name.replace('-provider-request','-started',1)
        executor = RD.roles(name)[0]
        if name==RD.AUX:
            ids = [sid for sid,s in graph[0].items() if any(
                o['kind']==KIND and o.get('request_role')==name for o in s.get('makes',()))]
            need(key not in mapped and len(ids)<=1 and set(ids)<=set((scope or {}).get('auxiliary',())),
                 'hidden or duplicate shared start')
            if ids:
                mapped[key] = ids
        else:
            r = req[key]
            need(r.kinds==((KIND,1),) and r.many and r.workers==(WORKER,)
                 and r.any_direct==(auth,executor) and dict(r.exact_parent_kinds)=={AE.KIND:1,RD.EXECUTOR:1},
                 'inexact start contract')
        starts[key]=(auth,name,executor)
    return mapped,starts


def _batch(keys,mapped,graph):
    auth,name,executor = keys
    by = graph[0]
    count = len(mapped[name])
    need(count and all(count==len(mapped[k])==len(set(mapped[k])) for k in keys),
         'one authorization and executor per request required')
    batch = []
    for aid,rid,eid in zip(mapped[auth],mapped[name],mapped[executor]):
        q = proposal(by[aid],by[eid])
        need(by[aid]['needs'][1]==rid and by[eid]['needs']==[rid] and q['params']['request_role']==name,
             'foreign or reordered request behind start')
        batch.append(q)
    return batch


def faults(req,bound,graph,home,*,scope=None):
    from studio import run as RUN
    seen,by = set(),graph[0]
    try:
        mapped,groups = _groups(req,bound,graph,scope)
        for key,keys in groups.items():
            if key not in mapped:
                continue
            batch = _batch(keys,mapped,graph)
            need(mapped[key]==[q['id'] for q in batch],'swapped start order')
            for q in batch:
                i = q['id']
                need(i not in seen and validate_inputs(by[i],by,graph[4][i],home),'duplicate start')
                seen.add(i)
    except (ValueError,KeyError,IndexError,TypeError,AttributeError,RUN.Invalid):
        yield MODE,'missing, reordered or substituted authorization, executor or start declaration'
    for sid,s in by.items():
        if sid not in seen and (s.get('kind')==KIND or any(o['kind']==KIND for o in s.get('makes',()))):
            yield MODE,'unbound start declaration '+sid


def enrich(project,scope,req,bound,graph,home,rows,*,manifest=None):
    from studio import production_contract as PC, provider_readiness_stage as RD, run as RUN
    from studio import provider_stage_requests as PS, department_graph as DG
    for _,why in faults(req,bound,graph,home,scope=scope):
        raise PC.ContractError(why)
    mapped,groups = _groups(req,bound,graph,scope)
    offered = {r['role']:r for r in rows}
    for key,keys in groups.items():
        auth,name,executor = keys
        if key in mapped or (key not in offered and name!=RD.AUX):
            continue
        if name==RD.AUX:
            blocker,detail = PS.HOLDS[KIND]
            item = dict(role=key,department=req[name].department,auxiliary=True,
                        status='EXACT_DECLARATION_HELD',proposal=None,blocker=blocker,detail=detail,
                        execution_authorized=False,media_authorized=False,provider_authorized=False,
                        production_release=False)
            rows.append(item)
        else:
            item = offered[key]
        item['missing'] = [k for k in keys if k not in mapped]
        if item['missing']:
            continue
        batch = _batch(keys,mapped,graph)
        result = DG.extend(project,batch,home,render_mode=scope.get('render_mode'))['project']
        added = result['stages'][len(project['stages']):]
        PC.need([s['id'] for s in added]==[q['id'] for q in batch] and all(
            RUN.coordinator_mode(s)==MODE and not RUN.media_stage(s) for s in added),
            'wrong start coordinator')
        if manifest is not None:
            try:
                for st in added:
                    _issued(manifest,result,st,published=False)
            except (ValueError,KeyError,IndexError,TypeError,AttributeError,OSError,RUN.Invalid,SystemExit):
                continue
        item.update(status='DECLARATION_SET_READY_NOT_APPROVED',proposals=batch,
                    binding_stage_ids=[q['id'] for q in batch],
                    detail='Requires independent process evidence, review and a matching durable STARTED event.')
        del item['blocker']
    return rows


def _witness(m,i,name,rules,rule):
    from studio import gateset as GS
    a = m.d['artifacts'][i]
    row, = GS.witness_rows(m,i,a['version'],a['fp'],name,rules) or []
    need(row['rule']==rule and row['verdict']=='PASS' and row['units']==[i]
         and row['evidence']['kind']=='measured' and not row.get('missing_units'),
         'missing current '+rule+' witness')


def _policy():
    from studio import policy as PL, gateset as GS, provider_readiness_stage as RD
    from finish import art_execution as AE
    p = PL.POLICY
    RD._policy(RD.EXECUTOR)
    need(KIND in p['internal'] and KIND not in p['given'] and KIND not in p['raw']
         and p['human'][ISSUE]==p['human'][REVIEW]=='reviewer'
         and p['gates'][KIND][REVIEW]==REVIEW+'-1'
         and p['gates'][KIND][GATE]==RULES and GS.routed(KIND,GATE)[0] is gate
         and p['gates'][AE.KIND]['live-authority']==AE.LIVE_RULE,
         'missing authorization, independent process review or replay gate')


def _attempt(snapshot,a,pins,backend,*,published):
    """Read only an existing launch. No retry, reconciliation or settlement."""
    reservation = a['reservation']
    attempt = snapshot['attempts'].get(reservation['attempt_id'])
    need(type(attempt) is dict and attempt['uncertain'] is False
         and G.canon(attempt['authorization'])==G.canon(a)
         and attempt['request_sha256']==a['provider_request_sha256']==pins['request']
         and attempt['guard_pins']==pins,'missing or uncertain launch, or changed reservation inputs')
    begin = attempt['begin']
    need(type(begin) is dict and begin['format']==BEGIN and begin['authorization_sha256']==a['authorization_sha256']
         and begin['attempt_id']==reservation['attempt_id'] and begin['deadline_ns']==reservation['deadline_ns']
         and G.hash_ok(attempt['reserve_event']) and begin['reservation_event_sha256']==attempt['reserve_event']
         and G.hash_ok(begin['lease_sha256']) and G.canon(begin['backend'])==G.canon(backend),
         'wrong durable BEGIN, lease or isolated executor')
    if published:
        need(type(attempt['started']) is dict,'actual durable STARTED is required')
    else:
        need(attempt['started'] is None and attempt['terminal'] is None
             and snapshot['last']==begin['started_intent_ns'],'cannot restage a consumed launch')
    return attempt


def _check(body,o,source,auth,executor,a,attempt,now):
    """Exclude the future artifact self-pin, never the process facts."""
    exact(body,'format project source_event source_scope_sha256 authorization executor request_role '
               'request_id reservation_event_sha256 begin_sha256 observation')
    begin = attempt['begin']
    need(body['format']==ISSUE_RULES and body['project']==a['project'] and source['authorised'] is True
         and body['source_event']==source['event']==a['source_event']
         and body['source_scope_sha256']==G.digest(source['scope'])
         and body['request_role']==o['request_role'] and body['request_id']==o['request_id']
         and G.canon(body['authorization'])==G.canon(AD.pin(auth))
         and G.canon(body['executor'])==G.canon(AD.pin(executor))
         and body['reservation_event_sha256']==attempt['reserve_event']
         and body['begin_sha256']==G.digest(begin),'wrong signed start scope')
    _observed(a,begin,body['observation'],now)


def conditional_item(body,o,source,auth,executor,a,attempt,now):
    """Unsigned reviewer item only. The coordinator must still replay it."""
    _check(body,o,source,auth,executor,a,attempt,now)
    return dict(artifact=AD.pin(auth),gate=ISSUE,rule_version=ISSUE_RULES,request_sha256=G.digest(body))


def _executor_review(m,ex,request,b):
    # The live head moved at RESERVE. Verify the original issuance, review,
    # code witness and enrollment, never rerun a pre-reservation ledger check.
    from studio import provider_readiness_stage as RD, provider_attestation as PA
    from studio import art_terminal_verifier as ATV
    o, = ex['makes']
    i = o['id']
    a = m.d['artifacts'][i]
    need(G.canon(b['attestation'])==G.canon(AD.ref(a)),'another executor supplied isolation')
    _witness(m,i,RD.GATE,RD.RULES,'PRD-01')
    issue = ATV.signed(m,request,RD.ISSUE,RD.ISSUE_RULES,'reviewer')
    need(issue==m.verdict(request['id'],RD.ISSUE),'superseded isolation issuance')
    PA._distinct(issue,m.d['source'])
    row, = issue['evidence']
    exact(row,'rule verdict observed input')
    body = row['input']
    exact(body,RD.FIELDS)
    need(row['rule']=='PRI-READINESS-01' and row['verdict']=='PASS' and row['observed']==RD.ISSUE_RULES
         and body['format']==RD.ISSUE_RULES and body['kind']==RD.EXECUTOR and body['project']==m.project
         and body['source_event']==m.d['source']['event'] and body['request_role']==o['request_role']
         and G.canon(body['request'])==G.canon(AD.pin(request))==G.canon(body['parent']),
         'different underlying executor issuance')
    return RD._published(m,ex,o,G.canon(body['payload']),issue,True)


def _issued(m,project,st,*,published):
    import time
    from finish import art_execution as AE, production_cels as CEL
    from studio import art_terminal_verifier as ATV, art_transport as AT, provider_attestation as PA
    from studio import provider_request_input as PRI, manifest as MF, signer as SG, lineage as LN
    need(AE.EXECUTOR_ENROLLED and type(m) is MF.Manifest and m.trust==SG.PINNED.resolve()
         and not m._held and m.path==m.root/'manifest.json'==m.path.resolve()
         and m.path.is_file() and m.path.stat().st_nlink==1 and m.project==m.d['project']==project['name']
         and MF.Manifest(m.path,m.project,trust=SG.PINNED).d==m.d and m.source_ok(),
         'requires a pinned live project, current source permission and an enrolled isolated executor')
    _policy()
    source = m.d['source']
    stages = project['stages']
    by = {s['id']:s for s in stages}
    validate_inputs(st,stages,st['inputs'],None,signed=source['scope']['inputs'])
    o, = st['makes']
    aid,eid = st['inputs']
    rec = m.d['artifacts']
    need(published or o['id'] not in rec,'repeated start publication refused')
    CEL.approved(None,m,st['inputs'])
    need(not LN.unproven(m,st['inputs'],stages)
         and all(CEL.selected(rec[i])==by[i]['inputs'] for i in st['inputs']),
         'missing execution lineage or changed selected inputs')
    a = ATV.read(m.file(aid))
    auth,job = ATV.auth_current(m,a,aid)
    _witness(m,aid,'live-authority',AE.LIVE_RULE,'AEA-01')
    pins = {k:rec[i]['sha256'] for k,i in zip(AE.GUARD_KINDS,by[aid]['inputs'][1:])}
    need(job['id']==by[aid]['inputs'][0] and auth['sha256']==G.digest(a),
         'changed job or authorization bytes')
    v,b = AT.enrollment(m,a,'live')
    isolation = _executor_review(m,by[eid],rec[o['request_id']],b)
    # _journal is a read-only hash-chain scan. Store.snapshot opens a writable
    # lock and must not be called as part of independent evidence checking.
    snapshot = PRI._journal(m,None)
    attempt = _attempt(snapshot,a,pins,b,published=published)
    issue = ATV.signed(m,auth,ISSUE,ISSUE_RULES,'reviewer')
    need(issue==m.verdict(aid,ISSUE) and type(issue['evidence']) is list and len(issue['evidence'])==1,
         'one current independent observation required')
    PA._distinct(issue,source)
    row, = issue['evidence']
    exact(row,'rule verdict observed input')
    need(row['rule']=='PRI-START-01' and row['verdict']=='PASS' and row['observed']==ISSUE_RULES,
         'wrong start issuance')
    body = row['input']
    now = time.time_ns()
    _check(body,o,source,auth,rec[eid],a,attempt,now)
    observed = G.iso(body['observation']['observed_ns'])[:19]+'Z'
    need(snapshot['last']<=now and PA._signed_time(isolation)<=observed<=PA._signed_time(issue)<=G.iso(now)[:19]+'Z',
         'future or out-of-order process observation')
    value = dict(format=RULES,input=body,issuance_sha256=G.digest(issue),
                 provider_authorized=False,production_release=False)
    if published:
        _published(m,st,o,G.canon(value),issue,a,attempt,v,b,now)
    need(PRI._journal(m,snapshot['head'])==snapshot,'journal changed during start replay')
    return value,attempt['started']


def _published(m,st,o,raw,issue,a,attempt,v,b,now):
    from studio import provider_attestation as PA, art_terminal_verifier as ATV, lineage as LN
    i = o['id']
    record = m.d['artifacts'][i]
    path = m.file(i)
    parts = Path(record['path']).parts
    receipt = m.root.joinpath(*parts[:3],LN.RECEIPT)
    need(parts[:2]==('.store',st['id']) and parts[3:]==Path(o['path']).parts
         and parts[2].startswith(LN.key_of(st,record)+'-')
         and all(p==p.resolve() and p.is_file() and p.stat().st_nlink==1 for p in (path,receipt))
         and path.stat().st_size==len(raw) and path.read_bytes()==raw and G.sha(raw)==record['sha256']
         and LN.proven(m,i,st),'missing, foreign or stale start receipt')
    r = G.parse(receipt.read_bytes(),LN.NOTE.fullmatch(record['note'])[2],'start receipt')
    need(r['worker_proof']['issuance_sha256']==G.digest(issue),'different process witness event')
    started = attempt['started']
    process_scope(a,attempt['begin'],started,now)
    need(G.canon(started['receipt'])==G.canon(AD.ref(record))
         and G.canon({k:started[k] for k in _FACTS.split()})==G.canon(issue['evidence'][0]['input']['observation']),
         'wrong durable start receipt or process identity')
    receipt_scope(m,started,'live',KIND,REVIEW,REVIEW+'-1')
    review = ATV.signed(m,record,REVIEW,REVIEW+'-1','reviewer')
    need(review==m.verdict(i,REVIEW) and PA._signed_time(issue)<=PA._signed_time(review)<=G.iso(now)[:19]+'Z',
         'outdated independent start review')
    PA._distinct(review,issue)
    PA._distinct(review,m.d['source'])
    need(callable(getattr(v,'verify_started',None)) and v.verify_started(m,a,b,started) is True,
         'independent isolated process verification refused')


def _snapshot(m,project,selected,guards,o,*,published):
    from studio import manifest as MF, signer as SG, character_code_guards as CG, role_output as RO
    from finish import production_cels as CEL
    need(type(m) is MF.Manifest and m.trust==SG.PINNED.resolve()
         and RO.declared_output(project,o['id'],KIND)==o,'foreign start manifest or declaration')
    stamp = SG.stamp(m.trust)
    st, = [s for s in project['stages'] if s.get('makes')==[o]]
    validate_stage(st)
    need(list(selected)==st['inputs'],'wrong start parents')
    worker = CG._worker(st)
    edges = {o['id']:(KIND,worker,selected,set(),{})}
    scan,pins,required = CG._scripts(edges,{})
    need(guards and len(guards)==len(set(guards)) and set(guards)==required[worker],
         'wrong start implementation guards')
    CG._match(m.d['artifacts'],m.root,edges if published else {},pins,required)
    CEL.approved(None,m,guards)
    result = _issued(m,project,st,published=published)
    scan.verify()
    need(SG.stamp(m.trust)==stamp and m.source_ok()
         and MF.Manifest(m.path,m.project,trust=SG.PINNED).d==m.d,
         'source, trust or start evidence changed during replay')
    return result


def _readback(m,project,i):
    from finish import production_cels as CEL
    from studio import role_output as RO
    a = m.d['artifacts'][i]
    o = RO.declared_output(project,i,KIND)
    return _snapshot(m,project,CEL.selected(a),CEL.guarded(a),o,published=True)[1]


def verified(m,project,i):
    """Consumers additionally require the actual current machine verdict."""
    from finish import production_cels as CEL
    started = _readback(m,project,i)
    CEL.approved(None,m,[i])
    _witness(m,i,GATE,RULES,'PST-01')
    return started


def _receipt(o,h,issued,selected,guards):
    return dict(format=RULES,mode=MODE,output=dict(o,sha256=h),issuance_sha256=issued,
                selected=selected,guards=sorted(guards,key=lambda x:x['id']),may_launch=False,
                provider_invoked=False,provider_authorized=False,production_release=False)


def receipt_matches(st,proof,files,inputs,guards):
    from studio import provider_attestation as PA, provider_readiness_stage as RD
    from finish import art_execution as AE
    try:
        validate_stage(st)
        o, = st['makes']
        h = files[o['path']]['sha256']
        issued = proof['issuance_sha256']
        pins = inputs+guards
        by = {x['id']:x for x in inputs}
        selected = [by[i] for i in st['inputs']]
        return (set(files)=={o['path']} and G.hash_ok(h) and G.hash_ok(issued)
                and len(selected)==len(inputs) and [x['kind'] for x in selected]==[AE.KIND,RD.EXECUTOR]
                and 'src:'+WORKER in {x['id'] for x in guards}
                and len({x['id'] for x in pins})==len(pins)
                and all(x['kind']=='code' and x['id'].startswith('src:') for x in guards)
                and all(set(x)==set(PA.PIN) and G.integer(x['version'],1)
                        and G.hash_ok(x['fp']) and G.hash_ok(x['sha256']) for x in pins)
                and G.canon(proof)==G.canon(_receipt(o,h,issued,selected,guards)))
    except (AttributeError,KeyError,TypeError,IndexError,ValueError):
        return False


def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    """Publish the observation only. No journal write or launch capability."""
    need(mode==MODE and Path(root)==ROOT and type(code_only) is bool,'wrong start coordinator')
    st, = [s for s in project['stages'] if s.get('makes')==[declared]]
    validate_stage(st)
    need(list(selected)==st['inputs'],'wrong start parents')
    if code_only:
        need(output is None,'preview cannot publish process evidence')
        return dict(mode=MODE,may_launch=False,provider_invoked=False,provider_authorized=False,
                    production_release=False)
    from finish import production_cel_worker as CW, production_cels as CEL
    from motion import worker as W
    def current():
        value,_ = _snapshot(m,project,selected,guards,declared,published=False)
        return G.canon(value),value['issuance_sha256']
    raw,issued = current()
    tmp = CW.attempt_folder(m,output)
    W.atomic_output(tmp,{declared['path']:raw})
    f = tmp/declared['path']
    try:
        need(f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw)
             and f.read_bytes()==raw and current()==(raw,issued),'process evidence changed during staging')
    except (Exception,SystemExit):
        if f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw) and f.read_bytes()==raw:
            f.unlink()
        raise
    a = m.d['artifacts']
    return _receipt(declared,G.sha(raw),issued,[CEL.pin(a[i]) for i in selected],[CEL.pin(a[i]) for i in guards])


def gate(c):
    a = c.m.d['artifacts'].get(c.id,{})
    try:
        need(Path(c.root)==ROOT and c.m.file(c.id)==Path(c.file),'foreign process proof')
        _readback(c.m,c.project,c.id)
        verdict,why = 'PASS','Exact reviewed process receipt, live enrollment and durable STARTED agree.'
    except (Exception,SystemExit):
        verdict,why = 'FAIL','Missing or changed start, independent witness, executor, journal or receipt.'
    return [dict(rule='PST-01',verdict=verdict,entity=c.id,unit='artifact',shot='all',frames=None,
                 units=[c.id] if verdict=='PASS' else [],missing_units=[] if verdict=='PASS' else [c.id],
                 observed=why,expected='An independently reviewed process receipt for the recorded isolated launch',
                 evidence=dict(kind='measured',source='Replay of enrollment, observed identity and durable STARTED',
                               checker=WORKER,checker_version=RULES,artifact=c.id,version=a.get('version'),
                               fingerprint=a.get('fp'),sha256=a.get('sha256')))]


REGISTRY = [dict(id='PST-01',family=MODE,department='studio',severity='blocking',
                 purpose='Require an independently verified isolated process for the exact reservation',
                 applies_to=['studio'],checker=WORKER+':gate',unit='artifact',
                 inputs=['art-execution-authorization','provider-executor-attestation',KIND],
                 tolerance='exact',tolerance_source='Observed isolated process, durable STARTED and exact reviewed receipt',
                 controls=[],no_control_reason='Actual launch, isolation, journal and independent evidence required.',
                 faults=['provider_start_requests:test_wrong_inputs','provider_start_requests:test_no_witness',
                         'provider_start_requests:test_begin_alone_is_not_started',
                         'provider_start_requests:test_wrong_receipt'])]
