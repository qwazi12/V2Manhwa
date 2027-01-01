"""Local, explicitly registered non-musical SFX catalog and cue assignment.

No discovery/scanning, fetch, codec, waveform creation, mix, license clearance
or automatic media acceptance. Exact local bytes and explicit documentary rights
claims may be indexed; only simple PCM WAV structure is measured without a
codec. Independent source permission, rights and listening remain mandatory.
"""
import argparse,datetime,sys,struct,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'studio'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from motion import worker as W
from world import record_worker as REC,state_gate as WG
RULES='local-sfx-assets-2';KIND='sound-asset-bindings';FORMAT=KIND+'-1';FILENAME=KIND+'.json'
REQUEST='local-sfx-request-1'
CLASSES={'footstep','slide','impact','bodyfall','pushoff','wind','cloth','mechanism','fracture','precipitation','residual_water','ambient'}
MAX_BYTES=64*1024*1024

def need(ok,why):
    if not ok:raise ValueError(why)
def text(v):return isinstance(v,str) and bool(v.strip()) and len(v)<=2048
def date(v):
    need(type(v) is str,'source date must be ISO calendar date')
    try:d=datetime.date.fromisoformat(v)
    except ValueError:raise ValueError('invalid source date')
    need(d.isoformat()==v,'noncanonical source date')
    return d
def exact(v,keys,label):need(type(v) is dict and set(v)==set(keys.split()),'wrong exact '+label+' fields')
def raw(entries,ref,kind):
    exact(ref,'id version fp sha256','artifact reference');i=ref['id']
    need(i in entries and entries[i]['kind']==kind and W.ref_matches(ref,i,entries),'missing, stale or foreign exact '+kind+' input')
    q=entries[i];p=Path(q['path']);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=MAX_BYTES,'local asset missing, symbolic or exceeds size bound')
    h,b=W.regular(q['path'],i,capture=True);need(h==q['sha256'],'registered local bytes changed')
    return b

def pcm_header(b):
    """Strict RIFF PCM16 metadata and block-length verification; not decode.
    Unsupported or malformed data never inherits its declared duration."""
    if len(b)<12 or b[:4]!=b'RIFF' or b[8:12]!=b'WAVE':return None
    if struct.unpack_from('<I',b,4)[0]+8!=len(b):return None
    p=12;fmt=None;data=None
    while p<len(b):
        if p+8>len(b):return None
        k=b[p:p+4];n=struct.unpack_from('<I',b,p+4)[0];a=p+8;z=a+n
        if z+(n&1)>len(b):return None
        if k==b'fmt ':
            if fmt is not None or data is not None or n!=16:return None
            fmt=struct.unpack_from('<HHIIHH',b,a)
        elif k==b'data':
            if fmt is None or data is not None:return None
            data=n
        p=z+(n&1)
    if p!=len(b) or fmt is None or data is None:return None
    tag,ch,hz,br,ba,bits=fmt
    if tag!=1 or ch not in (1,2) or hz!=48000 or bits!=16 or ba!=ch*2 or br!=hz*ba or not data or data%ba:return None
    return dict(rate=hz,channels=ch,samples_per_channel=data//ba,encoding='PCM16LE_RIFF_WAVE')

def attribution_record(asset):
    """Exact documentary requirement, never delivery fulfillment.
    Null is an explicit recorded no-attribution term, not missing metadata.
    Current release architecture has no verified credit-delivery role, so
    nonnull requirements must stay held until such a role actually exists.
    """
    need(isinstance(asset,dict) and {'id','blob','rights','rights_record'}<=set(asset),'missing exact documentary attribution metadata')
    rights=asset['rights_record']
    need(isinstance(rights,dict) and rights.get('format')=='local-sfx-rights-1' and rights.get('asset_sha256')==asset['blob']['sha256'] and {'attribution','proof'}<=set(rights),'missing/foreign documentary attribution terms')
    exact(asset['blob'],'id version fp sha256','attribution source pin')
    exact(asset['rights'],'id version fp sha256','attribution rights pin')
    exact(rights['proof'],'id version fp sha256','attribution proof pin')
    credit=rights['attribution'];need(credit is None or text(credit),'invalid exact attribution text')
    return dict(format='local-sfx-attribution-obligation-1',asset=asset['id'],source=asset['blob'],rights=asset['rights'],proof=rights['proof'],text=credit,
        status='NOT_REQUIRED_BY_RECORDED_TERMS' if credit is None else 'HOLD_REQUIRED_DELIVERY_ATTRIBUTION_UNFULFILLED',
        verified_delivery=None)

def attribution_requirements(assets,bindings):
    """Deduplicate exact selected asset terms, retaining every cue reference."""
    result={}
    for r in bindings:
        i=r['asset']
        if i is None:
            need(r.get('attribution_requirement') is None,'unassigned cue cannot invent attribution evidence');continue
        need(i in assets,'unknown exact attribution asset')
        a=assets[i];q=attribution_record(a)
        need(W.canon(a.get('attribution_requirement'))==W.canon(q) and W.canon(r.get('attribution_requirement'))==W.canon(q),'missing, stale or forged exact attribution obligation')
        if q['text'] is not None:
            v=result.setdefault(i,dict(q,cues=[]));need(r['cue'] not in v['cues'],'duplicate attribution cue')
            v['cues'].append(r['cue'])
    return [dict(x,cues=sorted(x['cues'])) for _,x in sorted(result.items())]

def catalog(entries,items):
    need(type(items) is list and len(items)<=1000,'bounded explicit local asset inventory required')
    rows={};used=set();digests={}
    for a in items:
        exact(a,'id blob rights class material supplied_by original_locator acquired_on duration_samples onset_sample','asset')
        i=a['id'];need(text(i) and i not in rows and a['class'] in CLASSES,'duplicate asset or unsupported/music/voice class')
        need(a['material'] is None or text(a['material']),'invalid material label')
        need(text(a['supplied_by']) and text(a['original_locator']),'exact human source attribution required')
        acquired=date(a['acquired_on'])
        need(type(a['duration_samples']) is int and 0<a['duration_samples']<=48000*900,'invalid declared 48k asset length')
        need(type(a['onset_sample']) is int and 0<=a['onset_sample']<a['duration_samples'],'invalid declared asset onset')
        bb=raw(entries,a['blob'],'local-sfx-source');rb=raw(entries,a['rights'],'data')
        rights=W.exact_json(rb,'local rights record');exact(rights,'format asset_sha256 basis grantor title issued_on scope attribution proof','rights record')
        need(rights['format']=='local-sfx-rights-1' and rights['asset_sha256']==a['blob']['sha256'],'rights record bound to another file')
        need(rights['basis'] in ('USER_ORIGINAL_AUTHORIZED','LOCAL_LICENSE_DOCUMENTED','UNKNOWN'),'unsupported rights basis')
        need(text(rights['grantor']) and text(rights['title'])  ,'missing documentary provenance')
        pb=raw(entries,rights['proof'],'data');need(bool(pb.strip()),'empty local documentary rights evidence')
        need(date(rights['issued_on'])<=acquired,'rights issue date after claimed acquisition')
        exact(rights['scope'],'commercial synchronization redistribution territory expiry','rights scope')
        scope=rights['scope'];need(all(type(scope[k]) is bool for k in ('commercial','synchronization','redistribution')) and text(scope['territory']),'invalid rights scope')
        if scope['expiry'] is not None:need(date(scope['expiry'])>=date(rights['issued_on']),'invalid license expiry')
        need(rights['attribution'] is None or text(rights['attribution']),'missing required attribution text')
        issues=[]
        if rights['basis']=='UNKNOWN' or not all(scope[k] for k in ('commercial','synchronization','redistribution')) or scope['territory']!='worldwide' or scope['expiry'] is not None:issues.append('rights claim does not establish perpetual worldwide commercial synchronization and distribution; independent clearance needed')
        meta=pcm_header(bb)
        if meta is None:issues.append('unmeasured/unsupported local PCM structure; no verified duration')
        elif meta['samples_per_channel']!=a['duration_samples']:issues.append('declared duration differs from measured PCM length')
        if a['blob']['sha256'] in digests:
            # No alternate metadata labels for the same bytes can slip into
            # the catalog as unrelated source or differently licensed assets.
            raise ValueError('duplicate source bytes under different asset ID')
        digests[a['blob']['sha256']]=i;used.update([a['blob']['id'],a['rights']['id'],rights['proof']['id']])
        rows[i]=dict(**a,rights_record=rights,attribution_requirement=attribution_record(dict(a,rights_record=rights)),rights_evidence_bytes=len(pb),bytes=len(bb),measured_pcm=meta,issues=issues,status='HOLD' if issues else 'DOCUMENTED_CANDIDATE_REQUIRES_RIGHTS_AND_LISTENING',listening='UNVERIFIED_NO_AUDIO_READBACK')
    return rows,used

def bind(editorial,assets,assignments):
    need(editorial.get('format')=='sound-editorial-1' and editorial.get('authority')=='SOURCE_AND_NATIVE_EDITORIAL_WORK_ORDERS_ONLY' and editorial.get('sample_rate')==48000 and editorial.get('rates')==[24,48,60],'foreign editorial clock or authority')
    N=editorial['samples_per_channel'];need(type(N) is int and 0<N<=48000*900,'invalid editorial clock')
    cues=WG.rows(editorial,'cues');req={}
    need(type(assignments) is list and len(assignments)<=len(cues),'bounded explicit cue assignment required')
    for q in assignments:
        exact(q,'cue asset asset_offset_samples','assignment')
        need(q['cue'] in cues and q['cue'] not in req and q['asset'] in assets,'missing, phantom, duplicate or foreign cue/asset')
        need(type(q['asset_offset_samples']) is int and q['asset_offset_samples']>=0,'invalid asset offset')
        req[q['cue']]=q
    rows=[]
    for i,c in cues.items():
        a,b=c['samples'];need(type(a) is int and type(b) is int and 0<=a<b,'malformed editorial interval')
        need(c['kind'] not in ('music','narration','dialogue'),'forbidden source cue class')
        why=list(c.get('reasons',[]));q=req.get(i)
        if c.get('status')!='CANDIDATE_EXACT_CAUSE':why.append('editorial cue is not independently resolved')
        if b>N:why.append('cue exceeds film sample scope')
        if c.get('voice_overlap'):why.append('protected voice slot; no mix or shift')
        if q is None:why.append('no explicit local asset assignment');row=dict(cue=i,asset=None,film_samples=[a,b],asset_samples=None,attribution_requirement=None)
        else:
            A=assets[q['asset']];offset=q['asset_offset_samples'];stop=offset+b-a
            if c['kind']!=A['class']:why.append('asset class differs from exact cue')
            if c.get('material') is not None and c['material']!=A['material']:why.append('asset material differs from exact cue')
            if offset!=A['onset_sample']:why.append('declared asset onset is not placed at exact causal sample')
            if stop>A['duration_samples'] or A['measured_pcm'] is None or stop>A['measured_pcm']['samples_per_channel']:why.append('asset length insufficient or unmeasured; no loop, trim, padding or retime')
            why.extend(A['issues'])
            credit=attribution_record(A);need(W.canon(A.get('attribution_requirement'))==W.canon(credit),'missing or changed attribution metadata')
            if credit['text'] is not None:why.append('required exact delivery attribution unfulfilled; no verified credit delivery route')
            row=dict(cue=i,asset=A['id'],asset_source=A['blob'],rights_source=A['rights'],film_samples=[a,b],asset_samples=[offset,stop],attribution_requirement=credit)
        row.update(cause=c['cause'],status='HOLD' if why else 'CANDIDATE_LOCAL_BINDING',reasons=list(dict.fromkeys(why)),requires_independent_rights_review=True,requires_independent_listening=True)
        rows.append(row)
    return rows

def selected(entries):
    ei,E=REC.pick(entries,('sound-editorial',),('sound-editorial-1',));ri,Q=REC.pick(entries,('data',),(REQUEST,))
    exact(Q,'format editorial assets assignments','request')
    exact(Q['editorial'],'id version fp sha256','editorial pin')
    need(Q['editorial']['id']==ei and W.ref_matches(Q['editorial'],ei,entries),'stale/foreign exact editorial version')
    A,used=catalog(entries,Q['assets']);used.update([ei,ri])
    need(all(i in used or a['kind'] in ('code','report') for i,a in entries.items()),'foreign unassigned source input')
    B=bind(E,A,Q['assignments'])
    # Source-only environment/voice/unsupported action obligations are never
    # transformed into audio jobs by choosing a matching-sounding asset.
    unresolved=[dict(id=x['id'],family=x.get('family',x.get('field','object')),reason=x['reason']) for x in E['source_events'] if x['status']=='HOLD']+[dict(id=x['id'],family=x.get('field','object'),reason=x['reason']) for x in E['environment']+E['object_events']]
    return dict(format=FORMAT,version=RULES,authority='LOCAL_BYTES_AND_EDITORIAL_CANDIDATES_ONLY',parents={i:REC.pin(i,entries) for i in sorted(used)},catalog=list(A.values()),bindings=B,attribution_requirements=attribution_requirements(A,B),unresolved=unresolved,source_permission_required=True,production_eligible=False,status='NEEDS REVIEW',sample_rate=48000,samples_per_channel=E['samples_per_channel'],rates=E['rates'])

def build(entries,*,diagnostic=False):
    need(diagnostic is True,'local SFX catalog is diagnostic metadata only')
    return {FILENAME:W.canon(selected(entries))+b'\n'}
def gate(c):
    def row(r,v,msg):return dict(rule=r,verdict=v,shot='all',frames=None,observed=str(msg)[:500],expected='exact local source evidence and cue binding; no sound or license approval')
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'distinct local SFX review draft required')
        E={p['id']:dict(path=path,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draws=b.get('draws'),draft=bool(b.get('draft'))) for p in a['parents'] for b,path in [S[p['id']]]}
        D=selected(E);need(W.canon(D)==W.canon(WG.read(c.file)),'stale/altered catalog or cue binding')
        need(WG.snapshot(c)[1]==S,'source changed during replay')
        # The source permission must include exact local blobs, rights records
        # and request as owner-pinned roots; merely signing elsewhere is not
        # evidence of this source authorization.
        authorized=m.source_ok()
        if authorized:
            known={r['id'] for r in m.d['source']['scope']['inputs']}
            required={i for i,x in D['parents'].items() if x['kind'] in ('local-sfx-source','data')}
            authorized=required<=known
        F=[row('SA-01','PASS',f"{len(D['catalog'])} exact local byte identities; {len(D['bindings'])} exact cue dispositions")]
        F.append(row('SA-02','NEEDS REVIEW','exact owner source scope present, documentary rights and independent listening still unverified' if authorized else 'exact owner-signed local source scope missing; no rights/listening approval'))
        return F
    except (Exception,SystemExit) as e:return [row('SA-01','FAIL',e)]
SOURCE_RULES='local-sfx-source-2'
SOURCE_RIGHTS='local-sfx-owner-rights-1';SOURCE_LISTEN='local-sfx-independent-listening-1';SOURCE_REVIEW='local-sfx-source-review-1'
def source_gate(c):
    """Initial typed source input only; never a produced audio exemption."""
    def row(v,msg):return dict(rule='SAS-01',verdict=v,shot='all',frames=None,observed=str(msg)[:500],expected='exact local source bytes and declared supported PCM structure; independent rights and listening',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],evidence=dict(kind='measured' if v=='PASS' else 'declared',source='registered exact local source structure'))
    try:
        m,S=WG.snapshot(c);a,path=S[c.id]
        need(a['kind']=='local-sfx-source' and not a['parents'] and not a.get('guard_parents'),'local SFX is an exact original source, not generated media')
        p=Path(path);need(p.stat().st_size<=MAX_BYTES,'source exceeds bounded byte size')
        h,b=W.regular(path,c.id,capture=True);need(h==a['sha256'],'changed exact local source')
        M=pcm_header(b);need(WG.snapshot(c)[1]==S,'source changed during inspection')
        return [row('NEEDS REVIEW','unsupported or unmeasured local audio bytes; no use') if M is None else row('PASS',f"{M['samples_per_channel']} structurally verified PCM samples/channel; separate rights/listening gates required")]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def _entries(m,ids):
    return {i:dict(path=str(m.file(i)),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draws=a.get('draws'),draft=bool(a.get('draft'))) for i in ids for a in [m.d['artifacts'][i]]}
def source_review_row(m,aid,asset,kind):
    """Exact human decision evidence template, NOT a verdict or a signature.
    An enrolled owner/reviewer must actually inspect source rights/listen and
    independently sign the corresponding gate on this exact artifact version.
    No automated classifier establishes nonmusic or acoustic identity."""
    import signer as SG
    need(kind in ('rights','listening') and m.source_ok(),'current source scope is not owner authorized')
    need(asset['blob']['id']==aid and m.d['artifacts'][aid]['kind']=='local-sfx-source','foreign exact source asset')
    refs=[aid,asset['rights']['id']]
    rb=raw(_entries(m,refs),asset['rights'],'data');rights=W.exact_json(rb,'source rights');refs.append(rights['proof']['id'])
    rows,used=catalog(_entries(m,refs),[asset]);a=rows[asset['id']]
    need(not a['issues'] and a['measured_pcm'],'source rights claim or PCM structure remains unresolved')
    known={r['id'] for r in m.d['source']['scope']['inputs']};need(used<=known,'actual source and rights evidence not included in exact signed source scope')
    evidence=dict(source_scope_sha256=SG.digest(m.d['source']['scope']),scope_id=m.d['scope_id'],asset=asset,pcm=a['measured_pcm'],rights_record=a['rights_record'],source_sample_scope=[0,a['duration_samples']])
    rule='SAS-RIGHTS' if kind=='rights' else 'SAS-LISTEN'
    observed='I confirm the exact documentary rights permit this local source in worldwide commercial audiovisual synchronization and distribution, subject to its recorded attribution.' if kind=='rights' else 'I independently listened to the entire exact local source and confirm its declared nonmusical, nonvoice sound-effect class, material and onset sample.'
    # Returned evidence is a statement template to actually sign, never an
    # automatically asserted fact; downstream machine verifies actual signer.
    return dict(rule=rule,verdict='PASS',observed=observed,source_review=evidence)
def source_review_gate(c):
    """Machine crosscheck of two separate current human verdicts. A naked PASS,
    typed name, generic listening waiver or owner substituting reviewer fails."""
    import signer as SG
    from manifest import Manifest
    def row(v,msg):return dict(rule='SAS-02',verdict=v,shot='all',frames=None,observed=str(msg)[:500],expected='exact separately signed owner documentary rights and independent full local source listening',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current signed source decisions and exact documentary scope'))
    try:
        m,S=WG.snapshot(c);aid=c.id;need(m.source_ok(),'current owner source permission absent')
        recs={};assets=[]
        for k,g,rv,role in [('rights','source-rights',SOURCE_RIGHTS,'owner'),('listening','source-listening',SOURCE_LISTEN,'reviewer')]:
            r=m.verdict(aid,g,rv)
            if not r:return [row('NEEDS REVIEW','missing exact human '+k+' verdict')]
            need(r['verdict']=='PASS' and len(r['evidence'])==1,'human source decision not a full affirmative review')
            e=r['evidence'][0];asset=e['source_review']['asset'];expected=source_review_row(m,aid,asset,k)
            need(W.canon(e)==W.canon(expected),'source '+k+' evidence differs from exact current documentary/PCM scope')
            need(m._signed(r,role,action='verdict',i=aid,gate=g,rule_version=rv,finding='',decision='PASS',evidence=r['evidence'])=='','source '+k+' signature is not valid for this exact version')
            roles=json.loads((m.trust/'roles.json').read_text());need(roles.get(r['by'])==role,'source listening requires separately enrolled reviewer; owner cannot substitute')
            recs[k]=r;assets.append(asset)
        need(assets[0]==assets[1] and recs['rights']['by']!=recs['listening']['by'] and recs['rights']['key_id']!=recs['listening']['key_id'],'source rights/listening asset or independent identities differ')
        fresh=Manifest(m.path,project=m.project,trust=m.trust);need(fresh.source_ok() and fresh.d['source']==m.d['source'] and fresh.d['verdicts']==m.d['verdicts'] and WG.snapshot(c)[1]==S,'source authority changed during review')
        return [row('PASS','exact current owner documentary permission and independently signed full-source nonmusical listening; no film mix or release approval')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def verify_source_reviews(m,asset):
    """Always rederive current source approvals before local assignment use.
    Does not trust a cached machine verdict when a documentary input or
    signed source scope changes without changing the original PCM file."""
    from types import SimpleNamespace
    aid=asset['blob']['id'];c=SimpleNamespace(m=m,id=aid,file=m.file(aid))
    a=source_gate(c);b=source_review_gate(c);need(all(r['verdict']=='PASS' for r in a+b),'local source actual structural/rights/listening approval absent or stale')
    for g,rv in [('source-rights',SOURCE_RIGHTS),('source-listening',SOURCE_LISTEN)]:
        r=m.verdict(aid,g,rv);need(r['evidence'][0]['source_review']['asset']==asset,'local source approval belongs to another asset declaration')
    return True
BIND_REVIEW='local-sfx-binding-review-2'
def binding_rights_gate(c):
    """Recompute every explicit binding and its source rights+listening.
    Diagnostic binding is never a permission to mix or generate media.
    """
    from manifest import Manifest
    def row(v,unit,why):
        return dict(rule='SAB-01',verdict=v,entity=unit,shot='all',frames=None,observed=str(why)[:500],
          expected='exact causal assignment with current signed owner source and separate full source listening, no film mix authority',
          unit='sound-cue',units=[unit] if v=='PASS' else [],missing_units=[] if v=='PASS' else [unit],
          evidence=dict(kind='measured' if v in ('PASS','FAIL') else 'declared',source='exact registered current source binding replay',checker='finish/sound_assets.py',checker_version=BIND_REVIEW))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'exact diagnostic sound binding required')
        E={p['id']:dict(path=path,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draws=b.get('draws'),draft=bool(b.get('draft'))) for p in a['parents'] for b,path in [S[p['id']]]}
        D=selected(E);need(W.canon(D)==W.canon(WG.read(c.file)),'stale/altered exact sound binding')
        cat={x['id']:x for x in D['catalog']}
        owned=m.source_ok()
        known={r['id'] for r in m.d['source']['scope']['inputs']} if owned else set()
        owned=owned and {i for i,x in D['parents'].items() if x['kind'] in ('local-sfx-source','data')}<=known
        out=[row('PASS' if owned else 'NEEDS REVIEW','source','Exact owner source and request scope current' if owned else 'Missing exact owner source and binding request permission')]
        fields='id blob rights class material supplied_by original_locator acquired_on duration_samples onset_sample'.split()
        for b in D['bindings']:
            ok=False
            if owned and b['status']=='CANDIDATE_LOCAL_BINDING':
                z=cat[b['asset']]
                try:ok=verify_source_reviews(m,{k:z[k] for k in fields})
                except (ValueError,KeyError,TypeError,OSError):pass
            out.append(row('PASS' if ok else 'NEEDS REVIEW',b['cue'],'Current exact documentary rights and independent full source listening for explicit cue binding; no mix approval' if ok else 'Binding or independently signed source clearance absent or unresolved'))
        for q in D['attribution_requirements']:
            out.append(row('NEEDS REVIEW','attribution:'+q['asset'],'Exact recorded attribution text requires actual delivery fulfillment; no owner/listener-only waiver'))
        for i,u in enumerate(D['unresolved']):out.append(row('NEEDS REVIEW','unresolved:'+str(i),u['reason']))
        need(WG.snapshot(c)[1]==S and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'source permission or binding changed during review')
        return out
    except (Exception,SystemExit) as e:return [row('FAIL',c.id,e)]

REGISTRY=[dict(id=i,family='sound-assets',department='sound',purpose=p,applies_to=['studio','sound-cue'],checker='finish/sound_assets.py:gate',inputs=['sound-editorial-1','local-sfx-request-1','local-sfx-rights-1','local-sfx-source'],unit='sound-cue',tolerance='exact bytes, declared provenance, native 48k clock; rights/listening independent',tolerance_source='registered source identity and editorial cue',severity='blocking',controls=['sound_assets:test_exact_registered_metadata'],faults=['sound_assets:test_faults','sound_assets:test_required_attribution_registered_hold','sound_assets:test_missing_or_forged_credit_terms']) for i,p in [('SA-01','complete exact local asset and causal cue binding metadata'),('SA-02','source rights, sound identity and independent listening remain review')]]
REGISTRY.append(dict(id='SAS-01',family='sound-assets',department='sound',purpose='exact original local SFX byte structure; no rights or acoustic approval',applies_to=['studio','sound-cue'],checker='finish/sound_assets.py:source_gate',inputs=['local-sfx-source'],unit='source-asset',tolerance='exact bytes and bounded RIFF PCM structural metadata',tolerance_source='local registered original source',severity='blocking',controls=['sound_assets:test_source_gate'],faults=['sound_assets:test_source_gate']))
REGISTRY.append(dict(id='SAS-02',family='sound-assets',department='sound',purpose='exact owner documentary rights and separately enrolled full local source listening',applies_to=['studio','sound-cue'],checker='finish/sound_assets.py:source_review_gate',inputs=['local-sfx-source','local-sfx-rights-1','local documentary rights evidence'],unit='source-asset',tolerance='exact source version, current owner scope, documentary and full PCM sample clock, two signed decisions',tolerance_source='registered source bytes and actual independent human signatures',severity='blocking',controls=['sound_assets:test_source_signed_review'],faults=['sound_assets:test_source_signed_review']))
REGISTRY.append(dict(id="SAB-01",family="sound-assets",department="sound",purpose="current owner documentary and independent listening on each exact explicit cue binding",applies_to=["studio","sound-cue"],checker="finish/sound_assets.py:binding_rights_gate",inputs=[KIND,"local-sfx-source"],unit="sound-cue",tolerance="exact source pin, current source scope, independent signatures and each assigned cue",tolerance_source="current owner source/rights plus independent source listening",severity="blocking",controls=["sound_procurement:test_binding_clearance_exact"],faults=["sound_procurement:test_binding_clearance_exact"]))

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);D=build(E,diagnostic=a.diagnostic);W.fresh(path,h,E);W.atomic_output(Path(a.output),D)
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
