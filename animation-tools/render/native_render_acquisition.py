"""Native rendered frame blind acquisition and final typed observation.
Only anonymous flattened RGB reaches the isolated independent program;
geometry, expected names/parts, masks, ledger, palette and source stay here.
Current production capability registry is explicitly empty. No media CLI.
"""
import math,os,platform,re,signal,subprocess,sys,tempfile,time
from pathlib import Path
from fractions import Fraction
from types import MappingProxyType
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW,cel_independent_observer as CIO
from film import mux_coordinator as MC
from motion import preview_visual as PV,worker as W
from render import native_nonactor_observation as NNO,native_layer_provenance as NL,native_render_assets as NA,proof_on_record as RP,raster_provenance as RPV
from studio import media_authority as MA,role_output as RO,semantic_witness as SW
import observer as OB
import rendered as RD
ROOT=Path(__file__).resolve().parents[1];WORKER='render/native_render_acquisition.py'
CAP='native-render-observer-capability';ACQ='native-render-visible-acquisition';FRAME='native-render-frame-observation';MODES=(ACQ,FRAME)
CAP_RULE=CAP+'-2';ACQ_RULE=ACQ+'-5';FRAME_RULE=FRAME+'-5'
REVIEW='native-render-capability-review';REVIEW_RULE=REVIEW+'-2'
ANSWER='native-render-blind-answer-2';CAPS=('visible-region','part-class','side','landmark','palette-sample','occlusion-order','nonactor-class','nonactor-source-colour','nonactor-occlusion','nonactor-material');ENROLLED=MappingProxyType({})
# Internal provenance token (not serialized). Never accept supplied detached process identity.
LIVE={};FRAME_LIVE=set()
LIMIT=32*1024*1024
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)
def hx(v):return W.ishex(v)
def digest(x):return RP.sha(RP.canonical(x))
def declaration(mode,o):
    need(mode in MODES and type(o) is dict and type(o.get('fps')) is int and o['fps'] in (24,48,60) and type(o.get('shot')) is str and bool(o['shot']) and type(o.get('frames')) is list and len(o['frames'])==2 and all(type(x) is int for x in o['frames']) and o['frames'][0]>=0 and o['frames'][1]==o['frames'][0]+1,'exact native observation rate/shot/one tick')
    need(RO.matches(o,dict(id=o.get('id'),kind=mode,path=mode+'.json',fps=o['fps'],shot=o['shot'],frames=o['frames'])),'incorrect scoped native observation declaration');return o
def answer_scope(a,canvas):
    need(type(a) is dict and set(a)=={'format','canvas','regions','unknown','relations'} and a['format']==ANSWER,'wrong independent native rendered answer')
    # Reuse strict bounded part/color/RLE validation, but protocol and capability
    # enrollment here are wholly distinct.
    need(type(a['regions']) is list and all(type(x) is dict and type(x.get('material')) is str and bool(re.fullmatch('[A-Za-z0-9._:-]{1,128}',x['material'])) for x in a['regions']),'independent native region material classifier required')
    CIO.answer_scope(dict(format=CIO.ANSWER,canvas=a['canvas'],regions=[{k:v for k,v in x.items() if k!='material'} for x in a['regions']],unknown=a['unknown']),canvas)
    ids={x['id'] for x in a['regions']};seen=set()
    need(type(a['relations']) is list and len(a['relations'])<=len(ids)**2,'invalid blind pair roster')
    for x in a['relations']:
        need(type(x) is dict and set(x)=={'a','b','state'} and x['a'] in ids and x['b'] in ids and x['a']!=x['b'] and x['state'] in ('a-front','b-front','mixed','unknown'),'invalid blind pair relation')
        k=tuple(sorted((x['a'],x['b'])));need(k not in seen,'duplicate blind pair relation');seen.add(k)
    return a
def capability(d):
    need(type(d) is dict and set(d)=={'format','name','version','code','capabilities','tested_sha256','protocol','interpreter','resources','sandbox_sha256','host'} and d['format']==CAP_RULE and d['protocol']==ANSWER and type(d['capabilities']) is list and d['capabilities']==[k for k in CAPS if k in d['capabilities']] and d['capabilities'],'exact independent rendered observation capability required')
    e=OB.enrollment(d['name']);entry=e['entry']
    wait(ENROLLED.get(d['name'])==d and e['origin']=='real' and entry is not None and d['name'] not in getattr(OB,'_test',{}),'no independently tested production native rendered observer is enrolled')
    p=OB.script_of(entry);need(p.is_relative_to(ROOT/'observer') and all(x.is_relative_to(ROOT/'observer') for x in OB.files_of(p)) and entry.get('execution')=='local-no-provider' and (d['code'],d['version'])==(entry['code'],str(entry['version'])),'observer is not independent actual local code')
    tests=entry.get('native_render_tested');wait(type(tests) is dict and tests.get('code')==entry['code'] and digest(tests)==d['tested_sha256'],'native rendered capability-specific independent tests missing')
    for cap in d['capabilities']:
        for k in ('controls','faults'):
            rows=tests.get(cap,{}).get(k,[]);need(len({r.get('id') for r in rows})>=2 and all(r.get('right') is True and hx(r.get('picture')) and hx(r.get('answer')) for r in rows),'missing actual independent capability controls/faults')
    py=Path(d['interpreter']['path']);need(py==Path(sys.executable).resolve() and py.is_file() and RP.sha(py.read_bytes())==d['interpreter']['sha256'],'actual interpreter changed')
    need(d['host']==dict(system=platform.system(),release=platform.release(),machine=platform.machine()) and platform.system()=='Darwin' and PV.SANDBOX.is_file() and RP.sha(PV.SANDBOX.read_bytes())==d['sandbox_sha256'],'exact reviewed isolated backend changed')
    # Narrow model-free initial contract. A future resource-enabled model needs
    # another independently reviewed resource/isolated-runtime rule.
    need(d['resources']==[] and entry['command'][1:]==[],'unapproved external model resources/arguments');return entry
def cap_scope(m,rec,id):
    a=rec[id][1];need(a['kind']==CAP and not a.get('draft') and not a['parents'] and not a.get('guard_parents'),'exact given independent capability')
    d=RPV.jd(rec,id);capability(d)
    scope=dict(capability=PC.pin(a),descriptor=d,supervisor_sha256=RP.sha(Path(__file__).read_bytes()),sandbox_profile_code_sha256=RP.sha(Path(PV.__file__).read_bytes()),independence='ANONYMOUS_FLATTENED_RGB_ONLY_NO_SOURCE_LABELS_OR_EXPECTED_MASKS')
    v=m.verdict(id,REVIEW,REVIEW_RULE)
    wait(v and v['verdict']=='PASS' and not m._signed(v,'reviewer',action='verdict',i=id,gate=REVIEW,rule_version=REVIEW_RULE,finding='',decision='PASS',evidence=v['evidence']),'independent capability reviewer signature absent')
    need(v['evidence']==[dict(rule='NRA-REVIEW',verdict='PASS',observed='independent native rendered observation capability',scope=scope)],'wrong exact native rendered capability review scope')
    from studio import signer as SG
    f=m._facts(action='verdict',i=id,gate=REVIEW,rule_version=REVIEW_RULE,finding='',decision='PASS',evidence=v['evidence'],who=v['by'],key=v['key_id'],event=v['event'],time=v['time'])
    need(SG.verify(f,v['sig'],m.trust,'reviewer')=='reviewer','owner cannot substitute independent evaluator');return d
def roles(rec,selected,mode):
    kinds={}
    for i in selected:kinds.setdefault(rec[i][1]['kind'],[]).append(i)
    expected={'bloodshot-render-candidate','motion','camera','picture-plan','bloodshotlayers'}|({CAP} if mode==ACQ else {ACQ})
    need(expected<=set(kinds)<=expected|(set(NA.KINDS) if mode==FRAME else set()) and all(len(kinds[k])==1 for k in expected),'exact selected native rendered frame roles, no renderer labels or guard substitution')
    return kinds
def scope(c,m,rec,ids,d):
    ci,mi,cam,pi,li=[ids[k][0] for k in ('bloodshot-render-candidate','motion','camera','picture-plan','bloodshotlayers')]
    plan,motion,camera=(RPV.jd(rec,i) for i in (pi,mi,cam));C=RPV.jd(rec,ci);r=d['fps'];P=RD.Plan(plan,motion,camera)
    i=d['frames'][0];step=P.hz/r;need(step.denominator==1 and i%int(step)==0 and i<P.last,'native observation tick off export clock');n=i//int(step);q=P.shot(i);need(q['id']==d['shot'],'wrong exact shot')
    native=NL.live_scope(c,m,rec,[ci,mi,cam,pi,li],rec[pi][0],rec[mi][0],rec[cam][0]);f=native[str(r),n]
    z=C['rates'][str(r)][n];image=f['candidate_image'];need((z['n'],z['i'],z['shot'])==(n,i,q['id']) and z['image_sha256']==image['sha256'],'candidate frame differs')
    expected=plan['expected'][str(r)][n];need((expected['n'],expected['i'],expected['shot'])==(n,i,q['id']),'source projection clock differs')
    by={x['id']:x for x in expected['parts']};owed=[x for x in P.parts if P.actor[x]=='set' or not P.absent(P.actor[x],i)]
    M=P.camera(q,i);geoms={};rows=[]
    ng,sources,source_holds=NNO.geometry(f,rec,plan,motion,camera)
    dusts={k:v for k,v in ng.items() if v['source']['kind']=='dust' and not v.get('unknown')}
    dust_arrays={k:NNO.bits(v['visible'],P.w*P.h).reshape(P.h,P.w) for k,v in dusts.items()}
    for x in owed:
        a=P.actor[x];p=P.parts[x];j=None if a=='set' else P.S[f['drawn'][a]]['actors'][a]['joints'];g=P.geometry(x,M,j)
        if a=='set':
            need(x in ng,'static set missing independently approved exact source geometry');continue
        w=by[x];state=w['state'];front=[v['id'] for v in w.get('occluded_by',[])]
        if not g.get('out') and not g.get('unknown') and dust_arrays:
            mask=RD.stamp((P.h,P.w),g);inside=int(mask.sum())
            fx={k:v for k,v in dust_arrays.items() if np.any(mask&v)}
            if fx and inside:
                if state not in ('visible','out'):source_holds.append('mixed-actor-effect-occlusion:'+x)
                else:
                    cov=float(np.count_nonzero(mask&np.logical_or.reduce(list(fx.values()))))/inside
                    if cov>=RD.TOL['hidden_claim']:state='occluded'
                    elif cov>RD.TOL['visible_claim']:state='partial'
                    front+=list(fx)
        rows.append(dict(id=x,actor=a,side=p.get('side','C'),name=p.get('name',x),state=state,occluded_by=sorted(set(front))))
        joints={}
        if 'p' in g and p.get('bone') and len(p['bone'])==2:joints={k:[float(z) for z in v] for k,v in zip(p['bone'],g['p'])}
        covered_joints=[]
        for k,point in joints.items():
            u,v=map(round,point)
            if 0<=u<P.w and 0<=v<P.h and any(m[v,u] for m in dust_arrays.values()):covered_joints.append(k)
        geoms[x]=dict(joints=joints,occluded_landmarks=covered_joints,part=p.get('name',x),side=p.get('side','C'),state=state,occluded_by=sorted(set(front)),runs=[] if g.get('out') or g.get('unknown') else PV.mask_runs(RD.stamp((P.h,P.w),g)),unknown=g.get('unknown'),out_geometry=g.get('out_geometry'),colours=P.colours(x,i) or [],actor_palette=f.get('actor_palette',{}).get(x))
    for k,g in ng.items():
        if k not in owed:owed.append(k)
        rows.append(dict(id=k,actor='set',side='C',name=k,state=g['state'],occluded_by=g['occluded_by']))
        geoms[k]=g
    bound=dict(motion=rec[mi][1]['sha256'],camera=rec[cam][1]['sha256'],plan=rec[pi][1]['sha256'],skeleton={a:x['sha256'] for a,x in motion['skeletons'].items()},layers=f['layers'])
    return dict(clock=dict(shot=q['id'],frame=n,i=i,fps=[r,1]),canvas=[P.w,P.h],image=image,pixels_sha256=z['decoded_bgr_sha256'],bound_to=bound,expected=dict(source='plan+projection',parts=rows),projection=dict(matrix=M.tolist()),scope=f,geometry=geoms,owed=owed,nonactor_geometry=ng,source_pixels=sources,source_holds=source_holds)
def plausible_actor_rival(region,rival,canvas):
    """An overlapping same-side source body is not excluded by its planned
    hidden state or by a renderer/observer role label alone. Independent
    actual landmark separation or a distinct current named source palette
    can exclude it. Ambiguous lighting, material or missing evidence cannot.
    """
    ap=rival.get('actor_palette')
    if ap is not None and not ap['unknown'] and region['samples']:
        expected=[rgb for rgb in ap['materials'].values() if rgb is not None]
        if expected and any(all(max(abs(a-b) for a,b in zip(z['rgb'],rgb))>RD.TOL['palette'] for rgb in expected) for z in region['samples']):return False
    # Even if a different role name is given, near-identical observed source
    # RGB and shared spatial support do not establish different identities.
    # Don't infer actual occlusion from planned hidden landmarks.
    for k,point in rival.get('joints',{}).items():
        z=region['landmarks'].get(k)
        if z is not None and z['state']=='visible' and math.dist(z['pixel'],point)>RD.landmark_limit(k,canvas[1]):return False
    return True

def associate(ans,geo,caps,*,source_pixels=None,source_holds=()):
    """Unique geometry + independently reported class/side; never choose a
    closest label when another actor/part is plausibly interchangeable."""
    answer_scope(ans,ans['canvas']);associated={};unknown=set(ans['unknown'])|set(source_holds);faults=set();used=set();source_pixels=source_pixels or {}
    for r in ans['regions']:
        if 'part-class' not in caps or 'side' not in caps or r['part']=='unknown' or r['side']=='unknown':
            unknown.add('unclassified-region:'+r['id']);continue
        matches=[]
        for id,g in geo.items():
            if g.get('unknown') or not g['runs'] or r['part']!=g['part'] or r['side']!=g['side']:continue
            overlap=PV.area(PV.intersect(r['runs'],g['runs']))/PV.area(r['runs'])
            matches.append((overlap,id))
        matches.sort(reverse=True)
        if not matches or matches[0][0]<.75:unknown.add('unassociated-region:'+r['id']);continue
        if len(matches)>1 and matches[0][0]-matches[1][0]<.15:unknown.add('ambiguous-region:'+r['id']);continue
        _,lid=matches[0];g=geo[lid]
        if g.get('actor_palette') is not None:
            # The old winner-takes-most geometric rule could accept a
            # 100%/80% overlap even when neither visible landmarks nor current
            # source C3 colours distinguish the two actual actors. The same
            # exact per-light wardrobe context must exclude every rival that
            # could itself meet the normal 75% association threshold.
            ambiguous=[j for overlap,j in matches[1:] if overlap>=.75 and not geo[j].get('source') and plausible_actor_rival(r,geo[j],ans['canvas'])]
            if ambiguous:
                unknown.add('ambiguous-actor-material-identity:'+lid+':'+','.join(sorted(ambiguous)));continue
        if lid in associated:unknown.add('duplicate-association:'+lid);continue
        if g['state'] in ('occluded','out'):unknown.add('visible-when-expected-hidden:'+lid)
        associated[lid]=dict(region=r['id'],runs=r['runs'],landmarks=r['landmarks'],samples=r['samples'],material=r['material']);used.add(r['id'])
        if g.get('source'):
            if not {'nonactor-class','nonactor-source-colour','nonactor-occlusion','nonactor-material'}<=set(caps):unknown.add('nonactor-capability:'+lid)
            if r['material']=='unknown' or r['material'].casefold()!=g.get('material'):unknown.add('nonactor-material:'+lid)
            if 'palette-sample' not in caps or not NNO.colour_samples(g,r['samples'],source_pixels.get(lid),ans['canvas'][0]):unknown.add('source-colour:'+lid)
            if PV.iou(g['visible'],r['runs'])<.95:unknown.add('nonactor-visible-coverage:'+lid)
            continue
        ap=g.get('actor_palette')
        if ap is not None:
            material=r['material'].casefold();rgb=ap['materials'].get(material)
            if ap['unknown'] or rgb is None:unknown.add('actor-material-light:'+lid)
            elif not r['samples'] or 'palette-sample' not in caps:unknown.add('palette:'+lid)
            elif any(max(abs(a-b) for a,b in zip(s['rgb'],rgb))>RD.TOL['palette'] for s in r['samples']):unknown.add('actor-material-palette-mismatch:'+lid)
        elif not g['colours'] or not r['samples'] or 'palette-sample' not in caps:unknown.add('palette:'+lid)
        else:
            # Palette values in RD are BGR. A measured difference is not
            # automatically a wrong character: lighting/art may change it.
            for sample in r['samples']:
                if min(max(abs(a-b) for a,b in zip(sample['rgb'],list(reversed(c)))) for c in g['colours'])>RD.TOL['palette']:
                    unknown.add('palette-mismatch:'+lid)
        if 'landmark' not in caps or not r['landmarks']:unknown.add('landmarks:'+lid)
        else:
            for k,point in g.get('joints',{}).items():
                z=r['landmarks'].get(k)
                if k in g.get('occluded_landmarks',[]):
                    if z is None or z['state']!='occluded':unknown.add('landmark-foreground-occlusion:'+lid+':'+k)
                    continue
                if z is None or z['state']!='visible':unknown.add('landmark-not-visible:'+lid+':'+k)
                elif math.dist(z['pixel'],point)>RD.landmark_limit(k,ans['canvas'][1]):unknown.add('landmark-projection:'+lid+':'+k)
        if g['state']=='visible' and PV.area(PV.intersect(g['runs'],r['runs']))<.65*PV.area(g['runs']):unknown.add('low-visible-coverage:'+lid)
    for lid,g in geo.items():
        if g.get('unknown') or g['state'] in ('visible','partial') and lid not in associated:unknown.add('unresolved-coverage:'+lid)
    keys=list(associated)
    for n,k in enumerate(keys):
        for j in keys[n+1:]:
            if PV.area(PV.intersect(associated[k]['runs'],associated[j]['runs'])):faults.add('visible-mask-overlap:'+k+':'+j)
    for cap in CAPS:
        if cap not in caps:unknown.add('capability-unavailable:'+cap)
    # Occlusion relations are checked only where both anonymous regions are
    # independently visible. A fully hidden part needs the separate amodal
    # proof; absence of blind evidence is never proof of hiding.
    rel={tuple(sorted((x['a'],x['b']))):x for x in ans['relations']}
    for lid,g in geo.items():
        if lid not in associated:continue
        for front in g.get('occluded_by',[]):
            if front not in associated:continue
            a,b=associated[lid]['region'],associated[front]['region'];x=rel.get(tuple(sorted((a,b))))
            if x is None or x['state'] in ('mixed','unknown'):unknown.add('occlusion-pair:'+lid+':'+front)
            elif not (x['state']=='a-front' and x['a']==b or x['state']=='b-front' and x['b']==b):unknown.add('occlusion-order-conflict:'+lid+':'+front)
    return dict(associated=associated,unknown=sorted(unknown),faults=sorted(faults))
def actual_samples(ans,px):
    w=px.shape[1]
    for r in ans['regions']:
        for s in r['samples']:
            x,y=s['pixel'];need(PV.contains(r['runs'],y*w+x) and [int(v) for v in px[y,x,:3][::-1]]==s['rgb'],'independent claimed color sample differs from actual image')
        for z in r['landmarks'].values():
            if z['state']=='visible':
                x,y=map(round,z['pixel']);need(0<=x<w and 0<=y<px.shape[0] and PV.contains(r['runs'],y*w+x),'visible landmark outside its observed region')
def acquire(cap,j,picture,*,media_mode=ACQ):
    need(media_mode in (ACQ,'ordinary-prop-render-readback','ordinary-prop-scene-frame-acquisition'),'foreign independent observer operation');MA.active(media_mode);entry=capability(cap)
    raw=RP.safe_bytes(picture,RP.MAX_PNG);px=RP.decode_png(raw,j['canvas'],'frame');need(RP.sha(raw)==j['image']['sha256'] and RP.sha(px.tobytes())==j['pixels_sha256'],'actual candidate image/pixel identity differs')
    ident=OB.begin(cap['name']);need(ident['version']==cap['version'] and ident['code']==cap['code'],'observer identity changed')
    import cv2
    with tempfile.TemporaryDirectory(prefix='native-blind-render-') as tmp:
        root=Path(tmp).resolve();inp=root/'picture-only';inp.mkdir();private=root/'runtime';private.mkdir();(private/'home').mkdir();(private/'tmp').mkdir()
        p=inp/'picture.png';need(cv2.imwrite(str(p),px),'anonymous source could not be staged');p.chmod(0o400);ph=RP.sha(p.read_bytes())
        pol=PV.sandbox_profile(entry,cap,inp,private);policy=root/'observer.sb';policy.write_text(pol);policy.chmod(0o400);out=private/'seen.json'
        argv=[str(PV.SANDBOX),'-f',str(policy),cap['interpreter']['path'],'-I',ident['script'],str(p),str(out)]
        need(all(hasattr(os,k) for k in ('waitid','WNOWAIT','WEXITED','WNOHANG','killpg')),'safe group supervision unavailable')
        MA.active(media_mode);capability(cap)
        proc=subprocess.Popen(argv,stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,cwd=private,env={'PATH':'/usr/bin:/bin','HOME':str(private/'home'),'TMPDIR':str(private/'tmp'),'LANG':'C','PYTHONDONTWRITEBYTECODE':'1'},shell=False,start_new_session=True,close_fds=True)
        term=lambda:os.waitid(os.P_PID,proc.pid,os.WEXITED|os.WNOHANG|os.WNOWAIT);bad=False;start=time.monotonic_ns()
        try:
            end=time.monotonic()+600
            while term() is None:
                if time.monotonic()>end or (out.exists() and out.stat().st_size>LIMIT):bad=True;break
                time.sleep(.05)
        finally:
            try:os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:pass
            end=time.monotonic()+5
            while term() is None and time.monotonic()<end:time.sleep(.05)
            need(term() is not None,'observer group unreaped');exit=proc.wait(timeout=5)
            end=time.monotonic()+5
            while True:
                try:os.killpg(proc.pid,0)
                except ProcessLookupError:break
                need(time.monotonic()<end,'observer descendants unreaped');time.sleep(.05)
        need(not bad and exit==0 and out.is_file() and not out.is_symlink() and out.stat().st_nlink==1 and out.stat().st_size<=LIMIT and RP.sha(policy.read_bytes())==RP.sha(pol.encode()) and RP.sha(p.read_bytes())==ph,'isolated actual observer output invalid')
        ans=answer_scope(RP.json_bytes(RP.safe_bytes(out,LIMIT)),j['canvas']);actual_samples(ans,px)
        supervision=dict(profile_sha256=RP.sha(pol.encode()),anonymous_picture_sha256=ph,argv_sha256=digest(argv),start_ns=start,end_ns=time.monotonic_ns(),group_reaped=True,exit=exit)
    MA.active(media_mode);capability(cap)
    parts=[dict(id='blind-native-render-answer',answer=ans)]
    rec=OB.finish(ident,raw,px.tobytes(),j['clock'],j['bound_to'],j['owed'],parts,proc.pid,exit)
    obs=dict(source='observer',observer=dict(name=cap['name'],version=cap['version']),parts=parts,receipt=rec,supervision=supervision)
    LIVE[digest(obs)]=(ident,proc.pid,exit)
    return obs

def output_decl(c,id,mode):
    hits=[s for s in c.project['stages'] if len(s.get('makes',[]))==1 and s['makes'][0]['id']==id]
    need(len(hits)==1 and hits[0].get('run')==['{py}',WORKER,mode] and not hits[0].get('diagnostic'),'exact ordinary independent native rendered stage')
    return declaration(mode,hits[0]['makes'][0])
def derive_acq(c,m,rec,selected,guards,d,*,record=None,execute=False):
    ids=roles(rec,selected,ACQ);cap=cap_scope(m,rec,ids[CAP][0]);PC.approved(c,m,[*selected,*guards])
    j=scope(c,m,rec,ids,d);p=NA.path_ref(m.root,j['image']['path'],j['image']['sha256'])
    if execute:obs=acquire(cap,j,p)
    else:
        obs=record['observed'];need(type(obs) is dict and obs.get('observer')==dict(name=cap['name'],version=cap['version']) and type(obs.get('parts')) is list and len(obs['parts'])==1 and obs['parts'][0].get('id')=='blind-native-render-answer','foreign independent observer output')
        wait(digest(obs) in LIVE,'missing current independent isolated process witness')
        ok,why=SW.current_trust(obs,dict(picture_sha256=j['image']['sha256'],pixels_sha256=j['pixels_sha256']),j['clock'],j['bound_to'],j['owed']);wait(ok,why)
    ans=answer_scope(obs['parts'][0]['answer'],j['canvas'])
    raw=RP.safe_bytes(p,RP.MAX_PNG);px=RP.decode_png(raw,j['canvas'],'frame');need(RP.sha(raw)==j['image']['sha256'] and RP.sha(px.tobytes())==j['pixels_sha256'],'candidate source frame changed');actual_samples(ans,px)
    a=associate(ans,j['geometry'],cap['capabilities'],source_pixels=j['source_pixels'],source_holds=j['source_holds'])
    doc=dict(format=ACQ_RULE,clock=j['clock'],canvas=j['canvas'],image=j['image'],pixels_sha256=j['pixels_sha256'],bound_to=j['bound_to'],expected=j['expected'],projection=j['projection'],owed=j['owed'],nonactor_scope_sha256=NNO.digest(j['nonactor_geometry']),actor_palette_sha256=NNO.digest(j['scope'].get('actor_palette',{})),observed=obs,**a,authority='ACTUAL_BLIND_OBSERVATION_NOT_SEMANTIC_APPROVAL',production_release=False)
    if not execute:need(RP.exact(record,doc),'stored native acquisition differs from current replay')
    return doc
def read_current(c,m,rec,id):
    """Fresh exact acquisition, for independently registered mask workers.
    Caller must verify the acquisition ancestor and actual source gate witness.
    Never launches another observer or accepts a detached receipt."""
    MA.active(ACQ,FRAME,'observed-render','native-render-visible-mask','native-render-amodal-job','native-render-amodal-mask','native-render-empty-plate')
    a=rec[id][1];need(a['kind']==ACQ and not a.get('draft'),'wrong acquisition ancestor')
    d=output_decl(c,id,ACQ);need(a.get('frames')==d['frames'] and a.get('shot')==d['shot'],'acquisition record typed scope differs')
    return derive_acq(c,m,rec,[i for i in PC.selected(a) if rec[i][1]['kind']!='code'],PC.guarded(a),d,record=RPV.jd(rec,id))
def by_mask(c,m,rec,j,scope,ids,kind):
    out={}
    for i in ids:
        a=rec[i][1];hit=[x for x in j['owed'] if NA.expected_draws(scope,kind,x)==a.get('draws')]
        need(len(hit)==1 and hit[0] not in out,'foreign/duplicate typed observed mask')
        lid=hit[0];NA.check_scope(a,scope,kind,lid,set(ids),records=rec);out[lid]=dict(path=rec[i][0].relative_to(m.root).as_posix(),sha256=a['sha256'])
    return out
def evidence_roster(j,acq,visible,amodal,plate_ids):
    """Independent scope applicability, not a mask renderer or proof.
    A fully hidden part owes its amodal evidence; visible or partial parts
    owe both; only continuous finite exclusion removes both obligations.
    Empty plate remains owed for every frame (including an empty cast).
    """
    rows=j['expected']['parts'];by={x['id']:x for x in rows};geo=j['geometry']
    need(len(by)==len(rows) and set(by)==set(j['owed'])==set(geo),'incomplete or duplicate current expected part geometry roster')
    need(not acq['faults'],'actual independent observed visible mask conflicts')
    wait(not acq['unknown'] and not j.get('source_holds'),'independent source/visibility/geometry evidence unresolved')
    vs=set();ams=set()
    for lid,x in by.items():
        g=geo[lid];state=x['state']
        need(state in ('visible','partial','occluded','out') and g['state']==state,'wrong exact finite source state')
        wait(not g.get('unknown'),'unknown source geometry: '+lid)
        if state=='out':
            # Scope geometry, not the plan or an empty sampled raster, is
            # the authority for a genuinely absent/offscreen projection.
            wait(isinstance(g.get('out_geometry'),dict) and bool(g['out_geometry'].get('method')) and not g.get('runs') and not g.get('amodal'),'source does not prove continuous exclusion: '+lid)
            continue
        wait(not g.get('out_geometry'),'declared in-frame source conflicts with finite exclusion: '+lid)
        ams.add(lid)
        if state in ('visible','partial'):vs.add(lid)
    wait(set(acq['associated'])==vs,'independent association missing or unexpected for exact visible/partial source roster')
    need(set(visible)==vs,'missing/extra actual associated visible mask')
    wait(set(amodal)==ams,'complete independent amodal proof required for every in-frame part')
    wait(len(plate_ids)==1,'one independently verified source empty plate is required for every frame')
    return dict(visible=vs,amodal=ams)
def derive_frame(c,m,rec,selected,guards,d,*,record=None,execute=False):
    ids=roles(rec,selected,FRAME);PC.approved(c,m,[*selected,*guards]);acq=read_current(c,m,rec,ids[ACQ][0]);j=scope(c,m,rec,ids,d)
    need(all(RP.exact(acq[x],j[x]) for x in ('clock','canvas','image','pixels_sha256','bound_to','expected','projection','owed')),'acquisition belongs to another actual native render scope')
    need(not acq['faults'],'actual independent observed visible mask conflicts')
    wait(not acq['unknown'],'independent observer left unresolved coverage, geometry, identity/semantic/color or occlusion: '+','.join(acq['unknown'])[:200])
    vi=by_mask(c,m,rec,j,j['scope'],ids.get(NA.VISIBLE,[]),NA.VISIBLE);am=by_mask(c,m,rec,j,j['scope'],ids.get(NA.AMODAL,[]),NA.AMODAL)
    plateids=ids.get(NA.PLATE,[]);evidence_roster(j,acq,vi,am,plateids)
    need(acq['nonactor_scope_sha256']==NNO.digest(j['nonactor_geometry']),'nonactor source geometry changed after acquisition')
    need(acq['actor_palette_sha256']==NNO.digest(j['scope'].get('actor_palette',{})),'exact source actor palette/lighting changed after acquisition')
    # Empty plate independently rederived by the separate plate route. No
    # synthetic erased backdrop from the observed image. Its exact evidence
    # is passed only after that route is available and currently witnessed.
    try:from render import native_render_evidence as NE
    except ImportError as e:raise Hold('independently verified native empty plate reference worker unavailable') from e
    plate=NE.plate_reference(c,m,rec,plateids[0],j['scope'],j)
    parts=[]
    for lid in sorted(set(vi)|set(am)):
        lm={}
        for k,z in acq['associated'].get(lid,{}).get('landmarks',{}).items():
            if z['state']=='visible':lm[k]=z['pixel']
        parts.append(dict(id=lid,amodal=am.get(lid),visible=vi.get(lid),landmarks=lm))
    p=NA.path_ref(m.root,j['image']['path'],j['image']['sha256']);raw=RP.safe_bytes(p,RP.MAX_PNG);px=RP.decode_png(raw,j['canvas'],'frame');need(RP.sha(raw)==j['image']['sha256'] and RP.sha(px.tobytes())==j['pixels_sha256'],'exact observed source changed')
    NNO.check_masks(m.root,j['canvas'],j['nonactor_geometry'],vi,am,j['source_pixels'],px)
    base=acq['observed'];ident,pid,exit=LIVE[digest(base)]
    if execute:
        # The original actual isolated process and blind output remain pinned in
        # acquisition. The new observation receipt describes only validated
        # independent association and separately proven amodal source masks.
        slip=OB.finish(ident,raw,px.tobytes(),j['clock'],j['bound_to'],j['owed'],parts,pid,exit)
        obs=dict(source='observer',observer=base['observer'],parts=parts,receipt=slip)
        FRAME_LIVE.add((digest(base),digest(obs)))
    else:
        obs=record['observed'];need(obs['parts']==parts and obs['observer']==base['observer'],'derived frame observation changed')
        wait((digest(base),digest(obs)) in FRAME_LIVE,'missing current actual independent mapped observation witness')
        ok,why=SW.current_trust(obs,dict(picture_sha256=j['image']['sha256'],pixels_sha256=j['pixels_sha256']),j['clock'],j['bound_to'],j['owed']);wait(ok,why)
    doc=dict(format='parts-2',**j['clock'],image=j['image'],bound_to=j['bound_to'],expected=j['expected'],projection=j['projection'],observed=obs,plate=plate,nonactor_scope_sha256=acq['nonactor_scope_sha256'],actor_palette_sha256=acq['actor_palette_sha256'])
    if not execute:need(RP.exact(doc,record),'stored parts-2 differs from independently mapped current native observation')
    return doc
def row(c,rule,v,msg,rv,kind='measured'):
    a=c.m.d['artifacts'][c.id];return RD.finding(rule,v,str(msg)[:400],'exact current independent blind native render source and evidence',entity=c.id,units=[c.id] if v=='PASS' else [],required=[c.id],unit='record',artifact=(c.id,a['sha256'],a['version'],a['fp']),checker=(WORKER,rv),kind=kind)
def capability_gate(c):
    try:
        rec=PC.exact(c.m,c,c.id);capability(RPV.jd(rec,c.id))
        return [row(c,'NRA-01','PASS','independent native render capability tests, code and backend current',CAP_RULE)]
    except Hold as e:return [row(c,'NRA-01','NEEDS REVIEW',e,CAP_RULE,'declared')]
    except Exception as e:return [row(c,'NRA-01','FAIL',e,CAP_RULE)]
def gate(c):
    mode=c.m.d['artifacts'][c.id]['kind'];rule,rv=('NRA-02',ACQ_RULE) if mode==ACQ else ('NRA-03',FRAME_RULE)
    try:
        MA.active(mode);a=c.m.d['artifacts'][c.id];rec=PC.exact(c.m,c,c.id);d=output_decl(c,c.id,mode);need(a.get('shot')==d['shot'] and a.get('frames')==d['frames'],'typed frame scope differs')
        if mode==ACQ:read_current(c,c.m,rec,c.id)
        else:derive_frame(c,c.m,rec,[i for i in PC.selected(a) if rec[i][1]['kind']!='code'],PC.guarded(a),d,record=RPV.jd(rec,c.id))
        need(PC.exact(c.m,c,c.id)==rec,'registered native observation source changed')
        F=[row(c,rule,'PASS','current independently witnessed acquisition and exact source replay' if mode==ACQ else 'current complete independently reconciled frame observation; RND/BND and final semantic review still mandatory',rv)]
        if mode==FRAME:F.append(row(c,'NNO-01','PASS','exact current independently reconciled native nonactor source roster and full visible/amodal and source-material/color proof (including exact empty scope)',rv))
        return F
    except (Hold,PC.Hold,NL.Hold) as e:return [row(c,rule,'NEEDS REVIEW',e,rv,'declared')]
    except Exception as e:return [row(c,rule,'NEEDS REVIEW' if 'authorized' in str(e) else 'FAIL',e,rv,'declared' if 'authorized' in str(e) else 'measured')]
def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    MA.active(mode);need(approved_media is True,'code-only hold');d=declaration(mode,declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    doc=(derive_acq if mode==ACQ else derive_frame)(c,live,rec,selected,guards,d,execute=True)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode)
    q=MC.target(p,d);raw=RP.canonical(doc);MC.create_parent(p,q)
    with q.open('xb') as f:f.write(raw)
    MC.assert_only(p,q)
    return dict(format=ACQ_RULE if mode==ACQ else FRAME_RULE,mode=mode,release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),output=dict(d,sha256=RP.sha(raw),bytes=len(raw)))
REGISTRY=[dict(id=id,family='native-render-acquisition',purpose=purpose,applies_to=['studio'],inputs=['registered native rendered candidate and independent evaluator'],unit='record',tolerance='exact source, scope, receipt and independent observer mapping',tolerance_source='native plan/clock and observed specific image',department='visual-qc',severity='blocking',checker=WORKER+':'+checker,controls=[] if id!='NRA-02' else ['native_render_acquisition:test_unique_association'],no_control_reason='no actual authorized media or production independent enrolment',faults=['native_render_acquisition:test_ambiguity_and_missing_never_clear','native_render_acquisition:test_no_authority']) for id,purpose,checker in [('NRA-01','independent capability and runtime','capability_gate'),('NRA-02','exact blind current source and reconciled acquisition','gate'),('NRA-03','complete typed independent frame observation','gate')]]
REGISTRY.append(dict(id='NNO-01',family='native-nonactor-observation',purpose='exact source-bound independent set/prop/effect/shadow frame measurement',applies_to=['studio'],inputs=['current native independent source-approved nonactor geometry and masks'],unit='record',tolerance='exact source identity/geometry, visible and amodal coverage and approved opaque RGB',tolerance_source='independent blind current observation and exact finite source',department='visual-qc',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='no actual independently enrolled visual observer or authorized media',faults=['native_nonactor_observation:test_masks_unknown','native_nonactor_observation:test_ambiguous_and_material']))
next(x for x in REGISTRY if x['id']=='NRA-02')['faults'].extend(['f_actor_material_palette:test_actual_material_light_scope_two_contexts','f_actor_material_palette:test_overlapping_current_actor_identity_two_lighting_states','f_actor_material_palette:test_shared_approved_material_roles_not_false_hold'])
if __name__=='__main__':raise SystemExit('trusted signed ordinary runner only')

next(q for q in REGISTRY if q['id']=='NRA-03')['faults'].append('native_mask_applicability:test_only_proven_out_can_omit_masks')
