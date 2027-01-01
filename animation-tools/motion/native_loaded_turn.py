"""Exact diagnostic source adapter for articulated loaded-turn candidate.
Never authorize a production stage or bypass a failed original F3 check.
"""
import copy
from motion import loaded_turn_author as AU
from plan import loaded_turn_source as LS
from world import rigid_angular as A
FORMAT='native-loaded-turn-intent-1'
FORMAT2='native-loaded-turn-intent-2'
def source_effects(plan,layout,w):
    from motion import stage as ST
    from grey3d.motion3_clock import rational,exact_index,integer
    per=exact_index(rational(ST.HZ)/rational(plan['timing']['hz']),'native source ratio')
    def at(f):return integer(f,'source frame')*per
    phases={}
    for key,verb in (('grip','grab'),('lift','prop_lift'),('put_down','prop_place'),('release','release')):
        aid=w[key];t=plan['timing']['actions'][aid];supplied=(layout.get('requests',{}).get(aid,{}) or {}).get('motion_phases',{})
        phases[aid]=dict(effect=at(t['effect']),phases=ST.straight_prop_phases(verb,t,at,supplied))
    return dict(format='native-turn-source-effects-1',plan_sha256=A.digest(plan),witness_sha256=A.digest(w),actions=phases)
def contract(plan,layout,rigs,geometry,cal,intent,first_feet,body_calibration,*,source_aligned=False):
    a=AU.author(plan,layout,rigs,geometry,cal,intent);c=dict(format=FORMAT2 if source_aligned else FORMAT,author=a,geometry=geometry,calibration=cal,intent=intent,first_feet=first_feet,body_calibration=body_calibration)
    if source_aligned:c['source_effects']=source_effects(plan,layout,a['source_witness'])
    return c
def stage_witness(plan,L,reach_id):
    c=L['native_loaded_turn'];v=c.get('format');A.need(v in (FORMAT,FORMAT2),'unsupported native loaded turn contract')
    A.exact(c,'format author geometry calibration intent first_feet body_calibration'+(' source_effects' if v==FORMAT2 else ''),'native loaded turn contract')
    w,why=LS.witness(plan,reach_id)
    if w is None:return None
    base={k:v for k,v in L.items() if k!='native_loaded_turn'}
    a=c['author'];p=a['path'];i=c['intent']
    A.need(a['status']=='HOLD_NATIVE_ACTOR_TURN_UNPROVED' and a['source_witness']==w and p['source_binding']['source_witness_sha256']==A.digest(w) and a['intent_sha256']==A.digest(i) and i['layout_sha256']==A.digest(base) and i['plan_sha256']==A.digest(plan),'stale source/metric turn author binding')
    if v==FORMAT2:A.need(c['source_effects']==source_effects(plan,base,w),'stale exact source effects')
    feet=c['first_feet'];A.need(type(feet) is dict and set(feet)=={x['action'] for x in w['sublegs'] if x['kind']=='translate'} and all(x in ('L','R') for x in feet.values()),'exact metric first foot per translated leg required')
    return w
def leg_params(c,id):
    a=c['author'];p=a['path'];l=next(x for x in p['sublegs'] if x['source_action']==id);return dict(leg=l,ground_surface=a['source_witness']['ground_surface'],first_foot=c['first_feet'].get(id))
def rederive(data,rigs,stage=None):
    A.exact(data,'plan layout contract','exact source turn stage payload');p,l,c=(data[k] for k in ('plan','layout','contract'))
    w=stage_witness(p,dict(l,native_loaded_turn=c),c['intent']['reach']);A.need(w is not None,'source native turn witness missing')
    a=AU.author(p,l,rigs,c['geometry'],c['calibration'],c['intent']);A.need(a==c['author'],'actual independently rederived angular author differs')
    if stage is not None:
        from motion import stage as ST
        A.need(ST.from_plan(p,dict(l,native_loaded_turn=c))==stage,'actual native stage differs from exact source/metric rederive')
    return c
def stage(plan,layout,rigs,geometry,cal,intent,first_feet,body_calibration,*,source_aligned=False):
    from motion import stage as ST
    c=contract(plan,layout,rigs,geometry,cal,intent,first_feet,body_calibration,source_aligned=source_aligned)
    s=ST.from_plan(plan,dict(layout,native_loaded_turn=c));return s
