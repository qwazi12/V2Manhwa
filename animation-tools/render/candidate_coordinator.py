"""Future explicit in-process isolated candidate stage.

The renderer only copies already approved full-canvas layers; no media/provider
called by import, no arbitrary executable path, no unisolated fallback. Owner
render approval, current source, independent RPV and signed isolated backend
are required before the first process. Output is candidate plus exact private
frame and invocation receipt, not film, observed artwork or release.
"""
import os,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'render')]
from manifest import Manifest
from finish import production_cels as PC,production_cel_worker as CW
from render import worker as RW,isolated_backend as IB,raster_provenance as RPV,proof_on_record as P,request as RQ
from motion import worker as MW
RULES='bloodshot-candidate-coordinator-1'
CANDIDATE='candidate/render-candidate.json'
EXECUTION='candidate/isolated-execution.json'
SEEN_EXEC={} # actual in-process evidence only, never loaded from JSON
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def pin(a):return RPV.pin(a)
def exact(a,b):return P.exact(a,b)

def planned(m,root,project,selected,guards):
    """Exact current actual request + layer ledger, signed backend guard."""
    from studio import media_authority as MA
    MA.active('candidate')
    from gateset import Ctx,witness_rows
    from policy import POLICY
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(not a.get('draft') for _,a in rec.values()),'draft selected or guarded source cannot render')
    by={rec[i][1]['kind']:i for i in selected}
    need(len(by)==len(selected) and set(by)=={'renderrequest','bloodshotlayers'},'exact selected request/ledger only; code/backend are guards')
    qid,lid=by['renderrequest'],by['bloodshotlayers'];bids=[i for i in guards if rec[i][1]['kind']==IB.KIND];need(len(bids)==1 and all(rec[i][1]['kind'] in ('code',IB.KIND) for i in guards) and list(selected)==[qid,lid],'exact selected request/ledger and signed backend/code guards required');bid=bids[0]
    need(qid in RPV.ids(rec[lid][1]),'ledger belongs to another request')
    PC.approved(c,live,[*selected,*guards])
    need(not RQ.permitted(live,POLICY,qid),'current owner render/source authorization missing')
    rv=POLICY['gates'].get('bloodshotlayers',{}).get('raster-provenance')
    need(rv==RPV.RULES,'current independent RPV gate missing')
    a=rec[lid][1];e=witness_rows(live,lid,a['version'],a['fp'],'raster-provenance',rv)
    need(e and all(x['verdict']=='PASS' for x in e) and any(x.get('rule')=='RPV-01' for x in e),'fresh independent complete RPV witness required')
    bc=Ctx(root,project,rec[bid][0],m=live,id=bid)
    _,br,backend,exe=IB.authorize(bc)
    need(backend['request']==pin(rec[qid][1]) and backend['ledger']==pin(rec[lid][1]),'signed isolated backend from other native request/ledger')
    lc=Ctx(root,project,rec[lid][0],m=live,id=lid);out,holds,verified=RPV.inspect(lc,POLICY)
    need(verified and out and not holds,'actual independent source raster proof incomplete')
    q=RPV.jd(rec,qid);F=RQ.files(live,q);L=RPV.jd(rec,lid)
    groups=P.native(q,F['movement'],F['xsheet'],F['layerplan'],L)
    CW.snapshot_same(live,c,rec,selected,guards)
    return live,c,rec,qid,lid,bc,q,F,L,groups,backend,exe

def frame_receipt(receipt,q,F,L,groups,request_binding):
    """Pure exact native receipt verification, no file decode or launch."""
    need(receipt['authority']=='CANDIDATE_ONLY_NO_ART_OBSERVER_OR_RELEASE','legacy/unisolated or foreign candidate authority')
    P.receipt_roster(receipt,q,groups,request_binding)
    frame_rows=[]
    for r,rr in sorted(receipt['rates'].items(),key=lambda x:int(x[0])):
        for v in rr:
            frame_rows.append(dict(rate=r,**{k:v[k] for k in ('n','i','shot','time','t_ns','path','image_sha256','decoded_bgr_sha256','bytes','width','height')}))
    need(frame_rows and len(frame_rows)==sum(len(v['frames']) for v in q['rates'].values()),'incomplete native frame receipt')
    return frame_rows

def execution_receipt(candidate_sha,backend_pin,request_pin,ledger_pin,frames,invocations):
    need(P.validhex(candidate_sha) and backend_pin['kind']==IB.KIND and request_pin['kind']=='renderrequest' and ledger_pin['kind']=='bloodshotlayers','invalid isolated candidate scope')
    need(invocations and all(set(v)=={'policy_sha256','command_sha256','job_sha256','stdout_sha256','stderr_sha256','returncode','group_reaped'} and all(P.validhex(v[k]) for k in ('policy_sha256','command_sha256','job_sha256','stdout_sha256','stderr_sha256')) and type(v['returncode']) is int and v['returncode']==0 and v['group_reaped'] is True for v in invocations),'missing actual isolated invocation/reaping evidence')
    need(len({(v['rate'],v['n']) for v in frames})==len(frames) and frames,'missing/duplicate private frame evidence')
    return dict(format=RULES,authority='ISOLATED_EXECUTION_CANDIDATE_ONLY_NOT_SEMANTIC_OR_RELEASE',candidate_sha256=candidate_sha,
                backend=backend_pin,request=request_pin,ledger=ledger_pin,frames=frames,invocations=invocations,production_eligible=False)

def key(m,d):return str(Path(m.path).resolve()),d['candidate_sha256'],PC.digest(d)

def declaration(d):
    from studio import role_output as RO
    need(isinstance(d,dict) and set(d)=={'id','kind','path'} and PC.AD.ident(d['id']) and d['kind']=='bloodshot-render-candidate' and
         (d['path']==CANDIDATE or d['path']==RO.scoped(d['id'],Path(CANDIDATE).name)),'exact declared current candidate output or artifact-scoped path required')
    return d

def staged_candidate(m,root,project,selected,guards,output,declared,*,approved_media=False,timeout=RW.MAX_TIME):
    """Future renderer coordinator. This function is not called in code-only
    work or tests. Private output stays in current staging attempt until
    ordinary immutable runner registration and existing BSW/RPO/RPV gates."""
    need(approved_media is True,'no explicit approved media invocation')
    from studio import media_authority as MA
    MA.active('candidate');MA.require(m,project,'candidate',declared)
    p=CW.attempt_folder(m,output)
    declaration(declared)
    need(type(timeout) is int and 0<timeout<=RW.MAX_TIME,'bounded explicit render timeout')
    live,c,rec,qid,lid,bc,q,F,L,groups,backend,exe=planned(m,root,project,selected,guards)
    from policy import POLICY
    supervisor=IB.Supervisor(bc,approved_media=True)
    request_binding=RW.fresh(live,POLICY,qid,lid)[2]
    # Actual fixed shipped supervisor; RW.render no direct unisolated fallback.
    target=p/declared['path']
    if target.parent.parent!=p:target.parent.parent.mkdir()
    need(target.resolve()==target,'candidate staging path changed')
    receipt=RW.render(live,POLICY,qid,lid,target.parent,exe,backend['executable']['sha256'],timeout=timeout,supervisor=supervisor,approved_media=True)
    f=target;raw=P.safe_bytes(f,P.MAX_JSON);need(exact(P.json_bytes(raw),receipt),'candidate receipt changed')
    frames=frame_receipt(receipt,q,F,L,groups,request_binding)
    need(len(supervisor.invocations)==len(receipt['lints'])+len(receipt['batches']),'isolated invocation receipt coverage differs')
    # Independent actual readback every file, no codec generation here.
    for v in frames:
        fp=f.parent/v['path'];need(fp.resolve()==fp and fp.is_file() and not fp.is_symlink() and fp.stat().st_nlink==1,'candidate output alias or missing frame')
        b,a=RW.read_png(fp,*q['size'])
        need(P.sha(b)==v['image_sha256'] and len(b)==v['bytes'] and P.sha(a.tobytes())==v['decoded_bgr_sha256'],'actual candidate frame receipt mismatch')
    d=execution_receipt(P.sha(raw),pin(rec[bc.id][1]),pin(rec[qid][1]),pin(rec[lid][1]),frames,supervisor.invocations)
    # All frames and the existing candidate JSON must remain intact. Sidecar
    # is explicitly private execution evidence, not a new release artifact.
    side=f.parent/'isolated-execution.json'
    with side.open('xb') as s:s.write(MW.canon(d)+b'\n');s.flush();os.fsync(s.fileno())
    new=CW.snapshot_same(live,c,rec,selected,guards)
    supervisor.verify_current(new,qid,lid,exe,backend['executable']['sha256'])
    need(P.sha(P.safe_bytes(f,P.MAX_JSON))==d['candidate_sha256'] and P.json_bytes(P.safe_bytes(side,P.MAX_JSON))==d,'candidate or execution sidecar changed')
    # Same-process actual proof never derived from receipt claims.
    SEEN_EXEC[key(new,d)]=PC.digest(d)
    return dict(format=RULES,mode='candidate',output=dict(id=declared['id'],kind=declared['kind'],path=declared['path'],sha256=d['candidate_sha256']),
        execution_path=side.relative_to(p).as_posix(),execution_sha256=P.sha(P.safe_bytes(side,P.MAX_JSON)),frame_count=len(frames),execution_receipt=d,
        selected=[pin(rec[i][1]) for i in selected],guards=[pin(rec[i][1]) for i in guards],production_eligible=False,
        authority='ACTUAL_ISOLATED_CANDIDATE_ONLY_EXISTING_PIXEL_SEMANTIC_GATES_REQUIRED')

def gate(c):
    """Actual same-process isolation witness + exact sidecar, never semantic.
    On restart a detached receipt cannot masquerade as an independently
    observed execution (future separate durable verifier needed)."""
    a=c.m.d['artifacts'][c.id]
    def row(v,why):
        return dict(rule='BSC-01',verdict=v,entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=why,
          expected='actual current isolated invocation and exact source/frame receipt, no semantic approval',
          evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',checker='render/candidate_coordinator.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        selected=[x['id'] for x in a['parents']];guards=[x['id'] for x in a.get('guard_parents',[])]
        m,ctx,rec,qid,lid,bc,q,F,L,groups,backend,exe=planned(c.m,c.root,c.project,selected,guards)
        f=Path(c.file).resolve();raw=P.safe_bytes(f,P.MAX_JSON)
        need(m.d['artifacts'].get(c.id)==a and P.sha(raw)==a['sha256'] and f==m.file(c.id).resolve(),'candidate current record or bytes changed')
        d=P.json_bytes(P.safe_bytes(f.parent/'isolated-execution.json',P.MAX_JSON))
        from policy import POLICY
        receipt=P.json_bytes(raw);frames=frame_receipt(receipt,q,F,L,groups,RW.fresh(m,POLICY,qid,lid)[2])
        want=execution_receipt(a['sha256'],pin(rec[bc.id][1]),pin(rec[qid][1]),pin(rec[lid][1]),frames,d['invocations'])
        need(exact(d,want),'isolated sidecar scope differs')
        if SEEN_EXEC.get(key(m,d))!=PC.digest(d):return [row('NEEDS REVIEW','actual supervised execution not observed in this coordinator; persistent independent execution verifier not built')]
        return [row('PASS','actual same-process isolated candidate invocation and exact frame receipt witnessed; existing semantic/pixel requirements remain')]
    except PC.Hold as e:return [row('NEEDS REVIEW',str(e)[:250])]
    except (Exception,SystemExit) as e:
        from studio import media_authority as MA
        return [row('NEEDS REVIEW' if isinstance(e,MA.Refused) else 'FAIL',str(e)[:250])]

REGISTRY=[dict(id='BSC-01',family='bloodshot-isolated-execution',purpose='exact actual in-process isolated candidate execution with private frame receipts',applies_to=['studio','frame'],inputs=['bloodshot-render-candidate','bloodshot-backend','renderrequest','bloodshotlayers'],unit='candidate-execution',tolerance='current exact source and runtime witness',tolerance_source='actual fixed supervisor invocation and immutable candidate bytes',department='render',severity='blocking',checker='render/candidate_coordinator.py:gate',controls=['candidate_coordinator:test_execution_receipt_no_approval'],faults=['candidate_coordinator:test_legacy_authority_rejected','candidate_coordinator:test_explicit_flag_before_access'])]

# Distinct rank provider adapter. Do not reuse the old fixed-layer RPV or
# sealed backend Supervisor for an unapproved diagnostic rank ledger.
def planned_ranked(m,root,project,selected,guards):
    from render import ranked_candidate as RC
    return RC.planned(m,root,project,selected,guards)

def staged_ranked_provider(m,root,project,selected,guards,output,declared,*,code_only=True):
    """Metadata-only current ranked provider plan. Runner must register draft."""
    from render import ranked_candidate as RC,native_raster_worker as W
    need(code_only is False,'code-only preview cannot stage ranked provider metadata')
    need(isinstance(declared,dict) and set(declared)=={'id','kind','path'} and declared['kind']==RC.PROVIDER and declared['path']==RC.PROVIDER_PATH,'exact ranked provider declaration required')
    p=CW.attempt_folder(m,output)
    live,c,rec,qid,lid,eid,d=planned_ranked(m,root,project,selected,guards)
    raw=MW.canon(d)+b'\n';f=W.atomic_stage(live,p,RC.PROVIDER_PATH,raw)
    try:
        _,_,now,_,_,_,again=planned_ranked(live,root,project,selected,guards)
        need(rec==now and exact(d,again) and f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'rank provider metadata or source changed')
    except Exception:
        if f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw):f.unlink()
        raise
    return dict(format=RC.RULES,mode='rank-provider',output=dict(id=declared['id'],kind=RC.PROVIDER,path=RC.PROVIDER_PATH,sha256=P.sha(raw)),
        selected=[pin(rec[i][1]) for i in selected],guards=[pin(rec[i][1]) for i in guards],
        must_register_draft=True,production_eligible=False,holds=d['holds'],authority='RANKED_PROVIDER_PLAN_ONLY_NO_EXECUTION')

def staged_ranked_candidate(m,root,project,selected,guards,output,declared,*,approved_media=False,timeout=RW.MAX_TIME):
    """Future exact distinct ranked candidate mode, held before any output
    or process until actual source/backend/observer proof is implemented."""
    from render import ranked_candidate as RC
    from studio import media_authority as MA
    from gateset import Ctx
    need(approved_media is True,'no explicit approved ranked media invocation')
    MA.active(RC.MODE);MA.require(m,project,RC.MODE,declared)
    need(isinstance(declared,dict) and set(declared)=={'id','kind','path'} and declared['kind']==RC.CANDIDATE and declared['path']==RC.CANDIDATE_PATH and type(timeout) is int and 0<timeout<=RW.MAX_TIME,'exact ranked candidate declaration/timeout required')
    live,c,rec=CW.selected_tree(m,root,project,selected,guards);by={rec[i][1]['kind']:i for i in selected}
    need(len(by)==len(selected)==3 and set(by)=={'renderrequest',RC.D.KIND,RC.PROVIDER} and all(rec[i][1]['kind']=='code' for i in guards),'exact ranked candidate source roles required')
    pc=Ctx(root,project,rec[by[RC.PROVIDER]][0],m=live,id=by[RC.PROVIDER])
    _,_,_,qid,lid,_,plan=RC.provider_inspect(pc)
    need(qid==by['renderrequest'] and lid==by[RC.D.KIND],'rank provider from foreign request/ledger')
    PC.wait(plan['execution_ready'] is True and not plan['holds'],'ranked provider independently unverified; no renderer launch')
    # Even a forged future readiness flag cannot reach the old Supervisor.
    raise PC.Hold('distinct ranked isolated backend executor is not built; fixed-role Bloodshot cannot consume rank ledger')
