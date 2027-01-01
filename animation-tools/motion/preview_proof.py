"""Private native Blender diagnostic readback, never production art/release.

Existing blender_preview_worker.blender_entry is the guarded renderer. This
module adds a supervisor that can invoke that exact owner-authorized command only
after an additional caller media authorization, and a separate frame/proof gate.
Proof is downstream of the draft plan: no cyclic requirement to approve a
future pixel before preview creation. Current in-process supervised execution
witness is needed for reviewable playback evidence; a JSON receipt alone is
not proof who ran Blender. Images are independently decoded from actual files.
No model/provider use, no frame synthesis in this module.
"""
import fcntl,hashlib,os,signal,stat,struct,subprocess,sys,time,zlib
from pathlib import Path
from fractions import Fraction
import numpy as np
import cv2

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'gates')]
from motion import blender_preview_worker as BP
from finish import native_guides as NG
from studio import manager as M
from studio import signer as SG
from grey3d.motion3_clock import MotionClock
import rendered as R

RULES='preview-proof-2'
FRAME_KIND='native-preview-frame'
PROOF_KIND='native-preview-proof'
EXEC='native-preview-execution-1'
PROOF='native-preview-proof-1'
RECEIPT='private-grey-preview-receipt-1'
AUTHORITY='PRIVATE_GREY_DIAGNOSTIC_NOT_PRODUCTION_ART'
CHECKER=('motion/preview_proof.py',RULES)
MAX_PNG_BYTES=64*1024*1024
SEEN_EXEC={} # exact supervised execution receipt, this process only; no adoption

class Bad(ValueError):pass
def need(ok,msg):
    if not ok:raise Bad(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(o):return BP.digest(o)
def exact(o,fields):
    need(isinstance(o,dict) and set(o)==set(fields.split()),'unexpected or missing record fields')

def active_plan(c,id):
    """Independent live numerical replay and current exact owner permission."""
    import gateset as GS
    from manifest import Manifest
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    a=m.d['artifacts'][id];need(a['kind']==BP.KIND and a.get('draft') is True,'preview plan must be private draft')
    p=GS.Ctx(c.root,c.project,m.file(id),m=m,id=id);d=BP.replay(p)
    v=m.verdict(id,BP.OWNER_GATE,BP.OWNER_RULE)
    need(v and v['verdict']=='PASS' and not m._signed(v,'owner',action='verdict',i=id,gate=BP.OWNER_GATE,rule_version=BP.OWNER_RULE,finding='',decision='PASS',evidence=v['evidence']),'current signed exact owner preview permission missing')
    exe=v['evidence'][0]['backend']['path']
    need(BP.canon(v['evidence'])==BP.canon(BP.permission_evidence(m,id,exe)),'owner scope/backend/worker/technical record changed')
    # Every current ancestor byte and version, and no unresolved measured fail.
    tree=M.read_tree(m,[id]);need(set(tree)=={id}|{x['id'] for x in d['ancestors']},'preview ancestor roster differs from exact plan')
    for i in tree:
        for g in {x['gate'] for x in m.d['verdicts'] if x['artifact']==i}:
            r=m.verdict(i,g);need(r is None or r['verdict']!='FAIL','failed preview ancestor '+i+'/'+g)
    guide=BP.read(m.file(d['guide']['id']));native=MotionClock(Fraction(*guide['clock']['hz']),guide['clock']['samples_n'])
    expected_scope(d,guide,native)
    return m,d,guide,v,exe

def expected_scope(plan,guide,clock):
    need(plan['format']==BP.FORMAT and plan['version']==BP.RULES and plan['production_eligible'] is False and plan['provider_authorized'] is False,'wrong private preview plan authority')
    rate=plan['rate'];need(type(rate) is int and rate in (24,48,60),'wrong preview rate')
    rows={}
    for g in guide['frames']:
        for u in g['uses']:
            if u['rate']==str(rate):
                n=u['frame'];need(type(n) is int and type(g['i']) is int and n not in rows,'duplicate/invalid native guide frame')
                rows[n]=(g['i'],g['shot'],g)
    found=plan['frames'];need(found and len(found)<=BP.MAX_FRAMES and [x['n'] for x in found]==sorted(rows),'preview frame scope differs from guide')
    for f in found:
        n=f['n'];i,shot,g=rows[n]
        need(type(f['n']) is int and type(f['i']) is int and f['i']==i==n*clock.export_step(rate) and i<clock.terminal_i and f['shot']==shot,'preview shot/native tick differs')
        need(f['output']==f'frame-{n:06d}.png' and f['camera']==g['camera'],'wrong output frame name or source camera')
    # BP.replay independently reconstructs exact capsules/surfaces and checks
    # projection/geometry. This extra clock check is not float-based.
    return tuple(x['n'] for x in found)

def receipt_scope(receipt,plan,scene_sha):
    exact(receipt,'format scene_sha256 frames authority production_eligible')
    need(receipt['format']==RECEIPT and receipt['scene_sha256']==scene_sha and receipt['authority']=='DRAFT_DIAGNOSTIC_NOT_OBSERVED' and receipt['production_eligible'] is False,'wrong private renderer receipt/authority')
    rows=receipt['frames'];need(isinstance(rows,list) and len(rows)==len(plan['frames']),'receipt frame coverage differs')
    for r,f in zip(rows,plan['frames']):
        exact(r,'n i shot file sha256')
        need(type(r['n']) is int and type(r['i']) is int and (r['n'],r['i'],r['shot'],r['file'])==(f['n'],f['i'],f['shot'],f['output']) and M.hash_ok(r['sha256']),'receipt frame/native tick/shot/file/hash differs')
    return rows

def png_chunks(b,w,h):
    """Reject animation, extra trailing data and invalid chunk CRC before decode."""
    need(0<len(b)<=MAX_PNG_BYTES and b[:8]==b'\x89PNG\r\n\x1a\n','not bounded PNG')
    pos=8;seen=[];header=None
    while pos<len(b):
        need(pos+12<=len(b),'truncated PNG chunk');n=int.from_bytes(b[pos:pos+4],'big');typ=b[pos+4:pos+8];end=pos+n+12
        need(end<=len(b),'truncated PNG data');raw=b[pos+8:pos+8+n]
        need(zlib.crc32(typ+raw)&0xffffffff==int.from_bytes(b[end-4:end],'big'),'PNG chunk CRC mismatch')
        need(typ not in (b'acTL',b'fcTL',b'fdAT'),'animated PNG not permitted')
        if not seen:
            need(typ==b'IHDR' and n==13,'invalid first PNG header');header=struct.unpack('>IIBBBBB',raw)
            need(header[:2]==(w,h) and header[2]==8 and header[3] in (2,6),'wrong opaque RGB/RGBA PNG canvas/bit depth')
        else:need(typ!=b'IHDR','duplicate PNG header')
        seen.append(typ);pos=end
        if typ==b'IEND':need(n==0 and pos==len(b),'trailing data after PNG end');break
    need(seen and seen[-1]==b'IEND' and b'IDAT' in seen,'PNG data/end absent')
    return header

def pixel_identity(a,w,h):
    need(isinstance(a,np.ndarray) and a.dtype==np.uint8 and a.shape in ((h,w,3),(h,w,4)),'decoded pixel canvas/format differs')
    if a.shape[2]==4:need(np.all(a[:,:,3]==255),'diagnostic preview alpha not opaque');a=a[:,:,:3]
    b=np.ascontiguousarray(a)
    return dict(decoded_bgr_sha256=sha(b.tobytes()),decoded_shape=list(b.shape),uniform=bool(np.all(b==b[0,0])))

def read_png(path,w,h):
    p=Path(path);st=p.lstat();need(p.is_file() and not p.is_symlink() and stat.S_ISREG(st.st_mode) and st.st_nlink==1 and st.st_size<=MAX_PNG_BYTES,'missing/unsafe preview image')
    b=p.read_bytes();png_chunks(b,w,h)
    a=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED);x=pixel_identity(a,w,h)
    need(BP.sha(p)==sha(b),'image changed during decode')
    return dict(sha256=sha(b),bytes=len(b),**x)

def geometry_key(f):return digest({k:f[k] for k in ('n','i','shot','camera','primitives')})

def frame_rows(plan,receipt,observations,scene_sha):
    """Pure actual-observation ledger check; pixels must be independently decoded
    upstream by read_png. Synthetic arrays may exercise this in tests only."""
    rr=receipt_scope(receipt,plan,scene_sha)
    need(set(observations)=={x['file'] for x in rr},'missing/extra independently decoded files')
    rows=[];w,h=plan['canvas']
    for f,r in zip(plan['frames'],rr):
        x=observations[r['file']]
        exact(x,'sha256 bytes decoded_bgr_sha256 decoded_shape uniform')
        need(x['sha256']==r['sha256'] and M.hash_ok(x['decoded_bgr_sha256']) and type(x['bytes']) is int and 0<x['bytes']<=MAX_PNG_BYTES and x['decoded_shape']==[h,w,3] and type(x['uniform']) is bool,'decoded preview frame differs from receipt or canvas')
        rows.append(dict(n=f['n'],i=f['i'],shot=f['shot'],file=f['output'],source_geometry_sha256=geometry_key(f),**x))
    return rows

def frame_directory(m,plan_id,plan,receipt):
    root=BP.destination(m,plan_id);folder=root/'frames'
    need(root.is_dir() and folder.is_dir() and root.resolve()==root and folder.resolve()==folder and not root.is_symlink() and not folder.is_symlink(),'unsafe private preview directory')
    expected={x['file'] for x in receipt_scope(receipt,plan,m.d['artifacts'][plan_id]['sha256'])}|{'receipt.json'}
    need({x.name for x in folder.iterdir()}==expected,'private preview folder missing/extra files')
    need(BP.read(folder/'receipt.json')==receipt and BP.sha(folder/'receipt.json')==sha((folder/'receipt.json').read_bytes()),'private renderer receipt differs')
    obs={x['file']:read_png(folder/x['file'],*plan['canvas']) for x in receipt['frames']}
    return folder,frame_rows(plan,receipt,obs,m.d['artifacts'][plan_id]['sha256'])

def expected_argv(m,id,exe):
    return [BP.executable(exe)['path'],'--background','--factory-startup','--disable-autoexec','--python',str(Path(BP.__file__).resolve()),'--','--approved-grey-preview',str(m.path.resolve()),id,m.d['artifacts'][id]['sha256']]

def exposure_summary(m,id,plan,owner,exe,receipt,rows,started_ns,ended_ns):
    need(type(started_ns) is int and type(ended_ns) is int and 0<=started_ns<=ended_ns,'bad supervised timing')
    a=m.d['artifacts'][id];folder=BP.destination(m,id)/'frames'
    return dict(format=EXEC,version=RULES,authority=AUTHORITY,plan=BP.pin(a),guide=plan['guide'],owner_decision_sha256=digest(owner),
                backend=BP.executable(exe),worker_sha256=BP.sha(Path(BP.__file__)),argv_sha256=digest(expected_argv(m,id,exe)),
                receipt_sha256=BP.sha(folder/'receipt.json'),frames=rows,started_ns=started_ns,ended_ns=ended_ns,exit_code=0,reaped=True,production_eligible=False)

def execution_scope(m,id,plan,receipt,rows,owner,exe,e):
    exact(e,'format version authority plan guide owner_decision_sha256 backend worker_sha256 argv_sha256 receipt_sha256 frames started_ns ended_ns exit_code reaped production_eligible')
    want=exposure_summary(m,id,plan,owner,exe,receipt,rows,e['started_ns'],e['ended_ns'])
    need(BP.canon(e)==BP.canon(want),'execution receipt differs from actual registered inputs/owner/backend/frame bytes')

def run_exact(argv,timeout,logdir):
    """Future actual supervised launch. No shell, no environment credentials,
    no process-group release before reaping. Calling execute is separately
    gated; this function is never invoked by a checker/test."""
    need(all(hasattr(os,k) for k in ('waitid','WNOWAIT','WEXITED','WNOHANG','killpg')),'safe process supervision unavailable')
    logdir=Path(logdir);stdout=logdir/'stdout.log';stderr=logdir/'stderr.log'
    env={'PATH':'/usr/bin:/bin','HOME':str(logdir),'TMPDIR':str(logdir),'LANG':'C','LC_ALL':'C'}
    with stdout.open('xb') as a,stderr.open('xb') as b:
        p=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=a,stderr=b,env=env,cwd=logdir,shell=False,start_new_session=True,close_fds=True)
        started=time.monotonic_ns();deadline=time.monotonic()+timeout
        terminal=lambda:os.waitid(os.P_PID,p.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT)
        # Reap in a finally block even on interruption; no witness if any
        # exception or process-group disappearance is uncertain. Persistent
        # private log directory prevents silent retry/reuse of that scope.
        timed=False
        try:
            while terminal() is None and time.monotonic()<deadline:time.sleep(.05)
            timed=terminal() is None
        finally:
            # Signal group before leader reaped; don't signal a reused PID.
            try:os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            end=time.monotonic()+5
            while terminal() is None and time.monotonic()<end:time.sleep(.05)
            need(terminal() is not None,'preview process did not terminate/reap')
            rc=p.wait(timeout=5);end=time.monotonic()+5
            while True:
                try:os.killpg(p.pid,0)
                except ProcessLookupError:break
                need(time.monotonic()<end,'preview process group disappearance unverified');time.sleep(.05)
        return dict(exit_code=-1 if timed else rc,reaped=True,started_ns=started,ended_ns=time.monotonic_ns())

def execute(c,exe,*,authorize_media,timeout=600):
    """Guarded future execution. No calls unless exact owner signature, pinned
    production trust, separate current media authorization and private lock.
    Returns readback receipt as data; registers no artifacts/signatures."""
    raise Bad('private preview has no current signed media-run route; caller callback is not authorization')
    need(callable(authorize_media) and type(timeout) is int and 0<timeout<=3600,'explicit authorized bounded preview required')
    m,d,guide,owner,actual_exe=active_plan(c,c.id)
    need(Path(exe).resolve()==Path(actual_exe) and m.trust==SG.PINNED.resolve(),'unapproved preview backend or external test trust')
    lockdir=m.root/'.private-preview-locks';lockdir.mkdir(exist_ok=True)
    lock=lockdir/(m.d['artifacts'][c.id]['fp']+'.lock')
    need(not lock.is_symlink(),'unsafe preview lock')
    with lock.open('a+') as f:
        try:fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError as e:raise Bad('same preview currently executing') from e
        cmd=BP.command(c,exe)
        need(cmd['runnable'] is True and cmd['diagnostic_only'] is True and cmd['argv']==expected_argv(m,c.id,exe),'preview guard not exact runnable scope')
        need(authorize_media(cmd) is True,'caller media authorization absent')
        # Callback cannot authorize a changed plan; re-run exact signed guard
        # immediately before launching.
        need(BP.command(c,exe)==cmd,'preview changed while obtaining authorization')
        logdir=m.root/'.private-preview-logs'/m.d['artifacts'][c.id]['fp'];logdir.mkdir(parents=True,exist_ok=False)
        result=run_exact(cmd['argv'],timeout,logdir)
        need(result['exit_code']==0 and result['reaped'] is True,'preview renderer did not finish/reap successfully')
        m,d,guide,owner,actual_exe=active_plan(c,c.id)
        receipt=BP.read(BP.destination(m,c.id)/'frames'/'receipt.json')
        folder,rows=frame_directory(m,c.id,d,receipt)
        e=exposure_summary(m,c.id,d,owner,exe,receipt,rows,result['started_ns'],result['ended_ns'])
        # No external fixture signer or receipt can insert this witness. It is
        # only observed from actual supervisor path in this process.
        SEEN_EXEC[(str(m.path.resolve()),c.id,digest(e))]=True
        return e

def typed_parents(c,kind):
    """Fresh current immutable direct refs including closure."""
    from manifest import Manifest
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);a=m.d['artifacts'][c.id]
    need(a['kind']==kind and a.get('draft') is True and m.file(c.id).resolve()==Path(c.file).resolve(),'wrong private diagnostic artifact/kind/path')
    # read_tree includes immutable guard-only ancestors. They are evidence
    # obligations, never substitute for actual direct typed inputs.
    tree=M.read_tree(m,[c.id]);parents=[p['id'] for p in a['parents']]
    need(len(parents)==len(set(parents)),'duplicate direct diagnostic parent')
    return m,a,tree,parents

def pick(m,parents,kind=None,fmt=None):
    out=[]
    for i in parents:
        a=m.d['artifacts'][i]
        if kind is not None and a['kind']!=kind:continue
        if fmt is not None:
            if m.file(i).suffix!='.json':continue
            d=BP.read(m.file(i))
            if not isinstance(d,dict) or d.get('format')!=fmt:continue
        out.append(i)
    need(len(out)==1,'expected exactly one direct '+str(kind or fmt))
    return out[0]
def unchanged(m,tree):
    from manifest import Manifest
    n=Manifest(m.path,project=m.project,trust=m.trust)
    need(M.read_tree(n,tree)==tree,'diagnostic artifact/ancestor changed during readback')

def fact(rule,v,text,me,units=(),required=None,kind='measured',**more):
    return R.finding(rule,v,text,'exact native private diagnostic scope; never final art',entity=me[0],units=units,required=required,unit='preview frames',kind=kind,source='independent native scene replay and actual decoded pixels',checker=CHECKER,artifact=me,**more)

def frame_gate(c):
    me=(getattr(c,'id','preview-frame'),'','','')
    try:
        m,a,tree,parents=typed_parents(c,FRAME_KIND);me=(c.id,a['sha256'],a['version'],a['fp'])
        pid=pick(m,parents,BP.KIND);rid=pick(m,parents,'report',RECEIPT)
        need(all(m.d['artifacts'][i]['kind']=='code' for i in set(parents)-{pid,rid}),'foreign frame input')
        mm,plan,guide,owner,exe=active_plan(c,pid);receipt=BP.read(m.file(rid));rows=receipt_scope(receipt,plan,m.d['artifacts'][pid]['sha256'])
        folder=BP.destination(m,pid)/'frames';need(folder.resolve()==folder and not folder.is_symlink(),'unsafe private frame folder')
        need(m.file(rid).resolve()==folder/'receipt.json' and m.d['artifacts'][rid].get('draft') is True and {x['id'] for x in m.d['artifacts'][rid]['parents']}=={pid},'renderer receipt is not original private draft receipt with exact plan')
        need(m.file(c.id).resolve().parent==folder,'frame not original registered private path')
        row=[x for x in rows if x['file']==m.file(c.id).name];need(len(row)==1,'registered preview frame not in exact receipt')
        row=row[0];image=read_png(m.file(c.id),*plan['canvas'])
        need(image['sha256']==row['sha256']==a['sha256'],'registered actual preview frame hash differs')
        unchanged(m,tree)
        return R.stamp_all([fact('PVP-01','PASS',f"frame {row['n']} native {row['i']} shot {row['shot']} exact decoded PNG identity; diagnostic only",me,[row['n']])],me)
    except (Exception,SystemExit) as e:return R.stamp_all([fact('PVP-01','FAIL',str(e),me)],me)

def make_proof(c,pid,rid,eid,frame_ids):
    """Build data-only proof body from actual registered images. Caller writes
    and registers proof under its declared draft artifact; no auto-register."""
    m,plan,guide,owner,exe=active_plan(c,pid);receipt=BP.read(m.file(rid));folder,rows=frame_directory(m,pid,plan,receipt)
    need(m.d['artifacts'][rid]['kind']=='report' and m.d['artifacts'][rid].get('draft') is True and m.file(rid).resolve()==folder/'receipt.json','original renderer report not exact registered artifact')
    e=BP.read(m.file(eid));need(m.d['artifacts'][eid]['kind']=='report' and m.d['artifacts'][eid].get('draft') is True,'execution report must be private draft')
    execution_scope(m,pid,plan,receipt,rows,owner,exe,e)
    need({p['id'] for p in m.d['artifacts'][eid]['parents']}=={pid,rid},'execution report requires exact plan and original receipt direct parents')
    need({p['id'] for p in m.d['artifacts'][rid]['parents']}=={pid},'renderer report requires exact preview plan direct parent')
    need(len(frame_ids)==len(rows)==len(set(frame_ids)),'registered preview frame set missing/extra')
    frames={}
    for i in frame_ids:
        a=m.d['artifacts'][i];need(a['kind']==FRAME_KIND and a.get('draft') is True,'preview PNG must be typed private draft')
        need({p['id'] for p in a['parents']}=={pid,rid},'frame lacks exact plan/original receipt parents')
        f=m.file(i).resolve();need(f.parent==folder and f.name not in frames,'registered frame path differs or duplicated')
        frames[f.name]=BP.pin(a)
    need(set(frames)=={r['file'] for r in rows},'registered PNG names differ from exact export scope')
    for r in rows:need(frames[r['file']]['sha256']==r['sha256'],'registered PNG hash differs from decoded file')
    tree=M.read_tree(m,[pid,rid,eid,*frame_ids]);unchanged(m,tree)
    return dict(format=PROOF,version=RULES,authority=AUTHORITY,plan=BP.pin(m.d['artifacts'][pid]),receipt=BP.pin(m.d['artifacts'][rid]),execution=BP.pin(m.d['artifacts'][eid]),frames=[dict(r,artifact=frames[r['file']]) for r in rows],production_eligible=False)

def gate(c):
    me=(getattr(c,'id','preview-proof'),'','','')
    try:
        m,a,tree,parents=typed_parents(c,PROOF_KIND);me=(c.id,a['sha256'],a['version'],a['fp'])
        pid=pick(m,parents,BP.KIND);rid=pick(m,parents,'report',RECEIPT);eid=pick(m,parents,'report',EXEC)
        fs=[i for i in parents if m.d['artifacts'][i]['kind']==FRAME_KIND]
        need(all(m.d['artifacts'][i]['kind']=='code' for i in set(parents)-{pid,rid,eid,*fs}),'foreign preview proof input')
        d=make_proof(c,pid,rid,eid,fs);need(BP.canon(d)==BP.canon(BP.read(c.file)),'proof differs from exact registered actual frame/receipt/source data')
        unchanged(m,tree)
        ids=[f['n'] for f in d['frames']];e=BP.read(m.file(eid))
        seen=SEEN_EXEC.get((str(m.path.resolve()),pid,digest(e))) is True
        blank=[f['n'] for f in d['frames'] if f['uniform']]
        F=[fact('PVP-02','PASS',f'{len(ids)} independently decoded exact current diagnostic frames, native source/shot/geometry lineage',me,ids)]
        F.append(fact('PVP-03','PASS' if seen else 'NEEDS REVIEW','current supervisor observed actual guarded backend exit and reaping' if seen else 'execution report is only declared; independent current supervisor witness absent',me,ids if seen else [],ids,kind='measured' if seen else 'declared'))
        ready=seen and not blank
        F.append(fact('PVP-04','NEEDS REVIEW','complete actual scope requires independent private visual review; no anatomy/art/release approval' if ready else 'missing independent execution witness or uniform frames; visual claim cannot be generic-waived',me,ids if ready else [],ids,kind='proxy' if ready else 'declared',uniform_frames=blank))
        return R.stamp_all(F,me)
    except (Exception,SystemExit) as e:return R.stamp_all([fact('PVP-02','FAIL',str(e),me)],me)

def exact_guide_witness(rows,i,want):
    if not rows or not want or len(want)!=len(set(want)) or any(r['verdict']=='FAIL' for r in rows):return False
    good=[r for r in rows if r['rule']=='NGD-01' and r['entity']==i]
    return len(good)==1 and good[0]['verdict']=='PASS' and good[0].get('evidence',{}).get('kind')=='measured' and good[0].get('units')==want and not good[0].get('missing') and not good[0].get('missing_units')

def guide_renderer_gate(c):
    """Numerical backend compatibility only, not proof Blender rendered."""
    me=(getattr(c,'id','guides'),'','','')
    try:
        m= c.m;a=m.d['artifacts'][c.id];me=(c.id,a['sha256'],a['version'],a['fp'])
        from gateset import witness_rows
        from policy import POLICY
        m,records,a=NG.CEL.parent_scope(c,NG.KIND)
        g=BP.read(c.file)
        want=[f['i'] for f in g['frames']]
        rv=POLICY['gates']['native-guides']['native-guides']
        rows=witness_rows(m,c.id,a['version'],a['fp'],'native-guides',rv)
        if not exact_guide_witness(rows,c.id,want):
            g2=NG.make(c);need(BP.canon(g2)==BP.canon(g),'guide differs from native live replay')
        rates=sorted({int(u['rate']) for f in g['frames'] for u in f['uses']})
        n=0;missing=[]
        for r in rates:
            scope=[u['frame'] for f in g['frames'] for u in f['uses'] if u['rate']==str(r)]
            if len(scope)>BP.MAX_FRAMES:missing.append(r);continue
            for pose in BP.POSES:
                p=BP.build_scene(g,dict(format=BP.REQUEST,rate=r,pose=pose,engine='WORKBENCH'),BP.pin(a),{'id':'numeric-compatibility-only'},[])
                n+=len(p['frames'])
        NG.CEL.unchanged(c,m,records)
        return R.stamp_all([fact('PVP-05','NEEDS REVIEW',f'{n} compatible numeric pose/frame conversions; oversized rates {missing}; actual renderer/pixel proof not present',me,[],[x['i'] for x in g['frames']],kind='declared')],me)
    except (Exception,SystemExit) as e:return R.stamp_all([fact('PVP-05','FAIL',str(e),me)],me)

def plan_visual_gate(c):
    """Upstream plan must not depend on its own future render. The separate
    downstream proof carries actual measured pixels and scoped review."""
    me=(getattr(c,'id','preview-plan'),'','','')
    try:
        a=c.m.d['artifacts'][c.id];me=(c.id,a['sha256'],a['version'],a['fp']);d=BP.replay(c)
        return R.stamp_all([fact('PVP-06','NEEDS REVIEW','private preview plan must remain draft; actual independent visual review belongs to downstream native-preview-proof artifact',me,[],[f['n'] for f in d['frames']],kind='declared')],me)
    except (Exception,SystemExit) as e:return R.stamp_all([fact('PVP-06','FAIL',str(e),me)],me)

REGISTRY=[dict(id=k,family='private-preview',purpose=v,applies_to=['preview-frame'],inputs=['native-guide-scene-1','native-preview-scene-1','private-grey-preview-receipt-1','native-preview-execution-1','native-preview-proof-1'],unit='preview-frame',tolerance='exact identity, scope, tick, decoded shape and byte lineage; actual visual review separate',tolerance_source='native guide/preview contracts and owner scope',department='layout',severity='blocking',checker=CHECKER[0],controls=['preview_proof:test_exact_metadata'],faults=['preview_proof:test_metadata_faults']) for k,v in {'PVP-01':'exact current private frame identity','PVP-02':'complete independent decoded frame receipt','PVP-03':'current supervised process witness or missing','PVP-04':'independent scoped visual review only','PVP-05':'numeric Blender scene compatibility, no render approval','PVP-06':'upstream preview plan stays draft'}.items()]
