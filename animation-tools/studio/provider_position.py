"""Reproduce the signed budget and exact pre-reservation ledger for one request.

These records do not grant any authority. The ordinary document checks, signed
quote, original owner grant and live reservation comparison remain mandatory.
"""
from pathlib import Path
import time

from studio import provider_request_stage as PS, provider_doc_record as PDR
from studio import provider_quote_input as Q, role_output as RO

G,need,ROOT = PS.G,PS.need,PS.ROOT
WORKER = 'studio/provider_position.py'
MODE = 'provider-position'
RULES = VERSION = MODE+'-1'
BUDGET,LEDGER = PDR.DOC[0],PDR.DOC[-1]
KINDS = (BUDGET,LEDGER)


def role(key):
    """Return the one actor and family for an existing contract role."""
    name,sep,who = key.partition('@')
    for kind in KINDS:
        for lane in ('design','component','art','environment','scene-design'):
            if name==lane+'-'+kind.removeprefix('provider-') and (
                (lane in ('design','component') and sep and who) or (lane in ('art','environment','scene-design') and not sep)):
                return kind,lane+'-provider-request'+sep+who
    return None


def proposal(request,kind,budget=None):
    PS.validate_stage(request)
    q, = request['makes']
    need(kind in KINDS and (budget is None)==(kind==BUDGET),'wrong request document family')
    needs = [request['id']]
    inputs = [q['id']]
    if budget is not None:
        early = proposal(request,BUDGET)
        check(early,budget)
        needs.append(budget['id'])
        inputs.append(budget['makes'][0]['id'])
    sid = kind+'-'+G.digest([q['role'],request['id'],q['id']])[:24]
    return dict(id=sid,mode=MODE,needs=needs,inputs=inputs,
                params=dict(output_id=sid,request_role=q['role'],kind=kind))


def dg_declaration(mode,sid,params):
    need(mode==MODE and type(params) is dict and set(params)=={'output_id','request_role','kind'}
         and sid==params['output_id'] and G.ident(sid) and params['kind'] in KINDS,
         'one request-scoped budget or ledger declaration required')
    kind,request_role = params['kind'],params['request_role']
    o = dict(id=sid,kind=kind,request_role=request_role,path=RO.scoped(sid,kind+'.json'))
    return WORKER,PS.profile(request_role).department,[o]


def validate_stage(st):
    makes = st.get('makes')
    need(type(makes) is list and len(makes)==1 and type(makes[0]) is dict,'exact provider document required')
    o, = makes
    worker,department,outputs = dg_declaration(MODE,st['id'],dict(
        output_id=o.get('id'),kind=o.get('kind'),request_role=o.get('request_role')))
    n = 1 if o['kind']==BUDGET else 2
    need(st['department']==department and st['run']==['{py}',worker,MODE] and makes==outputs
         and set(st)<={'id','department','run','cwd','diagnostic','needs','inputs','guard_inputs','makes','retries'}
         and st.get('cwd','.')=='.' and st.get('diagnostic',False) is False and st.get('guard_inputs',[])==[]
         and all(type(st[k]) is list and len(st[k])==len(set(st[k]))==n and st['id'] not in st[k]
                 for k in ('inputs','needs')), 'invalid provider document declaration')
    return MODE


def check(expected,st):
    validate_stage(st)
    need(st['needs']==expected['needs'] and st['inputs']==expected['inputs']
         and st['id']==expected['id'] and st['makes']==dg_declaration(MODE,st['id'],expected['params'])[2],
         'wrong request, budget or output for provider document')


def validate_inputs(st,stages,chosen,home,*,signed=None):
    validate_stage(st)
    seq = list(stages.values()) if isinstance(stages,dict) else stages
    by = {s['id']:s for s in seq}
    need(len(by)==len(seq) and by.get(st['id'],st)==st and list(chosen)==st['inputs']
         and all(i in by for i in st['needs']),'changed or incomplete provider document inputs')
    req,*budget = [by[i] for i in st['needs']]
    o, = st['makes']
    PS._inspect(req,by,req['inputs'],home,signed=signed)
    check(proposal(req,o['kind'],*budget),st)
    return True


def planned(key,req,bound,by):
    kind,lane = role(key)
    rule = req[key]
    need(rule.many and rule.kinds==((kind,1),) and lane in rule.any_direct
         and rule.department==PS.profile(lane).department,'different provider contract family')
    parents = bound[lane]
    need(parents and len(parents)==len(set(parents)),'missing or duplicate requests')
    budgets = [None]*len(parents)
    if kind==LEDGER:
        (b,) = [k for k in rule.any_direct if k!=lane]
        need(role(b)==(BUDGET,lane) and len(bound[b])==len(parents),'missing budget per request')
        budgets = [by[i] for i in bound[b]]
    batch = []
    for sid,prior in zip(parents,budgets):
        q = by[sid]
        need(q['makes'][0]['role']==lane,'wrong actor or request family')
        batch.append(proposal(q,kind,prior))
    return batch


def faults(req,bound,graph,home):
    by = graph[0]
    used = set()
    for key in sorted(req.keys() & bound.keys()):
        if role(key) is None:
            continue
        try:
            expected = planned(key,req,bound,by)
            need([q['id'] for q in expected]==bound[key],'wrong number or order of provider documents')
            for q in expected:
                sid = q['id']
                check(q,by[sid])
                need(sid not in used and validate_inputs(by[sid],by,graph[4][sid],home),'reused provider record')
                used.add(sid)
        except (AttributeError,ValueError,KeyError,IndexError,TypeError):
            yield key,'missing or foreign budget or ledger for '+key
    for sid,st in by.items():
        if sid not in used and (st.get('kind') in KINDS or any(o['kind'] in KINDS for o in st.get('makes',[]))):
            yield MODE,'unbound provider budget or ledger '+sid


def payload(kind,packet,body,now_ns):
    """Pure post-verification projection. Never default a missing ledger to empty."""
    need(kind in KINDS and type(packet) is dict,'current signed job quote with budget required')
    G.shape(packet,Q.E.TERMS,'exact detached quote')
    b = packet['budget']['body']
    G.shape(b,PDR.FIELDS[BUDGET],BUDGET)
    G.document(b,BUDGET+'-1',body['project'],now_ns)
    G.bounded_window(b,now_ns,body['request']['timeout_ms'])
    PDR.budget_shape(b,body['request'])
    pos = body['position']
    need(packet['store_head']==pos['store_head'] and G.canon(packet['ledger'])==G.canon(pos['ledger'])
         and G.canon(packet['job_set'])==G.canon(body['job_set']) and packet['jobs']==body['jobs'],
         'different live ledger, job or budget')
    PS.I.check_guard_binding(body,packet['store_head'],G.canon(body['request']),G.canon(packet['ledger']),b)
    if kind==LEDGER:
        # PDR-02 requires each prior charge as a direct, separately verified
        # parent. No historical import is authorized by this producer.
        need(packet['ledger']['rows']==[],'historical ledger requires exact current charge parents')
        return G.canon(packet['ledger'])
    return G.canon(packet['budget'])


def _receipt(o,h,selected,guards):
    return dict(format=RULES,mode=MODE,output=dict(o,sha256=h),selected=selected,
                guards=sorted(guards,key=lambda p:p['id']),provider_authorized=False,production_release=False)


def receipt_matches(st,proof,files,inputs,guards):
    try:
        validate_stage(st)
        o, = st['makes']
        by = {p['id']:p for p in inputs}
        ordered = [by[i] for i in st['inputs']]
        kinds = [PS.KIND] if o['kind']==BUDGET else [PS.KIND,BUDGET]
        h = files[o['path']]['sha256']
        return (len(inputs)==len(ordered) and [p['kind'] for p in ordered]==kinds
                and len({p['id'] for p in inputs+guards})==len(inputs+guards)
                and all(set(p)==set(PS.V.PIN) and G.integer(p['version'],1)
                        and G.hash_ok(p['fp']) and G.hash_ok(p['sha256']) for p in inputs+guards)
                and all(p['kind']=='code' and p['id'].startswith('src:') for p in guards)
                and 'src:'+WORKER in {p['id'] for p in guards}
                and G.hash_ok(h) and set(files)=={o['path']}
                and G.canon(proof)==G.canon(_receipt(o,h,ordered,guards)))
    except (KeyError,AttributeError,IndexError,TypeError,ValueError):
        return False


def _snapshot(m,root,project,selected,guards,o):
    from studio import character_code_guards as CG, signer as SG, lineage as LN, gateset as GS
    from finish import production_cels as CEL
    need(Path(root)==ROOT and m.trust==SG.PINNED.resolve(),'current pinned runner required')
    stamp = SG.stamp(m.trust)
    st, = [s for s in project['stages'] if o in s.get('makes',())]
    validate_inputs(st,project['stages'],selected,None,signed=m.d['source']['scope']['inputs'])
    rid = selected[0]
    body = PS.verified(m,project,rid)
    packet = Q.packet_for(m,body)
    need(type(packet) is dict,'signed current quote and budget required')
    records = m.d['artifacts']
    worker = CG._worker(st)
    edges = {o['id']:(o['kind'],worker,selected,set(),{})}
    scan,pins,required = CG._scripts(edges,{})
    need(guards and len(guards)==len(set(guards)) and set(guards)==required[worker],
         'missing or foreign document implementation guards')
    CG._match(records,m.root,{},pins,required)
    CEL.approved(None,m,[*selected,*guards])
    if o['kind']==LEDGER:
        bid = selected[1]
        a = records[bid]
        producer, = [s for s in project['stages'] if s['id']==st['needs'][1]]
        row, = GS.witness_rows(m,bid,a['version'],a['fp'],'document',PDR.RULES) or []
        need(row['rule']=='PDR-02' and row['verdict']=='PASS' and not row.get('missing_units')
             and row['evidence']['kind']=='measured' and LN.proven(m,bid,producer)
             and CEL.selected(a)==[rid] and not a['draft']
             and a['sha256']==G.digest(packet['budget']) and m.file(bid).read_bytes()==G.canon(packet['budget']),
             'missing current independently checked job budget')
    raw = payload(o['kind'],packet,body,time.time_ns())
    scan.verify()
    need(SG.stamp(m.trust)==stamp and Q.E.STORE.live_manifest(m).d==m.d and m.source_ok(),
         'trust, source or manifest changed during document projection')
    return raw


def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode==MODE and type(code_only) is bool and Path(root)==ROOT and type(declared) is dict,
         'wrong document invocation')
    o = declared
    params = dict(output_id=o['id'],kind=o['kind'],request_role=o['request_role'])
    need(dg_declaration(mode,o['id'],params)[2]==[o],'wrong provider document declaration')
    if code_only:
        need(output is None,'preview cannot write provider records')
        return dict(mode=MODE,provider_authorized=False,production_release=False)
    from finish import production_cel_worker as CW, production_cels as CEL
    from motion import worker as W
    tmp = CW.attempt_folder(m,output)
    raw = _snapshot(m,root,project,selected,guards,o)
    W.atomic_output(tmp,{o['path']:raw})
    f = tmp/o['path']
    try:
        need(f.resolve()==f and f.is_file() and f.stat().st_nlink==1 and f.stat().st_size==len(raw)
             and f.read_bytes()==raw==_snapshot(m,root,project,selected,guards,o),
             'provider budget or journal moved during staging')
    except (Exception,SystemExit):
        if f.resolve()==f and f.is_file() and f.stat().st_nlink==1 and f.read_bytes()==raw:
            f.unlink()
        raise
    a = m.d['artifacts']
    return _receipt(o,G.sha(raw),[CEL.pin(a[i]) for i in selected],[CEL.pin(a[i]) for i in guards])


def available(q,m,project):
    """An offer on a live manifest requires the original approved quote."""
    pre = PS.verified(m,project,q['inputs'][0])
    packet = Q.packet_for(m,pre)
    payload(q['params']['kind'],packet,pre,time.time_ns())
    if q['params']['kind']==LEDGER:
        from finish import production_cels as CEL
        bid=q['inputs'][1]
        CEL.approved(None,m,[bid])
        need(m.d['artifacts'][bid]['sha256']==G.digest(packet['budget']),'different approved budget')
