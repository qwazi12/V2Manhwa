"""Source-qualified finite rain model to bounded native effect work orders.
No raster, optical style, actual interception, wetness, force or art proof.
A possible past interception continues to taint later model-only trajectories.
"""
from pathlib import Path
import math
from world import precipitation_model_qualification as Q,precipitation as P,precipitation_exposure as PPE,precipitation_contact as PCB,source_proof as SP
from finish import native_guides as NG,native_effect_work as NEW,production_cels as PC,production_cel_worker as CW
from gates import motion_camera as CAM
from motion import worker as W
from studio import role_output as RO
KIND='qualified-precipitation-work';RULES=KIND+'-3';WORKER='finish/qualified_precipitation_work.py'
PATH=KIND+'.json';ROLES=[Q.KIND,NG.NUMERICAL_KIND,'picture-plan']
need=PC.need;wait=PC.wait
MAX_ROWS=200000;MAX_BYTES=48*1024*1024
def declaration(i):
    need(PC.AD.ident(i),'exact qualified precipitation work id')
    return dict(id=i,kind=KIND,path=PATH)
def model_input(rec,req):
    r=req['roles'];raw={k:Path(rec[r[k]['id']][0]).read_bytes() for k in P.KINDS if k!='spec'}
    pins={k:PC.pin(rec[r[k]['id']][1]) for k in raw}
    need(all(pins[k]==r[k] for k in pins),'stale exact qualified precipitation model source')
    projection=req['scope'].get('source_projection')
    if projection and projection.get('origin')=='canonical-chapter-panels':
        z=projection['chapter_source'];i=z['id'];need(i in rec and PC.pin(rec[i][1])==z and rec[i][1]['kind']=='data','stale canonical chapter weather package')
        raw['chapter-source']=Path(rec[i][0]).read_bytes();pins['chapter-source']=z
    author=Q.doc(rec,r['intent']['id']);need(PC.pin(rec[r['intent']['id']][1])==r['intent'],'foreign exact author scope')
    raw['spec']=W.canon(dict(author['spec'],parents=pins))+b'\n'
    need(W.sha(raw['spec'])==req['inline_spec_sha256'],'inline model source differs from qualification')
    pins['spec']=dict(id='INLINE_MODEL_SPEC_NOT_REGISTERED',kind=P.KINDS['spec'],version=1,fp=W.sha(raw['spec']),sha256=W.sha(raw['spec']))
    stage=Q.doc(rec,r['stage']['id']);rigs={p['sha256']:Path(rec[p['id']][0]).read_bytes() for p in req['rigs']}
    need(PC.pin(rec[r['stage']['id']][1])==r['stage'] and all(PC.pin(rec[p['id']][1])==p for p in req['rigs']),'foreign exact stage or rig')
    return raw,pins,stage,rigs
def rebuild(raw,pins,stage,rigs,scope):
    projection=scope.get('source_projection');t=P.simulate(raw,pins,source_projection=projection);e=PPE.derive(raw,pins,t,stage,rigs,source_projection=projection);b=PCB.derive(raw,pins,t,stage=stage,rigs=rigs,exposure=e,source_projection=projection)
    need(all(Q.digest(x)==scope[k] for x,k in [(t,'model_transport_sha256'),(e,'model_exposure_sha256'),(b,'model_contact_sha256')]),'qualified transport, exposure or contact witness stale')
    need(t['scope']==scope['native_scope'] and t['event_schedule']==scope['events'] and t['receiver_surface']==scope['receiver'],'foreign qualified model source clock/receiver')
    return t,e,b
def exact_world(frame,m):
    i=frame['i'];objects={x['id']:x for x in m['objects']};surfaces={x['id']:x for x in m['surfaces']}
    need(len(objects)==len(m['objects']) and len(surfaces)==len(m['surfaces']) and set(frame['objects'])==set(objects),'missing/foreign native set geometry')
    seen=set()
    for oid,o in objects.items():
        got=frame['objects'][oid];x=o['transforms'][0 if o['static'] else i]
        need(got['transform']==x and type(got['static']) is bool and got['static']==o['static'],'foreign native object transform')
        for s in got['surfaces']:
            sid=s['id'];need(sid not in seen and sid in surfaces and surfaces[sid]['object']==oid,'foreign duplicate receiver surface');seen.add(sid)
            want=surfaces[sid];P0=NEW.np.asarray(want['local'],float)@CAM.rot(x['q']).T+NEW.np.asarray(x['p'],float)
            need(s['local_m']==want['local'] and s['material']==want.get('material') and NEW.np.asarray(s['world_m']).shape==P0.shape and NEW.np.max(NEW.np.abs(NEW.np.asarray(s['world_m'])-P0))<=1e-8,'mismatched finite native surface geometry')
    need(seen==set(surfaces),'omitted finite source geometry')
def projected_chord(cam,points,size):
    """Clip a recorded endpoint chord in homogeneous native-camera space.
    Not a continuous solved path, shutter, brush or whole-coverage proof."""
    if len(points)!=2:return None
    a,b=[cam['M']@NEW.np.r_[NEW.np.asarray(p,float),1.] for p in points]
    need(NEW.np.isfinite(a).all() and NEW.np.isfinite(b).all(),'nonfinite chord projection')
    w,h=size
    def planes(q):return [q[2]-CAM.NEAR,q[0],w*q[2]-q[0],q[1],h*q[2]-q[1]]
    lo,hi=0.,1.
    for u,v in zip(planes(a),planes(b)):
        if u<0 and v<0:return dict(status='CHORD_OUTSIDE_FRUSTUM',fraction=None,pixels=None)
        if u<0:lo=max(lo,float(-u/(v-u)))
        elif v<0:hi=min(hi,float(-u/(v-u)))
    if lo>hi:return dict(status='CHORD_OUTSIDE_FRUSTUM',fraction=None,pixels=None)
    q=[a+(b-a)*f for f in (lo,hi)]
    need(all(z[2]>=CAM.NEAR-1e-9 for z in q),'invalid clipped chord depth')
    return dict(status='CHORD_IN_FRUSTUM_OCCLUSION_UNPROVED',fraction=[lo,hi],pixels=[(z[:2]/z[2]).tolist() for z in q],depth_m=[float(z[2]) for z in q])
def frame_work(frame,m,picture,cam,size,t,e,b):
    i=frame['i'];need(type(i) is int and 0<=i<m['samples_n']-1 and size==picture['size'],'foreign tick/canvas')
    exact_world(frame,m)
    need(e['scope']==[0,len(t['rows'])] and t['scope']==b['scope']==[0,m['samples_n']-1] and e['transport_sha256']==P.AIR.digest(t) and b['transport_sha256']==P.AIR.digest(t),'foreign qualified model exposure/clock')
    z=t['rows'][i];need(z['i']==i,'wrong weather state tick')
    births={q['id']:q for q in t['births']};need(len(births)==len(t['births']),'duplicate weighted source parcels')
    active={q['id']:q for q in z['particles']};need(len(active)==len(z['particles']),'duplicate weighted native samples')
    prev={q['id']:q for q in t['rows'][i-1]['particles']} if i else {}
    polys,caps=NEW.scene(frame);orders=[]
    uncertainty={}
    for r in e['possible_interceptions']:
        if r['i']<=i:uncertainty.setdefault(r['parcel'],[]).append(r)
    for pid,p in sorted(active.items()):
        need(pid in births and births[pid]['born_i']<=i and p['mass_kg']==births[pid]['mass_kg'],'foreign exact parcel identity/birth')
        birth=births[pid];prior=prev.get(pid);need(prior is not None or birth['born_i']==i,'parcel disappears/reappears without birth')
        if prior is not None:need(prior['mass_kg']==p['mass_kg'],'changed parcel mass')
        points=[prior['position_m'],p['position_m']] if prior is not None else [p['position_m']]
        proj=[NEW.project_point(cam,x,polys,caps,size) for x in points]
        hits=uncertainty.get(pid,[])
        # Prior endpoint is projected into current camera as a model path, not
        # prior frame/camera. No invented shutter duration, streak width or alpha.
        orders.append(dict(id=pid,source_event=birth['source_event'],born_i=birth['born_i'],mass_kg=p['mass_kg'],velocity_mps=p['velocity_mps'],native_points_m=points,native_point_ticks=[i-1,i] if prior is not None else [i],current_camera_projected_centers=proj,projected_chord=projected_chord(cam,points,size),possible_interception_history=dict(sample_count=len(hits),first_i=hits[0]['i'] if hits else None,last_i=hits[-1]['i'] if hits else None,possible_interceptor_ids=sorted({j for x in hits for j in x['possible_interceptors']}),source_rows_sha256=Q.digest(hits)),status='HOLD_POSSIBLE_EARLIER_INTERCEPTION' if hits else 'HOLD_ACTUAL_VISIBILITY_AND_OPTICAL_SHAPE'))
    ids=[x['id'] for x in picture['layers'] if x['kind']=='effects'];need(len(ids)==len(set(ids)),'duplicate native effect layer ids')
    contacts=[q for q in b['contacts'] if q['step_i']==i];need(all(q['force_N'] is None and not q['splash_authorized'] and not q['audio_authorized'] for q in contacts),'unauthorized inferred contact effects')
    return dict(i=i,shot=frame['shot'],uses=frame['uses'],state={k:v for k,v in z.items() if k!='particles'},weighted_parcels=orders,source_events=t['event_schedule'],receiver=t['receiver_surface'],contact_budget=contacts,possible_interceptions=[q for q in e['possible_interceptions'] if q['i']==i],receiver_contacts=[q for q in e['receiver_contacts'] if q['i']==i],outlet_discharge=[q for q in t['outlet_discharge'] if q['i'][0]==i],effect_layer_ids=ids,effect_layer_assignment=None,holds=['no actual effect layer assignment or complete alpha/depth observation','weighted parcel trajectories are not actual observed drop counts or rendered streaks','finite surface and capsule centers are not physical/material collision or artwork occlusion','actual wetness, splash, runoff path, friction, sound and physical force unproved']+(['no source picture-plan effect layer'] if not ids else [])+e['holds'],production_eligible=False)
def native_scope(guide,m,camera,picture,t,e,b):
    need(guide['canvas']==picture['size']==[camera['width'],camera['height']] and guide['clock']['samples_n']==m['samples_n'] and P.rational(guide['clock']['hz'])==P.rational(m['hz']),'foreign native guide clock/canvas')
    seen=set();uses=set();out=[];count=0
    for f in guide['frames']:
        i=f['i'];shot=f['shot'];key=(shot,i)
        need(key not in seen and shot in camera['samples'],'duplicate/foreign native guide tick');seen.add(key)
        matches=[r for r in camera['samples'][shot] if r['i']==i];need(len(matches)==1,'missing exact current camera sample')
        need(f['uses'] and all(u['rate'] in ('24','48','60') and type(u['frame']) is int and u['frame']>=0 for u in f['uses']),'missing exact rate frame uses')
        for u in f['uses']:
            q=(u['rate'],u['frame']);need(q not in uses and P.rational(i)/P.rational(m['hz'])==P.rational(u['frame'])/P.rational(int(u['rate'])),'duplicate or foreign exact native export clock');uses.add(q)
        row=frame_work(f,m,picture,CAM.read_projection(matches[0],*guide['canvas']),guide['canvas'],t,e,b);count+=len(row['weighted_parcels']);need(count<=MAX_ROWS,'bounded model work-order parcel limit');out.append(row)
    need(out,'empty native precipitation guide scope')
    result=dict(format=RULES,scope=guide['scope'],clock=guide['clock'],canvas=guide['canvas'],frames=out,weighted_parcel_samples=count,source_event_schedule=t['event_schedule'],work_order_only=True,physical_verified=False,visual_verified=False,production_eligible=False,production_release=False)
    need(len(W.canon(result))<=MAX_BYTES,'bounded work-order output limit')
    return result
def guide_identity(guide,req,picture_pin):
    need(guide.get('numerical_guide_approved_inputs') is True and guide['inputs']['plan']==picture_pin,'current guide picture-plan pin differs')
    need(all(guide['inputs'][k]==req['roles'][k] for k in ('motion','stage')) and sorted(guide['skeletons'].values(),key=lambda x:x['id'])==req['rigs'],'foreign guide native source and rigs')
def derive(m,root,project,s,g):
    from gateset import Ctx
    SP.require_local_scope(m,project,[*s,*g]);live,c,rec=CW.selected_tree(m,root,project,s,g)
    need([rec[i][1]['kind'] for i in s]==ROLES and all(rec[i][1].get('draft') is False for i in s) and all(rec[i][1]['kind']=='code' for i in g),'exact qualified source/current guide/picture selected parents')
    qi,gi,pi=s;child=lambda i:Ctx(root,project,rec[i][0],m=live,id=i)
    wait(live.source_ok(),'current source permission missing');PC.approved(c,live,[qi,pi,*g])
    qualified=Q.replay(child(qi),live,PC.exact(live,child(qi),qi),rec[qi][1],rec[qi][0])
    ri=qualified['request']['id'];req=Q.doc(rec,ri);need(qualified['request']==PC.pin(rec[ri][1]) and qualified['roles']==req['roles'] and qualified['scope']==req['scope'],'foreign qualification request scope')
    raw,pins,stage,rigs=model_input(rec,req);t,e,b=rebuild(raw,pins,stage,rigs,qualified['scope'])
    guide=NG.make(child(gi));need(PC.same(guide,Q.doc(rec,gi)),'current exact guide replay missing')
    guide_identity(guide,req,PC.pin(rec[pi][1]))
    ci=guide['inputs']['camera']['id'];mi=guide['inputs']['motion']['id'];need(guide['inputs']['camera']==PC.pin(rec[ci][1]),'foreign camera pin')
    d=native_scope(guide,Q.doc(rec,mi),Q.doc(rec,ci),Q.doc(rec,pi),t,e,b)
    CW.snapshot_same(live,c,rec,s,g)
    return dict(d,selected=[PC.pin(rec[x][1]) for x in s],native_motion=PC.pin(rec[mi][1]),native_camera=PC.pin(rec[ci][1]),qualified_model_scope_sha256=Q.digest(qualified['scope']))
def stage_declared(c,a):
    hits=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0].get('run')==['{py}',WORKER,KIND] and len(hits[0].get('makes',[]))==1 and RO.matches(hits[0]['makes'][0],declaration(a['id'])),'exact diagnostic qualified weather work-order declaration')
    return hits[0]
def stage_metadata(m,root,project,s,g,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'wrong weather work mode')
    if code_only:
        need(output is None,'code-only cannot stage work-order metadata');return dict(format=RULES,mode=KIND,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact work-order declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g)
    st=stage_declared(c,declared);need(st['inputs']==s,'wrong exact declared work-order parents')
    d=derive(live,root,project,s,g);raw=W.canon(d)+b'\n'
    CW.snapshot_same(live,c,rec,s,g);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now=CW.snapshot_same(live,c,rec,s,g);need(now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'weather work source changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_eligible=False,production_release=False)
def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current exact source-qualified native model work order, not actual physical or visual effect',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current independent model, native numerical guide and picture scope',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        SP.require_local_scope(c.m,c.project,[c.id]);m,rec,a,p=SP.assert_live(c);need(a['kind']==KIND and a.get('draft') is True,'only diagnostic qualified effect work')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong selected source scope')
        d=derive(m,c.root,c.project,s,g);need(PC.same(d,Q.doc(rec,c.id)),'qualified work differs from independent replay');SP.unchanged(c,m,rec)
        return [line('QPW-01','PASS','exact qualified native work-order trajectories and clock'),line('QPW-02','NEEDS REVIEW','actual precipitation optical shape/alpha/depth, possible interception and material response remain unproved')]
    except (PC.Hold,SP.Hold) as e:return [line('QPW-02','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('QPW-01','FAIL',e)]
REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[KIND,*ROLES],unit='artifact',tolerance='exact model source replay, native clock/geometry and projected endpoints',tolerance_source='independent documentary model and exact native numerical guide',department='effects',severity='blocking',checker=WORKER+':gate',controls=['qualified_precipitation_work:test_two_source_scopes'],faults=['qualified_precipitation_work:test_foreign_source_geometry_clock','qualified_precipitation_work:test_mode_scope']) for i,p in [('QPW-01','qualified numeric work orders'),('QPW-02','actual optical/physical/source art separate HOLD')]]
