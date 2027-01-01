"""Shared fixed DATA-ONLY ProcessWorker runtime admission (Linux/macOS).

No actual backend enrollment, probe launch, provider/media authority or
fallback. The existing doctor result is a prerequisite diagnostic, not a
proof. Independent signed runtime measurement, exact registered guard-only
receipt and exact effective private attempt must all match before launch.
"""
import os,platform,sys,sysconfig,time,stat
from pathlib import Path
from dataclasses import asdict
from types import MappingProxyType
from studio import dag_linux_qualification as L
FORMAT='dag-seatbelt-prerequisite-1'
RUNTIME_FORMAT='dag-seatbelt-runtime-qualification-1'
AUTHORITY=L.AUTHORITY
Hold=L.Hold
need=L.need;wait=L.wait;digest=L.digest;hx=L.hx
ROOT=Path(__file__).resolve().parent
CAPABILITIES=MappingProxyType({})
_OBSERVED={}
RUNTIME_KEYS={'backend_sha256','sandbox_executable_sha256','python_executable_sha256','stdlib_loader_manifest_sha256','profile_generator_sha256','tested_profile_sha256','supervisor_sha256'}
MAX_AGE_NS=L.MAX_AGE_NS
def inventory():
    # Only public installed interpreter/tool and shipped code metadata.
    h=dict(system=platform.system(),release=platform.release(),machine=platform.machine(),mac_version=platform.mac_ver()[0],python_version=platform.python_version(),python_prefix=str(Path(sys.base_prefix).resolve()),stdlib=str(Path(sysconfig.get_path('stdlib')).resolve()),waitid=all(hasattr(os,k) for k in ('waitid','WNOWAIT','WEXITED','WNOHANG','killpg')))
    files=('dag_process_worker.py','dag_runner_adapter.py','dag_scheduler.py','data_worker_review.py','dag_linux_qualification.py','dag_worker_runtime.py')
    policy={name:L.file_pin(ROOT/name)['sha256'] for name in files}
    t={}
    if h['system']=='Darwin':
        for k,p in {'sandbox':Path('/usr/bin/sandbox-exec'),'python':Path(sys.executable).resolve()}.items():
            try:t[k]=L.file_pin(p) if os.access(p,os.X_OK) else None
            except (ValueError,OSError):t[k]=None
    return h,t,policy
def noop_contract(h,t):
    if h['system']!='Darwin' or not t.get('sandbox') or not t.get('python'):return None
    # Exact existing ProcessWorker.doctor command; never run here.
    import json
    q=lambda v:json.dumps(str(v),ensure_ascii=True)
    p='(version 1)(deny default)(allow process-exec (literal '+q(t['python']['path'])+'))(allow file-read-metadata)(allow file-read* (subpath '+q(h['python_prefix'])+') (subpath "/System/Library") (subpath "/usr/lib") (literal "/dev/null"))(allow sysctl-read)(deny network*)(deny process-fork)'
    return dict(argv=[t['sandbox']['path'],'-p',p,t['python']['path'],'-I','-S','-B','-c','print("DATA_WORKER_PROBE")'],environment={'PATH':'/usr/bin:/bin','LANG':'C'},stdin='DEVNULL',timeout_seconds=4,expected_stdout='DATA_WORKER_PROBE\n')
def seatbelt_receipt(h,t,p,doctor,observed_ns,*,origin):
    need(type(h) is dict and set(h)=={'system','release','machine','mac_version','python_version','python_prefix','stdlib','waitid'} and type(h['waitid']) is bool and all(isinstance(v,str) for k,v in h.items() if k!='waitid'),'wrong diagnostic host')
    need(type(p) is dict and set(p)=={'dag_process_worker.py','dag_runner_adapter.py','dag_scheduler.py','data_worker_review.py','dag_linux_qualification.py','dag_worker_runtime.py'} and all(hx(v) for v in p.values()),'exact shipped data-worker policy pins required')
    need(type(t) is dict and (set(t)=={'sandbox','python'} if h['system']=='Darwin' else not t),'foreign installed tool inventory')
    for k,v in t.items():
        if v is not None:need(type(v) is dict and set(v)=={'path','sha256'} and isinstance(v['path'],str) and v['path'].startswith('/') and hx(v['sha256']) and (k!='sandbox' or v['path']=='/usr/bin/sandbox-exec'),'invalid exact runtime executable pin')
    need(type(observed_ns) is int and observed_ns>0 and origin in ('LOCAL_EXISTING_DOCTOR_REPORTED','LOCAL_NOT_RUN'),'invalid diagnostic clock/origin')
    if doctor is not None:
        need(origin=='LOCAL_EXISTING_DOCTOR_REPORTED' and type(doctor) is dict and set(doctor)=={'available','reason'} and type(doctor['available']) is bool and isinstance(doctor['reason'],str) and 0<len(doctor['reason'])<=400,'wrong existing doctor observation')
        need(h['system']=='Darwin' and (not doctor['available'] or h['waitid'] and all(t.values())),'contradictory Seatbelt prerequisite')
    else:need(origin=='LOCAL_NOT_RUN','unobserved doctor cannot be reported')
    blockers=['NO_INDEPENDENT_SEATBELT_RUNTIME_ENROLLED','NO_EXACT_RUNTIME_ISOLATION_OR_PUBLICATION_PROOF']
    if h['system']!='Darwin':blockers.append('HOST_NOT_DARWIN')
    elif doctor is None or not doctor['available']:blockers.append('SEATBELT_NOOP_NOT_RUN_OR_REFUSED')
    else:blockers.append('SEATBELT_NOOP_ONLY')
    if not h['waitid']:blockers.append('REAP_INTERFACE_UNAVAILABLE')
    if any(v is None for v in t.values()):blockers.append('DIAGNOSTIC_TOOL_PIN_MISSING')
    d=dict(format=FORMAT,authority=AUTHORITY,origin=origin,observed_ns=observed_ns,host=h,tools=t,policy=p,noop=noop_contract(h,t),doctor=doctor,required_independent_runtime=L.REQUIRED.copy(),blockers=blockers,available=False,may_launch=False,parallel_enabled=False,actual_isolation_verified=False,production_eligible=False)
    return d|{'receipt_sha256':digest(d)}
def capture_seatbelt(doctor_result=None):
    # Do not execute another probe. The caller supplies the existing
    # ProcessWorker.doctor observation, or omit for read-only inventory.
    h,t,p=inventory()
    return seatbelt_receipt(h,t,p,doctor_result,time.time_ns(),origin='LOCAL_EXISTING_DOCTOR_REPORTED' if doctor_result is not None else 'LOCAL_NOT_RUN')
def verify_receipt(d,*,host,tools,policy):
    need(type(d) is dict,'required exact Seatbelt diagnostic receipt')
    want=seatbelt_receipt(host,tools,policy,d['doctor'],d['observed_ns'],origin=d['origin'])
    need(want==d,'altered/stale Seatbelt diagnostic host/runtime/policy')
    return want
def stage_scope(s):
    Lc=s.launch
    return dict(stage_id=Lc.stage_id,definition_sha256=Lc.definition_sha256,capability=asdict(s.capability),outputs=[list(v) for v in Lc.outputs])
def runtime_shape(d,receipt,identity,source_sha,stage,runtime,*,now_ns):
    need(type(d) is dict and set(d)=={'format','project_identity','source_scope_sha256','stage','report_sha256','runtime','tested_ns','capability','probes','reviewer'},'exact independent Seatbelt runtime qualification fields')
    need(d['format']==RUNTIME_FORMAT and d['project_identity']==identity and d['source_scope_sha256']==source_sha and hx(source_sha) and d['stage']==stage,'foreign exact source/project/stage')
    need(d['report_sha256']==receipt['receipt_sha256'] and hx(d['report_sha256']),'foreign current Seatbelt diagnostic')
    wait(receipt['host']['system']=='Darwin' and receipt['origin']=='LOCAL_EXISTING_DOCTOR_REPORTED' and receipt['doctor']['available'] is True,'current strict Seatbelt probe not established')
    r=d['runtime'];need(type(r) is dict and set(r)==RUNTIME_KEYS and all(hx(v) for v in r.values()) and r==runtime,'foreign exact runtime/loader/profile family')
    need(r['sandbox_executable_sha256']==receipt['tools']['sandbox']['sha256'] and r['python_executable_sha256']==receipt['tools']['python']['sha256'] and r['backend_sha256']==receipt['policy']['dag_process_worker.py'] and r['profile_generator_sha256']==digest(receipt['policy']),'approved runtime differs from observed executable/profile generator')
    t=d['tested_ns'];need(type(t) is int and receipt['observed_ns']<=t<=now_ns and now_ns-t<=MAX_AGE_NS,'runtime qualification expired or future')
    need(isinstance(d['capability'],str) and d['capability'],'missing independent runtime verifier')
    probes=d['probes'];need(type(probes) is list and [p.get('id') for p in probes]==list(L.REQUIRED),'omitted/reordered/foreign runtime obligations')
    seen_cmd=set();seen_ev=set()
    for x in probes:
        need(type(x) is dict and set(x)=={'id','status','command_sha256','evidence_sha256','profile_sha256','started_ns','finished_ns','all_processes_reaped'},'wrong independent runtime probe fields')
        need(x['status']=='PASS_INDEPENDENTLY_OBSERVED' and x['all_processes_reaped'] is True and x['profile_sha256']==r['tested_profile_sha256'] and hx(x['command_sha256']) and hx(x['evidence_sha256']) and x['command_sha256'] not in seen_cmd and x['evidence_sha256'] not in seen_ev,'unobserved, duplicate, foreign profile or unreaped runtime probe')
        need(type(x['started_ns']) is type(x['finished_ns']) is int and receipt['observed_ns']<=x['started_ns']<=x['finished_ns']<=t,'foreign probe observation time')
        seen_cmd.add(x['command_sha256']);seen_ev.add(x['evidence_sha256'])
    return d
def review_facts(m,d):
    from studio import signer as SG
    return SG.facts(action='review-independent-seatbelt-data-worker-runtime',project=m.project,artifact=d['stage']['capability']['id'],version=d['stage']['capability']['version'],fingerprint=d['stage']['capability']['fingerprint'],sha256=d['stage']['capability']['sha256'],gate='seatbelt-data-worker-runtime',rule_version=RUNTIME_FORMAT,entity=d['capability'],unit='runtime-obligation',units=list(L.REQUIRED),decision='PASS',evidence=digest({k:v for k,v in d.items() if k!='reviewer'}))
def signed_runtime_review(m,d,owner_key):
    from studio import signer as SG,source_review_identity as SRI
    s=d['reviewer'];wait(isinstance(s,dict),'independent runtime reviewer missing')
    want=review_facts(m,d);need(set(s)==set(SG.FORM)|{'sig'} and all(s.get(k)==v for k,v in want.items() if k not in ('signer','key_id','event','time')),'foreign runtime signature scope')
    reviewer=SRI.role(m,s,'reviewer');return SRI.apart(reviewer,owner_key)
def check_spec(s,profile_hash,command,env,boot_hash,script_hash):
    need(s.profile_sha256==profile_hash and s.boot_sha256==boot_hash and s.command==command and s.env==env and hx(script_hash),'effective fixed profile/command/environment changed')
def current_attempt(m,s):
    """Fresh actual effective profile rederivation. Qualification of the
    profile generator is not permission to accept an arbitrary profile."""
    import dag_process_worker as W
    import manager as M
    Lc=s.launch;need(W.hash_file(Lc.input_file)==Lc.input_sha256,'private selected snapshot changed')
    rows=M.strict(Lc.input_file.read_bytes());need(type(rows) is dict,'invalid private snapshot')
    A=m.d['artifacts'];ids=set(rows)|set().union(*(m._all_upstream(k) for k in rows))
    need(all(A[k]['kind'] in ('data','report','code') and m.file(k).suffix.lower() in W.EXT|{'.py'} for k in ids),'non-data registered source in effective attempt')
    actual=M.read_tree(m,rows);paths=[]
    for k in rows:
        if rows[k].get('path')!=str(m.file(k).resolve()):raise ValueError('foreign private source path')
        paths.append(m.file(k).resolve())
    for k in actual:
        p=m.file(k).resolve()
        if p not in paths:paths.append(p)
    need(tuple(sorted(actual.values(),key=lambda r:r.id))==s.refs and all(r.id not in actual for r in Lc.guard_refs),'foreign selected or guard-visible effective input')
    need(s.runtime==Lc.output.parent/'runtime' and (s.script,s.boot,s.profile,s.stdout,s.stderr)==tuple(s.runtime/x for x in ('worker.py','bootstrap.py','policy.sb','stdout.log','stderr.log')),'foreign private runtime paths')
    for path in (s.runtime,s.script,s.boot,s.profile,s.stdout,s.stderr):W.exact_path(path)
    profile=W.profile_for(s.runtime,Lc.output,Lc.view,Lc.input_file,paths,s.stdout,s.stderr,Lc.outputs)
    ph=M.AC.sha(profile.encode());bh=M.AC.sha(W.BOOTSTRAP.encode());sh=W.D.Ref.from_dict(s.cap['script']).sha256
    need(W.hash_file(s.profile)==ph and W.hash_file(s.boot)==bh and W.hash_file(s.script)==sh,'actual private profile/bootstrap/script bytes differ')
    need(len(s.command)>=11 and s.command[10].isdigit() and 0<int(s.command[10])<=s.cap['max_seconds'],'foreign bounded runtime limit')
    command=(str(W.SANDBOX),'-f',str(s.profile),str(W.PY),'-I','-S','-B',str(s.boot),str(s.script),str(s.cap['max_output_bytes']),s.command[10],*W.args_of(s.cap,Lc))
    check_spec(s,ph,command,W.private_env(s.runtime),bh,sh)
    return dict(profile_sha256=ph,command_sha256=digest(list(command)),environment_sha256=digest(s.env),bootstrap_sha256=bh,script_sha256=sh,input_sha256=Lc.input_sha256,attempt_id=Lc.attempt_id,stage=stage_scope(s))
def guard_document(m,s,ref):
    import manager as M,dag_scheduler as D
    wait(isinstance(ref,D.Ref),'required independently pinned runtime receipt guard')
    need(ref in s.launch.guard_refs and all(r.id!=ref.id for r in s.refs) and M.fresh_ref(m,ref.id)==ref,'runtime receipt must be current guard-only dependency')
    a=m.d['artifacts'][ref.id];need(a['kind']=='data' and not a['draft'] and m.file(ref.id).suffix=='.json','wrong runtime receipt metadata kind')
    path=m.file(ref.id);need(path.stat().st_size<=4*1024*1024,'runtime receipt metadata exceeds cap')
    raw=path.read_bytes();need(M.AC.sha(raw)==ref.sha256 and M.fresh_ref(m,ref.id)==ref,'runtime receipt bytes changed during read')
    return M.strict(raw)
def require_start(m,s,qualification_ref=None,diagnostic_ref=None):
    """Fixed effective verifier hook for actual ProcessWorker.start only.
    No callable/caller fixture acceptance, and no process or fallback here.
    """
    from studio import signer as SG
    wait(qualification_ref is not None and diagnostic_ref is not None,'missing exact independent runtime qualification/diagnostic guards')
    wait(m.trust.resolve()==SG.PINNED.resolve() and m.source_ok(),'current pinned source permission required')
    q=guard_document(m,s,qualification_ref);d=guard_document(m,s,diagnostic_ref)
    need(qualification_ref!=diagnostic_ref and not qualification_ref.id.startswith('src:') and {x['id'] for x in m.d['artifacts'][qualification_ref.id]['parents']}=={diagnostic_ref.id},'runtime proof must directly derive from exact diagnostic guard, not self-referential source root')
    if platform.system()=='Linux':return L.require_runtime(m,q,d)
    wait(platform.system()=='Darwin','unsupported data-worker host')
    h,t,p=inventory();verify_receipt(d,host=h,tools=t,policy=p)
    wait(d['origin']=='LOCAL_EXISTING_DOCTOR_REPORTED' and d['doctor']['available'] is True,'strict Seatbelt unavailable/refused; no fallback')
    cap=CAPABILITIES.get(q.get('capability'));wait(cap is not None,'actual independent Seatbelt data-worker runtime not enrolled')
    scope=m.source_scope();runtime_shape(q,d,scope['identity'],digest(scope),stage_scope(s),cap,now_ns=time.time_ns())
    signed_runtime_review(m,q,m.d['source']['key_id'])
    attempt=current_attempt(m,s)
    wait(_OBSERVED.get((str(Path(m.path).resolve()),q['report_sha256']))==digest(q),'actual independent calibrated runtime measurements unavailable')
    # Per-attempt proof must be separately observed, even after the generic
    # runtime qualification. Neither doctor nor static source verifies it.
    wait(_OBSERVED.get((str(Path(m.path).resolve()),attempt['attempt_id']))==digest(attempt),'actual independently observed private attempt containment unavailable')
    raise Hold('actual independently verified Seatbelt transport not enrolled')
