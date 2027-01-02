"""Project current, independently issued isolation and readiness evidence.

Only the ordinary coordinator can publish these metadata records. It cannot
enroll a backend, certify isolation, sign a document, run a process, or
authorize use. The live store independently replays the complete chain before
reservation. No enrollment means no live readiness.
"""
from dataclasses import replace
from pathlib import Path
import re
import time

from studio import provider_guard as G, provider_doc_record as PDR, role_output as RO

ROOT = Path(__file__).resolve().parents[1]
WORKER = 'studio/provider_readiness_stage.py'
MODE = GATE = 'provider-readiness-stage'
RULES = VERSION = MODE+'-1'
ISSUE = 'provider-readiness-input'
ISSUE_RULES = ISSUE+'-1'
REQUEST = 'provider-request'
EXECUTOR,STUDIO,READY = KINDS = ('provider-executor-attestation',PDR.EVIDENCE[3],PDR.DOC[2])
REVIEW = {EXECUTOR:'executor-isolation',STUDIO:'studio-readiness-review'}
PARENTS = {EXECUTOR:(REQUEST,),STUDIO:(EXECUTOR,),READY:(REQUEST,STUDIO)}
AUX = 'scene-design-provider-request'
CODE = [WORKER,'studio/provider_request_stage.py','studio/provider_attestation.py',
        'studio/provider_tool_validation.py','studio/provider_request_input.py','studio/provider_quote_input.py',
        'studio/provider_spending_envelope.py','studio/character_code_guards.py','studio/code_closure.py',
        'studio/art_terminal_verifier.py','studio/art_executor_runtime.py','studio/art_transport.py',
        'studio/transport_backends/selected_package.py','studio/transport_backends/selected_verifier.py',
        'studio/role_output.py','studio/run.py','studio/lineage.py','studio/production_contract.py',
        'finish/art_dispatch_store.py','finish/art_execution.py','finish/production_cels.py',
        'finish/production_cel_worker.py']
FIELDS = ('format project kind source_event source_scope_sha256 request_role request scope_sha256 '
          'attempt_id adapter parent prior_review_sha256 issued_ns expires_ns payload')
need = PDR.need


def roles(request_role):
    """Names shared with the native character, environment and paint contracts."""
    from studio import provider_request_stage as PRQ
    PRQ.profile(request_role)
    lane,sep,actor = request_role.partition('@')
    stem = lane.removesuffix('provider-request')
    suffixes = ('executor-attestation' if stem=='art-' else 'executor','studio-readiness','readiness')
    return tuple(stem+label+sep+actor for label in suffixes)


def matches(role):
    return type(role) is str and bool(re.fullmatch(
        r'(?:art-(?:executor-attestation|studio-readiness|readiness)|'
        r'(?:environment|scene-design)-(?:executor|studio-readiness|readiness)|'
        r'(?:design|component)-(?:executor|studio-readiness|readiness)@[^@/\n\r]+)',role))


def _lanes(req):
    return {name:roles(name) for name,r in req.items() if r.kinds==((REQUEST,1),)}


def bind_contract(req):
    """Strengthen existing per-request ancestry to exact selected parents."""
    done = set()
    for name,keys in _lanes(req).items():
        if name==AUX:
            continue
        ex,studio,_ = keys
        direct = ((name,),(ex,),(name,studio))
        for index,(key,kind) in enumerate(zip(keys,KINDS)):
            r = req[key]
            expected = tuple(sorted((k,1) for k in PARENTS[kind]))
            need(key not in done and r.department==req[name].department and r.many
                 and r.mode=='production' and r.kinds==((kind,1),)
                 and not (r.workers or r.direct or r.guard_direct or r.per_request or r.ancestors)
                 and r.any_ancestors==((name,),(ex,),())[index]
                 and r.any_direct==(direct[index] if kind==READY else ())
                 and r.exact_parent_kinds==(expected if kind==READY else None),
                 'different provider readiness contract '+key)
            req[key] = replace(r,workers=(WORKER,),any_direct=direct[index],exact_parent_kinds=expected)
            done.add(key)
    need(done=={k for k,r in req.items() if any(t in KINDS for t,n in r.kinds)},
         'unaddressed readiness contract')


def _id(role,request_id,kind):
    return kind+'-'+G.digest([role,request_id])[:24]


def declaration(output_id,request_role,request_id,kind):
    roles(request_role)
    need(kind in KINDS and G.ident(request_id) and output_id==_id(request_role,request_id,kind),
         'exact request-bound readiness output required')
    return dict(id=output_id,kind=kind,path=RO.scoped(output_id,kind+'.json'),
                request_role=request_role,request_id=request_id)


def dg_declaration(mode,sid,params):
    from studio import provider_request_stage as PRQ
    need(mode==MODE and type(params) is dict
         and set(params)=={'output_id','request_role','request_id','kind'} and sid==params['output_id'],
         'unexpected readiness worker parameters')
    o = declaration(**params)
    return WORKER,PRQ.profile(o['request_role']).department,[o]


def proposal(request_stage,kind):
    """Only the existing exact request supplies the identities. No answer in parameters."""
    from studio import provider_request_stage as PRQ
    PRQ.validate_stage(request_stage)
    need(kind in KINDS,'unsupported readiness record')
    o, = request_stage['makes']
    role,i = o['role'],o['id']
    sid = _id(role,i,kind)
    parents = [(request_stage['id'],i) if k==REQUEST else (_id(role,i,k),)*2 for k in PARENTS[kind]]
    return dict(id=sid,mode=MODE,needs=[s for s,_ in parents],inputs=[j for _,j in parents],
                params=dict(output_id=sid,request_role=role,request_id=i,kind=kind))


def validate_stage(st):
    makes = st.get('makes')
    need(type(makes) is list and len(makes)==1 and type(makes[0]) is dict,'one readiness output required')
    o, = makes
    worker,dept,expected = dg_declaration(MODE,st.get('id'),dict(output_id=o.get('id'),
        kind=o.get('kind'),request_role=o.get('request_role'),request_id=o.get('request_id')))
    need(set(st)<={'id','department','run','cwd','diagnostic','needs','inputs','guard_inputs','makes','retries'}
         and st.get('run')==['{py}',worker,MODE] and st.get('department')==dept
         and makes==expected and st.get('diagnostic',False) is False and st.get('cwd','.')=='.'
         and st.get('guard_inputs',[])==[], 'wrong readiness mode, department, output or guards')
    for k in ('inputs','needs'):
        row = st.get(k)
        need(type(row) is list and len(row)==len(PARENTS[o['kind']])==len(set(row))
             and all(type(i) is str and i and i!=st['id'] for i in row),'wrong readiness '+k)
    rid = o['request_id']
    expected = [rid if k==REQUEST else _id(o['request_role'],rid,k) for k in PARENTS[o['kind']]]
    need(st['inputs']==expected and (o['kind']==EXECUTOR or st['needs'][-1]==expected[-1]),
         'wrong selected readiness input identity')
    return MODE


def _chain(st,stages,chosen):
    validate_stage(st)
    stages = list(stages.values() if isinstance(stages,dict) else stages)
    by = {s['id']:s for s in stages}
    o, = st['makes']
    rid = o['request_id']
    need(len(stages)==len(by) and by.get(st['id'],st)==st and list(chosen)==st['inputs'],
         'different readiness declaration or selected inputs')
    req = RO.declared_output(dict(stages=stages),rid,REQUEST)
    request, = [s for s in stages if s.get('makes')==[req]]
    need(req['role']==o['request_role'],'wrong provider request family or actor')
    for kind in KINDS[:KINDS.index(o['kind'])+1]:
        q = proposal(request,kind)
        row = st if kind==o['kind'] else by.get(q['id'])
        need(row and validate_stage(row)==MODE and row['id']==q['id']
             and row['makes']==[declaration(**q['params'])]
             and row['needs']==q['needs'] and row['inputs']==q['inputs']
             and not any(s['id']!=q['id'] and any(
                 x['kind']==kind and x.get('request_id')==rid for x in s.get('makes',())) for s in stages),
             'missing, duplicate or substituted readiness predecessor')
    return request


def validate_inputs(st,stages,chosen,home):
    from studio import provider_request_stage as PRQ
    request = _chain(st,stages,chosen)
    return PRQ.validate_inputs(request,stages,request['inputs'],home)


def verify_declaration(project,st):
    """The prepare-only path supports only the typed shared design request."""
    from studio import typed_design_requests as TD
    need(st in project['stages'] and st['makes'][0]['request_role']==TD.ROLE,
         'outside the shared typed design metadata route')
    return TD.verify_declaration(project,_chain(st,project['stages'],st['inputs']))


def _bindings(req,bound,graph,scope):
    """An auxiliary declaration never supplies a singleton production role."""
    result = dict(bound)
    if AUX in req:
        allowed = set((scope or {}).get('auxiliary',()))
        for key,kind in zip(roles(AUX),KINDS):
            ids = [sid for sid,s in graph[0].items() if any(
                o['kind']==kind and o.get('request_role')==AUX for o in s.get('makes',()))]
            need(key not in result and len(ids)<=1 and set(ids)<=allowed,
                 'hidden or duplicate source-first readiness record')
            if ids:
                result[key] = ids
    return result


def faults(req,bound,graph,home,*,scope=None):
    """Require one ordered batch per declared role and no hidden producers."""
    from studio import run as RUN
    by = graph[0]
    used = set()
    try:
        bound = _bindings(req,bound,graph,scope)
        for name,keys in _lanes(req).items():
            requests = bound.get(name,[])
            for n,(key,kind) in enumerate(zip(keys,KINDS)):
                if key not in bound:
                    continue
                ids = bound[key]
                need(requests and len(ids)==len(requests)==len(set(requests)) and not used.intersection(ids)
                     and all(k in bound for k in keys[:n]),'wrong readiness count or missing predecessor')
                for sid,rid in zip(ids,requests):
                    request = by[rid]
                    st = by[sid]
                    need(request['makes'][0]['role']==name and sid==proposal(request,kind)['id']
                         and validate_inputs(st,by,graph[4][sid],home),
                         'different role, order or originating request')
                    used.add(sid)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,RUN.Invalid):
        yield MODE,'missing, repeated or substituted current readiness request, producer or parent'
    for sid,st in by.items():
        if sid not in used and (st.get('kind') in KINDS or any(o['kind'] in KINDS for o in st.get('makes',()))):
            yield MODE,'unbound provider readiness record '+sid


def enrich(project,scope,req,bound,graph,home,rows,*,manifest=None):
    from studio import department_graph as DG, production_contract as PC, run as RUN
    from studio import provider_stage_requests as PS
    for key,why in faults(req,bound,graph,home,scope=scope):
        raise PC.ContractError(why)
    mapped = _bindings(req,bound,graph,scope)
    updates,extra = {},[]
    offered = {r['role'] for r in rows}
    for name,keys in _lanes(req).items():
        for n,(key,kind) in enumerate(zip(keys,KINDS)):
            if key in mapped or (name!=AUX and key not in offered):
                continue
            missing = [k for k in (name,*keys[:n]) if k not in mapped]
            blocker,detail = PS.HOLDS[kind]
            item = dict(role=key,department=req[name].department,missing=missing,proposal=None,
                        status='EXACT_DECLARATION_HELD',blocker=blocker,execution_authorized=False,
                        media_authorized=False,provider_authorized=False,production_release=False,
                        detail=detail)
            if name==AUX:
                item['auxiliary'] = True
                extra.append(item)
            else:
                updates[key] = item
            if missing:
                continue
            batch = [proposal(graph[0][sid],kind) for sid in mapped[name]]
            built = DG.extend(project,batch,home,render_mode=scope.get('render_mode'))['project']
            added = built['stages'][len(project['stages']):]
            need(batch and [s['id'] for s in added]==[q['id'] for q in batch]
                 and all(not RUN.media_stage(s) and RUN.coordinator_mode(s)==MODE for s in added),
                 'wrong readiness declaration batch')
            if manifest is not None:
                try:
                    for s in added:
                        _issued(manifest,project,s['makes'][0])
                except (AttributeError,KeyError,ValueError,IndexError,TypeError,OSError,RUN.Invalid):
                    continue
            item.update(status='DECLARATION_SET_READY_NOT_APPROVED',proposals=batch,
                        binding_stage_ids=[q['id'] for q in batch],
                        detail='Enrolled isolated executor, current independent issuance and separate reviews required.')
            del item['blocker']
    return [updates.get(r['role'],r) for r in rows]+extra


def _policy(kind):
    from studio import policy as PL, gateset as GS
    p = PL.POLICY
    gates = p['gates'][kind]
    need(kind in p['internal'] and kind not in p['given'] and kind not in p['raw']
         and gates[GATE]==RULES and GS.routed(kind,GATE)[0] is gate
         and p['human'][ISSUE]=='reviewer','independent readiness gate missing')
    if kind in REVIEW:
        review = REVIEW[kind]
        need(p['human'][review]=='reviewer' and gates[review]==review+'-1','independent review missing')
    if kind!=EXECUTOR:
        name,fn = ('document',PDR.docs) if kind==READY else ('source-record',PDR.source)
        need(gates[name]==PDR.RULES and GS.routed(kind,name)[0] is fn,'missing provider document check')


def _isolation(payload,identity,pre,pins,output_id):
    """Compare the signed exact transport payload with independent enrollment data."""
    from studio import art_transport as AT, art_executor_runtime as RT
    scope = pre['request']['scope']
    G.shape(identity,'format adapter executor_id code_sha256 executable_sha256 command_sha256 '
            'isolation_sha256 attestation fixture','enrolled executor')
    ref = identity['attestation']
    G.refs([ref],'enrolled isolation record')
    need(identity['format']==RT.BACKEND and identity['fixture'] is False
         and G.ident(identity['executor_id']) and identity['adapter']==pre['adapter']
         and all(G.hash_ok(identity[k]) for k in ('code_sha256','isolation_sha256'))
         and all(identity[k]==scope[k] for k in ('executable_sha256','command_sha256'))
         and ref['id']==output_id and ref['kind']==EXECUTOR and not ref['draft']
         and ref['sha256']==G.digest(payload),'absent, substituted or fixture executor identity')
    AT.attestation_shape(payload,identity,pins)
    need(payload['verifier_code_sha256']!=identity['code_sha256'],'executor cannot be its own verifier')


def _check(body,o,pre,source,request,parent,prior,now):
    """Pure binding checks only. This cannot authenticate or authorize a record."""
    q = pre['request']
    scope = q['scope']
    kind = o['kind']
    G.shape(body,FIELDS,'readiness issuance')
    need(body['format']==ISSUE_RULES and body['project']==pre['project']==scope['project']
         and source['authorised'] is True and source['event']==body['source_event']==pre['source_event']
         and body['source_scope_sha256']==G.digest(source['scope'])==pre['source_scope_sha256']
         and body['kind']==kind and body['request_role']==o['request_role']
         and request['id']==o['request_id'] and request['kind']==REQUEST and request['sha256']==G.digest(q)
         and G.canon(body['request'])==G.canon(request) and G.canon(body['parent'])==G.canon(parent)
         and parent['kind']==PARENTS[kind][-1] and body['prior_review_sha256']==prior
         and body['adapter']==pre['adapter'] and body['scope_sha256']==G.digest(scope)
         and body['attempt_id']==q['attempt_id'],'foreign request, source, review or executor scope')
    if kind==EXECUTOR:
        need(parent==request and prior is None,'wrong executor authority')
    else:
        need(G.hash_ok(prior) and parent['id']==_id(o['request_role'],request['id'],parent['kind']),
             'missing exact independently reviewed predecessor')
    issued = body['issued_ns']
    need(G.integer(now) and G.integer(issued) and G.integer(body['expires_ns'])
         and pre['issued_ns']<=issued<=now<body['expires_ns'] and now-issued<=G.MAX_AGE_NS,
         'stale, future or expired independent measurement')
    for item in (body,pre):
        G.bounded_window(item,now,q['timeout_ms'])
    value = body['payload']
    if kind==STUDIO:
        G.shape(value,'status measurement_sha256','independent studio observation')
        need(value['status']=='ready' and G.hash_ok(value['measurement_sha256']),
             'missing actual studio readiness measurement')
    elif kind==READY:
        G.shape(value,'body signer key_id event signature','signed provider readiness')
        need(G.ident(value['signer']) and G.ident(value['event']) and type(value['key_id']) is str
             and value['key_id'] and type(value['signature']) is str and value['signature'],
             'missing detached independent readiness signature')
        b = value['body']
        G.shape(b,PDR.FIELDS[READY],READY)
        G.document(b,READY+'-1',pre['project'],now)
        G.bounded_window(b,now,q['timeout_ms'])
        G.refs(b['evidence_refs'],'exact approved studio readiness')
        expected = dict(id=parent['id'],kind=STUDIO,version=parent['version'],fingerprint=parent['fp'],
                        sha256=parent['sha256'],draft=False)
        need(b['id']==o['id'] and b['status']=='ready' and b['scope_sha256']==body['scope_sha256']
             and (b['issued_ns'],b['expires_ns'])==(issued,body['expires_ns'])
             and G.canon(b['evidence_refs'])==G.canon([expected]),
             'wrong readiness scope, window, decision or selected studio evidence')
    return value


def conditional_item(body,o,pre,source,request,parent,prior,now):
    """An unsigned reviewer item on the request or the prior reviewed record."""
    _check(body,o,pre,source,request,parent,prior,now)
    return dict(artifact=dict(body['parent']),gate=ISSUE,rule_version=ISSUE_RULES,request_sha256=G.digest(body))


def _issued(m,project,o):
    from finish import art_execution as AE, production_cels as CEL, art_dispatch as AD
    from studio import art_terminal_verifier as ATV, provider_attestation as PA, provider_request_stage as PS
    from studio import art_transport as AT
    need(AE.EXECUTOR_ENROLLED,'no enrolled isolated executor')
    kind,rid = o['kind'],o['request_id']
    pre = PS.verified(m,project,rid)
    entry = AE.EXECUTOR_ENROLLED.get(pre['adapter'])
    need(type(entry) is dict and set(entry)=={'identity','backend'}
         and getattr(entry['backend'],'fixture',True) is False,'independent executor enrollment required')
    source = m.d['source']
    request = m.d['artifacts'][rid]
    parent,prior,previous = request,None,None
    if kind!=EXECUTOR:
        pid = _id(o['request_role'],rid,PARENTS[kind][-1])
        parent = m.d['artifacts'][pid]
        _,previous,prior = _verified(m,project,pid)
    v = ATV.signed(m,parent,ISSUE,ISSUE_RULES,'reviewer')
    need(v==m.verdict(parent['id'],ISSUE) and type(v['evidence']) is list
         and len(v['evidence'])==1,'current readiness issuance required')
    PA._distinct(v,source)
    if previous is not None:
        PA._distinct(v,previous)
    row, = v['evidence']
    G.shape(row,'rule verdict observed input','independent readiness issuance')
    need(row['rule']=='PRI-READINESS-01' and row['verdict']=='PASS' and row['observed']==ISSUE_RULES,
         'wrong signed readiness evidence')
    body = row['input']
    now = time.time_ns()
    value = _check(body,o,pre,source,CEL.pin(request),CEL.pin(parent),G.digest(prior) if prior else None,now)
    observed = G.iso(body['issued_ns'])[:19]+'Z'
    need(observed<=PA._signed_time(v)<=G.iso(now)[:19]+'Z'
         and (prior is None or PA._signed_time(prior)<=observed),
         'out-of-order readiness issuance')
    if kind==EXECUTOR:
        _isolation(value,entry['identity'],pre,AT.selected_code_pins(),o['id'])
    elif kind==STUDIO:
        need(AD.ref(parent)==entry['identity']['attestation'],'different registered executor evidence')
        value = dict(format=RULES,input=body,issuance_sha256=G.digest(v),
                     provider_authorized=False,production_release=False)
    else:
        b = G.verify_doc(value,READY,m.trust,'reviewer',m.ledger())
        signer = dict(by=value['signer'],key_id=value['key_id'],event=value['event'])
        need(ATV.read(m.trust/'roles.json').get(signer['by'])=='reviewer' and b==value['body'],
             'actual independent provider readiness signer required')
        PA._distinct(signer,source)
        PA._distinct(signer,v)
        PA._distinct(signer,prior)
        PA._distinct(signer,previous)
    return value,v


def _published(m,st,o,raw,issue,reviewed):
    from studio import provider_attestation as PA, art_terminal_verifier as ATV, lineage as LN
    i,kind = o['id'],o['kind']
    a = m.d['artifacts'][i]
    path = m.file(i)
    parts = Path(a['path']).parts
    receipt = m.root.joinpath(*parts[:3],LN.RECEIPT)
    need(parts[:2]==('.store',st['id']) and parts[3:]==Path(o['path']).parts
         and parts[2].startswith(LN.key_of(st,a)+'-')
         and all(p==p.resolve() and p.is_file() and p.stat().st_nlink==1 for p in (path,receipt))
         and path.stat().st_size==len(raw) and path.read_bytes()==raw and G.sha(raw)==a['sha256']
         and LN.proven(m,i,st),'missing or stale readiness receipt')
    r = G.parse(receipt.read_bytes(),LN.NOTE.fullmatch(a['note'])[2],'readiness receipt')
    need(r['worker_proof']['issuance_sha256']==G.digest(issue),'different readiness issuer or event')
    if kind==READY:
        need(G.parse(raw,a['sha256'],READY)['body']['version']==a['version'],'outdated readiness version')
        return None
    name = REVIEW[kind]
    latest = m.verdict(i,name)
    if reviewed or latest is not None:
        v = ATV.signed(m,a,name,name+'-1','reviewer')
        need(v==latest and PA._signed_time(issue)<=PA._signed_time(v)<=G.iso(time.time_ns())[:19]+'Z',
             'absent or superseded independent readiness review')
        PA._distinct(v,issue)
        PA._distinct(v,m.d['source'])
        return v


def _snapshot(m,root,project,selected,guards,o,*,published,reviewed=False):
    from studio import manifest as M, signer as SG, character_code_guards as CG
    from finish import production_cels as CEL, art_execution as AE, art_dispatch as AD
    need(type(m) is M.Manifest and m.trust==SG.PINNED.resolve() and Path(root)==ROOT
         and m.path==m.root/'manifest.json'==m.path.resolve() and m.path.is_file()
         and m.path.stat().st_nlink==1 and not m._held and m.project==project['name']==m.d['project'],
         'ordinary pinned project required')
    stamp = SG.stamp(m.trust)
    need(M.Manifest(m.path,m.project,trust=SG.PINNED).d==m.d and m.source_ok(),
         'current original source approval required')
    kind,i = o['kind'],o['id']
    _policy(kind)
    need(RO.declared_output(project,i,kind)==o,'foreign readiness declaration')
    st, = [s for s in project['stages'] if o in s.get('makes',())]
    _chain(st,project['stages'],selected)
    worker = CG._worker(st)
    edges = {i:(kind,worker,selected,set(),{})}
    scan,pins,required = CG._scripts(edges,{})
    need(guards and len(guards)==len(set(guards)) and set(guards)==required[worker],
         'wrong registered readiness implementation guards')
    CG._match(m.d['artifacts'],m.root,edges if published else {},pins,required)
    value,issue = _issued(m,project,o)
    raw = G.canon(value)
    need(0<len(raw)<=PDR.R.MAX_BILLING_BYTES,'readiness record too large')
    review = None
    if published:
        review = _published(m,st,o,raw,issue,reviewed)
        if kind==EXECUTOR:
            identity = AE.EXECUTOR_ENROLLED[value['adapter']]['identity']
            need(identity['attestation']==AD.ref(m.d['artifacts'][i]),'different enrolled attestation pin')
    CEL.approved(None,m,[*selected,*guards]+([i] if reviewed else []))
    scan.verify()
    need(SG.stamp(m.trust)==stamp and m.source_ok()
         and M.Manifest(m.path,m.project,trust=SG.PINNED).d==m.d,
         'source, trust or readiness inputs changed during replay')
    return value,issue,review


def _readback(m,project,i,*,reviewed):
    from finish import production_cels as CEL
    a = m.d['artifacts'][i]
    o = RO.declared_output(project,i,a['kind'])
    return _snapshot(m,ROOT,project,CEL.selected(a),CEL.guarded(a),o,published=True,reviewed=reviewed)


def _verified(m,project,i):
    from studio import gateset as GS, provider_tool_validation as V
    result = _readback(m,project,i,reviewed=True)
    a = m.d['artifacts'][i]
    def witness(name,rv):
        return GS.witness_rows(m,i,a['version'],a['fp'],name,rv)
    if a['kind']==STUDIO:
        V._witness(a,witness('source-record',PDR.RULES))
    if a['kind']==READY:
        row, = witness('document',PDR.RULES) or []
        need(row['rule']=='PDR-02' and row['verdict']=='PASS' and i in row['units']
             and row['evidence']['kind']=='measured' and not row.get('missing_units'),
             'missing independent signed document witness')
    row, = witness(GATE,RULES) or []
    need(row['rule']=='PRD-01' and row['verdict']=='PASS' and row['units']==[i]
         and row['evidence']['kind']=='measured' and not row.get('missing_units'),
         'missing live readiness witness')
    return result


def verified(m,project,i):
    return _verified(m,project,i)[0]


def check_readiness(m,project,document,request_id,authorization):
    """Locked live pre-reservation only, before the journal position changes."""
    from finish import art_dispatch as AD
    from studio import art_transport as AT
    request = RO.declared_output(project,request_id,REQUEST)
    i = _id(request['role'],request_id,READY)
    need(authorization['provider_request_sha256']==m.d['artifacts'][request_id]['sha256']
         and authorization['budget']['readiness_sha256']==G.digest(document)
         and G.canon(document)==G.canon(verified(m,project,i)),
         'signed guard differs from the current reviewed readiness document')
    # Use the shipped verifier only at the live boundary. This verifies
    # existing enrollment and isolation. It cannot start a transport.
    _,identity = AT.enrollment(m,authorization,'live')
    ex = _id(request['role'],request_id,EXECUTOR)
    need(identity['attestation']==AD.ref(m.d['artifacts'][ex]),'enrolled executor changed before reserve')
    return i


def _receipt(o,h,issued,inputs,guards):
    return dict(format=RULES,mode=MODE,output=dict(o,sha256=h),issuance_sha256=issued,
                selected=inputs,guards=sorted(guards,key=lambda x:x['id']),
                provider_authorized=False,production_release=False)


def receipt_matches(st,proof,files,inputs,guards):
    from studio import provider_attestation as PA
    try:
        validate_stage(st)
        o, = st['makes']
        h = files[o['path']]['sha256']
        issued = proof['issuance_sha256']
        pins = inputs+guards
        by = {x['id']:x for x in inputs}
        selected = [by[i] for i in st['inputs']]
        return (set(files)=={o['path']} and G.hash_ok(h) and G.hash_ok(issued)
                and len(selected)==len(inputs) and tuple(x['kind'] for x in selected)==PARENTS[o['kind']]
                and 'src:'+WORKER in {x['id'] for x in guards}
                and len({x['id'] for x in pins})==len(pins)
                and all(x['kind']=='code' and x['id'].startswith('src:') for x in guards)
                and all(set(x)==set(PA.PIN) and G.integer(x['version'],1)
                        and G.hash_ok(x['fp']) and G.hash_ok(x['sha256']) for x in pins)
                and G.canon(proof)==G.canon(_receipt(o,h,issued,selected,guards)))
    except (AttributeError,KeyError,TypeError,IndexError,ValueError):
        return False


def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    """Only exact measured records issued outside the worker can be staged."""
    need(mode==MODE and Path(root)==ROOT and type(code_only) is bool and type(declared) is dict
         and declared==declaration(declared.get('id'),declared.get('request_role'),
                                   declared.get('request_id'),declared.get('kind')),
         'wrong readiness declaration')
    if code_only:
        need(output is None,'preview cannot publish provider readiness')
        return dict(mode=MODE,authority='CODE_ONLY_NO_READINESS',provider_authorized=False,production_release=False)
    from finish import production_cel_worker as CW, production_cels as CEL
    from motion import worker as W
    tmp = CW.attempt_folder(m,output)
    def current():
        value,issue,_ = _snapshot(m,root,project,selected,guards,declared,published=False)
        return G.canon(value),G.digest(issue)
    raw,issued = current()
    W.atomic_output(tmp,{declared['path']:raw})
    f = tmp/declared['path']
    try:
        need(f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw)
             and f.read_bytes()==raw and current()==(raw,issued),'readiness changed during staging')
    except (Exception,SystemExit):
        if f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw) and f.read_bytes()==raw:
            f.unlink()
        raise
    a = m.d['artifacts']
    return _receipt(declared,G.sha(raw),issued,[CEL.pin(a[i]) for i in selected],[CEL.pin(a[i]) for i in guards])


def gate(c):
    a = c.m.d['artifacts'].get(c.id,{})
    try:
        need(Path(c.root)==ROOT and c.m.file(c.id)==Path(c.file),'foreign provider replay scope')
        from studio import provider_request_stage as PS
        with PS._published_check(c.m,c.project):
            _readback(c.m,c.project,c.id,reviewed=False)
        verdict,why = 'PASS','Exact enrollment, current request, issuance and readiness receipt agree.'
    except (Exception,SystemExit):
        verdict,why = 'FAIL','Missing or changed enrollment, isolation, issuance, review, request or receipt.'
    return [dict(rule='PRD-01',verdict=verdict,entity=c.id,unit='artifact',shot='all',frames=None,
                 units=[c.id] if verdict=='PASS' else [],missing_units=[] if verdict=='PASS' else [c.id],
                 observed=why,expected='Current independently issued readiness for one exact provider request',
                 evidence=dict(kind='measured',source='Independent replay of signed readiness and enrollment pins',
                               checker=WORKER,checker_version=RULES,artifact=c.id,version=a.get('version'),
                               fingerprint=a.get('fp'),sha256=a.get('sha256')))]


REGISTRY = [dict(id='PRD-01',family=MODE,department='studio',severity='blocking',
                 purpose='Replay exact isolated executor and independently issued readiness evidence',
                 applies_to=['studio'],checker=WORKER+':gate',inputs=[REQUEST,*KINDS],unit='artifact',
                 tolerance='exact',tolerance_source='Current enrollment, signed decisions, reviews and runner receipts',
                 controls=[],no_control_reason='Current isolated executor enrollment and signed runtime evidence required.',
                 faults=['provider_readiness_stage:test_wrong_inputs','provider_readiness_stage:test_wrong_evidence',
                         'provider_readiness_stage:test_wrong_isolation','provider_readiness_stage:test_wrong_receipt'])]
