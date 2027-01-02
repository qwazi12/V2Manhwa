"""Plan existing design returns for the one shared typed cast.

Use the approved job and its one completed, independently witnessed
attempt. No provider, retrieval, decoder, approval or worker invocation.
"""
from pathlib import Path

from assets import design_returns as DR
from finish import production_cels as CEL
from studio import department_graph as DG, run as RUN, typed_design_requests as TD

PC, DD, need = TD.PC, TD.DD, TD.need
SOURCE, RAW = 'scene-design-return-bytes', 'scene-design-raw'
BATCH, PACK = 'scene-design-batch', 'scene-design-pack'
KINDS = (DR.SOURCE_KIND, DD.RAW_KIND, DD.RETURN_KIND, DR.PACK_KIND)
CHECKS = ('design-return-source', 'raw-provenance', 'design-candidate', 'design-candidate-pack')
SIGNED = dict(terminal_evidence='executor-delivery-content', terminal_attestation='executor-terminal',
              charge_evidence='provider-art-charge', settlement_attestation='executor-settlement')


def raw_id(job_id):
    return RAW+'-'+job_id[:32]


def _graph(project,home):
    return PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,Path(home).resolve())


def _selection(project,graph):
    """Find one settlement through selected edges. Never use guard siblings."""
    by,out,_,anc,selected,_ = graph
    request, = [s for s in by.values() if any(o['kind']==TD.PRQ.KIND and o.get('role')==TD.ROLE
                                              for o in s.get('makes',()))]
    need(TD.verify_declaration(project,request),'exact shared source request required')
    rid = request['makes'][0]['id']
    ids = dict(job_set=TD.JOB)
    owners = {TD.JOB:TD.JOB}

    def find(kind,anchor,parents,additional=()):
        sid, = [s for s in by if anchor in selected[s] and any(o['kind']==kind for o in out[s])]
        o, = out[sid]
        st = by[sid]
        direct = selected[sid]
        need(st['department']==TD.DEPT and 'run' in st and not st.get('diagnostic')
             and set(parents)<=direct.keys() and sorted(v['kind'] for i,(_,v) in direct.items()
                 if i not in parents)==sorted(additional), 'foreign or incomplete '+kind)
        return sid,o['id']

    def take(label,anchor,parents,additional=()):
        sid,i = find(DR.EVIDENCE[label],anchor,parents,additional)
        ids[label] = i
        owners[i] = sid
        return i

    auth = take('authorization',TD.JOB,[TD.JOB,rid],
                ('provider-budget','provider-preflight','provider-readiness','provider-ledger'))
    from finish import art_execution as AE
    stage = by[owners[auth]]
    need(stage['run']==['{py}',AE.WORKER,AE.MODE] and
         AE.validate_inputs(stage,by,selected[owners[auth]],TD._home(by)),
         'foreign design authorization worker or substituted source result')
    for sid,o in selected[owners[auth]].values():
        if o['kind'] in (*TD.PP.KINDS,'provider-preflight'):
            need(TD.verify_declaration(project,by[sid]) and rid in selected[sid],
                 'different request behind design authorization')
    ready,_ = find('provider-readiness',rid,[rid],['studio-readiness'])
    executor, = [sid for sid in anc[ready] if any(o['kind']=='provider-executor-attestation' for o in out[sid])]
    ex, = out[executor]
    from studio import art_executor_runtime as RT
    start,_ = find('provider-process-start-attestation',auth,[auth,ex['id']])
    content = take('terminal_evidence',auth,[auth,TD.JOB])
    need(request['id'] in anc[executor] and ready in anc[owners[auth]]
         and RT.verify_declaration(project,by[start]),
         'no exact executor, readiness and process-start declarations')
    terminal = take('terminal_attestation',auth,[auth,content])
    from studio import provider_terminal_stage as PT
    need(PT.verify_declaration(project,by[owners[terminal]]),'foreign or stale terminal guard')
    _,bill = find('provider-billing-record',auth,[auth])
    _,source = find('provider-charge-source',auth,[auth,rid,bill])
    charge = take('charge_evidence',auth,[auth,terminal,source])
    settled = take('settlement_attestation',auth,[auth,terminal,charge,content])
    from studio import provider_settlement_stage as PBS
    need(PBS.verify_declaration(project,by[owners[settled]]),'foreign settlement or incomplete billing chain')
    return ids,owners,rid


def _start_guard(graph,ids,owners):
    # Content selects only authorization and jobs. The start must also be
    # current and in its lineage, so it needs an actual coordinator guard.
    _,out,_,anc,selected,_ = graph
    start, = [s for s in out if ids['authorization'] in selected[s] and
              any(o['kind']=='provider-process-start-attestation' for o in out[s])]
    need(start in anc[owners[ids['terminal_evidence']]],'missing current process-start ancestry')


def _groups(project,jobs,ids,owners):
    """Only the declaration projection. No current receipt or signature is implied."""
    units = [j['id'] for j in jobs['jobs']]
    TD.subject(project,jobs,units)
    need(ids['job_set']==TD.JOB,'wrong shared return inputs')
    return return_groups(jobs,ids,owners)


def return_groups(jobs,ids,owners,*,source=SOURCE,raw_name=raw_id,batch_id=BATCH,pack_id=PACK):
    """Project one complete, already selected job set without granting authority."""
    need(ids.keys()==DR.EVIDENCE.keys() and len(set(ids.values()))==len(ids),
         'wrong return inputs')
    direct = [ids[k] for k in DR.EVIDENCE]
    producers = dict(owners)

    def q(mode,i,inputs,**params):
        need(i not in producers,'colliding design return identity')
        deps = [producers[x] for x in inputs]
        need(len(set(deps))==len(deps),'duplicate or hidden design return parent')
        producers[i] = i
        return dict(id=i,mode=mode,inputs=inputs,needs=deps,params=dict(output_id=i,**params))

    sources,raw = [],[]
    for j in jobs['jobs']:
        draws = DR.draws(j)
        orig = source+'-'+j['id'][:32]
        sources.append(q(DR.SOURCE_KIND,orig,direct,draws=draws))
        raw.append(q(DD.RAW_KIND,raw_name(j['id']),[*direct,orig],draws=draws))
    batch = q('design-candidate-batch',batch_id,[*direct,*(r['id'] for r in raw)],scoped=True)
    pack = q('design-candidate-pack',pack_id,[ids['job_set'],batch_id],scoped=True)
    return {SOURCE:sources,RAW:raw,BATCH:[batch],PACK:[pack]}


def _declared(graph):
    _,out,_,_,selected,guards = graph
    return {sid for sid,v in out.items() if sid in (BATCH,PACK) or sid.startswith((SOURCE+'-',RAW+'-'))
            or (any(o['kind'] in KINDS for o in v) and
                (TD.JOB in selected[sid] or TD.JOB in guards[sid] or BATCH in selected[sid]))}


def _next(graph,groups):
    return next_group(graph,groups,_declared(graph))


def next_group(graph,groups,declared):
    """An existing phase must match in full before the next one can be planned."""
    by = graph[0]
    current = set(declared)
    need(len(current)==len(declared),'duplicate declared return')
    for name,rows in groups.items():
        if not current:
            return name,rows
        for q in rows:
            i,mode = q['id'],q['mode']
            need(i in current,'missing, foreign, or partial shared design returns')
            st = by[i]
            worker,dept,makes = DG.declaration(mode,i,q['params'])
            expected = dict(id=i,department=dept,needs=q['needs'],inputs=q['inputs'],guard_inputs=[],
                            makes=makes,run=['{py}',worker,mode],retries=0)
            # A signed JSON declaration distinguishes false and 0.0 from integer zero.
            need(st==expected and PC.canon(st)==PC.canon(expected)
                 and dept==TD.DEPT and RUN.coordinator_mode(st)==mode,'changed design candidate return')
            current.remove(i)
    need(not current,'duplicate shared return or candidate pack')
    return None,[]


def validate(project,home,jobs):
    """Check exact return declarations only. No terminal authority or process guard implied."""
    graph = _graph(project,home)
    ids,owners,_ = _selection(project,graph)
    need(_next(graph,_groups(project,jobs,ids,owners))==(None,[]),'complete return graph required')


def _receipts(project,jobs,auth,content,charge):
    """Match every required source job, view, canvas and charge to one delivery."""
    DR.AS.check(auth,expected_kind=DD.JOB_KIND)
    need(auth['project']==project['name'] and auth['job_set']['id']==TD.JOB
         and 'work_claims' not in auth,'foreign authorization')
    TD.subject(project,jobs,auth['jobs'])
    return delivery_rows(jobs,auth,content,charge)


def delivery_rows(jobs,auth,content,charge):
    """Match bytes, job identity, charge and terminal receipt for one batch."""
    from studio import provider_live_gates as PLG
    rows = PLG.delivery_schema(auth,jobs,content)
    need(len({r['sha256'] for r in rows})==len(rows),'reused candidate bytes for different jobs')
    for row in rows:
        j = DR.job_for(jobs,row['job'])
        record = dict(kind=DD.RAW_KIND,draft=False,draws=DR.draws(j),sha256=row['sha256'])
        need(DR.byte_binding(record,j,auth,content,charge,row['bytes'])==row,'changed receipt item')
    return {r['job']:r for r in rows}


def _journal(m,auth,settled,charge,terminal,pins,ids):
    """Read the existing ledger only. Do not re-reserve or invoke the provider."""
    from finish.art_dispatch_store import Store
    from studio import art_terminal_verifier as AT
    record = TD.PRQ.I._journal(m,None)
    store = Store(m,'live')
    doc,_ = store._load(record['head'])
    aid = auth['reservation']['attempt_id']
    attempt = record['attempts'][aid]
    receipt, = [r for r in doc['events'] if r['kind']=='SETTLE' and r['body']['attempt_id']==aid]
    proof = receipt['body']
    AT.runtime_binding(m,auth,m.d['artifacts'][ids['terminal_attestation']],terminal,
                       {k:attempt[k] for k in ('begin','started','terminal')})
    need(attempt['authorization']==auth and attempt['started'] is not None
         and attempt['terminal']['outcome']==proof['status']=='completed'
         and attempt['request_sha256']==auth['provider_request_sha256']
         and proof['terminal_evidence_sha256']==pins[ids['terminal_attestation']]['sha256']
         and proof['charge_evidence']==AT.full(m.d['artifacts'][ids['charge_evidence']])
         and all(proof[k]==charge[k] for k in ('charge_basis','charged_micro','terminal_evidence_sha256')),
         'current independent settlement required for this attempt')
    expected = dict(format=AT.SETTLEMENT,project=m.project,identity=store.ident,
                    authorization_sha256=auth['authorization_sha256'],attempt_id=aid,
                    reservation_event_sha256=attempt['reserve_event'],terminal_event_sha256=receipt['hash'],
                    **{k:pins[ids[k]] for k in ('terminal_attestation','charge_evidence','terminal_evidence')})
    need(AT.same(settled,expected),'foreign or stale signed settlement')
    return record['head']


def _approved(m,wanted,packet,*,pack_id=PACK):
    from manifest import dependency_refs
    if pack_id in wanted:
        from studio import design_independent_review_work_order as review
        a = m.d['artifacts'][pack_id]
        v = review.machine(m,a,'design-candidate-pack',DR.PACK_FORMAT,'DCP-01',
                           review.GS.CSR.design_candidate_pack_gate)
        need(review.GS.witness_rows(m,pack_id,a['version'],a['fp'],'design-candidate-pack',
                                    DR.PACK_FORMAT)==v['evidence'],'current DCP-01 witness required')
        # Only a request for the missing independent packet may precede it.
        # All pack dependencies, including implementation guards, remain owed.
        if packet and m.verdict(pack_id,review.GO.GATE) is None:
            need(review.PL.POLICY['gates'][DR.PACK_KIND]=={
                'design-candidate-pack':DR.PACK_FORMAT,review.GO.GATE:review.GO.RULES}
                and review.PL.POLICY['human'][review.GO.GATE]=='reviewer','changed review policy')
            wanted = sorted((set(wanted)-{pack_id})|{r['id'] for r in dependency_refs(a)})
    CEL.approved(None,m,wanted)


def _live(m,project,graph,*,run=None,packet=False,actor_views=None):
    """Replay only current signed inputs. Any private ancestry needs its exact grant."""
    from manifest import Manifest
    from studio import art_terminal_verifier as AT, typed_layout_discovery as D, signer as SG
    need(type(m) is Manifest and m.project==project['name'] and m.trust==SG.PINNED.resolve()
         and m.path==m.root/'manifest.json'==m.path.resolve() and not m._held,
         'current pinned production manifest required')
    ids,owners,rid = _selection(project,graph)
    _start_guard(graph,ids,owners)
    by,out,_,anc,_,_ = graph
    existing = _declared(graph)
    roots = set(owners.values()) | existing
    sids = roots.union(*(anc[i] for i in roots))
    wanted = [*ids.values(),*sorted(existing)]
    pins,products,index = D._records_for(graph,sids,wanted,m.d['artifacts'],m.d['source'])
    private = [by[s] for s in sids if 'run' in by[s] and RUN.media_stage(by[s])]
    stamp = SG.stamp(m.trust)
    if run:
        current = {r['stage']:r for r in run[1]}
        need(len(current)==len(run[1]) and all(current[s]['draft'] is False
             and current[s]['state'] in (('REGISTERED',) if 'files' in by[s] else ('RAN','CURRENT'))
             and current[s]['makes']==[o['id'] for o in out[s]] for s in sids),
             'incomplete current design return ancestry')

    def receipt(i):
        st = by[index[i][0]]
        a = m.d['artifacts'][i]
        path = m.file(i)
        need(path==path.resolve() and path.is_file() and path.stat().st_nlink==1
             and Path(a['path']).parts[2].startswith(D.LN.key_of(st,a)+'-')
             and D.LN.proven(m,i,st),'unproven design return input')

    def replay():
        if private:
            st = private[0]
            grant = D.MA.require(m,project,RUN.coordinator_mode(st),st['makes'])
            roster = D.MA.roster(project,[s['id'] for s in private],RUN.coordinator_mode,RUN.MEDIA_MODES)
            need(all(e in grant['stages'] for e in roster) and (not run or grant['project_sha256']==run[0]),
                 'different authorized design graph')
        need(stamp==SG.stamp(m.trust) and Manifest(m.path,m.project,trust=SG.PINNED).d==m.d
             and m.source_ok(),'current original source required')
        for i in products:
            st = by[index[i][0]]
            if RUN.media_stage(st):
                mode = RUN.coordinator_mode(st)
                with D.MA.stage_scope(m,project,mode,st['makes']):
                    D.MA.active(mode)
                    receipt(i)
            else:
                receipt(i)
        _approved(m,wanted,packet)
        TD.require_source_cast(m,project)

    replay()
    rec = {i:(m.file(i),m.d['artifacts'][i]) for i in pins}

    def read(i):
        p,a = rec[i]
        need(p.suffix=='.json' and a['kind'] in (*DR.EVIDENCE.values(),DD.RETURN_KIND,DR.PACK_KIND),
             'only design metadata may be decoded')
        return TD.PRQ.G.parse(p.read_bytes(),pins[i]['sha256'],'approved design receipt')

    jobs,auth = read(TD.JOB),read(ids['authorization'])
    AT.auth_current(m,auth,ids['authorization'])
    need(auth['job_set']==pins[TD.JOB] and auth['provider_request_sha256']==pins[rid]['sha256'],
         'authorization did not cover this shared request')
    for name,gate in SIGNED.items():
        AT.signed(m,rec[ids[name]][1],gate,gate+'-1')
    from studio import provider_settlement_stage as PBS
    charge = PBS.verified(m,project,ids['charge_evidence'])
    settled = PBS.verified(m,project,ids['settlement_attestation'])
    need(PC.canon(charge)==PC.canon(read(ids['charge_evidence']))
         and PC.canon(settled)==PC.canon(read(ids['settlement_attestation'])),
         'charge or settlement differs from current verified records')
    roster = _receipts(project,jobs,auth,read(ids['terminal_evidence']),charge)
    from studio import provider_terminal_stage as PT
    terminal = PT.verified(m,project,ids['terminal_attestation'])
    need(PC.canon(terminal)==PC.canon(read(ids['terminal_attestation']))
         and PC.canon(PT.verified(m,project,ids['terminal_evidence']))==PC.canon(read(ids['terminal_evidence'])),
         'terminal record differs from current independently verified evidence')
    head = _journal(m,auth,settled,charge,terminal,pins,ids)
    from studio import typed_settled_replay as TSR
    with TD.PRQ._published_check(m,project):
        TSR.check_current(m,project,rid,head)
    from studio.gateset import Ctx
    c = Ctx(PC.ROOT,project,m.file(TD.JOB),m=m,id=TD.JOB)
    # The existing origin worker rechecks the signed dispatch and exact
    # source work. Its media readback remains a separate authorized stage.
    DR.original_scope(m,c,rec,list(ids.values()),[],auth['jobs'][0])
    groups = _groups(project,jobs,ids,owners)
    role,requests = _next(graph,groups)
    for i in existing:
        p,a = rec[i]
        need(DR.DJ.live(m,i,CHECKS[KINDS.index(a['kind'])]),'current independent return witness required')
        if a['kind'] in RUN.DESIGN_MEDIA:
            draws = by[i]['makes'][0]['draws']
            row = roster[draws['item']]
            need(a['draws']==draws and a['sha256']==row['sha256'] and p.stat().st_size==row['bytes'],
                 'registered design return differs from the actual delivery')
    pack = None
    if BATCH in existing:
        batch = DD.delivery_shape(read(BATCH),auth,jobs)
        need(all(batch[k]==pins[v] for k,v in ids.items())
             and batch['files']==[dict(row,raw=pins[raw_id(j)]) for j,row in roster.items()]
             and batch['charged_micro']==charge['charged_micro']
             and all(batch[k]==settled[k] for k in ('reservation_event_sha256','terminal_event_sha256')),
             'batch differs from the current settlement')
        pack = DR.pack_document(m,c,rec,[TD.JOB,BATCH],[])
        if PACK in existing:
            need(AT.same(pack,read(PACK)),'wrong complete shared candidate pack')
        from studio import typed_cast_settlement as CS
        attempt = dict(ids=ids,auth=auth,content=read(ids['terminal_evidence']),charge=charge,
                       terminal=terminal,settled=settled,batch=batch)
        covered = CS.validate(project,jobs,pins,[attempt],pack=pack if PACK in existing else None)
        if PACK in existing:
            from studio import typed_actor_views
            derived = typed_actor_views.checked(m,project,jobs,pack,covered)
    replay()
    TD.PRQ.I._journal(m,head)
    if actor_views is not None:
        need(type(actor_views) is dict and not actor_views and PACK in existing and not role,
             'read-only actor views require one complete settled pack')
        actor_views.update(derived)
    return role,requests,jobs,pack


def checked(m,project,home):
    """Require the complete, current, independently approved pack for adoption."""
    role,_,jobs,pack = _live(m,project,_graph(project,home))
    need(not role and pack,'checked shared candidate pack required')
    return jobs,pack


def for_observation(m,project,home,*,actor_views=None):
    """DCP-01 and all approved ancestors to request the independent measurement."""
    role,_,jobs,pack = _live(m,project,_graph(project,home),packet=True,actor_views=actor_views)
    need(not role and pack,'checked shared candidate pack required for observation request')
    return jobs,pack


def _extend(project,home,rows):
    result = DG.extend(project,rows,home)['project']
    stages = result['stages'][len(project['stages']):]
    need([s['id'] for s in stages]==[q['id'] for q in rows] and all(
        RUN.coordinator_mode(st)==q['mode'] and RUN.media_stage(st)==(q['mode'] in RUN.DESIGN_MEDIA)
        for st,q in zip(stages,rows)),'unexpected return worker or media mode')
    return result


def offers(project,scope,req,bound,graph,home,*,manifest=None):
    """Called with TD.context's temporary map, never alias singleton roles."""
    if TD.ROLE not in req:
        return []
    current = _declared(graph)
    need(current<=set(scope['auxiliary']),'shared design return cannot replace a singleton declaration')
    kinds = {o['kind'] for sid in current for o in graph[1][sid]}
    if PACK in current and kinds==set(KINDS):
        return []  # The observation planner replays the complete pack separately.
    pending = next((k for k,v in zip((SOURCE,RAW,BATCH,PACK),KINDS) if v not in kinds),SOURCE)
    row = dict(role=pending,department=TD.DEPT,auxiliary=True,missing=[],proposal=None,
               status='EXACT_DECLARATION_HELD',blocker='CURRENT_SETTLED_DESIGN_REQUIRED',
               detail='Current signed full-cast job, completed delivery, charge and settlement required.',
               execution_authorized=False,media_authorized=False,provider_authorized=False,
               production_release=False)
    if TD.ROLE not in bound:
        row.update(status='WAIT_DEPENDENCIES',missing=[TD.ROLE])
    elif manifest is not None:
        try:
            role,rows,_,_ = _live(manifest,project,graph)
            need(role and rows,'no pending return phase')
            _extend(project,home,rows)
            media = role in (SOURCE,RAW)
            row.update(role=role,proposals=rows,binding_stage_ids=[q['id'] for q in rows],
                       status='SIGNED_MEDIA_SCOPE_REQUIRED' if media else 'DECLARATION_SET_READY_NOT_APPROVED',
                       detail='Fresh runner scope and independent checks required for this return phase.')
            del row['blocker']
        except (Exception,SystemExit):
            return [row]
    return [row]


def applies(project):
    """Stay out of singleton, chapter, unrelated and already packed projects."""
    ids = {s['id'] for s in project['stages']}
    auth = {o['id'] for s in project['stages'] if TD.JOB in s.get('inputs',())
            for o in s.get('makes',()) if o['kind']==DR.EVIDENCE['authorization']}
    return (TD.JOB in ids and PACK not in ids and 'character_order_scope' in project
            and (project.get('source') or {}).get('origin')==TD.SAS.OS.ORIGIN
            and any(o['kind']==DR.EVIDENCE['settlement_attestation']
                    for st in project['stages'] if auth.intersection(st.get('inputs',()))
                    for o in st.get('makes',())))


def after_run(m,project,home,project_path,base_sha,stages):
    """Prepare one append-only successor, inside the ordinary signed runner."""
    from studio import chapter_advance as CA
    try:
        need(applies(project),'shared completed design required')
        graph = _graph(project,home)
        role,rows,_,_ = _live(m,project,graph,run=(base_sha,stages))
        need(role and rows,'no pending return phase')
        successor = CA.store_next(project_path,_extend(project,home,rows),base_sha)
        return dict(format=CA.FORMAT,status='NEXT_EXACT_GRAPH_PREPARED_NOT_EXECUTED',
                    holds=[dict(scope=role,reason='Fresh signed scope and current independent checks required.')],
                    request_count=len(rows),next_project=successor,provider_authorized=False,media_authorized=False,
                    production_ready=False,release_authorized=False,executed_next_graph=False)
    except (Exception,SystemExit):
        return CA.held('Current source, full-cast design receipts, independent settlement and exact return scope required.')
