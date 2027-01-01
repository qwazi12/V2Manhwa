"""Independent colored-cel acquisition and temporal evidence.

An observer gets freshly decoded anonymous RGBA only, not guide, job ID,
expected joints, source art, labels or masks. Reconciliation is separate and
does not turn alpha into independent semantic anatomy or amodal proof.
Actual isolated local capability registry is empty; no enrollment by config.
"""
import os,platform,sys,time,signal,subprocess,tempfile,math,re
from pathlib import Path
from types import MappingProxyType
from finish import production_cels as PC,production_cel_delivery as CD,production_cel_worker as CW,cel_on_record as CEL
from motion import worker as W,preview_visual as P
from studio import media_authority as MA,role_output as RO
from studio.art_terminal_verifier import signed
from manifest import Manifest
import observer as OB
ROOT=Path(__file__).resolve().parents[1];WORKER='finish/cel_independent_observer.py'
CAP='native-cel-observer-capability';OBS='native-cel-picture-observation';SEQ='native-cel-sequence-observation';MODES=(OBS,SEQ)
CAP_RULE=CAP+'-1';OBS_RULE=OBS+'-1';SEQ_RULE=SEQ+'-2';REVIEW='cel-observer-capability-review';REVIEW_RULE=REVIEW+'-3';SEQ_REVIEW='cel-sequence-review';SEQ_REVIEW_RULE=SEQ_REVIEW+'-2'
ANSWER='cel-blind-answer-1';ENROLLED=MappingProxyType({});LIVE=set()
UNKNOWN=('identity','anatomy','side','landmarks','hand','face','contact','occlusion','palette-material')
CAPS=('visible-region','part-class','side','landmark','palette-sample')
MAX_PIXELS=3840*2160;MAX_ANS=32*1024*1024
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)
def declaration(mode,id,job=None):
    need(mode in MODES and PC.AD.ident(id),'exact independent cel output')
    if mode==SEQ:return dict(id=id,kind=mode,path=RO.scoped(id,mode+'.json'))
    need(W.ishex(job),'exact observed job identity')
    return dict(id=id,kind=mode,path='cel-observation-'+job+'.json')
def answer_scope(a,canvas):
    need(type(a) is dict and set(a)=={'format','canvas','regions','unknown'} and a['format']==ANSWER and a['canvas']==canvas,'wrong exact blind cel answer')
    w,h=canvas;need(type(w) is int and type(h) is int and w>0 and h>0 and w*h<=MAX_PIXELS,'bounded exact colored cel canvas')
    need(type(a['unknown']) is list and len(set(a['unknown']))==len(a['unknown']) and set(a['unknown'])<=set(UNKNOWN) and type(a['regions']) is list and len(a['regions'])<=64,'wrong unknown/visible region roster')
    seen=set();total=0
    for r in a['regions']:
        need(type(r) is dict and set(r)=={'id','part','side','runs','landmarks','samples'} and type(r['id']) is str and re.fullmatch('[A-Za-z0-9._:-]{1,128}',r['id']) and r['id'] not in seen and type(r['part']) is str and re.fullmatch('[A-Za-z0-9._:-]{1,128}',r['part']) and r['side'] in ('L','R','C','unknown'),'invalid anonymous observed part');seen.add(r['id'])
        P.runs_valid(r['runs'],w*h);need(r['runs'],'claimed visible region empty');total+=len(r['runs']);need(total<=250000,'bounded total visible runs')
        lm=r['landmarks'];need(type(lm) is dict and len(lm)<=128,'bounded independent landmark roster')
        for k,v in lm.items():
            need(type(k) is str and re.fullmatch('[A-Za-z0-9._:-]{1,128}',k) and type(v) is dict and set(v)=={'state','pixel'} and v['state'] in ('visible','unknown','occluded','outside'),'invalid landmark state')
            q=v['pixel'];need((v['state']=='visible' and type(q) is list and len(q)==2 and all(type(x) in (float,int) and math.isfinite(x) for x in q) and 0<=q[0]<w and 0<=q[1]<h) or (v['state']!='visible' and q is None),'unknown/hidden landmark cannot invent pixel')
        need(type(r['samples']) is list and len(r['samples'])<=256,'bounded independent palette sample roster')
        for s in r['samples']:
            need(type(s) is dict and set(s)=={'pixel','rgb'} and type(s['pixel']) is list and len(s['pixel'])==2 and all(type(x) is int for x in s['pixel']) and 0<=s['pixel'][0]<w and 0<=s['pixel'][1]<h and type(s['rgb']) is list and len(s['rgb'])==3 and all(type(x) is int and 0<=x<=255 for x in s['rgb']),'invalid independently observed palette sample')
    return a
def capability(doc):
    need(type(doc) is dict and set(doc)=={'format','name','version','code','capabilities','tested_sha256','protocol','interpreter','resources','sandbox_sha256','host'} and doc['format']==CAP_RULE and doc['protocol']==ANSWER and type(doc['capabilities']) is list and doc['capabilities'] and doc['capabilities']==[k for k in CAPS if k in doc['capabilities']],'exact independently tested colored cel capability')
    name=doc['name'];en=OB.enrollment(name);entry=en['entry'];wait(ENROLLED.get(name)==doc and en['origin']=='real' and entry is not None,'no separately enrolled independent colored cel observer')
    s=OB.script_of(entry);need(s.is_relative_to(ROOT/'observer') and all(p.is_relative_to(ROOT/'observer') for p in OB.files_of(s)) and entry.get('execution')=='local-no-provider' and (doc['code'],doc['version'])==(entry['code'],str(entry['version'])),'observer depends on studio/renderer or different code')
    tests=entry.get('cel_tested');wait(type(tests) is dict and tests.get('code')==entry['code'] and W.sha(W.canon(tests))==doc['tested_sha256'],'missing independently certified colored cel per-capability tests')
    for cap in doc['capabilities']:
        for k in ('controls','faults'):
            rows=tests.get(cap,{}).get(k,[]);need(len({r.get('id') for r in rows})>=2 and all(r.get('right') is True and W.ishex(r.get('picture')) and W.ishex(r.get('answer')) for r in rows),'current independent per-capability control/fault evidence absent')
    py=Path(doc['interpreter']['path']);need(py==Path(sys.executable).resolve() and py.is_file() and W.sha(py.read_bytes())==doc['interpreter']['sha256'],'different independent interpreter')
    need(doc['host']==dict(system=platform.system(),release=platform.release(),machine=platform.machine()) and platform.system()=='Darwin' and P.SANDBOX.is_file() and W.sha(P.SANDBOX.read_bytes())==doc['sandbox_sha256'],'current exact separately reviewed isolated backend changed')
    # Model-free initial capability only. No arbitrary model/resource path.
    need(doc['resources']==[] and entry['command'][1:]==[],'no external resources/arguments admitted in model-free colored cel lane')
    return entry
def capability_review_units(d,entry):
    """Exact current tested observer capabilities and independent acquisition
    separation; never evidence that someone actually reviewed the tests."""
    tests=entry.get('cel_tested');need(isinstance(tests,dict) and tests.get('code')==d['code'] and W.sha(W.canon(tests))==d['tested_sha256'],'foreign exact current observer qualification tests')
    rows=[]
    for k in ['blind-acquisition-isolation',*d['capabilities']]:
        scope=dict(capability=d,unit=k,tests=tests[k] if k in d['capabilities'] else None)
        rows.append(dict(unit=k,scope_sha256=W.sha(W.canon(scope)),scope=scope))
    return rows

def capability_review_evidence(d,entry,observations):
    wanted=[{k:r[k] for k in ('unit','scope_sha256')} for r in capability_review_units(d,entry)]
    need(type(observations) is list and len(observations)==len(wanted),'complete exact independent observer qualification review required')
    rows=[]
    for q in observations:
        need(type(q) is dict and set(q)=={'unit','scope_sha256','verdict','observed'} and q['verdict']=='PASS' and type(q['observed']) is str and 8<=len(q['observed'].strip())<=1500,'each independently reviewed capability/control/fault/isolation scope must explicitly pass')
        rows.append(dict(rule=REVIEW,**q))
    by=lambda x:x['unit'];rows.sort(key=by)
    need([{k:r[k] for k in ('unit','scope_sha256')} for r in rows]==sorted(wanted,key=by),'foreign or incomplete current capability review scope')
    return rows

def cap_scope(m,rec,i):
    a=rec[i][1];need(a['kind']==CAP and not a['parents'] and not a.get('guard_parents') and not a['draft'],'pre-authorized independent capability root')
    d=CEL.read(rec[i][0]);entry=capability(d)
    from finish import cel_review_identity as RI
    v=RI.distinct(m,signed(m,a,REVIEW,REVIEW_RULE,'reviewer'),[RI.source_owner(m)])
    supplied=[{k:r[k] for k in ('unit','scope_sha256','verdict','observed')} for r in v['evidence']]
    need(v['evidence']==capability_review_evidence(d,entry,supplied),'missing complete current independently reviewed capability tests and isolation')
    return d
def scope(m,c,rec,selected,guards,job):
    s=[i for i in selected if rec[i][1]['kind']!='code'];ids={}
    for k in (PC.JOB_KIND,PC.RAW_KIND,PC.DELIVERY_KIND,CAP):
        h=[i for i in s if rec[i][1]['kind']==k];need(len(h)==1,'exact one selected colored cel role '+k);ids[k]=h[0]
    need(set(s)==set(ids.values()),'foreign/guard-only independent cel role')
    cap=cap_scope(m,rec,ids[CAP]);PC.approved(c,m,[*selected,*guards])
    raw=rec[ids[PC.RAW_KIND]][1];order=CEL.read(rec[ids[PC.JOB_KIND]][0]);j=CD.exact_job(raw,order)
    need(j['id']==job and j['disposition']=='PAINT_CANDIDATE' and raw['id'] in m._upstream(ids[PC.DELIVERY_KIND]),'foreign exact native observation job/returned bytes')
    d=CEL.read(rec[ids[PC.DELIVERY_KIND]][0]);rows=[r for r in d['files'] if r['job']==job]
    need(len(rows)==1 and rows[0]['raw']==PC.pin(raw),'actual returned receipt does not bind exact observation raw')
    jp=order['packs'][j['actor']];need(jp==j['design'] and jp['id'] in rec and PC.pin(rec[jp['id']][1])==jp,'wrong source material/character pack')
    pack=CEL.read(rec[jp['id']][0]);pal=pack['materials'][j['material']]['rgb_by_light']
    need(type(pal) is dict and pal,'approved source palette unavailable')
    uses=sorted(j['uses'],key=lambda x:(int(x['rate']),x['frame']));need(uses and all(x['i']==j['i'] and x['shot']==j['shot'] for x in uses),'wrong exact native job clock')
    u=uses[0];clock=dict(shot=j['shot'],frame=u['frame'],i=j['i'],fps=int(u['rate']))
    bound=dict(inputs={k:PC.pin(rec[i][1]) for k,i in ids.items()},job=j['id'],job_sha256=W.sha(W.canon(j)),uses=uses,source_palette_sha256=W.sha(W.canon(pal)))
    return ids,j,cap,clock,bound,pal
def acquire(cap,j,clock,bound,picture):
    MA.active(OBS);entry=capability(cap);wait(platform.system()=='Darwin' and P.SANDBOX.is_file(),'no independently reviewed isolated local observer backend')
    import cv2,numpy as np
    raw=CEL.RD.steady(picture);need(W.sha(raw)==bound['inputs'][PC.RAW_KIND]['sha256'],'foreign raw picture bytes')
    px=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED);w,h=j['canvas'];need(px is not None and px.dtype==np.uint8 and px.shape==(h,w,4),'exact anonymous RGBA decode required')
    ident=OB.begin(cap['name']);need(ident['code']==cap['code'] and ident['version']==cap['version'],'observer identity changed')
    with tempfile.TemporaryDirectory(prefix='blind-cel-') as tmp:
        root=Path(tmp).resolve();inp=root/'picture-only';inp.mkdir();private=root/'private';private.mkdir();(private/'home').mkdir();(private/'tmp').mkdir()
        picture=inp/'picture.png';need(cv2.imwrite(str(picture),px),'anonymous RGBA write refused');picture.chmod(0o400);ih=W.sha(picture.read_bytes())
        pol=P.sandbox_profile(entry,cap,inp,private);policy=root/'observer.sb';policy.write_text(pol);policy.chmod(0o400);out=private/'seen.json'
        argv=[str(P.SANDBOX),'-f',str(policy),cap['interpreter']['path'],'-I',ident['script'],str(picture),str(out)]
        need(all(hasattr(os,k) for k in ('waitid','WNOWAIT','WEXITED','WNOHANG','killpg')),'safe process supervision missing')
        MA.active(OBS);capability(cap);start=time.monotonic_ns()
        proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=private,env={'PATH':'/usr/bin:/bin','HOME':str(private/'home'),'TMPDIR':str(private/'tmp'),'LANG':'C','PYTHONDONTWRITEBYTECODE':'1'},shell=False,start_new_session=True,close_fds=True)
        term=lambda:os.waitid(os.P_PID,proc.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT);bad=False
        try:
            end=time.monotonic()+600
            while term() is None:
                if time.monotonic()>end or (out.exists() and out.stat().st_size>MAX_ANS):bad=True;break
                time.sleep(.05)
        finally:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            end=time.monotonic()+5
            while term() is None and time.monotonic()<end:time.sleep(.05)
            need(term() is not None,'observer process group unreaped');exit=proc.wait(timeout=5)
            end=time.monotonic()+5
            while True:
                try:os.killpg(proc.pid,0)
                except ProcessLookupError:break
                need(time.monotonic()<end,'observer descendants unreaped');time.sleep(.05)
        need(not bad and exit==0 and out.is_file() and not out.is_symlink() and out.stat().st_nlink==1 and out.stat().st_size<=MAX_ANS and W.sha(policy.read_bytes())==W.sha(pol.encode()) and W.sha(picture.read_bytes())==ih,'isolated bounded actual observer output refused')
        ans=answer_scope(W.exact_json(out.read_bytes(),'blind colored cel answer'),j['canvas'])
        supervision=dict(profile_sha256=W.sha(pol.encode()),anonymous_picture_sha256=ih,argv_sha256=W.sha(W.canon(argv)),start_ns=start,end_ns=time.monotonic_ns(),group_reaped=True,exit=exit)
    MA.active(OBS);capability(cap)
    parts=[dict(id='blind-colored-cel-answer',answer=ans)]
    receipt=OB.finish(ident,raw,px.tobytes(),clock,bound,['blind-colored-cel-answer'],parts,proc.pid,exit)
    LIVE.add((W.sha(W.canon(receipt)),W.sha(W.canon(supervision))))
    return dict(source='observer',observer=dict(name=cap['name'],version=cap['version']),parts=parts,receipt=receipt,supervision=supervision)
def witnessed(obs,cap,j,clock,bound):
    capability(cap);need(type(obs) is dict and set(obs)=={'source','observer','parts','receipt','supervision'} and obs['observer']==dict(name=cap['name'],version=cap['version']) and type(obs['parts']) is list and len(obs['parts'])==1 and set(obs['parts'][0])=={'id','answer'} and obs['parts'][0]['id']=='blind-colored-cel-answer','wrong exact independent colored response')
    ans=answer_scope(obs['parts'][0]['answer'],j['canvas']);r=obs['receipt'];s=obs['supervision']
    wait((W.sha(W.canon(r)),W.sha(W.canon(s))) in LIVE,'current isolated process witness missing; no saved-record replay')
    ok,why=OB.trusted(obs,bound['inputs'][PC.RAW_KIND]['sha256'],clock,bound,['blind-colored-cel-answer']);wait(ok,'current actual independent receipt missing: '+why)
    return ans
def reconcile(ans,j,palette,capabilities):
    """Pure observer-vs-independent guide comparison; no renderer masks.
    Local isolated part cannot prove whole actor/contact/occlusion/identity."""
    answer_scope(ans,j['canvas']);known=[];faults=[];unknown=set(UNKNOWN)|set(ans['unknown'])
    regions=ans['regions'];r=regions[0] if len(regions)==1 else None
    if 'visible-region' in capabilities and not regions and j['state'] in ('visible','partial'):faults.append('visible-part-missing')
    if r is not None:
        # Part ID is a post-hoc association: exact side and named part only.
        expected=j['part'];observed=r['part']
        if 'part-class' in capabilities and observed!='unknown':
            if observed!=expected:faults.append('wrong-part-class')
            else:known.append('part-class')
        if 'side' in capabilities and r['side']!='unknown':
            if r['side']!=j['side']:faults.append('wrong-side')
            else:known.append('side');unknown.discard('side')
        points=j.get('geometry',{}).get('p') if j.get('geometry') else None
        if 'landmark' in capabilities and type(points) is list and len(points)==2 and all(type(q) is list and len(q)>=2 for q in points):
            errs=[]
            for k,q in zip(('proximal','distal'),points):
                z=r['landmarks'].get(k)
                if z and z['state']=='visible':errs.append(math.dist(z['pixel'],q[:2]))
            if len(errs)==2:
                if max(errs)>max(3.,.08*math.dist(points[0][:2],points[1][:2])):faults.append('landmark-registration')
                else:known.append('two-visible-endpoints');unknown.discard('landmarks')
        # Colour samples alone cannot identify the correct costume/material;
        # shadows/highlights may legitimately differ from neutral source.
        if 'palette-sample' in capabilities and r['samples']:
            rgb=[x for x in palette.values() if type(x) is list and len(x)==3]
            if rgb:known.append('source-palette-nearest-distance:'+str(round(max(min(math.dist(s['rgb'],x) for x in rgb) for s in r['samples']),3)))
    return dict(known=known,faults=sorted(set(faults)),unknown=sorted(unknown),semantic_approval=False,contact_or_occlusion_proven=False)
def actual_samples(ans,px):
    """Independent observer coordinates/RGB must be on actual visible paint;
    no expected masks or renderer IDs enter this check."""
    visible=P.mask_runs(px[:,:,3]>=128)
    for r in ans['regions']:
        need(P.area(P.intersect(r['runs'],visible))/P.area(r['runs'])>=.95,'independent visible region outside actual visible paint')
        for z in r['landmarks'].values():
            if z['state']=='visible':
                x,y=map(round,z['pixel']);need(0<=x<px.shape[1] and 0<=y<px.shape[0] and int(px[y,x,3])>=128 and P.contains(r['runs'],y*px.shape[1]+x),'independently observed landmark not on actual visible region')
        for s in r['samples']:
            x,y=s['pixel'];need(int(px[y,x,3])>=128 and P.contains(r['runs'],y*px.shape[1]+x) and [int(v) for v in px[y,x,:3][::-1]]==s['rgb'],'independent observed source palette coordinate/RGB differs')
def observation(m,c,rec,selected,guards,job,obs=None,*,execute=False):
    ids,j,cap,clock,bound,pal=scope(m,c,rec,selected,guards,job)
    if execute:obs=acquire(cap,j,clock,bound,rec[ids[PC.RAW_KIND]][0])
    a=witnessed(obs,cap,j,clock,bound)
    import cv2,numpy as np
    raw=CEL.RD.steady(rec[ids[PC.RAW_KIND]][0]);px=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED);w,h=j['canvas']
    need(px is not None and px.dtype==np.uint8 and px.shape==(h,w,4) and obs['receipt']['pixels']==W.sha(px.tobytes()) and obs['receipt']['picture']==W.sha(raw),'actual decoded current colored source receipt differs')
    actual_samples(a,px);q=reconcile(a,j,pal,cap['capabilities'])
    need(not q['faults'],'observed colored part/side/landmark fault: '+str(q['faults']))
    return dict(format=OBS_RULE,bound=bound,clock=clock,observed=obs,reconciliation=q,authority='ACTUAL_BLIND_RGBA_OBSERVATION_NOT_SEMANTIC_APPROVAL',production_release=False)
def sequence_numeric(jobs,observed):
    """Complete native tick/use roster, no per-story hard-coded continuity.
    Comparing detected labels/residuals is not proof of hidden geometry."""
    by={j['id']:j for j in jobs};need(len(by)==len(jobs),'duplicate native jobs')
    want={i for i,j in by.items() if j['disposition']=='PAINT_CANDIDATE'}
    need(set(observed)==want,'missing/foreign colored cel observations')
    groups={};faults=[];unknown=[]
    for i in sorted(want):
        j=by[i];d=observed[i];need(d['bound']['job']==i and d['bound']['job_sha256']==W.sha(W.canon(j)) and d['bound']['uses']==sorted(j['uses'],key=lambda x:(int(x['rate']),x['frame'])),'stale observed sequence job/clock')
        ans=answer_scope(d['observed']['parts'][0]['answer'],j['canvas']);r=ans['regions'][0] if len(ans['regions'])==1 else None
        if d['reconciliation']['unknown']:unknown.append(i)
        groups.setdefault((j['actor'],j['side'],j['part'],j['shot']),[]).append((j,r))
    checked=0
    for key,rows in sorted(groups.items()):
        rows.sort(key=lambda x:x[0]['i']);need(len({j['i'] for j,r in rows})==len(rows),'duplicate exact native tick for part sequence')
        for (a,r),(b,s) in zip(rows,rows[1:]):
            checked+=1
            if not r or not s:continue
            for k in ('part','side'):
                if r[k]!='unknown' and s[k]!='unknown' and r[k]!=s[k]:faults.append(dict(before=a['id'],after=b['id'],reason='observed-'+k+'-changes'))
            # Expected motion deliberately removed: compare residual to each
            # current guide endpoint, not screen displacement itself.
            ga=a.get('geometry') or {};gb=b.get('geometry') or {}
            if type(ga.get('p')) is list and type(gb.get('p')) is list and len(ga['p'])==len(gb['p'])==2:
                for k,z,y in zip(('proximal','distal'),ga['p'],gb['p']):
                    q=r['landmarks'].get(k);v=s['landmarks'].get(k)
                    if q and v and q['state']==v['state']=='visible':
                        residual=[q['pixel'][n]-z[n] for n in range(2)];next_residual=[v['pixel'][n]-y[n] for n in range(2)]
                        if math.dist(residual,next_residual)>max(5.,.1*math.dist(*[p[:2] for p in gb['p']])):faults.append(dict(before=a['id'],after=b['id'],reason='observed-landmark-residual-jump'))
    return dict(complete=True,jobs_n=len(jobs),paint_observations_n=len(want),sequence_links=checked,faults=faults,unknown_jobs=unknown,whole_actor_identity_contact_occlusion_proven=False,semantic_approval=False)
def sequence_roles(rec,selected):
    s=[i for i in selected if rec[i][1]['kind']!='code'];ji=[i for i in s if rec[i][1]['kind']==PC.JOB_KIND];oi=[i for i in s if rec[i][1]['kind']==OBS];ci=[i for i in s if rec[i][1]['kind']==PC.CEL_KIND]
    need(len(ji)==1 and len(s)==len(set(s)) and set(s)=={*ji,*oi,*ci},'exact complete colored sequence role roster');return ji,oi,ci
def blank_scope(j):
    """Exact independently derived job disposition only; not a pixel pass."""
    need(j['disposition']=='TRANSPARENT_ONLY' and j['state'] in ('absent','out'),'visible/partial/occluded exposure may not skip picture review')
    uses=j['uses'];need(isinstance(uses,list) and uses and len({(r['rate'],r['frame']) for r in uses})==len(uses) and all(r['i']==j['i'] and r['shot']==j['shot'] for r in uses),'incomplete/foreign transparent native clock scope')
    if j['state']=='absent':
        need(j['expected'] is None and j['drawn_i'] is None and j['drawing'] is None and j['geometry'] is None,'absent blank has actual drawing or geometry')
        why='EXACT_SOURCE_ACTOR_ABSENCE'
    else:
        q=j['expected'];v=q.get('out_geometry') if isinstance(q,dict) else None
        need(q and q['state']=='out' and q['inside']==0 and q['layer']==j['layer'] and q['drawn_i']==j['drawn_i'] and j['drawing'] is not None and isinstance(v,dict) and v.get('method') in ('finite-capsule-behind-near-plane-1','finite-capsule-projection-bound-1'),'not proven entirely outside camera; visible/uncertain sliver requires paint review')
        why='EXACT_FINITE_SOURCE_GEOMETRY_OUTSIDE_CAMERA'
    return dict(job=j['id'],actor=j['actor'],side=j['side'],part=j['part'],shot=j['shot'],i=j['i'],uses=uses,reason=why,source_job_sha256=W.sha(W.canon(j)),review_status='NOT_OWED_IF_ZERO_RGBA_INDEPENDENTLY_WITNESSED')

def witnessed_blank(m,a,j):
    import gateset as GS
    from policy import POLICY
    blank_scope(j);rv=POLICY['gates'].get(PC.CEL_KIND,{}).get('visual-art');route=GS.routed(PC.CEL_KIND,'visual-art')
    need(rv==PC.RULES and route and route[0] is PC.candidate_gate,'exact current transparent technical/actual zero RGBA gate absent')
    R=GS.witness_rows(m,a['id'],a['version'],a['fp'],'visual-art',rv)
    need(R and all(r['verdict']=='PASS' for r in R),'current independently witnessed all-channel transparent RGBA result missing')
    for rule,unit in (('CELV-01',j['id']),('CELV-02',j['id']+'/transparent')):
        need(any(r['rule']==rule and r.get('unit_id')==unit and r['evidence']['kind']=='measured' and all(r['evidence'].get(k)==a[v] for k,v in [('artifact','id'),('version','version'),('fingerprint','fp'),('sha256','sha256')]) for r in R),'missing exact zero-RGBA technical witness for blank job '+j['id'])

def all_blank(d):
    q=d.get('comparison',{});bs=d.get('transparent_review_scope')
    need(q.get('complete') is True and q.get('faults')==[] and q.get('paint_observations_n')==0 and not d.get('review_scope') and not d.get('observations') and isinstance(bs,list) and bs and len(bs)==q.get('jobs_n')==len(d.get('cels',[])) and len({r['job'] for r in bs})==len(bs) and {W.sha(W.canon(r['cel'])) for r in bs}=={W.sha(W.canon(r)) for r in d['cels']},'no exact fully transparent sequence scope')
    return bs

def sequence_content(m,rec,selected):
    """Metadata replay only; caller requires actual live gates before authority."""
    ji,oi,ci=sequence_roles(rec,selected)
    jset=CEL.read(rec[ji[0]][0]);observed={};cels={};transparent=[]
    for i in oi:
        d=CEL.read(rec[i][0]);j=d['bound']['job'];need(j not in observed,'duplicated independent sequence job');observed[j]=d
    for i in ci:
        a=rec[i][1];j=CD.exact_job(a,jset);need(j['id'] not in cels,'duplicate final cel job');cels[j['id']]=a
        if j['disposition']=='PAINT_CANDIDATE':
            d=observed[j['id']];need(a['sha256']==d['bound']['inputs'][PC.RAW_KIND]['sha256'] and any(rec[p['id']][1]['kind']==OBS and CEL.read(rec[p['id']][0])==d for p in a['parents']),'final colored cel not exact observed original')
        else:
            need({p['id'] for p in a['parents'] if rec[p['id']][1]['kind']!='code'}=={ji[0]},'transparent cel has foreign paint/observation parent')
            transparent.append(dict(blank_scope(j),cel=PC.pin(a)))
    need(set(cels)=={j['id'] for j in jset['jobs']},'missing final colored cel/native tick roster')
    q=sequence_numeric(jset['jobs'],observed);need(not q['faults'],'independent observed temporal consistency fault');need(len(transparent)+q['paint_observations_n']==q['jobs_n'] and q['jobs_n']>0,'incomplete actual paint/transparent native roster')
    groups={}
    for j in jset['jobs']:
        if j['disposition']!='PAINT_CANDIDATE':continue
        k=(j['actor'],j['side'],j['part'],j['shot']);d=observed[j['id']]
        groups.setdefault(k,[]).append(dict(i=j['i'],job=j['id'],cel=PC.pin(cels[j['id']]),observation_sha256=W.sha(W.canon(d)),unknown=d['reconciliation']['unknown']))
    roster=[]
    for k,v in sorted(groups.items()):
        scope=dict(actor=k[0],side=k[1],part=k[2],shot=k[3],samples=sorted(v,key=lambda x:x['i']));roster.append(dict(unit=W.sha(W.canon(list(k))),scope_sha256=W.sha(W.canon(scope)),scope=scope))
    return dict(format=SEQ_RULE,job_set=PC.pin(rec[ji[0]][1]),observations=sorted([PC.pin(rec[i][1]) for i in oi],key=lambda x:x['id']),cels=sorted([PC.pin(rec[i][1]) for i in ci],key=lambda x:x['id']),comparison=q,review_scope=roster,transparent_review_scope=sorted(transparent,key=lambda r:r['job']),production_release=False)
def sequence(m,c,rec,selected,guards):
    sequence_roles(rec,selected)
    PC.approved(c,m,[*selected,*guards]);d=sequence_content(m,rec,selected)
    D=CEL.read(rec[d['job_set']['id']][0]);by={j['id']:j for j in D['jobs']}
    for b in d['transparent_review_scope']:witnessed_blank(m,rec[b['cel']['id']][1],by[b['job']])
    return d
def sequence_review_evidence(d,observations):
    wanted=[dict(unit=r['unit'],scope_sha256=r['scope_sha256']) for r in d['review_scope']]
    need(type(observations) is list and len(observations)==len(wanted) and wanted,'complete actual observed native colored sequence scope required')
    out=[]
    for q in observations:
        need(type(q) is dict and set(q)=={'unit','scope_sha256','verdict','observed'} and q['verdict']=='PASS' and type(q['observed']) is str and 8<=len(q['observed'].strip())<=1500,'each actual temporal independent reviewer observation must be explicit and determinate')
        out.append(dict(rule=SEQ_REVIEW,**q))
    by=lambda x:x['unit'];out.sort(key=by)
    need([{k:r[k] for k in ('unit','scope_sha256')} for r in out]==sorted(wanted,key=by),'wrong exact colored sequence reviewer roster')
    return out
def sequence_review(m,a,d):
    need(a.get('kind')==SEQ,'wrong current native colored sequence review artifact')
    from finish import cel_review_identity as RI
    need(RI.metadata(m,a)==d,'foreign or changed exact registered sequence review scope')
    if not d['review_scope']:
        # Actual consumer receives an already approved machine gate; a blank
        # disposition on disk alone is never authority. No human review exists
        # for an independently proved complete absence/zero RGBA scope.
        bs=all_blank(d);import gateset as GS
        R=GS.witness_rows(m,a['id'],a['version'],a['fp'],'cel-sequence-observation',SEQ_RULE)
        need(R and all(r['verdict']=='PASS' for r in R) and any(r['rule']=='CCO-05' and r['evidence']['kind']=='measured' for r in R) and any(r['rule']=='CCO-06' and r['evidence']['kind']=='measured' and r['units']==[b['job'] for b in bs] for r in R),'exact current machine NOT OWED zero RGBA sequence witness absent')
        return True
    v=RI.review(m,a,SEQ_REVIEW,SEQ_REVIEW_RULE,job_set=d['job_set'])
    supplied=[{k:e[k] for k in ('unit','scope_sha256','verdict','observed')} for e in v['evidence']]
    need(v['evidence']==sequence_review_evidence(d,supplied),'current independently observed temporal scope review absent')
    return True

def read_scope(c,mode):
    from assets import historical_character_archive as HA
    try:return HA.require_read_scope(c.m,c.project,c.id,WORKER,mode)
    except HA.Hold as e:raise Hold('current exact signed independent colored cel source scope missing') from e
def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True and mode in MODES,'signed private colored cel observation required')
    MA.active(mode)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    if mode==OBS:
        match=re.fullmatch(r'cel-observation-([a-f0-9]{64})\.json',declared['path']);need(match and declared==declaration(mode,declared['id'],match.group(1)),'exact observation job declaration')
        d=observation(live,c,rec,selected,guards,match.group(1),execute=True)
    else:need(RO.matches(declared,declaration(mode,declared['id'])),'wrong temporal observation declaration');d=sequence(live,c,rec,selected,guards)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'staged independent observation changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output={**declared,'sha256':W.sha(raw)},art_approved=False,production_release=False)
def row(c,rule,v,why,version):
    a=c.m.d['artifacts'][c.id]
    return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='independent actual anonymous RGBA evidence, never renderer masks or hidden semantic claims',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current independent local observer record',checker=WORKER,checker_version=version,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
def gate(c):
    mode=c.m.d['artifacts'][c.id]['kind'];rule,version={CAP:('CCO-03',CAP_RULE),OBS:('CCO-04',OBS_RULE),SEQ:('CCO-05',SEQ_RULE)}[mode]
    try:
        if mode!=CAP:read_scope(c,mode)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:r for i,r in full.items() if i!=c.id};s=PC.selected(a);g=PC.guarded(a)
        d=CEL.read(c.file)
        if mode==CAP:
            need(not a['parents'] and not a.get('guard_parents'),'capability must be pre-authorized root');capability(d)
        elif mode==OBS:
            job=d['bound']['job'];need(c.file.name==declaration(mode,c.id,job)['path'],'wrong exact observation filename')
            need(d==observation(m,c,rec,s,g,job,d['observed']),'changed actual observation envelope')
        else:need(d==sequence(m,c,rec,s,g),'changed exact independent temporal record')
        need(full==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'independent source changed during replay')
        R=row(c,rule,'PASS','exact current independent capability or observed evidence; hidden semantic fields not approved',version)
        if mode==SEQ:
            if not d['review_scope']:
                bs=all_blank(d);q=row(c,'CCO-06','PASS','NOT OWED: complete current exact source absence/outside and independently witnessed all-channel zero RGBA; no painted sequence review',version)[0];q['units']=[b['job'] for b in bs];q['missing_units']=[];R.append(q)
            else:
                try:sequence_review(m,a,d)
                except (Exception,SystemExit):R+=row(c,'CCO-06','NEEDS REVIEW','current exact independent painted sequence review required; generic waiver is not sufficient',version)
                else:R+=row(c,'CCO-06','PASS','complete current exact independent painted sequence review; blank scopes separately zero-RGBA witnessed',version)
        return R
    except (Hold,PC.Hold) as e:return row(c,rule,'NEEDS REVIEW',str(e)[:250],version)
    except (Exception,SystemExit) as e:return row(c,rule,'FAIL',str(e)[:250],version)

REGISTRY=[dict(id=id,family='independent-colored-cel-observation',purpose=purpose,applies_to=['studio'],inputs=[CAP,OBS,SEQ],unit='item',tolerance='current isolated process witness and exact native source/clock',tolerance_source='actual anonymous RGBA and independently read current guide/approved source scope',department='drawing',severity='blocking',checker=WORKER+':gate',controls=[],faults=['f_cel_independent_observer:test_no_enrollment_and_modes' if id=='CCO-03' else 'f_cel_independent_observer:test_unapproved_no_private_read' if id=='CCO-04' else 'f_cel_independent_observer:test_temporal_scope_and_fault'],note='No production-enrolled observer or live positive media control; data-only schema tests are not actual observation proof') for id,purpose in [('CCO-03','independent colored observer capability'),('CCO-04','actual independent anonymous colored cel acquisition'),('CCO-05','complete observed native cel temporal coverage')]]

REGISTRY.append(dict(id='CCO-06',family='independent-colored-cel-observation',purpose='mandatory exact visual sequence review if painted; only complete independently witnessed zero RGBA source absence/outside owes no picture review',applies_to=['studio'],inputs=[SEQ,PC.CEL_KIND,PC.JOB_KIND],unit='job',tolerance='exact all native paint/blank scopes and current machine plus separate independent reviewer evidence',tolerance_source='actual production zero RGBA and source motion/camera scopes',department='drawing',severity='blocking',checker=WORKER+':gate',controls=['f_cel_transparent_sequence:test_actual_mixed_and_empty_numeric_scope'],faults=['f_cel_transparent_sequence:test_blank_witness_required_and_visible_sliver_not_blank']))
