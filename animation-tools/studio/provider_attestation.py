"""One independently issued provider observation per typed stage.

An enrolled observer supplies a single signed set of three readings on the
registered request. No account queries, signing, reservations or launches.
The existing reviewer checks and signed preflight remain mandatory.
"""
from datetime import datetime
from pathlib import Path
import re
import time

from studio import provider_doc_record as PDR, provider_guard as G, role_output as RO

ROOT = Path(__file__).resolve().parents[1]
WORKER = 'studio/provider_attestation.py'
MODE = GATE = 'provider-attestation'
RULES = VERSION = MODE+'-1'
ISSUE = MODE+'-input'
ISSUE_RULES = ISSUE+'-1'
KINDS = PDR.EVIDENCE[:3]
AUTH,BILLING,QUOTA = KINDS
PIN = ('id','kind','version','fp','sha256')
FIELDS = ('format project source_event source_scope_sha256 request_role request scope_sha256 '
          'attempt_id provider issued_ns expires_ns observations')


LANES = {'scene-design-tool-':'scene-design-provider-request','design-tool-':'design-provider-request', 'component-tool-':'component-provider-request',
         'art-':'art-provider-request','environment-':'environment-provider-request'}
ROLE_KEYS = {prefix+k:lane for prefix,lane in LANES.items() for k in KINDS}


def request_roles(key,req):
    """For a shared family, one distinct observation per request, across all actors."""
    family = ROLE_KEYS[key]
    return tuple(sorted(k for k,v in req.items()
                        if k.partition('@')[0]==family and v.kinds==(('provider-request',1),)))


def check_preflight(m,project,raw,expected):
    """Recheck issued observations against exact, independently verified terms at reservation."""
    body=raw['body']
    records=m.d['artifacts']
    matches=[i for i,a in records.items() if a['kind']=='provider-request' and a['sha256']==expected]
    need(len(matches)==1,'current approved request record required')
    request_id,=matches
    ids=[ref['id'] for ref in body['evidence_refs']]
    facts=verified_observations(m,project,request_id,ids)
    need(all(k in body and G.canon(body[k])==G.canon(v) for k,v in facts.items()),
         'independent preflight and current provider facts differ')
    return request_id


def need(ok,why):
    if not ok:
        raise ValueError(why)


def _department(role):
    from studio import provider_request_stage as PS
    return PS.profile(role).department


def declaration(output_id,request_role,kind):
    need(kind in KINDS and isinstance(output_id,str)
         and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}',output_id),
         'one known provider attestation and plain output ID required')
    _department(request_role)
    return dict(id=output_id,kind=kind,path=RO.scoped(output_id,kind+'.json'),request_role=request_role)


def dg_declaration(mode,sid,params):
    need(mode==MODE and type(params) is dict and set(params)=={'output_id','request_role','kind'},
         'exact provider attestation parameters required')
    o = declaration(**params)
    return WORKER,_department(o['request_role']),[o]


def proposal(request_stage,kind):
    """An unsigned declaration. No runtime facts are accepted in parameters."""
    from studio import provider_request_stage as PS
    PS.validate_stage(request_stage)
    q, = request_stage['makes']
    need(kind in KINDS,'unsupported provider observation')
    sid = kind+'-'+G.digest([q['role'],request_stage['id'],q['id']])[:24]
    return dict(id=sid,mode=MODE,needs=[request_stage['id']],inputs=[q['id']],
                params=dict(output_id=sid,request_role=q['role'],kind=kind))


def validate_stage(st):
    makes = st.get('makes')
    need(type(makes) is list and len(makes)==1 and type(makes[0]) is dict,
         'one attestation output per request and kind')
    o, = makes
    need(set(st)<={'id','department','run','cwd','diagnostic','needs','inputs','guard_inputs','makes','retries'}
         and o==declaration(o.get('id'),o.get('request_role'),o.get('kind'))
         and st.get('department')==_department(o['request_role'])
         and st.get('run')==['{py}',WORKER,MODE] and 'files' not in st
         and st.get('diagnostic',False) is False
         and st.get('cwd','.')=='.' and st.get('guard_inputs',[])==[]
         and isinstance(st.get('id'),str) and re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._ -]{0,63}',st['id'])
         and all(type(st.get(k)) is list and len(st[k])==1 and isinstance(st[k][0],str)
                 and st[k][0] for k in ('inputs','needs'))
         and st['id']!=st['needs'][0] and o['id']!=st['inputs'][0],
         'exact provider attestation stage and selected request required')
    return MODE


def _parent(st,stages,chosen):
    from studio import provider_request_stage as PS
    validate_stage(st)
    stages = list(stages.values() if isinstance(stages,dict) else stages)
    need(list(chosen)==st['inputs'] and len(stages)==len({s['id'] for s in stages})
         and all(s==st for s in stages if s['id']==st['id']),'wrong selected provider request or declaration')
    i, = st['inputs']
    o, = st['makes']
    parent, = [s for s in stages if s['id']==st['needs'][0]]
    PS.validate_stage(parent)
    q = RO.declared_output(dict(stages=stages),i,PS.KIND)
    need(parent['makes']==[q] and q['role']==o['request_role']
         and parent['department']==st['department'],'foreign request actor, family or producer')
    need(not any(s['id']!=st['id'] and i in s.get('inputs',()) and
                 any(x['kind']==o['kind'] for x in s.get('makes',())) for s in stages),
         'duplicate provider attestation for one request')
    return parent


def validate_inputs(st,stages,chosen,home):
    from studio import provider_request_stage as PS
    parent = _parent(st,stages,chosen)
    PS.validate_inputs(parent,stages,parent['inputs'],home)
    return True


def _check(body,request_pin,role,pre,source,now_ns):
    """Shape and exact scope only. The caller must independently verify the signature."""
    G.shape(body,FIELDS,'independently issued account observations')
    q = pre['request']
    scope = q['scope']
    need(G.integer(now_ns) and body['format']==ISSUE_RULES and body['project']==scope['project']
         and body['source_event']==source['event']==pre['source_event']
         and body['source_scope_sha256']==G.digest(source['scope'])==pre['source_scope_sha256']
         and body['request_role']==role and G.canon(body['request'])==G.canon(request_pin)
         and request_pin['sha256']==G.digest(q) and request_pin['kind']=='provider-request'
         and body['scope_sha256']==G.digest(scope) and body['attempt_id']==q['attempt_id']
         and body['provider']==scope['provider'] and body['provider'] in G.PROVIDERS,
         'attestation belongs to a different request, actor, attempt or source')
    issued = body['issued_ns']
    need(G.integer(issued) and G.integer(body['expires_ns']) and pre['issued_ns']<=issued<=now_ns
         and now_ns-issued<=G.MAX_AGE_NS and now_ns<body['expires_ns'],
         'stale, expired or future provider observation')
    G.bounded_window(pre,now_ns,q['timeout_ms'])
    G.bounded_window(body,now_ns,q['timeout_ms'])
    facts = body['observations']
    need(type(facts) is dict and set(facts)==set(KINDS),'complete independent observation set required')
    a,b,u = (facts[k] for k in KINDS)
    G.shape(a,'auth evidence_sha256','authentication observation')
    G.shape(b,'billing overage_disabled credits_disabled max_charge_micro evidence_sha256','billing observation')
    G.shape(u,'availability quota_unit remaining_units remaining_credits evidence_sha256','quota observation')
    need(all(G.hash_ok(row['evidence_sha256']) for row in facts.values())
         and b['overage_disabled'] is True and type(b['credits_disabled']) is bool
         and G.integer(b['max_charge_micro']) and b['max_charge_micro']<=q['quote_micro']
         and u['availability']=='available' and u['quota_unit']==pre['quota_unit']
         and G.integer(u['remaining_units']) and u['remaining_units']>=q['quota_units']
         and G.integer(u['remaining_credits']) and u['remaining_credits']>=q['credit_units']
         and (not b['credits_disabled'] or u['remaining_credits']==q['credit_units']==0),
         'unknown, unavailable, over-limit or unmeasured provider terms')
    if scope['provider']=='gemini-api':
        need(a['auth']=='verified-approved-broker' and b['billing']=='broker-exact-charge-cap',
             'independent broker authentication and exact charge cap required')
    else:
        need(a['auth']=='verified-subscription' and b['billing']=='subscription-no-additional-charge'
             and b['credits_disabled'] and b['max_charge_micro']==q['quote_micro']==0,
             'subscription authentication and measured no-additional-charge terms required')


def conditional_item(body,request_pin,role,pre,source,now_ns):
    """Unsigned item for independent_reviewer.groups on this request only."""
    _check(body,request_pin,role,pre,source,now_ns)
    return dict(artifact=dict(request_pin),gate=ISSUE,rule_version=ISSUE_RULES,request_sha256=G.digest(body))


def _signed_time(v):
    stamp = v.get('time')
    fmt = '%Y-%m-%dT%H:%M:%SZ'
    need(type(stamp) is str and datetime.strptime(stamp,fmt).strftime(fmt)==stamp
         and G.ident(v.get('event')),'invalid observation timestamp or event')
    return stamp


def _distinct(a,b):
    from studio.reader_attestation import principal_identity
    x,y=principal_identity(a.get('by','')),principal_identity(b.get('by',''))
    need(x and y and x!=y,'distinct provider observation principals required')
    need(all(isinstance(a.get(k),str) and a[k] and isinstance(b.get(k),str)
             and b[k] and a[k]!=b[k] for k in ('by','key_id','event')),
         'independent principals, keys and signed events required')


def _issued(m,request,role,pre):
    from studio import art_terminal_verifier as ATV
    from finish import production_cels as CEL
    v = ATV.signed(m,request,ISSUE,ISSUE_RULES,'reviewer')
    need(v==m.verdict(request['id'],ISSUE) and type(v['evidence']) is list
         and len(v['evidence'])==1,'current signed observation required')
    source = m.d['source']
    _distinct(v,source)
    row, = v['evidence']
    G.shape(row,'rule verdict observed input','independent observation issuance')
    need(row['rule']=='PAI-01' and row['verdict']=='PASS' and row['observed']==ISSUE_RULES,
         'exact independent provider observations required')
    body = row['input']
    now = time.time_ns()
    _check(body,CEL.pin(request),role,pre,source,now)
    from studio import provider_quote_input as Q
    prior = Q.prior(m,pre['job_set']['id'])
    need(_signed_time(prior)<=G.iso(body['issued_ns'])[:19]+'Z'<=_signed_time(v)<=G.iso(now)[:19]+'Z',
         'out-of-window observation signature')
    return body,v


def _record(o,body,v):
    return dict(format=RULES,kind=o['kind'],request_role=o['request_role'],
                request=body['request'],scope_sha256=body['scope_sha256'],attempt_id=body['attempt_id'],
                provider=body['provider'],source_event=body['source_event'],
                source_scope_sha256=body['source_scope_sha256'],issued_ns=body['issued_ns'],
                expires_ns=body['expires_ns'],observation=body['observations'][o['kind']],
                issuance_event=v['event'],issuance_sha256=G.digest(v),
                provider_authorized=False,production_release=False)


def _policy(kind):
    from studio import policy as PL, gateset as GS
    policy = PL.POLICY
    review = kind+'-review'
    gates = policy['gates'][kind]
    need(kind in policy['internal'] and kind not in policy['raw'] and kind not in policy['given']
         and policy['human'].get(ISSUE)==policy['human'].get(review)=='reviewer'
         and gates[review]==review+'-1' and gates[GATE]==RULES and gates['source-record']==PDR.RULES
         and GS.routed(kind,GATE)[0] is gate and GS.routed(kind,'source-record')[0] is PDR.source,
         'mandatory provider issuance, replay or review gate missing')


def _published(m,st,o,raw,issue,reviewed):
    from studio import art_terminal_verifier as ATV, lineage as LN
    i = o['id']
    a = m.d['artifacts'][i]
    parts = Path(a['path']).parts
    path = m.file(i)
    receipt = m.root.joinpath(*parts[:3],LN.RECEIPT)
    need(parts[:2]==('.store',st['id']) and parts[3:]==Path(o['path']).parts
         and parts[2].startswith(LN.key_of(st,a)+'-')
         and all(p==p.resolve() and p.is_file() and p.stat().st_nlink==1 for p in (path,receipt))
         and path.stat().st_size==len(raw) and path.read_bytes()==raw and G.sha(raw)==a['sha256']
         and LN.proven(m,i,st),'missing or stale immutable attestation receipt')
    # An initial machine check may precede review. Consumption always
    # requires it, and the issuer cannot review its own observation.
    review = o['kind']+'-review'
    latest = m.verdict(i,review)
    if reviewed or latest is not None:
        v = ATV.signed(m,a,review,review+'-1','reviewer')
        need(v==latest and issue['time']<=_signed_time(v)<=G.iso(time.time_ns())[:19]+'Z',
             'missing or superseded attestation review')
        _distinct(v,issue)
        _distinct(v,m.d['source'])


def _snapshot(m,root,project,selected,guards,o,*,published,reviewed=False):
    from studio import character_code_guards as CG, manifest as M, signer as SG
    from studio import provider_request_stage as PS
    from finish import production_cels as CEL
    need(type(m) is M.Manifest and m.trust==SG.PINNED.resolve() and Path(root)==ROOT
         and m.path==m.root/'manifest.json'==m.path.resolve() and m.path.is_file()
         and m.path.stat().st_nlink==1 and not m._held
         and m.project==project['name']==m.d['project'],'current ordinary manifest required')
    stamp = SG.stamp(m.trust)
    need(M.Manifest(m.path,m.project,trust=SG.PINNED).d==m.d and m.source_ok(),
         'original current signed source permission required')
    i = o['id']
    need(RO.declared_output(project,i,o['kind'])==o,'wrong provider observation output')
    st, = [s for s in project['stages'] if o in s.get('makes',())]
    _parent(st,project['stages'],selected)
    _policy(o['kind'])
    # PS replays the exact declared request, selected tool and job roster,
    # authorization, pre-request, source-record witness and durable position.
    rid, = st['inputs']
    pre = PS.verified(m,project,rid)
    request = m.d['artifacts'][rid]
    body,v = _issued(m,request,o['request_role'],pre)
    # Replay this stage's own implementation only. The request coordinator
    # separately checks the complete producer and its implementation guards.
    worker = CG._worker(st)
    edges = {i:(o['kind'],worker,[rid],set(),{})}
    scan,pins,required = CG._scripts(edges,{})
    need(guards and len(guards)==len(set(guards)) and set(guards)==required[worker],
         'missing or foreign provider attestation code guards')
    CG._match(m.d['artifacts'],m.root,edges if published else {},pins,required)
    doc = _record(o,body,v)
    if published:
        _published(m,st,o,G.canon(doc),v,reviewed)
    CEL.approved(None,m,[rid,*guards]+([i] if reviewed else []))
    scan.verify()
    need(SG.stamp(m.trust)==stamp and m.source_ok() and M.Manifest(m.path,m.project,trust=SG.PINNED).d==m.d,
         'manifest or trust changed during provider evidence replay')
    _check(body,CEL.pin(request),o['request_role'],pre,m.d['source'],time.time_ns())
    return doc


def _readback(m,project,i,*,reviewed):
    from finish import production_cels as CEL
    a = m.d['artifacts'][i]
    o = RO.declared_output(project,i,a['kind'])
    return _snapshot(m,ROOT,project,CEL.selected(a),CEL.guarded(a),o,published=True,reviewed=reviewed)


def verified(m,project,attestation_id):
    """Preflight must call this on each of its three directly selected records."""
    from studio import gateset as GS, provider_tool_validation as V
    i = attestation_id
    doc = _readback(m,project,i,reviewed=True)
    a = m.d['artifacts'][i]
    V._witness(a,GS.witness_rows(m,i,a['version'],a['fp'],'source-record',PDR.RULES))
    row, = GS.witness_rows(m,i,a['version'],a['fp'],GATE,RULES) or []
    need(row['rule']=='PAT-01' and row['verdict']=='PASS' and row['units']==[i]
         and not row.get('missing_units') and row['evidence']['kind']=='measured',
         'missing current provider observation witness')
    return doc


def _observations(request,docs,now_ns,timeout_ms):
    """Combine only the three projections returned by verified() for one event."""
    by = {d['kind']:d for d in docs}
    need(len(docs)==len(KINDS) and set(by)==set(KINDS),'exactly one observation for each provider check')
    a = by[AUTH]
    common = ('request_role','scope_sha256','attempt_id','provider','source_event','source_scope_sha256',
              'issued_ns','expires_ns','issuance_event','issuance_sha256')
    need(all(G.canon(d['request'])==G.canon(request)
             and all(G.canon(d[k])==G.canon(a[k]) for k in common) for d in docs)
         and 0<=now_ns-a['issued_ns']<=G.MAX_AGE_NS,'mixed or stale provider observation set')
    G.bounded_window(a,now_ns,timeout_ms)
    return {k:v for kind in KINDS for k,v in by[kind]['observation'].items() if k!='evidence_sha256'}


def verified_observations(m,project,request_id,ids):
    """Facts only. Preflight also needs a separate signature, budget and live guard."""
    from finish import production_cels as CEL
    from studio import provider_request_stage as PS
    need(type(ids) in (list,tuple) and len(ids)==len(set(ids))==len(KINDS),
         'three separate selected provider observation IDs required')
    docs = [verified(m,project,i) for i in ids]
    request = CEL.pin(m.d['artifacts'][request_id])
    pre = PS.verified(m,project,request_id)
    return _observations(request,docs,time.time_ns(),pre['request']['timeout_ms'])


def _receipt(o,h,inputs,guards):
    return dict(format=RULES,mode=MODE,output=dict(o,sha256=h),selected=list(inputs),
                guards=sorted(guards,key=lambda x:x['id']),provider_authorized=False,production_release=False)


def receipt_matches(st,proof,files,inputs,guards):
    try:
        validate_stage(st)
        o, = st['makes']
        h = files[o['path']]['sha256']
        pins = inputs+guards
        return (set(files)=={o['path']} and G.hash_ok(h) and [x['id'] for x in inputs]==st['inputs']
                and inputs[0]['kind']=='provider-request' and bool(guards)
                and 'src:'+WORKER in {x['id'] for x in guards}
                and len(set(x['id'] for x in pins))==len(pins)
                and all(x['kind']=='code' and x['id'].startswith('src:') for x in guards)
                and all(set(x)==set(PIN) and G.integer(x['version'],1)
                        and G.hash_ok(x['fp']) and G.hash_ok(x['sha256']) for x in pins)
                and G.canon(proof)==G.canon(_receipt(o,h,inputs,guards)))
    except (AttributeError,KeyError,TypeError,ValueError,IndexError):
        return False


def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    """Publish a projection of a signed observation only in the ordinary runner."""
    need(mode==MODE and Path(root)==ROOT and type(code_only) is bool and type(declared) is dict
         and declared==declaration(declared.get('id'),declared.get('request_role'),declared.get('kind')),
         'wrong attestation declaration')
    if code_only:
        need(output is None,'preview cannot publish evidence')
        return dict(mode=MODE,authority='CODE_ONLY_NO_ATTESTATION',provider_authorized=False,
                    production_release=False)
    from finish import production_cel_worker as CW, production_cels as CEL
    from motion import worker as W
    tmp = CW.attempt_folder(m,output)
    raw = G.canon(_snapshot(m,root,project,selected,guards,declared,published=False))
    W.atomic_output(tmp,{declared['path']:raw})
    f = tmp/declared['path']
    try:
        need(f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw)
             and f.read_bytes()==raw==G.canon(_snapshot(m,root,project,selected,guards,declared,published=False)),
             'provider record or signed inputs changed during staging')
    except (Exception,SystemExit):
        if f==f.resolve() and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw) and f.read_bytes()==raw:
            f.unlink()
        raise
    a = m.d['artifacts']
    return _receipt(declared,G.sha(raw),[CEL.pin(a[i]) for i in selected],[CEL.pin(a[i]) for i in guards])


def gate(c):
    a = c.m.d['artifacts'].get(c.id,{})
    try:
        need(Path(c.root)==ROOT and c.m.file(c.id)==Path(c.file),'foreign provider replay scope')
        from studio import provider_request_stage as PS
        with PS._published_check(c.m,c.project):
            _readback(c.m,c.project,c.id,reviewed=False)
        verdict,why = 'PASS','Issuer, exact request, approved inputs and current observation agree.'
    except (Exception,SystemExit):
        verdict,why = 'FAIL','Missing or stale independent issuance, input scope, receipt or evidence.'
    return [dict(rule='PAT-01',verdict=verdict,entity=c.id,unit='artifact',shot='all',frames=None,
                 units=[c.id] if verdict=='PASS' else [],missing_units=[] if verdict=='PASS' else [c.id],
                 observed=why,expected='Exact signed preflight observation bound to the current request',
                 evidence=dict(kind='measured',source='Independent replay of the signed provider observation',
                               checker=WORKER,checker_version=RULES,artifact=c.id,version=a.get('version'),
                               fingerprint=a.get('fp'),sha256=a.get('sha256')))]


REGISTRY = [dict(id='PAT-01',family=MODE,department='studio',severity='blocking',
                 purpose='Replay one current independent account observation and its exact request',
                 applies_to=['studio'],checker=WORKER+':gate',inputs=['provider-request',*KINDS],unit='artifact',
                 tolerance='exact',tolerance_source='current signed observation, five-minute window and runner receipt',
                 controls=[],no_control_reason='Signed current request and independent observations require live evidence.',
                 faults=['provider_attestation:test_wrong_request','provider_attestation:test_missing_or_stale',
                         'provider_attestation:test_wrong_signer','provider_attestation:test_wrong_receipt'])]
