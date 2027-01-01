"""Actual seated-cycle finite support pressure and articulated angular demand.

Bounded diagnostic only: existing seat solver has a bearing top but no
complete chair collision/structure, and no independent material/pressure
measurement. Numerical feasibility never clears source authority.
"""
import math
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from motion import posture_stage as PS,supported_posture as SP,seat_cycle_record as SR,grounded_jump_force as JF,worker as W
from world import prop_calibration as PC,body_parcels as BP,prop_transport as PT
from gates import temporal as T,support as SUP,grasp as G
RECIPE='seat-cycle-force-recipe-1';CAL='seat-cycle-force-calibration-1';RESULT='seat-cycle-force-diagnostic-1'
PATCHES=('Lsole','Rsole','seat_bottom')
need=PS.need
def sha(d):return W.sha(W.canon(d))
def exact(d,fields,msg):need(type(d) is dict and set(d)==set(fields.split()),msg)
def recipe(P,S,M):
    need(P['plan_sha256']==sha({k:v for k,v in P.items() if k!='plan_sha256'}) and S['source']['plan_sha256']==P['plan_sha256'],'stale source plan/stage')
    spec=PS.validate(S);b=S['supported_posture']['binding'];need(PS.from_plan(P,S,b)==S['supported_posture'],'wrong exact source seat and rise contract');who=spec['actor'];chair=b['chair']
    need(spec['mode']=='stand_sit_stand' and len(S['people'])==len(S['things'])==1,'only exact complete single actor source seat cycle')
    need(M['parents']['stage']==sha(S) and M['hz']==spec['hz'] and M['samples_n']==spec['samples_n'] and 8<=M['samples_n']<=SP.MAX_SAMPLES,'different/oversized native cycle')
    need(M['objects']==spec['objects'] and M['surfaces']==spec['surfaces'] and set(M['skeletons'])=={who} and M['skeletons'][who]['sha256']==spec['skeleton_sha256'],'different native actor/rig/support geometry')
    # Source timing exact; don't infer new seat/rise events from motion.
    actions={a['id']:a for a in P['actions']};ph=spec['phases'];src=P['timing']['actions'];s,r=b['source_action'],b['rise_action']
    from fractions import Fraction
    per=Fraction(*spec['hz'])/Fraction(*P['timing']['hz'])
    need(per.denominator==1 and actions[s]['actor']==actions[r]['actor']==who and actions[s]['verb']=='sit' and actions[r]['verb']=='rise' and actions[s]['target']==chair and src[s]['effect']*per==ph['seat_touch_i'] and src[r]['effect']*per==ph['rise_end_i'],'seat/rise effect contradicts source')
    # Complete source seat material identity remains owed. Current source
    # geometry includes only the bearing top, not closed structural shape.
    surfaces={s['id']:s for s in spec['surfaces']};objects={o['id']:o for o in spec['objects']}
    support={p:dict(surface=surfaces[i],object=objects[surfaces[i]['object']]) for p,i in [('Lsole',spec['floor_surface']),('Rsole',spec['floor_surface']),('seat_bottom',spec['seat_surface'])]}
    return dict(format=RECIPE,actor=who,chair=chair,rig_sha256=spec['skeleton_sha256'],plan_semantic_sha256=P['plan_sha256'],stage_semantic_sha256=sha(S),motion_semantic_sha256=sha(M),native_hz=spec['hz'],samples_n=spec['samples_n'],source_actions=dict(sit=s,rise=r),source_effects=dict(sit=ph['seat_touch_i'],rise=ph['rise_end_i']),support=support,phases=ph,source_capacity=spec['normal_capacity_N'],initial_min_seat_bw=spec['initial_min_seat_bw'],chair_top_only=True,required=['independent calibrated body mass parcels','per-sole and pelvis-chair pressure and normal capacity (Pa,N)','actual material friction lower bound and contact compression/gap (m)','complete closed chair volume/structural support and material identity','native independently observed per-contact wrench/pressure trace and timing'],production_eligible=False)
def validate(c,order,sk):
    exact(c,'format source_kind recipe_sha256 actor chair rig_sha256 body_parcels pressure_Pa normal_capacity_N friction contact_m','explicit diagnostic seat calibration')
    need(c['format']==CAL and c['source_kind']=='SYNTHETIC_NUMERIC' and c['recipe_sha256']==sha(order) and all(c[k]==order[k] for k in ('actor','chair','rig_sha256')),'foreign calibration or unsupported actual measured source claim')
    BP.validate(c['body_parcels'],sk,order['rig_sha256'],order['actor'])
    for field in ('pressure_Pa','normal_capacity_N','friction','contact_m'):
        need(type(c[field]) is dict and set(c[field])==set(PATCHES),'missing exact support patch '+field)
    for p in PATCHES:
        need(PT.num(c['pressure_Pa'][p],True) and PT.num(c['normal_capacity_N'][p],True) and c['normal_capacity_N'][p]<=SP.V.scalar(order['source_capacity'][p],'source normal capacity'),'invalid/excess pressure/normal capacity')
        s=order['support'][p]['surface'];need(PT.num(c['friction'][p],True) and c['friction'][p]<=min(2,s['friction']['value']),'invalid/excess exact support friction')
        band=c['contact_m'][p];exact(band,'max_gap_m max_compression_m','exact contact band')
        need(all(PT.num(v) and v>=0 for v in band.values()) and band['max_gap_m']<=.006 and band['max_compression_m']<=.001,'contact band exceeds existing calibrated physical bound')
    return c
def wrench(patches,F,H,C):
    """PC uniform finite triangle pressure/friction cells plus genuine
    per-support lower load bound. No angular tolerance or point pressure."""
    if not patches:return None
    F=np.asarray(F,float);H=np.asarray(H,float);C=np.asarray(C,float)
    need(all(v.shape==(3,) and np.isfinite(v).all() for v in (F,H,C)),'nonfinite physical demand')
    groups={};cells=[];cols=[];owners=[];cellids=[]
    for p in patches:
        k=p['group'];need(k not in groups,'duplicate actual primary support')
        n=np.asarray(p['normal'],float);cap=p['capacity_N'];lower=p['min_N'];pressure=p['pressure_Pa'];mu=p['mu']
        need(n.shape==(3,) and abs(np.linalg.norm(n)-1)<1e-6 and all(PT.num(v) and v>=0 for v in (cap,lower,pressure,mu)) and pressure>0 and lower<=cap and mu<=2,'invalid support capacity/friction')
        groups[k]=(lower,cap);ref=np.eye(3)[np.argmin(np.abs(n))];u=np.cross(n,ref);u/=np.linalg.norm(u);v=np.cross(n,u)
        for cell in PC.pressure_cells(p['vertices']):
            j=len(cells);cells.append((pressure*cell['area_m2'],cell['area_m2'],k))
            for l in range(8):
                theta=2*np.pi*l/8;force=n+mu*(u*np.cos(theta)+v*np.sin(theta))
                cols.append(np.r_[force,np.cross(cell['center_m']-C,force)]);owners.append(k);cellids.append(j)
    if not cols:return None
    A=np.asarray(cols).T
    B=np.array([[int(j==k) for j in cellids] for k in range(len(cells))]+[[int(i==k) for i in owners] for k in groups]+[[-int(i==k) for i in owners] for k in groups],float)
    b=np.array([c[0] for c in cells]+[v[1] for v in groups.values()]+[-v[0] for v in groups.values()])
    target=np.r_[F,H];sol=linprog(np.ones(A.shape[1]),A_ub=B,b_ub=b,A_eq=A,b_eq=target,bounds=(0,None),method='highs')
    if not sol.success:return None
    residual=float(np.max(np.abs(A@sol.x-target)));load=B@sol.x
    if residual>1e-5 or np.max(load-b)>1e-6:return None
    return dict(normal_N={k:float(v) for k,v in zip(groups,load[len(cells):])},peak_pressure_Pa={k:max(float(load[j])/cell[1] for j,cell in enumerate(cells) if cell[2]==k) for k in groups},residual_N_or_Nm=residual)
def numeric(P,S,M,order,cal,base):
    need(order==recipe(P,S,M),'wrong exact current seat force recipe')
    spec=PS.validate(S);who=order['actor'];N=T.Motion(M,base);K=SUP.Contacts(N);sk=N.skeleton[who];validate(cal,order,sk)
    # Original independent geometry, F3 and actual contact lifecycle
    # independently remeasured, compared to previous provisional report.
    verified=SR.measure(M,spec,base);need(verified['original_failures']==0,'original F3 not clear')
    caps=cal['normal_capacity_N'];phase=order['phases'];touch,le=phase['seat_touch_i'],phase['lean_end_i']
    mass=sk.mass;need(PT.num(mass,True),'missing calibrated body mass')
    C,A,H,err,inertia,principal=JF.force_traces(N,cal['body_parcels'],who)
    by={s.id:s for s in K.good};report=[];failures=[]
    for i in range(N.n):
        demand=mass*(A[i]+[0.,PT.G,0.]);tau=H[i];patches=[];bad=[]
        for p in PATCHES:
            if p=='seat_bottom' and not touch<=i<le:continue
            surf=order['support'][p]['surface'];s=by[surf['id']];poly=PC.contact_patch(N,K,SUP,who,p,s,i,cal['contact_m'][p])
            if poly is None:bad.append(p);continue
            lower=0.
            if p=='seat_bottom':
                u=SP.smooth((i-touch)/max(1,phase['settle_end_i']-touch));v=1-SP.smooth((i-phase['rise_start_i'])/max(1,le-phase['rise_start_i']))
                lower=float(order['initial_min_seat_bw']*mass*PT.G*u*v)
            if lower>caps[p]:bad.append(p);continue
            patches.append(dict(group=p,vertices=poly,normal=s.up(N)[i],capacity_N=caps[p],min_N=lower,pressure_Pa=cal['pressure_Pa'][p],mu=min(s.mu,cal['friction'][p],SUP.AMAX/PT.G)))
        witness=None if bad else wrench(patches,demand,tau,C[i])
        if witness is None:failures.append(dict(i=i,reason='missing or overloaded exact material patch '+','.join(bad) if bad else 'actual calibrated full articulated angular/force/pressure wrench infeasible'))
        report.append(dict(i=i,active_patches=[p['group'] for p in patches],force_demand_N=demand.tolist(),moment_demand_Nm=tau.tolist(),model_feasible=witness is not None,witness=witness))
    return dict(format=RESULT,recipe_sha256=sha(order),calibration_sha256=sha(cal),actor=who,chair=order['chair'],native_ticks=N.n,source_effects=order['source_effects'],original_F3_failures=verified['original_failures'],original_F3_reviews=verified['original_reviews'],full_numeric_coverage=True,model_feasible=not failures,measurements_verified=False,production_eligible=False,source_authority='HOLD_COMPLETE_CHAIR_VOLUME_MATERIAL_AND_INDEPENDENT_PRESSURE_TRACE',rows=report,failures=failures)
