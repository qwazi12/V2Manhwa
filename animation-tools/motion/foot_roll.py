"""Actual calibrated stationary heel-off/toe-bearing primitive.

This is a native numeric contact building block, not a source action or a
production staircase model. An unloaded person rolls one heel around a fixed
material ball/toe anchor, preserving a flat opposite sole. Articulated ankle
and ball FK/IK, finite toe polygon, collision envelopes, original F3, and
independent bounded contact wrench are all measured. Unknown geometry refuses.
"""
from pathlib import Path
import copy,hashlib,math
import numpy as np
from motion import supported_posture as SP
from motion.vertical_pose import fixed_leg,serialize,need
from grey3d.motion3_clock import MotionClock
from world import contact_wrench as CW
KIND='foot-roll-native-1'
KEYS={'format','actor','skeleton_sha256','hz','samples_n','side','objects','surfaces','surface','yaw_deg','sole_anchors_m','stand_root_m','roll_root_m','phases','pitch_deg','normal_capacity_N','min_toe_load_bw','evidence'}
def finite(v):return type(v) in (int,float) and math.isfinite(v)
def validate(spec):
    need(type(spec) is dict and set(spec)==KEYS and spec['format']==KIND,'exact foot roll calibration required')
    need(spec['side'] in 'LR' and len(spec['side'])==1 and isinstance(spec['actor'],str) and spec['actor'],'explicit actor/foot required')
    need(isinstance(spec['skeleton_sha256'],str) and len(spec['skeleton_sha256'])==64 and all(x in '0123456789abcdef' for x in spec['skeleton_sha256']),'exact calibrated skeleton hash required')
    c=MotionClock(spec['hz'],spec['samples_n']);need(c.hz in (120,240,480) and 5<=c.samples_n<=2401,'bounded native roll clock')
    ph=spec['phases'];need(type(ph) is dict and set(ph)=={'raise_start_i','raise_end_i','lower_start_i','lower_end_i'},'exact heel-off/lower clock required')
    a,b,d,e=(c.sample_i(ph[x]) for x in ('raise_start_i','raise_end_i','lower_start_i','lower_end_i'));need(0<a<b<=d<e<c.terminal_i and min(b-a,e-d)/float(c.hz)>=.2,'bounded non-overlapping roll phases')
    need(finite(spec['pitch_deg']) and 3<=spec['pitch_deg']<=35 and finite(spec['yaw_deg']),'explicit bounded foot pitch/yaw required')
    need(type(spec['sole_anchors_m']) is dict and set(spec['sole_anchors_m'])=={'L','R'},'exact both sole bearings required')
    for v in [*spec['sole_anchors_m'].values(),spec['stand_root_m'],spec['roll_root_m']]:SP.vec(v)
    caps=spec['normal_capacity_N'];need(type(caps) is dict and set(caps)=={'Lsole','Rsole',spec['side']+'toe'} and all(finite(v) and v>0 for v in caps.values()),'exact independent sole/toe capacities required')
    need(finite(spec['min_toe_load_bw']) and .03<=spec['min_toe_load_bw']<=.5,'explicit positive independent toe load fraction required')
    z=spec['evidence'];need(type(z) is dict and set(z)=={'kind','description','sha256'} and z['kind'] in ('synthetic-fixture','metric-draft') and isinstance(z['description'],str) and z['description'].strip() and isinstance(z['sha256'],str) and len(z['sha256'])==64 and all(x in '0123456789abcdef' for x in z['sha256']),'explicit draft geometry/load evidence required')
    return c,(a,b,d,e)
def geometry(sk,spec,surfaces):
    side=spec['side'];baseR=SP.SK.root_matrix(spec['yaw_deg']);surface=surfaces[spec['surface']]
    feet={}
    for s,v in spec['sole_anchors_m'].items():
        p=SP.vec(v);SP.on_plane(surface,p);feet[s]=(p-baseR@SP.vec(sk.patches[s+'sole']['center']),baseR)
    for name in (side+'foot',side+'toes'):
        need(sk.parts[name].get('material_envelope_evidence'),'exact calibrated rolling foot material envelope absent')
    need(sk.patches[side+'ball'].get('bearing_calibration_evidence'),'exact posterior ball bearing calibration absent; legacy forward hinge patch unsuitable')
    # Ball joint is exact toe frame origin; it remains fixed in world.
    ball=feet[side][0]+baseR@sk.offset[side+'ball']
    SP.on_plane(surface,ball)
    return feet,ball,baseR
def roll_pose(sk,spec,feet,ball,baseR,amount,prev):
    side=spec['side'];theta=spec['pitch_deg']*amount;R=SP.SK.root_matrix(spec['yaw_deg'],theta)
    root=SP.vec(spec['stand_root_m'])+(SP.vec(spec['roll_root_m'])-SP.vec(spec['stand_root_m']))*amount
    # The ankle rotates around the material ball-joint origin. Independent
    # ball flex cancels foot pitch, keeping the toe plate horizontal.
    target=ball-R@sk.offset[side+'ball']
    p=dict(root=dict(pos=root.tolist(),yaw=spec['yaw_deg'],pitch=0.,roll=0.))
    for s in 'LR':
        for j,v in (('hip',{'flex':8.}),('knee',{'flex':15.}),('ankle',{'flex':8.})):
            p[s+j]=dict(prev[s+j]) if prev is not None else dict(v)
        p[s+'shoulder']=dict(abd=8.,flex=5.);p[s+'elbow']=dict(flex=12.)
    for s in 'LR':
        at,orientation=(target,R) if s==side else feet[s]
        p=fixed_leg(sk,p,s,at,orientation)
    p[side+'ball']=dict(flex=theta)
    J,F=sk.fk(p,frames=True)
    need(np.linalg.norm(J[side+'ball']-ball)<4e-6 and np.linalg.norm(F[side+'ball']-baseR)<4e-5,'actual FK lost exact toe anchor/orientation')
    return p
def claims(m,base,spec,phase):
    obs=SP.T.Motion(m,base);K=SP.S.Contacts(obs);who=spec['actor'];side=spec['side'];other='L' if side=='R' else 'R';sid=spec['surface'];surface=next(x for x in K.good if x.id==sid);a,b,d,e=phase;rows=[]
    for s in 'LR':
        for patch,part in (('sole','foot'),('heel','foot'),('ball','foot'),('toe','toes')):
            name=s+patch;z=K.rows[who,name,sid];on=K.down(who,name,sid)&(z['on']>=.2)&(z['over']>=.2)
            # Exact declared primary support vs auxiliary measured proximity.
            primary=np.zeros(obs.n,bool)
            if s==other and patch=='sole':primary[:]=True
            if s==side and patch=='sole':primary[:a+1]=True;primary[e:]=True
            if s==side and patch=='toe':primary[a+1:e]=True
            need(np.all(on[primary]),'actual primary sole or toe support missing')
            for flag,mode in ((on&primary,'plant'),(on&~primary,'touch')):
                for x,y in SP.S.runs(flag):
                    x,y=int(x),int(y)
                    rows.append(dict(id=f'{who}_{name}_{mode}_{x}',a=dict(actor=who,part=s+part,patch=name),b=dict(object=surface.object,surface=sid,patch=None),mode=mode,i=dict(approach=None,acquire=x,hold=[x,y],release=None if y==obs.n-1 else y),load=dict(claim=None,unit='N'),reason='actual independently measured sole-to-toe material contact progression'))
    return rows
def measure(m,base,spec):
    c,(a,b,d,e)=validate(spec);M=SP.T.Motion(m,base);K=SP.S.Contacts(M);who=spec['actor'];side=spec['side'];other='L' if side=='R' else 'R';sid=spec['surface'];sk=M.skeleton[who]
    need(M.n==c.samples_n and M.hz==float(c.hz) and m['skeletons'][who]['sha256']==spec['skeleton_sha256'],'actual foot roll clock/rig differs')
    need(claims(m,base,spec,(a,b,d,e))==m['contacts'],'actual measured contact progression differs')
    surface=next(x for x in K.good if x.id==sid);normal=surface.up(M)[0]
    need(np.linalg.norm(normal-[0,1,0])<1e-8,'only calibrated level ground roll')
    # Toe and opposite sole anchors remain fixed; exact heel elevation
    # and actual capsule bottom clearance are independently measured.
    toe=M.patch(who,side+'toe');q=M.place(who,toe,toe['points'])
    need(float(np.max(np.linalg.norm(q-q[0],axis=2)))<=max(1e-5,3*M.q),'actual rolling toe patch slides or rotates')
    opp=M.patch(who,other+'sole');qq=M.place(who,opp,opp['points']);need(float(np.max(np.linalg.norm(qq-qq[0],axis=2)))<=max(1e-5,3*M.q),'opposite sole moves during roll')
    heel=M.patch(who,side+'heel');h=M.place(who,heel,heel['points']);lift=float(np.min(h[b:d+1,:,1]-h[0,:,1]));need(lift>.005,'actual heel does not clear support')
    # Surface height uses independently validated world plane. Check actual
    # capsule ends, not just toe/heel point proxies.
    for name in (side+'foot',side+'toes'):
        part=sk.parts[name];pts=M.place(who,part,part['axis']);local=(pts-surface.p[0])@surface.R[0]
        bottom=surface.height(local)-part['radius'];need(float(np.min(bottom))>=-max(1e-5,3*M.q),'calibrated rolling material capsule penetrates finite ground')
    findings=[]
    for gate in (SP.T.check,SP.S.check,SP.G.check):findings.extend(gate(m,base=base))
    need(not [x for x in findings if x['verdict']=='FAIL'],'original strict native gates refused foot contact progression: '+str([x['rule']+': '+x['observed'] for x in findings if x['verdict']=='FAIL'])[:800])
    C=SP.S.mass_centre(lambda j:M.joint(who,j));A=SP.accel(C,M.hz);mass=sk.mass;need(mass is not None and mass>0,'calibrated body mass required')
    ev=dict(status='PROVISIONAL',refs=[dict(path='exact native FK/contact and declared rolling material',sha256=spec['evidence']['sha256'])]);loads=[]
    for i in range(M.n):
        names=[other+'sole',side+('sole' if i<=a or i>=e else 'toe')];supports=[]
        for patch in names:
            z=K.rows[who,patch,sid];need(z['on'][i]>=.2 and z['normal_dot'][i]<-.99 and np.max(np.abs(z['height'][i]))<=max(1e-5,3*M.q),'actual exact flat bearing missing')
            poly=SP.S.K_world(M,surface,i,z['outline'][i]);xy=SP.S.hull(poly[:,[0,2]]);need(len(xy)>=3,'finite toe/sole bearing polygon degenerate')
            points=np.column_stack((xy[:,0],np.full(len(xy),poly[:,1].mean()),xy[:,1])).tolist()
            supports.append(dict(mode='FIXED',feature=patch,phase_id=sid,observed_vertices_m=points,anchor_vertices_m=points,normal_world=[0.,1.,0.],mu=min(surface.mu,SP.S.AMAX/SP.S.G),normal_load_N=[float(spec['min_toe_load_bw']*mass*SP.S.G*SP.smooth((i-a)/(b-a))*(1-SP.smooth((i-d)/(e-d)))) if patch==side+'toe' else 0.,spec['normal_capacity_N'][patch]],geometry_evidence=ev,load_evidence=ev))
        box=[[-mass*SP.S.G*.05,mass*SP.S.G*.05]]*3
        row=dict(frame=i,actual_com_world_m=C[i].tolist(),com_accel_world_mps2=A[i].tolist(),gravity_world_mps2=[0.,-SP.S.G,0.],external_accel_world_mps2=[0.,0.,0.],angular_momentum_rate_world_Nm=box,external_torque_world_Nm=[[0.,0.]]*3,supports=supports,com_evidence=ev,external_force_evidence=ev,angular_momentum_evidence=ev,external_torque_evidence=ev)
        ans=CW.evaluate_frame(row,dict(mass_kg=[mass,mass],principal_inertia_kg_m2=[[.001*mass,mass]]*3,mass_evidence=ev,inertia_evidence=ev),max_lp_calls=1);v=ans.get('existential_witness',{});need(v.get('feasible') is True,f'actual rolling support wrench infeasible tick {i}: {ans.get("mathematical_status")}')
        loads.append(dict(i=i,normal_N={q['feature']:q['normal_N'] for q in v['contact_witnesses']},force_residual_N=v['force_residual_N'],moment_residual_Nm=v['moment_residual_Nm']))
    need(min(q['normal_N'].get(side+'toe',0.) for q in loads[b:d+1])+1e-4>=spec['min_toe_load_bw']*mass*SP.S.G,'actual raised heel lacks minimum calibrated toe load')
    return dict(format='foot-roll-proof-1',status='PROVISIONAL_NUMERIC_FOOT_ROLL',production_eligible=False,heel_clearance_m=lift,original_failures=0,original_reviews=sum(x['verdict']=='NEEDS REVIEW' for x in findings),loads=loads)
def solve(spec,rig):
    c,phase=validate(spec);a,b,d,e=phase;rig=Path(rig).resolve();need(hashlib.sha256(rig.read_bytes()).hexdigest()==spec['skeleton_sha256'],'actual calibrated skeleton differs')
    sk=SP.SK.load(rig);surfaces=SP.surface_data(spec['objects'],spec['surfaces'],[spec['surface']],c.samples_n);feet,ball,R=geometry(sk,spec,surfaces);samples=[];prev=None;who=spec['actor']
    for i in range(c.samples_n):
        u=float(SP.smooth((i-a)/(b-a))*(1-SP.smooth((i-d)/(e-d))))
        try:q=roll_pose(sk,spec,feet,ball,R,u,prev)
        except (ValueError,TypeError,ArithmeticError) as ex:raise ValueError(f'actual roll pose tick {i}: {ex}') from ex
        samples.append(dict(i=i,actors={who:serialize(sk,q)}));prev=q
    M=dict(format='motion-3',version=1,hz=spec['hz'],samples_n=c.samples_n,basis='rh-yup-m',objects=copy.deepcopy(spec['objects']),surfaces=copy.deepcopy(spec['surfaces']),contacts=[],events=[],skeletons={who:dict(path=rig.name,sha256=spec['skeleton_sha256'],species='human')},samples=samples,presence={who:[dict(i=[0,c.terminal_i],state='present',reason='calibrated numeric roll fixture')]})
    M['contacts']=claims(M,rig.parent,spec,phase);proof=measure(M,rig.parent,spec)
    M['solver']=dict(diagnostic_only=True,production_approved=False,foot_roll_proof=proof)
    return M,proof
