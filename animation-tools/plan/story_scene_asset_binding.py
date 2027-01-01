"""Exact source-scoped global intrinsic asset bindings for typed scene drafts.

Derive hashes from selected current numeric rig and intrinsic prop documents,
never from a hand-typed hash roster. No art, calibration or transport authority.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from plan import story_scene_jobs as J,story_scene_jobs_record as JR
from motion import worker as W,layout as ML,stage as ST
from character import skeleton as SK
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
from studio import role_output as RO

WORKER='plan/story_scene_asset_binding.py';KIND=MODE='typed-story-scene-asset-binding';RULES=KIND+'-record-1'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid source scene asset binding id');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))

def roles(kinds):
    q=Counter(kinds);n=q.pop('skeleton',0)
    return n>0 and q==Counter({JR.KIND:1,'data':1})

def requirements(roster):
    assets=roster['source_assets']['assets']
    return dict(format='typed-story-scene-asset-requirements-1',jobs_sha256=roster['roster_sha256'],asset_roster_sha256=roster['source_assets']['asset_roster_sha256'],
        actors=[dict(entity=x['entity'],source=x['source_identity'],scenes=[q['scene'] for q in x['occurrences']],numeric_rig_character=x['entity'],required=['EXACT_CURRENT_SKELETON_BYTES','INDEPENDENT_SOURCE_CHARACTER_DESIGN_AND_METRIC_CALIBRATION']) for x in assets if x['kind']=='character'],
        props=[dict(entity=x['entity'],source=x['source_identity'],scenes=[q['scene'] for q in x['occurrences']],required=['EXACT_INTRINSIC_SHAPE_MASS_MATERIAL_DOCUMENT','INDEPENDENT_SOURCE_PROP_DESIGN_AND_METRIC_MATERIAL_CALIBRATION']) for x in assets if x['kind']=='prop'],
        required_input_kinds=[JR.KIND,'data','skeleton'],authority='DOCUMENTARY_PROCUREMENT_ONLY',production_blocking=True)

def prop_scope(doc,expected):
    need(type(doc) is dict and set(doc)=={'format','props'} and doc['format']=='metric-prop-geometry-1' and type(doc['props']) is dict and set(doc['props'])==set(expected),'exact all-source intrinsic prop geometry roster required')
    for i,p in doc['props'].items():
        need(type(p) is dict and set(p) in ({'shape','mass','source'},{'shape','mass','source','material'}),'unsupported scene-independent intrinsic prop geometry '+i)
        ML.text(p['source'],i+' source');ML.prop_size(p['shape'],i)
        mass=ML.keys(p['mass'],('value','source'),(),i+' mass');ML.text(mass['source'],i+' mass source');need(ML.num(mass['value'],i+' mass')>0,'positive prop mass required')
        if 'material' in p:ST.prop_material(p['material'])
    return doc['props']

def pure_binding(roster,ribs,prop_doc):
    req=requirements(roster);actors={x['entity'] for x in req['actors']};expected_props={x['entity'] for x in req['props']}
    need(type(ribs) is dict and set(ribs)==actors,'exact all-source character rig roster required')
    for i,raw in ribs.items():
        d=W.exact_json(raw,'global numeric rig');need(d.get('character')==i and d.get('fixture') is True and not SK.problems(d),'exact fixture numerical source character rig required; actual nonfixture source design/calibration separately held '+i)
    props=prop_scope(prop_doc,expected_props)
    # Exact current bytes, not producer-provided hashes.
    return dict(format=J.ASSET_BINDING,jobs_sha256=roster['roster_sha256'],asset_roster_sha256=req['asset_roster_sha256'],
        actors={i:W.sha(b) for i,b in sorted(ribs.items())},props={i:W.sha(W.canon(p)) for i,p in sorted(props.items())})

def derive(m,c,rec,s,g):
    from gateset import Ctx
    need(m.source_ok(),'current exact owner source authorization required')
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact selected scene jobs, global prop data and all current numeric rigs required')
    ji=next(i for i in ids if rec[i][1]['kind']==JR.KIND);pi=next(i for i in ids if rec[i][1]['kind']=='data')
    need(not rec[pi][1]['parents'] and not PC.guarded(rec[pi][1]),'intrinsic prop geometry must be current selected source-root data')
    rows=JR.gate(Ctx(c.root,c.project,rec[ji][0],m=m,id=ji));need([(x['rule'],x['verdict']) for x in rows]==[('TSJ-01','PASS'),('TSJ-02','NEEDS REVIEW')],'exact current source scene jobs replay refused')
    j=W.exact_json(rec[ji][0].read_bytes(),'current scene jobs');roster=j['roster'];ribs={};refs={}
    for i in ids:
        a=rec[i][1]
        if a['kind']!='skeleton':continue
        raw=rec[i][0].read_bytes();d=W.exact_json(raw,'current numerical skeleton');who=d.get('character')
        need(type(who) is str and who not in refs and W.sha(raw)==a['sha256'] and a['draft'],'duplicate or non-diagnostic current numeric actor rig')
        # Either a diagnostic fixture root, or exact typed adoption from one
        # current source-root. No external sheet/asset authority is inferred.
        ps=[p['id'] for p in a['parents'] if rec[p['id']][1]['kind']!='code']
        if ps:
            need(len(ps)==1 and rec[ps[0]][1]['kind']=='data' and not rec[ps[0]][1]['parents'] and not PC.guarded(rec[ps[0]][1]) and rec[ps[0]][1]['sha256']==a['sha256'],'numeric rig not exact selected source-root bytes')
        need(not [p for p in PC.guarded(a) if rec[p][1]['kind']!='code'],'guard-only numeric rig source forbidden')
        ribs[who]=raw;refs[who]=PC.pin(a)
    pdoc=W.exact_json(rec[pi][0].read_bytes(),'global intrinsic source prop geometry')
    b=pure_binding(roster,ribs,pdoc)
    return dict(format=RULES,jobs=PC.pin(rec[ji][1]),source=j['source'],reading=j['reading'],source_event=m.d['source']['event'],
        requirements=requirements(roster),binding=b,rigs=refs,prop_geometry=PC.pin(rec[pi][1]),
        authority='EXACT_DIAGNOSTIC_SOURCE_ASSET_BYTES_NOT_APPROVED_DESIGN_OR_CALIBRATION',production_blocking=True)

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong source asset binding declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic global asset binding declaration required')
    return hits[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=MODE,diagnostic=True,code_only=True):
    need(mode==MODE and diagnostic is True and type(code_only) is bool,'diagnostic source asset binding only')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards)==d,'source asset inputs changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'source asset metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(mode=mode,diagnostic=True,output={**declared,'sha256':W.sha(b)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact all-source intrinsic asset bytes and selected current numeric source records; no art or metric approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='registered current source scene jobs and actual asset byte replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is True,'global asset binding must stay diagnostic draft')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale global asset record')
        o=declaration(c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong exact global asset binding output path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','global asset binding current replay differs')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current global asset ancestry changed')
        return [row('TSAB-01','PASS','exact source identity and selected current numerical rig/prop bytes'),row('TSAB-02','NEEDS REVIEW','source character design/rig and prop design/material calibration authority, metric placement and physical transport independently owed')]
    except (Exception,SystemExit) as e:return [row('TSAB-01','FAIL',e)]

REGISTRY=[dict(id=i,family='typed-source-scenes',department='planning',purpose=p,applies_to=['studio'],inputs=[JR.KIND,'data','skeleton',KIND],unit='artifact',tolerance='exact source role and current selected intrinsic bytes; no inferred calibration',tolerance_source='current independent source scene job and actual asset input replay',severity='blocking',checker=WORKER+':gate',controls=['typed_story_scene_factory:test_two_actual_factory_scene_asset_binding'],faults=['typed_story_scene_factory:test_two_actual_factory_scene_asset_binding']) for i,p in [('TSAB-01','exact all-source scene asset binding from selected current numerical inputs'),('TSAB-02','source design/calibration and physical state not inferred')]]
