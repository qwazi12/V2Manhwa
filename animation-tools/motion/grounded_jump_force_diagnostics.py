"""Read-only causal localization of an exact failed stationary-jump force model.

Rebuilds the existing inscribed friction/conservative uniform-cell pressure
LP at each failed native tick. Subproblems and omitted-cap counterfactuals
are EXPLANATIONS only; no relaxed feasibility, calibration, pressure,
source or production approval. Closest feasible force/torque is a local
mathematical constraint for a future continuous grounded motion solver.
"""
import math,tempfile
from collections import Counter
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from motion import grounded_jump_force as GJF,grounded_jump_motion as GJP,worker as W,layout_approved as AAG
from motion.supported_posture import accel
from world import prop_calibration as PCAL,body_parcels as BP,prop_transport as PT,precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
from studio import role_output as RO
from manifest import Manifest
WORKER='motion/grounded_jump_force_diagnostics.py';KIND='grounded-jump-force-diagnosis';RULES='grounded-jump-force-diagnosis-1'
need=PC.need
def sha(d):return W.sha(W.canon(d))
def declaration(i):
    need(PC.AD.ident(i),'exact native force diagnosis output')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
class Cone:
    """Same fixed LP columns and constraints used by PCAL.distributed_wrench.
    Independent replay must agree with original feasibility; no changed caps.
    """
    def __init__(self,patches,C):
        cols=[];cells=[];groups={};owner=[];cellof=[];self.mu={}
        for p in patches:
            n=np.asarray(p['normal'],float);mu=p['mu'];key=p['group'];cap=p['capacity_N'];pressure=p['pressure_Pa']
            need(n.shape==(3,) and np.linalg.norm(n-np.array([0.,1.,0.]))<1e-6,'diagnostic grounded jump requires exact upward horizontal support')
            need(all(PT.num(v,True) for v in (cap,pressure)) and PT.num(mu) and mu<=2,'invalid exact calibrated pressure/friction/capacity')
            need(key not in groups or groups[key]==cap,'conflicting exact per-sole load cap');groups[key]=cap;self.mu[key]=mu
            ref=np.eye(3)[np.argmin(np.abs(n))];u=np.cross(n,ref);u/=np.linalg.norm(u);v=np.cross(n,u)
            for cell in PCAL.pressure_cells(p['vertices']):
                idx=len(cells);cells.append(pressure*cell['area_m2'])
                for j in range(8):
                    theta=2*np.pi*j/8;force=n+mu*(u*np.cos(theta)+v*np.sin(theta))
                    cols.append(np.r_[force,np.cross(cell['center_m']-C,force)]);owner.append(key);cellof.append(idx)
        need(cols,'actual diagnostic force contact area missing')
        self.A=np.asarray(cols).T;self.B=np.array([[int(v==j) for v in cellof] for j in range(len(cells))]+[[int(v==k) for v in owner] for k in groups],float)
        self.bounds=np.asarray(cells+list(groups.values()),float);self.p=len(cells);self.n=self.A.shape[1]
        self.pressure_total=float(sum(cells));self.normal_total=float(sum(groups.values()));self.groups=groups
    def bs(self,which):
        ix={'full':slice(None),'normal':slice(self.p,None),'pressure':slice(None,self.p),'none':slice(0,0)}[which]
        return self.B[ix],self.bounds[ix]
    def solve(self,axes,target,which='full',objective=None):
        B,b=self.bs(which);E=self.A[list(axes)];t=np.asarray(target,float);need(t.shape==(len(axes),),'wrong diagnostic target vector')
        c=np.ones(self.n) if objective is None else objective
        x=linprog(c,A_ub=B if len(B) else None,b_ub=b if len(B) else None,A_eq=E if len(E) else None,b_eq=t if len(E) else None,bounds=(0,None),method='highs')
        if not x.success:return None
        need((not len(E) or np.max(np.abs(E@x.x-t))<=1e-5) and (not len(B) or np.max(B@x.x-b)<=1e-6),'diagnostic LP returned an out-of-bounds numerical witness')
        return x.x
    def closest(self,axes,target,force=None):
        """Minimum L-infinity local correction within actual unchanged caps.
        When finding a moment constraint the actual net force is fixed.
        This is not a selected pose or continuous motion repair.
        """
        B,b=self.bs('full');A=self.A[list(axes)];y=np.asarray(target,float);n=self.n
        bb=np.vstack((np.c_[B,np.zeros(len(B))],np.c_[A,-np.ones(len(A))],np.c_[-A,-np.ones(len(A))]));bbv=np.r_[b,y,-y]
        E=np.c_[self.A[:3],np.zeros(3)] if force is not None else None
        x=linprog(np.r_[np.zeros(n),1.],A_ub=bb,b_ub=bbv,A_eq=E,b_eq=force,bounds=(0,None),method='highs')
        need(x.success,'actual calibrated cone local recovery LP failed');z=x.x[:n]
        need(np.max(B@z-b)<=1e-6 and (force is None or np.max(np.abs(self.A[:3]@z-force))<=1e-5),'calibrated recovery LP escaped actual constraints')
        v=A@z;delta=v-y;error=float(np.max(np.abs(delta)));need(error<=x.x[-1]+1e-5,'local solver residual does not match minimum bound')
        return dict(minimum_linf=error,actual_requested=y.tolist(),one_attainable_target=v.tolist(),delta=delta.tolist(),authority='LOCAL_MATHEMATICAL_CONSTRAINT_ONLY')
    def unknown_overlap(self,target,uncertainty):
        """Overapproximate independent axis serialization error box ONLY.
        This is possible numerical overlap, not actual force/torque authority.
        """
        B,b=self.bs('full');x=np.asarray(target,float);u=np.asarray(uncertainty,float)
        need(x.shape==u.shape==(6,) and np.isfinite(u).all() and (u>=0).all(),'invalid numerical uncertainty scope')
        A=np.vstack((B,self.A,-self.A));bound=np.r_[b,x+u,-x+u]
        p=linprog(np.zeros(self.n),A_ub=A,b_ub=bound,bounds=(0,None),method='highs')
        if not p.success:return False
        need(np.max(A@p.x-bound)<=1e-6,'uncertainty diagnostic LP escaped exact box')
        return True
    def moment_ranges(self,F):
        out=[]
        for j in range(3,6):
            lo=self.solve(range(3),F,objective=self.A[j]);hi=self.solve(range(3),F,objective=-self.A[j]);need(lo is not None and hi is not None,'could not bound attainable contact moment')
            a=float(self.A[j]@lo);b=float(self.A[j]@hi);need(a<=b+1e-6,'inconsistent attainable moment interval')
            out.append([a,b])
        return out
def constraint_reason(categories,force_near,moment_near,mass):
    q=set(categories);out=[]
    if 'NEGATIVE_NORMAL_REQUIRED' in q:out.append('Source-exact compression/takeoff/landing COM trajectory must require nonnegative upward ground reaction on each planted tick; a sole cannot pull the floor.')
    if q&{'PRESSURE_CAP','NORMAL_CAP','COUPLED_PRESSURE_AND_CAPACITY','FRICTION_CAPACITY_COUPLING','MOMENT_PRESSURE_CAP','MOMENT_NORMAL_CAP','MOMENT_COUPLED_CAPS'}:out.append('Recompute source-exact joint/COM trajectory and load distribution inside the existing per-sole normal and uniform pressure capacities. Do not change calibrated material values to fit motion.')
    if q&{'FRICTION_CONE','SUPPORT_ANGULAR_CONE','COUPLED_ANGULAR_VECTOR','MOMENT_COMPONENT_OUTSIDE'}:out.append('Calibrated whole-body COM/angular acceleration must keep the actual six-dimensional force/moment inside the existing finite sole friction cone and pressure constraints at all planted ticks.')
    if force_near is not None:out.append('Minimum local L-infinity force correction in N gives a necessary COM acceleration change only. It is not a feasible continuous pose/trajectory.')
    if moment_near is not None:out.append('Minimum local L-infinity torque correction in Nm holds actual net force fixed; a future solver must meet these angular constraints with calibrated body parcels continuously, not choose unrelated poses per tick.')
    if not out:out.append('Inspect exact source/measurement scope and current numerical evidence before motion changes.')
    return out
def ground_failure(patches,F,T,C,*,mass,force_uncertainty_N,angular_uncertainty_Nm):
    F=np.asarray(F,float);T=np.asarray(T,float);target=np.r_[F,T]
    need(np.isfinite(target).all() and mass>0,'invalid required source force/moment')
    cone=Cone(patches,C);base=cone.solve(range(6),target);old=PCAL.distributed_wrench(patches,F,T,C)
    need((base is not None)==(old is not None),'independent failure localization disagrees with actual calibrated pressure LP')
    if old is not None:return dict(status='FEASIBLE',categories=[],actual_required_force_N=F.tolist(),actual_required_moment_Nm=T.tolist(),no_approval=True)
    cats=[];v=cone.solve([1],[F[1]]);force=cone.solve(range(3),F)
    force_near=moment_near=ranges=None
    if F[1]<-1e-5:cats.append('NEGATIVE_NORMAL_REQUIRED')
    if v is None and F[1]>=-1e-5:
        pn=cone.solve([1],[F[1]],'normal') is not None;pp=cone.solve([1],[F[1]],'pressure') is not None
        if pn and pp:cats.append('COUPLED_PRESSURE_AND_CAPACITY')
        else:
            if not pp:cats.append('PRESSURE_CAP')
            if not pn:cats.append('NORMAL_CAP')
    if force is None:
        if v is not None:
            if cone.solve(range(3),F,'none') is None:cats.append('FRICTION_CONE')
            else:
                pn=cone.solve(range(3),F,'normal') is not None;pp=cone.solve(range(3),F,'pressure') is not None
                if pn and pp:cats.append('FRICTION_CAPACITY_COUPLING')
                else:
                    if not pn:cats.append('NORMAL_CAP')
                    if not pp:cats.append('PRESSURE_CAP')
        force_near=cone.closest(range(3),F);force_near['delta_COM_acceleration_mps2']=(np.asarray(force_near['delta'])/mass).tolist()
    else:
        ranges=cone.moment_ranges(F)
        outside=[k for k,(lo,hi) in zip(('X','Y','Z'),ranges) if T[('X','Y','Z').index(k)]<lo-1e-5 or T[('X','Y','Z').index(k)]>hi+1e-5]
        cats.append('MOMENT_COMPONENT_OUTSIDE' if outside else 'COUPLED_ANGULAR_VECTOR')
        if cone.solve(range(6),target,'none') is None:cats.append('SUPPORT_ANGULAR_CONE')
        else:
            pn=cone.solve(range(6),target,'normal') is not None;pp=cone.solve(range(6),target,'pressure') is not None
            if pn and pp:cats.append('MOMENT_COUPLED_CAPS')
            else:
                if not pn:cats.append('MOMENT_NORMAL_CAP')
                if not pp:cats.append('MOMENT_PRESSURE_CAP')
        moment_near=cone.closest(range(3,6),T,force=F);moment_near['outside_component_axes']=outside
    cats=sorted(set(cats))
    uncertainty=np.r_[np.repeat(float(force_uncertainty_N),3),np.repeat(float(angular_uncertainty_Nm),3)]
    overlap=cone.unknown_overlap(target,uncertainty)
    return dict(status='INFEASIBLE_EXACT_MODEL',categories=cats,actual_required_force_N=F.tolist(),actual_required_moment_Nm=T.tolist(),vertical_only_feasible=v is not None,net_force_only_feasible=force is not None,pressure_area_total_capacity_N=cone.pressure_total,per_sole_total_capacity_N=cone.normal_total,friction=dict(cone.mu),attainable_moment_component_intervals_Nm=ranges,nearest_force_constraint=force_near,nearest_moment_constraint=moment_near,serialization_box_possible_overlap=overlap,force_serialization_uncertainty_N=force_uncertainty_N,angular_serialization_uncertainty_Nm=angular_uncertainty_Nm,calibration_parameter_uncertainties='NOT_SUPPLIED: no measured error interval or alternate material values assumed',counterfactual_authority='DIAGNOSTIC_ONLY: omitted-cap subproblems never qualify motion',no_approval=True,solver_constraints=constraint_reason(cats,force_near,moment_near,mass))
def air_failure(A,H,E,*,mass,force_uncertainty_N):
    A=np.asarray(A,float);H=np.asarray(H,float);av=abs(float(A[1])+PT.G);ah=float(np.linalg.norm(A[[0,2]]));t=float(np.linalg.norm(H));cats=[]
    if av>.5:cats.append('FREE_FLIGHT_VERTICAL_COM')
    if ah>.5:cats.append('FREE_FLIGHT_HORIZONTAL_COM')
    if t>E+1e-9:cats.append('FREE_FLIGHT_ANGULAR_MOMENTUM')
    return dict(status='INFEASIBLE_EXACT_MODEL' if cats else 'FEASIBLE',categories=cats,actual_required_force_N=(mass*(A+[0,PT.G,0])).tolist(),actual_required_moment_Nm=H.tolist(),vertical_accel_residual_mps2=av,horizontal_accel_mps2=ah,angular_rate_Nm=t,force_serialization_uncertainty_N=force_uncertainty_N,angular_serialization_uncertainty_Nm=E,no_approval=True,solver_constraints=['Actual calibrated parcel COM must be ballistic under gravity and whole-body angular momentum conserved without support, using unchanged source flight/landing ticks and continuous coordinated body pose. Do not introduce external fictitious force.'] if cats else [])
def force_uncertainty(N,cal,who):
    # Same serialization error envelope used by GJF.force_traces, separate
    # from any unsupplied measurement/calibration uncertainty.
    rows=BP.validate(cal,N.skeleton[who],N.data['skeletons'][who]['sha256'],who);total=0.
    for joint,points,mass in rows:
        eps=math.sqrt(3)*float(N.q)/2+4e-9*len(N.turn[who])*float(np.linalg.norm(points,axis=1).max())
        total+=float(sum(mass))*4*eps*N.hz**2
    return total
def intervals(rows):
    out=[]
    for r in rows:
        cats=r['categories'];k=r['i']
        if out and out[-1]['i'][1]+1==k and out[-1]['categories']==cats:out[-1]['i'][1]=k
        else:out.append(dict(i=[k,k],categories=cats))
    return out
def localize(S,M,order,cals,base,report):
    from gates import temporal as T,support as F
    need(report.get('format')=='grounded-jump-force-numeric-model-1' and report['recipe_sha256']==sha(order) and report['motion_semantic_sha256']==GJP.semantic_motion(M) and report['model_calibration_sha256']=={a:sha(cals[a]) for a in sorted(cals)} and report['full_numeric_coverage'] is True,'foreign or incomplete exact native model result')
    need(sha(S)==order['stage_semantic_sha256'] and M['parents']['stage']==sha(S) and M['samples_n']==order['samples_n'],'actual motion/stage source scope differs')
    need(report['failures']==[dict(action=a,**v) for a,x in sorted(report['jumps'].items()) for v in x['failures']] and report['model_feasible']==(not report['failures']),'original model failed-unit roster inconsistent')
    N=T.Motion(M,base);K=F.Contacts(N);U=F.Units(N,K);surfs={x.id:x for x in K.good};out={}
    for aid,q in sorted(order['jumps'].items()):
        who=q['actor'];c=cals[aid];GJF.validate(c,order,N.skeleton[who]);rp=report['jumps'][aid];i,j=q['native_i'];take,land=q['native_phases']['flight'];sid=q['ground']['surface']['id'];surf=surfs[sid];mass=N.skeleton[who].mass
        ground=q['ground'];ob=ground['object'];need(next(x for x in M['surfaces'] if x['id']==sid)==ground['surface'] and next(x for x in M['objects'] if x['id']==ob['id'])==dict(id=ob['id'],static=True,transforms=[dict(p=ob['p'],q=ob['q'])]),'actual source ground differs')
        C,A,H,E,I,principal=GJF.force_traces(N,c['body_parcels'],who);eps=force_uncertainty(N,c['body_parcels'],who)
        nominal=U.centre((who,));nominal_acc=accel(nominal,N.hz)
        plant={}
        for ct,a,b in F.ground_claims(N):
            if a.get('actor')!=who or ct['mode']!='plant':continue
            lo,hi=ct['i']['hold']
            if max(lo,i)>min(hi,j):continue
            need(a.get('patch') in ('Lsole','Rsole') and b['surface']==sid,'foreign actual primary sole')
            for k in range(max(lo,i),min(hi,j)+1):
                key=(k,a['patch'][0]);need(key not in plant,'duplicate actual primary sole');plant[key]=(ct,a,b)
        need(set(plant)=={(k,s) for k in [*range(i,take+1),*range(land,j+1)] for s in 'LR'},'exact actual primary support timing differs')
        grouped={}
        for f in rp['failures']:grouped.setdefault(f['i'],[]).append(f)
        model_rows={r['i']:r for r in rp['rows']};need(len(model_rows)==len(rp['rows']) and set(model_rows)==set(range(i,j+1)) and all(r['feasible'] or k in grouped for k,r in model_rows.items()),'incomplete original native model evaluation/failure unit roster')
        rows=[]
        for k,old in sorted(grouped.items()):
            need(i<=k<=j,'foreign original model failure tick')
            Freq=mass*(A[k]+[0,PT.G,0]);Treq=H[k]
            if model_rows[k]['feasible'] and all('does not substantiate' in f['reason'] for f in old):
                facts=[]
                for f in old:
                    cid=f['contact'];ct=next(v[0] for v in plant.values() if v[0]['id']==cid);d=ct['load'];claim=d['claim']*(mass*PT.G if d['unit']=='BW' else 1.)
                    peak=max((r.get('normal_N',{}).get(cid,0.) for r in rp['rows']),default=0.)
                    need(peak<claim*(1-F.ROOM),'original declared peak failure not reproduced')
                    facts.append(dict(contact=cid,declared_N=claim,modeled_peak_N=peak,minimum_required_peak_N=claim*(1-F.ROOM)))
                row=dict(status='INFEASIBLE_DECLARED_LOAD_SCOPE',categories=['DECLARED_LOAD_PEAK_NOT_SUBSTANTIATED'],claims=facts,no_approval=True,solver_constraints=['Actual modeled load peak must substantiate independently declared source/native contact load within the existing tolerance; no relabeling a capacity as measured peak.'])
            elif take<k<land:row=air_failure(A[k],Treq,float(E[k]),mass=mass,force_uncertainty_N=eps)
            else:
                patches=[]
                for side in 'LR':
                    ct,a,b=plant[k,side];poly=PCAL.contact_patch(N,K,F,who,a['patch'],surf,k,c['sole_contact_m'][side])
                    if poly is None:continue
                    d=ct['load'];claim=d['claim']*(mass*PT.G if d['unit']=='BW' else 1.)
                    patches.append(dict(group=ct['id'],vertices=poly,normal=surf.up(N)[k],capacity_N=min(c['normal_capacity_N'][side],claim*(1+F.ROOM)),pressure_Pa=c['sole_pressure_Pa'][side],mu=min(surf.mu,c['ground_friction'],F.AMAX/PT.G)))
                if len(patches)!=2:row=dict(status='INFEASIBLE_EXACT_CONTACT_SCOPE',categories=['MISSING_CALIBRATED_SOLE_AREA'],no_approval=True,solver_constraints=['Actual finite clipped sole bearing area within precise contact gap/compression must exist on both source supports; no inferred or duplicate load patch.'])
                else:row=ground_failure(patches,Freq,Treq,C[k],mass=mass,force_uncertainty_N=eps,angular_uncertainty_Nm=float(E[k]))
            need(row['status']!='FEASIBLE' and row['categories'],'original model failure not reproduced by independent diagnostic LP/flight')
            row.update(i=k,original_failure=old,calibrated_vs_nominal_COM_delta_m=(C[k]-nominal[k]).tolist(),calibrated_vs_nominal_COM_acceleration_delta_mps2=(A[k]-nominal_acc[k]).tolist())
            rows.append(row)
        need(set(grouped)=={r['i'] for r in rows},'missing independent model failure localization')
        out[aid]=dict(actor=who,native_i=[i,j],original_failed_ticks=len(grouped),localized_ticks=len(rows),intervals=intervals(rows),category_counts=dict(sorted(Counter(x for r in rows for x in r['categories']).items())),rows=rows,calibrated_vs_nominal_COM_peak_m=float(np.linalg.norm(C[i:j+1]-nominal[i:j+1],axis=1).max()),calibrated_vs_nominal_accel_peak_mps2=float(np.linalg.norm(A[i:j+1]-nominal_acc[i:j+1],axis=1).max()))
    return dict(format=KIND+'-1',source_model_report_sha256=sha(report),recipe_sha256=sha(order),motion_semantic_sha256=GJP.semantic_motion(M),jumps=out,model_repaired=False,physical_force_approved=False,pressure_measured=False,production_release=False,authority='INDEPENDENT_READ_ONLY_INFEASIBILITY_LOCALIZATION_ONLY',limitation='counterfactual cap removal and closest local targets diagnose constraints only; no relaxed acceptance or inferred material value; global continuous source-constrained physical solve and independent real calibration remain required')

def current_inputs(m,c,rec,selected,guards):
    import gateset as GS
    from studio.manifest import Manifest
    ids=[i for i in selected if rec[i][1]['kind']!='code'];pi,mi,wi,ri=[AAG.one(rec,ids,k) for k in (GJF.PROOF,'motion',GJF.WORK,GJF.REVIEW)]
    need(set(ids)=={pi,mi,wi,ri} and not [i for i in guards if rec[i][1]['kind']!='code'],'exact source force proof, actual motion, work order and calibration review selected only')
    a=rec[pi][1];need(a['draft'] is True and not rec[mi][1]['draft'] and m.source_ok(),'current diagnostic physical model proof/non-draft numeric motion and original source permission required')
    need({i for i in PC.selected(a) if rec[i][1]['kind']!='code'}=={mi,wi,ri},'wrong exact source model proof inputs')
    witness=GS.witness_rows(m,pi,a['version'],a['fp'],GJF.P_GATE,GJF.RULES)
    need(witness and any(v['rule']=='GJF-MODEL-01' and v['verdict']=='PASS' for v in witness),'current exact independently replayed force model technical witness missing')
    need(all(not q['draft'] for i,(_,q) in rec.items() if i!=pi),'another draft cannot supply current independent source calibration/motion')
    src={i:v for i,v in rec.items() if i!=pi};w=GJF.work_current(m,c,src,wi);r,sig=GJF.review_current(m,c,src,ri)
    d=AAG.data(rec,pi);need(d['motion']==PC.pin(rec[mi][1]) and d['work_order']==PC.pin(rec[wi][1]) and d['review']==PC.pin(rec[ri][1]) and r['work_order']==d['work_order'] and d['signed_source_calibration']==sig,'source model proof belongs to another current reviewed force calibration/motion')
    GJF.numeric_witness(m,mi)
    need(d['report']['model_feasible']==(not any(v['rule']=='GJF-MODEL-02' and v['verdict']=='FAIL' for v in witness)),'original current force model failure witness differs')
    return pi,mi,wi,ri,w,r,d,sig
def derive(m,c,rec,selected,guards):
    pi,mi,wi,ri,w,r,d,sig=current_inputs(m,c,rec,selected,guards)
    S=AAG.data(rec,w['roles']['stage']['id']);M=AAG.data(rec,mi);cals={a:AAG.data(rec,v['calibration']['id']) for a,v in r['records'].items()}
    rigs={p['sha256']:p['id'] for p in w['rigs'].values()};need(set(rigs)=={v['sha256'] for v in M['skeletons'].values()},'actual diagnostic motion force rig differs')
    with tempfile.TemporaryDirectory(prefix='native-force-diagnosis-') as t:
        base=Path(t)
        for v in M['skeletons'].values():
            path=rec[rigs[v['sha256']]][0];need(path.name==v['path'],'actual diagnostic selected rig filename differs');raw=path.read_bytes();dest=base/path.name
            need(not dest.exists() or dest.read_bytes()==raw,'diagnostic rig basename alias');dest.write_bytes(raw)
        result=localize(S,M,w['recipe'],cals,base,d['report'])
    return dict(format=KIND+'-record-1',proof=PC.pin(rec[pi][1]),motion=PC.pin(rec[mi][1]),work_order=PC.pin(rec[wi][1]),source_calibration_review=PC.pin(rec[ri][1]),source_signatures=sig,diagnosis=result,production_release=False)
def stage_metadata(m,root,project,selected,guards,output,declared,*,code_only=True):
    need(type(code_only) is bool,'invalid diagnosis mode')
    if code_only:need(output is None,'code-only no output');return dict(authority='CODE_ONLY_NO_OUTPUT')
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact grounded jump diagnosis declaration')
    hits=[x for x in project['stages'] if x.get('run')==['{py}',WORKER,KIND] and x.get('makes')==[declared]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])==set(selected),'native failure localization must remain diagnostic')
    p=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards)
    d=derive(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';source=sha(live.d['source'])
    def fresh():
        fm,fc,now=TREE.selected_tree(live,root,project,selected,guards);need(now==rec and fm.source_ok() and sha(fm.d['source'])==source,'current force diagnosis input/source changed')
        *_,sig=current_inputs(fm,fc,now,selected,guards);need(sig==d['source_signatures'],'current source calibration signatures changed')
    fresh();W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:fresh();need(f.read_bytes()==raw,'staged diagnosis output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(output={**declared,'sha256':W.sha(raw)},production_release=False)
def gate(c):
    from manifest import Manifest
    from gates import rendered as RD
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,why,units,required,kind='measured'):
        return RD.finding(rule,v,why,'exact independently localized native failure constraints; no model, pressure, motion or production approval',entity=c.id,unit='item',units=units,required=required,kind=kind,source='current signed source calibration and actual independently replayed native pressure/force/angular model',checker=(WORKER,RULES),artifact=RD.on_record(c.m,c.id,c.file))
    try:
        need(a['kind']==KIND and a['draft'] is True,'exact private draft native diagnosis required')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(a==rec[c.id][1],'stale native diagnosis')
        src={i:v for i,v in rec.items() if i!=c.id};d=derive(m,c,src,PC.selected(a),PC.guarded(a))
        need(c.file.read_bytes()==W.canon(d)+b'\n','actual independent native force diagnosis rederive differs')
        fm=Manifest(m.path,project=m.project,trust=m.trust);now=PC.exact(fm,c,c.id);need(rec==now and fm.source_ok() and sha(fm.d['source'])==sha(m.d['source']),'actual diagnosis source changed')
        *_,sig=current_inputs(fm,c,{i:v for i,v in now.items() if i!=c.id},PC.selected(a),PC.guarded(a));need(sig==d['source_signatures'],'independent calibration review changed')
        units=[f'{aid}/{v["i"]}' for aid,x in d['diagnosis']['jumps'].items() for v in x['rows']]
        return [row('GJD-01','PASS','independent exact source failed model units localized; physically feasible local constraints are diagnostics only',units or [c.id],units or [c.id]),row('GJD-02','NEEDS REVIEW','actual continuous corrected source motion model and independently established physical/visual evidence still required',[],['continuous-source-corrected-model','physical-calibration-and-performance'],kind='declared')]
    except PC.Hold as e:return [row('GJD-01','NEEDS REVIEW',str(e),[],[c.id],kind='declared')]
    except (Exception,SystemExit) as e:return [row('GJD-01','FAIL',str(e),[],[c.id])]
REGISTRY=[dict(id=r,family=KIND,purpose=p,applies_to=['studio'],inputs=[GJF.PROOF,'motion',GJF.WORK,GJF.REVIEW,KIND],unit='item',tolerance='same unchanged calibrated LP feasibility, exact per-failed-tick source diagnosis, serialization uncertainty only',tolerance_source='original source model proof plus independently reconstructed force and angular constraints',department='movement',severity='blocking',checker=WORKER+':gate',controls=['grounded_jump_force_diagnostics:test_two_model_failed_scopes_exactly_localized','grounded_jump_force_diagnostics:test_analytic_force_moment_pressure_localizations'],faults=['grounded_jump_force_diagnostics:test_analytic_force_moment_pressure_localizations','grounded_jump_force_diagnostics:test_bad_source_model_failure_roster_refused']) for r,p in [('GJD-01','exact current model infeasible native unit causal diagnosis'),('GJD-02','unwaivable actual global motion repair and physical-source evidence still owed')]]
