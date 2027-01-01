"""Source-bounded indicative index-finger point toward an inert fixture.

Exact told gesture only, not aim/weapon operation, user/actor tracking,
touching, grabbing, loaded arm, or contact. Independently authored draft
arm and full digit rotations plus a named passive fixture material point.
Native FK independently verifies the source gesture and actual finite
fixture, not a free-space target or label. No real source/force/visual claim.
"""
import math,re
from fractions import Fraction
import numpy as np
from motion import hand_transition as HT
FORMAT='stationary-hand-point-1';PARAM='hand_point';PHASES=('prepare','extend','hold','return')
HEX=re.compile('[0-9a-f]{64}\\Z')
# Deliberately constrained to benign source-identified fixed fixtures;
# other objects/people and already-held objects are unsupported.
FIXTURES=frozenset(('shelf','bench','table','door','window','counter','cabinet','desk','bookcase'))
ARM={'shoulder':{'flex','abd','rot'},'elbow':{'flex','pron'},'wrist':{'flex','dev'}}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def num(x):return type(x) in (int,float) and math.isfinite(x)
def sha(x):
    from motion import worker as W
    return W.sha(W.canon(x))
def geometry(t):return sha({k:t[k] for k in ('shape','at')})
def valid(q):
    keys={'format','plan_sha256','source_hz','action','actor','hand','surface','rig_sha256','target','target_geometry_sha256','target_local_m','pose_deg','digits_deg','hold_end_f','evidence'}
    need(type(q) is dict and set(q)==keys and q['format']==FORMAT,'exact independently authored indicative point metric required')
    need(all(type(q[k]) is str and q[k] for k in ('actor','action','target','surface')) and q['hand'] in ('L','R') and all(type(q[k]) is str and HEX.fullmatch(q[k]) for k in ('plan_sha256','rig_sha256','target_geometry_sha256')),'invalid exact source actor/hand/rig/fixture identity')
    need(type(q['source_hz']) is list and len(q['source_hz'])==2 and all(type(x) is int and x>0 for x in q['source_hz']) and type(q['hold_end_f']) is int and q['hold_end_f']>=0 and type(q['target_local_m']) is list and len(q['target_local_m'])==3 and all(num(x) for x in q['target_local_m']),'explicit exact source clock and finite target fixture local point required')
    p=q['pose_deg'];need(type(p) is dict and set(p)==set(ARM) and all(type(p[j]) is dict and set(p[j])==v and all(num(a) for a in p[j].values()) for j,v in ARM.items()),'exact full arm movement roster required')
    d=HT.validate(q['hand'],q['digits_deg']);need(d,'explicit complete digit rotations needed')
    side=q['hand'];need(all(abs(d[side+'index'+str(i)]['flex'])<=3 for i in (1,2,3)) and all(sum(d[side+f+str(i)]['flex'] for i in (1,2,3))>=60 for f in ('middle','ring','little')),'point requires explicit extended index and curled other fingers')
    e=q['evidence'];need(type(e) is dict and set(e)=={'kind','sha256','description'} and e['kind'] in ('synthetic-fixture','metric-draft') and type(e['sha256']) is str and HEX.fullmatch(e['sha256']) and type(e['description']) is str and e['description'].strip(),'independent explicit draft pose/fixture evidence needed')
    return q
def source(P,a,q):
    q=valid(q);p=P['opening']['people'][a['actor']];target=next(x for x in P['props'] if x['id']==a['target'])
    need(q['plan_sha256']==P['plan_sha256'] and q['source_hz']==P['timing']['hz'] and q['actor']==a['actor'] and q['action']==a['id'] and q['surface']==p['support'] and q['target']==target['id'] and a.get('hand')==q['hand']+'hand','stale/foreign source indicative point')
    need(a['role']=='told' and a['verb']==a['read_as']=='point' and a['prov']['kind']=='source' and a['prov']['quote'].casefold() in ('point','points','pointed','pointing') and not any(a.get(k) for k in ('recipient','target_part','mutual')),'only expressly told one-hand indicative point, never aim, weapon, touch or ambiguous gesture')
    need(target['kind']=='fixed' and target['name'].casefold() in FIXTURES and target['prov']['kind']=='source' and not target.get('owner'),'only exact source-named passive benign fixed target fixture')
    e=next(x for x in P['reader']['events'] if x['id']==a['event']);need(e['verb']=='point' and e['actor']==a['actor'] and e['target']==target['id'] and e['quote'].casefold()==a['prov']['quote'].casefold() and e['own_hand']=={'L':'left','R':'right'}[q['hand']] and e.get('already') is False and not e.get('recipient'),'source reader exact gesture/target/hand differs')
    need(p['posture']=='standing' and p['balance']=='steady' and p['conscious'] is True and p['present'] is True and not any(p.get('hands',{}).values()) and not p.get('held_by'),'only conscious unloaded stationary source point supported')
    T=P['timing']['actions'][a['id']];a0,b=T['f'];s,e=T['phases']['action'];h=q['hold_end_f'];hz=Fraction(*q['source_hz'])
    need(T['effect']==e and a0<s<e<h<=T['phases']['contact'][1] and h<b and all(Fraction(y-x)/hz>=Fraction(1,5) for x,y in ((s,e),(e,h),(h,b))),'exact source point phases/time too brief')
    for x in P['actions']:
        if x['id']==a['id']:continue
        u,v=P['timing']['actions'][x['id']]['f']
        need(x.get('target')!=target['id'] or x['verb'] in ('wait','look','notice','point'),'target fixture manipulation is not a static point')
        if x['actor']==a['actor']:need(max(a0,u)>=min(b,v),'overlapping source action requires coupled performance solve')
    return dict(zip(PHASES,([a0,s],[s,e],[e,h],[h,b])))
def stage_record(S,r):
    from motion import actions as A
    q=valid(r['params'][PARAM]);need(set(r['params'])=={PARAM} and r['verb']=='point' and r['actor']==q['actor'] and r['id']==q['action'] and q['plan_sha256']==S['source']['plan_sha256'] and r['part']==q['hand'] and r.get('target')=={'thing':q['target']} and r.get('recipient') is None,'native gesture source actor/hand/target differs')
    person=next(p for p in S['people'] if p['id']==r['actor']);target=next(t for t in S['things'] if t['id']==q['target'])
    need(person['surface']==q['surface'] and any(s['id']==q['surface'] for s in S['surfaces']),'finite stationary support absent')
    need(geometry(target)==q['target_geometry_sha256'] and target['at'].get('surface') and 'held_by' not in target['at'] and target['shape']['kind']=='box','exact static box fixture geometry required')
    ph=A.phases(r);src=r['source_phases'];hz=Fraction(*S['hz']);per=hz/Fraction(*q['source_hz'])
    need(per.denominator==1 and ph['extend']==src['action'] and ph['hold'][1]==q['hold_end_f']*per and ph['hold'][1]<=src['contact'][1] and all(Fraction(ph[k][1]-ph[k][0])/hz>=Fraction(1,5) for k in PHASES[1:]),'native source point timing/hold differs')
    return q
def ease(u):
    u=min(1.,max(0.,float(u)));return u*u*u*(10-15*u+6*u*u)
def pose_at(q,ph,k,rest):
    side=q['hand'];s,e=ph['extend'];h,b=ph['return'];alpha=0. if k<=s else ease((k-s)/(e-s)) if k<e else 1. if k<=h else 1-ease((k-h)/(b-h))
    base={side+'shoulder':dict(flex=0.,abd=0.,rot=0.),side+'elbow':dict(flex=rest,pron=0.),side+'wrist':dict(flex=0.,dev=0.)}
    out={j:{k:float(v+(q['pose_deg'][j[1:]][k]-v)*alpha) for k,v in a.items()} for j,a in base.items()};out.update(HT.blend(side,q['digits_deg'],alpha));return out
def native(B,W,r):
    from motion import actions as A
    import skeleton as SK
    q=valid(r['params'][PARAM]);a,b=r['i'];ph=A.phases(r);target=W.things[q['target']]
    need(B.skeleton_sha256==q['rig_sha256'] and target.holder0 is None and target.start is not None and geometry(target.raw)==q['target_geometry_sha256'],'stale or moved exact actor/fixture geometry')
    need(B.loose_from is None and not B.grips and not B.holds_me and not B.spans and not any(B.arm[s]['goals'] for s in 'LR') and np.all(B.push[a:b+1]==1) and not np.any(abs(B.crouch[a:b+1])>.01),'point requires unloaded empty-handed standing')
    for s in 'LR':
        st=B.stance(s,a);need(st and st['b']>=b and st['surface']==q['surface'] and st['mode']=='plant' and st.get('path') is None,'point requires unchanged two-foot material support')
    for j,m in pose_at(q,ph,ph['extend'][1],B.M['elbow_rest']).items():
        for k,v in m.items():
            l=SK.limit(j,k);need(l.lo<=v<=l.hi,'actual draft point exceeds original joint limits')
    B.hand_points.append(dict(i=[a,b],metric=q,phases=ph));B.state(r,'points toward fixture',r['target'])
    W.declare('requests.'+r['id']+'.hand_point',dict(hand=q['hand'],target=q['target'],source_effect_i=ph['extend'][1],evidence=q['evidence']),'explicit numerical indicative index gesture to fixed benign fixture; source/physical/visual authority held')
def intersects(origin,direction,solid):
    # Entirely local finite fixture membership check; no moving target or
    # control feedback, no line/trajectory beyond this static gesture.
    lo=0.;hi=float('inf')
    for n,b in zip(solid.normals,solid.offsets):
        v=float(n@direction);u=float(b-n@origin)
        if abs(v)<1e-10:
            if u<0:return False
        elif v>0:hi=min(hi,u/v)
        else:lo=max(lo,u/v)
        if hi<lo:return False
    return hi>=lo>=0 and math.isfinite(hi)
def measure(M,S,base):
    from gates import temporal as T,support as SUP
    from motion import solve as SOL
    import skeleton as SK
    N=T.Motion(M,base);K=SUP.Contacts(N);world=SOL.World(S);out={};objects={o['id']:o for o in M['objects']}
    for r in S['requests']:
        if r['verb']!='point':continue
        q=stage_record(S,r);w=r['actor'];s=q['hand'];a,b=r['i'];ph=r['phases'];e,h=ph['hold'];obj=q['target'];thing=world.things[obj]
        need(M['skeletons'][w]['sha256']==q['rig_sha256'] and all(N.need[w][a:b+1]) and obj in K.solids,'actual source actor/rig/finite fixture absent')
        o=objects[obj];need(o['static'] is True and len(o['transforms'])==1 and np.max(abs(np.asarray(o['transforms'][0]['p'])-thing.start))<=2e-6 and np.max(abs(np.asarray(o['transforms'][0]['q'])-[1.,0.,0.,0.]))<=2e-6,'actual source fixture moved')
        expected=dict(thing.surfaces());actual={v['id']:v['local'] for v in M['surfaces'] if v['object']==obj}
        need(set(expected)==set(actual) and all(np.max(abs(np.asarray(expected[k])-np.asarray(actual[k])))<=2e-6 for k in expected),'actual finite named fixture geometry differs')
        solid=K.solids[obj];target=np.asarray(q['target_local_m']);need(np.max(solid.normals@target-solid.offsets)<=1e-6,'authored gesture target point outside exact source fixture')
        J=N.joint;rot=N.turn[w];tip=J(w,s+'index4');origin=J(w,s+'index1');direction=tip-origin;length=np.linalg.norm(direction,axis=1);direction=direction/length[:,None];d=(target+thing.start)-tip;dist=np.linalg.norm(d,axis=1)
        need(np.min(dist[e:h+1])>.25,'point may not touch target or use nearby contact')
        cos=np.sum(direction*d,axis=1)/dist;need(np.min(cos[e:h+1])>=math.cos(math.radians(12)) and all(intersects(tip[k]-thing.start,direction[k],solid) for k in range(e,h+1)),'actual extended index does not indicate the exact finite source fixture')
        rest=12.;error=0.
        for k in range(a,b+1):
            for j,ang in pose_at(q,ph,k,rest).items():
                measured,off=SK.movements(j,rot[T.PARENT[j]][k].T@rot[j][k]);need(off<.02 and set(ang)<=set(measured),'actual point joint cannot be expressed in known axes')
                error=max(error,*(abs(measured[m]-ang.get(m,0.)) for m in measured))
        need(error<=.05,'actual arm/digit pose differs from independent source-conditioned gesture trajectory')
        sk=N.skeleton[w];offsets=sk.offsets
        idx_len=sum(np.linalg.norm(offsets[s+'index'+str(k)]) for k in (2,3,4));need(min(length[e:h+1])/idx_len>=.97,'actual index is not extended')
        curl={};
        for f in ('middle','ring','little'):
            total=sum(np.linalg.norm(offsets[s+f+str(k)]) for k in (2,3,4));v=np.linalg.norm(J(w,s+f+'4')-J(w,s+f+'1'),axis=1)/total;curl[f]=float(np.max(v[e:h+1]));need(curl[f]<.94,'actual other fingers not curled')
        drift=max(float(np.max(np.linalg.norm(J(w,x+'ankle')[a:b+1]-J(w,x+'ankle')[a],axis=1))) for x in 'LR');need(drift<=.001,'actual point shifted planted foot')
        for x in 'LR':need(sum(c['mode']=='plant' and c['a'].get('actor')==w and c['a'].get('patch')==x+'sole' and c['b'].get('surface')==q['surface'] and c['i']['hold'][0]<=a<=b<=c['i']['hold'][1] for c in M['contacts'])==1,'actual stationary point finite support missing')
        for c in M['contacts']:
            if max(a,c['i']['hold'][0])<=min(b,c['i']['hold'][1]):need(not ((c['a'].get('actor')==w and c['b'].get('object')==obj) or (c['b'].get('actor')==w and c['a'].get('object')==obj)),'point cannot acquire or contact target')
        out[r['id']]=dict(status='PROVISIONAL_ACTUAL_INDICATIVE_POINT',production_eligible=False,hand=s,target=obj,source_effect_i=e,hold_end_i=h,worst_angle_deg=float(np.degrees(np.arccos(np.clip(min(cos[e:h+1]),-1.,1.)))),min_fixture_distance_m=float(min(dist[e:h+1])),max_curl_ratio=curl,max_actual_joint_error_deg=error,foot_drift_m=drift,holds='INDEPENDENT_SOURCE_BODY_HAND_FORCE_MATERIAL_VISUAL')
    return out
