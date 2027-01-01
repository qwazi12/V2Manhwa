"""Registered recurring-state work from current exact chapter and independently
replayed previous non-draft source research. Draft metadata only. No physical,
visual, provider, current-state or inherited owner approval.
"""
from collections import Counter
from plan.source_population_work import canon
from series import recurring_state_scope as RS,source_integrity as SI,chapter_source_record as CSR,research_record as SR,source_text
from studio import panel_state_work_record as PS,source_normalization as SN,reader_work_orders as RO,role_output as OUT
from motion import worker as W
from finish import production_cels as PC,production_cel_worker as CW
from world import state_gate as WG
KIND=MODE='recurring-source-state-work';RULES=RS.FORMAT;WORKER='studio/recurring_state_work_record.py';GATE=KIND
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'exact recurring state work identity');return dict(id=i,kind=KIND,path=OUT.scoped(i,KIND+'.json'))
def roles(kinds):
    need(Counter(kinds) in (Counter({'data':2,SI.KIND:1,SR.KIND:1}),Counter({'data':2,CSR.KIND:1,SR.KIND:1})),'current raw+proof and exact previous raw+non-draft research only');return True
def derive(c,m,E):
    from gateset import Ctx
    need(m.source_ok(),'current exact owner source scope required')
    ids=[i for i,x in E.items() if x['kind']!='code'];roles([E[i]['kind'] for i in ids])
    previous=next(i for i in ids if E[i]['kind']==SR.KIND)
    ch=next(i for i in ids if E[i]['kind'] in (SI.KIND,CSR.KIND))
    cur=W.exact_json(SN.read(E,ch),'current original proof');cur=cur['source_replay'] if E[ch]['kind']==SI.KIND else cur
    prev=W.exact_json(SN.read(E,previous),'previous series research')
    raw=cur['package']['id'];prior=prev['package']['id'];need(raw!=prior and {raw,prior}=={i for i in ids if E[i]['kind']=='data'},'current/previous raw package roles differ')
    # Current source work is allowed to preserve source review blockers.
    now=PS.derive(c,m,{i:E[i] for i in (raw,ch)})
    need(E[previous]['draft'] is False,'previous research must be exact non-draft current source context')
    A=m.d['artifacts'];need(prior in SN._direct(m,previous),'previous raw package is not exact selected research source')
    p=PC.pin(A[prior]);need(prev['package']==p and not A[prior]['draft'],'previous research parent pin or draft differs')
    parents=SN._direct(m,previous);p_source=[i for i in parents if A[i]['kind']==CSR.KIND];need(len(p_source)==1 and set(parents)=={prior,*p_source} and A[p_source[0]]['draft'] is False,'previous non-draft original source role missing')
    F=SR.gate(Ctx(c.root,c.project,m.file(previous),m=m,id=previous));need(F and all(f['verdict']=='PASS' for f in F),'previous research independently replayed source scope failed')
    # Existing independent non-draft source research authority, separate
    # from any current/art/visual authority. Recheck actual live machine
    # witnesses and current signed source; no producer-authored PASS.
    PC.approved(c,m,[previous])
    _,cq=source_text.source_text(SN.read(E,raw),'chapter-package');_,pq=source_text.source_text(SN.read(E,prior),'chapter-package')
    need(prev['context_sha256']==pq['chapter_context']['context_sha256'] and prev['chapter']==pq['chapter_context']['chapter'],'previous research context differs from exact prior package')
    out=RS.compare(canon(cq),canon(pq));need(out['current_request_sha256']==now['panel_state']['request_sha256'],'current panel state work source differs')
    return dict(format=RULES,authority='EXACT_CURRENT_AND_APPROVED_PRIOR_SOURCE_CONTEXT_WORK_ONLY',source_event=m.d['source']['event'],inputs=dict(current=RO.pin(m,raw),current_source=RO.pin(m,ch),previous=RO.pin(m,prior),previous_research=RO.pin(m,previous)),previous_source_context_verified=True,previous_visual_or_state_approval_transferred=False,current_source_semantics_approved=False,unresolved_current_source=now['unresolved_chapter_source'],state=out,production_release=False,provider_authorized=False)
def stage_metadata(m,root,project,s,g,output,declared,*,code_only=True):
    if code_only:need(output is None,'declaration only');return dict(format=RULES,production_release=False)
    need(declared==declaration(declared['id']),'exact declared recurring state work output')
    live,c,rec=CW.selected_tree(m,root,project,s,g);need(all(rec[i][1]['kind']=='code' for i in g),'recurring state work guards may contain code only')
    ids=[i for i in s if rec[i][1]['kind']!='code'];hits=[z for z in project['stages'] if z.get('makes')==[declared] and z.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0].get('inputs')==ids and not hits[0].get('guard_inputs'),'exact declared diagnostic recurring state work')
    p=CW.attempt_folder(m,output);d=derive(c,live,SN._rows(live,ids));raw=canon(d);f=p/declared['path']
    def fresh():
        m1,c1,r1=CW.selected_tree(live,root,project,s,g);need(r1==rec and derive(c1,m1,SN._rows(m1,ids))==d,'current source history changed');SN._merge_ledger(c,m1)
    fresh();W.atomic_output(p,{declared['path']:raw})
    try:fresh();need(f.is_file() and not f.is_symlink() and f.read_bytes()==raw,'current work changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=MODE,output=dict(declared,sha256=W.sha(raw)),diagnostic=True,production_release=False)
def gate(c):
    def row(v,o):
        a=c.m.d['artifacts'][c.id];return [dict(rule='RECURRING-STATE-WORK-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(o)[:300],expected='exact current original chapter and independently replayed previous non-draft source research, not state transfer',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current immutable approved source history and current source scope',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m,S,a,E=SN.entries(c);need(a['kind']==KIND and a['draft'] is True and all(S[z['id']][0]['kind']=='code' for z in a.get('guard_parents',[])),'diagnostic work only; no source evidence via guard edge')
        d=derive(c,m,E);need(c.file.read_bytes()==canon(d) and WG.snapshot(c)[1]==S,'current recurring state work replay differs');SN._merge_ledger(c,m)
        return row('PASS','exact source history state-work comparison; no current selected state or inherited approval')
    except (Exception,SystemExit) as e:return row('FAIL',e)
def current(m,root,project):
    """Read-only operator display: never promote draft work or dispatch.
    A stored verdict alone is not current source evidence; replay actual gate.
    """
    from gateset import Ctx
    out=[]
    for st in project['stages']:
        if st.get('run')!=['{py}',WORKER,MODE]:continue
        for o in st.get('makes',[]):
            i=o['id'];a=m.d['artifacts'].get(i)
            if not a:out.append(dict(artifact=i,state='PENDING_REGISTERED_SOURCE_WORK',jobs=[]));continue
            try:
                from studio import lineage
                need(a['kind']==KIND and a['draft'] is True and o==declaration(i) and lineage.proven(m,i,st),'recurring state work is not exact current ordinary diagnostic output')
                ctx=Ctx(root,project,m.file(i),m=m,id=i);F=gate(ctx)
            except (Exception,SystemExit) as e:out.append(dict(artifact=i,state='STALE_OR_UNVERIFIED_RECURRING_STATE_WORK',jobs=[],hold=str(e)));continue
            if not F or any(q['verdict']!='PASS' for q in F):out.append(dict(artifact=i,state='STALE_OR_UNVERIFIED_RECURRING_STATE_WORK',jobs=[],hold=F));continue
            d=W.exact_json(m.file(i).read_bytes(),'recurring state work')
            out.append(dict(artifact=i,state=d['state']['status'],jobs=d['state']['occurrences'],holds=d['state']['holds'],unresolved_chapter_source=d['unresolved_current_source'],previous_source_context_verified=d['previous_source_context_verified'],source_semantics_approved=False))
    return out

REGISTRY=[dict(id='RECURRING-STATE-WORK-01',family='recurring-state-work',department='intake',purpose='exact preceding independently replayed source-context history and current panel state work; no transferred approval',applies_to=['studio'],inputs=[RULES],unit='item',tolerance='exact registered current original source plus exact preceding source research and current independent witness',tolerance_source='current authorized original source and prior source-only context',severity='blocking',checker=WORKER+':gate',gate=GATE,controls=['recurring_state_work_record:test_actual_prior_source_research_state_scope'],faults=['recurring_state_work_record:test_actual_prior_source_research_state_scope'])]

def metadata_witnesses(m,root,project,policy,registry,findings):
    """Exact diagnostic artifact evidence identity only, not a scene entity.
    Consume only an independently current actual PASS matching the registered
    gate and exact raw row. Retain raw audit; never suppress any review/fail,
    missing/stale/wrong evidence, or actual source recurring state obligation.
    """
    import gateset as GS
    from studio import lineage,run as RUN
    from manifest import Manifest
    out=[]
    if policy.get('gates',{}).get(KIND)!={GATE:RULES}:return out
    route=GS.routed(KIND,GATE)
    if not route or route[0] is not GS.recurring_state_work_gate or WORKER not in route[1]:return out
    rule=registry.qualify('RECURRING-STATE-WORK-01',GATE)
    if rule is None or registry.by_id[rule].get('checker')!=WORKER+':gate':return out
    for st in project.get('stages',[]):
        try:
            if RUN.coordinator_mode(st)!=MODE:continue
            o=st['makes'][0];i=o['id'];a=m.d['artifacts'][i];need(a['kind']==KIND and a['draft'] is True and st.get('diagnostic') is True and o==declaration(i) and lineage.proven(m,i,st),'not exact current diagnostic work artifact')
            need(set(st['inputs'])=={q['id'] for q in a['parents'] if m.d['artifacts'][q['id']]['kind']!='code'} and all(m.d['artifacts'][q['id']]['kind']=='code' for q in a.get('guard_parents',[])),'current selected source lineage differs')
            matches=[f for f in findings if f.get('rule')=='RECURRING-STATE-WORK-01' and f.get('entity')==i];need(len(matches)==1,'missing or duplicate raw diagnostic recurring state work evidence');f=matches[0]
            need(f.get('gate')==GATE and f.get('verdict')=='PASS' and not f.get('not_run') and f.get('evidence',{}).get('kind')=='measured' and f.get('units')==[i],'only actual independent measured PASS is a metadata identity match')
            witness=GS.witness_rows(m,i,a['version'],a['fp'],GATE,RULES);need(witness==[{k:v for k,v in f.items() if k not in ('gate','not_run')}],'stored or unrelated raw evidence is not a live machine witness')
            c=GS.Ctx(root,project,m.file(i),m=m,id=i);replay=GS.shaped(route[0](c),dict(artifact=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],RULES,allowed_checkers=route[1]);need(replay==witness and Manifest(m.path,m.project,trust=m.trust).d==m.d,'current exact diagnostic work replay changed')
            d=W.exact_json(m.file(i).read_bytes(),'current recurring state work');out.append(dict(artifact=i,raw=f,source_status=d['state']['status'],pending_state_occurrences=len(d['state']['occurrences'])+len(d['state']['holds']),authority='EXACT_DIAGNOSTIC_METADATA_IDENTITY_ONLY_NO_SOURCE_OBLIGATION_COVERED'))
        except (Exception,SystemExit):continue
    return out
