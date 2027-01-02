"""Source-preserving ordinary prop candidate -> independent full picture proof.
A prop-only capture is never full actor/scene review. New actor/scene blind
acquisition sees only actual flattened candidate pixels. Independent actor
amodal/empty-plate/mask producers are separately owed; no renderer alpha or
legacy candidate alias. No media operation without explicit signed scope.
"""
from studio import role_output as RO
from pathlib import Path
from fractions import Fraction
from types import SimpleNamespace
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW,cel_visual_review as CVR,cel_on_record as CEL
from render import ordinary_prop_proof as PP,ordinary_prop_runtime as RT,ordinary_prop_ledger as LED,ordinary_prop_amodal as OPA,prop_raster_requests as PR,native_layer_provenance as NL,native_nonactor_observation as NNO,native_render_acquisition as NRA,raster_provenance as RPV,proof_on_record as RP,request as RQ
from studio import media_authority as MA,semantic_witness as SW
from assets import historical_character_archive as HA
from motion import worker as W,preview_visual as PV
import rendered as RD
WORKER='render/ordinary_prop_scene_bridge.py';RULES='ordinary-prop-scene-bridge-4'
ACQ='ordinary-prop-scene-frame-acquisition';FRAME='ordinary-prop-scene-frame-proof';RENDERED='ordinary-prop-rendered'
VISIBLE='ordinary-prop-scene-visible-mask';AMODAL='ordinary-prop-scene-amodal-mask';PLATE='ordinary-prop-scene-empty-plate'
MODES=(ACQ,FRAME,RENDERED);AMODAL_JOB='ordinary-prop-scene-amodal-job';READ_MODES=(*MODES,VISIBLE,AMODAL,AMODAL_JOB,PLATE,'ordinary-prop-actor-frame-semantics','ordinary-prop-actor-sequence-semantics','ordinary-prop-visual-story-jobs','ordinary-prop-visual-story-review');MASKS={VISIBLE:'observer-delivery',AMODAL:'independent-amodal',PLATE:'plate-replay'}
COMMON={'renderrequest','motion','camera','picture-plan',LED.KIND,PR.KIND,PP.CANDIDATE,OPA.ALL}
need=PC.need;wait=PC.wait;same=PC.same

def declaration(mode,id,clock=None):
    need(mode in MODES and PC.AD.ident(id),'foreign prop scene declaration');d=dict(id=id,kind=mode,path=id+'/'+mode+'.json')
    if mode!=RENDERED:
        need(type(clock) is dict and set(clock)=={'rate','n','i','shot'} and clock['rate'] in ('24','48','60') and type(clock['n']) is type(clock['i']) is int and clock['n']>=0 and clock['i']==clock['n']*(240//int(clock['rate'])) and isinstance(clock['shot'],str) and clock['shot'],'foreign native prop scene frame clock')
        d.update(fps=int(clock['rate']),frame=clock['n'],shot=clock['shot'],frames=[clock['i'],clock['i']+1])
    return d
def clock(o):return dict(rate=str(o['fps']),n=o['frame'],i=o['frames'][0],shot=o['shot'])
def groups(rec,selected,mode):
    by={}
    for i in selected:by.setdefault(rec[i][1]['kind'],[]).append(i)
    extra={NRA.CAP} if mode==ACQ else {ACQ} if mode==FRAME else {FRAME,'ordinary-prop-visual-video'}
    need(COMMON|extra<=set(by)<=COMMON|extra|(set(MASKS) if mode==FRAME else set()),'missing/foreign full prop scene proof roles; legacy actor masks are not transferable')
    need(all(len(by[k])==1 for k in COMMON|({NRA.CAP} if mode==ACQ else {ACQ} if mode==FRAME else set())),'duplicate prop scene role')
    return by
def live_gate(m,rec,i,key,rule,required=None):
    from gateset import witness_rows
    from policy import POLICY
    a=rec[i][1];need(POLICY['gates'].get(a['kind'],{}).get(key)==rule,'exact current prop scene gate route missing')
    rows=witness_rows(m,i,a['version'],a['fp'],key,rule);wait(rows and all(x['verdict']=='PASS' for x in rows),'current independently proven '+a['kind']+' missing')
    if required:need(set(required)<={r['rule'] for r in rows},'required whole proof findings omitted')
    return rows

def native_context(c,m,rec,selected,guards,mode):
    MA.active(*READ_MODES);by=groups(rec,selected,mode);PC.approved(c,m,[*selected,*guards])
    ids={k:by[k][0] for k in COMMON};qi,mi,ci,pi,li,ri,ai,oi=(ids[k] for k in ('renderrequest','motion','camera','picture-plan',LED.KIND,PR.KIND,PP.CANDIDATE,OPA.ALL))
    # The actual independent prop visual/force coverage must be current and
    # complete, not a historical receipt or a legacy actor-only candidate.
    HA.require_read_scope(m,c.project,oi,OPA.WORKER,OPA.ALL);live_gate(m,rec,oi,'prop-amodal',OPA.RULES,['OPA-04','OPL-02'])
    C,technical=RT.read_current(c,m,rec,ai);Q,M,CAM,P,L,req,O=(RPV.jd(rec,i) for i in (qi,mi,ci,pi,li,ri,oi))
    need(C['request']==PC.pin(rec[qi][1]) and C['ledger']==PC.pin(rec[li][1]) and C['prop_requests']==PC.pin(rec[ri][1]) and O['candidate']==PC.pin(rec[ai][1]) and O['format']==OPA.RULES and not O['holds'] and O.get('force_proof'),'foreign current candidate/prop physical scope')
    for k,i in [('movement',mi),('camera',ci),('layerplan',pi)]:
        r=Q['inputs'][k];need(r['id']==i and r['sha256']==rec[i][1]['sha256'] and r['fingerprint']==rec[i][1]['fp'] and r['version']==rec[i][1]['version'],'wrong exact prop scene native source role '+k)
    X=RPV.jd(rec,Q['inputs']['xsheet']['id']);A={i:r for i,(_,r) in rec.items()};cache={}
    def lookup(cid,ret):
        if ret not in cache:
            jid=RP.one(PC.JOB_KIND,A[ret],m);D=RPV.jd(rec,jid)
            for role,qr in [('motion','movement'),('camera','camera'),('xsheet','xsheet'),('plan','layerplan')]:need(D['inputs'][role]==RPV.pin(A[Q['inputs'][qr]['id']]),'foreign current native cel job set')
            from finish.semantic_raster_binding import Exposure
            Exposure(X).workorder(Q,D);cache[ret]=D
        return CVR.job_for(A[cid],dict(format=CEL.JOBS,jobs=cache[ret]['jobs']))
    if L.get('prop_measurements')==[]:
        live_gate(m,rec,li,'prop-layer-ledger',LED.RULES,['OPL-01'])
        empty_ids=NL.empty_parents(A,li,qi,ri,L)
        need({req['inputs'][k]['id'] for k in ('work','layer_scope')}==empty_ids
             and all(req['inputs'][k]==PC.pin(A[req['inputs'][k]['id']]) for k in ('work','layer_scope'))
             and req['declarations']==[] and O['units']==[]
             and all(f['props']==[] for f in req['frames']),'foreign empty prop receipt')
    native=NL.scopes(Q,M,X,P,L,A,li,qi,lookup,prop_ledger=True)
    from render import actor_material_palette as AMP
    AMP.bind(Q,M,native,rec,qi)
    wi=req['inputs']['work']['id'];need(wi in m._upstream(ri),'foreign current prop render work');work=RPV.jd(rec,wi);layout=RPV.jd(rec,work['inputs']['layout']['id']);locations={z['id']:z['location'] for z in layout['shots']};local_props={z['id']:z['location'] for z in layout['objects'] if z['role']=='prop'}
    from studio import prop_plan_scope as PPS
    source_plan=RPV.jd(rec,PPS.source_plan_id(m,c,rec,wi,qi,work))
    names={v['id']:v['name'] for v in source_plan['props']};need(set(local_props)<=set(names),'native prop identity not bound to source plan')
    need(len({NNO.label(names[k]) for k in local_props})==len(local_props),'identical source prop classes require independent instance association')
    # Each propagated prop annotation comes from the actual independent
    # source-view OPA acquisition, never the source/candidate raster alpha.
    actual={}
    for u in O['units']:
        pin=u['proof'];j=pin['id'];need(j in PC.selected(rec[oi][1]) and pin==PC.pin(rec[j][1]) and rec[j][1]['kind']==OPA.PROOF,'foreign independent per-use prop proof')
        pd=RPV.jd(rec,j);ap=pd['acquisition'];k=ap['id'];need(k in PC.selected(rec[j][1]) and ap==PC.pin(rec[k][1]),'foreign actual prop source-view acquisition')
        ad=RPV.jd(rec,k);wait(OPA.LIVE.get(PC.digest(ad['observed'])) is True,'independent actual prop amodal witness absent in this coordinator')
        ans=ad['observed']['parts'][0]['answer'];key=(u['clock']['rate'],u['clock']['n'],u['logical'])
        need(key not in actual and pd['candidate']==O['candidate'] and pd['scope_sha256']==u['scope_sha256'] and ad['scope_sha256']==u['scope_sha256'],'foreign independent prop frame scope')
        actual[key]=dict(proof=pin,acquisition=ap,answer=ans,measured=pd['measurement'],scope_sha256=u['scope_sha256'])
    reqframes={(f['clock']['rate'],f['clock']['n']):f for f in req['frames']};need(set(reqframes)==set(native),'missing current prop scene frame use')
    for (r,n),v in native.items():
        z=C['rates'][r][n];need(z['n']==n and z['i']==v['i'] and z['shot']==v['shot'],'foreign actual candidate frame')
        f=rec[ai][0].parent/z['path'];need(f.resolve()==f and f.is_file() and not f.is_symlink() and f.stat().st_nlink==1,'actual prop scene frame alias')
        raw=RP.safe_bytes(f,RP.MAX_PNG);need(len(raw)==z['bytes'] and W.sha(raw)==z['image_sha256'],'actual current scene frame changed')
        v['candidate_image']=dict(path=f.relative_to(m.root).as_posix(),sha256=z['image_sha256'],width=z['width'],height=z['height']);v['candidate']=NL.pin(rec[ai][1]);v['ledger_id']=li
        # Native aux aliases retain independent approved base source; only
        # explicitly present props or verified other-location props can
        # discharge old fixed-ledger unrepresented-source-prop holds.
        wait(not any(x.get('unproven_role') for x in v['logical'].values()),'unbound base auxiliary/actor source')
        aux,holds=NNO.aliases(v,rec);pids={u['scope']['prop'] for u in reqframes[r,n]['props']}
        need(pids=={k for k,l in local_props.items() if l==locations[v['shot']]},'missing actual same-location native prop roster')
        for h in holds:
            pid=h.removeprefix('unrepresented-source-prop:')
            wait(pid in local_props and (pid in pids or local_props[pid]!=locations[v['shot']]),'unsupported base source prop coverage '+h)
        need(not any(x['kind']=='prop' for x in aux.values()),'duplicate static/base prop representation');v['nonactors']=aux;v['nonactor_holds']=[]
        uses={u['logical']:u for u in reqframes[r,n]['props']};need(set(uses)==set(v['prop_units']),'prop-aware scene ledger omitted source prop')
        for k,u in uses.items():
            a=actual.pop((r,n,k),None);need(a and a['scope_sha256']==u['scope_sha256'],'missing exact independent prop amodal proof use')
            v['nonactors'][k]=dict(v['prop_units'][k],id=k,kind='whole-prop',part='prop:'+NNO.label(names[u['scope']['prop']]),source_material=u['scope']['owner']['material'],independent=a)
    need(not actual,'foreign unused actual prop independent frame proof')
    return dict(ids=ids,by=by,q=Q,motion=M,camera=CAM,plan=P,ledger=L,candidate=C,native=native,req=req,prop_complete=O)

def scope(c,m,rec,selected,guards,o):
    ctx=native_context(c,m,rec,selected,guards,ACQ);f=ctx['native'][str(o['fps']),o['frame']];need((f['shot'],f['i'])==(o['shot'],o['frames'][0]),'foreign current native scene frame')
    P=RD.Plan(ctx['plan'],ctx['motion'],ctx['camera']);i=f['i'];M=P.camera(P.shot(i),i);w,h=P.w,P.h
    # Existing independent finite set/effect projection must not interpret
    # whole-prop aliases as a static surface. Add measured prop scope after.
    base=dict(f,nonactors={k:v for k,v in f['nonactors'].items() if v['kind']!='whole-prop'})
    ng,src,holds=NNO.geometry(base,rec,ctx['plan'],ctx['motion'],ctx['camera'])
    props={k:v for k,v in f['nonactors'].items() if v['kind']=='whole-prop'}
    for k,s in props.items():
        a=s['independent']['answer'];v=a['prop_visible'];am=a['prop_amodal'];part=s['part'];mat=s['source_material']
        need(PV.area(v)==s['independent']['measured']['visible_pixels'] and PV.area(am)==s['independent']['measured']['amodal_pixels'],'independent prop observation mask coverage changed')
        ng[k]=dict(part=part,side='C',joints={},runs=v,visible=v,amodal=am,state='visible' if v==am else 'partial' if v else 'occluded',occluded_by=sorted({z['front']['logical'] for z in a['depth'] if z.get('front')}),unknown=None,colours=[],source=s,material=NNO.label(mat))
        src[k]=RPV.decode_image(RPV.stable(rec,s['source']['id'],RP.MAX_PNG),[w,h],'raster')[:,:,:3]
    # Apply exact jointly ordered prop occlusion to finite receiver and body
    # expectation, only from independently observed whole-prop visible RLE.
    rank={k:j for j,k in enumerate(f['actual_order'])}
    def blocked(lid,mask,front):
        hide=np.zeros((h,w),bool);names=[]
        for k in props:
            if rank[k]>rank[lid]:
                v=NNO.bits(ng[k]['visible'],w*h).reshape(h,w);o=mask&v
                if o.any():hide|=o;names.append(k)
        return hide,sorted(set(front+names))
    for k,g in ng.items():
        if k in props:continue
        lid=f['nonactors'][k]['layer'];mask=NNO.bits(g['visible'],w*h).reshape(h,w);hide,front=blocked(lid,mask,g['occluded_by']);v=PV.mask_runs(mask&~hide);g.update(visible=v,runs=v,occluded_by=front,state='out' if not g['amodal'] else 'occluded' if not v else 'visible' if v==g['amodal'] else 'partial')
    geo=dict(ng);rows=[];owed=[k for k in P.parts if P.actor[k]=='set' or not P.absent(P.actor[k],i)]
    exp={x['id']:x for x in ctx['plan']['expected'][f['rate']][f['n']]['parts']}
    for k in owed:
        actor=P.actor[k];p=P.parts[k]
        if actor=='set':need(k in ng,'missing current finite set source');continue
        J=ctx['motion']['samples'][f['drawn'][actor]]['actors'][actor]['joints'];g=P.geometry(k,M,J);z=exp[k];state=z['state'];front=[x['id'] for x in z.get('occluded_by',[])];lm={}
        if 'p'in g and p.get('bone') and len(p['bone'])==2:lm={a:[float(q) for q in b] for a,b in zip(p['bone'],g['p'])}
        mask=np.zeros((h,w),bool) if g.get('out') or g.get('unknown') else RD.stamp((h,w),g)
        hide,front=blocked(z['layer'],mask,front)
        if hide.any():
            if np.all(hide[mask]):state='occluded'
            elif state=='visible':state='partial'
        covered=[]
        for name,point in lm.items():
            x,y=map(round,point)
            if 0<=x<w and 0<=y<h and hide[y,x]:covered.append(name)
        geo[k]=dict(joints=lm,occluded_landmarks=covered,part=p.get('name',k),side=p.get('side','C'),state=state,occluded_by=front,runs=PV.mask_runs(mask&~hide),unknown=g.get('unknown'),colours=P.colours(k,i) or [],actor_palette=f.get('actor_palette',{}).get(k))
        rows.append(dict(id=k,actor=actor,side=p.get('side','C'),name=p.get('name',k),state=state,occluded_by=front))
    for k,g in ng.items():
        if k not in owed:owed.append(k)
        rows.append(dict(id=k,actor='set',side='C',name=k,state=g['state'],occluded_by=g['occluded_by']))
    z=ctx['candidate']['rates'][f['rate']][f['n']]
    bound=dict(motion=rec[ctx['ids']['motion']][1]['sha256'],camera=rec[ctx['ids']['camera']][1]['sha256'],plan=rec[ctx['ids']['picture-plan']][1]['sha256'],skeleton={a:x['sha256'] for a,x in ctx['motion']['skeletons'].items()},layers=f['layers'])
    return dict(clock=dict(shot=f['shot'],frame=f['n'],i=i,fps=[int(f['rate']),1]),canvas=[w,h],image=f['candidate_image'],pixels_sha256=z['decoded_bgr_sha256'],bound_to=bound,expected=dict(source='plan+projection',parts=rows),projection=dict(matrix=M.tolist()),owed=owed,scope=f,geometry=geo,nonactor_geometry=ng,source_pixels=src,source_holds=holds,context=ctx)

def acquire_frame(c,m,rec,selected,guards,o,*,old=None):
    j=scope(c,m,rec,selected,guards,o);cap=NRA.cap_scope(m,rec,j['context']['by'][NRA.CAP][0]);p=m.root/j['image']['path']
    need(p.resolve()==p and p.is_file() and not p.is_symlink(),'actual exact flattened scene image')
    if old is None:obs=NRA.acquire(cap,j,p,media_mode=ACQ)
    else:
        obs=old['observed'];wait(NRA.digest(obs) in NRA.LIVE,'actual independently isolated full frame observation missing')
        ok,why=SW.current_trust(obs,dict(picture_sha256=j['image']['sha256'],pixels_sha256=j['pixels_sha256']),j['clock'],j['bound_to'],j['owed']);wait(ok,why)
    need(obs['observer']==dict(name=cap['name'],version=cap['version']) and type(obs.get('parts')) is list and len(obs['parts'])==1 and obs['parts'][0].get('id')=='blind-native-render-answer','foreign full scene observer')
    raw=RP.safe_bytes(p,RP.MAX_PNG);px=RP.decode_png(raw,j['canvas'],'frame');need(W.sha(raw)==j['image']['sha256'] and W.sha(px.tobytes())==j['pixels_sha256'],'actual current decoded scene bytes differ')
    ans=NRA.answer_scope(obs['parts'][0]['answer'],j['canvas']);NRA.actual_samples(ans,px);a=NRA.associate(ans,j['geometry'],cap['capabilities'],source_pixels=j['source_pixels'],source_holds=j['source_holds'])
    d=dict(format=RULES,kind=ACQ,**{k:j[k] for k in ('clock','canvas','image','pixels_sha256','bound_to','expected','projection','owed')},candidate=PC.pin(rec[j['context']['ids'][PP.CANDIDATE]][1]),prop_complete=PC.pin(rec[j['context']['ids'][OPA.ALL]][1]),observed=obs,**a,nonactor_scope_sha256=NNO.digest(j['nonactor_geometry']),actor_palette_sha256=NNO.digest(j['scope'].get('actor_palette',{})),authority='ACTUAL_BLIND_FULL_ACTOR_SCENE_PROP_ACQUISITION_NOT_AMODAL_OR_RELEASE',production_release=False)
    if old is not None:need(same(d,old),'edited/stale actual full scene acquisition')
    return d

def read_current(c,m,rec,id):
    MA.active(*READ_MODES);a=rec[id][1];need(a['kind']==ACQ and not a['draft'],'exact current prop full-frame acquisition')
    HA.require_read_scope(m,c.project,id,WORKER,ACQ);o=output_decl(c,id,ACQ)
    selected=[i for i in PC.selected(a) if rec[i][1]['kind']!='code']
    d=RPV.jd(rec,id);return acquire_frame(c,m,rec,selected,PC.guarded(a),o,old=d)

# Acquisition is not amodal proof. Until independent actor-amodal and
# empty-scene plate producer enrollment is implemented, frame and aggregate
# routes are explicitly held. No legacy renderer masks can discharge them.
def output_decl(c,id,mode):
    h=[s for s in c.project['stages'] if len(s.get('makes',[]))==1 and s['makes'][0]['id']==id]
    need(len(h)==1 and h[0].get('run')==['{py}',WORKER,mode] and not h[0].get('diagnostic'),'exact ordinary prop scene stage')
    o=h[0]['makes'][0];need(o==declaration(mode,id,None if mode==RENDERED else clock(o)),'foreign prop scene output declaration');return o

def coverage(candidate_pin,complete_pin,request,candidate,complete,entries):
    """Pure exact roster check; does not certify independent measurements."""
    need(candidate_pin['kind']==PP.CANDIDATE and complete_pin['kind']==OPA.ALL and candidate['format']==PP.RULES and complete['format']==OPA.RULES and complete['candidate']==candidate_pin and not complete['holds'] and complete['force_proof'],'foreign or unqualified complete prop role')
    need(set(candidate['rates'])==set(request['rates'])=={'24','48','60'},'missing exact three-rate roster')
    owed={}
    for rate,q in request['rates'].items():
        cc=candidate['rates'][rate];need(len(cc)==len(q['frames']) and len(cc)==q['frames_n'],'candidate frame coverage differs')
        for n,(x,y) in enumerate(zip(q['frames'],cc)):
            need(x['n']==y['n']==n and x['i']==y['i']==n*(240//int(rate)) and x['shot']==y['shot'],'foreign candidate native clock')
            owed[rate,n]=(x['i'],x['shot'],y['image_sha256'])
    units={}
    for pin,d in entries:
        need(pin['kind']==FRAME and d['candidate']==candidate_pin and d['prop_complete']==complete_pin and d['kind']==FRAME and d['format']==RULES and d['production_release'] is False,'foreign or relabelled frame proof')
        x=d['clock'];key=(str(x['fps'][0]),x['frame'])
        need(key not in units and owed.get(key)==(x['i'],x['shot'],d['image']['sha256']) and x['fps']==[int(key[0]),1],'duplicate/foreign actual frame proof')
        units[key]=pin
    wait(set(units)==set(owed),'missing whole-scene proof at one or more native frames')
    return [units[k] for k in sorted(units)]

def sequence_guard(m,a):
    """Exact current guard-only OPAS-02, never an actor proof renamed rendered
    or an omitted/draft/replayed/stale semantic ancestor."""
    from render import ordinary_prop_actor_semantics as AS
    from gateset import witness_rows
    A=m.d['artifacts'];direct=set(PC.selected(a));refs=[r for r in a.get('guard_parents',[]) if A[r['id']]['kind']==AS.SEQUENCE]
    need(not any(A[i]['kind']==AS.SEQUENCE for i in direct),'actor sequence must be exact separate guard, not a replacement picture role')
    wait(len(refs)==1,'current exact independently measured whole actor sequence guard missing')
    r=refs[0];q=A[r['id']]
    need(not q.get('draft') and all(r[k]==q[k] for k in ('version','fp','sha256')),'stale or diagnostic independently measured actor sequence guard')
    rows=witness_rows(m,r['id'],q['version'],q['fp'],'actor-sequence-semantics',AS.RULES)
    wait(rows and {x['rule'] for x in rows if x['verdict']=='PASS'}=={'OPAS-02'} and all(x['verdict']=='PASS' for x in rows),'current independent actual actor sequence gate witness unavailable')
    return r['id']

def prop_clip_declaration(project,id):
    from film import ordinary_prop_visual_video as VV
    return VV.declaration(RO.declared_output(project,id,VV.MODE))

def complete_sources(c,m,rec,selected,guards):
    """Future read-only aggregate boundary. Verify complete exact sequence
    guard AND same-candidate source frames/visual clips before explicitly
    holding the remaining whole-film scene/semantic review."""
    from render import ordinary_prop_actor_semantics as AS
    from film import ordinary_prop_visual_video as VV
    from types import SimpleNamespace
    MA.active(RENDERED,'ordinary-prop-visual-story-jobs','ordinary-prop-visual-story-review')
    # Before stage output registration use exact current declared selected +
    # guard pin roster, never claim a witness for this not-yet-created output.
    proposed=dict(parents=[dict(id=i) for i in selected],guard_parents=[{k:rec[i][1][k] for k in ('id','version','fp','sha256')} for i in guards])
    ai=sequence_guard(m,proposed)
    need(ai in guards and ai not in selected,'actor sequence guard is not exact current selected scope')
    HA.require_read_scope(m,c.project,ai,AS.WORKER,AS.SEQUENCE)
    ctx=native_context(c,m,rec,selected,guards,RENDERED);ids=ctx['ids'];by=ctx['by']
    q=rec[ai][1];D=RPV.jd(rec,ai)
    need(D['format']==AS.RULES and D['kind']==AS.SEQUENCE and D['production_release'] is False and D['coverage']['authority']=='EXACT_CURRENT_ACTOR_BODY_FACE_HAND_AND_SOURCE_MOUTH_SEQUENCE_SCOPE_ONLY_NO_WHOLE_FILM_RELEASE','foreign actor semantic sequence authority')
    for k in (PP.CANDIDATE,OPA.ALL,'motion','camera','picture-plan'):
        need(D['inputs'][k]==PC.pin(rec[ids[k]][1]),'foreign actor sequence current exact source role '+k)
    direct=set(PC.selected(q));expected=set(by[FRAME]);actual=set()
    for p in D['coverage']['frames']:
        i=p['id'];need(i in direct and p==PC.pin(rec[i][1]) and p['kind']==AS.FRAME,'foreign exact independently reviewed actor frame pin')
        d=RPV.jd(rec,i);f=d['inputs'][FRAME];need(f['id'] in expected and f==PC.pin(rec[f['id']][1]) and f['id'] not in actual,'actor sequence proof belongs to another source frame or duplicates it');actual.add(f['id'])
    wait(actual==expected,'complete exact independently reviewed actor sequence/current scene frame relation missing')
    rows=coverage(PC.pin(rec[ids[PP.CANDIDATE]][1]),PC.pin(rec[ids[OPA.ALL]][1]),ctx['q'],ctx['candidate'],ctx['prop_complete'],[(PC.pin(rec[i][1]),RPV.jd(rec,i)) for i in by[FRAME]])
    need(D['coverage']['required']==len(rows),'actor sequence coverage count differs')
    for i in by[FRAME]:live_gate(m,rec,i,'scene-frame',RULES,['OPS-02'])
    videos={}
    for i in by[VV.MODE]:
        HA.require_read_scope(m,c.project,i,VV.WORKER,VV.MODE);live_gate(m,rec,i,'delivered',VV.RULES,['PVV-01'])
        z=rec[i][1];want={ids[k] for k in (PP.CANDIDATE,OPA.ALL,'motion')};need(want<=set(PC.selected(z)),'foreign exact verified visual clip scope')
        v=prop_clip_declaration(c.project,i);need(v['fps'] not in videos,'duplicate prop visual clip rate');videos[v['fps']]=PC.pin(z)
    wait(set(videos)=={24,48,60},'missing exact independently decoded visual-only clip at delivery rate')
    return dict(actor_sequence=PC.pin(q),frames=rows,visuals=videos,production_release=False)

def rendered_sources(c,m,rec,selected,guards,o):
    MA.active(RENDERED);need(o==declaration(RENDERED,o['id']),'foreign exact final scene output')
    source=complete_sources(c,m,rec,selected,guards)
    from render import ordinary_prop_visual_story_review as SR
    source['story_review']=SR.require_guard(c,m,rec,selected,guards,source)
    return source

VISUAL_AUTHORITY='CURRENT_INDEPENDENT_VISUAL_ONLY_SCENE_SOURCE_RECEIPT'
def visual_receipt(inputs,source,grant):
    """Pure typed visual-only receipt shape. Actual authority requires the
    current signed coordinator and independent live OPS03 gate, never this
    numerical constructor in isolation."""
    from render import ordinary_prop_actor_semantics as AS,ordinary_prop_visual_story_review as SR
    from film import ordinary_prop_visual_video as VV
    need(set(inputs)==COMMON and all(p['kind']==k for k,p in inputs.items()) and len({p['id'] for p in inputs.values()})==len(inputs),'foreign exact visual-only source role pins')
    need(source['actor_sequence']['kind']==AS.SEQUENCE and source['story_review']['kind']==SR.REVIEW and source['actor_sequence']['id']!=source['story_review']['id'] and source['production_release'] is False and PC.hx(grant),'exact distinct current independent actor/visual review guard pins required')
    clips={str(r):p for r,p in source['visuals'].items()};need(set(clips)=={'24','48','60'} and len({x['id'] for x in clips.values()})==3 and all(x['kind']==VV.MODE for x in clips.values()),'exact all-rate independently verified visual-only clips required')
    frames=source['frames'];need(frames and all(x['kind']==FRAME for x in frames) and len({x['id'] for x in frames})==len(frames),'exact unique independent actual scene frame proof required')
    return dict(format=RULES,kind=RENDERED,visual_profile='ordinary-prop',inputs=inputs,actor_sequence=source['actor_sequence'],story_review=source['story_review'],frame_proofs=frames,visuals=clips,source_grant_sha256=grant,authority=VISUAL_AUTHORITY,visual_only=True,audio_verified=False,final_decoded_master_verified=False,production_release=False)

def derive_rendered(c,m,rec,selected,guards,o):
    source=rendered_sources(c,m,rec,selected,guards,o);by=groups(rec,selected,RENDERED);need(m.source_ok(),'current actual source grant missing')
    return visual_receipt({k:PC.pin(rec[by[k][0]][1]) for k in sorted(COMMON)},source,PC.digest(m.d['source']))

def require_final(m,candidate_id,rendered_id,request_id):
    """Strict future mixed-master admission. Current complete visual-only
    source receipt is separately valid but no mixed final decoder route is
    enrolled for it. Called before any private media processing."""
    A=m.d['artifacts'];a=A[rendered_id];need(a['kind']==RENDERED and A[candidate_id]['kind']==PP.CANDIDATE and A[request_id]['kind']=='renderrequest','foreign explicit prop final roles')
    direct=set(PC.selected(a));need({candidate_id,request_id}<=direct,'prop final roles lack exact selected lineage')
    ids=[i for i in direct if A[i]['kind']==OPA.ALL];need(len(ids)==1,'exact complete prop evidence required');sequence_guard(m,a)
    from render import ordinary_prop_visual_story_review as SR
    SR.guard_id(m,a)
    from gateset import witness_rows
    need(not a.get('draft'),'draft prop scene proof')
    rows=witness_rows(m,rendered_id,a['version'],a['fp'],'scene-rendered',RULES)
    wait(rows and {r['rule'] for r in rows if r['verdict']=='PASS'}=={'OPS-03'} and all(r['verdict']=='PASS' for r in rows),'complete independent actor/scene/frame/semantic proof not available')
    # A complete independent visual scene is not proof of the exact mixed
    # audio/video master. Do not promote it as the legacy rendered contract.
    raise PC.Hold('visual-only proof cannot authorize final mixed master: separate exact final audio, mux/runtime and decoded master integration and release still held')

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True,'explicit signed private whole prop scene media scope required');MA.active(mode);MA.require(m,project,mode,declared)
    need(mode in MODES,'unsupported prop scene mode')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    if mode==RENDERED:d=derive_rendered(c,live,rec,selected,guards,declared)
    elif mode==ACQ:d=acquire_frame(c,live,rec,selected,guards,declared)
    else:
        from render.ordinary_prop_scene_media import frame_record
        d=frame_record(c,live,rec,selected,guards,declared)
    CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';need(len(raw)<=64*1024*1024,'bound private observer packet');W.atomic_output(p,{declared['path']:raw})
    CW.snapshot_same(live,c,rec,selected,guards);return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule={ACQ:'OPS-01',FRAME:'OPS-02',RENDERED:'OPS-03'}[mode]
    try:
        MA.active(mode);HA.require_read_scope(c.m,c.project,c.id,WORKER,mode);o=output_decl(c,c.id,mode)
        rec=PC.exact(c.m,c,c.id);d=RPV.jd(rec,c.id);selected=[i for i in PC.selected(a) if rec[i][1]['kind']!='code'];guards=PC.guarded(a)
        if mode==RENDERED:
            need(same(d,derive_rendered(c,c.m,rec,selected,guards,o)) and PC.exact(c.m,c,c.id)==rec,'actual exact visual-only scene proof changed')
            return [finding(c,rule,'PASS','actual complete independently reviewed visual-only scene, source/story/camera/composite and exact native clips; no mixed audio or final release approval')]
        if mode==ACQ:
            acquire_frame(c,c.m,rec,selected,guards,o,old=d)
            return [finding(c,rule,'PASS','actual independently acquired full flattened scene; no amodal or semantic approval')]
        from render.ordinary_prop_scene_media import frame_record
        need(same(d,frame_record(c,c.m,rec,selected,guards,o)),'actual full-scene mask evidence frame changed')
        return [finding(c,rule,'PASS','current independent all-part visible/amodal and source empty plate; final actor/scene/face/hand/lip temporal semantic review remains separate')]
    except Exception as e:return [finding(c,rule,'NEEDS REVIEW' if isinstance(e,PC.Hold) or 'authorized' in str(e) else 'FAIL',str(e))]

def finding(c,rule,v,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,unit='prop-scene',shot=a.get('shot') or 'all',frames=a.get('frames'),units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=str(msg)[:300],expected='distinct actual prop candidate plus exact independent whole actor/scene/prop evidence; no relabel or production release',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))

REGISTRY=[dict(id=r,family='ordinary-prop-scene',department='render',purpose=p,applies_to=['studio'],inputs=sorted(COMMON)+[ACQ,FRAME,RENDERED],unit='prop-scene',tolerance='exact independently captured current full actor/scene scope and actual prop source; no alias',tolerance_source='current authorized actual native scene, independent observer and all-rate final checks',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent complete actor/scene observer and current authorized media not enrolled',faults=['f_ordinary_prop_scene_bridge:test_omitted_duplicate_foreign_and_stale_frame','f_ordinary_prop_scene_bridge:test_prop_only_force_hold','f_ordinary_prop_scene_bridge:test_no_source_read','f_ordinary_prop_scene_bridge:test_explicit_mux_profile_no_alias']) for r,p in [('OPS-01','independent actual full flattened prop scene acquisition'),('OPS-02','exact one native frame with independent complete actor/scene proof'),('OPS-03','exact all-rate independently verified visual-only whole prop scene; mixed mux needs separate proof')]]
