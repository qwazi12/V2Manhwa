"""Exact source-bounded unloaded body turn toward a named stationary target.

The source decides WHO and WHERE TO FACE, not arbitrary body angles. Native
support geometry determines finite planted steps. Exact scene target positions
are independent metric inputs; force/pressure and real source remain held.
"""
import math
import numpy as np
FORMAT='grounded-target-turn-1';PARAM='grounded_target_turn'
def need(x,msg):
    if not x:raise ValueError(msg)
def seal(x):return type(x) is str and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def valid(m):
    need(type(m) is dict and set(m)=={'format','plan_sha256','actor','action','target','surface','rig_sha256','evidence'} and m['format']==FORMAT,'exact independent target turn metric contract required')
    need(seal(m['plan_sha256']) and seal(m['rig_sha256']) and all(type(m[v]) is str and m[v] for v in ('actor','action','target','surface')),'invalid source or metric role')
    e=m['evidence'];need(type(e) is dict and set(e)=={'kind','sha256','description'} and e['kind'] in ('synthetic-fixture','metric-draft') and seal(e['sha256']) and type(e['description']) is str and e['description'].strip(),'exact independent target turn calibration evidence required')
    return m
def source(plan,action,m,target,layout):
    valid(m);actor=action['actor'];opening=plan['opening']['people'][actor];obj=action['target']
    need(m['plan_sha256']==plan['plan_sha256'] and m['actor']==actor and m['action']==action['id'] and m['target']==obj and m['surface']==opening['support'],'stale/foreign target turn source or role')
    need(action['verb']=='turn' and action['role']=='told' and action['prov']['kind']=='source' and action.get('recipient') is None and action.get('target_part') is None and obj in plan['opening']['things'],'only explicit unloaded body turn toward a named stationary prop')
    ev=next(e for e in plan['reader']['events'] if e['id']==action['event'])
    need(ev['actor']==actor and ev['verb']=='turn' and ev['target']==obj and ev['already'] is False and ev['quote']==action['prov']['quote'] and ev['quote'].casefold() in ('turn','turns','turned','turning'),'source ordinary target turn event differs or requests unsupported spin/whirl')
    need('toward '+obj in action['manner'],'exact told toward-target relation required; ambiguous angle or spin remains held')
    need(target=={'thing':obj},'metric target must be exact named source prop, not a coordinate/facing override')
    state=plan['opening']['things'][obj]
    need(state['at']==opening['support'] and state['motion']=='still' and state['held_by'] is None and opening['posture']=='standing' and opening['present'] is True and opening['conscious'] is True and not any(opening['hands'].values()),'unsupported loaded/opening posture or nonstationary target')
    t=layout['things'][obj]
    need(t.get('at',{}).get('surface')==m['surface'] and set(t['at'])=={'surface','p'} and layout['people'][actor]['surface']==m['surface'],'exact stationary target/actor finite support required')
    for a in plan['actions']:
        if a['id']==action['id']:continue
        need(a.get('target')!=obj or a['verb'] in ('wait','look','notice','turn'),'stationary named target has source handling/motion')
        if a['actor']==actor:need(a['verb'] in ('wait','look','notice','breathe'),'target turn with another body/load action remains held')
    T=plan['timing']['actions'][action['id']];a,b=T['f'];start,end=T['phases']['action']
    need(a<start<end==T['effect']<b,'exact source anticipation/turn/effect/hold clock required')
    return [start,end]
def stage_record(stage,r):
    m=valid((r.get('params') or {}).get(PARAM));need(set(r['params'])=={PARAM,'grounded_turn_i'} and m['plan_sha256']==stage['source']['plan_sha256'] and m['actor']==r['actor'] and m['action']==r['id'] and r['target']=={'thing':m['target']},'native target turn source/role differs')
    p=next(x for x in stage['people'] if x['id']==r['actor']);t=next(x for x in stage['things'] if x['id']==m['target'])
    need(p['surface']==t['at'].get('surface')==m['surface'] and p['posture']=='standing' and set(t['at'])=={'surface','p'},'native target turn finite stationary support differs')
    a,b=r['i'];s,e=r['source_phases']['action'];need(all(type(v) is int for v in (a,b,s,e)) and a<s<e<b and r['params']['grounded_turn_i']==[s,e] and not r.get('phases') and not r.get('part'),'native turn source clock or override differs')
    return m,s,e
def prepare(B,W,r):
    m,a,b=stage_record(W.stage,r);t=W.things[m['target']]
    need(t.holder0 is None and t.start is not None and not B.grips and not B.spans and not B.flights and B.loose_from is None,'loaded or unsupported turn source')
    sid=m['surface'];S=W.surfaces[sid];need(S['level'] and S['mu'] is not None and S['mu']>0,'exact level material traction absent')
    need(all(st['surface']==sid and st['mode']=='plant' and st.get('path') is None for side in 'LR' for st in B.stances[side]),'source turn does not support moving or sliding floor')
    delta=t.start-B.centre();delta[1]=0.
    need(np.linalg.norm(delta)>.1,'coincident or ambiguous target bearing')
    from motion import actions as A
    ang=A.bearing(delta);d=A.wrap(ang-B.facing(a))
    need(.5<=abs(d)<=120.,'source target requires no material turn or an ambiguous/unsupported large turn')
    return a,b,ang,sid
def measure(motion,stage,root,findings=None):
    """Actual quantized FK pelvis facing and static target, support/clock.
    Existing F3 independently judges contacts, acceleration and limb limits.
    """
    from gates import temporal as T,support as SUP
    obs=T.Motion(motion,root);K=SUP.Contacts(obs);U=SUP.Units(obs,K);out={}
    if findings is None:findings=SUP.check(motion,base=root)
    need(not any(f['verdict']=='FAIL' for f in findings),'actual original native physical findings failed')
    for r in stage['requests']:
        if PARAM not in (r.get('params') or {}):continue
        m,s,e=stage_record(stage,r);who=r['actor'];end=obs.n-1;target=m['target'];q=next(o for o in motion['objects'] if o['id']==target)
        need(q['static'] is True and len(q['transforms'])==1,'actual target moved during source turn')
        position=np.asarray(q['transforms'][0]['p'],float);actual=next(t for t in stage['things'] if t['id']==target)
        need(np.linalg.norm(position[[0,2]]-np.asarray(actual['at']['p']))<1e-6,'actual target transform differs from source metric')
        pelvis=obs.joint(who,'pelvis');R=obs.turn[who]['pelvis'];forward=R[:,:,2];delta=position[None,:]-pelvis;delta[:,1]=0.;norm=np.linalg.norm(delta,axis=1);need(np.all(norm[s:end+1]>.1),'actual actor/target bearing undefined')
        # Body heading must reach actual named target by source effect and
        # remain there; COM shifts during physical stepping are tolerated
        # only by a bounded diagnostic tolerance, not by a fabricated angle.
        v=forward[:,[0,2]];w=delta[:,[0,2]]
        errs=np.degrees(np.arccos(np.clip(np.sum(v*w,axis=1)/np.maximum(1e-30,np.linalg.norm(v,axis=1)*np.linalg.norm(w,axis=1)),-1.,1.)))
        need(float(np.max(errs[e:end+1]))<=5.,'actual body has not reached named target at exact source effect')
        before=float(errs[s]);need(before>=.5 and before-float(errs[e])>=.3,'actual body did not turn toward source target')
        under,known=U.under((who,));need(known[s:end+1].all() and all(under[k] for k in range(s,end+1)),'actual grounded turn loses measured support')
        # Exact full finite sole contact evidence, not merely foot positions
        # or authored claims. No motion may step onto another surface.
        min_share=1.
        for side in 'LR':
            matches=[c for c,a,b in SUP.ground_claims(obs) if a.get('actor')==who and a.get('patch')==side+'sole' and b.get('surface')==m['surface'] and c.get('mode')=='plant']
            need(sum(c['i']['hold'][0]<=e and c['i']['hold'][1]>=end for c in matches)==1,'actual turn did not settle both soles by exact source effect')
            row=K.rows[who,side+'sole',m['surface']]
            for c in matches:
                lo,hi=c['i']['hold'];lo=max(lo,s)
                if lo>hi:continue
                need(row['known'][lo:hi+1].all(),'actual finite sole support unknown')
                share=float(np.min(row['over'][lo:hi+1]));need(share>=.999,'actual turn planted sole overhangs finite named support');min_share=min(min_share,share)
        clearance=[f for f in findings if f['rule']=='SUP-12' and f['entity']==who];need(any(f['verdict']=='PASS' for f in clearance) and all(f['verdict'] in ('PASS','NOT APPLICABLE') for f in clearance),'actual calibrated bilateral foot clearance unresolved')
        out[r['id']]=dict(actor=who,target=target,surface=m['surface'],source_effect_i=e,initial_target_error_deg=before,effect_target_error_deg=float(errs[e]),max_hold_target_error_deg=float(np.max(errs[e:end+1])),actual_positive_ground_scope=[s,end],min_actual_finite_sole_share=min_share,material_foot_witness=[dict(verdict=f['verdict'],observed=f['observed'],units=f['units']) for f in clearance],production_eligible=False,force_authority='HOLD_ACTUAL_ARTICULATED_TORQUE_AND_PRESSURE')
    return out
