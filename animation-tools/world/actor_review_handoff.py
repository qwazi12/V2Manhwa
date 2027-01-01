"""Exact duplicate pre-art review handoff, never an acting/perception PASS.
The same registered actor-state track carries a mandatory later actor-art
checker. Only known independently current source and native visibility
scope can move duplicate WREC-ACTV/ACT-VIS there. All other failures/holds
stay at the current gate; no pixels or external reviewer are manufactured.
"""
from grey3d.motion3_clock import MotionClock
import unicodedata
from world import state_gate as WG,actor_state as ACT
from studio import signer as SG
from finish import production_cels as PC

def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(a):return PC.pin(a)
def complete_actor_measurement(F,actors,n):
    # Explicit measured exact actor roster, not a neighboring actor's row.
    rr=[f for f in F if f['rule']=='WREC-ACT' and f['entity'] in actors]
    return len(rr)==len(actors) and {f['entity'] for f in rr}==set(actors) and all(f['verdict']=='PASS' and f.get('evidence',{}).get('kind')=='measured' and f.get('units')==[[0,n]] and not f.get('missing_units') and f.get('native_range_encoding')=='half-open' for f in rr)

def scope_offer(c,m,R,a,mi,pi,bi,vi,M,P,B,T,V,F,*,policy=None):
    """Independent exact current source/geometry and current mandatory
    successor route. No review approval or independent audition implied.
    pi is the source plan, bi the actor state plan, vi the visibility.
    """
    import gateset as GS,policy as PL
    from world import actor_performance as AP
    policy=PL.POLICY if policy is None else policy
    need(m.source_ok() and a['kind']==WG.ACT_KIND and not a['draft'] and vi and V is not None,'current approved source and independently bound visibility required')
    next_rule=policy['gates'].get(WG.ACT_KIND,{}).get('actor-art');route=GS.routed(WG.ACT_KIND,'actor-art')
    need(next_rule==AP.RULES and route and route[0] is AP.gate,'mandatory exact independent actor-art successor absent')
    C=MotionClock.from_motion(M);need(not any(f['verdict']=='FAIL' or f['verdict']=='NEEDS REVIEW' and f['rule'] not in ('WREC-ACTV','ACT-VIS') for f in F),'unresolved actual source/native actor behavior remains held')
    need(complete_actor_measurement(F,{q['id'] for q in B['cast']},C.samples_n),'complete independent actor-state measurement missing')
    def current(i,gate):
        v=R[i][0];rv=policy['gates'].get(v['kind'],{}).get(gate);r=GS.routed(v['kind'],gate)
        need(rv and r and not v['draft'],'missing current independent source/visibility route')
        fs=GS.witness_rows(m,i,v['version'],v['fp'],gate,rv);need(fs and not any(f['verdict']=='FAIL' for f in fs),'current independent source/visibility witness absent/failed');return fs,rv
    sp,srv=current(bi,'source-proof');need(any(f['rule']=='WSP-01' and f['verdict']=='PASS' and f.get('evidence',{}).get('kind')=='measured' and f.get('units') and not f.get('missing_units') for f in sp) and not m.findings(bi,'source-proof',rule_version=srv),'independent approved actor source proof unresolved')
    vis,vrv=current(vi,'visibility');need(AP.ready_witness(vis,'VIS-01',vi,[[0,C.terminal_i]]),'complete native geometry witness absent')
    sc=AP.scope(B,M,T,V,P);need(sc and not any(q['geometry_unknown'] for q in sc),'native actor visibility/occlusion scope remains unknown')
    ids=[q['id'] for q in sc];need(len(ids)==len(set(ids)),'duplicated exact actor-art scope')
    return dict(format='actor-art-review-handoff-1',artifact=pin(a),gate='actor-art',rule='ACT-ART02',rule_version=next_rule,source_event=m.d['source']['event'],roles={k:pin(R[i][0]) for k,i in (('plan',pi),('motion',mi),('actor_plan',bi),('visibility',vi))},source_proof_rule=srv,visibility_rule=vrv,scope_sha256=AP.digest(sc),scope_ids=ids,native_samples=C.samples_n,authority='DELEGATED_EXACT_INDEPENDENT_REVIEW_NOT_APPROVED')

def replace(F,offer):
    old=[f for f in F if f['rule'] in ('WREC-ACTV','ACT-VIS')]
    need(len(old)==2 and {f['rule'] for f in old}=={'WREC-ACTV','ACT-VIS'} and all(f['verdict']=='NEEDS REVIEW' for f in old),'no exact duplicate review pair')
    out=[]
    for f in F:
        if f not in old:out.append(f);continue
        out.append(dict(f,verdict='NOT APPLICABLE',unit='acting-scope delegated, not approved',units=offer['scope_ids'],missing_units=[],observed='Duplicate pre-art actor review belongs to the exact mandatory independent actor-art successor; no acting, perception or final pixels approved',reason=dict(type='exact-independent-actor-art-successor',text='Exact same source/native actor and visibility scope; separate current ACT-ART02 judgments remain mandatory and unresolved'),actor_art_successor=offer,delegated_from={k:f[k] for k in ('rule','observed','unit','units','missing_units','verdict')}))
    return out

def validate_handoff(c,m,R,a,mi,pi,bi,vi,M,P,B,T,V,F):
    from world import actor_performance as AP
    delegated=[f for f in F if f['rule'] in ('WREC-ACTV','ACT-VIS') and f['verdict']=='NOT APPLICABLE']
    if not delegated:return None
    need(len(delegated)==2 and {f['rule'] for f in delegated}=={'WREC-ACTV','ACT-VIS'},'partial duplicate actor-art handoff')
    offer=scope_offer(c,m,R,a,mi,pi,bi,vi,M,P,B,T,V,F)
    for f in delegated:
        need(f.get('actor_art_successor')==offer and (f.get('reason') or {}).get('type')=='exact-independent-actor-art-successor' and f.get('unit')=='acting-scope delegated, not approved' and f.get('units')==offer['scope_ids'] and not f.get('missing_units'),'stale or foreign actor-art handoff')
        old=f.get('delegated_from');need(isinstance(old,dict) and old.get('rule')==f['rule'] and old.get('verdict')=='NEEDS REVIEW','missing original duplicate review scope')
    return offer

def independent_resolution(m,i,v,f):
    """Exact reviewer role, not generic owner-as-reviewer permission."""
    if not m.source_ok() or not m._resolved(i,v,f):return False
    source=m.d['source'];a=m.d['artifacts'][i]
    for r in m.d['resolutions']:
        if not (r.get('artifact')==i and r.get('gate')==v['gate'] and r.get('rule_version')==v['rule_version'] and r.get('version')==a['version'] and r.get('fp')==a['fp'] and r.get('finding')==f['finding']):continue
        normalize=lambda x:unicodedata.normalize('NFKC',x).casefold().strip()
        if not isinstance(r.get('by'),str) or not isinstance(source.get('by'),str) or not normalize(r['by']) or not normalize(source['by']) or not r.get('key_id') or not source.get('key_id') or normalize(r['by'])==normalize(source['by']) or r['key_id']==source['key_id']:continue
        q=dict(action='resolve',i=i,gate=r['gate'],rule_version=r['rule_version'],finding=r['finding'],decision='resolved',evidence=dict(reason=r.get('reason'),evidence=r.get('evidence')))
        if m._signed(r,'reviewer',**q):continue
        facts=m._facts(who=r['by'],key=r['key_id'],event=r['event'],time=r['time'],**q)
        try:
            if SG.verify(facts,r['sig'],m.trust,'reviewer')=='reviewer':return True
        except (ValueError,TypeError,OSError):continue
    return False

def reviewed(m,i):
    """Mandatory later exact independent ACT-ART02 verification. Does not
    rerun media or auto-sign a decision. Current source/actor/visibility
    gate witness required even if an older approval is on disk."""
    import gateset as GS,policy as PL
    from world import actor_performance as AP
    a=m.d['artifacts'][i];rv=PL.POLICY['gates'].get(WG.ACT_KIND,{}).get('actor-art');route=GS.routed(WG.ACT_KIND,'actor-art');need(a['kind']==WG.ACT_KIND and not a['draft'] and rv==AP.RULES and route and route[0] is AP.gate,'exact independent actor-art gate absent')
    fs=GS.witness_rows(m,i,a['version'],a['fp'],'actor-art',rv);v=m.verdict(i,'actor-art',rv);need(fs and v and not any(f['verdict']=='FAIL' for f in fs),'current independent actor-art witness unavailable or failed')
    need(len([f for f in fs if f['rule']=='ACT-ART01' and f['verdict']=='PASS'])==1,'complete current actor-art scope missing')
    c=GS.Ctx(WG.ROOT,{},m.file(i),m=m,id=i);live,R=WG.snapshot(c);a=R[i][0];mi,M=WG.one(live,R,a,('motion',),'motion-3');bi,B=WG.one(live,R,a,('actor-state-plan',),ACT.INPUT);pi,P=WG.one(live,R,a,('plan-2',),'plan-2');vi,V=WG.one(live,R,a,('actor-visibility',),ACT.VIS);T=WG.read(c.file)
    sc=AP.scope(B,M,T,V,P);need(sc and not any(q['geometry_unknown'] for q in sc),'unresolved exact native actor geometry')
    raw=GS.witness_rows(live,i,a['version'],a['fp'],'actors',PL.POLICY['gates'][WG.ACT_KIND]['actors']);need(raw and validate_handoff(c,live,R,a,mi,pi,bi,vi,M,P,B,T,V,raw),'no exact current duplicate actor-art scope handoff')
    review=[f for f in fs if f['rule']=='ACT-ART02'];expected={q['id']:q for q in sc};need(len(review)==len(expected) and len(expected)==len(sc),'incomplete independently reviewed actor-art scope')
    seen=set()
    for f in review:
        q=f.get('acting_scope') or {};key=q.get('id');need(key in expected and key not in seen and q==expected[key] and f.get('scope_sha256')==AP.digest(q) and f.get('entity')==q['actor'] and f.get('native_range')==q['native_range'] and f.get('unit')=='acting-scope' and f.get('units')==[key] and f['verdict']=='NEEDS REVIEW' and f.get('evidence',{}).get('kind')=='proxy' and not f.get('missing_units') and independent_resolution(live,i,v,f),'actual independent enrolled actor-art reviewer resolution missing or foreign');seen.add(key)
    return review
