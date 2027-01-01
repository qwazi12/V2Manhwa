"""Declare current delivery metadata and a completed process observation.

The runner cannot generate evidence or change the live attempt. An independent
issuance supplies each exact document. Store.observe_terminal needs the signed
terminal record first, so publication never certifies completion. Acceptance
also needs the durable observation and existing independent PLC checks.
"""
from dataclasses import replace
from pathlib import Path
import re
import time

from studio import provider_guard as G, role_output as RO

ROOT = Path(__file__).resolve().parents[1]
WORKER = 'studio/provider_terminal_stage.py'
MODE = GATE = 'provider-terminal-stage'
RULES = VERSION = MODE+'-1'
ISSUE = 'provider-terminal-input'
ISSUE_RULES = ISSUE+'-1'
CONTENT,TERMINAL = KINDS = ('provider-terminal-delivery-evidence','provider-terminal-attestation')
REVIEW = {CONTENT:'executor-delivery-content',TERMINAL:'executor-terminal'}
LIVE = {CONTENT:'live-provider-content',TERMINAL:'live-executor-attestation'}
CODE = [WORKER,'studio/art_terminal_verifier.py','studio/art_executor_runtime.py','studio/provider_live_gates.py',
        'studio/provider_readiness_stage.py','studio/provider_request_input.py','studio/provider_request_stage.py',
        'studio/provider_attestation.py','studio/provider_guard.py','studio/character_code_guards.py',
        'studio/code_closure.py','studio/manifest.py','studio/signer.py','studio/art_transport.py',
        'studio/run.py','studio/lineage.py','studio/production_contract.py','studio/role_output.py',
        'finish/art_dispatch_store.py','finish/art_execution.py','finish/production_cel_worker.py',
        'finish/production_cels.py']


def need(ok,why):
    if not ok:
        raise ValueError(why)


def roles(request_role):
    return tuple(request_role.replace('-provider-request','-'+k,1)
                 for k in ('terminal-content','terminal'))


def matches(role):
    return type(role) is str and bool(re.fullmatch(
        r'(?:(?:art|environment|scene-design)-terminal(?:-content)?|'
        r'(?:design|component)-terminal(?:-content)?@[^@/\n\r]+)',role))


def bind_contract(req):
    """Keep exact selected kinds and the start ancestor in every native lane.

    One start guard per request is enforced by validate_inputs and faults.
    A role-wide guard_direct would demand *all* starts for *each* request.
    """
    from finish import art_execution as AE
    from studio import provider_request_stage as PR
    done = set()
    for name,q in req.items():
        if q.kinds!=((PR.KIND,1),):
            continue
        p = PR.profile(name)
        auth = name.replace('-provider-request','-authorization',1)
        start = name.replace('-provider-request','-started',1)
        content,terminal = roles(name)
        for key,kind,other in ((content,CONTENT,p.job),(terminal,TERMINAL,content)):
            r = req[key]
            direct = (other,) if kind==CONTENT and name!='environment-provider-request' else ()
            need(r.department==p.department and r.kinds==((kind,1),) and r.many
                 and not (r.workers or r.guard_direct or r.ancestors or r.per_request)
                 and r.direct==direct and set(r.any_direct)=={auth,other}-set(direct)
                 and r.any_ancestors==(start,) and dict(r.exact_parent_kinds)=={
                    AE.KIND:1,(p.kind if kind==CONTENT else CONTENT):1},
                 'different provider terminal contract '+key)
            req[key] = replace(r,workers=(WORKER,))
            done.add(key)
    need(done=={k for k,r in req.items() if any(t in KINDS for t,n in r.kinds)},
         'unaddressed terminal role')


def _id(kind,role,rid):
    return kind+'-'+G.digest([role,rid])[:24]


def dg_declaration(mode,sid,params):
    from studio import provider_request_stage as PR
    G.shape(params,'kind request_role request_id','terminal parameters')
    kind,role,rid = (params[k] for k in ('kind','request_role','request_id'))
    need(mode==MODE and kind in KINDS and G.ident(rid) and sid==_id(kind,role,rid),
         'one exact projection per request required')
    o = dict(id=sid,path=RO.scoped(sid,kind+'.json'),**params)
    return WORKER,PR.profile(role).department,[o]


def proposal(auth,start,kind):
    from finish import art_execution as AE
    from studio import art_executor_runtime as RT
    AE.validate_stage(auth)
    RT.validate_stage(start)
    a, = auth['makes']
    s, = start['makes']
    need(kind in KINDS and start['inputs'][0]==a['id'] and start['needs'][0]==auth['id']
         and all(a[k]==s[k] for k in ('request_role','request_id')),
         'foreign authorization or process-start declaration')
    role,rid = a['request_role'],a['request_id']
    content = _id(CONTENT,role,rid)
    dep,i = (auth['needs'][0],auth['inputs'][0]) if kind==CONTENT else (content,content)
    return dict(id=_id(kind,role,rid),mode=MODE,needs=[auth['id'],dep,start['id']],
                inputs=[a['id'],i],params=dict(kind=kind,request_role=role,request_id=rid))


def validate_stage(st):
    from finish import art_execution as AE
    from studio import art_executor_runtime as RT
    need(type(st.get('makes')) is list and len(st['makes'])==1 and type(st['makes'][0]) is dict,
         'one terminal output required')
    o, = st['makes']
    G.shape(o,'id kind path request_id request_role','terminal output')
    args = {k:o[k] for k in ('request_id','request_role')}
    worker,dept,outputs = dg_declaration(MODE,st['id'],dict(args,kind=o['kind']))
    auth = AE.MODE+'-'+G.digest(args)[:24]
    start = RT.MODE+'-'+G.digest(args)[:24]
    need(st['makes']==outputs and st.get('department')==dept and st.get('run')==['{py}',worker,MODE]
         and set(st)<={'id','department','run','needs','inputs','guard_inputs','makes','cwd','diagnostic','retries'}
         and st.get('diagnostic',False) is False and st.get('cwd','.')=='.'
         and type(st.get('retries',0)) is int and st.get('retries',0)==0
         and all(type(st.get(k)) is list and len(st[k])==len(set(st[k]))==n
                 and all(type(i) is str and i and i!=st['id'] for i in st[k])
                 for k,n in (('inputs',2),('needs',3)))
         and st['inputs'][0]==st['needs'][0]==auth and st['needs'][-1]==start
         and start not in st['inputs'] and st.get('guard_inputs')==[start],
         'exact terminal inputs and a separate process-start guard required')
    if o['kind']==TERMINAL:
        need(st['inputs'][1]==st['needs'][1]==_id(CONTENT,o['request_role'],o['request_id']),
             'wrong delivery for completed terminal')
    return MODE


def validate_inputs(st,stages,chosen,home,*,signed=None):
    from studio import art_executor_runtime as RT
    seq = list(stages.values() if isinstance(stages,dict) else stages)
    by = {s['id']:s for s in seq}
    validate_stage(st)
    need(len(by)==len(seq) and by.get(st['id'],st)==st and list(chosen)==st['inputs']
         and set(st['needs'])<=by.keys(),'incomplete terminal inputs')
    auth = by[st['needs'][0]]
    start = by[st['needs'][-1]]
    RT.validate_inputs(start,by,start['inputs'],home,signed=signed)
    for kind in KINDS:
        q = proposal(auth,start,kind)
        i = q['id']
        current = st if kind==st['makes'][0]['kind'] else by.get(i)
        need(current and validate_stage(current)==MODE
             and all(current[k]==q[k] for k in ('id','needs','inputs'))
             and current['makes']==dg_declaration(MODE,i,q['params'])[2]
             and not any(s['id']!=i and any(o['kind']==kind and
                 (o.get('request_id')==q['params']['request_id'] or auth['id'] in s.get('inputs',()))
                 for o in s.get('makes',())) for s in seq),
             'duplicate or substituted terminal predecessor')
        if current==st:
            break
    return True


def verify_declaration(project,st):
    from studio import typed_design_requests as TD, art_executor_runtime as RT
    by = {s['id']:s for s in project['stages']}
    need(by.get(st['id'])==st and st['makes'][0]['request_role']==TD.ROLE,
         'not the current shared typed design return')
    return (validate_inputs(st,project['stages'],st['inputs'],TD._home(by))
            and RT.verify_declaration(project,by[st['needs'][-1]]))


def _groups(req,bound,graph,scope):
    from studio import art_executor_runtime as RT, provider_readiness_stage as RD
    mapped,started = RT._groups(req,bound,graph,scope)
    mapped = dict(mapped)
    groups = {}
    for start,(auth,name,_) in started.items():
        keys = roles(name)
        groups[name] = (auth,start,*keys)
        for key,kind in zip(keys,KINDS):
            if name==RD.AUX:
                ids = [sid for sid,s in graph[0].items() if any(
                    o['kind']==kind and o.get('request_role')==name for o in s.get('makes',()))]
                need(key not in mapped and len(ids)<=1 and set(ids)<=set((scope or {}).get('auxiliary',())),
                     'hidden or duplicate shared terminal record')
                if ids:
                    mapped[key] = ids
            else:
                need(req[key].workers==(WORKER,) and req[key].kinds==((kind,1),)
                     and req[key].any_ancestors==(start,),'changed terminal role')
    return mapped,groups


def _batch(by,mapped,name,keys,kind):
    auth,start,content,_ = keys
    n = len(mapped[name])
    need(n and all(len(mapped[k])==len(set(mapped[k]))==n
                   for k in (name,auth,start,*([content] if kind==TERMINAL else []))),
         'one terminal input group per request required')
    batch = []
    for j,sid in enumerate(mapped[name]):
        request = by[sid]
        a,s = by[mapped[auth][j]],by[mapped[start][j]]
        q = proposal(a,s,kind)
        need(request['makes'][0]['role']==name and a['needs'][1]==sid
             and (kind==CONTENT or q['needs'][1]==mapped[content][j]),'misordered terminal request or delivery')
        batch.append(q)
    return batch


def faults(req,bound,graph,home,*,scope=None):
    from studio import run as RUN
    by,seen = graph[0],set()
    try:
        mapped,groups = _groups(req,bound,graph,scope)
        for name,keys in groups.items():
            for key,kind in zip(keys[2:],KINDS):
                if key not in mapped:
                    continue
                batch = _batch(by,mapped,name,keys,kind)
                need(mapped[key]==[q['id'] for q in batch],'foreign terminal group')
                for q in batch:
                    i = q['id']
                    need(i not in seen and validate_inputs(by[i],by,graph[4][i],home)
                         and list(graph[5][i])==[q['needs'][-1]],'missing matching process-start guard')
                    seen.add(i)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RUN.Invalid):
        yield MODE,'missing or mixed request, authorization, start, delivery or terminal'
    for sid,s in by.items():
        if sid not in seen and (s.get('kind') in KINDS or any(o['kind'] in KINDS for o in s.get('makes',()))):
            yield MODE,'unbound provider terminal stage '+sid


def enrich(project,scope,req,bound,graph,home,rows,*,manifest=None):
    from studio import production_contract as PC, provider_readiness_stage as RD
    from studio import provider_stage_requests as PS, department_graph as DG, run as RUN
    for _,why in faults(req,bound,graph,home,scope=scope):
        raise PC.ContractError(why)
    mapped,groups = _groups(req,bound,graph,scope)
    offered = {r['role']:j for j,r in enumerate(rows)}
    for name,keys in groups.items():
        for n,(key,kind) in enumerate(zip(keys[2:],KINDS)):
            if key in mapped or (key not in offered and name!=RD.AUX):
                continue
            blocker,detail = PS.HOLDS[kind]
            item = dict(role=key,department=req[name].department,status='EXACT_DECLARATION_HELD',
                        proposal=None,blocker=blocker,detail=detail,execution_authorized=False,
                        provider_authorized=False,media_authorized=False,production_release=False)
            if name==RD.AUX:
                item['auxiliary'] = True
                rows.append(item)
            else:
                rows[offered[key]] = item
            item['missing'] = [k for k in (name,*keys[:2+n]) if k not in mapped]
            if item['missing']:
                continue
            batch = _batch(graph[0],mapped,name,keys,kind)
            candidate = DG.extend(project,batch,home,render_mode=scope.get('render_mode'))['project']
            added = candidate['stages'][len(project['stages']):]
            need([s['id'] for s in added]==[q['id'] for q in batch] and all(
                 RUN.coordinator_mode(s)==MODE and not RUN.media_stage(s)
                 and validate_inputs(s,candidate['stages'],s['inputs'],home) for s in added),
                 'foreign terminal worker or parent')
            if manifest is not None:
                try:
                    for st in added:
                        _issued(manifest,project,st)
                except (Exception,SystemExit):
                    item.update(blocker='CURRENT_TERMINAL_EVIDENCE_REQUIRED',
                                detail='Current independent evidence and a verified durable start required.')
                    continue
            item.update(status='DECLARATION_SET_READY_NOT_APPROVED',proposals=batch,
                        binding_stage_ids=[q['id'] for q in batch],
                        detail='Exact declaration only. Independent issuance, review and durable verification required.')
            del item['blocker']
    return rows


def _policy(kind):
    from studio import policy as PL, gateset as GS, provider_live_gates as PLG
    p = PL.POLICY
    review,live = REVIEW[kind],LIVE[kind]
    gates = p['gates'][kind]
    need(kind in p['internal'] and kind not in p['raw'] and kind not in p['given']
         and gates[GATE]==RULES and GS.routed(kind,GATE)[0] is gate
         and p['human'][ISSUE]==p['human'][review]=='reviewer' and gates[review]==review+'-1'
         and gates[live]==PLG.RULES and GS.routed(kind,live)[0] is GS.provider_live_gate,
         'missing independent delivery, terminal or issuer policy')


def _check(body,o,auth,job,authorization,attempt,source,parent,prior,now):
    """Validate typed values, never authenticate a caller's evidence here."""
    from studio import art_executor_runtime as RT, art_terminal_verifier as V, provider_live_gates as PLG
    from finish import art_authority_shape as AS
    AS.check(auth)
    start,begin = attempt['started'],attempt['begin']
    kind = o['kind']
    G.shape(body,'format kind project request_role request_id authorization source_event source_scope_sha256 '
                 'parent prior_review_sha256 begin_sha256 start_sha256 issued_ns payload','terminal issuance')
    need(kind in KINDS and all(body[k]==o[k] for k in ('kind','request_role','request_id'))
         and body['format']==ISSUE_RULES and body['project']==auth['project']
         and source['authorised'] is True and body['source_event']==source['event']==auth['source_event']
         and body['source_scope_sha256']==G.digest(source['scope'])
         and G.canon(body['authorization'])==G.canon(authorization)
         and authorization['sha256']==G.digest(auth)
         and G.canon(body['parent'])==G.canon(parent)
         and G.hash_ok(prior) and body['prior_review_sha256']==prior,
         'foreign authority, source or independent review')
    need(type(begin) is dict and type(start) is dict and attempt['uncertain'] is False
         and G.canon(attempt['authorization'])==G.canon(auth)
         and attempt['request_sha256']==auth['provider_request_sha256']
         and begin['format']==RT.BEGIN and G.hash_ok(attempt['reserve_event'])
         and begin['reservation_event_sha256']==attempt['reserve_event'] and G.hash_ok(begin['lease_sha256'])
         and begin['authorization_sha256']==auth['authorization_sha256']
         and begin['attempt_id']==auth['reservation']['attempt_id']
         and begin['deadline_ns']==auth['reservation']['deadline_ns']
         and begin['may_launch'] is False and begin['provider_invoked'] is False
         and body['begin_sha256']==G.digest(begin) and body['start_sha256']==G.digest(start)
         and begin['backend']['fixture'] is False and G.integer(now) and G.integer(body['issued_ns'])
         and start['observed_ns']<=body['issued_ns']<=now,
         'missing or stale independent start for this reservation')
    RT.process_scope(auth,begin,start,now)
    value = body['payload']
    if kind==CONTENT:
        need(parent['kind']==RT.KIND and parent['id']==start['receipt']['id']
             and parent['sha256']==start['receipt_sha256'],'foreign start receipt')
        files = PLG.delivery_schema(auth,job,value)
        need(all(type(r['canvas']) is list and len(r['canvas'])==2
                 and all(G.integer(n,1) for n in r['canvas']) for r in files),
             'invalid dimensions in delivery')
    else:
        G.shape(value,'format project authorization_sha256 provider_request_sha256 attempt_id adapter '
                      'executable_sha256 command_sha256 scope_sha256 backend lease_sha256 process_sha256 '
                      'outcome observed_ns group_reaped independent_reconciliation delivery_evidence',
                'completed terminal')
        need(parent['kind']==CONTENT and parent['id']==_id(CONTENT,o['request_role'],o['request_id'])
             and value['format']==V.TERMINAL and all(value[k]==v for k,v in V.common(auth).items())
             and G.canon(value['backend'])==G.canon(begin['backend'])
             and value['lease_sha256']==begin['lease_sha256'] and value['process_sha256']==G.digest(start)
             and value['outcome']=='completed' and G.integer(value['observed_ns'])
             and start['observed_ns']<=value['observed_ns']<=body['issued_ns']
             and value['group_reaped'] is True and type(value['independent_reconciliation']) is bool
             and G.canon(value['delivery_evidence'])==G.canon(parent),
             'foreign delivery, process, outcome or reconciliation')
    # New metadata cannot contradict or replace any durable terminal fact.
    known = attempt['terminal']
    if known is not None:
        need(RT.terminal_scope(auth,begin,start,known,now) and known['outcome']=='completed'
             and (kind==CONTENT or (known['receipt_sha256']==G.digest(value) and
                 all(value[k]==known[k] for k in ('outcome','observed_ns','group_reaped',
                                                'process_sha256','independent_reconciliation')))),
             'different durable terminal evidence')
    return value


def conditional_item(body,o,auth,job,authorization,attempt,source,parent,prior,now):
    """Unsigned review request on the current start or already reviewed delivery."""
    _check(body,o,auth,job,authorization,attempt,source,parent,prior,now)
    return dict(artifact=dict(parent),gate=ISSUE,rule_version=ISSUE_RULES,request_sha256=G.digest(body))


def _issued(m,project,st,*,published=False):
    """Use the real durable start. No new reservation or transport is possible."""
    from finish import art_execution as AE, production_cels as CEL
    from studio import art_terminal_verifier as V, art_executor_runtime as RT, provider_attestation as PA
    from studio import provider_request_stage as PR, signer as SG, lineage as LN, manifest as M
    need(AE.EXECUTOR_ENROLLED and type(m) is M.Manifest and m.trust==SG.PINNED.resolve()
         and m.project==project['name']==m.d['project'] and m.path==m.root/'manifest.json'==m.path.resolve()
         and m.path.is_file() and m.path.stat().st_nlink==1 and not m._held
         and m.source_ok() and V.live_m(m).d==m.d,'current production trust and live executor required')
    stamp = SG.stamp(m.trust)
    o, = st['makes']
    kind = o['kind']
    _policy(kind)
    validate_inputs(st,project['stages'],st['inputs'],None,signed=m.d['source']['scope']['inputs'])
    aid,second = st['inputs']
    sid, = st['guard_inputs']
    records = m.d['artifacts']
    CEL.approved(None,m,[aid,second,sid])
    start = RT.verified(m,project,sid)
    by = {s['id']:s for s in project['stages']}
    auth = V.read(m.file(aid))
    ar,job = V.auth_current(m,auth,aid)
    need(auth['provider_request_sha256']==records[o['request_id']]['sha256']
         and ar['sha256']==G.digest(auth) and LN.proven(m,aid,by[st['needs'][0]])
         and start['receipt']==V.full(records[sid]) and (kind!=CONTENT or job['id']==second),
         'foreign authorization, start receipt, request or job')
    verifier,backend = V._enrolled(m,auth)
    journal = PR.I._journal(m,None)
    pins = {k:records[i]['sha256'] for k,i in zip(AE.GUARD_KINDS,by[aid]['inputs'][1:])}
    attempt = RT._attempt(journal,auth,pins,backend,published=True)
    need(published or (o['id'] not in records and attempt['terminal'] is None),
         'already published or consumed terminal evidence')
    need(G.canon(attempt['started'])==G.canon(start),
         'start disagrees with enrolled executor or live journal')
    jobs = V.read(m.file(job['id']))
    PR._subject(o['request_role'],project,jobs,auth['jobs'])
    if kind==CONTENT:
        parent,review = records[sid],RT.REVIEW
    else:
        verified(m,project,second)
        parent,review = records[second],REVIEW[CONTENT]
    prior = V.signed(m,parent,review,review+'-1')
    issue = V.signed(m,parent,ISSUE,ISSUE_RULES)
    need(prior==m.verdict(parent['id'],review) and issue==m.verdict(parent['id'],ISSUE)
         and type(issue['evidence']) is list and len(issue['evidence'])==1,
         'current independent terminal issuance and predecessor review required')
    PA._distinct(issue,prior)
    PA._distinct(issue,m.d['source'])
    row, = issue['evidence']
    G.shape(row,'rule verdict observed input','terminal review')
    need(row['rule']=='PRI-TERMINAL-01' and row['verdict']=='PASS' and row['observed']==ISSUE_RULES,
         'missing terminal observation')
    now = time.time_ns()
    body = row['input']
    value = _check(body,o,auth,jobs,CEL.pin(ar),attempt,m.d['source'],CEL.pin(parent),G.digest(prior),now)
    need(journal['last']<=now and PA._signed_time(prior)<=G.iso(body['issued_ns'])[:19]+'Z'<=PA._signed_time(issue)
         <=G.iso(now)[:19]+'Z','out-of-order terminal issuance')
    if kind==CONTENT:
        check = getattr(verifier,'verify_delivery_content_source',None)
        need(callable(check) and check(m,auth,backend,start,value) is True,
             'missing independent actual delivery source')
    else:
        # observe_terminal requires this record to exist and be signed first.
        # A proposed record does not certify its own validity or completion.
        check = getattr(verifier,'verify_terminal',None)
        need(callable(check),'independent terminal verifier unavailable')
        if published:
            runtime = {k:attempt[k] for k in ('begin','started','terminal')}
            need(runtime['terminal'] is not None and
                 V.runtime_binding(m,auth,records[o['id']],value,runtime)
                 and check(m,auth,backend,start,runtime['terminal']) is True,
                 'durable, independently verified terminal required')
    need(PR.I._journal(m,journal['head'])==journal and SG.stamp(m.trust)==stamp
         and V.live_m(m).d==m.d and m.source_ok(),'changed source, trust or durable attempt')
    return value,issue


def _receipt(o,h,issued,selected,guards):
    from studio import art_executor_runtime as RT
    return dict(RT._receipt(o,h,issued,selected,guards),format=RULES,mode=MODE)


def receipt_matches(st,proof,files,inputs,guards):
    from finish import art_execution as AE
    from studio import art_executor_runtime as RT, provider_request_stage as PR
    try:
        validate_stage(st)
        o, = st['makes']
        h = files[o['path']]['sha256']
        issue = proof['issuance_sha256']
        by = {p['id']:p for p in inputs}
        selected = [by[i] for i in st['inputs']]
        other = PR.profile(o['request_role']).kind if o['kind']==CONTENT else CONTENT
        implicit = [p['id'] for p in guards if p['kind']=='code']
        direct = [p for p in guards if p['kind']!='code']
        pins = inputs+guards
        return (G.hash_ok(h) and G.hash_ok(issue) and set(files)=={o['path']}
                and len(inputs)==len(selected) and [p['kind'] for p in selected]==[AE.KIND,other]
                and [p['id'] for p in direct]==st['guard_inputs'] and direct[0]['kind']==RT.KIND
                and 'src:'+WORKER in implicit and all(i.startswith('src:') for i in implicit)
                and len({p['id'] for p in pins})==len(pins)
                and all(set(p)==set(PR.V.PIN) and G.integer(p['version'],1)
                        and G.hash_ok(p['fp']) and G.hash_ok(p['sha256']) for p in pins)
                and G.canon(proof)==G.canon(_receipt(o,h,issue,selected,guards)))
    except (ValueError,TypeError,KeyError,IndexError,AttributeError):
        return False


def _snapshot(m,root,project,st,selected,guards,*,published):
    from finish import production_cels as CEL
    from studio import character_code_guards as CG, signer as SG, manifest as M
    need(Path(root)==ROOT and type(m) is M.Manifest and m.trust==SG.PINNED.resolve()
         and list(selected)==st['inputs'],'wrong project, trust or terminal selection')
    validate_stage(st)
    o, = st['makes']
    need(RO.declared_output(project,o['id'],o['kind'])==o,'foreign terminal declaration')
    stamp = SG.stamp(m.trust)
    worker = CG._worker(st)
    protected = set(st['guard_inputs'])
    edges = {o['id']:(o['kind'],worker,selected,protected,{})}
    scan,pins,required = CG._scripts(edges,{})
    need(len(guards)==len(set(guards)) and set(guards)==protected|required[worker],
         'wrong process-start or implementation guard')
    CG._match(m.d['artifacts'],m.root,edges if published else {},pins,required)
    CEL.approved(None,m,[*selected,*guards])
    value,issue = _issued(m,project,st,published=published)
    raw = G.canon(value)
    need(0<len(raw)<=8*1024*1024,'terminal metadata exceeds verifier limit')
    if published:
        # Same exact immutable receipt, issuer hash, review identity and
        # review order as readiness. Use the terminal review gate below.
        from studio import lineage as LN, art_terminal_verifier as V, provider_attestation as PA
        a = m.d['artifacts'][o['id']]
        f = m.file(o['id'])
        parts = Path(a['path']).parts
        receipt = m.root.joinpath(*parts[:3],LN.RECEIPT)
        need(parts[:2]==('.store',st['id']) and parts[3:]==Path(o['path']).parts
             and parts[2].startswith(LN.key_of(st,a)+'-') and LN.proven(m,o['id'],st)
             and all(p==p.resolve() and p.is_file() and p.stat().st_nlink==1 for p in (f,receipt))
             and f.stat().st_size==len(raw) and f.read_bytes()==raw and a['sha256']==G.sha(raw),
             'missing or stale terminal receipt')
        r = G.parse(receipt.read_bytes(),LN.NOTE.fullmatch(a['note'])[2],'terminal receipt')
        need(r['worker_proof']['issuance_sha256']==G.digest(issue),'different terminal issuer')
        review = REVIEW[o['kind']]
        v = V.signed(m,a,review,review+'-1')
        need(v==m.verdict(o['id'],review) and PA._signed_time(issue)<=PA._signed_time(v)
             <=G.iso(time.time_ns())[:19]+'Z','wrong terminal review order')
        PA._distinct(v,issue)
        PA._distinct(v,m.d['source'])
    scan.verify()
    need(stamp==SG.stamp(m.trust) and M.Manifest(m.path,m.project,trust=m.trust).d==m.d and m.source_ok(),
         'source, trust or evidence changed')
    return value,G.digest(issue)


def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    """Only project current reviewed input to JSON, never observe or settle a process."""
    from finish import production_cel_worker as CW, production_cels as CEL
    from motion import worker as W
    st, = [s for s in project['stages'] if s.get('makes')==[declared]]
    need(mode==MODE==validate_stage(st) and Path(root)==ROOT and type(code_only) is bool
         and list(selected)==st['inputs'],'wrong terminal stage')
    if code_only:
        need(output is None,'preview cannot publish terminal records')
        return dict(mode=MODE,may_launch=False,provider_invoked=False,
                    provider_authorized=False,production_release=False)
    def current():
        value,issued = _snapshot(m,root,project,st,selected,guards,published=False)
        return G.canon(value),issued
    raw,issued = current()
    tmp = CW.attempt_folder(m,output)
    W.atomic_output(tmp,{declared['path']:raw})
    f = tmp/declared['path']
    try:
        need(f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw)
             and f.read_bytes()==raw and current()==(raw,issued),'terminal authority changed during staging')
    except (Exception,SystemExit):
        if f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw) and f.read_bytes()==raw:
            f.unlink()
        raise
    records = m.d['artifacts']
    return _receipt(declared,G.sha(raw),issued,[CEL.pin(records[i]) for i in selected],
                    [CEL.pin(records[i]) for i in guards])


def _published(m,project,i):
    from finish import production_cels as CEL
    a = m.d['artifacts'][i]
    st, = [s for s in project['stages'] if s['id']==i]
    need(a['kind'] in KINDS and st['makes'][0]['kind']==a['kind'],'foreign terminal record')
    return _snapshot(m,ROOT,project,st,CEL.selected(a),CEL.guarded(a),published=True)[0]


def verified(m,project,i):
    """Consumer boundary. Neither a declaration nor a signed projection suffices."""
    from finish import production_cels as CEL
    from studio import art_executor_runtime as RT, provider_live_gates as PLG
    value = _published(m,project,i)
    a = m.d['artifacts'][i]
    kind = a['kind']
    CEL.approved(None,m,[i])
    RT._witness(m,i,GATE,RULES,'PTE-01')
    RT._witness(m,i,LIVE[kind],PLG.RULES,PLG.KINDS[kind])
    return value


def gate(c):
    a = c.m.d['artifacts'].get(c.id,{})
    try:
        need(Path(c.root)==ROOT and Path(c.file)==c.m.file(c.id),'wrong terminal path')
        _published(c.m,c.project,c.id)
        verdict,why = 'PASS','Current isolation, start, reviewed evidence and durable runtime agree.'
    except (Exception,SystemExit):
        verdict,why = 'FAIL','Missing or changed start, delivery, terminal, review or durable evidence.'
    return [dict(rule='PTE-01',verdict=verdict,entity=c.id,unit='artifact',shot='all',frames=None,
                 units=[c.id] if verdict=='PASS' else [],missing_units=[] if verdict=='PASS' else [c.id],
                 observed=why,expected='One exact independently witnessed process and current delivery or completion',
                 evidence=dict(kind='measured',source='Independent issuance, receipt and live process evidence',
                               checker=WORKER,checker_version=RULES,artifact=c.id,version=a.get('version'),
                               fingerprint=a.get('fp'),sha256=a.get('sha256')))]


REGISTRY = [dict(id='PTE-01',family=MODE,department='studio',severity='blocking',
                 purpose='Replay exact delivery and terminal evidence against the current durable process',
                 applies_to=['studio'],checker=WORKER+':gate',inputs=list(KINDS),unit='artifact',
                 tolerance='exact',tolerance_source='Current isolated executor, independent reviews and durable attempt',
                 controls=[],no_control_reason='Actual enrollment and independently signed runtime records required.',
                 faults=['provider_terminal_stage:test_wrong_inputs','provider_terminal_stage:test_wrong_receipt',
                         'provider_terminal_stage:test_wrong_delivery','provider_terminal_stage:test_wrong_terminal'])]
