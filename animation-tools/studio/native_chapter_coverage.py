"""Exact canonical chapter source coverage bootstrap, not a film waiver.

The approved coverage worker independently replays original permission,
history, panel→reader-unit→beat→shot coverage. Legacy short panel aliases
remain on the whole-film ledger; only exact current source construction can
defer their mismatched old representation. No fictional per-panel PASS.
"""
from pathlib import Path
CHAPTER_RULES={'CAT-03','CAT-04','CAT-05','CAT-06','series/SER-09',
               *('CAT-COV-%02d'%i for i in range(1,8)),
               *('intake/INT-%02d'%i for i in range(1,7)),
               *('coverage/COV-%02d'%i for i in range(1,7)),
               'timeline/TL-03','timeline/TL-05'}
CHAPTER_MODES={'approved-chapter-coverage','source-continuity-requirements','approved-source-continuity','reviewed-narration-timing','reviewed-narration-plan'}
def need(ok,why):
    if not ok:raise ValueError(why)
def is_chapter(m,p):
    return any(m.d['artifacts'][i]['kind']=='chapter-source-record' for i in m._upstream(p))
def covered_retime(m,proof,retimed):
    """Independent semantic crosswalk only. Exact signed narration timing and
    original approved panel coverage remain separate caller prerequisites.
    Recompute authoritative chapter downstream relation, don't trust copied
    panel IDs, and don't use old camera/motion timestamps as new evidence.
    """
    from motion import worker as W
    from series import chapter_coverage_record as C
    from plan import chapter_intent as CI
    q=W.exact_json(m.file(proof['roles']['source']['id']).read_bytes(),'original canonical chapter package')['request']
    CI.verify_plan_context(retimed,q)
    D=C.downstream(retimed,q)
    need(D==proof['coverage']['downstream'],'reviewed narration retime changed exact canonical panel/reader-unit/beat/shot/omission roster')
    original=W.exact_json(m.file(proof['roles']['plan']['id']).read_bytes(),'approved original chapter plan')
    need(retimed['source']==original['source'] and retimed['reader']==original['reader'] and retimed['actions']==original['actions'],'reviewed narration retime changed exact source/reading/action meaning')
    return D

def original_for_timing(m,mode,ids):
    from narration import source_review as SR
    from motion import worker as W
    if mode=='reviewed-narration-timing':
        plans=[i for i in ids if m.d['artifacts'][i]['kind']=='plan-2']
        need(len(plans)==1,'exact original source plan for reviewed chapter timing required')
        return plans[0]
    need(mode=='reviewed-narration-plan','unexpected source timing mode')
    t=[i for i in ids if m.d['artifacts'][i]['kind']==SR.KIND]
    need(len(t)==1,'exact reviewed narration timing direct role required')
    return W.exact_json(m.file(t[0]).read_bytes(),'reviewed narration timing')['inputs']['original_plan']['id']

def check_retime_guard(m,c,mode,ids,guards,retimed):
    """Both timing and final plan constructors consume the same current
    original approved panel coverage guard, no substitute by ancestry.
    The actual independently replayed narration plan is the argument.
    """
    from finish import production_cels as PC
    from motion import worker as W
    from narration import source_review as SR
    original=original_for_timing(m,mode,ids)
    if not is_chapter(m,original):
        need(not any(m.d['artifacts'][i]['kind']=='approved-chapter-coverage' for i in guards),'foreign chapter proof on nonchapter narration')
        return None
    cover=verify_guard(m,c,original,guards)
    if mode=='reviewed-narration-plan':
        t=next(i for i in ids if m.d['artifacts'][i]['kind']==SR.KIND)
        need({i for i in PC.guarded(m.d['artifacts'][t]) if m.d['artifacts'][i]['kind']!='code'}=={cover},'reviewed timing did not consume this exact original approved chapter coverage guard')
    proof=W.exact_json(m.file(cover).read_bytes(),'actual current approved original chapter coverage')
    covered_retime(m,proof,retimed)
    return cover

def verify_guard(m,c,plan,guards):
    """Exact independently replayed current approved chapter proof required
    for chapter symbolic source obligations; typed prose needs none."""
    from series import approved_chapter_coverage as A
    from finish import production_cels as PC
    from motion import worker as W
    from gateset import Ctx
    ids=[i for i in guards if m.d['artifacts'][i]['kind']!='code']
    if not is_chapter(m,plan):
        need(not ids,'typed source obligations cannot consume foreign chapter proof')
        return None
    need(len(ids)==1,'one exact current approved chapter coverage guard required')
    i=ids[0];a=m.d['artifacts'][i]
    need(a['kind']==A.KIND and a['draft'] is False,'foreign or draft chapter coverage guard')
    raw=W.exact_json(m.file(i).read_bytes(),'approved chapter coverage guard')
    orig=raw['roles']['plan']['id']
    need(orig in PC.selected(a) and raw['roles']['plan']==PC.pin(m.d['artifacts'][orig]) and raw['numeric']['unresolved']==[],'current exact original plan coverage scope unresolved')
    PC.approved(c,m,[i])
    fs=A.gate(Ctx(c.root,c.project,m.file(i),m=m,id=i))
    need(fs and all(f['verdict']=='PASS' for f in fs),'live independent approved chapter coverage replay failed')
    if orig!=plan:
        # Only independently reviewed narration timing successors may carry
        # original panel coverage. Check actual current direct roles/guards and
        # fully rederive the adopted plan, never accept a same-looking copy.
        from narration import reviewed_coordinator as RC
        a=m.d['artifacts'][plan];ids=PC.selected(a);g=PC.guarded(a)
        need(orig in m._upstream(plan) and a['draft'] is False and {j for j in g if m.d['artifacts'][j]['kind']!='code'}=={i},'retimed plan lacks exact current original chapter approval guard')
        plans=[s for s in c.project['stages'] if any(o['id']==plan for o in s.get('makes',[]))]
        need(len(plans)==1 and plans[0].get('run')==['{py}',RC.COMMAND,'reviewed-narration-plan'],'foreign chapter plan successor')
        PC.approved(c,m,[plan])
        semantic=[j for j in ids if m.d['artifacts'][j]['kind']!='code']
        need(original_for_timing(m,'reviewed-narration-plan',semantic)==orig,'retimed source plan bound to another original panel proof')
        retimed=RC.document(m,'reviewed-narration-plan',semantic)
        need(W.exact_json(m.file(plan).read_bytes(),'actual current reviewed chapter retime')==retimed,'retimed plan differs from exact independent narration replay')
        need(check_retime_guard(m,c,'reviewed-narration-plan',semantic,g,retimed)==i,'retimed plan chapter coverage guard mismatch')
    return i

def aliases(m,pack,proof):
    """Checked one-to-one old manifest short ID → actual authorized canonical
    panel and reader/beat/shot rows. No suffix-only match of arbitrary IDs."""
    from series.core import short,long
    from motion import worker as W
    from series import approved_chapter_coverage as A
    d=proof['coverage'];q=W.exact_json(m.file(proof['roles']['source']['id']).read_bytes(),'current canonical chapter package')['request'];ctx=q['chapter_context']
    need(A.evaluate(d)==proof['numeric'] and not proof['numeric']['unresolved'],'canonical chapter coverage unresolved')
    need(d['request_sha256']==q['request_sha256'],'foreign chapter panel coverage request')
    panels=ctx['ordered_panels'];rows=d['coverage']['rows']
    need([r['unit'] for r in rows]==panels and all(r['status']=='covered' and r['authorization']=='authorized' and all(a.startswith('shot:') for a in r['detail']) for r in rows),'missing/omitted/unauthorized panel or actual shot coverage')
    from finish import production_cels as PC
    plan_id=proof['roles']['plan']['id'];parents=PC.selected(m.d['artifacts'][plan_id])
    for kind,fmt in [('story-source','story-source-1'),('story-reading','reading-1')]:
        direct=[i for i in parents if m.d['artifacts'][i]['kind']==kind]
        projected=[x for x in pack['story'] if x.get('format')==fmt]
        need(len(direct)==len(projected)==1 and W.exact_json(m.file(direct[0]).read_bytes(),'exact normalized source/reader crosswalk')==projected[0],'foreign or duplicated normalized source/reader coverage')
    M=[x for x in pack['story'] if x.get('format')=='series-chapter-manifest-1']
    need(len(M)==1 and M[0]['manifest_sha256']==ctx['manifest_sha256'],'foreign/multiple legacy chapter manifest identity')
    old=M[0]['panels']
    need([p['id'] for p in old]==panels and [p['short'] for p in old]==[short(p) for p in panels] and len(set(panels))==len(panels),'exact current raw panel identity/short aliases differ')
    crosswalk={p['short']:dict(panel=p['id'],reader_units=[v['id'] for v in d['downstream']['reader_units'] if v['panel']==p['id']],shots=[v.partition(':')[2] for v in r['detail']]) for p,r in zip(old,rows)}
    need(all(long(k)==v['panel'] and v['reader_units'] and v['shots'] for k,v in crosswalk.items()),'incomplete or ambiguous canonical panel identity crosswalk')
    return crosswalk

def exact_constructor_marker(pack,st,construction,plan,direct,guards,timed):
    r=pack.get('native_role_selection',{})
    marker=r.get('pre_retime' if timed else 'pre_chapter')
    authority='PRE_RETIME_CONSTRUCTION_ONLY_NOT_FINAL' if timed else 'PRE_CHAPTER_COVERAGE_CONSTRUCTION_ONLY_NOT_FINAL'
    fields=dict(authority=authority,mode=construction,stage_id=st['id'],output=st['makes'][0]['id'],original_plan=plan,inputs=sorted(direct),guards=sorted(guards))
    return r.get('applicable') is True and marker==fields and r.get('roles',{}).get('plan')==plan

def scope(m,project,root,policy,pack,owned,far,construction,inputs,witness,*,direct_inputs=None,direct_guards=None):
    from series import approved_chapter_coverage as A
    from studio import run as RUN
    from finish import production_cels as PC
    from motion import worker as W
    from gateset import Ctx
    if inputs is None or construction not in CHAPTER_MODES:return None
    # The runner's exact direct selections, not a stage declaration inferred
    # from a transitive ancestor set. No local deferral for an approximate
    # scope or a caller who cannot provide the original direct/guard roles.
    if direct_inputs is None or direct_guards is None:return None
    need(isinstance(direct_inputs,(list,tuple,set)) and isinstance(direct_guards,(list,tuple,set)) and len(direct_inputs)==len(set(direct_inputs)) and len(direct_guards)==len(set(direct_guards)) and not (set(direct_inputs)&set(direct_guards)),'duplicate or ambiguous actual chapter constructor roles')
    def semantic(ids):
        return {i for i in ids if m.d['artifacts'][i]['kind']!='code'}
    actual_direct=semantic(direct_inputs);actual_guards=semantic(direct_guards)
    hits=[]
    for st in project.get('stages',[]):
        try:
            if RUN.coordinator_mode(st)==construction and st.get('diagnostic') is not True and set(st['inputs'])==actual_direct and set(st.get('guard_inputs',[]))==actual_guards and actual_direct|actual_guards<=far:hits.append(st)
        except (ValueError,KeyError,TypeError):continue
    if len(hits)!=1:return None
    st=hits[0];ids=st['inputs'];guards=st.get('guard_inputs',[]);ps=[i for i in ids if i in owned and owned[i]['kind']=='plan-2']
    timed=construction in ('reviewed-narration-timing','reviewed-narration-plan')
    if timed:
        plan=original_for_timing(m,construction,ids)
        if not is_chapter(m,plan):return None
        need(plan in owned and plan in far,'exact original current chapter plan required for narrated constructor')
    else:
        if len(ps)!=1 or not is_chapter(m,ps[0]):return None
        plan=ps[0]
    need(not m.problems([*ids,*guards],policy) and not m.unwitnessed([*ids,*guards],policy,witness),'chapter constructor exact current inputs are not independently approved')
    # The actual multi-plan selector separately pins the pre-retime original.
    # Require the exact matching marker on spoken construction, not any
    # arbitrary plan/artifact with the same source span or stage name.
    spoken=any(q.get('run')==['{py}','narration/reviewed_coordinator.py','reviewed-narration-plan'] and not q.get('diagnostic') for q in project['stages'])
    if timed or (construction==A.KIND and spoken):
        need(exact_constructor_marker(pack,st,construction,plan,actual_direct,actual_guards,timed),'actual original chapter/narration constructor selector marker missing or differs')
    if construction==A.KIND:
        need(len(st['makes'])==1 and st['makes'][0]==A.declaration(st['makes'][0]['id']) and not guards,'exact closed chapter coverage bootstrap declaration required')
        need(all(i in owned for i in ids if m.d['artifacts'][i]['kind'] in ('chapter-source-record','series-research','series-research-continuity','plan-2')),'exact current chapter source/history/plan declaration required')
        proof=A.derive(m,root,project,ids,[])
        authority='EXACT_INDEPENDENT_CHAPTER_COVERAGE_PRECHECK_ONLY'
        cover=None
    elif timed:
        from narration import reviewed_coordinator as RC
        c=Ctx(root,project,m.file(plan),m=m,id=plan)
        doc=RC.document(m,construction,ids)
        retimed=doc['plan'] if construction=='reviewed-narration-timing' else doc
        cover=check_retime_guard(m,c,construction,ids,guards,retimed)
        need(cover in owned and cover in far,'exact approved original chapter coverage guard required for reviewed retime')
        proof=W.exact_json(m.file(cover).read_bytes(),'exact current original approved chapter coverage record')
        authority='CURRENT_APPROVED_CHAPTER_COVERAGE_AND_EXACT_REVIEWED_RETIME_PRECHECK'
    else:
        c=Ctx(root,project,m.file(plan),m=m,id=plan)
        if construction=='approved-source-continuity':
            req=[i for i in ids if m.d['artifacts'][i]['kind']=='source-continuity-requirements']
            need(len(req)==1,'exact source-continuity requirements predecessor required')
            guards=PC.guarded(m.d['artifacts'][req[0]])
        cover=verify_guard(m,c,plan,guards)
        need(cover in owned and cover in far,'chapter coverage guard lacks exact current declaration/ancestry')
        proof=W.exact_json(m.file(cover).read_bytes(),'current approved chapter coverage')
        authority='CURRENT_APPROVED_CHAPTER_COVERAGE_SELECTED_GUARD'
    cross=aliases(m,pack,proof)
    P=W.exact_json(m.file(plan).read_bytes(),'same exact approved chapter source plan')
    universe=set(cross)|{v['panel'] for v in cross.values()}
    for rows in [P['source']['units'],P['reader']['events'],P['actions'],P['beats'],P['shots']]:
        universe.update(x['id'] for x in rows)
    return dict(authority=authority,plan=plan,coverage=cover,source_panel_crosswalk=cross,source_panel_count=len(cross),legacy_entities=sorted(universe),coverage_sha256=W.sha(W.canon(proof)),legacy_rows_retained=True)

def defer(o,projection):
    q=projection.get('chapter_scope')
    if not q:return False
    return bool(o.get('artifact')==q['plan'] and o.get('role')=='plan' and o.get('state')=='MISSING' and ((o.get('rule') in CHAPTER_RULES and o.get('entity') in q['legacy_entities']) or o.get('rule') is None and o.get('entity')=='none:transition'))

def defer_problem(p,projection):
    q=projection.get('chapter_scope')
    if not q:return False
    aliases=q['source_panel_crosswalk'];detail=p.get('detail')
    if p.get('code')=='STORY NOT SHOWN' and p.get('role')=='plan':
        return p.get('about') in aliases and detail=='this panel is in the story and the plan neither shows it nor says specifically why it is left out'
    if p.get('code')=='STORY NOT READ' and p.get('role')=='story':
        exact='0 piece(s) of the story were not understood; nothing at all was read out of '+', '.join(sorted(aliases)[:6])
        return p.get('about')=='story' and detail==exact[:300]
    return False
