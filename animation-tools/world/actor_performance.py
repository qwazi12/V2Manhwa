"""Exact pre-art acting/performance review coverage for actual native states.
Every foreground/background actor, state span and reaction is an independent
scoped obligation. No final pixel, source truth or hidden geometry is assumed.
"""
import hashlib,json
from world import state_gate as WG,actor_state as ACT
from grey3d.motion3_clock import MotionClock
RULES='actor-performance-2'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(x):return hashlib.sha256(WG.canonical(x).encode()).hexdigest()
def scope(P,M,T,V,story):
    C=MotionClock.from_motion(M);cast=WG.rows(P,'cast');people=WG.rows(story,'characters');tracks=WG.rows(T,'tracks')
    need(set(cast)==set(people)==set(tracks),'acting scope cast differs from independent story')
    life={w:[bool(r['present']) for r in ACT.partition(C,c['lifecycle'],w+' life')] for w,c in cast.items()}
    vis=ACT.visibility_rows(C,M,cast,life,V)
    scope=[]
    def unknown_ranges(w,a,b):
        out=[]
        for k in range(a,min(b,C.terminal_i-1)+1):
            if not life[w][k]:continue
            uncertain=vis[w][k]=='unknown'
            if V is not None:uncertain=uncertain or bool((V['actors'][w][k].get('geometry') or {}).get('unknown_capsule_names'))
            if uncertain:
                if out and out[-1][1]==k:out[-1][1]=k+1
                else:out.append([k,k+1])
        return out
    for who,c in sorted(cast.items()):
        track=tracks[who];native=track['samples'];C.require_ticks(native);need(track['role']==c['role'],'actor role changed')
        for i,r in enumerate(native):need(type(r['present']) is bool and r['present']==life[who][i] and r['visibility']==vis[who][i],'acting lifecycle/visibility changed at native tick')
        # Lifecycle (including absence and off-camera) and intended actual
        # state spans are covered separately. Review cannot freeze extras.
        for lv in c['lifecycle']:
            a,b=lv['i'];scope.append(dict(id=f'{who}/life/{a}-{b}',actor=who,role=c['role'],native_range=[a,b+1],scope='lifecycle',source=lv,geometry_unknown=unknown_ranges(who,a,b)))
        for st in c['states']:
            a,b=st['i'];want={k:v for k,v in st.items() if k!='i'}
            need(all(native[k]['state']==want and life[who][k] for k in range(a,b+1)),'native state content differs from current intended acting')
            unknown=unknown_ranges(who,a,b)
            scope.append(dict(id=f'{who}/state/{st["id"]}/{a}-{b}',actor=who,role=c['role'],native_range=[a,b+1],scope='state/attention/posture/action/reaction',source=st,geometry_unknown=unknown))
    for e in P['events']:
        for r in e.get('responses',[]):
            who=r['actor'];need(who in cast,'reaction actor omitted');a,b=r['window'];need(0<=a<=b<C.samples_n,'invalid response window')
            unknown=unknown_ranges(who,a,b)
            scope.append(dict(id=f'{who}/reaction/{e["id"]}/{a}-{b}',actor=who,role=cast[who]['role'],native_range=[a,b+1],scope='reaction window',source=dict(event=e['id'],cause=e['reason'],response=r),geometry_unknown=unknown))
    need(bool(scope) and len({x['id'] for x in scope})==len(scope),'missing/duplicate acting scope')
    return scope
def ready_witness(rows,rule,who,units):
    return bool(rows) and not any(x['verdict']=='FAIL' for x in rows) and any(x['rule']==rule and x['entity']==who and x['verdict']=='PASS' and x.get('evidence',{}).get('kind')=='measured' and x.get('units')==units and not x.get('missing_units') for x in rows)
def finding(c,rule,v,msg,who,unit,*,kind='measured',ledger=None):
    a=c.m.d['artifacts'][c.id]
    d=dict(rule=rule,verdict=v,entity=who,unit='acting-scope',shot='all',units=[unit] if v=='PASS' or kind=='proxy' else [],missing_units=[] if v=='PASS' or kind=='proxy' else [unit],observed=f'{unit}: {msg}',expected='exact current actor-state/visibility/source and independent pre-art acting judgment; final pixels separate',
           evidence=dict(kind=kind,source='current independent native actor lifecycle and scoped geometry',checker='world/actor_performance.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    if ledger:d.update(native_range=ledger['native_range'],acting_scope=ledger,scope_sha256=digest(ledger),unit_id=unit)
    return d
def gate(c):
    try:
        from gateset import witness_rows
        from policy import POLICY
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']=='actor-state-tracks','wrong typed actor-state track')
        mi,M=WG.one(m,S,a,('motion',),'motion-3');pi,P=WG.one(m,S,a,('actor-state-plan',),ACT.INPUT);ti,story=WG.one(m,S,a,('plan-2',),'plan-2');si,stage=WG.one(m,S,a,('stage',),'stage-1');vis=WG.one(m,S,a,('actor-visibility',),ACT.VIS,True)
        T=WG.read(c.file);V=vis[1] if vis else None;sc=scope(P,M,T,V,story);C=MotionClock.from_motion(M)
        live=witness_rows(m,c.id,a['version'],a['fp'],'actors',POLICY['gates']['actor-state-tracks']['actors'])
        need(not any(x['verdict']=='FAIL' for x in live or []),'actual native state checker failed')
        from world import actor_review_handoff as AH
        AH.validate_handoff(c,m,S,a,mi,ti,pi,vis[0] if vis else None,M,story,P,T,V,live or [])
        state_ok=all(ready_witness(live,'WREC-ACT',w,[[0,C.samples_n]]) for w in WG.rows(P,'cast'))
        if not state_ok:return [finding(c,'ACT-ART01','NEEDS REVIEW','exact current complete actor-state numerical evidence missing',c.id,c.id,kind='declared')]
        source=S[pi][0];sp=witness_rows(m,pi,source['version'],source['fp'],'source-proof',POLICY['gates']['actor-state-plan']['source-proof'])
        source_ok=bool(sp) and not any(x['verdict']=='FAIL' for x in sp) and any(x['rule']=='WSP-01' and x['verdict']=='PASS' and x.get('evidence',{}).get('kind')=='measured' and not x.get('missing_units') and x.get('units') for x in sp)
        vis_ok=False
        if vis:
            v=S[vis[0]][0];vl=witness_rows(m,vis[0],v['version'],v['fp'],'visibility',POLICY['gates']['actor-visibility']['visibility'])
            vis_ok=ready_witness(vl,'VIS-01',vis[0],[[0,C.terminal_i]])
        F=[finding(c,'ACT-ART01','PASS','complete current native actor-state lifecycle scope independently measured',c.id,c.id)]
        for q in sc:
            complete=source_ok and vis_ok and not q['geometry_unknown']
            F.append(finding(c,'ACT-ART02','NEEDS REVIEW','independent pre-art acting intent, timing, attention, reaction and continuity judgment' if complete else 'source authority or current complete geometry unresolved; independent pre-art review cannot waive that gap',q['actor'],q['id'],kind='proxy' if complete else 'declared',ledger=q))
        need(WG.snapshot(c)[1]==S,'actor performance source changed during check')
        return F
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:return [finding(c,'ACT-ART01','FAIL',str(e),c.id,c.id)]
REGISTRY=[dict(id=r,family='actor-performance',purpose='complete current registered pre-art actor scope' if r=='ACT-ART01' else 'independent actor performance review per lifecycle/state/reaction',applies_to=['studio'],inputs=['actor-state-tracks','actor-state-plan','actor-visibility','motion-3','plan-2'],unit='acting-scope',tolerance='exact native lifecycle/state/reaction scope, no unknown source or geometry waiver',tolerance_source='current numeric state and visibility evidence',department='acting',severity='blocking',checker='world/actor_performance.py',controls=['actor_performance:test_exact_actor_scope'],faults=['actor_performance:test_missing_changed_scope','actor_performance:test_witness_coverage']) for r in ('ACT-ART01','ACT-ART02')]
