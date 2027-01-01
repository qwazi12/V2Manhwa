"""Current catalog chapter coverage through exact independent source plans.
No raw producer omission roster, no media. Canonical source authorization and
actual panel→reader unit→beat→shot inventory are separately replayed.
"""
from fractions import Fraction
from pathlib import Path
from motion import worker as W
from plan import schema as X,chapter_intent as CI,chapter_scene_assembly as CS,chapter_scene_record as SR,planner as PP,story
RULES='chapter-coverage-record-1';KIND='chapter-coverage';PATH='chapter-coverage.json'
class Refused(ValueError):pass
def need(x,s):
    if not x:raise Refused(s)
def canon(d):return W.canon(d)+b'\n'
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
    need(len(ids)==len(set(ids)),'duplicate coverage role');A=m.d['artifacts'];ids=[i for i in ids if A[i]['kind']!='code'];roles={}
    for i in ids:
        k=A[i]['kind'];need(k not in roles,'duplicate role '+k);roles[k]=i
    multi=SR.KIND in roles
    need(set(roles)==({'data','chapter-source-record','series-research',SR.SOURCE,SR.KIND} if multi else {'data','chapter-source-record','series-research','plan-2'}),'exact direct canonical package, chapter source and plan/scene roles required')
    pkg=roles['data'];rec=roles['chapter-source-record'];q,ctx=registered_context(m,root,project,rec,pkg)
    from series import research_record as RR
    rr=roles['series-research'];need({pkg,rec}=={i for i in SR.direct(m,rr) if A[i]['kind']!='code'},'series research source scope differs');SR.verified(m,root,project,rr,RR.gate)
    if multi:
        s=roles[SR.SOURCE];a=roles[SR.KIND];need({pkg,rec,s}=={i for i in SR.direct(m,a) if A[i]['kind']!='code'},'scene assembly has unrelated source/plan')
        plan=SR.source_selected(m,root,project,[i for i in SR.direct(m,s) if A[i]['kind']!='code']);need(W.exact_json(m.file(s).read_bytes(),'source semantic plan')==plan,'scene source semantic bytes differ');P=plan['plan']
        assembly=SR.assembly_selected(m,root,project,[pkg,rec,s]);need(W.exact_json(m.file(a).read_bytes(),'scene assembly')==assembly,'registered scene assembly differs from exact independent replay')
    else:P=original_plan(m,root,project,roles['plan-2'],q,pkg,rec);assembly=None
    D=downstream(P,q,assembly);C=ctx['catalog'];n=ctx['n'];at=ctx['at'];kw={k:ctx[k] for k in ('resolver','verify','manifests')};report=CAT.coverage(C,n,D,at,**kw)
    need([r['unit'] for r in report['rows']]==q['chapter_context']['ordered_panels'],'coverage roster differs from canonical catalog chapter')
    # Preserve actual catalog-event semantic debt from normal source checks.
    events=[x for x in ctx['asof']['facts']+ctx['asof']['superseded'] if x['kind']=='event' and any(s['chapter']==n for s in x['spans'])];semantic=CAT.semantics(C,n,CAT.plan_events(P,q['chapter_context']['reader_unit_map']),at,**kw) if events else []
    return dict(format=RULES,authority='CANONICAL_SOURCE_PANEL_TO_EDIT_PLAN_COVERAGE_ONLY_NOT_RENDERED_VISUAL_OR_NARRATION',production_blocking=True,source_plan_sha256=P['plan_sha256'],assembly_sha256=assembly['assembly_sha256'] if assembly else None,request_sha256=q['request_sha256'],as_of=at,downstream=D,coverage=report,semantic_findings=semantic)

def gate(c):
    from world import state_gate as WG
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a['draft'],'chapter coverage remains diagnostic');ids=[r['id'] for r in a['parents'] if S[r['id']][0]['kind']!='code'];out=selected(m,c.root,c.project,ids);need(c.file.read_bytes()==canon(out),'coverage record differs from exact canonical source replay');need(WG.snapshot(c)[1]==S,'coverage ancestry changed')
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
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected_ids,guards);ids=[i for i in selected_ids if rec[i][1]['kind']!='code'];need(ids==hits[0]['inputs'],'coverage selected scope differs');d=selected(live,root,project,ids);raw=canon(d)
    def fresh():
        _,_,now=CW.selected_tree(live,root,project,selected_ids,guards);need(now==rec and canon(selected(live,root,project,ids))==raw,'source/coverage scope changed')
    fresh();W.atomic_output(p,{PATH:raw});f=p/PATH
    try:fresh();need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'staged coverage changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,output=dict(id=declared['id'],kind=KIND,path=PATH,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected_ids],guards=[PC.pin(rec[i][1]) for i in guards],production_release=False,production_eligible=False)
REGISTRY=[dict(id=i,family='chapter-coverage-record',purpose=p,applies_to=['studio'],inputs=['chapter-reader-package-1','chapter-coverage-record-1'],unit='item',tolerance='exact canonical live source set, independent source-plan and actual shot replay',tolerance_source='canonical series catalog',department='planning',severity='blocking',checker='series/chapter_coverage_record.py:gate',controls=['f5_chapter_coverage_routes:test_actual_ordinary_coverage'],faults=['f5_chapter_coverage_routes:test_planted_coverage_faults']) for i,p in [('CHC-01','exact current chapter source and independent coverage replay'),('CHC-02','complete canonical panels through reader units, beats and actual source edit shots'),('CHC-03','source omissions and rendered semantic fidelity review remain held')]]
