"""Prepare exact source documents for the existing design-jobs coordinator.

The profile is evidence, never a permission. Only registered, independently
checked source and plan inputs may activate these declarations. No candidate
dispatch, artwork request, provider selection or signature is made here.
"""
from pathlib import Path

from assets import design_dispatch as DD, design_jobs as DJ, original_authoring as OA
from motion import worker as W
from studio import production_contract as PC, project_factory as PF, run as RUN

need = PC.need
PROFILE, SELECT, INTENT = 'design-work-profile', 'design-selection', 'design-work-intent'
ROOTS = {k:'src-'+k for k in (PROFILE, SELECT, INTENT)}
TOOLS = {'character','prop','location'}
READERS = ('reader-first','reader-second','reader-reveal-register','reader-review')
CONTEXT, WORK = 'character-source-context', 'design-work-orders'
FIELD = 'design_work_inputs'


def character_profile(profile):
    """Keep the old character setup contract. A character model alone has
    no authority over a location or prop. Incomplete scopes remain held."""
    if type(profile) is not dict or 'departments' not in profile:
        return profile
    tools = profile['departments']
    need(type(tools) is dict and tools.keys() <= TOOLS, 'unknown design tool scope')
    for t in tools.values():
        need(type(t) is dict and set(t) == {'tool','model','tool_sha256'}
             and all(type(t[k]) is str and t[k].strip() for k in ('tool','model')) and W.ishex(t['tool_sha256']),
             'explicit department tool, model and executable digest required')
    if 'character' in tools and 'model' in profile:
        m = profile['model']
        need(type(m) is dict and tools['character'] == dict(tool=m.get('tool'), model=m.get('model'),
             tool_sha256=m.get('executable_sha256')), 'different character tool or model')
    return {k:v for k,v in profile.items() if k != 'departments'}


def _intent(profile, actors):
    from studio import character_orders as CO
    base = character_profile(profile)
    need(type(base) is dict and set(base)=={'model','canvas','production'} and 'departments' in profile
         and type(base['production']) is dict and set(base['production'])==CO.PROFILE_FIELDS
         and base['production']['character_mode']=='native-generated' and actors
         and all(a['subject']['source_entity']==i for i,a in actors.items()),
         'native design profile and exact character jobs required')
    dispatch = DD.validate_intent(dict(format=DD.INTENT, model=base['model'], canvas=base['canvas'],
                                  work_jobs=sorted(a['canonical_job'] for a in actors.values())))
    return DJ.intent(W.canon(dict(format=DJ.INTENT, departments=profile['departments']))), dispatch


def _ref(ref, home, label):
    p = Path(ref['path'])
    need(p.suffix.lower()=='.json' and p.is_relative_to(Path(home).resolve()),
         'expected project-local JSON for '+label)
    return PF.ref_bytes(ref,home,label)


def _selection(ids):
    roles = dict(source=ids['source'], source_record=ids[CONTEXT], plan=ids['plan'],
                 original_intent=ids[OA.KIND], readers=[ids[k] for k in READERS],
                 intent=ids[INTENT], candidates=[])
    need(len(set(ids.values())) == len(ids), 'duplicate design predecessor')
    return dict(format=DJ.SELECTION, source_mode='typed-text', roles=roles)


def _preview(project, work, home):
    """Resolve future output names from actual metadata declarations, never
    caller-provided stage IDs. This preview contains no generated input roots."""
    from studio import next_metadata as NM
    raw = PF.canon(project)
    scope = NM.prepared_scope(raw, work, home)
    if 'reading-comparison' not in scope['bindings']:
        return None
    frozen = PC.canon(scope)
    preview = NM.compose_ready(raw, frozen, PC.sha(frozen), home, limit=3)
    by = {s['id']:s for s in preview['project']['stages']}
    bound = preview['scope']['bindings']
    if not all(k in bound for k in ('plan',CONTEXT,OA.KIND)):
        return None
    ids = {}
    for k in ('source','plan',CONTEXT,OA.KIND,*READERS):
        sid, = bound[k]
        ids[k], = RUN.stage_artifact_ids(by[sid], home)
    return ids


def prepare(fs, setup, home, write, hold):
    """Entry callback. Register both documents together before source approval."""
    work = (setup or {}).get('character_work')
    if not work or work['status']!='WORK_ORDERS_ONLY' or work['source_mode']!='typed-text' or (
            work['profile']['character_mode']!='native-generated'):
        return
    need(FIELD not in fs, 'design role bindings are generated from the prepared graph')
    profile = PC.strict(_ref(fs['typed_scene_design_profile'], home, PROFILE))
    missing = TOOLS - set(profile.get('departments', {}))
    if missing:
        return hold(WORK, 'Explicit tool, model and executable digest needed for '+', '.join(sorted(missing)))
    if setup['questions'] or 'typed_scene_design_dispatch' not in fs:
        return hold(WORK, 'Resolve character choices, actor requirements and candidate profile first.')
    intent, dispatch = _intent(profile, work['actors'])
    need(_ref(fs['typed_scene_design_dispatch'],home,'dispatch') == PF.canon(dispatch),
         'candidate roster differs from declared character work')
    raw = PF.canon(fs)
    project = PF.create(raw, PF.sha(raw), home)['project']
    ids = _preview(project,work,home)
    if ids is None:
        return hold(WORK, 'Current reader protocol, one applicable plan and original design intent required.')
    tool = write(INTENT+'.json', intent)
    ids[INTENT], = RUN.stage_artifact_ids(dict(kind='data', files=[tool['path']]), home)
    fs[FIELD] = {INTENT:tool, SELECT:write(SELECT+'.json', _selection(ids))}


def attach(spec, project, setup, home, source_stage):
    """Factory replay of the entry's exact pins before adding data roots."""
    if FIELD not in spec:
        return
    refs = spec[FIELD]
    need(type(refs) is dict and set(refs)=={SELECT,INTENT} and setup and not setup['questions']
         and 'character_order_scope' in project, 'missing or foreign design work scope')
    work = setup['character_work']
    profile = spec['typed_scene_design_profile']
    intent, dispatch = _intent(PC.strict(_ref(profile, home, PROFILE)), work['actors'])
    ids = _preview(project,work,home)
    need(ids is not None and _ref(spec['typed_scene_design_dispatch'],home,'dispatch')==PF.canon(dispatch),
         'unresolved reader protocol, plan or source jobs')
    ids[INTENT], = RUN.stage_artifact_ids(dict(kind='data',files=[refs[INTENT]['path']]), home)
    for k, d in ((INTENT,intent),(SELECT,_selection(ids))):
        need(_ref(refs[k],home,k) == PF.canon(d), 'changed or foreign '+k)
    for k,r in ((PROFILE,profile),*refs.items()):
        source_stage(k,r,department='character-design')


def verify_report(spec, outputs):
    """The report must expose exactly the same generated pins as the factory."""
    expected = {k:outputs[k+'.json'] for k in (SELECT,INTENT) if k+'.json' in outputs}
    need(spec.get(FIELD,{})==expected and (not expected or set(expected)=={SELECT,INTENT}),
         'missing or substituted design work report pins')


def _root(by, out, home, sid):
    o, = out[sid]
    stage = by[sid]
    need(o.get('source') and o['kind']=='data' and not stage.get('diagnostic')
         and stage.get('files') == [o['path']] and (sid not in ROOTS.values()
             or stage['department']=='character-design'), 'foreign design input '+sid)
    return _ref(dict(path=o['path'],sha256=o['hash']),home,sid)


def bindings(by, out, home):
    present = set(by) & set(ROOTS.values())
    if not present:
        return {}
    need(present == set(ROOTS.values()), 'incomplete design work input set')
    for sid in present:
        _root(by,out,home,sid)
    return {k:[v] for k,v in ROOTS.items()}


def _one_dispatch(by):
    """A plan work order must not request the same actor a second time."""
    targets = {o['id'] for st in by.values() for o in st.get('makes', ())
               if o['kind'] in (DJ.KIND, OA.SCENE_WORK)}
    hits = [sid for sid,st in by.items() if targets.intersection(st.get('inputs', ()))
            and RUN.coordinator_mode(st)=='design-art-jobs']
    need(hits==['scene-design-art-jobs'], 'missing or duplicated original candidate dispatch')


def verify(project, scope, home, by, out, *, manifest=None):
    """Recheck source documents as each exact planned identity becomes bound."""
    if 'character_order_scope' not in project or scope['source_mode']!='typed-text' or (
            scope.get('character_mode')!='native-generated'):
        return
    b = scope['bindings']
    roots = bindings(by,out,home)
    need({k:v for k,v in b.items() if k in ROOTS} == roots, 'missing or exchanged design bindings')
    if not roots:
        need(WORK not in b, 'manual design stage cannot replace current scoped choices')
        return
    _one_dispatch(by)
    need([sid for sid,v in out.items() if any(o['kind']==DJ.KIND for o in v)] == b.get(WORK,[]),
         'unbound or duplicate plan design work')
    need({'source',*READERS} <= b.keys(), 'missing exact reader protocol for design')
    def raw(sid):
        return _root(by,out,home,sid)
    def one(k):
        sid, = b[k]
        o, = out[sid]
        return o['id']
    actors = project['character_order_scope']['actors']
    profile = PC.strict(raw(ROOTS[PROFILE]))
    intent, dispatch = _intent(profile, actors)
    need(all(scope[k] == v for k,v in profile['production'].items())
         and raw(ROOTS[INTENT]) == PF.canon(intent)
         and raw('src-scene-design-dispatch') == PF.canon(dispatch),
         'changed production settings, actor jobs or department tools')
    selection = raw(ROOTS[SELECT])
    roles = PC.strict(selection)['roles']
    ids = {k:one(k) for k in ('source',INTENT,*READERS)}
    for key,field in (('plan','plan'),(CONTEXT,'source_record'),(OA.KIND,'original_intent')):
        ids[key] = one(key) if key in b else roles[field]
        need(PC.ident(ids[key]) and (key in b or ids[key] not in by), 'foreign design predecessor '+key)
    need(selection == PF.canon(_selection(ids)), 'wrong design reader order, source, plan or intent')
    if WORK in b:
        sid, = b[WORK]
        st = by[sid]
        need(st['guard_inputs']==[one(PROFILE)] and set(st['inputs'])=={one(SELECT),*ids.values()}
             and RUN.coordinator_mode(st)=='design-jobs', 'wrong design stage inputs or profile guard')
    if manifest is not None and OA.KIND in b:
        from studio import typed_stage_requests as TS
        graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
        TS._current(manifest,project,graph,[one(SELECT),one(PROFILE),*ids.values()])
        need(OA.authorized(manifest,one(OA.KIND)), 'current owner-approved original intent required')


def verify_live(m, project, rec, doc):
    """Only the ordinary original-story branch. Do not transfer scene design
    approvals or substitute its auxiliary intent for the plan-based intent."""
    by = {s['id']:s for s in project.get('stages',())}
    if doc['source_mode']!='typed-text' or ('character_order_scope' not in project and
            not set(by).intersection(ROOTS.values())):
        return
    from studio import character_batch_requests as batches
    from series import scene_asset_source as SAS
    from plan import readings as RD, story
    _one_dispatch(by)
    need(m.source_ok() and doc['source_authorized'] is doc['plan_reviewed'] is True
         and doc['dispatch_authorized'] is False, 'current source and plan checks required')
    roles = doc['roles']
    guard, = [p for p in doc['guard_inputs'] if p['kind']!='code']
    ids = {SELECT:roles['selection'], INTENT:roles['intent'], PROFILE:guard['id']}
    need(set(ids.values()) <= {q['id'] for q in m.source_scope()['inputs']}
         and OA.authorized(m,roles['original_intent']), 'signed source, tool profile and owner choices required')
    for k,i in ids.items():
        path, a = rec[i]
        st = by[ROOTS[k]]
        need(a['kind']=='data' and not (a['draft'] or a['parents'] or a.get('guard_parents'))
             and st['files']==[str(path)] and st['assets'][str(path)]['sha256']==a['sha256'],
             'stale or substituted design root '+k)
    def raw(i):
        return DJ.pin(m,i)[1]
    binding = project['character_order_scope']
    actors = binding['actors']
    profile = PC.strict(raw(ids[PROFILE]))
    intent, _ = _intent(profile, actors)
    from studio import character_stage_requests as CSR
    CSR._current(dict(source_mode='typed-text',source_sha256=rec[roles['source']][1]['sha256'],
                      cast=sorted(actors),rates=PC.rates_of(project),**profile['production']),binding)
    need(raw(ids[INTENT])==PF.canon(intent) and not roles['candidates'] and len(roles['readers'])==4
         and rec[roles['readers'][2]][1]['kind']==READERS[2] and rec[roles['original_intent']][1]['kind']==OA.KIND
         and all(rec[roles[k]][1]['kind']=='data' for k in ('source','intent','selection'))
         and all(j['future_authoring']==intent['departments'][j['scope']['kind']]
                 and j['dispatch_authorized'] is False for j in doc['jobs']),
         'unapproved design model or invented dispatch')
    first, second, register, review = roles['readers']
    text = raw(roles['source']).decode()
    reading = RD.compare(text,[raw(first),raw(second)],PC.strict(raw(register)),review=PC.strict(raw(review)))['reading']
    scope = SAS.source_scope(story.text_source(text,'typed story'),reading,rec[roles['source']][1]['sha256'])
    source = dict(jobs=SAS.design_jobs(scope))
    need(set(actors)=={j['subject']['source_entity'] for j in source['jobs'] if j['subject']['kind']=='character'},
         'missing or foreign original actor')
    for order in actors.values():
        batches._order(order,source,doc,True)
