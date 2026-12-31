"""RETURNED ART: the receipt of what a provider handed back, and its verifier.

A RECEIPT PROVES DELIVERY, NOT CORRECTNESS. It says: these exact files (bytes, sha256, size, alpha channel) came back for this exact
request and these exact jobs, from this provider and version, in this wall time, at this declared cost. It says nothing about what is
in the pictures. Every returned cel is NEEDS REVIEW until independent picture checks and observation pass (character/assembly.py on
parts-2 evidence, an independent observer, the owner's look). No field of a receipt can set PASS on anatomy, identity, pose, side,
seams or likeness: the form has no such field, an extra field is refused, and any review state other than NEEDS REVIEW is refused.
The best verdict this module ever returns is NEEDS REVIEW.

Nothing here calls a provider, and nothing here writes: files are only read, and the next ledger and the audit entry are returned.

RECEIPT  art-receipt-1
  {format, version, request_sha256, idempotency_key, attempt, job_set:{id,kind,version,fp,sha256},
   provider:{id, model, version, adapter}, wall:{start_ns, end_ns, elapsed_ns},
   cost:{currency:"USD", declared_micro:int|null, basis:"declared-by-provider-unverified"},
   files:[{job, path, bytes, sha256, width, height, channels, alpha:{channel:bool, painted_pixels, clear_pixels}}],
   review:{job: "NEEDS REVIEW"}, proves:"DELIVERY_ONLY", statement, fixture:bool}
Its sha256 over canonical JSON is the receipt id. The declared cost is what the provider said, not a measured charge: the charge
ledger of studio/provider_guard.py and studio/accounting.py is settled elsewhere, from the provider's own account.

accept() REFUSES, each with its own code:
  JOB_NOT_REQUESTED    a file for a job the request did not ask for        JOB_MISSING        a requested job with no file
  DUPLICATE_DELIVERY   a job or a path twice, or a second delivery          REQUEST_CHANGED    the request is not the one dispatched
  STALE_APPROVAL       design, art authorisation, source or inputs moved    COST_OVER_CEILING  declared cost above the ceiling
  COST_UNKNOWN         no declared cost (unknown is not zero)               WRONG_SIZE         not the job's canvas
  NO_ALPHA / NOT_PNG   not an 8-bit RGBA PNG                                REPLAY             an old receipt, or one for a closed attempt
  FILE_CHANGED         the bytes are not the ones the receipt recorded      UNSAFE_PATH        symlink, absolute path, or outside the folder
  PASS_FORBIDDEN       the receipt tries to say more than NEEDS REVIEW      PROVIDER_CHANGED, WALL_TIME, NOT_DISPATCHED, BAD_SCHEMA, LEDGER
still_bound() answers later whether the files are still the ones received (a file swapped after receipt)."""
import os, re, stat, sys
from pathlib import Path, PurePosixPath
import numpy as np
import cv2
ROOT = Path(__file__).resolve().parents[1]
for _d in (ROOT, ROOT / 'studio', ROOT / 'finish'):
    if str(_d) not in sys.path: sys.path.insert(0, str(_d))
from finish import art_dispatch as AD
from finish.art_dispatch import Refused, need, digest, whole, ident
import hashlib

VERSION = RULES = 'art-receipt-1'
RECEIPT = 'art-receipt-1'
MAX_BYTES = 32 * 1024 * 1024
PATH = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,99}(/[A-Za-z0-9][A-Za-z0-9_.-]{0,99}){0,7}\Z')
NOT_JUDGED = ('anatomy', 'identity', 'pose', 'side', 'seams', 'likeness')
STATEMENT = ('This receipt proves delivery only: which bytes came back for which job of which request. It does not prove that any picture is correct. '
             'Every returned cel is NEEDS REVIEW until independent picture checks and observation pass. A receipt can never set PASS on ' + ', '.join(NOT_JUDGED) + '.')
FIELDS = {'format', 'version', 'request_sha256', 'idempotency_key', 'attempt', 'job_set', 'provider', 'wall', 'cost', 'files', 'review', 'proves', 'statement', 'fixture'}
FILE_FIELDS = {'job', 'path', 'bytes', 'sha256', 'width', 'height', 'channels', 'alpha'}
OUTCOME = {'COST_OVER_CEILING': 'cost-over-ceiling', 'COST_UNKNOWN': 'cost-over-ceiling', 'STALE_APPROVAL': 'stale-approval', 'REPLAY': 'replay', 'DUPLICATE_DELIVERY': 'replay', 'REQUEST_CHANGED': 'refused',
           'PASS_FORBIDDEN': 'refused', 'PROVIDER_CHANGED': 'refused', 'NOT_DISPATCHED': 'refused', 'LEDGER': 'refused', 'BAD_SCHEMA': 'refused', 'UNSAFE_PATH': 'refused'}


def read_safely(base, rel):
    """the bytes of one returned file. The folder is given as a real absolute path; the name is relative, plain, stays inside it,
    and no part of the way to it is a symbolic link. Raises Refused."""
    need(isinstance(rel, str) and PATH.fullmatch(rel) is not None and '..' not in PurePosixPath(rel).parts, 'UNSAFE_PATH', f'{rel!r} is not a plain relative file name inside the delivery folder')
    base = Path(base); need(base.is_absolute() and os.path.realpath(base) == os.path.abspath(base) and base.is_dir(), 'UNSAFE_PATH', 'the delivery folder must be a real absolute folder, not reached through a link')
    p = base; st = None
    for part in PurePosixPath(rel).parts:
        p = p / part
        try: st = os.lstat(p)
        except OSError: raise Refused('FILE_MISSING', f'{rel} is not in the delivery folder')
        need(not stat.S_ISLNK(st.st_mode), 'UNSAFE_PATH', f'{rel}: {part} is a symbolic link')
    need(stat.S_ISREG(st.st_mode), 'UNSAFE_PATH', f'{rel} is not a regular file'); need(st.st_size <= MAX_BYTES, 'UNSAFE_PATH', f'{rel} is larger than a cel may be')
    try: fd = os.open(p, os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0))
    except OSError: raise Refused('UNSAFE_PATH', f'{rel} could not be opened without following a link')
    with os.fdopen(fd, 'rb') as f: b = f.read(MAX_BYTES + 1)
    need(len(b) <= MAX_BYTES, 'UNSAFE_PATH', f'{rel} is larger than a cel may be')
    return b


def measure(base, rel):
    """what one returned file IS: exact bytes and hash, the size its PNG header states and the decoded picture has, whether it has an alpha channel"""
    b = read_safely(base, rel)
    need(len(b) >= 24 and b[:8] == b'\x89PNG\r\n\x1a\n' and b[12:16] == b'IHDR', 'NOT_PNG', f'{rel} is not a PNG file')
    w, h = int.from_bytes(b[16:20], 'big'), int.from_bytes(b[20:24], 'big')
    a = cv2.imdecode(np.frombuffer(b, np.uint8), cv2.IMREAD_UNCHANGED)
    need(a is not None and a.dtype == np.uint8 and a.shape[:2] == (h, w), 'NOT_PNG', f'{rel} does not decode as the 8-bit picture its header states')
    ch = 1 if a.ndim == 2 else int(a.shape[2]); painted = int(np.count_nonzero(a[:, :, 3])) if ch == 4 else None
    return dict(path=rel, bytes=len(b), sha256=hashlib.sha256(b).hexdigest(), width=w, height=h, channels=ch,
                alpha=dict(channel=ch == 4, painted_pixels=painted, clear_pixels=(w * h - painted) if ch == 4 else None))


def make(request, request_sha256, delivery_dir, files, *, provider, wall_start_ns, wall_end_ns, declared_cost_micro):
    """Write down what came back. files: [{job, path}] as the provider named them. It records what is there and judges nothing;
    accept() judges. Only an unsafe or unreadable file stops it."""
    need(type(files) is list and all(type(f) is dict and set(f) == {'job', 'path'} for f in files), 'BAD_SCHEMA', 'returned files are listed as {job, path}')
    rows = [dict(job=f['job'], **measure(delivery_dir, f['path'])) for f in files]
    return dict(format=RECEIPT, version=VERSION, request_sha256=request_sha256, idempotency_key=request['idempotency_key'], attempt=request['attempt'], job_set=request['job_set'],
                provider={k: provider.get(k) for k in ('id', 'model', 'version', 'adapter')},
                wall=dict(start_ns=wall_start_ns, end_ns=wall_end_ns, elapsed_ns=wall_end_ns - wall_start_ns if whole(wall_start_ns) and whole(wall_end_ns) else None),
                cost=dict(currency='USD', declared_micro=declared_cost_micro, basis='declared-by-provider-unverified'),
                files=rows, review={f['job']: 'NEEDS REVIEW' for f in files}, proves='DELIVERY_ONLY', statement=STATEMENT, fixture=bool(request.get('fixture')))


def still_bound(receipt, delivery_dir):
    """reasons why the files in the folder are no longer the ones this receipt recorded. Empty: they are, byte for byte."""
    R = []
    for f in receipt.get('files') or []:
        try:
            now = measure(delivery_dir, f.get('path'))
            if dict(job=f.get('job'), **now) != f: R.append(dict(code='FILE_CHANGED', detail=f"{f.get('path')}: the file is not the one received (sha256 now {now['sha256'][:12]}, received {str(f.get('sha256'))[:12]})"))
        except Refused as x: R.append(dict(code=x.code if x.code in ('UNSAFE_PATH',) else 'FILE_CHANGED', detail=str(x)))
    return R


def finding(rule, verdict, entity, observed, units, kind, receipt_sha256):
    done = verdict == 'PASS'
    return dict(rule=rule, verdict=verdict, shot='all', frames=None, entity=entity, unit='job', units=units if done else [], missing=[] if done else units,
                expected=next(r['purpose'] for r in REGISTRY if r['id'] == rule), observed=observed,
                evidence=dict(kind=kind, artifact=entity, sha256=receipt_sha256, checker='finish/art_receipt.py', checker_version=VERSION,
                              source='the returned bytes read again from the delivery folder, the request and the ledger' if kind == 'measured' else 'nothing looked at the pictures'))


def verdict_of(F):
    """FAIL or NEEDS REVIEW. Never PASS: a delivery is not a judged picture."""
    return 'FAIL' if not F or any(f['verdict'] == 'FAIL' for f in F) else 'NEEDS REVIEW'


def accept(receipt, request, request_sha256, delivery_dir, ledger, ledger_head, *, m, job_set_id, root, project, who, run_id, now_ns):
    """Judge a receipt against the request it claims, the files on disk, the ledger and the approvals AS THEY STAND NOW.
    request_sha256 is the caller's own pin of the request that was dispatched. Returns status RECEIVED_NEEDS_REVIEW with the next
    ledger and an audit entry, or REFUSED with every reason and the ledger untouched."""
    out = dict(format='art-receipt-result-1', version=VERSION, status='REFUSED', reasons=[], findings=[], verdict='FAIL', receipt_sha256=None, ledger=ledger, ledger_head=ledger_head, audit=[],
               suggested_outcome=None, review={}, provider_invoked=False)
    R = out['reasons']; add = lambda code, detail: R.append(dict(code=code, detail=str(detail)[:300])); rid = None
    try:
        need(ident(who) and ident(run_id) and whole(now_ns), 'BAD_CALL', 'who acts, the run id and a whole UTC clock are required')
        name = m.d.get('project', ''); AD.check_ledger(ledger, name, ledger_head)
        need(type(receipt) is dict and set(receipt) == FIELDS and receipt['format'] == RECEIPT and receipt['version'] == VERSION, 'BAD_SCHEMA', 'not an art-receipt-1 with exactly its fields: nothing can be said beside the form')
        need(type(request) is dict and request.get('format') == AD.REQUEST and type(request.get('jobs')) is list, 'REQUEST_CHANGED', 'the request is not a dispatch request')
        need(type(receipt['files']) is list and all(type(f) is dict and set(f) == FILE_FIELDS and type(f['alpha']) is dict for f in receipt['files']) and type(receipt['review']) is dict
             and type(receipt['wall']) is dict and type(receipt['cost']) is dict and type(receipt['provider']) is dict, 'BAD_SCHEMA', 'the parts of the receipt are not in their form')
        rid = digest(receipt); out['receipt_sha256'] = rid
        # a receipt says delivery and nothing else
        if receipt['proves'] != 'DELIVERY_ONLY' or receipt['statement'] != STATEMENT or any(v != 'NEEDS REVIEW' for v in receipt['review'].values()):
            add('PASS_FORBIDDEN', 'a receipt proves delivery only: every returned cel is NEEDS REVIEW and no receipt may say otherwise')
        # the request is the one that was dispatched
        key, n = request.get('idempotency_key'), request.get('attempt')
        if digest(request) != request_sha256 or receipt['request_sha256'] != request_sha256 or (receipt['idempotency_key'], receipt['attempt'], receipt['job_set']) != (key, n, request.get('job_set')):
            add('REQUEST_CHANGED', 'the request shown is not the request that was pinned at dispatch, or the receipt is for another one')
        H = AD.history(ledger, key); row = H.get(n, {}); d = row.get('dispatched')
        if not d or d['request_sha256'] != request_sha256: add('NOT_DISPATCHED' if not d else 'REQUEST_CHANGED', 'the ledger holds no dispatch of this exact request and attempt')
        if any(r['kind'] == 'received' and r['receipt_sha256'] == rid for r in ledger['rows']): add('REPLAY', 'this very receipt was received before')
        elif any('received' in h for h in H.values()): add('DUPLICATE_DELIVERY', 'this work was already delivered and received; a second delivery is not taken')
        if H and (n != max(H) or 'failed' in row): add('REPLAY', f'attempt {n} is closed or was followed by a later attempt: an old receipt is not taken')
        # the files: exactly the jobs asked for, once each, and the bytes on disk are the bytes recorded
        jobs = {j['id']: j for j in request['jobs']}; seen = set(); paths = set()
        for f in receipt['files']:
            j = f['job']
            if j in seen or f['path'] in paths: add('DUPLICATE_DELIVERY', f"{f['path']}: job or file delivered twice in one receipt")
            seen.add(j); paths.add(f['path'])
            if j not in jobs: add('JOB_NOT_REQUESTED', f"{f['path']} is for job {str(j)[:16]}, which this request did not ask for"); continue
            if receipt['review'].get(j) != 'NEEDS REVIEW': add('PASS_FORBIDDEN', f'job {j[:16]} carries no NEEDS REVIEW state')
            try:
                now = measure(delivery_dir, f['path'])
                if dict(job=j, **now) != f: add('FILE_CHANGED', f"{f['path']}: the file in the folder is not the one the receipt recorded")
                if [now['width'], now['height']] != jobs[j]['canvas']: add('WRONG_SIZE', f"{f['path']} is {now['width']}x{now['height']}; the job's canvas is {jobs[j]['canvas'][0]}x{jobs[j]['canvas'][1]}")
                if not now['alpha']['channel']: add('NO_ALPHA', f"{f['path']} has {now['channels']} channels and no alpha: a cel is RGBA")
            except Refused as x: add(x.code, x)
        for j in sorted(set(jobs) - seen): add('JOB_MISSING', f'requested job {j[:16]} has no returned file')
        if set(receipt['review']) != seen: add('PASS_FORBIDDEN' if set(receipt['review']) - seen else 'BAD_SCHEMA', 'the review states are not exactly one per returned job')
        # who, how long, how much
        if receipt['provider'] != {k: request['provider'].get(k) for k in ('id', 'model', 'version', 'adapter')}: add('PROVIDER_CHANGED', 'the provider, model, version or adapter is not the one the request was made for')
        w = receipt['wall']
        if not (set(w) == {'start_ns', 'end_ns', 'elapsed_ns'} and whole(w['start_ns']) and whole(w['end_ns']) and w['start_ns'] < w['end_ns'] <= now_ns and w['elapsed_ns'] == w['end_ns'] - w['start_ns'] and (not d or w['start_ns'] >= d['time_ns'])):
            add('WALL_TIME', 'the wall time must start at or after the dispatch, end after it starts and not lie in the future')
        c = receipt['cost']; top = (request.get('cost') or {}).get('ceiling_micro')
        if set(c) != {'currency', 'declared_micro', 'basis'} or c['currency'] != 'USD' or c['basis'] != 'declared-by-provider-unverified': add('BAD_SCHEMA', 'the cost is declared in whole micro USD, marked as declared and unverified')
        elif not whole(c['declared_micro']): add('COST_UNKNOWN', 'no whole declared cost: unknown is not zero')
        elif not whole(top) or c['declared_micro'] > top: add('COST_OVER_CEILING', f"declared cost {c['declared_micro']} micro USD is above the ceiling {top}")
        # the approvals and inputs still stand, now
        P = request['provider']; want = dict(provider=P.get('id'), model=P.get('model'), version=P.get('version'), adapter=P.get('adapter'), scope_sha256=P.get('scope_sha256'), ceiling_micro=top, attempt=n)
        stale, F = AD.standing(m, job_set_id, root, project, sorted(jobs), want)
        for s in stale: add('STALE_APPROVAL', f"{s['code']}: {s['detail']}")
        if not stale:
            if (F['job_set'], F['closure_sha256']) != (request.get('job_set'), request.get('closure_sha256')): add('STALE_APPROVAL', 'the job set or something it was made from has moved on since the request')
            elif {j['id']: digest(j) for j in F['jobs']} != {j['id']: j['job_sha256'] for j in request['jobs']}: add('REQUEST_CHANGED', 'the jobs in the request are not the jobs the record gives')
    except Refused as x: add(x.code, x)
    except (Exception, SystemExit) as x: add('INVALID', f'{type(x).__name__}: {x}')
    entity = job_set_id if isinstance(job_set_id, str) else 'receipt'; units = sorted({f.get('job') for f in receipt.get('files', []) if type(f) is dict and isinstance(f.get('job'), str)}) if type(receipt) is dict and type(receipt.get('files')) is list else []
    if R:
        codes = [r['code'] for r in R]; out['suggested_outcome'] = next((OUTCOME[c] for c in codes if c in OUTCOME), 'delivery-rejected')
        out['findings'] = [finding('ARC-01', 'FAIL', entity, '; '.join(f"{r['code']}: {r['detail']}" for r in R)[:600], units or [entity], 'measured', rid)]
        out['verdict'] = verdict_of(out['findings']); return out
    new = AD._append(ledger, kind='received', key=key, attempt=n, request_sha256=request_sha256, receipt_sha256=rid, outcome='received-needs-review', adapter=request['provider']['adapter'], time_ns=now_ns, who=who, run_id=run_id)
    out['findings'] = [finding('ARC-01', 'PASS', entity, f'{len(units)} returned files are the recorded bytes, each for a requested job of the dispatched request, at its canvas size, with an alpha channel', units, 'measured', rid)] + \
                      [finding('ARC-05', 'NEEDS REVIEW', entity, f'job {j[:16]}: delivered, not judged. ' + ', '.join(NOT_JUDGED) + ' were not looked at by anything', [j], 'declared', rid) for j in units]
    out.update(status='RECEIVED_NEEDS_REVIEW', verdict=verdict_of(out['findings']), review={j: 'NEEDS REVIEW' for j in units}, ledger=new, ledger_head=new['head'],
               audit=[AD.audit('art-receipt-accepted', who, run_id, now_ns, ledger, new, dict(key=key, attempt=n, request_sha256=request_sha256, receipt_sha256=rid, files=len(units), declared_micro=receipt['cost']['declared_micro']))])
    return out


def _r(id, purpose, inputs, tolerance, controls, faults):
    return dict(id=id, family='art-receipt', purpose=purpose, applies_to=['studio'], inputs=inputs, unit='job', tolerance=tolerance, tolerance_source='exact bytes, the pinned request and the hash-chained ledger', department='drawing', severity='blocking',
                controls=['c4_art_dispatch:' + c for c in controls], faults=['c4_art_dispatch:' + f for f in faults], checker='finish/art_receipt.py:accept')


REGISTRY = [
    _r('ARC-01', 'the returned files are the recorded bytes, one for each requested job and no other, path-safe, at the canvas size, with an alpha channel', ['art-receipt-1', 'art-dispatch-request-1', 'returned PNG files'], 'exact',
       ['test_r01_control'], ['test_r02_job_not_requested', 'test_r03_missing_job', 'test_r09_wrong_size_and_no_alpha', 'test_r11_file_swapped', 'test_r12_unsafe_paths']),
    _r('ARC-02', 'the request is the one dispatched and the approvals and inputs behind it still stand when the work comes back', ['art-dispatch-request-1', 'art-dispatch-ledger-1', 'manifest'], 'exact',
       ['test_r01_control'], ['test_r05_changed_request', 'test_r06_stale_approval']),
    _r('ARC-03', 'provider, version, wall time and a declared cost no higher than the ceiling', ['art-receipt-1', 'art-dispatch-request-1'], 'exact, whole micro USD',
       ['test_r01_control'], ['test_r07_cost', 'test_r08_provider_and_time']),
    _r('ARC-04', 'a delivery is taken once: no duplicate, no replay of an old receipt', ['art-receipt-1', 'art-dispatch-ledger-1'], 'exact',
       ['test_r01_control'], ['test_r04_duplicate_delivery', 'test_r10_replay']),
    dict(_r('ARC-05', 'a receipt proves delivery, not correctness: every returned cel is NEEDS REVIEW and no receipt sets PASS on anatomy, identity or pose', ['art-receipt-1'], 'not measured here',
       ['test_r01_control'], ['test_r13_pass_forbidden']), applies_to=['asset', 'body-part', 'frame'], tolerance_source='independent picture checks and observation are required'),
]
