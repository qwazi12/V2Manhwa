"""Native articulated vertical arrest continuation, no render or pose guessing.

Takes an independently authored/solved acquisition pose and exact physical
trace. The held body retains its actual articulated geometry/orientation, with
its COM lowered by the force-integrated displacement. Holder's actual wrist
follows the named material point; a full shoulder/elbow/pronation/wrist IK
solve keeps the real palm/fingers attached. Calibrated holder COM response
uses both legs' IK to keep the actual feet fixed while pelvis and arms react.
Requires one already acquired grip; no fabricated acquisition or multiple
hands/landing/pull-up. The full solver requires actual prefix history of
finite support followed by airborne entry and all original F3 checks plus
independent vertical-preflight. A numeric IK success alone is never a film.
"""
import json,sys,copy,math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R/'character'),str(R/'motion'),str(R/'gates'),str(R/'grey3d')]
import skeleton as SK
import vertical_arrest as V
import vertical_preflight as VP
import solve as SOL
import temporal as T,support as S,grasp as G
from motion3_clock import MotionClock
RULES='vertical-pose-1'
class Refused(V.Refused):pass
def need(c,m):
    if not c:raise Refused(m)
def exact_row(sk,row):
    J,F=sk.fk_local(row['root'],row['local'],frames=True)
    need(set(J)==set(row['joints']) and max(np.linalg.norm(J[k]-row['joints'][k]) for k in J)<.00001,'seed joints do not agree with actual skeleton FK')
    return J,F
def angles(sk,row):
    J,F=exact_row(sk,row)
    yaw,pitch,roll=Rotation.from_matrix(SK.from_quaternion(row['root']['q'])).as_euler('YXZ',degrees=True)
    pose=dict(root=dict(pos=row['root']['p'],yaw=float(yaw),pitch=float(pitch),roll=float(roll)))
    for j in SK.JOINTS[1:]:
        if SK.kind_of(j) is None:continue
        a,off=SK.movements(j,SK.from_quaternion(row['local'].get(j,[1.,0.,0.,0.])))
        need(off<.0001,'seed uses unsupported joint rotation')
        for name,value in a.items():
            lim=SK.limit(j,name)
            need(lim.kind=='none' and abs(value)<1e-5 or lim.kind!='none' and lim.hard_lo-1e-5<=value<=lim.hard_hi+1e-5,'seed joint outside calibrated/allowed anatomical limit')
        pose[j]=a
    X=sk.fk(pose);need(max(np.linalg.norm(X[k]-J[k]) for k in J)<.00001,'seed quaternion-to-angle reconstruction differs')
    return pose
def serialize(sk,pose):
    root,local=sk.to_local(pose)
    # F3 expects exact local quaternion roster for every moving/nonmoving joint.
    local={j:local.get(j,[1.,0.,0.,0.]) for j in SK.JOINTS[1:]}
    J=sk.fk_local(root,local)
    return dict(root=root,local=local,joints={k:v.tolist() for k,v in J.items()})
def translate(sk,row,d):
    q=copy.deepcopy(row);q['root']['p']=(np.asarray(q['root']['p'])+d).tolist();J=sk.fk_local(q['root'],q['local']);q['joints']={k:v.tolist() for k,v in J.items()}
    return q
def solve_hand(sk,pose,s,wanted_wrist,wanted_R,old_bend):
    """Existing studio bone solver + exact 3-axis material wrist rotation.
    Do not clamp or distort an anatomically impossible pose."""
    out=sk.reach(pose,s+'wrist',wanted_wrist,bend=old_bend,tol=.000005)
    need(out['ok'],out['why'])
    pp=out['pose'];need(pp is not None,'arm IK missing pose')
    J,F=sk.fk(pp,frames=True)
    want=np.asarray(wanted_R,float);el=s+'elbow';wr=s+'wrist';flex=pp[el]['flex']
    # Elbow pronation and wrist flex/deviation together must achieve
    # the exact material orientation; preserve all finger local rotations.
    fields=[(el,'pron'),(wr,'flex'),(wr,'dev')]
    lim=[SK.limit(*q) for q in fields]
    lo=np.array([q.hard_lo for q in lim]);hi=np.array([q.hard_hi for q in lim])
    def assign(v):
        p=dict(pp);p[el]=dict(flex=flex,pron=float(v[0]));p[wr]=dict(flex=float(v[1]),dev=float(v[2]));return p
    # Fast exact orientation residual is expressed in the parent's frame;
    # no full FK optimization is required for the wrist solve.
    parent_R=F[s+'shoulder']
    def residual(v):
        A=parent_R@SK.turn(el,dict(flex=flex,pron=float(v[0])))@SK.turn(wr,dict(flex=float(v[1]),dev=float(v[2])))
        return Rotation.from_matrix(A.T@want).as_rotvec()
    x0=np.array([pose.get(j,{}).get(k,0.) for j,k in fields]);x0=np.clip(x0,lo,hi)
    result=least_squares(residual,x0,bounds=(lo,hi),ftol=1e-11,gtol=1e-11,xtol=1e-11,max_nfev=40)
    need(result.success and np.linalg.norm(residual(result.x))<1e-5,'wrist cannot follow exact material orientation inside hard joint limits')
    pp=assign(result.x);J,F=sk.fk(pp,frames=True)
    need(np.linalg.norm(J[s+'wrist']-wanted_wrist)<.00002 and np.linalg.norm(F[s+'wrist']-want)<.0001,'re-solved hand detached from requested material anchor')
    return pp,J,F
def fixed_leg(sk,pose,s,target,orientation):
    """Exact six DOF leg chain with fixed real ankle pose. Unknown spread
    or unreachable/buckled knee is refused, not silently replanted."""
    hip,knee,ankle=s+'hip',s+'knee',s+'ankle'
    J,F=sk.fk(pose,frames=True);base=F[SK.PARENT[hip]];start=J[hip]
    fields=[(hip,'flex'),(hip,'abd'),(hip,'rot'),(knee,'flex'),(ankle,'flex'),(ankle,'inv')]
    lim=[SK.limit(*q) for q in fields];lo=np.array([q.hard_lo for q in lim]);hi=np.array([q.hard_hi for q in lim])
    def chain(v):
        a=dict(zip(('flex','abd','rot'),v[:3]));b=dict(flex=v[3]);c=dict(flex=v[4],inv=v[5])
        U=base@SK.turn(hip,a);middle=start+U@sk.offset[knee];L=U@SK.turn(knee,b);point=middle+L@sk.offset[ankle];E=L@SK.turn(ankle,c)
        return point,E
    def residual(v):
        p,A=chain(v)
        return np.r_[p-target,.15*Rotation.from_matrix(A.T@orientation).as_rotvec()]
    x0=np.array([pose.get(j,{}).get(k,0.) for j,k in fields]);x0=np.clip(x0,lo,hi)
    fit=least_squares(residual,x0,bounds=(lo,hi),ftol=1e-10,gtol=1e-10,xtol=1e-10,max_nfev=60)
    point,rot=chain(fit.x);need(fit.success and np.linalg.norm(point-target)<.000004 and np.linalg.norm(rot-orientation)<.00004,'fixed ankle pose impossible during load response')
    out=dict(pose)
    for j,k in fields:out[j]=dict(out.get(j,{}))
    for (j,k),v in zip(fields,fit.x):out[j][k]=float(v)
    return out

def holder_pose(sk,pose,side,wrist,orientation,bend,feet,com_target):
    """Solve real leg and arm constraints simultaneously by iterative root
    translation and exact segment-model COM. Both soles stay fixed; moving
    COM is not a translated skeleton or a surrogate acceleration report."""
    old=pose
    for _ in range(25):
        q=dict(old);q['root']=dict(old['root'])
        for s,(p,R) in feet.items():q=fixed_leg(sk,q,s,p,R)
        q,J,F=solve_hand(sk,q,side,wrist,orientation,bend)
        miss=np.asarray(com_target)-SOL.mass_centre(J)
        if np.linalg.norm(miss)<.000004:return q,J,F
        q['root']['pos']=(np.asarray(q['root']['pos'])+miss).tolist()
        old=q
    raise Refused('actual full holder COM/feet/grip constraints did not converge')

def integrate_holder(acceleration,hz,initial_v=0.):
    """Native trapezoidal acceleration/velocity integration, exact sourced
    holder response. No default body dip or extra ground load."""
    a=np.asarray(acceleration,float);need(a.ndim==1 and len(a)>=2 and np.isfinite(a).all() and np.isfinite(initial_v),'holder acceleration/initial velocity missing')
    dt=1/float(hz);v=np.r_[initial_v,initial_v+np.cumsum(.5*(a[:-1]+a[1:])*dt)]
    y=np.r_[0.,np.cumsum(.5*(v[:-1]+v[1:])*dt)]
    return y

def extend_rows(holder_sk,held_sk,holder_row,held_row,side,target_patch,descent,holder_com_descent=None):
    """Real FK/IK at every supplied native displacement. Descent is not a pose
    approval; caller binds it to the physical force trace and original F3.
    Returns actual joint rows, not motion labels or a 2D proxy."""
    need(side in ('L','R') and target_patch in held_sk.patches,'explicit valid hand/material patch required')
    v=np.asarray(descent,float);need(v.ndim==1 and 2<=len(v)<=2401 and np.isfinite(v).all() and abs(v[0])<1e-8 and np.all(np.diff(v)<=1e-8),'unsupported nonmonotonic/missing vertical trajectory')
    H,HF=exact_row(holder_sk,holder_row);O,OF=exact_row(held_sk,held_row)
    p=angles(holder_sk,holder_row)
    palm=holder_sk.patch(side+'palm',H,HF);target=held_sk.patch(target_patch,O,OF)
    # Preserve exact seed wrist-to-target-patch transform, not a shared
    # arbitrary joint. F3 checks physical grip/finger contact separately.
    off=H[side+'wrist']-target['center'];want_R=HF[side+'wrist']
    rel=target['normal'];need(np.isfinite(rel).all(),'material patch normal missing')
    initial_bend=H[side+'elbow']-H[side+'shoulder'];arm=H[side+'wrist']-H[side+'shoulder'];initial_bend-=arm*np.dot(initial_bend,arm)/np.dot(arm,arm)
    need(np.linalg.norm(initial_bend)>.0001,'straight arm has no stable bend side; calibrated bend required')
    rows=[];old=p
    feet={s:(H[s+'ankle'],HF[s+'ankle']) for s in 'LR'};com0=SOL.mass_centre(H)
    response=None if holder_com_descent is None else np.asarray(holder_com_descent,float)
    need(response is None or response.shape==v.shape and np.isfinite(response).all() and abs(response[0])<1e-8,'holder COM response lacks exact native coverage')
    for n,y in enumerate(v):
        d=np.array([0.,y,0.]);held_q=translate(held_sk,held_row,d);target_new=target['center']+d;wanted=target_new+off
        if n==0:
            # Exact acquired boundary pose, no unnecessary IK jump at join.
            actor=copy.deepcopy(holder_row);J,F=H,HF
        else:
            if response is None:old,J,F=solve_hand(holder_sk,old,side,wanted,want_R,initial_bend)
            else:old,J,F=holder_pose(holder_sk,old,side,wanted,want_R,initial_bend,feet,com0+np.array([0.,response[n],0.]))
            actor=serialize(holder_sk,old)
        got=holder_sk.patch(side+'palm',J,F)
        need(np.linalg.norm((got['center']-target_new)-(palm['center']-target['center']))<.00003,'palm slides relative to actual target material')
        # Holder feet, root, opposite hand never acquire an undeclared path.
        for j in ('Lankle','Rankle','Ltoe','Rtoe')+((('R' if side=='L' else 'L')+'wrist',) if response is None else ()):
            need(np.linalg.norm(J[j]-H[j])<.00002,'non-gripping support/limb moved')
        rows.append((actor,held_q))
    return rows
def prefix_support(M,ct,a):
    """History is actual FK support, not a caller label: feet on a finite
    plane, then suspended beyond its edge before acquisition. Reject other
    world contacts/unknown geometry. Strict F3 checks the final combined file."""
    held=ct['held'];K=S.Contacts(M);U=S.Units(M,K)
    under,known=U.under((held,));need(a>=4 and known[:a+1].all(),'actual finite support history missing')
    # Exact last true foot support and unbroken gap until grip acquisition.
    plants=[]
    for contact,actor,end in S.ground_claims(M):
        if actor['actor']==held and contact['mode']=='plant' and actor['patch'].endswith('sole'):
            bad,ii=G.times(M,contact)
            if bad:continue
            r=K.rows.get((held,actor['patch'],end['surface']))
            if r is not None:
                plants.extend((int(i),end['surface']) for i in ii if i<a and r['known'][i] and r['on'][i]>=.5)
    need(plants,'no actual preceding finite foot support')
    last=max(i for i,_ in plants);surface_ids={s for i,s in plants if i==last};need(len(surface_ids)==1,'ambiguous finite support exit');sid=next(iter(surface_ids));need(last<a and all(not under[i] for i in range(last+1,a+1)),'actual held foot did not leave support before grip')
    surf=next(s for s in K.good if s.id==sid)
    need(len(surf.p)==1 and np.linalg.norm(surf.up(M)[0]-[0,1,0])<1e-6,'support exit requires explicit fixed upward surface')
    # At acquisition both entire soles are outside the finite support. Being
    # merely high above the same plane is not an edge exit.
    for s in 'LR':
        patch=M.patch(held,s+'sole');q=surf.into(M,M.place(held,patch,patch['points']))[a]
        need(np.max(surf.inside(q))<0,'held feet have not actually exited finite support edge')
    # Ensure true ballistic unsupported ingress, not an earlier hold/floating.
    need(a-last>=4,'unsupported entry too short to measure')
    C=U.com[held];vy,side,unc=S.free_fall(M,C,last+1,a)
    need(unc<=S.FALL and abs(vy+S.G)<=S.FALL and side<=S.FALL,'unheld entry is not independently measured ballistic fall')
    return last,sid

def build_candidate(seed_path,spec,trace,*,seed_sha256):
    """Return DRAFT motion-3 only when real prefix plus computed 3D continuation
    survives all strict F3. Independent calibrated preflight is separate. No output on
    unsupported anatomy, source mismatch, world contact, load or pose."""
    path=Path(seed_path).resolve(strict=True);M=T.Motion(path);need(M.sha==seed_sha256,'seed source hash mismatch')
    c,a,b,z,g,m,mh,*_=V.read(spec);V.validate_trace(spec,trace);need(abs(g-S.G)<1e-8,'F3 calibrated Earth gravity only');ct=spec['contact'];h,o=ct['holder'],ct['held'];side=ct['holder_hand'][0]
    need(M.exact_hz==c.hz and M.n>a and set(M.actors)=={h,o} and not M.skeleton_problem,'wrong acquired prefix clock/actors/skeletons')
    for who,role in ((h,'holder'),(o,'held')):need(M.data['skeletons'][who]['sha256']==spec[role]['skeleton_sha256'],'seed skeleton differs')
    world_hash=V.digest(dict(objects=M.data['objects'],surfaces=M.data['surfaces']));need(world_hash==spec['holder']['support']['world_sha256'],'seed world hash mismatch')
    need(all(x['static'] for x in M.data['objects']),'moving environment unsupported in this extension')
    prefix_support(M,ct,a)
    claims=[q for q in G.people(M) if q['id']==ct['id']]
    need(len(claims)==1,'single exact named acquisition grip required');grip=claims[0]
    need(grip['mode']=='grip' and grip['i']['acquire']==a and grip['a']['actor']==h and grip['a']['part']==ct['holder_hand'] and grip['b']==dict(actor=o,part=ct['part'],patch=ct['patch']),'seed acquisition grip material identity differs')
    gm=G.measure(M,grip);need(gm is not None and gm['known'][a] and gm['held'][a],'actual seed grip geometry not acquired')
    rows=M.data['samples'];skh,sko=(SK.load(path.parent/M.data['skeletons'][who]['path']) for who in (h,o))
    # Verify calibrated incoming COM path against actual anatomical model.
    C=S.mass_centre(lambda j:M.joint(o,j));need(abs(C[a,1]-spec['initial']['com_y_m'])<.00001,'seed COM height differs from physical trace')
    dv=(3*C[a]-4*C[a-1]+C[a-2])*float(c.hz)/2
    need(abs(dv[1]-spec['initial']['velocity_y_mps'])<.02 and np.linalg.norm(dv[[0,2]])<.02,'seed incoming velocity differs from physical trace')
    y=[v['y_m']-trace['samples'][0]['y_m'] for v in trace['samples']]
    # Actual incoming holder COM velocity plus exact calibrated acceleration
    # determine response. A load cannot be relabelled as a fixed-root hold.
    CH=S.mass_centre(lambda j:M.joint(h,j));vh=(3*CH[a]-4*CH[a-1]+CH[a-2])*float(c.hz)/2
    need(np.linalg.norm(vh[[0,2]])<.02,'holder has unsupported horizontal COM velocity at acquisition')
    response=integrate_holder([q['a_y_mps2'] for q in spec['holder_accel']['samples']],c.hz,float(vh[1]))
    ext=extend_rows(skh,sko,rows[a]['actors'][h],rows[a]['actors'][o],side,ct['patch'],y,response)
    motion=copy.deepcopy(M.data);motion['samples']=copy.deepcopy(rows[:a])+[dict(i=i,actors={h:x,o:y}) for i,(x,y) in zip(range(a,z+1),ext)];motion['samples_n']=z+1
    # Keep exact prefix events; no declared fall extends through artificial
    # future positions. Preserve ground support for holder only if it was an
    # actual plant at acquisition. No invented contact or new support.
    out=[]
    for d in M.contacts:
        q=copy.deepcopy(d);bad,idx=G.times(M,d)
        need(not bad,'prefix contact lifecycle invalid')
        if q is grip or q['id']==grip['id']:
            q['i']['hold']=[a,z];q['i']['release']=None;q['load']=dict(claim=trace['metrics']['peak_force_N'],unit='N');out.append(q);continue
        if idx[0]>a:continue
        if idx[-1]>=a:
            need(q['a'].get('actor')==h and 'object'in q['b'] and q['mode'] in ('plant','touch'),'unresolved overlapping contact at acquisition')
            q['i']['hold'][1]=z;q['i']['release']=None
            if q['mode']=='plant':q['load']=dict(claim=None,unit='N')  # independent per-foot wrench allocation not invented
        else:
            q['i']['hold'][1]=int(idx[-1]);q['i']['release']=min(a,q['i']['release']) if q['i']['release'] is not None else int(idx[-1])
        out.append(q)
    motion['contacts']=out
    motion['events']=[copy.deepcopy(e) for e in M.events if e['i'][1]<=a]
    # Seed-only scene/action/camera/art records cannot stand for new ticks.
    # Actual production actor states, camera and layer plan must be generated
    # from the new motion by their ordinary registered stages.
    for field in ('state','passed','declared','unknown','things','solver'):motion.pop(field,None)
    motion['parents']=dict(seed_motion_sha256=M.sha,arrest_spec_sha256=V.digest(spec),force_trace_sha256=V.digest(trace))
    motion['presence']={w:[dict(i=[0,z],state='present',reason='native acquired prefix and continued actual pose')] for w in (h,o)}
    # Recheck original F3, not a self-written 'pass'. Motion is held if
    # anatomical limits, load, continuity or support are wrong.
    findings=[]
    for checker in (T.check,S.check,G.check):findings.extend(checker(motion,base=path.parent))
    fail=[(f['rule'],f['observed']) for f in findings if f['verdict']=='FAIL'];need(not fail,'strict F3 refuses continued vertical pose '+str(fail[:4]))
    motion['solver']=dict(version=RULES,diagnostic_only=True,holder_native_response='actual COM and fixed two-foot IK; no per-foot force claim',source_prefix_sha256=M.sha,arrest_spec_sha256=V.digest(spec),force_trace_sha256=V.digest(trace),strict_f3_review=sum(f['verdict']=='NEEDS REVIEW' for f in findings))
    # An independent VP readback still needs exact matching current actual
    # output hash calibration; this function does not fabricate its values.
    return motion,findings

def build(seed_path,spec,trace,calibration,*,seed_sha256):
    """Actual 3D candidate + independently re-read calibrated physical
    feasibility. No emitted candidate on any F3 or preflight refusal."""
    import tempfile
    m,findings=build_candidate(seed_path,spec,trace,seed_sha256=seed_sha256)
    # Numeric temporary artifacts only. The original seed and skeletons
    # are unchanged. Ensure exact native skeleton paths for the F3 reader.
    raw=SOL.text(m).encode();need(V.hashlib.sha256(raw).hexdigest()==calibration.get('motion_sha256'),'calibration not bound to exact solved native pose; review diagnostic candidate first')
    with tempfile.TemporaryDirectory(prefix='vertical-native-') as d:
        base=Path(d);source=Path(seed_path).resolve().parent
        for who,ref in m['skeletons'].items():
            rel=Path(ref['path']);need(not rel.is_absolute() and '..' not in rel.parts,'unsafe exact skeleton ref')
            src=source/rel;b=src.read_bytes();need(V.hashlib.sha256(b).hexdigest()==ref['sha256'],'exact skeleton changed')
            dst=base/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(b)
        p=base/'motion.json';p.write_bytes(raw)
        evidence=VP.measured(p,spec,trace,calibration)
    return m,dict(strict_f3=findings,physical_preflight=evidence,production_approved=False,status='NEEDS REVIEW')

def main(argv):
    import argparse
    p=argparse.ArgumentParser(description='Native numerical vertical continuation (diagnostic only, no media)')
    p.add_argument('seed');p.add_argument('spec');p.add_argument('trace');p.add_argument('output')
    p.add_argument('--seed-sha256',required=True);p.add_argument('--calibration')
    args=p.parse_args(argv)
    try:
        rd=lambda f:json.loads(Path(f).read_text())
        spec,trace=rd(args.spec),rd(args.trace)
        if args.calibration:
            m,e=build(args.seed,spec,trace,rd(args.calibration),seed_sha256=args.seed_sha256)
        else:
            m,e=build_candidate(args.seed,spec,trace,seed_sha256=args.seed_sha256)
        dest=Path(args.output);need(not dest.exists() and not dest.is_symlink(),'new diagnostic output path required')
        with dest.open('x') as f:f.write(SOL.text(m))
        print(json.dumps(dict(status='NEEDS REVIEW',production_approved=False,sha256=V.hashlib.sha256(SOL.text(m).encode()).hexdigest(),preflight_ran=bool(args.calibration)),allow_nan=False))
        return 0
    except (ValueError,OSError,TypeError,AttributeError,KeyError) as x:
        print(json.dumps(dict(status='REFUSED',reason=str(x),production_approved=False)));return 2
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
