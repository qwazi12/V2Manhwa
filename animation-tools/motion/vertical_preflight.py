"""Independent 3-D feasibility preflight for a single vertical arrest.

No pose solve: evaluate separately provided actual articulated motion against
the continuous calibrated vertical trace. The numerical subroutine accepts
only complete measured native geometry and explicitly calibrated load/torque
records. The production-facing reader reconstructs geometry from motion-3
FK material patches and independently reruns strict F3 gates. No guessed
contact force, floor, hand, COM or angular rate. Even a mathematical witness
is NEEDS REVIEW: calibrated anatomical mass distribution, actual joint/hand
force application/torque truth, inter-sample collision and dynamic controller
remain outside this bounded preflight. Main motion solver remains held.
"""
import sys,json,math,hashlib
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R),str(R/'motion'),str(R/'gates'),str(R/'world'),str(R/'grey3d')]
import vertical_arrest as V
import temporal as T,support as S,grasp as G
from world import contact_wrench as CW
from motion3_clock import MotionClock
RULES='vertical-preflight-1'; FORMAT='vertical-3d-calibration-1'
MAX_TICKS=2400
POS_TOL=.00001  # output sample rounding bound, not a physical fit threshold
POSE_ROUNDING=.000001
class Refused(V.Refused):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def finite(v,shape):
    a=np.asarray(v,float);need(a.shape==shape and np.isfinite(a).all(),'missing/nonfinite actual geometry');return a
def exact_evidence(e):
    V.evidence(e);return dict(status='PROVISIONAL',refs=[dict(path=e['source'],sha256=e['sha256'])])
def source_ref(name,h):return dict(status='PROVISIONAL',refs=[dict(path=name,sha256=h)])
def interval(v):return [[float(x),float(x)] for x in v]
def acc(P,hz):
    """Centered interior and second-order one-sided endpoint witnesses."""
    A=np.empty_like(P); A[1:-1]=(P[2:]-2*P[1:-1]+P[:-2])*hz**2
    A[0]=(2*P[0]-5*P[1]+4*P[2]-P[3])*hz**2
    A[-1]=(2*P[-1]-5*P[-2]+4*P[-3]-P[-4])*hz**2
    return A
def calibrated(c,clock,a,z,actors):
    V.box(c,('format','motion_sha256','world_sha256','body','support_caps','angular_rates','world_coverage'),'3-D calibration')
    need(c['format']==FORMAT,'wrong 3-D calibration format')
    for key in ('motion_sha256','world_sha256'):
        need(isinstance(c[key],str) and len(c[key])==64 and all(x in '0123456789abcdef' for x in c[key]),'exact geometry input hash missing')
    V.evidence(c['world_coverage'])  # coverage not assumed merely because surfaces exist
    need(set(c['body'])==set(c['angular_rates'])==set(actors),'both distinct body calibration tracks required')
    out={}
    for actor in actors:
        b=V.box(c['body'][actor],('principal_inertia_kg_m2','evidence'),'body inertia');V.evidence(b['evidence'])
        I=finite(b['principal_inertia_kg_m2'],(3,2));need(np.all(I>0) and np.all(I[:,0]<=I[:,1]),'actual positive calibrated inertia intervals required')
        ar=V.box(c['angular_rates'][actor],('evidence','samples'),'angular momentum rate');V.evidence(ar['evidence'])
        need(len(ar['samples'])==z-a+1,'angular momentum track misses a native tick')
        vals=[]
        for i,row in zip(range(a,z+1),ar['samples']):
            V.box(row,('i','dH_dt_Nm'),'angular momentum rate row');need(type(row['i']) is int and row['i']==i,'wrong exact angular tick')
            vals.append(finite(row['dH_dt_Nm'],(3,)))
        out[actor]=(I,exact_evidence(b['evidence']),np.asarray(vals),exact_evidence(ar['evidence']))
    caps=c['support_caps'];need(isinstance(caps,dict) and bool(caps),'explicit calibrated support patch capacities required')
    for key,value in caps.items():
        V.id_(key,'support patch');V.scalar(value,'support normal capacity')
    return out

def witness(spec,trace,calib,geometry):
    """Pure diagnostic numerical preflight. Geometry caller must be an
    independent actual native FK reader; arbitrary arrays only synthetic
    controls, never studio gate evidence."""
    C,a,b,z,g,m,mh,grip,rate,ground,y0,v0,clear,ha=V.read(spec);V.validate_trace(spec,trace);need(z-a+1<=MAX_TICKS and z-a>=4,'native feasibility exceeds bounded exact scope')
    ct=spec['contact'];held,holder=ct['held'],ct['holder'];n=z-a+1;actors=(held,holder)
    A=calibrated(calib,C,a,z,actors)
    need(calib['world_sha256']==spec['holder']['support']['world_sha256'],'wrong calibrated world')
    V.box(geometry,('motion_sha256','world_sha256','ticks','com','palm','material','grip_held','supports','held_clearance_m'),'measured geometry')
    need(geometry['motion_sha256']==calib['motion_sha256'] and geometry['world_sha256']==calib['world_sha256'],'geometry/calibration hashes differ')
    need(geometry['ticks']==list(range(a,z+1)) and all(type(x) is int for x in geometry['ticks']),'native geometry ticks missing/reordered')
    need(set(geometry['com'])==set(actors),'actual both COM paths required')
    com={w:finite(geometry['com'][w],(n,3)) for w in actors};P=finite(geometry['palm'],(n,3));Q=finite(geometry['material'],(n,3))
    # The actual palm centre and surface material point must be within the
    # calibrated skin-contact geometry, not matching arbitrary labelled wrists.
    from grasp import GAP,DEEP
    gap=np.linalg.norm(P-Q,axis=1)
    need(float(gap.max())<=max(GAP,DEEP)+2*POSE_ROUNDING,'material contact point is not at the measured hand')
    mask=geometry['grip_held'];need(isinstance(mask,list) and len(mask)==n and all(v is True for v in mask),'actual grip not proven at every native sample')
    clearance=finite(geometry['held_clearance_m'],(n,));need(float(clearance.min())>S.SINK,'suspended body contacts/penetrates world geometry')
    # Preserve source trace over the actual COM trajectory; analytic force
    # alone would be a false pass if the body floated or was teleported.
    y=np.asarray([q['y_m'] for q in trace['samples']]);need(np.max(abs(com[held][:,1]-y))<=POS_TOL,'actual held COM does not follow force-integrated vertical path')
    for w in actors:need(np.max(np.linalg.norm(com[w][:,[0,2]]-com[w][0,[0,2]],axis=1))<=POS_TOL,'horizontal COM motion requires coupled 3-D acceleration solve')
    Ah=acc(com[holder],float(C.hz));Ao=acc(com[held],float(C.hz))
    f=np.asarray([q['on_held_N'][1] for q in trace['samples']])
    # Finite differences have known truncation and six-decimal rounding.
    # At endpoints the one-sided estimate has a wider Lipschitz bound.
    dt=1/float(C.hz);tol=12*POSE_ROUNDING/dt**2+2*rate*dt/m
    need(np.max(abs(Ao[:,1]-(f/m-g)))<=tol,'measured acceleration incompatible with force trace')
    need(np.max(abs(Ah[:,1]-ha))<=12*POSE_ROUNDING/dt**2+.02,'holder measured and calibrated acceleration differ')
    fs=geometry['supports'];need(isinstance(fs,list) and len(fs)==n,'fixed support polygons absent at native ticks')
    ev=source_ref('motion-3',calib['motion_sha256']);world=source_ref('world',calib['world_sha256']);initial={};peak=0.;reports=[]
    for j,k in enumerate(range(a,z+1)):
        # Material contact forces use the actual same point for action and
        # reaction, and use separate body COMs for their moments.
        vec=np.array([0.,f[j],0.]);force_holder=-vec
        torque_o=np.cross(Q[j]-com[held][j],vec);torque_h=np.cross(Q[j]-com[holder][j],force_holder)
        I,ie,angular,ae=A[held];need(np.linalg.norm(torque_o-angular[j])<=1e-5,'suspended body angular momentum is not explained by measured grip torque')
        # No support on the held body. Use force trace acceleration for the
        # LP after independent measured-difference agreement above.
        d=float(trace['samples'][j]['a_y_mps2']);need(abs(m*(d+g)-f[j])<=1e-6,'suspended force balance fails')
        supports=[];seen=set()
        for s in fs[j]:
            V.box(s,('patch','surface','vertices','normal','mu'),'actual support polygon')
            name=s['patch'];need(name not in seen and name in calib['support_caps'],'unknown or duplicate load-bearing patch')
            seen.add(name);need(s['surface']==spec['holder']['support']['surface_id'],'other named surface requires a different coupled support contract')
            verts=np.asarray(s['vertices'],float);need(verts.ndim==2 and verts.shape[1]==3 and 3<=len(verts)<=8 and np.isfinite(verts).all(),'actual finite support outline missing')
            norm=finite(s['normal'],(3,));need(np.linalg.norm(norm-[0,1,0])<1e-6,'only fixed horizontal supports currently modelled')
            if name not in initial:need(j==0,'new support acquired during fixed support arrest');initial[name]=verts.copy()
            need(verts.shape==initial[name].shape and np.max(np.linalg.norm(verts-initial[name],axis=1))<=POS_TOL,'fixed support footprint moved or detached')
            cap=V.scalar(calib['support_caps'][name],'calibrated contact capacity')
            mu=V.num(s['mu'],'measured material friction',0,2)
            supports.append(dict(mode='FIXED',feature=name,phase_id='fixed',observed_vertices_m=verts.tolist(),anchor_vertices_m=verts.tolist(),normal_world=norm.tolist(),mu=mu,normal_load_N=[0.,cap],geometry_evidence=world,load_evidence=exact_evidence(calib['support_caps'][name]['evidence'])))
        need(seen==set(initial) and seen==set(calib['support_caps']) and bool(seen),'load-bearing support disappeared or was never registered')
        I,ie,angular,ae=A[holder];T_h=angular[j]
        frame=dict(frame=k,actual_com_world_m=com[holder][j].tolist(),com_accel_world_mps2=[0.,float(ha[j]),0.],gravity_world_mps2=[0.,-g,0.],external_accel_world_mps2=(force_holder/mh).tolist(),angular_momentum_rate_world_Nm=interval(T_h),external_torque_world_Nm=interval(torque_h),supports=supports,com_evidence=ev,external_force_evidence=exact_evidence(spec['contact']['evidence']),angular_momentum_evidence=ae,external_torque_evidence=ev)
        result=CW.evaluate_frame(frame,dict(mass_kg=[mh,mh],principal_inertia_kg_m2=I.tolist(),mass_evidence=exact_evidence(spec['holder']['mass_kg']['evidence']),inertia_evidence=ie),max_lp_calls=1)
        w=result.get('existential_witness') or {};need(w.get('feasible') is True,f'no measured finite support wrench at tick {k}: '+str(result.get('mathematical_status')))
        load=sum(p['normal_N'] for p in w['contact_witnesses']);need(abs(load-trace['samples'][j]['holder_ground_N'])<1e-5 and load<=ground+1e-6,'actual support witness not equal to required transferred load')
        peak=max(peak,load);reports.append(dict(i=k,contact_m=Q[j].tolist(),on_held_N=vec.tolist(),on_holder_N=force_holder.tolist(),held_grip_torque_Nm=torque_o.tolist(),holder_grip_torque_Nm=torque_h.tolist(),holder_ground_N=load,residual_N=w['force_residual_N'],residual_Nm=w['moment_residual_Nm']))
    return dict(format='vertical-3d-feasibility-1',status='NEEDS REVIEW',diagnostic_only=True,production_approved=False,source_motion_sha256=calib['motion_sha256'],world_sha256=calib['world_sha256'],arrest_spec_sha256=V.digest(spec),trace_sha256=V.digest(trace),calibration_sha256=V.digest(calib),native_ticks=n,witnesses=reports,peak_holder_reaction_N=peak,unresolved=['calibration source authenticity','anatomical segment COM model','actual joint-level tendon/hand pressure limits and angular momentum calibration','continuous intersample collision/control','no new 3-D pose generated'])

def measured(motion,spec,trace,calibration):
    """Independent actual motion reader; a 2D/point-mass surrogate cannot
    call this path. All original strict F3 rules remain unchanged."""
    path=Path(motion).resolve(strict=True);M=T.Motion(path);C,a,b,z,g,m,mh,*_=V.read(spec);ct=spec['contact'];held,holder=ct['held'],ct['holder'];ix=np.arange(a,z+1)
    clock=MotionClock.from_motion(M.data)
    need(clock.hz==C.hz and clock.samples_n==C.samples_n,'native motion clock differs from force contract')
    need(M.sha==calibration['motion_sha256'],'stale actual motion hash')
    world_hash=V.digest(dict(objects=M.data['objects'],surfaces=M.data['surfaces']))
    need(world_hash==calibration['world_sha256']==spec['holder']['support']['world_sha256'],'finite world/source hash differs')
    need(set(M.actors)=={holder,held} and not M.skeleton_problem and all(M.there[w][ix].all() and M.need[w][ix].all() for w in (held,holder)),'both exact actors required, no third body or absent native motion')
    for who,role,mass in [(held,'held',m),(holder,'holder',mh)]:
        need(M.data['skeletons'][who]['sha256']==spec[role]['skeleton_sha256'] and M.skeleton[who].mass==mass,'skeleton identity/actual body mass differs')
    checks=[]
    for gate in (T.check,S.check,G.check):checks.extend(gate(path))
    failures=[r for r in checks if r['verdict']=='FAIL'];need(not failures,'strict F3 refuses actual motion: '+str([(r['rule'],r['observed']) for r in failures[:4]])[:600])
    contacts=G.people(M);need(len(contacts)==1,'only one actual person-to-person contact supported')
    gclaim=contacts[0];bad,idx=G.times(M,gclaim)
    need(not bad and gclaim['id']==ct['id'] and gclaim['mode']=='grip' and np.array_equal(idx,ix) and gclaim['i']['release'] is None and gclaim['i']['acquire']==a,'actual grip interval/lifecycle not exact')
    l,r=gclaim['a'],gclaim['b']
    need(l['actor']==holder and l['part']==ct['holder_hand'] and r['actor']==held and r['part']==ct['part'] and r['patch']==ct['patch'],'actual grip material identity differs')
    gm=G.measure(M,gclaim);need(gm is not None and gm['known'][ix].all() and gm['held'][ix].all(),'actual anatomical palm/finger grip unmeasured or absent')
    pp=M.patch(held,r['patch']);need(pp is not None,'material target patch missing')
    material=M.place(held,pp,np.asarray(pp['points']).mean(0))[:,0]
    K=S.Contacts(M);need(bool(K.good) and len(K.good)==len(K.surfaces),'incomplete/unsupported world support geometry')
    U=S.Units(M,K);com={w:U.com[w][ix].tolist() for w in (held,holder)}
    # Actual contact surface must be static, finite, horizontal and calibrated.
    surface=next((s for s in K.good if s.id==spec['holder']['support']['surface_id']),None)
    need(surface is not None and len(surface.p)==1 and surface.mu is not None and np.linalg.norm(surface.up(M)[0]-[0,1,0])<1e-6,'unsupported moving/unknown material or non-horizontal support')
    grounds=S.ground_claims(M);valid=[]
    for c,actor,end in grounds:
        bad,ci=G.times(M,c);need(not bad,'ground claim clock invalid')
        if not np.intersect1d(ci,ix).size:continue
        need(actor['actor']==holder and end['surface']==surface.id and c['mode'] in ('plant','touch'),'held or holder has unknown/moving external contact')
        if c['mode']=='plant':
            need(actor['patch'] in calibration['support_caps'] and set(ix)<=set(ci),'fixed sole support not active over exact arrest interval');valid.append(actor['patch'])
    need(set(valid)==set(calibration['support_caps']) and len(set(valid))==len(valid),'wrong or duplicate support patch calibration')
    under,known=U.under((held,));need(known[ix].all() and all(not under[i] for i in ix),'held body has other actual or unmeasured supports')
    # Actual patch/capsule clearance to the declared finite surfaces. Unknown
    # geometry cannot be replaced by a global y=0 floor.
    clear=np.full(len(ix),np.inf)
    for surf in K.good:
        need(len(surf.p)==1 and np.linalg.norm(surf.up(M)[0]-[0,1,0])<1e-6,'only static horizontal obstruction surfaces covered in this preflight')
        for j,rows in [(name,row) for (who,name,sid),row in K.rows.items() if who==held and sid==surf.id]:
            need(rows['known'][ix].all(),'unmeasured actual suspended clearance')
            p=rows['points'][ix];dist=np.abs(surf.height(p));on=surf.inside(p)>=0
            # Inward margin is measured against finite surface edge lines.
            # Outside polygon use conservative distance to polygon via violated
            # half planes; cannot falsely treat a point beyond an edge as floor.
            outside=np.maximum(0.,-surf.inside(p))
            d=np.sqrt(dist**2+outside**2)
            clear=np.minimum(clear,d.min(axis=1))
    need(np.isfinite(clear).all(),'unknown world clearance')
    supports=[]
    for i in ix:
        row=[]
        for name in valid:
            q=K.rows[holder,name,surface.id];p=q['outline'].get(int(i))
            need(p is not None and q['on'][i]>=.5 and q['normal_dot'][i]<-.99,'actual finite fixed patch not grounded')
            world=S.K_world(M,surface,int(i),p)
            hull=S.hull(world[:,[0,2]]);need(len(hull)>=3,'degenerate actual support polygon')
            verts=np.column_stack((hull[:,0],np.full(len(hull),world[:,1].mean()),hull[:,1]))
            row.append(dict(patch=name,surface=surface.id,vertices=verts.tolist(),normal=[0.,1.,0.],mu=surface.mu))
        supports.append(row)
    geom=dict(motion_sha256=M.sha,world_sha256=world_hash,ticks=ix.tolist(),com=com,palm=gm['point'][ix].tolist(),material=material[ix].tolist(),grip_held=gm['held'][ix].tolist(),supports=supports,held_clearance_m=clear.tolist())
    result=witness(spec,trace,calibration,geom)
    result['strict_f3']=dict(count=len(checks),fails=0,reviews=sum(r['verdict']=='NEEDS REVIEW' for r in checks))
    return result

if __name__=='__main__':
    if len(sys.argv)!=5:raise SystemExit('usage: vertical_preflight.py MOTION.json ARREST.json TRACE.json CALIBRATION.json')
    try:print(json.dumps(measured(sys.argv[1],*(json.loads(Path(p).read_text()) for p in sys.argv[2:])),allow_nan=False))
    except (ValueError,TypeError,KeyError,OSError,AttributeError) as e:
        print(json.dumps(dict(status='REFUSED',reason=str(e),production_approved=False)));raise SystemExit(2)
