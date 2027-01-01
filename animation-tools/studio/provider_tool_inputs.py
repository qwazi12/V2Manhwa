"""Explicit original tool pins for the typed-story factory.

The factory hashes each supplied file through its existing given-source path.
A declaration is never a source signature, a tool validation, or permission
to use a provider. Only the runner can verify those separate requirements.
"""
from pathlib import Path
import re

from series.original_source_record import ORIGIN
from studio import production_contract as PC, provider_tool_validation as V

FIELD = 'provider_tool_inputs'
ROOTS = {k:'src-'+k+'-input' for k in V.ROLES}
KINDS = frozenset(k for _,k in V.ROLES.values())
need = PC.need


def validate_spec(spec):
    if FIELD not in spec:
        return
    pins = spec[FIELD]
    need(spec.get('typed_scene_source_authority') is True and spec.get('typed_scene_pipeline') is True
         and type(spec.get('source')) is dict and spec['source'].get('format')=='typed-text'
         and 'typed_scene_design_profile' in spec
         and 'chapter_design_tools' not in spec, 'provider tool inputs require original typed story setup')
    need(type(pins) is dict and pins and pins.keys() <= V.ROLES.keys(),
         'explicit original tool pins by provider role required')
    for k,ref in pins.items():
        need(type(ref) is dict and set(ref)=={'path','sha256'} and PC.hash_ok(ref['sha256'])
             and isinstance(ref['path'],str), 'exact original path and digest required for '+k)
    profile = spec['typed_scene_design_profile']
    paths = {ref['path'].casefold() for ref in pins.values()}
    ids = {(V.ROLES[k][1], Path(ref['path']).stem.casefold()) for k,ref in pins.items()}
    need(len(paths)==len(ids)==len(pins) and type(profile) is dict and isinstance(profile.get('path'),str)
         and profile['path'].casefold() not in paths, 'duplicate provider input, artifact or profile alias')


def verify_report(entry, spec):
    """Re-pinning a generated project cannot replace or omit an original."""
    original = entry['factory']
    need(('chapter_design_tools' in original)==('chapter_design_tools' in spec)
         and original.get('chapter_design_tools')==spec.get('chapter_design_tools'),
         'chapter tool inputs differ from original entry')
    need((FIELD in original)==(FIELD in spec) and original.get(FIELD)==spec.get(FIELD),
         'provider tool inputs differ from original entry')
    if FIELD in original:
        need(entry['mode']=='typed-text' and original.get('typed_scene_source_authority') is True,
             'provider tool inputs outside typed setup')
        validate_spec(spec)


def _path(f, home):
    p = Path(f)
    need(p.is_absolute() and str(p)==f and (p.is_relative_to(home) or p.is_relative_to(PC.ROOT))
         and p.resolve()==p and p.is_file() and p.stat().st_nlink==1
         and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',p.stem),
         'unique original provider file and plain artifact name required')
    return p


def _role(k, req):
    dept,kind = V.ROLES[k]
    source = req.get(k+'-input')
    proof = req.get(k)
    need(source and source.mode=='source' and source.department==dept and not source.many
         and source.kinds==((kind,1),) and proof and proof.mode=='production'
         and proof.department==dept and proof.kinds==((V.KIND,1),) and proof.direct==(source.id,),
         'no exact original and validation contract for '+k)


def attach(spec, project, setup, home, source_stage):
    """Attach only named originals. Never consult a default tool or copy a pin."""
    if FIELD not in spec:
        return
    validate_spec(spec)
    work = (setup or {}).get('character_work',{})
    need(work.get('status')=='WORK_ORDERS_ONLY' and work['source_mode']=='typed-text'
         and project['source']['origin']==ORIGIN and 'character_order_scope' in project,
         'current typed production choices and character roster required for provider tools')
    req = PC.requirements('typed-text',cast=sorted(work['actors']),rates=work['rates'],**work['profile'])
    pins = spec[FIELD]
    # A character dispatch may already name the executable. Its digest
    # constrains a supplied tool, but never creates a missing source.
    if 'design-tool-provider-executable' in pins:
        from studio import project_factory as PF
        profile = PC.strict(PF.ref_bytes(spec['typed_scene_design_profile'],home,'typed design profile'))
        pin = pins['design-tool-provider-executable']['sha256']
        if 'model' in profile:
            need(profile['model']['executable_sha256']==pin,'design tool differs from character model')
        if 'character' in profile.get('departments',{}):
            need(profile['departments']['character']['tool_sha256']==pin,'design tool differs from character work')
    for k in sorted(pins):
        _role(k,req)
        dept,kind = V.ROLES[k]
        p = _path(pins[k]['path'],home)
        need(all(st['id']!=ROOTS[k] and not (st.get('kind')==kind and st['department']==dept)
                 and all(str((PC.ROOT/f).resolve()).casefold()!=str(p).casefold() for f in st.get('files',()))
                 for st in project['stages']), 'repeated provider role or source path')
        source_stage(k+'-input',pins[k],kind,given=True,department=dept)


def bindings(project, by, out, home, roles=None):
    """Check factory declarations without opening any tool or issuing a proof."""
    declared = {sid for sid,st in by.items() if sid in ROOTS.values() or st.get('kind') in KINDS}
    if not declared:
        return {}
    need(project.get('source',{}).get('origin')==ORIGIN and 'character_order_scope' in project
         and declared <= set(ROOTS.values()), 'unexpected provider source in typed setup')
    result = {}
    ids = set()
    for k,sid in ROOTS.items():
        if sid not in declared:
            continue
        if roles is not None:
            _role(k,roles)
        dept,kind = V.ROLES[k]
        role = k+'-input'
        st = by[sid]
        need(len(out[sid])==1 and out[sid][0].get('source') and PC.hash_ok(out[sid][0].get('hash')),
             'single pinned provider source required for '+role)
        item, = out[sid]
        path = item['path']
        p = _path(path,home)
        need(item['kind']==kind and item['id']==kind+':'+p.stem
             and item['id'].casefold() not in ids
             and st==dict(id=sid,kind=kind,department=dept,files=[path],
                          assets={path:{'is':'exact caller-pinned '+role,'sha256':item['hash']}})
             and sum(x['path'].casefold()==path.casefold() for rows in out.values() for x in rows)==1,
             'foreign, aliased or draft original tool for '+role)
        ids.add(item['id'].casefold())
        result[role] = [sid]
    return result


def verify(project, scope, by, out, home, req):
    """Reject hidden, swapped or extra typed roots on metadata resume."""
    if set(ROOTS.values()).isdisjoint(by) and (scope['source_mode']!='typed-text'
                                               or 'character_order_scope' not in project):
        return
    need(scope['source_mode']=='typed-text','typed provider inputs cannot be chapter tools')
    expected = bindings(project,by,out,home,req)
    given = {k+'-input' for k in V.ROLES}
    need({k:v for k,v in scope['bindings'].items() if k in given}==expected,
         'provider input bindings differ from the typed factory roots')


def attach_chapter(tools,home,source_stage):
    """The legacy roster is limited to design. Scoped roots keep distinct consumers."""
    from assets import chapter_scene_design_dispatch as CSD
    need(type(tools) is dict,'exact chapter design tool roster required')
    if set(tools)==set(CSD.TOOL):
        for kind in CSD.TOOL:
            source_stage(kind,tools[kind],kind,given=True)
        return
    need(set(tools)==set(V.ROLES),'exact scoped chapter provider tool roster required')
    seen,ids=set(),set()
    for key in sorted(tools):
        dept,kind=V.ROLES[key]
        ref=tools[key]
        need(type(ref) is dict and set(ref)=={'path','sha256'} and type(ref['path']) is str
             and PC.hash_ok(ref['sha256']),'expected exact tool pin for '+key)
        path=_path(ref['path'],home)
        normalized=str(path).casefold()
        i=(kind,path.stem.casefold())
        need(normalized not in seen and i not in ids,'repeated chapter tool or file')
        seen.add(normalized)
        ids.add(i)
        source_stage(key+'-input',ref,kind,given=True,department=dept)


def chapter_tools(by,owners,pins,home,*,current=None):
    """Resolve all scoped chapter roles. Never infer a role from path or kind."""
    declared={sid for sid,st in by.items() if sid in ROOTS.values() or st.get('kind') in KINDS}
    if not declared.intersection(ROOTS.values()):
        need(not any(by[s].get('department')!='intake' for s in declared),'unscoped chapter tool')
        return None
    need(declared==set(ROOTS.values()),'incomplete or ambiguous chapter tool scope')
    found={}
    seen=set()
    for key,sid in ROOTS.items():
        dept,kind=V.ROLES[key]
        st=by[sid]
        rows=[(i,o) for i,(s,o) in owners.items() if s==sid]
        need(len(rows)==1,'exact chapter tool declaration required')
        i,o=rows[0]
        path=o['path']
        need(o.get('source') and o['kind']==kind and PC.hash_ok(o.get('hash'))
             and st==dict(id=sid,department=dept,kind=kind,files=[path],
                assets={path:{'sha256':o['hash'],'is':'exact caller-pinned '+key+'-input'}})
             and i in pins and pins[i]['kind']==kind and pins[i]['id']==i
             and pins[i]['sha256']==o['hash'] and path.casefold() not in seen,
             'wrong original chapter tool '+key)
        seen.add(path.casefold())
        proof='auto-'+key
        stage=dict(id=proof,department=dept,needs=[sid],inputs=[i],guard_inputs=[],
                   run=['{py}',V.WORKER,V.MODE],makes=[V.declaration(proof,key)])
        V.validate_inputs(stage,by,[i],home)
        if current is not None:
            need(current(i,kind)==pins[i],'outside current chapter source grant '+key)
        found[key]=pins[i]
    need({i for i,p in pins.items() if p['kind'] in KINDS}=={v['id'] for v in found.values()},
         'foreign or repeated chapter tool')
    return found


def environment_roles():
    from world import native_environment_intent as NEI
    return {k:('art-' if k in ('provider-executable','provider-config') else 'environment-tool-')+k
            for k in NEI.TOOL}


def environment_tools(scoped):
    need(scoped and set(scoped)==set(ROOTS),'original environment tool roles required')
    return {k:scoped[v] for k,v in environment_roles().items()}
