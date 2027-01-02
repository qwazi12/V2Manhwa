"""Typed source-first component requests, before adoption and after measured C2.

The ordinary source grant covers each derived JSON intent from prepare.
Only checked() can propose these jobs from a live production run. No source
root is added after that grant and no worker or provider is dispatched.
"""
from copy import deepcopy
from pathlib import Path

from assets import component_jobs as CJ
from studio import typed_actor_requests as TA, character_batch_requests as CB
from studio import design_work_inputs as DWI, project_factory as PF

TD,TR,SI,SAS = TA.TD,TA.TR,TA.SI,TA.SAS
PC,RUN,SP,need = TA.PC,TA.RUN,TA.SP,TA.need
FIELD = 'typed_scene_component_intents'
PREFIX = 'component-intent-'
ROLE = 'component-dispatch-intent@'
BATCH = 'component-art-jobs@'


def _label(actor):
    # Two people can have identical settings. Neither a content digest alone
    # nor the order in a JSON object is an actor's source identity.
    return PREFIX+PC.digest([actor['subject'],actor['order_sha256']])[:32]


def _intents(actors,authors,dispatch,source_sha):
    TD.DD.validate_intent(dispatch)
    need(actors and set(authors)==set(actors) and PC.hash_ok(source_sha)
         and dispatch['work_jobs']==sorted(j['canonical_job'] for j in actors.values()),
         'component inputs require the complete source-bound character dispatch')
    result = {}
    for who,actor in sorted(actors.items()):
        subject,a = actor['subject'],authors[who]
        entity = TA.OA.entity(source_sha,who)
        need(subject['source_entity']==a['plan_subject']==who and a['kind']==subject['kind']=='character'
             and subject['canonical_entity']==a['canonical_entity']==entity
             and subject['asset_actor']==TA.DA.stable_actor(entity) and PC.hash_ok(actor['order_sha256']),
             'substituted component actor or original source')
        status = a['hair']['status']
        if status=='present' and 'hair' not in a['palette']:
            # Never supply a palette entry, material or guessed hair colour.
            return {}
        hair = dict(status=status,material='hair' if status=='present' else None,source_fact=SI.MODE)
        # CJ.recipe forbids invented original prop grip calibration. The
        # exact signed sheet and design must also be free of attached props.
        result[who] = CJ.validate_intent(dict(format=CJ.INTENT,model=deepcopy(dispatch['model']),
            canvas=list(dispatch['canvas']),active_state=a['state'],views=list(CJ.VIEWS),hair=hair,props=[]))
    need(len({_label(a) for a in actors.values()})==len(actors),'aliased component input')
    return result


def candidates(setup,dispatch):
    if dispatch is None:
        return {}
    work = setup['character_work']
    if not work['profile'] or work['profile']['character_mode']!='native-generated':
        return {}
    need(not setup['questions'] and work['source_mode']=='typed-text'
         and work==TA.CSR.CO.typed(setup['bindings'],setup['orders'],work['profile'],work['rates']),
         'current unambiguous typed character setup required')
    actors = work['actors']
    authors = {k:dict(setup['orders'][k]['choices'],canonical_entity=v['subject']['canonical_entity'])
               for k,v in actors.items()}
    return {_label(actors[k]):v for k,v in _intents(actors,authors,dispatch,setup['source_sha256']).items()}


def emit(setup,dispatch,write):
    """Use only the entry's own exclusive JSON writer, before source authorization."""
    return {label:write(label+'.json',doc) for label,doc in candidates(setup,dispatch).items()}


def _ref(label,ref,doc,home):
    path = Path(ref['path'])
    need(path.name.endswith('-'+label+'.json') and path.parent==Path(home).resolve()
         and DWI._ref(ref,home,label)==PF.canon(doc),'missing or swapped component source intent')


def attach(setup,dispatch,refs,source_stage,home):
    expected = candidates(setup,dispatch)
    need(expected and type(refs) is dict and refs.keys()==expected.keys(),
         'missing, extra or unsupported component intent')
    for label,doc in expected.items():
        _ref(label,refs[label],doc,home)
        source_stage(label,refs[label],department=TD.DEPT)


def verify_report(setup,dispatch,factory,outputs,home):
    expected = candidates(setup,dispatch)
    refs = {name.removesuffix('.json'):ref for name,ref in outputs.items() if name.startswith(PREFIX)}
    need(set(refs)==set(expected) and refs==factory.get(FIELD,{}) and bool(refs)==(FIELD in factory),
         'entry, factory and component source inputs disagree')
    for label,doc in expected.items():
        _ref(label,refs[label],doc,home)


def _roots(project,by,out,home):
    roots = {sid for sid in by if sid.startswith('src-'+PREFIX)}
    if not roots:
        return {}
    actors = TD._cast(project)
    source_sha = out[TD.STORY][0]['hash']
    choices = PC.strict(DWI._root(by,out,home,TD.CHOICE))
    need(choices['format']==SI.CHOICES and choices['source_sha256']==source_sha,'wrong creative source')
    roster = [s for s in choices['subjects'] if s['kind']=='character']
    authors = {s['plan_subject']:s for s in roster}
    dispatch = PC.strict(DWI._root(by,out,home,TD.DISPATCH))
    docs = _intents(actors,authors,dispatch,source_sha)
    need(len(authors)==len(roster) and roots=={'src-'+_label(a) for a in actors.values()} and docs,
         'missing, duplicate or unsupported actor intent')
    result = {}
    for who,doc in docs.items():
        label = _label(actors[who])
        sid = 'src-'+label
        o, = out[sid]
        f = o['path']
        h = o['hash']
        need(o.get('source') and o['kind']=='data' and by[sid]==dict(id=sid,kind='data',department=TD.DEPT,
             files=[f],assets={f:{'sha256':h,'is':'exact caller-pinned '+label}}),
             'wrong component source declaration')
        _ref(label,dict(path=f,sha256=h),doc,home)
        result[ROLE+who] = [sid]
    return result


def bindings(project,by,out,home,roles):
    """Only the actual source roles. Never alias a global plan or actor job."""
    result = _roots(project,by,out,home)
    need(all(k in roles and roles[k].mode=='source' and roles[k].kinds==(('data',1),)
             and roles[k].department==TD.DEPT for k in result),'foreign component source role')
    return result


def verify_scope(project,scope,home,by,out,roles):
    """Reject swapped current actor bindings before automatic composition."""
    if (scope.get('source_mode')!='typed-text' or scope.get('character_mode')!='native-generated'
            or 'character_order_scope' not in project):
        need(not any(i.startswith('src-'+PREFIX) for i in by),'unexpected component intent')
        return
    if not any(i.startswith('src-'+PREFIX) for i in by):
        need(not any(k.startswith(ROLE) for k in scope['bindings']),'component role without a source')
        return
    expected = bindings(project,by,out,home,roles)
    need(scope['source_mode']=='typed-text' and scope['character_mode']=='native-generated'
         and expected=={k:v for k,v in scope['bindings'].items() if k.startswith(ROLE)},
         'missing or exchanged original component source')


def _actor(target,work,actors,recipe,pins,graph,intent):
    who = target['source_entity']
    rule = work['roles'][BATCH+who]
    order = work['actors'][who]
    by,out,_,_,selected,guards = graph
    sheet,rig,ri = (CB._one(actors[k+'@'+who]) for k in ('character-sheet','skeleton','design-recipe'))
    need(rule['actor']==who and rule['coordinator']=='design-art-jobs'
         and rule['any_direct']==['design-view@'+who] and not rule['guard_direct']
         and target['work_job']==order['canonical_job'] and target['actor']==order['subject']['asset_actor']
         and target['canonical_entity']==order['subject']['canonical_entity'],
         'different component contract, actor or source order')
    rp = SP.pin_shape(pins[ri],TA.DA.RECIPE_KIND)
    need(rp['id']==ri and rp['sha256']==TA.W.sha(TA.W.canon(recipe)+b'\n')
         and SP.exact_pin(pins,recipe['pack'])==TR.PACK
         and SP.exact_pin(pins,recipe['job_set'])==TD.JOB
         and recipe['canonical_entity']==target['canonical_entity']
         and not recipe['holds'] and not any(asset['role'].startswith('prop:')
                                            for asset in recipe['design_set']['assets']),
         'changed or held actor recipe, foreign pack or unsupported attached prop')
    expected = {TR.raw_id(j):pins[TR.raw_id(j)] for j in target['jobs'].values()}
    members = CB._members(recipe,False,target['actor'],target['state'],expected)
    need(len(members)==len(expected) and all(
        TR.raw_id(target['jobs'][b['role']])==i==SP.exact_pin(expected,b['raw'])
        and b['job']==target['jobs'][b['role']]
        for b,(i,_) in zip(recipe['bindings'],members)), 'missing or exchanged actor job')
    views = actors['design-view@'+who]
    need(len(views)==len(members),'missing original C2 reference')
    view_pins = []
    for sid,(_,j) in zip(views,sorted(target['jobs'].items())):
        raw = TR.raw_id(j)
        p = SP.pin_shape(pins[sid],CB.DV.KIND)
        need(p['id']==sid and p['sha256']==expected[raw]['sha256'] and not guards[sid]
             and list(selected[sid])==[ri,raw], 'changed, guarded or foreign materialized view')
        view_pins.append(p)
    need(len({p['sha256'] for p in view_pins})==len(view_pins),'aliased actor references')
    refs = CB._matching(view_pins,CB._components(recipe,None))
    # Temporary source-first edges only. No singleton source authority,
    # monolithic plan or plan-based design order is added to the role map.
    exact = {'character-sheet@'+who:sheet,'skeleton@'+who:rig,'design-recipe@'+who:ri,
             ROLE+who:intent,'character-source-context':SAS.SOURCE,'source':TD.STORY,
             'original-design-intent':SI.MODE}
    need(set(exact)==set(rule['direct']), 'current independent source mouth requirements needed')
    from studio import typed_component_inputs as TCI
    rule,exact = TCI.parents(rule,exact,by)
    rows = {}
    for key,sid in exact.items():
        o, = out[sid]
        i = o['id']
        pin = SP.pin_shape(pins[i],o['kind'])
        need(pin['id']==i and not by[sid].get('diagnostic')
             and (not o.get('source') or pin['sha256']==o['hash']), 'changed component job parent')
        rows[key] = {i:(sid,o['kind'])}
    key = 'design-view@'+who
    rows[key] = {p['id']:(p['id'],p['kind']) for p in view_pins}
    return CB._request(rule,order['order_sha256'],rows,{key:refs},dict(scoped=True))


def _propose(project,home,scope,plan,jobs,pins,recipes):
    """A static projection cannot confer source permission or approval."""
    graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
    by,out,_,_,selected,guards = graph
    work = TA.CSR._current(scope,project['character_order_scope'])
    need(not plan['requests'] and plan['project']==project and set(recipes)==set(work['actors']),
         'complete actor declarations and each current recipe required')
    need(work['profile']['audio_mode']!='spoken',
         'component attachment requires exact approved source mouth requirements for spoken work')
    roles = deepcopy(plan['actor_stages'])
    roots = _roots(project,by,out,home)
    need(roots and roots=={k:v for k,v in scope['bindings'].items() if k.startswith(ROLE)},
         'original signed component inputs missing, changed or incomplete')
    dispatch, = out[TD.DISPATCH]
    need(jobs['intent']==pins[dispatch['id']] and jobs['intent']['sha256']==dispatch['hash']
         and pins[SI.MODE] in jobs['references'] and pins[out[TD.STORY][0]['id']] in jobs['references'],
         'foreign source, creative authority or design dispatch pin')
    missing,all_jobs = [],{}
    for target in plan['measurements']:
        who = target['source_entity']
        root, = roots[ROLE+who]
        intent = PC.strict(DWI._root(by,out,home,root))
        need(intent['active_state']==target['state'] and intent['model']==jobs['model']
             and all(j['canvas']==intent['canvas'] for j in jobs['jobs'] if j['work_job']==target['work_job']),
             'different actor state, model or canvas')
        q = _actor(target,work,roles,recipes[who],pins,graph,root)
        sid = q['id']
        need(sid not in all_jobs,'aliased component job set')
        roles[BATCH+who] = [sid]
        all_jobs[sid] = q
        if sid not in by:
            missing.append(q)
        else:
            worker,dept,makes = TA.DG.declaration(q['mode'],sid,q['params'])
            need(sid in scope['auxiliary'] and not guards[sid] and list(selected[sid])==q['inputs']
                 and by[sid]==dict(id=sid,department=dept,needs=q['needs'],inputs=q['inputs'],
                                   guard_inputs=[],run=['{py}',worker,q['mode']],makes=makes,retries=0),
                 'wrong current component job declaration, actor or guards')
    need(set(all_jobs)=={roles[BATCH+k][0] for k in work['actors']},'component actor coverage mismatch')
    protected = {out[i][0]['id'] for key,items in {**roles,**roots}.items()
                 if key.startswith((ROLE,'design-recipe@','character-sheet@','skeleton@','design-view@'))
                 for i in items}
    for sid,s in by.items():
        if sid in all_jobs or not any(o['kind']==TD.DD.JOB_KIND for o in out[sid]):
            continue
        need(not protected.intersection(set(selected[sid])|set(guards[sid])),
             'duplicated or relabeled actor dispatch')
    doc = TR._extend(project,home,missing) if missing else deepcopy(project)
    result = dict(plan,project=doc,requests=missing,actor_stages=roles,
                  holds=['Each component job needs independent checks, owner authorization, '
                         'exact directional returns and review before adoption.'])
    return result,all_jobs


def continuation(project,home,scope,jobs,pack,pins,recipes):
    """Declaration-only projection for inert metadata. Does not check approvals."""
    home = Path(home).resolve()
    plan = TA.continuation(project,home,scope,jobs,pack,pins)
    return _propose(project,home,scope,plan,jobs,pins,recipes)[0]


def checked(m,project,home,scope,stages,grant):
    """Reopen exact current source, C2, owner and private-run evidence before planning C3."""
    from manifest import Manifest
    from finish import production_cel_worker as CW
    from studio import typed_layout_discovery as D, signer as SG
    from studio.art_terminal_verifier import signed
    home = Path(home).resolve()
    plan = TA.checked(m,project,home,scope)
    need(not plan['requests'],'first complete the shared actor declaration set')
    jobs,pack = TR.checked(m,project,home)
    graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
    by,out,_,anc,_,_ = graph
    roots = _roots(project,by,out,home)
    need(roots and roots=={k:v for k,v in scope['bindings'].items() if k.startswith(ROLE)},
         'each component source must be in the original grant')
    actors = plan['actor_stages']
    targets = [out[CB._one(s)][0]['id'] for s in roots.values()]
    from studio import typed_component_inputs as TCI
    targets.extend(TCI.targets(by))
    targets.extend(CB._one(v) for k,v in actors.items() if k.startswith('skeleton@'))
    owners = {o['id']:sid for sid,items in out.items() for o in items}
    ids = {owners[i] for i in targets}
    ancestry = ids.union(*(anc[i] for i in ids))
    D._roster(graph,ancestry,stages,grant)
    pins,products,_ = D._records_for(graph,ancestry,targets,m.d['artifacts'],m.d['source'])
    stamp = SG.stamp(m.trust)

    def receipt(i,st):
        a = m.d['artifacts'][i]
        path = m.file(i)
        need(path==path.resolve() and path.is_file() and path.stat().st_nlink==1
             and Path(a['path']).parts[2].startswith(D.LN.key_of(st,a)+'-')
             and D.LN.proven(m,i,st),'unproven actor source, recipe or rig')

    def replay():
        need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d and stamp==SG.stamp(m.trust)
             and m.source_ok() and TA.OA.authorized(m,SI.MODE),'changed original design authority')
        for i in products:
            st = by[owners[i]]
            if RUN.media_stage(st):
                mode = RUN.coordinator_mode(st)
                need(D.MA.require(m,project,mode,st['makes'])==grant,'different signed private run')
                with D.MA.stage_scope(m,project,mode,st['makes']):
                    D.MA.active(mode)
                    receipt(i,st)
            else:
                receipt(i,st)
        TA.CEL.approved(None,m,targets)

    replay()
    recipes = {}
    for target in plan['measurements']:
        who = target['source_entity']
        ri = CB._one(actors['design-recipe@'+who])
        obs = CB._one(actors['design-observation@'+who])
        st = by[owners[obs]]
        need(RUN.coordinator_mode(st)==TA.GO.C2 and TA.DA.approved_live(m,obs,'design-observation-data')
             and TA.DA.approved_live(m,ri,'design-recipe'), 'approved actor observation and recipe required')
        with D.MA.stage_scope(m,project,TA.GO.C2,st['makes']):
            D.MA.active(TA.GO.C2)
            record = m.d['artifacts'][obs]
            observed = TA.RI.metadata(m,record)
            need(observed['measurement_intake']['pack']==observed['pack']==pins[TR.PACK]
                 and observed['actor']==target['actor'] and observed['state']==target['state']
                 and observed['canonical_entity']==target['canonical_entity'],
                 'missing or exchanged independent actor measurement')
            from studio import typed_cast_retake_inputs as retakes
            retakes.require_clear(m,obs)
            review = signed(m,record,'design-observation-review','design-observation-review-1')
            TA._independent(m,m.d['artifacts'][TR.PACK],review)
            TA.GO.reviewed_observation(observed,review)
        st = by[owners[ri]]
        need(RUN.coordinator_mode(st)==TA.DA.RECIPE_KIND,'wrong recipe worker')
        with D.MA.stage_scope(m,project,TA.DA.RECIPE_KIND,st['makes']):
            D.MA.active(TA.DA.RECIPE_KIND)
            recipes[who] = TA.RI.metadata(m,m.d['artifacts'][ri])
    result,requests = _propose(project,home,scope,plan,jobs,pins,recipes)
    # Reuse the ordinary worker's complete approved sheet, skeleton, source
    # context, palette, original references and independent C3 job checks.
    for target in plan['measurements']:
        who = target['source_entity']
        q = requests[CB._one(result['actor_stages'][BATCH+who])]
        inputs = q['inputs']
        live,c,rec = CW.selected_tree(m,PC.ROOT,project,inputs,[])
        doc = TD.DD.derive_selected(live,c,rec,inputs,[])
        order = TD._cast(project)[who]
        CB._jobs(doc,order['subject'],True,order['canonical_job'],target['state'])
        basis = doc['component_basis']
        need(doc['authority']=='C3_COMPONENT_CANDIDATE_WORK_ORDER_ONLY_NO_PACK_APPROVAL'
             and basis['sheet']==pins[inputs[0]] and basis['skeleton']==pins[inputs[1]]
             and basis['candidate_recipe']==pins[inputs[2]] and doc['intent']==pins[inputs[3]]
             and basis['source_record']==pins[SAS.SOURCE] and basis['original_intent']==TA.A.auth(pins[SI.MODE])
             and basis['state']==target['state'] and doc['model']==jobs['model']
             and all(p==pins[p['id']] for p in doc['references']), 'different component actor or source')
        CW.snapshot_same(live,c,rec,inputs,[])
    need(TR.checked(m,project,home)==(jobs,pack) and _roots(project,by,out,home)==roots,
         'source or pack changed while preparing components')
    replay()
    return result
