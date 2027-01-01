"""Bounded source-linked stance/handle-face numerical calibration candidate.

Search only explicitly authored finite stance samples, yaw bounds and named
handle faces, one posture for the whole source timeline. Never shift a hand
or body per frame to make contact. Exact physical limb limits and source
side/time unchanged. Prospective layout/state is always diagnostic, never
an approved revision of existing independent geometry authority.
"""
import copy,math
from pathlib import Path
import numpy as np
from motion import coupled_aperture as C,aperture_adapter as A,worker as W
from world import native_aperture as N,source_proof as SP,motion3_air as AIR
from finish import production_cels as PC,production_cel_worker as CW
from plan import approach
from studio import role_output as RO
from character import skeleton as SK
KIND='aperture-stance-candidate';RULES=KIND+'-1';WORKER='motion/aperture_stance.py';PATH=KIND+'.json';AUTHOR='aperture-stance-authoring-1'
need=PC.need;wait=PC.wait;MAX_TRIALS=1200
def declaration(i):
    need(PC.AD.ident(i),'exact aperture stance candidate id');return dict(id=i,kind=KIND,path=PATH)
def bound_author(src,reading,plan,layout,scope,hd,statepin,a):
    keys={'format','authority','state','actor','target','near_event','near_source','support_surface','source_ref','region_xz_m','positions_xz_m','facing_interval_deg','facings_deg','max_displacement_m','allowed_handle_faces'}
    need(type(a) is dict and set(a)==keys and a['format']==AUTHOR and a['authority']=='AUTHOR_BOUNDED_STANCE_GEOMETRY_CANDIDATE' and a['state']==statepin and a['target']==scope['target']==hd['target'],'foreign stance/handle author scope')
    e=[q for q in reading['events'] if q['id']==a['near_event']]
    wait(len(e)==1 and e[0]['actor']==a['actor'] and e[0]['target']==a['target'] and (e[0]['already'] or e[0]['verb']=='wait') and approach.proximity(e[0]) and e[0]['prov']==a['near_source'],'source lacks exact initial actor/target proximity evidence')
    need(plan['opening']['people'][a['actor']]['near']==a['target'],'foreign plan initial source proximity')
    wait(isinstance(a['source_ref'],str) and len(a['source_ref'].strip())>=12,'missing independent authored stance bounds provenance')
    l=layout['people'][a['actor']];need(l['surface']==a['support_surface'],'foreign exact finite actor support')
    region=a['region_xz_m'];need(type(region) is list and len(region)==4 and all(N.A.finite(x) for x in region) and region[0]<region[2] and region[1]<region[3],'invalid explicit finite stance area')
    positions=a['positions_xz_m'];need(type(positions) is list and positions and all(type(p) is list and len(p)==2 and all(N.A.finite(x) for x in p) for p in positions) and len({tuple(x) for x in positions})==len(positions),'missing/duplicate candidate positions')
    dis=a['max_displacement_m'];need(N.A.finite(dis) and 0<=dis<=3.,'missing bounded constant stance displacement')
    need(all(region[0]<=p[0]<=region[2] and region[1]<=p[1]<=region[3] and np.linalg.norm(np.array(p)-np.array(l['at']))<=dis+1e-9 for p in positions),'candidate stance outside exact authored bounds')
    interval=a['facing_interval_deg'];yaw=a['facings_deg'];need(type(interval) is list and len(interval)==2 and all(N.A.finite(x) for x in interval) and -180<=interval[0]<=interval[1]<=180 and type(yaw) is list and yaw and len(set(yaw))==len(yaw) and all(N.A.finite(x) and interval[0]<=x<=interval[1] for x in yaw),'candidate torso yaw outside exact authored range')
    faces=a['allowed_handle_faces'];need(type(faces) is list and faces and len(set(faces))==len(faces) and all(type(x) is int and 0<=x<hd['sides'] for x in faces),'foreign authored handle face choice')
    need(len(positions)*len(yaw)*len(faces)<=MAX_TRIALS,'bounded authored stance search budget exceeded')
    return l
def shifted_row(sk,row,original,position,yaw):
    """Constant candidate world stance; no per-frame IK root relocation."""
    Y=SK.root_matrix(yaw-original['facing']);p=np.array(row['root']['p']);anchor=np.array([*original['at'],0.])[[0,2,1]];dest=np.array([position[0],0.,position[1]])
    q=dict(root=dict(p=(dest+Y@(p-anchor)).tolist(),q=SK.to_quaternion(Y@SK.from_quaternion(row['root']['q']))),local=copy.deepcopy(row['local']))
    J=sk.fk_local(q['root'],q['local']);q['joints']={k:v.tolist() for k,v in J.items()};return q
def support_floor(stage,sid):
    s=N.A.idx(stage['surfaces'])[sid];o=N.A.idx(stage['objects'])[s['object']]
    return AIR.finite_floor(dict(surfaces=[s],objects=[dict(id=o['id'],static=o['static'],transforms=[dict(p=o['p'],q=o['q'])])]),sid)
def feet_supported(sk,J,F,floor):
    for side in 'LR':
        pts=sk.patch(side+'sole',J,F)['points']
        if any(abs(x[1]-floor[0])>.005 or AIR.boundary_distance(x,floor)<-1e-6 for x in pts):return False
    return True
def bend_for(sk,row,side):
    J,F=C.V.exact_row(sk,row);axis=J[side+'wrist']-J[side+'shoulder'];bend=J[side+'elbow']-J[side+'shoulder'];bend-=axis*(bend@axis)/(axis@axis)
    if np.linalg.norm(bend)<1e-4:bend=F['chest']@np.array([.5*SK.sign_of(side),-.6,-.7])
    return bend
def endpoint_rows(sk,rows,life,trans,hd,handle,fit,old,position,yaw,floor,scope):
    side=life['side'];faces,H,p=handle;shape,Rf,offset,contact,nf=fit
    base0=shifted_row(sk,rows[life['approach_i']],old,position,yaw);bend=bend_for(sk,base0,side)
    result=[];margin=float('inf')
    for i,phase,alpha,away in ((life['close_i'],'pregrip',0.,1.),(life['acquire_i'],'acquire',1.,0.),(life['release_i'],'release',1.,0.),(life['open_i'],'open',0.,1.)):
        tr=trans[i];LR=C.CAM.rot(tr['q']);L0=np.asarray(tr['p']);M=LR@H;c=L0+LR@p;R=M@Rf.T;goal=c-R@offset+M@nf*hd['approach_clearance_m']*away
        row=shifted_row(sk,rows[i],old,position,yaw);J,F=C.V.exact_row(sk,row)
        wait(feet_supported(sk,J,F,floor),'candidate fixed stance sole leaves exact finite support')
        upper=sk.length(side+'elbow')+sk.length(side+'wrist');lower=abs(sk.length(side+'elbow')-sk.length(side+'wrist'));dist=float(np.linalg.norm(goal-J[side+'shoulder']))
        wait(lower-1e-7<=dist<=upper+1e-7,'exact wrist distance outside real rig reach')
        margin=min(margin,upper-dist,dist-lower)
        try:q,X,U=C.pose_target(sk,row,side,goal,R,bend,C.HT.blend(side,shape,alpha))
        except ValueError as e:raise PC.Hold(phase+': '+str(e))
        # Check acquired palm and independent opposing digit patches.
        hs=C.solid(faces,M,c);lf=[(str(k),v) for k,v in enumerate(N.box_faces(scope['leaf_min_local_m'],scope['leaf_max_local_m']))];ls=C.solid(lf,LR,L0)
        fixed=[('housing'+str(j),C.solid([(str(k),v) for k,v in enumerate(N.box_faces(b['min_m'],b['max_m']))],np.eye(3),np.asarray(scope['world_root_m']))) for j,b in enumerate(scope['housing_boxes_local_m'])]
        C.collision(sk,X,U,[*fixed,('leaf',ls),('handle',hs)]);C.arm_floor_and_self(sk,side,X,U,scope['world_root_m'][1])
        if alpha==1.:
            C.contacts(sk,side,X,U,hs,dict(contact,palm_face=f'side{hd["palm_face"]}'))
        result.append(dict(i=i,phase=phase,wrist_m=goal.tolist(),reach_m=dist,rig_max_m=upper))
    return result,margin
def search(src,reading,plan,layout,scope,state,statepin,handle_author,a,paths):
    need(len(scope['mechanisms'])==len(handle_author['handles'])==1 and len(layout['people'])==1,'bounded one actor/hinge stance model only')
    r=scope['mechanisms'][0];hd=handle_author['handles'][0];old=bound_author(src,reading,plan,layout,r,hd,statepin,a)
    full,partial,_=A.body_stage(plan,layout,state,statepin);actor=a['actor'];key=old['skeleton'];need(set(paths)=={key},'foreign exact actor rig')
    body,why=C.SOLVE.solve(partial,paths);wait(body is not None and not why,'actual base body solver refused '+str(why)[:300])
    sk=SK.Skeleton(W.exact_json(Path(paths[key]).read_bytes(),'source skeleton'));need(body['skeletons'][actor]['sha256']==W.sha(Path(paths[key]).read_bytes()),'source rig changed')
    P0=C.SOLVE.Solver(partial,paths).people[actor];rows=[x['actors'][actor] for x in body['samples']]
    floor=support_floor(full,a['support_surface']);trans=next(o['transforms'] for o in state['objects'] if o['id']==r['leaf_id'])
    life=C.event_contract(src,reading,plan,r,hd);sides=sorted({l['side'] for l in life});handle=C.exact_handle(hd,r,full)
    trials=[];feasible=[]
    for face in a['allowed_handle_faces']:
        h=dict(hd,palm_face=face);fits={}
        try:
            for side in sides:
                ap=h['radius_m']*math.cos(math.pi/h['sides']);seed,_=P0.closed(side,ap+C.SOLVE.GAP,h['radius_m']+2*C.SOLVE.GAP)
                fits[side]=C.grip_fit(sk,side,h,handle[0],seed)
        except (ValueError,PC.Hold) as e:
            trials.append(dict(face=face,status='HOLD_HANDLE_FIT',why=str(e)[:240]));continue
        for pos in a['positions_xz_m']:
            for yaw in a['facings_deg']:
                q=dict(position_xz_m=pos,facing_deg=yaw,handle_face=face)
                try:
                    endpoints=[];margin=float('inf')
                    for x in life:
                        es,m=endpoint_rows(sk,rows,x,trans,h,handle,fits[x['side']],old,pos,yaw,floor,r);endpoints+=es;margin=min(margin,m)
                    value=dict(q,status='NUMERIC_ENDPOINT_CANDIDATE',minimum_reach_margin_m=margin,endpoints=endpoints)
                    feasible.append(value);trials.append(dict(q,status='NUMERIC_ENDPOINT_CANDIDATE',minimum_reach_margin_m=margin))
                except (ValueError,PC.Hold) as e:trials.append(dict(q,status='HOLD',why=str(e)[:240]))
    # Deterministic ranking: leverage maximum worst-case anatomical margin,
    # then minimum fixed placement change, then explicit face/index ties.
    feasible.sort(key=lambda q:(-q['minimum_reach_margin_m'],float(np.linalg.norm(np.asarray(q['position_xz_m'])-np.asarray(old['at']))),abs(q['facing_deg']-old['facing']),q['handle_face'],q['position_xz_m'],q['facing_deg']))
    return dict(trials=trials,feasible=feasible,baseline_body_sha256=N.digest(body),rig_sha256=body['skeletons'][actor]['sha256'],source_near=a['near_source'],original_state=statepin)
def prospective(plan,layout,scope,state,handle_author,a,chosen):
    """Fresh unapproved layout/stage binding with same exact reviewed hinge
    geometry. This private inline numerical state is NOT a registered or
    promoted native-aperture-state artifact."""
    need(chosen.get('position_xz_m') in a['positions_xz_m'] and chosen.get('facing_deg') in a['facings_deg'] and chosen.get('handle_face') in a['allowed_handle_faces'],'prospective candidate outside exact authored bounds')
    L=copy.deepcopy(layout);actor=a['actor'];L['people'][actor]['at']=chosen['position_xz_m'];L['people'][actor]['facing']=chosen['facing_deg']
    old= A.ST.from_plan(plan,layout);new=A.ST.from_plan(plan,L)
    need(N.digest(old)==scope['stage_candidate_sha256'],'foreign exact prior reviewed stage')
    normalized=copy.deepcopy(new);who=next(x for x in normalized['people'] if x['id']==actor);before=next(x for x in old['people'] if x['id']==actor)
    who['at']=before['at'];who['facing']=before['facing'];need(normalized==old,'candidate changes more than exact bounded constant stance')
    q=copy.deepcopy(scope);q['stage_candidate_sha256']=N.digest(new);q['authority']='UNREVIEWED_BOUNDED_STANCE_NUMERIC_CANDIDATE_ONLY'
    st=N.native_state(q);prior=N.native_state(scope)
    need(all(st[k]==v for k,v in prior.items() if k!='stage_candidate_sha256'),'revised stance changed exact articulated world/source clock')
    sp=dict(id='INLINE_STANCE_STATE_NOT_REGISTERED',kind=N.KIND,version=1,fp=W.sha(W.canon(q)),sha256=W.sha(W.canon(st)+b'\n'))
    h=copy.deepcopy(handle_author);h['state']=sp;h['handles'][0]['palm_face']=chosen['handle_face']
    return L,q,st,sp,h
def run(src,reading,plan,layout,scope,state,statepin,handle_author,a,paths):
    d=search(src,reading,plan,layout,scope,state,statepin,handle_author,a,paths)
    result=dict(format=RULES,authority='UNREVIEWED_BOUNDED_STANCE_NUMERIC_CANDIDATE_ONLY',prior_state=statepin,search=d,chosen=None,coupled_attempt=None,production_release=False,native_full_motion_approved=False,physical_force_approved=False,visual_verified=False,holds=['revised fixed stance and grip face require fresh independent source layout/geometry review before any native approval','no source retiming, hand change, arbitrary per-frame root shift or force/visual approval'])
    if not d['feasible']:
        return dict(result,status='HOLD_NO_AUTHORED_STANCE_ENDPOINTS')
    best=d['feasible'][0];L,q,st,sp,h=prospective(plan,layout,scope,state,handle_author,a,best)
    try:z=C.run(src,reading,plan,L,q,st,sp,h,paths)
    except (PC.Hold,C.Held) as e:z=dict(status='HOLD',faults=[dict(why=str(e))],native_full_motion_approved=False,physical_force_approved=False,visual_verified=False,production_release=False)
    return dict(result,status='NUMERIC_COUPLED_CANDIDATE' if z['status']=='NUMERIC_COUPLED_HAND_CANDIDATE' else 'HOLD_ACTUAL_COUPLED_PATH',chosen=best,candidate_layout=L,candidate_stage_sha256=q['stage_candidate_sha256'],inline_candidate_state_sha256=sp['sha256'],coupled_attempt=z)

def derive(m,root,project,s,g):
    from gateset import Ctx
    from studio import native_gates as NG
    from motion import layout_approved as AAG
    live,c,rec=CW.selected_tree(m,root,project,s,g)
    need(len(s)>7 and [rec[i][1]['kind'] for i in s[:7]]==[N.KIND,'story-source','story-reading','plan-2','metric-layout','data','data'] and all(rec[i][1]['kind']=='skeleton' for i in s[7:]) and all(rec[i][1].get('draft') is False for i in s) and all(rec[i][1]['kind']=='code' for i in g),'exact current reviewed state/source/reader/plan/layout and raw handle/stance author roots, current rigs')
    wait(live.source_ok(),'current owner source grant missing');PC.approved(c,live,[*s,*g])
    ni,si,ri,pi,li,hi,ai=s[:7];cc=Ctx(root,project,rec[ni][0],m=live,id=ni);state=N.rederive(live,cc,PC.exact(live,cc,ni),rec[ni][1],N.KIND)
    need(all(state['roles'][k]==PC.pin(rec[i][1]) for k,i in [('source',si),('reading',ri),('plan',pi),('layout',li)]),'foreign current source/layout')
    authority=state['authority']['id'];need(state['authority']==PC.pin(rec[authority][1]),'stale current native aperture authority');scope=N.doc(rec,authority)['scope']
    orig={x['id']:x for x in live.d['source']['scope']['inputs']}
    for i in (hi,ai):
        z=rec[i][1];need(i in orig and not PC.selected(z) and not PC.guarded(z) and all(orig[i][k]==z[k] for k in ('sha256','fp','version')),'handle/stance author must be exact original source grant root')
    src,r,p,l,h,a=[N.doc(rec,i) for i in (si,ri,pi,li,hi,ai)];L=NG.layout_data(c,l,p,rec[pi][0])
    ci=[i for i in PC.selected(rec[li][1]) if rec[i][1]['kind']==AAG.CONSTRAINT];wait(len(ci)==1,'exact approved actor layout rig mapping missing')
    mapping=N.doc(rec,ci[0])['actors'];by={rec[i][1]['sha256']:i for i in s[7:]}
    need(len(by)==len(s)-7 and set(by)=={x['skeleton_sha256'] for x in mapping.values()} and set(mapping)==set(L['people']) and set(s[7:])=={i for i in PC.selected(rec[li][1]) if rec[i][1]['kind']=='skeleton'},'foreign actor adopted source rig scope')
    paths={x['skeleton']:str(rec[by[x['skeleton_sha256']]][0]) for x in mapping.values()}
    d=run(src,r,p,L,scope,state,PC.pin(rec[ni][1]),h,a,paths);CW.snapshot_same(live,c,rec,s,g)
    return dict(d,selected=[PC.pin(rec[i][1]) for i in s])
def stage_declared(c,a):
    h=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(h)==1 and h[0].get('diagnostic') is True and h[0].get('run')==['{py}',WORKER,KIND] and h[0].get('makes')==[declaration(a['id'])],'exact diagnostic aperture stance declaration')
    return h[0]
def stage_metadata(m,root,project,s,g,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'wrong stance calibration mode')
    if code_only:
        need(output is None,'code-only cannot stage stance candidate');return dict(format=RULES,mode=KIND,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact stance calibration output')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g);st=stage_declared(c,declared);need(st['inputs']==s,'wrong selected source')
    d=derive(live,root,project,s,g);raw=W.canon(d)+b'\n';CW.snapshot_same(live,c,rec,s,g);W.atomic_output(p,{PATH:raw});f=p/PATH
    try:
        now=CW.snapshot_same(live,c,rec,s,g);need(now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'stance candidate input changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_release=False)
def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact bounded numerical stance proposal and coupled native hand attempt, not source/physical/visual approval',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='exact reviewed source geometry and independently recomputed finite author bounds, actual rig/IK',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,rec,a,p=SP.assert_live(c);need(a['kind']==KIND and a.get('draft') is True,'only diagnostic stance candidate')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong selected stance source')
        d=derive(m,c.root,c.project,s,g);need(PC.same(d,N.doc(rec,c.id)),'stance candidate differs from independent replay');SP.unchanged(c,m,rec)
        if d['status']!='NUMERIC_COUPLED_CANDIDATE':return [line('APERTURE-STANCE-01','NEEDS REVIEW',d['status']),line('APERTURE-STANCE-02','NEEDS REVIEW','revised geometry not reviewed; coupled source path and physical/visual proof not established')]
        return [line('APERTURE-STANCE-01','PASS','bounded exact numerical coupled candidate only'),line('APERTURE-STANCE-02','NEEDS REVIEW','revised stance/handle source approval and actual physical/visual evidence separate')]
    except PC.Hold as e:return [line('APERTURE-STANCE-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('APERTURE-STANCE-01','FAIL',e)]
REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[KIND,N.KIND,'story-source','story-reading','plan-2','metric-layout','skeleton'],unit='artifact',tolerance='exact source proximity/side, bounded constant stance and authored face, actual anatomical endpoint and coupled path',tolerance_source='current approved source geometry and explicit original authored stance bounds',department='motion',severity='blocking',checker=WORKER+':gate',controls=['aperture_stance:test_bounds_and_source_faults','aperture_stance:test_two_actual_bounded_source_contexts'],faults=['aperture_stance:test_bounds_and_source_faults','aperture_stance:test_two_actual_bounded_source_contexts']) for i,p in [('APERTURE-STANCE-01','actual bounded stance/handle face feasibility'),('APERTURE-STANCE-02','unreviewed revised geometry and physical/visual proof held')]]
