"""Read-only Linux data-worker prerequisite receipt. No launch or fallback.

Namespace/no-op probes may diagnose host capability, but cannot establish
actual reviewed stage isolation. All reports, including all-success controls,
remain explicitly unavailable for execution. No code/art/provider inputs are
accessed, and only the existing fixed no-op probes can be invoked explicitly.
"""
import hashlib,json,os,platform,stat,sys,time
from types import MappingProxyType
from pathlib import Path
try:
    from studio import dag_sandbox_preflight as BASE
except ImportError:
    import dag_sandbox_preflight as BASE

FORMAT='dag-linux-prerequisite-1';AUTHORITY='DIAGNOSTIC_ONLY_NO_BACKEND_NO_FALLBACK'
TOOL_PATHS={'bwrap':'/usr/bin/bwrap','unshare':'/usr/bin/unshare','true':'/usr/bin/true','prlimit':'/usr/bin/prlimit','setpriv':'/usr/bin/setpriv'}
PROBE_NAMES=('bubblewrap_strict','unshare_namespace_only')
REQUIRED={
    'exact_runtime_and_policy':'Independently tested executable/stdlib/loader and shipped backend/profile/seccomp hashes on this host, no caller commands.',
    'exact_private_read_roster':'Immutable selected registered data/code only; no grant for host root/home, guard or credential files.',
    'exact_private_write_roster':'Only declared bounded stage outputs, no extra files, symlinks, device files or escaped attempts.',
    'deny_network':'Actual inability to create/connect sockets or reach network, including inherited descriptors.',
    'deny_fork_exec':'Actual inability to fork/clone/exec arbitrary processes; no namespace-only substitution.',
    'private_environment':'Exact private cwd/home/temp and no inherited auth/credentials or provider/media commands.',
    'bounded_runtime_reap':'Verified time/CPU/file/fd/memory bounds and entire process group/namespace reaped on success/failure/timeout.',
    'independent_actual_publication':'Current reviewed standalone capability and independent actual runner stage publication, stale source/dependency and malformed output refusal.'
}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(d):return hashlib.sha256(canon(d)).hexdigest()
def hx(x):return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def file_pin(path):
    p=Path(path);need(p.is_absolute() and p.resolve(strict=True)==p and not p.is_symlink(),'noncanonical diagnostic tool path')
    flags=os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK;fd=os.open(p,flags)
    try:
        st=os.fstat(fd);need(stat.S_ISREG(st.st_mode) and 0<st.st_size<=64*1024*1024,'unsupported diagnostic tool size')
        h=hashlib.sha256();n=0
        while True:
            b=os.read(fd,1024*1024)
            if not b:break
            n+=len(b);need(n<=st.st_size,'diagnostic tool changed');h.update(b)
        key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode)
        need(n==st.st_size and key(st)==key(os.fstat(fd))==key(p.stat()) and p.resolve()==p,'diagnostic tool changed during hashing')
        return dict(path=str(p),sha256=h.hexdigest())
    finally:os.close(fd)
def policy_pins():
    return {p.name:file_pin(p)['sha256'] for p in (Path(BASE.__file__).resolve(),Path(__file__).resolve())}
def commands(mounts):
    need(type(mounts) is list and mounts==[d for d in ('/usr','/lib','/lib64') if d in mounts],'foreign diagnostic loader roots')
    b=['/usr/bin/bwrap','--unshare-all','--die-with-parent','--new-session']
    for d in mounts:b+=['--ro-bind',d,d]
    b+=['--proc','/proc','--dev','/dev','/usr/bin/true']
    return dict(bubblewrap_strict=b,unshare_namespace_only=['/usr/bin/unshare','--user','--map-current-user','--mount','--net','--pid','--fork','--kill-child','--propagation','private','/usr/bin/true'])
def inventory():
    h=dict(system=platform.system(),release=platform.release(),machine=platform.machine(),python_version=platform.python_version(),waitid=all(hasattr(os,k) for k in ('waitid','WNOWAIT','WEXITED','WNOHANG','killpg')),restriction={})
    if h['system']!='Linux':return h,{},[],policy_pins()
    try:
        fields={'CapEff','NoNewPrivs','Seccomp','Seccomp_filters'}
        for line in Path('/proc/self/status').read_text().splitlines():
            k,sep,v=line.partition(':')
            if sep and k in fields:h['restriction'][k]=v.strip()
    except OSError:pass
    tools={}
    for k,p in {**TOOL_PATHS,'python':str(Path(sys.executable).resolve())}.items():
        try:tools[k]=file_pin(Path(p)) if os.access(p,os.X_OK) else None
        except (OSError,ValueError):tools[k]=None
    return h,tools,[x for x in ('/usr','/lib','/lib64') if Path(x).is_dir()],policy_pins()
def validate_shape(host,tools,mounts,policy,probes,observed_ns):
    need(type(host) is dict and set(host)=={'system','release','machine','python_version','waitid','restriction'} and all(isinstance(host[k],str) and host[k] for k in ('system','release','machine','python_version')) and type(host['waitid']) is bool,'invalid host diagnostic identity')
    r=host['restriction'];need(type(r) is dict and set(r)<={'CapEff','NoNewPrivs','Seccomp','Seccomp_filters'} and all(isinstance(v,str) and v for v in r.values()),'invalid host restriction metadata')
    need(type(policy) is dict and set(policy)=={'dag_sandbox_preflight.py','dag_linux_qualification.py'} and all(hx(v) for v in policy.values()),'exact diagnostic implementation pins required')
    need(type(observed_ns) is int and observed_ns>0,'invalid observation clock')
    need(type(tools) is dict and type(probes) is dict,'invalid diagnostic evidence')
    if host['system']!='Linux':
        need(not tools and not mounts and not probes,'foreign Linux probe evidence on non-Linux host');return
    need(set(tools)==set(TOOL_PATHS)|{'python'} and set(probes)==set(PROBE_NAMES),'missing/foreign diagnostic tool/probe roster')
    for k,v in tools.items():
        if v is None:continue
        need(type(v) is dict and set(v)=={'path','sha256'} and isinstance(v['path'],str) and v['path'].startswith('/') and hx(v['sha256']) and (k=='python' or v['path']==TOOL_PATHS[k]),'foreign diagnostic executable pin')
    cmds=commands(mounts)
    for k,p in probes.items():
        need(type(p) is dict and set(p)=={'status','exit_code','detail'} and p['status'] in ('PASS_NOOP','REFUSED','UNAVAILABLE','NOT_RUN') and isinstance(p['detail'],str) and len(p['detail'])<=240,'invalid bounded no-op result')
        e=p['exit_code'];need(type(e) is int and ((e==0)==(p['status']=='PASS_NOOP')) if p['status'] in ('PASS_NOOP','REFUSED') else e is None,'contradictory no-op result')
        if p['status'] in ('PASS_NOOP','REFUSED'):need(tools[Path(cmds[k][0]).name] is not None and tools['true'] is not None,'probe executable pin unavailable')
def report(host,tools,mounts,policy,probes,observed_ns,*,origin):
    validate_shape(host,tools,mounts,policy,probes,observed_ns)
    need(origin in ('LOCAL_FIXED_NOOPS','LOCAL_NOT_RUN','REMOTE_REPORTED_DIAGNOSTIC'),'unknown report origin')
    if origin=='LOCAL_NOT_RUN':need(all(x['status']=='NOT_RUN' for x in probes.values()),'not-run record has probe outcome')
    blockers=['NO_INDEPENDENT_LINUX_BACKEND_ENROLLED','NO_EXACT_RUNTIME_ISOLATION_OR_PUBLICATION_PROOF']
    if host['system']!='Linux':blockers.append('HOST_NOT_LINUX')
    else:
        if probes['bubblewrap_strict']['status']!='PASS_NOOP':blockers.append('STRICT_BWRAP_UNAVAILABLE_OR_REFUSED')
        else:blockers.append('STRICT_BWRAP_NOOP_ONLY')
        if probes['unshare_namespace_only']['status']=='PASS_NOOP':blockers.append('UNSHARE_NAMESPACE_ONLY_NOT_FALLBACK')
        if not host['waitid']:blockers.append('REAP_INTERFACE_UNAVAILABLE')
        if any(v is None for v in tools.values()):blockers.append('DIAGNOSTIC_TOOL_PIN_MISSING')
    d=dict(format=FORMAT,authority=AUTHORITY,origin=origin,observed_ns=observed_ns,host=host,tools=tools,policy=policy,mounts=mounts,commands=commands(mounts) if host['system']=='Linux' else {},probes=probes,required_independent_runtime=REQUIRED.copy(),blockers=blockers,available=False,may_launch=False,parallel_enabled=False,actual_isolation_verified=False,production_eligible=False)
    return {**d,'receipt_sha256':digest(d)}
def verify_receipt(d,*,host,tools,mounts,policy):
    # Reproducibility only; even a matching report cannot authorize a backend.
    need(type(d) is dict,'missing diagnostic receipt')
    want=report(host,tools,mounts,policy,d['probes'],d['observed_ns'],origin=d['origin'])
    need(want==d,'stale host/tool/policy or altered diagnostic receipt')
    return want
def capture(*,fixed_noops=False):
    need(type(fixed_noops) is bool,'explicit diagnostic switch required')
    h,t,m,p=inventory()
    if h['system']!='Linux':return report(h,t,m,p,{},time.time_ns(),origin='LOCAL_NOT_RUN')
    if not fixed_noops:
        r={k:dict(status='NOT_RUN',exit_code=None,detail='no-op not requested') for k in PROBE_NAMES};origin='LOCAL_NOT_RUN'
    else:
        # Original supplied strict probes only, no retries/escalations/fallback.
        observed=BASE.inspect_linux();r=observed['probes'];origin='LOCAL_FIXED_NOOPS'
        need(observed['available'] is False and observed['platform']=='Linux','unexpected legacy diagnostic authority')
        need((h,t,m,p)==inventory(),'host/tool/policy changed during diagnostic probes')
    return report(h,t,m,p,r,time.time_ns(),origin=origin)
# Actual execution requires a separate independently enrolled runtime
# qualification, not this doctor's self-reported no-op. There is no real
# verifier/backend here. Never enroll from a supplied signed document.
RUNTIME_FORMAT='dag-linux-runtime-qualification-1'
RUNTIME_KEYS={'backend_sha256','sandbox_executable_sha256','python_executable_sha256','stdlib_loader_manifest_sha256','profile_sha256','seccomp_sha256','read_write_policy_sha256','supervisor_sha256'}
CAPABILITIES=MappingProxyType({})
_OBSERVED={}
MAX_AGE_NS=24*60*60*1_000_000_000
class Hold(ValueError):pass
def wait(ok,msg):
    if not ok:raise Hold(msg)

def runtime_shape(d,report,project_identity,source_sha,expected_runtime,*,now_ns):
    need(type(d) is dict and set(d)=={'format','project_identity','source_scope_sha256','report_sha256','runtime','tested_ns','capability','probes','reviewer'},'exact independent Linux runtime qualification fields required')
    need(d['format']==RUNTIME_FORMAT and d['project_identity']==project_identity and d['source_scope_sha256']==source_sha and hx(source_sha),'foreign source/project scope')
    need(d['report_sha256']==report['receipt_sha256'] and hx(d['report_sha256']),'foreign observed Linux diagnostic report')
    wait(report['host']['system']=='Linux' and report['origin']=='LOCAL_FIXED_NOOPS' and report['probes']['bubblewrap_strict']['status']=='PASS_NOOP','actual strict Linux no-op not available; no other namespace fallback')
    r=d['runtime'];need(type(r) is dict and set(r)==RUNTIME_KEYS and all(hx(v) for v in r.values()) and r==expected_runtime,'foreign backend/runtime/stdlib/profile/seccomp/supervisor policy')
    need(r['sandbox_executable_sha256']==report['tools']['bwrap']['sha256'] and r['python_executable_sha256']==report['tools']['python']['sha256'],'runtime executable differs from observed host')
    t=d['tested_ns'];need(type(t) is int and report['observed_ns']<=t<=now_ns and now_ns-t<=MAX_AGE_NS,'runtime qualification stale or future')
    need(isinstance(d['capability'],str) and d['capability'],'missing independent Linux runtime verifier identity')
    probes=d['probes'];need(type(probes) is list and [p.get('id') for p in probes]==list(REQUIRED),'omitted/reordered/foreign independent runtime obligations')
    commands=set();evidence=set()
    for p in probes:
        need(type(p) is dict and set(p)=={'id','status','command_sha256','evidence_sha256','started_ns','finished_ns','all_processes_reaped'},'invalid independent runtime probe scope')
        need(p['status']=='PASS_INDEPENDENTLY_OBSERVED' and p['all_processes_reaped'] is True and hx(p['command_sha256']) and hx(p['evidence_sha256']) and p['command_sha256'] not in commands and p['evidence_sha256'] not in evidence,'failed, duplicate or unobserved runtime evidence')
        need(type(p['started_ns']) is type(p['finished_ns']) is int and report['observed_ns']<=p['started_ns']<=p['finished_ns']<=t,'foreign independent runtime probe clock')
        commands.add(p['command_sha256']);evidence.add(p['evidence_sha256'])
    return d

def runtime_facts(m,d):
    from studio import signer as SG
    return SG.facts(action='review-independent-linux-data-worker-runtime',project=m.project,artifact='linux-runtime',version=1,fingerprint=d['report_sha256'],sha256=digest({k:v for k,v in d.items() if k!='reviewer'}),gate='linux-data-worker-runtime',rule_version=RUNTIME_FORMAT,entity=d['capability'],unit='runtime-obligation',units=list(REQUIRED),decision='PASS',evidence=digest(d['probes']))

def signed_runtime_review(m,d,owner_key):
    from studio import signer as SG,source_review_identity as SRI
    sig=d['reviewer'];wait(isinstance(sig,dict),'independent runtime reviewer missing')
    want=runtime_facts(m,d)
    need(set(sig)==set(SG.FORM)|{'sig'} and all(sig.get(k)==v for k,v in want.items() if k not in ('signer','key_id','event','time')),'foreign/stale runtime signature scope')
    reviewer=SRI.role(m,sig,'reviewer');SRI.apart(reviewer,owner_key)
    return reviewer

def require_runtime(m,d,diagnostic):
    """Future ProcessWorker hook. Will HOLD until actual separate runtime
    verifier/backend is shipped, enrolled and independently observed. No
    process launch, proof from fixture callbacks or weaker fallback."""
    from studio import signer as SG
    wait(m.trust.resolve()==SG.PINNED.resolve() and m.source_ok(),'current pinned owner source scope required')
    h,t,mounts,pol=inventory();verify_receipt(diagnostic,host=h,tools=t,mounts=mounts,policy=pol)
    wait(h['system']=='Linux' and diagnostic['origin']=='LOCAL_FIXED_NOOPS' and diagnostic['probes']['bubblewrap_strict']['status']=='PASS_NOOP','strict current Linux sandbox probe unavailable')
    cap=CAPABILITIES.get(d.get('capability'));wait(cap is not None,'actual independent Linux data-worker runtime/backend not enrolled')
    scope=m.source_scope();runtime_shape(d,diagnostic,scope['identity'],digest(scope),cap,now_ns=time.time_ns())
    signed_runtime_review(m,d,m.d['source']['key_id'])
    wait(_OBSERVED.get((str(Path(m.path).resolve()),d['report_sha256']))==digest(d),'actual same-process independent qualified runtime measurements unavailable')
    # No launch route exists; even an eventual receipt is not a runner.
    raise Hold('Linux isolated data-worker execution backend not implemented')

if __name__=='__main__':
    need(sys.argv[1:] in ([],['--fixed-noops']),'only fixed no-op diagnostic switch supported')
    print(json.dumps(capture(fixed_noops=bool(sys.argv[1:])),sort_keys=True,indent=2))
