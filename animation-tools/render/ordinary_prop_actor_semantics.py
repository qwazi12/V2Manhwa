"""Independent actual whole-prop actor semantics and sequence. Distinct
registered profile; no legacy parts-2 receipt or renderer mask relabel.
Reuses independent existing anatomy, face/hand and speech-mouth kernels.
Actual source/art/masks/observer and signed human review still mandatory."""
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
from collections import defaultdict
import numpy as np
from finish import production_cels as PC,production_cel_worker as CW,adopted_performance as AP,cel_on_record as CEL,face_hand_proof as FH,mouth_frame_proof as MF,mouth_coverage as MC,speech_performance as SP,mouth_calibration as CAL
from render import ordinary_prop_scene_bridge as B,ordinary_prop_scene_media as SM,ordinary_prop_proof as PP,ordinary_prop_amodal as OPA,raster_provenance as RPV,proof_on_record as RP
from motion import worker as W,preview_visual as PV
from studio import media_authority as MA
from assets import historical_character_archive as HA
from gates import body_topology as BT,rendered as RD
from plan import schema as PS
from grey3d.motion3_clock import MotionClock
FRAME='ordinary-prop-actor-frame-semantics';SEQUENCE='ordinary-prop-actor-sequence-semantics'
RULES='ordinary-prop-actor-semantics-7';WORKER='render/ordinary_prop_actor_semantics.py'
REVIEW='ordinary-prop-body-raw-observation';REVIEW_RULE=REVIEW+'-2'
MODES=(FRAME,SEQUENCE)
need=PC.need;wait=PC.wait
COMMON={PP.CANDIDATE,OPA.ALL,'plan-2','stage','motion','camera','picture-plan','audio-intent'}
OPTIONAL='narration'
MULTI={'asset-pack','skeleton',CAL.KIND}
def declaration(mode,id,clock=None):
    need(mode in MODES and PC.AD.ident(id),'foreign actor semantic declaration');o=dict(id=id,kind=mode,path=id+'/'+mode+'.json')
    if mode==FRAME:
        need(clock is not None and set(clock)=={'shot','frame','i','fps'} and type(clock['frame']) is type(clock['i']) is int and type(clock['fps'][0]) is int and clock['fps'] in ([24,1],[48,1],[60,1]) and clock['i']==clock['frame']*(240//clock['fps'][0]),'exact current native actor frame clock')
        o.update(fps=clock['fps'][0],shot=clock['shot'],frames=[clock['i'],clock['i']+1],frame=clock['frame'])
    return o

def grouped(rec,selected,mode):
    g={}
    for i in selected:
        if rec[i][1]['kind']!='code':g.setdefault(rec[i][1]['kind'],[]).append(i)
    if mode==FRAME:
        base=COMMON|{B.FRAME};need(base<=set(g)<=base|MULTI|{OPTIONAL} and all(len(g[k])==1 for k in base) and len(g.get('asset-pack',[]))==len(g.get('skeleton',[])),'exact actual frame/plan/camera/cast/source speech and calibration roles required')
    else:
        base=COMMON|{FRAME};need(base<=set(g)<=base|{OPTIONAL} and all(len(g[k])==1 for k in COMMON) and g[FRAME],'exact complete frame-semantic evidence roster')
    need(len(g.get(OPTIONAL,[]))<=1,'duplicate narration input')
    return g

def current_mask(m,rec,frame_id,d):
    """Future exact selected binary masks only. Legacy mask/PNG hash aliases
    cannot substitute for registered whole-prop scope."""
    MA.active(*MODES)
    from render import native_render_assets as NA
    import cv2
    a=rec[frame_id][1];parents=set(PC.selected(a));cache={}
    def mask(id,role):
        key=(id,role)
        if key in cache:return cache[key]
        ref=d[role].get(id)
        if ref is None:return None
        kind=SM.VISIBLE if role=='visible' else SM.AMODAL;i=ref['id']
        need(i in parents and ref==PC.pin(rec[i][1]) and rec[i][1]['kind']==kind,'foreign current independent actual part mask')
        p=rec[i][0];b=RPV.stable(rec,i,RP.MAX_PNG);v=d[role+'_refs'][id];need(v['sha256']==ref['sha256'] and p.resolve()==p and not p.is_symlink() and m.root in p.parents and v['path']==p.relative_to(m.root).as_posix(),'foreign exact actual mask path/hash')
        w,h=d['canvas'];need(b[:8]==b'\x89PNG\r\n\x1a\n' and int.from_bytes(b[16:20],'big')==w and int.from_bytes(b[20:24],'big')==h,'wrong actual independent part mask canvas')
        z=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED);need(z is not None and z.dtype==np.uint8 and z.shape==(h,w) and np.all((z==255)|(z==0)),'wrong actual binary mask');cache[key]=z==255;return cache[key]
    return mask

def projection_record(d,acq):
    """In-memory input adapter for measured kernels only. No parts-2 artifact
    created, no new receipt, and no expected marks substituted as observation."""
    need(d['format']==B.RULES and d['kind']==B.FRAME and d['candidate']==acq['candidate'] and d['prop_complete']==acq['prop_complete'] and d['clock']==acq['clock'] and d['image']==acq['image'] and d['pixels_sha256']==acq['pixels_sha256'] and d['expected']==acq['expected'] and d['bound_to']==acq['bound_to'],'foreign independent scene acquisition or frame')
    need(not acq['faults'] and not acq['unknown'],'unresolved actual independently observed source frame')
    parts=[]
    for k in sorted(set(d['visible'])|set(d['amodal'])):
        z=acq['associated'].get(k,{})
        marks={j:v['pixel'] for j,v in z.get('landmarks',{}).items() if v['state']=='visible'}
        parts.append(dict(id=k,visible=d['visible_refs'].get(k),amodal=d['amodal_refs'].get(k),landmarks=marks))
    return dict(**d['clock'],image=d['image'],bound_to=d['bound_to'],expected=d['expected'],projection=acq['projection'],observed=dict(parts=parts),source_profile='ordinary-prop-current-frame')

def whole_grip(contact,f,scope,req,complete):
    """Require actual same-source OPA hand/prop contact and native force
    before permitting existing BT to compare projected exact surface and
    local painted seam. Never use a generic prop-region or contact claim."""
    obj=contact['b'].get('object');lid='prop.'+str(obj)
    l=scope.get('nonactors',{}).get(lid)
    if l is None:return None # ordinary/optical legacy retains prior behavior
    need(l['kind']=='whole-prop' and contact['mode']=='grip','foreign whole-prop grip scope')
    units=[u for r in req['frames'] if r['clock']==dict(rate=scope['rate'],n=scope['n'],i=scope['i'],shot=scope['shot']) for u in r['props'] if u['logical']==lid]
    wait(len(units)==1,'missing exact actual current whole-prop source use')
    u=units[0];s=u['scope'];held=s['held_contact'];a=contact['a'];actor=a['actor'];side=a['part'][0]
    need(s['prop']==obj and contact['b']['surface'] in s['faces'] and held['mode']=='attached' and held['actor']==actor and held['hand']==a['part'] and held['contact']==contact['id'] and held['held_drawn_i']==scope['drawn'][actor] and held['hold'] is None,'wrong exact native whole-prop source contact, side or held pose')
    v=l['independent'];wait(v['scope_sha256']==u['scope_sha256'] and v['proof']['kind']==OPA.PROOF and v['acquisition']['kind']==OPA.ACQ,'unbound exact independently reviewed whole-prop contact')
    rows=[z for z in complete['units'] if z['clock']==dict(rate=scope['rate'],n=scope['n'],i=scope['i'],shot=scope['shot']) and z['logical']==lid]
    wait(len(rows)==1 and rows[0]['proof']==v['proof'] and rows[0]['scope_sha256']==u['scope_sha256'] and complete['force_proof'] and not complete['holds'],'independent per-use actual contact/force not current')
    force=[z for z in complete['force_coverage'] if (z['rate'],z['n'],z['prop'])==(scope['rate'],scope['n'],obj)]
    wait(len(force)==1 and force[0]['actor_force_owed'] is True,'actual held prop missing independent native force obligation')
    obs=v['answer']['contact'];need((obs['mode'],obs['actor'],obs['side'],obs['receiver'],obs['state'])==('attached',actor,side,None,'OBSERVED') and obs['contact_pixels']==v['measured']['contact_pixels'] and obs['contact_pixels'],'independent actual contact source or measured points differ')
    part=actor+'.'+a['part'];region=f.vis.get(part);wait(region is not None,'missing current independently observed visible contact hand')
    wait(PV.iou(PV.mask_runs(region),obs['other_runs'])>=.95,'current independent whole-scene contact hand differs from source-view grip observation')
    # Separate full-scene prop mask/actual color checked by frame media gate.
    wait(f.ordinary.get(lid,{}).get('verdict')=='PASS' and f.ordinary[lid].get('measured_colour') is True and lid in f.vis and lid in f.whole,'actual independently measured whole prop/source palette unavailable')
    return lid

def body_kernel(picture,motion,camera,frame,sc,mask,px,plate,rigs,nonactors,prop_contacts=None):
    """Adapt actual separately measured pixels/masks to the reusable joint
    attachment/seam numerical kernel without importing renderer labels."""
    P=RD.Plan(picture,motion,camera);i=frame['i'];M=P.camera(P.shot(i),i);rows=[];current={};coverage=[];shape=(P.h,P.w)
    f=SimpleNamespace(r=str(frame['fps'][0]),n=frame['frame'],i=i,shot=frame['shot'],d=frame,M=M,im=px,plate=plate,drawn={a:i0 for a,i0 in sc['drawn'].items() if i0 is not None},seen=True,G={},obs={x['id']:x for x in frame['observed']['parts']},vis={},whole={},ordinary=nonactors)
    for x in frame['observed']['parts']:
        k=x['id'];v=mask(k,'visible');a=mask(k,'amodal')
        if v is not None:f.vis[k]=v
        if a is not None:f.whole[k]=a
        if k in P.parts and P.actor[k]!='set':
            actor=P.actor[k];f.G[k]=P.geometry(k,M,P.S[f.drawn[actor]]['actors'][actor]['joints'])
    # BT.frame emits explicit hidden/out/unknown/visible logic, painted socket
    # support and independent raw anatomical landmark deviations.
    f.tick=lambda r,ent,judged=True:coverage.append(dict(rule=r,entity=ent,judged=judged))
    f.say=lambda r,v,fault,ent,msg,kind='measured':rows.append(dict(rule=r,verdict=v,fault=fault,entity=ent,observed=msg,kind=kind))
    s=SimpleNamespace(P=P,native_assets=dict(skeletons=rigs),none=defaultdict(list),optical=False)
    BT.frame(s,f,current,whole_prop_contact=prop_contacts)
    return dict(findings=rows,coverage=coverage,sockets={k:v[1] for k,v in current.items()},known_hidden_or_out=[dict(entity=k[2],state=k[4]) for k in sorted(s.none)],raw_picture_sha256=frame['image']['sha256'])

def body_observation(d,frame,scope,raw):
    """Separate actual group review against approved pack and actual observed
    regions. A renderer or numeric skeleton cannot certify visual identity."""
    need(type(raw) is dict and set(raw)=={'actor','asset_pack_sha256','image_sha256','clock','visible_parts','extra_parts','identity','method','observed'} and raw['actor']==scope['actor'] and raw['asset_pack_sha256']==scope['pack']['sha256'] and raw['image_sha256']==d['image']['sha256'] and raw['clock']==d['clock'],'foreign actual actor/body source review')
    wait(raw['identity']=='OBSERVED_MATCH' and raw['method']=='INDEPENDENT_ACTUAL_BODY_GROUP_NO_RENDERER_LABELS_OR_PROJECTED_MARKS' and isinstance(raw['observed'],str) and len(raw['observed'].strip())>=20,'actual separate body identity unresolved')
    need(raw['extra_parts']==[],'independently observed extra/detached body part')
    owed={x['id']:x for x in frame['expected']['parts'] if x['actor']==scope['actor'] and x['id'] in d['associated']}
    rows={}
    for x in raw['visible_parts']:
        need(type(x) is dict and set(x)=={'id','name','side','region','visible_pixels'} and x['id'] in owed and x['id'] not in rows,'duplicate/foreign independently observed visible body part')
        q=owed[x['id']];a=d['associated'][x['id']];need(x['name']==q['name'] and x['side']==q['side'] and x['region']==a['region'] and type(x['visible_pixels']) is int and x['visible_pixels']==PV.area(a['runs']),'wrong actual body identity, side, region or visible coverage');rows[x['id']]=x
    need(set(rows)==set(owed),'incomplete actual independently observed visible body group');return True

def speech_disposition(treatment,intent,has_narration):
    """Exact narrated vs wordless intent; source silence does not authorize
    lip movement or an invented audible track."""
    need(intent.get('format')=='audio-intent-1' and intent.get('narration') in ('spoken','wordless'),'missing exact source audio intent')
    mode=treatment['mode'];spoken=intent['narration']=='spoken'
    need(spoken==has_narration,'spoken source requires exact narration; wordless source forbids narration')
    if mode in ('narrator_only','diegetic_dialogue'):need(spoken,'spoken source speech treatment cannot use wordless intent')
    elif mode=='silent_source':need(not spoken,'silent source speech must be wordless')
    else:need(mode=='no_source_speech' and not treatment['events'],'source speech disposition absent or contradictory')
    return mode,spoken

def speech_source(m,roles,plan,intent):
    t=SP.treatment(plan,intent);mode,spoken=speech_disposition(t,intent,OPTIONAL in roles)
    if not spoken:
        # Source semantic obligations remain in the source reader and shot
        # gates. Silence never implies an audible speaker or lip proof.
        return dict(treatment=t,events=t['events'],tracks={},authority='WORDLESS_SOURCE_NO_AUDIBLE_OR_LIP_CLAIMS')
    if mode=='no_source_speech':
        p,proof,_=SP.reviewed_voice(m,roles['plan-2'],roles[OPTIONAL]);need(PC.same(p,plan) and not proof['witness']['review'].get('diegetic'),'actual reviewed spoken narration differs or includes unauthorized diegetic speech')
        return dict(treatment=t,events=[],tracks={},authority='APPROVED_NARRATION_NO_SOURCE_DIALOGUE_OR_LIP_CLAIMS')
    return SP.derive_registered(m,[roles[k] for k in ('plan-2','stage','motion','audio-intent',OPTIONAL)])

def assert_no_guard_narration(rec,guards,ids):
    need(not any(rec[i][1]['kind']==OPTIONAL and i!=ids.get(OPTIONAL) for i in guards),'guard-only or foreign narration cannot substitute for exact selected audio intent role')

def scope_frame(c,m,rec,selected,guards,o):
    MA.active(*MODES);g=grouped(rec,selected,FRAME);PC.approved(c,m,[*selected,*guards]);ids={k:g[k][0] for k in COMMON|{B.FRAME}|({OPTIONAL} if OPTIONAL in g else set())};assert_no_guard_narration(rec,guards,ids)
    fi=ids[B.FRAME];a=rec[fi][1];HA.require_read_scope(m,c.project,fi,B.WORKER,B.FRAME);B.live_gate(m,rec,fi,'scene-frame',B.RULES,['OPS-02'])
    d=RPV.jd(rec,fi);need(d['candidate']==PC.pin(rec[ids[PP.CANDIDATE]][1]) and d['prop_complete']==PC.pin(rec[ids[OPA.ALL]][1]) and not d['production_release'],'foreign actual frame candidate or prop force/amodal scope')
    need(o==declaration(FRAME,o['id'],d['clock']),'foreign exact semantic frame output clock')
    ai=d['acquisition']['id'];need(ai in PC.selected(a) and d['acquisition']==PC.pin(rec[ai][1]),'foreign actual independently isolated frame acquisition')
    acq=B.read_current(c,m,rec,ai);a2=rec[ai][1];j=B.scope(c,m,rec,[i for i in PC.selected(a2) if rec[i][1]['kind']!='code'],PC.guarded(a2),B.output_decl(c,ai,B.ACQ))
    sc=j['scope'];frame=projection_record(d,acq)
    read=lambda i:RPV.jd(rec,i)
    plan,stage,motion,camera,picture,intent=[read(ids[k]) for k in ('plan-2','stage','motion','camera','picture-plan','audio-intent')]
    need(stage['source']['plan_sha256']==plan['plan_sha256'] and motion['parents']['stage']==W.sha(W.canon(stage)) and ids['plan-2'] in m._upstream(ids['stage']) and ids['stage'] in m._upstream(ids['motion']),'detached actual source to motion')
    for k in ('motion','camera','picture-plan'):need(ids[k]==j['context']['ids'][k] and ids[k] in PC.selected(a),'foreign actual selected frame source '+k)
    identity=CEL.actor_scope(c,m,rec,ids['motion'],motion);packs=AP.pack_rows(m,rec,ids['motion'],motion,fi,g.get('asset-pack',[]),identity,read);skels=AP.rig_rows(m,rec,ids['motion'],motion,g.get('skeleton',[]),identity,read);need(set(skels)=={v['id'] for v in plan['characters']},'approved actual cast/rig roster differs from source')
    C,interval=MF.clock(motion,frame);i=frame['i'];cams=[v for v in camera['samples'][frame['shot']] if v['i']==i];need(len(cams)==1,'missing exact native frame camera')
    V=PS.View(plan);states=V.state_at(int(Fraction(i)*Fraction(*plan['fps'])/C.hz))['people'];mask=current_mask(m,rec,fi,d);actors=[]
    for actor,(sj,sk) in sorted(skels.items()):
        pj,pack=packs[actor];present=actor in motion['samples'][i]['actors'];need(present==states[actor]['present'],'source/native actor presence changed')
        if not present:continue
        draw=sc['drawn'][actor];need(type(draw) is int and 0<=draw<=i,'missing independent exact drawn source pose')
        z=FH.actor_scope(actor,sk,pack,motion['samples'][draw]['actors'][actor],cams[0],states[actor],frame,mask,identity=identity)
        z.update(drawn_i=draw,pack=PC.pin(rec[pj][1]),skeleton=PC.pin(rec[sj][1]));actors.append(z)
    FH.distinct_actor_fingertips(actors)
    from assets import attached_prop_binding as APB
    local,bindings=APB.current(c,m,rec,packs,identity,plan,ids['plan-2'],fi);prop_bindings=APB.check_frame(local,bindings,motion,i,states,{a:sk for a,(_,sk) in skels.items()})
    p=m.root/d['image']['path'];raw=RP.safe_bytes(p,RP.MAX_PNG);px=RP.decode_png(raw,d['canvas'],'frame');need(W.sha(raw)==d['image']['sha256'] and W.sha(px.tobytes())==d['pixels_sha256'],'actual final composed source changed')
    pi=d['plate']['id'];need(pi in PC.selected(a) and d['plate']==PC.pin(rec[pi][1]),'foreign actual independent empty plate')
    plate=RP.decode_png(RPV.stable(rec,pi,RP.MAX_PNG),d['canvas'],'frame')
    top=body_kernel(picture,motion,camera,frame,sc,mask,px,plate,{x:sk.data for x,(_,sk) in skels.items()},d['nonactor_proof'],prop_contacts=lambda contact,f:whole_grip(contact,f,sc,j['context']['req'],j['context']['prop_complete']))
    speech=speech_source(m,ids,plan,intent);actual={(frame['fps'][0],frame['frame']):dict(shot=frame['shot'],i=i,image_sha256=d['image']['sha256'])}
    # Exact PCM intersection: narrator-only never receives mouth proof.
    mode=speech['treatment']['mode'];mouths=[];used=set()
    if mode in ('narrator_only','no_source_speech','silent_source'):need(not speech['tracks'] and not g.get(CAL.KIND),'narrator/wordless/no source speech cannot authorize audible or diegetic lip claims')
    else:
        wait(mode=='diegetic_dialogue','unresolved source speech disposition')
        for e in speech['events']:
            if not any(max(interval[0],p['samples'][0])<min(interval[1],p['samples'][1]) for p in e['phones']):continue
            wait(e['shot']==frame['shot'],'source speech overlaps foreign exact picture shot')
            _,phone=MF.phone(speech,e['actor'],frame['shot'],interval);actor=e['actor'];need(actor in sc['drawn'],'actual speaking actor absent')
            choices=[]
            for k in g.get(CAL.KIND,[]):
                cal=CAL.registered(m,k,project=c.project)
                if cal['actor']==CEL.asset_actor(actor,identity) and cal['viseme']==phone['viseme']:choices.append((k,cal))
            wait(len(choices)==1,'exact single calibrated current source viseme/directional component missing or ambiguous')
            k,cal=choices[0];need(cal['inputs']['pack']['id']==packs[actor][0],'foreign approved actor mouth component pack');used.add(k)
            z=MF.expected(plan,motion,camera,skels[actor][1],cal,speech,frame,drawn_i=sc['drawn'][actor],actor=actor,identity=identity)
            mouths.append(dict(calibration=PC.pin(rec[k][1]),scope=z))
        need(used==set(g.get(CAL.KIND,[])),'unused/foreign actual mouth calibration')
    doc=dict(format=RULES,kind=FRAME,inputs={k:PC.pin(rec[v][1]) for k,v in ids.items()},clock=d['clock'],image=d['image'],candidate=d['candidate'],prop_complete=d['prop_complete'],actors=actors,attached_prop_bindings=prop_bindings,body=top,mouths=mouths,speech_mode=mode,authority='ACTUAL_CURRENT_ACTOR_SEMANTIC_REVIEW_SCOPE_NOT_RELEASE',production_release=False)
    return doc,mask,frame,acq

def review_frame(m,fi,doc,mask,frame,acq):
    """Actual enrolled independent signed reviewer evidence on exact current
    artifact. No numeric source expectation is promoted as visual PASS."""
    for r in doc['body']['findings']:
        if r['verdict']=='FAIL':raise ValueError('actual decoded body attachment failure: '+r['entity']+': '+r['observed'])
        wait(r['verdict']=='PASS','actual body/prop contact or visibility unresolved: '+r['entity']+': '+r['observed'])
    from studio.art_terminal_verifier import signed
    # Visibility obligation is derived from exact source+camera projection, not
    # the observer's returned list. Missing associations cannot shrink scope.
    actors={z['actor']:z for z in doc['actors']};parts=[p for p in frame['expected']['parts'] if p['actor']!='set']
    need(len(actors)==len(doc['actors']) and len({p['id'] for p in parts})==len(parts) and all(p['actor'] in actors for p in parts),'foreign or duplicate source actor projection')
    wait(not acq.get('unknown') and not acq.get('faults'),'actual source scene acquisition is incomplete')
    visible=[p for p in parts if p.get('state') in ('visible','partial')]
    wait(all(p.get('state') in ('visible','partial','occluded','out','absent') for p in parts),'source actor visibility unresolved')
    wait(all(p['id'] in acq['associated'] for p in visible),'expected visible actor part missing independent association')
    owed={k:actors[k] for k in {p['actor'] for p in visible}}
    if owed:
        try:v=signed(m,m.d['artifacts'][fi],REVIEW,REVIEW_RULE,'reviewer')
        except Exception as e:raise PC.Hold('independent actual whole body/side/source identity observation missing') from e
        rows={}
        for r in v['evidence']:
            need(set(r)=={'rule','verdict','observed','measurement'} and r['rule']==REVIEW and r['verdict']=='PASS','invalid independent whole-body reviewer finding')
            x=r['measurement'];need(x['actor'] in owed and x['actor'] not in rows,'foreign/multiple actor body review');body_observation(acq,frame,owed[x['actor']],x);rows[x['actor']]=x
        wait(set(rows)==set(owed),'current visible actor whole-body review incomplete')
    # FHP reuses actual source groups and same actor's independently observed
    # head/hand landmarks; partial visibility does not infer five digits.
    doc['attachment_measurements']=FH.raw_review(m,fi,doc,mask,capture=True)
    if doc['mouths']:
        try:v=signed(m,m.d['artifacts'][fi],MF.REVIEW,MF.REVIEW_RULE,'reviewer')
        except Exception as e:raise PC.Hold('independent actual visible mouth measurement missing') from e
        for z in doc['mouths']:
            scope=z['scope'];MF.evidence(scope,MF.raw_review(scope,v),mask(scope['head'],'visible'))
    return True

def sequence_data(motion,candidate,candidate_pin,prop_pin,rows,speech,*,attachments=False):
    """Pure exact all-rate coverage and seam residual temporal continuity.
    Inert fixture calls never convey production approval."""
    C=MotionClock.from_motion(motion);C.require_ticks(motion['samples']);need(set(candidate['rates'])=={'24','48','60'},'all three exact candidate rates required')
    actual={}
    for r in (24,48,60):
        q=candidate['rates'][str(r)];ticks=list(C.full_export(r));need(len(q)==len(ticks),'candidate frame count differs')
        for n,(i,z) in enumerate(zip(ticks,q)):
            need((z['n'],z['i'])==(n,i) and type(z['shot']) is str,'foreign current candidate native clock');actual[r,n]=z
    seen={};mouths=[]
    for pin,d in rows:
        need(pin['kind']==FRAME and d['format']==RULES and d['kind']==FRAME and d['candidate']==candidate_pin and d['prop_complete']==prop_pin and d['production_release'] is False,'foreign/mixed actual actor semantic frame')
        q=d['clock'];k=q['fps'][0],q['frame'];need(q['fps']==[k[0],1] and k in actual and k not in seen,'duplicate/foreign semantic native frame')
        z=actual[k];need(q['i']==z['i'] and q['shot']==z['shot'] and d['image']['sha256']==z['image_sha256'],'actual actor semantic source picture changed')
        cast=[x['actor'] for x in d['actors']];need(len(cast)==len(set(cast)) and set(cast)==set(motion['samples'][q['i']]['actors']),'actual semantic frame cast omitted or substituted')
        need(d['body']['raw_picture_sha256']==z['image_sha256'] and d['speech_mode']==speech['treatment']['mode'],'source pixels or actual audio disposition differ from frame measurement')
        for f in d['body']['findings']:
            if f['verdict']=='FAIL':raise ValueError('actual actor body topology failed')
            wait(f['verdict']=='PASS','unresolved actual actor body topology')
        for x in d['mouths']:mouths.append(dict(scope=x['scope'],pin=pin))
        seen[k]=(pin,d)
    wait(set(seen)==set(actual),'missing all-rate independently reviewed actor frame scope')
    prior={};checked=0
    for k,(_,d) in sorted(seen.items()):
        q=d['clock'];key=k[0],q['shot'];last=prior.get(key);now={}
        for ent,v in d['body']['sockets'].items():
            need(v['state']=='visible' and len(v['residual'])==2 and type(v['radius']) in (int,float) and v['radius']>0 and all(np.isfinite(v['residual'])),'invalid actual local seam scope')
            v=dict(v)
            if last and last[0]+1==k[1] and ent in last[1]:
                old=last[1][ent];t=BT.temporal(old,v,before=last[0],after=k[1]);wait(t is not None and not t['fault'] and not t['drift_fault'],'actual independently measured socket residual discontinuity/drift across same-shot adjacent frames: '+ent);checked+=1
                v['baseline']=old.get('baseline',old['residual']);v['baseline_radius']=old.get('baseline_radius',old['radius'])
            now[ent]=v
        prior[key]=(k[1],now)
    if speech['treatment']['mode']=='silent_source':
        need(not speech['tracks'] and not mouths,'silent source cannot claim audible/visible-speaking mouth proof')
        m=dict(mode='silent_source',required=0,covered=0,proofs=[],holds=[],authority='EXPLICIT_SILENT_SOURCE_NO_LIP_OR_AUDIO_CLAIMS_NOT_STORY_OR_SOUND_APPROVAL')
    else:m=MC.coverage(speech,motion,candidate,mouths,rates=[24,48,60])
    result=dict(frames=[seen[k][0] for k in sorted(seen)],required=len(actual),comparable_socket_transitions=checked,speech=m,authority='EXACT_CURRENT_ACTOR_BODY_FACE_HAND_AND_SOURCE_MOUTH_SEQUENCE_SCOPE_ONLY_NO_WHOLE_FILM_RELEASE')
    if attachments:
        from finish import final_attachment_evidence as FA
        from finish import final_feature_temporal as FT
        records=[d['attachment_measurements'] for _,d in seen.values()];result['attachments']=FA.temporal(records);result['held_face_hand']=FT.temporal(records)
    return result

def derive_sequence(c,m,rec,selected,guards):
    MA.active(SEQUENCE);g=grouped(rec,selected,SEQUENCE);PC.approved(c,m,[*selected,*guards]);ids={k:g[k][0] for k in COMMON|({OPTIONAL} if OPTIONAL in g else set())};assert_no_guard_narration(rec,guards,ids);rows=[]
    for i in g[FRAME]:
        a=rec[i][1];HA.require_read_scope(m,c.project,i,WORKER,FRAME);B.live_gate(m,rec,i,'actor-frame-semantics',RULES,['OPAS-01'])
        d=RPV.jd(rec,i);need(set(d['inputs'])==set(ids)|{B.FRAME} and all(d['inputs'][k]==PC.pin(rec[j][1]) for k,j in ids.items()),'foreign current sequence source or narration role')
        FH.check_attachment_packet(m,d['inputs'][B.FRAME]['id'],d);rows.append((PC.pin(a),d))
    candidate,motion,plan,intent=[RPV.jd(rec,ids[k]) for k in (PP.CANDIDATE,'motion','plan-2','audio-intent')]
    s=speech_source(m,ids,plan,intent)
    z=sequence_data(motion,candidate,PC.pin(rec[ids[PP.CANDIDATE]][1]),PC.pin(rec[ids[OPA.ALL]][1]),rows,s,attachments=True)
    return dict(format=RULES,kind=SEQUENCE,inputs={k:PC.pin(rec[v][1]) for k,v in ids.items()},coverage=z,production_release=False)

def declared_for(c,m,i,mode):
    o=HA.require_read_scope(m,c.project,i,WORKER,mode);need(mode in MODES and o['kind']==mode,'wrong exact signed actor semantics stage');return o

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True and mode in MODES,'explicit signed actual frame semantic media read scope required');MA.active(mode);MA.require(m,project,mode,declared)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    if mode==FRAME:
        doc,mask,*_=scope_frame(c,live,rec,selected,guards,declared);doc['attachment_measurements']=FH.raw_review(live,doc['inputs'][B.FRAME]['id'],doc,mask,capture=True)
    else:need(declared==declaration(mode,declared['id']),'wrong exact sequence output');doc=derive_sequence(c,live,rec,selected,guards)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);raw=W.canon(doc)+b'\n';W.atomic_output(p,{declared['path']:raw})
    CW.snapshot_same(live,c,rec,selected,guards);need(W.sha((p/declared['path']).read_bytes())==W.sha(raw),'actor semantic output changed')
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='OPAS-01' if mode==FRAME else 'OPAS-02'
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='actor-semantics',units=[c.id] if v=='PASS' else [],missing=[c.id] if v!='PASS' else [],observed=str(msg)[:280],expected='actual independent decoded anatomy/contact/side/identity, face and hand reviewer and exact source-speaking mouth measurements; no picture/whole-film release inferred',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        MA.active(mode);o=declared_for(c,c.m,c.id,mode);full=PC.exact(c.m,c,c.id);rec={i:r for i,r in full.items() if i!=c.id}
        selected=PC.selected(a);guards=PC.guarded(a)
        if mode==FRAME:
            d,mask,f,acq=scope_frame(c,c.m,rec,selected,guards,o);review_frame(c.m,d['inputs'][B.FRAME]['id'],d,mask,f,acq)
        else:need(o==declaration(mode,o['id']),'wrong exact actor sequence declaration');d=derive_sequence(c,c.m,rec,selected,guards)
        need(not a['draft'] and PC.same(RPV.jd(full,c.id),d) and PC.exact(c.m,c,c.id)==full,'actual current independent actor scope changed')
        return row('PASS','exact current independently reviewed actor frame/sequence evidence only; full film remains separately held')
    except (PC.Hold,HA.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)

REGISTRY=[dict(id=r,family='ordinary-prop-actor-semantics',department='render',purpose=p,applies_to=['studio'],inputs=[FRAME,SEQUENCE],unit='actor-semantics',tolerance='exact current decoded independently reviewed anatomy, identity and source-speaking obligations',tolerance_source='source, approved rig, independent observation, native clock and signed review',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='real independent reviewer enrollment and authorized source media not available',faults=['f_ordinary_prop_actor_semantics:test_actual_body_raw_side_identity_and_extra_limbs','f_ordinary_prop_actor_semantics:test_detached_body_and_wrong_face_eye_hand_side','f_ordinary_prop_actor_semantics:test_exact_actor_sequence_guard','f_ordinary_prop_actor_semantics:test_no_actual_review_and_no_private_read']) for r,p in [('OPAS-01','actual independent per-frame actor shape and source semantics'),('OPAS-02','complete current multi-rate frame actor semantic sequence')]]
