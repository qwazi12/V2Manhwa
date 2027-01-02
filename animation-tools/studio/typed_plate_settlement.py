"""Read-only published request replay for one typed scene's environment partitions.

A work claim is mandatory here. A different partition, registration alias,
tool set or non-environment design job cannot supply a missing settlement.
"""
from finish import art_execution as AE, production_cels as P
from studio import chapter_environment_returns as E, provider_settlement_stage as PBS
from studio import typed_return_requests as TR, art_terminal_verifier as AT

TD,PC,RUN,need = TR.TD,TR.PC,TR.RUN,TR.need
ROLE = 'environment-provider-request'


def applies(project,o):
    return (o.get('kind')==TD.PRQ.KIND and o.get('role')==ROLE
            and type(project.get('source')) is dict and project['source'].get('origin')==TD.SAS.OS.ORIGIN
            and project.get('environment_mode')=='native-generated'
            and 'character_order_scope' in project and any(s['id']==TD.JOB for s in project['stages']))


def is_request(project,request_id):
    return any(o['id']==request_id and applies(project,o)
               for s in project['stages'] for o in s.get('makes',()))


def _progress(graph):
    """Only the last declared request may still owe evidence."""
    from studio import typed_plate_provider as provider
    by,out,_,_,chosen,guards = graph
    jobs,requests,complete = provider.prefix(graph)
    need(jobs and len(set(jobs))==len(jobs) and 0<len(requests)<=len(jobs)
         and type(complete) is int and 0<=complete<=len(requests)<=complete+1
         and [by[r]['inputs'][0] for r in requests]==jobs[:len(requests)],
         'one ordered environment request per declared prefix job required')
    for j in jobs:
        need(len(out[j])==1 and out[j][0]['id']==j and out[j][0]['kind']==TD.DD.JOB_KIND
             and RUN.coordinator_mode(by[j])==E.JOBS and not by[j].get('diagnostic') and not guards[j],
             'foreign environment job')
    for j,r in zip(jobs,requests):
        need(by[r]['makes']==[TD.PRQ.declaration(r,ROLE)] and list(chosen[r])==by[r]['inputs']
             and list(chosen[r])[1:-len(TD.PRQ.TOOLS)]==list(chosen[j]),
             'foreign environment request or source identities')
    return jobs,dict(zip(jobs,requests)),complete


def _requests(graph):
    jobs,requests,_ = _progress(graph)
    need(list(requests)==jobs,'one ordered environment request per declared job set required')
    return requests


def scope(project,request_id,*,settled=True):
    """Reconstruct the one ordinary original and the exact predecessor edges."""
    from studio import typed_plan_bindings as TP
    need(type(settled) is bool and is_request(project,request_id),'unknown typed environment request')
    home = TD._home({s['id']:s for s in project['stages']})
    graph = TR._graph(project,home)
    by,out,_,_,selected,guards = graph
    _,_,assembly = TP._original(project,home,graph)
    scene, = TP._rows(graph,assembly,project)
    order,requests,complete = _progress(graph)
    need(request_id in list(requests.values())[:complete if settled else len(order)],
         'missing environment request or incomplete settlement')
    jid, = [j for j,r in requests.items() if r==request_id]
    wi,ii = list(selected[jid])[:2]
    ri, = selected[ii]
    roots = TD.PTI.bindings(project,by,out,home)
    tools = [out[roots[k+'-input'][0]][0]['id'] for k in TD.PTI.environment_roles().values()]
    geo = list(selected[wi])
    original, = out[TD.STORY]
    normalized, = out['source-normalization']
    need(PC.rates_of(project)==list(PC.RATES) and project.get('render_mode')=='ordinary-prop'
         and RUN.coordinator_mode(by[wi])==E.EJ.KIND and not guards[wi]
         and original['kind']=='data' and normalized['kind']=='story-source'
         and list(selected[jid])[2:]==sorted([original['id'],normalized['id']])
         and len(geo)==7 and geo[1:3]==[scene['motion'],scene['camera']] and geo[4]==scene['stage']
         and RUN.coordinator_mode(by[ii])==E.NEI.INTENT and RUN.coordinator_mode(by[ri])==E.NEI.REQUEST
         and list(selected[ri])==[wi,*tools] and by[request_id]['inputs'][-len(tools):]==tools
         and set(guards[request_id])==set(guards[ri]),
         'wrong local environment work or typed tool scope')
    chain = PBS._ids(ROLE,request_id)
    aid = chain[PBS.AUTH]
    need(aid in by and list(selected[aid])[:2]==[jid,request_id]
         and AE.validate_inputs(by[aid],by,selected[aid],home),
         'wrong partition authorization')
    ids = dict(job_set=jid,authorization=aid)
    if settled:
        ids.update({k:chain[kind] for k,kind in E.DR.EVIDENCE.items() if k not in ids})
        s = ids['settlement_attestation']
        need(s in by and PBS.validate_inputs(by[s],by,selected[s],home) and not guards[s],
             'wrong partition settlement')
        TR._start_guard(graph,ids,{i:i for i in ids.values()})
    need(len(set(ids.values()))==len(ids) and all(len(out[i])==1 and out[i][0]['id']==i and
         out[i][0]['kind']==E.DR.EVIDENCE[k] and not by[i].get('diagnostic') for k,i in ids.items()),
         'aliased or substituted environment evidence')
    return graph,ids,{i:i for i in ids.values()}


def _partition(work,wp,intent,ip,jobs,items):
    """Require one whole reviewed partition and rederive its source-view claims."""
    need(intent['work_order']==wp and intent['intent']['work_jobs']==items
         and intent['partition']==E.NEI.partition_id(wp,items)
         and P.same(jobs,E.ED.recipe(work,wp,intent['intent'],ip,jobs['references'])),
         'different environment partition or selected jobs')
    return dict(format=E.EP.FORMAT,work_order=wp,rows=E.EP.rows(work,jobs['jobs']))


def _future_claim(pin,claim,snapshot):
    """Compare approved views to recorded costs, without any dispatch authority."""
    view = dict(job_set=pin,jobs=[r['job'] for r in claim['rows']],work_claims=claim)
    E.EP.check_history_claims(view,snapshot['attempts'],snapshot['ledgers'])


def _history(auth,claims,pins,prior):
    """The scanned reservation order must include the complete settled prefix."""
    jid = auth['job_set']['id']
    order = list(claims)
    before = order[:order.index(jid)]
    done = {}
    for aid,attempt in prior['attempts'].items():
        a = attempt['authorization']
        j = a['job_set']['id']
        if j not in claims:
            continue
        need(len(done)<len(order) and j==order[len(done)]
             and a['reservation']['attempt_id']==aid and a['job_set']==pins[j]
             and P.same(a.get('work_claims'),claims[j])
             and a['jobs']==[r['job'] for r in claims[j]['rows']],
             'foreign or partial historical partition claim')
        row, = [r for r in prior['ledgers'][attempt['key']]['rows'] if r['attempt_id']==aid]
        if row['status']=='completed':
            need(j not in done and not attempt['uncertain'] and attempt['begin'] and attempt['started']
                 and attempt['terminal'] and attempt['terminal']['outcome']=='completed',
                 'duplicate or uncertain partition delivery')
            done[j] = a
    need(list(done)==before,'prior environment partitions must all be settled in order')
    E.EP.check_history_claims(auth,prior['attempts'],prior['ledgers'])
    for j in order[len(before)+1:]:
        _future_claim(pins[j],claims[j],prior)
    return done


def _previous(m,project,graph,roster,previous,done):
    """Recheck signed predecessors without recursively replaying request gates."""
    for j,ids in previous.items():
        rid = graph[0][ids['authorization']]['inputs'][1]
        a = E.EP.current_json(m,ids['authorization'])
        need(P.same(a,done[j]),'changed predecessor authorization')
        AT.auth_current(m,a,ids['authorization'])
        for key,gate in TR.SIGNED.items():
            i = ids[key]
            need(AT.signed(m,m.d['artifacts'][i],gate,gate+'-1')==m.verdict(i,gate),
                 'superseded prior partition evidence')
        content,terminal,charge,settled = (E.EP.current_json(m,ids[k]) for k in
            ('terminal_evidence','terminal_attestation','charge_evidence','settlement_attestation'))
        receipts(project,rid,graph[0][rid]['inputs'],roster,E.EP.current_json(m,j),a,content,charge)
        TR._journal(m,a,settled,charge,terminal,roster,ids)


def claims(m,project,graph,request_id,pins,auth,prior):
    """Called after current grant, journal prefix and authorization checks."""
    from studio import typed_component_lineage as L
    by,_,_,_,selected,_ = graph
    order,requests,_ = _progress(graph)
    jid = auth['job_set']['id']
    need(requests.get(jid)==request_id and is_request(project,request_id)
         and 'work_claims' in auth and auth['job_set']==pins[jid],
         'missing or foreign environment work claims')
    previous = {}
    for j in order[:order.index(jid)]:
        checked,ids,_ = scope(project,requests[j])
        need(checked==graph and ids['job_set']==j,'foreign preceding environment request')
        previous[j] = ids
    # Bound all metadata the global collision and legacy checks could read.
    records = m.d['artifacts']
    registered = {i for i,a in records.items() if a['kind']==TD.DD.JOB_KIND and not a.get('draft')
                  and any(records[p['id']]['kind']==E.EJ.KIND for p in a['parents'])}
    legacy = [v['authorization']['job_set'] for v in prior['attempts'].values()
              if 'work_claims' not in v['authorization']
              and v['authorization']['job_set']['kind']==TD.DD.JOB_KIND]
    need(registered==set(order) and all(p['id'] in by and p['id'] not in registered
         and P.pin(records[p['id']])==p for p in legacy),'unmatched current or historical environment scope')
    roots = sorted(registered|{p['id'] for p in legacy}|
                   {ids['settlement_attestation'] for ids in previous.values()})
    roster,refs = L.records(m,project,graph,roots)
    need(all(roster[i]==pins[i] for i in roster.keys() & pins.keys()),'changed partition ancestry')
    wi,ii = list(selected[jid])[:2]
    ri, = selected[ii]
    work,req = (E.EP.current_json(m,i) for i in (wi,ri))
    tools = {pins[i]['kind']:pins[i] for i in list(selected[ri])[1:]}
    parts,consent = E._consent(m,req,pins[ri],pins[wi],E.NEI.work_roster(work),tools)
    batch = E._Batch(project,TD._home(by))
    need(batch.add(E.NEI.REQUEST,list(selected[ri]))==ri,'wrong original environment request')
    exact = E._parts(batch,wi,ri,pins[wi],work,parts)
    need(not batch.pending and [j for _,_,_,j in exact]==order,'incomplete approved environment roster')
    expected = {}
    for part,items,producer,j in exact:
        intent,jobs = (E.EP.current_json(m,i) for i in (producer,j))
        need(intent['format']==E.NEI.INTENT+'-2' and intent['provider_authorized'] is False
             and intent['production_release'] is False and all(intent[k]==v for k,v in consent.items())
             and intent['request']==pins[ri] and intent['tools']==tools
             and intent['source_grant']==req['source_grant'] and intent['intent']['model']==req['model']
             and part==intent['partition']==by[producer]['makes'][0]['partition']
             and list(selected[j])==[wi,producer,*list(selected[jid])[2:]]
             and jobs['references']==[roster[i] for i in list(selected[j])[2:]]
             and all(r['id'] in m._upstream(wi) for r in jobs['references']),
             'unapproved or foreign environment partition source')
        expected[j] = _partition(work,pins[wi],intent,roster[producer],jobs,items)
        units = [r['id'] for r in jobs['jobs']]
        reasons,facts = TD.DD.standing(m,j,PC.ROOT,project,units)
        need(not reasons and facts['job_set']==roster[j] and P.same(facts['jobs'],jobs['jobs'])
             and P.same(E.EP.claim_current(m,j,units,jobs['jobs']),expected[j]),
             'stale or conflicting approved environment partition')
        if j==jid:
            need(units==auth['jobs'] and P.same(auth['work_claims'],expected[j])
                 and facts['inputs']==auth['inputs'] and facts['auth']['event']==auth['owner_art_event']
                 and facts['source']['event']==auth['source_event'],
                 'source view, work pin or approved job subset differs')
    E.EP.check_legacy_history(m,auth,prior['attempts'])
    done = _history(auth,expected,roster,prior)
    _previous(m,project,graph,roster,previous,done)
    need(L.records(m,project,graph,roots)==(roster,refs),'changed approved environment history')


def receipts(project,rid,selected,pins,jobs,auth,content,charge):
    """Only an entire exact environment job set can settle its partition."""
    E.DR.AS.check(auth,expected_kind=TD.DD.JOB_KIND)
    stage, = [s for s in project['stages'] if s['id']==rid]
    jid,wi,ii = selected[:3]
    direct = selected[1:-len(TD.PRQ.TOOLS)]
    need(is_request(project,rid) and stage['inputs']==selected and auth['project']==project['name']
         and auth['job_set']==pins[jid] and pins[jid]['sha256']==E.W.sha(E.W.canon(jobs)+b'\n')
         and auth['provider_request_sha256']==pins[rid]['sha256']
         and P.same(auth['inputs'],[pins[i] for i in sorted(direct)])
         and jobs['work_order']==pins[wi] and pins[wi]['kind']==E.EJ.KIND
         and jobs['intent']==pins[ii] and pins[ii]['kind']==E.NEI.INTENT
         and P.same(jobs['references'],[pins[i] for i in direct[2:]])
         and jobs['authority']==E.EP.AUTHORITY and auth['jobs']==[j['id'] for j in jobs['jobs']]
         and 'work_claims' in auth,'different environment job, work claim, sources or request')
    TD.PRQ._subject(ROLE,project,jobs,auth['jobs'])
    rows = [dict(job=j['id'],work_job=j['work_job'],source_view_sha256=E.EP.source_view(j['guide']))
            for j in jobs['jobs']]
    terminal = PBS._ids(ROLE,rid)[PBS.TERMINAL]
    AT.exact(charge,'format project budget_key authorization_sha256 provider_request_sha256 '
             'attempt_id status charged_micro charge_basis terminal_evidence_sha256')
    need(P.same(auth['work_claims'],dict(format=E.EP.FORMAT,work_order=pins[wi],rows=rows))
         and charge['budget_key']==AT.budget_key(auth)
         and charge['terminal_evidence_sha256']==pins[terminal]['sha256']
         and charge['charge_basis'] in ('provider-ledger','observed-subscription-no-paid')
         and (charge['charge_basis']!='observed-subscription-no-paid' or charge['charged_micro']==0),
         'foreign source view or environment terminal charge')
    return TR.delivery_rows(jobs,auth,content,charge)


def current(m,project,graph,jobs,pins):
    """Full return still requires every declared partition to be settled."""
    _current(m,project,graph,jobs,pins,partial=False)


def prefix_current(m,project,graph,jobs,pins):
    """Return only the verified journal head before continuing a partial roster."""
    return _current(m,project,graph,jobs,pins,partial=True)


def _current(m,project,graph,jobs,pins,*,partial):
    from studio import typed_preview_acceptance as A, typed_settled_replay as S
    from studio import provider_terminal_stage as PT, signer as SG
    A.MA.active(A.MODE)
    _,target = A.D._target(project)
    grant = A.MA.require(m,project,A.MODE,target)
    order,requests,complete = _progress(graph)
    need(list(jobs)==order and all(P.pin(m.d['artifacts'][j])==pins[j] for j in order),
         'missing, repeated or reordered environment jobs')
    if partial:
        need(0<complete<len(order),'a signed incomplete environment roster is required')
    else:
        need(complete==len(order) and requests==_requests(graph),'incomplete environment settlements')
    stamp = SG.stamp(m.trust)
    snapshot = S.I._journal(m,None)
    head = snapshot['head']
    attempts,returned = set(),set()
    with TD.PRQ._published_check(m,project):
        for jid in order[:complete]:
            rid = requests[jid]
            checked,ids,_ = scope(project,rid)
            need(checked==graph and ids['job_set']==jid and all(
                 P.pin(m.d['artifacts'][i])==pins[i] for i in [rid,*ids.values()]),
                 'different current environment delivery graph or scope')
            # Includes exact quoted predecessor, terminal, charge, witnesses,
            # current approved partition and distinct source-view cost history.
            S.check_current(m,project,rid,head,actor=True)
            auth = E.EP.current_json(m,ids['authorization'])
            attempt = auth['reservation']['attempt_id']
            need(attempt not in attempts,'repeated environment delivery attempt')
            attempts.add(attempt)
            for key in TR.SIGNED:
                worker = PT if key.startswith('terminal_') else PBS
                i = ids[key]
                need(AT.same(worker.verified(m,project,i),E.EP.current_json(m,i)),
                     'changed environment terminal or billing witness')
            live,_,bundle = AT.design_delivery_context(m,auth,ids)
            rows = bundle['delivery_payload']['files']
            digests = {row['sha256'] for row in rows}
            need(live.d==m.d and bundle['job_set']==pins[jid] and len(digests)==len(rows)
                 and not returned.intersection(digests),'reused environment returns across distinct views')
            returned.update(digests)
        # A historical cutoff predates later charges. Check all unissued
        # partitions against the head too, before exposing it for a new quote.
        for j in order[len(requests):]:
            wp,rows = E.EP.exact_set(m,j)
            _future_claim(pins[j],dict(format=E.EP.FORMAT,work_order=wp,rows=rows),snapshot)
    need(A.MA.require(m,project,A.MODE,target)==grant
         and S.I._journal(m,head)['head']==head and SG.stamp(m.trust)==stamp and m.source_ok()
         and S.STORE.live_manifest(m).d==m.d,'environment history, source or enrollment changed')
    A.MA.active(A.MODE)
    return head
