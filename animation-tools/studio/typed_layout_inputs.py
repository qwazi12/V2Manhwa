"""Pin the supplied documentary layout roots before original source registration.

Preparing a source graph never verifies signatures or confers authority. The
current intrinsic packages, source grant, material faces and numeric claims
are checked by the ordinary local review and return workers under their grants.
"""
from pathlib import Path

from motion import worker as W
from studio import project_factory as PF

FIELD = 'typed_layout_inputs'
PREFIX = 'typed-layout-'
READERS = ('reader_pair','reader_roster','reader_protocol','reading_review','reader_attestations')
need = PF.need


def check_spec(fs):
    if FIELD not in fs:
        return
    need(fs.get('typed_scene_source_authority') is True and fs.get('typed_scene_pipeline') is True
         and type(fs.get('source')) is dict and fs['source'].get('format')=='typed-text'
         and all(type(fs.get(k)) is dict for k in READERS)
         and set(fs['reader_protocol'])=={'commitments','reveals'}
         and all(fs.get(k) is None for k in ('metric_constraints','metric_layout','adaptive_layout',
                                             'typed_scene_assets','skeletons')),
         'local metric documents require the original typed story and complete reader protocol only')
    need(type(fs[FIELD]) is list and fs[FIELD], 'nonempty pinned layout document list required')


def _refs(fs,home):
    home = Path(home).resolve()
    refs = {}
    for r in fs[FIELD]:
        need(type(r) is dict and set(r)=={'path','sha256'} and type(r['path']) is str
             and W.ishex(r['sha256']), 'exact path and SHA-256 required for each local metric document')
        path = Path(r['path'])
        need(path.is_absolute() and path.is_relative_to(home) and path.suffix.lower()=='.json'
             and str(path)==r['path'] and path.resolve(strict=True)==path and path.is_file()
             and path.stat().st_nlink==1 and path.stat().st_size<=W.MAX_JSON_BYTES,
             'expected independent project-local JSON layout source')
        i, = PF.RUN.stage_artifact_ids(dict(kind='data',files=[str(path)]),home)
        need(i not in refs, 'repeated local metric source')
        refs[i] = r
    return refs


def prepare(fs,home,files):
    if FIELD in fs:
        check_spec(fs)
        for ref in _refs(fs,home).values():
            files.read(ref,'local layout source')


def _label(i):
    return PREFIX+W.sha(i.encode())[:24]


def _check_scene(scene,job,raw_sha,packet_id,docs,shared):
    """Check only the source semantics known before actor/prop approval."""
    from motion import scene_local_metric as LM
    from series import scene_asset_source as SAS
    d = docs[packet_id]
    material = 'environment_materials' in d
    LM.PC.keys(d,'format intent kit binding claims calibrations'+
               (' environment_materials' if material else ''),'typed local packet')
    need(type(d['calibrations']) is list and d['calibrations'], 'missing local calibration documents')
    ids = [packet_id,d['kit'],d['binding'],d['claims'],*d['calibrations']]
    if material:
        ids.append(d['environment_materials'])
    need(all(type(i) is str and i in docs for i in ids) and len(set(ids))==len(ids),
         'missing or aliased local packet input')
    intent = d['intent']
    LM.PC.keys(intent,'raw_source_sha256 scene location local_plan_sha256 metric_request_sha256 '
               'canonical_location actor_intrinsics prop_intrinsics','typed local source intent')
    need(job['scene']==scene['id']==intent['scene'] and job['location']==intent['location']
         and intent['canonical_location']==SAS.OA.entity(raw_sha,job['location'])
         and intent['raw_source_sha256']==raw_sha and intent['local_plan_sha256']==job['plan_sha256']
         and intent['metric_request_sha256']==LM.sha(job['metric_request']),
         'foreign source, scene, local plan or metric work')
    for kind,field in (('actor','rig_sha256'),('prop','intrinsic_sha256')):
        rows = intent[kind+'_intrinsics']
        need(type(rows) is list and all(type(x) is dict for x in rows)
             and [x.get('entity') for x in rows]==job[kind+'_ids'], 'different local asset roster')
        for row in rows:
            who = row['entity']
            need(set(row)=={'entity','canonical',field} and W.ishex(row[field])
                 and row['canonical']==SAS.OA.entity(raw_sha,who)
                 and shared.setdefault(who,row[field])==row[field], 'different local intrinsic identity')

    kit,binding,claims = [docs[i] for i in ids[1:4]]
    LM.PC.keys(binding,'format bindings rig_sha256','local rig mapping')
    mapping = binding['bindings']
    need(binding['format']==LM.LA.LR.FORMAT and type(mapping) is dict and mapping
         and set(mapping)==set(job['actor_ids']) and all(type(v) is str and v for v in mapping.values())
         and len(set(mapping.values()))==len(mapping)
         and binding['rig_sha256']=={name:shared[who] for who,name in mapping.items()},
         'missing or mismatched local rig commitment')
    required = set('format source clearance_m objects surfaces anchors routes default_facing action_bindings'.split())
    need(required<=set(kit)<=required|{'supported_surfaces','passive_supports'}
         and kit.get('format')==LM.LA.LA.FORMAT and type(kit.get('surfaces')) is dict
         and type(kit['action_bindings']) is dict and set(kit['action_bindings'])<=set(job['action_ids'])
         and set(kit['surfaces'])=={s['id'] for p in scene['plan']['places'] for s in p['surfaces']},
         'missing or foreign local layout kit')
    LM.PC.keys(claims,'format fields','local layout claims')
    need(claims['format']==LM.LA.CLAIMS and type(claims['fields']) is list and claims['fields']
         and all(type(x) is dict for x in claims['fields'])
         and {x.get('calibration') for x in claims['fields']}==set(d['calibrations']),
         'different local claim calibration roster')
    clean = {}
    for i in d['calibrations']:
        cal = docs[i]
        need(cal.get('format')==LM.LA.CAL and cal.get('scene_intent')==intent,
             'foreign local calibration document')
        clean[i] = {k:v for k,v in cal.items() if k!='scene_intent'}
    # Actual intrinsic prop geometry comes only from its approved binding.
    if not job['prop_ids']:
        LM.LA.claim_scope(scene['source'],kit,binding,dict(props={}),claims,clean)
    owed = any(f['field']=='material' for r in job['metric_request']['roles']
               if r['role'] in ('place','surface') for f in r['source_facts'])
    need(material==owed, 'wrong local material document roster')
    if material:
        mat = docs[ids[-1]]
        LM.PC.keys(mat,'format scene_intent plan_sha256 kit_sha256 faces','local material input')
        need(mat['format']==LM.Q.MATERIAL_DOC and mat['scene_intent']==intent
             and mat['plan_sha256']==job['plan_sha256'] and mat['kit_sha256']==LM.sha(kit),
             'foreign local material document')
    return ids


def attach(fs,project,home,source_stage,raws,assembly,jobs):
    if FIELD not in fs:
        return
    from motion import scene_local_metric as LM
    from studio import reader_stage_requests as RS
    check_spec(fs)
    need(assembly and jobs and len(assembly['scenes'])==len(jobs['scenes'])>0
         and RS.prepared_bindings(project,home).get('reading-comparison')==[RS.READ],
         'local layout requires the native reader chain and complete local scene plans')
    docs, packets, shared, used = {}, {}, {}, set()
    for i,ref in sorted(_refs(fs,home).items()):
        actual = source_stage(_label(i),ref,department='layout')
        need(actual['id']==i, 'layout source identity changed')
        doc = W.exact_json(raws[i],'typed local metric document')
        need(type(doc) is dict, 'layout document object required')
        docs[i] = doc
        if doc.get('format')==LM.PACKET:
            intent = doc.get('intent')
            need(type(intent) is dict and type(intent.get('scene')) is str
                 and intent['scene'] not in packets, 'duplicate or unscoped local packet')
            packets[intent['scene']] = i
    need(set(packets)=={s['id'] for s in assembly['scenes']}, 'exactly one packet per local scene required')
    for scene,job in zip(assembly['scenes'],jobs['scenes']):
        ids = _check_scene(scene,job,fs['source']['ref']['sha256'],packets[scene['id']],docs,shared)
        need(used.isdisjoint(ids), 'shared metric roots across local scenes')
        used.update(ids)
    need(used==set(docs), 'unreferenced local metric document')


def verify_prepared(spec,report,home,current):
    """Compare the factory replay with the original pins, including reader evidence."""
    original = spec['factory']
    roots = {k:r for k,r in current['inputs'].items() if k.startswith(PREFIX)}
    if FIELD not in original and not roots:
        return
    fs = W.exact_json(PF.ref_bytes(report['outputs']['factory-spec.json'],home,'factory'),'factory')
    need(FIELD in original and original[FIELD]==fs.get(FIELD) and spec['mode']=='typed-text'
         and original.get('typed_scene_source_authority') is True and fs['source']['ref']==spec['source']['ref']
         and all(spec.get(k)==fs.get(k) for k in READERS), 'layout inputs or original reader scope changed')
    expected = {}
    for i,r in _refs(original,home).items():
        label = _label(i)
        PF.ref_bytes(r,home,label,capture=False)
        expected[label] = dict(r,id=i,stage='src-'+label)
    need(roots==expected, 'original layout files differ from prepared source declarations')


def verify_selection(graph,docs):
    """Refuse substitutions at continue-scene without opening any source paths."""
    by,out,_,_,selected,guards = graph
    required = {}
    for sid,stage in by.items():
        if not sid.startswith('src-'+PREFIX) and not any(
                str(a.get('is','')).startswith('exact caller-pinned '+PREFIX)
                for a in stage.get('assets',{}).values() if isinstance(a,dict)):
            continue
        root, = out[sid]
        i,path = root['id'],root['path']
        label = _label(i)
        need(sid=='src-'+label and not selected[sid] and not guards[sid] and root.get('source')
             and stage==dict(id=sid,department='layout',kind='data',files=[path],
                             assets={path:{'sha256':root['hash'],'is':'exact caller-pinned '+label}}),
             'foreign original local layout declaration')
        required[i] = root['hash']
    if required:
        from studio.scene_pipeline_requests import Missing
        supplied = {i:env['pin']['sha256'] for i,(_,env) in docs.items()}
        need(supplied.items()<=required.items(), 'substituted local layout source')
        if supplied!=required:
            raise Missing('missing original typed layout inputs')
