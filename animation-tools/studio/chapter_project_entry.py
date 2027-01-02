"""Local chapter/story entry, exact pinned sources to diagnostic project.

Run again with a new entry name after readers deliver their sealed responses.
Frozen previous requests/reports are never overwritten.
Never fetches, launches a reader/provider, generates media, enrolls keys,
signs approval, or releases. Two independent existing responses are consumed
only via the current sealed comparison. An unambiguous, grounded reading may
produce a candidate for human review; that is not accepted art/production.
Chapter catalog permission is checked before source excerpts are exposed.
The caller supplies exact local source/permission evidence and factory inputs.
"""
import argparse, datetime, hashlib, json, math, os, re, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'studio'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from series import catalog as CAT, reader_bridge as RB, legacy_catalog_adapter as LEG
from series.core import sha_obj
from plan import readings as RD, story, planner, schema as X
from studio import project_factory as PF, signer as SG
from studio import run as RUN

FORMAT='chapter-project-entry-1'
HEX=re.compile(r'[0-9a-f]{64}\Z');ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,63}\Z')
class EntryError(ValueError):pass
def need(ok,why):
    if not ok:raise EntryError(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def parse(b,label):return RB.parse(b,label)
def exact(o,fields,label):need(type(o) is dict and set(o)==set(fields.split()),label+' exact fields required')
def pin(F,ref,label):
    exact(ref,'path sha256',label);return F.read(ref,label)
def stable_ref(p,b):return dict(path=str(p),sha256=digest(b))

def chapter(spec,F,trust,checked_at):
    fields=set('catalog manifest registry scope locator_map permission_records at'.split())
    need(type(spec) is dict and set(spec) in (fields,fields|{'legacy_research'}),'chapter source exact fields required')
    raw={k:pin(F,spec[k],k) for k in ('catalog','manifest','registry','scope','locator_map')}
    c,m,r,s,loc=(parse(raw[k],k) for k in ('catalog','manifest','registry','scope','locator_map'))
    RB.manifest(m,'current');n=m['chapter'];need(CAT.utc(spec['at'])<=CAT.utc(checked_at),'as-of time is in the future')
    need(c.get('series_id')==m['series_id'] and CAT.sealed(c),'catalog identity or seal differs')
    # Prior manifest metadata only: refuse future/foreign before creating a
    # resolver or reading panel/crop/analysis bytes.
    manifests=[m];seen={n}
    for ref in s.get('prior_manifests',[]):
        exact(ref,'chapter path sha256','prior manifest')
        number=ref['chapter'];need(type(number) is int and 0<number<n and number not in seen,'foreign, duplicate or future prior manifest')
        old=parse(F.read(ref,'prior manifest'),'prior manifest');RB.manifest(old,'prior')
        need(old['chapter']==number and old['series_id']==m['series_id'],'foreign prior manifest identity')
        seen.add(number);manifests.append(old)
    need(seen=={z['chapter'] for z in c.get('chapters',[]) if z['chapter']<=n},'current/prior chapter inventory incomplete')
    resolver=CAT.LocalResolver(loc,F.roots,files=F)
    grants={}
    need(type(spec['permission_records']) is dict,'permission record roster required')
    for i,rec in spec['permission_records'].items():
        exact(rec,'document signature','permission record')
        grants[i]=dict(document=pin(F,rec['document'],'permission document'),signature=parse(pin(F,rec['signature'],'permission signature'),'permission signature'))
    # No arbitrary callback may manufacture a reviewed permission. CLI uses
    # the studio trust registry; tests can supply an isolated trust directory.
    verify=CAT.VerifiedPermissions(c,grants,trust)
    expected={(z['chapter'],i['id']) for z in c['chapters'] if z['chapter']<=n for i in z['items']}
    living=CAT._horizon(c,n,spec['at'],resolver,verify,manifests)
    living_now=CAT._horizon(c,n,checked_at,resolver,verify,manifests)
    # Historical chapter context is not permission to expose content after
    # an expiry/revocation today; both historical and current grants must hold.
    living &= living_now
    if expected!=living or not expected:
        return None,dict(status='BLOCKED',code='SOURCE_PERMISSION_OR_BYTES',
            missing=[dict(chapter=a,item=b) for a,b in sorted(expected-living)],detail='every current/prior catalog item requires exact authorized bytes'),None
    asof=CAT.as_of(c,n,spec['at'],resolver=resolver,verify=verify,manifests=manifests)
    findings=CAT.check_as_of(c,n,spec['at'],asof,resolver=resolver,verify=verify,manifests=manifests)
    need(not any(x['verdict']=='FAIL' for x in findings),'as-of source evidence failed independent check')
    base=RB.build(raw['manifest'],raw['registry'],raw['scope'],{k:digest(raw[k]) for k in ('manifest','registry','scope')},F.roots,files=F)
    # The existing chapter protocol includes a sealed world-reference context
    # row. Preserve the original registry world and embed independently
    # authorized as-of series context under that row; its new hash is owed by
    # both readers. This does NOT prove semantic interpretation of every fact.
    q=base['request'];ctx=q['chapter_context'];ctx['world_reference']=dict(
        format='authorized-series-context-1',registry_world=ctx['world_reference'],catalog_as_of=asof)
    legacy_summary=None
    if 'legacy_research' in spec:
        # The optional record and explicit binding roster are caller-pinned
        # local inputs. No legacy URL is followed, no content is reproduced,
        # and the record cannot authorize any new fact or design asset.
        l=spec['legacy_research'];exact(l,'record bindings','legacy research')
        legacy_raw=pin(F,l['record'],'legacy research record')
        binding_raw=pin(F,l['bindings'],'legacy research bindings')
        B=parse(binding_raw,'legacy research bindings')
        exact(B,'format bindings','legacy research bindings')
        need(B['format']=='legacy-catalog-bindings-1' and type(B['bindings']) is list,'legacy research binding roster required')
        receipt=LEG.compare(legacy_raw,l['record']['sha256'],series_id=m['series_id'],chapter=n,at=spec['at'],checked_at=checked_at,catalog=c,catalog_sha=c['catalog_sha256'],manifests=manifests,resolver=resolver,verify=verify,bindings=B['bindings'])
        # Deliberately omit volatile checked_at and current answer SHA from
        # the reader seal. Rechecking later at the same decision must not
        # invalidate a response merely because wall time advanced. Changes
        # to exact inputs, source decision or matched refs do change it.
        matched=sorted({x['catalog_fact'] for x in receipt['rows'] if x['catalog_fact']})
        legacy_summary=dict(format='legacy-research-context-1',authority='EXISTING_AUTHORIZED_CANON_REFERENCES_ONLY',
                            record_sha256=l['record']['sha256'],bindings_sha256=l['bindings']['sha256'],
                            matched_catalog_fact_ids=matched,held_slots=receipt['holds'],total_slots=len(receipt['rows']),
                            disposition_counts={r:sum(x['reason']==r for x in receipt['rows']) for r in sorted({x['reason'] for x in receipt['rows']})})
        ctx['world_reference']['legacy_research']=legacy_summary
        if receipt['holds'] or not receipt['complete_source_inventory']:
            ctx['unresolved'].append(dict(code='LEGACY_RESEARCH_CONTEXT_UNRESOLVED'))
    ctx['world_authority']='authorized source context and registry claims only, not geometry, visual proof or semantic review'
    ctx['reader_guidance']+=' The sealed world reference includes the authorized series catalog as of this chapter. Account for it as context; do not borrow future facts or turn context into unseen events.'
    if asof['blocked'] or asof['refused'] or asof['conflicts']:
        ctx['unresolved'].append(dict(code='CATALOG_CONTEXT_UNRESOLVED'))
    ctx['response_contract']['required']=RD.chapter_requirements(ctx)
    ctx['context_sha256']=sha_obj({k:v for k,v in ctx.items() if k!='context_sha256'})
    q['request_sha256']=X.sha({k:v for k,v in q.items() if k!='request_sha256'})
    base['request_sha256']=q['request_sha256'];base['status']='BLOCKED' if ctx['unresolved'] else 'NEEDS REVIEW'
    RD.chapter_contract(q,q['text'])
    # Retain independently authorized source references for later semantic
    # coverage checks, but never serialize resolver/private lookup paths.
    return base,dict(status='AUTHORIZED_LOCAL_SOURCE',chapter=n,series_id=m['series_id'],catalog_sha256=c['catalog_sha256'],
                     manifest_sha256=m['manifest_sha256'],as_of_sha256=asof['answer_sha256'],
                     authorized_items=len(living),panel_ids=ctx['ordered_panels'],**({'legacy_research':legacy_summary} if legacy_summary is not None else {})),dict(catalog=c,asof=asof,manifests=manifests,resolver=resolver,verify=verify,at=spec['at'],n=n)

def chapter_plan_checks(P,q,context):
    c=context['catalog'];n=context['n'];at=context['at'];kw={k:context[k] for k in ('resolver','verify','manifests')}
    mapping=q['chapter_context']['reader_unit_map']
    coverage=CAT.coverage(c,n,CAT.downstream(mapping,plan=P,chapter_request=q),at,**kw)
    findings=list(coverage['findings'])
    # Concatenated reader offsets are NOT offsets inside a raw panel (often
    # an image). Do not invent a catalog span mapping or a semantic match.
    # Actual catalog event obligations must be mapped independently before
    # the chapter can advance.
    current_events=[x for x in context['asof']['facts']+context['asof']['superseded'] if x['kind']=='event' and any(s['chapter']==n for s in x['spans'])]
    if current_events:
        findings+=CAT.semantics(c,n,CAT.plan_events(P,mapping),at,**kw)
    return dict(format='chapter-plan-checks-1',coverage=coverage,findings=findings)

def entry(spec_raw,spec_sha,home,*,trust=None,checked_at=None,choice_outputs=False):
    """Writes exclusively named local artifacts and a runner-loadable project.
    Tests may supply throwaway trust; CLI never accepts a caller trust path.
    """
    need(isinstance(spec_sha,str) and HEX.fullmatch(spec_sha) and digest(spec_raw)==spec_sha,'independent entry spec byte pin differs')
    spec=parse(spec_raw,'entry spec');home=Path(home).resolve()
    fields={'format','name','mode','source','reader_pair','reading_review','reader_attestations','reader_roster','reader_protocol','reader_prefix','prior_chapter','seconds','factory'}
    need(type(spec) is dict and set(spec)<=fields and spec.get('format')==FORMAT and isinstance(spec.get('name'),str) and ID.fullmatch(spec['name']) and home.is_dir(),'invalid entry spec')
    need(spec.get('mode') in ('typed-text','chapter'),'mode must be typed-text or chapter')
    f=spec.get('factory');allowed={'fps','width','height','sensor_width_mm','metric_constraints','metric_layout','adaptive_layout','scene_native_metrics','scene_native_world','scene_native_transition','skeletons','world_directives','wind_authoring','precipitation_authoring','audio_intent','narration','retime_narration','population_work_orders','panel_state_work_orders','recurring_state_work_orders','typed_scene_pipeline','typed_scene_source_authority','chapter_scene_pipeline','chapter_scene_source_authority'}
    from studio import typed_preview_requests as TPV, typed_wind_requests as TW
    from studio import typed_cel_requests as TCE, typed_state_requests as TST, typed_auxiliary_requests as TAX, typed_candidate_requests as TCA
    from studio import typed_layout_inputs as TLI, typed_prop_requests as TPR, typed_world_inputs as TWI
    from studio import typed_calibrated_requests as TCAL
    typed_inputs={TCAL.FIELD,TWI.FIELD,TLI.FIELD,TPR.FIELD,TPV.FIELD,TW.FIELD,TCE.FIELD,TST.FIELD,TAX.FIELD,TCA.FIELD,'provider_tool_inputs','typed_scene_design_choices','typed_scene_design_profile'}
    allowed.update(typed_inputs|{'chapter_design_tools','department_profile'})
    need(type(f) is dict and set(f)<=allowed and 'fps' in f,'explicit factory options required; source/plan/reader overrides refused')
    authority=f.get('typed_scene_source_authority') is True
    need(not authority or spec['mode']=='typed-text','typed source authority requires original text')
    need(not (typed_inputs & f.keys()) or authority,'typed design inputs require typed source authority')
    if authority:
        # A single location needs the same source-local work as a multi-location story.
        need(f.get('typed_scene_pipeline',True) is True,'typed source authority requires scene planning')
        f=dict(f,typed_scene_pipeline=True)
    seconds=spec.get('seconds');need(f.get('chapter_scene_pipeline') is not True or (spec['mode']=='chapter' and seconds=='natural'),'canonical chapter source-local schedule requires natural duration and chapter origin');need(seconds=='natural' or type(seconds) in (int,float) and math.isfinite(seconds) and 0<seconds<36000,'explicit positive seconds or natural required')
    # Real CLI time is observed locally, never supplied by the project file.
    # An injected clock is for disposable fixture tests only.
    need(checked_at is None or trust is not None,'an override clock requires explicit isolated test trust')
    fixture_clock=checked_at
    checked_at=checked_at or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    CAT.utc(checked_at)
    F=RB.Files([home]);holds=[];created=[];name=spec['name'];out={}
    def hold(k,why):holds.append(dict(stage=k,reason=why))
    reviewed='reader_prefix' in spec
    if reviewed:
        need(authority and seconds=='natural' and all(spec.get(k) for k in
             ('reader_pair','reader_roster','reading_review','reader_attestations','reader_protocol')),
             'The saved reader project requires complete original accountability.')
        pin(F,spec['reader_prefix'],'saved reader project')
    destination = name
    if choice_outputs:
        from studio import typed_choice_resume as C
        need(choice_outputs is True and authority and 'typed_scene_design_choices' in f
             and spec_raw==PF.canon(spec),'Expected a pinned character choice continuation.')
        destination = C.output_name(name,spec_sha)
    def publish(label,b):
        suffix='reviewed-'+label if reviewed and label in ('reader-request.json','entry-report.json') else label
        p=home/(destination+'-'+suffix);need(not p.exists() and not p.is_symlink(),'entry output already exists: '+label)
        with p.open('xb') as w:w.write(b)
        created.append(p);out[label]=stable_ref(p,b);return out[label]
    def write(label,obj):return publish(label,PF.canon(obj))
    source_status={};context=None;q=None;package=None;plan=None;plan_ref=None;scene_plan_ref=None;scene_native_ref=None;comparison=None;chapter_replay=None
    try:
        if spec['mode']=='chapter':
            package,source_status,context=chapter(spec['source'],F,Path(trust or SG.PINNED),checked_at)
            if package is None:
                hold('source',source_status['detail'])
                F.verify()
                report=dict(format='chapter-project-entry-report-1',name=name,entry_spec_sha256=spec_sha,permissions_checked_at=checked_at,status='BLOCKED',source=source_status,holds=holds,outputs={},production_blocking=True)
                write('entry-report.json',report);return report
            q=package['request'];text=q['text'];source_ref=write('chapter-package.json',package);source_mode='chapter-package'
            # Capture the actual independently checked historical and current
            # local source roster before readers or derived files are read.
            from series import chapter_source_record as CSR
            csr_spec=write('chapter-replay-spec.json',CSR.spec(spec['source']))
            chapter_replay=dict(spec=csr_spec,original_refs=[dict(path=str(p),sha256=h) for p,h in sorted(F.cache.items())])
            if q['chapter_context']['unresolved']:hold('source','chapter contains unresolved visual/text/registry/catalog source evidence')
        else:
            exact(spec['source'],'ref','typed source')
            b=pin(F,spec['source']['ref'],'typed story');text=b.decode('utf-8');need(bool(text.strip()),'empty story')
            q=RD.request(text);source_ref=spec['source']['ref'];source_mode='typed-text'
            source_status=dict(status='LOCAL_TYPED_DRAFT',sha256=digest(b))
            hold('source','local caller-pinned typed story is diagnostic only; production source permission not enrolled here')
        write('reader-request.json',q)
        pair=spec.get('reader_pair')
        if pair is None:hold('readers','two independent sealed source readings and register are not yet supplied')
        else:
            exact(pair,'first second register','reader pair')
            raws=[pin(F,pair[k],'reader '+k) for k in ('first','second')]
            register=parse(pin(F,pair['register'],'reader register'),'reader register')
            review=parse(pin(F,spec['reading_review'],'reading review'),'reading review') if spec.get('reading_review') is not None else None
            comparison=RD.compare(text,raws,register,review=review,chapter_request=q if package else None)
            write('comparison.json',comparison)
            read=comparison['reading']
            if read['unresolved'] or comparison['disagreements'] or comparison['ungrounded']:
                hold('readers','source grounding or independent reader disagreement unresolved')
            elif package and q['chapter_context']['unresolved']:
                hold('plan','source evidence unresolved; no plan compiled')
            else:
                try:plan=planner.make(story.text_source(text,'typed story'),seconds=None if seconds=='natural' else seconds,reading=read,delivery_rates=(24,48,60))
                except planner.PlanError as e:hold('plan',str(e));plan=None
                if plan:
                    findings=X.check(plan)
                    if plan['status']!='COMPLETE' or plan['unresolved'] or any(x['verdict']=='FAIL' for x in findings):
                        hold('plan','candidate has unresolved or failed native plan gates');plan=None
                    elif package:
                        from plan import chapter_intent as CI
                        try:adapted,visual=CI.adapt(plan,q)
                        except CI.Refused as e:
                            adapted=None;visual=dict(format=CI.FORMAT,status='BLOCKED',holds=[dict(code='CANONICAL_CHAPTER_INTENT_REFUSED',why=str(e))],production_blocking=True)
                        write('chapter-shot-intent.json',visual)
                        if adapted is None:
                            # Multiple canonical locations have an independent
                            # editorial plan, never a shared metric world. The
                            # ordinary single-scene factory remains blocked.
                            if visual.get('scenes') and len(visual['scenes'])>1:
                                from plan import chapter_scene_assembly as CSA
                                try:
                                    assembly=CSA.compile(plan,q)
                                    write('chapter-scene-assembly.json',assembly)
                                    scene_plan_ref=write('chapter-scene-source-candidate.json',plan)
                                    hold('scene-assembly','exact source scene/edit plan available; independent metric scene layouts, measured narration and physical continuity still required')
                                except (CSA.Refused,CI.Refused,planner.PlanError) as e:hold('scene-assembly',str(e))
                                if seconds=='natural' and not f.get('retime_narration'):
                                    from plan import chapter_scene_native as CN
                                    try:
                                        schedule=CN.propose_schedule(plan,read,q);write('chapter-native-schedule-proposal.json',schedule)
                                        if schedule['status']=='NEEDS REVIEW':
                                            scene_native_ref=write('chapter-native-source-candidate.json',plan)
                                            hold('native-scene-schedule','new separate-scene natural duration proposal; exact authored scene metrics, opening-state and measured narration still required')
                                    except (CN.Refused,CSA.Refused,CI.Refused,planner.PlanError) as e:hold('native-scene-schedule',str(e))
                            hold('plan','canonical source panel/scene or camera intent requires independent resolution; no single metric scene invented');plan=None
                        else:plan=adapted;findings=X.check(plan)
                    if plan and package:
                        cover=chapter_plan_checks(plan,q,context)
                        write('chapter-plan-checks.json',cover)
                        if any(x['verdict'] not in ('PASS','NOT APPLICABLE') for x in cover['findings']):
                            hold('plan','chapter panel or catalog-event source coverage unresolved; no plan promoted');plan=None
                if f.get('chapter_scene_pipeline') is True:
                    hold('plan','explicit canonical chapter source-local route selected; no raw or global metric candidate adopted');plan=None;scene_plan_ref=None;scene_native_ref=None
                if plan and spec['mode']=='typed-text' and f.get('typed_scene_pipeline') is True:
                    hold('plan','explicit original source-local scene route selected; no ordinary global metric plan emitted')
                    plan=None
                if plan:
                    plan_ref=write('plan-candidate.json',plan);who,why=X.reviewed(plan)
                    if not who:hold('reading-review','independent enrolled reviewer has not signed the exact reading: '+why)
                    # Source-grounded candidate is useful for diagnostics, not
                    # proof of motion/visual semantics or owner authorization.
                    if any(x['verdict']=='NEEDS REVIEW' for x in findings):hold('plan-review','native plan gates still require review')
        fs=dict(f,format=PF.FORMAT,name=name,source=dict(format=source_mode,ref=source_ref))
        character_setup=None
        if authority:
            from studio import character_setup as CS
            def design_input(k):
                if k not in f:return None
                value=parse(pin(F,f[k],k),k)
                need(type(value) is dict,'expected pinned design object for '+k)
                return value
            grounded=bool(comparison and not (comparison['disagreements'] or comparison['ungrounded']
                                             or read['unresolved']) and read['recorded_as']=='live')
            missing_location=grounded and not any(e['kind']=='place' for e in read['entities'])
            if missing_location:grounded=False
            if grounded:
                choices=design_input('typed_scene_design_choices')
                profile=design_input('typed_scene_design_profile')
                character_setup,dispatch=CS.typed(text,source_ref['sha256'],read,choices,profile,rates=f['fps'])
                write('character-setup.json',character_setup)
                if character_setup['questions']:hold('character-setup','resolve listed character questions before candidate work')
                if profile is None:hold('character-setup','pinned design model, tool and canvas required for candidate work')
            else:
                hold('character-setup','exact source location required' if missing_location else 'two grounded independent live readings required for character work')
                questions=[dict(unit=r.get('unit'),words=r.get('words'),question=r['why']) for r in
                           (read['unresolved'] if comparison else [])]
                if not questions:
                    questions.append(dict(question='Where does the action take place?' if missing_location else
                                          'Which independent readings establish the source identities and locations?'))
                character_setup=dict(format='typed-character-setup-1',source_sha256=source_ref['sha256'],
                                     orders={},bindings={},questions=questions,provider_authorized=False,
                                     art_approved=False,production_release=False)
            if not grounded or not spec.get('reading_review') or not spec.get('reader_attestations'):
                hold('reader-accountability','independent reading review and reader attestations required before source work')
                F.verify()
                report=dict(format='chapter-project-entry-report-1',name=name,entry_spec_sha256=spec_sha,
                            permissions_checked_at=checked_at,status='BLOCKED',source=source_status,holds=holds,
                            character_setup=character_setup,project=None,outputs=dict(out),production_blocking=True)
                write('entry-report.json',report);return report
            if dispatch is not None:
                from studio import typed_component_requests as TC
                fs['typed_scene_design_dispatch']=write('character-dispatch.json',dispatch)
                intents=TC.emit(character_setup,dispatch,write)
                if intents:fs[TC.FIELD]=intents
        if pair is not None:fs['reader_pair']=pair
        if spec.get('reading_review') is not None:fs['reading_review']=spec['reading_review']
        if spec.get('reader_attestations') is not None:fs['reader_attestations']=spec['reader_attestations']
        if spec.get('reader_roster') is not None:fs['reader_roster']=spec['reader_roster']
        if 'reader_protocol' in spec:
            from studio import reader_stage_requests as RS
            need(authority and 'reader_roster' in fs,'reader protocol requires original source and reader roster')
            for ref in RS.protocol_refs(spec['reader_protocol']):
                pin(F,ref,'reader protocol document')
            fs['reader_protocol']=spec['reader_protocol']
            if reviewed:fs['reader_prefix']=spec['reader_prefix']
        if spec.get('prior_chapter') is not None:fs['prior_chapter']=spec['prior_chapter']
        if chapter_replay is not None:fs['chapter_source']=chapter_replay
        if plan_ref is not None:fs['plan']=plan_ref
        if scene_plan_ref is not None:fs['scene_plan']=scene_plan_ref
        if scene_native_ref is not None:fs['scene_native_plan']=scene_native_ref
        if package is not None and (scene_plan_ref is not None or plan_ref is not None) and not (scene_plan_ref is not None and f.get('retime_narration')):fs['chapter_coverage']=True
        from studio import chapter_department_orders as DO
        requested=DO.choices(f,source_mode,lambda r,label:parse(pin(F,r,label),label))
        if requested is not None:
            need(seconds=='natural' and (authority or f.get('typed_scene_pipeline') is True or
                 f.get('chapter_scene_source_authority') is True),'department setup requires current natural scene route')
            if not comparison or comparison['disagreements'] or comparison['ungrounded'] or read['unresolved']:
                hold('department-setup','resolve the independent readings before assigning department work')
                fs.pop('department_profile',None)
            else:
                orders=DO.prepare(text,comparison,requested,chapter=q if package else None)
                need(orders['profile']['rates']==sorted(f['fps']),'department delivery rates differ from entry')
                write('department-orders.json',orders)
                fs['department_profile']=write('department-profile.json',orders['profile'])
                if orders['profile']['character_mode']!='supplied' and orders['scenes']:
                    from studio import department_stage_bindings as DB
                    preview=DB.preview_roster(orders['scenes'][0],orders['profile'])
                    fs['preview_requests']=[write('preview-request-'+str(n)+'.json',request)
                                            for n,request in enumerate(preview['source_requests'].values())]
        elif authority or f.get('chapter_scene_source_authority') is True:
            hold('department-setup','exact production choices required for remaining department orders')
        from studio import design_work_inputs as DWI
        from studio import typed_audio_intent as TAI
        TLI.prepare(fs,home,F)
        TWI.prepare(fs,home,F)
        TPR.prepare(fs,home,F)
        TAI.prepare(fs,home,write)
        DWI.prepare(fs,character_setup,home,write,hold)
        fs_raw=PF.canon(fs);fs_ref=publish('factory-spec.json',fs_raw)
        freport=PF.create(fs_raw,fs_ref['sha256'],home);P=freport['project']
        pr=write('project.json',P)
        RUN.load(pr['path'],None)
        if 'character_order_scope' in P:
            from studio import next_metadata as NM
            scope=NM.prepared_scope(PF.canon(P),character_setup['character_work'],home)
            write('production-scope.json',scope)
        write('factory-report.json',freport)
        # Verify every original pinned read again before the new graph is
        # exposed. Existing factory/runner will reverify each selected input.
        F.verify()
        if context:
            # Recompute the whole authorized chapter package, including
            # analysis/OCR/registry asset bytes beyond the catalog crop list.
            checked_at=fixture_clock or datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            current,current_status,_=chapter(spec['source'],F,Path(trust or SG.PINNED),checked_at)
            need(current==package and current_status==source_status,'source/analysis/catalog or permission changed during entry')
        report=dict(format='chapter-project-entry-report-1',name=name,entry_spec_sha256=spec_sha,permissions_checked_at=checked_at,reading_review_sha256=(spec.get('reading_review') or {}).get('sha256'),status='NEEDS REVIEW' if plan else 'BLOCKED',source=source_status,
                    holds=holds,factory_holds=freport.get('holds',[]),candidate_plan=plan_ref,project=pr,outputs=dict(out),production_blocking=True)
        if 'department-orders.json' in out:
            need(freport['department_orders_sha256']==out['department-orders.json']['sha256'],'department orders changed in factory')
            report['department_orders_sha256']=freport['department_orders_sha256']
            from studio import department_stage_requests as DS
            report['department_stage_setup']=DS.prepare(P,home,orders,freport['department_orders_sha256'])
        if character_setup is not None:report['character_setup']=character_setup
        write('entry-report.json',report);return report
    except BaseException:
        for p in reversed(created):p.unlink(missing_ok=True)
        raise

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--spec',required=True);p.add_argument('--spec-sha256',required=True)
    a=p.parse_args(argv)
    try:
        file=Path(a.spec).resolve();report=entry(file.read_bytes(),a.spec_sha256,file.parent)
        print(json.dumps(dict(status=report['status'],production_blocking=True,holds=report['holds']),sort_keys=True))
        return 3
    except (ValueError,TypeError,KeyError,AttributeError,OSError,RUN.Invalid) as e:
        print('REFUSED:',str(e)[:260],file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
