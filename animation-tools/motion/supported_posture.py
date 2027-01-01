"""Generic native seated support and sit-to-stand motion.

Requires explicit calibrated downward seat_bottom geometry on the exact
skeleton, independent finite chair/floor surfaces, authored chair/foot
anchors, stand root and phase/capacity values. All actual poses are
articulated FK/IK, with grounded soles retained. Seated trunk lean brings
weight forward; rising moves pelvis upward/out of the chair while maintaining
both feet. Original F3 gates are independently executed. Numerical support
wrench is provisional—not production human material/force calibration.
"""
import sys,json,copy,math,hashlib
from pathlib import Path
import numpy as np
if str(Path(__file__).resolve().parents[1]) not in sys.path:sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from vertical_pose import *
from world import contact_wrench as CW
RULES='supported-posture-1';MAX_SAMPLES=2401

def smooth(t):t=np.clip(t,0,1);return 10*t**3-15*t**4+6*t**5
def vec(v,n=3):
    a=np.asarray(v,float);need(a.shape==(n,) and np.isfinite(a).all(),'finite explicit metric vector required');return a
def surface_data(objects,surfaces,ids,n):
    stub=type('Motion',(),{'n':n})()
    objs={o['id']:o for o in objects};need(len(objs)==len(objects) and all(o.get('static') is True for o in objects),'only explicit fixed-world support objects')
    ss={s['id']:S.Surface(stub,s,objs) for s in surfaces};need(len(ss)==len(surfaces) and all(not s.why for s in ss.values()) and set(ids)<=set(ss),'unsupported or missing finite support surface')
    for s in ss.values():
        need(len(s.R)==1 and np.linalg.norm(s.R[0]@s.n-[0,1,0])<1e-6,'only horizontal support/obstruction surfaces modelled')
        need(s.mu is not None,'material friction not sourced')
    return ss
def on_plane(s,point):
    p=s.R[0].T@(point-s.p[0]);need(abs(float(s.height(p)))<.00001 and float(s.inside(p))>=-1e-8,'authored anchor outside finite named surface')

def pose_at(sk,root,yaw,lean,breath,feet,previous=None):
    # Actual source joint lengths. Spine distributed lean, not rigid body
    # rotation through chair seat. All leg targets remain world-fixed.
    q=dict(root=dict(pos=root.tolist(),yaw=yaw,pitch=0.,roll=0.))
    for j in ('spine1','spine2','chest'):q[j]=dict(flex=(lean+breath)/3)
    for side in 'LR':
        if previous is None:
            q[side+'hip']=dict(flex=65.);q[side+'knee']=dict(flex=85.);q[side+'ankle']=dict(flex=20.)
            r=sk.reach(q,side+'ankle',feet[side][0],tol=.00001)
            need(r['ok'],r['why']);q=r['pose']
        else:
            for j in ('hip','knee','ankle'):q[side+j]=dict(previous[side+j])
        # Authored posture's empty hands hang along body; no hidden arm
        # support or hand placement. If contact occurs, original F3 refuses.
        q[side+'shoulder']=dict(abd=12.,flex=8.+.25*lean)
        q[side+'elbow']=dict(flex=12.+.3*lean)
    for side,(p,Rf) in feet.items():q=fixed_leg(sk,q,side,p,Rf)
    return q

def contact_roster(m,base,actor,floor,seat,mode='seated_idle'):
    M=T.Motion(m,base);K=S.Contacts(M);need(all(not s.why for s in K.surfaces),'world support geometry not measured')
    out=[]
    def add(p,part,sid,contact_mode,expected):
        row=K.rows[actor,p,sid];on=K.down(actor,p,sid)&(row['on']>=.2)&(row['over']>=.2)
        spans=S.runs(on);need(spans and len(spans)==1 and expected(*spans[0]),f'actual {p} support duration differs from authored lifecycle')
        a,b=map(int,spans[0]);surface=next(s for s in K.good if s.id==sid)
        out.append(dict(id=f'{actor}_{p}_{sid}',a=dict(actor=actor,part=part,patch=p),b=dict(object=surface.object,surface=sid,patch=None),mode=contact_mode,i=dict(approach=None,acquire=a,hold=[a,b],release=None if b==M.n-1 else b),load=dict(claim=None,unit='N'),reason='independently measured actual finite bearing contact'))
        return a,b
    for side in 'LR':
        for patch,part,contact_mode in (('sole','foot','plant'),('heel','foot','touch'),('ball','foot','touch'),('toe','toes','touch')):
            add(side+patch,side+part,floor,contact_mode,lambda a,b:a==0 and b==M.n-1)
    a,b=add('seat_bottom','pelvis',seat,'rest',lambda a,b:0<a<b<M.n-1 if mode=='stand_sit_stand' else b==M.n-1 and a>0 if mode=='stand_to_sit' else a==0 and b>=0)
    return out,a,b

def wrench(m,base,spec,last_seat,first_seat=0):
    M=T.Motion(m,base);K=S.Contacts(M);w=spec['actor'];C=S.mass_centre(lambda j:M.joint(w,j));A=accel(C,M.hz)
    mass=M.skeleton[w].mass;need(mass is not None and mass>0,'calibrated body mass required')
    caps=spec['normal_capacity_N'];need(set(caps)=={'Lsole','Rsole','seat_bottom'},'each support requires explicit normal capacity')
    values={p:V.scalar(q,'support capacity') for p,q in caps.items()}
    minimum=V.num(spec['initial_min_seat_bw'],'initial minimum seat load',0,1)
    ev=dict(status='PROVISIONAL',refs=[dict(path='numeric motion and calibrated skeleton',sha256=V.digest(m))])
    estimates=[];forbidden=[]
    # Source angular dynamics not solved here: bounded provisional box used
    # by existing motion solver; never called a calibrated angular witness.
    for i in range(M.n):
        supports=[]
        for patch,sid in [('Lsole',spec['floor_surface']),('Rsole',spec['floor_surface']),('seat_bottom',spec['seat_surface'])]:
            if patch=='seat_bottom' and not first_seat<=i<=last_seat:continue
            s=next(x for x in K.good if x.id==sid);row=K.rows[w,patch,sid];p=row['outline'].get(i)
            need(p is not None and row['on'][i]>=.2 and row['normal_dot'][i]<-.99,'actual support is not a valid opposing footprint')
            poly=S.K_world(M,s,i,p);q=S.hull(poly[:,[0,2]])
            need(len(q)>=3,'actual support polygon degenerate')
            world=np.column_stack((q[:,0],np.full(len(q),poly[:,1].mean()),q[:,1]))
            lower=0.
            if patch=='seat_bottom':
                if spec['mode']=='seated_idle':lower=minimum*mass*S.G
                elif spec['mode']=='stand_to_sit':
                    end=spec['phases']['settle_end_i'];start=spec['phases']['seat_touch_i'];lower=minimum*mass*S.G*smooth((i-start)/max(1,end-start))
                elif spec['mode']=='stand_sit_stand':
                    p=spec['phases'];u=smooth((i-p['seat_touch_i'])/max(1,p['settle_end_i']-p['seat_touch_i']));v=1-smooth((i-p['rise_start_i'])/max(1,p['lean_end_i']-p['rise_start_i']));lower=minimum*mass*S.G*u*v
                else:
                    lean_end=spec['phases']['lean_end_i'];start=spec['phases']['sit_end_i']
                    u=(i-start)/max(1,lean_end-start);lower=minimum*mass*S.G*(1-smooth(u))
            supports.append(dict(mode='FIXED',feature=patch,phase_id='seat' if patch=='seat_bottom' else 'foot',observed_vertices_m=world.tolist(),anchor_vertices_m=world.tolist(),normal_world=[0.,1.,0.],mu=min(s.mu,S.AMAX/S.G),normal_load_N=[lower,0. if patch=='seat_bottom' and spec['mode']=='stand_sit_stand' and i>=spec['phases']['lean_end_i'] else values[patch]],geometry_evidence=ev,load_evidence=ev))
        box=[[-mass*S.G*.05,mass*S.G*.05]]*3
        f=dict(frame=i,actual_com_world_m=C[i].tolist(),com_accel_world_mps2=A[i].tolist(),gravity_world_mps2=[0.,-S.G,0.],external_accel_world_mps2=[0.,0.,0.],angular_momentum_rate_world_Nm=box,external_torque_world_Nm=[[0.,0.]]*3,supports=supports,com_evidence=ev,external_force_evidence=ev,angular_momentum_evidence=ev,external_torque_evidence=ev)
        res=CW.evaluate_frame(f,dict(mass_kg=[mass,mass],principal_inertia_kg_m2=[[.001*mass,mass]]*3,mass_evidence=ev,inertia_evidence=ev),max_lp_calls=1)
        q=res.get('existential_witness',{});need(q.get('feasible') is True,f'actual support wrench not possible at native tick {i}: {res.get("mathematical_status")}')
        n={p['feature']:p['normal_N'] for p in q['contact_witnesses']}
        estimates.append(dict(i=i,seat_N=n.get('seat_bottom',0.),feet_N=n.get('Lsole',0.)+n.get('Rsole',0.),force_residual_N=q['force_residual_N'],moment_residual_Nm=q['moment_residual_Nm']))
    return estimates

def accel(C,hz):
    # Pose serialization is native doubles; exact centered second derivative.
    a=np.empty_like(C);a[1:-1]=(C[2:]-2*C[1:-1]+C[:-2])*hz**2
    a[0]=(2*C[0]-5*C[1]+4*C[2]-C[3])*hz**2;a[-1]=(2*C[-1]-5*C[-2]+4*C[-3]-C[-4])*hz**2
    return a

def candidate(spec,skeleton_path):
    V.box(spec,('format','actor','skeleton_sha256','hz','samples_n','mode','objects','surfaces','seat_surface','floor_surface','yaw_deg','seat_anchor_m','sole_anchors_m','stand_root_m','phases','lean_deg','breath','normal_capacity_N','initial_min_seat_bw'),'supported posture')
    need(spec['format']==RULES and spec['mode'] in ('seated_idle','sit_to_stand','stand_to_sit','stand_sit_stand'),'unsupported posture action')
    clock=MotionClock(spec['hz'],spec['samples_n']);n=clock.samples_n;need(clock.hz in (120,240,480) and 5<=n<=MAX_SAMPLES,'bounded exact native clock')
    hz=float(clock.hz);path=Path(skeleton_path).resolve();raw=path.read_bytes();need(hashlib.sha256(raw).hexdigest()==spec['skeleton_sha256'],'stale skeleton source')
    sk=SK.load(path);need('seat_bottom' in sk.patches and sk.patches['seat_bottom'].get('evidence'),'old skeleton has no calibrated downward seat bearing patch')
    patch=sk.patches['seat_bottom'];need(patch['part']=='pelvis' and patch['frame']=='pelvis' and np.linalg.norm(vec(patch['normal'])-[0,-1,0])<1e-8,'unsupported seat bearing geometry')
    w=V.id_(spec['actor'],'actor');sid,fid=(V.id_(spec[k],k) for k in ('seat_surface','floor_surface'));need(sid!=fid,'chair and floor support must be distinct finite surfaces')
    surfaces=surface_data(spec['objects'],spec['surfaces'],[sid,fid],n);seat=vec(spec['seat_anchor_m']);on_plane(surfaces[sid],seat)
    yaw=V.num(spec['yaw_deg'],'authored facing',-360,360);R0=SK.root_matrix(yaw);root0=seat-R0@vec(patch['center'])
    need(set(spec['sole_anchors_m'])=={'L','R'},'both exact foot anchors required')
    feet={}
    for s,anchor in spec['sole_anchors_m'].items():
        p=vec(anchor);on_plane(surfaces[fid],p);feet[s]=(p-R0@vec(sk.patches[s+'sole']['center']),R0)
    b=V.box(spec['breath'],('amplitude_deg','period_s','evidence'),'breathing');V.evidence(b['evidence']);ampl=V.num(b['amplitude_deg'],'breathing amplitude',0,5);need(ampl>0,'conscious supported idle requires explicit nonzero breathing motion');period=V.num(b['period_s'],'breathing period',1.,12.)
    lean=V.num(spec['lean_deg'],'authored trunk lean',0,55)
    if spec['mode']=='seated_idle':
        need(spec['stand_root_m'] is None and spec['phases']=={},'idle cannot include unplanned standing');root1=root0;lean=0.;sit=rise=stop=n-1
    else:
        root1=vec(spec['stand_root_m']);need(root1[1]>root0[1]+.03,'standing pelvis not above chair')
        if spec['mode']=='stand_sit_stand':
            labels=('stand_end_i','seat_touch_i','settle_end_i','rise_start_i','lean_end_i','rise_end_i','terminal_rise_i');ph=V.box(spec['phases'],labels,'complete seat cycle phases')
            sit,rise,stop,ru,le,re,rv=(clock.sample_i(ph[k]) for k in labels);need(0<=sit<rise<stop<=ru<le<re<rv<n,'invalid complete cycle phase order')
        else:
            labels=('stand_end_i','seat_touch_i','settle_end_i') if spec['mode']=='stand_to_sit' else ('sit_end_i','lean_end_i','rise_end_i')
            ph=V.box(spec['phases'],labels,'posture phases')
            sit,rise,stop=(clock.sample_i(ph[k]) for k in labels);need(0<=sit<rise<stop<n,'invalid phase order')
    rows=[];prev=None
    for i in range(n):
        if spec['mode']=='stand_sit_stand':
            if i<=rise:
                f=smooth((i-sit)/(rise-sit));root=root1+(root0-root1)*f;angle=lean*f
            elif i<=stop:
                f=smooth((i-rise)/(stop-rise));root=root0;angle=lean*(1-f)
            elif i<=le:
                f=smooth((i-ru)/(le-ru));root=root0;angle=lean*f
            else:
                f=smooth((i-le)/(re-le));root=root0+(root1-root0)*f;angle=lean*(1-f)
        elif spec['mode']=='stand_to_sit':
            if i<=rise:
                f=smooth((i-sit)/(rise-sit));root=root1+(root0-root1)*f;angle=lean*f
            else:
                f=smooth((i-rise)/(stop-rise));root=root0;angle=lean*(1-f)
        elif i<=rise:
            f=0. if i<=sit else smooth((i-sit)/(rise-sit));root=root0;angle=lean*f
        else:
            f=smooth((i-rise)/(stop-rise));root=root0+(root1-root0)*f;angle=lean*(1-f)
        breathe=ampl*math.sin(2*math.pi*i/hz/period)
        try:q=pose_at(sk,root,yaw,angle,breathe,feet,prev)
        except (ValueError,KeyError) as e:raise Refused(f'native posture IK tick {i}: {e}') from e
        rows.append(dict(i=i,actors={w:serialize(sk,q)}));prev=q
    m=dict(format='motion-3',version=1,hz=spec['hz'],samples_n=n,basis='rh-yup-m',objects=copy.deepcopy(spec['objects']),surfaces=copy.deepcopy(spec['surfaces']),contacts=[],events=[],skeletons={w:dict(path=path.name,sha256=spec['skeleton_sha256'],species='human')},samples=rows,presence={w:[dict(i=[0,n-1],state='present',reason='authored supported posture')]})
    m['contacts'],first,last=contact_roster(m,path.parent,w,fid,sid,spec['mode'])
    bearing=first
    if spec['mode']=='seated_idle':need(last==n-1,'chair contact disappears during seated idle')
    elif spec['mode']=='stand_to_sit':
        need(sit<first<=rise and last==n-1,'actual chair acquisition not in authored lowering span')
        # Original SUP broad touch band begins before strict bearing. Do
        # not allow tensile/normal load from an air gap or claim early sitting.
        obs=T.Motion(m,path.parent);K=S.Contacts(obs);gap=K.rows[w,'seat_bottom',sid]['height']
        bearing=rise;need(np.max(np.abs(gap[bearing:]))<=max(1e-5,3*obs.q),'seat material patch not actually on bearing plane at source effect')
    elif spec['mode']=='stand_sit_stand':
        need(sit<first<=rise and le<=last<re,'actual broad seat contact outside source cycle windows')
        obs=T.Motion(m,path.parent);K=S.Contacts(obs);gap=K.rows[w,'seat_bottom',sid]['height'];bearing=rise
        need(np.max(np.abs(gap[bearing:le+1]))<=max(1e-5,3*obs.q),'actual strict seat bearing missing in source cycle hold')
    else:need(rise<=last<stop,'chair release not in authored rise span')
    F=[]
    for gate in (T.check,S.check,G.check):F.extend(gate(m,base=path.parent))
    fails=[dict(rule=r['rule'],observed=r['observed']) for r in F if r['verdict']=='FAIL']
    # Never hide independent F3 failures under a producer feasibility label.
    chest=np.asarray([r['actors'][w]['joints']['chest'] for r in rows]);idle_n=n if spec['mode']=='seated_idle' else sit+1
    breath_range=float(np.linalg.norm(np.ptp(chest[stop:] if spec['mode']=='stand_to_sit' else chest[:idle_n],axis=0)))
    report=dict(actual_seated_chest_range_m=breath_range,format='supported-posture-report-1',native_ticks=n,seat_first_touch_i=first,seat_bearing_start_i=bearing,seat_last_touch_i=last,strict_f3_failures=fails,strict_f3_reviews=sum(r['verdict']=='NEEDS REVIEW' for r in F),production_approved=False,diagnostic_only=True,usable=not fails)
    if spec['mode']=='stand_sit_stand':report['seat_load_end_i']=le;report['stand_effect_i']=re
    if not fails:
        try:
            loads=wrench(m,path.parent,spec,le-1 if spec['mode']=='stand_sit_stand' else last,bearing);report['provisional_loads']=loads
            if spec['mode']=='stand_sit_stand':need(all(x['seat_N']==0 for x in loads[:bearing]) and loads[stop]['seat_N']>0 and all(x['seat_N']==0 for x in loads[le:]) and loads[-1]['feet_N']>0,'actual calibrated seat load pickup/release cycle absent')
            if spec['mode']=='sit_to_stand':need(loads[0]['seat_N']>0 and loads[-1]['seat_N']==0 and loads[-1]['feet_N']>0,'actual support transfer absent')
            if spec['mode']=='stand_to_sit':need(all(x['seat_N']==0 for x in loads[:bearing]) and loads[-1]['seat_N']>0 and loads[0]['feet_N']>0,'actual seat acquisition/load transfer absent')
        except Refused as e:report.update(usable=False,wrench_refusal=str(e))
    m['parents']=dict(posture_spec_sha256=V.digest(spec))
    m['solver']=dict(version=RULES,diagnostic_only=True,strict_f3_failures=len(fails),source_contact='explicit calibrated seat_bottom; angular dynamics/source approval remain owed')
    return m,report

def solve(spec,skeleton_path):
    m,r=candidate(spec,skeleton_path);need(r['usable'],'native seated posture refused: '+str(r.get('wrench_refusal') or r['strict_f3_failures'][:3]));return m,r

def main(argv):
    import argparse
    p=argparse.ArgumentParser();p.add_argument('spec');p.add_argument('skeleton');p.add_argument('--output');a=p.parse_args(argv)
    try:
        m,r=candidate(json.loads(Path(a.spec).read_text()),a.skeleton)
        if r['usable'] and a.output:
            with Path(a.output).open('x') as f:f.write(SOL.text(m))
        print(json.dumps(r,allow_nan=False));return 0 if r['usable'] else 2
    except (ValueError,TypeError,OSError,KeyError,AttributeError) as e:print(json.dumps(dict(status='REFUSED',reason=str(e),production_approved=False)));return 2
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
