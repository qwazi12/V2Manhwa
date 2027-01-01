"""Exact source/metric/inertia authoring of a DRAFT loaded angular path.

Produces a bounded numeric reference, never a motion-3 actor or approved
geometry. Original studio stage remains blocked on actual source loaded turns
until native FK, planted support, grip, collision and body torque are proved.
"""
import hashlib,math,copy
from pathlib import Path
import numpy as np
from plan import loaded_turn_source as LS
from motion import solve as S,loaded_navigation as N,worker as W,route_layout as Q
from world import rigid_angular as A
from grey3d.motion3_clock import MotionClock,exact_index,rational
FORMAT='loaded-turn-metric-intent-1';OUTPUT='loaded-turn-authoring-1'
need=A.need;exact=A.exact;finite=A.finite;digest=A.digest

def author(plan,layout,rigs,geometry,cal,intent):
    exact(intent,'format authority plan_sha256 layout_sha256 rig_sha256 source_witness_sha256 geometry_sha256 calibration_sha256 reach actor object ground_surface object_origin_in_holder_m turn_target_xz clearance_m corridors excluded_regions sublegs','metric loaded turn intent')
    need(intent['format']==FORMAT and intent['authority']=='INDEPENDENT_METRIC_DRAFT_UNVERIFIED','metric source owner/geometry unverified only')
    need(intent['plan_sha256']==digest(plan) and intent['layout_sha256']==digest(layout) and intent['geometry_sha256']==digest(geometry) and intent['calibration_sha256']==digest(cal),'stale plan/layout/geometry/inertia')
    witness,why=LS.witness(plan,intent['reach']);need(witness is not None,why)
    need(intent['source_witness_sha256']==digest(witness) and intent['actor']==witness['actor'] and intent['object']==witness['target'] and intent['ground_surface']==witness['ground_surface'],'metric intent foreign source actor/object/order')
    who,obj=witness['actor'],witness['target'];actor=layout['people'][who];source=witness['source_support'];dst=witness['destination_support']
    need(actor['surface']==witness['ground_surface'] and set(rigs)=={p['skeleton'] for p in layout['people'].values()} and set(rigs)==set(intent['rig_sha256']),'exact metric cast rig binding required')
    for k,path in rigs.items():
        raw=Path(path).read_bytes();need(W.sha(raw)==intent['rig_sha256'][k],'stale metric rig bytes')
        d=W.exact_json(raw,k);need(d['format']=='skeleton-1' and d['basis']=='rh-yup-m' and d['quaternion']=='wxyz','foreign metric rig');S.SK.load(path,sha256=intent['rig_sha256'][k])
    # Compile finite static source support polygons separately; never
    # reinterpret the blocked actual studio stage as accepted native motion.
    O=layout['objects'];need(type(O) is list,'exact metric object list required')
    by={o['id']:o for o in O};need(len(by)==len(O),'duplicate metric world identity')
    ground=actor['surface'];sups=layout['supported_surfaces']
    need(source!=dst and set(sups)=={source,dst},'exact independent named source/destination supports required')
    for k,v in sups.items():need(v['object']==k and k in by and by[k]['static'] is True and A.label(v['source']),'foreign/dynamic fixed support')
    surfaces=[dict(id=k,**s) for k,s in layout['surfaces'].items()]+[dict(v) for v in sups.values()]
    need(all(s['object'] in by and by[s['object']]['static'] is True for s in surfaces),'only exact static level world supports')
    world=S.World(dict(objects=O,surfaces=surfaces,things=[]))
    G=world.surfaces[ground];src=world.surfaces[sups[source]['id']];end=world.surfaces[sups[dst]['id']]
    need(G['level'] and G['mu'] is not None and G['mu']>0,'unknown ground traction')
    t=layout['things'][obj];thing=S.Thing(world,dict(id=obj,**t));expected=[dict(id=i,vertices=v) for i,v in thing.surfaces()]
    need(digest(expected)==digest(geometry) and cal['object']==obj and cal['mass_kg']==thing.mass,'inertia geometry/mass differs from exact metric prop')
    A.calibration(cal,geometry)
    reach=layout['requests'][witness['grip']]['params']['supported_contact'];lift=layout['requests'][witness['lift']]['params'];place=layout['requests'][witness['put_down']]['params']
    need(reach['surface']==src['id'] and t['at']['surface']==src['id'] and place['destination_surface']==end['id'],'source grip/place role mismatch')
    need(type(reach.get('face')) is int and 0<=reach['face']<thing.m and A.label(reach.get('source')) and A.label(reach.get('reason')),'source exact material face intent missing')
    need(lift.get('angular_calibration_sha256')==digest(cal),'metric lift lacks exact independently supplied angular inertia pin')
    height=lift['lift_height_m'];need(A.num(height,True) and height<=1,'explicit calibrated lifted clearance required')
    peak=max(src['y'],end['y'])+height;origin=np.array([thing.start[0],peak,thing.start[2]]);goal=finite(place['destination_xz'],(2,))
    # Exact metric target bearing and source base/terminal destination
    # support. Base is fully inside, not a synthetic support under the prop.
    base=np.asarray(next(v for i,v in thing.surfaces() if i.endswith('_base')),float);sf=N.polygon(src['poly'].tolist());df=N.polygon(end['poly'].tolist());floor=N.polygon(G['poly'].tolist())
    need(all(N.clip(x,x,sf) is not None for x in base[:,[0,2]]+thing.start[[0,2]]),'initial material base outside exact source support')
    target=finite(intent['turn_target_xz'],(2,));need(N.clip(target,target,df) is not None,'turn target outside actual named destination support')
    regs=[]
    for k in ('corridors','excluded_regions'):
        v=intent[k];need(type(v) is dict and len(v)<=32 and (k!='corridors' or v),'missing finite source route regions')
        pp={}
        for n,r in v.items():
            exact(r,'polygon_xz source_ref','authorized route region');need(A.label(n) and A.label(r['source_ref']),'missing independently supplied region evidence')
            pp[n]=N.polygon(r['polygon_xz']);need(all(N.clip(x,x,floor) is not None for x in pp[n]['P']),'route geometry outside finite ground')
        regs.append(pp)
    margin=intent['clearance_m'];need(A.num(margin,True) and margin<=2,'missing finite route clearance')
    offset=finite(intent['object_origin_in_holder_m'],(3,));ls=intent['sublegs'];need(type(ls) is list and len(ls)==len(witness['sublegs']),'metric sublegs do not match exact source count')
    legs=[];order=[];native_hz=240;per=exact_index(rational(native_hz)/rational(plan['timing']['hz']),'native ticks per plan frame')
    start=witness['sublegs'][0]['f'][0]*per;initial_yaw=math.radians(actor['facing']);initial_R=A.rotation(initial_yaw);first=True;last=None
    for r,w in zip(ls,witness['sublegs']):
        exact(r,'action from_m to_m yaw_from_rad yaw_to_rad','metric subleg')
        need(r['action']==w['action'],'foreign/reordered source action')
        a=finite(r['from_m'],(3,));b=finite(r['to_m'],(3,));y0=r['yaw_from_rad'];y1=r['yaw_to_rad'];need(A.num(y0) and A.num(y1),'invalid metric facing')
        if first:
            need(np.array_equal(a[[0,2]],finite(actor['at'],(2,))) and abs(y0-initial_yaw)<1e-9 and np.max(np.abs(a+initial_R@offset-origin))<=1e-8,'initial loaded endpoint differs from exact source prop lift/actor metric opening')
        if last is not None:need(np.array_equal(a,last[0]) and y0==last[1],'metric route discontinuity')
        ok,why=N.segment(a[[0,2]],b[[0,2]],floor,*regs,margin);need(ok,why)
        if w['kind']=='turn':
            v=target-a[[0,2]];need(np.linalg.norm(v)>1e-8,'ambiguous coincident turn target');bearing=math.atan2(v[0],v[1]);need(abs(math.atan2(math.sin(y1-bearing),math.cos(y1-bearing)))<=1e-8,'turn yaw does not face exact named destination target')
        absolute=[i*per for i in w['f']];local=[i-start for i in absolute];order.append(dict(action=w['action'],kind=w['kind'],absolute_i=absolute))
        legs.append(dict(id=w['action'],kind=w['kind'],source_action=w['action'],i=local,from_m=a.tolist(),to_m=b.tolist(),yaw_from_rad=y0,yaw_to_rad=y1));first=False;last=(b,y1)
    b,y=last;final_origin=b+A.rotation(y)@offset;need(np.max(np.abs(final_origin-np.array([goal[0],peak,goal[1]])))<=1e-8,'terminal held geometry not aligned to exact destination placement')
    final_R=A.rotation(y-initial_yaw);need(all(N.clip(x,x,df) is not None for x in (base@final_R.T+final_origin)[:,[0,2]]),'turned material base outside exact destination support')
    spec=dict(format=A.PATH,object=obj,holder=who,hz=[native_hz,1],samples_n=legs[-1]['i'][1]+1,calibration_sha256=digest(cal),source_binding=dict(kind='source-bound-sublegs-draft',plan_sha256=plan['plan_sha256'],source_witness_sha256=digest(witness),ordered_sublegs_sha256=digest(legs),native_origin_i=start,source_actions=order,object_yaw_offset_rad=-initial_yaw),object_origin_in_holder_m=offset.tolist(),sublegs=legs,gravity_world_mps2=[0.,-A.G,0.],external_loads='NONE_DECLARED_DIAGNOSTIC')
    ref=A.trajectory(spec,cal,geometry)
    need(all(W.sha(Path(path).read_bytes())==intent['rig_sha256'][k] for k,path in rigs.items()),'source rig changed during authoring')
    return dict(format=OUTPUT,authority='SOURCE_AND_METRIC_DRAFT_ONLY',status='HOLD_NATIVE_ACTOR_TURN_UNPROVED',production_eligible=False,native_actor_accepted=False,source_turn_accepted=False,source_witness=witness,intent_sha256=digest(intent),path=spec,absolute_native_i=[start,start+spec['samples_n']-1],max_reference_torque_Nm=float(np.max(A.norm(ref['torque']))),geometry_status='CENTRE_CORRIDORS_AND_TERMINAL_BASES_ONLY',missing=['actual native articulated FK','actual material and sole patches','calibrated holder angular momentum','native body/object collision','independent approved source/world calibration'])
