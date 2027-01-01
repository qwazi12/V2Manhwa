"""Original typed story source authority; exact current signed original rights.
Separate from chapters, no fabricated panels, design or raster permissions.
"""
import hashlib
from pathlib import Path
from studio import source_normalization as SN
from world import state_gate as WG
from motion import worker as W
from plan import schema as X,readings as RD
from assets import design_jobs as DJ
RULES='original-story-source-record-2';FORMAT='original-story-source-record-1'
KIND='original-story-source-record'
ORIGIN='original-typed-story'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(m,i):return DJ.pin(m,i)[0]
def roles(m,selected):
    base={}
    for i in selected:
        a=m.d['artifacts'][i]
        if a['kind']=='code':continue
        need(a['kind'] in ('data',SN.SOURCE,SN.READING,'plan-2'),'foreign original story source role')
        k=a['kind'];need(k not in base,'duplicate selected original story role');base[k]=i
    need(set(base)=={'data',SN.SOURCE,SN.READING,'plan-2'},'exact selected original raw source, normalized source, independent reading and plan required')
    return base
def derive(m,selected,root,project):
    from studio.manifest import Manifest
    from studio import project_factory as PF,signer as SG
    from gateset import Ctx
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d,'manifest changed')
    A=live.d['artifacts'];r=roles(live,selected);raw=r['data'];source=r[SN.SOURCE];reading=r[SN.READING];plan=r['plan-2']
    text=DJ.pin(live,raw)[1]
    need(SN.source_mode(text)=='typed-text','chapter package cannot be relabelled original story')
    # Require an owner decision specific to original authored text. Generic
    # source approval or a fixture label cannot claim original source rights.
    z=live.d['source']
    need(z.get('origin')==ORIGIN and live.source_ok(),'current exact owner-signed original story scope required')
    need(raw in {q['id'] for q in live.source_scope()['inputs']},'original text absent from exact signed source roster')
    for i in (source,reading):
        ctx=Ctx(root,project,live.file(i),m=live,id=i)
        rows=(SN.source_gate if i==source else SN.reading_gate)(ctx)
        need(rows and all(f['verdict']=='PASS' for f in rows),'normalized source or independent reading is unresolved, fixture or stale')
    need({raw,source,reading}<=live._upstream(plan),'plan lacks exact selected original and independent reader lineage')
    need(raw in live._upstream(source) and {raw,source}<=live._upstream(reading),'normalized story or reading belongs to different original')
    from studio import reader_attestation as RA,reader_commit_reveal as CR
    er=A[reading]['parents'];readers=[];reg=[];review=[];orders=[];attest=[]
    for ref in er:
        i=ref['id']
        if i in (raw,source) or A[i]['kind'] in ('code','report'):continue
        if A[i]['kind']=='reader-work-orders':orders.append(i);continue
        if A[i]['kind']==CR.REGISTER_KIND:reg.append(i);continue
        if A[i]['kind'] in (CR.REVEAL_SET,CR.COMPARISON_KIND):continue
        need(A[i]['kind']=='data','foreign source reader role')
        d=W.exact_json(DJ.pin(live,i)[1],'reading evidence')
        if d.get('format')==RD.FORMAT:readers.append(i)
        elif d.get('format')==RD.REGISTER:reg.append(i)
        elif d.get('format')=='reading-review-1':review.append(i)
        elif d.get('format')==RA.FORMAT:attest.append(i)
        else:raise ValueError('unknown independent source reader role')
    need(len(readers)==2 and len(reg)==len(review)==1 and len(orders)<=1 and len(attest)<=1,'two independent live readers, exact register and signed reviewer required')
    c=Ctx(root,project,live.file(reading),m=live,id=reading);protocol=CR.selected_binding(c,live,orders[0] if orders else None,SN._rows(live,SN._direct(live,reading)),readers);need((protocol is not None)==(A[reg[0]]['kind']==CR.REGISTER_KIND),'current original source protocol requires exact typed revealed register')
    need({*readers,*reg,*review}<=live._upstream(plan),'independent reviewed reading not selected plan ancestry')
    pair=dict(responses=[DJ.pin(live,i)[1] for i in readers],register=W.exact_json(DJ.pin(live,reg[0])[1],'reader register'),review=W.exact_json(DJ.pin(live,review[0])[1],'reading review'))
    P=PF.validate_plan(DJ.pin(live,plan)[1],text,'typed-text',pair)
    R=P['reader'];need(R.get('recorded_as')=='live' and len(R.get('readers',[]))==2 and not P.get('unresolved'),'offline, fixture or unresolved original story interpretation')
    # Reverify the independently signed exact reader subject using the same
    # pinned service trust; isolated test manifests have throwaway test keys.
    rr=R.get('review');stamp=rr.get('signed') if isinstance(rr,dict) else None
    need(isinstance(stamp,dict) and rr.get('decision')=='accept' and len(str(rr.get('reason') or ''))>=8,'signed independent reading review required')
    names={X.name_of(q['name']) for q in R['readers']}
    need(X.name_of(z.get('by')) not in names,'source owner cannot substitute an independent reader')
    need(X.name_of(stamp.get('by')) not in names,'reader cannot sign own review')
    need(X.name_of(stamp.get('by'))!=X.name_of(z.get('by')),'source owner cannot substitute independent reviewer')
    need(SG.verify(X.review_facts(X.review_subject(P),rr,stamp,SG.NS),stamp.get('sig'),live.trust,'reviewer')=='reviewer','independently enrolled reviewer role required, not owner')
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'manifest changed during original source replay')
    result=dict(format=FORMAT,authority='ORIGINAL_TYPED_TEXT_SOURCE_ONLY',source=pin(live,raw),normalized=pin(live,source),reading=pin(live,reading),plan=pin(live,plan),reader_pair=[pin(live,i) for i in readers+reg+review],permission_sha256=hashlib.sha256(W.canon(z)).hexdigest(),art_approved=False,provider_authorized=False,production_release=False,source_artwork=False)
    if protocol is not None:result['reader_protocol']=protocol
    SN._merge_ledger(Ctx(root,project,m.path,m=m,id=None),live);return result
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode='original-source',code_only=True):
    """Trusted coordinator only: current source/reader proof, atomic metadata."""
    from finish import production_cel_worker as CW
    from finish import art_dispatch as AD
    need(type(code_only) is bool and mode=='original-source','invalid original source coordinator mode')
    if code_only:
        need(output is None,'code-only preview cannot stage')
        return dict(format=RULES,authority='CODE_ONLY_NO_SOURCE_AUTHORITY',provider_authorized=False,production_release=False)
    name='original-source-record.json'
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and declared['kind']==KIND and declared['path']==name and AD.ident(declared['id']),'wrong original source metadata declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    d=derive(live,selected,root,project);CW.snapshot_same(live,c,rec,selected,guards)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{name:raw});f=p/name
    try:
        CW.snapshot_same(live,c,rec,selected,guards);need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'staged original source metadata changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    from finish import production_cels as PC
    return dict(format=RULES,mode=mode,output=dict(id=declared['id'],kind=KIND,path=name,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,production_release=False,authority='SOURCE_METADATA_ONLY')
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return dict(rule='OSR-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current signed original story source and exact independently reviewed readers, no source artwork or release',evidence=dict(kind='measured',source='actual immutable registered source/reading/plan bytes and current owner/reviewer signatures',checker='series/original_source_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,S=WG.snapshot(c);need(a['kind']==KIND and not a['draft'],'original source authority is not a diagnostic artifact')
        want=derive(m,[q['id'] for q in a['parents']],c.root,c.project)
        need(WG.read(c.file)==want,'original source record differs from independent replay')
        need(WG.snapshot(c)[1]==S,'original source changed during replay');SN._merge_ledger(c,m)
        return [row('PASS','current signed original source and independent reading/plan exact; no art or release approval')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id='OSR-01',family='original-story-source',purpose='exact current signed original story and independent reading review',applies_to=['studio'],inputs=['story-source-1','reading-1','plan-2'],unit='item',tolerance='exact raw bytes, source grant scope and independent reviewed reading',tolerance_source='actual owner and reviewer signed decisions',department='intake',severity='blocking',checker='series/original_source_record.py:gate',controls=['original_source_record:test_disposable_signed_contract'],faults=['original_source_record:test_source_without_current_original_rights','original_source_record:test_fixture_reader_rejected','original_source_record:test_foreign_or_changed_signed_source','original_source_record:test_owner_or_reader_cannot_review','original_source_record:test_owner_as_reviewer_refused','original_source_record:test_reader_as_reviewer_refused'],note='positive is disposable synthetic crypto contract only; actual enrolled independent readers and production owner permission remain deferred')]
