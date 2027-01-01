"""Replay signed external billing and an existing durable settlement.

The sole intake is a closed, independently signed observation on the
reviewed terminal. No arbitrary bytes, paths or credential fields. PRS-02,
the enrolled provider-origin verifier and PLC-03 remain separate obligations.
No launch, reservation, ledger mutation, signature or enrollment.
"""
from dataclasses import replace
from pathlib import Path
import time

from studio import provider_guard as G, role_output as RO

ROOT = Path(__file__).resolve().parents[1]
WORKER = 'studio/provider_settlement_stage.py'
MODE = GATE = 'provider-settlement-stage'
RULES = VERSION = MODE+'-1'
ISSUE = 'provider-billing-input'
ISSUE_RULES = ISSUE+'-1'
OBSERVATION = 'provider-billing-observation-1'
REQUEST = 'provider-request'
AUTH = 'art-execution-authorization'
CONTENT = 'provider-terminal-delivery-evidence'
TERMINAL = 'provider-terminal-attestation'
RECORD,SOURCE,CHARGE,SETTLEMENT = KINDS = ('provider-billing-record','provider-charge-source',
                                         'provider-charge-attestation','provider-settlement-attestation')
REVIEW = {SOURCE:'provider-charge-source',CHARGE:'provider-art-charge',SETTLEMENT:'executor-settlement'}
PARENTS = {RECORD:(AUTH,), SOURCE:(AUTH,REQUEST,RECORD), CHARGE:(AUTH,TERMINAL,SOURCE),
           SETTLEMENT:(AUTH,TERMINAL,CHARGE,CONTENT)}
LABELS = ('billing-record','billing-source','charge','settlement')
AUX = 'scene-design-provider-request'
CODE = [WORKER,'studio/provider_terminal_stage.py','studio/art_executor_runtime.py',
        'studio/art_terminal_verifier.py','studio/provider_source_record.py','studio/provider_live_gates.py',
        'studio/provider_guard.py','studio/provider_request_stage.py','studio/provider_attestation.py',
        'studio/character_code_guards.py','studio/code_closure.py','studio/role_output.py',
        'studio/lineage.py','studio/manifest.py','studio/signer.py','studio/reader_attestation.py',
        'studio/run.py','finish/art_execution.py','finish/art_dispatch_store.py','finish/art_dispatch.py',
        'finish/art_authority_shape.py','finish/production_cels.py','finish/production_cel_worker.py']


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def roles(name):
    from studio import provider_request_stage as PR
    PR.profile(name)
    return tuple(name.replace('-provider-request','-'+k,1) for k in LABELS)


def matches(role):
    if not isinstance(role,str):
        return False
    prefix,sep,actor = role.partition('@')
    for label in LABELS:
        if prefix.endswith('-'+label):
            from studio.production_contract import ident
            lane = prefix.removesuffix('-'+label)
            return ((lane in ('design','component') and bool(sep) and ident(actor))
                    or (lane in ('art','environment','scene-design') and not sep))
    return False


def bind_contract(req):
    """Retain every original selected parent. Add terminal ancestry as a guard."""
    seen = set()
    for name,r in list(req.items()):
        if r.kinds!=((REQUEST,1),) or name==AUX:
            continue
        keys = roles(name)
        def role(label):
            return name.replace('-provider-request','-'+label,1)
        ids = {REQUEST:name,AUTH:role('authorization'),TERMINAL:role('terminal'),
               CONTENT:role('terminal-content'),**dict(zip(KINDS,keys))}
        for key,kind in zip(keys,KINDS):
            old = req[key]
            need(key not in seen and old.mode=='production' and old.department==r.department
                 and old.many and old.kinds==((kind,1),)
                 and old.any_direct==tuple(ids[k] for k in PARENTS[kind])
                 and dict(old.exact_parent_kinds)==dict.fromkeys(PARENTS[kind],1)
                 and not (old.workers or old.direct or old.ancestors or old.guard_direct
                          or old.any_ancestors or old.per_request),'different settlement contract '+key)
            req[key] = replace(old,workers=(WORKER,),any_ancestors=(ids[TERMINAL],) if kind==RECORD else ())
            seen.add(key)
    need(seen=={k for k,r in req.items() if any(t in KINDS for t,n in r.kinds)},
         'unhandled provider settlement role')


def _id(kind,role,rid):
    return kind+'-'+G.digest([role,rid])[:24]


def _ids(role,rid):
    from finish import art_execution as AE
    from studio import provider_terminal_stage as PT
    aid = AE.MODE+'-'+G.digest(dict(request_role=role,request_id=rid))[:24]
    return {REQUEST:rid,AUTH:aid,CONTENT:PT._id(CONTENT,role,rid),TERMINAL:PT._id(TERMINAL,role,rid),
            **{k:_id(k,role,rid) for k in KINDS}}


def declaration(output_id,request_role,request_id,kind):
    roles(request_role)
    need(kind in KINDS and G.ident(request_id) and output_id==_id(kind,request_role,request_id),
         'one exact settlement stage per request and kind required')
    return dict(id=output_id,kind=kind,path=RO.scoped(output_id,kind+'.json'),
                request_role=request_role,request_id=request_id)


def dg_declaration(mode,sid,params):
    from studio import provider_request_stage as PR
    need(mode==MODE and type(params) is dict and set(params)=={'output_id','request_role','request_id','kind'}
         and params['output_id']==sid,'unexpected settlement parameters')
    o = declaration(**params)
    return WORKER,PR.profile(o['request_role']).department,[o]


def proposal(auth_stage,terminal_stage,kind):
    from studio import provider_terminal_stage as PT
    from finish import art_execution as AE
    AE.validate_stage(auth_stage)
    PT.validate_stage(terminal_stage)
    a,t = auth_stage['makes'][0],terminal_stage['makes'][0]
    role,rid = a['request_role'],a['request_id']
    ids = _ids(role,rid)
    need(kind in KINDS and a['id']==ids[AUTH] and t['kind']==TERMINAL
         and t['id']==ids[TERMINAL] and (t['request_role'],t['request_id'])==(role,rid)
         and terminal_stage['inputs']==[ids[AUTH],ids[CONTENT]],'foreign authorization or terminal')
    deps = [auth_stage['needs'][1] if k==REQUEST else ids[k] for k in PARENTS[kind]]
    if kind==RECORD:
        deps.append(ids[TERMINAL])
    return dict(id=ids[kind],mode=MODE,inputs=[ids[k] for k in PARENTS[kind]],needs=deps,
                params=dict(output_id=ids[kind],kind=kind,request_role=role,request_id=rid))


def validate_stage(st):
    need(type(st.get('makes')) is list and len(st['makes'])==1,'one billing output required')
    o, = st['makes']
    G.shape(o,'id kind path request_role request_id','billing declaration')
    params = dict(output_id=o['id'],kind=o['kind'],request_role=o['request_role'],request_id=o['request_id'])
    worker,dept,outputs = dg_declaration(MODE,st['id'],params)
    ids = _ids(o['request_role'],o['request_id'])
    k = o['kind']
    guard = [ids[TERMINAL]] if k==RECORD else []
    selected = [ids[t] for t in PARENTS[k]]
    deps = st['needs']
    need(st['makes']==outputs and st.get('department')==dept and st.get('run')==['{py}',worker,MODE]
         and set(st)<={'id','department','run','cwd','diagnostic','needs','inputs','guard_inputs','makes','retries'}
         and st.get('diagnostic',False) is False and st.get('cwd','.')=='.'
         and type(st.get('retries',0)) is int and st.get('retries',0)==0
         and st.get('inputs')==selected and st.get('guard_inputs')==guard
         and type(deps) is list and len(deps)==len(set(deps))==len(selected)+len(guard)
         and all(type(i) is str and i and i!=st['id'] for i in deps)
         and all(s==i or (k==SOURCE and n==1) for n,(s,i) in enumerate(zip(deps,selected+guard))),
         'wrong settlement producer, selected parent, terminal guard or output')
    return MODE


def validate_inputs(st,stages,chosen,home,*,signed=None):
    from studio import provider_terminal_stage as PT
    validate_stage(st)
    seq = list(stages.values() if isinstance(stages,dict) else stages)
    by = {row['id']:row for row in seq}
    need(len(seq)==len(by) and by.get(st['id'],st)==st and st['inputs']==list(chosen),
         'missing, repeated or changed settlement declaration')
    o, = st['makes']
    ids = _ids(o['request_role'],o['request_id'])
    previous = KINDS[:KINDS.index(o['kind'])]
    need(all(ids[k] in by for k in (AUTH,TERMINAL,*previous)),
         'missing authorization, terminal or prior billing stage')
    terminal,auth = by[ids[TERMINAL]],by[ids[AUTH]]
    PT.validate_inputs(terminal,seq,terminal['inputs'],home,signed=signed)
    for kind in KINDS[:KINDS.index(o['kind'])+1]:
        q = proposal(auth,terminal,kind)
        row = st if kind==o['kind'] else by[q['id']]
        need(validate_stage(row)==MODE and row['makes']==[declaration(**q['params'])]
             and row['needs']==q['needs'] and row['inputs']==q['inputs']
             and not any(s['id']!=q['id'] and any(
                 x['kind']==kind and (x.get('request_id')==o['request_id'] or ids[AUTH] in s.get('inputs',()))
                 for x in s.get('makes',())) for s in seq),
             'changed settlement order or duplicate producer')
    return True


def verify_declaration(project,st):
    from studio import typed_design_requests as TD
    need(st in project['stages'] and st['makes'][0]['request_role']==AUX,
         'not a shared source settlement declaration')
    from studio import provider_terminal_stage as PT
    by = {s['id']:s for s in project['stages']}
    o, = st['makes']
    terminal = by[_ids(AUX,o['request_id'])[TERMINAL]]
    return validate_inputs(st,project['stages'],st['inputs'],TD._home(by)) and PT.verify_declaration(project,terminal)


def _groups(req,bound,graph,scope):
    from studio import provider_terminal_stage as PT
    mapped,groups = PT._groups(req,bound,graph,scope)
    if AUX in groups:
        allowed = set((scope or {}).get('auxiliary',()))
        for key,kind in zip(roles(AUX),KINDS):
            ids = [sid for sid,s in graph[0].items() if any(
                o['kind']==kind and o.get('request_role')==AUX for o in s.get('makes',()))]
            need(key not in mapped and len(ids)<=1 and set(ids)<=allowed,
                 'duplicate or hidden shared settlement role')
            if ids:
                mapped[key] = ids
    for name,group in groups.items():
        if name==AUX:
            continue
        for key,kind in zip(roles(name),KINDS):
            need(req[key].workers==(WORKER,) and req[key].kinds==((kind,1),)
                 and req[key].any_ancestors==((group[-1],) if kind==RECORD else ()),
                 'changed billing contract')
    return mapped,groups


def _batch(name,group,mapped,by,kind):
    auth,start,content,terminal = group
    requests = mapped[name]
    need(requests and len(requests)==len(set(requests))
         and all(len(mapped[key])==len(set(mapped[key]))==len(requests) for key in group),'incomplete terminal declaration group')
    result = []
    for index,sid in enumerate(requests):
        a,t = by[mapped[auth][index]],by[mapped[terminal][index]]
        rid = by[sid]['makes'][0]['id']
        need(by[sid]['makes'][0]['role']==name and a['needs'][1]==sid and a['inputs'][1]==rid
             and t['inputs']==[a['id'],mapped[content][index]]
             and t['guard_inputs']==[mapped[start][index]],'swapped terminal or authorization')
        result.append(proposal(a,t,kind))
    return result


def faults(req,bound,graph,home,*,scope=None):
    from studio import run as RUN
    by,used = graph[0],set()
    try:
        mapped,groups = _groups(req,bound,graph,scope)
        for name,group in groups.items():
            keys = roles(name)
            for n,(key,kind) in enumerate(zip(keys,KINDS)):
                if key not in mapped:
                    continue
                batch = _batch(name,group,mapped,by,kind)
                need(mapped[key]==[q['id'] for q in batch] and all(k in mapped for k in keys[:n]),
                     'wrong settlement order or missing predecessor')
                for sid in mapped[key]:
                    need(sid not in used and validate_inputs(by[sid],by,graph[4][sid],home)
                         and list(graph[5][sid])==by[sid]['guard_inputs'],
                         'reused settlement declaration')
                    used.add(sid)
    except (ValueError,KeyError,IndexError,TypeError,AttributeError,RUN.Invalid):
        yield MODE,'missing or substituted request, authorization, terminal or settlement predecessor'
    for sid,s in by.items():
        if sid not in used and (s.get('kind') in KINDS or any(o['kind'] in KINDS for o in s.get('makes',()))):
            yield MODE,'unbound provider settlement stage '+sid


def enrich(project,scope,req,bound,graph,home,rows,*,manifest=None):
    from studio import provider_stage_requests as PS, production_contract as PC
    from studio import department_graph as DG, run as RUN
    for _,why in faults(req,bound,graph,home,scope=scope):
        raise PC.ContractError(why)
    mapped,groups = _groups(req,bound,graph,scope)
    offered = {r['role']:index for index,r in enumerate(rows)}
    for name,group in groups.items():
        keys = roles(name)
        for n,(key,kind) in enumerate(zip(keys,KINDS)):
            if key in mapped or (name!=AUX and key not in offered):
                continue
            blocker,detail = PS.HOLDS[kind]
            item = dict(role=key,department=req[name].department,proposal=None,
                        status='EXACT_DECLARATION_HELD',blocker=blocker,detail=detail,
                        execution_authorized=False,provider_authorized=False,
                        media_authorized=False,production_release=False)
            if name==AUX:
                item['auxiliary'] = True
                rows.append(item)
            else:
                rows[offered[key]] = item
            item['missing'] = [k for k in (name,*group,*keys[:n]) if k not in mapped]
            if item['missing']:
                continue
            batch = _batch(name,group,mapped,graph[0],kind)
            doc = DG.extend(project,batch,home,render_mode=scope.get('render_mode'))['project']
            added = doc['stages'][len(project['stages']):]
            need([s['id'] for s in added]==[q['id'] for q in batch] and all(
                RUN.coordinator_mode(s)==MODE and not RUN.media_stage(s) for s in added),
                'wrong settlement coordinator')
            if manifest is not None:
                try:
                    for st in added:
                        _evidence(manifest,project,st['makes'][0],published=False,planning=True)
                except (Exception,SystemExit):
                    continue
            item.update(status='DECLARATION_SET_READY_NOT_APPROVED',proposals=batch,
                        binding_stage_ids=[q['id'] for q in batch],
                        detail='Actual terminal, independent billing, charge and durable settlement evidence required.')
            item.pop('blocker',None)
    return rows


def _pin(p,kind):
    from studio import provider_attestation as PA
    need(type(p) is dict and set(p)==set(PA.PIN) and G.ident(p['id']) and p['kind']==kind
         and G.integer(p['version'],1) and G.hash_ok(p['sha256']) and G.hash_ok(p['fp']),
         'invalid evidence pin')
    return p


def _check(body,role,source,auth,request,terminal,pins,reservation_event,review_hash,now):
    """Pure binding checks. A matching observation is never a billing verdict."""
    from studio import art_terminal_verifier as AT
    from finish import art_dispatch as AD
    G.shape(body,'format project request_role source_event source_scope_sha256 authorization request '
            'terminal terminal_review_sha256 reservation_event_sha256 issued_ns observation observation_sha256',
            'external billing input')
    G.shape(request,'format scope attempt_id ordinal timeout_ms quote_micro quota_units credit_units','request')
    scope = request['scope']
    r = auth['reservation']
    ids = _ids(role,pins[REQUEST]['id'])
    need(body['format']==ISSUE_RULES and body['request_role']==role and roles(role)
         and body['project']==scope['project']==auth['project']
         and source['authorised'] is True and body['source_event']==auth['source_event']==source['event']
         and body['source_scope_sha256']==G.digest(source['scope'])
         and G.hash_ok(review_hash) and body['terminal_review_sha256']==review_hash
         and G.hash_ok(reservation_event) and body['reservation_event_sha256']==reservation_event,
         'foreign source, project, terminal review or reservation')
    for key,kind in [('authorization',AUTH),('request',REQUEST),('terminal',TERMINAL)]:
        pin = _pin(pins[kind],kind)
        need(pin['id']==ids[kind] and G.canon(body[key])==G.canon(pin),'wrong exact billing parent')
    need(request['format']=='provider-request-1' and pins[AUTH]['sha256']==G.digest(auth)
         and G.ident(request['attempt_id']) and G.integer(request['ordinal'],1)
         and G.integer(request['quota_units'],1) and G.integer(request['timeout_ms'],1)
         and request['timeout_ms']<=G.MAX_TIMEOUT_MS
         and pins[REQUEST]['sha256']==G.digest(request)==auth['provider_request_sha256']
         and G.digest(scope)==auth['scope_sha256'] and scope['operation']=='generate-image'
         and scope['provider'] in G.PROVIDERS and request['attempt_id']==r['attempt_id']
         and G.integer(r['reserved_micro']) and G.integer(request['quote_micro'])
         and request['quote_micro']==r['reserved_micro']
         and all(G.integer(request[k]) and G.integer(r[k]) and request[k]==r[k] for k in ('ordinal','credit_units','quota_units'))
         and terminal['format']==AT.TERMINAL and terminal['outcome']=='completed'
         and terminal['group_reaped'] is True and pins[TERMINAL]['sha256']==G.digest(terminal)
         and G.canon(terminal['delivery_evidence'])==G.canon(_pin(pins[CONTENT],CONTENT))
         and pins[CONTENT]['id']==ids[CONTENT]
         and all(terminal[k]==v for k,v in AT.common(auth).items()),
         'different attempt, delivery, quote or terminal')
    observation = body['observation']
    G.shape(observation,'format provider provider_receipt_id provider_request_sha256 attempt_id '
            'currency charged_micro charge_basis observed_ns evidence_sha256','billing observation')
    amount,basis = observation['charged_micro'],observation['charge_basis']
    need(observation['format']==OBSERVATION and G.digest(observation)==body['observation_sha256']
         and observation['provider']==scope['provider'] and AD.ident(observation['provider_receipt_id'])
         and observation['provider_request_sha256']==auth['provider_request_sha256']
         and observation['attempt_id']==r['attempt_id'] and observation['currency']=='USD'
         and G.hash_ok(observation['evidence_sha256']) and G.integer(amount)
         and amount<=r['reserved_micro'] and basis in ('provider-ledger','observed-subscription-no-paid')
         and (basis!='observed-subscription-no-paid' or scope['provider'] in ('claude-code','codex') and amount==0)
         and (scope['provider']=='gemini-api' or amount==r['reserved_micro']==0),
         'unknown, mismatched or over-reservation provider billing observation')
    times = [auth['issued_ns'],terminal['observed_ns'],observation['observed_ns'],body['issued_ns'],now]
    need(all(G.integer(x,1) for x in times) and times==sorted(times),'out-of-order billing observation')
    return observation


def conditional_item(body,role,source,auth,request,terminal,pins,reservation_event,review_hash,now):
    """Unsigned reviewer item only. Requires the actual observed metadata."""
    _check(body,role,source,auth,request,terminal,pins,reservation_event,review_hash,now)
    return dict(artifact=dict(pins[TERMINAL]),gate=ISSUE,rule_version=ISSUE_RULES,request_sha256=G.digest(body))


def _billing(auth,observation,record,terminal):
    """Exact existing verifier schemas. Never infer a charge from the quote."""
    from studio import art_terminal_verifier as AT
    _pin(record,RECORD)
    _pin(terminal,TERMINAL)
    need(record['sha256']==G.digest(observation),'registered billing bytes changed')
    common = dict(project=auth['project'],budget_key=AT.budget_key(auth),
                  authorization_sha256=auth['authorization_sha256'],
                  provider_request_sha256=auth['provider_request_sha256'],
                  attempt_id=auth['reservation']['attempt_id'],charged_micro=observation['charged_micro'],
                  charge_basis=observation['charge_basis'])
    bill = dict(format=AT.BILL,raw_billing=record,scope_sha256=auth['scope_sha256'],
                **{k:observation[k] for k in ('provider','provider_receipt_id','observed_ns')},**common)
    charge = dict(format='provider-art-charge-1',status='completed',terminal_evidence_sha256=terminal['sha256'],
                  **common)
    return bill,charge


def _proof(charge,pin):
    _pin(pin,CHARGE)
    need(pin['sha256']==G.digest(charge),'stale charge content')
    return dict(charge_evidence=dict(id=pin['id'],kind=CHARGE,version=pin['version'],fingerprint=pin['fp'],
                                     sha256=pin['sha256'],draft=False),
                **{k:charge[k] for k in ('attempt_id','status','charged_micro','charge_basis',
                                        'terminal_evidence_sha256')})


def _settlement(auth,pins,charge,reserved,settled,identity):
    """Reference the immutable SETTLE event. Never record a new one."""
    from studio import art_terminal_verifier as AT
    proof = _proof(charge,pins[CHARGE])
    row = settled['attempt']
    need(reserved['format']=='private-art-reservation-record-1'
         and settled['format']=='private-art-settlement-record-1'
         and all(r['may_launch'] is False and r['provider_invoked'] is False for r in (reserved,settled))
         and reserved['mode']==settled['mode']=='live' and G.canon(reserved['identity'])==G.canon(settled['identity'])==G.canon(identity)
         and charge['format']=='provider-art-charge-1' and charge['budget_key']==AT.budget_key(auth)
         and all(charge[k]==auth[k] for k in ('project','authorization_sha256','provider_request_sha256'))
         and G.integer(proof['charged_micro']) and proof['charged_micro']<=auth['reservation']['reserved_micro']
         and proof['charge_basis'] in ('provider-ledger','observed-subscription-no-paid')
         and (proof['charge_basis']=='provider-ledger' or proof['charged_micro']==0)
         and G.canon(reserved['authorization'])==G.canon(settled['authorization'])==G.canon(auth)
         and reserved['head']==settled['head'] and G.hash_ok(settled['head'])
         and all(G.hash_ok(x['event_sha256']) for x in (reserved,settled))
         and reserved['event_sha256']!=settled['event_sha256'] and G.canon(reserved['attempt'])==G.canon(row)
         and row['status']==proof['status']=='completed'
         and G.canon(settled['proof'])==G.canon(dict(proof,budget_key=AT.budget_key(auth)))
         and all(G.canon(row[k])==G.canon(proof[k]) for k in ('attempt_id','charged_micro','charge_basis','charge_evidence'))
         and all(G.canon(row[k])==G.canon(v) for k,v in auth['reservation'].items())
         and pins[TERMINAL]['sha256']==settled['terminal']['receipt_sha256']==proof['terminal_evidence_sha256'],
         'different durable reservation, terminal, charge or settlement event')
    return dict(format=AT.SETTLEMENT,project=auth['project'],identity=identity,
                authorization_sha256=auth['authorization_sha256'],attempt_id=proof['attempt_id'],
                reservation_event_sha256=reserved['event_sha256'],terminal_event_sha256=settled['event_sha256'],
                terminal_attestation=_pin(pins[TERMINAL],TERMINAL),charge_evidence=pins[CHARGE],
                terminal_evidence=_pin(pins[CONTENT],CONTENT))


def _policy(kind):
    from studio import policy as PL, gateset as GS, provider_source_record as SR, provider_live_gates as PLG
    policy = PL.POLICY
    gates = policy['gates'][kind]
    need(kind in policy['internal'] and kind not in policy['given'] and kind not in policy['raw']
         and policy['human'].get(ISSUE)=='reviewer' and gates[GATE]==RULES and GS.routed(kind,GATE)[0] is gate,
         'independent provider settlement replay missing')
    if kind in REVIEW:
        name = REVIEW[kind]
        need(gates[name]==name+'-1' and policy['human'].get(name)=='reviewer',
             'missing independent provider review')
    if kind==RECORD:
        need(gates['source-record']==SR.RULES and GS.routed(kind,'source-record')[0] is SR.billing_gate,
             'billing source check missing')
    if kind==CHARGE:
        need(gates['live-provider-charge']==PLG.RULES and GS.routed(kind,'live-provider-charge')[0] is GS.provider_live_gate,
             'live charge verifier missing')


def _review(m,a,name):
    from studio import art_terminal_verifier as AT
    v = AT.signed(m,a,name,name+'-1')
    need(v==m.verdict(a['id'],name),'superseded provider review')
    return v


def _intake(m,project,o):
    from finish import art_execution as AE
    from studio import art_terminal_verifier as AT, provider_attestation as PA, signer as SG, manifest as M
    from studio import provider_terminal_stage as PT, provider_request_input as I
    need(AE.EXECUTOR_ENROLLED and type(m) is M.Manifest and m.trust==SG.PINNED.resolve()
         and m.project==project['name']==m.d['project'] and m.path==m.root/'manifest.json'==m.path.resolve()
         and m.path.is_file() and m.path.stat().st_nlink==1 and not m._held
         and m.source_ok() and AT.live_m(m).d==m.d,'current production trust and enrolled executor required')
    ids = _ids(o['request_role'],o['request_id'])
    records = m.d['artifacts']
    terminal = PT.verified(m,project,ids[TERMINAL])
    pins = {k:_pin(AT.pin(records[i]),k) for k,i in ids.items() if i in records}
    ta = records[ids[TERMINAL]]
    prior = _review(m,ta,PT.REVIEW[TERMINAL])
    v = AT.signed(m,ta,ISSUE,ISSUE_RULES)
    need(v==m.verdict(ta['id'],ISSUE) and type(v['evidence']) is list and len(v['evidence'])==1,
         'current terminal billing issuance required')
    PA._distinct(v,prior)
    PA._distinct(v,m.d['source'])
    row, = v['evidence']
    G.shape(row,'rule verdict observed input','billing issuance')
    need(row['rule']=='PRI-BILLING-01' and row['verdict']=='PASS' and row['observed']==ISSUE_RULES,
         'wrong billing issuance')
    auth = AT.read(m.file(ids[AUTH]))
    ar,job = AT.auth_current(m,auth,ids[AUTH])
    need(AT.role(m,ar,REQUEST)==ids[REQUEST] and pins[CONTENT]==terminal['delivery_evidence']
         and job['id']==auth['job_set']['id'] and AT.same(terminal,AT.read(m.file(ta['id']))),
         'foreign request or delivery')
    request = AT.read(m.file(ids[REQUEST]))
    journal = I._journal(m,None)
    attempt = journal['attempts'][auth['reservation']['attempt_id']]
    runtime = {k:attempt[k] for k in ('begin','started','terminal')}
    need(AT.same(auth,attempt['authorization']) and attempt['key']==AT.budget_key(auth)
         and attempt['request_sha256']==pins[REQUEST]['sha256'] and attempt['uncertain'] is False
         and attempt['reserve_event']==runtime['begin']['reservation_event_sha256']
         and AT.runtime_binding(m,auth,ta,terminal,runtime),'terminal differs from the actual live attempt')
    body = row['input']
    now = time.time_ns()
    obs = _check(body,o['request_role'],m.d['source'],auth,request,terminal,pins,
                 attempt['reserve_event'],G.digest(prior),now)
    need(journal['last']<=now and PA._signed_time(prior)<=G.iso(body['issued_ns'])[:19]+'Z'
         <=PA._signed_time(v)<=G.iso(now)[:19]+'Z','out-of-order billing issuance')
    verifier,_ = AT._enrolled(m,auth,terminal['backend'])
    check = getattr(verifier,'verify_terminal_charge_source',None)
    need(callable(check),'no independent provider billing verifier')
    return auth,terminal,pins,obs,v,check,journal,runtime


def _evidence(m,project,o,*,published,planning=False):
    """Projection from verified metadata. Resolve only historical journal
    pins after reservation, never attempt to issue a new authorization.
    """
    from studio import art_terminal_verifier as AT, provider_request_input as I
    from studio import provider_attestation as PA, signer as SG
    from finish import art_dispatch_store as STORE
    kind = o['kind']
    _policy(kind)
    auth,terminal,pins,obs,issue,check,journal,runtime = _intake(m,project,o)
    stamp = SG.stamp(m.trust)
    ids = _ids(o['request_role'],o['request_id'])
    records = m.d['artifacts']
    need(published or o['id'] not in records,'existing billing evidence cannot be overwritten')
    n = KINDS.index(kind)
    if n:
        previous = KINDS[n-1]
        value = verified(m,project,ids[previous])
        need(G.digest(value)==pins[previous]['sha256'],'wrong approved settlement predecessor')
    if published and kind in REVIEW:
        review = _review(m,records[o['id']],REVIEW[kind])
        PA._distinct(review,m.d['source'])
        PA._distinct(review,issue)
        prior = issue if kind==SOURCE else _review(m,records[ids[previous]],REVIEW[previous])
        need(PA._signed_time(prior)<=PA._signed_time(review)<=G.iso(time.time_ns())[:19]+'Z',
             'out-of-order independent billing review')
        if kind!=SOURCE:
            PA._distinct(review,prior)

    # The registered original is the first point where the existing
    # verifier can authenticate its pin. Before then no PASS is possible.
    output = obs
    if published or n:
        if kind==RECORD:
            _published(m,next(s for s in project['stages'] if s['id']==ids[RECORD]),o,G.canon(obs),G.digest(issue))
        bill,charge = _billing(auth,obs,pins[RECORD],pins[TERMINAL])
        need(check(m,auth,terminal,charge,bill,pins[RECORD]) is True,
             'independent provider-origin verification unavailable')
        if kind==SOURCE:
            output = bill
        elif kind in (CHARGE,SETTLEMENT):
            need(G.digest(bill)==pins[SOURCE]['sha256'],'charge source differs from observation')
            output = charge
            if published or kind==SETTLEMENT:
                proof = _proof(charge,pins[CHARGE])
                need(AT.verify_terminal_charge(m,auth,proof,runtime=runtime),
                     'missing actual independent charge proof')
        if kind==SETTLEMENT:
            head,attempt = journal['head'],auth['reservation']['attempt_id']
            row, = [x for x in journal['ledgers'][AT.budget_key(auth)]['rows'] if x['attempt_id']==attempt]
            need(all(G.canon(row[k])==G.canon(proof[k]) for k in
                     ('status','charged_micro','charge_basis','charge_evidence')),
                 'settlement is not yet durable for this exact charge')
            # Planning is read-only. Only a worker/gate can acquire the
            # ordinary live store locks to verify a published SETTLE event.
            output = None
            if not planning:
                store = STORE.Store(m,'live')
                reserved = store.reservation_record(head,attempt)
                settled = store.settlement_record(head,attempt)
                need(reserved['event_sha256']==journal['attempts'][attempt]['reserve_event']
                     and AT.same(settled['terminal'],runtime['terminal']),'different actual terminal')
                output = _settlement(auth,pins,charge,reserved,settled,STORE.identity(m))
                if published:
                    data = dict(output,settlement_attestation=pins[SETTLEMENT])
                    bundle = AT._charge_bundle(m,auth,proof,runtime=runtime)
                    need(AT.same(AT._settlement(m,auth,data,settled,bundle),output),
                         'independent settlement witness differs')
    need(I._journal(m,journal['head'])==journal and stamp==SG.stamp(m.trust)
         and AT.live_m(m).d==m.d and m.source_ok(),'billing source, trust or journal changed')
    return output,G.digest(issue)


def _receipt(o,h,issued,selected,guards):
    from studio import art_executor_runtime as RT
    return dict(RT._receipt(o,h,issued,selected,guards),format=RULES,mode=MODE)


def receipt_matches(st,proof,files,inputs,guards):
    from studio import provider_attestation as PA
    try:
        validate_stage(st)
        o, = st['makes']
        h = files[o['path']]['sha256']
        issued = proof['issuance_sha256']
        pins = inputs+guards
        by = {p['id']:p for p in inputs}
        selected = [by[i] for i in st['inputs']]
        implicit = [p['id'] for p in guards if p['kind']=='code']
        extra = [p for p in guards if p['kind']!='code']
        return (G.hash_ok(h) and G.hash_ok(issued) and set(files)=={o['path']}
                and len(inputs)==len(selected) and tuple(p['kind'] for p in selected)==PARENTS[o['kind']]
                and [p['id'] for p in extra]==st.get('guard_inputs',[]) and all(p['kind']==TERMINAL for p in extra)
                and 'src:'+WORKER in implicit and all(i.startswith('src:') for i in implicit)
                and len({p['id'] for p in pins})==len(pins)
                and all(set(p)==set(PA.PIN) and G.integer(p['version'],1)
                        and G.hash_ok(p['fp']) and G.hash_ok(p['sha256']) for p in pins)
                and G.canon(proof)==G.canon(_receipt(o,h,issued,selected,guards)))
    except (ValueError,TypeError,KeyError,IndexError,AttributeError):
        return False


def _published(m,st,o,raw,issued):
    from studio import lineage as LN
    i = o['id']
    a = m.d['artifacts'][i]
    path = m.file(i)
    parts = Path(a['path']).parts
    receipt = m.root.joinpath(*parts[:3],LN.RECEIPT)
    need(parts[:2]==('.store',st['id']) and parts[3:]==Path(o['path']).parts
         and parts[2].startswith(LN.key_of(st,a)+'-')
         and all(p==p.resolve() and p.is_file() and p.stat().st_nlink==1 for p in (path,receipt))
         and path.stat().st_size==len(raw) and path.read_bytes()==raw and G.sha(raw)==a['sha256']
         and LN.proven(m,i,st),'wrong or stale billing receipt')
    r = G.parse(receipt.read_bytes(),LN.NOTE.fullmatch(a['note'])[2],'settlement receipt')
    need(r['worker_proof']['issuance_sha256']==issued,'billing issuance changed')


def _snapshot(m,root,project,st,selected,guards,*,published):
    from studio import character_code_guards as CG, signer as SG, manifest as M
    from studio import provider_source_record as SR
    from finish import production_cels as CEL
    need(Path(root)==ROOT and type(m) is M.Manifest and m.trust==SG.PINNED.resolve()
         and list(selected)==st['inputs'] and not m._held and m.project==project['name']
         and m.source_ok() and M.Manifest(m.path,m.project,trust=SG.PINNED).d==m.d,
         'wrong source, trust, project or selected billing inputs')
    stamp = SG.stamp(m.trust)
    validate_inputs(st,project['stages'],selected,None,signed=m.d['source']['scope']['inputs'])
    o, = st['makes']
    need(RO.declared_output(project,o['id'],o['kind'])==o,'foreign billing declaration')
    worker = CG._worker(st)
    protected = set(st.get('guard_inputs',[]))
    edges = {o['id']:(o['kind'],worker,selected,protected,{})}
    scan,pins,required = CG._scripts(edges,{})
    need(len(guards)==len(set(guards)) and set(guards)==protected|required[worker],
         'wrong registered terminal or implementation guards')
    CG._match(m.d['artifacts'],m.root,edges if published else {},pins,required)
    CEL.approved(None,m,[*selected,*guards])
    value,issued = _evidence(m,project,o,published=published)
    raw = G.canon(value)
    need(0<len(raw)<=SR.MAX_BILLING_BYTES,'billing record exceeds verifier bound')
    if published and o['kind']!=RECORD:
        _published(m,st,o,raw,issued)
    scan.verify()
    need(stamp==SG.stamp(m.trust) and M.Manifest(m.path,m.project,trust=SG.PINNED).d==m.d and m.source_ok(),
         'billing trust, project or authority changed')
    return value,issued


def _replay(m,project,i):
    from finish import production_cels as CEL
    a = m.d['artifacts'][i]
    st, = [s for s in project['stages'] if s['id']==i]
    need(a['kind'] in KINDS and st['makes'][0]['kind']==a['kind'],'foreign billing record')
    return _snapshot(m,ROOT,project,st,CEL.selected(a),CEL.guarded(a),published=True)[0]


def verified(m,project,i):
    """Consumer boundary. Verify independent original checks and fresh receipts."""
    from finish import production_cels as CEL
    from studio import art_executor_runtime as RT, provider_live_gates as PLG
    from studio import gateset as GS, provider_source_record as SR
    try:
        value = _replay(m,project,i)
        a = m.d['artifacts'][i]
        CEL.approved(None,m,[i])
        RT._witness(m,i,GATE,RULES,'PBS-01')
        if a['kind']==RECORD:
            row, = GS.witness_rows(m,i,a['version'],a['fp'],'source-record',SR.RULES) or []
            need(row['rule']=='PRS-02' and row['verdict']=='PASS' and row['units']==[*CEL.selected(a),i]
                 and row['evidence']['kind']=='measured' and not row.get('missing_units'),
                 'current independent billing source witness required')
        if a['kind']==CHARGE:
            RT._witness(m,i,'live-provider-charge',PLG.RULES,PLG.KINDS[CHARGE])
        return value
    except (Exception,SystemExit):
        raise ValueError('current independent billing or settlement proof missing') from None


def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    """Only project current independent evidence. Never submit or settle a charge."""
    from finish import production_cel_worker as CW, production_cels as CEL
    from motion import worker as W
    st, = [s for s in project['stages'] if s.get('makes')==[declared]]
    need(mode==MODE==validate_stage(st) and Path(root)==ROOT and type(code_only) is bool
         and list(selected)==st['inputs'],'wrong provider settlement stage')
    if code_only:
        need(output is None,'preview cannot write provider records')
        return dict(mode=MODE,may_launch=False,provider_invoked=False,
                    provider_authorized=False,production_release=False)

    def current():
        try:
            value,issued = _snapshot(m,root,project,st,selected,guards,published=False)
            return G.canon(value),issued
        except (Exception,SystemExit):
            raise ValueError('current independent provider evidence or durable event missing') from None
    raw,issued = current()
    tmp = CW.attempt_folder(m,output)
    W.atomic_output(tmp,{declared['path']:raw})
    f = tmp/declared['path']
    try:
        need(f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw)
             and f.read_bytes()==raw and current()==(raw,issued),'billing evidence changed during staging')
    except (Exception,SystemExit):
        if f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw) and f.read_bytes()==raw:
            f.unlink()
        raise
    records = m.d['artifacts']
    return _receipt(declared,G.sha(raw),issued,[CEL.pin(records[i]) for i in selected],
                    [CEL.pin(records[i]) for i in guards])


def gate(c):
    a = c.m.d['artifacts'].get(c.id,{})
    try:
        need(Path(c.root)==ROOT and c.m.file(c.id)==Path(c.file),'foreign settlement replay')
        _replay(c.m,c.project,c.id)
        verdict,why = 'PASS','Current independent provider billing, terminal and recorded event pins agree.'
    except (Exception,SystemExit):
        verdict,why = 'FAIL','Missing or changed issuer, observed billing, terminal, receipt or durable evidence.'
    return [dict(rule='PBS-01',verdict=verdict,entity=c.id,unit='artifact',shot='all',frames=None,
                 units=[c.id] if verdict=='PASS' else [],missing_units=[] if verdict=='PASS' else [c.id],
                 observed=why,expected='One exact reviewed terminal and independent provider billing record',
                 evidence=dict(kind='measured',source='Original provider-origin and durable event verification',
                               checker=WORKER,checker_version=RULES,artifact=c.id,version=a.get('version'),
                               fingerprint=a.get('fp'),sha256=a.get('sha256')))]


REGISTRY = [dict(id='PBS-01',family=MODE,department='studio',severity='blocking',
                 purpose='Replay independently observed provider billing and exact existing settlement',
                 applies_to=['studio'],checker=WORKER+':gate',inputs=[AUTH,TERMINAL,*KINDS],unit='artifact',
                 tolerance='exact',tolerance_source='Current terminal, independent verifier and durable events',
                 controls=[],no_control_reason='Enrolled verifier, signed evidence and actual live journal required.',
                 faults=['provider_settlement_stage:test_wrong_inputs','provider_settlement_stage:test_wrong_evidence',
                         'provider_settlement_stage:test_wrong_settlement','provider_settlement_stage:test_wrong_receipt'])]
