"""Registered draft original-story scene assembly from exact reviewed source.
No source rewrite, provider, synthetic reader claim, metric/render approval.
"""
from manifest import Manifest
from plan import story_scene_jobs as J,story_scene_record as SR
from studio import source_normalization as SN,role_output as RO
from motion import worker as W
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='plan/story_scene_jobs_record.py';KIND='typed-story-scene-jobs';MODE=KIND;RULES='typed-story-scene-jobs-record-2'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid scene assembly id');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def pin(rec,i):return PC.pin(rec[i][1])
def direct(m,i):return {r['id'] for r in m.d['artifacts'][i]['parents'] if m.d['artifacts'][r['id']]['kind']!='code'}
def independently(c,m,rec,i,fn):
    from gateset import Ctx
    q=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
    need(q and all(x['verdict']=='PASS' for x in q),'independently approved source/read comparison required '+i)
def derive(m,c,rec,s,g):
    need(m.source_ok(),'current exact owner source authorization required')
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(not [i for i in g if rec[i][1]['kind']!='code'],'guard-only scene input forbidden')
    aa=[i for i in ids if rec[i][1]['kind']==SR.KIND];need(len(aa)==1 and ids==aa,'exact registered draft scene assembly direct input required')
    i=aa[0];need(rec[i][1]['draft'],'scene assembly must stay draft')
    from gateset import Ctx
    rows=SR.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));need([(r['rule'],r['verdict']) for r in rows]==[('TSA-01','PASS'),('TSA-02','NEEDS REVIEW')],'scene assembly source replay refused or holds lost')
    a=W.exact_json(rec[i][0].read_bytes(),'scene assembly')
    si=a['source']['id'];ri=a['reading']['id']
    source=W.exact_json(rec[si][0].read_bytes(),'normalized source');reading=W.exact_json(rec[ri][0].read_bytes(),'independently compared source reading')
    roster=J.compile(source,reading,a['assembly'])
    return dict(format=RULES,assembly=pin(rec,i),source=pin(rec,si),reading=pin(rec,ri),source_event=m.d['source']['event'],roster=roster,production_blocking=True)
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact typed story scene declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and set(hits[0].get('guard_inputs',[]))=={i for i in g if rec[i][1]['kind']!='code'},'exact draft independent scene scope required')
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=MODE,diagnostic=True,code_only=True):
    need(mode==MODE and diagnostic is True and type(code_only) is bool,'typed scene assembly is exact draft only')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    need(m.source_ok(),'current owner source authorization required before scene assembly')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards)==d,'current source scope or scene projection changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'staged scene metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(mode=mode,diagnostic=True,output={**declared,'sha256':W.sha(b)},production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently compared original source/scene partition and current proof; no release authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='registered current source/reader and deterministic local scene plan replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is True,'typed scene assembly must remain draft')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);need(m.source_ok(),'current source authorization required');rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale scene metadata')
        s=PC.selected(a);g=PC.guarded(a);declared_scope(c.project,declaration(c.id),s,g,rec);d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','registered scene plan replay differs')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'registered source/scene ancestry changed')
        return [row('TSJ-01','PASS','exact typed source scene partition local plans and shared editorial clock'),row('TSJ-02','NEEDS REVIEW','separate metric staging, cross-scene lifecycle/transport, narration and actual rendered edit independently owed')]
    except (Exception,SystemExit) as e:return [row('TSJ-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-source-scenes',department='planning',purpose=p,applies_to=['studio'],inputs=[SR.KIND,KIND],unit='artifact',tolerance='exact independently compared source, scene unit/event inventory and common native edit clock',tolerance_source='current immutable source/reader and adaptive local planner',severity='blocking',checker=WORKER+':gate',controls=['typed_story_scene_jobs:test_registered_independent_source_scene_jobs'],faults=['typed_story_scene_jobs:test_registered_independent_source_scene_jobs','typed_story_scene_jobs:test_local_stage_rosters']) for i,p in [('TSJ-01','exact typed source independently compiled local scenes'),('TSJ-02','no source location transport/metrics/narration or render approval')]]
