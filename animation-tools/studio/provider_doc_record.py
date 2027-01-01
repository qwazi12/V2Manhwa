"""Historical signed provider documents: integrity only, never runtime permission."""
from pathlib import Path
from studio import provider_guard as G,provider_source_record as R
from finish import art_dispatch as AD
RULES='provider-doc-record-1'
TOOL=('provider-executable','provider-config','provider-command','provider-model')
EVIDENCE=('provider-auth-attestation','provider-billing-attestation','provider-quota-attestation','studio-readiness')
DOC=('provider-budget','provider-preflight','provider-readiness','provider-ledger')
FIELDS={'provider-budget':'format id version project issued_ns expires_ns scope currency max_total_micro max_attempt_micro max_attempts max_parallel max_timeout_ms quota_unit max_quota_units allow_credits max_credit_units',
'provider-preflight':'format id version project issued_ns expires_ns scope_sha256 provider auth billing overage_disabled credits_disabled quota_unit remaining_units remaining_credits max_charge_micro availability evidence_refs',
'provider-readiness':'format id version project issued_ns expires_ns scope_sha256 status evidence_refs'}
def need(ok,msg):R.need(ok,msg)
def payload(p,a):return G.parse(p.read_bytes(),a['sha256'],a['kind'])
def checked(c,kind,rule,fn):
    try:
        m,rec,p,a=R.scope(c,kind);why,units=fn(m,rec,p,a)
        R.unchanged(c,m,rec)
        v=R.finding(c,rule,'PASS',why,units)
    except (Exception,SystemExit) as e:v=R.finding(c,rule,'FAIL',e,[c.id])
    v['evidence'].update(checker='studio/provider_doc_record.py',checker_version=RULES);return [v]
def source(c):
    kind=c.m.d['artifacts'][c.id]['kind']
    def inspect(m,rec,p,a):
        from run import media_signature
        import os
        need(kind in TOOL+EVIDENCE,'wrong provider structural source')
        need(0<p.stat().st_size<=(512*1024*1024 if kind==TOOL[0] else R.MAX_BILLING_BYTES) and not media_signature(p),'empty, oversized or media provider source')
        if kind==TOOL[0]:need(os.access(p,os.X_OK),'not executable')
        return 'current exact bounded typed source bytes only; no provider origin, credential, model or runtime proof',[c.id]
    return checked(c,kind,'PDR-01',inspect)
def selected(m,rec,a,kind):
    rows=R.noncode(a,rec)
    hits=[i for i in rows if rec[i][1]['kind']==kind and not rec[i][1].get('draft')]
    need(len(hits)==1,'exact one selected '+kind)
    return hits[0],payload(*rec[hits[0]])
def signed(m,rec,p,a,kind):
    b=G.verify_doc(payload(p,a),kind,m.trust,'owner' if kind==DOC[0] else 'reviewer',{})
    G.shape(b,FIELDS[kind],kind)
    G.document(b,kind+'-1',m.project,b['issued_ns'])
    return b
def budget_shape(b,q):
    need(b['scope']==q['scope'] and b['currency']=='USD' and all(G.integer(b[k]) for k in ('max_total_micro','max_attempt_micro','max_credit_units')) and all(G.integer(b[k],1) for k in ('max_attempts','max_parallel','max_timeout_ms','max_quota_units')) and b['max_attempt_micro']<=b['max_total_micro'] and b['max_parallel']<=b['max_attempts'] and b['max_timeout_ms']<=G.MAX_TIMEOUT_MS and type(b['allow_credits']) is bool and (b['allow_credits'] or b['max_credit_units']==0) and b['quota_unit'] in ('requests','tokens','seconds','images'),'invalid signed exact budget/scope')
def docs(c):
    kind=c.m.d['artifacts'][c.id]['kind']
    def inspect(m,rec,p,a):
        ri,q=selected(m,rec,a,'provider-request')
        current=G.refs([AD.ref(r) for _,r in rec.values()],'current manifest scope')
        sh=G.check_scope(q['scope'],current);rows=R.noncode(a,rec);want={ri}
        if kind in DOC[:3]:
            b=signed(m,rec,p,a,kind)
            if kind==DOC[0]:budget_shape(b,q)
            else:
                need(b['scope_sha256']==sh,'signed scope differs')
                er=G.same_refs(b['evidence_refs'],current,'signed exact evidence')
                need(all(not z['draft'] for z in er.values()),'draft evidence')
                expected=set(EVIDENCE[:3]) if kind==DOC[1] else {EVIDENCE[3]}
                need({z['kind'] for z in er.values()}==expected and len(er)==len(expected),'incomplete/duplicate evidence kinds')
                want.update(er)
                if kind==DOC[1]:
                    need(b['provider']==q['scope']['provider'] and b['availability'] in ('available','cap','rate_limit','unavailable') and all(type(b[k]) is bool for k in ('overage_disabled','credits_disabled')) and all(G.integer(b[k]) for k in ('remaining_units','remaining_credits','max_charge_micro')) and b['quota_unit'] in ('requests','tokens','seconds','images') and all(isinstance(b[k],str) and b[k] for k in ('auth','billing')),'unknown preflight fields')
                else:need(b['status'] in ('ready','blocked','not-ready'),'unknown readiness status')
        else:
            need(kind==DOC[3],'unknown provider document')
            bi,_=selected(m,rec,a,DOC[0]);want.add(bi)
            b=signed(m,rec,*rec[bi],DOC[0]);budget_shape(b,q)
            l=payload(p,a);G.shape(l,'format project budget_id budget_version budget_sha256 scope_sha256 rows','ledger')
            need(l['format']=='provider-ledger-1' and l['project']==m.project and l['budget_id']==b['id'] and l['budget_version']==b['version'] and l['budget_sha256']==G.digest(b) and l['scope_sha256']==sh and type(l['rows']) is list,'wrong signed budget/ledger scope')
            seen=set();previous=b['issued_ns']
            for n,x in enumerate(l['rows'],1):
                G.shape(x,'attempt_id ordinal status started_ns deadline_ns reserved_micro charged_micro charge_basis charge_evidence quota_units credit_units','ledger attempt')
                need(G.ident(x['attempt_id']) and x['attempt_id'] not in seen and type(x['ordinal']) is int and x['ordinal']==n and G.integer(x['started_ns']) and G.integer(x['deadline_ns']) and previous<=x['started_ns']<x['deadline_ns']<=b['expires_ns'] and G.integer(x['reserved_micro']) and x['reserved_micro']<=b['max_attempt_micro'] and G.integer(x['quota_units'],1) and G.integer(x['credit_units']),'invalid historical attempt/clock/reservation')
                seen.add(x['attempt_id']);previous=x['started_ns']
                if x['status'] in ('reserved','running'):
                    need(x['charged_micro'] is None and x['charge_basis']=='pending' and x['charge_evidence'] is None,'active charge not measured')
                else:
                    need(x['status'] in ('completed','failed','refused','cap','timeout') and G.integer(x['charged_micro']) and x['charged_micro']<=x['reserved_micro'] and x['charge_basis'] in ('provider-ledger','observed-subscription-no-paid'),'unmeasured terminal charge')
                    ev=G.same_refs([x['charge_evidence']],current,'actual charge evidence')
                    need(all(z['kind']=='provider-charge-attestation' and not z['draft'] for z in ev.values()) and not (set(ev)&want),'wrong/reused charge evidence')
                    if x['charge_basis']=='observed-subscription-no-paid':need(q['scope']['provider']!='gemini-api' and x['charged_micro']==0,'wrong subscription charge')
                    want.update(ev)
        need(rows==want,'wrong direct selected evidence roster; guard-only cannot supply roles')
        return 'historical exact signed document/charge references only, checked at original issued time; no availability renewal, reservation or launch authority',sorted(want|{c.id})
    return checked(c,kind,'PDR-02',inspect)
REGISTRY=[dict(id=i,family='provider-doc-record',purpose=p,applies_to=['studio'],inputs=list(TOOL+EVIDENCE+DOC),unit='source-record',tolerance='exact bounded bytes, signature and selected immutable reference roster',tolerance_source='provider guard historical documentary integrity',department='studio',severity='blocking',checker='studio/provider_doc_record.py:'+fn,controls=['provider_doc_record:'+control],faults=['provider_doc_record:'+fault]) for i,p,fn,control,fault in [
('PDR-01','typed nonmedia tool/evidence structure only','source','test_structural_source','test_nonmedia_and_executable'),
('PDR-02','historical signed guard documents and charge references exact','docs','test_signed_documents','test_wrong_scope_signature_and_guard')]]
