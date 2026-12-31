"""Draft translational braking necessary-condition diagnostic.
Independently samples typed ambient field and trajectory clock. No COM,
contact geometry, torque, articulation, force application or source approval.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
import numpy as np
RULES='translational-braking-1'
TRAJ='translational-trajectory-draft-1'
ASSUME='translational-assumptions-draft-1'
MODES={'UNKNOWN','GROUND_HYPOTHESIS','AIR_HYPOTHESIS'}
ROLES={'legacy_unknown','source_run_stance_hypothesis','source_run_flight_hypothesis','terminal_stance_hypothesis'}
EPS=1e-6
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def num(x):return type(x) in (float,int) and math.isfinite(x)
def vec(x,n=3):
 a=np.asarray(x,float);need(a.shape==(n,) and np.isfinite(a).all(),'invalid numeric vector');return a
def require_keys(d,keys,where):need(isinstance(d,dict) and set(d)==set(keys.split()),'unexpected/missing '+where+' fields')
def source_mode(r):
 mode=r['mode'];role=r['contact_role'];need(mode in MODES and role in ROLES,'unknown contact source role or mode')
 need((mode,role) in {('UNKNOWN','legacy_unknown'),('GROUND_HYPOTHESIS','source_run_stance_hypothesis'),('GROUND_HYPOTHESIS','terminal_stance_hypothesis'),('AIR_HYPOTHESIS','source_run_flight_hypothesis')},'contact mode conflicts with source role')
 support=r['support_features'];need(isinstance(support,list) and len(set(support))==len(support) and set(support)<={'Lfoot','Rfoot','Lhand','Rhand'},'invalid support features')
 if mode=='AIR_HYPOTHESIS':need(not support,'air cannot claim ground support')
 if mode=='GROUND_HYPOTHESIS':need(bool(support),'ground hypothesis requires proposed support features')
 if mode=='UNKNOWN':need(not support,'unknown contact cannot claim support')
 return mode
def audit(T,A,field,trajectory_sha,assumptions_sha,world_sha,engine_sha,pressure_sha):
 require_keys(A,'format draft_only trajectory_sha256 world_sha256 native_sha256 coupling mu gravity vertical_acceleration_basis material_provisional role_basis actors force_bound_basis','assumptions')
 need(A['format']==ASSUME and A['draft_only'] is True and A['material_provisional'] is True and A['trajectory_sha256']==trajectory_sha and A['world_sha256']==world_sha,'assumptions not exact draft pins')
 C,mu,g=(A[k] for k in ('coupling','mu','gravity'))
 need(all(num(x) for x in (C,mu,g)) and 0<=C<=1 and 0<=mu<=2 and g>0,'invalid provisional coupling/friction/gravity bounds')
 need(A['vertical_acceleration_basis'] in ('ROOT_PROXY_AS_COM_HYPOTHESIS','ZERO_COM_ACCEL_HYPOTHESIS') and A['role_basis']=='native root translation proxy; articulated COM unresolved' and A['force_bound_basis']=='coupled typed ambient field only; no extra hidden horizontal force','unsupported force/COM assumptions; no post hoc exemption')
 require_keys(T,'format draft_only native_sha256 world_sha256 method rate_hz source_basis actor_ids samples','trajectory')
 need(T['format']==TRAJ and T['draft_only'] is True and T['native_sha256']==A['native_sha256'] and T['world_sha256']==world_sha,'trajectory not exact draft native/world pins')
 ids=T['actor_ids'];need(isinstance(ids,list) and ids and len(set(ids))==len(ids) and set(ids)==set(A['actors']),'actor roster mismatch')
 need(all(isinstance(A['actors'][a],str) and A['actors'][a] for a in ids),'source role roster missing')
 method=T['method'];need(method in ('centered_position','semi_implicit_state'),'unknown actual time integration method')
 F=T['samples'];rate=T['rate_hz'];need(num(rate) and rate>0 and len(F)>=(3 if method=='centered_position' else 2),'insufficient actual sampled times')
 for i,f in enumerate(F):
  require_keys(f,'frame t actors','sample');need(num(f['frame']) and num(f['t']) and set(f['actors'])==set(ids),'missing/extra actor sample')
  if i:need(abs(f['t']-F[i-1]['t']-1/rate)<2e-4 and f['frame']>F[i-1]['frame'],'missing/duplicated/out-of-order sample clock')
  for a,r in f['actors'].items():
   require_keys(r,'p v field_point_m field_offset_m mode contact_role support_features claimed','actor sample');source_mode(r);p=vec(r['p']);need(np.linalg.norm(vec(r['field_point_m'])-p-vec(r['field_offset_m']))<EPS,'typed field sample point detached from root offset')
   if method=='semi_implicit_state':vec(r['v'])
   else:need(r['v'] is None,'centered trajectory cannot supply asserted velocity')
   if r['claimed'] is not None:
    require_keys(r['claimed'],'ambient_mps2 normal_per_mass_mps2 traction_mps2 net_horizontal_mps2 friction_ratio','claimed forces')
    vec(r['claimed']['ambient_mps2']);vec(r['claimed']['traction_mps2'],2);vec(r['claimed']['net_horizontal_mps2'],2)
    need(num(r['claimed']['normal_per_mass_mps2']) and num(r['claimed']['friction_ratio']),'invalid claimed reaction/friction')
 rows=[];counts={}
 for i in range(1,len(F)-1) if method=='centered_position' else range(len(F)-1):
  f=F[i];t=f['t'];dt=F[i+1]['t']-t
  for a,r in f['actors'].items():
   mode=r['mode'];p=vec(r['p']);q=vec(F[i+1]['actors'][a]['p']);claim=r['claimed'];issues=[]
   if method=='centered_position':
    dt0=t-F[i-1]['t'];p0=vec(F[i-1]['actors'][a]['p']);v0=(p-p0)/dt0;v1=(q-p)/dt;ac=2*(v1-v0)/(dt+dt0);v=(v0+v1)/2;closure=0.
   else:
    v=vec(r['v']);v1=vec(F[i+1]['actors'][a]['v']);ac=(v1-v)/dt;closure=float(np.linalg.norm((q-p-v1*dt)[[0,2]]))
    if closure>EPS:issues.append('ROOT_POSITION_INTEGRATION_MISMATCH')
   ambient=vec(field(vec(r['field_point_m']),t));body=C*ambient;traction=ac[[0,2]]-body[[0,2]]
   ay=ac[1] if A['vertical_acceleration_basis']=='ROOT_PROXY_AS_COM_HYPOTHESIS' else 0.
   normal=0. if mode=='AIR_HYPOTHESIS' else g+ay-body[1]
   tr=float(np.linalg.norm(traction));required_mu=tr/normal if normal>EPS else None
   if mode=='AIR_HYPOTHESIS':
    if tr>EPS:issues.append('AIR_HORIZONTAL_TRACTION_IMPOSSIBLE_UNDER_DECLARED_FIELD')
   else:
    if normal<-EPS:issues.append('GROUND_NORMAL_WOULD_REQUIRE_TENSION_UNDER_PROVISIONAL_COM')
    if tr>mu*max(0.,normal)+EPS:issues.append('EXCEEDS_PROVISIONAL_GROUNDED_TRANSLATIONAL_FRICTION')
   if claim is not None:
    if np.linalg.norm(vec(claim['ambient_mps2'])-ambient)>EPS:issues.append('TYPED_FIELD_CLAIM_MISMATCH')
    if abs(claim['normal_per_mass_mps2']-max(0.,normal))>EPS:issues.append('NORMAL_CLAIM_MISMATCH')
    if np.linalg.norm(vec(claim['traction_mps2'],2)-traction)>EPS:issues.append('TRACTION_CLAIM_MISMATCH')
    if np.linalg.norm(vec(claim['net_horizontal_mps2'],2)-ac[[0,2]])>EPS:issues.append('NET_HORIZONTAL_CLAIM_MISMATCH')
    if abs(claim['friction_ratio']-(required_mu if required_mu is not None else 0.))>EPS:issues.append('FRICTION_RATIO_CLAIM_MISMATCH')
   v_h=v[[0,2]];speed=float(np.linalg.norm(v_h));power=float(v_h@ac[[0,2]])
   verdict='FAIL' if issues else 'NEEDS REVIEW'
   rows.append(dict(frame=f['frame'],t=t,actor=a,source_actor_role=A['actors'][a],contact_mode=mode,contact_role=r['contact_role'],support_features=r['support_features'],dt_seconds=dt,root_m=p.tolist(),root_proxy_acceleration_mps2=ac.tolist(),typed_ambient_mps2=ambient.tolist(),coupled_field_mps2=body.tolist(),vertical_COM_acceleration_hypothesis_mps2=float(ay),normal_hypothesis_per_mass_mps2=float(normal),required_horizontal_traction_per_mass_mps2=traction.tolist(),required_mu=required_mu,provisional_mu_limit=mu,position_integration_residual_m=closure,speed_mps=speed,net_horizontal_power_per_mass_w_per_kg=power,verdict=verdict,findings=issues or ['NECESSARY_TRANSLATION_ONLY_NO_CONTACT_ANATOMICAL_COM_OR_LOAD_PROOF']))
   counts[verdict]=counts.get(verdict,0)+1
 return dict(rules=RULES,status='FAIL_PROVISIONAL_TRANSLATIONAL_MODEL' if counts.get('FAIL') else 'NEEDS REVIEW',draft_only=True,trajectory_sha256=trajectory_sha,assumptions_sha256=assumptions_sha,typed_world_sha256=world_sha,world_engine_sha256=engine_sha,pressure_engine_sha256=pressure_sha,native_sha256=T['native_sha256'],samples=len(F),rate_hz=rate,method=method,counts=counts,unscored_boundary_actor_samples=(2 if method=='centered_position' else 1)*len(ids),rows=rows,limitations='Provisional necessary horizontal translation condition only. Root ground-reference is not articulated COM. Gravity and coupling/friction hypotheses are not materials measurements. Air hypothesis rejects ground traction but does not certify ballistic vertical motion. Contact/sole/palm/load/torque/geometry/source gates remain mandatory. No PASS authority.')
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--trajectory',required=True);p.add_argument('--assumptions',required=True);p.add_argument('--world',required=True);p.add_argument('--out',required=True);a=p.parse_args()
 root=Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'world'))
 try:
  import engine,pressure
  W=engine.load_world(a.world)
  r=audit(json.loads(Path(a.trajectory).read_text()),json.loads(Path(a.assumptions).read_text()),W.field,sha(a.trajectory),sha(a.assumptions),sha(a.world),sha(engine.__file__),sha(pressure.__file__))
 except (ValueError,KeyError,IndexError,TypeError,OSError,AttributeError,ArithmeticError) as e:r=dict(rules=RULES,status='FAIL_INPUT',draft_only=True,error=str(e))
 Path(a.out).write_text(json.dumps(r,indent=2));print(r['status'],r.get('counts',r.get('error')));return 2 if r['status'].startswith('FAIL') else 3
if __name__=='__main__':raise SystemExit(main())
