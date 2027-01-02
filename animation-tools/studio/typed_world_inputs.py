"""Original per-scene world and prop review references for typed stories.

These are source declarations only. Callers reconstruct the department orders
from the original comparison. No packet is an approval or a world producer.
"""
from pathlib import Path

from studio import chapter_department_orders as DO, project_factory as PF
from studio import typed_state_requests as state, typed_wind_requests as TW

PC, W, need = TW.PC, TW.W, TW.need
FIELD = 'typed_world_inputs'
PREFIX = 'w-'
ROLES = {*TW.ROLES.values(),state.REVIEW}
REQUIRED = ROLES - TW.OPTIONAL


def validate_spec(s):
    if FIELD not in s:
        return
    need(s.get('typed_scene_source_authority') is True and s.get('typed_scene_pipeline') is True
         and type(s.get('source')) is dict and s['source'].get('format')=='typed-text'
         and 'department_profile' in s
         and 'typed_scene_design_profile' in s and not {TW.FIELD,state.FIELD,'wind_authoring',
             'world_directives','scene_native_world'}.intersection(s),
         'separate typed departmental worlds required without singleton sources')
    need(type(s[FIELD]) is list and len(s[FIELD])>1,'ordered local world inputs required')


def _scenes(orders):
    rows = orders['scenes']
    need(orders['format']==DO.FORMAT and orders['profile']['source_mode']=='typed-text'
         and orders['production_blocking'] is True and orders['execution_authorized']
         is orders['provider_authorized'] is orders['production_release'] is False
         and orders['orders_sha256']==DO.X.sha({k:v for k,v in orders.items() if k!='orders_sha256'})
         and type(rows) is list and len(rows)>1 and len({r['scene'] for r in rows})==len(rows)
         and all(PC.ident(r['scene']) and PC.hash_ok(r['source_plan_sha256']) for r in rows),
         'current separate original scene orders required')
    return rows


def _entries(rows,home):
    """Bind the full ordered role group so even optional omissions change its labels."""
    home = Path(home).resolve()
    paths,hashes,labels,scenes = set(),set(),set(),set()
    result = []
    for n,row in enumerate(rows):
        PC.exact(row,'scene source_plan_sha256 inputs','typed world')
        scene,refs = row['scene'],row['inputs']
        need(PC.ident(scene) and scene not in scenes and PC.hash_ok(row['source_plan_sha256'])
             and type(refs) is dict and REQUIRED<=refs.keys()<=ROLES,
             'missing, duplicate or foreign world scene or role')
        scenes.add(scene)
        # The compact prefix leaves space for native role labels under the
        # factory's 64-character stage ID limit. Original full hashes remain
        # required by the factory, frozen entry and ordinary worker grants.
        token = PREFIX+PC.digest([n,row])[:24]+'-'

        def collect(name,ref,*,department):
            label = token+name
            path = Path(ref['path'])
            need(department=='world' and label not in labels and PF.ID.fullmatch('src-'+label)
                 and path.is_absolute() and str(path)==ref['path'] and path.is_relative_to(home)
                 and path.resolve()==path and path.is_file() and path.stat().st_nlink==1
                 and path.stat().st_size<=W.MAX_JSON_BYTES and ref['path'].casefold() not in paths
                 and ref['sha256'] not in hashes,'world sources must be distinct local JSON files')
            labels.add(label)
            paths.add(ref['path'].casefold())
            hashes.add(ref['sha256'])
            result.append((label,ref))

        TW._attach(refs,collect,ROLES)
    return result


def prepare(s,home,files):
    if FIELD in s:
        validate_spec(s)
        for label,ref in _entries(s[FIELD],home):
            PC.strict(files.read(ref,label))


def attach(s,orders,home,source_stage):
    """Use only the factory's independently recomputed orders, before signing."""
    if FIELD not in s:
        return
    validate_spec(s)
    scenes = _scenes(orders)
    need(len(scenes)==len(s[FIELD]) and all(type(r) is dict and r.get('scene')==scene['scene']
         and r.get('source_plan_sha256')==scene['source_plan_sha256']
         for r,scene in zip(s[FIELD],scenes)), 'changed order, plan or missing world scene')
    for label,ref in _entries(s[FIELD],home):
        source_stage(label,ref,department='world')


def roots(graph,home,orders):
    """Return {scene: {role: [source stage IDs]}} only for a complete frozen set."""
    scenes = _scenes(orders)
    by,out,_,_,selected,guards = graph
    groups,labels,other,paths = {},[],set(),set()
    for sid,stage in by.items():
        tags = [str(a.get('is','')).removeprefix('exact caller-pinned ')
                for a in stage.get('assets',{}).values() if isinstance(a,dict)]
        label = sid[4:] if sid.startswith('src-') else ''
        world = sid.startswith('src-'+PREFIX)
        need(world==any(t.startswith(PREFIX) for t in tags)
             and not any(t==role or t.startswith(role+'-') for t in [label,*tags] for role in ROLES),
             'hidden or singleton world source in a multi-scene graph')
        if not world:
            other.update(o.get('hash') for o in out[sid] if o.get('source'))
            paths.update(o['path'].casefold() for o in out[sid] if o.get('source'))
            continue
        token,sep,name = label[len(PREFIX):].partition('-')
        key = name if name in ROLES else name.rpartition('-')[0]
        need(sep and len(token)==24 and key in ROLES and not selected[sid] and not guards[sid]
             and len(out[sid])==1,'unknown or selected world source')
        members = groups.setdefault(token,{}).setdefault(key,[])
        need(name==TW._label(key,len(members)) and (not members or key in TW.MANY),
             'repeated or out-of-order world role')
        members.append(sid)
        labels.append(label)

    need(len(groups)==len(scenes),'missing or extra world source group')
    # Every qualified label already includes its native member suffix.
    # Check the complete stage shape and live bytes using the ordinary verifier.
    actual = TW._roots(graph,home,labels)
    rows,result = [],{}
    for scene,roles in zip(scenes,groups.values()):
        refs = {}
        for key,ids in roles.items():
            group = []
            for sid in ids:
                o, = out[sid]
                need(actual.get(sid[4:])==[sid] and o['hash'] not in other
                     and o['path'].casefold() not in paths
                     and TW.RUN.stage_artifact_ids(by[sid],home)==[o['id']],
                     'aliased world source or foreign source ID')
                group.append(dict(path=o['path'],sha256=o['hash']))
            refs[key] = group if key in TW.MANY else group[0]
        rows.append(dict(scene=scene['scene'],source_plan_sha256=scene['source_plan_sha256'],inputs=refs))
        result[scene['scene']] = roles
    need(labels==[label for label,_ in _entries(rows,home)],
         'world role, scene, order or original pin changed')
    return result


def verify_prepared(spec,report,home,current):
    """Called after the factory and department orders have been replayed."""
    original = spec['factory']
    inputs = {k:v for k,v in current['inputs'].items() if k.startswith(PREFIX)}
    if FIELD not in original and not inputs:
        return
    def read(label):
        return PC.strict(PF.ref_bytes(report['outputs'][label],home,label))
    fs = read('factory-spec.json')
    need(spec['mode']=='typed-text' and FIELD in original and FIELD in fs
         and PC.canon(original[FIELD])==PC.canon(fs[FIELD]),'world inputs differ from original entry')
    validate_spec(fs)
    graph = PC.project_structure(current['project'],TW.RUN.PL.POLICY,PC.ROOT,Path(home).resolve())
    roots(graph,home,read('department-orders.json'))
    expected = {k:dict(r,stage='src-'+k,id=graph[1]['src-'+k][0]['id'])
                for k,r in _entries(original[FIELD],home)}
    need(inputs==expected,'changed original world source roster')
