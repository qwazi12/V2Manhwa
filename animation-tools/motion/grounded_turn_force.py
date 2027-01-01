"""Calibrated numerical force/moment model for exact grounded target turns.

Independent point-mass body parcels and finite pressure/friction geometry.
No actual force/pressure or source approval is inferred from feasible LPs.
A future measured authority must additionally prove an exact observed dynamic
trace at every native tick, on the actual registered actor/rig/material.
"""
import math,re
from pathlib import Path
import numpy as np
from motion import grounded_turn as GT,grounded_turn_record as GR,grounded_jump_force as JF,worker as W
from world import body_parcels as BP,prop_calibration as PC,prop_transport as PT
from gates import temporal as T,support as SUP,grasp as G
FORMAT='grounded-turn-force-calibration-1';RECIPE='grounded-turn-force-recipe-2';OBS='grounded-turn-measured-dynamics-1';RESULT='grounded-turn-force-numeric-1'
MAX_TICKS=14401
FIELDS={'body_parcels':'m,kg','sole_pressure_Pa':'Pa','normal_capacity_N':'N','ground_friction':'dimensionless','sole_contact_m':'m','ground_material':'source-material-geometry'}
need=GT.need
def sha(x):return W.sha(W.canon(x))
def exact(d,fields,msg):need(type(d) is dict and set(d)==set(fields.split()),msg)
def fields(c):return {k:(u,{a:b for a,b in c[k].items() if a!='evidence'} if k=='body_parcels' else c[k]) for k,u in FIELDS.items()}
def material(s,o):
    return dict(surface=s['id'],object=o['id'],shape_sha256=sha(s['local']),transform_sha256=sha(dict(p=o['p'],q=o['q'])),material=s.get('material'),friction=s['friction'])
def semantic_proof(proof):
    """Stable measurement commitment, not an authority receipt.

    Source permission is renewed when independently measured raw roots arrive.
    That may require regenerating layout approvals and exact graph pins even
    where the approved numerical plan, geometry, rig and native motion remain
    byte-identical. Retain every measured proof datum and every direct input
    content digest; exclude only registration metadata (id/version/fp).
    The current independently rederived proof and full registered parent pins
    remain separately mandatory in the actual WORK and review gates.
    """
    exact(proof,'format status source_authority production_eligible force_authority stage_sha256 motion_sha256 targets witness parents','unexpected target-turn proof recipe fields')
    need(proof['format']==GR.FORMAT and proof['status']=='REPRODUCED_NATIVE_DIAGNOSTIC' and proof['source_authority']=='UNVERIFIED' and proof['production_eligible'] is False and proof['force_authority']=='HOLD_ACTUAL_ARTICULATED_TORQUE_AND_PRESSURE','not exact independent numeric proof scope')
    parents=proof['parents'];need(type(parents) is dict and parents,'missing direct proof content roster')
    roles=[]
    for i,p in parents.items():
        exact(p,'id kind version fp sha256','malformed registered proof pin')
        need(type(i) is str and i and p['id']==i and type(p['version']) is int and p['version']>0 and all(type(p[k]) is str and re.fullmatch(r'[a-f0-9]{64}',p[k]) for k in ('fp','sha256')) and p['kind'] in ('plan-2','metric-layout','stage','motion','data','skeleton'),'wrong exact proof pin identity or kind')
        roles.append((p['kind'],p['sha256']))
    for kind in ('plan-2','metric-layout','stage','motion','data'):
        need(sum(k==kind for k,h in roles)==1,'missing or ambiguous exact proof content role '+kind)
    need(any(k=='skeleton' for k,h in roles),'missing exact rig content role')
    need(dict(roles)['stage']==proof['stage_sha256'] and dict(roles)['motion']==proof['motion_sha256'],'proof actual byte commitment differs from source roster')
    # The role multiset preserves count (including equal rig digests), not a
    # lossy set. Role content plus exact world/pose witness cannot be retimed.
    return dict(format='grounded-turn-proof-measurement-content-1',proof={k:v for k,v in proof.items() if k!='parents'},content_roles=[dict(kind=k,sha256=h) for k,h in sorted(roles)])

def recipe(p,stage,motion,proof):
    need(stage['source']['plan_sha256']==p['plan_sha256'] and motion['parents']['stage']==sha(stage) and proof['format']==GR.FORMAT and proof['status']=='REPRODUCED_NATIVE_DIAGNOSTIC' and proof['production_eligible'] is False,'wrong exact source/native turn diagnostic')
    need(motion['hz']==stage['hz'] and motion['samples_n']==stage['samples_n'] and 8<=motion['samples_n']<=MAX_TICKS,'wrong or oversized exact native force scope')
    rows={};objects={o['id']:o for o in stage['objects']};surfaces={s['id']:s for s in stage['surfaces']};w=motion.get('solver',{}).get('grounded_target_turn_witness')
    need(w and proof['witness']==w,'proof not exact reproduced native heading/support')
    for r in stage['requests']:
        if GT.PARAM not in (r.get('params') or {}):continue
        c,start,effect=GT.stage_record(stage,r);actor=c['actor'];aid=c['action'];s=surfaces[c['surface']];o=objects[s['object']];rig=motion['skeletons'][actor]['sha256']
        need(rig==c['rig_sha256'] and o['static'] is True and aid not in rows and aid in w,'foreign rig, moving support or duplicate exact turn')
        rows[aid]=dict(action=aid,actor=actor,target=c['target'],rig_sha256=rig,surface=s,object=o,ground_material=material(s,o),native_i=[0,motion['samples_n']-1],source_turn_i=[start,effect],source_effect_i=effect,source_contract_sha256=sha(c),owed_fields=FIELDS)
    need(rows and set(rows)==set(w) and len({q['actor'] for q in rows.values()})==len(rows),'incomplete or unproved overlapping target-turn source scope')
    # Stable semantic recipe: no circular own measurement or approval hash.
    return dict(format=RECIPE,plan_semantic_sha256=p['plan_sha256'],stage_semantic_sha256=sha(stage),motion_semantic_sha256=sha(motion),proof_semantic_sha256=sha(semantic_proof(proof)),native_hz=stage['hz'],samples_n=stage['samples_n'],turns=rows,required_observations=['independent calibrated local body mass parcels','actual bilateral sole pressure/force capacity and contact compliance','exact ground material and friction lower bound','independently measured per-native-tick side force, moment and peak pressure traces on current actor/rig/material'],production_eligible=False)
def validate(cal,order,sk,*,measured=False):
    exact(cal,'format source_kind recipe_sha256 actor action rig_sha256 body_parcels sole_pressure_Pa normal_capacity_N ground_friction sole_contact_m ground_material','exact grounded turn force calibration')
    aid=cal['action'];need(cal['format']==FORMAT and cal['source_kind'] in ('SYNTHETIC_NUMERIC','INDEPENDENT_MEASURED') and cal['recipe_sha256']==sha(order) and aid in order['turns'],'wrong exact current grounded turn calibration recipe')
    q=order['turns'][aid];need(all(cal[k]==q[k] for k in ('actor','action','rig_sha256','ground_material')),'foreign exact actor/rig/material source')
    BP.validate(cal['body_parcels'],sk,q['rig_sha256'],q['actor'])
    for k in ('sole_pressure_Pa','normal_capacity_N','sole_contact_m'):need(type(cal[k]) is dict and set(cal[k])=={'L','R'},'missing exact bilateral '+k)
    need(all(PT.num(v,True) for k in ('sole_pressure_Pa','normal_capacity_N') for v in cal[k].values()),'invalid calibrated pressure/capacity')
    need(PT.num(cal['ground_friction'],True) and cal['ground_friction']<=min(2,q['surface']['friction']['value']),'unknown or overstated calibrated friction')
    for v in cal['sole_contact_m'].values():
        exact(v,'max_gap_m max_compression_m','exact measured sole contact band')
        need(all(PT.num(x) and x>=0 for x in v.values()) and v['max_gap_m']<=.006 and v['max_compression_m']<=.001,'calibrated contact band exceeds existing physical support limit')
    if measured:
        m=q['ground_material']['material'];need(cal['source_kind']=='INDEPENDENT_MEASURED' and cal['body_parcels']['evidence']['kind']=='unverified-calibration' and type(m) is str and m.strip().casefold() not in ('','not stated','unknown','unspecified'),'independent measured material/rig/body calibration absent or synthetic')
    return q
def trace_roster(motion,q):
    """Exact source-turn actual primary contact ID ledger for review input
    coverage. Physical contact/wrench is independently checked in numeric."""
    i,j=q['native_i'];active={k:{} for k in range(i,j+1)};who=q['actor'];sid=q['surface']['id']
    for c in motion['contacts']:
        if c.get('mode')!='plant':continue
        a,b=c['a'],c['b']
        if b.get('actor')==who:a,b=b,a
        if a.get('actor')!=who:continue
        need(a.get('patch') in ('Lsole','Rsole') and b.get('surface')==sid,'foreign primary sole support in measured force roster')
        lo,hi=c['i']['hold'];side=a['patch'][0]
        for k in range(max(i,lo),min(j,hi)+1):
            need(side not in active[k],'duplicate source primary contact in measured force roster');active[k][side]=dict(group=c['id'])
    need(all(active.values()),'incomplete grounded turn primary contact roster')
    return active

def trace_validate(trace,cal,order,active,mass,height,*,measured):
    exact(trace,'format source_class recipe_sha256 calibration_sha256 actor action rig_sha256 instrument source_identity uncertainty rows','exact independent measured turn dynamics')
    aid=cal['action'];q=order['turns'][aid];need(trace['format']==OBS and trace['recipe_sha256']==sha(order) and trace['calibration_sha256']==sha(cal) and all(trace[k]==q[k] for k in ('actor','action','rig_sha256')),'foreign dynamic trace/action/calibration')
    need(trace['source_class']==('INDEPENDENT_MEASURED' if measured else 'SYNTHETIC_NUMERIC') and all(type(trace[k]) is str and trace[k].strip() for k in ('instrument','source_identity')),'dynamic trace lacks independent source identity/method')
    u=trace['uncertainty'];exact(u,'force_N moment_Nm peak_pressure_Pa','exact instrument uncertainty')
    # Explicit conservative qualification policy (not a relaxation of any
    # original F3 gate). Large uncertainty cannot certify physical agreement.
    need(all(PT.num(v) and v>=0 for v in u.values()) and u['force_N']<=.01*mass*PT.G and u['moment_Nm']<=.01*mass*PT.G*height and u['peak_pressure_Pa']<=.01*min(cal['sole_pressure_Pa'].values()),'instrument uncertainty exceeds exact qualification bound')
    i,j=q['native_i'];rows=trace['rows'];need(type(rows) is list and len(rows)==j-i+1,'incomplete measured dynamic native trace')
    for k,r in zip(range(i,j+1),rows):
        exact(r,'i contacts','exact measured native tick');need(type(r['i']) is int and r['i']==k and type(r['contacts']) is dict and set(r['contacts'])==set(active[k]),'wrong tick/unknown/missing measured support side')
        for side,x in r['contacts'].items():
            exact(x,'contact_id reference_world_m force_world_N moment_at_reference_Nm peak_pressure_Pa','exact observed sole resultant force/moment/peak pressure')
            need(x['contact_id']==active[k][side]['group'] and all(type(x[v]) is list and len(x[v])==3 and all(type(z) in (int,float) and math.isfinite(z) for z in x[v]) for v in ('reference_world_m','force_world_N','moment_at_reference_Nm')) and PT.num(x['peak_pressure_Pa']) and x['peak_pressure_Pa']>=0,'foreign contact or invalid measured dynamic quantities')
    return rows,u
def measured_tick(patches,observed,F,H,C,uncertainty):
    """Validate independently observed per-sole wrench on actual finite
    patches, measured peak-pressure upper bound, and total body demand.
    No observed values are synthesized from the LP."""
    if set(observed)!=set(patches) or not observed:return None
    total=np.zeros(3);moment=np.zeros(3);shares={};moment_error=0.
    for side,x in observed.items():
        p=patches[side]
        if x['contact_id']!=p['group']:return None
        reference=np.asarray(x['reference_world_m'],float);v=np.asarray(p['vertices'],float)
        # Reference is a current actual finite contact centroid, not a
        # convenient distant origin that inflates force-to-torque uncertainty.
        if np.linalg.norm(reference-v.mean(0))>2e-6:return None
        f=np.asarray(x['force_world_N'],float);local_moment=np.asarray(x['moment_at_reference_Nm'],float);tau=local_moment+np.cross(reference-C,f);peak=x['peak_pressure_Pa']+uncertainty['peak_pressure_Pa']
        if peak>p['pressure_Pa'] or np.dot(f,p['normal'])<0:return None
        if np.linalg.norm(f)<1e-10 and np.linalg.norm(local_moment)<1e-10:
            if x['peak_pressure_Pa']>uncertainty['peak_pressure_Pa']:return None
        else:
            if np.dot(f,p['normal'])<=0 or peak<=0:return None
            z=PC.distributed_wrench([dict(p,pressure_Pa=peak)],f,tau,C)
            if z is None:return None
        total+=f;moment+=tau;shares[p['group']]=float(np.dot(f,p['normal']))
        moment_error+=uncertainty['moment_Nm']+float(np.linalg.norm(reference-C))*uncertainty['force_N']
    # Use literal independently declared bounded instrument errors plus
    # exact LP numerical residual. No free torque or distant-origin allowance.
    df=float(np.linalg.norm(total-F));dt=float(np.linalg.norm(moment-H));n=len(observed)
    if df>n*uncertainty['force_N']+1e-5 or dt>moment_error+1e-5:return None
    return dict(force_residual_N=df,moment_residual_Nm=dt,normal_N=shares,measured_peak_pressure_Pa=max(x['peak_pressure_Pa'] for x in observed.values()))

def numeric(stage,motion,order,cals,base,*,traces=None,measured=False):
    need(order['stage_semantic_sha256']==sha(stage) and order['motion_semantic_sha256']==sha(motion) and motion['parents']['stage']==sha(stage) and order['samples_n']==motion['samples_n'] and order['native_hz']==motion['hz'],'wrong actual native force source binding')
    need(set(cals)==set(order['turns']) and (traces is None or set(traces)==set(cals)) and (not measured or traces is not None),'missing exact actor calibration or measured dynamic trace')
    N=T.Motion(motion,base);K=SUP.Contacts(N);surfs={s.id:s for s in K.good};out={};failures=[]
    for aid,q in sorted(order['turns'].items()):
        who=q['actor'];cal=cals[aid];validate(cal,order,N.skeleton[who],measured=measured);mass=N.skeleton[who].mass;s=surfs[q['surface']['id']]
        from character import skeleton as SK
        rigpath=(N.base/motion['skeletons'][who]['path']).resolve();need(rigpath.is_relative_to(Path(N.base).resolve()),'unsafe exact force rig path')
        raw_sha,raw=W.regular(rigpath,'exact force rig',capture=True);need(raw_sha==q['rig_sha256'],'actual body material source rig changed');height=SK.Skeleton(W.exact_json(raw,'force rig')).height
        need(motion['skeletons'][who]['sha256']==q['rig_sha256'] and next(x for x in motion['surfaces'] if x['id']==s.id)==q['surface'] and next(x for x in motion['objects'] if x['id']==q['object']['id'])==dict(id=q['object']['id'],static=True,transforms=[dict(p=q['object']['p'],q=q['object']['q'])]),'actual force source rig/ground geometry changed')
        i,j=q['native_i'];plants={k:{} for k in range(i,j+1)};aux=[];known=set()
        for ct,a,b in SUP.ground_claims(N):
            if a.get('actor')!=who:continue
            lo,hi=ct['i']['hold'];lo=max(lo,i);hi=min(hi,j)
            if lo>hi:continue
            need(b.get('surface')==s.id,'foreign support or ground contact')
            patch=a.get('patch','');side=patch[:1]
            if ct['mode']=='touch' and patch in {v+k for v in 'LR' for k in ('heel','ball','toe')} and (ct.get('load') or {}).get('claim') is None:
                aux.append((ct,side,lo,hi));known.add(ct['id']);continue
            need(ct['mode']=='plant' and patch in ('Lsole','Rsole'),'foreign non-sole/load contact')
            d=ct['load'];need(PT.num(d['claim'],True) and d['unit'] in ('N','BW'),'missing actual source declared peak sole load')
            claim=d['claim']*(mass*PT.G if d['unit']=='BW' else 1.)
            for k in range(lo,hi+1):
                need(side not in plants[k],'duplicate active sole contact')
                plants[k][side]=dict(group=ct['id'],claim_N=claim,patch=patch)
            known.add(ct['id'])
        for ct,side,lo,hi in aux:need(all(side in plants[k] for k in range(lo,hi+1)),'auxiliary touch outside same-side primary sole support')
        need(all(plants[k] for k in plants),'grounded source turn missing active load contact')
        for ct in motion['contacts']:
            if any(x.get('actor')==who for x in (ct['a'],ct['b'])) and max(ct['i']['hold'][0],i)<=min(ct['i']['hold'][1],j):need(ct['id'] in known,'unmodeled contact/external support in unloaded turn')
        observations,u=(None,None) if traces is None else trace_validate(traces[aid],cal,order,plants,mass,height,measured=measured)
        C,A,H,E,I,principal=JF.force_traces(N,cal['body_parcels'],who);rows=[];bad=[];observed_peaks={};claims={}
        for k in range(i,j+1):
            f=mass*(A[k]+[0.,PT.G,0.]);tau=H[k];patches={}
            for side,contact in plants[k].items():
                z=PC.contact_patch(N,K,SUP,who,contact['patch'],s,k,cal['sole_contact_m'][side])
                if z is None:bad.append(dict(i=k,side=side,reason='actual finite calibrated sole contact missing'));continue
                claims[contact['group']]=contact['claim_N']
                patches[side]=dict(group=contact['group'],vertices=z,normal=s.up(N)[k],capacity_N=min(cal['normal_capacity_N'][side],contact['claim_N']*(1+SUP.ROOM)),pressure_Pa=cal['sole_pressure_Pa'][side],mu=min(s.mu,cal['ground_friction'],SUP.AMAX/PT.G))
            model=PC.distributed_wrench(list(patches.values()),f,tau,C[k]) if len(patches)==len(plants[k]) else None
            rec=dict(i=k,active_contact_ids={v:x['group'] for v,x in plants[k].items()},force_demand_N=f.tolist(),moment_demand_Nm=tau.tolist(),model_feasible=model is not None,measured_feasible=None)
            if model is None:bad.append(dict(i=k,reason='actual calibrated articulated force/torque finite pressure model infeasible'))
            else:rec.update(model_peak_pressure_Pa=model['peak_pressure_Pa'],model_residual=model['residual'])
            if observations is not None:
                actual=measured_tick(patches,observations[k-i]['contacts'],f,tau,C[k],u) if len(patches)==len(plants[k]) else None
                rec['measured_feasible']=actual is not None
                if actual is None:bad.append(dict(i=k,reason='independent measured dynamic force/moment/peak pressure not physically compatible'))
                else:
                    rec['observed']=actual
                    for group,v in actual['normal_N'].items():observed_peaks[group]=max(v,observed_peaks.get(group,0.))
            rows.append(rec)
        if observations is not None:
            for group,peak in claims.items():
                if observed_peaks.get(group,0.)<peak*(1-SUP.ROOM):bad.append(dict(contact=group,reason='independent actual measured load peak does not substantiate original source peak claim'))
        out[aid]=dict(actor=who,native_i=[i,j],source_effect_i=q['source_effect_i'],calibration_sha256=sha(cal),body_com_sha256=sha(C[i:j+1].tolist()),body_angular_rate_sha256=sha(H[i:j+1].tolist()),principal_inertia_min_kg_m2=principal[i:j+1].min(0).tolist(),model_feasible=all(r['model_feasible'] for r in rows),observed_trace_compatible=observations is not None and not bad,rows=rows,failures=bad,auxiliary_no_separate_load_contacts=sorted(x[0]['id'] for x in aux))
        failures.extend(dict(action=aid,**b) for b in bad)
    return dict(format=RESULT,recipe_sha256=sha(order),calibration_kinds={a:cals[a]['source_kind'] for a in sorted(cals)},trace_sha256={a:sha(traces[a]) for a in sorted(traces)} if traces is not None else None,turns=out,full_numeric_coverage=True,model_feasible=all(q['model_feasible'] for q in out.values()),observed_trace_compatible=traces is not None and not failures,measurements_verified=False,production_eligible=False,failures=failures)

def qualified_result(report,order):
    """Technical numerical sufficiency ONLY; never source permission."""
    if report.get('format')!=RESULT or report.get('recipe_sha256')!=sha(order) or report.get('full_numeric_coverage') is not True or report.get('model_feasible') is not True or report.get('observed_trace_compatible') is not True or report.get('failures') or report.get('measurements_verified') is not False or report.get('production_eligible') is not False:return False
    turns=report.get('turns');kinds=report.get('calibration_kinds');traces=report.get('trace_sha256')
    if not all(type(x) is dict and set(x)==set(order['turns']) for x in (turns,kinds,traces)) or not all(kinds[k]=='INDEPENDENT_MEASURED' and GT.seal(traces[k]) for k in turns):return False
    for aid,q in order['turns'].items():
        t=turns[aid];i,j=q['native_i'];rows=t.get('rows')
        if t.get('actor')!=q['actor'] or t.get('source_effect_i')!=q['source_effect_i'] or t.get('native_i')!=[i,j] or t.get('model_feasible') is not True or t.get('observed_trace_compatible') is not True or t.get('failures') or type(rows) is not list or len(rows)!=j-i+1:return False
        if not all(type(r) is dict and type(r.get('i')) is int and r['i']==k and r.get('model_feasible') is True and r.get('measured_feasible') is True for k,r in zip(range(i,j+1),rows)):return False
    return True
