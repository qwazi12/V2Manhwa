"""One source-first request for a reviewed original cast.

This is an adapter for the ordinary provider request and observation stages.
Its temporary validation map is never a singleton plan or a production
binding. Only the existing workers and gates can publish approved evidence.
"""
from pathlib import Path

from assets import design_dispatch as DD, original_authoring as OA, scene_design_intent_worker as SI
from series import scene_asset_source as SAS
from studio import production_contract as PC, provider_request_stage as PRQ
from studio import provider_tool_inputs as PTI, reader_commit_reveal as CR

from studio import provider_position as PP, provider_preflight_stage as PF

PREFLIGHT = 'scene-design-preflight'

POSITIONS = {'scene-design-budget':PP.BUDGET,'scene-design-ledger':PP.LEDGER}
JOB = 'scene-design-art-jobs'
ROLE = 'scene-design-provider-request'
PREFIX = 'scene-design-tool-'
TOOLS = tuple('design-tool-'+k for k in PRQ.TOOLS)
CHOICE = 'src-scene-design-choices'
DISPATCH = 'src-scene-design-dispatch'
STORY = 'src-story'
DEPT = 'character-design'
need = PC.need


def profile():
    return PRQ.Profile(DEPT,JOB,DD.JOB_KIND,TOOLS)


def _home(by):
    """Recover the runner's source ID base without opening any supplied file."""
    raw = by[JOB]['inputs'][2]
    name, sep, suffix = raw.partition(':')
    rel = Path(suffix)
    path = Path(by[STORY]['files'][0])
    need(name=='src' and sep and rel.parts and not rel.is_absolute() and '..' not in rel.parts
         and path.is_absolute() and len(path.parents)>=len(rel.parts),
         'invalid typed story root')
    home = path.parents[len(rel.parts)-1]
    need(home / rel==path and home!=Path(home.anchor),'wrong typed story source path')
    return home


def _chain(by):
    """Check the same original roots and non-diagnostic producers on direct replay."""
    from studio import design_work_inputs as DWI, run as RUN
    DWI._one_dispatch(by)
    home = _home(by)

    def root(sid):
        st = by[sid]
        f, = st['files']
        h = st['assets'][f]['sha256']
        need(Path(f).is_relative_to(home) and PC.hash_ok(h)
             and st==dict(id=sid,kind='data',files=[f],department='intake',
                          assets={f:{'sha256':h,'is':'exact caller-pinned '+sid[4:]}}),
             'foreign typed source root '+sid)
        i, = RUN.stage_artifact_ids(st,home)
        return i

    def stage(sid, dept, worker, mode, output, parents, ids):
        st = by[sid]
        need(st.get('run')==['{py}',worker,mode] and st.get('department')==dept
             and st.get('makes')==[output] and st.get('cwd','.')=='.'
             and st.get('diagnostic',False) is False and not st.get('guard_inputs')
             and st['needs']==parents and st['inputs']==ids and RUN.coordinator_mode(st)==mode,
             'changed typed design producer or input roster '+sid)

    raw = root(STORY)
    read = by['reading-normalization']
    norm = by['source-normalization']
    roots = ['src-reader-first','src-reader-second','src-reading-review','src-reader-attestations']
    need(RUN.coordinator_mode(norm)=='normalize-source' and not norm.get('diagnostic')
         and norm['inputs']==[raw] and norm['needs']==[STORY] and not norm.get('guard_inputs')
         and RUN.coordinator_mode(read)=='normalize-reading' and not read.get('diagnostic')
         and not read.get('guard_inputs')
         and read['needs']==[STORY,'source-normalization',*roots,'reader-work-orders',*CR.BIND_KINDS]
         and read['inputs']==[raw,'story-source',*(root(k) for k in roots),'reader-work-orders',*CR.BIND_KINDS],
         'current reviewed reader protocol required for typed design')
    stage(SAS.SOURCE,'planning',SAS.WORKER,SAS.SOURCE,SAS.declaration(SAS.SOURCE,SAS.SOURCE),
          [STORY,'source-normalization','reading-normalization'],[raw,'story-source','story-reading'])
    stage(SAS.WORK,'planning',SAS.WORKER,SAS.WORK,SAS.declaration(SAS.WORK,SAS.WORK),
          [SAS.SOURCE],[SAS.SOURCE])
    stage(SI.MODE,DEPT,SI.WORKER,SI.MODE,SI.declaration(SI.MODE),
          [SAS.SOURCE,SAS.WORK,STORY,CHOICE],[SAS.SOURCE,SAS.WORK,raw,root(CHOICE)])
    job = dict(id=JOB,kind=DD.JOB_KIND,path=PRQ.RO.scoped(JOB,'design-art-jobs.json'))
    stage(JOB,DEPT,'assets/design_dispatch.py','design-art-jobs',job,
          [SAS.WORK,SI.MODE,STORY,DISPATCH],[SAS.WORK,SI.MODE,raw,root(DISPATCH)])


def validate_request(st,by,owner,proofs):
    """Additional checks after the ordinary request has verified all four proofs."""
    output, = st['makes']
    ids = st['inputs']
    if output['role']!=ROLE:
        need(ids[0]!=JOB and owner[ids[0]][0]!=JOB,
             'shared scene design job cannot be relabeled as a singleton request')
        return
    need(ids[0]==JOB and owner[JOB]==(JOB,DD.JOB_KIND) and set(proofs)==set(TOOLS),
         'wrong shared design job or validation family')
    _chain(by)
    from studio import typed_single_design as TSD
    TSD.validate_request(by,st)
    roots = [PTI.ROOTS[k] for k in TOOLS]
    originals = ids[-len(TOOLS):]
    proof_stages = [owner[proofs[k]][0] for k in TOOLS]
    need([owner[i][0] for i in originals]==roots
         and ids==[JOB,*by[JOB]['inputs'],*originals]
         and st['needs']==[JOB,*by[JOB]['needs'],*roots,*proof_stages]
         and st['guard_inputs']==sorted(proofs.values())
         and st['id']==output['id']=='request-'+PC.digest([ROLE,ids])[:32],
         'substituted original, proof guard or shared design request')
    for key,sid in zip(TOOLS,roots):
        src = by[sid]
        f, = src['files']
        _,kind = PRQ.V.ROLES[key]
        need(src==dict(id=sid,department=DEPT,kind=kind,files=[f],
                       assets={f:{'sha256':src['assets'][f]['sha256'],'is':'exact caller-pinned '+key+'-input'}}),
             'noncanonical original design tool '+key)
    need(not any(sid!=st['id'] and any(o['kind']==PRQ.KIND and
                 (o.get('role')==ROLE or JOB in other.get('inputs',())) for o in other.get('makes',()))
                 for sid,other in by.items()), 'duplicate request for the shared design work')


def _cast(project):
    work = project['character_order_scope']
    cast = work['actors']
    need(work['format']=='character-order-scope-1' and PC.hash_ok(work['work_sha256'])
         and work['source_sha256'] is None and all(a['canonical_job'].startswith('scene-design:') for a in cast.values())
         and project['source']['origin']==SAS.OS.ORIGIN and cast
         and len({a['canonical_job'] for a in cast.values()})==len(cast),
         'current original native character roster required')
    return cast


def subject(project,doc,jobs):
    """Require the whole DAJ-01 roster and replay the existing per-actor identity checks."""
    from assets import design_returns as DR
    cast = _cast(project)
    by = {s['id']:s for s in project['stages']}
    work, intent, raw, dispatch = by[JOB]['inputs']
    refs = {p['id']:p for p in doc['references']}
    rows = doc['jobs']
    need(doc['format']==DD.FORMAT and doc['version']==DD.RULES
         and doc['authority']=='DESIGN_CANDIDATE_WORK_ORDER_ONLY'
         and all(doc[k] is False for k in ('provider_authorized','art_approved','production_release'))
         and doc['jobs_sha256']==DD.AD.digest({k:v for k,v in doc.items() if k!='jobs_sha256'})
         and doc['work_order']['id']==work==doc['work_order']['kind']==SAS.WORK
         and doc['intent']['id']==dispatch and doc['intent']['kind']=='data'
         and len(doc['references'])==2 and set(refs)=={raw,intent} and refs[raw]['kind']=='data'
         and intent==SI.MODE and refs[intent]['kind']==OA.KIND
         and jobs==[j['id'] for j in rows]==sorted(set(jobs)),
         'exact complete source-first design job set required')
    source, = by[STORY]['assets'].values()
    envelope, = by[DISPATCH]['assets'].values()
    need(refs[raw]['sha256']==source['sha256'] and doc['intent']['sha256']==envelope['sha256'],
         'stale design source or dispatch pin')
    groups = {actor:[] for actor in cast}
    seen = set()
    for unit in jobs:
        j = DR.job_for(doc,unit)
        who = j['subject']['plan_subject']
        key = who,j['role'],j['state']
        need(who in cast and j['work_job']==cast[who]['canonical_job']
             and j['subject']['canonical_entity']==OA.entity(source['sha256'],who)
             and j['source_spans'] and key not in seen, 'duplicate, foreign or stale scene design job')
        seen.add(key)
        groups[who].append(j['id'])
    for actor,units in groups.items():
        need(units,'missing actor in shared design request')
        PRQ._subject('design-provider-request@'+actor,project,doc,units)


def require_source_cast(m,project):
    """Runtime only, after normal job, approval, lineage and witness verification."""
    from studio import typed_single_design as TSD
    records = m.d['artifacts']
    rec = records[SAS.SOURCE]
    need(rec['kind']==SAS.SOURCE and rec['draft'] is False and SAS.SOURCE in m._all_upstream(JOB)
         and SAS.DA.approved_live(m,SAS.SOURCE,'source-context')
         and SAS.DA.approved_live(m,SAS.WORK,'source-design-work') and OA.authorized(m,SI.MODE),
         'missing original source authority ancestry')
    path = m.file(SAS.SOURCE)
    need(path==path.resolve() and path.is_relative_to(m.root/'.store'/SAS.SOURCE)
         and path.suffix=='.json' and path.is_file() and path.stat().st_nlink==1,
         'wrong original source authority path')
    source = PRQ.G.parse(path.read_bytes(),rec['sha256'],'current typed source authority')
    raw = next(s for s in project['stages'] if s['id']==JOB)['inputs'][2]
    need(source['format']==SAS.SOURCE_RULE and source['source_event']==m.d['source']['event']
         and TSD.authority(m,project,source)
         and source['source']==DD.PC.pin(records[raw]),
         'current reviewed original source authority required')
    cast = _cast(project)
    planned = {j['subject']['source_entity']:j['job_id'] for j in SAS.design_jobs(source['source_scope'])
               if j['subject']['kind']=='character'}
    need(planned=={actor:q['canonical_job'] for actor,q in cast.items()},
         'signed source and requested character jobs differ')


def verify_declaration(project,st):
    """Narrow declaration-only inspection. No tool bytes or signatures are read."""
    from studio import provider_attestation as PA
    _cast(project)
    by = {s['id']:s for s in project['stages']}
    need(by.get(st['id'])==st and len(by)==len(project['stages']),'foreign or repeated design declaration')
    o, = st['makes']
    if o['kind']==PRQ.KIND:
        need(o['role']==ROLE,'not a source-first design request')
        return PRQ.validate_inputs(st,by,st['inputs'],_home(by))
    if o['kind']==PF.KIND:
        need(o['request_role']==ROLE,'not a source-first preflight')
        return PF.validate_inputs(st,by,st['inputs'],_home(by))
    if o['kind'] in PP.KINDS:
        need(o['request_role']==ROLE,'not a source-first budget or ledger')
        return PP.validate_inputs(st,by,st['inputs'],_home(by))
    need(o['kind'] in PA.KINDS and o['request_role']==ROLE,'not a source-first observation')
    parent, = st['needs']
    q = PA.proposal(by[parent],o['kind'])
    need(st['id']==o['id']==q['id'],'unexpected shared design observation identity')
    return PA.validate_inputs(st,by,st['inputs'],_home(by))


def context(project,scope,req,graph,home):
    """Extend only the arguments of the provider fault checks, never scope.bindings."""
    from studio import design_work_inputs as DWI, provider_attestation as PA, typed_stage_requests as TS
    by,out = graph[:2]
    bound = scope['bindings']
    if (scope.get('source_mode')!='typed-text' or scope.get('character_mode')!='native-generated'
            or 'character_order_scope' not in project or JOB not in by or TS.READING not in bound):
        return req,bound
    from studio import typed_single_design as TSD
    multi = TS._scene_required(project,scope,Path(home).resolve(),graph)
    if not multi and not TSD.ready(project,scope,graph,home):
        return req,bound
    cast = _cast(project)
    _chain(by)
    need(set(cast)==set(scope['cast']) and bound.get('original-design-choices')==[CHOICE]
         and {SAS.SOURCE,SAS.WORK,SI.MODE,DISPATCH,JOB}<=set(scope['auxiliary'])
         and (not multi or not {'plan','original-plan',TS.CONTEXT,DWI.WORK,OA.KIND}.intersection(bound))
         and not any(k.startswith(('design-art-jobs@','design-provider-request@')) for k in bound),
         'source-first design cannot replace or duplicate a singleton design request')
    intent = DD.validate_intent(PC.strict(DWI._root(by,out,home,DISPATCH)))
    need(intent['work_jobs']==sorted(a['canonical_job'] for a in cast.values()),
         'current dispatch must cover the complete character roster')
    for key in TOOLS:
        if key+'-input' in bound:
            sid = PTI.ROOTS[key]
            need(bound[key+'-input']==[sid],'foreign original design tool')
            if key=='design-tool-provider-executable':
                need(out[sid][0]['hash']==intent['model']['executable_sha256'],
                     'different executable and source design dispatch')
    checks,mapped = dict(req),dict(bound)
    keys = [ROLE,*(PREFIX+k for k in PA.KINDS),*POSITIONS,PREFLIGHT]
    need(not {JOB,*keys}.intersection(req.keys() | bound.keys()),
         'scene design may not alias canonical roles')
    mapped[JOB] = [JOB]
    checks[ROLE] = PC.Role(ROLE,DEPT,((PRQ.KIND,1),),direct=(JOB,*(t+'-input' for t in TOOLS)),
                           guard_direct=TOOLS,workers=(PRQ.WORKER,))
    for kind in PA.KINDS:
        key = PREFIX+kind
        checks[key] = PC.Role(key,DEPT,((kind,1),),per_request=(ROLE,),workers=(PA.WORKER,),
                              exact_parent_kinds=((PRQ.KIND,1),))
    checks[PREFLIGHT]=PC.Role(PREFLIGHT,DEPT,((PF.KIND,1),),per_request=(ROLE,),many=True,
                              any_direct=(ROLE,*(PREFIX+k for k in PA.KINDS)),workers=(PF.WORKER,),
                              exact_parent_kinds=tuple((k,1) for k in PF.KINDS))
    for key,kind in POSITIONS.items():
        prev = (ROLE,) if kind==PP.BUDGET else (ROLE,'scene-design-budget')
        checks[key]=PC.Role(key,DEPT,((kind,1),),any_direct=prev,many=True,workers=(PP.WORKER,))
    for sid,st in by.items():
        for o in st.get('makes',()):
            if o['kind']==PRQ.KIND and o.get('role')==ROLE:
                key = ROLE
            elif o['kind'] in PA.KINDS and o.get('request_role')==ROLE:
                key = PREFIX+o['kind']
            elif o['kind']==PF.KIND and o.get('request_role')==ROLE:
                key = PREFLIGHT
            elif o['kind'] in PP.KINDS and o.get('request_role')==ROLE:
                key, = [k for k,v in POSITIONS.items() if v==o['kind']]
            else:
                continue
            need(key not in mapped and sid in scope['auxiliary'] and verify_declaration(project,st),
                 'unbound or duplicate shared design declaration')
            mapped[key] = [sid]
    from studio import typed_component_transport as TCT
    from studio import typed_component_evidence as TCE
    mapped = TCT.context(project,scope,checks,graph,home,mapped)
    mapped = TCE.context(scope,checks,graph,mapped)
    from studio import typed_cel_provider as TCP
    mapped = TCP.context(project,scope,checks,graph,home,mapped)
    from studio import typed_plate_provider as TPP
    return checks,TPP.context(project,scope,checks,graph,home,mapped)


def offers(project,scope,req,bound,graph,home,*,manifest=None):
    """Use the ordinary provider planners, including their independent live checks."""
    from studio import provider_attestation as PA, provider_stage_requests as PS, run as RUN
    if ROLE not in req:
        return []
    rows = []
    for key in (ROLE,*(PREFIX+k for k in PA.KINDS),*POSITIONS,PREFLIGHT):
        if key in bound:
            continue
        rule = req[key]
        missing = [k for k in dict.fromkeys(rule.direct+rule.guard_direct+rule.per_request+rule.any_direct) if k not in bound]
        blocker,detail = PS.HOLDS[rule.kinds[0][0]]
        item = dict(role=key,department=DEPT,auxiliary=True,missing=missing,proposal=None,
                    status='WAIT_DEPENDENCIES' if missing else 'EXACT_DECLARATION_HELD',
                    blocker=blocker,detail=detail,execution_authorized=False,provider_authorized=False,
                    production_release=False,media_authorized=False)
        if not missing:
            if key==ROLE:
                planner = PS._requests
            elif key in POSITIONS:
                planner = PS._positions
            elif key==PREFLIGHT:
                planner = PF.enrich_item
            else:
                planner = PS._attestations
            try:
                planner(item,project,dict(scope,bindings=bound),req,graph,home,manifest)
            except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,RUN.Invalid):
                if manifest is None:
                    raise
                if key==ROLE:
                    item.update(blocker='CURRENT_APPROVED_DESIGN_REQUEST_REQUIRED')
                elif key==PREFLIGHT:
                    item.update(blocker='CURRENT_PREFLIGHT_REQUIRED')
                elif key in POSITIONS:
                    item.update(blocker='CURRENT_PROVIDER_POSITION_REQUIRED')
                else:
                    item.update(blocker='CURRENT_OBSERVATIONS_REQUIRED')
        rows.append(item)
    from studio import typed_return_requests as TR
    return rows+TR.offers(project,scope,req,bound,graph,home,manifest=manifest)
