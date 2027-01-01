"""Registered draft original-story scene assembly from exact reviewed source.
No source rewrite, provider, synthetic reader claim, metric/render approval.
"""
from manifest import Manifest
from plan import story_scene_assembly as SA
from studio import source_normalization as SN,role_output as RO
from motion import worker as W
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='plan/story_scene_record.py';KIND='typed-story-scene-assembly';MODE=KIND;RULES='typed-story-scene-assembly-record-2'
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
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(not [i for i in g if rec[i][1]['kind']!='code'],'guard-only source/read role forbidden')
    sr=[i for i in ids if rec[i][1]['kind']==SN.SOURCE];rr=[i for i in ids if rec[i][1]['kind']==SN.READING]
    need(len(sr)==len(rr)==1 and set(ids)=={*sr,*rr},'exact normalized original source and independent reading direct input')
    i,j=sr[0],rr[0];need(not rec[i][1]['draft'] and not rec[j][1]['draft'],'independent source and reading must be current non-draft metadata; fixture local scene projections stay draft')
    need(i in direct(m,j),'scene reading lacks exact selected current source')
    roots=direct(m,i);need(len(roots)==1,'typed original source only; chapter uses canonical panel scene route')
    k=next(iter(roots));need(rec[k][1]['kind']=='data' and SN.source_mode(rec[k][0].read_bytes())=='typed-text','typed original source required')
    independently(c,m,rec,i,SN.source_gate);independently(c,m,rec,j,SN.reading_gate)
    S=W.exact_json(rec[i][0].read_bytes(),'normalized original source');R=W.exact_json(rec[j][0].read_bytes(),'normalized independently reviewed original reading')
    z=SA.compile(S,R);return dict(format=KIND+'-record-1',version=RULES,source=pin(rec,i),reading=pin(rec,j),raw_source=pin(rec,k),source_event=m.d['source']['event'],assembly=z,authority='EXACT_REGISTERED_SOURCE_DRAFT_LOCAL_SCENE_EDIT_ONLY',production_blocking=True)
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
        return [row('TSA-01','PASS','exact typed source scene partition local plans and shared editorial clock'),row('TSA-02','NEEDS REVIEW',('separate metric staging, cross-scene lifecycle/transport, narration and actual rendered edit independently owed' if len(d['assembly']['scenes'])>1 else 'source-local metric staging, lifecycle and native world, narration and actual rendered edit independently owed'))]
    except (Exception,SystemExit) as e:return [row('TSA-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-source-scenes',department='planning',purpose=p,applies_to=['studio'],inputs=['story-source','story-reading',KIND],unit='artifact',tolerance='exact independently compared source, scene unit/event inventory and common native edit clock',tolerance_source='current immutable source/reader and adaptive local planner',severity='blocking',checker=WORKER+':gate',controls=['typed_story_scene_record:test_registered_independent_source_scene_candidate'],faults=['typed_story_scene_record:test_registered_independent_source_scene_candidate','typed_story_scene_assembly:test_unknown_actor_or_cross_scene_physical_relation_holds','typed_story_scene_assembly:test_explicit_departure_disables_inherited_scene_location']) for i,p in [('TSA-01','exact typed source independently compiled local scenes'),('TSA-02','no source location transport/metrics/narration or render approval')]]
