"""Source-ordered typed local plans. A declaration is never an approval.

The existing continue-scene planner owns the private worker graph. This adapter
binds its outputs back to the original preparation and rejects a global plan,
foreign ancestry or a diagnostic scene. It cannot run or authorize a stage.
"""
from pathlib import Path

from motion import worker as W
from plan import story_scene_assembly as SA
from series import scene_asset_source as SAS
from studio import department_graph as DG, production_contract as PC, run as RUN
from studio import reader_stage_requests as RS, typed_local_requests as TL
from studio import typed_stage_requests as TS, scene_pipeline_requests as SP

need = PC.need
FIELD = 'local_plans'
LOCAL = ('plan','layout','stage','actor_binding','motion','camera')
BASE = ('metric_work','local_metric','runtime_review','runtime_plan','runtime_stage')
INFO = ('scene','location','actors','source_plan_sha256','global_frames','native_range')
MODES = dict(zip(LOCAL,TL.MODES))
GLOBAL = ('plan','original-plan',TS.CONTEXT,'layout','stage','motion','camera')


def validate_shape(scope,project):
    """Cheap scope check, independent of any file reads or worker invocation."""
    if FIELD not in scope:
        return set()
    rows = scope[FIELD]
    need(scope['source_mode']=='typed-text' and scope.get('character_mode')=='native-generated'
         and project.get('source',{}).get('origin')==SAS.OS.ORIGIN and 'character_order_scope' in project
         and type(rows) is list and rows, 'original typed scene scope required')
    shared = set(GLOBAL).intersection(scope['bindings'])
    if len(rows)==1:
        from studio import typed_single_design as SD
        need(scope['audio_mode']=='wordless' and shared=={'plan',TS.CONTEXT}
             and all(len(scope['bindings'].get(k,()))==1 for k in SD.MODES),
             'one separate design plan and its complete source branch required')
    else:
        need(not shared,'original multi-scene scope cannot alias singleton production roles')
    stages, outputs, scenes = set(), set(), set()
    cursor = 0
    for r in rows:
        need(type(r) is dict and set(r)=={*INFO,*BASE,*LOCAL,'stages'}
             and type(r['stages']) is dict and set(r['stages'])==set(LOCAL)
             and all(PC.ident(r[k]) for k in (*BASE,*LOCAL,'scene','location'))
             and all(PC.ident(i) for i in r['stages'].values()) and PC.hash_ok(r['source_plan_sha256'])
             and type(r['actors']) is list and r['actors'] and all(PC.ident(i) for i in r['actors'])
             and len(set(r['actors']))==len(r['actors']), 'malformed typed local plan binding')
        for k in ('global_frames','native_range'):
            need(type(r[k]) is list and len(r[k])==2 and all(type(x) is int for x in r[k]),
                 'invalid local source interval')
        start,stop = r['global_frames']
        need(start==cursor and start<stop and r['native_range']==[start*10,stop*10]
             and r['metric_work']==rows[0]['metric_work'] and r['scene'] not in scenes,
             'wrong scene order, original metric work or editorial interval')
        cursor = stop
        scenes.add(r['scene'])
        stages.update(r['stages'].values())
        outputs.update(r[k] for k in (*BASE[1:],*LOCAL))
    used = {i for ids in scope['bindings'].values() for i in ids}
    need(len(stages)==len(rows)*len(LOCAL) and len(outputs)==len(rows)*(len(BASE)-1+len(LOCAL))
         and stages.isdisjoint(used) and stages.isdisjoint(scope['auxiliary']),
         'duplicate, hidden or shared local production stage')
    return stages


def _documents(project,home,graph,scope=None):
    by,out = graph[:2]
    need(project.get('source',{}).get('origin')==SAS.OS.ORIGIN and 'character_order_scope' in project,
         'prepared original typed story required')
    roots = {k:[TS.DS.ROOTS[k]] for k in ('source','reader-first','reader-second','reader-review',
                                         'reader-attestations','reader-roster')}
    roots.update({'source-normalized':['source-normalization'],'reader-work-orders':['reader-work-orders']})
    roots.update(RS.prepared_bindings(project,home))
    cast = sorted(project['character_order_scope']['actors'])
    need(TS.READING in roots and all(i in by for ids in roots.values() for i in ids),
         'complete native comparison and exact source roots required')
    if scope is not None:
        need(all(scope['bindings'].get(k)==ids for k,ids in roots.items())
             and sorted(scope['cast'])==cast and scope['source_sha256']==out['src-story'][0]['hash'],
             'foreign typed reading, cast or source scope')
    original = dict(bindings=roots,cast=cast)
    return TS._scene_required(project,original,home,graph,documents=True)


def design_plan(project,home,graph,scope=None):
    """Recover the factory design branch independently of a projected scene plan."""
    from studio import typed_actor_requests as TA, typed_single_design as SD
    original = TA.runtime_scope(project,home)
    need(SD.DWI.WORK in original['bindings'] and original['audio_mode']=='wordless'
         and (scope is None or all(scope['bindings'].get(k)==original['bindings'].get(k)
                                   for k in (*SD.MODES,*SD.FOLLOW))),
         'missing or substituted original design branch')
    sid, = original['bindings']['plan']
    output, = graph[1][sid]
    need(output['kind']=='plan-2' and RUN.coordinator_mode(graph[0][sid])=='compile-plan',
         'one exact factory design plan required')
    return output['id']


def _original(project,home,graph,scope=None):
    source,reading = _documents(project,home,graph,scope)
    assembly = SA.compile(source,reading)
    if SA.requires_scene_assembly(reading):
        need(len(assembly['scenes'])>1,'separate source scenes required')
    else:
        need(len(assembly['scenes'])==1,'single-world story requires exactly one projected scene')
        design_plan(project,home,graph,scope)
    return source,reading,assembly


def _info(scene):
    p = scene['plan']
    place, = p['places']
    need(p['status']=='COMPLETE' and not p['unresolved'] and p['reader']['recorded_as']=='fixture'
         and p['reader']['review'] is None, 'incomplete or non-projected plan')
    return dict(scene=scene['id'],location=place['id'],actors=[a['id'] for a in p['characters']],
                source_plan_sha256=p['plan_sha256'],global_frames=scene['global_frames'],
                native_range=scene['window']['native_range'])


def _rows(graph,assembly,project):
    """Rebuild the six local producers and their direct edges from the actual graph."""
    by,out,_,anc,selected,guards = graph
    owner = {o['id']:sid for sid,items in out.items() for o in items}
    kind = {o['id']:o['kind'] for items in out.values() for o in items}
    scenes = assembly['scenes']
    count = len(scenes)

    def series(mode,n=count):
        ids = []
        for sid,st in by.items():
            if st.get('run',[None])[-1]!=mode:
                continue
            i, = [o['id'] for o in out[sid]]
            worker,department,makes = DG.declaration(mode,sid,dict(output_id=i))
            need(RUN.coordinator_mode(st)==mode and st['run']==['{py}',worker,mode]
                 and st['department']==department and st['makes']==makes
                 and not any(by[d].get('diagnostic') for d in {sid,*anc[sid]}),
                 'foreign or draft typed scene producer '+mode)
            ids.append(i)
        need(len(ids)==n,'missing, extra or untrusted typed producer '+mode)
        return ids

    def exact(i,ids,guard=()):
        sid = owner[i]
        need(list(selected[sid])==ids and len(set(ids))==len(ids)
             and set(guards[sid])==set(guard)
             and set(by[sid]['needs'])=={owner[x] for x in [*ids,*guard]},
             'wrong ordered scene inputs, guard or predecessor for '+i)

    def outputs(k):
        return [i for i in kind if kind[i]==k]

    roles = {k:series(mode) for k,mode in MODES.items()}
    metrics = series(SP.LM.RETURN)
    reviews = series(SP.LM.REVIEW)
    runtime = {m:series(m) for m in SP.RT.MODES}
    work, = series(SP.M.MODE,1)
    intrinsic, = series(SP.I.MODE,1)
    plans = roles['plan']
    if count==1:
        from studio import typed_single_design as SD
        original, = out[SD._stages(by)['plan']]
        plans = [original['id'],*plans]
    need(outputs('plan-2')==plans and outputs(SP.M.KIND)==[work]
         and outputs(SP.LM.RETURN)==metrics and outputs(SP.LM.REVIEW)==reviews
         and all(outputs(m)==ids for m,ids in runtime.items()), 'global, foreign or duplicate local producer')
    exact(work,[intrinsic,'story-source','story-reading'])
    # SP.continuation fixes these ordinal identities from the actual metric
    # work. Reordering complete stage families cannot relabel another scene.
    seed = W.sha(W.canon([project['name'],work]))[:12]
    model, = [o['id'] for items in out.values() for o in items if o.get('source')
              and o['kind']=='data' and Path(o['path'])==W.MODEL.resolve()]
    rows,packages = [],{}
    for n,scene in enumerate(scenes):
        values = {k:v[n] for k,v in roles.items()}
        r = dict(_info(scene),**values,metric_work=work,local_metric=metrics[n],
                 runtime_review=runtime[SP.RT.REVIEW][n],runtime_plan=runtime[SP.RT.PLAN][n],
                 runtime_stage=runtime[SP.RT.STAGE][n],stages={k:owner[i] for k,i in values.items()})
        rr,rp,rs,metric = [r[k] for k in ('runtime_review','runtime_plan','runtime_stage','local_metric')]
        need([rr,rp,rs]==[f'sp-{seed}-s{n+1:03d}-{k}' for k in ('review','plan','stage')],
             'runtime scope does not match original scene ordinal')
        p,l,t,a,m,c = [values[k] for k in LOCAL]
        exact(metric,[reviews[n]])
        exact(rr,[metric])
        exact(rp,[rr])
        exact(rs,[rp,metric])
        exact(p,[rp])
        exact(l,[p,metric])
        exact(t,[p,l,rs])
        raw = list(selected[owner[a]])[4:]
        exact(a,[p,l,t,intrinsic,*raw])
        width = len(TL.AB.ROLES)
        need(len(raw)==width*len(r['actors']),'foreign local actor count')
        actors = []
        for pos,who in enumerate(r['actors']):
            ids = raw[pos*width:(pos+1)*width]
            need([kind[i] for i in ids]==list(TL.AB.ROLES.values())
                 and packages.setdefault(who,ids)==ids,'different actor package at local scene')
            actors.append(dict(zip(TL.AB.ROLES,ids)))
        rigs,sheets,joints = ([x[k] for x in actors] for k in ('rig','sheet','articulation'))
        review = list(selected[owner[reviews[n]]])
        need(review[0]==work and [i for i in review if kind[i]=='skeleton']==rigs
             and [i for i in review if kind[i]=='articulation']==joints,
             'foreign local metric work or actor evidence')
        exact(m,[p,l,t,a,*rigs,*sheets,*joints,model])
        exact(c,[p,t,m,a,*rigs],joints)
        rows.append(r)
    need(len({i for ids in packages.values() for i in ids})==len(packages)*len(TL.AB.ROLES),
         'one actor package cannot supply multiple characters')
    # typed_metric_requests orders the adopted packages by canonical source
    # entity. Tie each local actor back to those exact original selections.
    actor, = series(TL.AB.A.MODE,1)
    combined = list(selected[owner[intrinsic]])
    need(len(combined)>=2 and combined[1]==actor and kind[combined[0]]==SAS.WORK,
         'different combined intrinsic or source work')
    raw_sha = out['src-story'][0]['hash']
    ordered = sorted(packages,key=lambda a:SAS.OA.entity(raw_sha,a))
    roots = list(selected[owner[actor]])[:3]
    need(len(roots)==3 and roots[1]==combined[0] and kind[roots[0]]==SAS.SOURCE,
         'different original actor source work')
    exact(actor,[*roots,*(i for a in ordered for i in packages[a])])
    return rows


def from_result(project,home,inputs,current_pins,result):
    """Validate the continuation against the same original roots before saving its bindings."""
    home = Path(home).resolve()
    need(result.get('project') and result.get('can_execute') is False
         and result.get('production_release') is False and result.get('media_authorized') is False,
         'unexecuted complete typed continuation required')
    expected = TL.continuation(project,home,inputs,current_pins)
    need(expected['project'] and all(PC.canon(expected[k])==PC.canon(result[k]) for k in
         ('project','requests','ordinary_scenes','scene_bindings')), 'foreign or reordered local continuation')
    doc = result['project']
    graph = PC.project_structure(doc,RUN.PL.POLICY,PC.ROOT,home)
    source,reading,assembly = _original(doc,home,graph)
    rows = _rows(graph,assembly,doc)
    wp,work = SP.document(inputs['metric_work'],SP.M.KIND,current_pins)
    need(work['assembly_sha256']==assembly['assembly_sha256'] and work['clock']==assembly['clock']
         and len(rows)==len(work['scenes'])==len(inputs['metric_returns'])==len(result['ordinary_scenes'])
         and work['raw_source']['id']==graph[1]['src-story'][0]['id']
         and work['raw_source']['sha256']==reading['text_sha256'] and work['source_event'],
         'different original source, assembly, event or local scene count')
    for key,value in (('source',source),('reading',reading)):
        need(work[key]['id']=='story-'+key and work[key]['sha256']==W.sha(W.canon(value,ascii=False)+b'\n'),
             'different normalized story or reader evidence')
    for r,b,j,env in zip(rows,result['ordinary_scenes'],work['scenes'],inputs['metric_returns']):
        mp,ret = SP.document(env['record'],SP.LM.RETURN,current_pins)
        scope = SP.RT.source_plan(source,reading,work,wp,ret,mp)
        need(all(r[k]==v for k,v in b.items()) and wp['id']==r['metric_work']
             and mp['id']==r['local_metric'] and j['scene']==r['scene']==scope['scene']
             and scope['global_frames']==r['global_frames'] and scope['local_native_range']==r['native_range']
             and scope['location']==r['location'] and scope['source_units']==j['source_units'],
             'different runtime projection, location, input order or source clock')
    return rows


def bind(scope,project,home,inputs,current_pins,result):
    """Re-pin a previously checked incoming scope. No approval is inherited."""
    raw = PC.canon(project)
    if PC.sha(raw)!=scope['project_sha256']:
        raw = TS.PF.canon(project)
    current = PC.scope_data(PC.canon(scope),PC.digest(scope),raw,project)
    rows = from_result(project,home,inputs,current_pins,result)
    updated = result['project']
    ids = {i for r in rows for i in r['stages'].values()}
    if FIELD in current:
        need(PC.canon(rows)==PC.canon(current[FIELD]),'changed prior local binding')
    before = {s['id'] for s in project['stages']}
    mapped = {i for v in current['bindings'].values() for i in v}
    need(before==mapped|set(current['auxiliary'])|(ids if FIELD in current else set())
         and mapped.isdisjoint(current['auxiliary']), 'unmapped prior declaration')
    auxiliary = [s['id'] for s in updated['stages'] if s['id'] not in mapped|ids]
    bound = dict(current,project_sha256=PC.digest(updated),auxiliary=auxiliary,local_plans=rows)
    graph = PC.project_structure(updated,RUN.PL.POLICY,PC.ROOT,Path(home).resolve())
    verify_scope(updated,bound,home,graph)
    return bound


def advance(project,home,inputs,current_pins,*,scope=None):
    """Propose the actual next private declaration set from pinned scene metadata."""
    planner = SP._planner(project,inputs)
    result = planner(project,home,inputs,current_pins)
    if not result.get('project') or planner is not TL.continuation:
        return result
    if scope is None:
        return dict(result,local_plans=from_result(project,home,inputs,current_pins,result))
    return dict(result,scope=bind(scope,project,home,inputs,current_pins,result))


def _current(m,project,graph,rows,assembly):
    """The non-static boundary requires live grants, witnesses and immutable receipts."""
    from studio import media_authority as MA, lineage as LN
    from studio import scene_ordinary_plan as OP
    from gateset import Ctx
    from manifest import Manifest
    from finish import production_cels as CEL
    need(type(m) is Manifest and m.project==project['name'],'current runner manifest required')
    if len(rows)==1:
        from studio import typed_single_design as SD
        TS._current(m,project,graph,[graph[1][s][0]['id'] for s in SD._stages(graph[0]).values()])
    for r,s in zip(rows,assembly['scenes']):
        i = r['plan']
        st = graph[0][r['stages']['plan']]
        with MA.stage_scope(m,project,OP.MODE,OP.declaration(i)):
            TS._current(m,project,graph,[i])
            a = m.d['artifacts'][i]
            need(CEL.selected(a)==[r['runtime_plan']] and LN.proven(m,i,st)
                 and m.file(i).read_bytes()==W.canon(s['plan']), 'unproven or stale ordinary local plan')
            findings = OP.gate(Ctx(PC.ROOT,project,m.file(i),m=m,id=i))
            need([x['verdict'] for x in findings if x['rule']=='TSOP-01']==['PASS']
                 and not any(x['verdict']=='FAIL' for x in findings),'current local semantic replay failed')
    need(Manifest(m.path,m.project,trust=m.trust).d==m.d and m.source_ok(),
         'source or manifest changed across local scene reviews')


def verify_scope(project,scope,home,graph,*,manifest=None):
    """Return exclusively owned stage IDs. Without manifest, verify declarations only."""
    if FIELD not in scope:
        return set()
    ids = validate_shape(scope,project)
    _,_,assembly = _original(project,Path(home).resolve(),graph,scope)
    rows = _rows(graph,assembly,project)
    need(PC.canon(scope[FIELD])==PC.canon(rows),'different local scope, scene order, clock or plan ancestry')
    if manifest is not None:
        _current(manifest,project,graph,rows,assembly)
    return ids


def enrich(project,scope,home,rows,graph,*,manifest=None):
    """Expose concrete dependencies without granting any singleton-role credit."""
    need(not set(GLOBAL).intersection(scope['bindings']), 'singleton plan or context cannot stand in for local scenes')
    _,_,assembly = _original(project,Path(home).resolve(),graph,scope)
    info = [_info(scene) for scene in assembly['scenes']]
    by,out = graph[:2]
    kinds = [o['kind'] for items in out.values() for o in items]
    if FIELD in scope:
        verify_scope(project,scope,home,graph,manifest=manifest)
        info = scope[FIELD]
        missing = ['current-plan-receipts-and-independent-reviews'] if manifest is None else ['scene-local-consumer']
        status = 'WAIT_CURRENT_APPROVAL' if manifest is None else 'EXACT_DECLARATION_HELD'
        detail = 'Separate local plans require current evidence and scene-local consumers. No global replacement.'
    else:
        need('plan-2' not in kinds and not any(st.get('run',[None])[-1]==TL.OP.MODE for st in by.values()),
             'unbound or substituted local plan')
        missing = []
        if not any(o.get('source') and o['kind']=='data' and Path(o['path'])==W.MODEL.resolve()
                   for items in out.values() for o in items):
            missing.append('native-segment-model')
        for k in (SAS.SOURCE,SAS.WORK,TL.AB.A.KIND,SP.I.KIND,SP.M.KIND,'audio-intent'):
            need(kinds.count(k)<=1,'ambiguous typed scene predecessor '+k)
            if k not in kinds:
                missing.append(k)
        if scope['audio_mode']=='spoken' and SP.L.KIND not in kinds:
            missing.append(SP.L.KIND)
        for k in (*SP.LM.MODES,*SP.RT.MODES):
            need(kinds.count(k)<=len(info),'extra local production declaration '+k)
            if kinds.count(k)<len(info):
                missing.append(k)
        missing.append(TL.OP.MODE)
        status = 'WAIT_LOCAL_PLAN'
        detail = 'Current source-bound intrinsic packages, local metric returns and signed runtime plans required.'
    held = {'plan','original-plan',TS.CONTEXT}
    return [dict(row,status=status,missing=missing,detail=detail,proposal=None,local_plans=info,
                 provider_authorized=False,production_release=False,execution_authorized=False,
                 media_authorized=False) if row['role'] in held else row for row in rows]


def _match_scene(row,scene,profile):
    start,stop = row['native_range']
    need(scene['scene']==row['scene'] and scene['source_plan_sha256']==row['source_plan_sha256']
         and scene['actors']==row['actors'] and scene['locations']==[row['location']]
         and scene['clock']==dict(native_samples=stop-start+1,editorial_offset_native=start,
                                  rates=profile['rates']), 'wrong source scene, clock, location, plan or cast')


def department_inputs(project,scope,home,graph,orders,text,compared):
    """Run after the factory profile and independent comparison have been replayed.

    Local producers remain separate from singleton contract bindings. The caller
    checks those through next_metadata even when every local declaration exists.
    """
    from studio import chapter_department_orders as DO
    profile,scenes = orders['profile'],orders['scenes']
    need(FIELD in scope and all(scope.get(k)==profile[k] for k in DO.CHOICES)
         and len(scope[FIELD])==len(scenes)
         and PC.canon(orders)==PC.canon(DO.prepare(text,compared,profile)),
         'different original typed department orders, profile or count')
    verify_scope(project,scope,home,graph)
    for row,scene in zip(scope[FIELD],scenes):
        _match_scene(row,scene,profile)
    return {r['scene']:r for r in scope[FIELD]}


def _geometry(row,graph,bound):
    """Only consume the packages selected for this scene by its actual worker."""
    by,out,_,_,selected,guards = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    local = {k:[v] for k,v in row['stages'].items()}
    assets = list(selected[row['stages']['actor_binding']])[4:]
    width = len(TL.AB.ROLES)
    need(len(assets)==width*len(row['actors']),'wrong local asset count')
    for n,a in enumerate(row['actors']):
        inputs = dict(zip(TL.AB.ROLES,assets[n*width:(n+1)*width]))
        rig,art = inputs['rig'],inputs['articulation']
        need([i for i,(_,o) in selected[owners[art]].items() if o['kind']=='skeleton']==[rig]
             and rig in selected[row['stages']['camera']] and art in guards[row['stages']['camera']],
             'wrong local rig or articulation guard for '+a)
        for key,i in [('skeleton@'+a,rig),('articulation@'+a,art)]:
            sid = owners[i]
            need(len(out[sid])==1 and not by[sid].get('diagnostic')
                 and (key not in bound or bound[key]==[sid]),'foreign local character evidence '+key)
            local[key] = [sid]
    return local


def design_continuity(graph,bound):
    """Account for the factory continuity order without using it as a scene input."""
    key = 'source-continuity-requirements'
    if key not in bound:
        return None
    from studio import typed_single_design as SD
    ids = SD._stages(graph[0])
    need(key in ids and all(bound.get(k)==[s] for k,s in ids.items()),
         'unverified singleton continuity order')
    return ids[key]


def department_scene(project,home,graph,profile,scene,row,bound,report):
    """Scoped metadata proposals only. Never satisfy a global job from one scene.

    Use the same contract, parameter and runner checks as the factory. Reuse
    requires exact reconstruction, including the selected/guard distinction.
    """
    from studio import department_stage_requests as DS
    from studio.chapter_pipeline_requests import _reuse_lookup
    _match_scene(row,scene,profile)
    need(report['scene']==scene['scene'] and report['source_plan_sha256']==row['source_plan_sha256'],
         'different department scene report')
    req = DS.contract(scene,profile)
    local = _geometry(row,graph,bound)
    by,out,_,_,selected,guards = graph
    reuse = _reuse_lookup(project,home,DG.ROOT,selected,guards)
    for k,ids in local.items():
        if k not in LOCAL:
            DS._bound_role(k,req[k],ids,graph,profile)
    requests = []
    report['local_inputs'] = {k:dict(stage=row['stages'][k],output=row[k],mode=MODES[k],
                                      status='DECLARED_NOT_APPROVED') for k in LOCAL}
    for order in scene['orders']:
        k = order['role']
        if k not in ('source-continuity-requirements','actor-visibility'):
            continue
        if k in bound:
            need(k=='source-continuity-requirements' and design_continuity(graph,bound)
                 and bound['plan']!=local['plan'], 'a singleton cannot replace '+k)
        need(order['applicable'] and req[k].mode=='production',
             'a singleton or inactive job cannot stand in for '+k)
        deps = DS._active(order,req,local)
        need(not any(deps[x] for x in ('ancestors','any_direct','any_ancestors'))
             and all(d in local for d in deps['inputs']+deps['guards']),
             'missing exact local dependencies for '+k)
        direct = [local[d][0] for d in deps['inputs']]
        guard = [local[d][0] for d in deps['guards']]
        ids = [o['id'] for s in direct for o in out[s]]
        guarded = [o['id'] for s in guard for o in out[s]]
        params = DS._params(order,scene)
        q = dict(id=params['output_id'],mode=DS._mode(order),needs=direct+guard,inputs=ids,params=params)
        worker,dept,makes = DG.declaration(q['mode'],q['id'],params)
        need(params.get('scoped') is True and worker in req[k].workers and dept==req[k].department
             and len(makes)==1 and dict(req[k].kinds)=={makes[0]['kind']:1},
             'unscoped or wrong local worker '+k)
        old = reuse(q,worker,makes[0],guarded)
        record = report['roles'][k]
        record.pop('stages',None)
        record.update(missing=[],guards=deps['guards'],scene=row['scene'])
        record.pop('reason',None)
        if old is None:
            need(DS._offer(project,home,scene,order,req[k],deps,local,graph,None)==q,
                 'different local declaration or selected roles '+k)
            requests.append(q)
            record.update(status='DECLARATION_READY_NOT_APPROVED',proposal=q)
        else:
            need(not RUN.media_stage(old) and not old.get('diagnostic')
                 and (q['id'] not in by or q['id']==old['id'])
                 and all(o['id']!=q['id'] or s==old['id'] for s,items in out.items() for o in items),
                 'conflicting local declaration '+k)
            DS._check_edges(order,deps,dict(local,**{k:[old['id']]}),graph)
            record.update(status='DECLARED_NOT_APPROVED',stages=[old['id']],proposal=None)
        report['manual_stage_types'].pop(k,None)
    return requests


def preview_binding(project,home,graph,profile,scene,current_pins,plan,guide,*,scope=None):
    """Additional source checks after DB._local_inputs checks the actual numerical guide.

    A one-scene guide may be valid in isolation and still belong to another
    original project or ordinal. Keep chapter and single-world consumers intact.
    """
    from studio import chapter_department_orders as DO, department_stage_requests as DS
    if profile['source_mode']!='typed-text':
        return
    plans = [o['id'] for items in graph[1].values() for o in items if o['kind']=='plan-2']
    if len(plans)<=1 and 'character_order_scope' not in project:
        return
    if len(plans)<=1:
        _,reading = _documents(project,Path(home).resolve(),graph)
        if not SA.requires_scene_assembly(reading):
            return
    need(isinstance(scope,(tuple,list)) and len(scope)==2,
         'current ordered local scope required for a multi-scene preview')
    s = PC.scope_data(*scope,PC.canon(project),project)
    need(FIELD in s and all(s.get(k)==profile[k] for k in DO.CHOICES),
         'different typed preview profile or missing ordered scene scope')
    home = Path(home).resolve()
    DS._source_graph(project,home,profile,graph)
    verify_scope(project,s,home,graph)
    row, = [r for r in s[FIELD] if r['scene']==scene['scene']]
    _match_scene(row,scene,profile)
    pp,P = SP.document(plan,'plan-2',current_pins)
    need(pp['id']==row['plan'] and plan['raw']==W.canon(P)
         and P['plan_sha256']==row['source_plan_sha256']==DO.X.sha({k:v for k,v in P.items() if k!='plan_sha256'}),
         'foreign or noncanonical local preview plan')
    pins = guide['ordinary_scene_scope']
    for k in ('plan','stage','actor_binding','motion','camera'):
        need(k in pins and SP.exact_pin(current_pins,pins[k])==row[k],
             'wrong scene in preview geometry '+k)
    return row['scene']
