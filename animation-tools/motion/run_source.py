"""Exact diagnostic source run/sprint/slip scope; independent motion readback.

A shared callable is not a shared physical result. General run geometry may
show actual flight, but neither sprint-specific athletic capacity nor contact
friction/force/material is independently approved here.
"""
import hashlib,sys
from pathlib import Path
from motion import stage as ST, actions as A
from world import source_state_effects as SSE
from grey3d.motion3_clock import rational,exact_index

def need(ok,why):
    if not ok:raise ValueError(why)

def derive(P,reading,S,a):
    _,events,told,independent=SSE.event_map(P['source'],P,reading)
    need(independent and a['event'] in events and told[a['event']]==a,'exact independent told locomotion event required')
    e=events[a['event']];v=e['verb'];need(v in ('run','slip'),'unsupported locomotion role')
    per=exact_index(rational(ST.HZ)/rational(P['timing']['hz']),'source native clock ratio')
    t=P['timing']['actions'][a['id']];ph={k:[x*per for x in w] for k,w in t['phases'].items()}
    who=a['actor'];span=[x*per for x in t['f']];target=a.get('target')
    row=dict(source_event=e['id'],source_quote=e['quote'],source_unit=e['unit'],source_span=a['prov']['span'],source_actor=who,source_target=target,
        source_verb=v,source_manner=a['manner'],native_i=span,native_effect_i=t['effect']*per,native_source_phases=ph,
        requested_style='EXACT_SOURCE_LEXEME_RETAINED',source_force_verified=False,source_material_verified=False,physical_motion_verified=False,production_ready=False)
    if S is None:return dict(row,stage_binding=None)
    need(S['source']['plan_sha256']==P['plan_sha256'] and ST.clock(S).terminal_i==P['timing']['frames']*per,'foreign stage plan/clock')
    rs=[q for q in S['requests'] if q['id']==a['id']];need(len(rs)==1,'missing/duplicate source request')
    q=rs[0];need((q['verb'],q['actor'],q['i'],q.get('source_phases'))==(v,who,span,ph),'native verb/actor/clock/source phases differ')
    people=[x for x in S['people'] if x['id']==who];need(len(people)==1,'missing/duplicate actor');p=people[0]
    ss=[x for x in S['surfaces'] if x['id']==p['surface']];need(len(ss)==1,'missing finite source support')
    s=ss[0]
    from plan import schema as PS
    need(PS.View(P).before[a['id']]['people'][who]['support']==s['id'],'stage support differs from independently replayed source support')
    if v=='run':
        route=q.get('target');need(isinstance(route,dict) and (ST.vec(route.get('place'),2) or ST.vec(route.get('point'),3) or ST.number(route.get('distance')) and route['distance']>0),'no exact metric run route')
        need(target is None,'named destination requires separate exact route evidence; raw metric target not source qualification')
        need('forward' in a['manner'] and 'distance' in route and set(route)=={'distance'},'unsupported source run direction/route geometry')
        need(q.get('part') in (None,'L','R'),'invalid first foot')
        need(not q.get('params'),'continuous gait or other authored overrides require distinct diagnostic contract')
    else:
        need(target in (None,s['id']),'named source slip support differs from stage')
        need(q.get('target') is None,'foreign slip target')
        need(q.get('part') in (None,'L','R'),'invalid slide foot')
    return dict(row,source_or_stage_unresolved=S.get('unresolved',[]),stage_binding=dict(request=q,skeleton=p['skeleton'],support=s['id'],friction=s.get('friction'),metric_geometry=s['local']),physical_status='HOLD_ACTUAL_KINEMATICS_AND_INDEPENDENT_CALIBRATION')

def measure(P,reading,S,a,M,base,rig_paths):
    """Read actual native joints/contact geometry, not producer witness labels."""
    row=derive(P,reading,S,a)
    need(not row['source_or_stage_unresolved'],'unresolved source/stage may not receive a measured diagnostic source proof')
    import numpy as np
    root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'gates')) if str(root/'gates') not in sys.path else None
    import temporal,support,grasp
    from motion.solve import stage_sha
    need(M['parents']['stage']==stage_sha(S),'foreign native motion semantic stage pin')
    w=row['source_actor'];rig_key=row['stage_binding']['skeleton'];need(rig_key in rig_paths,'exact stage-selected rig file absent')
    rig=Path(rig_paths[rig_key]);ref=M['skeletons'][w];need(ref['sha256']==hashlib.sha256(rig.read_bytes()).hexdigest() and (Path(base)/ref['path']).resolve()==rig.resolve(),'native rig differs from exact stage-selected rig file')
    obs=temporal.Motion(M,base);need(obs.n==ST.clock(S).samples_n and obs.hz==float(ST.clock(S).hz),'foreign native motion clock')
    w=row['source_actor'];need(w in obs.actors and w in obs.skeleton,'actual rig/actor absent')
    findings=[f for check in (temporal,support,grasp) for f in check.check(M,base=base)]
    failed=[dict(rule=f['rule'],entity=f.get('entity'),observed=f.get('observed')) for f in findings if f['verdict']=='FAIL']
    if failed:return dict(row,kinematic_status='FAIL_NATIVE_MEASURED',failures=failed)
    K=support.Contacts(obs);U=support.Units(obs,K);under,known=U.under((w,));C=U.centre((w,));a0,b0=row['native_i'];need(np.all(obs.need[w][a0:b0+1]),'actor not present throughout source action')
    if row['source_verb']=='run':
        air=known & ~np.array([bool(q) for q in under]);x,y=row['native_source_phases']['action'];flights=[]
        for lo,hi in support.runs(air):
            if not (x<=lo<=hi<=y):continue
            if (hi-lo)/obs.hz<.04:continue
            vy,side,uncertainty=support.free_fall(obs,C,lo,hi)
            flights.append(dict(native_i=[lo,hi],vertical_mps2=float(vy),side_mps2=float(side),uncertainty_mps2=float(uncertainty),nominal_ballistic=bool(abs(vy+A.G)<=.5 and side<=.5)))
        measured=bool(flights) and all(f['nominal_ballistic'] for f in flights)
        return dict(row,kinematic_status='NOMINAL_SOURCE_RUN_FLIGHT_MEASURED' if measured else 'HOLD_NO_EXACT_SOURCE_RUN_FLIGHT',measured_flights=flights,peak_com_speed_mps=float(np.linalg.norm(np.diff(C[x:y+1],axis=0),axis=1).max()*obs.hz),sprint_specific_verified=False,physical_force_verified=False)
    slides=[]
    for c in M.get('contacts',[]):
        if c.get('mode')!='slide':continue
        for e,o in ((c['a'],c['b']),(c['b'],c['a'])):
            if e.get('actor')!=w or o.get('surface')!=row['stage_binding']['support']:continue
            lo,hi=c['i']['hold']
            if not (a0<=lo<hi<=b0):continue
            part=e.get('part')
            if e.get('patch') not in ('Lsole','Rsole'):continue  # auxiliary touches cannot duplicate the primary sole
            need(part in ('Lfoot','Rfoot') and e['patch']==part[0]+'sole','slide must name exact primary foot/sole')
            # The exact contact's geometry has been independently checked by
            # SUP06 above; keep its REVIEW status rather than claim force.
            pts=obs.joint(w,part[0]+'heel')[lo:hi+1]
            slides.append(dict(contact=c['id'],native_i=[lo,hi],heel_travel_m=float(np.linalg.norm(pts[-1]-pts[0])),source_effect_exact=lo==row['native_effect_i']))
    return dict(row,kinematic_status='HOLD_SLIDE_INDEPENDENT_REVIEW' if slides else 'HOLD_NO_EXACT_SOURCE_SLIDE',measured_slides=slides,physical_force_verified=False)
