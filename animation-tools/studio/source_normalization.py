"""Registered deterministic story normalization and independent reader comparison.
Exactly preserves original source and reader bytes, no model/provider.
"""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as W
from plan import story,readings as RD
from world import state_gate as WG
RULES='source-normalization-1'
SOURCE='story-source';READING='story-reading'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def read(E,i):
    need(i in E,'missing selected source role');a=E[i];h,b=W.regular(a['path'],i,capture=True);need(h==a['sha256'],'selected bytes changed');return b
def source_text(raw,mode):
    from series.source_text import source_text as exact
    return exact(raw,mode)
def source_mode(raw):
    try:d=W.exact_json(raw,'source')
    except (ValueError,TypeError,UnicodeError):return 'typed-text'
    return 'chapter-package' if isinstance(d,dict) and d.get('format')=='chapter-reader-package-1' else 'typed-text'
def derive_source(E,source):
    need(E[source]['kind']=='data','exact raw story data source required')
    raw=read(E,source);mode=source_mode(raw);text,chapter=source_text(raw,mode)
    need(bool(text.strip()),'empty source');return story.text_source(text,'typed story')
def derive_reading(E,source,norm,readers,register,review=None,*,protocol=None):
    need(len(readers)==2 and len(set(readers))==2 and all(E[i]['kind']=='data' for i in [*readers]+([review] if review else [])) and (E[register]['kind']=='data' and protocol is None or E[register]['kind']=='reader-reveal-register' and protocol is not None and protocol['register']['id']==register and protocol['register']['sha256']==E[register]['sha256']) and E[norm]['kind']==SOURCE,'exact two raw readers, register and normalized source required')
    raw=read(E,source);mode=source_mode(raw);text,chapter=source_text(raw,mode)
    d=W.exact_json(read(E,norm),'normalized source');need(d==derive_source(E,source),'normalized source differs from independently selected raw bytes')
    need(source in {x['id'] for x in E[norm]['parents']},'normalized source was not directly derived from this exact raw source')
    reg=W.exact_json(read(E,register),'reader register');r=W.exact_json(read(E,review),'review') if review else None
    comp=RD.compare(text,[read(E,i) for i in readers],reg,review=r,chapter_request=chapter);return comp['reading']
def entries(c):
    m,S=WG.snapshot(c);a=S[c.id][0];need(all(type(b.get('draft')) is bool for b,p in S.values()),'exact literal boolean draft state required for all registered source ancestry')
    E={i:dict(path=p,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draft=b['draft'],draws=b.get('draws')) for q in a['parents'] for i in [q['id']] for b,p in [S[i]]}
    return m,S,a,E
def row(c,rule,v,msg,kind='measured'):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact selected source/independent raw reading normalization, no permission or semantic approval',evidence=dict(kind=kind,source='actual immutable selected story, independent reader pair and register replay',checker='studio/source_normalization.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def _rows(m,ids):
    A=m.d['artifacts'];need(all(type(A[i].get('draft')) is bool for i in ids),'exact literal boolean draft state required for current source roles');return {i:dict(path=str(m.file(i).resolve()),kind=A[i]['kind'],version=A[i]['version'],fingerprint=A[i]['fp'],sha256=A[i]['sha256'],parents=A[i]['parents'],draft=A[i]['draft'],draws=A[i].get('draws')) for i in ids}
def _direct(m,i):return [x['id'] for x in m.d['artifacts'][i]['parents'] if m.d['artifacts'][x['id']]['kind']!='code']
def _merge_ledger(c,m):
    ledger=c.m.ledger();current=m.ledger();need(all(ledger.get(e,h)==h for e,h in current.items()),'current signed event replay ledger conflicts with caller snapshot');ledger.update(current)
def _source_proof(c,m,E,*,diagnostic):
    from series import chapter_source_record as CSR,source_integrity as SI
    from gateset import Ctx
    if not diagnostic:need(m.source_ok(),'production source scope requires current signed owner authority')
    raw=[i for i,x in E.items() if x['kind']=='data'];records=[i for i,x in E.items() if x['kind'] in (CSR.KIND,SI.KIND)];need(len(raw)==1 and len(records)<=1 and all(x['kind'] in ('data','code',CSR.KIND,SI.KIND) for x in E.values()),'exact one raw source and current chapter-source role only')
    rid=raw[0]
    if records:
        ri=records[0];a=E[ri];need(diagnostic or not a['draft'],'production source cannot use draft chapter source replay')
        d=W.exact_json(read(E,ri),'chapter source replay metadata');p=E[rid];want=dict(id=rid,version=p['version'],fingerprint=p['fingerprint'],sha256=p['sha256'])
        integrity=a['kind']==SI.KIND
        if integrity:
            need(diagnostic is True and a['draft'] is True and d.get('format')==SI.RULES and d.get('reader_preparation_eligible') is True,'source integrity is draft reader preparation only; unresolved source or production role refused')
            source=d['source_replay'];checker=SI.gate
        else:source=d;checker=CSR.gate
        need(source.get('package')==want and rid in {x['id'] for x in a['parents']},'selected source replay record names a foreign/stale package')
        F=checker(Ctx(c.root,c.project,m.file(ri),m=m,id=ri));need(F and all(f['verdict']=='PASS' for f in F),'current original source authorization or integrity failed')
    # A canonical chapter package is not itself permission. Typed text has
    # no chapter record; chapter requires direct replay, or draft integrity
    # only for isolated reader preparation. Integrity never enters production.
    b=read(E,rid);mode=source_mode(b);need((mode=='chapter-package')==bool(records),'chapter package requires exact current selected chapter source record; typed text forbids unrelated chapter record')
    return rid,derive_source(E,rid)
def _review(m,src,R,ledger=None):
    from plan import planner as PP,schema as X
    from studio import signer as SG
    need(R.get('recorded_as')=='live' and len(R.get('readers',[]))==2 and not R['unresolved'],'fixture, unresolved or missing independent reader results cannot become production')
    # The review signature covers the exact comparison ledger, not the
    # duration or later art. Rebuild the deterministic plan's reading subject.
    P=PP.make(src,reading=R,delivery_rates=(24,48,60));review=P['reader'].get('review');stamp=review.get('signed') if isinstance(review,dict) else None
    need(not P['unresolved'] and isinstance(stamp,dict) and review.get('decision')=='accept' and isinstance(review.get('reason'),str) and len(review['reason'].strip())>=8,'exact independent enrolled reading review required')
    need(X.name_of(stamp.get('by')) not in {X.name_of(x['name']) for x in R['readers']},'reviewer is one of the readers')
    facts=X.review_facts(X.review_subject(P),review,stamp,SG.NS)
    need(SG.verify(facts,stamp.get('sig'),m.trust,'reviewer')=='reviewer','actual independently enrolled reviewer required; owner authority is not reader review')
    if ledger is not None:
        why=SG.counts(facts,stamp.get('sig'),m.trust,'reviewer',ledger);need(not why,why)
    return True
def selected_work_orders(project,artifacts,E,norm):
    from studio import reader_work_orders as RO
    orders=[i for i,x in E.items() if x['kind']==RO.KIND]
    # A selected work-order route is not optional once an exact current set
    # exists for this version of the normalized source. Old work-order records
    # for another source/version do not silently force unrelated jobs.
    want=dict(id=norm,version=E[norm]['version'],fp=E[norm]['fingerprint'],sha256=E[norm]['sha256'])
    declared=[o['id'] for st in project.get('stages',[]) if st.get('run')==['{py}','studio/source_normalization.py',RO.KIND] and norm in st.get('inputs',[]) for o in st.get('makes',[]) if o.get('kind')==RO.KIND]
    matching=[i for i,a in artifacts.items() if a['kind']==RO.KIND and want in a['parents']]
    need(len(orders)<=1 and (not (matching or declared) or len(orders)==1) and (not orders or orders[0] in matching) and (not declared or len(declared)==1 and orders==declared),'exact declared reader work order must be directly selected; omitted, guard-only, ambiguous or foreign job scope')
    return orders
def _reading_proof(c,m,E,*,diagnostic):
    n=[i for i,x in E.items() if x['kind']==SOURCE];need(len(n)==1,'exact one normalized source')
    norm=n[0];need(diagnostic or not E[norm]['draft'],'production reading cannot use draft normalized source')
    source_entries=_rows(m,_direct(m,norm));rid,src=_source_proof(c,m,source_entries,diagnostic=diagnostic)
    need(rid in E and E[rid]['kind']=='data','exact original raw source must be independently selected')
    need(W.exact_json(read(E,norm),'normalized source')==src,'normalized source not from exact current original source')
    from studio import reader_attestation as RA,reader_work_orders as RO
    orders=selected_work_orders(c.project,m.d['artifacts'],E,norm)
    if orders:
        from gateset import Ctx
        F=RO.gate(Ctx(c.root,c.project,m.file(orders[0]),m=m,id=orders[0]));need(F and all(f['verdict']=='PASS' for f in F),'selected exact current reader work order failed replay');need(diagnostic or not E[orders[0]]['draft'],'production reading cannot use diagnostic work order')
    from studio import reader_commit_reveal as CR
    readers=[];reg=[];review=[];attest=[]
    for i,x in E.items():
        if i in (norm,rid,*orders) or x['kind']=='code':continue
        if x['kind']==CR.REGISTER_KIND:reg.append(i);continue
        if x['kind'] in (CR.REVEAL_SET,CR.COMPARISON_KIND):continue
        need(x['kind']=='data','foreign reader role');v=W.exact_json(read(E,i),'reader or register/review');fmt=v.get('format') if isinstance(v,dict) else None
        if fmt==RD.FORMAT:readers.append(i)
        elif fmt==RD.REGISTER:reg.append(i)
        elif fmt=='reading-review-1':review.append(i)
        elif fmt==RA.FORMAT:attest.append(i)
        else:raise ValueError('unknown or foreign raw reader role')
    need(len(reg)==1 and len(readers)==2 and len(review)<=1 and len(attest)<=1,'missing or ambiguous independent reader/register/review/accountability roles')
    protocol=CR.selected_binding(c,m,orders[0] if orders else None,E,readers);need((protocol is None)==(E[reg[0]]['kind']=='data'),'standard reader register must be the exact selected typed revealed register when protocol is current')
    R=derive_reading(E,rid,norm,readers,reg[0],review[0] if review else None,protocol=protocol)
    if not diagnostic:
        need(len(review)==len(attest)==1,'production independent reader accountability signatures and review required')
        ledger=dict(c.m.ledger());current=m.ledger();need(all(ledger.get(e,h)==h for e,h in current.items()),'current signed event replay ledger conflicts with caller snapshot');ledger.update(current);_review(m,src,R,ledger)
        RA.verify(m,W.exact_json(read(E,attest[0]),'reader accountability'),rid,reg[0],readers,review[0],ledger=ledger,work_order=orders[0] if orders else None,protocol=protocol,ctx=c)
        c.m.ledger().update(ledger)
    return src,R

def source_gate(c):
    try:
        m,S,a,E=entries(c);need(a['kind']==SOURCE,'wrong source record');_,want=_source_proof(c,m,E,diagnostic=a['draft'])
        d=W.exact_json(c.file.read_bytes(),'source record');need(d==want,'normalized source differs from raw input')
        need(WG.snapshot(c)[1]==S,'scope changed during replay');_merge_ledger(c,m)
        return [row(c,'SN-01','PASS','exact normalized source and original selected raw bytes matched; diagnostic source integrity does not authorize production' if any(x['kind']=='chapter-source-integrity' for x in E.values()) else 'exact normalized source and original selected raw bytes/current chapter authority matched')]
    except (Exception,SystemExit) as e:return [row(c,'SN-01','FAIL',e)]
def reading_gate(c):
    try:
        m,S,a,E=entries(c);need(a['kind']==READING,'wrong independent reading record');src,want=_reading_proof(c,m,E,diagnostic=a['draft'])
        need(W.exact_json(c.file.read_bytes(),'reading record')==want,'normalized reading differs from independent raw comparison')
        need(WG.snapshot(c)[1]==S,'scope changed during comparison')
        F=[row(c,'SN-02','PASS','actual exact independently registered reader comparison and source provenance rederive')]
        if a['draft']:F.append(row(c,'SN-03','NEEDS REVIEW','diagnostic/historical reading is not production reader accountability; actual blind timing remains procedural','declared'))
        else:F.append(row(c,'SN-03','PASS','two distinct enrolled accountable reading keys and distinct independently enrolled reviewer, exact registered source scope and replay verified; blind timing not mechanically proved'))
        return F
    except (Exception,SystemExit) as e:return [row(c,'SN-02','FAIL',e)]

MODES={'normalize-source':(SOURCE,'story-source.json'),'normalize-reading':(READING,'story-reading.json'),'compile-plan':('plan-2','plan.json'),'reader-work-orders':('reader-work-orders','reader-work-orders.json')}
def declaration(mode,o):
    need(mode in MODES and type(o) is dict and set(o)=={'id','kind','path'} and (o['kind'],o['path'])==MODES[mode],'exact trusted normalized source/reading declaration required')
def stage(m,root,project,selected,guards,output,declared,*,mode,diagnostic=True):
    from finish import production_cel_worker as CW,production_cels as PC
    declaration(mode,declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}','studio/source_normalization.py',mode]]
    ids=[i for i in selected if rec[i][1]['kind']!='code'];need(len(hits)==1 and bool(hits[0].get('diagnostic'))==diagnostic and ids==hits[0].get('inputs'),'exact ordinary selected normalization roles required')
    if not diagnostic:PC.approved(c,live,[*selected,*guards])
    def derive(current):
        E=_rows(current,ids)
        if mode=='reader-work-orders':
            from studio import reader_work_orders as RO
            return RO.derive(c,current,E,diagnostic=diagnostic)
        if mode=='compile-plan':
            from studio import plan_compilation as AP
            return AP.derive(c,current,E,diagnostic=diagnostic)
        return _source_proof(c,current,E,diagnostic=diagnostic)[1] if mode=='normalize-source' else _reading_proof(c,current,E,diagnostic=diagnostic)[1]
    d=derive(live);raw=W.canon(d,ascii=False)+b'\n';out=declared['path']
    def fresh():
        now,ctx,records=CW.selected_tree(live,root,project,selected,guards);need(records==rec and derive(now)==d,'source permission, reading review or normalization input changed')
        if not diagnostic:PC.approved(ctx,now,[*selected,*guards])
    fresh();W.atomic_output(p,{out:raw});f=p/out
    try:fresh();need(f.is_file() and not f.is_symlink() and f.read_bytes()==raw,'staged normalization changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=mode,output=dict(declared,sha256=W.sha(raw)),diagnostic=diagnostic,production_release=False)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--source',required=True);p.add_argument('--normalize');p.add_argument('--reader',action='append',default=[]);p.add_argument('--register');p.add_argument('--review');p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        need(a.diagnostic,'source normalization factory draft scope required');path,h,E=W.snapshot(a.inputs)
        need(source_mode(read(E,a.source))=='typed-text','canonical chapter source must use trusted current source replay coordinator')
        if a.normalize:
            d=derive_reading(E,a.source,a.normalize,a.reader,a.register,a.review);name='reading.json'
        else:d=derive_source(E,a.source);name='source.json'
        W.fresh(path,h,E);W.atomic_output(Path(a.output),{name:W.canon(d,ascii=False)+b'\n'})
    except (Exception,SystemExit) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
REGISTRY=[dict(id=i,family='source-normalization',purpose=p,applies_to=['studio'],inputs=['story-source-1','reading-1','chapter-reader-package-1','story-reading-1'],unit='item',tolerance='exact registered raw bytes and normalization replay',tolerance_source='source and actual independent reader comparison',department='planning',severity='blocking',checker='studio/source_normalization.py:'+fn,controls=['source_normalization:test_actual_normalized_factory','source_profile_routes:test_approved_only_ordinary_normalization_and_independent_review','source_profile_routes:test_source_profile_scope_matches_actual_registered_chapter_route'],faults=['source_normalization:test_stale_or_guard_only_source','source_profile_routes:test_source_profile_scope_matches_actual_registered_chapter_route','source_profile_routes:test_approved_only_ordinary_normalization_and_independent_review','reader_attestation:test_current_exact_accountability_and_replay','reader_attestation:test_distinct_enrolled_key_not_free_text_alias_or_owner','reader_attestation:test_cross_project_scope_and_unenrolled_reader']) for i,p,fn in [('SN-01','exact independently selected raw source normalization','source_gate'),('SN-02','exact independent raw reader comparison','reading_gate'),('SN-03','fixture/unresolved reading cannot become production agreement','reading_gate')]]
if __name__=='__main__':raise SystemExit(main())
