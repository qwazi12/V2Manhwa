"""Independent image-only preview observation and measured comparison.

No renderer object IDs, actual depth, renderer joint readback or expected masks
are delivered to the blind process. The independently approved numerical guide
is used only by the separate checker after acquisition. No enrollment exists
until independent tests/reviewer establish actual model capability.
"""
import hashlib,json,math,os,platform,re,signal,subprocess,sys,tempfile,time
from pathlib import Path
from types import MappingProxyType
import numpy as np
from motion import preview_technical as T,preview_alignment as PA,worker as W,blender_preview_worker as BP
from finish import native_guides as NG,native_guide_worker as GW,production_cel_worker as CW,production_cels as PC
from studio import media_authority as MA,role_output as RO
import observer as OB
ROOT=Path(__file__).resolve().parents[1];COMMAND='motion/preview_visual.py'
CAP='native-preview-observer-capability';JOB='native-preview-visual-job';OBS='native-preview-visual-observation';JUDGE='native-preview-visual-judgement';MODES=(JOB,OBS,JUDGE)
CAP_RULE='native-preview-observer-capability-1';JOB_RULE='native-preview-visual-job-1';OBS_RULE='native-preview-visual-observation-1';JUDGE_RULE='native-preview-visual-judgement-1';REVIEW='preview-observer-capability-review';REVIEW_RULE='preview-observer-capability-review-1'
ANSWER='preview-blind-answer-1';CAPABILITIES=('anonymous-region','instance-silhouette','joint-visibility','occlusion-order');REQUIRED_CAPABILITIES=CAPABILITIES[1:];ENROLLED=MappingProxyType({});SEEN_SUPERVISION=set()
THRESHOLDS={'visible_iou':.75,'association_margin':.10,'min_unambiguous_overlap':.25,'joint_pixels':3.0}
MAX_PIXELS=1920*1080;MAX_REGIONS=64;MAX_RUNS=250_000;MAX_ANSWER=32*1024*1024;MAX_ENTITIES=48;TIMEOUT=600
SANDBOX=Path('/usr/bin/sandbox-exec');PATHS={x:x+'.json' for x in MODES}
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)
def hx(x):return type(x)is str and re.fullmatch('[a-f0-9]{64}',x) is not None

def runs_valid(r,limit):
    need(type(r)is list and len(r)<=MAX_RUNS,'invalid bounded RLE runs');end=None
    for x in r:
        need(type(x)is list and len(x)==2 and all(type(z)is int for z in x) and x[0]>=0 and x[1]>0 and x[0]+x[1]<=limit and (end is None or x[0]>end),'noncanonical, overlapping, adjacent or out-of-canvas RLE');end=x[0]+x[1]
    return r

def area(r):return sum(x[1] for x in r)
def intersect(a,b):
    i=j=0;out=[]
    while i<len(a) and j<len(b):
        x,l=a[i];y,k=b[j];lo=max(x,y);hi=min(x+l,y+k)
        if hi>lo:out.append([lo,hi-lo])
        if x+l<=y+k:i+=1
        else:j+=1
    return out

def iou(a,b):
    n=area(intersect(a,b));d=area(a)+area(b)-n;return n/d if d else 1.
def contains(r,i):return any(a<=i<a+n for a,n in r)
def mask_runs(mask):
    v=np.asarray(mask,bool).reshape(-1);e=np.flatnonzero(np.diff(np.r_[False,v,False]));return [[int(a),int(b-a)] for a,b in zip(e[::2],e[1::2])]

def answer_scope(a,canvas):
    need(type(a)is dict and set(a)=={'format','canvas','regions','relations','unknown'} and a['format']==ANSWER and a['canvas']==canvas,'wrong independent preview answer schema/canvas')
    w,h=canvas;need(type(w)is int and type(h)is int and w>0 and h>0 and w*h<=MAX_PIXELS,'bounded independent image canvas required')
    need(type(a['regions'])is list and len(a['regions'])<=MAX_REGIONS and type(a['relations'])is list and len(a['relations'])<=MAX_REGIONS**2 and type(a['unknown'])is list and len(a['unknown'])<=32 and all(type(x)is str and 0<len(x)<=200 for x in a['unknown']),'invalid bounded answer roster')
    ids=set();count=0
    for x in a['regions']:
        need(type(x)is dict and set(x)=={'id','kind','runs','landmarks'} and type(x['id'])is str and re.fullmatch('[A-Za-z0-9._:-]{1,128}',x['id']) is not None and x['id'] not in ids and x['kind'] in ('actor','prop','set','unknown'),'foreign/duplicate blind region identity');ids.add(x['id'])
        runs_valid(x['runs'],w*h);need(x['runs'],'empty claimed visible region');count+=len(x['runs']);need(count<=MAX_RUNS,'aggregate blind mask runs exceed bound')
        lm=x['landmarks'];need(type(lm)is dict and len(lm)<=256,'invalid blind landmark roster')
        for k,v in lm.items():
            need(type(k)is str and re.fullmatch('[A-Za-z0-9._:-]{1,128}',k) and type(v)is dict and set(v)=={'state','pixel'} and v['state'] in ('visible','occluded','outside','unknown'),'invalid independent landmark state')
            q=v['pixel'];need((v['state']=='visible' and type(q)is list and len(q)==2 and all(type(z) in (int,float) and math.isfinite(z) for z in q) and 0<=q[0]<w and 0<=q[1]<h) or (v['state']!='visible' and q is None),'hidden/unknown landmark cannot invent visible coordinate')
    seen=set()
    for x in a['relations']:
        need(type(x)is dict and set(x)=={'a','b','state'} and x['a'] in ids and x['b'] in ids and x['a']!=x['b'] and x['state'] in ('a-front','b-front','mixed','unknown'),'invalid independently observed relation')
        key=tuple(sorted((x['a'],x['b'])));need(key not in seen,'duplicate independent pair relation');seen.add(key)
    return a

def capability(doc):
    need(type(doc)is dict and set(doc)=={'format','name','version','code','capabilities','tested_sha256','protocol','interpreter','resources','thresholds'} and doc['format']==CAP_RULE and doc['protocol']==ANSWER and type(doc['capabilities'])is list and bool(doc['capabilities']) and doc['capabilities']==[k for k in CAPABILITIES if k in doc['capabilities']] and doc['thresholds']==THRESHOLDS,'wrong independently verified preview capability descriptor')
    name=doc['name'];entry=ENROLLED.get(name);base=OB.enrollment(name)
    wait(isinstance(entry,dict) and base['origin']=='real' and name not in getattr(OB,'_test',{}),'no separately production-enrolled preview observer capability')
    E=base['entry'];script=OB.script_of(E);need(script.is_relative_to(ROOT/'observer') and all(p.is_relative_to(ROOT/'observer') for p in OB.files_of(script)),'observer code must be independent of renderer/studio/guide implementation');need(entry==doc and (doc['code'],doc['version'])==(E['code'],str(E['version'])) and hx(doc['tested_sha256']),'capability differs from current independently enrolled code/tests')
    # Per-capability controls and faults must be independently certified,
    # not generic OB test success. Registry record binds exact test digest.
    tested=E.get('preview_tested');wait(isinstance(tested,dict) and tested.get('code')==E['code'] and tested.get('thresholds')==THRESHOLDS and BP.digest(tested)==doc['tested_sha256'],'missing independent preview-specific test record')
    for k in doc['capabilities']:
        for mode in ('controls','faults'):
            rows=tested.get(k,{}).get(mode,[]);need(len({r.get('id') for r in rows})>=2 and all(r.get('right') is True and hx(r.get('picture')) and hx(r.get('answer')) for r in rows),'independent per-capability controls/faults absent')
    py=Path(doc['interpreter']['path']);need(py==Path(sys.executable).resolve() and py.is_file() and BP.sha(py)==doc['interpreter']['sha256'],'actual observer interpreter differs')
    need(type(doc['resources'])is list and len(doc['resources'])<=64,'invalid explicit model resource roster')
    resource_bytes=0
    for r in doc['resources']:
        p=Path(r['path']);resource_bytes+=p.stat().st_size if p.is_file() else 0;need(resource_bytes<=4_000_000_000,'bounded independently approved model resources exceeded');need(set(r)=={'path','sha256'} and p.is_absolute() and p.resolve()==p and p.is_file() and not p.is_symlink() and hx(r['sha256']) and BP.sha(p)==r['sha256'],'actual observer model resource changed')
    approved_paths={x['path'] for x in doc['resources']}
    for arg in E['command'][1:]:
        need(type(arg)is str and len(arg)<=4000 and (arg in approved_paths or re.fullmatch(r'--[a-zA-Z0-9_-]+',arg) is not None or ('=' in arg and re.fullmatch(r'--[a-zA-Z0-9_-]+',arg.split('=',1)[0]) and arg.split('=',1)[1] in approved_paths) or re.fullmatch(r'[0-9]+(?:\.[0-9]+)?',arg) is not None),'observer command may name only independently approved model resources/flags, not source labels')
    return E

def declaration(mode,d):
    need(mode in MODES and type(d)is dict and type(d.get('fps'))is int and d['fps'] in (24,48,60) and type(d.get('frames'))is list and len(d['frames'])==2 and type(d['frames'][0])is int and d['frames']==[d['frames'][0],d['frames'][0]] and d['frames'][0]>=0 and type(d.get('shot'))is str and d['shot'],'exact visual preview frame declaration required')
    need(RO.matches(d,dict(id=d.get('id'),kind=mode,path=PATHS[mode],fps=d['fps'],shot=d['shot'],frames=d['frames'])),'wrong exact visual preview output');return d

def capability_scope(m,id):
    a=m.d['artifacts'][id];need(a['kind']==CAP and not a.get('draft') and not a['parents'] and not a.get('guard_parents'),'actual capability must be separately registered given source')
    d=NG.CEL.read(m.file(id));capability(d);registered_paths={m.file(i).resolve() for i,a in m.d['artifacts'].items() if a['kind']!='code'};need(all(Path(x['path']) not in registered_paths and not Path(x['path']).is_relative_to(m.root.resolve()) and (not Path(x['path']).is_relative_to(ROOT) or Path(x['path']).is_relative_to(ROOT/'observer'/'models')) for x in d['resources']),'observer resource may not contain project or renderer data')
    return dict(artifact=PC.pin(a),descriptor=d,supervisor_sha256=BP.sha(Path(__file__)),sandbox_sha256=BP.sha(SANDBOX),host=dict(system=platform.system(),release=platform.release(),machine=platform.machine()),independence='IMAGE_ONLY_NO_RENDERER_LABEL_DEPTH_JOINTS_OR_EXPECTED_SOURCE',isolation_requirements=['read-only anonymous picture only','no project or renderer sidecar','no network or arbitrary executable','bounded process-group termination','independent tested model code/resources'],production_release=False)

def reviewer(m,id):
    s=capability_scope(m,id);v=m.verdict(id,REVIEW,REVIEW_RULE)
    wait(v and v['verdict']=='PASS' and not m._signed(v,'reviewer',action='verdict',i=id,gate=REVIEW,rule_version=REVIEW_RULE,finding='',decision='PASS',evidence=v['evidence']),'independent enrolled capability reviewer signature absent')
    need(v['evidence']==[dict(rule='PVO-CAP-REVIEW',verdict='PASS',observed='independently tested image-only preview capability',scope=s)] and m.trust is not None,'wrong exact capability review scope')
    from studio import signer as SG
    F=m._facts(action='verdict',i=id,gate=REVIEW,rule_version=REVIEW_RULE,finding='',decision='PASS',evidence=v['evidence'],who=v['by'],key=v['key_id'],event=v['event'],time=v['time'])
    need(SG.verify(F,v['sig'],m.trust,'reviewer')=='reviewer','owner does not substitute independent capability reviewer');return s

def row(c,rule,v,text,rv,kind='measured',units=()):
    a=c.m.d['artifacts'][c.id];return [dict(rule=rule,verdict=v,entity=c.id,unit='item',units=list(units) if v=='PASS' else [],missing=[] if v=='PASS' else list(units or [c.id]),shot=a.get('shot') or 'all',frames=a.get('frames'),expected='exact independent blind visual preview evidence only',observed=str(text)[:400],evidence=dict(kind=kind,source='registered flattened image and independently observed scope',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='motion/preview_visual.py',checker_version=rv))]

def capability_gate(c):
    try:
        m,rec,a=NG.CEL.parent_scope(c,CAP);capability_scope(m,c.id);NG.CEL.unchanged(c,m,rec)
        return row(c,'PVO-01','PASS','current independently enrolled model code/tests and exact immutable capability',CAP_RULE,units=[c.id])
    except Hold as e:return row(c,'PVO-01','NEEDS REVIEW',str(e),CAP_RULE,'declared')
    except (Exception,SystemExit) as e:return row(c,'PVO-01','FAIL',str(e),CAP_RULE)

def stage_shape(c,a,rec,mode):
    st=[s for s in c.project.get('stages',[]) if len(s.get('makes',[]))==1 and s['makes'][0]['id']==a['id']]
    need(len(st)==1 and st[0].get('run')==['{py}',COMMAND,mode] and not st[0].get('diagnostic'),'exact trusted independent preview stage required');st=st[0];d=declaration(mode,st['makes'][0])
    need(a.get('shot')==d['shot'] and a.get('frames')==d['frames'],'visual preview typed frame/shot differs')
    GW.declared_scope(dict(st,guard_inputs=st.get('guard_inputs',[])),rec,PC.selected(a),PC.guarded(a));return d

def forbidden(a,rec):
    # Label/depth/joint bytes from the renderer may not be selected or passed
    # as guards to independent visual stages. Execution receipt lineage can
    # name other readbacks, but no actual such artifacts are inputs here.
    need(not any(rec[i][1]['kind'] in (T.LABEL,T.DEPTH,T.JOINTS,T.ALIGN) for i in [*PC.selected(a),*PC.guarded(a)]),'renderer-labelled/depth/joint evidence cannot enter independent visual observation')

def job(c,m,rec,a):
    d=stage_shape(c,a,rec,JOB);forbidden(a,rec)
    ids={k:NG.CEL.one(a,rec,k) for k in (NG.NUMERICAL_KIND,T.KIND,T.RGBA,CAP)};need(set(PC.selected(a))==set(ids.values()),'wrong exact independent job selected roles');PC.approved(c,m,[*PC.selected(a),*PC.guarded(a)])
    gs,ps,rs,cap=[ids[k] for k in (NG.NUMERICAL_KIND,T.KIND,T.RGBA,CAP)];g=NG.CEL.read(rec[gs][0]);p=NG.CEL.read(rec[ps][0]);r=rec[rs][1];cs=reviewer(m,cap)
    need(p['scene']['guide']==PC.pin(rec[gs][1]) and gs in {x['id'] for x in rec[ps][1]['parents']} and ps in {x['id'] for x in r['parents']} and r['shot']==d['shot'] and r['frames']==d['frames'],'wrong current guide/plan/actual flattened frame')
    n=d['frames'][0];F=[f for f in p['scene']['frames'] if f['n']==n];S=[s for s in p['alignment_scope'] if s['n']==n];need(len(F)==len(S)==1 and p['scene']['rate']==d['fps'] and F[0]['shot']==d['shot'] and BP.digest(F[0])==S[0]['geometry_sha256'],'wrong exact qualified preview clock')
    gf=[f for f in g['frames'] if f['i']==F[0]['i'] and f['shot']==F[0]['shot']];need(len(gf)==1,'exact corresponding numerical guide scope missing')
    ents={}
    for x in F[0]['primitives']:
        k='actor' if x['primitive']=='capsule' else gf[0]['objects'][x['object']]['role'];identity=x['actor'] if k=='actor' else x['object'];key=k+'::'+identity
        ents.setdefault(key,dict(kind=k,identity=identity,parts=[]))['parts'].append(x['id'])
    for v in ents.values():v['parts'].sort()
    units=sorted([*('silhouette::'+x for x in ents),*('joint::'+x for x in S[0]['joint_roster']), 'occlusion::all-visible-entities'])
    need(len(ents)<=MAX_ENTITIES and len(units)==len(set(units)),'bounded exact independent expected unit scope')
    bound=dict(guide=PC.pin(rec[gs][1]),plan=PC.pin(rec[ps][1]),picture=PC.pin(r),capability=PC.pin(rec[cap][1]),geometry_sha256=S[0]['geometry_sha256'],pose=p['scene']['pose'])
    return dict(format=JOB_RULE,bound=bound,clock=dict(shot=d['shot'],frame=n,i=F[0]['i'],fps=d['fps']),canvas=p['scene']['canvas'],entities=ents,joints=S[0]['joint_roster'],units=units,observer=cs['descriptor']['name'],authority='INDEPENDENT_IMAGE_ONLY_EXPECTATION_NOT_OBSERVATION',production_release=False)

def exact_job(c,m,rec,a,id):
    from gateset import Ctx
    r=rec[id];d=NG.CEL.read(r[0]);want=job(Ctx(c.root,c.project,r[0],m=m,id=id),m,rec,r[1]);need(NG.same(d,want),'stored job differs from exact current independently owed scope');return d

def sandbox_profile(entry,doc,job_dir,private):
    from sysconfig import get_paths
    script=OB.script_of(entry);py=Path(doc['interpreter']['path']);roots={Path(x).resolve() for k,x in get_paths().items() if k in ('stdlib','platstdlib','purelib','platlib') and Path(x).is_dir()};need(roots and all(p!=Path('/') and not ROOT.is_relative_to(p) for p in roots),'unsafe interpreter read scope')
    files=[*OB.files_of(script),*(Path(r['path']) for r in doc['resources'])];job_dir=Path(job_dir).resolve();private=Path(private).resolve();out=private/'seen.json';q=lambda p:json.dumps(str(p))
    anc=set()
    for p in [py,job_dir,private,out,*roots,*files]:anc.update(p.parents)
    reads=[f'(subpath {q(x)})' for x in sorted(roots,key=str)]+[f'(subpath {q(x)})' for x in ('/System/Library','/usr/lib')]+[f'(literal {q(x)})' for x in [py,*files,job_dir,job_dir/'picture.png',private,out,'/dev/null','/dev/urandom','/dev/random']]
    return '\n'.join(['(version 1)','(deny default)',f'(allow process-exec (literal {q(py)}))','(deny process-fork)','(deny network*)','(allow sysctl-read)','(allow file-read-metadata '+' '.join(f'(literal {q(x)})' for x in sorted(anc,key=str))+')','(allow file-read* '+' '.join(reads)+')',f'(allow file-write* (literal {q(out)}) (subpath {q(private/"tmp")}) (subpath {q(private/"home")}))'])+'\n'

def acquire(jobdoc,cap_scope,picture):
    """Real future independent local observer. The only input is re-encoded
    flattened RGB with an anonymous name. No arbitrary launch callback,
    provider, renderer annotations, actual depth or expected guide reaches it."""
    MA.active(OBS);capdoc=cap_scope['descriptor'];entry=capability(capdoc);wait(platform.system()=='Darwin' and SANDBOX.is_file() and cap_scope['sandbox_sha256']==BP.sha(SANDBOX),'no reviewed isolated preview observer backend')
    import cv2
    p=Path(picture);raw=p.read_bytes();need(W.sha(raw)==jobdoc['bound']['picture']['sha256'],'actual flattened source changed');px=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR);width,height=jobdoc['canvas'];need(px is not None and px.shape==(height,width,3) and px.dtype==np.uint8,'wrong actual decoded flattened image')
    identity=OB.begin(capdoc['name']);need(identity['code']==capdoc['code'] and identity['version']==capdoc['version'],'actual observer identity changed')
    with tempfile.TemporaryDirectory(prefix='blind-preview-') as tmp:
        root=Path(tmp).resolve();jobdir=root/'picture-only';jobdir.mkdir();private=root/'runtime';private.mkdir();(private/'tmp').mkdir();(private/'home').mkdir()
        inp=jobdir/'picture.png';need(cv2.imwrite(str(inp),px),'anonymous image write failed');anonymous_sha=BP.sha(inp);inp.chmod(0o400) # sandbox denies job-directory writes; parent can always clean up
        pol=sandbox_profile(entry,capdoc,jobdir,private);pp=root/'isolated.sb';pp.write_text(pol);pp.chmod(0o400);out=private/'seen.json';argv=[str(SANDBOX),'-f',str(pp),capdoc['interpreter']['path'],'-I',identity['script'],*identity['command'],str(inp),str(out)]
        env={'PATH':'/usr/bin:/bin','HOME':str(private/'home'),'TMPDIR':str(private/'tmp'),'LANG':'C','PYTHONDONTWRITEBYTECODE':'1','OMP_NUM_THREADS':'2'}
        need(all(hasattr(os,k) for k in ('waitid','WNOWAIT','WEXITED','WNOHANG','killpg')),'safe independent observer process supervision unavailable')
        MA.active(OBS);capability(capdoc);need(cap_scope['sandbox_sha256']==BP.sha(SANDBOX),'approved observer sandbox changed');started=time.monotonic_ns();proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=private,env=env,shell=False,start_new_session=True,close_fds=True)
        term=lambda:os.waitid(os.P_PID,proc.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT);bad=False
        try:
            end=time.monotonic()+TIMEOUT
            while term() is None:
                if time.monotonic()>end or (out.exists() and out.stat().st_size>MAX_ANSWER):bad=True;break
                time.sleep(.05)
        finally:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            end=time.monotonic()+5
            while term() is None and time.monotonic()<end:time.sleep(.05)
            need(term() is not None,'independent observer process unreaped');exit=proc.wait(timeout=5);end=time.monotonic()+5
            while True:
                try:os.killpg(proc.pid,0)
                except ProcessLookupError:break
                need(time.monotonic()<end,'observer descendants not reaped');time.sleep(.05)
        need(not bad and exit==0 and out.is_file() and not out.is_symlink() and out.stat().st_nlink==1 and out.stat().st_size<=MAX_ANSWER and BP.sha(pp)==W.sha(pol.encode()),'independent observer stopped without exact bounded answer')
        ans=answer_scope(W.exact_json(out.read_bytes(),'independent preview answer'),jobdoc['canvas']);supervision=dict(profile_sha256=W.sha(pol.encode()),argv_sha256=BP.digest(argv),anonymous_picture_sha256=anonymous_sha,started_ns=started,ended_ns=time.monotonic_ns(),exit=exit,group_reaped=True,picture_only=True)
        need(BP.sha(inp)==anonymous_sha,'anonymous flattened input changed during observer')
    MA.active(OBS);capability(capdoc)
    # Exact receipt digest includes the complete blind answer (anonymous
    # identities, mask intervals, landmarks, pair states and unknowns).
    parts=[dict(id='blind-preview-answer',answer=ans)]
    receipt=OB.finish(identity,raw,px.tobytes(),jobdoc['clock'],jobdoc['bound'],jobdoc['units'],parts,proc.pid,exit)
    SEEN_SUPERVISION.add((BP.digest(receipt),BP.digest(supervision)))
    return dict(source='observer',observer=dict(name=capdoc['name'],version=capdoc['version']),parts=parts,receipt=receipt,supervision=supervision)

def supervision_ok(obs):
    s=obs.get('supervision')
    need(type(s)is dict and set(s)=={'profile_sha256','argv_sha256','anonymous_picture_sha256','started_ns','ended_ns','exit','group_reaped','picture_only'} and s['exit']==0 and s['group_reaped'] is True and s['picture_only'] is True and type(s['started_ns'])is int and type(s['ended_ns'])is int and s['ended_ns']>s['started_ns'] and all(hx(s[k]) for k in ('profile_sha256','argv_sha256','anonymous_picture_sha256')),'invalid actual isolated image-only process receipt')
    wait((BP.digest(obs['receipt']),BP.digest(s)) in SEEN_SUPERVISION,'no current actual isolated observer supervision witness')

def observation(c,m,rec,a,*,execute=False):
    stage_shape(c,a,rec,OBS);forbidden(a,rec);ids={k:NG.CEL.one(a,rec,k) for k in (JOB,T.RGBA,CAP)};need(set(PC.selected(a))==set(ids.values()),'wrong exact blind observation selected roles');PC.approved(c,m,[*PC.selected(a),*PC.guarded(a)])
    jid,pid,cid=[ids[k] for k in (JOB,T.RGBA,CAP)];j=exact_job(c,m,rec,a,jid);need(j['bound']['picture']==PC.pin(rec[pid][1]) and j['bound']['capability']==PC.pin(rec[cid][1]) and a['shot']==j['clock']['shot'] and a['frames']==[j['clock']['frame']]*2,'wrong exact blind image/capability/clock');cap_scope=reviewer(m,cid);cap=cap_scope['descriptor']
    def envelope(obs):return dict(format=OBS_RULE,job=PC.pin(rec[jid][1]),picture=PC.pin(rec[pid][1]),capability=PC.pin(rec[cid][1]),observed=obs,authority='ACTUAL_INDEPENDENT_BLIND_IMAGE_ONLY',production_release=False)
    if execute:return envelope(acquire(j,cap_scope,rec[pid][0]))
    d=NG.CEL.read(rec[a['id']][0]);obs=d['observed'];need(d==envelope(obs) and type(obs['parts'])is list and len(obs['parts'])==1 and set(obs['parts'][0])=={'id','answer'} and obs['parts'][0]['id']=='blind-preview-answer','wrong actual observation envelope')
    answer_scope(obs['parts'][0]['answer'],j['canvas']);receipt=obs.get('receipt',{});need(obs['observer']==dict(name=cap['name'],version=cap['version']) and receipt.get('observer')==cap['name'] and receipt.get('code')==cap['code'],'foreign independent observer')
    wait(cap['name'] in OB.ENROLLED and cap['name'] not in getattr(OB,'_test',{}),'not a real production-enrolled independent observer')
    supervision_ok(obs);ok,why=OB.trusted(obs,j['bound']['picture']['sha256'],j['clock'],j['bound'],j['units']);wait(ok and 'TEST LIST' not in why.upper(),'current independent actual observer witness missing: '+why)
    # Compare exact decoded current image bytes against the observer receipt.
    import cv2
    raw=rec[pid][0].read_bytes();px=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR)
    need(px is not None and receipt['pixels']==W.sha(px.tobytes()) and receipt['picture']==W.sha(raw),'independent current pixel receipt differs')
    return d

def expected_geometry(j,plan):
    """Independent numerical expectation from the qualified guide's exact
    technical scene, never Blender's object-label/depth/joint readbacks."""
    F=[x for x in plan['scene']['frames'] if x['n']==j['clock']['frame']];need(len(F)==1 and BP.digest(F[0])==j['bound']['geometry_sha256'],'wrong exact guide frame geometry');f=F[0];W0,H=j['canvas']
    labels,depth,known,ids=PA.expected_frame(f,j['canvas']);known_r=mask_runs(known);by={};amodal={}
    # At most one full per-entity raster in memory at once; intervals hold
    # compact masks. No actual output image data or renderer label is used.
    for key,e in j['entities'].items():
        roster=[ids[i] for i in e['parts']];visible=np.isin(labels,roster)&known;by[key]=dict(kind=e['kind'],visible=mask_runs(visible),joints={})
        local=dict(f,primitives=[p for p in f['primitives'] if p['id'] in e['parts']]);L,Z,K,I=PA.expected_frame(local,j['canvas']);amodal[key]=mask_runs((L!=0)&K)
        del L,Z,K
    for name,q in j['joints'].items():
        actor,joint=name.rsplit('::',1);entity='actor::'+actor;need(entity in by,'guide joint lacks exact expected actor entity')
        p=q['pixel'];state='unknown'
        if q['state'] in ('outside','behind_or_near_clip') or p is None:state='outside'
        else:
            x=int(p[0]);y=int(p[1]);flat=y*W0+x
            if 0<=x<W0 and 0<=y<H and known[y,x]:
                if contains(by[entity]['visible'],flat):state='visible' # geometric actor silhouette, not actual landmark observation
                elif labels[y,x]!=0 and np.isfinite(depth[y,x]) and depth[y,x]<q['depth_m']-.005:state='occluded'
        by[entity]['joints'][joint]=dict(state=state,pixel=p if state=='visible' else None)
    pairs={};keys=sorted(by)
    for i,a in enumerate(keys):
        for b in keys[i+1:]:
            overlap=intersect(amodal[a],amodal[b]);n=area(overlap)
            if not n:continue
            av=area(intersect(overlap,by[a]['visible']));bv=area(intersect(overlap,by[b]['visible']))
            # Third-entity coverage/edge uncertainty, rather than a guessed
            # pair relation, remains explicitly unknown when substantial.
            if av+bv<n*.8:state='unknown'
            elif av>=n*.8 and bv==0:state='a-front'
            elif bv>=n*.8 and av==0:state='b-front'
            elif av>0 and bv>0:state='mixed'
            else:state='unknown'
            pairs[(a,b)]=state
    return by,pairs,known_r

def compare_regions(expected,pairs,known,answer):
    """Pure interval/metadata comparison. All observed identities are
    anonymous; matching must be unique and corroborated by actual silhouette
    overlap and semantic class, not renderer labels or expected actor IDs."""
    regions={x['id']:x for x in answer['regions']};metrics={};missing=[];wrong=[];matches={};scores={};claimed={}
    for key,e in sorted(expected.items()):
        V=e['visible'];count=area(V)
        if not count:missing.append('silhouette::'+key+'::fully-hidden-or-unresolved');continue
        ranks=[]
        for i,r in regions.items():
            candidate=intersect(r['runs'],known);score=iou(V,candidate)
            if score>0:ranks.append((score,i))
        ranks.sort(reverse=True)
        # Only one expected/observed semantic instance of this class can be
        # associated at zero overlap, so a clear displaced silhouette is a
        # measured fault, not always a generic unknown.
        same_expected=[k for k,v in expected.items() if v['kind']==e['kind'] and area(v['visible'])]
        same_observed=[i for i,v in regions.items() if v['kind']==e['kind']]
        unique=len(same_expected)==len(same_observed)==1
        if unique and (not ranks or ranks[0][0]<THRESHOLDS['min_unambiguous_overlap']):
            i=same_observed[0];score=iou(V,intersect(regions[i]['runs'],known))
        else:
            if not ranks or ranks[0][0]<THRESHOLDS['min_unambiguous_overlap'] or len(ranks)>1 and ranks[0][0]-ranks[1][0]<THRESHOLDS['association_margin']:
                missing.append('silhouette::'+key+'::no-unique-observed-region');continue
            score,i=ranks[0]
        r=regions[i]
        if r['kind']=='unknown':missing.append('silhouette::'+key+'::observer-class-unknown');continue
        if r['kind']!=e['kind']:wrong.append('silhouette::'+key+'::observed-class');continue
        claimed.setdefault(i,[]).append(key);scores[key]=score
    for i,ks in claimed.items():
        if len(ks)!=1:missing.extend('silhouette::'+k+'::merged-instance' for k in ks);continue
        key=ks[0];matches[key]=i;score=scores[key];metrics[key]=dict(visible_iou=round(score,8),expected_known_pixels=area(expected[key]['visible']),observed_region=i)
        if score<THRESHOLDS['visible_iou']:wrong.append('silhouette::'+key+'::observed-shape')
    # Two purported visible instance regions cannot own the same resolved
    # image area; unknown/overlap never becomes an independent PASS.
    rr=sorted(regions)
    for n,i in enumerate(rr):
        for k in rr[n+1:]:
            if area(intersect(intersect(regions[i]['runs'],regions[k]['runs']),known))>0:missing.append('overlapping-visible-observation::'+i+'::'+k)
    for key,e in expected.items():
        if key not in matches:
            missing.extend('joint::'+key+'::'+j for j in e['joints']);continue
        lm=regions[matches[key]]['landmarks']
        for name,q in e['joints'].items():
            v=lm.get(name);unit='joint::'+key+'::'+name
            if q['state']=='unknown' or v is None or v['state']=='unknown':missing.append(unit+'::visibility-unknown');continue
            if v['state']!=q['state']:wrong.append(unit+'::visibility');continue
            if q['state']=='visible' and math.dist(v['pixel'],q['pixel'])>THRESHOLDS['joint_pixels']:wrong.append(unit+'::projection')
    relations={}
    for r in answer['relations']:
        a,b,st=r['a'],r['b'],r['state']
        if a>b:a,b=b,a;st={'a-front':'b-front','b-front':'a-front'}.get(st,st)
        relations[a,b]=st
    for (a,b),want in pairs.items():
        unit='occlusion::'+a+'::'+b
        if a not in matches or b not in matches or want=='unknown':missing.append(unit+'::unresolved');continue
        x,y=matches[a],matches[b]
        if x>y:x,y=y,x;want={'a-front':'b-front','b-front':'a-front'}.get(want,want)
        got=relations.get((x,y),'unknown')
        if got=='unknown':missing.append(unit+'::observer-unknown')
        elif got!=want:wrong.append(unit+'::order')
    # Never launder unexplained visible regions or explicit observer unknowns.
    for i,r in regions.items():
        if i not in matches.values() and area(intersect(r['runs'],known))>8:missing.append('unmatched-observed-region::'+i)
    missing.extend('observer-unknown::'+x for x in answer['unknown'])
    return dict(verdict='FAIL' if wrong else 'NEEDS REVIEW' if missing else 'PASS',wrong=sorted(set(wrong)),missing=sorted(set(missing)),metrics=metrics,production_release=False)

def judgement(c,m,rec,a):
    stage_shape(c,a,rec,JUDGE);forbidden(a,rec);ids={k:NG.CEL.one(a,rec,k) for k in (JOB,OBS,NG.NUMERICAL_KIND,T.KIND,T.RGBA,CAP)};need(set(PC.selected(a))==set(ids.values()),'wrong exact independent judgement selected source roles');PC.approved(c,m,[*PC.selected(a),*PC.guarded(a)])
    jid,oid,gid,pid,rid,cid=[ids[k] for k in (JOB,OBS,NG.NUMERICAL_KIND,T.KIND,T.RGBA,CAP)];j=exact_job(c,m,rec,a,jid)
    need(all(j['bound'][k]==PC.pin(rec[i][1]) for k,i in (('guide',gid),('plan',pid),('picture',rid),('capability',cid))) and a['shot']==j['clock']['shot'] and a['frames']==[j['clock']['frame']]*2,'wrong exact visual judgement source/clock')
    ob=NG.CEL.read(rec[oid][0]);need(ob['job']==PC.pin(rec[jid][1]) and ob['picture']==PC.pin(rec[rid][1]),'foreign current independent observation')
    # Use current OB-trusted receipt and actual decoded source pixel hash;
    # never treat stored self-certified labels as independent observations.
    supervision_ok(ob['observed']);answer=answer_scope(ob['observed']['parts'][0]['answer'],j['canvas']);R=ob['observed']['receipt'];cap=reviewer(m,cid)['descriptor'];ok,why=OB.trusted(ob['observed'],j['bound']['picture']['sha256'],j['clock'],j['bound'],j['units']);wait(ok and cap['name'] in OB.ENROLLED and R['observer']==cap['name'] and 'TEST LIST' not in why.upper(),'actual independent observer witness absent')
    import cv2
    raw=rec[rid][0].read_bytes();px=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_COLOR);need(px is not None and W.sha(px.tobytes())==R['pixels'] and W.sha(raw)==R['picture'],'actual current observed decoded pixels differ')
    p=NG.CEL.read(rec[pid][0]);expected,pairs,known=expected_geometry(j,p);result=compare_regions(expected,pairs,known,answer)
    missing=set(REQUIRED_CAPABILITIES)-set(cap['capabilities'])
    if missing:
        result['missing']=sorted(set(result['missing'])|{'capability-unsupported::'+k for k in missing})
        if result['verdict']=='PASS':result['verdict']='NEEDS REVIEW'
    return dict(format=JUDGE_RULE,job=PC.pin(rec[jid][1]),observation=PC.pin(rec[oid][1]),guide=PC.pin(rec[gid][1]),plan=PC.pin(rec[pid][1]),picture=PC.pin(rec[rid][1]),scope=j['clock'],measurement=result,authority='INDEPENDENT_VISUAL_PREVIEW_ONLY',production_release=False)

def context(c,mode):
    # Future actual authorized source read only. MA checked by caller before
    # even resolving any current artifact bytes or decoding flattened RGBA.
    from manifest import Manifest
    from assets import pack_gate as PG
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PG._closure(m,c.id,PG._declared(c));p,a=rec[c.id]
    need(a['kind']==mode and not a.get('draft') and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==v and not v.get('draft') for i,(_,v) in rec.items()),'wrong current registered independent visual scope')
    return m,rec,a

def gate(c):
    mode=c.m.d['artifacts'][c.id]['kind'];rule,rv={JOB:('PVO-02',JOB_RULE),OBS:('PVO-03',OBS_RULE),JUDGE:('PVO-04',JUDGE_RULE)}[mode]
    try:
        MA.active(mode) # before any path/hash/decode of actual flattened image
        m,rec,a=context(c,mode);d=job(c,m,rec,a) if mode==JOB else observation(c,m,rec,a) if mode==OBS else judgement(c,m,rec,a)
        need(NG.same(d,NG.CEL.read(c.file)),'independent record differs from exact current replay');NG.CEL.unchanged(c,m,rec);MA.active(mode)
        if mode==JUDGE:
            v=d['measurement']['verdict'];return row(c,rule,v,'independent visual silhouette/joint/occlusion comparison: '+v,rv,'declared' if v=='NEEDS REVIEW' else 'measured',units=[str(a['frames'][0])])
        return row(c,rule,'PASS','exact independent image-only expected scope' if mode==JOB else 'actual current enrolled blind image observation receipt, no semantic approval',rv,units=[str(a['frames'][0])])
    except (Hold,PA.Hold) as e:return row(c,rule,'NEEDS REVIEW',str(e),rv,'declared')
    except (Exception,SystemExit) as e:return row(c,rule,'FAIL',str(e),rv)

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'actual private image read requires separately signed media scope');MA.active(mode);declaration(mode,declared)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);a=dict(id=declared['id'],kind=mode,parents=[dict(id=i) for i in selected],guard_parents=[dict(id=i) for i in guards],draft=False,shot=declared['shot'],frames=declared['frames'])
    need(stage_shape(c,a,rec,mode)==declared,'wrong actual independent stage output');d=job(c,live,rec,a) if mode==JOB else observation(c,live,rec,a,execute=True) if mode==OBS else judgement(c,live,rec,a)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);CW.attempt_folder(live,p);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'independent visual record changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    receipt=dict(mode=mode,output=dict(declared,sha256=W.sha(raw)),provider_authorized=False,production_release=False)
    if mode==OBS:receipt['observer_receipt_sha256']=BP.digest(d['observed']['receipt']);receipt['supervision_sha256']=BP.digest(d['observed']['supervision'])
    return receipt

REGISTRY=[dict(id=i,family='preview-independent-visual',purpose=p,applies_to=['studio'],inputs=[CAP,JOB,OBS,JUDGE,NG.NUMERICAL_KIND,T.KIND,T.RGBA],unit='item',tolerance='exact current independent blind pixels/clock/units, mask IoU >= .75 unique margin .10, joint px <=3, exact observed occlusion or explicit unknown',tolerance_source='registered preview scope and independently tested observer',department='layout',severity='blocking',checker='motion/preview_visual.py:'+fn,controls=['preview_visual:test_independent_metadata_match_unknown_and_wrong'] if i=='PVO-04' else [],faults=['preview_visual:test_independent_metadata_match_unknown_and_wrong','preview_visual:test_closed_scope_unenrolled_refused','preview_visual:test_self_labelled_receipt_cannot_substitute_actual_supervision'],note='Actual independent observer capability registry empty; no live image/observer test or production claim') for i,p,fn in [('PVO-01','actual separate independently tested preview capability','capability_gate'),('PVO-02','exact blind image visual owed scope','gate'),('PVO-03','current actual independently enrolled image-only observer receipt','gate'),('PVO-04','independent silhouettes, visible landmarks and occlusion comparison','gate')]]
