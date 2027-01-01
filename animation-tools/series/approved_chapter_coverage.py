"""Independent canonical source-panel/edit-plan admission only, no art/media.

Replays the actual original chapter source and exact independent plan; a
diagnostic coverage packet cannot serve as evidence. Unresolved catalog
semantics or omissions block. Actual narration timing and rendered visual
fidelity are separate mandatory checks, not waived by plan coverage.
"""
from pathlib import Path
from series import chapter_coverage_record as CH, catalog as CAT
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from world import state_gate as WG
KIND='approved-chapter-coverage';RULES=KIND+'-1';PATH=KIND+'.json';WORKER='series/approved_chapter_coverage.py'
ROLES={'source':'data','chapter':'chapter-source-record','research':'series-research','plan':'plan-2','history':'series-research-continuity'}
need=PC.need;wait=PC.wait
def declaration(i):
    need(PC.AD.ident(i),'exact approved chapter coverage id');return dict(id=i,kind=KIND,path=PATH)
def evaluate(d):
    need(d.get('format')==CH.RULES and d.get('production_blocking') is True and d.get('assembly_sha256') is None,'exact original single-location chapter-plan coverage record required')
    rows=d['coverage']['rows'];findings=d['coverage']['findings']+d['semantic_findings']
    need(rows and len({q['unit'] for q in rows})==len(rows),'empty or duplicate source panel coverage roster')
    need(all(q['verdict'] in ('PASS','FAIL','NEEDS REVIEW','NOT APPLICABLE') for q in findings),'unsupported source coverage verdict')
    fail=[q for q in findings if q['verdict']=='FAIL'];hold=[q for q in findings if q['verdict']=='NEEDS REVIEW']
    need(not fail,'canonical chapter plan coverage/semantics fail '+str(fail[:3]))
    return dict(panel_count=len(rows),measured_counts=d['coverage']['counts'],unresolved=hold,exact_source_and_plan_replay_required=True,rendered_visual_verified=False,narration_verified=False,production_release=False)
def derive(m,root,project,s,g):
    from gateset import Ctx
    from series import research_continuity as H
    live,c,rec=CW.selected_tree(m,root,project,s,g)
    ids=[i for i in s if rec[i][1]['kind']!='code'];r={k:[i for i in ids if rec[i][1]['kind']==v] for k,v in ROLES.items()}
    need(len(ids)==len(ROLES) and all(len(x)==1 for x in r.values()) and all(rec[i][1]['kind']=='code' for i in g),'exact direct current chapter/source/research/history/original plan only')
    r={k:v[0] for k,v in r.items()};need(all(a.get('draft') is False for _,a in rec.values()),'diagnostic or stale chapter evidence cannot supply approved coverage')
    wait(live.source_ok(),'current owner source scope required');PC.approved(c,live,[*s,*g])
    hp,ha=rec[r['history']];history=WG.read(hp);need(history['current_research']['id']==r['research'] and r['research'] in PC.selected(ha) and r['history'] in PC.selected(rec[r['plan']][1]),'wrong exact selected chapter history and plan')
    f=H.gate(Ctx(root,project,hp,m=live,id=r['history']));wait(f and all(q['verdict']=='PASS' for q in f),'independent current chapter history unresolved')
    d=CH.selected(live,root,project,[r[k] for k in ('source','chapter','research','plan')]);z=evaluate(d)
    after=CW.snapshot_same(live,c,rec,s,g);need(after.d['source']==live.d['source'],'current source grant changed')
    return dict(format=RULES,roles={k:PC.pin(rec[i][1]) for k,i in r.items()},source_event=live.d['source']['event'],coverage=d,numeric=z,authority='INDEPENDENT_CANONICAL_SOURCE_PANEL_TO_EDIT_PLAN_ONLY',production_release=False)
def gate(c):
    def line(v,o):
        a=c.m.d['artifacts'][c.id];return [dict(rule='APPROVED-CHAPTER-COVERAGE-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(o)[:300],expected='complete independently reviewed canonical source panel/beat/shot coverage; separate actual visual and narrator review',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current authorized chapter catalog and actual independent original plan',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is False,'distinct non-draft chapter coverage required')
        v=derive(m,c.root,c.project,PC.selected(a),PC.guarded(a));need(PC.same(v,WG.read(c.file)) and WG.snapshot(c)[1]==S,'current approved chapter coverage changed')
        if v['numeric']['unresolved']:return line('NEEDS REVIEW',v['numeric']['unresolved'][:3])
        return line('PASS','exact canonical source panel/edit plan and independent source semantic scope; visual and narration still separate')
    except PC.Hold as e:return line('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return line('FAIL',e)
def stage_metadata(m,root,project,s,g,output,declared,*,code_only=True):
    if code_only:need(output is None,'code-only declaration has no output');return dict(format=RULES,production_release=False)
    need(declared==declaration(declared['id']),'wrong approved coverage declaration')
    hit=[q for q in project['stages'] if q.get('makes')==[declared] and q.get('run')==['{py}',WORKER,KIND] and not q.get('diagnostic')]
    need(len(hit)==1,'exact non-draft approved chapter coverage stage')
    p=CW.attempt_folder(m,output);d=derive(m,root,project,s,g);raw=W.canon(d)+b'\n';W.atomic_output(p,{PATH:raw});f=p/PATH
    try:need(W.canon(derive(m,root,project,s,g))+b'\n'==raw and f.read_bytes()==raw,'current chapter coverage changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,output={**declared,'sha256':W.sha(raw)},production_release=False)
REGISTRY=[dict(id='APPROVED-CHAPTER-COVERAGE-01',family='chapter-coverage',department='planning',purpose='exact canonical panel-to-plan coverage independently replays source semantics before native render',applies_to=['studio'],inputs=list(ROLES.values()),unit='artifact',tolerance='no missing/duplicate/foreign source panels or unresolved semantic review',tolerance_source='current independently authorized series catalog and exact source plan',severity='blocking',checker=WORKER+':gate',controls=['approved_chapter_coverage:test_actual_catalog_coverage_controls'],faults=['approved_chapter_coverage:test_bad_or_held_source_coverage'])]
