"""Read an existing reservation or settlement for one typed scene's paint jobs.

Only the published readback may use the historical position. No dispatch,
new position, approval, materialization or return bytes are produced here.
"""
from finish import art_execution as AE, production_cels as P, production_cel_delivery as CD
from motion import worker as W
from studio import provider_settlement_stage as PBS, provider_terminal_stage as PT
from studio import typed_return_requests as TR, art_terminal_verifier as AT

TD,PC,RUN,need = TR.TD,TR.PC,TR.RUN,TR.need
ROLE = 'art-provider-request'


def applies(project,o):
    """Routing only. Replay independently rederives the job and graph."""
    return (o.get('kind')==TD.PRQ.KIND and o.get('role')==ROLE
            and type(project.get('source')) is dict and project['source'].get('origin')==TD.SAS.OS.ORIGIN
            and 'character_order_scope' in project
            and any(s['id']==TD.JOB for s in project['stages']))


def is_request(project,request_id):
    return any(o['id']==request_id and applies(project,o)
               for s in project['stages'] for o in s.get('makes',()))


def _request(graph,jid):
    by,out,_,_,chosen,_ = graph
    job, = [sid for sid,items in out.items() if any(o['kind']==P.JOB_KIND for o in items)]
    rid, = [sid for sid,s in by.items() if any(o['kind']==TD.PRQ.KIND and o.get('role')==ROLE
                                             for o in s.get('makes',()))]
    need(job==jid and len(out[jid])==1 and out[jid][0]['id']==jid
         and RUN.coordinator_mode(by[jid])=='jobs' and not by[jid].get('diagnostic')
         and by[rid]['makes']==[TD.PRQ.declaration(rid,ROLE)]
         and by[rid]['inputs'][0]==jid and list(chosen[rid])==by[rid]['inputs'],
         'exact single local drawing job and ordinary paint request required')
    return rid


def _selection(graph,home,jid,settled):
    by,out,_,_,chosen,guards = graph
    rid = _request(graph,jid)
    chain = PBS._ids(ROLE,rid)
    aid = chain[PBS.AUTH]
    need(aid in by and list(chosen[aid])[:2]==[jid,rid]
         and AE.validate_inputs(by[aid],by,chosen[aid],home),
         'foreign or unsupported paint authorization')
    ids = dict(job_set=jid,authorization=aid)
    if settled:
        ids.update({key:chain[kind] for key,kind in CD.EVIDENCE.items() if key not in ids})
        s,t,c,h = (ids[k] for k in ('settlement_attestation','terminal_attestation',
                                   'terminal_evidence','charge_evidence'))
        need(s in by and PBS.validate_inputs(by[s],by,chosen[s],home)
             and list(chosen[s])==[aid,t,h,c] and not guards[s]
             and set(guards[t])==set(guards[c]) and len(guards[t])==1,
             'incomplete drawing evidence, foreign billing or start')
        TR._start_guard(graph,ids,{i:i for i in ids.values()})
    need(len(set(ids.values())|{rid})==len(ids)+1 and all(
         len(out[i])==1 and out[i][0]['id']==i and out[i][0]['kind']==CD.EVIDENCE[k]
         and not by[i].get('diagnostic') for k,i in ids.items()),
         'aliased or changed drawing receipt producer')
    return ids


def selection(graph,home,jid):
    """Only choose declarations. Authority checks precede use in current()."""
    return _selection(graph,home,jid,True)


def scope(project,request_id,*,settled=True):
    """Only the original typed single-scene plan may take this readback path."""
    from studio import typed_cel_requests as C
    need(type(settled) is bool and is_request(project,request_id),'unknown typed paint request')
    home = TD._home({s['id']:s for s in project['stages']})
    graph = TR._graph(project,home)
    by,out,_,_,chosen,guards = graph
    _,_,assembly = C.TP._original(project,home,graph)
    scene, = C.TP._rows(graph,assembly,project)
    jid = by[request_id]['inputs'][0]
    model = C.model(graph,home)
    roles = list(chosen[jid])
    packs = [i for i,(_,o) in chosen[scene['stages']['actor_binding']].items() if o['kind']=='asset-pack']
    preview = [i for i,(_,o) in guards[jid].items() if o['kind']==C.A.T.ACCEPT]
    visibility, = [s for s,o in guards[jid].values() if o['kind']=='actor-visibility']
    guide, = C.A.V.guide_ids(graph,[scene])
    owners = {o['id']:(s,o) for s,items in out.items() for o in items}
    g = list(chosen[owners[guide][0]])
    xsheet,picture = g[3:5]
    geometry = C.S.TPR.OVS.geometry_scope(C.S.TPR._records(graph),scene['motion'],scene['camera'],xsheet,picture)
    need(PC.rates_of(project)==list(PC.RATES) and project.get('render_mode')=='ordinary-prop'
         and _request(graph,jid)==request_id and model and len(packs)==len(scene['actors'])>0
         and geometry and geometry['plan']==scene['plan'] and geometry['stage']==scene['stage']
         and geometry['binding']==scene['actor_binding'] and set(geometry['rigs'])==set(g[5:])
         and roles==[scene['motion'],scene['camera'],xsheet,picture,geometry['shots'],model,*packs]
         and len(preview)==2*len(PC.RATES) and len(guards[jid])==len(preview)+1
         and list(chosen[visibility])==roles[:2]+g[5:]
         and set(guards[visibility])==set(guards[scene['stages']['camera']])
         and set(preview)=={o['id'] for values in out.values() for o in values if o['kind']==C.A.T.ACCEPT},
         'foreign scene, model, visibility or preview acceptance roster')
    C.VR.preview_sources(preview,guide,owners,lambda i:chosen[owners[i][0]])
    ids = _selection(graph,home,jid,settled)
    return graph,ids,{i:i for i in ids.values()}


def _metadata(project,request_id,selected,pins,jobs,auth,content,charge,paint):
    """Common field checks. Each caller must independently derive the roster."""
    from studio import provider_live_gates as PLG
    P.auth_shape(auth)
    st, = [s for s in project['stages'] if s['id']==request_id]
    jid = selected[0]
    need(is_request(project,request_id) and st['inputs']==selected
         and auth['project']==project['name'] and auth['job_set']==pins[jid]
         and pins[jid]['sha256']==W.sha(W.canon(jobs)+b'\n')
         and auth['provider_request_sha256']==pins[request_id]['sha256']
         and P.same(auth['inputs'],jobs['selected_inputs'])
         and P.same(jobs['selected_inputs'],[pins[i] for i in sorted(selected[1:-len(TD.PRQ.TOOLS)])]),
         'different approved drawing request, inputs or job set')
    terminal = PBS._ids(ROLE,request_id)[PBS.TERMINAL]
    AT.exact(charge,'format project budget_key authorization_sha256 provider_request_sha256 '
             'attempt_id status charged_micro charge_basis terminal_evidence_sha256')
    need(0<len(paint)<=128 and auth['jobs']==paint and charge['budget_key']==AT.budget_key(auth)
         and charge['terminal_evidence_sha256']==pins[terminal]['sha256']
         and charge['charge_basis'] in ('provider-ledger','observed-subscription-no-paid')
         and (charge['charge_basis']!='observed-subscription-no-paid' or charge['charged_micro']==0),
         'incomplete paint roster, unsupported batch or different terminal charge')
    return PLG.delivery_schema(auth,jobs,content)


def receipts(project,request_id,selected,pins,jobs,auth,content,charge):
    """Bind verified transport to every nonblank cel of this single attempt."""
    from studio import cel_work_orders
    jid = selected[0]
    parts = cel_work_orders.partition(jobs,jid,jid)
    paint = sorted(i for group in parts['paint_work_orders'] for i in group['jobs'])
    return _files(project,request_id,selected,pins,jobs,auth,content,charge,paint)


def _files(project,request_id,selected,pins,jobs,auth,content,charge,paint):
    rows = _metadata(project,request_id,selected,pins,jobs,auth,content,charge,paint)
    by_job = {j['id']:j for j in jobs['jobs']}
    for row in rows:
        key = row['job']
        decl = CD.declaration(CD.RAW,'raw-'+key[:40],by_job[key])
        need(CD.raw_want(decl,jobs,auth,content,charge)==(by_job[key],row),
             'wrong paint job or raw binding')
    return {r['job']:r for r in rows}


def _first_files(project,request_id,selected,pins,jobs,auth,content,charge,approved):
    """Compare the first slice. Only receipts() can return the complete delivery."""
    jid = selected[0]
    sequence = _pinned_sequence(jid,pins,jobs,approved)
    first = sequence[0]
    future = {i for q in sequence[1:] for i in PBS._ids(ROLE,q['request_id']).values()}
    need(future.isdisjoint(pins) and all(p['id'] not in future for p in pins.values())
         and all(st['id'] not in future and all(o['id'] not in future for o in st.get('makes',()))
                 for st in project['stages']),'Future paint evidence in first receipt.')
    stage, = _series(project,jid,jobs,[first])
    need(request_id==stage['id']==first['request_id'] and stage['inputs']==selected,
         'Different first serial drawing request.')
    _current_pin(pins,request_id,TD.PRQ.KIND)
    rows = _files(project,request_id,selected,pins,jobs,auth,content,charge,first['jobs'])
    need(sorted(rows)==first['jobs'],'Incomplete first drawing receipt.')


def _published_first(m,project,request_id,selected,pins,jobs,auth,content,charge):
    from studio import typed_cel_returns as R
    records = m.d['artifacts']
    jid = selected[0]
    a = records[jid]
    need(P.same(P.pin(a),pins[jid]),'Different published drawing job set.')
    R.job_inputs(jobs,a,records)
    owner = P.dispatch_scope(m,a,jobs)
    need(owner is not None,'Signed drawing roster required.')
    # The runner adds implementation guards that are not stage outputs.
    current = dict(pins)
    for p in jobs['guard_inputs']:
        i = p['id']
        if p['kind']=='code':
            need(P.same(current.setdefault(i,P.pin(records[i])),p),'Changed drawing guard.')
    _first_files(project,request_id,selected,current,jobs,auth,content,charge,
                 owner['evidence'][0]['scope']['jobs'])


def _current_pin(pins,i,kind):
    from studio import scene_pipeline_requests as SP
    p = SP.pin_shape(pins.get(i),kind)
    need(p['id']==i,'aliased paint metadata pin')
    return p


def _series(project,jid,jobs,sequence):
    """Check the declared serial roster and input identity, not live authority."""
    by = {s['id']:s for s in project['stages']}
    need(len(by)==len(project['stages']) and jid in by and project.get('render_mode')=='ordinary-prop'
         and PC.rates_of(project)==list(PC.RATES),'missing or repeated ordinary drawing producer')
    job = by[jid]
    # The runner registers its code closure only at execution. Those pins
    # still belong to the immutable job recipe and are checked in history().
    declared_guards = [p['id'] for p in jobs['guard_inputs'] if p['kind']!='code']
    need([i for i,s in by.items() for o in s.get('makes',()) if o['kind']==P.JOB_KIND]==[jid]
         and len(job['makes'])==1 and job['makes'][0]['id']==jid
         and RUN.coordinator_mode(job)=='jobs' and job['department']=='drawing' and not job.get('diagnostic')
         and sorted(job['inputs'])==[p['id'] for p in jobs['selected_inputs']]
         and sorted(job['guard_inputs'])==declared_guards,
         'different original paint job producer or dependencies')
    requests = []
    for s in by.values():
        for o in s.get('makes',()):
            if o['kind']==TD.PRQ.KIND and (o.get('role')==ROLE or jid in s.get('inputs',())):
                need(applies(project,o) and s['makes']==[TD.PRQ.declaration(s['id'],ROLE)]
                     and TD.PRQ.validate_stage(s)==TD.PRQ.MODE and type(s.get('retries')) is int
                     and s['retries']==0 and s['inputs'][:-len(TD.PRQ.TOOLS)]==[jid,*job['inputs']]
                     and s['needs'][0]==jid,'wrong paint request or original selected inputs')
                requests.append(s)
    need([s['id'] for s in requests]==[q['request_id'] for q in sequence]
         and all(s[k]==requests[0][k] for s in requests for k in ('inputs','needs','guard_inputs')),
         'foreign, repeated or reordered serial paint request')
    return requests


def history(project,jid,pins,jobs,approved,rows):
    """Require one complete metadata history, never certify an attempt.

    The caller must separately authenticate the source, owner, request bodies,
    signed journal positions and actual witnesses. No prefix is consumable.
    """
    try:
        return _history(project,jid,pins,jobs,approved,rows)
    except (KeyError,TypeError,IndexError,AttributeError) as exc:
        raise ValueError('Malformed paint history metadata.') from exc


def _pinned_sequence(jid,pins,jobs,approved):
    from studio import typed_paint_sequence as series
    job_pin = _current_pin(pins,jid,P.JOB_KIND)
    need(all(P.same(_current_pin(pins,p['id'],p['kind']),p)
             for p in jobs['selected_inputs']+jobs['guard_inputs']),
         'stale job set, selected input, preview or visibility pin')
    return series.sequence(jobs,job_pin,approved)


def _history(project,jid,pins,jobs,approved,rows):
    from studio import typed_paint_sequence as series
    sequence = _pinned_sequence(jid,pins,jobs,approved)
    need(len(approved)>series.LIMIT and type(rows) is list and len(rows)==len(sequence)>1,
         'complete serial paint history for more than 128 painted jobs required')
    stages = _series(project,jid,jobs,sequence)
    delivered = _receipt_rows(project,jid,pins,jobs,sequence,stages,rows)
    need(sorted(delivered)==approved,'incomplete or substituted approved paint coverage')
    return dict(status='HELD',reason='CURRENT_SIGNED_PAINT_HISTORY_REQUIRED',
                work_orders=[q['work_order'] for q in sequence],jobs=sorted(delivered),
                execution_authorized=False,provider_authorized=False,media_authorized=False,
                spend_authorized=False,art_approved=False,release_authorized=False)


def _receipt_rows(project,jid,pins,jobs,sequence,stages,rows):
    """Compare exact rows only. The caller separately checks complete coverage."""
    from studio import cel_return_work_orders as returns
    attempts,events,digests,artifacts,delivered = set(),set(),set(),set(),set()
    identity = previous = None
    for q,st,row in zip(sequence,stages,rows,strict=True):
        AT.exact(row,'request_id work_order job_scope_sha256 authorization content charge settlement')
        rid = st['id']
        auth,content,charge,sw = (row[k] for k in ('authorization','content','charge','settlement'))
        need(all(row[k]==q[k] for k in ('request_id','work_order','job_scope_sha256')),
             'wrong batch order, job clock or work order')
        chain = PBS._ids(ROLE,rid)
        ids = {k:(jid if k=='job_set' else chain[kind]) for k,kind in CD.EVIDENCE.items()}
        evidence = {k:_current_pin(pins,i,CD.EVIDENCE[k]) for k,i in ids.items()}
        request = _current_pin(pins,rid,TD.PRQ.KIND)
        names = {rid,*[i for k,i in ids.items() if k!='job_set']}
        need(len(names)==len(ids) and jid not in names and artifacts.isdisjoint(names)
             and all(evidence[k]['sha256']==PC.digest(doc) for k,doc in (
                 ('authorization',auth),('terminal_evidence',content),
                 ('charge_evidence',charge),('settlement_attestation',sw))),
             'reused or changed paint evidence')
        artifacts.update(names)
        _metadata(project,rid,st['inputs'],pins,jobs,auth,content,charge,q['jobs'])
        plan = returns.propose(jobs,auth,content,charge,sw,evidence,ids)
        raw_ids = plan['bindings']['cel-raw']
        need(len(set(raw_ids))==len(q['jobs']) and artifacts.isdisjoint(raw_ids),
             'repeated or aliased raw paint declarations')
        artifacts.update(raw_ids)
        reservation = auth['reservation']
        event_pair = {sw['reservation_event_sha256'],sw['terminal_event_sha256']}
        hashes = {request['sha256'],evidence['terminal_attestation']['sha256']}
        authority = {k:auth[k] for k in ('source_event','owner_art_event','closure_sha256',
                     'scope_sha256','executable_sha256','command_sha256','adapter')}
        same = PC.digest([sw['identity'],AT.budget_key(auth),auth['budget']['trust_sha256'],authority])
        need((identity is None or identity==same) and reservation['attempt_id'] not in attempts
             and len(event_pair)==2 and events.isdisjoint(event_pair)
             and len(hashes)==2 and digests.isdisjoint(hashes)
             and (previous is None or (auth['issued_ns']>previous['issued_ns']
                  and reservation['ordinal']==previous['reservation']['ordinal']+1))
             and plan['job_ids']==q['jobs'] and delivered.isdisjoint(plan['job_ids']),
             'changed authority, repeated attempt, event, request, delivery or reversed chronology')
        identity,previous = same,auth
        attempts.add(reservation['attempt_id'])
        events.update(event_pair)
        digests.update(hashes)
        delivered.update(plan['job_ids'])
    return delivered


def current(m,project,graph,jid,jobs):
    """A complete single-request settlement, for the ordinary return path."""
    return _current(m,project,graph,jid,jobs,first=False)


def current_first(m,project,graph,jid,jobs):
    """Historical readback for a successor quote only, never a return roster."""
    return _current(m,project,graph,jid,jobs,first=True)


def _current(m,project,graph,jid,jobs,*,first):
    """Reconcile immutable evidence inside the existing signed continuation."""
    from studio import typed_cel_requests as C, typed_cel_returns as R
    from studio import typed_component_lineage as L, typed_settled_replay as S
    from studio import signer as SG
    C.A.MA.active(C.A.MODE)
    stamp = SG.stamp(m.trust)
    rid = _request(graph,jid)
    with TD.PRQ._published_check(m,project):
        checked,ids,_ = scope(project,rid)
        need(graph==checked and ids['job_set']==jid,'changed drawing graph')
        pins,refs = L.records(m,project,graph,list(ids.values()))
        records = m.d['artifacts']
        P.approved(None,m,[rid,*ids.values()])
        R.job_inputs(jobs,records[jid],records)
        need(P.dispatch_scope(m,records[jid],jobs) is not None,'current paint approval required')
        auth = R.RI.metadata(m,records[ids['authorization']])
        AT.auth_current(m,auth,ids['authorization'])
        evidence = {}
        for name,gate in TR.SIGNED.items():
            i = ids[name]
            need(AT.signed(m,records[i],gate,gate+'-1')==m.verdict(i,gate),
                 'superseded drawing evidence')
            worker = PT if name.startswith('terminal_') else PBS
            doc = worker.verified(m,project,i)
            need(AT.same(doc,R.RI.metadata(m,records[i])),'changed independent drawing evidence')
            evidence[name] = doc
        terminal,content,charge,settled = (evidence[k] for k in
            ('terminal_attestation','terminal_evidence','charge_evidence','settlement_attestation'))
        args = project,rid,graph[0][rid]['inputs'],pins,jobs,auth,content,charge
        if first:
            _published_first(m,*args)
        else:
            receipts(*args)
        head = TR._journal(m,auth,settled,charge,terminal,pins,ids)
        S.check_current(m,project,rid,head,actor=True)
        live,_,bundle,_ = AT.cel_delivery_context(m,auth,ids)
        need(live.d==m.d and bundle['job_set']==pins[jid] and AT.same(bundle['delivery_payload'],content)
             and AT.same(bundle['charge_payload'],charge) and AT.same(bundle['terminal_payload'],terminal)
             and L.records(m,project,graph,list(ids.values()))==(pins,refs)
             and S.I._journal(m,head)['head']==head and SG.stamp(m.trust)==stamp,
             'changed paint grant, receipts, settlement or witnesses')
        P.approved(None,m,[rid,*ids.values()])
    C.A.MA.active(C.A.MODE)
    return ids
