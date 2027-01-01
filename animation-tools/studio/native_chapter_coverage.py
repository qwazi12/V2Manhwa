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
CHAPTER_MODES={'approved-chapter-coverage','source-continuity-requirements','approved-source-continuity'}
def need(ok,why):
    if not ok:raise ValueError(why)
def is_chapter(m,p):
    return any(m.d['artifacts'][i]['kind']=='chapter-source-record' for i in m._upstream(p))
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
    need(a['kind']==A.KIND and a['draft'] is False and plan in PC.selected(a),'foreign or draft chapter coverage guard')
    raw=W.exact_json(m.file(i).read_bytes(),'approved chapter coverage guard')
    need(raw['roles']['plan']==PC.pin(m.d['artifacts'][plan]) and raw['numeric']['unresolved']==[],'current exact plan coverage scope unresolved')
    PC.approved(c,m,[i])
    fs=A.gate(Ctx(c.root,c.project,m.file(i),m=m,id=i))
    need(fs and all(f['verdict']=='PASS' for f in fs),'live independent approved chapter coverage replay failed')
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

def scope(m,project,root,policy,pack,owned,far,construction,inputs,witness):
    from series import approved_chapter_coverage as A
    from studio import run as RUN
    from finish import production_cels as PC
    from motion import worker as W
    from gateset import Ctx
    if inputs is None or construction not in CHAPTER_MODES:return None
    hits=[]
    for st in project.get('stages',[]):
        try:
            if RUN.coordinator_mode(st)==construction and st.get('diagnostic') is not True and set(st['inputs'])|set(st.get('guard_inputs',[]))<=far:hits.append(st)
        except (ValueError,KeyError,TypeError):continue
    if len(hits)!=1:return None
    st=hits[0];ids=st['inputs'];guards=st.get('guard_inputs',[]);ps=[i for i in ids if i in owned and owned[i]['kind']=='plan-2']
    if len(ps)!=1 or not is_chapter(m,ps[0]):return None
    plan=ps[0]
    need(not m.problems([*ids,*guards],policy) and not m.unwitnessed([*ids,*guards],policy,witness),'chapter constructor exact current inputs are not independently approved')
    if construction==A.KIND:
        need(len(st['makes'])==1 and st['makes'][0]==A.declaration(st['makes'][0]['id']) and not guards,'exact closed chapter coverage bootstrap declaration required')
        need(all(i in owned for i in ids if m.d['artifacts'][i]['kind'] in ('chapter-source-record','series-research','series-research-continuity','plan-2')),'exact current chapter source/history/plan declaration required')
        proof=A.derive(m,root,project,ids,[])
        authority='EXACT_INDEPENDENT_CHAPTER_COVERAGE_PRECHECK_ONLY'
        cover=None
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
