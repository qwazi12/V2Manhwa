"""Actual approved Bloodshot hybrid2 still worker. No art/pose synthesis, audio,
network, font/model download, release or fabricated landmarks. Output is isolated
Bloodshot pixel candidate, never render-result-1/approved film.

The executable and exact SHA come from the trusted caller, not the render job.
All current request/ledger/source approvals are verified before each invocation
and again before atomic publication. Independent pixel/semantic QA is still owed.
"""
import hashlib,json,os,stat,subprocess,tempfile,sys,time,shutil
from fractions import Fraction
from pathlib import Path
import numpy as np,cv2
HERE=Path(__file__).resolve().parent
if str(HERE) not in sys.path:sys.path.insert(0,str(HERE))
import bloodshot_scene as BS,bloodshot_layers as BL,request as RQ
from manifest import Manifest
from rendered import steady
from motion3_clock import MotionClock
VERSION='bloodshot-render-worker-1'; RULES='bloodshot-render-worker-2'; FORMAT='bloodshot-render-candidate-1'; MAX_BATCH=24; MAX_OUTPUT=1_000_000_000; MAX_TIME=1800

class RenderFailed(RQ.Refused):
    def __init__(self,receipt):
        self.receipt=receipt;super().__init__([receipt['reason']])

def req(ok,msg):BS.require(ok,msg)
def enc(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def roster(q,M):
    """Exact global frame n, native i, and rational presentation time. No timing
    inference from output pixel names or old scene durations."""
    C=MotionClock.from_motion(M);out={}
    req(set(q['rates'])<=set(('24','48','60')) and bool(q['rates']),'unsupported requested rates')
    for r,R in q['rates'].items():
        fps=int(r); frames=R['frames']; step=C.export_step(fps); N=len(C.full_export(fps));req(R['fps']==[fps,1] and N==R['frames_n']==len(frames),'wrong exact export duration/rate')
        rows=[]
        for n,f in enumerate(frames):
            req(type(f['n']) is int and type(f['i']) is int and f['n']==n and f['i']==n*step,'wrong exact native/frame roster'); t=Fraction(n,fps);req(C.time(f['i'])==t,'native time differs from frame time')
            rows.append(dict(n=n,i=f['i'],shot=f['shot'],time=[t.numerator,t.denominator],t_ns=(n*1_000_000_000)//fps))
        out[r]=rows
    return out

def fresh(m,policy,request,ledger,snapshot=None):
    m=Manifest(Path(m.path),project=m.project,trust=m.trust); req(not RQ.permitted(m,policy,request),'request/source approval missing or stale');req(not RQ._approved(m,policy,'layer artwork',ledger,owner=True),'layer approval missing/stale');a=m.d['artifacts'][ledger];q=RQ._read(m,request)
    req(a['kind']=='bloodshotlayers' and RQ.gates_for(policy,a['kind'])[0].get('bloodshot-pixels')==BL.RULES and 'bloodshot-art' in RQ.gates_for(policy,a['kind'])[0] and policy.get('human',{}).get('bloodshot-art')=='owner','missing explicit typed ledger gates')
    # Live bytes are pinned by record, plus exact prior independent reviewer
    # resolutions; a fresh machine check cannot be replaced by a claimed PASS.
    E=BL.findings(m,policy,ledger);old=m.verdict(ledger,'bloodshot-pixels',BL.RULES);strip=lambda rr:[{k:v for k,v in x.items() if k!='finding'} for x in rr]
    req(old is not None and old['verdict']=='NEEDS REVIEW' and all(x['verdict']!='FAIL' for x in E) and BS.exact(strip(old['evidence']),strip(E)),'live layer revalidation failed')
    now=dict(request_id=request,ledger_id=ledger,source_sha256=sha(enc(m.d['source'])),request_sha256=m.d['artifacts'][request]['sha256'],request_fp=m.d['artifacts'][request]['fp'],ledger_sha256=a['sha256'],ledger_fp=a['fp'],input_sha256=sha(enc(q['inputs'])))
    req(snapshot is None or now==snapshot,'registered authority/source/request changed');return m,q,now

def read_png(path,W,H):
    req(path.is_file() and not path.is_symlink() and path.stat().st_size<=32*1024*1024,'missing/unsafe rendered PNG'); b=steady(path)
    req(b[:8]==b'\x89PNG\r\n\x1a\n' and len(b)>=33 and b[12:16]==b'IHDR' and int.from_bytes(b[16:20],'big')==W and int.from_bytes(b[20:24],'big')==H,'rendered PNG header/size differs')
    im=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED);req(im is not None and im.dtype==np.uint8 and im.shape[:2]==(H,W) and im.ndim==3 and im.shape[2] in (3,4),'rendered PNG cannot be decoded at exact RGB(A) canvas')
    if im.shape[2]==4:req(bool((im[:,:,3]==255).all()),'unexpected transparent final composite')
    return b,im[:,:,:3]

def check_batch(folder,summary,rows,size):
    """Actual CLI timestamps/roster, actual decoded pixel hashes. Still images
    have no container PTS: CLI t_ns plus exact rational requested time is proof
    of scheduling, not a final video's decoded PTS."""
    expected=[r['n'] for r in rows];S=summary.get('pictures')
    req(isinstance(S,list) and all(type(x.get('frame')) is int and type(x.get('t_ns')) is int for x in S) and [x['frame'] for x in S]==expected,'renderer returned wrong frame roster/order')
    req([x['t_ns'] for x in S]==[r['t_ns'] for r in rows],'renderer returned shifted timestamps')
    want={f'f{n}.png' for n in expected};req({p.name for p in folder.iterdir()}==want,'extra/missing renderer output')
    F=[];W,H=size
    for r in rows:
        p=folder/f'f{r["n"]}.png';b,im=read_png(p,W,H);F.append(dict(r,image_sha256=sha(b),decoded_bgr_sha256=sha(im.tobytes()),width=W,height=H,bytes=len(b)))
    return F

def render(m,policy,request,ledger,out,exe,exe_sha,timeout=MAX_TIME,host_cwd=None,*,supervisor=None,diagnostic_legacy=False,approved_media=False):
    """Actual executable path; output atomically visible only after exact check.
    Nothing is started unless the exact registered request and ledger permit it."""
    from render.isolated_backend import Supervisor
    req(approved_media is True,'explicit approved media invocation required')
    from studio import media_authority as MA
    MA.active('candidate')
    req(diagnostic_legacy is False,'legacy unisolated renderer is retired; use the current isolated candidate')
    # Explicit old diagnostic path can never be a production candidate.
    req(type(diagnostic_legacy) is bool and ((type(supervisor) is Supervisor and not diagnostic_legacy and host_cwd is None) or (supervisor is None and diagnostic_legacy)),'verified fixed isolated supervisor required; no unisolated production fallback')
    if supervisor is not None:supervisor.verify_current(m,request,ledger,exe,exe_sha)
    m,q,pin=fresh(m,policy,request,ledger);R=roster(q,RQ.files(m,q)['movement']); req(0<timeout<=MAX_TIME,'bounded timeout required');out=Path(out).absolute();req(out.parent.is_dir() and not out.exists() and not out.is_symlink(),'new destination required');exe=Path(exe).resolve();req(exe.is_file() and os.access(exe,os.X_OK) and sha(steady(exe))==exe_sha,'unavailable/unverified Bloodshot executable')
    # Native macOS UI host may require process locale/session/temporary path.
    # Never forward API keys, auth tokens, arbitrary loader injections or network config.
    host_env={}
    if diagnostic_legacy:
        host_cwd=Path(host_cwd or exe.parent).resolve();req(host_cwd.is_dir(),'trusted diagnostic host working directory unavailable')
        host_env={k:os.environ[k] for k in ('HOME','USER','LOGNAME','TMPDIR','LANG','LC_ALL','LC_CTYPE','XPC_FLAGS','XPC_SERVICE_NAME','__CF_USER_TEXT_ENCODING') if k in os.environ}
        host_env['PATH']='/usr/bin:/bin'
    total=0;start=time.monotonic()
    with tempfile.TemporaryDirectory(prefix='.bloodshot-attempt-',dir=out.parent) as tmp:
        tmp=Path(tmp);E=BS.export(m,policy,request,ledger,tmp/'job',exe,exe_sha);P=tmp/'result';P.mkdir();all_frames={};logs=[];lints={}
        def invoke(argv,env,batch_out=None):
            fresh(m,policy,request,ledger,pin);req(sha(steady(exe))==exe_sha,'renderer executable changed');left=timeout-(time.monotonic()-start);req(left>0,'render exceeded total timeout')
            phase='lint' if '--lint' in argv else 'stills'
            try:
                if supervisor is None:p=subprocess.run(argv,env={**host_env,**env},cwd=host_cwd,capture_output=True,timeout=left)
                else:
                    runtime=tmp/f'isolated-{len(supervisor.invocations)}';runtime.mkdir(mode=0o700)
                    p=supervisor.invoke(argv,env,tmp/'job',batch_out,runtime,q['size'],left)
            except subprocess.TimeoutExpired as e:raise RenderFailed(dict(format='bloodshot-render-failure-1',request=pin,exe_sha256=exe_sha,phase=phase,status='FAIL_NO_OUTPUT_PUBLISHED',reason='Bloodshot timed out')) from e
            if p.returncode!=0:raise RenderFailed(dict(format='bloodshot-render-failure-1',request=pin,exe_sha256=exe_sha,phase=phase,exit=p.returncode,status='FAIL_NO_OUTPUT_PUBLISHED',stdout_sha256=sha(p.stdout),stderr_sha256=sha(p.stderr),reason='Bloodshot exited '+str(p.returncode)+': '+p.stderr.decode(errors='replace')[-500:]))
            req(sha(steady(exe))==exe_sha,'renderer executable changed while running');fresh(m,policy,request,ledger,pin)
            try:return json.loads(p.stdout)
            except ValueError:raise RQ.Refused(['renderer did not return exact JSON receipt'])
        for c in E['commands']:
            r=c['rate']; rows=R[r];scene=tmp/'job'/c['scene'];req(sha(steady(scene))==c['sha256'],'scene bytes changed');lint=invoke(c['argv'],c['env']);req(lint.get('clean') is True and lint.get('frames')==len(rows),'actual Bloodshot lint did not cover exact frames');lints[r]=dict(scene_sha256=c['sha256'],receipt=lint);rate_dir=P/r;rate_dir.mkdir();F=[]
            for k in range(0,len(rows),MAX_BATCH):
                group=rows[k:k+MAX_BATCH];d=tmp/f'batch-{r}-{k}';d.mkdir();at=','.join('f'+str(x['n']) for x in group)
                argv=[str(exe),'--stills',str(d),'--at',at,'--json','--size',f"{q['size'][0]}x{q['size'][1]}",'--shutter-samples','1','--shutter-deg','0','--no-dither','--no-audio']
                summary=invoke(argv,c['env'],d);records=check_batch(d,summary,group,q['size']);total+=sum(x['bytes'] for x in records);req(total<=MAX_OUTPUT,'render output byte cap exceeded')
                for x in records:
                    name=f'f{x["n"]}.png';src=d/name;dest=rate_dir/name;os.replace(src,dest);req(sha(steady(dest))==x['image_sha256'],'render changed during staging');x['path']=f'{r}/{name}'
                F+=records;logs.append(dict(rate=r,frames=[x['n'] for x in records],cli_sha256=sha(enc(summary)),cli_receipt=summary,scene_sha256=c['sha256']));d.rmdir()
            req([x['n'] for x in F]==[x['n'] for x in rows],'incomplete rate');all_frames[r]=F
        fresh(m,policy,request,ledger,pin)
        if supervisor is not None:(tmp/'job').chmod(0o700)
        receipt=dict(format=FORMAT,version=VERSION,authority='LEGACY_UNISOLATED_DIAGNOSTIC_ONLY' if diagnostic_legacy else 'CANDIDATE_ONLY_NO_ART_OBSERVER_OR_RELEASE',request=pin,exe_sha256=exe_sha,size=q['size'],rates=all_frames,complete_three_rates=set(R)=={'24','48','60'},timing='exact requested native frame and CLI nanoseconds; no container PTS yet',batches=logs,lints=lints)
        (P/'render-candidate.json').write_bytes(enc(receipt));req(not out.exists(),'destination appeared during render');os.rename(P,out);return receipt

def _f(v,text):return dict(rule='BSW-01',verdict=v,shot='all',frames=None,observed=text,expected='actual exact frame pixels/clock/source ledger; independent observation and film review remain owed')
def gate(c):
    """Typed diagnostic candidate gate; never releases or certifies execution of
    a renderer from a self-reported receipt. Revalidates every actual PNG."""
    try:
        import policy as PL
        a=c.m.d['artifacts'][c.id];parents={p['id']:p for p in a['parents']};Q=[i for i in parents if c.m.d['artifacts'][i]['kind']=='renderrequest'];L=[i for i in parents if c.m.d['artifacts'][i]['kind']=='bloodshotlayers'];req(len(Q)==len(L)==1,'exact request/ledger registered parents required')
        for i in (Q[0],L[0]):req(all(parents[i][k]==c.m.d['artifacts'][i][k] for k in ('sha256','fp','version')),'stale registered input')
        m,q,pin=fresh(c.m,PL.POLICY,Q[0],L[0]);d=json.loads(steady(c.file));req(d.get('format')==FORMAT and d.get('version')==VERSION and d.get('authority')=='CANDIDATE_ONLY_NO_ART_OBSERVER_OR_RELEASE' and d.get('request')==pin and d.get('size')==q['size'],'stale candidate authority/clock')
        R=roster(q,RQ.files(m,q)['movement']);req(set(d['rates'])==set(R) and set(d['lints'])==set(R) and d['complete_three_rates']==(set(R)=={'24','48','60'}),'incomplete rate evidence')
        base=Path(c.file).resolve().parent;N=0
        for r,rows in R.items():
            lint=d['lints'][r];req(lint['receipt'].get('clean') is True and lint['receipt'].get('frames')==len(rows),'lint evidence incomplete');B=[x for x in d['batches'] if x['rate']==r];actual=[]
            for b in B:
                S=b['cli_receipt'];req(b['scene_sha256']==lint['scene_sha256'] and b['cli_sha256']==sha(enc(S)) and b['frames']==[x['frame'] for x in S['pictures']],'batch receipt mismatch');actual.extend((x['frame'],x['t_ns']) for x in S['pictures'])
            req(actual==[(x['n'],x['t_ns']) for x in rows],'wrong CLI batch frame/time roster');F=d['rates'][r];req(len(F)==len(rows),'wrong image roster');req({p.name for p in (base/r).iterdir()}=={f'f{x["n"]}.png' for x in rows},'extra/missing rate files')
            for x,w in zip(F,rows):
                req(all(x.get(k)==v for k,v in w.items()) and x['path']==f'{r}/f{w["n"]}.png','wrong frame identity or path');b,im=read_png(base/x['path'],*q['size']);req(sha(b)==x['image_sha256'] and sha(im.tobytes())==x['decoded_bgr_sha256'] and len(b)==x['bytes'] and [x['width'],x['height']]==q['size'],'actual candidate pixel hash mismatch');N+=1
        return [_f('PASS',f'{N} actual PNGs, exact requested clock and CLI receipt rows'),_f('NEEDS REVIEW','CLI receipt cannot independently establish renderer execution/semantics; actual independent observer and complete final film proof are required')]
    except Exception as x:return [_f('FAIL',str(x)[:500])]


REGISTRY=[dict(id='BSW-01',family='bloodshot-technical-candidate',purpose='actual output byte/decoded pixel identity, exact native roster and CLI scheduling receipt; backend execution and semantics remain review',applies_to=['artifact','frame'],inputs=['render-1','bloodshot-layer-assets-1','bloodshot-render-candidate-1'],unit='native-frame',tolerance='exact roster/time and output hashes',tolerance_source='exact native motion clock and registered output readback',department='render',severity='blocking',checker='render/worker.py',controls=['e5_bloodshot_registry:test_worker_gate_live'],faults=['e5_bloodshot_registry:'+x for x in ('test_worker_gate_bad_timestamp','test_worker_gate_wrong_native','test_worker_gate_missing_frame','test_worker_gate_actual_pixel_mismatch')])]
