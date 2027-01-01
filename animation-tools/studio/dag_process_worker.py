"""Optional fail-closed local DATA-ONLY subprocess backend.

This is deliberately not a media/provider worker. It accepts only an independently
pinned and reviewed registered capability for a single standalone Python script,
exact command args, exact stage definition and declared JSON/text outputs. It
copies the reviewed code into a private read-only runtime, uses isolated Python
without site packages, no inherited credentials, denies network/fork and writes
outside the attempt output with macOS Seatbelt. No fallback to unsandboxed
execution. Real sandbox availability is probed; nested sandbox restrictions may
make this backend unavailable. A reviewed code hash is necessary, not sufficient
to prove semantic data-only behavior; caller must independently review code and
capability. More general workers need a different independently accepted backend.
"""
from dataclasses import dataclass
from pathlib import Path
import ast,json,math,os,platform,signal,stat,subprocess,sys,sysconfig,time
ROOT=Path(__file__).resolve().parent
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
import dag_scheduler as D
import dag_runner_adapter as A
import manager as M
from manifest import Manifest
import run as RUN
FORMAT='data-worker-capability-1'
AUTHORITY='REVIEWED_DATA_ONLY_LOCAL_NO_MEDIA_NO_PROVIDER'
SANDBOX=Path('/usr/bin/sandbox-exec')
PY=Path(sys.executable).resolve()
MAX_FILE=16*1024*1024;MAX_TOTAL=64*1024*1024
EXT={'.json','.txt','.csv','.md'}
SAFE_IMPORTS={'json','csv','math','statistics','decimal','fractions','collections','itertools','functools','operator','re','string','datetime','pathlib','hashlib','typing','dataclasses','sys','heapq','bisect','enum','unicodedata','textwrap'}
FORBIDDEN_CALLS={'eval','exec','compile','__import__','system','popen','fork','forkpty','spawn','execv','execve','connect','urlopen','request','dlopen'}
class WorkerError(ValueError):pass
def need(ok,why):
    if not ok:raise WorkerError(why)
def exact_path(p):
    p=Path(p);need(p.is_absolute() and p.resolve()==p and not p.is_symlink(),'path not canonical or symlinked');return p
def hash_file(p):
    return M.AC.sha(Path(p).read_bytes())
def q(s):return json.dumps(str(s),ensure_ascii=True)
def cap_fields(d):
    M.exact_fields(d,'format authority stage_id definition_sha256 script code_refs command_args declared_cwd outputs max_output_bytes max_seconds','data worker capability')
    need(d['format']==FORMAT and d['authority']==AUTHORITY and D.token(d['stage_id']) and D.sha(d['definition_sha256']),'wrong capability identity/authority')
    ref=D.Ref.from_dict(d['script']);refs=tuple(D.Ref.from_dict(x) for x in d['code_refs'])
    need(refs==(ref,),'only independently reviewed standalone single-file code closure supported')
    need(isinstance(d['command_args'],list) and all(isinstance(x,str) and '\x00' not in x and '\n' not in x for x in d['command_args']),'invalid approved command args')
    need(isinstance(d['outputs'],list) and d['outputs'],'exact declared data outputs required')
    outs=[]
    for o in d['outputs']:
        M.exact_fields(o,'id path','data output');v=D.Output(**o)
        need(Path(v.path).suffix.lower() in EXT,'non-data output format refused');outs.append((v.id,v.path))
    need(len({x[0] for x in outs})==len(outs) and len({D.pathkey(x[1]) for x in outs})==len(outs),'duplicate capability outputs')
    need(type(d['max_output_bytes']) is int and 0<d['max_output_bytes']<=MAX_FILE and len(outs)*d['max_output_bytes']<=MAX_TOTAL,'invalid aggregate output size cap')
    need(type(d['max_seconds']) is int and 0<d['max_seconds']<=300,'data worker time cap must be <=300s')
    return ref,tuple(outs)
def conservative_source_check(b):
    # A deliberately narrow additional screen, not a proof of arbitrary Python
    # behavior. A human/independent builder still reviews the exact pinned code;
    # the process sandbox and output allowlist are mandatory.
    need(isinstance(b,bytes) and 0<len(b)<=1024*1024,'reviewed script size outside bound')
    try:t=ast.parse(b)
    except (SyntaxError,ValueError) as e:raise WorkerError('reviewed script cannot be parsed') from e
    for v in ast.walk(t):
        if isinstance(v,ast.Import):need(all(x.name.split('.')[0] in SAFE_IMPORTS for x in v.names),'script imports non-data-only module')
        if isinstance(v,ast.ImportFrom):need(v.level==0 and (v.module or '').split('.')[0] in SAFE_IMPORTS,'script imports non-data-only module')
        if isinstance(v,ast.Call):
            name=v.func.id if isinstance(v.func,ast.Name) else v.func.attr if isinstance(v.func,ast.Attribute) else None
            need(name not in FORBIDDEN_CALLS,'script contains explicitly disallowed dynamic/process/provider call')

def args_of(d,L):
    out=[];markers={'{inputs}':str(L.input_file),'{out}':str(L.view),'{stage}':str(L.output)}
    for raw in d['command_args']:
        arg=raw
        for marker,path in markers.items():arg=arg.replace(marker,path)
        need('{' not in arg and '}' not in arg and '://' not in arg,'foreign argument placeholder or URL')
        if '/' in arg:
            # Every path must be anchored to a private attempt input/view/output.
            # Literal external file/URL, ../ traversal, or shell-style compound
            # path is not an approved argument even if it appears in a record.
            starts=[path for path in markers.values() if arg==path or arg.startswith(path+'/') or ('='+path) in arg]
            need(len(starts)==1,'argument does not refer to exact private attempt path')
            base=starts[0];suffix=arg[arg.index(base)+len(base):]
            if suffix:need(suffix.startswith('/') and D.pathkey(suffix[1:]),'noncanonical private argument path')
        need(not any(x in arg for x in ('\x00','\n','\r')),'unsafe argument')
        out.append(arg)
    return tuple(out)

# The bootstrap is a fixed backend implementation, not caller supplied code.
# It sets per-file/CPU/fd limits before running exact copied reviewed source.
BOOTSTRAP='''import os,resource,sys
source=sys.argv[1]; cap=int(sys.argv[2]); seconds=int(sys.argv[3]); args=sys.argv[4:]
resource.setrlimit(resource.RLIMIT_FSIZE,(cap,cap))
resource.setrlimit(resource.RLIMIT_CPU,(seconds,seconds+1))
resource.setrlimit(resource.RLIMIT_NOFILE,(64,64))
sys.argv=[source,*args]
with open(source,'rb') as f:code=compile(f.read(),source,'exec')
exec(code,{"__name__":"__main__","__file__":source,"__package__":None})
'''
@dataclass
class Spec:
    launch:A.Launch
    cap:dict
    runtime:Path
    script:Path
    boot:Path
    profile:Path
    stdout:Path
    stderr:Path
    command:tuple[str,...]
    env:dict
    refs:tuple[D.Ref,...]
    capability:D.Ref
    profile_sha256:str
    boot_sha256:str

@dataclass
class Handle:
    spec:Spec
    process:object
    pid:int
    started:float
    done:bool=False

def profile_for(runtime,output,view,input_file,input_paths,stdout,stderr,outputs):
    # Python runtime and system loader only; no user home, broad repo or
    # site-packages access. Allow metadata traversal, not file contents.
    std=Path(sysconfig.get_path('stdlib')).resolve();prefix=Path(sys.base_prefix).resolve()
    runtime_reads=[runtime,view,std,Path('/System/Library'),Path('/usr/lib'),Path('/Library/Apple/System/Library')]
    exact_reads=[PY,input_file,Path('/dev/null'),Path('/dev/urandom'),*input_paths]
    # Framework executable/dylib paths are within this version. Restrict the
    # standard library's site-packages separately (isolated Python also -S).
    runtime_reads.append(prefix/'lib')
    loader=[p for p in (prefix/'Python',prefix/'lib'/'libpython3.13.dylib') if p.exists()]
    exact_reads.extend(loader)
    ancestors=set()
    for p in [*runtime_reads,*exact_reads,output,stdout,stderr]:ancestors.update(p.parents)
    rows=['(version 1)','(deny default)',f'(allow process-exec (literal {q(PY)}))','(deny process-fork)','(deny network*)','(allow sysctl-read)',
          '(allow file-read-metadata '+ ' '.join(f'(literal {q(p)})' for p in sorted(ancestors,key=str))+')',
          '(allow file-read* '+ ' '.join(f'(subpath {q(p)})' for p in runtime_reads)+' '+' '.join(f'(literal {q(p)})' for p in exact_reads)+')',
          f'(deny file-read* (subpath {q(std/"site-packages")}))',
          f'(allow file-read* (subpath {q(output)}))',
          '(allow file-write* '+' '.join(f'(literal {q(output/p)})' for _,p in outputs)+')',
          f'(allow file-write-data (literal {q(stdout)}) (literal {q(stderr)}))']
    return '\n'.join(rows)+'\n'
def private_env(runtime):
    return {'PATH':'/usr/bin:/bin','HOME':str(runtime),'TMPDIR':str(runtime),'LANG':'C','LC_ALL':'C','TZ':'UTC','PYTHONNOUSERSITE':'1','PYTHONDONTWRITEBYTECODE':'1','OMP_NUM_THREADS':'1','OPENBLAS_NUM_THREADS':'1','VECLIB_MAXIMUM_THREADS':'1'}

class ProcessWorker:
    def __init__(self,manifest_path,project,capability_pins,*,verify_capability,clock=time.monotonic,sleep=time.sleep,term_grace=.5,kill_grace=2.,fixture=False,runtime_refs=None):
        need(isinstance(capability_pins,dict) and all(D.token(k) and isinstance(v,D.Ref) for k,v in capability_pins.items()),'independently pinned registered capability roster required')
        from studio.data_worker_review import ReviewedCapability
        need(type(fixture) is bool and (callable(verify_capability) if fixture else type(verify_capability) is ReviewedCapability),'actual data worker requires fixed independent cryptographic reviewer, not caller callback')
        self.fixture=fixture
        self.runtime_refs=dict(runtime_refs or {})
        need(all(k in capability_pins and isinstance(v,tuple) and len(v)==2 and v[0]!=v[1] and all(isinstance(x,D.Ref) for x in v) for k,v in self.runtime_refs.items()),'exact runtime qualification and diagnostic guard pair required')
        self.manifest_path=Path(manifest_path);self.project=project;self.pins=dict(capability_pins);self.verify_capability=verify_capability
        self.clock=clock;self.sleep=sleep;self.term_grace=term_grace;self.kill_grace=kill_grace;self.availability=None
        need(0<term_grace<=5 and 0<kill_grace<=10,'invalid process reap grace')
    def doctor(self):
        if platform.system()=='Linux':
            from dag_sandbox_preflight import inspect_linux
            self.availability=inspect_linux();return self.availability
        if platform.system()!='Darwin' or not SANDBOX.is_file() or not all(hasattr(os,k) for k in ('waitid','WNOWAIT','WEXITED','WNOHANG','killpg')):
            self.availability=dict(available=False,reason='required macOS Seatbelt and non-reaping waitid unavailable');return self.availability
        # Fixed no-op capability probe, NOT a stage command or media creation.
        # Exact sandbox operations must succeed; no fallback if nested sandbox
        # rejects it. Do not expose private environment or inherited credentials.
        p='(version 1)(deny default)(allow process-exec (literal '+q(PY)+'))(allow file-read-metadata)(allow file-read* (subpath '+q(Path(sys.base_prefix).resolve())+') (subpath "/System/Library") (subpath "/usr/lib") (literal "/dev/null"))(allow sysctl-read)(deny network*)(deny process-fork)'
        try:r=subprocess.run([str(SANDBOX),'-p',p,str(PY),'-I','-S','-B','-c','print("DATA_WORKER_PROBE")'],stdin=subprocess.DEVNULL,capture_output=True,timeout=4,env={'PATH':'/usr/bin:/bin','LANG':'C'})
        except (OSError,subprocess.SubprocessError) as e:self.availability=dict(available=False,reason=str(e)[:240]);return self.availability
        ok=r.returncode==0 and r.stdout==b'DATA_WORKER_PROBE\n'
        self.availability=dict(available=ok,reason='Seatbelt availability probe succeeded; actual stage profile remains subject to runtime verification' if ok else 'Seatbelt probe refused: '+r.stderr.decode(errors='replace')[:200])
        return self.availability
    def _validate_launch(self,L):
        need(isinstance(L,A.Launch) and self.clock()<L.deadline,'invalid/expired stage launch')
        need(L.stage_id in self.pins,'no independently registered data-only capability for stage')
        need(dict(L.resources)=={'workers':1,'cpu':1} and len(L.resources)==2,'provider/GPU/extra-process demand not allowed by data worker')
        out=exact_path(L.output);ip=exact_path(L.input_file);view=exact_path(L.view)
        root=out.parent
        need(root.name=='attempt-'+L.attempt_id and ip.parent==view.parent==root and out.name=='work' and view.name=='view' and ip.name=='inputs.json','foreign attempt directories')
        need(out.is_dir() and not any(out.iterdir()) and stat.S_IMODE(ip.stat().st_mode)&0o222==0 and ip.stat().st_nlink==1,'attempt must be empty with read-only private snapshot')
        need(hash_file(ip)==L.input_sha256,'input snapshot changed before launch')
        m=Manifest(self.manifest_path,project=self.project);need(m.d['project']==self.project,'registered project differs')
        pin=self.pins[L.stage_id];need(M.fresh_ref(m,pin.id)==pin,'registered capability bytes/version changed')
        cap=M.strict(m.file(pin.id).read_bytes());ref,outputs=cap_fields(cap)
        need(cap['stage_id']==L.stage_id and cap['definition_sha256']==L.definition_sha256 and outputs==L.outputs,'capability not for exact stage definition or output declaration')
        from studio.data_worker_review import ReviewedCapability
        need(self.fixture or type(self.verify_capability) is ReviewedCapability,'actual review verifier cannot be substituted')
        if not self.fixture:
            review=self.verify_capability.reviews.get(L.stage_id)
            need(review is not None and isinstance(L.guard_refs,tuple) and review in L.guard_refs and all(M.fresh_ref(m,r.id)==r for r in L.guard_refs),'independent review must be an exact current guard-only snapshot dependency')
        cap_digest=M.digest(cap);need(self.verify_capability(m,pin,cap) is True and M.digest(cap)==cap_digest,'capability has no independent unchanged reviewed authority')
        ancestry=M.read_tree(m,[pin.id]);need(ancestry.get(ref.id)==ref and {x['id'] for x in m.d['artifacts'][pin.id]['parents']}=={ref.id},'capability not directly descended from exact reviewed script')
        rec=m.d['artifacts'][ref.id];src=exact_path(m.file(ref.id).resolve());need(rec['kind']=='code' and src.suffix=='.py','capability script must be registered code')
        need(set(RUN.closure(src,{}))=={src},'imported project-local code closure unsupported by standalone data worker')
        need(Path(L.cwd).resolve()==Path(cap['declared_cwd']).resolve(),'stage declared cwd differs from reviewed capability')
        need(len(L.command)>=2 and Path(L.command[0]).resolve()==PY and Path(L.command[1]).resolve()==src and tuple(L.command[2:])==args_of(cap,L),'command differs from exact registered capability')
        rows=M.strict(ip.read_bytes());need(isinstance(rows,dict) and ref.id in rows and pin.id in rows,'private snapshot omitted reviewed script or capability')
        if not self.fixture:need(review.id not in rows,'review evidence is guard-only, not worker-visible input')
        actual=M.read_tree(m,rows);paths=[]
        for i,row in rows.items():
            r=actual[i];a=m.d['artifacts'][i];p=m.file(i).resolve()
            need(row==dict(version=r.version,fingerprint=r.fingerprint,sha256=r.sha256,path=str(p),kind=a['kind'],draft=bool(a.get('draft')),draws=a.get('draws'),parents=a['parents']),'snapshot not exact current registered input '+i)
            need(a['kind'] in ('data','report','code') and p.suffix.lower() in EXT|{'.py'},'media/provider source input not supported by data-only backend')
            paths.append(p)
        need(actual[ref.id]==ref and actual[pin.id]==pin,'snapshot source code/capability not exact reviewed version')
        for i,r in actual.items():
            a=m.d['artifacts'][i];p=m.file(i).resolve();need(a['kind'] in ('data','report','code') and p.suffix.lower() in EXT|{'.py'},'non-data ancestor input refused')
            if p not in paths:paths.append(p)
        need(not stat.S_IMODE(view.stat().st_mode)&0o222,'dependency view is writable')
        for p in view.rglob('*'):
            if p.is_symlink():need(p.resolve() in paths,'dependency view points outside exact registered closure')
            else:need(p.is_dir() and not stat.S_IMODE(p.stat().st_mode)&0o222,'foreign/writable file in dependency view')
        need(self.clock()<L.deadline,'deadline reached while verifying capability')
        return cap,src,paths,tuple(sorted(actual.values(),key=lambda x:x.id)),pin
    def prepare(self,L):
        cap,src,paths,refs,pin=self._validate_launch(L);runtime=L.output.parent/'runtime';need(not runtime.exists(),'worker runtime already exists')
        runtime.mkdir(mode=0o700);script=runtime/'worker.py';boot=runtime/'bootstrap.py'
        b=src.read_bytes();need(M.AC.sha(b)==D.Ref.from_dict(cap['script']).sha256,'script bytes changed before copy');conservative_source_check(b)
        script.write_bytes(b);boot.write_text(BOOTSTRAP);os.chmod(script,0o444);os.chmod(boot,0o444)
        stdout=runtime/'stdout.log';stderr=runtime/'stderr.log';stdout.touch();stderr.touch()
        for _,path in L.outputs:(L.output/path).parent.mkdir(parents=True,exist_ok=True)
        profile=runtime/'policy.sb';profile.write_text(profile_for(runtime,L.output,L.view,L.input_file,paths,stdout,stderr,L.outputs));profile.chmod(0o444)
        # Runtime itself read-only to worker, enforced by profile regardless of
        # filesystem owner. No cwd or home writes.
        runtime.chmod(0o555)
        seconds=max(1,min(cap['max_seconds'],math.ceil(L.deadline-self.clock())))
        cmd=(str(SANDBOX),'-f',str(profile),str(PY),'-I','-S','-B',str(boot),str(script),str(cap['max_output_bytes']),str(seconds),*args_of(cap,L))
        return Spec(L,cap,runtime,script,boot,profile,stdout,stderr,cmd,private_env(runtime),refs,pin,hash_file(profile),hash_file(boot))
    def start(self,L):
        try:
            if not self.fixture:
                runtime=self.runtime_refs.get(L.stage_id)
                need(runtime is not None and all(r in L.guard_refs for r in runtime),'missing exact independent data-worker runtime qualification/diagnostic guards')
            s=self.prepare(L)
            availability=self.doctor() if self.availability is None else self.availability
            need(availability['available'],availability['reason'])
            if self.fixture:
                from unittest.mock import Mock
                need(isinstance(subprocess.Popen,Mock) and isinstance(os.waitid,Mock) and isinstance(os.killpg,Mock),'fixture reviewer cannot launch a real process')
            need(self.clock()<L.deadline,'deadline reached before sandboxed process')
            m=Manifest(self.manifest_path,project=self.project)
            need(all(M.fresh_ref(m,r.id)==r for r in (*s.refs,*L.guard_refs)),'registered selected or guard inputs changed before sandboxed launch')
            if not self.fixture:
                need(self.verify_capability(m,s.capability,s.cap) is True,'independent worker review changed before launch')
                m=Manifest(self.manifest_path,project=self.project)
                from studio import dag_worker_runtime
                need(dag_worker_runtime.require_start(m,s,qualification_ref=runtime[0],diagnostic_ref=runtime[1]) is True,'actual independent runtime admission absent')
            need(hash_file(s.profile)==s.profile_sha256 and hash_file(s.boot)==s.boot_sha256 and hash_file(s.script)==D.Ref.from_dict(s.cap['script']).sha256,'private execution policy or code changed before launch')
        except (WorkerError,M.ManagerError,D.ScheduleError,OSError,ValueError,subprocess.SubprocessError) as e:
            raise D.LaunchRejected(str(e)) from e
        # No generic catch after process creation: an ambiguous launch is
        # fatal to the coordinator, not proof no process survived.
        with s.stdout.open('ab') as out,s.stderr.open('ab') as err:
            try:p=subprocess.Popen(s.command,cwd=s.runtime,env=s.env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,shell=False,start_new_session=True,close_fds=True)
            except (OSError,ValueError) as e:raise D.LaunchRejected(str(e)) from e
        return Handle(s,p,p.pid,self.clock())
    def _wait_status(self,h):
        need(not h.done,'worker handle already reaped')
        return os.waitid(os.P_PID,h.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT)
    def _signal(self,h,sig):
        # Do not signal after reap: leader PID remains held until wait().
        need(not h.done,'cannot signal reaped process')
        try:os.killpg(h.pid,sig)
        except ProcessLookupError:pass
    def _reap(self,h):
        # Leader is exited but intentionally unreaped, holding its PID. Kill
        # residual group members BEFORE reaping the leader.
        need(self._wait_status(h) is not None,'process not yet terminal')
        self._signal(h,signal.SIGKILL);rc=h.process.wait(timeout=self.kill_grace);h.done=True
        # Do not send signals after reaping (PID could be reused). If a group
        # still exists, require explicit reconciliation; no false reaped.
        end=self.clock()+self.kill_grace
        while True:
            try:os.killpg(h.pid,0)
            except ProcessLookupError:return rc
            if self.clock()>=end:raise WorkerError('process group disappearance not verified')
            self.sleep(.02)
    def _outputs(self,s):
        L=s.launch
        need(hash_file(L.input_file)==L.input_sha256 and hash_file(s.script)==D.Ref.from_dict(s.cap['script']).sha256,'worker mutated inputs/code')
        m=Manifest(self.manifest_path,project=self.project);need(all(M.fresh_ref(m,r.id)==r for r in s.refs),'registered input/capability changed during attempt')
        expect={p for _,p in L.outputs};got=set();n=0;dirs={str(p) for f in expect for p in Path(f).parents if str(p)!='.'}
        for p in L.output.rglob('*'):
            mode=p.lstat().st_mode
            need(not stat.S_ISLNK(mode) and (stat.S_ISDIR(mode) or (stat.S_ISREG(mode) and p.stat().st_nlink==1)),'unsafe output object')
            if p.is_dir():need(str(p.relative_to(L.output)) in dirs,'unexpected output directory');continue
            k=str(p.relative_to(L.output));need(k in expect,'unexpected output '+k);got.add(k)
            size=p.stat().st_size;n+=size;need(0<size<=s.cap['max_output_bytes'] and n<=MAX_TOTAL,'data output cap exceeded')
            raw=p.read_bytes()
            if p.suffix.lower()=='.json':M.strict(raw)
            else:
                txt=raw.decode('utf-8');need('\x00' not in txt,'binary output refused')
        need(got==expect,'missing declared data outputs')
    def poll(self,h):
        need(isinstance(h,Handle) and not h.done,'invalid worker handle')
        if self._wait_status(h) is None:
            if self.clock()>=min(h.spec.launch.deadline,h.started+h.spec.cap['max_seconds']):return self.cancel(h)
            return None
        rc=self._reap(h)
        if rc==0:
            try:self._outputs(h.spec)
            except Exception as e:return A.Exit(1,True,str(e))
        detail='' if rc==0 else h.spec.stderr.read_bytes()[-4096:].decode(errors='replace')
        return A.Exit(rc,True,detail)
    def cancel(self,h):
        need(isinstance(h,Handle) and not h.done,'invalid worker handle to cancel')
        self._signal(h,signal.SIGTERM);end=self.clock()+self.term_grace
        while self._wait_status(h) is None and self.clock()<end:self.sleep(.02)
        if self._wait_status(h) is None:
            self._signal(h,signal.SIGKILL);end=self.clock()+self.kill_grace
            while self._wait_status(h) is None and self.clock()<end:self.sleep(.02)
        need(self._wait_status(h) is not None,'worker did not stop after process-group signals')
        self._reap(h);return A.Exit(-1,True,'worker stopped and entire process group reaped')
