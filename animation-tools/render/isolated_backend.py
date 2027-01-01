"""Fixed, future-only macOS Seatbelt Bloodshot backend. No fallback, provider
or arbitrary callback. Actual reviewer must verify this exact binary/profile
on current host before enrollment; checked metadata alone is not isolation.
No renderer output/semantic approval. No invocation on import.
"""
import hashlib,json,os,platform,signal,stat,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'render')]
from manifest import Manifest
from render import raster_provenance as RPV,proof_on_record as P,request as RQ
from finish import production_cels as PC
RULES='bloodshot-isolated-backend-3'
EXE_KIND='bloodshot-executable'
KIND='bloodshot-backend'
REVIEW='bloodshot-isolation';OWNER='bloodshot-execute'
REVIEW_RULE='bloodshot-isolation-2';OWNER_RULE='bloodshot-execute-1'
SANDBOX=Path('/usr/bin/sandbox-exec')
SYSTEM_READS=('/System/Library','/usr/lib')
CHECKS=('exact_executable','job_read_only','host_home_denied','outside_write_denied','network_denied','fork_denied','private_home_cwd','process_reaped')
MAX_LOG=8*1024*1024;MAX_EXE=512*1024*1024;MAX_OUTPUT=1_000_000_000
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def sha(p):return P.sha(P.safe_bytes(p,MAX_EXE))
def exact(d,names):need(isinstance(d,dict) and set(d)==set(names.split()),'unexpected backend fields')
def pin(a):return RPV.pin(a)
def host():return dict(system=platform.system(),release=platform.release(),machine=platform.machine())
def quote(p):return json.dumps(str(p),ensure_ascii=True)
def safe_path(p):
    p=Path(p);need(p.is_absolute() and p.resolve()==p and not p.is_symlink() and '\n' not in str(p) and '\r' not in str(p),'unsafe noncanonical path');return p

def profile(exe,job,runtime,outputs):
    """Exact fixed profile. Only copied job/known system libraries, no actual
    host HOME, no guessed Mach or GPU permissions. Failure is not permission
    to loosen restrictions."""
    exe,job,runtime=map(safe_path,(exe,job,runtime))
    xs=[safe_path(x) for x in outputs]
    need(len(set(xs))==len(xs) and all(x.suffix=='.png' and x.parent!=job and runtime not in x.parents and job not in x.parents for x in xs),'invalid isolated output roster')
    dirs={x.parent for x in xs};anc=set()
    for p in [exe,job,runtime,*xs]:anc.update(p.parents)
    reads=[f'(subpath {quote(p)})' for p in (*SYSTEM_READS,job,runtime)]+[f'(literal {quote(exe)})','(literal "/dev/null")']
    lines=['(version 1)','(deny default)',f'(allow process-exec (literal {quote(exe)}))',
           '(deny process-fork)','(deny network*)','(allow sysctl-read)',
           '(allow file-read-metadata '+ ' '.join(f'(literal {quote(p)})' for p in sorted(anc,key=str))+')',
           '(allow file-read* '+' '.join(reads)+')',
           f'(allow file-write* (subpath {quote(runtime/"home")}) (subpath {quote(runtime/"tmp")}))']
    if xs:
        lines += ['(allow file-read-metadata '+' '.join(f'(literal {quote(p)})' for p in sorted(dirs,key=str))+')',
                  '(allow file-read* '+' '.join(f'(literal {quote(p)})' for p in xs)+')',
                  '(allow file-write* '+' '.join(f'(literal {quote(p)})' for p in xs)+')']
    return '\n'.join(lines)+'\n'

def policy_hash():
    # Pin exact shipped implementation, not a caller-defined policy string.
    return sha(Path(__file__).resolve())
def backend_shape(d,project,request,ledger,exe):
    exact(d,'format project request ledger executable runtime_observation sandbox_sha256 host policy_sha256 transport_sha256 checked authority')
    need(d['format']==RULES and d['project']==project and d['authority']=='INDEPENDENT_ISOLATION_REVIEW_REQUIRED','wrong backend scope')
    need(d['request']==request and d['ledger']==ledger and d['executable']==exe and exe['kind']==EXE_KIND,'backend from foreign exact source/executable')
    need(isinstance(d['runtime_observation'],dict) and set(d['runtime_observation'])=={'id','kind','version','fp','sha256'} and d['runtime_observation']['kind']=='bloodshot-runtime-observation' and isinstance(d['runtime_observation']['id'],str) and d['runtime_observation']['id'] and type(d['runtime_observation']['version']) is int and d['runtime_observation']['version']>0 and P.validhex(d['runtime_observation']['fp']) and P.validhex(d['runtime_observation']['sha256']),'exact independent runtime observation pin required')
    need(P.validhex(d['sandbox_sha256']) and P.validhex(d['policy_sha256']) and P.validhex(d['transport_sha256']) and d['host']==host() and d['host']['system']=='Darwin','actual supported pinned macOS host required')
    need(isinstance(d['checked'],dict) and set(d['checked'])==set(CHECKS) and all(v is True for v in d['checked'].values()),'independent isolation obligations incomplete')
    return d

def checked(c):
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    from render import backend_qualification as BQ
    MA.active(KIND,'candidate');HA.require_read_scope(c.m,c.project,c.id,'render/isolated_backend.py',KIND)
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=RPV.closure(m,c.id,c.project,c.root);p,a=rec[c.id]
    need(a['kind']==KIND and a.get('draft') is False and p==Path(c.file).resolve(),'wrong pinned backend contract')
    need(all(c.m.d['artifacts'].get(i)==b and not b.get('draft') for i,(_,b) in rec.items()),'stale/draft backend ancestry')
    by={rec[x['id']][1]['kind']:x['id'] for x in a['parents'] if rec[x['id']][1]['kind']!='code'}
    need(len(by)==sum(rec[x['id']][1]['kind']!='code' for x in a['parents']) and set(by)=={'renderrequest','bloodshotlayers',EXE_KIND,BQ.KIND},'exact backend request, ledger, executable parents required')
    q,l,e,oi=(by[k] for k in ('renderrequest','bloodshotlayers',EXE_KIND,BQ.KIND))
    need(q in RPV.ids(rec[l][1]),'backend ledger from another request')
    d=RPV.jd(rec,c.id);backend_shape(d,m.project,pin(rec[q][1]),pin(rec[l][1]),pin(rec[e][1]))
    need(d['runtime_observation']==pin(rec[oi][1]),'backend runtime proof is not exact selected current observation')
    independent,_=BQ.require_current(m,c,rec,oi,d['executable'])
    need(all(d[k]==independent[k] for k in ('host','sandbox_sha256','policy_sha256','transport_sha256')),'runtime observation disagrees with backend current tool/host/transport')
    ep=safe_path(rec[e][0]);need(ep.is_file() and os.access(ep,os.X_OK) and sha(ep)==d['executable']['sha256'],'actual executable bytes/mode changed')
    sp=safe_path(SANDBOX);need(sp.is_file() and os.access(sp,os.X_OK) and sha(sp)==d['sandbox_sha256'] and policy_hash()==d['policy_sha256'],'actual sandbox/profile implementation changed')
    again=Manifest(m.path,project=m.project,trust=m.trust);need(RPV.closure(again,c.id,c.project,c.root)==rec,'backend ancestry changed')
    return m,rec,d,ep

def finding(c,rule,v,text):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='backend',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=text,
       expected='exact typed executable/sandbox/read-only scope, independent signed actual isolation required',
       evidence=dict(kind='measured',checker='render/isolated_backend.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def executable_gate(c):
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=RPV.closure(m,c.id,c.project,c.root);p,a=rec[c.id]
        need(a['kind']==EXE_KIND and not a.get('draft') and p==Path(c.file).resolve() and p==safe_path(p) and os.access(p,os.X_OK) and sha(p)==a['sha256'],'actual typed executable unavailable')
        return [finding(c,'BSE-01','PASS','bounded exact executable bytes only, not isolated execution')]
    except (Exception,SystemExit) as e:return [finding(c,'BSE-01','FAIL',str(e)[:250])]
def backend_gate(c):
    try:checked(c);return [finding(c,'BSE-02','PASS','exact backend contract/host/tool/profile; independent reviewer and owner gates still required')]
    except Exception as e:
        from studio import media_authority as MA
        from assets import historical_character_archive as HA
        return [finding(c,'BSE-02','NEEDS REVIEW' if isinstance(e,(PC.Hold,MA.Refused,HA.Hold)) else 'FAIL',str(e)[:250])]

def authorize(c):
    from policy import POLICY
    m,rec,d,exe=checked(c)
    g=POLICY['gates'].get(KIND,{})
    need(g.get('backend')==RULES and g.get(REVIEW)==REVIEW_RULE and g.get(OWNER)==OWNER_RULE and POLICY['human'].get(REVIEW)=='reviewer' and POLICY['human'].get(OWNER)=='owner','actual backend gates not integrated')
    PC.approved(c,m,[c.id])
    # M0 verifies signed exact reviewer/owner; additionally forbid one key
    # signing both actual isolation and permission as an independent review.
    from studio.art_terminal_verifier import signed
    from studio import source_review_identity as SRI
    v=signed(m,rec[c.id][1],REVIEW,REVIEW_RULE,'reviewer');o=signed(m,rec[c.id][1],OWNER,OWNER_RULE,'owner')
    from render import backend_qualification as BQ
    _,independent_reviewer=BQ.require_current(m,c,rec,d['runtime_observation']['id'],d['executable'])
    SRI.apart(v['key_id'],o['key_id']);SRI.apart(independent_reviewer,o['key_id'])
    return m,rec,d,exe

def copied_tree(job):
    job=safe_path(job);need(job.is_dir(),'private copied job missing')
    out={}
    for p in job.iterdir():
        need(p.resolve()==p and p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and p.stat().st_size<=MAX_OUTPUT,'unsafe copied job file')
        out[p.name]=P.sha(P.safe_bytes(p,MAX_OUTPUT))
    need(out and 'scene-export.json' in out,'exact copied job receipt missing')
    return out

def command_scope(argv,env,exe,job,out,size):
    exe=safe_path(exe);job=safe_path(job)
    need(isinstance(argv,list) and argv and argv[0]==str(exe) and set(env)=={'HYBRID_SCENE'},'wrong isolated command/environment')
    scene=safe_path(env['HYBRID_SCENE']);need(scene.parent==job and scene.name in ('scene-24.txt','scene-48.txt','scene-60.txt') and scene.is_file(),'foreign scene path')
    common=['--json','--size',f'{size[0]}x{size[1]}','--shutter-samples','1']
    if argv[1:]==['--lint',*common]:
        need(out is None,'lint must have no output roster');return []
    o=safe_path(out);need(o.is_dir() and not any(o.iterdir()),'new isolated batch folder required')
    need(len(argv)>=5 and argv[:4]==[str(exe),'--stills',str(o),'--at'] and argv[5:]==[*common,'--shutter-deg','0','--no-dither','--no-audio'],'foreign renderer flags')
    import re
    frames=argv[4].split(',');need(0<len(frames)<=24 and len(set(frames))==len(frames) and all(re.fullmatch(r'f(?:0|[1-9][0-9]*)',x) for x in frames),'invalid isolated frame roster')
    return [o/(f+'.png') for f in frames]

def job_contract(q,ledger_id,ledger_sha,request_id,exe,exe_sha,job,scenes,cache):
    """Canonical copied job bytes/metadata from the existing exact BSW scene
    compiler. No arbitrary scene, output path or self-reported export can
    enter fixed transport. Pure helper; actual caller reads approved cels."""
    from render import bloodshot_scene as BS
    job=safe_path(job);files={};records=[];commands=[]
    need(set(scenes)==set(q['rates']) and scenes,'copied job rate roster differs')
    for rid,(h,raw,_,_) in cache.items():
        need(P.validhex(h) and P.sha(raw)==h,'invalid copied approved raster identity');name=h+'.png'
        files[name]=h;records.append(dict(id=rid,sha256=h,path=name))
    for r,(slots,rows) in scenes.items():
        need(len(rows)==q['rates'][r]['frames_n'] and all(rid in cache for rid in slots),'foreign copied scene frame/asset roster')
        s=job/f'scene-{r}.txt';raw=BS.scene_text(r,slots,rows,lambda rid:job/f'{cache[rid][0]}.png');h=P.sha(raw)
        files[s.name]=h;commands.append(dict(rate=r,scene=s.name,sha256=h,env={'HYBRID_SCENE':str(s)},argv=[str(exe),'--lint','--json','--size',f"{q['size'][0]}x{q['size'][1]}",'--shutter-samples','1']))
    receipt=dict(format=BS.VERSION,request=q['id'],request_artifact=request_id,ledger=ledger_id,ledger_sha256=ledger_sha,exe_sha256=exe_sha,rasters=records,commands=commands,authority='EXPORT_ONLY_NO_RENDER_OR_PIXEL_APPROVAL')
    files['scene-export.json']=P.sha(json.dumps(receipt,sort_keys=True).encode())
    return dict(files=files,receipt=receipt,size=q['size'],rates={r:q['rates'][r]['frames_n'] for r in scenes})

def actual_job(m,rec,d,exe,job):
    """Recompute once from current exact approved source ledger. Actual
    PNG reads occur only under current authorized candidate stage."""
    from studio import media_authority as MA
    from render import bloodshot_scene as BS
    MA.active('candidate')
    qi,li=d['request']['id'],d['ledger']['id'];a=rec[li][1];q=RPV.jd(rec,qi);F=RQ.files(m,q);ledger=RPV.jd(rec,li);used=set();parents=RPV.ids(a)
    def read(ref):
        j=ref['id'];need(j in parents and j!=qi and rec[j][1]['kind']=='bloodshot-raster' and rec[j][1]['sha256']==ref['sha256'],'foreign copied registered raster')
        used.add(j);return RPV.stable(rec,j,P.MAX_PNG)
    scenes,cache=BS.plan(q,F,ledger,read);need(parents==used|{qi},'unused/foreign copied ledger parent')
    return job_contract(q,li,a['sha256'],qi,exe,d['executable']['sha256'],job,scenes,cache)

def command_job(verified,argv,env,exe,job,out,size):
    need(size==verified['size'],'foreign isolated requested canvas')
    files=command_scope(argv,env,exe,job,out,size)
    scene=Path(env['HYBRID_SCENE']).name;rows=[x for x in verified['receipt']['commands'] if x['scene']==scene]
    need(len(rows)==1 and env==rows[0]['env'],'foreign exact approved compiled scene environment')
    if out is None:need(argv==rows[0]['argv'],'foreign exact approved lint command')
    else:need(all(0<=int(p.stem[1:])<verified['rates'][rows[0]['rate']] for p in files),'isolated batch outside exact native frame roster')
    return files

def exact_outputs(out,xs):
    if out is None:need(not xs,'unexpected lint outputs');return
    out=safe_path(out);need(set(out.iterdir())==set(xs),'isolated output roster differs')
    total=0
    for p in xs:
        need(p==safe_path(p) and p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 and p.stat().st_size>0,'unsafe alias or missing isolated output')
        total+=p.stat().st_size
    need(total<=MAX_OUTPUT,'isolated output byte limit')

def group_absent(pid):
    """A waited parent is not proof of an absent process group. Never
    report group reaped while group survives or cannot be independently probed."""
    try:os.killpg(pid,0)
    except ProcessLookupError:return True
    except PermissionError:return False
    return False

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    from render import backend_qualification as BQ
    return BQ.stage(m,root,project,selected,guards,output,declared,mode=mode,approved_media=approved_media)

class Supervisor:
    """Only shipped fixed supervisor. Constructor/execute both reverify
    current exact typed backend and signed independent approval. No mock or
    arbitrary callback accepted by production RW.render."""
    MEDIA_MODE='candidate'
    def __init__(self,c,*,approved_media=False):
        need(approved_media is True,'explicit approved media invocation required')
        from studio import media_authority as MA
        MA.active(self.MEDIA_MODE)
        m,rec,d,exe=authorize(c);self.c=c;self.d=d;self.exe=exe;self.records=rec;self.invocations=[];self._job=None
    def verify_current(self,m,request,ledger,exe,exe_sha):
        from gateset import Ctx
        again,rec,d,p=authorize(Ctx(self.c.root,self.c.project,self.c.file,m=m,id=self.c.id))
        need(rec==self.records and d==self.d and d['request']['id']==request and d['ledger']['id']==ledger and p==safe_path(exe) and d['executable']['sha256']==exe_sha,'isolated exact backend/request/ledger changed')
        return again
    def verified_job(self,m,job):
        return actual_job(m,self.records,self.d,self.exe,job)
    def invoke(self,argv,env,job,out,runtime,size,timeout):
        from studio import media_authority as MA
        MA.active(self.MEDIA_MODE)
        need(type(timeout) in (float,int) and 0<timeout<=1800,'isolated timeout invalid')
        m=Manifest(self.c.m.path,project=self.c.m.project,trust=self.c.m.trust)
        self.verify_current(m,self.d['request']['id'],self.d['ledger']['id'],self.exe,self.d['executable']['sha256'])
        job=safe_path(job);runtime=safe_path(runtime);need(runtime.is_dir() and not any(runtime.iterdir()) and runtime.parent==job.parent,'private runtime must be a fresh sibling of copied job')
        if out is not None:need(safe_path(out).parent==job.parent,'foreign output directory')
        if self._job is None:self._job=(job,self.verified_job(m,job))
        need(self._job[0]==job,'isolated supervisor cannot swap native copied job')
        before=copied_tree(job);need(before==self._job[1]['files'],'actual copied files/scene/export differ from independently derived approved job')
        xs=command_job(self._job[1],argv,env,self.exe,job,out,size)
        # Actual filesystem is readonly as extra protection; Seatbelt denies
        # all writes to job/system/executable regardless of permissions.
        for f in job.iterdir():f.chmod(0o444)
        job.chmod(0o555);pol=profile(self.exe,job,runtime,xs);pp=runtime/'policy.sb';pp.write_text(pol);pp.chmod(0o444)
        private=runtime/'home';private.mkdir();scratch=runtime/'tmp';scratch.mkdir()
        env2=dict(PATH='/usr/bin:/bin',HOME=str(private),TMPDIR=str(scratch),LANG='C',LC_ALL='C',HYBRID_SCENE=env['HYBRID_SCENE'])
        command=[str(SANDBOX),'-f',str(pp),*argv]
        # Private log files avoid unbounded PIPE buffers. Kill isolated process
        # group on timeout or oversized output; never return success without
        # actual reaping. No host HOME/credentials/network fallback.
        stdout=runtime/'stdout';stderr=runtime/'stderr';beg=time.monotonic();killed=False
        with stdout.open('xb') as so,stderr.open('xb') as se:
            MA.active(self.MEDIA_MODE)
            proc=subprocess.Popen(command,cwd=private,env=env2,stdin=subprocess.DEVNULL,stdout=so,stderr=se,shell=False,start_new_session=True,close_fds=True)
            try:
                while proc.poll() is None:
                    total=sum(x.stat().st_size for x in xs if x.is_file())
                    if time.monotonic()-beg>timeout or stdout.stat().st_size>MAX_LOG or stderr.stat().st_size>MAX_LOG or total>MAX_OUTPUT:
                        killed=True
                        try:os.killpg(proc.pid,signal.SIGKILL)
                        except ProcessLookupError:pass
                        proc.wait(timeout=5);break
                    time.sleep(.05)
            finally:
                if proc.poll() is None:
                    try:os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    proc.wait(timeout=5)
        need(not killed and proc.returncode is not None,'isolated process deadline/output cap; no publish')
        # Do not signal a reused group ID after its leader was waited.
        need(group_absent(proc.pid),'isolated process group survived or could not be independently verified absent; no publish')
        if proc.returncode==0:exact_outputs(out,xs)
        need(P.sha(pp.read_bytes())==P.sha(pol.encode()) and copied_tree(job)==before,'readonly job/profile changed')
        MA.active(self.MEDIA_MODE)
        self.verify_current(Manifest(m.path,project=m.project,trust=m.trust),self.d['request']['id'],self.d['ledger']['id'],self.exe,self.d['executable']['sha256'])
        sb=P.safe_bytes(stdout,MAX_LOG);eb=P.safe_bytes(stderr,MAX_LOG)
        self.invocations.append(dict(policy_sha256=P.sha(pol.encode()),command_sha256=PC.digest(command),job_sha256=PC.digest(before),stdout_sha256=P.sha(sb),stderr_sha256=P.sha(eb),returncode=proc.returncode,group_reaped=True))
        return subprocess.CompletedProcess(command,proc.returncode,sb,eb)

REGISTRY=[dict(id=id,family='bloodshot-isolated-backend',purpose=purpose,applies_to=['studio'],inputs=[EXE_KIND,KIND,'renderrequest','bloodshotlayers'],unit='backend',tolerance='exact pinned executable/host/profile/source scope',tolerance_source='current signed backend contract and structural byte identity',department='render',severity='blocking',checker='render/isolated_backend.py:'+fn,controls=['candidate_coordinator:test_backend_exact_shape'],faults=['candidate_coordinator:test_profile_private_paths','candidate_coordinator:test_command_whitelist']) for id,purpose,fn in [('BSE-01','exact typed executable bytes only','executable_gate'),('BSE-02','backend scope and independent isolation prerequisites','backend_gate')]]
