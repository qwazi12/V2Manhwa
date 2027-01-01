"""Source-bound, explicitly authored bounded initial ready-arm candidate.

A constant local rig movement offset across actual source idle/body rows,
not an invisible pose patch at the failing reach tick. Preserves root,
lower body, other arm, exact source lifecycle and prior failed result.
Re-runs actual coupled handle solver; no contact force or visual approval.
"""
import copy,math
from pathlib import Path
import numpy as np
from motion import aperture_stance as S,coupled_aperture as C,aperture_adapter as A,worker as W
from world import native_aperture as N,source_proof as SP
from finish import production_cels as PC,production_cel_worker as CW
from studio import role_output as RO
from character import skeleton as SK
KIND='aperture-ready-arm-candidate';RULES=KIND+'-1';WORKER='motion/aperture_ready_arm.py';PATH=KIND+'.json';AUTHOR='aperture-ready-arm-authoring-1'
need=PC.need;wait=PC.wait;MAX_OPTIONS=24
def declaration(i):
    need(PC.AD.ident(i),'exact ready-arm candidate id');return dict(id=i,kind=KIND,path=PATH)
def author_scope(src,reading,plan,prior,priorpin,stance,hd,d):
    keys={'format','authority','prior_stance','actor','target','side','near_event','near_source','source_ref','joint_offsets_deg','max_abs_offset_deg'}
    need(type(d) is dict and set(d)==keys and d['format']==AUTHOR and d['authority']=='AUTHOR_BOUNDED_INITIAL_READY_ARM_CANDIDATE' and d['prior_stance']==priorpin,'wrong exact authored ready-arm scope')
    need(prior['status']=='HOLD_ACTUAL_COUPLED_PATH' and prior['chosen'] is not None and prior['coupled_attempt']['faults'],'no actual previous bounded endpoint candidate/failure to repair')
    need(prior['chosen']['position_xz_m'] in stance['positions_xz_m'] and prior['chosen']['facing_deg'] in stance['facings_deg'] and prior['chosen']['handle_face'] in stance['allowed_handle_faces'],'foreign prior authored stance result')
    need(d['actor']==stance['actor'] and d['target']==stance['target']==hd['target'] and d['near_event']==stance['near_event'] and d['near_source']==stance['near_source'],'foreign ready-arm source identity')
    need(d['side'] in ('L','R') and all(x['side']==d['side'] and x['actor']==d['actor'] for x in hd['events']),'source hand side changes or two hands unsupported')
    e=next(x for x in reading['events'] if x['id']==d['near_event'])
    wait(e['prov']==d['near_source'] and e['verb']=='wait' and e['actor']==d['actor'] and e['target']==d['target'] and S.approach.proximity(e),'source lacks exact initial waiting near this target')
    actor=plan['opening']['people'][d['actor']]
    wait(actor['hands'][d['side']+'hand'] is None and actor['posture']=='standing' and actor['moving'] is None,'source initial hand/standing ready arm incompatible')
    wait(isinstance(d['source_ref'],str) and len(d['source_ref'].strip())>=12,'explicit authored ready-arm bounds provenance required')
    allowed={d['side']+'shoulder':{'flex','abd','rot'},d['side']+'elbow':{'flex','pron'},d['side']+'wrist':{'flex','dev'}}
    maxd=d['max_abs_offset_deg'];need(N.A.finite(maxd) and 0<maxd<=20,'finite authored ready-arm angle bounds absent')
    options=d['joint_offsets_deg'];need(type(options) is list and 1<=len(options)<=MAX_OPTIONS and len({N.digest(x) for x in options})==len(options),'missing/duplicate bounded ready-arm options')
    for q in options:
        need(type(q) is dict and q and set(q)<=set(allowed),'invalid ready-arm joint scope')
        for j,v in q.items():
            need(type(v) is dict and v and set(v)<=allowed[j] and all(N.A.finite(x) and abs(x)<=maxd for x in v.values()),'authored ready-arm movement outside explicit angle bound')
    return options
def ready_row(sk,row,offset):
    """One constant local authored movement offset, every tick with the
    original native body torso/feet/root. No clip or frame-wise optimization."""
    q=dict(root=copy.deepcopy(row['root']),local=copy.deepcopy(row['local']))
    for j,ds in offset.items():
        angles,off=SK.movements(j,SK.from_quaternion(q['local'][j]));need(off<=1e-4,'original actual arm joint unsupported/noncanonical')
        for k,v in ds.items():
            z=angles[k]+v;lim=SK.limit(j,k);wait(lim.hard_lo<=z<=lim.hard_hi,'ready-arm candidate exceeds actual rig joint limits '+j)
            angles[k]=z
        q['local'][j]=SK.to_quaternion(SK.turn(j,angles))
    J,F=sk.fk_local(q['root'],q['local'],frames=True);q['joints']={k:v.tolist() for k,v in J.items()}
    return q,J,F
def solids_at(scope,handle,trans,i):
    faces,H,p=handle;l=trans[i];LR=C.CAM.rot(l['q']);L0=np.asarray(l['p']);M=LR@H;c=L0+LR@p
    lf=[(str(j),v) for j,v in enumerate(N.box_faces(scope['leaf_min_local_m'],scope['leaf_max_local_m']))]
    fixed=[('housing'+str(j),C.solid([(str(k),v) for k,v in enumerate(N.box_faces(z['min_m'],z['max_m']))],np.eye(3),np.asarray(scope['world_root_m']))) for j,z in enumerate(scope['housing_boxes_local_m'])]
    return [*fixed,('leaf',C.solid(lf,LR,L0)),('handle',C.solid(faces,M,c))]
def candidate_rows(sk,rows,offset,side,scope,handle,trans,indices):
    out={}
    for i in indices:
        try:
            q,J,F=ready_row(sk,rows[i],offset)
            C.arm_floor_and_self(sk,side,J,F,scope['world_root_m'][1]);C.collision(sk,J,F,solids_at(scope,handle,trans,i))
        except (ValueError,PC.Hold) as e:raise C.Held(str(e),i=i)
        out[i]=q
    return out
def run(src,reading,plan,layout,scope,state,statepin,handle_author,stance,prior,priorpin,ready,paths):
    options=author_scope(src,reading,plan,prior,priorpin,stance,handle_author['handles'][0],ready)
    need(priorpin['kind']==S.KIND and priorpin['sha256']==W.sha(W.canon(prior)+b'\n'),'foreign prior actual stance result bytes')
    best=prior['chosen'];L,q,st,sp,h=S.prospective(plan,layout,scope,state,handle_author,stance,best)
    original,partial,holds=A.body_stage(plan,L,st,sp);actor=ready['actor'];side=ready['side'];key=partial['people'][0]['skeleton']
    need(len(partial['people'])==len(partial['things'])==len(partial['surfaces'])==1 and set(paths)=={key},'unsupported other actor/set/prop geometry or foreign rig')
    body,why=C.SOLVE.solve(partial,paths);wait(body is not None and not why,'actual unchanged bounded-stance native body solver refused '+str(why)[:200])
    sk=SK.Skeleton(W.exact_json(Path(paths[key]).read_bytes(),'actual rig'));need(body['skeletons'][actor]['sha256']==W.sha(Path(paths[key]).read_bytes()),'actual ready arm rig mismatch')
    rows=[x['actors'][actor] for x in body['samples']];r=q['mechanisms'][0];hd=h['handles'][0]
    life=C.event_contract(src,reading,plan,r,hd);handle=C.exact_handle(hd,r,original);trans=next(o['transforms'] for o in st['objects'] if o['id']==r['leaf_id'])
    checks=sorted({0,len(rows)-1,*[x[k] for x in life for k in ('approach_i','close_i','acquire_i','release_i','open_i','withdraw_i')]})
    options=sorted(options,key=lambda z:(sum(v*v for x in z.values() for v in x.values()),N.digest(z)))
    trials=[];chosen=None;ready_rows=None
    for opt in options:
        try:
            probe=candidate_rows(sk,rows,opt,side,r,handle,trans,checks)
            # Entire actual native timeline, no hidden idle self-intersection.
            rr=candidate_rows(sk,rows,opt,side,r,handle,trans,[i for i in range(len(rows)) if i not in probe]);rr.update(probe)
            need(len(rr)==len(rows),'missing actual ready-arm native sample')
            ready_rows=[rr[i] for i in range(len(rows))];chosen=opt;trials.append(dict(offset=opt,status='NUMERIC_READY_ARM_CLEARANCE_ONLY'));break
        except C.Held as e:trials.append(dict(offset=opt,status='HOLD',i=e.i,why=str(e)))
    result=dict(format=RULES,authority='UNREVIEWED_AUTHORED_INITIAL_READY_ARM_NUMERIC_CANDIDATE_ONLY',prior_stance=priorpin,prior_failure=prior['coupled_attempt']['faults'],prior_state=statepin,source_near=ready['near_source'],baseline_body_sha256=N.digest(body),trials=trials,chosen_offset=chosen,coupled_attempt=None,physical_force_approved=False,visual_verified=False,native_full_motion_approved=False,production_release=False,holds=['new initial ready-arm pose is an explicit authored numerical candidate not existing source pose/approval','source body root and other limbs unchanged, no per-tick arbitrary shift','actual grip force and continuous collision/visual proof no approval'])
    if chosen is None:return dict(result,status='HOLD_NO_SAFE_READY_ARM_CANDIDATE')
    P0=C.SOLVE.Solver(partial,paths).people[actor];ap=hd['radius_m']*math.cos(math.pi/hd['sides']);seed,_=P0.closed(side,ap+C.SOLVE.GAP,hd['radius_m']+2*C.SOLVE.GAP)
    tracks=[]
    for event in life:
        try:tracks.append(C.coupled_event(sk,ready_rows,trans,hd,r,handle,event,seed))
        except C.Held as ex:return dict(result,status='HOLD_ACTUAL_COUPLED_PATH',ready_arm_rows_sha256=N.digest(ready_rows),coupled_attempt=dict(status='HOLD',faults=[dict(event=ex.event,i=ex.i,why=str(ex),evidence=ex.evidence)],event_tracks=[]))
    return dict(result,status='NUMERIC_COUPLED_CANDIDATE',ready_arm_rows_sha256=N.digest(ready_rows),coupled_attempt=dict(status='NUMERIC_COUPLED_HAND_CANDIDATE',event_tracks=tracks,faults=[]))

def derive(m,root,project,s,g):
    from gateset import Ctx
    from studio import native_gates as NG
    from motion import layout_approved as AAG
    live,c,rec=CW.selected_tree(m,root,project,s,g)
    need(len(s)==2 and [rec[i][1]['kind'] for i in s]==[S.KIND,'data'] and rec[s[0]][1].get('draft') is True and rec[s[1]][1].get('draft') is False and all(rec[i][1]['kind']=='code' for i in g),'exact previous diagnostic stance and original ready-arm author root')
    wait(live.source_ok(),'current source grant required');pi,ai=s;pa=rec[pi][1];cc=Ctx(root,project,rec[pi][0],m=live,id=pi)
    st=S.stage_declared(cc,pa);ss=PC.selected(pa);gg=PC.guarded(pa);need(st['inputs']==ss,'foreign exact prior stance source roles')
    prior=S.derive(live,root,project,ss,gg);need(PC.same(prior,N.doc(rec,pi)),'prior stance result differs from current exact replay')
    a=rec[ai][1];orig={x['id']:x for x in live.d['source']['scope']['inputs']}
    need(ai in orig and not PC.selected(a) and not PC.guarded(a) and all(orig[ai][k]==a[k] for k in ('sha256','fp','version')),'ready-arm author must be original owner source-grant root')
    ni,si,ri,pli,li,hi,bi=ss[:7];nctx=Ctx(root,project,rec[ni][0],m=live,id=ni);state=N.rederive(live,nctx,PC.exact(live,nctx,ni),rec[ni][1],N.KIND)
    scope=N.doc(rec,state['authority']['id'])['scope'];src,r,p,l,h,b,d=[N.doc(rec,i) for i in (si,ri,pli,li,hi,bi,ai)]
    L=NG.layout_data(c,l,p,rec[pli][0]);ci=[i for i in PC.selected(rec[li][1]) if rec[i][1]['kind']==AAG.CONSTRAINT]
    wait(len(ci)==1,'actual approved actor rig binding required');mapping=N.doc(rec,ci[0])['actors'];by={rec[i][1]['sha256']:i for i in ss[7:]}
    need(set(by)=={x['skeleton_sha256'] for x in mapping.values()} and len(by)==len(ss)-7,'foreign ready-arm source rig')
    paths={x['skeleton']:str(rec[by[x['skeleton_sha256']]][0]) for x in mapping.values()}
    out=run(src,r,p,L,scope,state,PC.pin(rec[ni][1]),h,b,prior,PC.pin(pa),d,paths)
    now,_,fresh=CW.selected_tree(live,root,project,s,g);need(fresh==rec and now.source_ok() and now.d['source']==live.d['source'],'ready-arm input changed')
    PC.approved(c,now,[*ss,*gg,ai,*g])
    return dict(out,selected=[PC.pin(rec[i][1]) for i in s])
def stage_declared(c,a):
    h=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(h)==1 and h[0].get('diagnostic') is True and h[0].get('run')==['{py}',WORKER,KIND] and h[0].get('makes')==[declaration(a['id'])],'exact diagnostic ready-arm declaration')
    return h[0]
def stage_metadata(m,root,project,s,g,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'wrong ready-arm mode')
    if code_only:
        need(output is None,'code-only cannot stage ready-arm model');return dict(format=RULES,mode=KIND,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact ready-arm candidate declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g);st=stage_declared(c,declared);need(st['inputs']==s,'wrong selected current inputs')
    d=derive(live,root,project,s,g);raw=W.canon(d)+b'\n';W.atomic_output(p,{PATH:raw});f=p/PATH
    try:
        now,_,fresh=CW.selected_tree(live,root,project,s,g);need(fresh==rec and now.source_ok() and now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'ready-arm source/candidate changed')
        a=rec[s[0]][1];PC.approved(c,now,[*PC.selected(a),*PC.guarded(a),s[1],*g])
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_release=False)
def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='actual bounded ready-arm numerical path only, prior failure retained; no independent source pose/force/art approval',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='exact prior source/stance replay and original authored ready-arm bounds with actual native rig',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,rec,a,p=SP.assert_live(c);need(a['kind']==KIND and a.get('draft') is True,'diagnostic ready-arm candidate only')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong selected source')
        d=derive(m,c.root,c.project,s,g);need(PC.same(d,N.doc(rec,c.id)),'ready arm differs from exact independent replay');SP.unchanged(c,m,rec)
        if d['status']!='NUMERIC_COUPLED_CANDIDATE':return [line('APERTURE-READY-ARM-01','NEEDS REVIEW',d['status']),line('APERTURE-READY-ARM-02','NEEDS REVIEW','actual coupled source path/force/visual held')]
        return [line('APERTURE-READY-ARM-01','PASS','actual bounded numeric coupled path only'),line('APERTURE-READY-ARM-02','NEEDS REVIEW','new source pose/housing/force/continuous collision/art approval separate')]
    except PC.Hold as e:return [line('APERTURE-READY-ARM-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('APERTURE-READY-ARM-01','FAIL',e)]
REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[KIND,S.KIND,'data'],unit='artifact',tolerance='exact prior failed source path, bounded initial ready-arm pose and actual native rig clearance',tolerance_source='source initial wait and independently authored original ready-arm candidate bounds',department='motion',severity='blocking',checker=WORKER+':gate',controls=['aperture_ready_arm:test_source_ready_arm_bounds','aperture_ready_arm:test_actual_ready_arm_and_coupled_rerun'],faults=['aperture_ready_arm:test_source_ready_arm_bounds','aperture_ready_arm:test_actual_ready_arm_and_coupled_rerun']) for i,p in [('APERTURE-READY-ARM-01','actual bounded initial source-ready arm and coupled path feasibility'),('APERTURE-READY-ARM-02','new source pose, physical and visual approval separate HOLD')]]
