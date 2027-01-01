"""Numeric edge ingress from an actual acquired-material approach reference.

Explicit authored finite support polygons, exact native push/release/acquire,
launch velocity and explicit metric foot path are required. No scene-coordinate
constants. Before release real feet stay fixed and COM follows force-integrated
ground push. After release COM is exactly ballistic with no horizontal drift;
internal articulated tuck places the feet beyond the authored edge. Holder
follows actual material point using real arm/foot/COM IK and source finger
trajectory. Measurements, not authored labels, determine support windows.
The result is a candidate prefix, never a standalone physically approved
catch. vertical_pose.build_candidate and original F3/VP remain mandatory.
"""
import copy,json,sys,math
from pathlib import Path
import numpy as np
from numpy.polynomial import Polynomial as Poly
from vertical_pose import *
RULES='edge-ingress-1'

def kinematics(C,k,hz):
    need(k>=2,'actual prefix boundary needs backward derivatives')
    v=(3*C[k]-4*C[k-1]+C[k-2])*hz/2
    a=(C[k]-2*C[k-1]+C[k-2])*hz**2
    return v,a

def supported_com(held_sk,pose,feet,C):
    q=pose
    for _ in range(25):
        for s,(p,Rf) in feet.items():q=fixed_leg(held_sk,q,s,p,Rf)
        J,F=held_sk.fk(q,frames=True);d=C-SOL.mass_centre(J)
        if np.linalg.norm(d)<.000004:return q,J,F
        q=dict(q);q['root']=dict(q['root'],pos=(np.asarray(q['root']['pos'])+d).tolist())
    raise Refused('supported fixed-foot COM target did not converge')

def force_path(C,v,a,T,launch,t,max_normal_accel=None):
    """Integrate explicit continuous acceleration; ground normal is never
    allowed negative. Force transitions exactly to zero at release."""
    need(T>0 and launch>=0 and a[1]>=-S.G,'invalid source-supported push acceleration')
    u=Poly([0.,1.]);s=3*u**2-2*u**3;b=16*u**2*(1-u)**2
    baseline=a[1]*(1-s)-S.G*s
    hump=(launch-v[1]-T*baseline.integ()(1.))/(T*b.integ()(1.))
    need(hump>=0,'launch requires negative calibrated push component')
    A=baseline+hump*b
    pts=[0.,1.]+[float(x.real) for x in A.deriv().roots() if abs(x.imag)<1e-9 and 0<x.real<1]
    need(min(A(x) for x in pts)>=-S.G-1e-8,'unsupported negative ground reaction')
    if max_normal_accel is not None:need(max(A(x)+S.G for x in pts)<=max_normal_accel,'continuous support force exceeds explicit capacity')
    Y=Poly([C[1]])+T*(Poly([v[1]])+T*A.integ()).integ()
    # Decelerate actual horizontal motion to rest under fixed-foot support.
    end=C[[0,2]]+v[[0,2]]*T/2
    X=SOL.quintic(C[[0,2]],v[[0,2]],a[[0,2]],end,np.zeros(2),np.zeros(2),T,np.asarray(t))
    return np.column_stack([X[:,0],Y(np.asarray(t)/T),X[:,1]]),A

def role_motion_row(sk,baseline,prev,controls):
    q=angles(sk,baseline)
    q['root']['pos']=prev['root']['pos']
    for j in controls:
        q[j]=prev[j]
    return q

def contacts_from_actual(m,base,surface_for,hold):
    M=T.Motion(m,base);K=S.Contacts(M);need(len(K.good)==len(K.surfaces),'authored support geometry invalid')
    rec=[]
    for actor,surface in surface_for.items():
        for side in 'LR':
            for part,patch in ((side+'foot',side+'sole'),(side+'foot',side+'heel'),(side+'foot',side+'ball'),(side+'toes',side+'toe')):
                row=K.rows[(actor,patch,surface)];good=K.down(actor,patch,surface)&(row['over']>=.2)&(row['on']>=.2)
                for a,b in S.runs(good):
                    need(a==0,'unplanned later ground re-contact')
                    sid=next(s for s in K.good if s.id==surface)
                    rec.append(dict(id=f'{actor}_{patch}_{a}',a=dict(actor=actor,part=part,patch=patch),b=dict(object=sid.object,surface=surface,patch=None),mode='plant' if patch.endswith('sole') else 'touch',i=dict(approach=None,acquire=int(a),hold=[int(a),int(b)],release=None if b==M.n-1 else int(b)),load=dict(claim=None,unit='N'),reason='actual independently measured finite support'))
    rec.append(hold)
    return rec

def diagnostic_candidate(seed_path,author):
    V.box(author,('format','reference_sha256','grip_id','push_i','leave_i','acquire_i','launch_v_y_mps','push_normal_capacity_N','foot_path','objects','surfaces','surface_for'),'edge authoring')
    need(author['format']=='edge-ingress-1','unknown edge authoring contract')
    path=Path(seed_path).resolve();M=T.Motion(path);need(M.sha==author['reference_sha256'],'stale material approach source')
    q=[c for c in G.people(M) if c['id']==author['grip_id']];need(len(q)==1,'exact material approach grip not found')
    grip=q[0];h,o=grip['a']['actor'],grip['b']['actor'];side=grip['a']['part'][0];patch=grip['b']['patch'];need(set(M.actors)=={h,o},'only two explicit actors supported')
    start,leave,a=(author[k] for k in ('push_i','leave_i','acquire_i'));need(all(type(i)is int for i in (start,leave,a)) and 4<=start<leave<a<M.n and grip['i']['acquire']==a,'wrong native acquisition/edge interval')
    hz=M.hz;need(hz in (120,240,480),'exact supported native rate required')
    need(set(author['surface_for'])=={h,o} and len(set(author['surface_for'].values()))==2,'separate authored finite support identities required')
    g0=G.measure(M,grip);need(g0 is not None and g0['known'][a] and g0['held'][a],'source grip not actual measured material contact')
    sk={w:SK.load(path.parent/M.data['skeletons'][w]['path']) for w in (h,o)}
    C={w:S.mass_centre(lambda j,w=w:M.joint(w,j)) for w in (h,o)};vel,acl=kinematics(C[o],start,hz)
    dur=(leave-start)/hz;t=np.arange(leave-start+1)/hz
    launch=V.num(author['launch_v_y_mps'],'launch vertical velocity',0,2)
    mass=M.skeleton[o].mass;need(mass is not None and mass>0,'actual held mass required for support force')
    maxforce=V.scalar(author['push_normal_capacity_N'],'push normal capacity')
    path_push,A=force_path(C[o][start],vel,acl,dur,launch,t,maxforce/mass)
    fly=np.arange(1,a-leave+1)/hz;flight=np.tile(path_push[-1],(len(fly),1));flight[:,1]+=launch*fly-.5*S.G*fly**2
    targets=np.vstack([path_push,flight]);need(launch-S.G*fly[-1]<0,'acquisition is not descending')
    hv,ha=kinematics(C[h],start,hz);T1=(a-start)/hz
    helper_target=SOL.quintic(C[h][start],hv,ha,C[h][start]+hv*T1/2,np.zeros(3),np.zeros(3),T1,np.arange(a-start+1)/hz)
    rows=copy.deepcopy(M.data['samples'][:start+1]);startposes={w:angles(sk[w],rows[-1]['actors'][w]) for w in (h,o)};prev=copy.deepcopy(startposes)
    feet={w:{s:(M.joint(w,s+'ankle')[start],M.turn[w][s+'ankle'][start]) for s in 'LR'} for w in (h,o)}
    legfields=[s+j for s in 'LR' for j in ('hip','knee','ankle')]
    armfields=[side+j for j in ('shoulder','elbow','wrist')]
    foot=V.box(author['foot_path'],('lift_m','advance_m','advance_start_i','direction_xz'),'airborne foot path')
    lift=V.num(foot['lift_m'],'explicit ankle lift',0,.5);advance=V.num(foot['advance_m'],'explicit ankle advance',0,.7)
    fa=foot['advance_start_i'];need(type(fa)is int and leave<fa<a,'advance must begin after release and before acquire')
    direction=np.asarray(foot['direction_xz'],float);need(direction.shape==(2,) and np.isfinite(direction).all() and abs(np.linalg.norm(direction)-1)<1e-8,'explicit unit horizontal advance direction')
    smooth=lambda f:10*f**3-15*f**4+6*f**5
    for i in range(start+1,a+1):
        ref=M.data['samples'][i]['actors'];po=role_motion_row(sk[o],ref[o],prev[o],legfields)
        if i<=leave:
            try:po,Jo,Fo=supported_com(sk[o],po,feet[o],targets[i-start])
            except Refused as x:raise Refused(f'held push tick {i}: {x}') from x
            if i==leave:released=copy.deepcopy(po)
        else:
            f=(i-leave)/(a-leave);rise=lift*smooth(f)
            u=max(0.,(i-fa)/(a-fa));forward=advance*smooth(u)
            if i>=fa:need(rise>=.008,'foot advance while clearance unproved')
            d=np.array([direction[0]*forward,rise,direction[1]*forward])
            raised={s:(p+d,Rf) for s,(p,Rf) in feet[o].items()}
            try:po,Jo,Fo=supported_com(sk[o],po,raised,targets[i-start])
            except Refused as x:raise Refused(f'held ballistic foot IK tick {i}: {x}') from x
        # Actual material change preserves original relative approach,
        # hand orientation and finger closure instead of faking wrist coincidence.
        oldJ,oldF=exact_row(sk[o],ref[o]);dp=sk[o].patch(patch,Jo,Fo)['center']-sk[o].patch(patch,oldJ,oldF)['center']
        H,HF=exact_row(sk[h],ref[h]);wrist=H[side+'wrist']+dp;Rhand=HF[side+'wrist'];bend=H[side+'elbow']-H[side+'shoulder'];axis=H[side+'wrist']-H[side+'shoulder'];bend-=axis*np.dot(bend,axis)/np.dot(axis,axis)
        ph=role_motion_row(sk[h],ref[h],prev[h],legfields+armfields)
        try:ph,Jh,Fh=holder_pose(sk[h],ph,side,wrist,Rhand,bend,feet[h],helper_target[i-start])
        except Refused as x:raise Refused(f'holder approach tick {i}: {x}') from x
        rows.append(dict(i=i,actors={h:serialize(sk[h],ph),o:serialize(sk[o],po)}));prev={h:ph,o:po}
    out=dict(format='motion-3',version=1,hz=M.data['hz'],samples_n=a+1,basis='rh-yup-m',skeletons=M.data['skeletons'],objects=copy.deepcopy(author['objects']),surfaces=copy.deepcopy(author['surfaces']),samples=rows,contacts=[],events=[],presence={w:[dict(i=[0,a],state='present',reason='actual native ingress prefix')] for w in (h,o)})
    hold=copy.deepcopy(grip);hold['i']['hold']=[a,a];hold['i']['release']=None;hold['load']=dict(claim=None,unit='N')
    out['contacts']=contacts_from_actual(out,path.parent,author['surface_for'],hold)
    out['parents']=dict(reference_sha256=M.sha,edge_authoring_sha256=V.digest(author))
    # Independent numeric witness of actual support and ballistic ingress.
    N=T.Motion(out,path.parent);report=dict(last_support=prefix_support(N,dict(held=o),a),launch_v_y_mps=launch,incoming_velocity_y_mps=float(launch-S.G*fly[-1]),actual_held_com_y_m=float(targets[-1,1]),diagnostic_only=True)
    last,_=report['last_support'];actual=S.mass_centre(lambda j:N.joint(o,j));ay,sideways,unc=S.free_fall(N,actual,last+1,a)
    report['ballistic_measurement']=dict(vertical_mps2=float(ay),sideways_mps2=float(sideways),quantization_uncertainty_mps2=float(unc))
    gm=G.measure(N,hold);need(gm is not None and gm['known'][a] and gm['held'][a],'edge approach did not acquire actual material grip')
    # The candidate is diagnostic even if every native physical gate passes.
    # No caller may turn producer geometry witnesses into a pass.
    findings=[]
    for gate in (T.check,S.check,G.check):findings.extend(gate(out,base=path.parent))
    failures=[dict(rule=r['rule'],observed=r['observed'],entity=r.get('entity')) for r in findings if r['verdict']=='FAIL']
    report['strict_f3']=dict(failed=failures,reviews=sum(r['verdict']=='NEEDS REVIEW' for r in findings),count=len(findings))
    report['usable_prefix']=not failures;report['production_approved']=False
    out['solver']=dict(version=RULES,diagnostic_only=True,strict_f3_failed=len(failures),reference_sha256=M.sha)
    return out,report

def prepare(seed_path,author):
    out,report=diagnostic_candidate(seed_path,author)
    if not report['usable_prefix']:
        raise Refused('strict native F3 refuses edge prefix: '+str(report['strict_f3']['failed'][:4]))
    return out,report

def main(argv):
    """Executable native-only prefix reader. A failed diagnostic returns a
    report but never writes a motion that could be mistaken for accepted."""
    import argparse
    p=argparse.ArgumentParser(description='Generic finite support/ballistic/material approach continuation, numeric only')
    p.add_argument('seed');p.add_argument('author');p.add_argument('--output')
    args=p.parse_args(argv)
    try:
        author=json.loads(Path(args.author).read_text());out,report=diagnostic_candidate(args.seed,author)
        if report['usable_prefix'] and args.output:
            dest=Path(args.output);need(not dest.exists() and not dest.is_symlink(),'new output only')
            with dest.open('x') as f:f.write(SOL.text(out))
        print(json.dumps(report,allow_nan=False));return 0 if report['usable_prefix'] else 2
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as e:
        print(json.dumps(dict(status='REFUSED',reason=str(e),production_approved=False)));return 2
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
