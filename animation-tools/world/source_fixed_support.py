"""Exact source fixed-support role mapping, not new geometry/force evidence.

Only a supported-reach/lift witness independently rederived from the sealed
source plan permits a source fixed prop to be a real static world object rather
than a movable stage thing. Keep both source identities and finite surface IDs.
"""
from plan import schema as PS,approach

def need(ok,msg):
    if not ok:raise ValueError(msg)
def index(rows,label):
    D={q['id']:q for q in rows};need(len(D)==len(rows),'duplicate '+label);return D
def same(a,b):return PS.sha(a)==PS.sha(b)

def derive(P,S):
    need(P['plan_sha256']==PS.sha({k:v for k,v in P.items() if k!='plan_sha256'}) and S['source']['plan_sha256']==P['plan_sha256'],'stale source support plan/stage')
    Q=index(P['props'],'source props');things=index(S['things'],'stage things');objects=index(S['objects'],'stage objects');surfaces=index(S['surfaces'],'stage surfaces');req=index(S['requests'],'stage requests')
    need(set(things)<=set(Q) and not (set(things)&set(objects)),'foreign/aliased movable source prop')
    missing=set(Q)-set(things);fixed={};transport={}
    def role(pid,sid,w,kind):
        need(pid in missing and Q[pid]['kind']=='fixed' and pid in objects and objects[pid]['static'] is True,'source support is not exact static fixed object '+pid)
        need(sid in surfaces and surfaces[sid]['object']==pid,'source support lacks exact named finite surface '+pid)
        r=dict(id=pid,role='FIXED_SOURCE_SUPPORT_WORLD_OBJECT',surface=sid,source_relation=w,relation_kind=kind,metric_source_approval=False)
        need(pid not in fixed or same(fixed[pid],r),'ambiguous source fixed support '+pid)
        fixed[pid]=r
    from motion import passive_support as PP
    passive=PP.scope(P,S.get(PP.PARAM,{}))
    if passive:
        PP.stage_record(S)
        for pid,z in passive.items():
            w=dict(format='passive-support-source-1',claim=z['claim'],target=z['claim']['target'],support=pid)
            role(pid,z['top']['id'],w,'passive-opening')
    for r in req.values():
        sc=r.get('params',{}).get('supported_contact')
        if sc is None:continue
        w=sc.get('source_relation');need(isinstance(w,dict) and isinstance(w.get('reach'),str),'missing exact source support witness')
        expected,_=approach.supported_lift(P,w['reach'])
        if expected is None:
            expected,_=approach.supported_reach(P,w['reach'])
            if expected is None and S.get('native_loaded_turn'):
                from motion import native_loaded_turn as NLT
                z=S['native_loaded_turn'];need(same(z['plan'],P),'foreign loaded-turn source plan')
                expected=NLT.stage_witness(P,dict(z['layout'],native_loaded_turn=z['contract']),w['reach'])
        need(expected is not None and same(expected,w) and r['id']==w['grip'] and r['verb']=='grab' and r['actor']==w['actor'],'foreign/resealed supported-contact witness')
        support=w.get('source_support',w.get('support'));role(support,sc['surface'],w,'source')
        if w.get('destination_support') is not None:
            dest=w['destination_support'];place=req.get(w['put_down']);need(place is not None and place['verb']=='prop_place','missing exact native placement request')
            if dest!=support:role(dest,place['params']['destination_surface'],w,'destination')
            else:need(place['params']['destination_surface']==sc['surface'],'same source support uses different destination surface')
            transport[w['lift']]='prop_lift';transport[w['put_down']]='prop_place'
            if w.get('carry') is not None:transport[w['carry']]='prop_carry'
            for leg in w.get('sublegs',[]):transport[leg['action']]='prop_route_leg'
    need(set(fixed)==missing,'source prop omitted without exact fixed-support relation')
    # No movable/held semantic support can escape by being labeled world.
    V=PS.View(P)
    for pid in fixed:
        initial=P['opening']['things'][pid]
        need(initial.get('held_by') is None and initial.get('motion')=='still','source fixed support opens held/moving')
        for st in [P['opening'],*(V.after[i] for i in V.order)]:
            q=st['things'][pid]
            need(q.get('held_by') is None and q.get('motion')=='still' and q.get('at')==initial.get('at') and q.get('condition')==initial.get('condition'),'fixed source support semantic state changes '+pid)
    return dict(fixed=fixed,transport=transport,movable=sorted(things))

def verify_native_supports(S,M,roles):
    objects=index(S['objects'],'stage objects');native=index(M['objects'],'native objects')
    surfaces=index(S['surfaces'],'stage surfaces');ns=index(M['surfaces'],'native surfaces')
    for pid,r in roles['fixed'].items():
        a=objects[pid];b=native.get(pid);sid=r['surface']
        need(b is not None and b.get('static') is True and b.get('transforms')==[dict(p=a['p'],q=a['q'])],'native fixed source support transform changed '+pid)
        need(sid in ns and same(ns[sid],surfaces[sid]),'native fixed source support surface changed '+pid)
    if S.get('passive_supports'):
        from motion import passive_support as PP
        PP.native_geometry(S,M)
    return True

def owner_conflicts(P,M,roles,states,clock):
    """Measured native grip-state identity vs independently replayed source.
    A terminal release or camera cut may not invent/erase a holder."""
    from world import actor_state as ACT
    findings=[]
    for pid in roles['movable']:
        fixed={k:v['surface'] for k,v in roles['fixed'].items() if v['source_relation']['target']==pid and v['source_relation']['format'] in ('supported-reach-source-1','supported-lift-source-1','supported-loaded-turn-source-1','passive-support-source-1')}
        src=M.get('things',{}).get(pid,{}).get('grip_state')
        # Existing exact fixed source contact implies a complete native
        # support/holder ledger obligation, even when stationary and held.
        # Generic prop without that canonical source role stays unproved;
        # do not invent a native contact track for it.
        if src is None and not fixed:continue
        rows=ACT.partition(clock,src,pid+' native grip/support state') if src is not None else [None]*clock.samples_n
        prev=None
        for i,(native,scene) in enumerate(zip(rows,states)):
            want=scene['things'][pid].get('held_by');want=want[0] if isinstance(want,(list,tuple)) else want
            actual=native.get('holder') if native is not None else None;hand=native.get('hand') if native is not None else None
            sides=[h[0] for h,q in scene['people'][want]['hands'].items() if q==pid] if want else []
            if native is not None:need(('holder' in native and 'hand' in native) and ((actual is None and hand is None) or (actual in scene['people'] and hand in ('L','R'))),'invalid native grip-state holder/side')
            location=scene['things'][pid].get('at')
            support_known=bool(fixed) and (location in fixed or location in scene['people'])
            desired_support=fixed.get(location) if support_known else None
            if native is not None and actual==want and (want is None or hand in sides) and (not support_known or ('support' in native and native['support']==desired_support)):prev=None;continue
            evidence=dict(prop=pid,source_owner=want,source_sides=sorted(sides),native_owner=actual,native_side=hand,native_support=native.get('support') if native is not None else None,source_support=desired_support,source_support_known=support_known)
            if native is None or (support_known and 'support' not in native):evidence['native_state_missing']=True
            if prev is not None and prev['i'][1]==i-1 and set(prev)==set(evidence)|{'i'} and all(prev[k]==v for k,v in evidence.items()):prev['i'][1]=i
            else:prev=dict(**evidence,i=[i,i]);findings.append(prev)
    return findings
