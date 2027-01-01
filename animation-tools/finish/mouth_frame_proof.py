"""Current per-export-frame mouth landmark evidence, not an upstream art approval.

A speech draft is not a production parent. Replay the actual registered speech
inputs and approved directional component; bind the expected mouth geometry
to the actual native pose/camera and independently observed completed picture.
The held aggregate still needs ALL exposure intervals and audible source proof.
No automatic drawing, lip interpolation, or inferred hidden-mouth approval.
"""
from fractions import Fraction
import math
import numpy as np
from finish import speech_performance as SP, mouth_calibration as MC, production_cels as PC
from character import skeleton as SK
from grey3d.motion3_clock import MotionClock
from motion import worker as W
from narration import source_review as SR

KIND='speech-mouth-frame-proof'
RULES=KIND+'-3'
REVIEW='speech-mouth-raw-observation'
REVIEW_RULE=REVIEW+'-1'
MARKS=MC.MARKS
# Conservative engineering tolerance, not independently established accuracy.
MIN_WIDTH_PX=8.0
LANDMARK_TOL_PX=2.0
VIEW_TOL_DEG=3.0


def need(v,msg):
    if not v: raise ValueError(msg)


def hold(v,msg):
    if not v: raise PC.Hold(msg)


def clock(motion,frame):
    C=MotionClock.from_motion(motion);C.require_ticks(motion['samples'])
    rate=Fraction(*frame['fps']);need(rate in (24,48,60),'unsupported exact delivery fps')
    i=frame['i'];n=frame['frame'];need(type(i) is type(n) is int and n>=0 and C.export_step(int(rate))*n==i<C.terminal_i,'wrong native/render frame clock')
    t=Fraction(i)*48000/C.hz;d=Fraction(48000,rate)
    need(t.denominator==d.denominator==1,'nonintegral PCM sample window')
    return C,[int(t),int(t+d)]


def phone(speech,actor,shot,interval):
    hold(speech['treatment']['mode']=='diegetic_dialogue','narration cannot authorize actor lip movement')
    active=[]
    for event in speech['events']:
        if event['actor']!=actor or event['shot']!=shot:continue
        for p in event['phones']:
            lo,hi=p['samples'];a,b=max(lo,interval[0]),min(hi,interval[1])
            if a<b:active.append((event,p,[a,b]))
    hold(len(active)==1,'ambiguous, silent, or multiple native phone intervals: no arbitrary viseme')
    e,p,w=active[0]
    hold(w==interval and e['event'] in speech['tracks'],'sub-frame transition or missing observed native speaker track requires exposure review')
    return e,p


def held_phone_span(C,speech,event,p,draw,i):
    """The actual held raster is continuous, not just two equal endpoints.
    Even a source sub-tick viseme change or silent gap in the hold invalidates
    reuse; different phones with the same approved viseme may share it.
    """
    a=Fraction(draw)*48000/C.hz;b=Fraction(i)*48000/C.hz
    need(a.denominator==b.denominator==1,'fractional actual drawn PCM clock')
    cursor=int(a);end=int(b)
    for q in sorted(event['phones'],key=lambda z:z['samples'][0]):
        lo,hi=q['samples'];x,y=max(lo,int(a)),min(hi,end)
        if x>=y:continue
        hold(x==cursor and q['viseme']==p['viseme'],'held actual mouth crosses changed viseme, overlap, or silent source interval')
        cursor=y
    hold(cursor==end,'held actual mouth crosses unmeasured silent/source interval')
    rr={}
    for x in speech['tracks'][event['event']]:
        tick=x['i']
        if draw<=tick<=i:
            need(tick not in rr,'duplicate actual held speech tick');rr[tick]=x
    for tick in range(draw,i+1):
        x=rr.get(tick);hold(x is not None and x['actor']==event['actor'] and x['viseme']==p['viseme'] and x.get('phone') and x['phone']['viseme']==p['viseme'] and x['sample']==int(Fraction(tick)*48000/C.hz),'actual source phone/viseme tick missing or changed inside held mouth')


def actual_drawn(c,m,rec,role,frame,motion,actor):
    """Replay actual registered native candidate/raster ledger just as face/
    hand proof does. The physical frame tick is not its held paint tick.
    """
    from render import native_layer_provenance as NL
    A=m.d['artifacts'];parents=PC.selected(A[role['frame']]);need({role['motion'],role['camera']}<=set(parents),'foreign actual source frame')
    def one(k):
        z=[i for i in parents if A[i]['kind']==k];need(len(z)==1,'exact selected actual mouth frame source '+k+' required');return z[0]
    ci,pi,li=one('bloodshot-render-candidate'),one('picture-plan'),one('bloodshotlayers')
    need(frame['bound_to']['plan']==A[pi]['sha256'],'foreign actual mouth frame picture plan')
    try:scopes=NL.live_scope(c,m,rec,[ci,role['motion'],role['camera'],pi,li],rec[pi][0],rec[role['motion']][0],rec[role['camera']][0])
    except NL.Hold as e:raise PC.Hold(str(e)) from e
    clock(motion,frame);key=(str(Fraction(*frame['fps'])),frame['frame']);sc=scopes.get(key)
    need(sc is not None and sc['candidate_image']==frame['image'],'foreign actual candidate mouth image/native clock')
    NL.binding(sc,frame)
    draw=sc['drawn'].get(actor);need(type(draw) is int and 0<=draw<=frame['i'] and actor in motion['samples'][draw]['actors'],'missing/foreign actual held mouth drawing tick')
    return draw

def expected(plan,motion,camera,sk,cal,speech,frame,*,drawn_i=None,allow_partial=False,actor=None,identity=None):
    from finish import performance_exposure as PE,cel_on_record as CEL
    identity=identity or {};actor=cal['actor'] if actor is None else actor
    need(cal['actor']==CEL.asset_actor(actor,identity),'foreign adopted mouth calibration actor')
    C,interval=clock(motion,frame);i=frame['i']
    event,p=phone(speech,actor,frame['shot'],interval)
    rows=[r for r in speech['tracks'][event['event']] if r['i']==i]
    need(len(rows)==1 and rows[0]['actor']==actor and rows[0]['sample']==interval[0] and rows[0]['phone']==p and rows[0]['viseme']==p['viseme'],'exact actual sampled phone differs')
    need(cal['viseme']==p['viseme'],'wrong calibrated mouth shape for source phoneme')
    V,trans,per=PE.transitions(plan,C,actor);scene=plan['opening']
    for aid in V.order:
        if V.T[aid]['effect']*per>i:break
        scene=V.after[aid]
    state=PE._sample_state(scene['people'][actor],i,trans)
    hold(state['present'] and state['expression_role'] is not None and not state['transitions'],'unresolved expression/attention transition')
    need(cal['expression']==state['expression_role'],'wrong exact source expression')
    head=[x for x in frame['expected']['parts'] if x['actor']==actor and x['name']=='head' and x['side']=='C']
    hold(len(head)==1 and ((head[0]['state']=='visible' and not head[0].get('occluded_by')) or (allow_partial and head[0]['state']=='partial')),'head/mouth occlusion or visibility ambiguous')
    observed=[x for x in frame['observed']['parts'] if x['id']==head[0]['id']]
    hold(len(observed)==1 and observed[0].get('visible') is not None,'actual independent visible head observation missing')
    draw=i if drawn_i is None else drawn_i
    need(type(draw) is int and 0<=draw<=i,'foreign actual drawn native exposure')
    if draw!=i:
        held_phone_span(C,speech,event,p,draw,i)
        # Check intermediate semantic ticks as well; an A->B->A expression
        # cannot be hidden inside a single reused actual drawing.
        old_scene=plan['opening'];order=iter(V.order);aid=next(order,None)
        for tick in range(draw,i+1):
            while aid is not None and V.T[aid]['effect']*per<=tick:
                old_scene=V.after[aid];aid=next(order,None)
            old_state=PE._sample_state(old_scene['people'][actor],tick,trans)
            hold(old_state['present'] and old_state['expression_role']==state['expression_role'] and not old_state['transitions'],'held actual mouth artwork crosses a different source expression/transition')
    s=motion['samples'][draw];need(s['i']==draw and sk.character==cal['actor'] and actor in s['actors'],'foreign actor/native pose')
    pose=s['actors'][actor];j,axes=sk.fk_local(pose['root'],pose['local'],frames=True)
    need(np.allclose(j['head'],pose['joints']['head'],atol=SK.FK_TOL,rtol=0),'stored head position differs from canonical measured rig')
    cams=[r for r in camera['samples'][frame['shot']] if r['i']==i];need(len(cams)==1,'exact native camera missing')
    cam=cams[0];M=np.array(cam['matrix'],float);eye=np.array(cam['eye_m'],float)
    need(M.shape==(3,4) and np.isfinite(M).all() and np.array_equal(M,np.array(frame['projection']['matrix'],float)),'observed frame camera differs from exact native camera')
    direction=axes['head'].T@(eye-j['head']);need(np.isfinite(direction).all() and np.linalg.norm(direction)>0,'invalid head-local view')
    yaw=math.degrees(math.atan2(direction[0],direction[2]));pitch=math.degrees(math.atan2(direction[1],math.hypot(direction[0],direction[2])))
    yaw_err=abs((yaw-cal['view_yaw']+180)%360-180)
    hold(yaw_err<=VIEW_TOL_DEG and abs(pitch)<=VIEW_TOL_DEG,'directional calibration lacks exact current camera yaw/elevation; no mirrored or nearest-view substitution')
    w,h=frame['image']['width'],frame['image']['height'];marks={}
    need(set(cal['landmarks'])==set(MARKS),'missing calibrated mouth marks')
    for name in MARKS:
        q=M@np.r_[j['head']+axes['head']@np.array(cal['landmarks'][name]['head_local_m'],float),1.]
        hold(np.isfinite(q).all() and q[2]>0,'mouth behind/near camera')
        xy=q[:2]/q[2];hold(0<=xy[0]<w and 0<=xy[1]<h,'mouth outside camera')
        marks[name]=xy.tolist()
    width=float(np.linalg.norm(np.array(marks['left_corner'])-marks['right_corner']))
    hold(width>=MIN_WIDTH_PX,'mouth too small for calibrated pixel evidence')
    out=dict(actor=actor,event=event['event'],action=event['action'],source=event['source'],shot=frame['shot'],i=i,frame=frame['frame'],fps=frame['fps'],samples=interval,phone=p,expression=cal['expression'],view=cal['view'],component_role=cal['role'],head=head[0]['id'],pose_sha256=W.sha(W.canon(pose)),frame_image=frame['image'],visible_head=observed[0]['visible'],head_observation_sha256=W.sha(W.canon(observed[0])),expected_marks=marks,canvas=[w,h])
    if identity:out.update(asset_actor=identity[actor]['asset_actor'],actor_binding=identity[actor])
    if drawn_i is not None:out['drawn_i']=draw
    return out


def evidence(scope,obs,visible=None):
    """Independent review evidence on exact current picture, no generic waiver."""
    fields={'scope_sha256','source_image_sha256','head','actor','event','sample_interval','viseme','view','expression','observed_marks','verdict','observed'}
    need(type(obs) is dict and set(obs)==fields,'incomplete independent speech-mouth observation')
    need(obs['scope_sha256']==W.sha(W.canon(scope)) and obs['source_image_sha256']==scope['frame_image']['sha256'] and all(obs[k]==scope[k] for k in ('head','actor','event','view','expression')) and obs['sample_interval']==scope['samples'] and obs['viseme']==scope['phone']['viseme'],'foreign/stale observed mouth, actor, source image or exact PCM window')
    hold(obs['verdict']=='PASS' and isinstance(obs['observed'],str) and len(obs['observed'].strip())>=20,'uncertain or missing independent review of actual mouth identity/shape')
    need(set(obs['observed_marks'])==set(MARKS),'missing independent measured mouth landmarks')
    w,h=scope['canvas'];errors={}
    for name,v in obs['observed_marks'].items():
        need(type(v) is list and len(v)==2 and all(type(x) in (float,int) and math.isfinite(x) for x in v) and 0<=v[0]<w and 0<=v[1]<h,'nonfinite/out-of-frame independent landmark')
        if visible is not None:
            need(visible.shape==(h,w) and visible.dtype==np.bool_,'wrong independent visible-head mask')
            x,y=map(round,v);hold(0<=x<w and 0<=y<h and bool(visible[y,x]),'independent mouth mark not on actual visible head support')
        errors[name]=float(np.linalg.norm(np.array(v)-scope['expected_marks'][name]))
        need(errors[name]<=LANDMARK_TOL_PX,'independent observed mouth landmark differs from calibrated head projection')
    return errors

WORKER='finish/mouth_frame_proof.py'
ROLE={'plan-2':'plan','stage':'stage','motion':'motion','audio-intent':'intent','narration':'narration','camera':'camera','native-render-frame-observation':'frame',MC.KIND:'calibration','skeleton':'skeleton'}

def direct(m,ids):
    A=m.d['artifacts'];ids=[i for i in ids if A[i]['kind']!='code']
    need(len(ids)==len(set(ids))==len(ROLE) and {A[i]['kind'] for i in ids}==set(ROLE),'exact source, actual frame, and calibrated component selected roles required')
    need(all(not A[i]['draft'] for i in ids),'diagnostic artifacts cannot become production evidence')
    return {ROLE[A[i]['kind']]:i for i in ids}

def authorized(c,ids,*,declared=None):
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    from render import native_render_acquisition as NRA
    try:
        MA.active(KIND)
        if declared is None:declared=HA.require_read_scope(c.m,c.project,c.id,WORKER,KIND)
        else:MA.require(c.m,c.project,KIND,declared)
        HA.require_read_scope(c.m,c.project,ids['frame'],NRA.WORKER,NRA.FRAME)
    except (MA.Refused,HA.Hold) as e:raise PC.Hold('current exact private source/observed frame read authority absent') from e
    return declared

def registered(c,m,ids):
    """Current non-draft exact parents, not draft work records, no model access."""
    from finish import sound_master as SM
    from render import native_render_acquisition as NRA
    A=m.d['artifacts'];role=direct(m,ids);PC.approved(c,m,list(role.values()))
    def doc(k):
        i=role[k];return W.exact_json(SM.read(m.file(i),A[i]['sha256']),'current '+k)
    frame=doc('frame')
    need(frame['format']=='parts-2' and frame['observed']['source']=='observer','actual independently observed render frame required')
    need({role['motion'],role['camera']}<=set(PC.selected(A[role['frame']])) and frame['bound_to']['motion']==A[role['motion']]['sha256'] and frame['bound_to']['camera']==A[role['camera']]['sha256'],'foreign actual selected observed frame source')
    speech=SP.derive_registered(m,[role[k] for k in ('plan','stage','motion','intent','narration')])
    mdoc=doc('motion');cal=MC.registered(m,role['calibration'],project=c.project);sk=SK.Skeleton(doc('skeleton'))
    from finish import cel_on_record as CEL,adopted_performance as AP
    rec=PC.exact(m,c,role['frame']);identity=CEL.actor_scope(c,m,rec,role['motion'],mdoc);actor=AP.plan_actor(cal['actor'],identity,mdoc)
    ref=mdoc['skeletons'][actor]
    need(ref['sha256']==A[role['skeleton']]['sha256'] and frame['bound_to']['skeleton'][actor]==ref['sha256'] and role['skeleton'] in m._upstream(role['motion']),'foreign rig/actor for actual native mouth')
    if identity:need(identity[actor]['rig']==PC.pin(A[role['skeleton']]),'foreign exact adopted source rig for calibrated mouth')
    p=cal['inputs']['pack']['id'];pack=W.exact_json(SM.read(m.file(p),A[p]['sha256']),'approved mouth pack')
    need(p in m._upstream(role['frame']),'calibrated mouth is not from actual frame actor pack')
    AP.match_pack(m,rec,actor,identity,p,pack,mdoc,lambda j:W.exact_json(SM.read(m.file(j),A[j]['sha256']),'actual adopted mouth source'))
    draw=actual_drawn(c,m,rec,role,frame,mdoc,actor)
    z=expected(doc('plan'),mdoc,doc('camera'),sk,cal,speech,frame,drawn_i=draw,actor=actor,identity=identity)
    return dict(format=RULES,authority='EXACT_ACTUAL_FRAME_MOUTH_REVIEW_SCOPE_ONLY',inputs={k:SR.pin(m,i) for k,i in sorted(role.items())},scope=z,production_release=False)

def visible_head_mask(m,frame_id,scope):
    """Actual separately registered independent visible head mask, never renderer alpha."""
    from finish import sound_master as SM
    from render import native_render_assets as NA
    import cv2
    ref=scope['visible_head'];A=m.d['artifacts']
    ids=[i for i in PC.selected(A[frame_id]) if A[i]['kind']==NA.VISIBLE and A[i]['sha256']==ref['sha256']]
    need(len(ids)==1,'exact typed visible head mask is missing or ambiguous')
    i=ids[0];need(m.file(i).resolve()==NA.path_ref(m.root,ref['path'],ref['sha256']).resolve(),'foreign visible head mask path')
    raw=SM.read(m.file(i),A[i]['sha256']);px=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    w,h=scope['canvas'];need(px is not None and px.dtype==np.uint8 and px.shape==(h,w) and np.all((px==0)|(px==255)),'wrong actual binary visible head mask')
    return px==255

def raw_review(scope,verdict):
    """Raw independent measurement on the actual frame. No projected marks,
    calibrated role, requested phone, or expected-scope digest is sent to this
    reviewer as an acquisition input. Observation describes source image only.
    Current human reviewer signature is not an automatic/blind model receipt."""
    rows=verdict['evidence'];need(type(rows) is list,'wrong raw observation roster')
    hits=[]
    fields={'image_sha256','head','actor','shot','frame','i','fps','viseme','view','expression','landmarks','method','observed'}
    for r in rows:
        need(type(r) is dict and set(r)=={'rule','verdict','observed','observation'} and r['rule']==REVIEW,'wrong raw independent mouth observation')
        o=r['observation'];need(type(o) is dict and set(o)==fields and o['method']=='INDEPENDENT_PICTURE_LANDMARK_MEASUREMENT_WITHOUT_PREDICTED_MARKS','raw reviewer must measure actual picture, not submit computed expected marks')
        if o['actor']==scope['actor'] and o['head']==scope['head']:hits.append((r,o))
    hold(len(hits)==1,'missing/ambiguous raw independently observed mouth on actual frame')
    r,o=hits[0]
    need(o['image_sha256']==scope['frame_image']['sha256'] and all(o[k]==scope[k] for k in ('shot','frame','i','fps')),'raw observation belongs to different actual source frame')
    return dict(scope_sha256=W.sha(W.canon(scope)),source_image_sha256=o['image_sha256'],head=o['head'],actor=o['actor'],event=scope['event'],sample_interval=scope['samples'],viseme=o['viseme'],view=o['view'],expression=o['expression'],observed_marks=o['landmarks'],verdict=r['verdict'],observed=o['observed'])

def gate(c):
    from finish import performance_record as PR
    from world import state_gate as WG
    from studio.art_terminal_verifier import signed
    def row(rule,v,msg,kind='measured'):
        r=PR.row(c,rule,v,msg,kind);r['evidence'].update(checker=WORKER,checker_version=RULES);return r
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and not a['draft'],'exact current mouth frame record required')
        ids=PC.selected(a);role=direct(c.m,ids);decl=declaration(authorized(c,role))
        m,S=WG.snapshot(c);PC.approved(c,m,[*ids,*PC.guarded(a)]);want=registered(c,m,ids);need(WG.read(c.file)==want,'actual mouth frame source scope differs')
        hold(a.get('shot')==want['scope']['shot'] and a.get('frames')==[want['scope']['i'],want['scope']['i']+1] and decl['fps']==want['scope']['fps'][0],'wrong actual native frame artifact scope')
        out=[row('MOUTH-FRAME-01','PASS','exact independently derived source phone, calibrated projected mouth and actual rendered frame scope')]
        try:v=signed(m,m.d['artifacts'][role['frame']],REVIEW,REVIEW_RULE,'reviewer')
        except Exception as e:raise PC.Hold('current independent actual mouth picture reviewer signature missing') from e
        observation=raw_review(want['scope'],v)
        errors=evidence(want['scope'],observation,visible_head_mask(m,role['frame'],want['scope']))
        need(WG.snapshot(c)[1]==S,'mouth proof source changed')
        return out+[row('MOUTH-FRAME-02','PASS','independent observed mouth marks within engineering tolerance: '+str(errors))]
    except PC.Hold as e:return [row('MOUTH-FRAME-02','NEEDS REVIEW',e,'declared')]
    except (Exception,SystemExit) as e:return [row('MOUTH-FRAME-01','FAIL',e)]

def declaration(o):
    from studio import role_output as OR
    need(type(o) is dict and type(o.get('fps')) is int and o['fps'] in (24,48,60) and type(o.get('shot')) is str and bool(o['shot']) and isinstance(o.get('frames'),list) and len(o['frames'])==2 and all(type(v) is int for v in o['frames']) and 0<=o['frames'][0] and o['frames'][1]==o['frames'][0]+1,'exact native one-tick declaration required')
    need(OR.matches(o,dict(id=o['id'],kind=KIND,path=KIND+'.json',fps=o['fps'],shot=o['shot'],frames=o['frames'])),'wrong scoped record path')
    return o

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    """Derive unsigned exact review scope; never claim passed independent review."""
    from studio import media_authority as MA
    from finish import production_cel_worker as CW
    from render import native_render_acquisition as NRA,proof_on_record as RP
    need(mode==KIND and approved_media is True,'code-only hold')
    MA.active(KIND);d=declaration(declared);role=direct(m,selected)
    # The caller must establish current signed stage scope before selected_tree hashes private inputs.
    from types import SimpleNamespace
    authorized(SimpleNamespace(m=m,project=project,id=d['id']),role,declared=d)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    PC.approved(c,live,[*selected,*guards]);doc=registered(c,live,selected);z=doc['scope'];need(d['shot']==z['shot'] and d['frames']==[z['i'],z['i']+1] and d['fps']==z['fps'][0],'scope output declaration differs from actual picture')
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(KIND)
    q=NRA.MC.target(p,d);raw=RP.canonical(doc);NRA.MC.create_parent(p,q)
    with q.open('xb') as f:f.write(raw)
    NRA.MC.assert_only(p,q)
    return dict(format=RULES,mode=KIND,release=False,provider_authorized=False,selected=NRA.MC.selected_pins(rec,selected),guards=NRA.MC.selected_pins(rec,guards),output=dict(d,sha256=RP.sha(raw),bytes=len(raw)))

REGISTRY=[
 dict(id='MOUTH-FRAME-01',family='mouth-work',department='finishing',purpose='exact current actual frame and independent calibrated source phone/native pose scope',applies_to=['studio'],checker=WORKER+':gate',inputs=list(ROLE),unit='item',tolerance='exact registered actual held draw tick, all intermediate source phone/viseme/expressions, native sample identity, projection, conservative view and visibility',tolerance_source='source-aligned phones, calibrated geometry and actual independent rendered frame; engineering bounds',severity='blocking',controls=[],no_control_reason='actual independent rendered mouth/art media not acquired',faults=['f_mouth_frame_proof:test_phone_exact_interval_only','f_mouth_frame_proof:test_selected_current_no_draft','f_mouth_frame_proof:test_no_scope_before_original_or_byte_read','f_mouth_frame_proof:test_actual_held_candidate_selection_and_source_span_all_rates']),
 dict(id='MOUTH-FRAME-02',family='mouth-work',department='quality',purpose='exact actual independent per-frame mouth landmark and viseme observation',applies_to=['studio'],checker=WORKER+':gate',inputs=[KIND],unit='item',tolerance='2 px engineering landmark tolerance with visible independent head mask',tolerance_source='engineering threshold not a validated artistic accuracy guarantee',severity='blocking',controls=[],no_control_reason='actual independent rendered mouth/art media not acquired',faults=['f_mouth_frame_proof:test_wrong_phone_actor_frame_and_marks','f_mouth_frame_proof:test_independent_raw_packet_excludes_expected_fields'])
]
