"""Two-phase accountable reader commitment/reveal. No provider or approval.

Each enrolled reader signs only the exact addressed response hash in phase 1.
The second phase proves both readers possessed the canonical signed commitment
set before signing a matching reveal. Only after both reveal stamps validate
is the raw pair decoded/compared. This is a local protocol, not proof of blind
human/model behaviour or a trusted external timestamp service.
"""
import datetime,uuid
from pathlib import Path
from motion import worker as W
from plan import readings as RD
from studio import signer as SG,reader_attestation as RA,reader_work_orders as RO,source_normalization as SN
from world import state_gate as WG
RULES='reader-commit-reveal-1';COMMIT='reader-commitment-1';REVEAL='reader-reveal-1';COMMIT_SET='reader-commitment-set';REVEAL_SET='reader-reveal-set';MODES=(COMMIT_SET,REVEAL_SET)
PATHS={COMMIT_SET:COMMIT_SET+'.json',REVEAL_SET:REVEAL_SET+'.json'}

def need(ok,why):
    if not ok:raise ValueError(why)
def now():return datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00','Z')
def moment(v):
    need(isinstance(v,str) and v.endswith('Z'),'explicit UTC timestamp required')
    try:t=datetime.datetime.fromisoformat(v[:-1]+'+00:00')
    except (ValueError,OverflowError):raise ValueError('invalid UTC timestamp')
    need(t.utcoffset()==datetime.timedelta(0),'UTC timestamp required');return t

def pin(m,i,kind=None):
    from manifest import record_fingerprint
    a=m.d['artifacts'].get(i);need(a and type(a.get('draft')) is bool and not a['draft'] and (kind is None or a['kind']==kind),'exact current non-draft registered role required: '+str(i));p=m.file(i)
    need(p.is_file() and not p.is_symlink() and record_fingerprint(a)==a['fp'] and W.sha(p.read_bytes())==a['sha256'],'current reader protocol artifact changed: '+str(i))
    return dict(id=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])

def current(c,m,order_id):
    from gateset import Ctx
    p=pin(m,order_id,RO.KIND);need(m.source_ok(),'current exact signed owner source scope required')
    F=RO.gate(Ctx(c.root,c.project,m.file(order_id),m=m,id=order_id));need(F and all(x['verdict']=='PASS' for x in F),'current exact reader work order gate failed')
    d=W.exact_json(m.file(order_id).read_bytes(),'current reader work order');need(d['scope']==RA.scope(m) and d['source']==dict(**RA.pin(m,d['source']['id']),kind='data'),'foreign work order/source scope')
    jobs=d['jobs'];need(type(jobs) is list and len(jobs)==2 and len({j['id'] for j in jobs})==2 and len({RA.principal_identity(j['reader']) for j in jobs})==2 and all(j['provider_authorized'] is False for j in jobs),'exact two separate addressed work order jobs required')
    for j in jobs:need(W.sha(RO.payload(d,j['id']))==d['request_sha256'],'individual job request bytes changed')
    return dict(scope=d['scope'],work_order=p,source=d['source'],request_sha256=d['request_sha256'],request_seal=d['request']['request_sha256'],source_sha256=d['request']['source_sha256']),d

def commit_body(C,job,response_sha256):
    need(W.ishex(response_sha256),'exact raw response SHA-256 required')
    return dict(format=COMMIT,**C,job_id=job['id'],reader=job['reader'],reader_kind=job['kind'],response_sha256=response_sha256)

def signed_facts(body,stamp,phase):
    need(phase in ('commitment','reveal'),'unknown reader signing phase');p=body['work_order']
    return SG.facts('independent-reader-'+phase,project=body['scope']['project'],artifact=p['id'],version=p['version'],fingerprint=p['fingerprint'],sha256=p['sha256'],gate='RCR-01' if phase=='commitment' else 'RCR-02',rule_version=RULES,decision='seal-exact-addressed-'+phase,evidence=SG.digest(body),signer=stamp['by'],key_id=stamp['key_id'],event=stamp['event'],time=stamp['time'])

def signing_commitment(c,m,order_id,job_id,response_sha256):
    """Unsigned recipe; caller may hand it to that enrolled reader only."""
    C,d=current(c,m,order_id);j=[j for j in d['jobs'] if j['id']==job_id];need(len(j)==1,'foreign addressed job');return commit_body(C,j[0],response_sha256)

def sign_for_test_or_explicit_reader(body,signer,phase,*,at=None):
    """Explicit signer-provided signing convenience; never called by runner."""
    need(signer.principal==body['reader'],'signer must exactly match addressed reader');z=dict(by=signer.principal,key_id=signer.id,event=uuid.uuid4().hex,time=at or now());moment(z['time']);return dict(body,signed=dict(z,sig=signer.sign(SG.canon(signed_facts(body,z,phase)))))

def verify_doc(doc,body,m,phase,seen,used_events,at,after):
    need(type(doc) is dict and set(doc)==set(body)|{'signed'} and all(doc[k]==v for k,v in body.items()),'malformed, foreign or changed exact '+phase+' subject')
    z=RA.signed(doc['signed']);need(z['by']==body['reader'],'signer principal differs from addressed reader');t=moment(z['time']);need(after<=t<=at,'signed '+phase+' clock predates required phase or lies in future')
    need(z['event'] not in used_events,'same signed event used in multiple reader operations');owner=m.d.get('source',{});need(not owner.get('sig') or owner.get('key_id')!=z['key_id'] and RA.principal_identity(owner.get('by'))!=RA.principal_identity(z['by']),'owner source signature cannot substitute for independent reader')
    F=signed_facts(body,z,phase);need(SG.verify(F,z['sig'],m.trust,'reader')=='reader','actual separately enrolled independent reader required');why=SG.counts(F,z['sig'],m.trust,'reader',seen);need(not why,why);used_events.add(z['event']);return z

def root_doc(m,i,label):
    p=RA.pin(m,i);raw=m.file(i).read_bytes();need(W.sha(raw)==p['sha256'],'changed raw protocol document');return p,W.exact_json(raw,label)

def merge_events(ledger,seen):
    need(type(ledger) is dict and all(ledger.get(k,v)==v for k,v in seen.items()),'signed reader protocol event replay conflicts with recorded decision');ledger.update(seen)

def protocol_slot(C,phase,job=None):
    # Namespaced slots share the durable manifest decision ledger but cannot
    # collide with enrolled signed event IDs (which must be 32 hex digits).
    return 'rcr:'+phase+':'+SG.digest(dict(scope=C['scope'],work_order=C['work_order'],job=job))

def freeze_slot(seen,C,phase,value,job=None):
    k=protocol_slot(C,phase,job);need(seen.get(k,value)==value,'first exact reader protocol '+phase+' slot is immutable; changed decision requires a new addressed work order');seen[k]=value

def time_prefix(C,phase):return protocol_slot(C,'accepted-time:'+phase)+':'
def recover_time(ledger,C,phase):
    """Recover original trusted coordinator timestamp from durable slots.
    The ISO value lives in a namespaced key; all ledger values stay SHA-256.
    A partial, conflicting or malformed journal cannot silently choose now()."""
    prefix=time_prefix(C,phase);matches=[k for k in ledger if isinstance(k,str) and k.startswith(prefix)];pair=protocol_slot(C,phase)
    need(len(matches)<=1 and bool(matches)==(pair in ledger),'reader protocol acceptance journal is partial or ambiguous')
    if not matches:return None
    key=matches[0];t=key[len(prefix):];moment(t);need(ledger[key]==SG.digest(dict(scope=C['scope'],work_order=C['work_order'],phase=phase,accepted_at=t)),'reader protocol acceptance timestamp journal was changed');return t

def freeze_time(seen,C,phase,accepted_at):
    old=recover_time(seen,C,phase);need(old is None or old==accepted_at,'first exact accepted reader protocol timestamp is immutable')
    seen[time_prefix(C,phase)+accepted_at]=SG.digest(dict(scope=C['scope'],work_order=C['work_order'],phase=phase,accepted_at=accepted_at))

def stage_acceptance_time(c,m,mode,ids):
    if mode==COMMIT_SET:
        C,_=current(c,m,ids[0]);phase='pair'
    elif mode==REVEAL_SET:
        _,C=commit_selected(c,m,ids[0],checked_at=now(),ledger=dict(m.ledger()));phase='reveal-pair'
    else:return now() # separate deterministic outputs do not use new time
    t=recover_time(m.ledger(),C,phase);return t if t is not None else now()

def commitment_set(c,m,order_id,commit_ids,*,accepted_at,checked_at,ledger):
    """Phase 1 verifies only hash commitment documents, not response bytes."""
    C,d=current(c,m,order_id);at=moment(accepted_at);need(at<=moment(checked_at),'commit-set acceptance clock is in future');order_at=moment(m.d['artifacts'][order_id]['registered']);need(order_at<=at,'acceptance predates registered addressed work order')
    need(type(commit_ids) in (list,tuple) and len(commit_ids)==2 and len(set(commit_ids))==2 and order_id not in commit_ids,'exact two distinct root commitment document artifacts');by={j['id']:j for j in d['jobs']};rows=[];seen=dict(m.ledger());merge_events(seen,ledger);events=set();keys=set();names=set();responses=set()
    for i in commit_ids:
        p,doc=root_doc(m,i,'signed reader response commitment');need(isinstance(doc,dict) and doc.get('job_id') in by,'foreign commitment job')
        b=commit_body(C,by[doc['job_id']],doc.get('response_sha256'));z=verify_doc(doc,b,m,'commitment',seen,events,at,order_at)
        who=RA.principal_identity(z['by']);need(who not in names and z['key_id'] not in keys and b['response_sha256'] not in responses,'same/aliased reader, reused signing key or copied raw response commitment')
        freeze_slot(seen,C,'commitment',SG.digest(doc),b['job_id']);keys.add(z['key_id']);names.add(who);responses.add(b['response_sha256']);rows.append(dict(document=p,commitment=doc))
    need({r['commitment']['job_id'] for r in rows}==set(by),'incomplete addressed job commitment roster');rows.sort(key=lambda r:r['commitment']['job_id'])
    result=dict(format=RULES,kind=COMMIT_SET,**C,accepted_at=accepted_at,commitments=rows,authority='TWO_CURRENT_SIGNED_RESPONSE_HASHES_ONLY_NO_RAW_REVEAL',blind_timing_proved=False,semantic_approved=False,provider_authorized=False,production_release=False);result['pair_sha256']=SG.digest(result);freeze_time(seen,C,'pair',accepted_at);freeze_slot(seen,C,'pair',result['pair_sha256']);merge_events(ledger,seen);return result

def commit_selected(c,m,record_id,*,checked_at,ledger):
    """Current registered phase-one artifact, independently replayed before phase two."""
    from gateset import Ctx
    p=pin(m,record_id,COMMIT_SET);cc=Ctx(c.root,c.project,m.file(record_id),m=m,id=record_id);fresh,S=WG.snapshot(cc);a=S[record_id][0];need(all(S[r['id']][0]['kind']=='code' for r in a.get('guard_parents',[])),'commitment set guard may only contain code')
    ids=[r['id'] for r in a['parents'] if S[r['id']][0]['kind']!='code'];need(len(ids)==3 and S[ids[0]][0]['kind']==RO.KIND and all(S[i][0]['kind']=='data' for i in ids[1:]),'exact current work order and two commitment docs selected directly')
    doc=W.exact_json(m.file(record_id).read_bytes(),'committed phase one');seen=dict(ledger);wanted=commitment_set(cc,fresh,ids[0],ids[1:],accepted_at=doc['accepted_at'],checked_at=checked_at,ledger=seen)
    need(doc==wanted and WG.snapshot(cc)[1]==S,'registered phase-one commitment set differs or became stale');durable=fresh.d.get('events',{});need(durable.get(protocol_slot(doc,'pair'))==doc['pair_sha256'] and all(durable.get(protocol_slot(doc,'commitment',x['commitment']['job_id']))==SG.digest(x['commitment']) and durable.get(x['commitment']['signed']['event'])==seen[x['commitment']['signed']['event']] for x in doc['commitments']),'phase-one pair and reader commitments must be durably accepted before issuing a reveal');merge_events(ledger,seen);return p,doc

def reveal_body(commit_pin,commit_set,commitment):
    return dict(format=REVEAL,**{k:commitment[k] for k in ('scope','work_order','source','request_sha256','request_seal','source_sha256','job_id','reader','reader_kind','response_sha256')},commitment_set=commit_pin,pair_sha256=commit_set['pair_sha256'],commitment_sha256=SG.digest(commitment))

def signing_reveal(c,m,record_id,job_id,*,checked_at=None):
    """Unsigned reveal recipe requires the exact already-registered commitment pair."""
    p,d=commit_selected(c,m,record_id,checked_at=checked_at or now(),ledger=dict(m.ledger()));r=[x['commitment'] for x in d['commitments'] if x['commitment']['job_id']==job_id];need(len(r)==1,'foreign reveal job');return reveal_body(p,d,r[0])

def verify_reveals(c,m,commit_id,reveal_ids,*,accepted_at,checked_at,ledger):
    """Both signed reveals are verified without opening any response document."""
    checked=moment(checked_at);at=moment(accepted_at);need(at<=checked,'reveal acceptance clock in future');seen=dict(ledger);p,d=commit_selected(c,m,commit_id,checked_at=checked_at,ledger=seen)
    rows=d['commitments'];by={r['commitment']['job_id']:r['commitment'] for r in rows};after=max(moment(d['accepted_at']),moment(m.d['artifacts'][commit_id]['registered']),*(moment(r['commitment']['signed']['time']) for r in rows));need(after<at,'reveal acceptance must postdate both signed commitments and registered accepted pair')
    need(type(reveal_ids) in (list,tuple) and len(reveal_ids)==2 and len(set(reveal_ids))==2 and not set(reveal_ids)&{r['document']['id'] for r in rows},'exact distinct reveal documents after commitment pair');events={r['commitment']['signed']['event'] for r in rows};returned=[]
    for i in reveal_ids:
        q,doc=root_doc(m,i,'signed reader response reveal');need(isinstance(doc,dict) and doc.get('job_id') in by,'foreign reveal job');b=by[doc['job_id']];want=reveal_body(p,d,b);z=verify_doc(doc,want,m,'reveal',seen,events,at,after)
        need(moment(z['time'])>after and z['key_id']==b['signed']['key_id'] and z['by']==b['signed']['by'],'early reveal or different accountable key from commitment');freeze_slot(seen,d,'reveal',SG.digest(doc),b['job_id']);returned.append(dict(document=q,reveal=doc))
    need({r['reveal']['job_id'] for r in returned}==set(by),'incomplete/duplicate reveal job roster');returned.sort(key=lambda r:r['reveal']['job_id']);merge_events(ledger,seen);return p,d,returned

def revealed_pair(c,m,commit_id,reveal_ids,response_ids,*,accepted_at,checked_at,ledger,read_response=None):
    """After both phases verify, open exact raw pair. Hashes alone never become
    a reading. `read_response` optional diagnostic callback for testable order;
    returned bytes still must match exact actual registered root data/hash.
    """
    seen=dict(ledger);p,d,rows=verify_reveals(c,m,commit_id,reveal_ids,accepted_at=accepted_at,checked_at=checked_at,ledger=seen)
    need(type(response_ids) in (list,tuple) and len(response_ids)==2 and len(set(response_ids))==2 and not set(response_ids)&({r['document']['id'] for r in rows}|{r['document']['id'] for r in d['commitments']}|{d['source']['id'],commit_id,d['work_order']['id']}),'exact two distinct raw response roots after both signed reveals')
    _,order=current(c,m,d['work_order']['id']);q=order['request'];text=q['text'];chapter=q if order['source_mode']=='chapter-package' else None;by={r['reveal']['response_sha256']:r['reveal'] for r in rows};pin_by=[];raw_by={}
    for i in response_ids:
        rp=RA.pin(m,i);need(rp['sha256'] in by,'raw response hash not in exact committed/revealed pair');raw=read_response(i) if read_response is not None else m.file(i).read_bytes();need(type(raw) is bytes and W.sha(raw)==rp['sha256'],'supplied raw response differs from committed bytes');r=by[rp['sha256']]
        v=RD.load(raw,text,chapter_request=chapter);need(v['recorded_as']=='live' and v['reader']==r['reader'] and v['kind']==r['reader_kind'],'raw response identity/kind differs from addressed signed roles');com=next(x['commitment'] for x in d['commitments'] if x['commitment']['job_id']==r['job_id']);need(moment(m.d['artifacts'][d['work_order']['id']]['registered'])<=moment(v['made_at'])<=moment(com['signed']['time']),'raw response claims creation before addressed work order or after its commitment');raw_by[r['job_id']]=raw;pin_by.append(dict(job_id=r['job_id'],reader=r['reader'],input=rp))
    need(set(raw_by)=={r['reveal']['job_id'] for r in rows},'raw committed response roster incomplete or duplicate');pin_by.sort(key=lambda x:x['job_id']);raws=[raw_by[x['job_id']] for x in pin_by]
    # Both exact bytes on record before either is marked opened to comparison.
    reg=RD.new_register(text,chapter_request=chapter)
    for raw in raws:RD.register(reg,raw,text,accepted_at,chapter_request=chapter)
    for raw in raws:RD.opened(reg,W.sha(raw),'studio-commit-reveal-comparator',accepted_at)
    comp=RD.compare(text,raws,reg,review=None,chapter_request=chapter)
    receipt=dict(format=RULES,kind=REVEAL_SET,scope=d['scope'],work_order=d['work_order'],commitment_set=p,pair_sha256=d['pair_sha256'],accepted_at=accepted_at,reveals=rows,responses=pin_by,register_sha256=W.sha(W.canon(reg,ascii=False)+b'\n'),comparison_sha256=W.sha(W.canon(comp,ascii=False)+b'\n'),authority='EXACT_BOTH_SIGNED_REVEALS_AND_RAW_PAIR_COMPARED_NO_SEMANTIC_APPROVAL',blind_timing_proved=False,semantic_approved=False,provider_authorized=False,production_release=False)
    freeze_time(seen,d,'reveal-pair',accepted_at);freeze_slot(seen,d,'reveal-pair',SG.digest(receipt));merge_events(ledger,seen);return receipt,reg,comp

REGISTER_KIND='reader-reveal-register';COMPARISON_KIND='reader-reveal-comparison';MODES=(*MODES,REGISTER_KIND,COMPARISON_KIND)
PATHS.update({REGISTER_KIND:'reader-reveal-register.json',COMPARISON_KIND:'reader-reveal-comparison.json'})
def declaration(mode,o):
    need(mode in MODES and type(o) is dict and set(o)=={'id','kind','path'} and (o['kind'],o['path'])==(mode,PATHS[mode]),'exact reader commitment/reveal coordinator declaration');return o

def derive_selected(c,m,mode,ids,*,accepted_at,checked_at,ledger):
    A=m.d['artifacts'];need(len(ids)==len(set(ids)) and all(i in A and not A[i]['draft'] for i in ids),'exact non-draft direct reader protocol inputs required')
    if mode==COMMIT_SET:
        need(len(ids)==3 and A[ids[0]]['kind']==RO.KIND and all(A[i]['kind']=='data' for i in ids[1:]),'expected direct work order, two commitment documents');return commitment_set(c,m,ids[0],ids[1:],accepted_at=accepted_at,checked_at=checked_at,ledger=ledger)
    if mode==REVEAL_SET:
        need(len(ids)==5 and A[ids[0]]['kind']==COMMIT_SET and all(A[i]['kind']=='data' for i in ids[1:]),'expected direct committed pair, two reveal documents, then two separate raw responses');return revealed_pair(c,m,ids[0],ids[1:3],ids[3:],accepted_at=accepted_at,checked_at=checked_at,ledger=ledger)[0]
    need(mode in (REGISTER_KIND,COMPARISON_KIND) and len(ids)==1 and A[ids[0]]['kind']==REVEAL_SET,'separate register/comparison requires current exact revealed-pair receipt only')
    from gateset import Ctx
    rid=ids[0];rc=Ctx(c.root,c.project,m.file(rid),m=m,id=rid);p=pin(m,rid,REVEAL_SET);live,S=WG.snapshot(rc);a=S[rid][0];need(all(S[z['id']][0]['kind']=='code' for z in a.get('guard_parents',[])),'reveal receipt may have code-only guards');inputs=[z['id'] for z in a['parents'] if S[z['id']][0]['kind']!='code'];need(len(inputs)==5,'exact direct reveal receipt input roles');old=W.exact_json(m.file(rid).read_bytes(),'registered revealed pair receipt');want,reg,comp=revealed_pair(rc,live,inputs[0],inputs[1:3],inputs[3:],accepted_at=old['accepted_at'],checked_at=checked_at,ledger=ledger)
    need(old==want and WG.snapshot(rc)[1]==S,'separately requested register/comparison mismatches live reveal receipt');need(live.d.get('events',{}).get(protocol_slot(old,'reveal-pair'))==SG.digest(old),'phase-two pair must be durably accepted before publishing separate register/comparison');return reg if mode==REGISTER_KIND else comp

def raw_document(d):return W.canon(d,ascii=False)+b'\n'

def stage(m,root,project,selected,guards,output,declared,*,mode,diagnostic=False):
    """Trusted metadata coordinator. Never creates a signature or raw reading.
    Exact durable manifest event ledger must persist through caller runner.
    """
    from finish import production_cel_worker as CW,production_cels as PC
    need(diagnostic is False,'accountable commit/reveal protocol requires non-draft current source roles');declaration(mode,declared)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);need(all(rec[i][1]['kind']=='code' for i in guards),'reader protocol guard inputs may be implementation code only');ids=[i for i in selected if rec[i][1]['kind']!='code'];hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}','studio/reader_commit_reveal.py',mode]];need(len(hits)==1 and hits[0].get('diagnostic',False) is False and hits[0].get('inputs')==ids and not hits[0].get('guard_inputs'),'exact selected reader protocol stage declaration required');PC.approved(c,live,[*selected,*guards])
    accepted_at=stage_acceptance_time(c,live,mode,ids);ledger=dict(m.ledger());d=derive_selected(c,live,mode,ids,accepted_at=accepted_at,checked_at=now(),ledger=ledger);raw=raw_document(d)
    def fresh():
        m1,c1,r1=CW.selected_tree(live,root,project,selected,guards);need(r1==rec,'current reader protocol selected ancestry changed');PC.approved(c1,m1,[*selected,*guards]);need(derive_selected(c1,m1,mode,ids,accepted_at=accepted_at,checked_at=now(),ledger=ledger)==d,'exact current reader protocol replay changed')
    fresh();W.atomic_output(p,{PATHS[mode]:raw});f=p/PATHS[mode]
    try:fresh();need(f.is_file() and not f.is_symlink() and f.read_bytes()==raw,'staged reader protocol record changed');merge_events(ledger,live.ledger());merge_events(m.ledger(),ledger)
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=mode,output=dict(declared,sha256=W.sha(raw)),production_release=False)

def gate(c):
    def row(rule,verdict,why):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=verdict,entity=c.id,shot='all',unit='item',units=[c.id] if verdict=='PASS' else [],missing_units=[] if verdict=='PASS' else [c.id],observed=str(why)[:300],expected='exact current signed two-phase reader protocol; no blind-behaviour proof or semantic approval',evidence=dict(kind='measured',source='live exact addressed current work order, distinct enrolled reader stamps and raw committed pair replay',checker='studio/reader_commit_reveal.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule={COMMIT_SET:'RCR-01',REVEAL_SET:'RCR-02',REGISTER_KIND:'RCR-03',COMPARISON_KIND:'RCR-04'}.get(mode,'RCR-01')
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(mode in MODES and a['draft'] is False and all(S[z['id']][0]['kind']=='code' for z in a.get('guard_parents',[])),'wrong protocol record kind/draft/guard')
        ids=[z['id'] for z in a['parents'] if S[z['id']][0]['kind']!='code'];d=W.exact_json(c.file.read_bytes(),'reader protocol output');ledger=dict(c.m.ledger());merge_events(ledger,m.ledger());want=derive_selected(c,m,mode,ids,accepted_at=d.get('accepted_at',now()),checked_at=now(),ledger=ledger);need(c.file.read_bytes()==raw_document(want) and WG.snapshot(c)[1]==S,'reader protocol record differs from independent current exact replay');merge_events(ledger,m.ledger());merge_events(c.m.ledger(),ledger)
        return [row(rule,'PASS','exact two-phase protocol record replay; no semantic approval, blind timing not mechanically proved')]
    except (Exception,SystemExit) as e:return [row(rule,'FAIL',e)]
REGISTRY=[dict(id=i,family='reader-commit-reveal',purpose=p,applies_to=['studio'],inputs=[RULES],unit='item',tolerance='exact current signed independent reader protocol and raw response hashes; no approval of semantics',tolerance_source='live enrolled reader trust, addressed work order and signed phase-one/phase-two records',department='intake',severity='blocking',checker='studio/reader_commit_reveal.py:gate',controls=['reader_commit_reveal:test_actual_pair'],faults=['reader_commit_reveal:test_phase_faults']) for i,p in [('RCR-01','current distinct reader hash commitments before reveal'),('RCR-02','current signed reveal pair binds prior commitment set and exact raw responses'),('RCR-03','standard register rederived with both registered before openings'),('RCR-04','separate exact independent comparison with no semantic review')]]

BIND_KINDS=(REVEAL_SET,REGISTER_KIND,COMPARISON_KIND)
def protocol_required(m,order_id,project=None):
    """Current registered commitment or exact declared route makes the
    protocol mandatory for this addressed work order, not a selectable waiver.
    Old unrelated work-order versions cannot force/prove current protocol.
    """
    # Native canonical runner stages themselves require the sealed protocol.
    # Omitting the entire declaration and supplying a legacy raw register must
    # not turn a native read into the supplied legacy profile at gate level.
    stages=(project or {}).get('stages',[])
    native=any(st.get('run') in (['{py}','motion/approved_native.py','approved-native-stage'],['{py}','motion/approved_native.py','approved-native-motion'],['{py}','motion/approved_native.py','approved-native-camera']) and not st.get('diagnostic') for st in stages)
    if order_id is None:return native
    A=m.d['artifacts'];a=A[order_id];want=dict(id=order_id,version=a['version'],fp=a['fp'],sha256=a['sha256'])
    actual=[i for i,x in A.items() if x['kind']==COMMIT_SET and want in x['parents']]
    declared=[s for s in (project or {}).get('stages',[]) if s.get('run')==['{py}','studio/reader_commit_reveal.py',COMMIT_SET] and order_id in s.get('inputs',[])]
    need(len(actual)<=1 and len(declared)<=1,'ambiguous first commitment protocol scope for current addressed order');return bool(native or actual or declared)
def binding(c,m,order_id,reveal_id,register_id,comparison_id,response_ids):
    """Exact separate typed outputs, no arbitrary root register or raw-copy
    adoption. This is independently replayed by normalization/accountability.
    """
    from gateset import Ctx
    ids=[reveal_id,register_id,comparison_id];need(len(set(ids))==3 and len(response_ids)==2 and len(set(response_ids))==2 and not set(ids)&set(response_ids),'exact three distinct typed protocol roles and raw pair');A=m.d['artifacts'];pins={k:pin(m,i,k) for k,i in zip(BIND_KINDS,ids)}
    for k,i in zip(BIND_KINDS,ids):
        F=gate(Ctx(c.root,c.project,m.file(i),m=m,id=i));need(F and all(x['verdict']=='PASS' for x in F),'current reader protocol failed exact independent replay: '+k)
    rr=W.exact_json(m.file(reveal_id).read_bytes(),'current revealed pair receipt');wp=pin(m,order_id,RO.KIND);need(rr['work_order']==wp,'revealed pair belongs to different addressed work order')
    need(sorted((RA.pin(m,i) for i in response_ids),key=lambda x:x['id'])==sorted((x['input'] for x in rr['responses']),key=lambda x:x['id']),'revealed raw response pair differs from independently selected readers')
    for i,sha in ((register_id,'register_sha256'),(comparison_id,'comparison_sha256')):
        need([x['id'] for x in A[i]['parents'] if A[x['id']]['kind']!='code']==[reveal_id] and A[i]['sha256']==rr[sha],'separate register/comparison differs from exact revealed pair output')
    return dict(commitment_set=rr['commitment_set'],reveal_set=pins[REVEAL_SET],register=pins[REGISTER_KIND],comparison=pins[COMPARISON_KIND],pair_sha256=rr['pair_sha256'])
def selected_binding(c,m,order_id,E,response_ids):
    """Current declared/registered protocol cannot be omitted or guard-only.
    Legacy unaddressed path cannot opt into an unrelated protocol artifact.
    """
    roles={k:[i for i,x in E.items() if x['kind']==k] for k in BIND_KINDS};required=protocol_required(m,order_id,c.project)
    if not required and not any(roles.values()):return None
    need(order_id is not None and required and all(len(x)==1 for x in roles.values()),'exact declared current commit/reveal receipt, typed register and comparison must be directly selected')
    return binding(c,m,order_id,roles[REVEAL_SET][0],roles[REGISTER_KIND][0],roles[COMPARISON_KIND][0],response_ids)
