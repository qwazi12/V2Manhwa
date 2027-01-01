"""Independent whole-plan replay from exact current source and reader records.
No supplied choreography/camera/plan candidate, no provider or physical approval.
"""
from pathlib import Path
from plan import schema as X,planner as PP,chapter_intent as CI
from motion import worker as W
from studio import source_normalization as SN
RULES='approved-plan-compilation-2';MODE='compile-plan';KIND='plan-2';PATH='plan.json'
def need(ok,why):
    if not ok:raise ValueError(why)
def rates(project):
    r=project.get('fps',24);r=[r] if type(r) is int else r
    PP.delivery_grid(r);return tuple(sorted(r))
def compile_semantics(src,R,project,chapter=None):
    # Natural timing only. A measured independently approved narration
    # successor is a different mode, never an arbitrary duration override.
    r=rates(project)
    # Canonical chapter uses the shared 24/48/60 authoring lattice even if
    # only a subset is exported; this is the existing chapter intent rule.
    if chapter is not None:r=(24,48,60)
    grid=PP.delivery_grid(r)
    fresh={k:X.sha(W.exact_json((Path(X.HERE)/(k+'.json')).read_bytes(),'current '+k+' library')) for k in ('actions','camera','lexicon')}
    need(fresh==X.library_sha(),'planner semantic and camera library changed in this process')
    need(not R['unresolved'],'source reading unresolved')
    if chapter is None and src.get('kind')=='text':
        from plan import story_scene_assembly as SA
        need(not SA.requires_scene_assembly(R),'multiple source locations require exact separate typed-story scene assembly; no global physical teleport')
    p=PP.make(src,reading=R,delivery_rates=r)
    need(not p['unresolved'] and p['status']=='COMPLETE','source semantic/action plan remains unresolved; no guessed choreography')
    if chapter is not None:
        # The chapter contract independently derives source-aware shot guidance.
        # Current chapter adapter uses exact common two-tick grid when 60fps
        # is offered; otherwise use the actual delivery grid.
        p,report=CI.adapt(p,chapter,grid=grid)
        need(p is not None,'chapter shot/source intent is blocked: '+str(report.get('holds'))[:180])
    bad=[f for f in X.check(p) if f['verdict']=='FAIL']
    need(not bad,'whole plan semantic/coverage/camera/temporal gate failed: '+str(bad[:2])[:180])
    return p

def derive(c,m,E,*,diagnostic):
    from series import research_record as SR,source_text
    from gateset import Ctx
    need(E and all(x['kind'] in ('data','code',SN.SOURCE,SN.READING,'chapter-source-record','series-research','reader-work-orders','series-research-continuity','reader-reveal-set','reader-reveal-register','reader-reveal-comparison') for x in E.values()),'foreign plan input: no raw plan candidate allowed')
    by=lambda k:[i for i,x in E.items() if x['kind']==k]
    ns,rs,csr,research,history=by(SN.SOURCE),by(SN.READING),by('chapter-source-record'),by('series-research'),by('series-research-continuity')
    need(len(ns)==len(rs)==1 and len(csr)==len(research)<=1 and len(history)<=1,'exact normalized source + reading and paired chapter context roles required')
    if not diagnostic:need(all(not E[i]['draft'] for i in E),'non-draft plan cannot descend from draft source evidence')
    # Every reader input selected for this plan must be the precise current
    # direct roster used by the normalized comparison (not an equivalent copy).
    read_ids={i for i in SN._direct(m,rs[0])};actual={i for i,x in E.items() if x['kind'] in ('data',SN.SOURCE,'reader-work-orders','reader-reveal-set','reader-reveal-register','reader-reveal-comparison')}
    need(read_ids==actual,'plan raw source/reader/register/reviewer roles differ from exact normalized reading')
    readE={i:E[i] for i in actual};src,R=SN._reading_proof(c,m,readE,diagnostic=diagnostic)
    need(W.exact_json(SN.read(E,rs[0]),'registered independent reading')==R,'registered normalized reading is not exact current independent comparison')
    source_ids=SN._direct(m,ns[0]);raw=[i for i in source_ids if m.d['artifacts'][i]['kind']=='data'];need(len(raw)==1 and raw[0] in actual,'plan lacks exact normalized source direct raw package')
    pid=raw[0];mode=SN.source_mode(SN.read(E,pid));need((mode=='chapter-package')==bool(csr),'chapter source proof/research missing or foreign')
    q=None
    if csr:
        need(set(source_ids)=={pid,csr[0]} and set(SN._direct(m,research[0]))=={pid,csr[0]},'chapter source and research roles are not exact same current package/record')
        F=SR.gate(Ctx(c.root,c.project,m.file(research[0]),m=m,id=research[0]));need(F and all(f['verdict']=='PASS' for f in F),'current independent series research failed')
        _,q=source_text.source_text(SN.read(E,pid),mode)
        need(diagnostic or len(history)==1,'production chapter plan requires exact current series history continuity; first chapter bootstrap or immediate predecessor')
        if history:
            from series import research_continuity as SH
            h=history[0];prior=W.exact_json(SN.read(E,h),'series source continuity');need(prior['current_research']['id']==research[0] and research[0] in SN._direct(m,h),'history record is not exact selected current series research')
            H=SH.gate(Ctx(c.root,c.project,m.file(h),m=m,id=h));need(H and all(x['verdict']=='PASS' for x in H),'current or prior episode source continuity is blocked or unresolved')
    else:need(not history,'typed story cannot claim unrelated prior chapter history')
    return compile_semantics(src,R,c.project,q)

def gate(c):
    """Mandatory for all non-draft native plans; diagnostic legacy candidates
    remain draft and cannot be promoted. Retimed output separately replays its
    exact independently reviewed original and canonical successor.
    """
    try:
        m,S,a,E=SN.entries(c);need(a['kind']==KIND,'wrong plan kind')
        typed=any(x['kind'] in (SN.SOURCE,SN.READING) for x in E.values());timing=[i for i,x in E.items() if x['kind']=='reviewed-narration-timing']
        if a['draft']:
            # Existing diagnostic candidate adoption is explicitly non-production.
            # Only the new exact coordinator declaration owes whole replay.
            hit=[s for s in c.project.get('stages',[]) if s.get('run')==['{py}','studio/source_normalization.py',MODE] and any(o.get('id')==c.id for o in s.get('makes',[]))]
            if not hit:return [row(c,'NEEDS REVIEW','legacy diagnostic plan is not an approved independently compiled production plan')]
            want=derive(c,m,E,diagnostic=True);need(W.exact_json(c.file.read_bytes(),'draft compiled plan')==want,'draft compiled plan differs from exact deterministic source replay');return [row(c,'PASS','exact diagnostic whole-plan replay; source review and production authority remain separate')]
        need(typed,'non-draft native plan requires normalized source and independent reviewed readers')
        if timing:
            from narration import reviewed_coordinator as RC, source_review as SR
            from gateset import Ctx
            need(len(timing)==1,'ambiguous reviewed narration timing')
            t=W.exact_json(SN.read(E,timing[0]),'reviewed timing');orig=t['inputs']['original_plan']['id'];need(orig in m._upstream(c.id) and orig!=c.id,'reviewed timing does not retain original plan provenance')
            need(not m.d['artifacts'][orig]['draft'],'retimed production plan cannot use a draft original')
            F=gate(Ctx(c.root,c.project,m.file(orig),m=m,id=orig));need(F and all(f['verdict']=='PASS' for f in F),'reviewed narration original plan fails exact full semantic replay')
            direct=[i for i,x in E.items() if x['kind']!='code']
            want=RC.document(m,'reviewed-narration-plan',direct)
            from studio import native_chapter_coverage as NC
            NC.check_retime_guard(m,c,'reviewed-narration-plan',direct,[r['id'] for r in a.get('guard_parents',[])],want)
        else:want=derive(c,m,E,diagnostic=False)
        need(W.exact_json(c.file.read_bytes(),'plan')==want,'plan differs from independently recompiled exact source semantic/timing/camera/shot/state plan')
        from world import state_gate as WG
        need(WG.snapshot(c)[1]==S,'plan source lineage changed during replay');SN._merge_ledger(c,m)
        return [row(c,'PASS','exact independent whole-plan source/camera/timing/shot/state replay; physical and visual proof separate')]
    except (Exception,SystemExit) as e:return [row(c,'FAIL',e)]
def row(c,v,why):
    a=c.m.d['artifacts'][c.id];return dict(rule='APC-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:300],expected='exact full source/review plan replay, not arbitrary resealed candidate',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='actual selected source, raw independent readers, live review, exact natural or independently reviewed narration timing',checker='studio/plan_compilation.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
REGISTRY=[dict(id='APC-01',gate='plan',family='approved-plan-compilation',purpose='source-bound independent complete semantic camera shot timing and world-state plan replay',applies_to=['studio'],inputs=['plan-2','story-source-1','reading-1'],unit='item',tolerance='exact deterministic natural plan or exact independently approved retimed successor',tolerance_source='current independently reviewed source and actual planner',department='planning',severity='blocking',checker='studio/plan_compilation.py:gate',controls=['approved_plan_routes:test_actual_approved_original_story'],faults=['approved_plan_routes:test_actual_approved_original_story'])]
