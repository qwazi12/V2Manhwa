"""Actual numerical articulated hand following a source-bound hinged handle.
No source force, physical grip capacity, visual or canonical motion approval.
An infeasible acquisition, release, pose or observed numerical overlap is
explicitly held; never repair by changing hand, actor, source timing or hinge.
"""
import copy,math
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from motion import aperture_adapter as A,hand_transition as HT,prop_grasp as PG,vertical_pose as V,solve as SOLVE,worker as W
from world import native_aperture as N,source_proof as SP
from plan.prop_semantics import hand_evidence
from finish import production_cels as PC
from gates import motion_camera as CAM
from character import skeleton as SK
from grey3d.motion3_clock import MotionClock
RULES='coupled-aperture-1';AUTHOR='aperture-handle-authoring-1'
need=PC.need;wait=PC.wait;EPS=1e-7
class Held(ValueError):
    def __init__(self,why,*,event=None,i=None,evidence=None):super().__init__(why);self.event=event;self.i=i;self.evidence=evidence

def prism(n,r,h):
    need(type(n) is int and 4<=n<=12 and all(N.A.finite(x) and x>0 for x in (r,h)),'finite authored handle prism required')
    at=lambda j,y:[r*math.cos(2*math.pi*(j+.5)/n),y,r*math.sin(2*math.pi*(j+.5)/n)]
    return [(f'side{j}',[at(j-1,0),at(j-1,h),at(j,h),at(j,0)]) for j in range(n)]+[('top',[at(j,h) for j in range(n)][::-1]),('base',[at(j,0) for j in range(n)])]
def material_faces(faces,R,p):return PG.transformed_faces(faces,R,p)
def solid(faces,R,p):return PG.Solid(material_faces(faces,R,p))
def exact_handle(d,scope,stage):
    keys={'target','source_ref','material','leaf_mount_face','base_leaf_m','q_leaf','sides','radius_m','height_m','palm_face','band_m','approach_clearance_m','events','max_wrist_speed_mps','max_wrist_accel_mps2'}
    need(type(d) is dict and set(d)==keys and d['target']==scope['target'],'foreign exact handle authoring')
    wait(isinstance(d['source_ref'],str) and len(d['source_ref'].strip())>=12 and d['material']==scope['material'],'missing exact handle material/source reference')
    r=d['radius_m'];h=d['height_m'];faces=prism(d['sides'],r,h);H=CAM.rot(d['q_leaf']);p=N.A.vec(d['base_leaf_m'])
    boxfaces=N.box_faces(scope['leaf_min_local_m'],scope['leaf_max_local_m']);j=d['leaf_mount_face'];need(type(j) is int and 0<=j<len(boxfaces),'wrong exact leaf mount face')
    face=PG.Face('mount',boxfaces[j]);need(np.linalg.norm(H[:,1]-face.n)<=EPS,'handle shaft does not face out of actual leaf')
    base=np.asarray(faces[-1][1])@H.T+p;need(np.max(abs(face.height(base)))<=EPS and all(face.inside(x)>=-EPS for x in base),'handle base not wholly on exact finite leaf mount face')
    vs=np.asarray([x for _,f in faces for x in f])@H.T+p
    low,high=N.swept_bounds(vs,np.asarray(scope['hinge_pivot_local_m']),np.asarray(scope['hinge_axis_local']),scope['open_angle_deg'])
    for b in scope['housing_boxes_local_m']:
        wait(N.separates(low,high,np.asarray(b['min_m']),np.asarray(b['max_m'])),'whole-angle mounted handle/housing swept clearance unavailable')
    # Use same support plane as exact housing root; other actual obstacles
    # checked at every native sample in candidate. No unseen mount hardware.
    wait(low[1]>=-EPS,'mounted handle sweep crosses source support')
    need(type(d['palm_face']) is int and 0<=d['palm_face']<d['sides'] and N.A.finite(d['band_m']) and 0<d['band_m']<h,'foreign/infeasible authored grip face/band')
    need(N.A.finite(d['approach_clearance_m']) and .005<=d['approach_clearance_m']<=.25,'missing finite approach clearance')
    need(all(N.A.finite(d[k]) and d[k]>0 for k in ('max_wrist_speed_mps','max_wrist_accel_mps2')),'missing explicit wrist speed/acceleration envelope')
    return faces,H,p
def event_contract(src,reading,plan,scope,d):
    by={e['id']:e for e in reading['events']};ac={a['event']:a for a in plan['actions'] if a['role']=='told'}
    A0={a['id']:a for a in plan['actions']};E=d['events'];need(type(E) is list and len(E)==len(scope['events']),'missing exact hinge source grasp lifecycle')
    per=N.A.exact_index(N.A.rational(ST_HZ())/N.A.rational(plan['timing']['hz']),'native hinge source clock')
    out=[];prior=-1
    for r,x in zip(scope['events'],E):
        need(type(x) is dict and set(x)=={'event','actor','side','side_evidence','approach_i','close_i','acquire_i','release_i','open_i','withdraw_i'} and x['event']==r['event'] and x['actor']==r['actor'],'foreign source hinge event or actor')
        e=by[x['event']];a=ac[x['event']];side=x['side'];hand=hand_evidence(src,reading,e)
        wait(side in ('L','R') and hand is not None and hand['hand']=={'L':'left','R':'right'}[side] and x['side_evidence']==hand,'source does not establish exact independent hand side')
        need(a['target']==d['target'] and a['actor']==x['actor'] and a['verb'] in ('open','close'),'foreign source aperture action')
        reach=[A0[q['to']] for q in a['relations'] if q['type']=='after' and q['to'] in A0 and A0[q['to']]['verb']=='reach' and A0[q['to']]['target']==d['target'] and A0[q['to']]['actor']==x['actor']]
        wait(len(reach)==1,'exact source connecting/told reach not established')
        lo,hi=[z*per for z in plan['timing']['actions'][reach[0]['id']]['f']];_,end=[z*per for z in plan['timing']['actions'][a['id']]['f']]
        ap,cl,aq,rel,op,wd=[x[z] for z in ('approach_i','close_i','acquire_i','release_i','open_i','withdraw_i')]
        need(all(type(z) is int for z in (ap,cl,aq,rel,op,wd)) and prior<ap and lo<=ap<cl<aq==r['i'][0] and aq<=hi and rel==r['i'][1] and rel<op<wd<=end and min(cl-ap,aq-cl,op-rel,wd-op)>=24,'source window cannot support complete reach/close/hold/open/withdraw lifecycle without retiming')
        prior=wd;out.append(dict(x,source_action=a['id'],reach_action=reach[0]['id']))
    return out
def ST_HZ():return A.ST.HZ
def grip_fit(sk,side,d,faces,seed):
    n=d['sides'];face=2*math.pi*d['palm_face']/n;nf=np.array([math.cos(face),0,math.sin(face)]);up=np.array([0.,1.,0.]);sg=SK.sign_of(side)
    At=np.stack([nf,up,np.cross(nf,up)],1);Bh=np.array([[sg,0,0],[0,0,1.],[0,-sg,0.]]).T
    Rf=Bh@At.T;ap=d['radius_m']*math.cos(math.pi/n);cp=np.asarray(sk.patches[side+'palm']['center']);p0=cp-Rf@(nf*(ap+SOLVE.GAP)+up*d['band_m'])
    shape,(Rf,p),fit=PG.fit_initial(sk,side,faces,Rf,p0,seed,f'side{d["palm_face"]}')
    HT.validate(side,shape);return shape,Rf,p,fit,nf
def ease(t):return t**3*(10-15*t+6*t*t)
def rotation_mix(A0,B,u):
    return A0@Rotation.from_rotvec(Rotation.from_matrix(A0.T@B).as_rotvec()*u).as_matrix()
def pose_target(sk,base,side,target,R,bend,fingers):
    pose=V.angles(sk,base);pose.update(fingers);pose,J,F=V.solve_hand(sk,pose,side,target,R,bend)
    # Preserve root and other local rows exactly, not an angle reconstruction
    # drift of lower-body/contact or another actor.
    local=copy.deepcopy(base['local']);_,new=sk.to_local(pose)
    moved={side+'shoulder',side+'elbow',side+'wrist',*fingers}
    for j in moved:local[j]=new[j]
    J,F=sk.fk_local(base['root'],local,frames=True);q=dict(root=copy.deepcopy(base['root']),local=local,joints={k:v.tolist() for k,v in J.items()})
    need(np.linalg.norm(J[side+'wrist']-target)<=2e-5 and np.linalg.norm(F[side+'wrist']-R)<=1e-4,'actual solved wrist target lost')
    return q,J,F
def contacts(sk,side,J,F,handle,fit):
    palm=sk.patch(side+'palm',J,F);by={f.id:f for f in handle.faces}
    def check(p,f):
        return not handle.patch_depth(np.asarray(p['points']),.001) and p['normal']@f.n<-.25 and PG.contact_share(np.asarray(p['points']),f)>=.2 and -.001<=f.height(p['center'])<=.006
    primary=by[fit['palm_face']];wait(check(palm,primary),'actual palm lost finite handle patch')
    hit={}
    for digit,f in fit['faces'].items():
        patch=sk.patch(side+digit+'_pad',J,F);wait(check(patch,by[f]),'actual digit lost acquired finite handle patch '+digit);hit[digit]=f
    wait('thumb' in hit and sum(by[f].n@by[hit['thumb']].n<-.25 for k,f in hit.items() if k!='thumb')>=2,'actual opposing thumb/two digital contacts missing')
    return dict(palm=primary.id,digits=hit,pressure='unmeasured')
def collision(sk,J,F,solids):
    for name,p in sk.parts.items():
        f=F[p['frame']];o=J[p['frame']];a,b=[o+f@np.asarray(p[k]) for k in ('a','b')];r=float(p['radius'])
        lo=np.minimum(a,b)-r;hi=np.maximum(a,b)+r
        for sid,s in solids:
            if N.separates(lo,hi,s.lo,s.hi):continue
            wait(not s.capsule_hits(a,b,r,.001),'actual native capsule intersects '+sid+'/'+name)
    # All hand patches, not only the grasped named skin points.
    for name in sk.patches:
        if not any(name.endswith(x) for x in ('palm','_pad')):continue
        p=sk.patch(name,J,F);pts=np.asarray(p['points'])
        for sid,s in solids:
            if N.separates(pts.min(0),pts.max(0),s.lo,s.hi):continue
            wait(not s.patch_depth(pts,.001),'actual native hand patch penetrates '+sid+'/'+name)
def arm_floor_and_self(sk,side,J,F,floor_y):
    from finish import layerplan as LP
    from gates.convex_solid import segment_segment
    rows=LP.parts_of('actor',sk.data);moving={side+'shoulder',side+'elbow',side+'wrist'}|{j for j in SK.JOINTS if j.startswith(side) and any(f in j for f in SK.FINGERS)}|{side+'hand'}
    P={}
    for p in rows:
        d=sk.parts[p['name']];o=J[d['frame']];R=F[d['frame']];a,b=[o+R@np.asarray(d[k]) for k in ('a','b')];P[p['name']]=(p,a,b,float(d['radius']),d['frame'] in moving)
    for n,(p,a,b,r,m) in P.items():
        if not m:continue
        wait(min(a[1],b[1])-r>=floor_y-.001,'actual changed arm capsule crosses support plane '+n)
        for m0,(q,x,y,z,m1) in P.items():
            if m1 or set(p['bone'])&set(q['bone']):continue
            if N.separates(np.minimum(a,b)-r,np.maximum(a,b)+r,np.minimum(x,y)-z,np.maximum(x,y)+z):continue
            distance=float(segment_segment(a,b,x,y));wait(distance>=r+z-.001,'possible actual arm/body capsule overlap '+n+'/'+m0+f' (capsule overlap {r+z-distance:.6f} m)')
def coupled_event(sk,rows,leaf_transforms,d,scope,handle,life,seed,*,bridge=None):
    """Actual finite hand pose trajectory. Raised Held carries exact event/tick.
    No output on any geometric refusal; no fabricated state or force."""
    side=life['side'];faces,H,p=handle
    try:shape,Rf,offset,fit,nf=grip_fit(sk,side,d,faces,seed)
    except (ValueError,PC.Hold) as e:raise Held('finite handle grasp infeasible: '+str(e),event=life['event'],i=life['acquire_i'])
    fit=dict(fit,palm_face=f'side{d["palm_face"]}')
    ap,cl,aq,rel,op,wd=[life[k] for k in ('approach_i','close_i','acquire_i','release_i','open_i','withdraw_i')]
    baseJ,baseF=V.exact_row(sk,rows[ap]);axis=baseJ[side+'wrist']-baseJ[side+'shoulder'];bend=baseJ[side+'elbow']-baseJ[side+'shoulder'];bend-=axis*(bend@axis)/(axis@axis)
    # Actual native rest bend may be close to straight, but never choose an
    # arbitrary mirror. Source rig's body-fixed anatomical elbow direction.
    if np.linalg.norm(bend)<1e-4:bend=baseF['chest']@np.array([.5*SK.sign_of(side),-.6,-.7])
    fixed=[]
    for j,z in enumerate(scope['housing_boxes_local_m']):
        f=[(str(i),q) for i,q in enumerate(N.box_faces(z['min_m'],z['max_m']))]
        fixed.append(('housing'+str(j),solid(f,np.eye(3),np.asarray(scope['world_root_m']))))
    leaf_faces=[(str(i),q) for i,q in enumerate(N.box_faces(scope['leaf_min_local_m'],scope['leaf_max_local_m']))]
    # Before tracing hundreds of native ticks, independently test the exact
    # material wrist poses at approach/hold/release boundaries. Infeasible
    # endpoints are a genuine source-layout/rig blocker; no interpolation
    # trick, clamp or changed handle can make them valid.
    endpoints=[];endpoint_rows={}
    for tick,phase,alpha,away in ((cl,'pregrip',0.,1.),(aq,'acquire',1.,0.),(rel,'release',1.,0.),(op,'open',0.,1.)):
        l=leaf_transforms[tick];LR=CAM.rot(l['q']);L0=np.asarray(l['p']);M=LR@H;c=L0+LR@p
        R=M@Rf.T;goal=c-R@offset+M@nf*d['approach_clearance_m']*away
        try:
            row,J,F=pose_target(sk,rows[tick],side,goal,R,bend,HT.blend(side,shape,alpha))
            endpoint_rows[tick]=row
            endpoints.append(dict(i=tick,phase=phase,wrist_m=goal.tolist(),status='NUMERIC_IK_ENDPOINT'))
        except (ValueError,PC.Hold) as e:
            raise Held('exact '+phase+' endpoint infeasible: '+str(e),event=life['event'],i=tick,evidence=dict(finite_handle_grip_fit=fit,prior_endpoints=endpoints,requested_wrist_m=goal.tolist(),requested_wrist_frame=R.tolist()))
    result=[];wrist=[];last=None
    for i in range(ap,wd+1):
        try:
            l=leaf_transforms[i];LR=CAM.rot(l['q']);L0=np.asarray(l['p']);M=LR@H;c=L0+LR@p
            wanted_R=M@Rf.T;target=c-wanted_R@offset;out=M@nf*d['approach_clearance_m']
            base=rows[i];J,F=V.exact_row(sk,base);bw=J[side+'wrist'];br=F[side+'wrist']
            if i<=cl:
                alpha=0.;u=ease((i-ap)/(cl-ap));goal=bw*(1-u)+(target+out)*u;R=rotation_mix(br,wanted_R,u)
            elif i<aq:
                alpha=ease((i-cl)/(aq-cl));goal=target+out*(1-alpha);R=wanted_R
            elif i<=rel:alpha=1.;goal=target;R=wanted_R
            elif i<op:
                alpha=1-ease((i-rel)/(op-rel));goal=target+out*(1-alpha);R=wanted_R
            else:
                alpha=0.;u=ease((i-op)/(wd-op));goal=(target+out)*(1-u)+bw*u;R=rotation_mix(wanted_R,br,u)
            if i in (ap,wd):
                q=base;J,F=V.exact_row(sk,q)
            elif bridge is not None and (i<=cl or i>=op):
                if hasattr(bridge,'phase_pose'):
                    q,J,F=bridge.phase_pose(sk,base,side,endpoint_rows[cl if i<=cl else op],i,life)
                elif i<=cl:q,J,F=bridge.pose(sk,base,side,endpoint_rows[cl],ease((i-ap)/(cl-ap)))
                else:q,J,F=bridge.pose(sk,base,side,endpoint_rows[op],1-ease((i-op)/(wd-op)))
            else:q,J,F=pose_target(sk,base,side,goal,R,bend,HT.blend(side,shape,alpha))
            # Preserve acquired anatomical elbow branch.
            ax=J[side+'wrist']-J[side+'shoulder'];bn=J[side+'elbow']-J[side+'shoulder'];bn-=ax*(bn@ax)/(ax@ax)
            wait(float(bn@bend)>0,'elbow changes anatomical bend side')
            hs=solid(faces,M,c);ls=solid(leaf_faces,LR,L0);solids=[*fixed,('leaf',ls),('handle',hs)]
            collision(sk,J,F,solids);arm_floor_and_self(sk,side,J,F,scope['world_root_m'][1])
            if bridge is not None and last is not None:
                bridge.verify_pair(sk,side,last[0],q,last[1],solids,scope['world_root_m'][1],i-1,i)
            last=(q,solids)
            contact=contacts(sk,side,J,F,hs,fit) if aq<=i<=rel else None
            if aq<=i<=rel:need(np.linalg.norm(J[side+'wrist']-target)<=2e-5 and np.linalg.norm(F[side+'wrist']-wanted_R)<=1e-4,'wrist lost exact leaf-local grasp')
            if i in (cl,op):need(np.linalg.norm(J[side+'wrist']-(target+out))<=2e-5 and np.linalg.norm(F[side+'wrist']-wanted_R)<=1e-4,'wrist lost independently solved pregrip/open endpoint')
            result.append(dict(i=i,row=q,closed_fraction=alpha,contact=contact));wrist.append(J[side+'wrist'])
        except (ValueError,PC.Hold) as e:raise Held(str(e),event=life['event'],i=i,evidence=bridge.evidence() if bridge is not None else None)
    w=np.asarray(wrist);hz=float(ST_HZ());speed=float(np.linalg.norm(np.diff(w,axis=0),axis=1).max()*hz);acc=float(np.linalg.norm(np.diff(w,n=2,axis=0),axis=1).max()*hz**2)
    if speed>d['max_wrist_speed_mps']+EPS or acc>d['max_wrist_accel_mps2']+EPS:raise Held('actual wrist speed/acceleration exceeds authored envelope',event=life['event'])
    extra=bridge.rates(sk,side,result) if bridge is not None else {}
    return dict(event=life['event'],actor=life['actor'],side=side,lifecycle=life,rows=result,fit=fit,peak_wrist_speed_mps=speed,peak_wrist_accel_mps2=acc,physical_force_approved=False,visual_verified=False,**extra)

def run(src,reading,plan,layout,scope,state,statepin,author,paths):
    """Full coupled numerical diagnostic attempt. Returns exact HOLD reason
    if the supported family/kinematic geometry is not feasible."""
    need(type(author) is dict and set(author)=={'format','authority','state','handles'} and author['format']==AUTHOR and author['authority']=='AUTHOR_HANDLE_GEOMETRY_CANDIDATE' and author['state']==statepin,'foreign authored exact handle state')
    exact=N.native_state(scope);need(all(state[k]==v for k,v in exact.items()),'native source aperture state differs from independently rebuilt geometry')
    original,partial,holds=A.body_stage(plan,layout,state,statepin)
    targets={r['target'] for r in scope['mechanisms']};d={r['target']:r for r in author['handles']};need(len(d)==len(author['handles']) and set(d)==targets,'incomplete exact handle target roster')
    # Explicit bounded first supported family: one independent actor/hinge,
    # known set support only. Multi-actor/other props need coupled collision.
    wait(len(partial['people'])==len(targets)==len(partial['things'])==1 and len(partial['surfaces'])==1,'other actor/prop/set geometry collision family not supported')
    actor=partial['people'][0]['id'];key=partial['people'][0]['skeleton'];need(set(paths)=={key},'foreign exact actor rig path')
    sk=SK.Skeleton(W.exact_json(Path(paths[key]).read_bytes(),'actor skeleton'))
    body,why=SOLVE.solve(partial,paths);wait(body is not None and not why,'actual native supported body motion refused: '+str(why)[:200])
    need(body['skeletons'][actor]['sha256']==W.sha(Path(paths[key]).read_bytes()),'actual body solve uses wrong rig bytes')
    seed_solver=SOLVE.Solver(partial,paths);P0=seed_solver.people[actor]
    supports=[];events=[];held=[]
    for r in scope['mechanisms']:
        hd=d[r['target']]
        try:
            handle=exact_handle(hd,r,original);lifes=event_contract(src,reading,plan,r,hd)
            need(all(x['actor']==actor for x in lifes),'foreign source coupled actor')
            tr=next(o['transforms'] for o in state['objects'] if o['id']==r['leaf_id'])
            rows=[q['actors'][actor] for q in body['samples']];outputs=[]
            for life in lifes:
                n=hd['sides'];ap=hd['radius_m']*math.cos(math.pi/n)
                seed,_=P0.closed(life['side'],ap+SOLVE.GAP,hd['radius_m']+2*SOLVE.GAP)
                out=coupled_event(sk,rows,tr,hd,r,handle,life,seed);outputs.append(out)
            # Check all untouched source ticks against the actual posed
            # finite handle, leaf and housing too. A grip-only interval cannot
            # certify the rest of the native world candidate.
            covered={z['i'] for o in outputs for z in o['rows']}
            faces,H,p0=handle;lf=[(str(i),q) for i,q in enumerate(N.box_faces(r['leaf_min_local_m'],r['leaf_max_local_m']))]
            fixed=[('housing'+str(j),solid([(str(i),v) for i,v in enumerate(N.box_faces(z['min_m'],z['max_m']))],np.eye(3),np.asarray(r['world_root_m']))) for j,z in enumerate(r['housing_boxes_local_m'])]
            for i,row in enumerate(rows):
                if i in covered:continue
                LR=CAM.rot(tr[i]['q']);L0=np.asarray(tr[i]['p']);J,F=V.exact_row(sk,row)
                try:collision(sk,J,F,[*fixed,('leaf',solid(lf,LR,L0)),('handle',solid(faces,LR@H,L0+LR@p0))])
                except (ValueError,PC.Hold) as exc:raise Held('untouched native body sample: '+str(exc),i=i)
            events.extend(outputs);supports.append(dict(target=r['target'],handle_material=hd['material'],handle_source_ref=hd['source_ref'],handle_faces_local=handle[0],leaf_mount_face=hd['leaf_mount_face'],base_leaf_m=hd['base_leaf_m'],q_leaf=hd['q_leaf']))
        except Held as e:held.append(dict(target=r['target'],event=e.event,i=e.i,status='HOLD',why=str(e),evidence=e.evidence))
        except (PC.Hold,ValueError) as e:held.append(dict(target=r['target'],event=None,i=None,status='HOLD',why=str(e)))
    # Even on numeric success, no native motion/force approval. Only actual
    # source-coupled arm samples and measured finite geometric contact.
    return dict(format=RULES,status='HOLD' if held else 'NUMERIC_COUPLED_HAND_CANDIDATE',source_sha256=src['sha256'],plan_sha256=plan['plan_sha256'],native_state=statepin,source_holds=holds,handle_geometry=supports,event_tracks=events if not held else [],faults=held,physical_force_approved=False,native_full_motion_approved=False,visual_verified=False,production_release=False,holds=['actual grip pressure/friction/hinge torque/support reaction and full-body angular dynamics not validated','continuous collision, actor material geometry, actual handle design/approval and visual source remain held','source closing/opening imagery and native production approval not inferred from numerical IK'])

# Ordinary diagnostic metadata route. The source-authorized geometry is
# replayed independently; handle author raw is still candidate-only.
KIND='coupled-aperture-candidate';WORKER='motion/coupled_aperture.py';PATH=KIND+'.json'
from finish import production_cel_worker as CW
from studio import role_output as RO
def declaration(i):
    need(PC.AD.ident(i),'exact coupled aperture candidate id');return dict(id=i,kind=KIND,path=PATH)
def derive(m,root,project,s,g):
    from gateset import Ctx
    from studio import native_gates as NG
    from motion import layout_approved as AAG
    live,c,rec=CW.selected_tree(m,root,project,s,g)
    need(len(s)>6 and [rec[i][1]['kind'] for i in s[:6]]==[N.KIND,'story-source','story-reading','plan-2','metric-layout','data'] and all(rec[i][1]['kind']=='skeleton' for i in s[6:]) and all(rec[i][1].get('draft') is False for i in s) and all(rec[i][1]['kind']=='code' for i in g),'exact state/source/reading/plan/layout/handle author and current rig roles')
    wait(live.source_ok(),'current owner source grant missing');PC.approved(c,live,[*s,*g])
    ni,si,ri,pi,li,ai=s[:6];cc=Ctx(root,project,rec[ni][0],m=live,id=ni);state=N.rederive(live,cc,PC.exact(live,cc,ni),rec[ni][1],N.KIND)
    need(all(state['roles'][k]==PC.pin(rec[i][1]) for k,i in [('source',si),('reading',ri),('plan',pi),('layout',li)]),'foreign exact source/layout role')
    authority=state['authority']['id'];need(state['authority']==PC.pin(rec[authority][1]),'stale native aperture authority')
    scope=N.doc(rec,authority)['scope']
    a=rec[ai][1];orig={x['id']:x for x in live.d['source']['scope']['inputs']}
    need(ai in orig and not PC.selected(a) and not PC.guarded(a) and all(orig[ai][k]==a[k] for k in ('sha256','fp','version')),'authored handle must be original selected source-grant root, never inferred producer result')
    src,r,p,l,auth=[N.doc(rec,i) for i in (si,ri,pi,li,ai)]
    L=NG.layout_data(c,l,p,rec[pi][0])
    ci=[i for i in PC.selected(rec[li][1]) if rec[i][1]['kind']==AAG.CONSTRAINT];wait(len(ci)==1,'actual approved adopted actor rig context required')
    mapping=N.doc(rec,ci[0])['actors'];by={rec[i][1]['sha256']:i for i in s[6:]}
    need(len(by)==len(s)-6 and set(by)=={x['skeleton_sha256'] for x in mapping.values()} and set(mapping)==set(L['people']) and set(s[6:])=={i for i in PC.selected(rec[li][1]) if rec[i][1]['kind']=='skeleton'},'foreign exact actor rig scope')
    paths={x['skeleton']:str(rec[by[x['skeleton_sha256']]][0]) for x in mapping.values()}
    d=run(src,r,p,L,scope,state,PC.pin(rec[ni][1]),auth,paths);CW.snapshot_same(live,c,rec,s,g)
    return dict(d,selected=[PC.pin(rec[i][1]) for i in s])
def stage_declared(c,a):
    h=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(h)==1 and h[0].get('diagnostic') is True and h[0].get('run')==['{py}',WORKER,KIND] and h[0].get('makes')==[declaration(a['id'])],'exact diagnostic coupled aperture stage')
    return h[0]
def stage_metadata(m,root,project,s,g,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'wrong coupled aperture mode')
    if code_only:
        need(output is None,'code-only cannot stage coupled motion metadata');return dict(format=RULES,mode=KIND,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact coupled motion candidate declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g);st=stage_declared(c,declared);need(st['inputs']==s,'wrong selected source')
    d=derive(live,root,project,s,g);raw=W.canon(d)+b'\n';CW.snapshot_same(live,c,rec,s,g);W.atomic_output(p,{PATH:raw});f=p/PATH
    try:
        now=CW.snapshot_same(live,c,rec,s,g);need(now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'current coupled aperture input changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_release=False)
def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='actual source-coupled numerical hand/contact candidate; physical and visual proof separate',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current reviewed leaf state, exact handle source, actual native solver/IK and finite contact geometry',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,rec,a,p=SP.assert_live(c);need(a['kind']==KIND and a.get('draft') is True,'diagnostic coupled candidate only')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong selected source')
        d=derive(m,c.root,c.project,s,g);need(PC.same(d,N.doc(rec,c.id)),'coupled aperture candidate differs from independent replay');SP.unchanged(c,m,rec)
        if d['status']=='HOLD':return [line('COUPLED-APERTURE-01','NEEDS REVIEW',d['faults']),line('COUPLED-APERTURE-02','NEEDS REVIEW','source coupled reach/grip not achieved; no production or physical/visual proof')]
        return [line('COUPLED-APERTURE-01','PASS','actual source-coupled numerical hand trajectory and finite acquired contacts only'),line('COUPLED-APERTURE-02','NEEDS REVIEW','actual grip force, support, continuous collision and visual proof not established')]
    except PC.Hold as e:return [line('COUPLED-APERTURE-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('COUPLED-APERTURE-01','FAIL',e)]
REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[KIND,N.KIND,'story-source','story-reading','plan-2','metric-layout','skeleton'],unit='artifact',tolerance='exact source lifecycle, real finite handle contact and articulated wrist constraints',tolerance_source='actual independent source and numeric body/handle geometry',department='motion',severity='blocking',checker=WORKER+':gate',controls=['coupled_aperture:test_source_handle_scope','coupled_aperture:test_two_actual_source_attempts','coupled_aperture:test_actual_leaf_relative_wrist_primitive'],faults=['coupled_aperture:test_source_handle_scope','coupled_aperture:test_two_actual_source_attempts']) for i,p in [('COUPLED-APERTURE-01','source coupled numerical aperture mechanism feasibility'),('COUPLED-APERTURE-02','actual force/body collision/visual and release separate HOLD')]]
