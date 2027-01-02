"""Native C3 declarations for every actor in the current typed source.

A pack fixes the job-to-raw mapping. It does not supply an observation,
a recipe, a materialized asset, or an approval. Those remain the ordinary
workers' and independent reviewers' responsibilities.
"""
from copy import deepcopy
from pathlib import Path

from studio import typed_component_returns as returns

TCT = returns.TCT
TC, TA, PC, need = TCT.TC, TCT.TA, TCT.PC, TCT.need
CB, SP, DR, CC = TC.CB, TC.SP, TA.DR, TA.A.CC
STEMS = ('component-observation','component-recipe','component-materialized','multiview')


def _actor(project,work,target,actors,graph,jobs,pack,pins):
    """Reuse the approved source job, never an adjacent actor's singleton."""
    by,out,_,_,selected,guards = graph
    who = target['source_entity']
    order = work['actors'][who]
    subject = order['subject']
    need(subject['source_entity']==who and subject['asset_actor']==target['actor']
         and order['canonical_job']==target['work_job']
         and subject['canonical_entity']==target['canonical_entity']
         and jobs['component_basis']['state']==target['state'],'wrong source actor, order or state')

    def key(stem):
        return stem+'@'+who

    def one(stem):
        return CB._one(actors[key(stem)])

    def pin(i):
        o, = out[i]
        p = SP.pin_shape(pins[i],o['kind'])
        need(p['id']==o['id']==i and not by[i].get('diagnostic') and not guards[i],
             'hidden, draft or aliased component predecessor')
        return p

    ji,pi,bi = (one(k) for k in ('component-art-jobs','component-pack','component-batch'))
    sid = one('component-provider-request')
    units = [j['id'] for j in jobs['jobs']]
    TCT.complete(TCT.ROLE+who,project,jobs,units,by[sid]['inputs'],pins)
    sheet,rig,recipe = (one(k) for k in ('character-sheet','skeleton','design-recipe'))
    need(pi==returns.pack_id(who,ji) and bi==returns.batch_id(who,ji)
         and by[sid]['inputs'][0]==ji and list(selected[ji])[:3]==[sheet,rig,recipe]
         and list(selected[pi])==[ji,bi] and ji in selected[bi]
         and pin(pi)['sha256']==PC.sha(TA.W.canon(pack)+b'\n')
         and len(pack['items'])==len(units),'foreign C3 job, batch, candidate pack or geometry')
    rows = {}
    for stem in ('component-art-jobs','component-pack','character-sheet','skeleton','component-raw'):
        rule = work['roles'][key(stem)]
        rows[key(stem)] = []
        for i in actors[key(stem)]:
            need(TA.RUN.coordinator_mode(by[i])==rule['coordinator']
                 and dict(rule['kinds'])=={pin(i)['kind']:1},'wrong original component producer')
            rows[key(stem)].append((i,out[i][0]))

    raws = actors[key('component-raw')]
    from studio import typed_component_inputs as inputs
    if inputs.planned(by):
        ids = returns._selection_for(graph,[who],actors)[who][1]
        groups = returns.native_groups(work,who,ids,[DR.draws(j) for j in jobs['jobs']])
        expected = [q['id'] for q in groups[TA.TR.RAW]]
        need(TA.TR.next_group(graph,groups,[q['id'] for rows in groups.values() for q in rows])==(None,[]),
             'wrong native component return graph')
    else:
        expected = [returns.raw_id(j) for j in units]
    need(raws==expected and [i for i,(_,o) in selected[bi].items()
         if o['kind']==TA.DD.RAW_KIND]==raws, 'incomplete or reordered returned component batch')
    evidence = []
    for j,item,i in zip(jobs['jobs'],pack['items'],raws):
        raw = SP.pin_shape(item['raw'],TA.DD.RAW_KIND)
        measured = item['measurement']
        need(SP.exact_pin(pins,raw)==i and SP.exact_pin(pins,item['batch'])==bi
             and ji in selected[i] and by[i]['makes']==[DR.declaration(j,i)]
             and item['job']==j['id'] and type(measured['channels']) is int and measured['channels']==4
             and PC.canon(measured['canvas'])==PC.canon(j['canvas'])
             and type(measured.get('bytes')) is int and 33<=measured['bytes']<=32*1024*1024
             and type(measured.get('visible_pixels')) is int
             and 16<=measured['visible_pixels']<=j['canvas'][0]*j['canvas'][1],
             'wrong component job, raw, batch or directional measurement')
        evidence.append((j,raw,measured))
    complete = DR.complete_document(pin(ji),jobs,[(pin(bi),evidence)])
    need(PC.canon(complete)==PC.canon(pack),'incomplete, exchanged or stale directional returns')

    requests = catalog_orders(work,who,rows,units)
    for stem in STEMS:
        need(key(stem) not in actors,'caller supplied a catalog role')
        actors[key(stem)] = [sid for sid,_ in rows[key(stem)]]
    return requests


def catalog_orders(work,who,rows,units):
    """Build the same native declarations for both the audit and the live planner."""
    order = work['actors'][who]
    def key(stem):
        return stem+'@'+who
    requests = []
    def add(stem,params,member=None):
        role = key(stem)
        rule = work['roles'][role]
        need(rule['actor']==who and not rule['guard_direct'],'unexpected component actor or guards')
        parents = {k:rows[k] for k in rule['direct']}
        if member is not None:
            parents[key('component-raw')] = [member]
        q = TA.poses._request(rule,order['order_sha256'],parents,{},params)
        i = q['id']
        o, = TA.DG.declaration(q['mode'],i,q['params'])[2]
        rows.setdefault(role,[]).append((i,o))
        requests.append(q)

    add('component-observation',{})
    add('component-recipe',dict(scoped=True))
    # CC.recipe requires every job in this exact order. Only the approved
    # recipe may actually authorize CC.materialized_inputs at execution.
    for job,member in zip(units,rows[key('component-raw')],strict=True):
        add('component-materialized',dict(job=job),member)
    add('multiview',dict(scoped=True))
    return requests


def _propose(project,home,scope,plan,pins):
    """Inert projection from a completed typed_component_returns result."""
    graph = TC.TR._graph(project,home)
    work = TA.CSR._current(scope,project['character_order_scope'])
    cast = sorted(work['actors'])
    need(plan['project']==project and not plan['requests'] and scope==TA.runtime_scope(project,home)
         and cast==[r['source_entity'] for r in plan['measurements']]
         and cast==sorted(plan['component_jobs'])==sorted(plan['component_packs'])
         and all(plan[k] is False for k in ('can_execute','provider_authorized','media_authorized',
                  'actual_source_grant_verified','release_authorized','production_release')),
         'complete non-authorizing original actor return roster required')
    # Verify the original return declarations, including the selected source
    # of each raw item, before using any caller-supplied role or measurement.
    selection = returns._selection(graph,plan)
    groups,expected = returns._groups(project,graph,plan,selection,plan['component_jobs'],pins,scope=scope)
    current = returns._declared(graph,selection)
    need(current<=set(scope['auxiliary'])
         and [s for s in graph[0] if s in current]==[q['id'] for group in groups.values() for q in group]
         and TA.TR.next_group(graph,groups,current)==(None,[])
         and all(plan['actor_stages'].get(k)==v for k,v in expected.items()),
         'missing or exchanged component source, batch or raw return')
    actors = deepcopy(plan['actor_stages'])
    returns._distinct(plan['component_packs'].values())
    requests = []
    for target in plan['measurements']:
        who = target['source_entity']
        requests.extend(_actor(project,work,target,actors,graph,plan['component_jobs'][who],
                               plan['component_packs'][who],pins))
    doc,missing = TA._extend(project,home,requests)
    need({q['id'] for q in requests if q['id'] in graph[0]}<=set(scope['auxiliary'])
         and not any(k.startswith(tuple(stem+'@' for stem in STEMS)) for k in scope['bindings']),
         'component catalog cannot replace an independently bound role')
    return dict(plan,project=doc,requests=missing,actor_stages=actors,holds=[
        'Independent measurements and review, all exact materializations and current '
        'owner approval of every directional catalog are required before adoption.'])


def construction(project,home,stage,mode):
    """Match only a current, canonical C3 intermediate before articulation."""
    scope = TA.runtime_scope(project,home)
    graph = TC.TR._graph(project,home)
    by,out,_,_,selected,guards = graph
    sid = stage['id']
    need(by[sid]==stage and sid in scope['auxiliary'] and not stage.get('diagnostic')
         and len(out[sid])==1 and out[sid][0]['id']==sid,'foreign component prerequisite')
    profile = {k:scope[k] for k in TA.CSR.CO.PROFILE_FIELDS}
    req = PC.requirements(source_mode='typed-text',cast=scope['cast'],rates=scope['rates'],**profile)
    _,bound = TA.TD.context(project,scope,req,graph,home)
    work = TA.CSR._current(scope,project['character_order_scope'])
    for who,order in work['actors'].items():
        role = TCT.ROLE+who
        if role not in bound:
            continue
        if mode==TCT.PRQ.MODE:
            if bound[role]==[sid]:
                return True
            continue
        job, = bound[TC.BATCH+who]
        sheet,rig,recipe = by[job]['inputs'][:3]
        if mode==TA.GO.C3:
            stem,params = 'component-observation',{}
            ids = [job,returns.pack_id(who,job),sheet,rig]
        else:
            stem,params = 'design-adoption',dict(scoped=True)
            if stage['inputs'][:3]!=[recipe,sheet,rig]:
                continue
            ids = stage['inputs']
            pack,link = ids[3:]
            if by[pack]['inputs'][:2]!=[sheet,rig] or by[link]['inputs'][-2:]!=[by[pack]['inputs'][2],pack]:
                continue
            component_recipe = by[link]['inputs'][0]
            need(by[component_recipe]['inputs'][:4]==[job,returns.pack_id(who,job),sheet,rig],
                 'unrelated component recipe for adoption')
        if list(selected[sid])!=ids:
            continue
        rule = work['roles'][stem+'@'+who]
        parents = {}
        for key,i in zip(rule['direct'],ids,strict=True):
            need(not by[i].get('diagnostic') and len(out[i])==1 and out[i][0]['id']==i
                 and TA.RUN.coordinator_mode(by[i])==work['roles'][key]['coordinator'],
                 'wrong component parent')
            parents[key] = [(i,out[i][0])]
        q = TA.poses._request(rule,order['order_sha256'],parents,{},params)
        worker,dept,makes = TA.DG.declaration(q['mode'],q['id'],q['params'])
        return not guards[sid] and stage==dict(id=q['id'],department=dept,needs=q['needs'],
            inputs=q['inputs'],guard_inputs=[],run=['{py}',worker,q['mode']],makes=makes,retries=0)
    return False


def checked(m,project,home,scope,stages,grant):
    """Request missing observation declarations before their own packet intake.
    The completed graph must replay full approvals before adoption.
    """
    from manifest import Manifest
    from studio import signer as SG
    home = Path(home).resolve()
    plan = returns.checked(m,project,home,scope,stages,grant,packet=True)
    if plan['requests']:
        return plan
    stamp = SG.stamp(m.trust)
    pins = {i:TA.CEL.pin(a) for i,a in m.d['artifacts'].items() if a['kind']!='code'}
    result = _propose(project,home,scope,plan,pins)
    again = returns.checked(m,project,home,scope,stages,grant,packet=bool(result['requests']))
    need(PC.canon(again)==PC.canon(plan) and Manifest(m.path,project=m.project,trust=m.trust).d==m.d
         and SG.stamp(m.trust)==stamp,'component returns, source or approvals changed during planning')
    return result
