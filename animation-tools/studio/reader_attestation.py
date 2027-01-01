"""Accountable independently enrolled readers over exact registered raw bytes.
No provider invocation or enrollment. Signatures prove accountable identities,
not that people/models actually stayed blind during reading. Create is an
explicit signer-supplied helper, never called by a production worker.
"""
import datetime,json,re,uuid
from pathlib import Path
from motion import worker as W
from plan import readings as RD,schema as X
from studio import signer as SG
FORMAT='reading-attestation-set-1';RULES='reader-accountability-1'
HEX=re.compile(r'[0-9a-f]{32}\Z');PRINCIPAL=re.compile(r'[A-Za-z0-9][A-Za-z0-9._@-]{0,63}\Z')
def need(ok,why):
    if not ok:raise ValueError(why)
def principal_identity(s):
    # Conservative alias collision fence: separators and letter case cannot
    # establish independent accountability even if keys differ.
    return ''.join(c for c in str(s).casefold() if c.isalnum())
def scope(m):
    # Deliberate anti-clone binding. A copied/moved/restored project is not
    # a continuation of the original accountable signatures. A new manifest
    # root/file identity requires new current reader/reviewer signatures.
    root=m.root.resolve();st=root.stat();nonce=m.d.get('scope_id');need(isinstance(nonce,str) and HEX.fullmatch(nonce) and m.d['project']==m.project,'current exact project scope identity required')
    return dict(project=m.project,scope_id=nonce,manifest=str(m.path.resolve()),root=str(root),root_dev=st.st_dev,root_ino=st.st_ino)
def pin(m,i):
    from manifest import record_fingerprint,dependency_refs
    a=m.d['artifacts'].get(i);need(a and a['kind']=='data' and not a['draft'] and not dependency_refs(a),'raw non-draft independently supplied root data required: '+str(i))
    p=m.file(i);need(p.is_file() and not p.is_symlink() and W.sha(p.read_bytes())==a['sha256'] and record_fingerprint(a)==a['fp'],'changed registered raw evidence '+i)
    return dict(id=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
def context(m,source,register,readers,review,work_order=None,*,protocol=None,ctx=None):
    ids=[source,register,*readers,review];need(len(readers)==2 and len(set(ids))==5,'exact distinct raw source, register, reader pair and review')
    r=[]
    for i in readers:
        p=pin(m,i);d=W.exact_json(m.file(i).read_bytes(),'raw independent reading');name=d.get('reader')
        need(d.get('format')==RD.FORMAT and d.get('recorded_as')=='live' and isinstance(name,str) and PRINCIPAL.fullmatch(name),'accountable live raw reader principal required')
        r.append(dict(input=p,name=name))
    need(len({principal_identity(x['name']) for x in r})==2,'reader names are aliases, not distinct')
    doc=W.exact_json(m.file(review).read_bytes(),'exact semantic review');s=doc.get('signed');need(doc.get('format')=='reading-review-1' and isinstance(s,dict) and PRINCIPAL.fullmatch(str(s.get('by',''))),'exact signed semantic reviewer required')
    from studio import reader_commit_reveal as CR
    required=CR.protocol_required(m,work_order,ctx.project if ctx is not None else None)
    need(not required or protocol is not None,'current addressed work order requires exact signed commitment/reveal protocol')
    if protocol is not None:
        need(ctx is not None and work_order is not None and required and isinstance(protocol,dict) and protocol.get('register',{}).get('id')==register,'typed signed protocol requires actual current addressed work order and separate register')
        exact=CR.binding(ctx,m,work_order,protocol['reveal_set']['id'],register,protocol['comparison']['id'],readers);need(exact==protocol,'foreign/stale signed reader protocol binding')
        reg=exact['register']
    else:reg=pin(m,register)
    C=dict(scope=scope(m),source=pin(m,source),register=reg,review=pin(m,review))
    if protocol is not None:C['protocol']=exact
    if work_order is not None:
        from manifest import record_fingerprint
        from studio import reader_work_orders as RO
        a=m.d['artifacts'].get(work_order);need(a and a['kind']==RO.KIND and a.get('draft') is False,'exact current non-draft registered reader work order required')
        p=m.file(work_order);need(p.is_file() and not p.is_symlink() and W.sha(p.read_bytes())==a['sha256'] and record_fingerprint(a)==a['fp'],'changed exact registered work order')
        d=W.exact_json(p.read_bytes(),'current work orders');need(d.get('scope')==C['scope'] and d.get('source')==dict(**C['source'],kind='data') and d.get('format')==RO.RULES and d.get('provider_authorized') is False and d.get('blind_timing_proved') is False and d.get('accountability_recorded') is False,'foreign or improperly approved work order source scope')
        q=d['request'];chapter=q if d['source_mode']=='chapter-package' else None
        from series.source_text import source_text
        text,expected=source_text(m.file(source).read_bytes(),d['source_mode']);need(q==(expected if expected is not None else RD.request(text)),'work order request differs from exact registered original source')
        jobs=d['jobs'];need(type(jobs) is list and len(jobs)==2 and {j['reader'] for j in jobs}=={x['name'] for x in r},'work order reader identity differs from returned raw pair')
        for row in r:
            j=next(j for j in jobs if j['reader']==row['name']);doc=RD.load(m.file(row['input']['id']).read_bytes(),text,chapter_request=chapter);need(doc['reader']==j['reader'] and doc['kind']==j['kind'] and doc['recorded_as']=='live' and W.sha(RO.payload(d,j['id']))==d['request_sha256'],'raw result differs from exact addressed reader work order');row.update(job_id=j['id'],request_sha256=d['request_sha256'])
        C['work_order']=dict(id=work_order,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
    return C,sorted(r,key=lambda a:a['input']['id']),s

def facts(C,row,stamp,review_rows=None):
    # Bind an accountable receipt to its exact project and exact registered
    # input. Reader need not inspect the other raw response contents.
    is_review=review_rows is not None;payload={**C,'identity':row,'role':'reviewer' if is_review else 'reader'}
    if is_review:payload['attested_readers']=review_rows
    else:payload.pop('review') # review happens later, never required to read it
    p=C['review'] if is_review else row['input']
    return SG.facts('reader-accountability-review' if is_review else 'reader-accountability-reading',project=C['scope']['project'],artifact=p['id'],version=p['version'],fingerprint=p['fingerprint'],sha256=p['sha256'],gate='SN-03',rule_version=RULES,decision='attest-exact-source-reading-scope',evidence=SG.digest(payload),signer=stamp['by'],key_id=stamp['key_id'],event=stamp['event'],time=stamp['time'])
def stamp(signer,make):
    z=dict(by=signer.principal,key_id=signer.id,event=uuid.uuid4().hex,time=datetime.datetime.now(datetime.timezone.utc).isoformat().replace('+00:00','Z'))
    return dict(z,sig=signer.sign(SG.canon(make(z))))
def create(m,source,register,readers,review,reader_signers,review_signer,*,work_order=None,protocol=None,ctx=None):
    """Explicit signing helper with separately supplied authorized signers.
    It never creates keys, enrolls roles, signs source permission, or invokes
    any provider. Actual worker only uses verify, not this helper.
    """
    C,rows,semantic=context(m,source,register,readers,review,work_order,protocol=protocol,ctx=ctx);need(len(reader_signers)==2,'two separate accountable signers required');sign={s.principal:s for s in reader_signers}
    need(set(sign)=={x['name'] for x in rows},'signer principal must exactly match raw reading identity')
    RR=[dict(**r,signed=stamp(sign[r['name']],lambda z:facts(C,r,z))) for r in rows];q=dict(name=semantic['by']);need(review_signer.principal==q['name'] and review_signer.id==semantic['key_id'],'accountable reviewer must be exact same owner of semantic review key')
    return dict(format=FORMAT,**C,readers=RR,reviewer=dict(**q,signed=stamp(review_signer,lambda z:facts(C,q,z,RR))))
def signed(s):
    need(type(s) is dict and set(s)=={'by','key_id','event','time','sig'} and all(isinstance(x,str) and x for x in s.values()) and bool(PRINCIPAL.fullmatch(s['by'])) and bool(HEX.fullmatch(s['event'])),'malformed exact accountable signature')
    try:t=datetime.datetime.fromisoformat(s['time'].replace('Z','+00:00'));need(t.tzinfo is not None and t.utcoffset()==datetime.timedelta(0),'accountable timestamp must be UTC')
    except (ValueError,OverflowError):raise ValueError('malformed accountable timestamp')
    return s

def verify(m,bundle,source,register,readers,review,*,ledger,work_order=None,protocol=None,ctx=None):
    C,rows,sem=context(m,source,register,readers,review,work_order,protocol=protocol,ctx=ctx)
    need(type(bundle) is dict and set(bundle)=={'format',*C,'readers','reviewer'} and bundle['format']==FORMAT and all(bundle[k]==v for k,v in C.items()),'foreign, stale or malformed reading accountability scope')
    RR=bundle['readers'];need(type(RR) is list and len(RR)==2,'exact two reader attestations required')
    seen={};events=set();keys=set();names=set()
    def check(F,z,role):
        need(z['event'] not in events and z['key_id'] not in keys and principal_identity(z['by']) not in names,'same event, signing key or accountable identity reused by multiple roles')
        # A reviewer may not sign as an enrolled owner. Actual returned role
        # must match exactly, not legacy reviewer-or-owner permission.
        need(SG.verify(F,z['sig'],m.trust,role)==role,'accountable role must be independently enrolled '+role)
        why=SG.counts(F,z['sig'],m.trust,role,seen);need(not why,why)
        events.add(z['event']);keys.add(z['key_id']);names.add(principal_identity(z['by']))
    for r,want in zip(RR,rows):
        need(type(r) is dict and set(r)==set(want)|{'signed'} and {k:r[k] for k in want}==want,'reader attestation raw artifact identity/version/hash changed')
        z=signed(r['signed']);need(z['by']==r['name'],'reader signature principal differs from response name')
        check(facts(C,want,z),z,'reader')
    q=bundle['reviewer'];want=dict(name=sem['by']);need(type(q) is dict and set(q)=={'name','signed'} and q['name']==want['name'],'reviewer identity changed')
    z=signed(q['signed']);need(z['by']==q['name'] and z['key_id']==sem['key_id'] and sem['event'] not in events and sem['event']!=z['event'],'reviewer must use exact semantic-review key and distinct event')
    check(facts(C,want,z,RR),z,'reviewer')
    owner=m.d.get('source',{});need(not owner.get('sig') or owner.get('key_id') not in keys and principal_identity(owner.get('by')) not in names,'owner source signature cannot also identify an accountable reader/reviewer')
    need(isinstance(ledger,dict) and all(ledger.get(e,h)==h for e,h in seen.items()),'accountability signed event was used for another decision (replay)')
    ledger.update(seen)
    return True
