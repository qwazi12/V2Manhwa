"""Independent composed-frame face/whole-hand anatomical evidence.

Uses current independently observed parts-2 landmark/mask evidence and the
approved actor rig/pack. Raw group/eye/identity observations are signed against
the actual picture frame, not computed expected marks or renderer labels.
Hidden is distinct from unknown; only a fully visible hand owes a count of 5.
No image/render/model acquisition or implicit physical pupil calibration.
"""
import math
import numpy as np
from fractions import Fraction
from finish import production_cels as PC,mouth_frame_proof as MF,sound_master as SM
from character import skeleton as SK,sheet as SH
from grey3d.motion3_clock import MotionClock
from motion import worker as W
from narration import source_review as SR
KIND='face-hand-frame-proof';RULES=KIND+'-11';WORKER='finish/face_hand_proof.py'
REVIEW='face-hand-raw-observation';REVIEW_RULE=REVIEW+'-3'
BASE={'plan-2':'plan','stage':'stage','motion':'motion','camera':'camera','picture-plan':'picture','native-render-frame-observation':'frame'}
need=MF.need;hold=MF.hold
STATES=('visible','partial','occluded','out')

def px(M,p,w,h):
    q=M@np.r_[p,1.]
    need(q.shape==(3,) and np.isfinite(q).all(),'invalid canonical joint projection')
    if q[2]<=.05:return None
    a=q[:2]/q[2]
    return a if 0<=a[0]<w and 0<=a[1]<h else None

def inside(mask,xy,r=1):
    if mask is None or xy is None:return False
    x,y=map(round,xy);h,w=mask.shape
    if not (0<=x<w and 0<=y<h):return False
    return bool(mask[max(0,y-r):min(h,y+r+1),max(0,x-r):min(w,x+r+1)].any())

def part_joints(part,exp,obs,M,J,canvas,mask):
    """One actual canonical bone segment, expected joint from approved rig,
    independently measured actual landmark or explicitly corroborated hidden."""
    from gates.rendered import landmark_limit
    w,h=canvas;state=exp['state'];need(state in STATES,'unclassified actual part visibility')
    if state=='out':
        need(obs is None or not obs.get('visible'),'out-of-frame part unexpectedly observed visible')
        return dict(state='out',visible={},hidden={k:'out-of-frame' for k in part['bone']})
    hold(obs is not None and obs.get('amodal') is not None,'independent exact silhouette/occlusion evidence missing')
    visible=mask(part['id'],'visible');whole=mask(part['id'],'amodal')
    hold(whole is not None,'independent amodal evidence missing')
    if state=='occluded':need(visible is None or not visible.any(),'known occluded part has unexpected visible pixels')
    else:hold(visible is not None and visible.any(),'visible part independently measured support missing')
    marks=obs.get('landmarks',{});need(type(marks) is dict and set(marks)<=set(part['bone']),'foreign independent part joint')
    good={};hidden={}
    for k in part['bone']:
        a=px(M,J[k],w,h)
        if k in marks:
            v=marks[k];need(type(v) is list and len(v)==2 and all(type(x) in (int,float) and math.isfinite(x) for x in v),'invalid independent observed joint coordinate')
            hold(a is not None and inside(visible,v),'actual marked joint has no independently visible part support')
            need(np.linalg.norm(np.array(v)-a)<=landmark_limit(k,h),'actual independent joint deviates from exact canonical drawn pose')
            good[k]=v;continue
        if a is None:
            hidden[k]='out-of-frustum';continue
        if inside(visible,a):raise ValueError('visible canonical joint missing independent observed landmark')
        if state in ('partial','occluded') and inside(whole,a) and any(inside(mask(x,'visible'),a) for x in exp.get('occluded_by',[])):
            hidden[k]='independent-occluder-covers-projected-site';continue
        hold(False,'joint visibility unresolved: no actual independent visible landmark or corroborated occlusion')
    return dict(state=state,visible=good,hidden=hidden)

def group_joints(parts,measure,canvas):
    from gates.rendered import landmark_limit
    visible={};hidden={}
    for p in parts:
        r=measure[p['id']]
        for j,v in r['visible'].items():visible.setdefault(j,[]).append(v)
        for j,why in r['hidden'].items():hidden.setdefault(j,[]).append(why)
    joins=[]
    for j,v in visible.items():
        if len(v)>1:
            need(max(np.linalg.norm(np.array(a)-b) for a in v for b in v)<=landmark_limit(j,canvas[1]),'independent adjacent visible joint marks diverge')
            joins.append(j)
    return dict(visible={j:v[0] for j,v in visible.items()},hidden={j:v for j,v in hidden.items() if j not in visible},visible_joins=sorted(joins))

def hand_direction(side,observed,expected):
    """Compare independent measured side ordering with actual canonical pose
    projection. Merely finding an approved reference for the observed palm
    or back does not establish that this is the side the source pose shows.
    Near-edge views are not strong enough to authorize either direction.
    """
    keys=[side+x for x in ('wrist','index1','little1')]
    def face(m,what):
        hold(all(k in m and m[k] is not None for k in keys),what+' hand orientation lacks three in-frame canonical points')
        a,b,c=(np.asarray(m[k],float) for k in keys);need(all(q.shape==(2,) and np.isfinite(q).all() for q in (a,b,c)),what+' invalid hand direction coordinates')
        u,v=b-a,c-a;area=abs(float(u[0]*v[1]-u[1]*v[0]));long=max(np.linalg.norm(u),np.linalg.norm(v),np.linalg.norm(c-b))
        # Twice the area divided by the longest side is the smallest
        # triangle altitude, a scale-independent edge-on ambiguity check.
        hold(long>0 and area/long>=2.,what+' palm/back orientation is edge-on or too small to distinguish')
        return SH.hand_turn(side,a,b,c)
    want=face(expected,'canonical projected');have=face(observed,'independent actual')
    need(have==want,'independently observed palm/back direction reverses the current canonical source hand projection')
    return have

def fingertip_identity(side,marks,projected,actor,mask=None):
    """Independently visible digit tips must remain distinct source sites.
    Separate role labels or marks inside each other's one-pixel tolerance
    do not establish independent anatomical ownership. Truly unresolved
    overlapping/edge-on projection is held, never counted as two tips.
    """
    tips=[side+d+'4' for d in SK.FINGERS if side+d+'4' in marks]
    for k in tips:
        hold(projected.get(k) is not None,'visible digit tip lacks exact in-frame source projection')
        if mask is not None:hold(inside(mask(actor+'.'+k[:-1]+'3','visible'),marks[k],0),'visible digit tip lacks exact independently observed terminal digit pixel')
    for j,a in enumerate(tips):
        for b in tips[j+1:]:
            e=np.asarray(projected[a],float)-projected[b];v=np.asarray(marks[a],float)-marks[b]
            nd=float(np.linalg.norm(e));nv=float(np.linalg.norm(v))
            hold(nd>=2.,'canonical digit tip separation too small or overlapped for independent identity')
            need(nv>0.,'duplicate independently observed digit tip on distinguishable canonical source sites')
            hold(nv>=2.,'actual digit tip separation too small for independent identity')
            need(float(e@v)>0.,'independently observed digit tip identity reverses distinguishable canonical source sites')

def distinct_actor_fingertips(scopes):
    """No two visible finger tips across actors or sides can own the same
    rounded actual image pixel, regardless of their independent role names.
    Occluded fingertips are absent from marks; ambiguous crossings HOLD.
    """
    seen={}
    for z in scopes:
        for h in z['hands']:
            for k,p in h['joints']['visible'].items():
                if k not in {h['side']+d+'4' for d in SK.FINGERS}:continue
                point=tuple(round(x) for x in p);who=(z['actor'],k)
                hold(point not in seen or seen[point]==who,'duplicate visible fingertip pixel across independently named actors/hands; crossing identity unresolved')
                seen[point]=who

def hand_scope(actor,side,parts,measure,pack,canvas,mask=None,*,projected):
    body=[p for p in parts if p['name'] in (side+'forearm',side+'hand') or any(p['name'].startswith(side+d) for d in SK.FINGERS)]
    H=[p for p in body if p['name']!=side+'forearm'];need(len(H)==16 and {p['name'] for p in H}=={side+'hand'}|{side+d+str(k) for d in SK.FINGERS for k in (1,2,3)},'incomplete canonical hand segment roster')
    group=group_joints(body,measure,canvas);states={p['name']:measure[p['id']]['state'] for p in H}
    shown=any(measure[p['id']]['state'] in ('visible','partial') for p in H)
    known=[]
    for d in SK.FINGERS:
        ds=[measure[actor+'.'+side+d+str(k)] for k in (1,2,3)]
        if any(x['state'] in ('visible','partial') for x in ds):known.append(d)
    # Finger roots attach to the palm interior, not a shared bone endpoint.
    # An approved skeleton may place those endpoints correctly while the
    # actual painted digit floats. Require actual local rendered seam support
    # plus separate raw observer attachment wherever base and palm are seen.
    if states[side+'hand'] in ('visible','partial'):
        for d in SK.FINGERS:
            k=side+d+'1'
            if k not in group['visible']:continue
            if mask is not None:
                PM=mask(actor+'.'+side+'hand','visible')
                hold(PM is not None,'actual independent visible palm support missing')
                need(inside(PM,group['visible'][k],max(2,round(.002*canvas[1]))),'actual visible finger root detached from measured palm')
            group['visible_joins'].append(k+'->'+side+'hand')
        group['visible_joins'].sort()
    fingertip_identity(side,group['visible'],projected,actor,mask)
    full=all(s=='visible' for s in states.values()) and all(side+d+'4' in group['visible'] for d in SK.FINGERS)
    if shown:
        marks=group['visible'];j=[side+x for x in ('wrist','index1','little1')]
        if not all(k in marks for k in j):
            hold(all(k in marks or k in group['hidden'] for k in j),'hand orientation visibility unresolved')
            face='not-measurable-known-occlusion';ref=None
            return dict(side=side,visible=shown,fully_visible=full,visible_digits=known,hidden_digits=[d for d in SK.FINGERS if d not in known],count_required=5 if full else None,source_face=face,source_ref=ref,joints=group)
        face=hand_direction(side,marks,projected)
        refs=[x for x in pack['source_views']['hands'] if x['side']==side and x['face']==face]
        hold(len(refs)==1,'exact independent source hand direction ambiguous/missing')
        ref=refs[0];need(set(SH.HAND_MARKS)<=set(ref['landmarks']),'source hand calibration missing all five bases/tips')
    else:face=None;ref=None
    return dict(side=side,visible=shown,fully_visible=full,visible_digits=known,hidden_digits=[d for d in SK.FINGERS if d not in known],count_required=5 if full else None,source_face=face,source_ref=ref,joints=group)

def eye_axis(head_local,cam):
    """Projected *anatomical* left tangent of the actual canonical head.
    This is a side-order basis, not estimated eye landmarks or gaze.
    Use exact source-approved head patch/radius and current camera including
    roll and perspective, never the screen horizontal as anatomical left.
    """
    R=np.asarray(head_local['axes'],float);o=np.asarray(head_local['origin'],float);c=np.asarray(head_local['front_center'],float);r=head_local['radius'];M=np.asarray(cam['matrix'],float)
    need(R.shape==(3,3) and M.shape==(3,4) and o.shape==c.shape==(3,) and np.isfinite(R).all() and np.isfinite(M).all() and np.isfinite(o).all() and np.isfinite(c).all() and type(r) in (float,int) and r>0 and math.isfinite(r),'invalid canonical head orientation source')
    # Canonical skeleton positive local X is anatomical left. Tangent
    # points need only have finite depth, not be visible in a cropped view.
    Q=[M@np.r_[o+R@(c+np.array([k*r,0.,0.])),1.] for k in (-1,1)]
    if any(not np.isfinite(q).all() or q[2]<=.05 for q in Q):return None
    v=Q[1][:2]/Q[1][2]-Q[0][:2]/Q[0][2]
    if np.linalg.norm(v)<2.:return None
    return v.tolist()

def eye_order(marks,axis):
    """Reject mirrored actual eye ordering; near-edge or highly skewed
    positions need independently calibrated face evidence, not guessed eyes.
    """
    need(set(marks)=={'L','R'},'two independently observed eyes required for anatomical ordering')
    hold(axis is not None,'head anatomical left projection unresolved for actual eye pair')
    a=np.asarray(axis,float);v=np.asarray(marks['L'],float)-marks['R'];n=float(np.linalg.norm(a));d=float(np.linalg.norm(v))
    need(a.shape==(2,) and np.isfinite(a).all() and n>=2. and v.shape==(2,) and np.isfinite(v).all(),'invalid projected head orientation or independent eye pair')
    along=float(v@a/n)
    hold(abs(along)>=2.,'actual eye pair has unresolved separation along anatomical direction')
    need(along>0.,'actual independent eye sides reversed along projected anatomical head axis')
    hold(along>=.5*d,'actual eye pair is severely skewed against anatomical direction')

def face_scope(actor,parts,measure,pack,canvas,head_local,cam,state):
    from finish import performance_exposure as PE
    H=[p for p in parts if p['name'] in ('head','neck')];need({x['name'] for x in H}=={'head','neck'},'canonical head/neck attachments missing')
    groups=group_joints(H,measure,canvas);s=measure[actor+'.head']['state']
    if s in ('occluded','out'):
        return dict(visible=False,visibility=s,joints=groups)
    # Angle derived from actual independently replayed drawn head, not a guessed
    # face/eye pose. Source directional reference has to be explicitly approved.
    d=head_local['axes'].T@(np.array(cam['eye_m'],float)-head_local['origin']);need(np.isfinite(d).all() and np.linalg.norm(d)>0,'invalid head-local view')
    yaw=math.degrees(math.atan2(d[0],d[2]));pitch=math.degrees(math.atan2(d[1],math.hypot(d[0],d[2])))
    refs=pack['source_views'];views=[(v,z) for v,z in refs['turnarounds'].items() if abs((yaw-z['yaw']+180)%360-180)<=MF.VIEW_TOL_DEG]
    hold(len(views)==1 and abs(pitch)<=MF.VIEW_TOL_DEG,'no exact independently approved directional head view for current projection')
    v,ref=views[0];expr=PE.expression_role(state['expression']);eye='eyes-'+state['eyes']
    hold(expr in refs['expressions'] and eye in refs['expressions'],'actual approved exact source expression/eye state missing')
    # Back view cannot establish visible eye state; known face side is still
    # evaluated, not a fictional eye measurement.
    eye_visible=v!='back'
    axis=eye_axis(head_local,cam) if eye_visible else None
    return dict(visible=True,visibility=s,eye_axis=axis,view=v,view_ref=ref,expression=expr,expression_ref=refs['expressions'][expr],eyes=state['eyes'],eye_ref=refs['expressions'][eye],eye_visible=eye_visible,attention=state.get('attention'),joints=groups)

def actor_scope(actor,sk,pack,pose,cam,state,frame,mask,*,identity=None):
    from finish import layerplan as LP,cel_on_record as CEL
    identity=identity or {};need(sk.character==pack['actor']==CEL.asset_actor(actor,identity),'foreign approved source actor')
    parts=[p for p in LP.parts_of(actor,sk.data) if p['name'] in ('head','neck','Lforearm','Rforearm','Lhand','Rhand') or any(p['name'].startswith(s+d) for s in 'LR' for d in SK.FINGERS)]
    expected={x['id']:x for x in frame['expected']['parts'] if x['actor']==actor};obs={x['id']:x for x in frame['observed']['parts']}
    need(set(p['id'] for p in parts)<=set(expected),'actual frame omitted exact canonical head/hand joint part')
    M=np.array(frame['projection']['matrix'],float);need(M.shape==(3,4) and np.array_equal(M,np.array(cam['matrix'],float)),'foreign actual frame camera')
    J,axes=sk.fk_local(pose['root'],pose['local'],frames=True)
    need(all(np.allclose(J[k],pose['joints'][k],atol=SK.FK_TOL,rtol=0) for k in J),'actual pose differs from canonical source rig')
    canvas=[frame['image']['width'],frame['image']['height']]
    measure={p['id']:part_joints(p,expected[p['id']],obs.get(p['id']),M,J,canvas,mask) for p in parts}
    f=face_scope(actor,parts,measure,pack,canvas,dict(origin=J['head'],axes=axes['head'],front_center=sk.data['patches']['head_front']['center'],radius=sk.data['parts']['head']['radius']),cam,state)
    projected={k:px(M,J[k],*canvas) for s in 'LR' for k in (s+'wrist',s+'index1',s+'little1',*[s+d+'4' for d in SK.FINGERS])}
    all_hand={k:px(M,J[k],*canvas) for p in parts if p['name'] not in ('head','neck') for k in p['bone']}
    all_hand={k:None if v is None else v.tolist() for k,v in all_hand.items()}
    from finish import final_attachment_evidence as FA
    appearance=FA.scope(actor,sk.data,pack,J,M,frame,mask)
    return dict(actor=actor,face=f,appearance=appearance,projection_sha256=W.sha(W.canon(frame['projection']['matrix'])),projected_hand_joints=all_hand,hands=[hand_scope(actor,s,parts,measure,pack,canvas,mask,projected=projected) for s in 'LR'],pose_sha256=W.sha(W.canon(pose)),**({'asset_actor':identity[actor]['asset_actor'],'actor_binding':identity[actor]} if identity else {}))

def owed_actor(scope):return scope['face']['visible'] or any(h['visible'] for h in scope['hands']) or scope.get('appearance',{}).get('owed',False)

def raw_actor(scope,o,mask=None):
    """Independent actual group identification, count and seam observations.
    Never substitute projected coordinates for a raw observed shape."""
    fields={'actor','face','hands','observed'}|({'appearance'} if 'appearance' in scope else set())
    need(type(o) is dict and set(o)==fields and o['actor']==scope['actor'] and type(o['observed']) is str and len(o['observed'].strip())>=20,'missing independent whole actor face/hand observation')
    f=scope['face'];z=o['face']
    if not f['visible']:
        need(z=={'state':f['visibility']},'hidden/out head cannot claim actual facial observation')
    else:
        fields={'state','view','view_sha256','expression','expression_sha256','eyes','eye_sha256','eye_marks','gaze','joins'}
        need(type(z) is dict and set(z)==fields and z['state']==f['visibility'] and z['view']==f['view'] and z['view_sha256']==f['view_ref']['sha256'],'wrong independently observed head identity/view')
        if f['view']=='back':
            # Source semantic state persists behind a visible rear head, but
            # neither an approved expression file nor a correct back-view
            # silhouette is evidence that its facial features were observed.
            need(z['expression']=='not-visible' and z['expression_sha256'] is None,'back head cannot certify actual expression')
        else:need(z['expression']==f['expression'] and z['expression_sha256']==f['expression_ref']['sha256'],'wrong independently observed head expression')
        need(z['joins']==f['joints']['visible_joins'],'missing/foreign actual independently observed head/neck seam')
        if f['eye_visible']:
            need(z['eyes']==f['eyes'] and z['eye_sha256']==f['eye_ref']['sha256'],'independent actual visible eye state differs from approved source')
            marks=z['eye_marks'];hold(type(marks) is dict and set(marks)<={'L','R'} and marks,'actual observed eye landmarks missing')
            if f['view']=='front':
                # Partial head paint does not establish which facial features
                # are hidden. One arbitrary visible eye cannot certify the
                # exact whole frontal eye/face expression. No independently
                # approved feature-local occlusion geometry exists yet.
                hold(set(marks)=={'L','R'},'frontal facial expression/eye coverage unresolved: both independently observed eyes or feature-local occlusion proof required')
            for side,p in marks.items():
                need(type(p) is list and len(p)==2 and all(type(x) in (float,int) and math.isfinite(x) for x in p),'invalid independently observed eye landmark')
                if mask is not None:hold(inside(mask(scope['actor']+'.head','visible'),p,0),'actual observed eye is outside independently observed head support')
            if set(marks)=={'L','R'}:
                need(np.linalg.norm(np.array(marks['L'])-marks['R'])>=2,'independent eye landmarks collapsed or duplicated')
                eye_order(marks,f.get('eye_axis'))
            # There is no independently calibrated actual pupil geometry / eye
            # gaze source yet. A head-facing proxy cannot certify physical gaze.
            if f['attention'] is not None and f['eyes']=='open':
                hold(False,'source directs actual eyes but independent calibrated pupil/gaze geometry is absent; no head proxy')
            need(z['gaze']=='no-explicit-source-target','unexpected unsupported claimed eye direction')
        else:need(z['eyes']=='not-visible' and z['eye_sha256'] is None and z['gaze']=='not-visible' and z['eye_marks']=={},'back head cannot certify eyes')
    hs={r['side']:r for r in o['hands']};need(type(o['hands']) is list and len(o['hands'])==len(hs)==2 and set(hs)=={'L','R'},'missing/extra/opposite-side actual hand observation')
    for h in scope['hands']:
        z=hs[h['side']]
        if not h['visible']:
            need(z=={'side':h['side'],'state':'not-visible'},'hidden hand cannot pass as actual counted fingers');continue
        need(set(z)=={'side','state','face','source_sha256','digits','count','extra_digits','joins'} and z['state']==('fully-visible' if h['fully_visible'] else 'partly-visible'),'independent whole hand visibility differs')
        need(z['face']==h['source_face'] and z['source_sha256']==(h['source_ref']['sha256'] if h['source_ref'] else None),'wrong actual independently observed same-side palm/back source')
        need(type(z['digits']) is list and len(z['digits'])==len(set(z['digits'])) and set(z['digits'])==set(h['visible_digits']) and z['extra_digits'] is False,'wrong actual digit identity/duplicate/extra fingers')
        need(z['count']==h['count_required'] and (z['count'] is None or type(z['count']) is int),'five-digit count cannot be inferred on a partially hidden hand')
        need(z['joins']==h['joints']['visible_joins'],'missing/foreign independently observed actual wrist/finger attachment seams')
    if 'appearance' in scope:
        from finish import final_attachment_evidence as FA
        FA.verify(scope['appearance'],o['appearance'],mask)
    return True

def direct(m,ids):
    A=m.d['artifacts'];ids=[i for i in ids if A[i]['kind']!='code'];g={}
    need(len(ids)==len(set(ids)) and all(not A[i]['draft'] for i in ids),'duplicate or diagnostic face/hand source roles')
    for i in ids:g.setdefault(A[i]['kind'],[]).append(i)
    need(set(g)==set(BASE)|{'asset-pack','skeleton'} and all(len(g[k])==1 for k in BASE),'exact current frame/source/camera/pose and approved pack/rig roles required')
    need(len(g['asset-pack'])==len(g['skeleton']) and g['asset-pack'],'each approved actor requires exact pack and skeleton')
    return {BASE[k]:g[k][0] for k in BASE},g['asset-pack'],g['skeleton']

def authorized(c,roles,declared=None):
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    from render import native_render_acquisition as NRA
    try:
        MA.active(KIND)
        if declared is None:declared=HA.require_read_scope(c.m,c.project,c.id,WORKER,KIND)
        else:MA.require(c.m,c.project,KIND,declared)
        HA.require_read_scope(c.m,c.project,roles['frame'],NRA.WORKER,NRA.FRAME)
    except (MA.Refused,HA.Hold) as e:raise PC.Hold('exact actual frame/face-hand media read scope absent') from e
    return declared

def current_masks(m,frame_id,frame):
    """Decode existing exact independent mask references only under active
    signed scope; never invoke an observer or use renderer alpha."""
    from render import native_render_assets as NA
    from studio import media_authority as MA
    import cv2
    MA.active(KIND)
    A=m.d['artifacts'];rows={x['id']:x for x in frame['observed']['parts']}
    need(len(rows)==len(frame['observed']['parts']),'duplicate independently observed part')
    parents=PC.selected(A[frame_id]);cache={};canvas=[frame['image']['width'],frame['image']['height']]
    def mask(id,role):
        k=(id,role)
        if k in cache:return cache[k]
        r=rows.get(id,{}).get(role)
        if r is None:return None
        p=NA.path_ref(m.root,r['path'],r['sha256']).resolve();typ=NA.VISIBLE if role=='visible' else NA.AMODAL
        ids=[i for i in parents if A[i]['kind']==typ and A[i]['sha256']==r['sha256'] and m.file(i).resolve()==p]
        need(len(ids)==1,'actual independent part mask source missing/foreign/ambiguous')
        b=SM.read(m.file(ids[0]),r['sha256']);z=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED)
        need(z is not None and z.dtype==np.uint8 and z.shape==(canvas[1],canvas[0]) and np.all((z==0)|(z==255)),'invalid actual independent binary part mask')
        cache[k]=z==255;return cache[k]
    return mask

def derive(c,m,rec,ids,guards):
    from render import native_layer_provenance as NL,native_render_acquisition as NRA,raster_provenance as RPV
    from finish import performance_exposure as PE
    from plan import schema as X
    role,pids,sids=direct(m,ids);PC.approved(c,m,[*ids,*guards])
    A=m.d['artifacts'];read=lambda i:RPV.jd(rec,i)
    docs={k:read(i) for k,i in role.items()};plan,stage,motion,cam,picture,frame=(docs[k] for k in ('plan','stage','motion','camera','picture','frame'))
    need(frame['format']=='parts-2' and frame['observed']['source']=='observer','exact actual independently observed render frame required')
    need(stage['source']['plan_sha256']==plan['plan_sha256'] and motion['parents']['stage']==W.sha(W.canon(stage)) and role['plan'] in m._upstream(role['stage']) and role['stage'] in m._upstream(role['motion']),'detached actual source plan and native pose')
    frame_parents=PC.selected(A[role['frame']]);need({role[k] for k in ('motion','camera','picture')}<=set(frame_parents) and all(frame['bound_to'][k]==A[role[v]]['sha256'] for k,v in [('motion','motion'),('camera','camera'),('plan','picture')]),'foreign frame actual native source')
    def one(k):
        z=[i for i in frame_parents if A[i]['kind']==k];need(len(z)==1,'exact frame source '+k+' required');return z[0]
    ci,li=one('bloodshot-render-candidate'),one('bloodshotlayers')
    # Replay the actual selected layer/native draw pose, not the physical pose
    # asserted at a held frame, nor the renderer's arbitrary expected labels.
    ns=NL.live_scope(c,m,rec,[ci,role['motion'],role['camera'],role['picture'],li],rec[role['picture']][0],rec[role['motion']][0],rec[role['camera']][0])
    C,_=MF.clock(motion,frame);i=frame['i'];n=frame['frame'];r=frame['fps'][0];sc=ns[(str(r),n)]
    need(sc['candidate_image']==frame['image'],'frame is not exact actual current native candidate image')
    cams=[x for x in cam['samples'][frame['shot']] if x['i']==i];need(len(cams)==1,'exact actual source camera missing')
    from finish import cel_on_record as CEL,adopted_performance as AP
    identity=CEL.actor_scope(c,m,rec,role['motion'],motion)
    packs=AP.pack_rows(m,rec,role['motion'],motion,role['frame'],pids,identity,read)
    skels=AP.rig_rows(m,rec,role['motion'],motion,sids,identity,read)
    need(set(skels)=={a['id'] for a in plan['characters']},'actual current cast/source pack/rig roster incomplete')
    mask=current_masks(m,role['frame'],frame);V=X.View(plan);states=V.state_at(int(Fraction(i)*Fraction(*plan['fps'])/C.hz))['people'];actors=[]
    for actor,(sj,sk) in sorted(skels.items()):
        pj,pack=packs[actor];ref=motion['skeletons'][actor]
        need(ref['sha256']==A[sj]['sha256']==pack['skeleton']['sha256']==frame['bound_to']['skeleton'][actor],'actual current source rig mismatch')
        present=actor in motion['samples'][i]['actors'];need(present==states[actor]['present'],'source/physical actor presence differs')
        if not present:continue
        drawn=sc['drawn'][actor];need(type(drawn) is int and 0<=drawn<=i and actor in motion['samples'][drawn]['actors'],'invalid actual native drawing pose')
        z=actor_scope(actor,sk,pack,motion['samples'][drawn]['actors'][actor],cams[0],states[actor],frame,mask,identity=identity);z['drawn_i']=drawn;z['pack']=SR.pin(m,pj);z['skeleton']=SR.pin(m,sj);actors.append(z)
    distinct_actor_fingertips(actors)
    from assets import attached_prop_binding as APB
    local,bindings=APB.current(c,m,rec,packs,identity,plan,role['plan'],role['frame']);prop_bindings=APB.check_frame(local,bindings,motion,i,states,{a:sk for a,(_,sk) in skels.items()})
    out=dict(format=RULES,authority='ACTUAL_FRAME_FACE_HAND_GROUP_SCOPE_ONLY',inputs={k:SR.pin(m,j) for k,j in sorted(role.items())},candidate=SR.pin(m,ci),clock={k:frame[k] for k in ('shot','frame','i','fps')},image=frame['image'],actors=actors,attached_prop_bindings=prop_bindings,production_release=False)
    return out,mask

def raw_review(m,frame_id,d,mask,*,capture=False):
    from studio.art_terminal_verifier import signed
    owed={z['actor']:z for z in d['actors'] if owed_actor(z)}
    if not owed:return dict(clock=d['clock'],image_sha256=d['image']['sha256'],review_sha256=None,actors=[],features=[]) if capture else []
    try:v=signed(m,m.d['artifacts'][frame_id],REVIEW,REVIEW_RULE,'reviewer')
    except Exception as e:raise PC.Hold('current independent actual whole face/hand observation missing') from e
    rows={}
    for r in v['evidence']:
        need(type(r) is dict and set(r)=={'rule','verdict','observed','measurement'} and r['rule']==REVIEW and r['verdict']=='PASS','invalid independent actual raw face/hand review')
        z=r['measurement'];fields={'image_sha256','clock','actor','face','hands','observed','method'}|({'appearance'} if 'appearance' in owed.get(z.get('actor'),{}) else set());need(set(z)==fields and z['image_sha256']==d['image']['sha256'] and z['clock']==d['clock'] and z['method']=='INDEPENDENT_ACTUAL_GROUP_MEASUREMENT_NO_RENDERER_LABELS_OR_PROJECTED_MARKS' and z['actor'] not in rows,'foreign/duplicate source frame group observation')
        rows[z['actor']]={k:z[k] for k in fields-{'image_sha256','clock','method'}}
    hold(set(rows)==set(owed),'incomplete/foreign actual visible actor face-hand reviewer scope')
    for a,z in rows.items():raw_actor(owed[a],z,mask)
    if capture:
        from finish import final_attachment_evidence as FA
        from finish import final_feature_temporal as FT
        return dict(clock=d['clock'],image_sha256=d['image']['sha256'],review_sha256=W.sha(W.canon(v)),actors=[FA.measurements(owed[a],z) for a,z in sorted(rows.items()) if 'appearance' in owed[a] and owed[a]['appearance']['owed']],features=[FT.capture(owed[a],z) for a,z in sorted(rows.items())])
    return sorted(rows)

def check_attachment_packet(m,frame_id,d):
    """Metadata-only current signature readback before aggregate; frame gate
    already witnessed actual masks. Never accept stale signed raw evidence."""
    from studio.art_terminal_verifier import signed
    x=d['attachment_measurements'];need(x['clock']==d['clock'] and x['image_sha256']==d['image']['sha256'],'foreign actual attachment measurement frame')
    owed=[a for a in d['actors'] if owed_actor(a)]
    if not owed:need(x['review_sha256'] is None and not x['actors'] and not x['features'],'unowed actor attachment fabricated');return x
    try:v=signed(m,m.d['artifacts'][frame_id],REVIEW,REVIEW_RULE,'reviewer')
    except Exception as e:raise PC.Hold('current signed actual attachment reviewer packet missing') from e
    need(x['review_sha256']==W.sha(W.canon(v)),'current signed actual attachment reviewer packet changed after frame gate')
    need({a['actor'] for a in x['actors']}=={a['actor'] for a in owed if a.get('appearance',{}).get('owed')},'complete current actual attachment actor measurement roster missing')
    from finish import final_feature_temporal as FT
    raw={r['measurement']['actor']:r['measurement'] for r in v['evidence']}
    need(x['features']==[FT.capture(a,raw[a['actor']]) for a in sorted(owed,key=lambda a:a['actor'])],'current signed actual visible feature measurements differ from frame scope')
    return x

def declaration(o):
    from studio import role_output as RO
    need(type(o) is dict and type(o.get('fps')) is int and o['fps'] in (24,48,60) and type(o.get('shot')) is str and bool(o['shot']) and isinstance(o.get('frames'),list) and len(o['frames'])==2 and all(type(i) is int for i in o['frames']) and 0<=o['frames'][0] and o['frames'][1]==o['frames'][0]+1,'exact native actual face-hand one-tick scope')
    need(RO.matches(o,dict(id=o['id'],kind=KIND,path=KIND+'.json',fps=o['fps'],shot=o['shot'],frames=o['frames'])),'wrong scoped face-hand output');return o

def check_scope(d,decl):
    q=d['clock'];need(decl['fps']==q['fps'][0] and decl['shot']==q['shot'] and decl['frames']==[q['i'],q['i']+1],'actual output clock differs')

def gate(c):
    from finish import performance_record as PR
    def row(v,msg,kind='measured'):
        r=PR.row(c,'FACE-HAND-01',v,msg,kind);r['evidence'].update(checker=WORKER,checker_version=RULES);return r
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and not a['draft'],'exact current face-hand frame record required')
        ids=PC.selected(a);roles,_,_=direct(c.m,ids);decl=declaration(authorized(c,roles))
        rec=PC.exact(c.m,c,c.id);d,mask=derive(c,c.m,rec,ids,PC.guarded(a));check_scope(d,decl)
        reviewed=raw_review(c.m,roles['frame'],d,mask,capture=True);d['attachment_measurements']=reviewed
        need(W.exact_json(SM.read(c.file,a['sha256']),'current face-hand record')==d,'actual face-hand source scope or independent attachment evidence differs')
        from studio.manifest import Manifest
        fresh=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);need(fresh.d==c.m.d and PC.exact(fresh,c,c.id)==rec,'face-hand source/reviewer changed')
        return [row('PASS','exact approved current source rig, visible joints and separate independent actual face/whole-hand reviewer groups '+str(len(reviewed['actors']))+' visible-appearance actors; exact current raw review '+str(reviewed['review_sha256'])+'; hidden not claimed as measured')]
    except PC.Hold as e:return [row('NEEDS REVIEW',e,'declared')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    from studio import media_authority as MA
    from finish import production_cel_worker as CW
    from film import mux_coordinator as MC
    from render import proof_on_record as RP
    from types import SimpleNamespace
    need(mode==KIND and approved_media is True,'code-only hold');MA.active(KIND)
    d=declaration(declared);role,_,_=direct(m,selected);authorized(SimpleNamespace(m=m,project=project),role,d)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    doc,mask=derive(c,live,rec,selected,guards);check_scope(doc,d);doc['attachment_measurements']=raw_review(live,role['frame'],doc,mask,capture=True)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(KIND)
    q=MC.target(p,d);raw=RP.canonical(doc);MC.create_parent(p,q)
    with q.open('xb') as f:f.write(raw)
    MC.assert_only(p,q)
    return dict(format=RULES,mode=KIND,release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),output=dict(d,sha256=RP.sha(raw),bytes=len(raw)))
REGISTRY=[dict(id='FACE-HAND-01',family='face-hand',department='visual-qc',purpose='exact current composed-frame visible face, eye, canonical hand digits and active costume/hair attachment owner evidence, known hidden distinct',applies_to=['studio'],checker=WORKER+':gate',inputs=list(BASE)+['asset-pack','skeleton'],unit='item',tolerance='current independently observed joint geometry and actual group source identity; any independently observed two-eye ordering against actual projected anatomical left, not screen x; palm/back ordering must agree with canonical projected wrist/index/little; smallest altitude >=2 px; no inferred hidden count/eye gaze',tolerance_source='approved C2/C3 source, canonical rig, actual rendered independent landmarks/masks and separate independent raw human reviewer',severity='blocking',controls=[],no_control_reason='live independent actual face/whole hand observer not enrolled or acquired',faults=['f_face_hand_proof:test_visible_joint_and_known_occlusion','f_face_hand_proof:test_wrong_count_side_face_and_gaze','f_face_hand_proof:test_source_projected_palm_back_reversal_two_rigs','f_face_hand_proof:test_projected_anatomical_eye_order_two_rolled_rigs','f_face_hand_proof:test_actual_face_transition_rear_and_partial_occlusion','f_face_hand_proof:test_distinct_visible_fingertips_two_rigs_and_crossings','f_final_attachment_evidence:test_two_independent_rigs_detached_and_unknown','f_final_attachment_evidence:test_hidden_attachment_needs_independent_owner_and_occluder','f_attached_prop_binding:test_two_current_actor_prop_aliases_and_actual_local_point'])]
