"""Exact current authorized-source reader work orders, no provider or signing.
Two separate addressed jobs refer to the same canonical request bytes. They
are work orders only; process isolation, actual reading, blind timing, reader
key enrollment, accountable signatures and semantic acceptance remain owed.
"""
from pathlib import Path
from motion import worker as W
from plan import readings as RD,reader_launch as RL,schema as X
from studio import source_normalization as SN, reader_attestation as RA
from series import source_text
RULES='reader-work-orders-1';KIND='reader-work-orders';ROSTER='reader-roster-1';PATH='reader-work-orders.json'
def need(ok,why):
    if not ok:raise ValueError(why)
def roster(o):
    need(type(o) is dict and set(o)=={'format','readers'} and o['format']==ROSTER and type(o['readers']) is list and len(o['readers'])==2,'explicit exact two-reader roster required')
    rows=o['readers'];need(all(type(r) is dict and set(r)=={'principal','kind'} and isinstance(r['principal'],str) and RA.PRINCIPAL.fullmatch(r['principal']) and r['kind'] in ('person','model') for r in rows),'plain distinct accountable reader principals and types required')
    need(len({RA.principal_identity(r['principal']) for r in rows})==2,'reader principals are aliases, not separate jobs');return sorted(rows,key=lambda x:x['principal'])
def pin(m,i):
    a=m.d['artifacts'][i];return dict(id=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],kind=a['kind'])
def derive(c,m,E,*,diagnostic):
    need(all(x['kind'] in ('data','code',SN.SOURCE,'chapter-source-record','chapter-source-integrity') for x in E.values()),'foreign selected work-order role')
    ns=[i for i,x in E.items() if x['kind']==SN.SOURCE];csr=[i for i,x in E.items() if x['kind'] in ('chapter-source-record','chapter-source-integrity')];data=[i for i,x in E.items() if x['kind']=='data'];need(len(ns)==1 and len(csr)<=1 and len(data)==2,'one exact normalized source, original source, explicit reader roster and chapter record iff applicable')
    need(diagnostic is True or all(E[i]['kind']!='chapter-source-integrity' for i in csr),'draft source integrity cannot authorize production reader work orders')
    n=ns[0];source_ids=SN._direct(m,n);source=[i for i in source_ids if m.d['artifacts'][i]['kind']=='data'];need(len(source)==1 and source[0] in data and set(source_ids)=={source[0],*csr},'selected original source and chapter roles differ from current normalized source')
    source=source[0];rid=next(i for i in data if i!=source)
    # Work orders require actual source permission even in diagnostic mode.
    # No fresh provider input is authorized merely by a locally registered draft.
    need(m.source_ok(),'current exact owner source permission required for reader work orders')
    _,src=SN._source_proof(c,m,{i:E[i] for i in source_ids},diagnostic=diagnostic)
    need(W.exact_json(SN.read(E,n),'normalized source')==src,'normalized source is not exact current original source')
    if not diagnostic:need(all(not x['draft'] for x in E.values()),'non-draft reader work orders cannot descend from draft source/roster')
    raw=SN.read(E,source);mode=SN.source_mode(raw);text,q=source_text.source_text(raw,mode);need((mode=='chapter-package')==bool(csr),'exact canonical chapter current source replay required')
    q=RD.request(text) if q is None else q;req=RL.canon(q);h=W.sha(req);rows=roster(W.exact_json(SN.read(E,rid),'reader roster'));source_pin=pin(m,source);rp=pin(m,rid);scope=RA.scope(m)
    jobs=[]
    for r in rows:
        base=dict(reader=r['principal'],kind=r['kind'],request_sha256=h,source_sha256=q['source_sha256'],request_seal=q['request_sha256'],response_format=RD.FORMAT,required_role='reader',response_authority='RAW_INDEPENDENT_READING_ONLY',signature_required_after_registration=RA.FORMAT,provider_authorized=False)
        jobs.append(dict(id=W.sha(W.canon(dict(scope=scope,source=source_pin,roster=rp,job=base))),**base))
    return dict(format=RULES,authority='SOURCE_READER_WORK_ORDERS_ONLY',scope=scope,source_mode=mode,source=source_pin,normalized_source=pin(m,n),chapter_source=pin(m,csr[0]) if csr else None,roster=rp,request=q,request_serialization='reader-launch-canonical-json-utf8-lf',request_sha256=h,request_bytes=len(req),jobs=jobs,provider_authorized=False,reading_completed=False,blind_timing_proved=False,accountability_recorded=False,production_release=False,requirements=['separate actual reading jobs with identical request bytes and no access to the other return','register both exact raw reader returns and sealed register before opening','enroll distinct accountable reader keys and separate reviewer role; current source/accountability signatures required','independent semantic source review and all physical/visual gates remain separate'])
def payload(document,job_id):
    """Exact same byte request for either named job, never job-specific answers."""
    need(document['format']==RULES and len(document['jobs'])==2 and len({x['id'] for x in document['jobs']})==2,'invalid reader work-order set')
    hit=[x for x in document['jobs'] if x['id']==job_id];need(len(hit)==1,'unknown reader work order')
    raw=RL.canon(document['request']);h=W.sha(raw);need(h==document['request_sha256']==hit[0]['request_sha256'] and len(raw)==document['request_bytes'],'changed exact shared request bytes')
    return raw

def row(c,v,why):
    a=c.m.d['artifacts'][c.id];return dict(rule='RWO-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:300],expected='two distinct jobs, same exact complete current authorized source request; no execution or signature',evidence=dict(kind='measured',source='actual registered exact raw source and normalized source replay',checker='studio/reader_work_orders.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def gate(c):
    try:
        from world import state_gate as WG
        m,S,a,E=SN.entries(c);need(a['kind']==KIND,'wrong reader work-order kind');d=W.exact_json(c.file.read_bytes(),'reader work orders');want=derive(c,m,E,diagnostic=a['draft']);need(d==want and all(payload(d,j['id'])==payload(d,d['jobs'][0]['id']) for j in d['jobs']),'changed job roster or shared request scope')
        if d['source_mode']=='chapter-package' and not a['draft']:
            from series import research_continuity as SH
            from gateset import Ctx
            hist=[r['id'] for r in a.get('guard_parents',[]) if S[r['id']][0]['kind']==SH.KIND];need(len(hist)==1 and S[hist[0]][0].get('draft') is False,'exact current non-draft chapter source history guard required before approved reader jobs')
            rec=WG.read(S[hist[0]][1]);rid=rec['current_research']['id'];rr=WG.read(S[rid][1]);need(rr['package']['id']==d['source']['id'] and rr['package']['sha256']==d['source']['sha256'],'source history guard belongs to a different chapter')
            F=SH.gate(Ctx(c.root,c.project,m.file(hist[0]),m=m,id=hist[0]));need(F and all(x['verdict']=='PASS' for x in F),'current chapter historical source continuity review is unresolved')
        need(WG.snapshot(c)[1]==S,'source or roster changed during readback');SN._merge_ledger(c,m)
        return [row(c,'PASS','exact current original source and two separately addressed identical request jobs; no dispatch, reader signature or semantic approval')]
    except (Exception,SystemExit) as e:return [row(c,'FAIL',e)]

def unsigned_accountability(c,m,order_id,readers,register,review,*,protocol=None):
    """Prepare exact unsigned *signing recipe* after both independent returns
    are registered. No private key access/signature. Must use actual RA facts
    for later individual signatures; this is not the attestation set. Current
    production normalize-reading remains authority over actual signatures.
    """
    from gateset import Ctx
    o=m.d['artifacts'].get(order_id);need(o and o['kind']==KIND and not o['draft'],'exact current non-draft reader work-order scope required')
    F=gate(Ctx(c.root,c.project,m.file(order_id),m=m,id=order_id));need(F and all(x['verdict']=='PASS' for x in F),'current original work orders failed independent replay')
    d=W.exact_json(m.file(order_id).read_bytes(),'reader work orders');q=d['request'];text=q['text'];chapter=q if d['source_mode']=='chapter-package' else None
    C,rows,review_stamp=RA.context(m,d['source']['id'],register,readers,review,work_order=order_id,protocol=protocol,ctx=c);by={r['name']:r for r in rows};need(set(by)=={j['reader'] for j in d['jobs']},'raw reader returns differ from explicit addressed jobs')
    for j in d['jobs']:
        r=by[j['reader']];raw=m.file(r['input']['id']).read_bytes();doc=RD.load(raw,text,chapter_request=chapter);need(doc['reader']==j['reader'] and doc['kind']==j['kind'] and doc['recorded_as']=='live','raw independent response identity/type differs from work order')
    reg=W.exact_json(m.file(register).read_bytes(),'sealed reader register');rv=W.exact_json(m.file(review).read_bytes(),'semantic review')
    compare=RD.compare(text,[m.file(i).read_bytes() for i in readers],reg,review=rv,chapter_request=chapter);need(not compare['disagreements'] and not compare['ungrounded'] and not compare['reading']['unresolved'],'source comparison remains unresolved')
    # Semantic reviewer must sign actual independent reading subject, but no
    # reader key information or signer stamp is invented here. The later
    # accountability signatures bind exact registered source/raw/register.
    SN._review(m,SN.derive_source(SN._rows(m,[d['source']['id']]),d['source']['id']),compare['reading'])
    return dict(format='reader-accountability-signing-recipe-1',authority='UNSIGNED_EXACT_SIGNING_INPUTS_ONLY',work_orders=pin(m,order_id),request_sha256=d['request_sha256'],context=C,readers=[dict(**by[j['reader']],required_role='reader',signer_stamp_required=['by','key_id','event','time'],signature=None) for j in d['jobs']],reviewer=dict(principal=review_stamp['by'],required_role='reviewer',after_both_reader_signatures=True,signature=None),accountability_format=RA.FORMAT,provider_authorized=False,reading_approved=False,blind_timing_proved=False,production_release=False)
REGISTRY=[dict(id='RWO-01',family='reader-work-orders',purpose='exact current complete authorized source and two separately addressed identical independent reader requests',applies_to=['studio'],inputs=['story-source-1','reader-roster-1','reader-work-orders-1'],unit='item',tolerance='exact registered source/roster and canonical request bytes, no dispatch or acceptance',tolerance_source='actual normalized source and independent chapter source replay',department='intake',severity='blocking',checker='studio/reader_work_orders.py:row',controls=['reader_work_orders:test_actual_typed_source_pair','reader_work_orders:test_actual_chapter_pair'],faults=['reader_work_orders:test_actual_typed_source_pair','reader_work_orders:test_actual_chapter_pair'])]
