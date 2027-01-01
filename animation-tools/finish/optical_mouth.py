"""Exact actual optical dialogue mouth geometry and all-rate exposure proof.
Distinct OPART optical observations only; no baseline/ordinary picture proxy,
no synthetic lips or narrator lip sync. No observer invocation in this stage.
"""
from fractions import Fraction
from finish import optical_face_hand as OFH,mouth_frame_proof as MF,mouth_coverage as MC,mouth_calibration as CL,speech_performance as SP,production_cels as PC,sound_master as SM
from grey3d.motion3_clock import MotionClock
from character import skeleton as SK
from motion import worker as W
from narration import source_review as SR
KIND='optical-mouth-coverage';RULES=KIND+'-2';WORKER='finish/optical_mouth.py'
REVIEW='optical-mouth-raw-observation';REVIEW_RULE=REVIEW+'-1'
BASE={**OFH.BASE,'audio-intent':'intent','narration':'narration'}
need=MF.need;hold=MF.hold

def direct(m,ids):
    A=m.d['artifacts'];ids=[i for i in ids if A[i]['kind']!='code'];g={}
    need(len(ids)==len(set(ids)) and all(not A[i]['draft'] for i in ids),'duplicate/draft actual optical mouth source')
    for i in ids:g.setdefault(A[i]['kind'],[]).append(i)
    need(set(BASE)|{'skeleton'}<=set(g)<=set(BASE)|{'skeleton',CL.KIND} and all(len(g[k])==1 for k in BASE) and bool(g['skeleton']),'exact current optical parts/source/rig/voice and optional approved mouth calibrations required')
    return {BASE[k]:g[k][0] for k in BASE},g['skeleton'],g.get(CL.KIND,[])

def authorized(c,roles,declared=None):
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    from render import optical_parts as O
    try:
        MA.active(KIND)
        if declared is None:declared=HA.require_read_scope(c.m,c.project,c.id,WORKER,KIND)
        else:MA.require(c.m,c.project,KIND,declared)
        HA.require_read_scope(c.m,c.project,roles['parts'],'render/optical_parts.py',O.KIND)
    except (MA.Refused,HA.Hold) as e:raise PC.Hold('exact signed current actual optical speech/part source read authorization absent') from e
    return declared

def obligations(speech,motion,frames):
    """Uses only validated current optical native frames, not a fake ordinary
    render descriptor. Shared canonical source-phone interval policy."""
    C=MotionClock.from_motion(motion);actual={(int(r),n):dict(i=f['i'],shot=f['shot'],image_sha256=f['image']['sha256']) for (r,n),f in frames.items()}
    return MC.required_obligations(speech,C,actual,[24,48,60])

def fit(plan,motion,camera,sk,cals,speech,frame,drawn,actor,phone,mask,*,identity=None):
    from finish import performance_exposure as PE,cel_on_record as CEL
    identity=identity or {}
    from plan import schema as X
    C=MotionClock.from_motion(motion);V=X.View(plan);state=V.state_at(int(Fraction(frame['i'])*Fraction(*plan['fps'])/C.hz))['people'][actor]
    expression=PE.expression_role(state['expression']);hold(expression is not None,'actual source mouth expression unresolved')
    hits=[(i,c) for i,c in cals.items() if c['actor']==CEL.asset_actor(actor,identity) and c['expression']==expression and c['viseme']==phone['viseme']]
    hold(hits,'actual approved exact source expression/viseme component missing')
    scopes=[];why=[]
    for i,c in hits:
        try:scopes.append((i,MF.expected(plan,motion,camera,sk,c,speech,frame,drawn_i=drawn,allow_partial=True,actor=actor,identity=identity)))
        except PC.Hold as e:why.append(str(e))
    hold(len(scopes)==1,'no unique independently calibrated actual optical mouth view/exposure/visibility: '+('; '.join(why))[:280])
    j,s=scopes[0];visible=mask(s['head'],'visible')
    require_visible_marks(s,visible)
    return j,s

def require_visible_marks(scope,visible):
    from finish import face_hand_proof as F
    hold(visible is not None and visible.any() and all(F.inside(visible,v,0) for v in scope['expected_marks'].values()),'calibrated mouth sites not on independent actual visible optical head support; no assumed visibility')

def derive(c,m,rec,ids,guards):
    from render import raster_provenance as RPV
    role,sids,cids=direct(m,ids);PC.approved(c,m,[*ids,*guards]);A=m.d['artifacts'];read=lambda i:RPV.jd(rec,i)
    ctx=OFH.source_scope(c,m,rec,role);plan,motion,camera,parts,frames=(ctx[k] for k in ('plan','motion','camera','parts','frames'))
    t=SP.treatment(plan,read(role['intent']))
    if t['mode']=='no_source_speech':
        need(not t['events'],'source dialogue omitted');speech=dict(treatment=t,events=[],tracks={})
    else:speech=SP.derive_registered(m,[role[k] for k in ('plan','stage','motion','intent','narration')])
    mode,want=obligations(speech,motion,frames)
    if mode in ('narrator_only','no_source_speech'):need(not cids and not want,'narrator/no speech must not select actor mouth components')
    from finish import cel_on_record as CEL,adopted_performance as AP
    identity=CEL.actor_scope(c,m,rec,role['motion'],motion);skels=AP.rig_rows(m,rec,role['motion'],motion,sids,identity,read)
    need(set(skels)=={x['id'] for x in plan['characters']},'exact current source actor/skeleton roster incomplete')
    cal={};roles=set()
    for j in cids:
        x=CL.registered(m,j,project=c.project);a=AP.plan_actor(x['actor'],identity,motion);p=x['inputs']['pack']['id']
        need(p in m._upstream(role['parts']),'actual optical mouth calibration is foreign source actor/rig/pack')
        AP.match_pack(m,rec,a,identity,p,read(p),motion,read)
        k=(a,x['role']);need(k not in roles,'duplicate actual source mouth calibration role');roles.add(k);cal[j]=x
    rows=[];used=set();verified={}
    for k,(interval,phone,image) in sorted(want.items()):
        actor,event,(r,_),n,shot,i=k;fk=(str(r),n);f=frames[fk]
        if fk not in verified:verified[fk]=OFH.verified_frame(ctx,fk)
        ex,z,im,path=verified[fk];need(im['sha256']==image and actor in z['drawn'],'actual current optical speaker drawing/image missing')
        mask=OFH.current_masks(m,rec,role['parts'],parts['execution'],ex,f)
        j,scope=fit(plan,motion,camera,skels[actor][1],cal,speech,f,z['drawn'][actor],actor,phone,mask,identity=identity)
        need(MC.key(scope)==k and scope['samples']==interval and scope['phone']==phone and scope['frame_image']['sha256']==image,'wrong source event/phoneme/current optical exposure')
        scope['calibration']=SR.pin(m,j);scope['skeleton']=SR.pin(m,skels[actor][0]);rows.append(scope);used.add(j)
    need(used==set(cids),'unused or foreign selected approved optical mouth calibration')
    d=dict(format=RULES,authority='EXACT_ACTUAL_OPTICAL_MOUTH_FRAME_SCOPE_ONLY_NO_AUDIO_OR_RELEASE',inputs={k:SR.pin(m,j) for k,j in sorted(role.items())},request=parts['request'],source=parts['source'],execution=parts['execution'],review=parts['review'],rates=[24,48,60],mode=mode,required=len(want),scopes=rows,production_release=False)
    return d,lambda k:OFH.current_masks(m,rec,role['parts'],parts['execution'],ctx['scoped'][k][0],frames[k])

def review_rows(doc,rows,masks):
    """Raw independent actual optical picture observations, no expected
    geometry fields supplied by the reviewer. True mouth visible or HOLD."""
    owed={}
    for s in doc['scopes']:
        k=(s['actor'],s['fps'][0],s['frame']);need(k not in owed,'duplicate source optical mouth proof scope');owed[k]=s
    seen=set();last=None;mask=None
    for r in rows:
        need(type(r) is dict and set(r)=={'rule','verdict','observed','measurement'} and r['rule']==REVIEW,'wrong independent actual optical mouth reviewer record')
        x=r['measurement'];fields={'image_sha256','clock','head','actor','viseme','view','expression','landmarks','visibility','method','observed'}
        need(type(x) is dict and set(x)==fields and x['method']=='INDEPENDENT_ACTUAL_OPTICAL_MOUTH_MEASUREMENT_NO_PROJECTED_MARKS','ordinary/proxy/expected marks cannot establish actual optical mouth')
        q=x['clock'];k=(x['actor'],q['fps'][0],q['frame']);need(k in owed and k not in seen,'duplicate or foreign optical actual speaker/frame (or narrator lip sync)')
        s=owed[k];need(x['image_sha256']==s['frame_image']['sha256'] and PC.same(q,{v:s[v] for v in ('shot','frame','i','fps')}) and x['head']==s['head'],'raw optical mouth belongs to different actual picture/native actor')
        hold(r['verdict']=='PASS' and x['visibility']=='visible-distinct-mouth-landmarks','actual mouth visibility/viseme unresolved; head mask alone not a mouth observation')
        fk=(str(k[1]),k[2])
        if fk!=last:mask=masks(fk);last=fk
        vis=mask(s['head'],'visible');hold(vis is not None and vis.any(),'actual independent optical head mask missing')
        z=dict(scope_sha256=W.sha(W.canon(s)),source_image_sha256=x['image_sha256'],head=x['head'],actor=x['actor'],event=s['event'],sample_interval=s['samples'],viseme=x['viseme'],view=x['view'],expression=x['expression'],observed_marks=x['landmarks'],verdict=r['verdict'],observed=x['observed'])
        MF.evidence(s,z,vis);seen.add(k)
    hold(seen==set(owed),'incomplete actual all-rate optical speaking mouth review: missing '+str(len(set(owed)-seen)))
    return len(seen)

def compact(d):
    out={k:v for k,v in d.items() if k!='scopes'}
    out['scopes']=[dict(clock={k:s[k] for k in ('shot','frame','i','fps')},actor=s['actor'],event=s['event'],image=s['frame_image'],drawn_i=s['drawn_i'],samples=s['samples'],phone=s['phone'],calibration=s['calibration'],scope_sha256=W.sha(W.canon(s))) for s in d['scopes']]
    return out

def declaration(o):
    need(o==dict(id=o.get('id'),kind=KIND,path=KIND+'.json'),'exact whole optical mouth coverage output');return o

def gate(c):
    from finish import performance_record as PR
    from studio.art_terminal_verifier import signed
    def row(v,msg,kind='measured'):
        r=PR.row(c,'OPT-MOUTH-01',v,msg,kind);r['evidence'].update(checker=WORKER,checker_version=RULES);return r
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and not a['draft'],'exact actual optical mouth coverage')
        ids=PC.selected(a);role,_,_=direct(c.m,ids);declaration(authorized(c,role));rec=PC.exact(c.m,c,c.id)
        d,masks=derive(c,c.m,rec,ids,PC.guarded(a));need(W.exact_json(SM.read(c.file,a['sha256']),'optical mouth coverage')==compact(d),'stored optical mouth scope differs')
        rows=[]
        if d['required']:
            try:rows=signed(c.m,c.m.d['artifacts'][role['parts']],REVIEW,REVIEW_RULE,'reviewer')['evidence']
            except Exception as e:raise PC.Hold('current independent actual optical mouth reviewer absent') from e
        else:
            need(c.m.verdict(role['parts'],REVIEW,REVIEW_RULE) is None,'narrator/no source speech cannot claim optical actor lip-sync review')
        n=review_rows(d,rows,masks)
        from studio.manifest import Manifest
        fresh=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);need(fresh.d==c.m.d and PC.exact(fresh,c,c.id)==rec,'actual optical source/reviewer changed')
        return [row('PASS','exact current all-rate optical dialogue mouth scopes '+str(n)+'; no audio/release or narrator lip-sync claim')]
    except PC.Hold as e:return [row('NEEDS REVIEW',e,'declared')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    from studio import media_authority as MA
    from finish import production_cel_worker as CW
    from film import mux_coordinator as MCX
    from render import proof_on_record as RP
    from types import SimpleNamespace
    need(mode==KIND and approved_media is True,'code-only hold');MA.active(KIND)
    d=declaration(declared);role,_,_=direct(m,selected);authorized(SimpleNamespace(m=m,project=project),role,d)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    doc,_=derive(c,live,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards);MA.active(KIND)
    q=MCX.target(p,d);raw=RP.canonical(compact(doc));MCX.create_parent(p,q)
    with q.open('xb') as f:f.write(raw)
    MCX.assert_only(p,q)
    return dict(format=RULES,mode=KIND,release=False,provider_authorized=False,selected=MCX.selected_pins(rec,selected),guards=MCX.selected_pins(rec,guards),output=dict(d,sha256=RP.sha(raw),bytes=len(raw)))
REGISTRY=[dict(id='OPT-MOUTH-01',family='mouth-work',department='quality',purpose='actual all-rate optical source dialogue mouth geometry and exact visible independent reviewer evidence',applies_to=['studio'],checker=WORKER+':gate',inputs=list(BASE)+['skeleton',CL.KIND],unit='item',tolerance='exact source phoneme/actual drawn optical frame identity, independent visible projected calibrated marks, unknown hold',tolerance_source='current independent OPART frame and approved calibrated source component; no renderer or narrator proxy',severity='blocking',controls=[],no_control_reason='actual optical speech observer and approved mouth art not enrolled/acquired',faults=['f_optical_mouth:test_wrong_actor_frame_exposure_and_hidden','f_optical_mouth:test_narrator_and_exact_optical_phone_roster'])]
