"""Read-only retake proposals for a fresh, independently signed review reply.

A failed observation identifies a symptom. Only the separate, enrolled
diagnostician can attribute it to a particular producer. A proposal is not
a recorded gate decision, an instruction to rerun, or an attempt reservation.
"""
from studio import independent_reviewer as R

FORMAT = 'typed-review-retake-1'
need,digest = R.require,R.SG.digest


def _symptoms(req,reply,result):
    # These rows have already passed the full signed semantic parser. The
    # answer's anchor frame can differ from the actual observed defect frame.
    out = {}
    for unit,answer in zip(req['units'],reply['body']['answers'],strict=True):
        observation = answer['observation']
        if observation['verdict']!='FAIL':
            continue
        scope = unit['scope']
        shot = scope.get('clock',{}).get('shot')
        if scope.get('kind') in ('mixed-picture-with-sound','mixed-listening'):
            shot = scope['source_records']['shot']
        for index,defect in enumerate(observation['defects']):
            n,rate = defect['frame'],req['rate']
            row = dict(unit=unit['id'],unit_scope_sha256=unit['scope_sha256'],
                       index=index,frame=n,rate=rate,native_i=n*(240//rate),shot=shot,
                       observed_sha256=digest(defect['observed']))
            key = digest([FORMAT,result['request_sha256'],result['reply_sha256'],row])
            need(key not in out,'Duplicate independent review defect.')
            out[key] = dict(row,defect_sha256=key,status='INDEPENDENT_DIAGNOSIS_REQUIRED')
    need(out,'Missing exact independent defect.')
    return out


def _graph(A,G,root):
    from studio import review_retake as RR
    closure = RR.current_graph(A,root)
    for i in closure:
        if A[i]['kind']=='code':
            continue
        node = G.need.get(i)
        need(node and node['kind']==A[i]['kind'],'Foreign recorded retake producer.')
        for group,field in (('inputs','parents'),('guards','guard_parents')):
            actual = [p['id'] for p in A[i].get(field,()) if A[p['id']]['kind']!='code']
            expected = {j for j in node.get(group,()) if G.need[j]['kind']!='code'}
            need(len(actual)==len(expected) and set(actual)==expected,
                 'Selected or guarded ancestry differs from the current graph.')


def _row(A,G,job,symptom,category,head,result):
    from studio import review_retake as RR
    need(type(category) is str and category in RR.CATS,'Unknown diagnosis category.')
    # The category is only a search filter until the diagnostician signs
    # this exact challenge, covering the observation and current Desk head.
    defect = dict(symptom,category=category,source_unit=symptom['unit'],
                  defect_sha256=digest([FORMAT,symptom['defect_sha256'],category,head]))
    candidates = RR.candidate_scope(A,G,job['id'],defect)
    return dict(job=job,defect=defect,candidates=candidates,actionable=False,
                review_verdict_sha256=result['reply_sha256'])


def _remaining(q,sid):
    spec,_ = q['jobs'][sid]
    ordinal = q['ordinals'].get(sid)
    prior = q['claims'].get(q['latest'].get(sid))
    need(type(ordinal) is int and 1<=ordinal<=spec.max_attempts and prior
         and prior['status']=='COMPLETE' and prior['stage']==sid
         and prior['claim_id']==q['latest'][sid] and ordinal==prior['ordinal']
         and sorted(c['ordinal'] for c in q['claims'].values() if c['stage']==sid)
             ==list(range(1,ordinal+1)),'Incomplete or stale retake history.')
    # Initial production consumes the first attempt. Never enlarge a smaller
    # declared budget, even when the global three-retry limit permits more.
    return max(0,min(4,spec.max_attempts)-ordinal)


def _handoff(desk,q,m,order):
    from studio import production_desk as PD, review_retake_desk as RD
    handoff = RD.handoff(q,order)
    sid = order['stage']
    spec,job = q['jobs'][sid]
    remaining = _remaining(q,sid)
    need(job['department']==order['department'] and order['department']
         and not handoff['active_affected_stages'] and not PD.MG.active_retry_conflicts(q,sid),
         'Changed department or active affected work.')
    PD.MG.require_retry_history(m,q,sid)
    receipt = q['receipts'].get(sid)
    need(receipt and not receipt.blocked and desk.manager.current_receipt(m,spec,receipt)
         and desk.manager.rewitness_current(m,q,sid),'Current completed producer receipt required.')
    return dict(status='HELD_FOR_REPAIR' if remaining else 'RETRY_LIMIT_REACHED',
                stage=sid,department=order['department'],target=handoff['target'],
                atomic_outputs=handoff['atomic_outputs'],invalidates=order['invalidates'],
                affected_stages=handoff['affected_stages'],dependents=handoff['future_dependent_stages'],
                attempts=handoff['ordinal'],retries_remaining=remaining,
                handoff_id=handoff['id'],gates=order['gates'],voids=order['voids'],actionable=False)


def _select(desk,q,m,G,req,proof,reply,row,diagnosis):
    from studio import review_retake as RR, lineage as LN
    R._exact(diagnosis,'target reason signature')
    sig = diagnosis['signature']
    body = proof['assignment']['body']
    owner = m.d['source']
    examiner = proof['assignment']['signed']
    excluded = [*req['excluded_owners'],body['reviewer'],*body['makers'],
                dict(principal=examiner['by'],key_id=examiner['key_id']),
                dict(principal=owner['by'],key_id=owner['key_id'])]
    need(type(sig) is dict and type(sig.get('signer')) is str
         and all(R.principal_identity(sig['signer'])!=R.principal_identity(a['principal'])
                 and sig.get('key_id')!=a['key_id'] for a in excluded)
         and R.moment(reply['signed']['time'])<R.moment(sig.get('time'))<=R.moment(R.now()),
         'Independent diagnosis must follow the current signed defect.')
    need(any(digest(c)==digest(diagnosis['target']) for c in row['candidates']),
         'Changed candidate or unrelated producer.')
    order = RR.selected_order(m.d['artifacts'],G,m,row,diagnosis,excluded)
    need(LN.proven(m,order['selected']['target']['id'],G.stages[order['stage']]),
         'Unproven selected producer.')
    return _handoff(desk,q,m,order)


def _context(desk,m,req):
    from studio import production_desk as PD
    need(type(desk) is PD.Desk and type(desk.manager) is PD.MG.Manager
         and PD.MG.hash_ok(desk.manager.trusted_head)
         and desk.manifest_path.resolve()==m.path.resolve()
         and m.trust==R.SG.PINNED.resolve(),'Current pinned private production Desk required.')
    from studio import typed_review_handoff as H, typed_preview_review as P
    worker,_,target,_ = R._route(req)
    if worker is P:
        mode = P.A.MODE
        H.MA.active(mode)
        _,declared = P.A.D._target(desk.P)
        need(req['project_sha256']==PD.sha(desk.project_raw),'Stale preview project.')
        graph = P.PC.project_structure(desk.P,R.policy.POLICY,P.PC.ROOT,desk.home)
        _,_,assembly = P.A.TP._original(desk.P,desk.home,graph)
        need(len(assembly['scenes'])==1,'Single original scene required for local retake clocks.')
    else:
        mode = H.VR.MODE if worker is H.VR else H.F.REVIEW
        H.MA.active(mode)
        declared,stage,_ = H._last(desk.P,desk.home)
        need(stage['mode']==mode and declared['fps']==req['rate']
             and stage['inputs'][-1]==req[target]['id'],'Foreign pending global review.')
    grant = H.MA.require(m,desk.P,mode,declared)
    need(grant['project_sha256']==PD.sha(desk.project_raw),'Different private project.')
    q,live = desk._record()
    need(q['head']==desk.manager.trusted_head and live.d==m.d and live.trust==m.trust
         and live.source_ok(),'Changed manager head, review scope or owner source.')
    # selected_order's signature checker tracks event reuse on its manifest.
    # Carry every current event into the freshly loaded Desk copy. Never
    # append a proposed diagnosis to the runner's ledger or call keep_events.
    ledger = live.ledger()
    need(live is not m and all(ledger.setdefault(event,value)==value
         for event,value in m.ledger().items()),'Conflicting event history.')
    return q,live


def checked(m,req,proof,reply,*,desk=None,diagnoses=(),reference=None):
    """Call in the live review stage on the worker's freshly compiled request.

    No result, history, graph or attempt counter comes from the reviewer.
    A Desk filter without a diagnosis returns the private signing challenge
    only. RR signs nothing here. Its existing diagnosis_facts binds the
    reviewed artifact, reply, defect, category, Desk head and chosen target.
    """
    result = R.check_answer(m,req,proof,reply)
    need(type(diagnoses) in (tuple,list) and (desk is not None or not diagnoses),
         'Diagnosis requires a current Desk.')
    if result['status']!='RETAKE_REQUIRED':
        need(not diagnoses and reference is None,'No current failed observation for diagnosis.')
        return result
    symptoms = _symptoms(req,reply,result)
    if reference is not None:
        from studio import typed_review_desk as RD
        need(desk is None and not diagnoses and type(reference) is tuple and len(reference)==4,
             'Only one current retake context may be selected.')
        path,out,pin,params = reference
        RD.validate(params)
        requested = [row['defect_sha256'] for row in params['diagnoses']]
        need(len(set(requested))==len(requested) and set(requested)<=symptoms.keys(),
             'Foreign or repeated review defect.')
        desk = RD.open_current(path,out,pin,m,params)
        diagnoses = params['diagnoses']
    job = req[R._route(req)[2]]
    report = dict(format=FORMAT,job=job,actionable=False,execution_authorized=False,
                  provider_authorized=False,approved=False,release=False,
                  authority='INDEPENDENT_REVIEW_RETAKE_PROPOSAL_ONLY')
    if desk is not None:
        q,local = _context(desk,m,req)
        report['head'] = q['head']
        from studio import repair
        G = repair.Project(desk.project_file,desk.out)
        need(G.project_bytes==desk.project_raw and G.P==desk.P,'Changed retake project.')
        _graph(m.d['artifacts'],G,job['id'])
        seen = set()
        events = {reply['signed']['event'],proof['assignment']['signed']['event'],
                  *(item['signed']['event'] for item in proof['qualification'].values())}
        for item in diagnoses:
            R._exact(item,'defect_sha256 category diagnosis')
            key = R._digest(item['defect_sha256'])
            need(key in symptoms and key not in seen,'Foreign or repeated review defect.')
            seen.add(key)
            row = _row(m.d['artifacts'],G,job,symptoms[key],item['category'],q['head'],result)
            diagnosis = item['diagnosis']
            if diagnosis is None:
                symptoms[key]['challenge'] = row
                continue
            order = _select(desk,q,local,G,req,proof,reply,row,diagnosis)
            event = diagnosis['signature']['event']
            need(event not in events,'Reused diagnosis event.')
            events.add(event)
            symptoms[key].update(order)
        need(G.graph_current() and _context(desk,m,req)[0]['head']==q['head']
             and R.check_answer(m,req,proof,reply)==result,'Changed review during retake planning.')
    report['defects'] = list(symptoms.values())
    return dict(result,retake=report)
