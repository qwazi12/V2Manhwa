"""Independent articulated finite-contact pressure model of native elevations.

The existing provisional elevation witness has an arbitrary angular box.
This diagnostic uses the actual source-bound rig's independently supplied
local mass parcels and their measured FK acceleration/angular momentum
derivative, finite pressure cells and conservative friction. Neither even
feasible synthetic algebra nor an old elevation witness authorizes release.
"""
from fractions import Fraction
import math
import numpy as np
from motion import elevated_step as ES,grounded_jump_force as JF,seat_cycle_force as SF,worker as W,solve as SOL
from world import body_parcels as BP,prop_calibration as PC,prop_transport as PT
from gates import temporal as T,support as SUP,grasp as G
RECIPE='elevated-step-force-recipe-1';CAL='elevated-step-force-calibration-1';RESULT='elevated-step-force-diagnostic-1'
MAX_TICKS=14401
need=ES.need
def sha(d):return W.sha(W.canon(d))
def exact(d,fields,msg):need(type(d) is dict and set(d)==set(fields.split()),msg)
def patch_id(sid,patch):return sid+'|'+patch
def material(s,o):
    return dict(surface=s['id'],object=s['object'],geometry_sha256=sha(s['local']),transform_sha256=sha(dict(p=o['p'],q=o['q'])),material=s.get('material'),friction=s['friction'])
def recipe(P,S,M):
    need(P['plan_sha256']==sha({k:v for k,v in P.items() if k!='plan_sha256'}) and not P.get('unresolved') and S['source']['plan_sha256']==P['plan_sha256'] and M['parents']['stage']==SOL.stage_sha(S),'stale exact source plan/stage/motion')
    n=M['samples_n'];need(type(n) is int and 8<=n<=MAX_TICKS and n==S['samples_n'] and M['hz']==S['hz'],'wrong/oversized native force scope')
    per=Fraction(*M['hz'])/Fraction(*P['timing']['hz']);need(per.denominator==1 and n-1==P['timing']['frames']*per,'exact native/source clock differs')
    per=int(per);a={r['id']:r for r in P['actions']};surfaces={s['id']:s for s in S['surfaces']};objects={o['id']:o for o in S['objects']};actual_s={s['id']:s for s in M['surfaces']};actual_o={o['id']:o for o in M['objects']}
    req=[q for q in S['requests'] if q['verb']=='elevated_step'];need(req and len({q['id'] for q in req})==len(req),'no exact native elevation action roster')
    original=M.get('solver',{}).get('elevated_step_witness');need(type(original) is dict and set(original)=={q['id'] for q in req} and all(v.get('production_eligible') is False for v in original.values()),'missing provisional prior native elevation witness')
    actors={};steps={}
    for q in req:
        c=q['params']['elevated_step'];who=c['actor'];aid=c['action'];p=ES.source(P,a[aid],c);need(q['actor']==who and q['id']==aid and q['phases']=={k:[x*per for x in p0] for k,p0 in p.items()} and M['skeletons'][who]['sha256']==c['rig_sha256'],'actual source elevation timing/actor/rig differs')
        expected=set((c['source_surface'],c['destination_surface'],c.get('other_surface',c['source_surface']),c.get('base_surface',c['source_surface'])))
        for face in ES.prism(S,c):need(actual_s.get(face['id'])==face,'actual finite tread/solid geometry differs')
        for sid in expected:
            s=surfaces[sid];o=objects[s['object']];need(actual_s.get(sid)==s and o['static'] is True and actual_o.get(o['id'])==dict(id=o['id'],static=True,transforms=[dict(p=o['p'],q=o['q'])]),'actual finite source surface/transform differs')
        start,end=(q['i'] if c['format']!=ES.FORMAT else (0,n-1))
        if c['format']==ES.FORMAT4 and c['terminal_roll'] is not None:end=n-1
        row=dict(actor=who,action=aid,native_i=[start,end],effect_i=q['phases']['swing'][1],source_contract_sha256=sha(c),support_surfaces=sorted(expected),rig_sha256=c['rig_sha256'],direction='down' if c['format']==ES.FORMAT4 else 'up')
        steps[aid]=row;actor=actors.setdefault(who,dict(actor=who,rig_sha256=c['rig_sha256'],actions=[],patches={}))
        need(actor['rig_sha256']==c['rig_sha256'],'actor changes rig within native force scope');actor['actions'].append(aid)
    for who,actor in actors.items():
        allowed={s for aid in actor['actions'] for s in steps[aid]['support_surfaces']}
        # Exact actual planted sole/toe roster, never create contacts. No
        # hands, object load, externally supported or extra bearing scope.
        for contact in M['contacts']:
            aa=contact.get('a',{});bb=contact.get('b',{});holds=contact.get('i',{}).get('hold')
            if aa.get('actor')!=who and bb.get('actor')!=who:continue
            if not any(max(holds[0],steps[aid]['native_i'][0])<=min(holds[1],steps[aid]['native_i'][1]) for aid in actor['actions']):continue
            if contact['mode']=='touch':continue
            patch=aa.get('patch');sid=bb.get('surface')
            need(contact['mode']=='plant' and aa.get('actor')==who and patch in ('Lsole','Rsole','Ltoe','Rtoe') and sid in allowed and bb.get('object')==surfaces[sid]['object'],'unsupported actual body/contact/load source scope')
            key=patch_id(sid,patch);actor['patches'][key]=dict(patch=patch,surface=sid,material=material(surfaces[sid],objects[surfaces[sid]['object']]))
        need(actor['patches'],'no actual source primary material support')
    return dict(format=RECIPE,plan_semantic_sha256=P['plan_sha256'],stage_semantic_sha256=sha(S),motion_semantic_sha256=sha(M),native_hz=M['hz'],samples_n=n,steps=steps,actors=actors,required=['independent calibrated local body mass parcels','exact finite named support material friction and calibrated pressure/normal capacity for each sole/toe on each surface','independent observed per-tick native contact force, moment and pressure traces','source and visual approval'],production_eligible=False)
def validate(cal,order,sk):
    exact(cal,'format source_kind recipe_sha256 actor rig_sha256 body_parcels contacts','explicit independent synthetic elevation force calibration')
    who=cal['actor'];actor=order['actors'].get(who)
    need(actor is not None and cal['format']==CAL and cal['source_kind']=='SYNTHETIC_NUMERIC' and cal['recipe_sha256']==sha(order) and cal['rig_sha256']==actor['rig_sha256'],'foreign or real/unverified authority claim in numerical step calibration')
    BP.validate(cal['body_parcels'],sk,actor['rig_sha256'],who)
    need(type(cal['contacts']) is dict and set(cal['contacts'])==set(actor['patches']),'incomplete exact surface/patch material calibration roster')
    for key,c in cal['contacts'].items():
        exact(c,'material pressure_Pa normal_capacity_N friction contact_m','exact named support patch pressure/capacity calibration')
        q=actor['patches'][key];need(c['material']==q['material'],'foreign exact surface/material geometry')
        need(all(PT.num(c[k],True) for k in ('pressure_Pa','normal_capacity_N','friction')) and c['friction']<=min(2,q['material']['friction']['value']),'invalid or overstated calibrated support pressure/capacity/friction')
        b=c['contact_m'];exact(b,'max_compression_m max_gap_m','exact material contact band')
        need(all(PT.num(v) and v>=0 for v in b.values()) and b['max_gap_m']<=SUP.TOUCH and b['max_compression_m']<=SUP.SINK,'calibrated contact band exceeds existing strict physical limits')
    return actor
def numeric(P,S,M,order,cals,base):
    need(order==recipe(P,S,M),'stale exact elevation force recipe');need(set(cals)==set(order['actors']),'missing exact source actor parcel/contact calibration')
    N=T.Motion(M,base);K=SUP.Contacts(N);surfaces={s.id:s for s in K.good};req={q['id']:q for q in S['requests'] if q['verb']=='elevated_step'}
    findings=[v for g in (T.check,SUP.check,G.check) for v in g(M,base=base)];need(not any(v['verdict']=='FAIL' for v in findings),'strict original actual native F3 failed')
    # Verify existing provisional contact lifecycle and full native solid
    # geometry independently, then replace only the provisional moment box.
    need(W.canon(ES.force(M,S,base))==W.canon(M['solver']['elevated_step_witness']),'actual prior elevation support/lifecycle differs from native replay')
    out={};all_fails=[]
    for who,cal in sorted(cals.items()):
        actor=validate(cal,order,N.skeleton[who]);mass=N.skeleton[who].mass;C,A,H,err,inertia,principal=JF.force_traces(N,cal['body_parcels'],who);plant={}
        for c,a,b in SUP.ground_claims(N):
            if a.get('actor')!=who or c['mode']!='plant' or a.get('patch') not in ('Lsole','Rsole','Ltoe','Rtoe'):continue
            for i in range(c['i']['hold'][0],c['i']['hold'][1]+1):
                side=a['patch'][0];need((i,side) not in plant,'simultaneous primary same-foot load');plant[i,side]=(b['surface'],a['patch'])
        rolls=[(q,q['params']['elevated_step'],side,sid,h,end,terminal) for q in req.values() if q['actor']==who for side,sid,h,end,terminal in ES.roll_profiles(S,q)]
        for aid in actor['actions']:
            q=req[aid];r=q['params']['elevated_step'];scope=order['steps'][aid];start,end=scope['native_i'];land=scope['effect_i'];settle=q['i'][1];rows=[];fail=[]
            for i in range(start,end+1):
                patches=[];bad=[]
                for side in 'LR':
                    if (i,side) not in plant:continue
                    sid,patch=plant[i,side];key=patch_id(sid,patch);need(key in cal['contacts'],'unbound exact material contact patch')
                    c=cal['contacts'][key];s=surfaces[sid];poly=PC.contact_patch(N,K,SUP,who,patch,s,i,c['contact_m'])
                    minimum=0.;capacity=r['normal_capacity_N'][side]
                    if patch.endswith('toe'):
                        xs=[(qq,rr,h,lift,terminal) for qq,rr,ss,surface,h,lift,terminal in rolls if ss==side and surface==sid and h['start_i']<i<=lift]
                        need(len(xs)==1,'unbound exact toe source support window');qq,rr,h,lift,terminal=xs[0]
                        need(rr['action']==aid or r['format']==ES.FORMAT4 and rr['format']==ES.FORMAT4 and rr['previous_action']==aid,'toe bearing not current or exact successor action')
                        t=(i-h['start_i'])/((h['raise_end_i'] if terminal else lift)-h['start_i']);capacity=h['toe_capacity_N'];minimum=h['min_toe_load_bw']*mass*SUP.G*(min(1.,t) if terminal else 4*t*(1-t))
                    if side==r['foot'] and sid==r['destination_surface']:
                        u=float(np.clip((i-land)/max(1,settle-land),0.,1.));minimum=r['min_upper_load_bw']*mass*SUP.G*(u**3*(10-15*u+6*u*u))
                    cap=min(capacity,c['normal_capacity_N'])
                    if poly is None or minimum>cap:bad.append(key);continue
                    patches.append(dict(group=key,vertices=poly,normal=s.up(N)[i],capacity_N=cap,min_N=minimum,pressure_Pa=c['pressure_Pa'],mu=min(s.mu,c['friction'],SUP.AMAX/PT.G)))
                demand=mass*(A[i]+[0.,PT.G,0.]);torque=H[i]
                witness=None if bad else SF.wrench(patches,demand,torque,C[i])
                if witness is None:
                    row=dict(action=aid,actor=who,i=i,reason='missing/exceeded exact support '+','.join(bad) if bad else 'actual articulated finite pressure/force/moment demand infeasible')
                    fail.append(row);all_fails.append(row)
                rows.append(dict(i=i,active_patches=[p['group'] for p in patches],force_demand_N=demand.tolist(),moment_demand_Nm=torque.tolist(),moment_serialization_uncertainty_Nm=float(err[i]),witness=witness,model_feasible=witness is not None))
            out[aid]=dict(actor=who,source_effect_i=land,direction=scope['direction'],native_i=[start,end],principal_inertia_min_kg_m2=np.min(principal[start:end+1],axis=0).tolist(),rows=rows,failures=fail)
    return dict(format=RESULT,recipe_sha256=sha(order),calibration_sha256=sha(cals),steps=out,full_numeric_coverage=True,model_feasible=not all_fails,failures=all_fails,original_F3_failures=0,original_F3_reviews=sum(v['verdict']=='NEEDS REVIEW' for v in findings),measurements_verified=False,production_eligible=False,source_authority='HOLD_ACTUAL_INDEPENDENT_MATERIAL_PRESSURE_BODY_FORCE_TORQUE_VISUAL_REVIEW')
