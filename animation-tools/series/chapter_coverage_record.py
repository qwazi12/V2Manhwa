"""Current catalog chapter coverage through exact independent source plans.
No raw producer omission roster, no media. Canonical source authorization and
actual panel→reader unit→beat→shot inventory are separately replayed.
"""
from fractions import Fraction
from pathlib import Path
from motion import worker as W
from plan import schema as X,chapter_intent as CI,chapter_scene_assembly as CS,chapter_scene_record as SR,planner as PP,story
RULES='chapter-coverage-record-2';KIND='chapter-coverage';PATH='chapter-coverage.json';WORKER='series/chapter_coverage_record.py';MODE=KIND
class Refused(ValueError):pass
def need(x,s):
    if not x:raise Refused(s)
def canon(d):return W.canon(d)+b'\n'
def declaration(i):
    from studio import department_graph as DG
    need(DG.identifier(i),'invalid exact chapter coverage identity')
    return dict(id=i,kind=KIND,path=PATH)
def roles(kinds):
    k=list(kinds)
    return len(k)==len(set(k)) and set(k) in ({'data','chapter-source-record','series-research','plan-2'},{'data','chapter-source-record','series-research',SR.SOURCE,SR.KIND})

def graph_scope(st,stages,home,root):
    """Closed static direct/ancestral source role preflight, no source reads.
    Actual current signed source, reader and catalog replay remain mandatory.
    """
    from studio import run as RUN,production_contract as PC,policy as PL
    by={q['id']:q for q in stages};need(len(by)==len(stages),'duplicate chapter stage identity')
    out={i:PC.source_outputs(q,home,PL.POLICY,root) for i,q in by.items()}
    owner={o['id']:(i,o) for i,rows in out.items() for o in rows}
    need(len(owner)==sum(len(rows) for rows in out.values()),'duplicate chapter source artifact declaration')
    roster={i:[o['id'] for o in rows] for i,rows in out.items()}
    def selected(i):
        q=by[i];return {j for j in RUN.selected_inputs(q,roster) if owner[j][1]['kind']!='code'}
    ids=selected(st['id']);available={o['id'] for dep in st.get('needs',[]) for o in out[dep] if o['kind']!='code'}
    need(st.get('diagnostic') is True and st.get('run')==['{py}',WORKER,MODE] and not st.get('guard_inputs') and ids==available and roles(owner[i][1]['kind'] for i in ids),'exact selected diagnostic canonical chapter coverage roles required')
    r={owner[i][1]['kind']:i for i in ids};pkg=r['data'];rec=r['chapter-source-record'];research=r['series-research']
    need(owner[pkg][1].get('source') is True and pkg in selected(owner[rec][0]),'coverage chapter package must be the original direct selected source root')
    need(by[owner[research][0]].get('run')==['{py}','series/research_record.py','series-research'] and selected(owner[research][0])=={pkg,rec},'foreign series research source/record scope or producer')
    rec_cmd=by[owner[rec][0]].get('run') or []
    # Both already-supported source replay routes are exact current roles;
    # the legacy source-record CLI independently replays explicit package
    # and spec. Do not infer source authority from a same-kind label.
    replay=rec_cmd==['{py}','plan/chapter_scene_record.py',SR.REPLAY]
    if not replay and rec_cmd[:2]==['{py}','series/chapter_source_record.py']:
        replay=rec_cmd.count('--package')==1 and rec_cmd[rec_cmd.index('--package')+1:rec_cmd.index('--package')+2]==[pkg] and rec_cmd.count('--spec')==1 and bool(rec_cmd[rec_cmd.index('--spec')+1:rec_cmd.index('--spec')+2]) and rec_cmd[rec_cmd.index('--spec')+1] in selected(owner[rec][0])
    need(replay,'foreign chapter source replay producer')
    def one_role(i,k):
        found=[j for j in selected(owner[i][0]) if owner[j][1]['kind']==k]
        need(len(found)==1,'missing independent source normalization/reading '+k)
        return found[0]
    def plan_scope(i):
        inputs=selected(owner[i][0]);need({pkg,rec}<=inputs,'foreign chapter package or source record in plan')
        s=one_role(i,'story-source');rd=one_role(i,'story-reading')
        need(by[owner[s][0]].get('run')==['{py}','studio/source_normalization.py','normalize-source'] and by[owner[rd][0]].get('run')==['{py}','studio/source_normalization.py','normalize-reading'] and {pkg,rec}<=selected(owner[s][0]) and {pkg,s}<=selected(owner[rd][0]),'foreign independently normalized source/reading ancestry')
    if SR.KIND in r:
        sp,a=r[SR.SOURCE],r[SR.KIND]
        need(by[owner[sp][0]].get('run')==['{py}','plan/chapter_scene_record.py',SR.SOURCE] and by[owner[a][0]].get('run')==['{py}','plan/chapter_scene_record.py',SR.KIND] and selected(owner[a][0])=={pkg,rec,sp},'foreign exact chapter scene assembly/source plan')
        plan_scope(sp)
    else:
        i=r['plan-2'];cmd=by[owner[i][0]].get('run') or []
        compiled=cmd==['{py}','studio/source_normalization.py','compile-plan']
        adopted=cmd[:3]==['{py}','studio/project_factory.py','adopt'] and cmd.count('--kind')==1 and cmd[cmd.index('--kind')+1:cmd.index('--kind')+2]==['plan-2']
        need(compiled or adopted,'coverage requires current original source plan, not retimed/foreign plan producer')
        plan_scope(i)
    return True
def registered_context(m,root,project,record_id,package_id):
    from series import chapter_source_record as CSR,reader_bridge as RB
    from studio import chapter_project_entry as CE
    from gateset import Ctx
    # Current signed source gate runs before exposing any package/context.
    SR.verified(m,root,project,record_id,CSR.gate)
    r=W.exact_json(m.file(record_id).read_bytes(),'chapter source replay receipt');need(r['package']['id']==package_id,'foreign source package')
    live,rows=CSR.from_manifest(Ctx(root,project,m.file(record_id),m=m,id=record_id),r)
    a=rows[r['source_spec']['id']];F=CSR.RegisteredFiles(Path(a['path']).parent.resolve(),rows)
    spec=RB.parse(F.read(dict(path=a['path'],sha256=a['sha256']),'registered replay spec'),'source specification');d,status,ctx=CE.chapter(spec['source'],F,live.trust,CSR.now())
    need(d is not None and status['status']=='AUTHORIZED_LOCAL_SOURCE','current source grant unavailable')
    truth=RB.parse(F.read(dict(path=rows[package_id]['path'],sha256=rows[package_id]['sha256']),'registered canonical chapter package'),'package')
    need(d==truth and F.used=={i for i,k in rows.items() if k['kind']!='code'},'current exact source roster/package changed')
    F.verify();return d['request'],ctx

def original_plan(m,root,project,i,q,package,record):
    from studio import source_normalization as SN
    a=m.d['artifacts'][i];need(a['kind']=='plan-2' and {package,record}<=SR.direct(m,i),'ordinary single scene plan lacks exact source scope')
    ids=SR.direct(m,i);src=[j for j in ids if m.d['artifacts'][j]['kind']=='story-source'];R=[j for j in ids if m.d['artifacts'][j]['kind']=='story-reading'];need(len(src)==len(R)==1,'exact independently normalized chapter source and reading required')
    need(package in SR.direct(m,src[0]) and record in SR.direct(m,src[0]) and {package,src[0]}<=SR.direct(m,R[0]),'independent reader source ancestry differs')
    SR.verified(m,root,project,src[0],SN.source_gate);SR.verified(m,root,project,R[0],SN.reading_gate)
    P=W.exact_json(m.file(i).read_bytes(),'ordinary source plan');s=W.exact_json(m.file(src[0]).read_bytes(),'normalized source');r=W.exact_json(m.file(R[0]).read_bytes(),'normalized reading')
    need(s==story.text_source(q['text'],'typed story') and not r['unresolved'],'unresolved source or exact reader mismatch')
    fresh={k:X.sha(W.exact_json((Path(X.HERE)/(k+'.json')).read_bytes(),'planner library')) for k in ('actions','camera','lexicon')};need(fresh==X.library_sha(),'stale planner libraries')
    match=False
    for seconds in (None,Fraction(P['timing']['frames'],24)):
        try:v=PP.make(s,reading=r,seconds=seconds,delivery_rates=(24,48,60));Q,_=CI.adapt(v,q)
        except (PP.PlanError,CI.Refused,ValueError):continue
        if Q==P:match=True;break
    need(match,'single-location source plan not the exact independent reader and canonical source shot replay');return P

def downstream(P,q,assembly=None):
    from series import catalog as CAT
    D=CAT.downstream(q['chapter_context']['reader_unit_map'],plan=P,chapter_request=q)
    # No producer may hide an art unit by labeling it omitted. Canonical
    # credit-only exclusions must be exact and remain review owed; arbitrary
    # omissions require a separate signed scope, not enabled here.
    M={x['unit']:x['panel'] for x in q['chapter_context']['reader_unit_map']};credits={p['panel'] for p in q['chapter_context']['panels'] if p['credit_only']}
    for o in D['omitted']:need(o['kind']=='unit' and M.get(o['id']) in credits and o['by']=='tool:canonical-chapter-credit','noncanonical or unsigned source omission remains blocked')
    if assembly is not None:
        need(CS.merge(P,q,assembly['scenes'])==assembly,'foreign, stale, duplicated or incomplete scene assembly')
        B={b['id']:b for b in D['beats']};rows=[];seen=[]
        for scene in assembly['scenes']:
            for s in scene['shots']:
                ids=[i for i,b in B.items() if set(b['units'])&set(s['source_units']) and max(P['timing']['beats'][i][0],s['window']['plan_frames'][0])<min(P['timing']['beats'][i][1],s['window']['plan_frames'][1])]
                need(ids and set(s['source_units'])<=set().union(*(set(B[i]['units']) for i in ids)),'scene edit shot discarded a canonical beat/unit')
                rows.append(dict(id=s['id'],beats=ids));seen.extend(s['panels'])
        need(set(seen)=={p['panel'] for p in q['chapter_context']['panels'] if not p['credit_only']},'scene shot inventory omitted/foreign panel')
        D['shots']=rows
    return D

def selected(m,root,project,ids):
    from series import catalog as CAT
    need(len(ids)==len(set(ids)),'duplicate coverage role');A=m.d['artifacts'];ids=[i for i in ids if A[i]['kind']!='code'];by_kind={}
    for i in ids:
        k=A[i]['kind'];need(k not in by_kind,'duplicate role '+k);by_kind[k]=i
    multi=SR.KIND in by_kind
    need(roles(by_kind),'exact direct canonical package, chapter source and plan/scene roles required')
    pkg=by_kind['data'];rec=by_kind['chapter-source-record'];q,ctx=registered_context(m,root,project,rec,pkg)
    from series import research_record as RR
    rr=by_kind['series-research'];need({pkg,rec}=={i for i in SR.direct(m,rr) if A[i]['kind']!='code'},'series research source scope differs');SR.verified(m,root,project,rr,RR.gate)
    if multi:
        s=by_kind[SR.SOURCE];a=by_kind[SR.KIND];need({pkg,rec,s}=={i for i in SR.direct(m,a) if A[i]['kind']!='code'},'scene assembly has unrelated source/plan')
        plan=SR.source_selected(m,root,project,[i for i in SR.direct(m,s) if A[i]['kind']!='code']);need(W.exact_json(m.file(s).read_bytes(),'source semantic plan')==plan,'scene source semantic bytes differ');P=plan['plan']
        assembly=SR.assembly_selected(m,root,project,[pkg,rec,s]);need(W.exact_json(m.file(a).read_bytes(),'scene assembly')==assembly,'registered scene assembly differs from exact independent replay')
    else:P=original_plan(m,root,project,by_kind['plan-2'],q,pkg,rec);assembly=None
    D=downstream(P,q,assembly);C=ctx['catalog'];n=ctx['n'];at=ctx['at'];kw={k:ctx[k] for k in ('resolver','verify','manifests')};report=CAT.coverage(C,n,D,at,**kw)
    need([r['unit'] for r in report['rows']]==q['chapter_context']['ordered_panels'],'coverage roster differs from canonical catalog chapter')
    # Preserve actual catalog-event semantic debt from normal source checks.
    events=[x for x in ctx['asof']['facts']+ctx['asof']['superseded'] if x['kind']=='event' and any(s['chapter']==n for s in x['spans'])];semantic=CAT.semantics(C,n,CAT.plan_events(P,q['chapter_context']['reader_unit_map']),at,**kw) if events else []
    return dict(format=RULES,authority='CANONICAL_SOURCE_PANEL_TO_EDIT_PLAN_COVERAGE_ONLY_NOT_RENDERED_VISUAL_OR_NARRATION',production_blocking=True,source_plan_sha256=P['plan_sha256'],assembly_sha256=assembly['assembly_sha256'] if assembly else None,request_sha256=q['request_sha256'],as_of=at,downstream=D,coverage=report,semantic_findings=semantic)

def gate(c):
    from world import state_gate as WG
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a['draft'] and all(S[x['id']][0]['kind']=='code' for x in a.get('guard_parents',[])),'chapter coverage remains diagnostic, no noncode guard roles');ids=[r['id'] for r in a['parents'] if S[r['id']][0]['kind']!='code'];out=selected(m,c.root,c.project,ids);need(c.file.read_bytes()==canon(out),'coverage record differs from exact canonical source replay');need(WG.snapshot(c)[1]==S,'coverage ancestry changed')
        bad=[x for x in out['coverage']['findings']+out['semantic_findings'] if x['verdict']=='FAIL'];review=[x for x in out['coverage']['findings']+out['semantic_findings'] if x['verdict']=='NEEDS REVIEW']
        rows=[row(c,'CHC-01','PASS','complete exact canonical chapter roster and current source replay')]
        if bad:rows.extend(row(c,'CHC-02','FAIL',str(x['rule'])+': '+str(x.get('observed',''))) for x in bad)
        else:rows.append(row(c,'CHC-02','PASS','no measured missing, duplicate, foreign or unauthorized chapter panel/unit/beat/shot claims'))
        rows.append(row(c,'CHC-03','NEEDS REVIEW',f'{len(review)} catalog review findings; actual rendered source fidelity and narration remain independently owed','declared'));return rows
    except (Exception,SystemExit) as e:return [row(c,'CHC-01','FAIL',str(e))]
def row(c,rule,v,msg,kind='measured'):
    a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg[:300],expected='exact canonical catalog chapter and independently registered plan coverage; no invented omissions',evidence=dict(kind=kind,source='live source permission, current catalog and independent source/edit replay',checker='series/chapter_coverage_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,code_only=True):
    from finish import production_cel_worker as CW,production_cels as PC
    if code_only:need(output is None,'code only cannot write');return dict(format=RULES,production_eligible=False)
    need(set(declared)=={'id','kind','path'} and (declared['kind'],declared['path'])==(KIND,PATH),'exact coverage output required');hits=[s for s in project['stages'] if declared in s.get('makes',[])];need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0]['run']==['{py}','series/chapter_coverage_record.py',KIND] and hits[0]['makes']==[declared],'coverage must remain draft')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected_ids,guards);ids=[i for i in selected_ids if rec[i][1]['kind']!='code'];need(ids==hits[0]['inputs'] and all(rec[i][1]['kind']=='code' for i in guards),'coverage selected scope differs or noncode guard supplied');d=selected(live,root,project,ids);raw=canon(d)
    def fresh():
        _,_,now=CW.selected_tree(live,root,project,selected_ids,guards);need(now==rec and canon(selected(live,root,project,ids))==raw,'source/coverage scope changed')
    fresh();W.atomic_output(p,{PATH:raw});f=p/PATH
    try:fresh();need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'staged coverage changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,output=dict(id=declared['id'],kind=KIND,path=PATH,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected_ids],guards=[PC.pin(rec[i][1]) for i in guards],production_release=False,production_eligible=False)
REGISTRY=[dict(id=i,family='chapter-coverage-record',purpose=p,applies_to=['studio'],inputs=['chapter-reader-package-1',RULES],unit='item',tolerance='exact canonical live source set, independent source-plan and actual shot replay',tolerance_source='canonical series catalog',department='planning',severity='blocking',checker='series/chapter_coverage_record.py:gate',controls=['f5_chapter_coverage_routes:test_actual_ordinary_coverage'],faults=['f5_chapter_coverage_routes:test_planted_coverage_faults']) for i,p in [('CHC-01','exact current chapter source and independent coverage replay'),('CHC-02','complete canonical panels through reader units, beats and actual source edit shots'),('CHC-03','source omissions and rendered semantic fidelity review remain held')]]
