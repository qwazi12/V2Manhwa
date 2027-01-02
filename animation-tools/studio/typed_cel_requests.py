"""Declare ordinary native drawing jobs after signed typed preview replay.

The original project owns the painter descriptor. This adapter only binds
metadata to closed department orders. It cannot sign, run or dispatch jobs.
"""
from pathlib import Path

from motion import worker as W
from studio import chapter_visual_requests as VR, typed_sound_requests as S
from studio import typed_preview_acceptance as A

PC, RUN, DG, TP, DS, need = S.PC, S.RUN, S.DG, S.TP, S.DS, S.need
FIELD = 'typed_painter_model'
ROLE = 'painter-model'
ROOT = 'src-'+ROLE
INTENT = 'native-obligation-intent'
JOBS = 'cel-jobs'
KINDS = {INTENT, VR.PC.JOB_KIND}


def validate_spec(spec):
    if FIELD not in spec:
        return
    ref = spec[FIELD]
    need(spec.get('typed_scene_source_authority') is True and spec.get('typed_scene_pipeline') is True
         and spec.get('source',{}).get('format')=='typed-text' and 'department_profile' in spec
         and 'typed_scene_design_profile' in spec and type(ref) is dict
         and set(ref)=={'path','sha256'} and type(ref['path']) is str
         and Path(ref['path']).suffix=='.json' and PC.hash_ok(ref['sha256']),
         'one original typed painter descriptor with an exact path and digest required')


def verify_report(entry,spec):
    original = entry['factory']
    need((FIELD in original)==(FIELD in spec) and original.get(FIELD)==spec.get(FIELD),
         'painter model differs from original entry')
    validate_spec(spec)


def _descriptor(path, digest):
    p = Path(path)
    need(p.is_absolute() and p.resolve()==p and p.suffix=='.json' and p.is_file()
         and p.stat().st_nlink==1 and not p.stat().st_mode & 0o111,
         'unique non-executable painter metadata required')
    actual, raw = W.regular(path,ROLE,capture=True)
    doc = W.exact_json(raw,ROLE)
    need(actual==digest and type(doc) is dict and doc.get('format')==VR.PC.CEL.MODEL
         and set(doc)=={'format','provider','model','version','adapter'}
         and all(type(v) is str and v.strip() for v in doc.values()),
         'wrong or changed current painter model')


def attach(spec,source_stage):
    if FIELD in spec:
        validate_spec(spec)
        ref = spec[FIELD]
        source_stage(ROLE,ref,department='drawing')
        _descriptor(ref['path'],ref['sha256'])


def model(graph,home):
    by,out = graph[:2]
    if ROOT not in by:
        return None
    o, = out[ROOT]
    f = o['path']
    need(o.get('source') and o['kind']=='data' and PC.hash_ok(o['hash'])
         and Path(f).is_relative_to(Path(home).resolve())
         and by[ROOT]==dict(id=ROOT,department='drawing',kind='data',files=[f],
             assets={f:{'sha256':o['hash'],'is':'exact caller-pinned '+ROLE}})
         and sum(x['path'].casefold()==f.casefold() for items in out.values() for x in items)==1,
         'expected the original distinct painter model source')
    _descriptor(f,o['hash'])
    return VR.evidence_id('painter_model',o['id'])


def batch(project,home,graph,scope,orders,batches):
    """Resumed DB.preview declarations only. The caller replays actual evidence."""
    home = Path(home).resolve()
    by,out,_,_,selected,guards = graph
    profile = orders['profile']
    need(graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
         and scope['project_sha256']==PC.digest(project)
         and scope['source_mode']==profile['source_mode']=='typed-text'
         and scope['rates']==profile['rates']==list(VR.RATES)
         and scope['audio_mode']==profile['audio_mode']=='wordless'
         and not set((ROLE,JOBS,INTENT)).intersection(scope['bindings']),
         'original wordless typed drawing graph required')
    row, = scope[TP.FIELD]
    scene, = orders['scenes']
    TP.verify_scope(project,scope,home,graph)
    TP._match_scene(row,scene,profile)
    rules = DS.contract(scene,profile)
    guides = A.V.guide_ids(graph,[row])
    roots = A.V.sources(project,home,graph,scope)
    expected = A.selection(graph,orders,batches,guides,roots)
    preview, = batches
    owners = {o['id']:s for s,items in out.items() for o in items}
    geometry = TP._geometry(row,graph,scope['bindings'])
    def one(kind):
        sid, = [s for s,items in out.items() if row['motion'] in selected[s]
                and any(o['kind']==kind for o in items)]
        rec, = out[sid]
        need(not by[sid].get('diagnostic'), 'diagnostic local '+kind)
        return rec['id']
    def actors(role):
        return [out[geometry[role+'@'+a][0]][0]['id'] for a in row['actors']]
    local = {k:row[k] for k in ('scene','plan','stage','motion','camera')}
    packs = [i for i,(_,o) in selected[row['stages']['actor_binding']].items() if o['kind']=='asset-pack']
    local.update(rigs=actors('skeleton'),articulations=actors('articulation'),packs=packs,
                 shot_plan=one('shot-plan'),sound_plan=one(S.ROLE),render_mode=profile['render_mode'])
    sound = by[owners[local['sound_plan']]]
    visibility = one('actor-visibility')
    vs = owners[visibility]
    need(sound['run']==S.CS.sound_plan_command(sound,out)
         and list(selected[vs])==[row['motion'],row['camera'],*local['rigs']]
         and set(guards[vs])==set(local['articulations']) and len(packs)==len(row['actors'])>0,
         'wrong scene visibility, sound or actor roster')
    evidence = dict(xsheet=one('xsheet'),picture=one('picture-plan'),guide=guides[0],
                    preview_accepts=preview['acceptance_guard_ids'])
    source = model(graph,home)
    if source:
        evidence['painter_model'] = source
    bound = dict(geometry,shots=[owners[local['shot_plan']]],exposure=[owners[evidence['xsheet']]],
                 picture=[owners[evidence['picture']]],guides=[owners[guides[0]]])
    bound.update({'asset-pack@'+a:[owners[i]] for a,i in zip(row['actors'],packs)})
    bound.update({k:v for k,v in preview['bindings'].items() if k.startswith('preview-acceptance@')})
    bound.update({'actor-visibility':[vs],S.ROLE:[sound['id']],ROLE:[ROOT]})
    pending = []
    def add(loc,label,mode,ids,guard,params):
        name = JOBS if mode=='jobs' else INTENT
        order, = [o for o in scene['orders'] if o['role']==name]
        deps = DS._active(order,rules,bound)
        need(loc==row['scene'] and params==dict(scoped=True) and order['applicable']
             and mode==DS._mode(order) and rules[name].mode=='production'
             and ids==[out[bound[k][0]][0]['id'] for k in deps['inputs']]
             and guard==[out[bound[k][0]][0]['id'] for k in deps['guards']],
             'different local visual order or guard selection')
        if name==JOBS:
            # Visibility is a required ancestor, never a selected drawing
            # input. Keep all six independent preview guards as well.
            need(set(guard)==set(expected) and source, 'missing exact current preview or painter model')
            guard = [*guard,visibility]
        sid = DS._params(order,scene)['output_id']
        parents = [owners[i] for i in ids+guard]
        need(len(parents)==len(set(parents)), 'ambiguous local drawing parents')
        pending.append(dict(id=sid,mode=mode,inputs=ids,needs=parents,params=dict(params,output_id=sid)))
        bound[name] = [sid]
        return sid
    result = VR.extend_local_requests(add,row['scene'],row['runtime_plan'],local,evidence)
    need(not result['production_release'] and not result['can_execute']
         and [q['mode'] for q in pending]==[INTENT,*(['jobs'] if source else [])],
         'incomplete native drawing request')
    existing = [q for q in pending if q['id'] in by]
    requests = [q for q in pending if q['id'] not in by]
    need(pending==existing+requests and {q['id'] for q in existing}==
         {s for s,items in out.items() if any(o['kind'] in KINDS for o in items)},
         'unmatched or premature drawing producer')
    if existing:
        at = list(by).index(existing[0]['id'])
        prefix = dict(project,stages=project['stages'][:at])
        replay = DG.extend(prefix,existing,home)['project']
        need(replay['stages']==project['stages'][:at+len(existing)], 'changed native drawing history')
    doc = DG.extend(project,requests,home)['project'] if requests else project
    final = PC.project_structure(doc,RUN.PL.POLICY,PC.ROOT,home)
    for name in (INTENT,JOBS):
        if name in bound:
            order, = [o for o in scene['orders'] if o['role']==name]
            DS._check_edges(order,DS._active(order,rules,bound),bound,final)
    holds = [dict(scope=row['scene'],reason=reason) for reason in result['holds']]
    return doc,requests,holds
