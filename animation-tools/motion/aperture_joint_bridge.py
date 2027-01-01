"""Explicit bounded free-reach joint-space bridge for the source aperture.
Preserves exact pregrip/open endpoints, original leaf attachment constraints,
actual body root/non-arm pose, all original hard limits. Conservative
continuous numeric interpolant capsule clearance, no actual collision/force
or visual authority. Prior ready-arm failure remains explicit.
"""
import copy,math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from motion import aperture_ready_arm as READY, coupled_aperture as C, aperture_stance as S,aperture_adapter as A,worker as W
from world import native_aperture as N,source_proof as SP
from finish import production_cels as PC,production_cel_worker as CW,layerplan as LP
from studio import role_output as RO
from character import skeleton as SK
from gates.convex_solid import segment_segment
KIND='aperture-joint-bridge-candidate';RULES=KIND+'-1';WORKER='motion/aperture_joint_bridge.py';PATH=KIND+'.json';AUTHOR='aperture-joint-bridge-authoring-1'
need=PC.need;wait=PC.wait;EPS=1e-7;MARGIN=.001
def declaration(i):
    need(PC.AD.ident(i),'exact joint bridge candidate id');return dict(id=i,kind=KIND,path=PATH)
def angle_rad(a,b):return float(np.linalg.norm(Rotation.from_matrix(SK.from_quaternion(a).T@SK.from_quaternion(b)).as_rotvec()))
def arm_joints(side):
    return {side+'shoulder',side+'elbow',side+'wrist',*[side+f+str(n) for f in SK.FINGERS for n in (1,2,3)]}
def movements(j,q):
    a,off=SK.movements(j,SK.from_quaternion(q));need(off<=1e-4,'actual base/endpoint joint unsupported');return a
def displacement_bounds(sk,a,b,p):
    """Conservative Hausdorff bound for capsule segment endpoints over
    shortest-quaternion local interpolation and linear root translation.
    Triangle inequality over rigid ancestor rotations; no inferred soft tissue.
    At each half interval, distance from nearest checked endpoint <= D/2.
    """
    f=p['frame'];length=max(float(np.linalg.norm(p['a'])),float(np.linalg.norm(p['b'])))
    d=float(np.linalg.norm(np.asarray(a['root']['p'])-np.asarray(b['root']['p'])))
    while f!='pelvis':
        d+=angle_rad(a['local'][f],b['local'][f])*length
        length+=float(np.linalg.norm(sk.offset[f]));f=SK.PARENT[f]
    d+=angle_rad(a['root']['q'],b['root']['q'])*length
    return d
def solid_motion_bound(a,b):
    # Same finite vertex topology, corresponding face point ordering.
    # For a rigid transform with shortest rotation <=180°, arc length
    # <= pi/2 times chord length; translations need a separate bound.
    # Use differences of centroids to separate translation and rotation.
    va=np.asarray([x for f in a.faces for x in f.points]);vb=np.asarray([x for f in b.faces for x in f.points])
    need(va.shape==vb.shape and np.isfinite(va).all() and np.isfinite(vb).all(),'foreign interval solid geometry')
    ca,cb=va.mean(0),vb.mean(0)
    return float(np.linalg.norm(ca-cb)+math.pi/2*np.max(np.linalg.norm((va-ca)-(vb-cb),axis=1)))
def midpoint_rotation(a,b):
    a=np.asarray(a);b=np.asarray(b)
    return a@Rotation.from_rotvec(.5*Rotation.from_matrix(a.T@b).as_rotvec()).as_matrix()
def midpoint_row(sk,a,b):
    need(set(a['local'])==set(b['local']),'foreign interpolant native joint roster')
    q=dict(root=dict(p=(.5*(np.asarray(a['root']['p'])+np.asarray(b['root']['p']))).tolist(),q=SK.to_quaternion(midpoint_rotation(SK.from_quaternion(a['root']['q']),SK.from_quaternion(b['root']['q'])))),
           local={j:SK.to_quaternion(midpoint_rotation(SK.from_quaternion(a['local'][j]),SK.from_quaternion(b['local'][j]))) for j in a['local']})
    J=sk.fk_local(q['root'],q['local']);q['joints']={j:p.tolist() for j,p in J.items()};return q
def midpoint_solids(A0,B0):
    b=dict(B0);need(set(dict(A0))==set(b),'wrong finite solid interpolation roles');out=[]
    for sid,a in A0:
        z=b[sid];need([f.id for f in a.faces]==[f.id for f in z.faces],'wrong finite solid face order')
        va=np.asarray([p for f in a.faces for p in f.points]);vb=np.asarray([p for f in z.faces for p in f.points])
        need(va.shape==vb.shape,'wrong finite solid vertex roster')
        ca,cb=va.mean(0),vb.mean(0);u,_,v=np.linalg.svd((va-ca).T@(vb-cb));rot=v.T@u.T
        if np.linalg.det(rot)<0:v[-1]*=-1;rot=v.T@u.T
        need(np.max(abs((va-ca)@rot.T-(vb-cb)))<=1e-6,'not a rigid finite solid interpolation')
        H=midpoint_rotation(np.eye(3),rot);p=(ca+cb)/2-H@ca
        out.append((sid,C.solid([(f.id,f.points) for f in a.faces],H,p)))
    return out
class Bridge:
    def __init__(self,a):
        need(a.get('policy')=='QUINTIC_JOINT_SPACE_FREE_APPROACH_WITHDRAW_ONLY' and all(N.A.finite(a[k]) and a[k]>0 for k in ('max_joint_speed_deg_s','max_joint_accel_deg_s2')),'missing explicit bounded bridge policy')
        self.a=a;self.checked=0;self.subdivisions=0;self.max_subdivision_depth=0;self.min_clearance=None;self.first_bound_failure=None;self.latest_fraction=None
    def evidence(self):
        return dict(continuous_native_intervals_checked=self.checked,subdivisions=self.subdivisions,max_subdivision_depth=self.max_subdivision_depth,first_conservative_bound_failure=self.first_bound_failure,latest_fraction=self.latest_fraction)
    def pose(self,sk,base,side,endpoint,u):
        need(N.A.finite(u) and 0<=u<=1,'invalid exact C2 bridge fraction')
        q=dict(root=copy.deepcopy(base['root']),local=copy.deepcopy(base['local']))
        for j in arm_joints(side):
            x,y=movements(j,base['local'][j]),movements(j,endpoint['local'][j]);need(set(x)==set(y),'foreign joint movement roster')
            z={k:(1-u)*x[k]+u*y[k] for k in x}
            for k,v in z.items():
                L=SK.limit(j,k);need(L.kind=='none' and abs(v)<1e-6 or L.kind!='none' and L.hard_lo<=v<=L.hard_hi,'C2 bridge would exceed unchanged hard rig limit '+j)
            q['local'][j]=SK.to_quaternion(SK.turn(j,z))
        J,F=sk.fk_local(q['root'],q['local'],frames=True);q['joints']={k:v.tolist() for k,v in J.items()};return q,J,F
    def _parts(self,sk,row):
        J,F=C.V.exact_row(sk,row);out={}
        for p in LP.parts_of('actor',sk.data):
            g=sk.parts[p['name']];R=F[g['frame']];o=J[g['frame']];a,b=[o+R@np.asarray(g[e]) for e in ('a','b')]
            out[p['name']]=(p,g,a,b,float(g['radius']))
        return out
    def _bound_pair(self,sk,side,a,b,solids_a,solids_b,floor):
        A=self._parts(sk,a);B=self._parts(sk,b);need(set(A)==set(B),'foreign native body part coverage')
        Sa=dict(solids_a);Sb=dict(solids_b);need(set(Sa)==set(Sb),'foreign interval finite solid')
        D={n:displacement_bounds(sk,a,b,v[1])/2 for n,v in A.items()}
        S0={n:solid_motion_bound(s,Sb[n])/2 for n,s in Sa.items()}
        moved=arm_joints(side)|{side+'hand'};mins=[]
        for n,(part,g,x,y,r) in A.items():
            _,_,X,Y,_=B[n];D0=D[n];lo=np.minimum(np.minimum(x,y),np.minimum(X,Y))-r-D0;hi=np.maximum(np.maximum(x,y),np.maximum(X,Y))+r+D0
            if g['frame'] in moved:
                wait(min(x[1],y[1],X[1],Y[1])-r-D0>=floor-MARGIN,'continuous numeric arm floor clearance unproved '+n)
            for sid,s in Sa.items():
                other=Sb[sid];pad=S0[sid]
                if N.separates(lo,hi,np.minimum(s.lo,other.lo)-pad,np.maximum(s.hi,other.hi)+pad):continue
                gap=min(s.segment_distance(x,y),other.segment_distance(X,Y))-r+MARGIN
                # Intended hand contact may make proof impossible; no
                # permission to silently waive continuous clearance.
                wait(gap>=D0+pad,'continuous numeric capsule/solid clearance unproved '+n+'/'+sid+f' ({gap-D0-pad:.6f} m margin)')
                mins.append(gap-D0-pad)
            if g['frame'] not in moved:continue
            for k,(q,h,c,d,z) in A.items():
                if h['frame'] in moved or set(part['bone'])&set(q['bone']):continue
                _,_,C0,D1,_=B[k];delta=D[k]
                if N.separates(lo,hi,np.minimum(np.minimum(c,d),np.minimum(C0,D1))-z-delta,np.maximum(np.maximum(c,d),np.maximum(C0,D1))+z+delta):continue
                gap=min(segment_segment(x,y,c,d),segment_segment(X,Y,C0,D1))-r-z+MARGIN
                wait(gap>=D0+delta,'continuous numeric arm/body clearance unproved '+n+'/'+k+f' ({gap-D0-delta:.6f} m margin)')
                mins.append(gap-D0-delta)
        if mins:self.min_clearance=min(mins) if self.min_clearance is None else min(self.min_clearance,*mins)
    def verify_pair(self,sk,side,a,b,solids_a,solids_b,floor,i,j):
        need(j==i+1,'nonadjacent native bridge interval')
        def prove(x,y,A0,B0,depth,lo,hi):
            try:self._bound_pair(sk,side,x,y,A0,B0,floor);return
            except PC.Hold as e:
                # Conservative bound uncertainty, not physical permission:
                # subdivide same interpolation, never alter authored path.
                if self.first_bound_failure is None:self.first_bound_failure=dict(i=i,j=j,why=str(e))
                wait(depth<4,'continuous numerical clearance remains unproved after 16 bounded subdivisions: '+str(e))
            self.subdivisions+=1;self.max_subdivision_depth=max(self.max_subdivision_depth,depth+1)
            mid=midpoint_row(sk,x,y);ma=midpoint_solids(A0,B0)
            J,F=C.V.exact_row(sk,mid);self.latest_fraction=dict(i=i,j=j,fraction=(lo+hi)/2)
            C.collision(sk,J,F,ma);C.arm_floor_and_self(sk,side,J,F,floor)
            u=(lo+hi)/2;prove(x,mid,A0,ma,depth+1,lo,u);prove(mid,y,ma,B0,depth+1,u,hi)
        prove(a,b,solids_a,solids_b,0,0.,1.);self.checked+=1
    def rates(self,sk,side,rows):
        hz=float(C.ST_HZ());speed=acc=0.
        for j in arm_joints(side):
            angles=[movements(j,q['row']['local'][j]) for q in rows]
            for k in angles[0]:
                v=np.asarray([a[k] for a in angles]);speed=max(speed,float(np.max(abs(np.diff(v))))*hz);acc=max(acc,float(np.max(abs(np.diff(v,n=2))))*hz**2)
        wait(speed<=self.a['max_joint_speed_deg_s'] and acc<=self.a['max_joint_accel_deg_s2'],'actual native joint speed/acceleration exceeds explicit bridge envelope')
        return dict(bridge_policy=self.a['policy'],continuous_numeric_intervals_checked=self.checked,continuous_subdivisions=self.subdivisions,max_subdivision_depth=self.max_subdivision_depth,minimum_conservative_clearance_m=self.min_clearance,peak_joint_speed_deg_s=speed,peak_joint_accel_deg_s2=acc,actual_continuous_collision_verified=False)
def author_scope(prior,priorpin,ready_author,bridge):
    need(type(bridge) is dict and set(bridge)=={'format','authority','prior_ready','policy','source_ref','max_joint_speed_deg_s','max_joint_accel_deg_s2'} and bridge['format']==AUTHOR and bridge['authority']=='AUTHOR_BOUNDED_FREE_REACH_PATH_CANDIDATE' and bridge['prior_ready']==priorpin,'foreign exact source bridge author')
    need(priorpin['kind']==READY.KIND and priorpin['sha256']==W.sha(W.canon(prior)+b'\n') and prior['status']=='HOLD_ACTUAL_COUPLED_PATH' and prior['chosen_offset'] in ready_author['joint_offsets_deg'],'actual prior safe-ready candidate and coupled failure required')
    wait(isinstance(bridge['source_ref'],str) and len(bridge['source_ref'].strip())>=12,'explicit free-reach numerical path source reference missing')
    return Bridge(bridge)
def run(src,reading,plan,layout,scope,state,statepin,handle_author,stance,prior_stance,stancepin,ready_author,prior_ready,readypin,author,paths,*,waypoint_option=None):
    policy=author_scope(prior_ready,readypin,ready_author,author);READY.author_scope(src,reading,plan,prior_stance,stancepin,stance,handle_author['handles'][0],ready_author)
    L,q,st,sp,h=S.prospective(plan,layout,scope,state,handle_author,stance,prior_stance['chosen'])
    original,partial,_=A.body_stage(plan,L,st,sp);actor=ready_author['actor'];side=ready_author['side'];key=partial['people'][0]['skeleton']
    need(len(partial['people'])==len(partial['things'])==len(partial['surfaces'])==1 and set(paths)=={key},'unsupported other actor/prop/set geometry')
    body,why=C.SOLVE.solve(partial,paths);wait(body is not None and not why,'actual unchanged native body solver refused '+str(why)[:200]);need(N.digest(body)==prior_ready['baseline_body_sha256'],'actual prior ready body baseline changed')
    sk=SK.Skeleton(W.exact_json(Path(paths[key]).read_bytes(),'actual rig'));need(body['skeletons'][actor]['sha256']==W.sha(Path(paths[key]).read_bytes()),'foreign ready body rig')
    rows=[x['actors'][actor] for x in body['samples']];r=q['mechanisms'][0];hd=h['handles'][0]
    life=C.event_contract(src,reading,plan,r,hd);handle=C.exact_handle(hd,r,original);trans=next(o['transforms'] for o in st['objects'] if o['id']==r['leaf_id'])
    # Independently replay actual full safe ready-arm baseline exactly.
    rr=READY.candidate_rows(sk,rows,prior_ready['chosen_offset'],side,r,handle,trans,range(len(rows)));ready=[rr[i] for i in range(len(rows))]
    need(N.digest(ready)==prior_ready['ready_arm_rows_sha256'],'prior actual ready-arm pose rows changed')
    result=dict(format=RULES,prior_ready=readypin,prior_failure=prior_ready['coupled_attempt']['faults'],prior_stance=stancepin,ready_arm_rows_sha256=N.digest(ready),authority='AUTHOR_BOUNDED_FREE_REACH_NUMERIC_CANDIDATE_ONLY',production_release=False,physical_force_approved=False,visual_verified=False,holds=['free reach joint-space candidate only; no source retiming, altered handle, body shift, actual pressure/force or visual proof','continuous clearance proof applies to conservative defined native shortest-quaternion interpolant only; not actual material/anatomy/physical motion; complete intra-hand material contact/force proof separate'])
    seed_solver=C.SOLVE.Solver(partial,paths);P0=seed_solver.people[actor];ap=hd['radius_m']*math.cos(math.pi/hd['sides']);seed,_=P0.closed(side,ap+C.SOLVE.GAP,hd['radius_m']+2*C.SOLVE.GAP)
    tracks=[]
    for event in life:
        a,b=event['approach_i'],event['close_i'];c,d=event['open_i'],event['withdraw_i']
        need(all(trans[i]==trans[a] for i in range(a,b+1)) and all(trans[i]==trans[c] for i in range(c,d+1)),'free reach bridge leaf not stationary outside exact source contact')
        bridge=Bridge(author)
        if waypoint_option is not None:
            from motion.aperture_waypoint import Waypoint
            bridge=Waypoint(author,waypoint_option)
        try:tracks.append(C.coupled_event(sk,ready,trans,hd,r,handle,event,seed,bridge=bridge))
        except (C.Held,PC.Hold) as e:return dict(result,status='HOLD_ACTUAL_BRIDGE_PATH',event_tracks=[],faults=[dict(event=getattr(e,'event',event['event']),i=getattr(e,'i',None),why=str(e),evidence=getattr(e,'evidence',None))])
    return dict(result,status='NUMERIC_COUPLED_BRIDGE_CANDIDATE',event_tracks=tracks,faults=[])

def derive(m,root,project,s,g):
    from gateset import Ctx
    from studio import native_gates as NG
    from motion import layout_approved as AAG
    live,c,rec=CW.selected_tree(m,root,project,s,g)
    need(len(s)==2 and [rec[i][1]['kind'] for i in s]==[READY.KIND,'data'] and rec[s[0]][1].get('draft') is True and rec[s[1]][1].get('draft') is False and all(rec[i][1]['kind']=='code' for i in g),'exact prior diagnostic ready-arm and original bridge author role')
    wait(live.source_ok(),'current source grant required');ri,bi=s;ra=rec[ri][1];cc=Ctx(root,project,rec[ri][0],m=live,id=ri);st=READY.stage_declared(cc,ra);rs=PC.selected(ra);rg=PC.guarded(ra);need(st['inputs']==rs,'foreign exact ready-arm source')
    ready=READY.derive(live,root,project,rs,rg);need(PC.same(ready,N.doc(rec,ri)),'prior ready-arm candidate differs from current exact replay')
    pi,ai=rs;prior=N.doc(rec,pi);pa=rec[pi][1];ps=PC.selected(pa);pg=PC.guarded(pa)
    ni,si,rdi,pli,li,hi,sti=ps[:7]
    nctx=Ctx(root,project,rec[ni][0],m=live,id=ni);state=N.rederive(live,nctx,PC.exact(live,nctx,ni),rec[ni][1],N.KIND);scope=N.doc(rec,state['authority']['id'])['scope']
    z=rec[bi][1];orig={x['id']:x for x in live.d['source']['scope']['inputs']}
    need(bi in orig and not PC.selected(z) and not PC.guarded(z) and all(orig[bi][k]==z[k] for k in ('sha256','fp','version')),'bridge author must be original owner source-grant root')
    src,r,p,l,hd,stance,rd,b=[N.doc(rec,i) for i in (si,rdi,pli,li,hi,sti,ai,bi)];L=NG.layout_data(c,l,p,rec[pli][0]);ci=[i for i in PC.selected(rec[li][1]) if rec[i][1]['kind']==AAG.CONSTRAINT]
    wait(len(ci)==1,'approved actor rig source binding missing');mapping=N.doc(rec,ci[0])['actors'];by={rec[i][1]['sha256']:i for i in ps[7:]}
    need(set(by)=={v['skeleton_sha256'] for v in mapping.values()} and len(by)==len(ps)-7,'foreign exact source rig roster');paths={v['skeleton']:str(rec[by[v['skeleton_sha256']]][0]) for v in mapping.values()}
    d=run(src,r,p,L,scope,state,PC.pin(rec[ni][1]),hd,stance,prior,PC.pin(pa),rd,ready,PC.pin(ra),b,paths)
    now,_,fresh=CW.selected_tree(live,root,project,s,g);need(fresh==rec and now.source_ok() and now.d['source']==live.d['source'],'joint bridge source changed')
    PC.approved(c,now,[*ps,*pg,ai,bi,*g])
    return dict(d,selected=[PC.pin(rec[i][1]) for i in s])
def stage_declared(c,a):
    h=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(h)==1 and h[0].get('diagnostic') is True and h[0].get('run')==['{py}',WORKER,KIND] and h[0].get('makes')==[declaration(a['id'])],'exact diagnostic joint bridge declaration')
    return h[0]
def stage_metadata(m,root,project,s,g,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'wrong joint bridge mode')
    if code_only:
        need(output is None,'code-only cannot stage bridge candidate');return dict(format=RULES,mode=KIND,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact bridge output')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g);st=stage_declared(c,declared);need(st['inputs']==s,'wrong selected source')
    d=derive(live,root,project,s,g);raw=W.canon(d)+b'\n';W.atomic_output(p,{PATH:raw});f=p/PATH
    try:
        now,_,fresh=CW.selected_tree(live,root,project,s,g);need(fresh==rec and now.source_ok() and now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'joint bridge source/candidate changed')
        rs=PC.selected(rec[s[0]][1]);pa=rec[rs[0]][1];PC.approved(c,now,[*PC.selected(pa),*PC.guarded(pa),rs[1],s[1],*g])
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_release=False)
def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='bounded source free reach and continuous numerical clearance; force/visual actual proof separate',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='exact prior ready-arm source/geometry and original authored bridge, actual articulated solver',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,rec,a,p=SP.assert_live(c);need(a['kind']==KIND and a.get('draft') is True,'only diagnostic bridge candidate')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong exact selected source')
        d=derive(m,c.root,c.project,s,g);need(PC.same(d,N.doc(rec,c.id)),'joint bridge differs from independent replay');SP.unchanged(c,m,rec)
        if d['status']!='NUMERIC_COUPLED_BRIDGE_CANDIDATE':return [line('APERTURE-JOINT-BRIDGE-01','NEEDS REVIEW',d['faults']),line('APERTURE-JOINT-BRIDGE-02','NEEDS REVIEW','actual coupled reach/force/visual not established')]
        return [line('APERTURE-JOINT-BRIDGE-01','PASS','exact bounded numerical source-coupled bridge, continuous model clearance'),line('APERTURE-JOINT-BRIDGE-02','NEEDS REVIEW','actual physical collision, material force and visual/source pose approval separately held')]
    except PC.Hold as e:return [line('APERTURE-JOINT-BRIDGE-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('APERTURE-JOINT-BRIDGE-01','FAIL',e)]
REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[KIND,READY.KIND,'data'],unit='artifact',tolerance='exact source lifecycle, unchanged anatomical limits and conservative continuous capsule interpolant bounds',tolerance_source='actual source-ready geometry and independent authored free approach path',department='motion',severity='blocking',checker=WORKER+':gate',controls=['aperture_joint_bridge:test_exact_source_bridge_scope','aperture_joint_bridge:test_rotation_bound','aperture_joint_bridge:test_actual_coupled_joint_bridge'],faults=['aperture_joint_bridge:test_exact_source_bridge_scope','aperture_joint_bridge:test_actual_coupled_joint_bridge']) for i,p in [('APERTURE-JOINT-BRIDGE-01','bounded joint-space source approach feasibility'),('APERTURE-JOINT-BRIDGE-02','actual physical/visual source approval held')]]
