"""Publish one independently signed live preflight per approved request.

The earlier detached quote cannot fill this role. The only data output is
the exact signed guard envelope. No signing, accounts, budget mutation,
reservation or execution capability is exposed here.
"""
from pathlib import Path
import re
import time

from studio import provider_attestation as PA, provider_doc_record as PDR, provider_guard as G
from studio import provider_request_stage as PS, role_output as RO

ROOT = Path(__file__).resolve().parents[1]
WORKER = 'studio/provider_preflight_stage.py'
KIND = MODE = 'provider-preflight'
GATE = 'provider-preflight-stage'
RULES = VERSION = GATE+'-1'
ISSUE = 'provider-preflight-input'
ISSUE_RULES = ISSUE+'-1'
KINDS = (PS.KIND,*PA.KINDS)
need = PA.need


def applies(key):
    return isinstance(key,str) and (key in ('art-preflight','environment-preflight','scene-design-preflight')
                                    or key.startswith(('design-preflight@','component-preflight@')))


def request_role(key):
    need(applies(key),'unknown provider preflight role')
    role = key.replace('-preflight','-provider-request',1)
    PS.profile(role)
    return role


def declaration(output_id,request_role):
    PS.profile(request_role)
    need(type(output_id) is str and re.fullmatch(r'provider-preflight-[0-9a-f]{24}',output_id),
         'expected automatic preflight identity')
    return dict(id=output_id,kind=KIND,path=RO.scoped(output_id,KIND+'.json'),request_role=request_role)


def dg_declaration(mode,sid,params):
    need(mode==MODE and type(params) is dict and set(params)=={'output_id','request_role'}
         and sid==params['output_id'],'exact preflight output and request role required')
    return WORKER,PS.profile(params['request_role']).department,[declaration(**params)]


def proposal(request_stage,attestation_stages):
    PS.validate_stage(request_stage)
    q, = request_stage['makes']
    sid = KIND+'-'+G.digest([q['role'],request_stage['id'],q['id']])[:24]
    need(len(attestation_stages)==3,'all three current observations required')
    for st,kind in zip(attestation_stages,PA.KINDS):
        PA.validate_stage(st)
        o, = st['makes']
        need(st['needs']==[request_stage['id']] and st['inputs']==[q['id']]
             and o['kind']==kind and o['request_role']==q['role'],'mixed request or observation role')
    stages = [request_stage,*attestation_stages]
    return dict(id=sid,mode=MODE,needs=[s['id'] for s in stages],
                inputs=[s['makes'][0]['id'] for s in stages],
                params=dict(output_id=sid,request_role=q['role']))


def validate_stage(st):
    makes = st.get('makes')
    need(type(makes) is list and len(makes)==1 and type(makes[0]) is dict,
         'one signed provider preflight required')
    o, = makes
    need(set(st)<={'id','department','run','cwd','diagnostic','needs','inputs','guard_inputs','makes','retries'}
         and o==declaration(st.get('id'),o.get('request_role'))
         and st.get('department')==PS.profile(o['request_role']).department
         and st.get('run')==['{py}',WORKER,MODE] and st.get('cwd','.')=='.' and st.get('diagnostic',False) is False
         and st.get('guard_inputs',[])==[] and all(type(v) is list and all(type(i) is str and i for i in v)
             and len(v)==len(set(v))==len(KINDS) and st['id'] not in v for v in (st.get('needs'),st.get('inputs'))),
         'exact ordinary preflight stage with four selected inputs required')
    return MODE


def _parents(st,stages,chosen):
    validate_stage(st)
    stages = list(stages.values() if isinstance(stages,dict) else stages)
    by = {s['id']:s for s in stages}
    need(len(stages)==len(by) and by.get(st['id'],st)==st and list(chosen)==st['inputs']
         and all(i in by for i in st['needs']),'wrong preflight stage or selection')
    req,*obs = [by[i] for i in st['needs']]
    q = proposal(req,obs)
    need(all(st[k]==q[k] for k in ('id','needs','inputs'))
         and st['makes']==[declaration(**q['params'])],'different preflight request, actor or inputs')
    for s in obs:
        PA._parent(s,stages,s['inputs'])
    need(not any(s['id']!=st['id'] and st['inputs'][0] in s.get('inputs',())
                 and any(o['kind']==KIND for o in s.get('makes',()))
                 for s in stages),'duplicate request preflight')
    return req


def validate_inputs(st,stages,chosen,home):
    req = _parents(st,stages,chosen)
    PS.validate_inputs(req,stages,req['inputs'],home)
    return True


def _batch(key,req,bound,by):
    role = request_role(key)
    rule = req[key]
    names = []
    for kind in PA.KINDS:
        name, = [k for k in rule.any_direct if req[k].kinds==((kind,1),)]
        names.append(name)
    need(rule.many and rule.per_request==(role,) and rule.workers==(WORKER,) and rule.kinds==((KIND,1),)
         and rule.department==PS.profile(role).department and set(rule.any_direct)=={role,*names}
         and bound[role],'wrong preflight role contract')
    batch = []
    for sid in bound[role]:
        need(by[sid]['makes'][0]['role']==role,'foreign request binding')
        observations = []
        for k in names:
            need(role in PA.request_roles(k,req),'foreign observation family')
            st, = [by[i] for i in bound[k] if by[i].get('needs')==[sid]]
            observations.append(st)
        batch.append(proposal(by[sid],observations))
    need(len({q['id'] for q in batch})==len(batch),'repeated request')
    return batch


def faults(req,bound,graph,home):
    by = graph[0]
    used = set()
    for key in sorted(k for k in req.keys() & bound.keys() if applies(k)):
        try:
            batch = _batch(key,req,bound,by)
            need(bound[key]==[q['id'] for q in batch],'preflight roster differs')
            for q in batch:
                sid = q['id']
                need(sid not in used and validate_inputs(by[sid],by,graph[4][sid],home),
                     'unverified provider preflight binding')
                used.add(sid)
        except (ValueError,AttributeError,KeyError,IndexError,TypeError):
            yield key,'missing or substituted preflight for '+key
    for sid,st in by.items():
        if sid not in used and (st.get('kind')==KIND or any(o['kind']==KIND for o in st.get('makes',()))):
            yield KIND,'unbound provider preflight '+sid


def enrich_item(item,project,scope,req,graph,home,manifest):
    from studio import department_graph as DG, run as RUN
    batch = _batch(item['role'],req,scope['bindings'],graph[0])
    doc = DG.extend(project,batch,home,render_mode=scope.get('render_mode'))['project']
    added = doc['stages'][len(project['stages']):]
    need([s['id'] for s in added]==[q['id'] for q in batch] and all(
         RUN.coordinator_mode(s)==MODE and not RUN.media_stage(s) for s in added),'wrong preflight declarations')
    if manifest is not None:
        for st in added:
            try:
                _issued(manifest,project,st)
            except (Exception,SystemExit) as exc:
                raise ValueError('Current signed live preflight required') from exc
    item.update(status='DECLARATION_SET_READY_NOT_APPROVED',proposals=batch,
                binding_stage_ids=[q['id'] for q in batch],
                detail='Current reviewed observations and separate signed live preflight required.')
    del item['blocker']


def _terms(body,output_id,pre,facts,refs,observed_ns,now_ns):
    """Exact late terms for both PRI and detached-quote requests."""
    q = pre['request']
    scope = q['scope']
    G.shape(body,PDR.FIELDS[KIND],KIND)
    G.document(body,KIND+'-1',pre['project'],now_ns)
    G.bounded_window(body,now_ns,q['timeout_ms'])
    G.bounded_window(pre,now_ns,q['timeout_ms'])
    fixed = set('format id version project issued_ns expires_ns scope_sha256 provider evidence_refs'.split())
    need(pre['issued_ns']<=observed_ns<=body['issued_ns']<=now_ns
         and now_ns-observed_ns<=G.MAX_AGE_NS and body['id']==output_id
         and body['scope_sha256']==G.digest(scope) and body['provider']==scope['provider']
         and body['project']==scope['project'] and body['quota_unit']==pre['quota_unit']
         and G.integer(body['max_charge_micro']) and body['max_charge_micro']==q['quote_micro']
         and set(body)-fixed==set(facts) and all(G.canon(body[k])==G.canon(v) for k,v in facts.items()),
         'preflight differs from current observations, exact quote, clock or scope')
    indexed = G.refs(refs,'approved observations')
    need(len(indexed)==3 and {r['kind'] for r in refs}==set(PA.KINDS)
         and all(not r['draft'] for r in refs)
         and G.same_refs(body['evidence_refs'],indexed,'live preflight')==indexed,
         'exact three approved observation references required')


def _observed(m,project,st):
    """Read the current observations only after their producer replay and reviews."""
    from studio import provider_quote_input as Q
    from finish import production_cels as CEL
    _parents(st,project['stages'],st['inputs'])
    rid,*ids = st['inputs']
    records = m.d['artifacts']
    pre = PS.verified(m,project,rid)
    docs = [PA.verified(m,project,i) for i in ids]
    facts = PA._observations(CEL.pin(records[rid]),docs,time.time_ns(),pre['request']['timeout_ms'])
    obs = m.verdict(rid,PA.ISSUE)
    reviews = [m.verdict(i,k+'-review') for i,k in zip(ids,PA.KINDS)]
    need(all(d['issuance_sha256']==G.digest(obs) and d['request_role']==st['makes'][0]['request_role']
             for d in docs),'superseded observation issuance')
    refs = [Q.AD.ref(records[i]) for i in ids]
    return pre,facts,refs,obs,reviews


def unsigned(m,project,st,*,version,issued_ns,expires_ns):
    """Body for separate review. All times and version come from the reviewer."""
    pre,facts,refs,obs,reviews = _observed(m,project,st)
    scope = pre['request']['scope']
    body = dict(format=KIND+'-1',id=st['id'],version=version,project=pre['project'],
                issued_ns=issued_ns,expires_ns=expires_ns,scope_sha256=G.digest(scope),
                provider=scope['provider'],evidence_refs=refs,**facts)
    _terms(body,st['id'],pre,facts,refs,obs['evidence'][0]['input']['issued_ns'],time.time_ns())
    return body


def _independent(doc,source,prior,obs,reviews):
    from studio import provider_quote_input as Q, provider_spending_envelope as E
    identity = Q._identity(doc)
    for other in (source,prior,obs):
        PA._distinct(identity,other)
    need(len(reviews)==len(PA.KINDS) and all(PA._signed_time(v)<=E._stamp(doc['body']['issued_ns'])
                                            for v in reviews),'preflight predates an independent review')


def _review(m,project,st,doc):
    """Independently verify the supplied guard document, never sign it here."""
    from studio import art_terminal_verifier as ATV, provider_quote_input as Q, provider_spending_envelope as E
    pre,facts,refs,obs,reviews = _observed(m,project,st)
    source = m.d['source']
    prior = Q.prior(m,pre['id'])
    packet = Q.packet_for(m,pre)
    now = time.time_ns()
    observation = obs['evidence'][0]['input']
    windows = [observation,pre]
    if packet is None:
        # Signed PRI has no detached budget packet. Its exact budget and
        # ledger still have to match at the locked reservation boundary.
        body = G.verify_doc(doc,KIND,m.trust,'reviewer',m.ledger())
    else:
        budget,body = E._detached(m,source,packet['budget'],doc)
        E._quote(pre,budget,body,now)
        Q._match(packet['preflight'],doc,prior,obs,now)
        windows.extend([packet['preflight']['body'],budget])
    _terms(body,st['id'],pre,facts,refs,observation['issued_ns'],now)
    _independent(doc,source,prior,obs,reviews)
    need(ATV.read(m.trust/'roles.json').get(doc['signer'])=='reviewer'
         and len(G.canon(doc))<=PDR.R.MAX_BILLING_BYTES,'missing independent current review')
    expires = min(w['expires_ns'] for w in [*windows,body])-pre['request']['timeout_ms']*10**6
    oldest = observation if packet is None else packet['preflight']['body']
    row = dict(rule='PPI-01',verdict='PASS',observed=ISSUE_RULES,preflight=doc,
               reviews_sha256=G.digest(reviews))
    return row,min(expires,oldest['issued_ns']+G.MAX_AGE_NS)


def evidence(m,project,st,doc):
    row,until = _review(m,project,st,doc)
    need(time.time_ns()<=until,'expired preflight evidence')
    return [row]


def conditional_item(m,project,st,doc):
    """Group the separate input decision on the request, never on its descendant."""
    from finish import production_cels as CEL
    return dict(artifact=CEL.pin(m.d['artifacts'][st['inputs'][0]]),gate=ISSUE,
                rule_version=ISSUE_RULES,request_sha256=G.digest(evidence(m,project,st,doc)[0]))


def _issued(m,project,st):
    from studio import art_terminal_verifier as ATV, provider_spending_envelope as E
    rid = st['inputs'][0]
    v = ATV.signed(m,m.d['artifacts'][rid],ISSUE,ISSUE_RULES,'reviewer')
    need(v==m.verdict(rid,ISSUE) and type(v['evidence']) is list and len(v['evidence'])==1,
         'one current preflight decision required')
    doc = v['evidence'][0]['preflight']
    row,until = _review(m,project,st,doc)
    need(time.time_ns()<=until and G.canon([row])==G.canon(v['evidence']) and v['event']!=doc['event']
         and (v['by'],v['key_id'])==(doc['signer'],doc['key_id'])
         and E._stamp(doc['body']['issued_ns'])<=PA._signed_time(v)<=E._stamp(time.time_ns()),
         'changed reviewer, superseded observations or stale preflight decision')
    return doc,until


def _policy():
    from studio import gateset as GS, policy as PL
    p = PL.POLICY
    need(KIND in p['internal'] and KIND not in p['raw'] and KIND not in p['given']
         and p['human'].get(ISSUE)=='reviewer' and p['gates'][KIND]['document']==PDR.RULES
         and p['gates'][KIND][GATE]==RULES and GS.routed(KIND,'document')[0] is PDR.docs
         and GS.routed(KIND,GATE)[0] is gate,'mandatory signed guard and current preflight checks required')


def _snapshot(m,root,project,selected,guards,o,*,published):
    from studio import character_code_guards as CG, lineage as LN, manifest as M, signer as SG
    from finish import production_cels as CEL
    need(type(m) is M.Manifest and m.trust==SG.PINNED.resolve() and not m._held and Path(root)==ROOT
         and m.path==m.root/'manifest.json'==m.path.resolve() and m.path.is_file()
         and m.path.stat().st_nlink==1 and m.project==m.d['project']==project['name'],
         'current ordinary manifest with pinned production trust required')
    stamp = SG.stamp(m.trust)
    need(M.Manifest(m.path,m.project,trust=SG.PINNED).d==m.d and m.source_ok(),
         'current signed original source required')
    i = o['id']
    need(o==RO.declared_output(project,i,KIND),'foreign preflight output')
    st, = [s for s in project['stages'] if o in s.get('makes',())]
    _parents(st,project['stages'],selected)
    _policy()
    worker = CG._worker(st)
    edge = {i:(KIND,worker,selected,set(),{})}
    scan,pins,required = CG._scripts(edge,{})
    need(guards and len(guards)==len(set(guards)) and set(guards)==required[worker],
         'missing or foreign preflight implementation guards')
    CG._match(m.d['artifacts'],m.root,edge if published else {},pins,required)
    CEL.approved(None,m,[*selected,*guards])
    doc,until = _issued(m,project,st)
    if published:
        a = m.d['artifacts'][i]
        parts = Path(a['path']).parts
        f = m.file(i)
        receipt = m.root.joinpath(*parts[:3],LN.RECEIPT)
        raw = G.canon(doc)
        need(parts[:2]==('.store',st['id']) and parts[3:]==Path(o['path']).parts
             and parts[2].startswith(LN.key_of(st,a)+'-')
             and all(p==p.resolve() and p.is_file() and p.stat().st_nlink==1 for p in (f,receipt))
             and f.stat().st_size==len(raw) and f.read_bytes()==raw
             and G.sha(raw)==a['sha256'] and LN.proven(m,i,st),'missing, changed or stale preflight receipt')
    scan.verify()
    need(stamp==SG.stamp(m.trust) and m.source_ok() and M.Manifest(m.path,m.project,trust=SG.PINNED).d==m.d,
         'source, manifest or trust changed during preflight replay')
    need(time.time_ns()<=until,'expired observation or guard window during preflight replay')
    return doc


def _readback(m,project,i):
    from finish import production_cels as CEL
    a = m.d['artifacts'][i]
    o = RO.declared_output(project,i,KIND)
    return _snapshot(m,ROOT,project,CEL.selected(a),CEL.guarded(a),o,published=True)


def verified(m,project,i):
    """Require both PDR-02 and the current request-specific preflight replay."""
    from studio import gateset as GS
    from finish import production_cels as CEL
    doc = _readback(m,project,i)
    CEL.approved(None,m,[i])
    a = m.d['artifacts'][i]
    for name,rv,rule,checker in (('document',PDR.RULES,'PDR-02','studio/provider_doc_record.py'),
                                  (GATE,RULES,'PPF-01',WORKER)):
        row, = GS.witness_rows(m,i,a['version'],a['fp'],name,rv) or []
        ev = row['evidence']
        units = sorted([i,*CEL.selected(a)]) if name=='document' else [i]
        need(row['rule']==rule and row['rule_version']==rv and row['verdict']=='PASS' and row['entity']==i
             and row['units']==units and not row.get('missing') and not row.get('missing_units')
             and not row.get('legacy') and ev['kind']=='measured' and type(ev['version']) is int
             and ev['checker']==checker and ev['checker_version']==rv and G.hash_ok(ev['checker_sha256'])
             and all(ev[k]==a[v] for k,v in (('artifact','id'),('version','version'),
                                             ('fingerprint','fp'),('sha256','sha256'))),
             'current signed preflight and document witnesses required')
    return doc


def check_preflight(m,project,request_id,raw):
    """Bind the locked guard to the current published document byte for byte."""
    st, = [s for s in project['stages'] if request_id in s.get('inputs',())
           and any(o['kind']==KIND for o in s.get('makes',()))]
    need(st['inputs'][0]==request_id and type(raw) is bytes
         and raw==G.canon(verified(m,project,st['makes'][0]['id'])),
         'reservation preflight differs from current signed document')
    return st['makes'][0]['id']


def _receipt(o,h,inputs,guards):
    return dict(format=RULES,mode=MODE,output=dict(o,sha256=h),selected=list(inputs),
                guards=sorted(guards,key=lambda x:x['id']),provider_authorized=False,production_release=False)


def receipt_matches(st,proof,files,inputs,guards):
    """Lineage stores pins by ID. The worker must keep the exact declared order."""
    try:
        validate_stage(st)
        o, = st['makes']
        h = files[o['path']]['sha256']
        pins = inputs+guards
        by = {x['id']:x for x in inputs}
        ordered = [by[i] for i in st['inputs']]
        return (set(files)=={o['path']} and G.hash_ok(h) and len(ordered)==len(inputs)
                and tuple(x['kind'] for x in ordered)==KINDS and 'src:'+WORKER in {x['id'] for x in guards}
                and len({x['id'] for x in pins})==len(pins)
                and all(x['kind']=='code' and x['id'].startswith('src:') for x in guards)
                and all(set(x)==set(PA.PIN) and G.integer(x['version'],1)
                        and G.hash_ok(x['fp']) and G.hash_ok(x['sha256']) for x in pins)
                and G.canon(proof)==G.canon(_receipt(o,h,ordered,guards)))
    except (AttributeError,KeyError,TypeError,ValueError,IndexError):
        return False


def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode==MODE and Path(root)==ROOT and type(code_only) is bool and type(declared) is dict
         and declared==declaration(declared.get('id'),declared.get('request_role')),
         'wrong preflight declaration')
    if code_only:
        need(output is None,'preview cannot publish a preflight')
        return dict(mode=MODE,authority='CODE_ONLY_NO_PREFLIGHT',provider_authorized=False,
                    production_release=False)
    from finish import production_cel_worker as CW, production_cels as CEL
    from motion import worker as W
    tmp = CW.attempt_folder(m,output)
    def replay():
        return G.canon(_snapshot(m,root,project,selected,guards,declared,published=False))
    raw = replay()
    W.atomic_output(tmp,{declared['path']:raw})
    f = tmp/declared['path']
    try:
        need(f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw)
             and f.read_bytes()==raw==replay(),'changed signed inputs during preflight staging')
    except (Exception,SystemExit):
        if f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw) and f.read_bytes()==raw:
            f.unlink()
        raise
    a = m.d['artifacts']
    return _receipt(declared,G.sha(raw),[CEL.pin(a[i]) for i in selected],[CEL.pin(a[i]) for i in guards])


def gate(c):
    a = c.m.d['artifacts'].get(c.id,{})
    try:
        need(Path(c.root)==ROOT and c.m.file(c.id)==Path(c.file),'foreign preflight replay scope')
        from studio import provider_request_stage as PS
        with PS._published_check(c.m,c.project):
            _readback(c.m,c.project,c.id)
        verdict,why = 'PASS','Current exact signed preflight, observations, source and guard terms agree.'
    except (Exception,SystemExit):
        verdict,why = 'FAIL','Missing or changed preflight, observation, signature, scope or receipt.'
    return [dict(rule='PPF-01',verdict=verdict,entity=c.id,unit='artifact',shot='all',frames=None,
                 units=[c.id] if verdict=='PASS' else [],missing_units=[] if verdict=='PASS' else [c.id],
                 observed=why,expected='Exact independently signed current request and provider observations',
                 evidence=dict(kind='measured',source='Signed provider preflight replay',checker=WORKER,
                               checker_version=RULES,artifact=c.id,version=a.get('version'),
                               fingerprint=a.get('fp'),sha256=a.get('sha256')))]


REGISTRY = [dict(id='PPF-01',family=GATE,department='studio',severity='blocking',
                 purpose='Confirm the current signed provider preflight against independent observations',
                 applies_to=['studio'],checker=WORKER+':gate',inputs=[*KINDS,KIND],unit='artifact',
                 tolerance='exact',tolerance_source='approved provider request and current guard terms',
                 controls=[],no_control_reason='An actual independently signed live preflight requires current evidence.',
                 faults=['provider_preflight_stage:test_reject_wrong_request','provider_preflight_stage:test_reject_terms',
                         'provider_preflight_stage:test_reject_receipt','provider_preflight_stage:test_reject_unsigned'])]
