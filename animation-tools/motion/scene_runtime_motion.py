"""Exact independently reviewed scene-local runtime stage to actual native
numerical motion. A draft candidate only, never ordinary production motion.
No renderer, audio, provider, visual approval or calibrated force authority.
"""
import tempfile
from pathlib import Path
from collections import Counter
from manifest import Manifest
from motion import scene_runtime as RT,scene_local_metric as LM,worker as W,stage as ST,solve as SOL,source_transition as TR
from grey3d.motion3_clock import MotionClock
from gates import temporal,support,grasp
from studio import media_authority as MA,role_output as RO
from world import precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
WORKER='motion/scene_runtime_motion.py';KIND=MODE='typed-scene-runtime-motion-candidate';RULES=KIND+'-1'
NUMERIC_CANDIDATE='NUMERIC_CANDIDATE'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid local native motion candidate id')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    q=Counter(kinds);r=q.pop('skeleton',0);a=q.pop('articulation',0)
    return r>=1 and a==r and q==Counter({RT.PLAN:1,RT.STAGE:1,'data':1})
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact reviewed source-local runtime input')
def scope(plan,pp,stage,sp,metric,mp,rigs,model):
    """Pure actual numerical native motion and independent F3/source replay.
    Rig map logical skeleton key -> exact supplied bytes; no fake authoring.
    """
    need(stage['format']==RT.rules(RT.STAGE) and stage['authority']=='EXACT_REVIEWED_SOURCE_LOCAL_NUMERIC_STAGE_NO_NATIVE_MOTION_QUALIFICATION' and plan['format']==RT.rules(RT.PLAN) and stage['plan']==pp and stage['metric_return']==mp,'foreign runtime plan/stage/metric scope')
    need(stage==RT.numeric_stage(plan,pp,metric,mp),'runtime stage differs from actual local source-reviewed layout')
    S=stage['stage'];P=plan['scope']['plan']
    refs={q['skeleton']:q for q in S['people']};need(len(refs)==len(S['people']) and set(refs)==set(rigs),'exact distinct local rig map required')
    from character import skeleton as SK
    want=metric['proof']['layout']['layout']['people']
    need(set(want)=={q['id'] for q in S['people']},'foreign local actor geometry')
    need(model==W.MODEL.read_bytes(),'exact shipped anatomical segment model required')
    for k,q in refs.items():
        r=W.exact_json(rigs[k],'actual exact local rig')
        need(want[q['id']]['skeleton']==k and metric['proof']['constraints']['actors'][q['id']]['skeleton_sha256']==W.sha(rigs[k]),'foreign actual local rig bytes')
        SK.Skeleton(r)
    reqs=[dict(request=q['id'],actor=q['actor'],verb=q['verb'],native_i=q['i'],source_phases=q.get('source_phases'),required=['INDEPENDENT_SOURCE_BODY_MATERIAL_AND_CONTINUOUS_PATH','CALIBRATED_SUPPORT_FORCE_PRESSURE_IF_CONTACT','INDEPENDENT_BODY_PERFORMANCE_AND_VISUAL_REVIEW']) for q in S['requests']]
    d=dict(format=RULES,plan=pp,stage=sp,metric_return=mp,source_event=stage['source_event'],scene=stage['scene'],global_frames=stage['global_frames'],native_range=stage['local_native_range'],
           rig_sha256={k:W.sha(v) for k,v in sorted(rigs.items())},segment_model_sha256=W.sha(model),action_requirements=reqs,motion=None,
           authority='NUMERICAL_NATIVE_LOCAL_CANDIDATE_ONLY',production_ready=False,physical_state_verified=False,physical_support_verified=False,production_release=False)
    with tempfile.TemporaryDirectory(prefix='scene-runtime-native-') as t:
        base=Path(t);paths={}
        for k,raw in sorted(rigs.items()):
            need(Path(k).name==k and k not in ('.','..'),'invalid exact logical rig identifier')
            f=base/(k+'.json');f.write_bytes(raw);paths[k]=f
        M,refused=SOL.solve(S,paths)
        if M is None or refused:
            return dict(d,status='REFUSED',refusals=refused,checks=[],source_transition=None,holds=['ACTUAL_NATIVE_SOLVER_REFUSED','INDEPENDENT_PHYSICAL_AUTHORITY_OWED'])
        clk=MotionClock.from_motion(M);sc=ST.clock(S)
        need((clk.hz,clk.samples_n)==(sc.hz,sc.samples_n),'wrong actual local native motion clock')
        need(set(M['skeletons'])=={q['id'] for q in S['people']},'wrong actual native actor roster')
        for q in S['people']:
            k=q['skeleton'];r=M['skeletons'][q['id']];need(r['sha256']==W.sha(rigs[k]),'actual native motion rig mismatch')
            r['path']=paths[k].name;r['character']=W.exact_json(rigs[k],'exact rig')['character']
        checks=[]
        for fn in (temporal.check,support.check,grasp.check):
            checks+=fn(M,base)
        failed=[q for q in checks if q['verdict']=='FAIL']
        if failed:return dict(d,status='REFUSED',refusals=[dict(rule=q['rule'],entity=q['entity'],observed=q['observed']) for q in failed],checks=checks,source_transition=None,holds=['INDEPENDENT_NATIVE_F3_REFUSED','INDEPENDENT_PHYSICAL_AUTHORITY_OWED'])
        transitions=TR.scope(P,S,M)
        need(all(paths[k].read_bytes()==raw for k,raw in rigs.items()),'pinned private local rigs changed during solve')
    # Keep actual unknown/default declarations on record; no conversion to
    # cleared physical or ordinary source-reviewed native action qualification.
    holds=['INDEPENDENT_CONTINUOUS_BODY_WORLD_AND_CONTACT_CALIBRATION','INDEPENDENT_SOURCE_PERFORMANCE_AND_VISUAL_REVIEW','UNVERIFIED_NATIVE_PHYSICAL_AUTHORITY']
    if M.get('unknown') or W.canon(M.get('declared',[]))!=W.canon(S.get('declared',[])):holds.append('UNREVIEWED_SOLVER_PERFORMANCE_DECLARATIONS')
    return dict(d,status=NUMERIC_CANDIDATE,motion=M,refusals=[],checks=checks,source_transition=transitions,holds=holds)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()),'exact current non-draft runtime plan/stage plus direct rig/articulation and model only')
    need(m.source_ok(),'current exact owner source grant required');PC.approved(c,m,ids)
    pi=next(i for i in ids if rec[i][1]['kind']==RT.PLAN);si=next(i for i in ids if rec[i][1]['kind']==RT.STAGE)
    RT.prior_gate(c,m,rec,pi,RT,RT.PLAN);RT.prior_gate(c,m,rec,si,RT,RT.STAGE);MA.active(MODE)
    P=read(rec,pi);S=read(rec,si);mi=S['metric_return']['id'];need(mi in PC.selected(rec[si][1]) and pi in PC.selected(rec[si][1]) and pin(rec,mi)==S['metric_return'],'runtime stage lacks current direct same-scene metric return')
    metric=read(rec,mi);wi=metric['work']['id'];need(metric['work']==pin(rec,wi) and metric['source_event']==m.d['source']['event'],'foreign source-local metric work')
    work=read(rec,wi);j=next(q for q in work['scenes'] if q['scene']==S['scene'])
    inf=read(rec,work['intrinsic']['id']);need(pin(rec,work['intrinsic']['id'])==work['intrinsic'],'foreign intrinsic scope')
    amap={q['source_entity']:q for q in inf['actors']};by={q['source_entity']:q for q in j['actor_intrinsics']}
    rids=[i for i in ids if rec[i][1]['kind']=='skeleton'];aids=[i for i in ids if rec[i][1]['kind']=='articulation']
    need(set(rids)=={q['rig']['id'] for q in by.values()} and all(pin(rec,q['rig']['id'])==q['rig'] for q in by.values()),'foreign local selected source rig')
    need(set(aids)=={amap[i]['articulation']['id'] for i in by} and all(pin(rec,amap[i]['articulation']['id'])==amap[i]['articulation'] for i in by),'foreign local selected articulation')
    sk={q['skeleton']:rec[by[q['id']]['rig']['id']][0].read_bytes() for q in S['stage']['people']}
    model=next(i for i in ids if rec[i][1]['kind']=='data');need(rec[model][0].resolve()==W.MODEL.resolve() and not rec[model][1]['parents'],'exact selected shipped segment model, not arbitrary raw data')
    d=scope(P,pin(rec,pi),S,pin(rec,si),metric,pin(rec,mi),sk,rec[model][0].read_bytes())
    return dict(d,rigs=[pin(rec,i) for i in sorted(rids)],articulations=[pin(rec,i) for i in sorted(aids)],segment_model=pin(rec,model))

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact local native motion declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic local native candidate declaration required')
    return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private local native motion source read required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec,'current local native source changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'local native candidate changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as RECEIPT
    return RECEIPT.build(MODE,True,declared,b,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently replayed actual local native motion candidate, no physical/visual production qualification',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current source-local runtime stage, rigs, actual numerical solver and independently remeasured F3 and source transition',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'native local candidate must remain draft')
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local native candidate')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong local native output path')
        # Candidate is only draft; the selected independent prerequisites must
        # all be current non-draft. Do not substitute this output for an input.
        q={i:r for i,r in rec.items() if i!=c.id}
        d=derive(m,c,q,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','local native candidate differs from actual independent replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current local native source ancestry changed')
        if d['status']=='REFUSED':return [row('TSRM-01','FAIL',d['refusals']),row('TSRM-02','NEEDS REVIEW',d['holds'])]
        return [row('TSRM-01','PASS','exact diagnostic native motion and source state replay'),row('TSRM-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSRM-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSRM-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-runtime-native',department='animation',purpose=p,applies_to=['studio'],inputs=[RT.PLAN,RT.STAGE,'skeleton','articulation',KIND],unit='artifact',tolerance='exact current source-local clock, actor rig and numerical motion/F3/transition replay; no physical or visual qualification',tolerance_source='current separately reviewed source local plan and metric stage with independent numerical tests',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved current private media scope absent; pure native numeric controls are not approved registered gate receipts',faults=['scene_runtime_motion:test_two_native_source_cases','scene_runtime_motion:test_private_read_refused']) for i,p in [('TSRM-01','actual independently remeasured numeric local native motion'),('TSRM-02','mandatory independent physical source and visual approval held')]]
