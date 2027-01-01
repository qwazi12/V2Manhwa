"""Structural typed provider source records, not runtime authorization.

A request is exact selected data/tool scope, and a billing record is bounded
immutable nonmedia bytes descended from the named authorization. Neither is
proof of owner permission, actual executor/backend, provider origin, price,
charge, settlement, model execution or release. Those distinct independent
gates/verifiers remain mandatory. Never invokes a provider or media tool.
"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import provider_guard as G
from finish import art_dispatch as AD,production_cels as PC
from assets import pack_gate as PG
from manifest import Manifest,sha
RULES='provider-source-record-1'
MAX_BILLING_BYTES=8*1024*1024
def need(ok,msg):
    if not ok:raise ValueError(msg)
def scope(c,kind):
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PG._closure(m,c.id,PG._declared(c));p,a=rec[c.id]
    need(a['kind']==kind and not a.get('draft') and p==Path(c.file).resolve(),'wrong current non-draft source record')
    need(all(c.m.d['artifacts'].get(i)==v for i,(_,v) in rec.items()),'stale record context')
    return m,rec,p,a
def unchanged(c,m,rec):
    need(PG._closure(Manifest(m.path,project=m.project,trust=m.trust),c.id,PG._declared(c))==rec,'source changed during structural readback')
def finding(c,rule,v,why,units):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='source-record',
        units=units if v=='PASS' else [],missing_units=[] if v=='PASS' else units,observed=str(why)[:300],
        expected='exact bounded typed selected source bytes only, independent actual provider/executor/billing proof is separate',
        evidence=dict(kind='measured',source='registered selected source-record structural validation, never execution',checker='studio/provider_source_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def noncode(a,rec):
    return {x['id'] for x in a['parents'] if rec[x['id']][1]['kind']!='code'}
def request_gate(c):
    try:
        m,rec,p,a=scope(c,'provider-request');need(0<p.stat().st_size<=MAX_BILLING_BYTES,'request empty or exceeds typed data bound')
        raw=p.read_bytes();q=G.parse(raw,a['sha256'],'provider request')
        G.shape(q,'format scope attempt_id ordinal timeout_ms quote_micro quota_units credit_units','request')
        need(q['format']=='provider-request-1' and G.ident(q['attempt_id']) and G.integer(q['ordinal'],1) and G.integer(q['timeout_ms'],1) and q['timeout_ms']<=G.MAX_TIMEOUT_MS and G.integer(q['quote_micro']) and G.integer(q['quota_units'],1) and G.integer(q['credit_units']),'bad request attempt/quote/timeout')
        s=q['scope'];need(s.get('project')==m.project,'provider request belongs to another project')
        # Guard-only dependencies cannot provide any selected source/execution
        # role, even if bytes/hash match.
        selected=noncode(a,rec);wanted=[r['id'] for r in s['source_refs']+s['execution_refs']]
        need(len(wanted)==len(set(wanted)) and set(wanted)==selected,'wrong selected request source/executable/config/command/model roster')
        current=G.refs([AD.ref(rec[i][1]) for i in sorted(selected)],'exact selected request snapshot');G.check_scope(s,current)
        unchanged(c,m,rec)
        return [finding(c,'PRS-01','PASS','exact request schema and independent selected scope pins only; not a budget, permission or provider invocation',sorted(selected))]
    except (Exception,SystemExit) as e:return [finding(c,'PRS-01','FAIL',str(e),[c.id])]
def billing_gate(c):
    try:
        m,rec,p,a=scope(c,'provider-billing-record')
        from run import media_signature
        need(0<p.stat().st_size<=MAX_BILLING_BYTES and not media_signature(p),'billing evidence must be bounded nonmedia source bytes')
        selected=noncode(a,rec);auth=[i for i in selected if rec[i][1]['kind']=='art-execution-authorization']
        need(len(auth)==1 and selected=={auth[0]},'billing source lacks one exact selected authorization; guard or foreign source cannot substitute')
        ap,ar=rec[auth[0]];need(not ar.get('draft'),'billing record descends from draft authorization')
        x=G.parse(ap.read_bytes(),ar['sha256'],'authorization');PC.auth_shape(x);need(x['project']==m.project,'billing record authorization belongs to another project')
        unchanged(c,m,rec)
        return [finding(c,'PRS-02','PASS','exact bounded nonmedia bytes on current selected authorization; actual provider origin and amount MUST be independently verified downstream',[auth[0],c.id])]
    except (Exception,SystemExit) as e:return [finding(c,'PRS-02','FAIL',str(e),[c.id])]
REGISTRY=[dict(id=id,family='provider-source-record',purpose=p,applies_to=['studio'],inputs=['provider-request','provider-billing-record','art-execution-authorization'],unit='source-record',tolerance='exact selected immutable source hash and typed nonmedia scope',tolerance_source='provider preflight and exact selected manifest refs',department='studio',severity='blocking',checker='studio/provider_source_record.py:'+fn,controls=['provider_source_record:'+control],faults=['provider_source_record:'+fault]) for id,p,fn,control,fault in [
 ('PRS-01','exact registered selected request scope; never owner or runtime permission','request_gate','test_exact_request','test_guard_only_and_stale_request'),
 ('PRS-02','bounded nonmedia source of independent provider billing verification','billing_gate','test_billing_structure_only','test_billing_media_or_guard_refused')]]
