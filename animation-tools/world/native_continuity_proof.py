"""Joined, independently replayed native continuity. No perception/art approval."""
from pathlib import Path
from world import continuity_record as CR,state_gate as WG,actor_state as ACT,visibility_worker as VIS,source_state_effects as SSE,prop_continuity as PCW,plan_world as PW
from grey3d.motion3_clock import MotionClock
from plan import continuity_obligations as CO
from fractions import Fraction
KIND='native-continuity-proof'; RULES='native-continuity-proof-1'; PATH=KIND+'.json'
ROLES=('plan-2','stage','motion','camera',CR.LEDGER,CR.AUTHOR,CR.COMPILE,'actor-state-plan','actor-state-tracks','actor-visibility','air-roster','air-spec','air-tracks',SSE.KIND,PCW.KIND)
need=CR.need
def sha(d):return PW.raw_sha(PW.canon(d))
def roles(m,ids):
    a=m.d['artifacts'];ids=[i for i in ids if a[i]['kind']!='code']
    r=CR.roles(m,[i for i in ids if a[i]['kind']!='skeleton'],{k:k for k in ROLES})
    rigs=[i for i in ids if a[i]['kind']=='skeleton'];need(bool(rigs),'missing exact selected skeletons')
    return r,rigs
def scope(P,M,L,AT,V):
    need(CO.verify(P,CO.canon(L)),'source continuity ledger mismatch')
    clock=MotionClock.from_motion(M);per=Fraction(clock.hz)/Fraction(*P['timing']['hz'])
    need(per.denominator==1,'source/native nonintegral clock');per=int(per)
    tracks=ACT.ids(AT['tracks'],'actor tracks');need(set(tracks)==set(L['actors'])==set(V['actors']),'actor universe differs')
    actors={}
    for who,intervals in sorted(L['actors'].items()):
        t=tracks[who]['samples'];v=V['actors'][who];need(len(t)==len(v)==clock.samples_n,'native roster incomplete '+who)
        rows=[];cursor=0
        for q in intervals:
            lo,hi=[x*per for x in q['f']];need(lo==cursor and lo<hi<=clock.terminal_i,'source partition gap '+who);cursor=hi
            for k in range(lo,hi):
                need(t[k]['i']==v[k]['i']==k and t[k]['present']==q['present'],'source/native presence contradiction '+who+' '+str(k))
            rows.append(dict(i=[lo,hi],present=q['present'],in_shot_intent=q['in_shot_intent'],sample_digest=sha(t[lo:hi]),geometry_digest=sha(v[lo:hi])))
        need(cursor==clock.terminal_i and t[-1]['i']==v[-1]['i']==cursor,'terminal tick missing '+who)
        actors[who]=dict(intervals=rows,terminal=dict(i=cursor,state_digest=sha(t[-1]),geometry_digest=sha(v[-1])))
    return actors

def derive_selected(m,root,project,ids):
    from world import precipitation_coordinator as CW
    from gateset import Ctx
    live,c,rec=CW.selected_tree(m,root,project,ids,())
    r,rigs=roles(live,ids)
    def d(k):return WG.read(rec[r[k]][0])
    def direct(k,required):
        a=rec[r[k]][1];x={q['id'] for q in a['parents']}
        need({r[q] for q in required}<=x,'missing exact selected continuity role in '+k)
        for q in x:
            kind=rec[q][1]['kind']
            if kind in r:need(q==r[kind],'foreign direct continuity role '+kind)
    for k,required in [(CR.COMPILE,('plan-2','stage','motion',CR.LEDGER,CR.AUTHOR)),('camera',('motion','stage','plan-2')),('actor-visibility',('motion','camera')),('actor-state-tracks',('plan-2','stage','motion','actor-state-plan','actor-visibility')),(SSE.KIND,('plan-2','stage','motion','actor-state-plan','actor-state-tracks','actor-visibility','air-roster','air-spec','air-tracks')),(PCW.KIND,('plan-2','stage','motion','camera','actor-state-plan','actor-state-tracks','actor-visibility','air-roster','air-spec','air-tracks'))]:direct(k,required)
    vis_direct={q['id'] for q in rec[r['actor-visibility']][1]['parents'] if rec[q['id']][1]['kind']=='skeleton'}
    need(vis_direct==set(rigs),'visibility does not select exact same current rig identities')
    sse_direct=[q['id'] for q in rec[r[SSE.KIND]][1]['parents'] if rec[q['id']][1]['kind'] in ('story-reading','reading','data')]
    need(any(WG.read(rec[i][0]).get('format') in ('reading-1','readings-compared-1') for i in sse_direct),'independent selected source reading absent')
    actual=CR.compile_selected(live,root,project,[r[k] for k in ('plan-2','stage','motion',CR.LEDGER,CR.AUTHOR)])
    need(sha(actual)==sha(d(CR.COMPILE)),'continuity compiler replay differs')
    w=actual['world'];need(not actual['holds'] and not any(q['lane'] in ('all','actor','air') for q in w['unresolved']) and not w.get('native_prop_owner_conflicts'),'unresolved native continuity/source ownership')
    for k,name in [('actor-state-plan','actor_state_plan'),('air-roster','air_roster'),('air-spec','air_spec')]:need(sha(w[name])==sha(d(k)),'compiled role differs '+k)
    M=d('motion');P=d('plan-2');V=d('actor-visibility');AT=d('actor-state-tracks')
    rr={rec[i][1]['sha256']:Path(rec[i][0]).read_bytes() for i in rigs};need(len(rr)==len(rigs),'duplicate skeleton bytes')
    need(sha(VIS.derive(M,d('camera'),rr))==sha(V),'independent geometry replay differs')
    rows=ACT.check(M,d('actor-state-plan'),AT,V)
    need(any(x['rule']=='ACT-00' and x['verdict']=='PASS' for x in rows) and not any(x['verdict']=='FAIL' for x in rows),'actual native actor lifecycle failed')
    # The source/prop gates themselves reconstruct actual native grip,
    # finite support, physical identity, source timing and AIR.
    findings={}
    for k,fn,rule in [(SSE.KIND,SSE.gate,'SSE-01'),(PCW.KIND,PCW.gate,'PCW-01')]:
        f=fn(Ctx(root,project,rec[r[k]][0],m=live,id=r[k]))
        need(any(x['rule']==rule and x['verdict']=='PASS' for x in f) and not any(x['verdict']=='FAIL' for x in f),'actual '+k+' source/physics replay failed')
        if k==PCW.KIND and d(k)['props']:
            need(any(x['rule']=='PCW-02' and x['verdict']=='PASS' for x in f) and {x['entity'] for x in f if x['rule']=='PCW-06' and x['verdict']=='PASS'}==set(d(k)['props']),'incomplete exact prop attachment/support scope')
        findings[k]=dict(measured=[x['rule'] for x in f if x['verdict']=='PASS'],held=[x['rule'] for x in f if x['verdict']=='NEEDS REVIEW'],receipt_sha256=rec[r[k]][1]['sha256'])
    actors=scope(P,M,d(CR.LEDGER),AT,V)
    _,_,after=CW.selected_tree(live,root,project,ids,())
    need(rec==after,'native continuity source changed')
    return dict(format=RULES,parents={i:{k:rec[i][1][k] for k in ('id','kind','version','fp','sha256')} for i in ids if rec[i][1]['kind']!='code'},samples_n=M['samples_n'],actors=actors,source_effects=d(SSE.KIND)['findings'],prop_scope=d(PCW.KIND)['scope'],checks=findings,production_eligible=False,production_blocking=True,status='NEEDS REVIEW',limitations=['source perception, artwork and true force/load/material authority not proved','numeric continuity only; all separate source and visual holds retained'])
def gate(c):
    def row(rule,v,msg,n=None):
        q=CR.row(c,rule,v,msg,'declared' if v=='NEEDS REVIEW' else 'measured')
        q['evidence'].update(checker='world/native_continuity_proof.py',checker_version=RULES)
        if n is not None:q.update(unit='sample',units=[[0,n]] if v=='PASS' else [],missing_units=[] if v=='PASS' else [[0,n]])
        return q
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a['draft'],'proof must remain diagnostic')
        d=derive_selected(m,c.root,c.project,CR.selected(a,S));need(PW.canon(d)==PW.canon(WG.read(c.file)),'native continuity proof differs from replay')
        need(WG.snapshot(c)[1]==S,'native continuity scope changed')
        return [row('NCP-01','PASS','exact joined source/native actor, prop, AIR and geometry state coverage',d['samples_n']),row('NCP-02','NEEDS REVIEW','independent source, actual physical/perception and visual authority still owed',d['samples_n'])]
    except (Exception,SystemExit) as e:return [row('NCP-01','FAIL',e)]
REGISTRY=[dict(id=i,family='native-continuity-proof',purpose=p,applies_to=['studio'],inputs=list(ROLES),unit='sample',tolerance='exact selected native and source continuity replay',tolerance_source='native clock, current independent source, state and geometry gates',department='world',severity='blocking',checker='world/native_continuity_proof.py:gate',controls=['native_continuity_proof:test_two_native_intervals'],faults=['native_continuity_proof:test_guard_only_and_presence_fault']) for i,p in [('NCP-01','exact independently joined native continuity scope'),('NCP-02','unproved source/physical/perception/art remains held')]]

PHYSICAL_RULE='source-physical-execution-1'
def physical_execution(c):
    """Actual current native event evidence, not a source-only acceptance gate.
    Even measured ownership/palm correspondence does not prove force/material.
    """
    def row(rule,v,msg,units):
        q=SSE.row(c,rule,v,msg,units)
        q['evidence'].update(checker='world/native_continuity_proof.py',checker_version=PHYSICAL_RULE)
        return q
    try:
        d=SSE.derive(c);need(PW.canon(d)==PW.canon(WG.read(c.file)),'source event receipt differs from independent native replay')
        m,S=WG.snapshot(c);a=S[c.id][0];kinds={S[q['id']][0]['kind'] for q in a['parents']}
        full={'stage','motion','actor-state-plan','actor-state-tracks','air-roster','air-spec','air-tracks','actor-visibility'}<=kinds
        need(not any(f['status']==SSE.FAIL for f in d['findings']),'source/native event contradiction')
        measured=[f for f in d['findings'] if f['status']==SSE.PASS and f['native_scope'] is not None]
        need(not measured or full,'measured native events without complete selected scope')
        rows=[]
        if full and d['compiled']['source_reading_bound'] and measured:
            for f in measured:
                x=row('NCP-EVENT-01','PASS','exact independently replayed native event state and simultaneous named contact, not force/material proof',[f['id']]);x['native_scope']=f['native_scope'];rows.append(x)
        rows.append(row('NCP-EVENT-02','NEEDS REVIEW','source-only or unmeasured events, actual force/load/material, visual and perception remain held; downstream native-continuity-proof is separate',[f['id'] for f in d['findings']] or [c.id]))
        return rows
    except (Exception,SystemExit) as e:return [row('NCP-EVENT-01','FAIL',str(e),[c.id])]
REGISTRY += [dict(id=i,family='native-continuity-proof',purpose=p,applies_to=['studio'],inputs=['source-state-effects',*ROLES],unit='source-obligation',tolerance='exact source/native event scope',tolerance_source='current independently replayed source effect and native contact evidence',department='world',severity='blocking',checker='world/native_continuity_proof.py:physical_execution',controls=['native_continuity_proof:test_two_native_intervals','source_state_effects:test_native_grip'],faults=['source_state_effects:test_wrong_native_owner']) for i,p in [('NCP-EVENT-01','actual measured native source event scope, no source-only claim'),('NCP-EVENT-02','unknown source/force/material/perception/art remains held')]]
