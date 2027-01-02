"""Production work-order and actual cel delivery lifecycle, code/data only.

A diagnostic job/cel is NEVER a production ancestor. A production work order
is independently built from approved, freshly witnessed selected and guarded
upstream inputs. Dispatch has a separate owner authorization; delivery needs
actual durable terminal/charge evidence and an enrolled independent adapter
verifier, which is NOT built/enrolled here. Neither delivery nor alpha geometry
is artistic approval. No provider, render or image writer in this module.
"""
import sys,hashlib
from pathlib import Path
import numpy as np
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'finish')]
from manifest import Manifest,dependency_refs,guard,Blocked
from assets import pack_gate as PG
from finish import cel_on_record as CEL,cel_visual_review as CVR,cel_join_qc as CJ,art_dispatch as AD
RULES='production-cels-12'
JOB_KIND='production-cel-job-set';JOB_FORMAT='production-cel-jobs-1'
DELIVERY_KIND='production-cel-delivery';DELIVERY_FORMAT='production-cel-delivery-1'
RAW_KIND='production-art-raw';CEL_KIND='production-cel';RETURN_KIND='production-cel-return-set';RETURN_FORMAT='production-cel-returns-1'
AUTH_FORMAT='art-execution-authorization-1'
RECEIPT_EVIDENCE='provider-terminal-delivery-evidence-1';CHARGE_EVIDENCE='provider-terminal-charge-evidence-1'
MAX_JOIN=150000
class Invalid(ValueError):pass
class Hold(Invalid):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)
def pin(a):return CEL.pin(a)
def digest(x):return CEL.digest(x)
def same(a,b):return CEL.same(a,b)
def keys(d,fields,label):
    need(isinstance(d,dict) and set(d)==set(fields.split()),label+' fields invalid')
def hx(v):return isinstance(v,str) and AD.HEX.fullmatch(v) is not None
def selected(a):return [x['id'] for x in a['parents']]
def guarded(a):return [x['id'] for x in a.get('guard_parents',[])]
def noncode(a,rec):return [i for i in selected(a) if rec[i][1]['kind']!='code']
def exact(m,c,i):
    return PG._closure(m,i,PG._declared(c))
def approved(c,m,ids):
    # Full live signed source and every selected + guard-only ancestor, all
    # current in-process machine witnesses; no self-authored PASS or callback.
    from policy import POLICY
    from gateset import witness
    need(ids,'approved input scope is empty')
    try:guard(m,ids,POLICY,'release',witness(m))
    except Blocked as e:raise Hold('upstream production approval/verification blocked: '+str(e)[:220])
def closure_digest(m,i):
    ids=sorted({i}|m._all_upstream(i));a=m.d['artifacts']
    return AD.digest([[j,a[j]['version'],a[j]['fp'],a[j]['sha256']] for j in ids])

def recipe(numeric,selected_pins,guard_pins):
    """Pure structural envelope of freshly derived numeric recipes. This
    function does not authorize production and accepts no prior job artifact."""
    need(numeric['format']==CEL.JOBS and numeric['version']==CEL.RULES,'wrong canonical numeric recipe')
    need(numeric.get('authority')=='DIAGNOSTIC_NUMERIC_GUIDE_ONLY' and numeric.get('provider_authorized') is False,'unexpected numeric recipe authority')
    ids=[x['id'] for x in selected_pins+guard_pins];need(len(ids)==len(set(ids)),'duplicate selected/guard input')
    need(not any(x['kind'] in ('cel-job-set','cel-candidate','cel-return-set') for x in selected_pins+guard_pins),'diagnostic art ancestry cannot become production')
    jobs=numeric['jobs'];need(isinstance(jobs,list) and jobs and len(jobs)<=CEL.MAX_JOBS and len({x['id'] for x in jobs})==len(jobs),'invalid numeric job roster')
    for j in jobs:
        need(j['id']==digest({k:v for k,v in j.items() if k not in ('id','uses')}),'numeric job ID invalid')
    return dict(format=JOB_FORMAT,version=RULES,authority='APPROVED_INPUT_WORK_ORDER_ONLY',
        provider_authorized=False,art_approved=False,production_release=False,
        inputs=numeric['inputs'],shots=numeric['shots'],painter_model=numeric['painter_model'],packs=numeric['packs'],
        jobs=jobs,selected_inputs=sorted(selected_pins,key=lambda x:x['id']),guard_inputs=sorted(guard_pins,key=lambda x:x['id']),
        numeric_recipe_sha256=digest(numeric))

def numeric_view(jobset):
    """For downstream canonical geometry code only: reconstruct the numeric
    recipe fields, not a registered diagnostic artifact or authority transfer."""
    need(jobset['format']==JOB_FORMAT and jobset['version']==RULES,'wrong production work order')
    n=dict(format=CEL.JOBS,version=CEL.RULES,inputs=jobset['inputs'],shots=jobset['shots'],painter_model=jobset['painter_model'],
        packs=jobset['packs'],jobs=jobset['jobs'],authority='DIAGNOSTIC_NUMERIC_GUIDE_ONLY',production_eligible=False,provider_authorized=False,
        limitations=['native motion/camera artistic and physical approval not asserted','source shot reference and unseen material must be independently reviewed','legacy whole-actor art_worker request is not a native part-cel adapter'])
    need(digest(n)==jobset['numeric_recipe_sha256'],'numeric view differs from exact derived recipe')
    return n

def _derive(c,m,rec,a):
    deps=[x['id'] for x in dependency_refs(a)]
    # Require actual non-draft ancestry, even when the policy classifies
    # a file as raw or guard-only. Never re-register a draft under another ID.
    need(all(not rec[i][1].get('draft') and rec[i][1]['kind'] not in ('cel-job-set','cel-candidate','cel-return-set') for i in rec if i!=c.id),'draft or diagnostic cel ancestor')
    approved(c,m,deps)
    # Source/design owner approval does not constitute independent visual
    # pack review. Enforce the same exact current pack authority used by the
    # render request *before* a drawing work order can be derived or signed
    # for dispatch. standing() replays make_jobs() before any reservation.
    from render import request as RQ
    from policy import POLICY
    packs=CEL.direct(a,rec,'asset-pack')
    wait(packs and len(set(packs))==len(packs),'exact selected production source asset pack(s) required')
    for i in packs:
        errors=RQ.pack_authority(m,POLICY,i)
        wait(not errors,'current independent source pack review blocked: '+'; '.join(errors)[:320])
    from motion import preview_technical as PVT
    PVT.require_drawing_guard(c,m,rec,a)
    # CEL.derive accepts exactly its numeric selected roles; code and
    # independent source/world/guide proof belong to the guarded scope, not
    # a fake source role. Selected non-code inputs must be consumed exactly.
    numeric_parents=[r for r in a['parents'] if rec[r['id']][1]['kind']!='code']
    numeric=CEL.derive(c,m,rec,dict(parents=numeric_parents))
    return recipe(numeric,[pin(rec[i][1]) for i in selected(a)],[pin(rec[i][1]) for i in guarded(a)])

def prepare(m,parent_ids,root,project,guard_parent_ids=()):
    """In-process trusted coordinator, no stub or file mutation."""
    from gateset import Ctx
    live=Manifest(m.path,project=m.project,trust=m.trust)
    c=Ctx(root,project,live.path,m=live,id=None);parents=list(parent_ids);guards=list(guard_parent_ids)
    need(parents and len(set(parents+guards))==len(parents+guards),'invalid production input scope')
    rec={}
    for i in parents+guards:rec.update(exact(live,c,i))
    need(all(m.d['artifacts'].get(i)==a for i,(_,a) in rec.items()),'stale manifest snapshot')
    # Synthetic record-like refs only to read the already registered immutable
    # inputs. They are never written as a job-set or used as authority.
    refs=lambda ids:[{k:rec[i][1][k] for k in ('id','version','fp','sha256')} for i in ids]
    out=_derive(c,live,rec,dict(parents=refs(parents),guard_parents=refs(guards)))
    again=Manifest(m.path,project=m.project,trust=m.trust);re={}
    for i in parents+guards:re.update(exact(again,c,i))
    need(re==rec and again.source_ok(),'source/input changed during production work order preparation')
    return out

def make_jobs(c):
    m,rec,a=CEL.parent_scope(c,JOB_KIND)
    need(a.get('draft') is False,'production work order cannot be a draft')
    out=_derive(c,m,rec,a);CEL.unchanged(c,m,rec)
    return out

def dispatch_policy(policy):
    """Conditional owner signing is enforced inside the real job-set gate.
    Legacy/design-art dispatch keeps its existing independent static gate."""
    return policy['gates'].get(JOB_KIND,{}).get('cel-jobs')==RULES and AD.AUTH_GATE not in policy['gates'].get(JOB_KIND,{}) and policy['human'].get(AD.AUTH_GATE)=='owner'

def dispatch_scope(m,a,d):
    from finish import cel_independent_observer as IO
    from studio.art_terminal_verifier import signed
    jobs=d['jobs'];need(jobs and len({j['id'] for j in jobs})==len(jobs),'complete exact current paint/blank job roster required')
    paint={j['id'] for j in jobs if j['disposition']=='PAINT_CANDIDATE'}
    for j in jobs:
        if j['id'] not in paint:IO.blank_scope(j)
        else:need(j['state'] in ('visible','partial','occluded'),'unknown or transparent state cannot authorize paint')
    if not paint:return None # no provider dispatch can be signed or reserved
    v=signed(m,a,AD.AUTH_GATE,AD.AUTH_RULES,'owner')
    need(m.source_ok(),'current exact source owner authorization required')
    owner=m.d['source'];need((v['by'],v['key_id'])==(owner['by'],owner['key_id']),'paint dispatch must be signed by exact current source owner principal and key, not an alternate enrolled owner or alias')
    E=v['evidence'];s=E[0].get('scope') if len(E)==1 else None
    need(type(s) is dict and set(s)==set(AD.AUTH_SCOPE),'exact owner art dispatch scope missing')
    need(E==AD.authorization_evidence(**s),'signed owner art dispatch not canonical')
    need(set(s['jobs'])<=paint,'signed scope contains unknown or transparent jobs')
    model=CEL.read(m.file(d['painter_model']['id']));need((model['provider'],model['model'],model['version'],model['adapter'])==(s['provider'],s['model'],s['provider_version'],s['adapter']),'signed owner provider/model/adapter differs from exact paint job model')
    return v

def standing(m,job_set_id,root,project,job_ids,want=None):
    """Compatible exact production-only standing facts for the live executor."""
    from gateset import Ctx,witness_rows
    from policy import POLICY
    R=[]
    def refuse(code,why):R.append(dict(code=code,detail=str(why)[:280]))
    facts={}
    try:
        m=Manifest(m.path,project=m.project,trust=m.trust);a=m.d['artifacts'].get(job_set_id)
        need(a and a['kind']==JOB_KIND and a.get('draft') is False,'not a registered non-draft production job set')
        c=Ctx(root,project,m.file(job_set_id),m=m,id=job_set_id)
        d=make_jobs(c);need(same(d,CEL.read(c.file)),'production job set differs from independent re-derivation')
        records=exact(m,c,job_set_id);ids=sorted(records);A=m.d['artifacts']
        facts.update(job_set=pin(a),inputs=sorted((pin(A[i]) for i in selected(a)),key=lambda x:x['id']),
                     closure_sha256=closure_digest(m,job_set_id),closure_ids=ids,
                     guard_inputs=sorted((pin(A[i]) for i in guarded(a)),key=lambda x:x['id']),
                     records={i:AD.ref(A[i]) for i in ids})
        # Root live authorization requires fresh technical job witness and
        # exact signed owner dispatch decision. Neither creates art.
        rv=POLICY['gates'].get(JOB_KIND,{}).get('cel-jobs')
        rows=witness_rows(m,job_set_id,a['version'],a['fp'],'cel-jobs',rv) if rv else None
        wait(rows and not any(x['verdict']=='FAIL' for x in rows) and any(x['rule']=='CELR-01' and x['verdict']=='PASS' and x.get('evidence',{}).get('kind')=='measured' for x in rows),'fresh production work-order witness missing')
        need(dispatch_policy(POLICY),'exact conditional owner dispatch policy absent')
        approved(c,m,[job_set_id])
        v=dispatch_scope(m,a,d);need(v is not None,'no paint work exists; provider execution is not owed or authorized')
        wait(any(x['rule']=='PCR-06' and x['verdict']=='PASS' and x['evidence']['kind']=='measured' for x in rows),'current exact conditional owner dispatch witness missing')
        s=v['evidence'][0].get('scope');need(isinstance(s,dict) and set(s)==set(AD.AUTH_SCOPE),'owner scope invalid')
        # Canonical validation of all signed scope fields; exact selected units
        # must be drawable jobs, not transparent or other actors/frames.
        base=AD.authorization_evidence(**s)[0]['scope'];need(same(base,s),'signed authorization scope not canonical')
        by={j['id']:j for j in d['jobs']}
        need(all(j in by and by[j]['disposition']=='PAINT_CANDIDATE' for j in s['jobs']),'signed scope contains unknown/transparent job')
        ask=list(job_ids) if isinstance(job_ids,(list,tuple)) else []
        need(ask and len(ask)==len(set(ask)) and set(ask)<=set(s['jobs']),'requested jobs not exactly within owner scope')
        model=CEL.read(m.file(d['painter_model']['id']))
        need((model['provider'],model['model'],model['version'],model['adapter'])==(s['provider'],s['model'],s['provider_version'],s['adapter']),'signed provider/model/adapter differs from pinned job model')
        if want is not None:
            need((want['provider'],want['model'],want['version'],want['adapter'],want['scope_sha256'])==(s['provider'],s['model'],s['provider_version'],s['adapter'],s['scope_sha256']),'requested provider differs from signed scope')
            need(AD.whole(want['ceiling_micro']) and want['ceiling_micro']<=s['max_ceiling_micro'] and AD.whole(want['attempt'],1) and want['attempt']<=s['max_attempts'],'cost/retry ceiling exceeded')
        facts.update(jobs=[by[j] for j in sorted(ask)],model={k:model[k] for k in ('provider','model','version','adapter')},model_pin=d['painter_model'],
            hz=CEL.read(m.file(d['inputs']['motion']['id']))['hz'],
            design=[dict(pack=ref,rule=rule,units=len(next(x['units'] for x in PG.gate(Ctx(root,project,m.file(ref['id']),m=m,id=ref['id'])) if x['rule']==rule and x['verdict']=='PASS'))) for ref in d['packs'].values() for rule in ('PAC-01','PAC-02')],
            auth=dict(by=v['by'],key_id=v['key_id'],event=v['event'],time=v['time'],max_attempts=s['max_attempts'],max_ceiling_micro=s['max_ceiling_micro']),
            source={k:m.d['source'][k] for k in ('by','key_id','event')})
        CEL.unchanged(c,m,records);need(Manifest(m.path,project=m.project,trust=m.trust).source_ok(),'source permission changed')
    except Hold as e:refuse('UPSTREAM_BLOCKED',e)
    except (Exception,SystemExit) as e:refuse('ART_SCOPE',e)
    return R,facts

def auth_shape(x):
    # Cel consumers remain strict even though execution is shared.
    from finish.art_authority_shape import check
    try:return check(x,expected_kind=JOB_KIND)
    except ValueError as e:raise Invalid(str(e)) from e

def delivery_shape(d,x,jobset):
    """Strict prospective delivery contract. No delivery authority conferred."""
    keys(d,'format version job_set authorization authorization_sha256 attempt_id scope_sha256 reservation_event_sha256 terminal_event_sha256 store_head_sha256 terminal_evidence terminal_attestation settlement_attestation charge_evidence charged_micro files fixture art_approved','live delivery')
    need(d['format']==DELIVERY_FORMAT and d['version']==RULES and d['fixture'] is False and d['art_approved'] is False,'diagnostic/fixture/art-approved receipt forbidden')
    auth_shape(x);need(jobset.get('format')==JOB_FORMAT and jobset.get('version')==RULES,'wrong production job scope')
    need(d['job_set']==x['job_set'] and d['authorization_sha256']==x['authorization_sha256'] and d['attempt_id']==x['reservation']['attempt_id'] and d['scope_sha256']==x['scope_sha256'],'foreign authorization/attempt/scope')
    need(all(hx(d[k]) for k in ('reservation_event_sha256','terminal_event_sha256','store_head_sha256')) and d['reservation_event_sha256']!=d['terminal_event_sha256'] and d['store_head_sha256']==d['terminal_event_sha256'],'missing durable reservation/terminal events')
    need(AD.whole(d['charged_micro']) and d['charged_micro']<=x['reservation']['reserved_micro'],'actual charge missing/over ceiling')
    jobs={j['id']:j for j in jobset['jobs']}
    need(isinstance(d['files'],list) and d['files'] and {r.get('job') for r in d['files']}==set(x['jobs']) and len(d['files'])==len(x['jobs']),'delivery omitted/extra/duplicate job')
    seen=set()
    for r in d['files']:
        keys(r,'job raw canvas sha256 bytes','delivered raster')
        need(r['job'] in jobs and jobs[r['job']]['disposition']=='PAINT_CANDIDATE' and r['canvas']==jobs[r['job']]['canvas'],'wrong job/canvas or transparent provider job')
        need(isinstance(r['raw'],dict) and set(r['raw'])=={'id','kind','version','fp','sha256'} and r['raw']['id'] not in seen and r['raw']['kind']==RAW_KIND and r['raw']['sha256']==r['sha256'] and hx(r['sha256']) and AD.whole(r['bytes'],1),'bad or repeated exact raw return pin')
        seen.add(r['raw']['id'])
    for k in ('authorization','terminal_evidence','terminal_attestation','settlement_attestation','charge_evidence'):need(isinstance(d[k],dict) and set(d[k])=={'id','kind','version','fp','sha256'},'invalid exact receipt pin '+k)
    return d

def terminal_claim(d,x,terminal,charge):
    """Exact typed linkage, not independent trust or actual delivery proof."""
    keys(terminal,'format project authorization_sha256 provider_request_sha256 attempt_id status adapter executable_sha256 command_sha256 files','terminal delivery evidence')
    need(terminal['format']==RECEIPT_EVIDENCE and terminal['status']=='completed','invalid terminal delivery evidence')
    for k in ('project','authorization_sha256','provider_request_sha256','adapter','executable_sha256','command_sha256'):
        need(terminal[k]==x[k],'terminal evidence mismatch '+k)
    need(terminal['attempt_id']==d['attempt_id'],'terminal attempt differs')
    want=sorted([{k:r[k] for k in ('job','canvas','sha256','bytes')} for r in d['files']],key=lambda r:r['job'])
    need(terminal['files']==want,'terminal actual file/job roster differs')
    keys(charge,'format project budget_key authorization_sha256 provider_request_sha256 attempt_id status charged_micro charge_basis terminal_evidence_sha256','terminal charge evidence')
    need(charge['format']=='provider-art-charge-1' and charge['status']=='completed' and charge['charge_basis'] in ('provider-ledger','observed-subscription-no-paid'),'actual charge basis/status invalid')
    for k in ('project','authorization_sha256','provider_request_sha256'):
        need(charge[k]==x[k],'charge evidence mismatch '+k)
    need(charge['attempt_id']==d['attempt_id'] and charge['charged_micro']==d['charged_micro'] and charge['terminal_evidence_sha256']==d['terminal_attestation']['sha256'],'wrong exact charge/terminal linkage')
    need(isinstance(charge['budget_key'],str) and charge['budget_key'],'budget settlement key absent')

def settlement_shape(s,d,x):
    keys(s,'format project identity authorization_sha256 attempt_id reservation_event_sha256 terminal_event_sha256 terminal_attestation charge_evidence terminal_evidence','settlement witness')
    need(s['format']=='provider-art-settlement-witness-1' and s['project']==x['project'] and s['authorization_sha256']==x['authorization_sha256'] and s['attempt_id']==d['attempt_id'],'foreign settlement witness')
    for k in ('reservation_event_sha256','terminal_event_sha256','terminal_attestation','charge_evidence','terminal_evidence'):
        need(s[k]==d[k],'settlement exact pin differs '+k)
    need(hx(s['reservation_event_sha256']) and hx(s['terminal_event_sha256']) and s['reservation_event_sha256']!=s['terminal_event_sha256'],'settlement event identities invalid')
    need(isinstance(s['identity'],dict) and s['identity'].get('project')==x['project'],'settlement manifest identity missing')

def durable_reservation(d,x,record):
    """Read-only store witness, never a self-supplied record in production."""
    keys(record,'format identity mode head event_sha256 authorization attempt may_launch provider_invoked','durable reservation witness')
    need(record['format']=='private-art-reservation-record-1' and record['mode']=='live' and record['may_launch'] is False and record['provider_invoked'] is False,'fixture/dry-run reservation rejected')
    need(record['identity'].get('project')==x['project'] and same(record['authorization'],x) and record['event_sha256']==d['reservation_event_sha256'],'reservation belongs to another exact authorization/project')
    r=record['attempt']
    need(r['attempt_id']==d['attempt_id'] and r['status']=='completed' and r['charged_micro']==d['charged_micro'] and r.get('charge_basis') in ('provider-ledger','observed-subscription-no-paid'),'no independently settled completed attempt')
    actual=r.get('charge_evidence') or {}
    need(actual.get('id')==d['charge_evidence']['id'] and actual.get('version')==d['charge_evidence']['version'] and actual.get('fingerprint')==d['charge_evidence']['fp'] and actual.get('sha256')==d['charge_evidence']['sha256'] and actual.get('draft') is False,'durable charge pin differs')

def settlement_binding(d,x,r):
    keys(r,'format identity mode head event_sha256 authorization attempt proof terminal may_launch provider_invoked','durable settlement witness')
    need(r['format']=='private-art-settlement-record-1' and r['mode']=='live' and r['may_launch'] is False and r['provider_invoked'] is False,'fixture/dry-run settlement rejected')
    need(r['identity'].get('project')==x['project'] and same(r['authorization'],x) and r['event_sha256']==d['terminal_event_sha256'],'foreign/stale settlement event')
    proof=r['proof'];keys(proof,'attempt_id status charged_micro charge_basis charge_evidence terminal_evidence_sha256 budget_key','durable terminal proof')
    need(proof['attempt_id']==d['attempt_id'] and proof['status']=='completed' and proof['charged_micro']==d['charged_micro'] and proof['terminal_evidence_sha256']==d['terminal_attestation']['sha256'],'durable terminal scope/charge mismatch')
    terminal=r['terminal'];actual_terminal=terminal.get('receipt') or {}
    need(terminal.get('authorization_sha256')==x['authorization_sha256'] and terminal.get('attempt_id')==d['attempt_id'] and terminal.get('receipt_sha256')==d['terminal_attestation']['sha256'] and actual_terminal.get('id')==d['terminal_attestation']['id'] and actual_terminal.get('version')==d['terminal_attestation']['version'] and actual_terminal.get('fingerprint')==d['terminal_attestation']['fp'] and actual_terminal.get('sha256')==d['terminal_attestation']['sha256'] and actual_terminal.get('kind')=='provider-terminal-attestation' and actual_terminal.get('draft') is False,'durable terminal attestation pin differs')
    actual=proof['charge_evidence'];need(actual['id']==d['charge_evidence']['id'] and actual['version']==d['charge_evidence']['version'] and actual['fingerprint']==d['charge_evidence']['fp'] and actual['sha256']==d['charge_evidence']['sha256'] and actual['kind']=='provider-charge-attestation' and actual['draft'] is False,'durable settlement charge pin differs')
def verify_live_receipt(c,m,d,x,records):
    """Reserved extension point. No durable provider-content verifier is
    shipped/enrolled. Neither JSON, signatures, caller booleans nor synthetic
    test store are a substitute for independent actual delivery evidence."""
    try:from finish import art_execution as AE
    except ImportError:raise Hold('no enrolled live executor or authorization module for production delivery')
    wait(x['adapter'] in AE.EXECUTOR_ENROLLED,'no enrolled live executor for production delivery')
    from finish.art_dispatch_store import Store
    store=Store(m,'live');wait(store.path.is_file(),'no actual private live reservation journal');current=store.snapshot()
    # Historical proof remains valid if later attempts advanced the store;
    # current chain must contain same unique RESERVE and SETTLE events.
    record=store.reservation_record(current['head'],d['attempt_id'])
    durable_reservation(d,x,record)
    wait(callable(getattr(store,'settlement_record',None)),'independent durable terminal/charge lookup unavailable')
    settled=store.settlement_record(current['head'],d['attempt_id'])
    settlement_binding(d,x,settled)
    verifier=getattr(AE,'verify_terminal_delivery',None)
    wait(callable(verifier),'independent durable terminal/content verifier not built or enrolled')
    # Only the shipped verifier, not a caller-supplied callback or result.
    wait(verifier(m,x,d,settled) is True,'independent actual delivery content proof refused')
    return True

def raw_binding(a,jobset,x,t,h,n):
    auth_shape(x);j=CVR.job_for(a,numeric_view(jobset))
    need(a.get('kind')==RAW_KIND and a.get('draft') is False and a.get('draws',{}).get('item')==j['id'],'wrong raw registered role')
    need(j['id'] in x['jobs'] and j['disposition']=='PAINT_CANDIDATE','raw job not authorized for paint')
    need(type(n) is int and 0<n<=32*1024*1024,'raw byte count outside bound')
    want=dict(job=j['id'],canvas=j['canvas'],sha256=a['sha256'],bytes=n)
    keys(t,'format project authorization_sha256 provider_request_sha256 attempt_id status adapter executable_sha256 command_sha256 files','raw terminal evidence')
    files=t['files']
    need(isinstance(files,list) and len(files)==len(x['jobs']) and all(isinstance(r,dict) and set(r)==set(want) for r in files) and [r['job'] for r in files]==sorted(x['jobs']),'terminal roster differs')
    need(want in files,'raw raster differs from terminal roster')
    need(t['status']=='completed' and t['format']==RECEIPT_EVIDENCE and all(t[k]==x[k] for k in ('project','authorization_sha256','provider_request_sha256','adapter','executable_sha256','command_sha256')) and t['attempt_id']==x['reservation']['attempt_id'],'raw terminal authority differs')
    need(h['format']=='provider-art-charge-1' and h['status']=='completed' and h['attempt_id']==t['attempt_id'] and all(h[k]==x[k] for k in ('project','authorization_sha256','provider_request_sha256')) and AD.whole(h['charged_micro']) and h['charged_micro']<=x['reservation']['reserved_micro'],'raw charge authority differs')
    return j

def inspect_raw_structure(c):
    from finish import production_cel_delivery as CD
    CD.read_scope(c,CD.RAW)
    m,rec,a=CEL.parent_scope(c,RAW_KIND)
    jid=CEL.one(a,rec,JOB_KIND);aid=CEL.one(a,rec,'art-execution-authorization')
    tid=CEL.one(a,rec,'provider-terminal-delivery-evidence');hid=CEL.one(a,rec,'provider-charge-attestation');sid=CEL.one(a,rec,'provider-terminal-attestation');wid=CEL.one(a,rec,'provider-settlement-attestation')
    need(set(noncode(a,rec))=={jid,aid,tid,hid,sid,wid},'raw requires exact six selected delivery parents')
    need(all(not b.get('draft') and b['kind'] not in ('cel-candidate','cel-return-set','cel-job-set') for _,b in rec.values()),'raw draft or diagnostic ancestry')
    need(jid in selected(rec[aid][1]) and all({jid,aid}<=set(m._upstream(i)) for i in (tid,hid,sid,wid)),'raw authorization ancestry missing')
    x=CEL.read(rec[aid][0]);jobset=CEL.read(rec[jid][0]);t=CEL.read(rec[tid][0]);h=CEL.read(rec[hid][0])
    need(x['job_set']==pin(rec[jid][1]) and x['project']==m.project and x['closure_sha256']==closure_digest(m,jid),'raw foreign/stale authorization')
    need(h['terminal_evidence_sha256']==rec[sid][1]['sha256'],'raw charge/content proof differs')
    s=CEL.read(rec[wid][0])
    settlement_shape(s,dict(attempt_id=x['reservation']['attempt_id'],reservation_event_sha256=s['reservation_event_sha256'],terminal_event_sha256=s['terminal_event_sha256'],terminal_attestation=pin(rec[sid][1]),charge_evidence=pin(rec[hid][1]),terminal_evidence=pin(rec[tid][1])),x)
    p=rec[c.id][0];j=raw_binding(a,jobset,x,t,h,p.stat().st_size);measure=CEL.measure_cel(p,j)
    reasons,F=standing(m,jid,c.root,c.project,x['jobs'])
    wait(not reasons,'raw current owner/source/production input blocked: '+str(reasons)[:200])
    need(x['owner_art_event']==F['auth']['event'] and x['source_event']==F['source']['event'] and same(x['inputs'],F['inputs']),'raw stale owner/source authority')
    if guarded(a):approved(c,m,guarded(a))
    CEL.unchanged(c,m,rec)
    return j,x,t,h,measure

def inspect_raw(c):
    j,x,t,h,measure=inspect_raw_structure(c)
    from finish import art_execution as AE
    wait(x['adapter'] in AE.EXECUTOR_ENROLLED,'no enrolled live executor for production raw')
    verifier=getattr(AE,'verify_raw_delivery',None)
    wait(callable(verifier),'independent actual raw content/terminal/charge verifier not built or enrolled')
    wait(verifier(c,j,x,t,h,measure) is True,'independent actual raw content proof refused')
    return j,measure

def inspect_delivery(c):
    from finish import production_cel_delivery as CD
    CD.read_scope(c,CD.DELIVERY)
    m,rec,a=CEL.parent_scope(c,DELIVERY_KIND)
    need(a.get('draft') is False,'draft delivery cannot become production')
    d=CEL.read(c.file);j=CEL.one(a,rec,JOB_KIND);auth_id=d['authorization']['id']
    need(auth_id in noncode(a,rec) and rec[auth_id][1]['kind']=='art-execution-authorization','authorization not an exact selected parent')
    need(j in selected(rec[auth_id][1]),'authorization lacks exact production job-set parent')
    x=CEL.read(rec[auth_id][0]);jobset=CEL.read(rec[j][0])
    auth_shape(x);delivery_shape(d,x,jobset)
    need(d['job_set']==pin(rec[j][1]) and d['authorization']==pin(rec[auth_id][1]),'stale job/authorization pin')
    parents={j,auth_id}
    for key in ('terminal_evidence','terminal_attestation','settlement_attestation','charge_evidence'):
        i=d[key]['id'];need(i in noncode(a,rec) and pin(rec[i][1])==d[key] and not rec[i][1].get('draft'),'foreign/stale terminal/charge evidence')
        need({j,auth_id}<=set(m._upstream(i)),'terminal/charge evidence lacks exact current authorization ancestry')
        parents.add(i)
    need(rec[d['charge_evidence']['id']][1]['kind']=='provider-charge-attestation' and rec[d['terminal_evidence']['id']][1]['kind']=='provider-terminal-delivery-evidence' and rec[d['terminal_attestation']['id']][1]['kind']=='provider-terminal-attestation' and rec[d['settlement_attestation']['id']][1]['kind']=='provider-settlement-attestation','wrong independent charge/terminal artifact kind')
    settlement_shape(CEL.read(rec[d['settlement_attestation']['id']][0]),d,x)
    terminal_claim(d,x,CEL.read(rec[d['terminal_evidence']['id']][0]),CEL.read(rec[d['charge_evidence']['id']][0]))
    for r in d['files']:
        i=r['raw']['id'];need(i in noncode(a,rec) and pin(rec[i][1])==r['raw'] and not rec[i][1].get('draft'),'foreign/stale raw return')
        need(rec[i][0].stat().st_size==r['bytes'],'returned byte count differs')
        from gateset import Ctx
        raw_job,raw_auth,raw_terminal,raw_charge,_=inspect_raw_structure(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
        need(d['settlement_attestation']['id'] in selected(rec[i][1]),'raw settlement attestation differs from delivery')
        need(raw_job['id']==r['job'] and same(raw_auth,x) and same(raw_terminal,CEL.read(rec[d['terminal_evidence']['id']][0])) and same(raw_charge,CEL.read(rec[d['charge_evidence']['id']][0])),'raw scope/authority differs from delivery')
        need({j,auth_id}<=set(m._upstream(i)),'raw return lacks exact production execution ancestry')
        parents.add(i)
    need(set(noncode(a,rec))==parents,'unused or missing delivery parent')
    need(all(not b.get('draft') and b['kind'] not in ('cel-candidate','cel-return-set','cel-job-set') for _,b in rec.values()),'draft/diagnostic delivery ancestry')
    need(x['project']==m.project and x['closure_sha256']==closure_digest(m,j),'authorization closure/project stale')
    # Current source and owner still bind this exact attempt and job scope.
    reasons,F=standing(m,j,c.root,c.project,x['jobs'],None)
    wait(not reasons,'current production job authorization blocked: '+str(reasons)[:200])
    need(x['owner_art_event']==F['auth']['event'] and x['source_event']==F['source']['event'] and same(x['inputs'],F['inputs']),'auth scope/owner/source event stale')
    if guarded(a):approved(c,m,guarded(a))
    need(verify_live_receipt(c,m,d,x,rec) is True,'independent durable live delivery proof absent')
    # Future verifier must be independently connected and complete before the
    # return may get here. Receipt equality alone can never pass.
    CEL.unchanged(c,m,rec)
    return d

def inspect_cel(c):
    from finish import production_cel_delivery as CD
    CD.read_scope(c,CD.cel_mode(c))
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=exact(m,c,c.id);p,a=rec[c.id]
    need(a['kind']==CEL_KIND and a.get('draft') is False and p==Path(c.file).resolve(),'wrong non-draft production cel')
    need(all(c.m.d['artifacts'].get(i)==b and not b.get('draft') and b['kind'] not in ('cel-candidate','cel-return-set','cel-job-set') for i,(_,b) in rec.items()),'stale/draft diagnostic cel ancestry')
    jid=CEL.one(a,rec,JOB_KIND)
    from gateset import Ctx
    jobset=CEL.read(rec[jid][0]);need(same(jobset,make_jobs(Ctx(c.root,c.project,rec[jid][0],m=m,id=jid))),'stale production work order')
    j=CVR.job_for(a,numeric_view(jobset))
    need(a.get('draws',{}).get('item')==j['id'],'missing exact production job ID')
    parents={jid}
    if j['disposition']=='PAINT_CANDIDATE':
        from finish import cel_independent_observer as IO
        di=CEL.one(a,rec,DELIVERY_KIND);oi=CEL.one(a,rec,IO.OBS);parents.update((di,oi))
        receipt=inspect_delivery(Ctx(c.root,c.project,rec[di][0],m=m,id=di))
        need(receipt['job_set']==pin(rec[jid][1]),'delivery from another production job set')
        row=next((x for x in receipt['files'] if x['job']==j['id']),None)
        need(row is not None and row['sha256']==a['sha256'] and row['bytes']==p.stat().st_size,'actual cel bytes not the delivered original')
        approved(c,m,[oi]);d=CEL.read(rec[oi][0]);need(d['bound']['job']==j['id'] and d['bound']['inputs'][RAW_KIND]==row['raw'] and d['bound']['inputs'][DELIVERY_KIND]==pin(rec[di][1]) and d['bound']['inputs'][JOB_KIND]==pin(rec[jid][1]),'wrong exact independent colored observation pixels/job')
    else:
        approved(c,m,[jid])
    need(set(noncode(a,rec))==parents,'foreign production cel parent')
    if guarded(a):approved(c,m,guarded(a))
    measure=CEL.measure_cel(p,j)
    if j['disposition']=='TRANSPARENT_ONLY':
        pix=cv2.imdecode(np.frombuffer(CEL.RD.steady(p),np.uint8),cv2.IMREAD_UNCHANGED)
        need(pix is not None and not np.any(pix),'transparent sentinel contains hidden color/alpha')
    CEL.unchanged(c,m,rec);return j,a,measure,p

def inspect_returns(c):
    from finish import production_cel_delivery as CD
    CD.read_scope(c,'returns')
    m,rec,a=CEL.parent_scope(c,RETURN_KIND);need(a.get('draft') is False and all(not b.get('draft') and b['kind'] not in ('cel-job-set','cel-candidate','cel-return-set') for _,b in rec.values()),'draft or diagnostic return ancestry forbidden')
    if guarded(a):approved(c,m,guarded(a))
    jid=CEL.one(a,rec,JOB_KIND);from gateset import Ctx,witness_rows
    jobset=CEL.read(rec[jid][0]);need(same(jobset,make_jobs(Ctx(c.root,c.project,rec[jid][0],m=m,id=jid))),'stale job set')
    d=CEL.read(c.file);keys(d,'format version job_set returns art_approved production_release','production return set')
    need(d['format']==RETURN_FORMAT and d['version']==RULES and d['job_set']==pin(rec[jid][1]) and d['art_approved'] is False and d['production_release'] is False,'wrong return authority')
    from finish import cel_independent_observer as IO
    si=CEL.one(a,rec,IO.SEQ);approved(c,m,[si]);seq=CEL.read(rec[si][0]);IO.sequence_review(m,rec[si][1],seq);need(seq['job_set']==pin(rec[jid][1]) and not seq['comparison']['faults'] and seq['comparison']['complete'] and {v['id'] for v in seq['cels']}=={r['cel']['id'] for r in d['returns']},'exact current independent colored sequence evidence missing')
    jobs={j['id']:j for j in jobset['jobs']}
    need(isinstance(d['returns'],list) and len(d['returns'])==len(jobs) and {x.get('job') for x in d['returns']}==set(jobs),'complete native production job roster required')
    from policy import POLICY
    rv=POLICY['gates'].get(CEL_KIND,{}).get('visual-art')
    wait(rv==RULES,'production CELV gate unconnected')
    rows={};used={jid,si};pix={}
    for r in d['returns']:
        keys(r,'job cel','production return row');i=r['cel']['id'];need(i not in used and i in noncode(a,rec) and pin(rec[i][1])==r['cel'],'foreign/reused returned cel')
        used.add(i);j,b,measure,p=inspect_cel(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
        need(j['id']==r['job'],'wrong returned job scope')
        live=witness_rows(m,i,b['version'],b['fp'],'visual-art',rv)
        wait(live and not any(x['verdict']=='FAIL' for x in live) and not m.findings(i,'visual-art',rule_version=rv) and any(x['rule']=='CELV-01' and x['verdict']=='PASS' for x in live),'individual current exact independent cel visual evidence unresolved')
        approved(c,m,[i])
        if measure['visible_pixels']:
            h=measure['decoded_bgra_sha256'];scope={k:j[k] for k in ('actor','side','part','shot','drawn_i','drawing','state','geometry','camera','expected','design')}
            if 'source_performance' in j:scope['source_performance']={k:v for k,v in j['source_performance'].items() if k!='source_grid_i'}
            if 'source_appearance' in j:scope['source_appearance']=j['source_appearance']
            need(h not in pix or same(pix[h],scope),'same nonempty pixels reused across actor/part/pose/camera')
            pix[h]=scope
        rows[j['id']]=(j,b,measure,p)
    need(used==set(noncode(a,rec)),'unused production return ancestry')
    def raw(ref):
        p,b=rec[ref['id']];need(pin(b)==ref,'stale source bytes for joins');return CEL.RD.steady(p)
    I=jobset['inputs'];sk={}
    for w,ref in jobset['packs'].items():
        b=rec[ref['id']][1];need(pin(b)==ref,'stale source pack')
        sk[w]=CEL.RD.steady(rec[CEL.one(b,rec,'skeleton')][0])
    prep=CJ.prepare(numeric_view(jobset),raw(I['motion']),raw(I['camera']),raw(I['plan']),sk)
    def alpha(i):
        j,b,v,p=rows[i];return CVR.alpha_current(p,j,v)
    groups={}
    for (rate,shot,tick),group in prep['frames'].items():groups.setdefault((shot,tick,tuple(sorted(j['id'] for j in group.values()))),[]).append(rate)
    from finish import production_cel_join as J
    findings=[];count=0
    for (shot,tick,_),rates in sorted(groups.items()):
        rates=sorted(rates,key=int);q=CJ.audit_frame(prep,shot,tick,alpha,rate=rates[0])
        q=J.absent_frame(m,prep,rows,rates,q)
        count+=q['required_join_count']
        wait(count<=MAX_JOIN,'exact join workload requires bounded segmentation; no partial credit')
        need(q['coverage_complete'],'incomplete native join coverage')
        for f in q['findings']:
            r=dict(native_tick=tick,shot=shot,rates=rates,join=f,jobset=pin(rec[jid][1]))
            ids=(f.get('exact') or {}).get('jobs') or []
            invisible=len(ids)==2 and all(rows[i][0]['disposition']=='TRANSPARENT_ONLY' and rows[i][2]['visible_pixels']==0 for i in ids)
            v='PASS' if invisible and f['verdict']!='FAIL' else f['verdict']
            findings.append(CVR.finding(c,'CELV-05',v,'two exact measured transparent layers' if invisible and v=='PASS' else f['observed'],
                f"{shot}/{tick}/{','.join(rates)}/{f['entity']}",'measured' if v in ('FAIL','PASS') else 'proxy',dict(scope_sha256=digest(r),exact=r)))
    need(groups and count,'missing native join obligations')
    findings=J.independent(c,m,a,pin(rec[jid][1]),findings,count)
    CEL.unchanged(c,m,rec);return rows,findings

def finding(c,rule,v,why,units):
    a=c.m.d['artifacts'].get(c.id,{})
    return dict(rule=rule,verdict=v,entity=c.id,unit='job',shot=a.get('shot') or 'all',frames=a.get('frames'),
        observed=why,expected='exact approved native work order and independent actual production delivery/art evidence',
        units=units if v=='PASS' else [],missing=units if v!='PASS' else [],
        evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current selected and guarded manifest records',checker='finish/production_cels.py',checker_version=RULES,artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256')))
def safe(c,rule,fn):
    try:return fn()
    except Hold as e:return [finding(c,rule,'NEEDS REVIEW',str(e)[:250],[c.id])]
    except (Exception,SystemExit) as e:return [finding(c,rule,'FAIL',str(e)[:250],[c.id])]
def jobs_gate(c):
    def go():
        d=make_jobs(c);need(same(d,CEL.read(c.file)),'production job file differs from exact derivation')
        from policy import POLICY
        need(dispatch_policy(POLICY),'exact conditional owner dispatch policy absent')
        R=[finding(c,'PCR-01','PASS','all current approved selected/guard ancestry and new job derivation exact',[j['id'] for j in d['jobs']]),finding(c,'CELR-01','PASS','independent approved-input native production work order, no provider invoked',[j['id'] for j in d['jobs']])]
        paint=[j['id'] for j in d['jobs'] if j['disposition']=='PAINT_CANDIDATE']
        try:v=dispatch_scope(c.m,c.m.d['artifacts'][c.id],d)
        except (Exception,SystemExit) as e:
            if not paint:raise # missing/false blank geometry is not waiverable
            R.append(finding(c,'PCR-06','NEEDS REVIEW','exact current paint-owner dispatch signature required: '+str(e)[:180],paint))
        else:
            if paint:R.append(finding(c,'PCR-06','PASS','current exact independent owner-signed scope for actual paint dispatch (each requested unit still checked)',v['evidence'][0]['scope']['jobs']))
            else:R.append(finding(c,'PCR-06','PASS','NOT OWED: all exact native jobs are source-absent or conservatively outside camera; no provider dispatch or approval inferred',[j['id'] for j in d['jobs']]))
        return R
    return safe(c,'PCR-01',go)
def raw_gate(c):
    def go():
        j,measure=inspect_raw(c)
        return [finding(c,'PCR-05','PASS','actual independently authenticated original raw PNG; no art approval',[j['id']])]
    return safe(c,'PCR-05',go)
def delivery_gate(c):
    def go():
        d=inspect_delivery(c)
        return [finding(c,'PCR-02','PASS','independent durable delivery bytes only, no visual approval',[r['job'] for r in d['files']])]
    return safe(c,'PCR-02',go)
def candidate_gate(c):
    def go():
        j,a,measure,p=inspect_cel(c);scope=CVR.unit_scope(j,a,measure);q=CVR.quantified(c,j,CVR.alpha_current(p,j,measure),measure)
        out=[CVR.finding(c,'CELV-01','PASS','exact independent production native work order and actual raster bytes',j['id'],'measured')]
        if not scope:return out+[CVR.finding(c,'CELV-02','PASS','exact absent/out transparent sentinel',j['id']+'/transparent','measured')]+q
        from finish import cel_picture_observation as CO
        return CO.apply(c,j,a,measure,out+[CVR.finding(c,'CELV-02','NEEDS REVIEW',s['check']+' independent exact source-material/pose review required',s['unit'],'proxy',s) for s in scope]+q)
    return safe(c,'PCR-03',go)
def returns_gate(c):
    def go():
        rows,f=inspect_returns(c)
        return [finding(c,'PCR-04','PASS','complete independently witnessed production cel job roster',sorted(rows))]+f
    return safe(c,'PCR-04',go)
REGISTRY=[dict(id=id,family='cel-production',department='drawing',purpose=p,applies_to=a,checker='finish/production_cels.py:'+fn,
    inputs=[JOB_KIND,RAW_KIND,DELIVERY_KIND,CEL_KIND,RETURN_KIND],unit='job',tolerance='exact scope/version/bytes',tolerance_source='approved current native source and durable independent authoring',
    severity='blocking',controls=[control],faults=[fault]) for id,p,a,fn,control,fault in [
        ('PCR-01','production scope cannot reuse diagnostic jobs',['studio'],'jobs_gate','production_cels:test_recipe','production_cels:test_diagnostic_parent'),
        ('PCR-02','durable exact production delivery and independent charge',['studio'],'delivery_gate','production_cels:test_delivery_schema','production_cels:test_no_enrollment'),
        ('PCR-03','production raster exact independent source/provenance and CELV',['asset','body-part'],'candidate_gate','production_cels:test_delivery_schema','production_cels:test_wrong_job'),
        ('PCR-05','actual raw original raster and exact authorized role',['asset'],'raw_gate','production_cels:test_raw_binding','production_cels:test_raw_wrong_role'),
        ('PCR-04','complete returned production roster with independent joins',['asset','frame'],'returns_gate','production_cels:test_recipe','production_cels:test_missing_job')]]

# Rule emitted by candidate_gate after exact independent signed picture intake.
REGISTRY.append(dict(id='CELV-07',family='cel-production',purpose='require exact current independent cel picture observations',applies_to=['asset','body-part'],inputs=['production-cel'],unit='job',tolerance='complete exact current scope and independent reviewer signed verdict',tolerance_source='actual decoded cel/source/pose and independent observed units',department='drawing',severity='blocking',checker='finish/cel_picture_observation.py:apply',controls=['f_cel_delivery:test_picture_scope'],faults=['f_cel_delivery:test_picture_missing_or_foreign']))

REGISTRY.append(dict(id='PCR-06',family='cel-production',purpose='mandatory exact owner-signed provider dispatch for paint; source/geometry-proven all-transparent jobsets owe no provider call',applies_to=['studio'],inputs=[JOB_KIND],unit='job',tolerance='exact current source/job/provider and owner signature; no invented blank waiver',tolerance_source='independently replayed native job and camera coverage',department='drawing',severity='blocking',checker='finish/production_cels.py:jobs_gate',controls=['f_cel_transparent_sequence:test_conditional_owner_dispatch'],faults=['f_cel_transparent_sequence:test_conditional_owner_dispatch']))
