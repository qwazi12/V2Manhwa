"""Exact typed-native policy ownership versus legacy per-picture asset rules.

This projection never marks a semantic, visual or physical obligation met.
Registered source/metadata gates remain mandatory, with current actual
machine witnesses and any human approvals. Unknown/malformed/unmapped
findings remain in legacy reconciliation, as do ALL failures/reviews.
Only non-applicable legacy pre-art obligations are temporarily deferred on
explicit closed source-only construction, never on a film/release.
"""
import collections
from pathlib import Path
from studio import native_narration_coverage as NNC
# Deliberately bounded reviewed ownership table, not all policy 'internal'
# kinds, a JSON suffix, arbitrary files or renderer labels.
# kind : (exact trusted modes, document format, required machine/human gates)
OWNERS={
 'chapter-source-record':(('chapter-current-source-replay',),'chapter-source-record-1',('source-context',)),
 'original-story-source-record':(('original-source',),'original-story-source-record-1',('source-context',)),
 'series-research':(('series-research',),'series-research-1',('series-research',)),
 'series-research-continuity':(('series-research-continuity',),'series-research-continuity-1',('series-research-continuity',)),
 'approved-chapter-coverage':(('approved-chapter-coverage',),'approved-chapter-coverage-1',('approved-chapter-coverage',)),
 'story-source':(('normalize-source',),'story-source-1',('normalize-source',)),
 'story-reading':(('normalize-reading',),'reading-1',('normalize-reading',)),
 'plan-2':(('compile-plan','reviewed-narration-plan'),'plan-2',('plan',)),
 'reader-work-orders':(('reader-work-orders',),'reader-work-orders-1',('reader-work-orders',)),
 'reader-commitment-set':(('reader-commitment-set',),'reader-commit-reveal-1',('reader-protocol',)),
 'reader-reveal-set':(('reader-reveal-set',),'reader-commit-reveal-1',('reader-protocol',)),
 'reader-reveal-register':(('reader-reveal-register',),'reading-register-1',('reader-protocol',)),
 'reader-reveal-comparison':(('reader-reveal-comparison',),'readings-compared-1',('reader-protocol',)),
 'source-continuity-requirements':(('source-continuity-requirements',),'source-continuity-requirements-2',('source-obligations',)),
 'approved-source-continuity':(('approved-source-continuity',),'source-continuity-1',('approved-source-continuity',)),
 'metric-source-work-order':(('metric-source-work-order',),'metric-source-work-order-record-1',('metric-source',)),
 'metric-source-candidate':(('metric-source-candidate',),'metric-source-candidate-record-1',('metric-source',)),
 'adaptive-geometry-claims-generated':(('adaptive-geometry-claims-generated',),'adaptive-geometry-claims-1',('generated-metric-claims',)),
 'adaptive-geometry-review':(('adaptive-geometry-review',),'adaptive-geometry-review-1',('geometry-review','adaptive-metric-owner','adaptive-metric-source-review')),
 'design-job-set':(('design-jobs',),'design-job-set-1',('design-jobs',)),
}
# Exact source-local documentary records only. Ordinary body/rig/
# art/picture/exposure, metric-layout, stage and motion are NOT in this
# metadata table. A local ordinary plan is an explicit signed original
# source projection, not an independently authored live local reader.
LOCAL_OWNERS={
 'typed-scene-asset-source-authority':(('typed-scene-asset-source-authority',),'typed-scene-asset-source-authority-1',('source-context',)),
 'typed-scene-design-work-orders':(('typed-scene-design-work-orders',),'typed-scene-design-work-orders-1',('source-design-work',)),
 'typed-scene-local-metric-work-orders':(('typed-scene-local-metric-work-orders',),'typed-scene-local-metric-work-orders-1',('local-metric-work',)),
 'typed-scene-local-metric-review':(('typed-scene-local-metric-review',),'typed-scene-local-metric-review-1',('local-metric-review-data','scene-local-metric-owner','scene-local-metric-reviewer')),
 'approved-typed-scene-local-metric-return':(('approved-typed-scene-local-metric-return',),'approved-typed-scene-local-metric-return-1',('local-metric-return',)),
 'typed-scene-runtime-plan-review':(('typed-scene-runtime-plan-review',),'typed-scene-runtime-plan-review-1',('runtime-plan-review-data','scene-runtime-source-owner','scene-runtime-source-reviewer')),
 'approved-typed-scene-runtime-plan':(('approved-typed-scene-runtime-plan',),'approved-typed-scene-runtime-plan-1',('runtime-plan',)),
 'approved-typed-scene-runtime-stage':(('approved-typed-scene-runtime-stage',),'approved-typed-scene-runtime-stage-1',('runtime-stage',)),
 'approved-scene-local-audio-intent':(('approved-scene-local-audio-intent',),'approved-scene-local-audio-intent-1',('scene-local-audio-intent',)),
 'plan-2':(('approved-scene-ordinary-plan',),'plan-2',('plan',)),
}
# Canonical chapter documentary identities only under independently current
# chapter-local source scope. Never classify underlying C2/C3 art, skeleton,
# rig, support, stage, motion, picture, exposure or physical measurements.
CHAPTER_LOCAL_OWNERS={
 'chapter-scene-local-metric-work-orders':(('chapter-scene-local-metric-work-orders',),'chapter-scene-local-metric-work-orders-1',('chapter-intrinsic-metric-work',)),
 'chapter-scene-local-metric-review':(('chapter-scene-local-metric-review',),'chapter-scene-local-metric-review-1',('chapter-local-metric-review-data','chapter-scene-local-metric-owner','chapter-scene-local-metric-reviewer')),
 'approved-chapter-scene-local-metric-return':(('approved-chapter-scene-local-metric-return',),'approved-chapter-scene-local-metric-return-1',('chapter-local-metric-return',)),
 'chapter-scene-runtime-plan-review':(('chapter-scene-runtime-plan-review',),'chapter-scene-runtime-plan-review-1',('chapter-runtime-plan-review-data','chapter-scene-runtime-source-owner','chapter-scene-runtime-source-reviewer')),
 'approved-chapter-scene-runtime-plan':(('approved-chapter-scene-runtime-plan',),'approved-chapter-scene-runtime-plan-1',('chapter-runtime-plan',)),
 'approved-chapter-scene-runtime-stage':(('approved-chapter-scene-runtime-stage',),'approved-chapter-scene-runtime-stage-1',('chapter-runtime-stage',)),
 'chapter-scene-actor-intrinsic-review':(('chapter-scene-actor-intrinsic-review',),'chapter-scene-actor-intrinsic-review-1',('chapter-actor-intrinsic-review','chapter-scene-actor-intrinsic-owner','chapter-scene-actor-intrinsic-reviewer')),
 'approved-chapter-scene-actor-intrinsic-binding':(('approved-chapter-scene-actor-intrinsic-binding',),'approved-chapter-scene-actor-intrinsic-binding-1',('chapter-actor-intrinsic-binding',)),
 'chapter-scene-prop-geometry-review':(('chapter-scene-prop-geometry-review',),'chapter-scene-prop-geometry-review-1',('chapter-prop-intrinsic-review','chapter-scene-prop-intrinsic-owner','chapter-scene-prop-intrinsic-reviewer')),
 'approved-chapter-scene-prop-intrinsic-binding':(('approved-chapter-scene-prop-intrinsic-binding',),'approved-chapter-scene-prop-intrinsic-binding-1',('chapter-prop-intrinsic-binding',)),
 'chapter-environment-documentary-review':(('chapter-environment-documentary-review',),'chapter-environment-documentary-review-1',('chapter-env-documentary-review','chapter-environment-documentary-owner','chapter-environment-documentary-reviewer')),
 'approved-chapter-environment-documentary-binding':(('approved-chapter-environment-documentary-binding',),'approved-chapter-environment-documentary-binding-1',('chapter-env-documentary-binding',)),
 'plan-2':(('approved-chapter-scene-ordinary-plan',),'plan-2',('plan',)),
}
def local_owners(scope):
    chapter=scope.get('origin')=='canonical-chapter-panels'
    if chapter:
        return CHAPTER_LOCAL_OWNERS if scope.get('chapter_source_cohort') or scope.get('local_story_authority',{}).get('origin')=='canonical-chapter-panels' else {}
    return LOCAL_OWNERS
# Exact source-only constructors; no physical layout, art, motion or final.
SOURCE_ONLY={
 'source-continuity-requirements':('plan-2',),
 'approved-source-continuity':('plan-2','source-continuity-requirements'),
 'metric-source-work-order':('plan-2','story-source'),
 'adaptive-geometry-claims-generated':('plan-2','story-source'),
}
# Generic old panel/shot-time families are not prerequisites of these exact
# approved native source metadata constructors. Retain them explicitly owed
# in full result until independently scoped successor coverage exists.
PRE_ART_RULES={'timeline/TL-03','timeline/TL-05','coverage/COV-04','CAT-COV-02','CAT-COV-03','CAT-COV-04','CAT-COV-05','CAT-COV-07'}
def need(ok,why):
    if not ok:raise ValueError(why)

def _typed_plan_role(scope,i,mode,design,row):
    """Resolve only the factory's verified one-world pair, never by kind alone."""
    from studio import scene_production_roles as SRS
    need(scope['format']==SRS.RULES and scope['origin']=='typed-original'
         and design!=row['plan'],'distinct typed design and ordinary scene required')
    if mode=='compile-plan':
        need(i==design and scope['scope'] in ('pre-local-construction','local-construction')
             and i in scope['file_ids'] and scope['roles'].get('plan')!=design,
             'foreign original design plan or substituted scene plan')
        return 'design'
    need(mode==SRS.OP.MODE and i==row['plan'] and scope['scope'] in ('whole-source-construction','whole-source')
         and scope['canonical_scenes']==[row['scene']] and len(scope['lanes'])==1
         and not scope['roles'].get('plan'),'one exact current projected plan required')
    return 'projection'


def _projected_story(scope,row,plan,current,event):
    """No singleton plan is assigned to the film. Verify this one local document."""
    lane, = scope['lanes']
    need(lane['plan_id']==plan['id']==row['plan'] and lane['plan']==lane['roles']['plan']==plan
         and all(lane[k]==v for k,v in current.items())
         and current['scene']==row['scene'] and current['source_event']==scope['source_event']==event
         and current['runtime']['id']==row['runtime_plan'] and current['metric_work']==scope['source_work']
         and current['metric_work']['id']==row['metric_work'] and current['metric_return']['id']==row['local_metric']
         and current['plan_sha256']==row['source_plan_sha256'] and current['plan_raw_sha256']==plan['sha256']
         and current['global_frames']==row['global_frames'] and current['global_native_range']==row['native_range']
         and current['clock']==scope['clock'],'different typed scene, runtime, plan or source grant')
    if scope['scope']=='whole-source-construction':
        c=scope['global_constructor']
        need(c['constructor']==scope['constructor'] and len(c['scenes'])==1
             and c['scenes'][0]['plan']==plan and c['scenes'][0]['scene']==row['scene']
             and all(c['source'][k]==current[k] for k in ('source','reading','source_event','clock')),
             'whole-source constructor does not cover the current scene')
    return current['projected_source'],current['projected_reading']


def _typed_plan_evidence(m,project,files,policy,scope,i,mode,witness):
    from studio import scene_production_roles as SRS,media_authority as MA
    import gateset as GS
    need(m.source_ok(),'current original source permission required')
    design,row=SRS.typed_design_pair(project)
    role=_typed_plan_role(scope,i,mode,design,row)
    declarations=SRS.NRS.declarations(project)
    wit=lambda j,g:SRS.NRS.witness_default(m,j,g)
    need(not m.own(design,policy)
         and not m.unwitnessed([design],policy,witness or GS.witness(m)),
         'current signed original design plan evidence required')
    SRS.exact_current(m,files,declarations,design,wit,'plan',True)
    if role=='design':
        return None
    plan=SRS.exact_current(m,files,declarations,i,wit,'plan',True)
    runtime=row['runtime_plan']
    need(SRS.semantic(m,i)=={runtime} and not SRS.semantic(m,i,True),
         'projected plan must directly select its runtime alone')
    with MA.stage_scope(m,project,SRS.RT.PLAN,SRS.RT.declaration(SRS.RT.PLAN,runtime)):
        current=SRS.runtime_lane(m,files,declarations,runtime,wit,True,project)
    return _projected_story(scope,row,plan,current,m.d['source']['event'])


def _original_contract(m,files,i,st,d):
    """Exact ordered factory inputs and text-only scope. No authority by itself."""
    from series import original_source_record as OS
    from motion import worker as W
    from studio import native_role_selection as NRS
    a=m.d['artifacts'][i];grant=m.d['source']
    need(grant.get('origin')==OS.ORIGIN and grant.get('authorised') is True
         and d['permission_sha256']==W.sha(W.canon(grant)),'foreign original source grant')
    need(d['format']==OS.FORMAT and d['authority']=='ORIGINAL_TYPED_TEXT_SOURCE_ONLY'
         and all(d[k] is False for k in ('source_artwork','art_approved','provider_authorized','production_release')),
         'original text record asserts additional authority')
    roles=OS.roles(m,st['inputs'])
    ids=[roles[k] for k in ('data','story-source','story-reading','plan-2')]
    need(st['inputs']==ids==[p['id'] for p in a['parents']] and not st.get('guard_inputs')
         and not NRS.noncode_guards(m,i),'wrong original source input roster')
    need(ids[0] in {p['id'] for p in grant['scope']['inputs']},'original text absent from signed grant')
    for name,j in zip(('source','normalized','reading','plan'),ids):
        pin=NRS.exact_pin(m,j,files)
        pin['fingerprint']=pin.pop('fp')
        need(W.canon(d[name])==W.canon(pin),'different original source parent '+name)

def _original_finding(i,findings,seen):
    """One exact live measurement, without competing raw findings."""
    rows=[f for f in findings if f.get('entity')==i or f.get('evidence',{}).get('artifact')==i]
    need(len(rows)==1,'missing or conflicting original source finding')
    f=rows[0]
    need(f['entity']==i and f['gate']=='source-context' and not f.get('not_run') and not f.get('legacy')
         and f['rule']=='OSR-01' and f['verdict']=='PASS' and f['unit']=='item' and f['units']==[i]
         and f['evidence']['kind']=='measured' and f['evidence']['artifact']==i
         and sum(q.get('key')==f['key'] for q in findings)==1
         and seen==[{k:v for k,v in f.items() if k not in ('gate','not_run')}],
         'exact live OSR-01 measurement missing')

def _original_evidence(m,project,files,policy,i,st,d,findings,registry,witness):
    """Only a current OSR-01 replay can own the implicit asset row."""
    from series import original_source_record as OS
    from studio import native_role_selection as NRS,run as RUN
    from motion import worker as W
    import gateset as GS
    a=m.d['artifacts'][i];gate='source-context'
    need(project['source']['origin']==OS.ORIGIN and m.source_ok()
         and st['makes']==[dict(id=i,kind=OS.KIND,path='original-source-record.json')]
         and W.sha(W.canon(d)+b'\n')==a['sha256'],'unsigned or noncanonical original source metadata')
    _original_contract(m,files,i,st,d)
    decl=NRS.declarations(project)
    for j,mode in zip([i,*st['inputs'][1:]],('original-source','normalize-source','normalize-reading','compile-plan')):
        NRS.declared_current(m,files,j,decl[j])
        need(RUN.coordinator_mode(decl[j][0])==mode,'foreign original source producer')
    route=GS.routed(OS.KIND,gate)
    need(policy['gates'][OS.KIND]=={gate:OS.RULES} and gate not in policy.get('human',{})
         and route and route[0] is GS.CSR.original_source_gate and route[1][0]==RUN.ORIGINAL_SOURCE_WORKER,
         'wrong original source gate')
    rule=registry.qualify('OSR-01',gate)
    need(rule and registry.by_id[rule]['checker']==RUN.ORIGINAL_SOURCE_WORKER+':gate','unregistered original source checker')
    args=(i,a['version'],a['fp'],gate,OS.RULES)
    seen=GS.witness_rows(m,*args)
    _original_finding(i,findings,seen)
    need((witness or GS.witness(m))(*args)=='PASS'
         and not m.problems([i],policy) and not m.unwitnessed([i],policy,GS.witness(m)),
         'current source or upstream witness missing')
    # Recheck the independent reader pair, signatures and grant against
    # current bytes even if a previous verdict survives in this process.
    ctx=GS.Ctx(RUN.R,project,m.file(i),m=m,id=i)
    pin=dict(artifact=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
    live=GS.shaped(route[0](ctx),pin,route[1][0],OS.RULES,allowed_checkers=route[1])
    need(live==seen,'current independent original source replay differs')

def declared(m,project,files,policy,i,*,local_scope=None,witness=None,findings=(),registry=None):
    from studio import run as RUN
    from motion import worker as W
    import gateset as GS
    a=m.d['artifacts'][i];kind=a['kind']
    if kind in NNC.GIVEN:return NNC.declared_given(m,project,RUN.R,files,policy,i)
    table=local_owners(local_scope or {})
    local=bool(local_scope and local_scope.get('scope') in ('local-construction','pre-local-construction') and i in local_scope.get('file_ids',[]) and kind in table)
    need(i in files and not files[i]['stale'] and a['draft'] is False and files[i]['kind']==kind,'typed metadata is draft, missing or stale')
    hits=[(st,o) for st in project.get('stages',[]) for o in st.get('makes',[]) if o.get('id')==i]
    need(len(hits)==1,'typed metadata has no unique exact closed declaration');st,out=hits[0]
    mode=RUN.coordinator_mode(st)
    projected=None
    if kind=='plan-2' and local_scope and local_scope.get('origin')=='typed-original' and (
            (local and mode=='compile-plan') or (mode=='approved-scene-ordinary-plan'
            and local_scope.get('scope') in ('whole-source-construction','whole-source'))):
        projected=_typed_plan_evidence(m,project,files,policy,local_scope,i,mode,witness)
        local=projected is not None
    chapter=local and table is CHAPTER_LOCAL_OWNERS
    modes,fmt,gates=(table if local else NNC.GENERATED if kind in NNC.GENERATED else OWNERS)[kind]
    need(mode in modes and st.get('diagnostic') is not True and out.get('kind')==kind,'foreign or open metadata worker declaration')
    need(set(st['inputs'])=={r['id'] for r in a['parents'] if m.d['artifacts'][r['id']]['kind']!='code'},'selected semantic metadata parents differ')
    need(set(st.get('guard_inputs',[]))=={r['id'] for r in a.get('guard_parents',[]) if m.d['artifacts'][r['id']]['kind']!='code'},'metadata guard role differs')
    p=m.file(i);parts=Path(a['path']).parts
    if parts and parts[0]=='.store':
        # The real runner publishes immutable generation directories, not
        # the convenience view path. Exact receipt and declared output
        # suffix are independently checked, never basename-only matching.
        from studio import lineage
        need(len(parts)>=4 and parts[1]==st['id'] and parts[3:]==Path(out['path']).parts and lineage.proven(m,i,st),'typed metadata immutable current lineage receipt differs')
    else:
        # Exact direct registered metadata (e.g. data-only test fixtures).
        # Never use this path to authorize production; runner independently
        # requires live provenance for every ordinary stage output.
        need((m.root/out['path']).resolve()==p.resolve(),'typed metadata not current declared output')
    need(p.is_file(),'typed metadata missing current output')
    if local:
        # Every local private metadata exemption requires actual current
        # ordinary provenance, all policy verdicts and the separately signed
        # source role including exact independent current machine witness.
        from studio import media_authority as MA,lineage
        need(lineage.proven(m,i,st) and m.source_ok() and not m.own(i,policy) and not m.unwitnessed([i],policy,witness or GS.witness(m)),'source-local metadata receipt or live policy/human witness missing')
        from contextlib import nullcontext
        # The original source-only authority/work stages are not private
        # media read modes. All other local documentary roles require the
        # separately signed exact private scope; no generic nonmedia bypass.
        need(mode in RUN.MEDIA_MODES or mode in ('typed-scene-asset-source-authority','typed-scene-design-work-orders'),'unrecognized local documentary source mode')
        with (MA.stage_scope(m,project,mode,out) if mode in RUN.MEDIA_MODES else nullcontext()):
            d=W.exact_json(m.file(i).read_bytes(),'exact source-local documentary metadata')
            if chapter and kind!='plan-2':
                from studio import chapter_scene_production_roles as CH
                # Scope is exact selected cohort, not merely a matching
                # source event string or another chapter artifact kind.
                if local_scope.get('scope')=='local-construction':
                    s=local_scope['local_story_authority'];cohort={'chapter_source':s['chapter_source'],'chapter_record':s['chapter_record'],'normalized':s['source'],'reading':s['reading'],'source_event':s['source_event']}
                else:cohort=local_scope['chapter_source_cohort']
                r=d['scope'] if kind==CH.RT.PLAN else d
                need(r.get('source_event')==cohort['source_event']==m.d['source']['event'],'foreign chapter documentary source event')
                for k,p in [('source',cohort['chapter_source']),('normalized',cohort['normalized']),('reading',cohort['reading']),('chapter_record',cohort['chapter_record'])]:
                    if k in r:need(r[k]==p,'foreign canonical chapter documentary pin '+k)
                from studio import scene_production_roles as SRS
                upstream=SRS.actual_ancestors(m,i)
                need(all(cohort[k]['id'] in upstream for k in ('chapter_source','normalized','reading','chapter_record')),'foreign/guard-only canonical chapter documentary source cohort')
                if kind==CH.LM.REVIEW:CH.LM.verify_reviews(m,a,d)
                elif kind==CH.RT.REVIEW:CH.RT.verified(m,a,d)
                elif kind==CH.E.REVIEW:CH.E.verify_reviews(m,a,d)
                elif kind==CH.P.REVIEW:CH.P.verify_reviews(m,a,d)
                elif kind==CH.A.REVIEW:
                    A=CH.A;pin=SRS.pin(m,i);ov=A.signed(m,a,A.OWNER,A.OWNER+'-1','owner');rv=A.signed(m,a,A.REVIEWER,A.REVIEWER+'-1','reviewer')
                    need((ov['by'],ov['key_id'])==A.RI.source_owner(m) and ov['evidence']==A.owner_evidence(d,pin),'foreign actor source owner review');A.RI.distinct(m,rv,[A.RI.source_owner(m)]);need(rv['evidence']==A.reviewer_evidence(d,pin),'foreign independent actor intrinsic review')
            elif kind=='typed-scene-local-metric-review':
                from motion import scene_local_metric as L
                L.verify_reviews(m,a,d)
            elif kind=='typed-scene-runtime-plan-review':
                from motion import scene_runtime as T
                T.verified(m,a,d)
            elif kind=='plan-2':
                from studio import scene_ordinary_plan as OP
                if projected is None:
                    need(local_scope.get('scope')=='local-construction' and local_scope['roles'].get('plan')==i,
                         'foreign local projected plan identity')
                    projected=local_scope['local_story']
                need(mode==('approved-chapter-scene-ordinary-plan' if chapter else OP.MODE)
                     and W.sha(W.canon(d))==a['sha256'] and d['reader']['recorded_as']=='fixture'
                     and d['reader']['review'] is None and d['source']==projected[0]
                     and d['reader']['source_sha256']==projected[1]['source_sha256'],
                     'foreign local ordinary projected source or review')
            else:
                event=d.get('source_event')
                if kind=='approved-typed-scene-runtime-plan':event=d['scope']['source_event']
                need(event==m.d['source']['event'],'foreign exact current source-local documentary grant')
    else:d=W.exact_json(m.file(i).read_bytes(),'exact typed native coverage metadata')
    need(isinstance(d,dict) and d.get('format')==fmt,'wrong canonical metadata format')
    if kind in ('reader-commitment-set','reader-reveal-set'):need(d.get('kind')==kind,'wrong typed reader protocol phase')
    if kind=='plan-2':need((local or d.get('reader',{}).get('recorded_as')=='live') and not d.get('unresolved'),'unapproved/unresolved plan not native source coverage')
    # Missing/invented policy gate cannot become a metadata exemption.
    q=policy['gates'].get(kind,{})
    need(set(q)==set(gates) and all(type(v) is str and v and not v.startswith('not-') for v in q.values()),'wrong exact native metadata policy gate roster')
    need(all(g in policy.get('human',{}) or GS.ROUTES.get(kind,{}).get(g) for g in q),'native metadata gate has no actual route')
    if kind=='original-story-source-record':
        _original_evidence(m,project,files,policy,i,st,d,findings,registry,witness)
    return dict(id=i,kind=kind,mode=mode,gate_versions=dict(q),version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])

def pre_art_scope(m,project,policy,owned,far,construction,inputs,witness):
    from studio import run as RUN
    if inputs is None or construction not in SOURCE_ONLY:return None
    kinds={m.d['artifacts'][i]['kind'] for i in far if i in m.d['artifacts']}
    if kinds&{'motion','bake','rendered','video','film','soundtrack','chapter-source-record'}:return None
    matches=[]
    for st in project.get('stages',[]):
        try:
            if RUN.coordinator_mode(st)!=construction or st.get('diagnostic') or not set(st['inputs'])<=far:continue
            direct=set(st['inputs']);seen=[i for i in direct if i in owned and owned[i]['kind']=='plan-2']
            if len(seen)!=1:continue
            p=seen[0];ks={m.d['artifacts'][i]['kind'] for i in direct}
            if not set(SOURCE_ONLY[construction])<=ks:continue
            if m.problems([p],policy) or m.unwitnessed([p],policy,witness):continue
            matches.append(p)
        except (ValueError,TypeError,KeyError,AttributeError):continue
    return matches[0] if len(matches)==1 else None

def _asset_rows(pack,owned,policy_rows):
    """Keep explicit assets. Original text also needs the reconciled measurement."""
    assets=pack.get('assets',[])
    counts=collections.Counter(r['id'] for r in assets if isinstance(r,dict) and isinstance(r.get('id'),str))
    # Already excluded by pack_from_run, so even one such row is explicit.
    preexcluded={'chapter-source-record','series-research','series-research-continuity','story-source','story-reading','plan-2','reader-work-orders','reader-commitment-set','reader-reveal-set','reader-reveal-register','reader-reveal-comparison','audio-intent'}
    measured={f['entity'] for f in policy_rows if f.get('rule')=='OSR-01' and f.get('gate')=='source-context' and f.get('verdict')=='PASS'}
    def implicit(r):
        if not isinstance(r,dict) or set(r)!={'id'} or r['id'] not in owned or counts[r['id']]!=1:return False
        kind=owned[r['id']]['kind']
        if kind=='original-story-source-record':return r['id'] in measured
        return kind not in preexcluded
    return [r for r in assets if not implicit(r)]

def project(m,project,root,policy,pack,findings,registry,*,inputs=None,construction=None,witness=None,direct_inputs=None,direct_guards=None):
    """Return exact policy-owned metadata projection, unmodified remaining
    scene findings, original policy evidence, and any current policy hold.
    All legacy semantic/art obligations stay in result except false art
    obligations on specifically validated non-art metadata records."""
    from studio import obligations as O
    from motion import worker as W
    import registry as REG,gateset as GS,observer
    far=set(m.d['artifacts']) if inputs is None else set(inputs).union(*[m._all_upstream(i) for i in inputs])
    if witness is None:witness=GS.witness(m)
    # Preserve supplied/legacy standalone coverage unchanged. This adapter
    # is only the exact closed native source-normalization + compiled-plan
    # graph, even before all its later departments are registered.
    from studio import run as RUN
    modes=set()
    for st in project.get('stages',[]):
        try:modes.add(RUN.coordinator_mode(st))
        except (ValueError,TypeError,KeyError):pass
    from studio import scene_production_roles as SRS
    scope=pack.get('native_role_selection',{})
    table=local_owners(scope)
    chapter=table is CHAPTER_LOCAL_OWNERS
    local=scope.get('format')==SRS.RULES and scope.get('scope') in ('local-construction','pre-local-construction') and (chapter or {'normalize-source','approved-scene-ordinary-plan'}<=modes)
    if not local and not {'normalize-source','compile-plan'}<=modes:
        return dict(pack=pack,findings=list(findings),policy_rows=[],owned={},policy_blockers=[],pre_art_plan=None)

    narration_kinds=set(NNC.GENERATED)|set(NNC.GIVEN) if NNC.scope(project) else set()
    active={i:r for i,r in m.d['artifacts'].items() if (not local or i in pack['files']) and (r['kind'] in OWNERS or r['kind'] in narration_kinds or local and r['kind'] in table)}
    owned={};issues=[];source_grant=False
    try:source_grant=m.source_ok()
    except (Exception,SystemExit):pass
    for i,a in active.items():
        # Exact non-draft current source authorization and closed role. If
        # not validated do not silently drop a single legacy asset finding.
        try:
            need(source_grant,'current owner-authorized source scope required')
            typed_whole=(a['kind']=='plan-2' and scope.get('format')==SRS.RULES
                         and scope.get('origin')=='typed-original'
                         and scope.get('scope') in ('whole-source-construction','whole-source'))
            owned[i]=declared(m,project,pack['files'],policy,i,local_scope=scope if local or typed_whole else None,witness=witness,findings=findings,registry=registry)
        except (ValueError,KeyError,TypeError,OSError,AttributeError,RUN.Invalid) as e:
            if i in far and (a['draft'] is False or a['kind']=='original-story-source-record'):issues.append(dict(code='NATIVE RECORD SCOPE HOLD',artifact=i,gate='coverage',detail=str(e)[:240]))
    for i in owned:
        if i in far:
            issues+=m.own(i,policy)
            issues+=m.unwitnessed([i],policy,witness)
    keys=collections.Counter(f.get('key') for f in findings if isinstance(f,dict));filtered=[];policy_rows=[];cache={};digests={}
    for f in findings:
        if narration_kinds and isinstance(f,dict) and f.get('gate')=='narration-witness' and findings.count(f)==1 and NNC.human_envelope(m,pack['files'],policy,owned,f,witness,root):
            policy_rows.append(f);continue
        accept=False
        try:
            e=f['evidence'];i=e['artifact'];r=owned[i];gate=f['gate'];rv=r['gate_versions'][gate]
            need(f['verdict'] in ('PASS','NOT APPLICABLE') and not f.get('not_run') and not f.get('legacy') and keys[f['key']]==1,'not exact current successful policy row')
            rule=registry.qualify(f['rule'],gate);need(rule is not None,'unknown registry rule')
            row=registry.by_id[rule];checker=str(e['checker']).partition(':')[0];primary=str(row['checker']).partition(':')[0]
            # Schema checks report whole plan in its local "plan" namespace;
            # never turn such a summary into a per-person/action PASS.
            plan_summary=r['kind']=='plan-2' and gate=='plan' and checker=='plan/schema.py' and row.get('module')=='plan/schema.py' and f['entity']=='plan'
            need((f['entity']==i and set(REG.kinds_of(row))=={REG.STUDIO}) or plan_summary,'not an exact artifact policy finding')
            # PLN-18 is deliberately reviewed rather than measured: lineage()
            # verifies the exact signed source review. Only its actual current
            # successful full plan witness qualifies, never a generic reviewed row.
            reviewed_lineage=(plan_summary and rule=='PLN-18' and row['checker']=='plan/schema.py:lineage' and e.get('kind')=='reviewed' and isinstance(e.get('reviewer'),str) and bool(e['reviewer'].strip()) and not m.own(i,policy))
            need(checker==primary and (e.get('kind')=='measured' or reviewed_lineage),'foreign checker or proxy finding')
            if checker not in digests:digests[checker]=observer.code_of(Path(root)/checker)
            need(e.get('checker_sha256')==digests[checker],'stale checker closure')
            k,why=O.read_key(f);need(not why and all(str(r[n])==k[n] for n in ('version','fingerprint','sha256')) and k['artifact']==i,'stale policy finding key')
            if (i,gate) not in cache:cache[i,gate]=GS.witness_rows(m,i,r['version'],r['fingerprint'],gate,rv) or []
            exact={k:v for k,v in f.items() if k not in ('gate','not_run')}
            need(exact in cache[i,gate] and witness(i,r['version'],r['fingerprint'],gate,rv) in ('PASS','NOT APPLICABLE'),'no exact current machine evidence')
            if f['verdict']=='NOT APPLICABLE':need(isinstance(f.get('reason'),dict) and f['reason'].get('type'),'missing independently stated applicability reason')
            accept=True
        except (ValueError,TypeError,KeyError,AttributeError,OSError):pass
        (policy_rows if accept else filtered).append(f)
    cleaned=dict(pack,assets=_asset_rows(pack,owned,policy_rows))
    plan=pre_art_scope(m,project,policy,owned,far,construction,inputs,witness)
    if plan is None and narration_kinds:plan=NNC.pre_art_scope(m,project,policy,pack,owned,far,construction,inputs,witness)
    from studio import native_chapter_coverage as NC
    chapter_scope=None
    try:chapter_scope=NC.scope(m,project,root,policy,cleaned,owned,far,construction,inputs,witness,direct_inputs=direct_inputs,direct_guards=direct_guards)
    except (Exception,SystemExit) as e:issues.append(dict(code='CHAPTER COVERAGE HOLD',artifact='project',gate='coverage',detail=str(e)[:240]))
    future=future_rows(m,project,root,policy,pack['files'],owned,far,chapter_scope,findings,registry,witness)
    future+=prior_chapter_rows(m,project,root,policy,pack['files'],owned,far,chapter_scope,findings,registry,witness,construction,direct_inputs,direct_guards)
    unique={}
    for p in issues:unique[(p['code'],p.get('artifact'),p.get('gate'),p.get('detail'))]=p
    return dict(pack=cleaned,findings=filtered,policy_rows=policy_rows,owned=owned,policy_blockers=list(unique.values()),pre_art_plan=plan,chapter_scope=chapter_scope,future_policy_rows=future)

def future_rows(m,project,root,policy,files,owned,far,chapter_scope,findings,registry,witness):
    """Retain old unrelated raw source rows as pending, not as a live PASS.
    Only an exact independently replayed chapter constructor may defer a
    resulting local legacy entity problem. Full reconciliation retains it."""
    if not chapter_scope:return []
    from studio import obligations as O
    import registry as REG,observer
    keys=collections.Counter(f.get('key') for f in findings if isinstance(f,dict))
    entities=collections.Counter((f.get('entity'),f.get('rule')) for f in findings if isinstance(f,dict))
    out=[]
    for f in findings:
        try:
            e=f['evidence'];i=e['artifact'];r=owned[i];gate=f['gate'];rv=r['gate_versions'][gate]
            need(i not in far and r['kind'] in NNC.GIVEN and r==NNC.declared_given(m,project,root,files,policy,i),'not exact unrelated raw narration metadata')
            need(f['entity']==i and f['verdict']=='PASS' and not f.get('legacy') and keys[f['key']]==entities[i,f['rule']]==1,'not unique successful raw row')
            need(gate not in policy.get('human',{}) and f.get('not_run')==f'{gate} on {i} is only on record: this process did not run that check' and witness(i,r['version'],r['fingerprint'],gate,rv) is None,'not an unwitnessed raw machine row')
            rule=registry.qualify(f['rule'],gate);need(rule is not None,'unknown registry rule')
            row=registry.by_id[rule];checker=str(e['checker']).partition(':')[0]
            need(set(REG.kinds_of(row))=={REG.STUDIO} and checker==str(row['checker']).partition(':')[0] and e.get('kind')=='measured' and e.get('checker_sha256')==observer.code_of(Path(root)/checker),'wrong exact checker')
            k,why=O.read_key(f);need(not why and k['artifact']==i and all(str(r[n])==k[n] for n in ('version','fingerprint','sha256')),'wrong exact raw key')
            v=m.verdict(i,gate,rv);raw={k:v for k,v in f.items() if k not in ('gate','not_run')}
            need(v and v['verdict']=='PASS' and v['sha256']==r['sha256'] and v['evidence']==[raw],'old verdict differs or contains another finding')
            out.append(dict(finding=f,problem=O.problem('UNREGISTERED ENTITY',i,f'{rule} judged something the project does not have'),authority='UNRELATED_RAW_SOURCE_AWAITING_LIVE_GATE_NOT_SETTLED'))
        except (ValueError,KeyError,TypeError,AttributeError,OSError):continue
    return out

def prior_chapter_rows(m,project,root,policy,files,owned,far,scope,findings,registry,witness,construction,direct_inputs,direct_guards):
    """Exact current own prior output, independently replayed *before* its
    constructor reruns. Never a new live gate witness or a source waiver."""
    if construction!='approved-chapter-coverage' or not scope or scope.get('authority')!='EXACT_INDEPENDENT_CHAPTER_COVERAGE_PRECHECK_ONLY':return []
    from series import approved_chapter_coverage as A
    from studio import run as RUN,obligations as O
    from motion import worker as W
    import gateset as GS,observer,registry as REG
    try:
        need(direct_inputs is not None and direct_guards is not None,'exact direct constructor roles required')
        direct={i for i in direct_inputs if m.d['artifacts'][i]['kind']!='code'}
        guards={i for i in direct_guards if m.d['artifacts'][i]['kind']!='code'}
        st=[s for s in project['stages'] if RUN.coordinator_mode(s)==A.KIND and not s.get('diagnostic') and set(s.get('inputs',[]))==direct and set(s.get('guard_inputs',[]))==guards]
        need(len(st)==1 and len(st[0]['makes'])==1 and not guards,'wrong exact current constructor')
        o=st[0]['makes'][0];i=o['id'];r=owned[i];a=m.d['artifacts'][i]
        need(i not in far and o==A.declaration(i) and r==declared(m,project,files,policy,i),'wrong prior own current declaration')
        f=[q for q in findings if q.get('entity')==i or q.get('evidence',{}).get('artifact')==i]
        need(len(f)==1,'nonunique or conflicting prior own evidence');f=f[0];rule=f['rule'];gate=f['gate'];e=f['evidence'];rv=r['gate_versions'][gate]
        need(rule=='APPROVED-CHAPTER-COVERAGE-01' and gate==A.KIND and f['entity']==e['artifact']==i and f['verdict']=='PASS' and not f.get('legacy') and f.get('not_run')==f'{gate} on {i} is only on record: this process did not run that check' and witness(i,r['version'],r['fingerprint'],gate,rv) is None,'not exact prior own pending machine finding')
        need(sum(q.get('key')==f['key'] for q in findings)==1,'duplicate own prior finding key')
        row=registry.by_id[registry.qualify(rule,gate)]
        need(set(REG.kinds_of(row))=={REG.STUDIO} and row['checker']==A.WORKER+':gate' and e['kind']=='measured' and e['checker']==A.WORKER and e['checker_sha256']==observer.code_of(Path(root)/A.WORKER),'wrong exact own checker')
        k,why=O.read_key(f);need(not why and k['artifact']==i and all(str(r[n])==k[n] for n in ('version','fingerprint','sha256')),'stale exact own prior key')
        proof=W.exact_json(m.file(i).read_bytes(),'exact current prior chapter proof')
        need(W.sha(W.canon(proof))==scope['coverage_sha256'] and proof['roles']['plan']['id']==scope['plan'],'prior own artifact differs from independently rederived current constructor proof')
        route=GS.routed(A.KIND,gate);need(route and route[0] is GS.approved_chapter_coverage_gate and route[1][0]==A.WORKER,'foreign actual own gate route')
        raw={k:v for k,v in f.items() if k not in ('gate','not_run')}
        v=m.verdict(i,gate,rv)
        replay=GS.shaped(route[0](GS.Ctx(root,project,m.file(i),m=m,id=i)),dict(artifact=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],rv,allowed_checkers=route[1])
        need(v and v['verdict']=='PASS' and v['sha256']==a['sha256'] and v['evidence']==replay==[raw],'prior own independent replay disagrees')
        return [dict(finding=f,problem=O.problem('UNREGISTERED ENTITY',i,f'{rule} judged something the project does not have'),authority='CURRENT_PRIOR_OWN_CHAPTER_CONSTRUCTOR_REPLAY_NOT_LIVE_WITNESS')]
    except (Exception,SystemExit):return []

def defer_future_problem(problem,projection):
    return any(problem==r['problem'] for r in projection.get('future_policy_rows',[]))

def defer(obligation,projection):
    """Never clear/settle the obligation; only defer exact missing legacy
    plan work for a currently independently verified source-only constructor."""
    from studio import native_chapter_coverage as NC
    return NC.defer(obligation,projection) or bool(projection['pre_art_plan'] and obligation.get('artifact')==projection['pre_art_plan'] and obligation.get('role')=='plan' and obligation.get('state')=='MISSING' and (obligation.get('rule') in PRE_ART_RULES or obligation.get('rule') is None and obligation.get('entity') in ('none:panel','none:transition')))
