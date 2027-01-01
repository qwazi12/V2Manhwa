"""Continuous reduced source-phase whole-body jump control SEARCH.

Actual source-rig/ankle IK finite-difference sensitivities are sampled at
source phase boundaries/midpoints. Interpolation and first-order dynamics
are a local search approximation, never source physics proof. A sparse LP
keeps all finite contact pressure/friction/normal caps, minimizes measured
linearized wrench/flight residual, then normalized control acceleration and
jerk. A nonzero residual is explicitly not force feasibility. Only a complete
continuous control path realized by actual fixed-ankle FK is remeasured by
strict F3, GJ and full GJF; no candidate is ever released by this module.
"""
import copy
from pathlib import Path
import numpy as np
from scipy.interpolate import BSpline,CubicSpline
from scipy.optimize import linprog
from motion import grounded_jump_force as GJF,grounded_jump_force_diagnostics as GD,grounded_jump_constraints as GC,grounded_jump_coupled_inverse as CI,grounded_jump_motion as GJP,grounded_jump as GJ,vertical_pose as VP,grounded_jump_upper_inverse as UI
from world import prop_calibration as PCAL,prop_transport as PT,body_parcels as BP
from gates import temporal as T,support as F,grasp
from character import skeleton as SK
from finish import production_cels as PC
need=PC.need
FORMAT='grounded-jump-continuous-control-1'
def phase_basis(i,j,phases,hz):
    k=sorted({i,j,*[x for v in phases.values() if isinstance(v,(list,tuple)) and len(v)==2 for x in v if i<x<j]})
    knots=np.r_[[i]*4,k[1:-1],[j]*4];b=BSpline.design_matrix(np.arange(i,j+1),knots,3).toarray()[:,2:-2]
    need(b.shape[1]>0 and np.min(b)>=-1e-12 and b.sum(1).max()<=1.+1e-12 and np.max(np.abs(b[[0,-1]]))<=1e-12,'invalid exact source reduced cubic control basis')
    probes=sorted({*k,*[int(round((a+c)/2)) for a,c in zip(k,k[1:])]})
    return b,probes
def geometry_pose(sk,row,x,channels=UI.CHANNELS):
    base=VP.angles(sk,row);J,R=sk.fk(base,frames=True);feet={s:(J[s+'ankle'].copy(),R[s+'ankle'].copy()) for s in 'LR'}
    p=dict(base);p['root']=dict(base['root'],pos=(np.array(base['root']['pos'])+x[:3]).tolist())
    for ch,v in zip(channels,x[3:]):
        for k in ch:
            a=base[k]['flex']+float(np.degrees(v));lim=SK.limit(k,'flex');need(lim.hard_lo-1e-6<=a<=lim.hard_hi+1e-6,'continuous control exceeds exact source joint flex bounds');p[k]=dict(base[k],flex=a)
    if np.any(x[:3]):
        for side,(at,orientation) in feet.items():p=VP.fixed_leg(sk,p,side,at,orientation)
    J,R=sk.fk(p,frames=True)
    need(all(np.linalg.norm(J[s+'ankle']-a)<=.000004 and np.linalg.norm(R[s+'ankle']-b)<=.00004 for s,(a,b) in feet.items()),'continuous control cannot retain actual material ankle transform')
    return p,J,R
def point_rows(J,R,parts):
    return np.concatenate([J[k][None]+p@R[k].T for k,p,m in parts])
def source_bounds(N,who,sk,i,j):
    P=N.root[who][i:j+1];R=N.turn[who]['pelvis'][i:j+1];lo=np.full(3,-np.inf);hi=np.full(3,np.inf)
    for side in 'LR':
        a=N.joint(who,side+'ankle')[i:j+1]-np.einsum('nij,j->ni',R,sk.offset[side+'hip'])-P
        d=float(np.linalg.norm(sk.offset[side+'knee'])+np.linalg.norm(sk.offset[side+'ankle']))
        lo=np.maximum(lo,(a-d).max(0));hi=np.minimum(hi,(a+d).min(0))
    need(np.all(lo<=1e-5) and np.all(hi>=-1e-5),'source pose outside actual root/leg reach')
    l=list(np.minimum(lo,0.));h=list(np.maximum(hi,0.))
    for ch in UI.CHANNELS:
        a=-np.inf;b=np.inf
        for k in ch:
            parent=T.PARENT[k];rot=np.swapaxes(N.turn[who][parent][i:j+1],1,2)@N.turn[who][k][i:j+1]
            angles=np.array([SK.movements(k,r)[0]['flex'] for r in rot]);lim=SK.limit(k,'flex');a=max(a,float(lim.hard_lo-angles.min()));b=min(b,float(lim.hard_hi-angles.max()))
        need(a<=1e-5 and b>=-1e-5,'source exact joint flex interval invalid');l.append(np.radians(min(a,0.)));h.append(np.radians(max(b,0.)))
    return np.array(l),np.array(h)
def source_sensitivities(N,M,who,sk,parts,i,j,probes,lo,hi):
    dims=len(lo);mass=np.concatenate([m for k,p,m in parts]);P=np.concatenate([N.joint(who,k)[:,None,:]+np.einsum('nij,kj->nki',N.turn[who][k],p) for k,p,m in parts],axis=1)[i-1:j+2]
    dP=[];dN=[];blocked=set();evidence=[]
    for k in probes:
        row=M['samples'][k]['actors'][who];x0=np.zeros(dims);_,J,R=geometry_pose(sk,row,x0);P0=point_rows(J,R,parts);N0=F.mass_centre(lambda a:J[a]);pcols=[];ncols=[]
        for v in range(dims):
            h=5e-4 if v<3 else .005;trial=None
            for sign in (1.,-1.):
                x=x0.copy();x[v]=np.clip(h*sign,lo[v],hi[v])
                if abs(x[v])<1e-9:continue
                try:_,X,Q=geometry_pose(sk,row,x)
                except (ValueError,ArithmeticError,RuntimeError):continue
                trial=((point_rows(X,Q,parts)-P0)/x[v],(F.mass_centre(lambda a:X[a])-N0)/x[v],float(x[v]));break
            if trial is None:blocked.add(v);pcols.append(np.zeros_like(P0));ncols.append(np.zeros(3))
            else:pcols.append(trial[0]);ncols.append(trial[1]);evidence.append(dict(i=k,control=v,exact_actual_FK_probe=trial[2]))
        dP.append(np.stack(pcols,-1));dN.append(np.stack(ncols,-1))
    D=CubicSpline(probes,np.array(dP),axis=0)(np.arange(i,j+1));DN=CubicSpline(probes,np.array(dN),axis=0)(np.arange(i,j+1))
    for v in blocked:D[...,v]=0.;DN[...,v]=0.
    return P,mass,D,DN,sorted(blocked),evidence
def linear_response(P,mass,D,DN,B,hz):
    n=len(B);ncoef=B.shape[1];dims=D.shape[-1];total=float(sum(mass));C=np.einsum('nki,k->ni',P,mass)/total;A=(C[2:]-2*C[1:-1]+C[:-2])*hz**2;pacc=(P[2:]-2*P[1:-1]+P[:-2])*hz**2;r=P[1:-1]-C[1:-1,None];arel=pacc-A[:,None]
    Ccols=[];Fcols=[];Hcols=[];Ncols=[]
    for v in range(dims):
        for a in range(ncoef):
            delta=np.pad(D[...,v]*B[:,a,None,None],((1,1),(0,0),(0,0)))
            dc=np.einsum('nki,k->ni',delta,mass)/total;da=(dc[2:]-2*dc[1:-1]+dc[:-2])*hz**2
            pd=(delta[2:]-2*delta[1:-1]+delta[:-2])*hz**2
            dh=np.einsum('nki,k->ni',np.cross(delta[1:-1]-dc[1:-1,None],arel)+np.cross(r,pd-da[:,None]),mass)
            dn=np.pad(DN[...,v]*B[:,a,None],((1,1),(0,0)));dna=(dn[2:]-2*dn[1:-1]+dn[:-2])*hz**2
            Ccols.append(dc[1:-1]);Fcols.append(total*da);Hcols.append(dh);Ncols.append(dna)
    return tuple(np.stack(x,-1) for x in (Ccols,Fcols,Hcols,Ncols))
def actual_patches(N,who,q,cal,i,j):
    K=F.Contacts(N);surf=next(s for s in K.good if s.id==q['ground']['surface']['id']);take,land=q['native_phases']['flight'];mass=N.skeleton[who].mass;plant={};out={}
    for c,a,b in F.ground_claims(N):
        if a.get('actor')!=who or c['mode']!='plant':continue
        u,v=c['i']['hold']
        if max(u,i)>min(v,j):continue
        need(a['patch'] in ('Lsole','Rsole') and b['surface']==surf.id,'wrong exact source primary sole')
        for k in range(max(i,u),min(j,v)+1):
            key=k,a['patch'][0];need(key not in plant,'duplicate source sole');plant[key]=c,a
    need(set(plant)=={(k,s) for k in [*range(i,take+1),*range(land,j+1)] for s in 'LR'},'source phase support mismatch')
    for k in range(i,j+1):
        out[k]=[]
        if take<k<land:continue
        for s in 'LR':
            ct,a=plant[k,s];poly=PCAL.contact_patch(N,K,F,who,a['patch'],surf,k,cal['sole_contact_m'][s]);need(poly is not None,'actual calibrated source sole footprint unavailable')
            d=ct['load'];claim=d['claim']*(mass*PT.G if d['unit']=='BW' else 1.)
            out[k].append(dict(group=ct['id'],vertices=poly,normal=surf.up(N)[k],capacity_N=min(cal['normal_capacity_N'][s],claim*(1+F.ROOM)),pressure_Pa=cal['sole_pressure_Pa'][s],mu=min(surf.mu,cal['ground_friction'],F.AMAX/PT.G)))
    return out
def controls_lp(C,A,H,E,NA,response,B,patches,i,j,hz,mass,length,lo,hi):
    # Local linearized dynamic search; slack denotes failure to achieve a
    # wrench with exact unchanged pressure cone, NOT relaxed pressure.
    dc,df,dh,dna=response;dims=len(lo);nc=B.shape[1];n_control=dims*nc;nf=n_control;cones={};offs={}
    need(df.shape==(j-i+1,3,n_control),'wrong exact native reduced-control force scope')
    for k in range(i,j+1):
        if patches[k]:q=GD.Cone(patches[k],C[k]);cones[k]=q;offs[k]=nf;nf+=q.n
    slack=nf;reg=nf+1;size=nf+2;ub=GC.Linear(size);w=mass*PT.G;Fg=mass*(A+[0,PT.G,0]);dur=(j-i)/hz
    def ctl(v):return {a:x for a,x in enumerate(v) if x}
    def cone(k,row):
        if k not in cones:return {}
        return {offs[k]+p:x for p,x in enumerate(cones[k].A[row]) if x}
    def box(row,b,limit,units):
        ub.add(GC.merge(row,{slack:-units}),b+limit)
        ub.add(GC.merge(GC.scale(row,-1),{slack:-units}),-b+limit)
    for k in range(i,j+1):
        n=k-i
        if k in cones:
            q=cones[k]
            for row,b in zip(q.B,q.bounds):ub.add({offs[k]+p:x for p,x in enumerate(row) if x},b)
            for a in range(3):
                box(GC.merge(cone(k,a),GC.scale(ctl(df[n,a]),-1)),Fg[k,a],0.,w)
                # Actual contact cone about baseline COM, first-order
                # position/moment-arm correction, not a new torque allowance.
                arm=np.cross(np.moveaxis(dc[n],0,1),Fg[k])[:,a]
                box(GC.merge(cone(k,a+3),GC.scale(ctl(dh[n,a]+arm),-1)),H[k,a],0.,w*length)
        else:
            for a in range(3):
                # Conservative component boxes inside existing flight vector
                # norm limits. Positive slack is NEVER physical acceptance.
                box(ctl(df[n,a]),-Fg[k,a],mass*.5/(1. if a==1 else np.sqrt(2.)),w)
                box(ctl(dh[n,a]),-H[k,a],E[k]/np.sqrt(3.),w*length)
                box(ctl(dna[n,a]),-(NA[k,a]+(PT.G if a==1 else 0.)),.5/(1. if a==1 else np.sqrt(2.)),PT.G)
    # One continuous source-phase coefficient trajectory. Penalize velocity,
    # acceleration and jerk, normalized by source action duration and actual
    # rig leg scale; never a new physical limit or changed source timing.
    for v in range(dims):
        scale=length if v<3 else 1.
        for order in (0,1,2,3):
            b=B if order==0 else np.diff(B,n=order,axis=0)*(hz*dur)**order
            for row in b/scale:
                term={v*nc+a:x for a,x in enumerate(row) if x}
                ub.add(GC.merge(term,{reg:-1.}),0.);ub.add(GC.merge(GC.scale(term,-1),{reg:-1.}),0.)
    bounds=[(float(lo[v]),float(hi[v])) for v in range(dims) for _ in range(nc)]+[(0.,None)]*(nf-n_control)+[(0.,None),(0.,None)]
    objective=np.zeros(size);objective[slack]=1.
    r=linprog(objective,A_ub=ub.matrix(),b_ub=ub.b,bounds=bounds,method='highs',options={'time_limit':90.})
    if not r.success:return dict(status='HOLD_LOCAL_LINEARIZED_SEARCH_UNRESOLVED',solver_status=int(r.status),reason=r.message)
    optimum=float(r.fun);bounds[slack]=(0.,optimum+1e-8);objective[:]=0.;objective[reg]=1.
    u=linprog(objective,A_ub=ub.matrix(),b_ub=ub.b,bounds=bounds,method='highs',options={'time_limit':90.})
    x=u.x if u.success else r.x
    need(np.max(ub.matrix()@x-ub.b)<=1e-5,'linearized control search escaped exact pressure/physical residual constraints')
    # max_slack is always reported; only full actual independent remeasure
    # can decide physical feasibility. No actual force cap relaxed.
    return dict(status='LINEARIZED_ZERO_RESIDUAL_CANDIDATE' if optimum<=1e-8 else 'LINEARIZED_NONZERO_RESIDUAL_DIAGNOSTIC_CANDIDATE',minimum_normalized_residual=optimum,actual_normalized_residual=float(x[slack]),continuity_tiebreak_succeeded=bool(u.success),normalized_derivative_max=float(x[reg]),coefficients=x[:n_control].reshape(dims,nc).tolist(),pressure_caps_unchanged=True)
def attempt(S,M,order,cals,base):
    need(len(order['jumps'])==1,'exact one source stationary jump');baseline=GJF.numeric(S,M,order,cals,base);aid=next(iter(order['jumps']));q=order['jumps'][aid];who=q['actor'];i,j=q['native_i']
    N=T.Motion(M,base);sk=SK.load(Path(base)/M['skeletons'][who]['path']);cal=cals[aid];parts=BP.validate(cal['body_parcels'],N.skeleton[who],M['skeletons'][who]['sha256'],who)
    C,A,H,E,*_=GJF.force_traces(N,cal['body_parcels'],who);nom=F.mass_centre(lambda k:N.joint(who,k));from motion.supported_posture import accel
    NA=accel(nom,N.hz);length=float(np.linalg.norm(N.joint(who,'pelvis')[i]-N.joint(who,'Lankle')[i]));B,probes=phase_basis(i,j,q['native_phases'],N.hz);lo,hi=source_bounds(N,who,sk,i,j)
    P,m,D,DN,blocked,evidence=source_sensitivities(N,M,who,sk,parts,i,j,probes,lo,hi)
    for v in blocked:lo[v]=hi[v]=0.
    response=linear_response(P,m,D,DN,B,N.hz);patches=actual_patches(N,who,q,cal,i,j)
    control=controls_lp(C,A,H,E,NA,response,B,patches,i,j,N.hz,N.skeleton[who].mass,length,lo,hi)
    common=dict(format=FORMAT,native_i=[i,j],source_motion_semantic_sha256=baseline['motion_semantic_sha256'],source_model_sha256=GD.sha(baseline),source_phase_probe_ticks=probes,source_phase_control_coefficients=B.shape[1],actual_FK_probe_evidence=evidence,unavailable_linearized_DOFs=blocked,linearized_control=control,source_retimed=False,pressure_cap_relaxed=False,friction_relaxed=False,physical_force_approved=False,production_release=False,actual_candidate_returned=False)
    if 'coefficients' not in control:return dict(**common,status='HOLD_CONTINUOUS_LOCAL_SEARCH_UNRESOLVED')
    track=B@np.array(control['coefficients']).T;candidate=copy.deepcopy(M);failures=[]
    for k in range(i+1,j):
        x=track[k-i]
        try:
            p,J,R=geometry_pose(sk,M['samples'][k]['actors'][who],x);row=VP.serialize(sk,p);row['root']['p']=np.round(row['root']['p'],6).tolist();row['root']['q']=np.round(row['root']['q'],9).tolist();row['joints']={k:np.round(v,6).tolist() for k,v in row['joints'].items()};row['local']={k:np.round(v,9).tolist() for k,v in row['local'].items()};candidate['samples'][k]['actors'][who]=row
        except (ValueError,ArithmeticError,RuntimeError) as exc:failures.append(dict(i=k,why=str(exc)[:220]))
    if failures:return dict(**common,status='HOLD_CONTINUOUS_EXACT_ANKLE_IK_UNRESOLVED',actual_ankle_IK_failed_ticks=failures,actual_complete_candidate=False)
    for k in ('grounded_jump_witness','independent_native_checks',GJP.RECEIPT):candidate.get('solver',{}).pop(k,None)
    need(all(candidate[k]==M[k] for k in ('contacts','objects','surfaces','events','parents','skeletons','hz','samples_n')) and candidate['samples'][:i+1]==M['samples'][:i+1] and candidate['samples'][j:]==M['samples'][j:],'exact source native geometry/calendar/boundaries changed')
    O=T.Motion(candidate,base);sole={}
    for s in 'LR':
        p=N.patch(who,s+'sole');new=O.patch(who,s+'sole');sole[s]=float(np.linalg.norm(O.place(who,new,new['points'])-N.place(who,p,p['points']),axis=2).max())
    fails=[dict(rule=f['rule'],entity=f.get('entity'),at=f.get('at'),observed=f.get('observed')) for c in (T,F,grasp) for f in c.check(candidate,base=base) if f['verdict']=='FAIL']
    try:GJ.measure(candidate,S,base);geometry=True;why=None
    except Exception as exc:geometry=False;why=str(exc)[:400]
    try:report=GJF.numeric(S,candidate,order,cals,base);ff=report['jumps'][aid]['failures'];force=report['model_feasible'];reason=None
    except Exception as exc:ff=[];force=False;reason=str(exc)[:400]
    okay=not fails and geometry and force and max(sole.values())<=1e-5
    return dict(**common,status='NUMERIC_CONTINUOUS_ARTICULATED_REMEASURED_PHYSICAL_ART_HELD' if okay else 'HOLD_CONTINUOUS_ACTUAL_NATIVE_REMEASUREMENT_FAILED',actual_complete_candidate=True,actual_candidate_sha256=GD.sha(candidate),material_sole_max_drift_m=sole,independent_F3_failures=fails,independent_source_geometry_pass=geometry,source_geometry_reason=why,independent_force_model_feasible=force,independent_force_model_failures=ff,independent_force_model_reason=reason,required_solver_constraints=['exact nonlinear whole-body inverse dynamics including pelvis orientation and additional anatomical DOFs, source-calibrated material/contact measurements, continuous force/torque constraints, strict actual F3/GJ/GJF replay'] if not okay else ['independent real physical and visual review'])
