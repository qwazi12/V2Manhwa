"""Current independently replayed canonical chapter source/edit-plan coverage.

No rendered shot, visual fidelity, speech timing, audio or release authority.
Only exact catalog representation is projected; all other legacy obligations,
unknown rules, current nonpass findings and raw audit evidence stay intact.
"""
from studio import native_chapter_coverage as NC,native_role_selection as NR
RULES={f'CAT-COV-{n:02d}' for n in range(1,8)}
WRAPPER='APPROVED-CHAPTER-COVERAGE-01'
def need(ok,why):
    if not ok:raise ValueError(why)

def units(proof):
    """The exact nested, independently replayed catalog scope, never a proxy
    for source narration claims, panel visibility or a pixel observation."""
    from series import approved_chapter_coverage as A
    d=proof['coverage'];D=d['downstream'];z=A.evaluate(d)
    need(z==proof['numeric'] and not z['unresolved'],'canonical chapter source coverage unresolved')
    panels=[r['unit'] for r in d['coverage']['rows']]
    need(len(panels)==len(set(panels)) and all(r['status']=='covered' and r['authorization']=='authorized' for r in d['coverage']['rows']),'not exact fully authorized panel roster')
    stages=('reader_units','beats','shots')
    refs=[f'{s}:{r["id"]}' for s in stages for r in D[s]]
    need(set(D)==set(stages)|{'omitted'} and refs and len(refs)==len(set(refs)) and D['omitted']==[],'missing/duplicate downstream scope or actual omission')
    F=d['coverage']['findings'];need(len(F)==len(RULES) and {f['rule'] for f in F}==RULES,'duplicate, missing or foreign catalog coverage rule')
    out={}
    for f in F:
        rule=f['rule'];unit,scope=('panel',panels) if rule in ('CAT-COV-01','CAT-COV-06','CAT-COV-07') else ('omission',[]) if rule=='CAT-COV-04' else ('reference',refs)
        need(f['unit']==unit and f['units']==scope and not f.get('missing_units') and f['evidence']['checker']=='series/catalog.py:coverage','foreign canonical rule unit/checker scope')
        if rule=='CAT-COV-04':
            need(f['verdict']=='NOT APPLICABLE' and f.get('reason',{}).get('type')=='no-omissions','missing exact zero omission reason')
        else:need(f['verdict']=='PASS' and f['evidence']['kind']=='measured','not exact independently measured catalog scope')
        out[rule]=f
    return out

def live(m,project,root,pack,policy,findings,projection,inputs=None):
    import gateset as GS
    from series import approved_chapter_coverage as A
    from motion import worker as W
    from manifest import Manifest
    sel=pack.get('native_role_selection',{});p=sel.get('roles',{}).get('plan')
    need(sel.get('applicable') and p and not sel.get('pre_retime') and not sel.get('pre_chapter') and pack['artifacts'].get('plan')==p,'exact current final plan selection required')
    need(m.source_ok() and NC.is_chapter(m,p),'current source-approved canonical chapter required')
    D=NR.declarations(project)
    need(tuple(D[p][0]['run']) in NR.PLAN_WORKERS and NR.declared_current(m,pack['files'],p,D[p]) and NR.witness_default(m,p,'plan'),'current immutable independent final plan evidence absent')
    roles=[i for i,(s,o) in D.items() if o.get('kind')==A.KIND and not s.get('diagnostic')]
    need(len(roles)==1,'missing or ambiguous independently approved chapter coverage')
    i=roles[0]
    need(tuple(D[i][0]['run'])==('{py}',A.WORKER,A.KIND) and D[i][1]==A.declaration(i) and NR.declared_current(m,pack['files'],i,D[i]) and i in projection['owned'],'wrong current canonical chapter coverage declaration')
    if inputs is not None:
        far=set(inputs).union(*[m._all_upstream(j) for j in inputs])
        need({p,i}<=far,'source coverage guard not selected by current construction')
    for r,slot in sel.get('rates',{}).items():
        film=slot.get('film') or {}
        if film.get('current'):
            need(film.get('id') in D and NR.declared_current(m,pack['files'],film['id'],D[film['id']]) and {p,i}<=m._all_upstream(film['id']),'foreign final delivery ancestry')
    c=GS.Ctx(root,project,m.file(i),m=m,id=i);need(NC.verify_guard(m,c,p,[i])==i,'current approved chapter replay failed')
    a=m.d['artifacts'][i];rv=policy['gates'][A.KIND][A.KIND];route=GS.routed(A.KIND,A.KIND)
    need(route and route[0] is GS.approved_chapter_coverage_gate and route[1][0]==A.WORKER and rv==A.RULES and GS.witness(m)(i,a['version'],a['fp'],A.KIND,rv)=='PASS','current exact independent machine witness absent')
    replay=GS.shaped(route[0](c),dict(artifact=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],rv,allowed_checkers=route[1])
    raw=GS.witness_rows(m,i,a['version'],a['fp'],A.KIND,rv);matches=[f for f in findings if f.get('rule')==WRAPPER and f.get('entity')==i]
    # Caller supplies all raw rows, including policy-owned rows exactly once.
    need(len(matches)==1 and not matches[0].get('not_run') and matches[0].get('gate')==A.KIND,'missing/duplicate/stale wrapper evidence')
    f=matches[0];need(raw==replay==[{k:v for k,v in f.items() if k not in ('gate','not_run')}] and f['verdict']=='PASS' and f['evidence']['kind']=='measured' and f['units']==[i],'actual independent source-coverage gate differs from recorded witness')
    need(matches[0] in projection['policy_rows'],'wrapper not originally preserved as current policy evidence')
    proof=W.exact_json(m.file(i).read_bytes(),'current approved chapter coverage')
    cross=NC.aliases(m,pack,proof)
    need(Manifest(m.path,m.project,trust=m.trust).d==m.d,'manifest changed during chapter source projection')
    return p,i,proof,cross,raw[0]

def project(plan,registry,p,i,proof,cross,wrapper,findings):
    """Replace only exact plan-level legacy CAT-COV scopes, with an audit of
    every replacement and unchanged raw nested source judgment."""
    rows=units(proof);D=proof['coverage']['downstream']
    need(not any(f.get('rule') in RULES for f in findings),'other raw catalog rule evidence must undergo ordinary reconciliation')
    ids=set(cross)|{v['panel'] for v in cross.values()}|{r['id'] for s in ('reader_units','beats','shots') for r in D[s]}
    # Only exact known chapter source entities, not another story, image,
    # sound, effect, unregistered actor or generic unknown obligation.
    old=[o for o in plan['obligations'] if o['rule'] in RULES and o['artifact']==p and o['role']=='plan' and not o['picture'] and o['entity'] in ids]
    out=dict(plan,entities=list(plan['entities']),obligations=[o for o in plan['obligations'] if o not in old],problems=list(plan['problems']))
    audit=dict(authority='EXACT_INDEPENDENT_CANONICAL_SOURCE_EDIT_PLAN_ONLY',plan=p,coverage=i,rendered_visual_verified=False,narration_verified=False,production_release=False,crosswalk=cross,raw_catalog_findings=list(rows.values()),raw_wrapper=wrapper,replaced_legacy=[dict(o,units=sorted(o['units'])) for o in old],retired_alias_problems=[],nonobligations=[])
    # These exact legacy alias messages arise from differing source identity
    # notation, not a measured failure of an actual rendered source panel.
    # Keep their original copy in audit and all unrelated problems unchanged.
    rep=dict(chapter_scope=dict(source_panel_crosswalk=cross))
    audit['retired_alias_problems']=[q for q in out['problems'] if NC.defer_problem(q,rep)]
    out['problems']=[q for q in out['problems'] if not NC.defer_problem(q,rep)]
    answers={};consumed={wrapper['key']:wrapper}
    for rule,f in rows.items():
        gaps=list(registry.gaps.get(rule,[]));need(rule in registry.by_id,'unknown catalog coverage rule')
        if rule=='CAT-COV-04' and not gaps:
            audit['nonobligations'].append(dict(rule=rule,reason=f['reason'],units=[],original_keys=[wrapper['key']]))
            continue
        name=f'native-chapter-source/{i}/{rule}';scope=set(f['units'])
        need(not any(e['id']==name for e in out['entities']),'duplicate canonical chapter source identity')
        out['entities'].append(dict(id=name,kind='panel',on=set(),why='exact canonical chapter source coverage',source='native-chapter-source'))
        out['obligations'].append(dict(id=f'{rule} @ native-chapter-source:{name}',rule=rule,entity=name,kind='panel',unit=f['unit'],units=scope,required=len(scope),applies='independent canonical source panel/edit plan coverage',reason='source/edit-plan only; not actual image, sound or release',picture=False,gaps=gaps,role='plan',artifact=i,stamp=registry.stamp(rule),native_chapter_scope=dict(plan=p,coverage=i,nested_key=f['key'],unit=f['unit'])))
        if scope:answers[rule,name]=dict(original_keys=[wrapper['key']],gate='approved-chapter-coverage',why=f['observed'])
    out['native_chapter_source_projection']=audit
    return out,answers,consumed

def current(m,project_record,root,pack,plan,registry,policy,findings,projection,inputs=None):
    """No projection if exact current authority cannot be reconstructed.
    Caller passes unchanged raw findings (filtered and policy-owned)."""
    try:
        p,i,proof,cross,wrapper=live(m,project_record,root,pack,policy,findings,projection,inputs)
        return project(plan,registry,p,i,proof,cross,wrapper,findings)
    except (Exception,SystemExit):
        return plan,{},{}
