"""Actual future private Blender execution and immutable typed readback.

No subprocess is called without current signed MA, independently signed exact
backend isolation and plan scope, actual current machine witnesses, pinned
production trust, and closed stage declaration. Child independently verifies
owner signatures. No production art or release claim, no test renderer run.
"""
import hashlib,json,os,platform,re,signal,stat,subprocess,tempfile,time
from pathlib import Path
from motion import preview_technical as T,preview_child as C,blender_preview_worker as BP,preview_alignment as PA,preview_proof as PRV,worker as W
from finish import production_cel_worker as CW,production_cels as PC,native_guides as NG,native_guide_worker as GW
from studio import media_authority as MA,signer as SG,role_output as RO
ROOT=Path(__file__).resolve().parents[1];COMMAND='motion/preview_execution.py';MODE=T.RENDER;MODES=(MODE,*C.KINDS)
RULES='native-preview-render-execution-2';READ_RULE='native-preview-readback-2';PATH='native-preview-render-execution.json'
SANDBOX=Path('/usr/bin/sandbox-exec');SSH=Path('/usr/bin/ssh-keygen');MAX_TIME=3600;MAX_OUTPUT=2_000_000_000;MAX_LOG=8*1024*1024;MAX_APP=4_000_000_000
CHECKS=('exact_binary','exact_readonly_application_tree','readonly_job','signed_scope_verified','network_denied','outside_write_denied','only_blender_and_openssh_exec','bounded_process_group','actual_renderer_geometry_readback')
SEEN={} # same-process actual supervised receipt; restart is explicit HOLD

def need(ok,msg):
    if not ok:raise ValueError(msg)
def path(p):
    p=Path(p);need(p.is_absolute() and p.resolve()==p and not p.is_symlink() and '\n' not in str(p) and '\r' not in str(p),'unsafe actual path');return p
def bytes_hash(p,max_bytes):
    p=path(p);s=p.stat();need(p.is_file() and s.st_nlink==1 and s.st_size<=max_bytes,'unsafe or oversized actual file');h=BP.sha(p);stable=lambda v:(v.st_dev,v.st_ino,v.st_size,v.st_mtime_ns,v.st_ctime_ns,v.st_mode,v.st_nlink);need(stable(p.stat())==stable(s),'actual file changed while hashing');return h

def declaration(mode,d):
    need(mode in MODES and type(d)is dict and type(d.get('fps'))is int and d['fps'] in (24,48,60),'wrong actual preview media declaration')
    if mode==MODE:
        exp=dict(id=d.get('id'),kind=MODE,path=PATH,fps=d['fps']);need(RO.matches(d,exp),'wrong actual preview execution output')
    else:
        f=d.get('frames');need(type(f)is list and len(f)==2 and type(f[0])is int and f==[f[0],f[0]] and f[0]>=0 and isinstance(d.get('shot'),str) and d['shot'],'readback needs exact delivered frame and shot')
        exp=dict(id=d.get('id'),kind=mode,path='preview-'+C.SUFFIX[mode],fps=d['fps'],shot=d['shot'],frames=f);need(RO.matches(d,exp),'wrong exact readback output')
    return d

def app_root(exe):
    p=path(exe);roots=[q for q in p.parents if q.suffix=='.app']
    need(len(roots)==1 and p.parent==roots[0]/'Contents'/'MacOS','exact supported macOS Blender application bundle required');return roots[0]
def tree_digest(root):
    root=path(root);rows=[];size=0
    for directory,dirs,files in os.walk(root,followlinks=False):
        d=Path(directory)
        for n in sorted([*dirs,*files]):
            p=d/n;rel=p.relative_to(root).as_posix();s=p.lstat()
            if p.is_symlink():
                target=p.resolve();need(target.is_relative_to(root),'Blender application symlink leaves reviewed bundle');rows.append([rel,'link',os.readlink(p)]);
                if n in dirs:dirs.remove(n)
            elif stat.S_ISREG(s.st_mode):
                size+=s.st_size;need(size<=MAX_APP and len(rows)<100000,'bounded application review exceeded');rows.append([rel,'file',s.st_size,BP.sha(p)])
            elif not stat.S_ISDIR(s.st_mode):raise ValueError('unexpected Blender application resource')
    return BP.digest(sorted(rows))

def isolation_request(m,backend_id):
    """Exact reviewer evidence template. No tests or checks performed on
    runtime isolation; the separately enrolled reviewer must actually verify
    each named obligation before signing. This never creates a signature."""
    b=m.d['artifacts'][backend_id];need(b['kind']==T.BACKEND and not b['draft'],'wrong actual backend identity');d=T.backend_scope(NG.CEL.read(m.file(backend_id)));exe=Path(d['executable']['path']);app=app_root(exe)
    need(platform.system()=='Darwin','only reviewed pinned macOS backend is implemented')
    return dict(backend=PC.pin(b),descriptor=d,host=dict(system=platform.system(),release=platform.release(),machine=platform.machine()),application_root=str(app),application_tree_sha256=tree_digest(app),
                sandbox_sha256=BP.sha(SANDBOX),openssh_sha256=BP.sha(SSH),child_sha256=BP.sha(Path(C.__file__)),worker_sha256=BP.sha(Path(BP.__file__)),supervisor_sha256=BP.sha(Path(__file__)),
                checker_sha256=BP.sha(Path(PA.__file__)),motion_package_sha256=BP.sha(ROOT/'motion/__init__.py'),signer_sha256=BP.sha(Path(SG.__file__)),media_scope_sha256=BP.sha(Path(MA.__file__)),checks={k:True for k in CHECKS})

def isolation_verified(m,id):
    scope=isolation_request(m,id);v=m.verdict(id,T.ISOLATION,T.ISOLATION_RULE)
    need(v and v['verdict']=='PASS' and not m._signed(v,'reviewer',action='verdict',i=id,gate=T.ISOLATION,rule_version=T.ISOLATION_RULE,finding='',decision='PASS',evidence=v['evidence']),'independent signed isolation review missing')
    C.check_decision(m.project,PC.pin(m.d['artifacts'][id]),T.ISOLATION,T.ISOLATION_RULE,v,'reviewer',scope,'independent exact Blender isolation and readback scope','PVT-ISOLATION')
    return scope,v

def plan_roster(project,pid,eid,scene):
    rows=[];F={f['n']:f for f in scene['frames']};need(len(F)==len(scene['frames']),'duplicate frame roster')
    for st in project['stages']:
        cmd=st.get('run',[])
        if len(cmd)!=3 or cmd[:2]!=['{py}',COMMAND] or cmd[2] not in C.KINDS or eid not in st.get('inputs',[]):continue
        kind=cmd[2];need(not st.get('diagnostic') and set(st['inputs'])=={pid,eid} and len(st['inputs'])==2 and len(st.get('makes',[]))==1,'wrong exact readback stage inputs')
        d=declaration(kind,st['makes'][0]);n=d['frames'][0];need(n in F and d['fps']==scene['rate'] and d['shot']==F[n]['shot'],'wrong readback frame or rate')
        rows.append(dict(id=d['id'],kind=kind,n=n,i=F[n]['i'],shot=F[n]['shot'],file=C.file_name(n,kind)))
    want={(n,k) for n in F for k in C.KINDS};need(len(rows)==len(want) and {(x['n'],x['kind']) for x in rows}==want and len({x['id'] for x in rows})==len(rows),'missing/duplicate exact future readback declarations')
    return sorted(rows,key=lambda x:(x['n'],x['kind']))

def planned(m,root,project,selected,guards,declared):
    live,c,rec=CW.selected_tree(m,root,project,selected,guards);a=dict(parents=[dict(id=i) for i in selected],guard_parents=[dict(id=i) for i in guards]);pid=NG.CEL.one(a,rec,T.KIND);bid=NG.CEL.one(a,rec,T.BACKEND);need(set(selected)=={pid,bid},'wrong exact actual execution roles')
    PC.approved(c,live,[*selected,*guards]);plan=NG.CEL.read(rec[pid][0]);need(plan['backend']==PC.pin(rec[bid][1]),'foreign current backend')
    from gateset import Ctx
    ctx=Ctx(root,project,rec[pid][0],m=live,id=pid);owner=T.future_media_scope(ctx);need(owner['required_execution']==MODE,'wrong owner private scope')
    scope,review=isolation_verified(live,bid);scene=plan['scene'];need(scene['engine']=='CYCLES_CPU','actual audited geometric readback is Cycles CPU only')
    W0,H=scene['canvas'];need(W0*H<=PA.MAX_PIXELS and len(scene['frames'])*(W0*H*16+2*1024*1024)<=MAX_OUTPUT,'bounded actual preview byte/frame budget exceeded; use exact smaller scope')
    rows=plan_roster(project,pid,declared['id'],scene);return live,c,rec,pid,bid,plan,scope,review,rows

def profile(scope,job,runtime,out,files):
    """Actual reviewed Seatbelt profile: no general home/network/write or
    arbitrary process execution. Only Blender and pinned OpenSSH verifier.
    OpenSSH may fork solely to execute its exact permitted binary; all process
    group descendants are bounded and reaped by the parent supervisor."""
    job,runtime,out=map(path,(job,runtime,out));app=path(scope['application_root']);exe=path(scope['descriptor']['executable']['path']);need(app==app_root(exe),'backend app root changed')
    code=[Path(C.__file__).resolve(),Path(BP.__file__).resolve(),Path(SG.__file__).resolve(),Path(MA.__file__).resolve(),ROOT/'motion/__init__.py']
    trust=[SG.PINNED/name for name in ('allowed_signers','roles.json','revoked') if (SG.PINNED/name).is_file()]
    outputs=[path(out/x) for x in files];need(len(outputs)==len(set(outputs)) and all(x.parent==out for x in outputs),'wrong exact isolated output roster')
    q=lambda p:json.dumps(str(p),ensure_ascii=True);anc=set()
    for p in [exe,job,runtime,out,*code,*trust,*outputs,SSH]:anc.update(p.parents)
    reads=[f'(subpath {q(p)})' for p in (app,job,runtime,'/System/Library','/usr/lib')]+[f'(literal {q(p)})' for p in [*code,*trust,*outputs,SSH,ROOT,ROOT/'motion',ROOT/'studio',SG.PINNED,out,'/dev/null','/dev/urandom','/dev/random']]
    return '\n'.join(['(version 1)','(deny default)',f'(allow process-exec (literal {q(exe)}) (literal {q(SSH)}))','(allow process-fork)','(deny network*)','(allow sysctl-read)',
        '(allow file-read-metadata '+ ' '.join(f'(literal {q(p)})' for p in sorted(anc,key=str))+')','(allow file-read* '+' '.join(reads)+')',
        f'(allow file-write* (subpath {q(runtime/"home")}) (subpath {q(runtime/"tmp")}))','(allow file-write* '+' '.join(f'(literal {q(p)})' for p in outputs)+')'])+'\n'

def supervise(scope,job,runtime,out,files,timeout):
    """Only current signed actual stage can start this fixed isolated child.
    No caller callback, alternate executable, or direct argv parameter."""
    MA.active(MODE);need(type(timeout)is int and 0<timeout<=MAX_TIME,'bounded actual renderer timeout required');need(all(hasattr(os,k) for k in ('waitid','WNOWAIT','WEXITED','WNOHANG','killpg')),'safe process-group supervision unavailable')
    packet=C.read(job/'packet.json');need(packet['isolation_scope']==scope,'private job changed');need(packet['authorization']==MA.isolated_child_scope(MODE) and packet['parent_pid']==os.getpid(),'private child packet not current signed MA stage');C.validate_packet(packet,check_parent=False)
    # Parent already checked actual independent signatures, child will verify
    # them again using only the pinned registry inside the sandbox.
    pol=profile(scope,job,runtime,out,files);pp=runtime/'profile.sb';pp.write_text(pol);pp.chmod(0o400);exe=scope['descriptor']['executable']['path']
    need(scope['application_tree_sha256']==tree_digest(app_root(exe)) and scope['supervisor_sha256']==BP.sha(Path(__file__)) and BP.sha(SANDBOX)==scope['sandbox_sha256'] and BP.sha(SSH)==scope['openssh_sha256'] and BP.executable(exe)==scope['descriptor']['executable'],'actual pinned isolated binary changed')
    argv=[str(SANDBOX),'-f',str(pp),exe,'--background','--factory-startup','--disable-autoexec','--python',str(Path(C.__file__).resolve()),'--','--studio-isolated-preview-child',str(job/'packet.json')]
    env={'PATH':'/usr/bin:/bin','HOME':str(runtime/'home'),'TMPDIR':str(runtime/'tmp'),'LANG':'C','LC_ALL':'C','PYTHONDONTWRITEBYTECODE':'1'};stdout=runtime/'stdout';stderr=runtime/'stderr';started=time.monotonic_ns();started_utc=time.time_ns();failed=False
    MA.active(MODE)
    with stdout.open('xb') as so,stderr.open('xb') as se:
        proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=so,stderr=se,env=env,cwd=runtime,shell=False,start_new_session=True,close_fds=True)
        terminal=lambda:os.waitid(os.P_PID,proc.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT)
        try:
            end=time.monotonic()+timeout
            while terminal() is None:
                if time.monotonic()>end or stdout.stat().st_size+stderr.stat().st_size>MAX_LOG or sum(p.stat().st_size for p in out.iterdir() if p.is_file())>MAX_OUTPUT:failed=True;break
                time.sleep(.05)
        finally:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            end=time.monotonic()+5
            while terminal() is None and time.monotonic()<end:time.sleep(.05)
            need(terminal() is not None,'actual preview process group not terminated');rc=proc.wait(timeout=5);end=time.monotonic()+5
            while True:
                try:os.killpg(proc.pid,0)
                except ProcessLookupError:break
                need(time.monotonic()<end,'actual preview process group disappearance not confirmed');time.sleep(.05)
    need(not failed and rc==0 and stdout.stat().st_size+stderr.stat().st_size<=MAX_LOG and BP.sha(pp)==W.sha(pol.encode()),'actual isolated preview failed or exceeded budget')
    MA.active(MODE)
    return dict(profile_sha256=W.sha(pol.encode()),argv_sha256=BP.digest(argv),job_sha256=BP.sha(job/'packet.json'),stdout_sha256=BP.sha(stdout),stderr_sha256=BP.sha(stderr),started_ns=started,ended_ns=time.monotonic_ns(),started_utc_ns=started_utc,ended_utc_ns=time.time_ns(),exit_code=rc,reaped=True)

def inspect_outputs(folder,plan,plan_pin,rows):
    """Read and independently verify every actual result from this exact
    isolated scene. Renderer labels and measured joints are not a visual
    observer conclusion; PA alignment is a separate later gate."""
    import numpy as np
    folder=path(folder);scene=plan['scene'];W0,H=scene['canvas'];F={f['n']:f for f in scene['frames']};want={r['file'] for r in rows}|{'child-receipt.json'}
    need(folder.is_dir() and {p.name for p in folder.iterdir()}==want and all(p.is_file() and not p.is_symlink() and p.stat().st_nlink==1 for p in folder.iterdir()),'actual readback file roster differs')
    child=NG.CEL.read(folder/'child-receipt.json');need(set(child)=={'format','plan','rows','method','sandbox_probe','production_release'} and child['format']=='native-preview-child-receipt-1' and child['plan']==plan_pin and child['method']=='ACTUAL_BLENDER_EVALUATED_RAYCAST_AND_CYCLES_RGBA' and child['sandbox_probe']=='OUTSIDE_READ_DENIED' and child['production_release'] is False,'wrong isolated child receipt')
    cr={r['n']:r for r in child['rows']};need(set(cr)==set(F) and len(cr)==len(child['rows']),'wrong child frame scope')
    out=[]
    for n,f in F.items():
        group={r['kind']:r for r in rows if r['n']==n};need(set(group)==set(C.KINDS),'missing exact readback roles');pins={};meta={}
        for k,r in group.items():
            p=folder/r['file'];h=bytes_hash(p,MAX_OUTPUT);need(cr[n]['files'][k]==h,'isolated readback byte mismatch');pins[k]=dict(id=r['id'],kind=k,sha256=h)
            if k==T.RGBA:meta[k]=PRV.read_png(p,W0,H)
            elif k in (T.LABEL,T.DEPTH):
                # Exact bounded NPY header, no pickle, no untrusted arbitrary
                # array allocation or trailing data. The independent alignment
                # gate verifies actual numerical values across all pixels.
                with p.open('rb') as fp:
                    v=np.lib.format.read_magic(fp);need(v in ((1,0),(2,0)),'wrong actual NPY header');shape,fort,dtype=(np.lib.format.read_array_header_1_0(fp) if v==(1,0) else np.lib.format.read_array_header_2_0(fp));need(shape==(H,W0) and not fort and dtype==np.dtype('int32' if k==T.LABEL else 'float64'),'wrong full actual readback dtype/canvas');offset=fp.tell();need(p.stat().st_size==offset+H*W0*dtype.itemsize,'truncated or trailing actual array bytes')
                meta[k]=dict(shape=list(shape),dtype=str(dtype),sha256=h)
            else:
                j=NG.CEL.read(p);need(set(j)=={'format','plan','n','i','shot','joints','depth_convention','roster'} and j['format']=='native-preview-joint-readback-1' and j['plan']==plan_pin and (j['n'],j['i'],j['shot'])==(n,f['i'],f['shot']) and j['depth_convention']=='camera-forward-metres','joint readback wrong frame or metric convention');scope=next(x for x in plan['alignment_scope'] if x['n']==n);need(set(j['joints'])==set(scope['joint_roster']) and j['roster']=={i:z+1 for z,i in enumerate(sorted(scope['primitive_ids']))},'actual named joints/object roster differs');meta[k]=dict(sha256=h,joint_count=len(j['joints']))
        need(set(cr[n])=={'n','i','shot','files'} and (cr[n]['i'],cr[n]['shot'])==(f['i'],f['shot']) and set(cr[n]['files'])==set(C.KINDS),'child frame/shot scope differs')
        out.append(dict(n=n,i=f['i'],shot=f['shot'],geometry_sha256=BP.digest(f),readbacks=pins,measurement_meta=meta))
    return dict(child_receipt_sha256=BP.sha(folder/'child-receipt.json'),outputs=out)

def receipt(plan,plan_pin,backend_pin,owner,scope,supervision,measured,execution_id,media_authorization):
    outputs=[{k:x[k] for k in ('n','i','shot','geometry_sha256','readbacks')} for x in measured['outputs']]
    return dict(format=RULES,execution_id=execution_id,media_authorization=media_authorization,plan=plan_pin,backend=backend_pin,owner_decision_sha256=BP.digest(owner),isolation_scope_sha256=BP.digest(scope),supervision=supervision,
                child_receipt_sha256=measured['child_receipt_sha256'],outputs=outputs,measurement_meta=[dict(n=x['n'],roles=x['measurement_meta']) for x in measured['outputs']],
                authority='ACTUAL_ISOLATED_BLENDER_GEOMETRY_AND_RGBA_ONLY',production_release=False)

def witness_key(m,d):return str(m.path.resolve()),BP.digest(d)
def stage_render(m,root,project,selected,guards,output,declared,*,approved_media=False,timeout=MAX_TIME):
    need(approved_media is True,'actual renderer needs exact signed media run');MA.active(MODE);declaration(MODE,declared)
    p=CW.attempt_folder(m,output);live,c,rec,pid,bid,plan,scope,review,rows=planned(m,root,project,selected,guards,declared)
    plan_pin=PC.pin(rec[pid][1]);owner=live.verdict(pid,T.OWNER,T.OWNER_RULE);a=MA.isolated_child_scope(MODE)
    dest=p/declared['path'];dest.parent.mkdir(parents=True,exist_ok=True);folder=dest.parent/'readback';folder.mkdir(exist_ok=False)
    names=[x['file'] for x in rows]+['child-receipt.json']
    with tempfile.TemporaryDirectory(prefix='.preview-isolated-',dir=p.parent) as temp:
        t=Path(temp).resolve();job=t/'job';job.mkdir();runtime=t/'runtime';runtime.mkdir();(runtime/'home').mkdir();(runtime/'tmp').mkdir()
        packet=dict(format=C.CHILD_FORMAT,authorization=a,plan=plan,plan_pin=plan_pin,owner_decision=owner,backend_review=review,isolation_scope=scope,readbacks=rows,output=str(folder),parent_pid=os.getpid())
        q=job/'packet.json';q.write_bytes(W.canon(packet));q.chmod(0o400);job.chmod(0o500)
        try:supervision=supervise(scope,job,runtime,folder,names,timeout)
        finally:job.chmod(0o700)
        need(BP.sha(q)==supervision['job_sha256'],'actual isolated packet changed')
        readback=inspect_outputs(folder,plan,plan_pin,rows);document=receipt(plan,plan_pin,PC.pin(rec[bid][1]),owner,scope,supervision,readback,declared['id'],a['document'])
    # All actual current permissions/inputs rechecked before immutable ordinary
    # runner transaction. An old receipt alone never inserts an actual witness.
    new=CW.snapshot_same(live,c,rec,selected,guards);MA.active(MODE);s2,v2=isolation_verified(new,bid);need(s2==scope and v2==review and new.verdict(pid,T.OWNER,T.OWNER_RULE)==owner,'backend isolation/owner changed during execution')
    raw=W.canon(document)+b'\n';BP.write_atomic(dest,document);need(BP.sha(dest)==W.sha(BP.canon(document)),'actual execution record changed')
    SEEN[witness_key(new,document)]=W.sha(BP.canon(document))
    return dict(format=RULES,mode=MODE,output=dict(declared,sha256=BP.sha(dest),bytes=dest.stat().st_size),selected=[PC.pin(rec[i][1]) for i in sorted(selected)],guards=[PC.pin(rec[i][1]) for i in sorted(guards)],execution_receipt=document,sidecar_directory=str(folder.relative_to(p)),provider_authorized=False,production_release=False)

def source_current(c,m,rec,a):
    pid=NG.CEL.one(a,rec,T.KIND);bid=NG.CEL.one(a,rec,T.BACKEND);need(set(PC.selected(a))=={pid,bid} and not a.get('draft'),'wrong exact execution parent scope')
    PC.approved(c,m,[*PC.selected(a),*PC.guarded(a)]);plan=NG.CEL.read(rec[pid][0]);need(plan['backend']==PC.pin(rec[bid][1]),'current backend differs')
    from gateset import Ctx
    T.future_media_scope(Ctx(c.root,c.project,rec[pid][0],m=m,id=pid));scope,review=isolation_verified(m,bid);owner=m.verdict(pid,T.OWNER,T.OWNER_RULE);return pid,bid,plan,scope,owner

def row(c,rule,verdict,msg,*,units=(),version=RULES,kind='measured'):
    F=T.rows(c,rule,verdict,msg,units=units,version=version,kind=kind)
    for f in F:f['evidence']['checker']='motion/preview_execution.py'
    return F

def historical_media_scope(m,project,id,doc,supervision):
    # Historical execution remains exactly the authorization that was valid at
    # launch; an expired grant is not renewed for another invocation.
    import datetime
    p=doc['payload'];need(p['format']==MA.RULES and p['project']==m.project and p['graph_sha256']==SG.digest(project) and p['source_scope_sha256']==SG.digest(m.source_scope()) and p['source_event']==m.d['source']['event'],'historical media scope differs from current exact source/project')
    st=[x for x in project['stages'] if any(o['id']==id for o in x.get('makes',[]))];need(len(st)==1 and dict(id=st[0]['id'],mode=MODE,declaration_sha256=SG.digest(st[0])) in p['stages'],'historical exact renderer stage not authorized')
    times=[datetime.datetime.fromtimestamp(supervision[k]/1e9,datetime.timezone.utc) for k in ('started_utc_ns','ended_utc_ns')]
    need(MA.timevalue(p['issued_at'])<=times[0]<=times[1]<MA.timevalue(p['expires_at']) and doc['time']==p['issued_at'],'actual historical execution outside signed authorization')
    need(SG.verify(MA.facts(p,doc),doc['sig'],m.trust,'owner')=='owner','historical actual MA signature refused')
def execution_gate(c):
    try:
        MA.active(MODE) # before any registered path/hash/decode
        m,rec,a=NG.CEL.parent_scope(c,MODE);pid,bid,plan,scope,owner=source_current(c,m,rec,a);d=NG.CEL.read(c.file);s=d['supervision'];need(s['exit_code']==0 and s['reaped'] is True and type(s['started_ns'])is int and s['ended_ns']>s['started_ns'] and all(C.hx(s[k]) for k in ('profile_sha256','argv_sha256','job_sha256','stdout_sha256','stderr_sha256')),'invalid exact isolated process receipt')
        rows=plan_roster(c.project,pid,c.id,plan['scene']);readback=inspect_outputs(Path(c.file).resolve().parent/'readback',plan,PC.pin(rec[pid][1]),rows)
        historical_media_scope(m,c.project,c.id,d['media_authorization'],s)
        need(NG.same(receipt(plan,PC.pin(rec[pid][1]),PC.pin(rec[bid][1]),owner,scope,s,readback,c.id,d['media_authorization']),d),'actual isolated execution receipt differs from immutable output')
        NG.CEL.unchanged(c,m,rec)
        if SEEN.get(witness_key(m,d))!=W.sha(BP.canon(d)):return row(c,'PVX-01','NEEDS REVIEW','actual current isolated process witness absent; restart requires separate independently verified execution proof',version=RULES,kind='declared')
        return row(c,'PVX-01','PASS','actual same-process signed isolated Blender exit, reaped group and exact immutable RGBA/geometry/joint readbacks; no visual approval',units=[str(x['n']) for x in d['outputs']],version=RULES)
    except (Exception,SystemExit) as e:return row(c,'PVX-01','FAIL',str(e),version=RULES)

def material_source(c,m,rec,a,declared):
    mode=declared['kind'];declaration(mode,declared);pid=NG.CEL.one(a,rec,T.KIND);eid=NG.CEL.one(a,rec,MODE);need(set(PC.selected(a))=={pid,eid},'wrong readback exact sources');PC.approved(c,m,[*PC.selected(a),*PC.guarded(a)])
    ex=NG.CEL.read(rec[eid][0]);need(ex['plan']==PC.pin(rec[pid][1]) and pid in {x['id'] for x in rec[eid][1]['parents']},'execution lacks exact selected plan')
    n=declared['frames'][0];rows=[r for r in ex['outputs'] if r['n']==n];need(len(rows)==1 and rows[0]['shot']==declared['shot'],'wrong actual frame');r=rows[0]['readbacks'][mode];need(r['id']==declared['id'] and r['kind']==mode,'readback output different from exact signed renderer roster')
    p=rec[eid][0].resolve().parent/'readback'/C.file_name(n,mode);need(bytes_hash(p,MAX_OUTPUT)==r['sha256'],'actual immutable sidecar changed');return p,r

def stage_readback(m,root,project,selected,guards,output,declared,*,approved_media=False):
    mode=declared['kind'];need(mode in C.KINDS and approved_media is True,'actual typed media copy requires signed stage');MA.active(mode);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    a=dict(parents=[dict(id=i) for i in selected],guard_parents=[dict(id=i) for i in guards]);src,r=material_source(c,live,rec,a,declared);raw=src.read_bytes();need(W.sha(raw)==r['sha256'],'source readback changed');CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);CW.attempt_folder(live,p);W.atomic_output(p,{declared['path']:raw});dest=p/declared['path']
    need(bytes_hash(dest,MAX_OUTPUT)==r['sha256'],'readback copy changed');CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode)
    return dict(format=READ_RULE,mode=mode,output=dict(declared,sha256=r['sha256'],bytes=len(raw)),selected=[PC.pin(rec[i][1]) for i in sorted(selected)],guards=[PC.pin(rec[i][1]) for i in sorted(guards)],source_sha256=r['sha256'],provider_authorized=False,production_release=False)

def readback_gate(c):
    try:
        mode=c.m.d['artifacts'][c.id]['kind'];need(mode in C.KINDS,'wrong readback kind');MA.active(mode) # before any registered path/hash/decode
        # Typed readback must keep explicit delivered-shot scope, unlike
        # CEL.parent_scope's unscoped metadata restriction.
        from manifest import Manifest
        from assets import pack_gate as PG
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PG._closure(m,c.id,PG._declared(c));p,a=rec[c.id];need(p==Path(c.file).resolve() and not a.get('draft') and all(c.m.d['artifacts'].get(i)==v for i,(_,v) in rec.items()),'wrong current registered readback')
        hits=[s for s in c.project['stages'] if len(s.get('makes',[]))==1 and s['makes'][0]['id']==c.id];need(len(hits)==1 and hits[0]['run']==['{py}',COMMAND,a['kind']] and not hits[0].get('diagnostic'),'foreign readback producer')
        declared=hits[0]['makes'][0];need(a['shot']==declared['shot'] and a['frames']==declared['frames'],'actual readback shot/frame scope differs');src,r=material_source(c,m,rec,a,declared);need(bytes_hash(p,MAX_OUTPUT)==r['sha256']==a['sha256'],'typed readback differs from original actual isolated bytes');NG.CEL.unchanged(c,m,rec)
        return row(c,'PVX-02','PASS','exact typed immutable actual isolated readback bytes, same current plan/execution, no observed art claim',units=[str(a['frames'][0])],version=READ_RULE)
    except (Exception,SystemExit) as e:return row(c,'PVX-02','FAIL',str(e),version=READ_RULE)

REGISTRY=[dict(id=i,family='preview-execution',purpose=p,applies_to=['studio'],inputs=[T.KIND,T.BACKEND,MODE,*C.KINDS],unit='item',tolerance='exact signed owner and independent actual backend scope, immutable bytes and current process proof',tolerance_source='isolated Blender child/readback and ordinary registered receipt',department='layout',severity='blocking',checker='motion/preview_execution.py:'+fn,controls=[],faults=['preview_execution:test_closed_scope_no_media','preview_execution:test_roster_and_backend_faults','preview_visual_receipt_scope:test_exact_private_readback_and_visual_receipt_classes'],note='Actual Blender launch and independent isolation enrollment intentionally not tested; no media under owner build hold') for i,p,fn in [('PVX-01','current actual isolated Blender execution and exact frame scope','execution_gate'),('PVX-02','current actual isolated typed readback identity','readback_gate')]]
