"""Independent, read-only provider lifecycle witnesses; never a provider launch.
Current signed content, terminal and billing evidence are separate from the
durable actual isolated process/charge. A queued or copied receipt is not live.
No production executor is enrolled by this module."""
from studio import art_terminal_verifier as ATV,art_executor_runtime as RT,signer as SG
from finish import art_dispatch as AD,production_cels as PC
from studio import provider_guard as G
from pathlib import Path
RULES='provider-live-witness-1'
KINDS={'provider-terminal-delivery-evidence':'PLC-01','provider-terminal-attestation':'PLC-02','provider-charge-attestation':'PLC-03'}
def need(ok,msg):ATV.need(ok,msg)

def delivery_schema(a,jobset,d):
    """Pure exact scope check only, no live authority or returned pixels."""
    ATV.exact(d,'format project authorization_sha256 provider_request_sha256 attempt_id status adapter executable_sha256 command_sha256 files')
    need(d['format']==PC.RECEIPT_EVIDENCE and d['status']=='completed' and all(d[k]==ATV.common(a)[k] for k in ('project','authorization_sha256','provider_request_sha256','attempt_id','adapter','executable_sha256','command_sha256')),'foreign terminal content')
    rows=d['files'];by={j['id']:j for j in jobset['jobs']}
    need(len(by)==len(jobset['jobs']) and type(rows) is list and [r.get('job') for r in rows]==sorted(a['jobs']) and set(a['jobs'])<=set(by),'wrong exact authorized delivery roster')
    for r in rows:
        need(type(r) is dict and set(r)=={'job','canvas','sha256','bytes'} and G.hash_ok(r['sha256']) and AD.whole(r['bytes'],1) and r['bytes']<=32*1024*1024 and r['canvas']==by[r['job']]['canvas'],'wrong exact delivery hash, byte count or canvas')
    return rows

def _durable(m,a):
    from finish.art_dispatch_store import Store
    st=Store(m,'live');need(st.path.is_file() and not st.path.is_symlink(),'no actual private durable live journal')
    s=st.snapshot();attempt=s['attempts'].get(a['reservation']['attempt_id'])
    need(type(attempt) is dict and attempt['authorization']==a and attempt['begin'] is not None,'foreign/missing actual durable attempt')
    return st,s,attempt,{k:attempt[k] for k in ('begin','started','terminal')}

def _source(c):
    m=ATV.live_m(c.m);need(Path(m.trust).resolve()==Path(SG.PINNED).resolve(),'fixture trust is not actual provider scope')
    need(m.source_ok(),'current exact signed source authority required')
    kind=m.d['artifacts'][c.id]['kind'];need(kind in KINDS,'wrong live evidence role')
    ar,f,_=ATV.current(m,c.id,kind);aid=ATV.role(m,ar,'art-execution-authorization');a=ATV.read(m.file(aid));_,job=ATV.auth_current(m,a,aid)
    v,b=ATV._enrolled(m,a)
    st,s,attempt,rt=_durable(m,a)
    return m,ar,kind,a,aid,job,v,b,st,s,rt

def _content(m,ar,a,aid,job,v,b,rt):
    d=ATV.read(m.file(ar['id']));ATV.signed(m,ar,'executor-delivery-content','executor-delivery-content-1')
    need(ATV.selected(ar,m)=={aid,job['id']},'actual delivery content selected scope differs')
    delivery_schema(a,ATV.read(m.file(job['id'])),d)
    start=rt['started'];begin=rt['begin'];need(start is not None and begin['backend']==b,'actual isolated launched process absent')
    RT.process_scope(a,begin,start,start['observed_ns']);RT.receipt_scope(m,start,'live','provider-process-start-attestation','executor-started','executor-started-1')
    # Delivery can be attested before TERMINAL and CHARGE; no downstream cycle.
    # The explicit enrolled read-only capability must compare actual provider
    # origin/byte evidence. A signed document or isolated launch alone cannot.
    f=getattr(v,'verify_delivery_content_source',None)
    need(callable(f) and f(m,a,b,start,d) is True,'independent actual provider content verifier absent or refused')
    return d

def derive(c):
    m,ar,kind,a,aid,job,v,b,st,s,rt=_source(c)
    trust=SG.stamp(m.trust);root=ATV.refs(m,[ar['id']])
    if kind=='provider-terminal-delivery-evidence':
        _content(m,ar,a,aid,job,v,b,rt)
        result='exact current independent actual delivery content'
    elif kind=='provider-terminal-attestation':
        t=ATV.read(m.file(ar['id']));ATV.signed(m,ar,'executor-terminal','executor-terminal-1')
        need(t['backend']==b and t['format']==ATV.TERMINAL and all(t[k]==v for k,v in ATV.common(a).items()),'foreign exact terminal scope')
        if t['outcome']=='completed':
            da,_=ATV.resolve(m,t['delivery_evidence'],'provider-terminal-delivery-evidence')
            need(ATV.selected(ar,m)=={aid,da['id']},'foreign selected terminal content')
            _content(m,da,a,aid,job,v,b,rt)
        else:need(t['delivery_evidence'] is None and ATV.selected(ar,m)=={aid},'foreign failed terminal content')
        ATV.runtime_binding(m,a,ar,t,rt)
        fn=getattr(v,'verify_terminal',None);need(callable(fn) and fn(m,a,b,rt['started'],rt['terminal']) is True,'actual independent terminal verifier missing or refused')
        result='exact current independently reaped terminal process'
    else:
        q=ATV.read(m.file(ar['id']));proof=dict(attempt_id=q['attempt_id'],status=q['status'],charged_micro=q['charged_micro'],charge_basis=q['charge_basis'],charge_evidence=ATV.full(ar),terminal_evidence_sha256=q['terminal_evidence_sha256'])
        need(ATV.verify_terminal_charge(m,a,proof,runtime=rt),'independent current provider charge source or actual terminal proof missing')
        result='exact current independent charge origin and terminal proof'
    again=ATV.live_m(m);need(SG.stamp(again.trust)==trust and again.source_ok() and ATV.refs(again,[ar['id']])==root and st.snapshot()==s,'current source/provider journal changed during review')
    return result

def gate(c):
    ar=c.m.d['artifacts'][c.id];rule={'provider-terminal-delivery-evidence':'PLC-01','provider-terminal-attestation':'PLC-02','provider-charge-attestation':'PLC-03'}[ar['kind']]
    def row(verdict,msg):return dict(rule=rule,verdict=verdict,shot='all',entity=c.id,unit='record',units=[c.id] if verdict=='PASS' else [],missing_units=[] if verdict=='PASS' else [c.id],observed=str(msg)[:300],expected='exact actual independently enrolled source and current durable runtime evidence; never dispatch or charge',evidence=dict(kind='measured' if verdict=='PASS' else 'declared',source='current selected signed provider provenance and actual durable live journal',checker='studio/provider_live_gates.py',checker_version=RULES,artifact=c.id,version=ar['version'],fingerprint=ar['fp'],sha256=ar['sha256']))
    try:return [row('PASS',derive(c))]
    except (Exception,SystemExit) as e:return [row('NEEDS REVIEW',e)]

def cel_delivery_gate(c):
    # Existing production checks already re-read actual original raw/delivery
    # through the independent durable-live verifier under private MA scope.
    # This separate floor names the live obligation explicitly; no renderer or
    # model is invoked and no copied receipt can satisfy it.
    ar=c.m.d['artifacts'][c.id];rule='PLD-01' if ar['kind']==PC.RAW_KIND else 'PLD-02'
    try:
        if ar['kind']==PC.RAW_KIND:PC.inspect_raw(c)
        elif ar['kind']==PC.DELIVERY_KIND:PC.inspect_delivery(c)
        else:raise ValueError('foreign production delivery kind')
        v,msg='PASS','actual independently authenticated original delivery and current durable settlement'
    except (Exception,SystemExit) as e:v,msg='NEEDS REVIEW',str(e)[:250]
    return [dict(rule=rule,verdict=v,shot='all',entity=c.id,unit='record',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='current live delivery only, not artistic approval',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='exact independent original bytes, delivery, charge and terminal settlement',checker='studio/provider_live_gates.py',checker_version=RULES,artifact=c.id,version=ar['version'],fingerprint=ar['fp'],sha256=ar['sha256']))]

REGISTRY=[dict(id=i,family='provider-live',purpose=p,applies_to=['studio'],inputs=list(KINDS)+[PC.RAW_KIND,PC.DELIVERY_KIND],unit='record',tolerance='exact signed live source and independent durable scope',tolerance_source='actual isolated provider process and independent receipt',department='drawing',severity='blocking',checker='studio/provider_live_gates.py:'+f,controls=[],no_control_reason='no enrolled live provider or authorized media/charge',faults=['provider_live_gates:test_refuses_fixture_or_absent_authority','provider_live_gates:test_no_foreign_or_incomplete_delivery']) for i,p,f in [('PLC-01','independent actual content','gate'),('PLC-02','independent actual terminal','gate'),('PLC-03','independent actual charge','gate'),('PLD-01','original actual raw','cel_delivery_gate'),('PLD-02','actual durable delivery','cel_delivery_gate')]]
