"""Necessary global discrete momentum target for a stationary source jump.

No edited joint path is returned. This sparse LP retains exact source time,
source support patches, original calibrated mass, existing pressure/friction/
normal-capacity constraints, endpoint COM position and finite-difference
velocity, and total angular impulse about a fixed world origin. It relaxes
only the unavailable inverse articulated-body kinematics and tissue response.
A feasible LP is a candidate dynamical target, NOT a feasible body pose,
independent physical performance, contact load peak, or production approval.
"""
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import coo_matrix
from motion import grounded_jump_force_diagnostics as GD,grounded_jump_force as GJF
from world import prop_calibration as PCAL,prop_transport as PT
from finish import production_cels as PC
need=PC.need
FORMAT='grounded-jump-constrained-target-1'
class Linear:
    def __init__(self,n):self.n=n;self.rows=[];self.cols=[];self.data=[];self.b=[]
    def add(self,row,v):
        k=len(self.b);self.b.append(float(v))
        for i,w in row.items():
            if w:self.rows.append(k);self.cols.append(i);self.data.append(float(w))
    def matrix(self):return coo_matrix((self.data,(self.rows,self.cols)),shape=(len(self.b),self.n)).tocsr()
def merge(*args):
    d={}
    for a in args:
        for k,v in a.items():d[k]=d.get(k,0.)+v
    return d
def scale(d,v):return {k:x*v for k,x in d.items()}
def model(C,A,H,patches,i,j,hz,mass,length):
    """Exact profile over inclusive ticks [i,j], with unchanged adjacent COM.
    Unknown inverse FK is not solved; the profile can falsify a candidate
    necessary boundary or furnish a local continuous constrained target.
    """
    C=np.asarray(C,float);A=np.asarray(A,float);H=np.asarray(H,float)
    need(C.shape==A.shape==H.shape and C.ndim==2 and C.shape[1]==3 and np.isfinite([C,A,H]).all(),'complete calibrated COM/force/moment traces required')
    need(0<i<j<len(C)-1 and set(patches)==set(range(i,j+1)) and hz>0 and mass>0 and length>0,'exact complete native jump and neighboring endpoint scope')
    dt=1/hz;w=mass*PT.G;factor=mass*hz**2;gravity=np.array([0.,-w,0.]);origin=C[i].copy()
    F=mass*(A+np.array([0,PT.G,0]));T=H+np.cross(C-origin,mass*A);G0=np.cross(C-origin,gravity)
    # Verify exact central acceleration used by the source model before
    # treating its original endpoints/impulses as finite-difference facts.
    need(np.max(np.abs(A[i:j+1]-(C[i+1:j+2]-2*C[i:j+1]+C[i-1:j])*hz**2))<=1e-7,'calibrated force trace uses another native derivative')
    cones={};offs={};n=0
    for k in range(i,j+1):
        if patches[k]:
            q=GD.Cone(patches[k],origin);cones[k]=q;offs[k]=n;n+=q.n
    need(cones,'no actual source support patches')
    z0=n;n+=3*(j-i+3);t=n;u=n+1;n+=2
    def z(k,a):return z0+3*(k-i+1)+a
    def expr(k,a):
        if k not in cones:return {}
        return {offs[k]+p:x for p,x in enumerate(cones[k].A[a])}
    G=np.array([[0.,0.,w],[0.,0.,0.],[-w,0.,0.]])/factor
    # cross(delta_C,gravity): [w*delta_z, 0, -w*delta_x].
    def actual_m(k,a):return merge(expr(k,a+3),{z(k,b):G[a,b] for b in range(3)})
    eq=Linear(n);ub=Linear(n)
    def abs_bound(row,target,limit):
        ub.add(merge(row,{t:-limit}),target);ub.add(merge(scale(row,-1),{t:-limit}),-target)
    for k in range(i,j+1):
        if k in cones:
            q=cones[k]
            for row,b in zip(q.B,q.bounds):ub.add({offs[k]+p:x for p,x in enumerate(row)},b)
        for a in range(3):
            eq.add(merge(expr(k,a),{z(k-1,a):-1.,z(k,a):2.,z(k+1,a):-1.}),F[k,a])
            abs_bound(expr(k,a),F[k,a],w)
            abs_bound(actual_m(k,a),T[k,a]-G0[k,a],w*length)
            abs_bound({z(k,a):1.},0.,factor*length)
            ub.add({z(k,a):1.,u:-factor*length},0.)
            ub.add({z(k,a):-1.,u:-factor*length},0.)
    for a in range(3):
        row={}
        for k in range(i,j+1):
            for col,value in actual_m(k,a).items():row[col]=row.get(col,0.)+value
        eq.add(row,float(np.sum(T[i:j+1,a]-G0[i:j+1,a])))
    bounds=[(0,None)]*z0+[(None,None)]*(t-z0)+[(0,None),(0,None)]
    for k in (i-1,i,j,j+1):
        for a in range(3):bounds[z(k,a)]=(0.,0.)
    c=np.zeros(n);c[t]=1.
    res=linprog(c,A_ub=ub.matrix(),b_ub=ub.b,A_eq=eq.matrix(),b_eq=eq.b,bounds=bounds,method='highs')
    common=dict(format=FORMAT,native_i=[i,j],native_hz=hz,mass_kg=mass,world_moment_origin_m=origin.tolist(),n_native_ticks=j-i+1,pressure_cap_relaxed=False,friction_relaxed=False,normal_capacity_relaxed=False,source_retimed=False,articulated_pose_realized=False,physical_force_approved=False,production_release=False,limitations=['necessary discretized whole-body force/angular impulse target, no inverse articulated-body solution','contact force/pressure distribution existential only; actual per-contact claimed peak still requires verification','no human tissue or independent source physical/visual measurement'])
    if not res.success:return dict(**common,status='HOLD_NECESSARY_DYNAMIC_TARGET_INFEASIBLE' if res.status==2 else 'HOLD_NUMERICAL_OPTIMIZER_UNRESOLVED',solver_status=int(res.status),reason=res.message,rows=[])
    # Many equal minimax solutions have arbitrary large COM excursions.
    # Keep the primary optimum fixed to numerical objective precision only
    # (NOT a physical threshold), then independently minimize L-inf COM
    # displacement. All physical constraints remain identically unchanged.
    optimum=float(res.fun);bounds[t]=(0.,optimum+1e-8);c[:]=0.;c[u]=1.
    second=linprog(c,A_ub=ub.matrix(),b_ub=ub.b,A_eq=eq.matrix(),b_eq=eq.b,bounds=bounds,method='highs')
    if not second.success:return dict(**common,status='HOLD_NUMERICAL_COM_TIEBREAK_UNRESOLVED',solver_status=int(second.status),reason=second.message,rows=[])
    x=second.x;need(np.max(np.abs(eq.matrix()@x-eq.b))<=1e-5 and np.max(ub.matrix()@x-ub.b)<=1e-5,'necessary profile LP witness escaped exact constraints')
    Z=x[z0:t].reshape(-1,3);cc=C[i-1:j+2]+Z/factor;rows=[];Mworld=[]
    need(np.array_equal(Z[[0,1,-2,-1]],np.zeros((4,3))),'native boundary COM/velocity changed')
    for k in range(i,j+1):
        idx=k-i+1;force=np.zeros(3);moment=np.zeros(3);pressure_utilization=None;capacity_utilization=None;
        if k in cones:
            q=cones[k];v=x[offs[k]:offs[k]+q.n];need(np.min(v)>=-1e-9 and np.max(q.B@v-q.bounds)<=1e-6,'actual pressure/friction/capacity witness escaped unchanged constraints')
            wrench=q.A@v;force=wrench[:3];moment=wrench[3:];ratios=(q.B@v)/q.bounds;pressure_utilization=float(max(ratios[:q.p]));capacity_utilization=float(max(ratios[q.p:]))
        acc=(cc[idx+1]-2*cc[idx]+cc[idx-1])*hz**2
        need(np.max(np.abs(force-mass*(acc+[0,PT.G,0])))<=1e-5,'necessary candidate violates exact central-difference force')
        torque=moment-np.cross(cc[idx]-origin,force)
        mw=moment+np.cross(cc[idx]-origin,gravity);Mworld.append(mw)
        if k not in cones:need(np.max(np.abs(torque))<=1e-9 and np.max(np.abs(acc+[0,PT.G,0]))<=1e-5,'candidate free-flight contains fictitious force/moment')
        rows.append(dict(i=k,COM_m=cc[idx].tolist(),force_N=force.tolist(),moment_about_COM_Nm=torque.tolist(),delta_COM_m=(cc[idx]-C[k]).tolist(),delta_force_N=(force-F[k]).tolist(),delta_moment_about_COM_Nm=(torque-H[k]).tolist(),max_model_pressure_cap_fraction=pressure_utilization,max_model_group_normal_cap_fraction=capacity_utilization,support='FINITE_CALIBRATED_BILATERAL' if k in cones else 'SOURCE_EXACT_FREE_FLIGHT'))
    residual=np.sum(np.array(Mworld)-T[i:j+1],axis=0)*dt
    need(np.max(np.abs(residual))<=1e-5,'whole-jump source boundary angular impulse differs')
    return dict(**common,status='NECESSARY_DYNAMIC_TARGET_FEASIBLE_IK_AND_PHYSICS_HELD',objective_normalized_linf=optimum,minimum_normalized_COM_linf_among_primary_optima=float(x[u]),endpoint_COM_position_and_velocity_preserved=True,angular_impulse_residual_Nms=residual.tolist(),peak_COM_correction_m=float(np.linalg.norm(Z/factor,axis=1).max()),peak_force_correction_N=float(max(np.linalg.norm(r['delta_force_N']) for r in rows)),peak_moment_correction_Nm=float(max(np.linalg.norm(r['delta_moment_about_COM_Nm']) for r in rows)),rows=rows)

def propose(S,M,order,cals,base):
    from gates import temporal as T,support as F
    # Original full GJF exact native/source scope independently replayed.
    baseline=GJF.numeric(S,M,order,cals,base);N=T.Motion(M,base);K=F.Contacts(N);surfs={x.id:x for x in K.good};results={}
    for aid,q in sorted(order['jumps'].items()):
        who=q['actor'];cal=cals[aid];i,j=q['native_i'];take,land=q['native_phases']['flight'];sid=q['ground']['surface']['id'];surface=surfs[sid];mass=N.skeleton[who].mass
        C,A,H,*_=GJF.force_traces(N,cal['body_parcels'],who)
        plant={}
        for ct,a,b in F.ground_claims(N):
            if a.get('actor')!=who or ct['mode']!='plant':continue
            lo,hi=ct['i']['hold']
            if max(lo,i)>min(hi,j):continue
            need(a['patch'] in ('Lsole','Rsole') and b['surface']==sid,'foreign actual primary sole in target optimizer')
            for k in range(max(lo,i),min(hi,j)+1):
                key=k,a['patch'][0];need(key not in plant,'duplicate actual primary sole');plant[key]=(ct,a,b)
        need(set(plant)=={(k,s) for k in [*range(i,take+1),*range(land,j+1)] for s in 'LR'},'exact native jump contact roster differs')
        patches={};missing=[]
        for k in range(i,j+1):
            patches[k]=[]
            if take<k<land:continue
            for side in 'LR':
                ct,a,b=plant[k,side];poly=PCAL.contact_patch(N,K,F,who,a['patch'],surface,k,cal['sole_contact_m'][side])
                if poly is None:missing.append((k,side));continue
                d=ct['load'];claim=d['claim']*(mass*PT.G if d['unit']=='BW' else 1.)
                patches[k].append(dict(group=ct['id'],vertices=poly,normal=surface.up(N)[k],capacity_N=min(cal['normal_capacity_N'][side],claim*(1+F.ROOM)),pressure_Pa=cal['sole_pressure_Pa'][side],mu=min(surface.mu,cal['ground_friction'],F.AMAX/PT.G)))
        if missing:results[aid]=dict(format=FORMAT,status='HOLD_ACTUAL_CALIBRATED_SOLE_AREA_MISSING',missing=missing,production_release=False);continue
        # Use actual source skeleton length scale only for a dimensionless
        # optimization objective, never a physical acceptance threshold.
        length=float(np.linalg.norm(N.joint(who,'pelvis')[i]-N.joint(who,'Lankle')[i]))
        results[aid]=model(C,A,H,patches,i,j,N.hz,mass,length)
    return dict(format=FORMAT+'-bundle',source_model_sha256=GD.sha(baseline),motion_semantic_sha256=baseline['motion_semantic_sha256'],source_recipe_sha256=baseline['recipe_sha256'],jumps=results,physical_force_approved=False,production_release=False)
