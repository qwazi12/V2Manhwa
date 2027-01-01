"""Future local-source mix contract; no waveform synthesis or output.

Owner source permission, exact separately signed documentary rights clearance
and separately enrolled listening reviewer are independent of catalog metadata.
A numerical mix may only use a complete exact cue roster; no procedural,
music, voice or missing-asset fallback. Production mux/report route remains
separate and legacy procedural master does not accept this new mode.
"""
import json,sys,math
from pathlib import Path
from fractions import Fraction
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'finish',ROOT/'studio'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from studio import media_authority as MA
from finish import sound_assets as A,sound_master as SM,sound_editorial as E
from world import state_gate as WG
from manifest import Manifest
import signer as SG
RULES='local-sfx-mix-plan-5';FORMAT='local-sfx-mix-plan-1';KIND='local-sfx-mix-plan';REVIEW='local-sfx-review-1'
MAX_N=48000*900
def need(ok,why):
    if not ok:raise ValueError(why)
def entries(m,ids):
    D={}
    for i in ids:
        a=m.d['artifacts'][i];D[i]=dict(path=str(m.file(i)),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draws=a.get('draws'),draft=bool(a.get('draft')))
    return D
def ids(m,i):return [r['id'] for r in m.d['artifacts'][i]['parents']]
def doc(m,i):return json.loads(SM.read(m.file(i),m.d['artifacts'][i]['sha256']))
def live_catalog(m,bid):
    from finish import reviewed_sound as RS
    if m.d['artifacts'][bid]['kind']==RS.KIND:
        sel,req,rev=RS.picks(m,ids(m,bid));D=RS.derive(m,sel,req,rev)
        need(A.W.canon(D)==A.W.canon(doc(m,bid)),'reviewed successor differs from live independent replay');return D,D['editorial'],bid
    need(m.d['artifacts'][bid]['kind']==A.KIND,'wrong selected local asset bindings kind')
    D=A.selected(entries(m,ids(m,bid)));need(A.W.canon(D)==A.W.canon(doc(m,bid)),'catalog changed or forged')
    es=[i for i,x in D['parents'].items() if x['kind']=='sound-editorial'];need(len(es)==1,'missing exact editorial parent')
    eid=es[0];ed=E.selected(entries(m,ids(m,eid)));need(A.W.canon(ed)==A.W.canon(doc(m,eid)),'editorial changed or forged')
    return D,ed,eid
def review_payload(m,bid,D,kind):
    need(kind in ('rights','listening'),'unknown local review type')
    # Explicit full assignment+rights, offsets, clock and exact owner scope
    # identity, not a reusable signature on a filename or a generic license.
    a=m.d['artifacts'][bid]
    return dict(project=m.d['scope_id'],source_scope_sha256=SG.digest(m.d['source']['scope']),binding=SM.pin(bid,a),bindings_sha256=SG.digest(D['bindings']),catalog_sha256=SG.digest(D['catalog']),samples_per_channel=D['samples_per_channel'],sample_rate=D['sample_rate'],kind=kind)
def review_facts(m,bid,D,kind,r):
    a=m.d['artifacts'][bid];payload=review_payload(m,bid,D,kind)
    return SG.facts(action='approve-local-sfx-'+kind,project=m.project,artifact=bid,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],gate='local-sfx-'+kind,rule_version=RULES,decision='approved',evidence=SG.digest(payload),signer=r['by'],key_id=r['key_id'],event=r['event'],time=r['time'])
def authorization(m,bid,D,reviews):
    need(m.source_ok(),'current exact owner source permission missing')
    known={r['id'] for r in m.d['source']['scope']['inputs']};required={i for i,x in D['parents'].items() if x['kind'] in ('local-sfx-source','data')}
    if D.get('format')=='reviewed-local-sfx-binding-1':
        required=({D['request']['id']} if D.get('review_mode')!='LATE_MANIFEST_SOUND_PLAN_DECISIONS' else set())|{i for a in D['catalog'] for i in (a['blob']['id'],a['rights']['id'],a['rights_record']['proof']['id'])}
    need(required<=known,'local source/rights/request absent from signed source scope')
    # A descendant assignment signature cannot approve its source ancestor.
    # Each catalog asset must have current exact prior documentary and
    # independent source listening signatures on the original source itself.
    asset_fields='id blob rights class material supplied_by original_locator acquired_on duration_samples onset_sample'.split()
    for a in D['catalog']:
        A.verify_source_reviews(m,{k:a[k] for k in asset_fields})
    if not reviews:
        need(D.get('review_mode')=='LATE_MANIFEST_SOUND_PLAN_DECISIONS','legacy binding requires exact separate file review parents')
        from finish import sound_review_handoff as H
        return H.local_reviews(m,bid,D)
    need(set(reviews)=={'rights','listening'} and len(set(reviews.values()))==2,'two distinct typed review records required')
    used=set();principals={};keys={}
    for k,i in reviews.items():
        a=m.d['artifacts'][i];need(a['kind']=='data' and ids(m,i)==[bid],'review record must directly bind exact local assignment artifact')
        r=doc(m,i);A.exact(r,'format kind payload by key_id event time sig','local review')
        need(r['format']==REVIEW and r['kind']==k and r['payload']==review_payload(m,bid,D,k),'stale or foreign review facts')
        need(r['event'] not in used,'duplicate review signature event');used.add(r['event'])
        F=review_facts(m,bid,D,k,r);role='owner' if k=='rights' else 'reviewer'
        need(SG.verify(F,r['sig'],m.trust,role)==role,'listening must be separately enrolled reviewer, not owner')
        need(not SG.counts(F,r['sig'],m.trust,role,m.ledger()),'invalid or replayed exact review signature')
        principals[k]=r['by'];keys[k]=r['key_id']
    need(principals['rights']!=principals['listening'] and keys['rights']!=keys['listening'],'independent rights/listening principals required')

def plan_data(D,ed):
    from finish import reviewed_sound as RS
    need((D['format'],D['authority']) in ((A.FORMAT,'LOCAL_BYTES_AND_EDITORIAL_CANDIDATES_ONLY'),(RS.FORMAT,'REVIEWED_LOCAL_SOURCE_EDITORIAL_BINDING_ONLY')),'wrong current local asset binding')
    need(D['samples_per_channel']==ed['samples_per_channel'] and D['sample_rate']==ed['sample_rate']==48000 and D['rates']==ed['rates']==[24,48,60],'foreign 48k clock')
    N=D['samples_per_channel'];need(type(N) is int and 0<N<=MAX_N,'invalid bounded film clock')
    cs=WG.rows(ed,'cues');assets=WG.rows(D,'catalog')
    rows={x['cue']:x for x in D['bindings']};need(len(rows)==len(D['bindings']) and set(rows)==set(cs),'missing or duplicate exact cue bindings')
    credits=A.attribution_requirements(assets,D['bindings'])
    need(D.get('attribution_requirements')==credits,'missing or changed exact selected attribution roster')
    need(not credits,'required local source delivery attribution unfulfilled; no production mix before verified fulfillment')
    slots=ed['voice_slots'];prev=0
    for s in sorted(slots,key=lambda x:x['samples']):
        a,b=s['samples'];need(type(a) is int and type(b) is int and prev<=a<b<=N,'overlapping or invalid protected voice interval');prev=b
    out=[]
    for i,c in cs.items():
        r=rows[i];need(c['status']=='CANDIDATE_EXACT_CAUSE' and r['status']=='CANDIDATE_LOCAL_BINDING' and not r['reasons'] and not c['reasons'] and not c['voice_overlap'],'unresolved source event, asset, duplicate or speech overlap: '+i)
        A0=assets[r['asset']];need(not A0['issues'] and A0['measured_pcm'] and A0['class']==c['kind'] and c['kind'] in A.CLASSES,'unverified asset class or PCM duration')
        need(c.get('material') is None or c['material']==A0.get('material'),'reused source material differs from exact cue')
        need(r['asset_source']==A0['blob'] and r['rights_source']==A0['rights'] and r['cause']==c['cause'] and r['film_samples']==c['samples'],'foreign exact asset/cause/film binding')
        a,b=r['film_samples'];x,y=r['asset_samples'];need(all(type(z) is int for z in (a,b,x,y)) and 0<=a<b<=N and 0<=x<y<=A0['measured_pcm']['samples_per_channel'] and b-a==y-x and x==A0['onset_sample'],'invalid onset or asset duration')
        need(not any(max(a,s['samples'][0])<min(b,s['samples'][1]) for s in slots),'protected voice overlap cannot be shifted')
        # Unity gain is the exact authorized existing-source sample transfer.
        # Clipping is a hard failure; no hidden normalization or ducking.
        out.append(dict(id=i,cause=c['cause'],asset=A0['blob'],asset_duration=A0['measured_pcm']['samples_per_channel'],film_samples=[a,b],asset_samples=[x,y],gain=[1,1]))
    return dict(format=FORMAT,version=RULES,samples_per_channel=N,sample_rate=48000,channels=2,rates=[24,48,60],slots=slots,cues=out,attribution_requirements=credits,unresolved_editorial=D['unresolved'],authority='LOCAL_SOURCE_MIX_INTENT_NO_OUTPUT_OR_RELEASE',production_eligible=False)

def derive(m,bid,reviews):
    # All exact source/direct/guard dependencies, including omitted siblings.
    m=Manifest(m.path,project=m.project,trust=m.trust);before=SM.security_closure(m,[bid,*reviews.values()]);D,ed,eid=live_catalog(m,bid)
    decisions=authorization(m,bid,D,reviews)
    P=plan_data(D,ed);P['parents']={k:SM.pin(i,m.d['artifacts'][i]) for k,i in dict(bindings=bid,editorial=eid,**reviews).items()}
    if decisions is not None:P['late_assignment_review']=decisions
    need(before==SM.security_closure(m,[bid,*reviews.values()]) and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'local mix ancestry or signed decision changed')
    return P

def numerical_mix(P,arrays,voice):
    """Pure numeric transfer/accumulation, no I/O, synthesis or codec.
    Caller must supply already authorized, exact source PCM arrays. Production
    calls go through execute_authorized; pure array testing is not approval."""
    need(P['format']==FORMAT and P['authority']=='LOCAL_SOURCE_MIX_INTENT_NO_OUTPUT_OR_RELEASE','wrong local mix intent')
    need(P.get('attribution_requirements')==[],'missing or unfulfilled exact delivery attribution roster')
    N=P['samples_per_channel'];need(type(N) is int and 0<N<=MAX_N,'invalid film length')
    need(isinstance(voice,np.ndarray) and voice.dtype==np.dtype('<i2') and voice.shape==(N,2),'exact existing original voice or explicit silent numeric buffer required')
    need(set(arrays)=={c['asset']['id'] for c in P['cues']},'missing/foreign actual local audio array')
    protected=np.zeros(N,bool)
    for s in P['slots']:
        a,b=s['samples'];need(0<=a<b<=N and not protected[a:b].any(),'invalid or overlapping exact voice slot');protected[a:b]=True
    need(not np.any(voice[~protected]),'original voice outside protected slots; no automatic alteration')
    need(not np.any(np.abs(voice.astype(np.int32))>=32767),'original voice clips; no normalization')
    fx=np.zeros((N,2),np.int64)
    seen=set();causes=set();asset_refs={}
    for c in P['cues']:
        cause=c['cause'];key=(cause['type'],cause['id'])
        need(c['id'] not in seen and key not in causes and c['gain']==[1,1],'duplicate cue/cause or unapproved gain')
        seen.add(c['id']);causes.add(key)
        asset=c['asset'];ref=SM.enc(dict(asset=asset,duration=c['asset_duration']));i=asset['id']
        need(i not in asset_refs or asset_refs[i]==ref,'same source ID reused with different exact asset version/hash/duration')
        asset_refs[i]=ref
        a,b=c['film_samples'];x,y=c['asset_samples'];z=arrays[c['asset']['id']]
        need(z.dtype==np.dtype('<i2') and z.ndim==2 and z.shape[1] in (1,2) and len(z)==c['asset_duration'],'actual source array differs from declared PCM clock')
        need(0<=a<b<=N and 0<=x<y<=len(z) and y-x==b-a and not protected[a:b].any(),'wrong source/time or protected narration overlap')
        # Check each exact selected slice even if another overlapping effect
        # cancels its clipped samples in the final aggregate.
        clip=z[x:y];need(np.any(clip),'silent assigned effect: actual onset/acoustic content missing')
        need(np.max(np.abs(clip.astype(np.int32)))<32767,'assigned source slice clips; no hidden cancellation or normalization')
        fx[a:b]+=clip # mono intentionally duplicated into two identical channels
    mix=fx+voice.astype(np.int64)
    need(np.max(np.abs(fx))<32767 and np.max(np.abs(mix))<32767,'local source mix clips; explicit revised gain/approval needed')
    need(np.array_equal(mix[protected],voice[protected]),'protected narrator altered')
    return dict(effects=fx.astype('<i2'),voice=voice.copy(),mix=mix.astype('<i2'))

def _voice(m,ed,N):
    """Only existing narrator on exact registered shots and all five source
    records. No caller-supplied array becomes production narration."""
    from finish import shot_plan as SH
    sid=[i for i,r in ed['parents'].items() if r['kind']=='shot-plan'];need(len(sid)==1,'exact editorial shot role missing')
    sid=sid[0];E0=entries(m,ids(m,sid));roles,n=SH.picks(E0)
    expected,_=SH.compile_entries(E0,roles,n);need(SH.canon(expected)==SH.canon(doc(m,sid)),'actual shot/narration archive differs from independent replay')
    I=doc(m,roles['intent'])
    if I['narration']=='wordless':
        need(n is None and not ed['voice_slots'],'foreign voice on wordless plan');return np.zeros((N,2),dtype='<i2')
    need(n is not None and bool(ed['voice_slots']),'missing exact original narrator')
    src=expected['registered']['narration'];aid=src['inputs']['audio'];a=m.d['artifacts'][aid]
    return SM.pcm(SM.read(m.file(aid),a['sha256']),N,mono=True)

def selected(m,plan_id):
    members=ids(m,plan_id);need(len(members) in (1,3),'mix plan requires exact binding and late decisions or two file review parents')
    b=[i for i in members if m.d['artifacts'][i]['kind'] in (A.KIND,'reviewed-sfx-binding')];need(len(b)==1,'missing exact binding parent');bid=b[0]
    reviews={}
    for i in members:
        if i==bid:continue
        r=doc(m,i);kind=r.get('kind');need(kind in ('rights','listening') and kind not in reviews,'foreign or duplicate review parent');reviews[kind]=i
    return bid,reviews
def gate(c):
    def row(r,v,msg):return dict(rule=r,verdict=v,shot='all',frames=None,observed=str(msg)[:500],expected='exact local assignment, owner rights and independent listening; no media or final mix authority')
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND,'wrong mix intent kind');bid,rev=selected(m,c.id);P=derive(m,bid,rev)
        need(P==doc(m,c.id),'local mix intent changed');need(WG.snapshot(c)[1]==S,'parent changed during mix intent gate')
        F=[row('LM-01','PASS','exact current source, causal cue and two independent signed decisions')]
        if m.d['artifacts'][bid]['kind']=='reviewed-sfx-binding' and P['unresolved_editorial']==[]:
            F.append(row('LM-02','PASS','exact independently reviewed original source obligations complete; actual stems and postmix listening are separate mandatory downstream gates'))
        else:F.append(row('LM-02','NEEDS REVIEW','legacy diagnostic or unresolved editorial obligations remain blocked; actual downstream review does not waive missing source evidence'))
        return F
    except (Exception,SystemExit) as e:return [row('LM-01','FAIL',e)]
REGISTRY=[dict(id=i,family='local-sfx-mix',department='sound',purpose=p,applies_to=['studio','sound-cue'],checker='finish/local_sfx_mix.py:gate',inputs=['sound-asset-bindings-1','local-sfx-review-1','sound-editorial-1'],unit='sound-cue',tolerance='exact signed source assignment and 48k sample arithmetic',tolerance_source='independent causal sound plan and documentary rights/listening',severity='blocking',controls=['sound_review_handoff:test_late_native_procurement_to_master_lineage_without_new_source_root','local_sfx_mix:test_numeric','reviewed_sound:test_actual_native_review'],faults=['sound_review_handoff:test_actual_missing_or_foreign_role_held','local_sfx_mix:test_faults','reviewed_sound:test_unresolved_and_stale']) for i,p in [('LM-01','exact current signed local source assignment intent'),('LM-02','complete independently reviewed source binding may pass intent only; legacy or unresolved editorial stays held and actual downstream sound/listening remains mandatory')]]

def execute_authorized(c,m,plan_id,*,approved_media=False):
    need(approved_media is True,'owner build-only hold; local mix execution not authorized')
    MA.active('local-stems')
    # A metadata draft or unresolved review may never enter the actual worker.
    # Normal runner must provide its fresh independent production witnesses.
    from finish import production_cels as PC
    live=Manifest(m.path,project=m.project,trust=m.trust)
    PC.approved(c,live,[plan_id]);bid,reviews=selected(live,plan_id)
    P=derive(live,bid,reviews);need(P==doc(live,plan_id),'exact local mix intent differs from current signed parents')
    D,ed,_=live_catalog(live,bid)
    voice=_voice(live,ed,P['samples_per_channel'])
    arrays={}
    for cue in P['cues']:
        i=cue['asset']['id'];a=live.d['artifacts'][i];need(all(a[k]==cue['asset'][k] for k in ('version','sha256','fp')),'stale local asset')
        if i not in arrays:arrays[i]=SM.pcm(SM.read(live.file(i),a['sha256']),cue['asset_duration'],mono=True)
    result=numerical_mix(P,arrays,voice)
    need(derive(live,bid,reviews)==P,'source authority changed during numerical mix')
    return result

COMMAND='finish/local_sfx_mix.py';OUTPUT='sound/local-mix-plan/local-sfx-mix-plan.json'
def run_plan(m,root,project,selected_ids,guards=(),output=None,*,declared=None,code_only=True):
    """Trusted in-process metadata-only candidate. No generic CLI can elevate
    it into actual audio execution; normal runner registers and re-gates."""
    need(type(code_only) is bool,'explicit metadata stage flag')
    if code_only:
        need(output is None,'code-only preview cannot target output')
        return dict(format='local-sfx-mix-preview-1',authority='CODE_ONLY',release=False)
    from finish import production_cel_worker as CW
    import mux_coordinator as MC
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and declared['kind']==KIND and declared['path']==OUTPUT,'wrong exact local mix output declaration')
    hits=[s for s in project['stages'] if declared['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1,'missing exact local mix stage');s=hits[0]
    need(s.get('run')==['{py}',COMMAND,'plan'] and s.get('cwd','.')=='.' and s.get('makes')==[declared] and not s.get('diagnostic'),'wrong trusted local mix plan command')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected_ids,guards)
    direct=[i for i in selected_ids if rec[i][1]['kind']!='code'];need(len(direct) in (1,3) and set(direct)==set(s['inputs']),'exact binding with late decisions or two direct file reviews required')
    want_code={Path(root).resolve()/z for z in (COMMAND,'finish/sound_assets.py','finish/sound_editorial.py','finish/sound_worker.py','finish/sound_master.py','finish/sound_review_handoff.py')}
    need(want_code<={Path(rec[i][0]).resolve() for i in [*selected_ids,*guards] if rec[i][1]['kind']=='code'},'missing exact local mix direct code')
    b=[i for i in direct if rec[i][1]['kind'] in (A.KIND,'reviewed-sfx-binding')];need(len(b)==1,'exact selected binding missing');bid=b[0]
    rev={}
    for i in direct:
        if i==bid:continue
        r=doc(live,i);k=r.get('kind');need(k in ('rights','listening') and k not in rev,'foreign review role');rev[k]=i
    P=derive(live,bid,rev);CW.snapshot_same(live,c,rec,selected_ids,guards);CW.attempt_folder(live,p)
    q=MC.target(p,declared);raw=SM.enc(P);MC.create_parent(p,q)
    try:
        with q.open('xb') as f:f.write(raw)
        MC.assert_only(p,q);need(SM.sha(q.read_bytes())==SM.sha(raw),'staged exact mix intent changed')
        CW.snapshot_same(live,c,rec,selected_ids,guards)
    except Exception:
        MC.cleanup_exact(p,q,SM.sha(raw));raise
    return dict(format=RULES,authority='STAGED_LOCAL_SOURCE_MIX_INTENT_ONLY',release=False,provider_authorized=False,selected=MC.selected_pins(rec,selected_ids),guards=MC.selected_pins(rec,guards),outputs={declared['id']:dict(kind=KIND,path=OUTPUT,sha256=SM.sha(raw),bytes=len(raw))},requires_gate=RULES)
if __name__=='__main__':raise SystemExit('trusted in-process local mix plan only, no standalone execution')
