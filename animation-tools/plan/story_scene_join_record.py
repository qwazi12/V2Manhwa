"""Registered draft original-story scene assembly from exact reviewed source.
No source rewrite, provider, synthetic reader claim, metric/render approval.
"""
from manifest import Manifest
from plan import story_scene_join as JOIN,story_scene_jobs_record as JR,story_scene_record as SR
from studio import source_normalization as SN,role_output as RO
from motion import worker as W
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='plan/story_scene_join_record.py';KIND='typed-story-scene-join';MODE=KIND;RULES='typed-story-scene-join-record-3';REVIEW_GATE='typed-scene-editorial-review'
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
    aa=[i for i in ids if rec[i][1]['kind']==JR.KIND];need(len(aa)==1 and ids==aa,'exact registered draft scene jobs direct input required')
    i=aa[0];need(rec[i][1]['draft'],'scene jobs must stay draft')
    from gateset import Ctx
    rows=JR.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));need([(r['rule'],r['verdict']) for r in rows]==[('TSJ-01','PASS'),('TSJ-02','NEEDS REVIEW')],'scene jobs source replay refused or holds lost')
    j=W.exact_json(rec[i][0].read_bytes(),'scene jobs');a=W.exact_json(rec[j['assembly']['id']][0].read_bytes(),'scene assembly')
    si=j['source']['id'];ri=j['reading']['id']
    S=W.exact_json(rec[si][0].read_bytes(),'normalized source');R=W.exact_json(rec[ri][0].read_bytes(),'independently compared source reading')
    z=JOIN.compile(S,R,a['assembly'],j['roster'])
    return dict(format=RULES,jobs=pin(rec,i),assembly=j['assembly'],source=pin(rec,si),reading=pin(rec,ri),source_event=m.d['source']['event'],join=z,production_blocking=True)

def review_row(c,review):
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);a=rec[c.id][1]
    need(a['kind']==KIND and a['draft'],'draft join record required')
    z=derive(m,c,rec,PC.selected(a),PC.guarded(a));need(c.file.read_bytes()==W.canon(z)+b'\n','exact source join replay required')
    return JOIN.review_row(z['join'],review)

def verified_review(c):
    import json
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);r=m.verdict(c.id,REVIEW_GATE,RULES)
    if r is None:return None
    need(r['verdict']=='PASS' and len(r['evidence'])==1,'editorial review not affirmative')
    e=r['evidence'][0];need(review_row(c,e['review'])==e,'editorial witness differs from exact source replay')
    need(json.loads((m.trust/'roles.json').read_text()).get(r['by'])=='reviewer','independent reviewer required')
    need(m._signed(r,'reviewer',action='verdict',i=c.id,gate=REVIEW_GATE,rule_version=RULES,finding='',decision='PASS',evidence=r['evidence'])=='','invalid editorial review signature')
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'source/review changed during verification')
    return e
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
        witness=verified_review(c);return [row('TSC-01','PASS','exact source semantic boundary and editorial cut replay'+('; independently acknowledged' if witness else '; independent cut review pending')),row('TSC-02','NEEDS REVIEW','physical state/transport, elapsed, narration and rendered edit independently owed even after editorial review')]
    except (Exception,SystemExit) as e:return [row('TSC-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-source-scenes',department='planning',purpose=p,applies_to=['studio'],inputs=[JR.KIND,KIND],unit='artifact',tolerance='exact independently compared source, scene unit/event inventory and common native edit clock',tolerance_source='current immutable source/reader and adaptive local planner',severity='blocking',checker=WORKER+':gate',controls=['typed_story_scene_join:test_registered_join_review','typed_story_scene_join:test_source_prop_inventory_across_cut_not_planner_defaults','typed_story_scene_join:test_noncontiguous_source_order_and_editorial_gap'],faults=['typed_story_scene_join:test_registered_join_review','typed_story_scene_join:test_narration_and_transition_scope','typed_story_scene_join:test_source_prop_inventory_across_cut_not_planner_defaults','typed_story_scene_join:test_noncontiguous_source_order_and_editorial_gap']) for i,p in [('TSC-01','exact typed source independently compiled local scenes'),('TSC-02','no source location transport/metrics/narration or render approval')]]
