"""Source-first C2 measurements, declarations and canonical articulation orders.

The shared return pack has one current reviewer verdict. Its ordered bundle
covers every actor. Each existing observation worker consumes only its own
packet. Ordinary recipe, pixel, signature and approval gates still run.
This adapter neither signs nor executes anything.
"""
from copy import deepcopy
from pathlib import Path

from assets import scene_actor_intrinsic as A, design_returns as DR, generated_design_observation as GO
from studio import typed_design_requests as TD, typed_return_requests as TR
from studio import character_pose_requests as poses, character_stage_requests as CSR
from studio import department_graph as DG, production_contract as PC, run as RUN
from studio import scene_pipeline_requests as SP

DA, DD, OA, RI, CEL, W = A.DA, A.DD, A.OA, A.RI, A.PC, A.W
SAS, SI, need = TD.SAS, TD.SI, PC.need
FORMAT = 'typed-actor-measurements-1'
SUCCESSORS = ('c2-package', 'c2-design-draft', 'c2-design-set', 'c2-model-sheet',
              'c2-sheet-unsigned', 'c2-sheet-signature', 'character-sheet', 'skeleton',
              'articulation-orders')


def shared(selected, mode):
    """Reserved shared roots always require the complete bundle, even for one actor."""
    return mode == GO.C2 and bool({TD.JOB, TR.PACK}.intersection(selected))


def requirements(jobs):
    """Derive ordered review targets from DAJ-01 jobs, never source labels."""
    groups = {}
    rows = jobs['jobs']
    need(rows and [j['id'] for j in rows] == sorted({j['id'] for j in rows})
         and jobs['work_order']['id'] == jobs['work_order']['kind'] == SAS.WORK
         and jobs['jobs_sha256'] == PC.digest({k:v for k,v in jobs.items() if k!='jobs_sha256'})
         and jobs['authority']=='DESIGN_CANDIDATE_WORK_ORDER_ONLY'
         and jobs['art_approved'] is jobs['provider_authorized'] is jobs['production_release'] is False,
         'current ordered source-only job set required')
    for row in rows:
        j = DR.job_for(jobs,row['id'])
        subject = j['subject']
        who, entity = subject['plan_subject'], subject['canonical_entity']
        token = j['work_job']
        need(subject['kind']=='character' and token.startswith('scene-design:')
             and PC.hash_ok(token.split(':',1)[1]) and DA.plain(j['state']),
             'foreign shared character job')
        identity = dict(source_entity=who, canonical_entity=entity, actor=DA.stable_actor(entity),
                        work_job=token, state=j['state'])
        output = 'typed-observation-'+PC.digest(identity)[:32]
        item = groups.setdefault(who,dict(output_id=output, **identity, jobs={}))
        need(item['output_id']==output and j['role'] not in item['jobs'],
             'duplicate view or mixed source identity, work order or state')
        item['jobs'][j['role']] = j['id']
    need(all(len({r[k] for r in groups.values()})==len(groups)
             for k in ('canonical_entity','actor','work_job','output_id')), 'duplicate actor identity')
    return [groups[k] for k in sorted(groups)]


def _complete(jobs,pack,pins):
    """Replay the full batch roster using only pins and measured metadata."""
    for i,kind,doc in ((TD.JOB,DD.JOB_KIND,jobs),(TR.PACK,DR.PACK_KIND,pack)):
        p = SP.pin_shape(pins[i],kind)
        need(p['id']==i and p['sha256']==W.sha(W.canon(doc)+b'\n'), 'changed shared job or pack bytes')
    for p in [jobs['work_order'],jobs['intent'],*jobs['references']]:
        SP.exact_pin(pins,p)
    batch = SP.pin_shape(pins[TR.BATCH],DD.RETURN_KIND)
    need(batch['id']==TR.BATCH, 'foreign returned batch')
    rows = []
    for item in pack['items']:
        j = DR.job_for(jobs,item['job'])
        raw = SP.pin_shape(item['raw'],DD.RAW_KIND)
        need(SP.exact_pin(pins,raw)==TR.raw_id(j['id']), 'wrong original candidate raw identity')
        rows.append((j,raw,item['measurement']))
    need(len({r['sha256'] for _,r,_ in rows})==len(rows),
         'repeated original candidate bytes across actor roles')
    need(DR.complete_document(pins[TD.JOB],jobs,[(batch,rows)])==pack,
         'missing, swapped, stale or incomplete actor return')
    actors = requirements(jobs)
    for r in actors:
        views = DA.candidates(pack,jobs,r['canonical_entity'],r['state'])
        need({key:j['id'] for key,(j,_) in views.items()}==r['jobs'], 'wrong actor view coverage')
    return actors


def original(m,rec,selected):
    """For the ordinary, already privately scoped observation or review call only."""
    data = [i for i in selected if rec[i][1]['kind']!='code']
    from studio import typed_actor_inputs as AI
    si,ai,raw,context,pair = AI.context(m,None,rec,data)
    need((si,ai)==(SAS.SOURCE,SI.MODE)
         and len(data)==5+len(pair) and set(data)=={TD.JOB,TR.PACK,SAS.SOURCE,SI.MODE,raw,*pair}
         and rec[raw][1]['kind']=='data' and m.source_ok()
         and SAS.SOURCE in m._upstream(TD.JOB) and TD.JOB in m._upstream(TR.PACK),
         'exact shared observation roots and source grant required')
    for i,kind,gate in ((TD.JOB,DD.JOB_KIND,'design-art-jobs'), (TR.PACK,DR.PACK_KIND,'design-candidate-pack'),
                        (SAS.SOURCE,SAS.SOURCE,'source-context'), (SAS.WORK,SAS.WORK,'source-design-work')):
        need(RI.current(m,i,kind)==rec[i][1] and DA.approved_live(m,i,gate),
             'unverified current shared design ancestor '+i)
    return context


def _metadata(m,rec,selected):
    from studio import typed_single_design as TSD
    context = original(m,rec,selected)
    pins = {i:CEL.pin(a) for i,(_,a) in rec.items() if a['kind']!='code'}
    source,work,owner,jobs,pack = (RI.metadata(m,rec[i][1]) for i in
                                 (SAS.SOURCE,SAS.WORK,SI.MODE,TD.JOB,TR.PACK))
    need(source['source_event']==work['source_event']==m.d['source']['event']
         and source['source']==work['source']==pins[context['source']['id']]
         and TSD.observed(m,source)
         and work['jobs']==SAS.design_jobs(source['source_scope'])
         and jobs['work_order']==pins[SAS.WORK] and pins[SI.MODE] in jobs['references']
         and source['source'] in jobs['references'], 'foreign source event, authority or design job')
    OA.scene_validate(owner,work,context['source'],context['source_record'],A.auth(pins[SAS.WORK]))
    cast,authors = A.source_actors(work,owner)
    actors = _complete(jobs,pack,pins)
    from studio import typed_actor_membership as membership
    membership.verify(actors,cast,authors,jobs,pins[SI.MODE])
    need([r['source_entity'] for r in actors]==sorted(cast), 'incomplete current character roster')
    for r in actors:
        k = r['source_entity']
        j = cast[k]
        need(j['job_id']==r['work_job'] and j['subject']['asset_actor']==r['actor']
             and r['state']==authors[k]['state'], 'substituted source character or state')
    return actors,context,jobs,pack,[pins[i] for i in selected if rec[i][1]['kind']!='code']


def _shape(packet, target, jobs, pack, inputs):
    obs = GO.submission_shape(packet,inputs,GO.C2)
    by = {i['id']:i for i in inputs}
    from studio import typed_actor_inputs as AI
    need(AI.measurement_inputs(packet['inputs'],jobs) and obs['pack']==by[TR.PACK] and obs['job_set']==by[TD.JOB]==pack['job_set']
         and all(obs[k]==target[k] for k in ('actor','canonical_entity','state')),
         'wrong shared observation slot or stale pack')
    views = DA.candidates(pack,jobs,obs['canonical_entity'],obs['state'])
    need(len(obs['roles'])==len(views) and {x['role']:x['job'] for x in obs['roles']}==target['jobs']
         and all(x['raw']==views[x['role']][1]['raw'] for x in obs['roles']),
         'wrong actor, original evidence or measured view roster')
    for role,landmarks in packet['supplemental_landmarks'].items():
        canvas = views[role][1]['measurement']['canvas']
        need(all(DA.point(point,*canvas) for point in landmarks.values()),
             'measurement outside exact candidate canvas')


def _entries(submission, actors, jobs, pack, inputs):
    need(type(submission) is dict and set(submission)=={'format','entries'}
         and submission['format']==FORMAT and type(submission['entries']) is list
         and len(submission['entries'])==len(actors) and actors, 'complete ordered actor bundle required')
    GO.evidence(submission)  # Existing size limit for unsigned evidence.
    result = {}
    for target,row in zip(actors,submission['entries']):
        need(type(row) is dict and set(row)=={'output_id','packet'}
             and row['output_id']==target['output_id'], 'missing, repeated or reordered actor measurement')
        _shape(row['packet'],target,jobs,pack,inputs)
        result[row['output_id']] = row['packet']
    return result


def _recipe(packet,context,jobs,pack):
    recipe = DA.recipe(packet['observation'],pack,jobs,{},original=context)
    need(not recipe['holds'],'unresolved source observation')
    return dict(holds=[],metadata_recipe_sha256=W.sha(W.canon(recipe)))


def bundle(m,rec,selected,submission):
    """Validate every measurement before acceptance or extraction. No signing."""
    actors,context,jobs,pack,inputs = _metadata(m,rec,selected)
    packets = _entries(submission,actors,jobs,pack,inputs)
    return {i:_recipe(p,context,jobs,pack) for i,p in packets.items()}


def check(m,rec,selected,packet,output_id):
    """Per-actor observation review after the complete signed intake replay."""
    actors,context,jobs,pack,inputs = _metadata(m,rec,selected)
    target, = [r for r in actors if r['output_id']==output_id]
    _shape(packet,target,jobs,pack,inputs)
    return _recipe(packet,context,jobs,pack)


def independent(m,rec,reviewer):
    """A measurement author may not sign off the resulting observation."""
    return _independent(m,rec[TR.PACK][1],reviewer)


def _independent(m,pack,reviewer):
    from studio.art_terminal_verifier import signed
    maker = signed(m,pack,GO.GATE,GO.RULES,'reviewer')
    return RI.distinct(m,reviewer,[(maker['by'],maker['key_id'])])


def packet(m,rec,selected,submission,output_id,*,review=None):
    """Only after GO.signed_packet checks signature, independence and exact evidence."""
    validations = bundle(m,rec,selected,submission)
    need(output_id in validations, 'missing or foreign actor output identity')
    if review is not None:
        independent(m,rec,review)
    return next(row['packet'] for row in submission['entries'] if row['output_id']==output_id)


def _actor_requests(target,work,raw,by):
    """Keep every scene parent and select the plan pair for a single world."""
    from studio import typed_actor_inputs as AI
    who = target['source_entity']
    order = work['actors'][who]
    need(order['canonical_job']==target['work_job']
         and order['subject']['canonical_entity']==target['canonical_entity']
         and order['subject']['asset_actor']==target['actor'], 'foreign actor order')
    deps,parents = AI.declaration(by,raw)
    obs = target['output_id']
    recipe = 'typed-recipe-'+PC.digest([obs,order['order_sha256']])[:32]
    requests = [
        dict(id=obs, mode=GO.C2, needs=deps, inputs=parents, params=dict(output_id=obs)),
        dict(id=recipe, mode=DA.RECIPE_KIND, needs=deps+[obs], inputs=parents+[obs],
             params=dict(output_id=recipe,scoped=True))]
    rows = {}
    def key(stem):
        return stem+'@'+who

    def keep(stem,q):
        i = q['id']
        worker,dept,outputs = DG.declaration(q['mode'],i,q['params'])
        rule = work['roles'][key(stem)]
        o, = outputs
        need(rule['actor']==who and rule['coordinator']==q['mode'] and worker in rule['workers']
             and dept==rule['department']==TD.DEPT and dict(rule['kinds'])=={o['kind']:1},
             'wrong typed actor coordinator')
        rows.setdefault(key(stem),[]).append((i,o))

    for stem,q in zip(('design-observation','design-recipe'),requests):
        keep(stem,q)

    def add(stem,params,choices=None):
        rule = work['roles'][key(stem)]
        direct = {k:rows[k] for k in rule['direct']}
        if choices:
            direct.update(choices)
        guards = {k:rows[k] for k in rule['guard_direct']}
        q = poses._request(rule,order['order_sha256'],direct,guards,params)
        requests.append(q)
        keep(stem,q)

    for role,job in sorted(target['jobs'].items()):
        i = TR.raw_id(job)
        add('design-view',dict(role=role,scoped=True),
            {key('design-raw'):[(i,dict(id=i,kind=DD.RAW_KIND))]})
    for stem in SUCCESSORS:
        add(stem,dict(scoped=True))
    return requests,{k:[i for i,_ in values] for k,values in rows.items()}


def _extend(project,home,requests):
    """Only append absent requests. Reuse requires the exact output, parents and guards."""
    by = {s['id']:s for s in project['stages']}
    ids = {q['id'] for q in requests}
    kinds,missing = set(),[]
    need(len(ids)==len(requests),'actor declarations alias one another')
    for q in requests:
        i = q['id']
        worker,dept,makes = DG.declaration(q['mode'],i,q['params'])
        kinds.add(makes[0]['kind'])
        if i not in by:
            missing.append(q)
            continue
        guards = sorted({o['id'] for s in q['needs'] for o in by[s].get('makes',())}-set(q['inputs']))
        need(by[i]==dict(id=i,department=dept,needs=q['needs'],inputs=q['inputs'],
                         guard_inputs=guards,run=['{py}',worker,q['mode']],makes=makes,retries=0),
             'changed typed actor declaration, parent or guard')
    need(all(sid in ids or not any(o['kind'] in kinds for o in st.get('makes',()))
             for sid,st in by.items()), 'foreign or repeated typed actor producer')
    doc = DG.extend(project,missing,home)['project'] if missing else deepcopy(project)
    return doc,missing


def continuation(project,home,scope,jobs,pack,current_pins):
    """Unexecuted declarations only. The live caller below replays DCP-01 first."""
    from studio import design_work_inputs as DWI, typed_stage_requests as TS
    from studio.character_batch_requests import _roles
    home = Path(home).resolve()
    graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
    by,out,_,_,selected,guards = graph
    TR.validate(project,home,jobs)
    work = CSR._current(scope,project['character_order_scope'])
    rules = PC.requirements('typed-text',cast=scope['cast'],rates=scope['rates'],**work['profile'])
    checks,_ = TD.context(project,scope,rules,graph,home)
    need(TD.ROLE in checks,'shared original scene dispatch required')
    need(not CSR._typed(project,home,work,by,out,selected,guards), 'incomplete character orders')
    TD.subject(project,jobs,[j['id'] for j in jobs['jobs']])
    authority = SP.pin_shape(current_pins.get(SAS.SOURCE),SAS.SOURCE)
    need(authority['id']==SAS.SOURCE,'different current actor source authority')
    actors = _complete(jobs,pack,current_pins)
    src,reading = TS._scene_required(project,scope,home,graph,documents=True)
    raw = out[TD.STORY][0]['id']
    source = current_pins[raw]
    need(source['sha256']==scope['source_sha256']==out[TD.STORY][0]['hash'],
         'wrong current original source')
    active = SAS.design_jobs(SAS.source_scope(src,reading,source['sha256']))
    choices = PC.strict(DWI._root(by,out,home,TD.CHOICE))
    cast,authors = A.source_actors(dict(jobs=active),choices)
    from studio import typed_actor_membership as membership
    membership.verify(actors,cast,authors,jobs,current_pins[SI.MODE])
    need([r['source_entity'] for r in actors]==sorted(cast)==sorted(work['actors']),
         'source character roster differs from exact return')
    requests,roles = [],{}
    for target in actors:
        k = target['source_entity']
        expected = cast[k]
        need(target['work_job']==expected['job_id'] and target['state']==authors[k]['state']
             and sorted(target['jobs'])==sorted(_roles(expected['requirements'])),
             'missing, extra or foreign actor job, state or role')
        batch,local = _actor_requests(target,work,raw,by)
        requests.extend(batch)
        roles.update(local)
    doc,missing = _extend(project,home,requests)
    return dict(format=SP.RULES,status='STATIC_CONTINUATION_REQUESTED_NO_EXECUTION',
                project=doc,requests=missing,actor_stages=roles,measurements=requirements(jobs),
                holds=['Independent actor measurements and observation review, exact owner design '
                       'and sheet approvals, component returns and pose evidence required.'],
                can_execute=False,actual_source_grant_verified=False,provider_authorized=False,
                production_release=False,media_authorized=False,release_authorized=False)


def checked(m,project,home,scope):
    """Inside the authorized runner only. The future measurement gate needs
    its observation declarations before the reviewer can submit the bundle.
    """
    from manifest import Manifest
    from studio import signer as SG
    need(type(m) is Manifest and m.project==project['name']
         and Path(m.trust).resolve()==Path(SG.PINNED).resolve(), 'current production manifest required')
    views,replayed = {},{}
    jobs,pack = TR.for_observation(m,project,home,actor_views=views)
    pins = {i:CEL.pin(a) for i,a in m.d['artifacts'].items() if a['kind']!='code'}
    proposal = continuation(project,home,scope,jobs,pack,pins)
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d
         and TR.for_observation(m,project,home,actor_views=replayed)==(jobs,pack)
         and PC.canon(views)==PC.canon(replayed),
         'source, approval or return evidence changed during actor discovery')
    if views:
        need({a['source_entity']:sorted(a['jobs'].values()) for a in proposal['measurements']}
             =={k:v['jobs'] for k,v in views.items()},'unbound per-actor measurements')
        proposal['actor_views'] = views
    return proposal


def _adoption_requests(work,who,rows):
    """Reuse the exact native contract, including the guard-only adoption."""
    requests = []
    for stem in ('asset-catalog','asset-pack','multiview-link','design-adoption','assembly-jobs'):
        key = stem+'@'+who
        rule = work['roles'][key]
        need(rule['actor']==who and not rule['any_direct'], 'wrong component role scope')
        parents = {k:rows[k] for k in rule['direct']}
        guards = {k:rows[k] for k in rule['guard_direct']}
        q = poses._request(rule,work['actors'][who]['order_sha256'],parents,guards,dict(scoped=True))
        i = q['id']
        rows[key] = [(i,DG.declaration(q['mode'],i,q['params'])[2][0])]
        requests.append(q)
    return requests


def _component_order(inputs,recipe):
    # Stage IDs are hashes. The approved multiview carries the actual job order.
    ordered = list(inputs)
    need(len(ordered)>1 and ordered[0]==recipe and len(set(ordered))==len(ordered),
         'missing, repeated or misplaced component recipe or part')
    return ordered[1:]


def adoption(m,project,home,scope,stages,grant):
    """Continue only from actual approved C3 components. Never substitute
    C2 return views for independent directional component art.
    """
    from manifest import Manifest
    from studio import typed_layout_discovery as D
    from assets.design_review_identity import source_owner
    plan = checked(m,project,home,scope)
    need(not plan['requests'],'complete C2 declarations required before component adoption')
    TR.checked(m,project,home)
    graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
    by,out,_,anc,selected,guards = graph
    owners = {o['id']:(sid,o) for sid,items in out.items() for o in items}
    work = CSR._current(scope,project['character_order_scope'])
    actors = plan['actor_stages']
    requests = []
    targets = []
    multis = {i for i,(_,o) in owners.items() if o['kind']==A.CC.MULTI_KIND}
    need(len(multis)==len(plan['measurements']), 'one directional catalogue per actor required')

    def unique(ids,kind,mode):
        i, = [j for j in ids if owners[j][1]['kind']==kind]
        sid,_ = owners[i]
        need(len(out[sid])==1 and RUN.coordinator_mode(by[sid])==mode and not guards[sid]
             and not by[sid].get('diagnostic'), 'foreign or guarded component producer')
        return i

    def edges(i):
        return set(selected[owners[i][0]])

    for target in plan['measurements']:
        who = target['source_entity']
        def one(stem):
            i, = actors[stem+'@'+who]
            return i
        sh,rig,recipe,order = [one(stem) for stem in
                               ('character-sheet','skeleton','design-recipe','articulation-orders')]
        cr = unique([i for i in owners if {sh,rig}<=edges(i)],A.CC.RECIPE_KIND,A.CC.RECIPE_KIND)
        multi = unique([i for i in multis if cr in edges(i)],A.CC.MULTI_KIND,A.CC.MULTI_KIND)
        multis.remove(multi)
        cj = unique(edges(cr),DD.JOB_KIND,'design-art-jobs')
        cp = unique(edges(cr),DR.PACK_KIND,'design-candidate-pack')
        co = unique(edges(cr),A.CC.OBS_KIND,GO.C3)
        parts = _component_order(selected[owners[multi][0]],cr)
        raw = out[TD.STORY][0]['id']
        need(edges(cr)=={sh,rig,cj,cp,co} and edges(co)=={sh,rig,cj,cp}
             and {sh,rig,recipe,raw,SAS.SOURCE,SI.MODE}<=edges(cj)
             and cj in edges(cp) and parts, 'foreign directional work or observation')
        for i in parts:
            unique([i],A.CC.MATERIALIZED_KIND,A.CC.MATERIALIZED_KIND)
            art = unique(edges(i),DD.RAW_KIND,DD.RAW_KIND)
            need(edges(i)=={cr,art} and owners[art][0] in anc[owners[cp][0]],
                 'component outside the observed pack')
        targets.extend((order,multi))
        actors.update({k+'@'+who:[i] for k,i in
                       [('multiview',multi),('component-recipe',cr),('component-observation',co)]})
        actors['component-materialized@'+who] = parts
        rows = {k:[owners[i] for i in ids] for k,ids in actors.items() if k.endswith('@'+who)}
        requests.extend(_adoption_requests(work,who,rows))
        for k,v in rows.items():
            actors[k] = [o['id'] for _,o in v]
        need(D.MA.require(m,project,GO.C3,by[owners[co][0]]['makes'])==grant,
             'component observations outside the current signed run')

    ids = {owners[i][0] for i in targets}
    ancestry = ids.union(*(anc[i] for i in ids))
    D._roster(graph,ancestry,stages,grant)
    pins,products,_ = D._records_for(graph,ancestry,targets,m.d['artifacts'],m.d['source'])
    need(not multis, 'unassigned component catalog')

    def receipt(i,st):
        path = m.file(i)
        a = m.d['artifacts'][i]
        need(path==path.resolve() and path.is_file() and path.stat().st_nlink==1
             and Path(a['path']).parts[2].startswith(D.LN.key_of(st,a)+'-')
             and D.LN.proven(m,i,st), 'incomplete component ancestry or receipt')

    def replay():
        need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d and m.source_ok(),
             'source or actor evidence changed during adoption')
        for i in products:
            st = by[owners[i][0]]
            if RUN.media_stage(st):
                mode = RUN.coordinator_mode(st)
                with D.MA.stage_scope(m,project,mode,st['makes']):
                    D.MA.active(mode)
                    receipt(i,st)
            else:
                receipt(i,st)
        CEL.approved(None,m,targets)

    def reviewed(i,pack,gate,job_id=None):
        from studio.art_terminal_verifier import signed
        st = by[owners[i][0]]
        mode = RUN.coordinator_mode(st)
        a = m.d['artifacts'][i]
        with D.MA.stage_scope(m,project,mode,st['makes']):
            D.MA.active(mode)
            if pack==TR.PACK:
                from studio import typed_cast_retake_inputs as retakes
                retakes.require_clear(m,i)
            verdict = signed(m,a,gate,RUN.PL.POLICY['gates'][a['kind']][gate])
            _independent(m,m.d['artifacts'][pack],verdict)
            obs = RI.metadata(m,a)
            need(obs['pack']==obs['measurement_intake']['pack']==pins[pack],
                 'foreign observation or measurement pack')
            params = {}
            if mode==GO.C3 and any('pose_calibrations' in e for e in verdict['evidence']):
                need(job_id in pins and obs['job_set']==pins[job_id] and {job_id,pack}<=edges(i),
                     'different component job or candidate pack for calibration')
                params['units'] = GO.calibration_units(RI.metadata(m,m.d['artifacts'][job_id]),
                                                       RI.metadata(m,m.d['artifacts'][pack]))
            GO.reviewed_observation(obs,verdict,**params)

    replay()
    for target in plan['measurements']:
        who = target['source_entity']
        def pin(stem):
            i, = actors[stem+'@'+who]
            return pins[i]
        mp = pin('multiview')
        doc = RI.metadata(m,m.d['artifacts'][mp['id']])
        ji = SP.exact_pin(pins,doc['job_set'])
        component = RI.metadata(m,m.d['artifacts'][ji])
        basis = component['component_basis']
        cp = SP.exact_pin(pins,doc['candidate_pack'])
        recipe_edges = edges(pin('component-recipe')['id'])
        refs = [SP.exact_pin(pins,p) for p in component['references']]
        need(refs and len(set(refs))==len(refs)
             and set(refs)<=set(actors['design-view@'+who]) & edges(ji),
             'substituted or guard-only component reference')
        need(doc['actor']==target['actor'] and doc['state']==basis['state']==target['state']
             and doc['sheet']==basis['sheet']==pin('character-sheet')
             and doc['skeleton']==basis['skeleton']==pin('skeleton')
             and basis['source_record']==pins[SAS.SOURCE] and basis['candidate_recipe']==pin('design-recipe')
             and basis['original_intent']==A.auth(pins[SI.MODE]) and {ji,cp}<=recipe_edges
             and DA.approved_live(m,mp['id'],'multiview-component-data')
             and DA.approved_live(m,pin('articulation-orders')['id'],'articulation-work-orders'),
             'wrong or unapproved source actor component evidence')
        reviewed(pin('design-observation')['id'],TR.PACK,'design-observation-review')
        reviewed(pin('component-observation')['id'],cp,'component-observation-review',ji)
        source_owner(m,m.d['artifacts'][mp['id']],'multiview-component-owner','owner-multiview-component-1')
    doc,missing = _extend(project,home,requests)
    replay()
    stages_by_role = {k:[owners[i][0] if i in owners else i for i in ids] for k,ids in actors.items()}
    return dict(plan,project=doc,requests=missing,actor_stages=stages_by_role,
                holds=['Current visual, adoption, assembly and independent pose evidence required.'])


def runtime_scope(project,home):
    """Recover the explicit factory profile inside advance-chapter without
    inferring settings from worker names or trusting an external role map.
    """
    from studio import design_work_inputs as DWI, next_metadata as NM
    from studio import character_orders as CO
    home = Path(home).resolve()
    raw = PC.canon(project)
    snapshot = PC.strict(raw)
    graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
    by,out = graph[:2]
    d = PC.strict(DWI._root(by,out,home,'src-department-profile'))
    profile = {k:d[k] for k in CO.PROFILE_FIELDS if k!='environment_mode'}
    profile['environment_mode'] = project['environment_mode']
    need(d['source_mode']=='typed-text' and d['rates']==PC.rates_of(project)
         and profile['character_mode']=='native-generated' and d['render_mode']==project['render_mode'],
         'explicit matching original department profile required')
    work = CO._orders('typed-text',list(TD._cast(project).values()),profile,d['rates'])
    from studio import typed_single_design as TSD
    prepared = NM._prepared_scope(raw,snapshot,work,home,graph)
    recovered = TSD._restore(project,prepared,home,graph)
    need(project==snapshot and PC.canon(project)==raw,'changed original project during scope recovery')
    return recovered


def after_run(m,project,home,project_path,base_sha,stages):
    """Before typed metric discovery. Return None outside this boundary."""
    from studio import typed_layout_discovery as D
    if not any(st['id']==TR.PACK for st in project['stages']):
        return None
    phase = 'current shared return and the exact signed private stage roster required'
    try:
        graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
        by,out,_,anc,_,_ = graph
        parents = anc[TR.PACK] | {TR.PACK}
        raw = next(s for s in by if s in parents and any(o['kind']==DD.RAW_KIND for o in out[s]))
        def current():
            grant = D.MA.require(m,project,DD.RAW_KIND,by[raw]['makes'])
            need(grant['project_sha256']==base_sha,'project changed')
            D._roster(graph,parents,stages,grant)
            return grant
        current()
        phase = 'original production profile, complete current shared design batch and DCP-01 required'
        scope = runtime_scope(project,home)
        result = checked(m,project,home,scope)
        if not result['requests']:
            from studio import typed_cast_retake_inputs as retakes
            held = retakes.after_actor_check(m,project,graph,project_path,base_sha,stages,current(),result)
            if held is not None:
                return held
            from studio import typed_actor_owner_requests as owner
            phase = 'Complete current actor component jobs and owner decision scope required.'
            summary = owner.pending_components(m,project,home,scope,stages,current())
            if summary is not None:
                current()
                return dict(D.CA.held('Current complete component dispatch decision required.'),
                            owner_request=summary,execution_authorized=False,
                            provider_authorized=False,media_authorized=False)
            from studio import typed_component_catalog as TC
            phase = ('approved source-bound C2 rig, actor palette, component inputs and any spoken '
                     'mouth requirements or attached prop measurements required before C3. '
                     'Each request requires a signed full-actor decision and current tool proofs. '
                     'Every actor needs independent observations, readiness, settled returns and a checked component catalog.')
            result = TC.checked(m,project,home,scope,stages,current())
        if not result['requests']:
            if not any(o['kind']==A.CC.MULTI_KIND for v in out.values() for o in v):
                return D.CA.held('approved C2 sheets, exact component intent and independent directional returns required')
            from studio import typed_pose_requests as TP, typed_pose_requirements as PRQ
            phase = ('approved C3 adoption and assembly, exact pose groups, renderer guards '
                     'and independent observation packets required')
            try:
                result = TP.checked(m,project,home,scope,stages,current())
            except PRQ.PendingSources as hold:
                current()
                need(hold.orders,'missing pose source orders')
                return dict(D.CA.held('Exact calibrated directional components required for current pose geometry.'),
                            pending_source_count=len(hold.orders),pending_amodal_count=len(hold.pending_amodal),
                            execution_authorized=False,provider_authorized=False,media_authorized=False)
            except TP.PendingAmodal as hold:
                current()
                need(hold.orders,'missing independent amodal work orders')
                return dict(D.CA.held('Current independent amodal packets required for the outstanding pose units.'),
                            pending_amodal_count=len(hold.orders),execution_authorized=False,
                            provider_authorized=False,media_authorized=False)
            if not result['requests']:
                need(not result.get('pending_amodal') and not result.get('pending_sources'),'incomplete independent pose evidence')
                return None
        phase = 'source or declaration changed while preparing typed actor requests'
        current()
        successor = D.CA.store_next(project_path,result['project'],base_sha)
        return dict(format=D.CA.FORMAT,status='NEXT_EXACT_GRAPH_PREPARED_NOT_EXECUTED',
                    holds=[dict(scope='typed-actors',reason=reason) for reason in result['holds']],
                    request_count=len(result['requests']),next_project=successor,
                    **({'pending_source_count':len(result['pending_sources'])} if result.get('pending_sources') else {}),
                    **({'pending_amodal_count':len(result['pending_amodal'])} if result.get('pending_amodal') else {}),
                    provider_authorized=False,production_ready=False,release_authorized=False,media_authorized=False,
                    executed_next_graph=False)
    except (Exception,SystemExit):
        # The existing private workers have different refusal types. Never
        # leak private evidence in a public continuation report.
        return D.CA.held(phase)
