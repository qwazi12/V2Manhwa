"""Exact diagnostic source adapter for articulated loaded-turn candidate.
Never authorize a production stage or bypass a failed original F3 check.
"""
import copy
from motion import loaded_turn_author as AU
from plan import loaded_turn_source as LS
from world import rigid_angular as A
FORMAT='native-loaded-turn-intent-1'
def stage_witness(plan,L,reach_id):
    c=L['native_loaded_turn'];A.exact(c,'format author geometry calibration intent first_feet body_calibration','native loaded turn contract')
    A.need(c['format']==FORMAT,'unsupported native loaded turn contract')
    w,why=LS.witness(plan,reach_id)
    if w is None:return None
    base={k:v for k,v in L.items() if k!='native_loaded_turn'}
    a=c['author'];p=a['path'];i=c['intent']
    A.need(a['status']=='HOLD_NATIVE_ACTOR_TURN_UNPROVED' and a['source_witness']==w and p['source_binding']['source_witness_sha256']==A.digest(w) and a['intent_sha256']==A.digest(i) and i['layout_sha256']==A.digest(base) and i['plan_sha256']==A.digest(plan),'stale source/metric turn author binding')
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
def stage(plan,layout,rigs,geometry,cal,intent,first_feet,body_calibration):
    from motion import stage as ST
    a=AU.author(plan,layout,rigs,geometry,cal,intent);c=dict(format=FORMAT,author=a,geometry=geometry,calibration=cal,intent=intent,first_feet=first_feet,body_calibration=body_calibration)
    s=ST.from_plan(plan,dict(layout,native_loaded_turn=c));return s
