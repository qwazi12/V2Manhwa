"""Execute an exact source-scoped local native stage, movement and camera.

Diagnostic data only: the scene-local job must come from the independently
compared original source. Numerical inputs are explicitly supplied, not
invented. No concatenation, media, actual source calibration or release.
"""
import tempfile
from pathlib import Path
from manifest import Manifest
from plan import story_scene_jobs as J,story_scene_jobs_record as JR,story_scene_asset_binding as AB
from studio import role_output as RO
from motion import worker as W,solve as SOL,stage as ST
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
from grey3d.motion3_clock import MotionClock
from collections import Counter
KIND=MODE='typed-story-native-candidate';WORKER='plan/story_scene_native_candidate.py';RULES='typed-story-native-candidate-4';INPUT='typed-story-native-inputs-3'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid native scene candidate id');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))

def roles(kinds):
    q=Counter(kinds);n=q.pop('skeleton',0)
    return n>0 and q==Counter({JR.KIND:1,AB.KIND:1,'data':2})

def derive(m,c,rec,s,g):
    from gateset import Ctx
    need(m.source_ok(),'current owner source authorization required')
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact draft source jobs/input/rig roster required')
    ji=next(i for i in ids if rec[i][1]['kind']==JR.KIND);model_ids=[i for i in ids if rec[i][1]['kind']=='data' and rec[i][0]==W.MODEL.resolve()];need(len(model_ids)==1,'exact shipped segment model selected data required');mi=model_ids[0];packets={i:W.exact_json(rec[i][0].read_bytes(),'exact scene data input') for i in ids if rec[i][1]['kind']=='data' and i!=mi};local=[i for i,b in packets.items() if b.get('format')==INPUT];need(len(local)==1,'exact local packet required');di=local[0];ai=next(i for i in ids if rec[i][1]['kind']==AB.KIND)
    model_raw=rec[mi][0].read_bytes();need(W.sha(model_raw)==rec[mi][1]['sha256'] and W.exact_json(model_raw,'shipped anatomical model')['types']==SOL._types,'solver loaded model differs from selected current typed data')
    rows=JR.gate(Ctx(c.root,c.project,rec[ji][0],m=m,id=ji));need([(x['rule'],x['verdict']) for x in rows]==[('TSJ-01','PASS'),('TSJ-02','NEEDS REVIEW')],'exact source scene roster refused or holds lost')
    j=W.exact_json(rec[ji][0].read_bytes(),'source scene jobs');a=W.exact_json(rec[j['assembly']['id']][0].read_bytes(),'scene assembly');si=j['source']['id'];ri=j['reading']['id']
    source=W.exact_json(rec[si][0].read_bytes(),'normalized source');reading=W.exact_json(rec[ri][0].read_bytes(),'exact independently compared reading')
    # All declarations consuming this exact jobs record must select the
    # same source-root asset roster. A same-byte alias or second per-scene
    # global packet is not interchangeable.
    declared=[x for x in c.project.get('stages',[]) if x.get('run')==['{py}',WORKER,MODE]]
    need(declared and all(ji in x.get('inputs',[]) and ai in x.get('inputs',[]) and ai not in x.get('guard_inputs',[]) for x in declared),'all scenes must select one shared global source asset binding')
    ag=AB.gate(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai));need([(q['rule'],q['verdict']) for q in ag]==[('TSAB-01','PASS'),('TSAB-02','NEEDS REVIEW')],'current typed global source asset binding replay refused')
    ab=W.exact_json(rec[ai][0].read_bytes(),'current source asset binding');need(ab['jobs']==PC.pin(rec[ji][1]),'global asset binding uses foreign current source jobs')
    # A later project declaration must not silently switch global asset
    # roots while retaining already registered current native scene results.
    current_job=rec[ji][1]
    for other in m.d['artifacts'].values():
        if other['kind']!=KIND:continue
        if any(p['id']==ji and p['fp']==current_job['fp'] and p['version']==current_job['version'] for p in other['parents']):
            need(ai in PC.selected(other),'registered current native scene selected a different global source asset binding')
    d=packets[di]
    need(type(d) is dict and set(d)=={'format','jobs_sha256','scene','job_sha256','kit','binding','props','rigs','canvas'} and d['format']==INPUT and d['jobs_sha256']==j['roster']['roster_sha256'],'foreign or incomplete source scene input packet')
    hits=[x for x in j['roster']['scenes'] if x['scene']==d['scene']];need(len(hits)==1 and d['job_sha256']==hits[0]['job_sha256'],'current local job identity differs')
    job=hits[0];sk=d['rigs'];need(type(sk) is dict and sk and all(PC.AD.ident(k) for k in sk),'exact logical scene-local rigs required')
    rig_ids=[i for i in ids if rec[i][1]['kind']=='skeleton'];need(set(sk.values())==set(rig_ids) and len(sk)==len(rig_ids),'foreign/omitted/duplicated native rig')
    raw={k:rec[v][0].read_bytes() for k,v in sk.items()}
    need(all(W.sha(raw[k])==rec[v][1]['sha256'] for k,v in sk.items()),'current scene rig bytes changed')
    binding_scope=J.verify_scene_asset_binding(j['roster'],d['scene'],ab['binding'],d['binding'],d['props'],raw)
    need(all(PC.pin(rec[sk[k]][1])==ab['rigs'][i] for i,k in d['binding']['bindings'].items()),'local selected rig record differs from global source identity')
    canvas=d['canvas'];need(type(canvas) is list and len(canvas)==2 and all(type(x) is int and 16<=x<=4096 for x in canvas),'explicit bounded local camera canvas required')
    candidate=J.stage_candidate(source,reading,a['assembly'],j['roster'],d['scene'],W.canon(d['kit']),W.canon(d['binding']),W.canon(d['props']),raw)
    stage=candidate['stage'];need(not ST.problems(stage),'invalid scene stage')
    with tempfile.TemporaryDirectory(prefix='native-local-rig-') as t:
        paths={}
        for k,b in raw.items():
            # Logical key is already an exact safe identifier; avoid path
            # traversal and temporary absolute paths in motion records.
            need(Path(k).name==k and k not in ('.','..'),'unsafe logical rig name')
            p=Path(t)/(k+'.json');p.write_bytes(b);paths[k]=p
        motion,cam,why=SOL.solve_bundle(stage,paths,width=canvas[0],height=canvas[1])
    need(motion is not None and cam is not None and not why,'local native solve refused: '+str(why)[:300])
    clock=MotionClock.from_motion(motion);need(clock.samples_n==job['local_native_samples']==ST.clock(stage).samples_n and clock.hz==ST.clock(stage).hz,'exact local native clock differs')
    need(set(motion['skeletons'])==set(job['actor_ids']) and all(rec[sk[p['skeleton']]][1]['sha256']==motion['skeletons'][p['id']]['sha256'] for p in stage['people']),'actual local rig identity changed')
    need(cam.get('diagnostic_only') is True,'scene candidate camera must stay diagnostic')
    return dict(format=RULES,source=PC.pin(rec[si][1]),reading=PC.pin(rec[ri][1]),jobs=PC.pin(rec[ji][1]),inputs=PC.pin(rec[di][1]),source_assets=PC.pin(rec[ai][1]),asset_binding_scope=binding_scope,rigs={k:PC.pin(rec[v][1]) for k,v in sorted(sk.items())},scene=d['scene'],job_sha256=job['job_sha256'],segment_model=PC.pin(rec[mi][1]),source_event=m.d['source']['event'],editorial_window=job['window'],stage=stage,motion=motion,camera=cam,holds=['INDEPENDENT_CURRENT_SCENE_METRIC_AND_MATERIAL_SOURCE_REVIEW','SOURCE_CALIBRATED_NATIVE_DYNAMICS_AND_RENDERED_OBSERVATION','OFFSCREEN_LIFECYCLE_AND_NARRATION','NO_GLOBAL_PHYSICAL_CONCATENATION_OR_RELEASE'],production_blocking=True)

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact native candidate declaration')
    hit=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hit)==1 and hit[0].get('diagnostic') is True and set(hit[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hit[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact draft local native scene scope required')
    return hit[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=MODE,diagnostic=True,code_only=True):
    need(mode==MODE and diagnostic is True and type(code_only) is bool,'only diagnostic local scene data permitted')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.source_ok() and n.d['source']==live.d['source'],'exact local scene input or source grant changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'staged native metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(mode=mode,diagnostic=True,output={**declared,'sha256':W.sha(b)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact scene-local source, metric and actual native movement/camera replay; no production authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='independent source roster and numeric solve replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is True,'native scene candidate must remain draft')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale candidate output record')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(c.id);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);want=Path(o['path']);actual=rec[c.id][0];scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and actual==m.root.resolve()/rel and actual==Path(c.file).resolve(),'stale or foreign candidate output path')
        d=derive(m,c,rec,s,g)
        need(c.file.read_bytes()==W.canon(d)+b'\n','registered native scene replay differs')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'scene candidate inputs changed')
        return [row('TSN-01','PASS','actual separate native stage, motion and camera rederived at exact source-local clock'),row('TSN-02','NEEDS REVIEW','source calibration, actual art, cross-cut continuity and playback still owed')]
    except (Exception,SystemExit) as e:return [row('TSN-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-source-scenes',department='motion',purpose=p,applies_to=['studio'],inputs=[JR.KIND,'data','skeleton',KIND],unit='artifact',tolerance='exact source job, finite supplied metric inputs, same local native stage/motion/camera replay',tolerance_source='current immutable source comparison and native solver',severity='blocking',checker=WORKER+':gate',controls=['typed_story_native_candidate:test_ordinary_local_native_route','typed_story_native_candidate:test_repeated_source_asset_cannot_change_at_scene_cut'],faults=['typed_story_native_candidate:test_ordinary_local_native_route','typed_story_native_candidate:test_repeated_source_asset_cannot_change_at_scene_cut']) for i,p in [('TSN-01','exact native local scene numeric candidate replay'),('TSN-02','no production authority from scene-local numerical candidate')]]
