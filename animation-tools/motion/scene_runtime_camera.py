"""Scene-local numerical camera and source-world timing candidate.

Replays exact draft native motion and current independently reviewed local
plan/stage. Camera is a metric hypothesis, not actual visual/occlusion proof.
World timing carries all actors and source prop ownership through off-camera
ticks; no perception, AIR/material, physical force or cross-scene transport.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from motion import scene_runtime as RT,scene_runtime_motion as N,worker as W,stage as ST,source_transition as TR,camera as CAM
from grey3d.motion3_clock import MotionClock,exact_index,rational
from gates import motion_camera as MC
from plan import continuity_obligations as CO,schema as X
from world import source_fixed_support as SFS,source_state_effects as SSE,actor_state as ACT,precipitation_coordinator as TREE
from studio import media_authority as MA,role_output as RO
from finish import production_cels as PC,production_cel_worker as CW
WORKER='motion/scene_runtime_camera.py';KIND=MODE='typed-scene-runtime-camera-world-candidate';RULES=KIND+'-1'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid local camera/world candidate id')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    q=Counter(kinds);r=q.pop('skeleton',0);a=q.pop('articulation',0)
    return r>=1 and a==r and q==Counter({RT.PLAN:1,RT.STAGE:1,N.KIND:1})
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact local native camera/world role')

def world_timing(P,S,M,C,projected_reader):
    clock=MotionClock.from_motion(M);per=exact_index(clock.hz/rational(P['timing']['hz']),'native source timing ratio');end=clock.terminal_i
    transition=TR.scope(P,S,M);ledger=CO.derive(P);V=X.View(P);tim=V.T
    need(end==P['timing']['frames']*per and (clock.hz,clock.samples_n)==(ST.clock(S).hz,ST.clock(S).samples_n),'source/world timing differs')
    A={q['id'] for q in P['characters']};props={q['id'] for q in P['props']}
    states=[];cur=P['opening'];idx=0
    for k in range(end+1):
        while idx<len(V.order) and tim[V.order[idx]]['effect']*per<=k:
            cur=V.after[V.order[idx]];idx+=1
        states.append(cur)
    # Native actor presence, not camera-frustum visibility or shot intent.
    from world.continuity_directives import assert_pose
    for k,s in enumerate(states):
        for who in A:assert_pose(M,who,k,s['people'][who]['present'])
    support=SFS.derive(P,S);SFS.verify_native_supports(S,M,support)
    conflicts=SFS.owner_conflicts(P,M,support,states,clock)
    need(not conflicts,'actual local native prop/source owner or support contradictions '+str(conflicts[:2]))
    missing=[i for i in support['movable'] if M.get('things',{}).get(i,{}).get('grip_state') is None]
    # Camera-intended subject coverage is independent from real-world identity.
    # Keep exact half-open frame ranges and explicitly retain actors outside
    # each shot roster, even if camera cannot see their physical poses.
    shots=[]
    for q in S['shots']:
        lo,hi=q['i'];need(len(C['samples'][q['id']])==hi-lo,'camera/source shot native range differs')
        subject=set(q['subject']);need(subject<=A|props,'foreign local camera subject')
        shots.append(dict(shot=q['id'],native_range=[lo,hi],source_subjects=sorted(subject),
            off_subject_actors=sorted(A-subject),presence_verified=True,actual_visibility_verified=False))
    # These are exact projected local source semantic obligations, not an
    # independent model perception/actor/AIR/material observation.
    obligations=SSE.compile_obligations(P['source'],P,projected_reader)
    held=SSE.native_check(P['source'],P,obligations)
    need(not any(x['status']==SSE.FAIL for x in held),'source symbolic state contradiction')
    return dict(source_ledger=ledger,transition=transition,shots=shots,native_terminal_i=end,source_state_effects=obligations,source_state_obligations=held,
        measured_presence=True,source_fixed_support=support,owner_conflicts=conflicts,missing_prop_grip_state=missing,
        holds=['INDEPENDENT_ACTOR_CONDITION_ATTENTION_PERCEPTION_AND_LIVING_PERFORMANCE','INDEPENDENT_MATERIAL_AIR_CONTACT_AND_FORCE','INDEPENDENT_VISIBILITY_AND_ART','CROSS_SCENE_ELAPSED_TIME_AND_TRANSPORT']+(['UNMEASURED_NATIVE_PROP_GRIP_STATE'] if missing else []),
        authority='EXACT_SOURCE_LOCAL_SYMBOLIC_WORLD_TIMING_AND_MEASURED_NATIVE_LIFECYCLE_ONLY',physical_state_verified=False,physical_transfer_verified=False,production_release=False)

def scope(plan,pp,stage,sp,native,np,rigs,size):
    need(native['format']==N.RULES and native['status']=='NUMERIC_CANDIDATE' and native['authority']=='NUMERICAL_NATIVE_LOCAL_CANDIDATE_ONLY' and native['plan']==pp and native['stage']==sp and native['source_event']==stage['source_event'] and native['scene']==stage['scene'],'foreign/refused local native motion candidate')
    need(native['production_ready'] is False and native['physical_state_verified'] is False,'native candidate cannot confer physical authority')
    need(stage['format']==RT.rules(RT.STAGE) and stage['plan']==pp and plan['format']==RT.rules(RT.PLAN) and plan['scope']['scene']==stage['scene'],'foreign local runtime plan/stage')
    S=stage['stage'];P=plan['scope']['plan'];M=native['motion']
    need(type(size) is list and len(size)==2 and all(type(x) is int and 16<=x<=16384 for x in size),'explicit valid camera canvas required')
    need(set(rigs)=={q['id'] for q in S['people']} and all(M['skeletons'][i]['sha256']==W.sha(b) for i,b in rigs.items()),'foreign actual local camera rig')
    need(TR.scope(P,S,M)==native['source_transition'],'actual source/native action roster differs')
    C=CAM.solve_camera(S,M,width=size[0],height=size[1],sensor_width_mm=36.,rig_bytes=rigs)
    need(C.get('diagnostic_only') is True,'local camera must stay diagnostic')
    F=MC.check(C,S,M,P,rig_bytes=rigs)
    bad=[x for x in F if x['verdict']=='FAIL'];need(not bad,'independent local camera numeric gate refused: '+str([(q['rule'],q['observed']) for q in bad[:2]]))
    world=world_timing(P,S,M,C,plan['scope']['projected_reader'])
    return dict(format=RULES,plan=pp,stage=sp,native=np,source_event=stage['source_event'],scene=stage['scene'],global_frames=stage['global_frames'],native_range=stage['local_native_range'],
        camera=C,camera_checks=F,world_timing=world,rig_sha256={k:W.sha(v) for k,v in sorted(rigs.items())},
        authority='LOCAL_NUMERIC_CAMERA_AND_SOURCE_WORLD_TIMING_CANDIDATE_ONLY',physical_state_verified=False,actual_visibility_verified=False,production_ready=False,production_release=False)
def derive(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'],'exact selected local runtime plan/stage/motion candidate and rig/articulation')
    need(m.source_ok(),'current original owner source required')
    pi=next(i for i in ids if rec[i][1]['kind']==RT.PLAN);si=next(i for i in ids if rec[i][1]['kind']==RT.STAGE);ni=next(i for i in ids if rec[i][1]['kind']==N.KIND)
    need(rec[ni][1]['draft'] and all(not a['draft'] for i,(_,a) in rec.items() if i!=ni),'only exact runtime motion predecessor may be draft')
    PC.approved(c,m,[i for i in ids if i!=ni])
    RT.prior_gate(c,m,rec,pi,RT,RT.PLAN);RT.prior_gate(c,m,rec,si,RT,RT.STAGE)
    ds=[o for st in c.project['stages'] if st.get('run')==['{py}',N.WORKER,N.MODE] for o in st.get('makes',[]) if o['id']==ni]
    need(ds==[N.declaration(ni)],'exact draft runtime motion predecessor declaration required')
    with MA.stage_scope(m,c.project,N.MODE,ds[0]):
        F=N.gate(Ctx(c.root,c.project,rec[ni][0],m=m,id=ni))
        PC.wait([(q['rule'],q['verdict']) for q in F]==[('TSRM-01','PASS'),('TSRM-02','NEEDS REVIEW')],'actual runtime native candidate replay refused')
    MA.active(MODE)
    n=read(rec,ni);p=read(rec,pi);z=read(rec,si);need(n['source_event']==m.d['source']['event'] and {pi,si}<=set(PC.selected(rec[ni][1])),'stale/foreign scene native source scope')
    rr=[i for i in ids if rec[i][1]['kind']=='skeleton'];aa=[i for i in ids if rec[i][1]['kind']=='articulation']
    need([pin(rec,i) for i in sorted(rr)]==n['rigs'] and [pin(rec,i) for i in sorted(aa)]==n['articulations'],'foreign current camera rig/articulation roster')
    by={rec[i][1]['sha256']:rec[i][0].read_bytes() for i in rr};need(len(by)==len(rr),'ambiguous rig')
    sk={a:by[q['sha256']] for a,q in n['motion']['skeletons'].items()}
    size=c.project.get('size',[1280,720]);return dict(scope(p,pin(rec,pi),z,pin(rec,si),n,pin(rec,ni),sk,size),rigs=n['rigs'],articulations=n['articulations'])
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact local camera/world declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic local camera/world candidate declaration required')
    return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private local camera/world source read required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec,'current local native source changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'local camera/world candidate changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as RECEIPT
    return RECEIPT.build(MODE,True,declared,b,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently replayed actual local camera/world candidate, no physical/visual production qualification',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current local runtime plan/stage, actual candidate, independent camera matrices and native actor/prop timing',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'native local candidate must remain draft')
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local camera/world candidate')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong local native output path')
        # Candidate is only draft; the selected independent prerequisites must
        # all be current non-draft. Do not substitute this output for an input.
        q={i:r for i,r in rec.items() if i!=c.id}
        d=derive(m,c,q,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','local camera/world candidate differs from actual independent replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current local native source ancestry changed')
        return [row('TSCW-01','PASS','exact local numeric camera and source-world timing replay'),row('TSCW-02','NEEDS REVIEW',d['world_timing']['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSCW-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSCW-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-runtime-camera-world',department='camera',purpose=p,applies_to=['studio'],inputs=[RT.PLAN,RT.STAGE,N.KIND,KIND],unit='artifact',tolerance='exact local camera matrices, native shots, actor lifecycle and source prop ownership; no visual or physical clearance',tolerance_source='current independently reviewed local source and exact diagnostic motion',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved private source witness unavailable; native numeric controls do not constitute production authority',faults=['scene_runtime_camera:test_two_actual_local_camera_worlds','scene_runtime_camera:test_private_read_refused']) for i,p in [('TSCW-01','exact local camera and world temporal scope'),('TSCW-02','actual physical material/visibility/visual review remains owed')]]
