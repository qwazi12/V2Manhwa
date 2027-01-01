"""Source-first canonical department work orders, never executable outputs.

Expand the actual production contract once per physical scene. Registered
source/plan pins prove only known input context, not approval of any role.
Department Graph remains the declaration authority and Production Desk/
Manager remains the scheduling/lease authority.
"""
import dataclasses
from fractions import Fraction
from collections import Counter
from studio import production_contract as PC,department_graph as DG,production_desk as DESK
from plan import schema as X,story_scene_assembly as SA,story_scene_jobs as SJ,story_scene_join as SC,story_scene_asset_binding as AB
from grey3d.motion3_clock import MotionClock
from motion import worker as W
FORMAT='department-work-roster-3';PROFILE='department-work-profile-1'
need=PC.need

TURN_AUTHORITY='grounded-turn-force-authority'
TURN_ROLES={'grounded-turn-force-work-order','grounded-turn-force-source-documents','grounded-turn-force-source-review',TURN_AUTHORITY,'grounded-turn-force-diagnostic-work-order','grounded-turn-proof'}
TURN_NO='NOT_APPLICABLE_SOURCE_NO_TURN'
TURN_ALT='NOT_APPLICABLE_CURRENT_NON_GROUNDED_TURN_STAGE'
TURN_PENDING='HOLD_POSSIBLE_TURN_NEEDS_EXACT_NATIVE_STAGE'
TURN_REQUIRED='REQUIRED_CURRENT_GROUNDED_TARGET_TURN'
TURN_FOREIGN='HOLD_FOREIGN_OR_UNRESOLVED_DECLARED_TURN_AUTHORITY'

def turn_force_scope(P,stage=None):
    """Pure source/stage classification; caller must prove current actual
    stage independently before passing it. Never infer a force measurement."""
    need(P['plan_sha256']==X.sha({k:v for k,v in P.items() if k!='plan_sha256'}),'stale turn source plan')
    turns=[a['id'] for a in P['actions'] if a.get('verb')=='turn']
    # Unsupported/ambiguous source is never silently classified no-turn.
    unresolved=bool(P.get('unresolved'))
    selected=[]
    if stage is None:
        status=TURN_PENDING if turns or unresolved else TURN_NO
    else:
        from motion import stage as ST,grounded_turn as GT
        need(stage.get('format')=='stage-1' and stage.get('source',{}).get('plan_sha256')==P['plan_sha256'] and not ST.problems(stage),'foreign/invalid exact native turn stage')
        requests=stage['requests'];ids=[q['id'] for q in requests]
        need(len(ids)==len(set(ids)) and set(turns)<=set(ids),'native stage omitted or duplicated source turn')
        selected=[r for r in requests if GT.PARAM in (r.get('params') or {})]
        need({r['id'] for r in selected}<=set(turns),'native stage contains turn authority request not owed by source')
        for r in selected:GT.stage_record(stage,r)
        status=TURN_REQUIRED if selected else TURN_PENDING if unresolved else TURN_ALT if turns else TURN_NO
    return dict(status=status,source_plan_sha256=P['plan_sha256'],source_turn_actions=turns,native_target_actions=[r['id'] for r in selected],measurement_authorized=False)

def turn_owed(scope):
    return scope['status'] not in (TURN_NO,TURN_ALT)

def active_guards(contract,scope):
    return [k for k in contract['guard_direct'] if k!=TURN_AUTHORITY or turn_owed(scope)]

SEAT_ROLES=set(PC.SEAT_DIAGNOSTIC_ROLES)
SEAT_NO='NOT_APPLICABLE_SOURCE_NO_SEATING'
SEAT_ALT='NOT_APPLICABLE_CURRENT_NONSEAT_RISE'
SEAT_PENDING='HOLD_POSSIBLE_SEATING_NEEDS_EXACT_NATIVE_STAGE'
SEAT_INCOMPLETE='HOLD_PARTIAL_SEATING_NOT_COMPLETE_NATIVE_CYCLE'
SEAT_UNSUPPORTED='HOLD_UNSUPPORTED_MULTI_ACTOR_OR_PROP_SEATING'
SEAT_CYCLE='HOLD_EXACT_NATIVE_SEAT_CYCLE_NEEDS_INDEPENDENT_CHAIR_AND_FORCE_CALIBRATION'
SEAT_FOREIGN='HOLD_FOREIGN_OR_UNRESOLVED_DECLARED_SEAT_DIAGNOSTIC'

def seat_force_scope(P,stage=None):
    """Source-triggered diagnostic procurement only. No inferred chair,
    contact, body dimensions, capacity, material or owner permission."""
    need(P['plan_sha256']==X.sha({k:v for k,v in P.items() if k!='plan_sha256'}),'stale source seat plan')
    acts=[a for a in P['actions'] if a.get('verb') in ('sit','rise')]
    events=[e for e in P['reader']['events'] if e.get('verb') in ('sit','rise')]
    opening=[a for a,v in P['opening']['people'].items() if v.get('posture') in ('sitting','seated')]
    has_source=bool(acts or events or opening);explicit_sit=bool(opening or any(x['verb']=='sit' for x in acts+events))
    native_mode=None;native_actor=None;native_chair=None
    if stage is not None:
        from motion import stage as ST,posture_stage as PS
        need(stage.get('format')=='stage-1' and stage.get('source',{}).get('plan_sha256')==P['plan_sha256'] and not ST.problems(stage),'foreign or invalid exact native seat stage')
        if 'supported_posture' in stage:
            spec=PS.validate(stage);b=stage['supported_posture']['binding']
            need(has_source and PS.from_plan(P,stage,b)==stage['supported_posture'],'foreign native seat binding or no owed source seat posture')
            native_mode=spec['mode'];native_actor=spec['actor'];native_chair=b['chair']
            status=SEAT_CYCLE if native_mode=='stand_sit_stand' else SEAT_INCOMPLETE
        else:
            need(not explicit_sit,'exact current source seat posture not represented by native stage')
            need({x['id'] for x in acts}<={r['id'] for r in stage['requests']},'native stage omitted source rise')
            status=SEAT_ALT if has_source else SEAT_NO
    elif explicit_sit and (len(P['characters'])!=1 or len(P['props'])!=1):status=SEAT_UNSUPPORTED
    elif has_source or P.get('unresolved'):status=SEAT_PENDING
    else:status=SEAT_NO
    return dict(status=status,source_plan_sha256=P['plan_sha256'],source_action_ids=[x['id'] for x in acts],source_event_ids=[x['id'] for x in events],opening_seated_actors=opening,native_mode=native_mode,native_actor=native_actor,native_chair=native_chair,measurement_authorized=False,production_eligible=False)

def seat_owed(scope):
    return scope['status'] not in (SEAT_NO,SEAT_ALT)

def plain(v):return W.exact_json(W.canon(v),'canonical work order')
def profile(v,source,reading,plan_scope):
    return pinned_profile(v,source['sha256'],X.sha(reading),plan_scope)

def pinned_profile(v,source_hash,reading_hash,plan_scope):
    """The same explicit profile for a replayed source or its registered scope."""
    need(type(v) is dict and set(v)=={'format','source_sha256','reading_sha256','plan_scope_sha256','source_mode','audio_mode','character_mode','render_mode','sound_mode','rates'} and v['format']==PROFILE,'explicit independently supplied work profile required')
    need((v['source_sha256'],v['reading_sha256'],v['plan_scope_sha256'])==(source_hash,reading_hash,plan_scope),'profile from foreign or stale source scope')
    # Validate explicit choices using actual contract when cast is known.
    need(v['rates']==PC.rates_of({'fps':v['rates']}),'exact sorted requested delivery rates required')
    need(v['source_mode'] in ('typed-text','chapter-package'),'explicit source mode required')
    return v

def shot_scope(P,rates,offset=0):
    C=MotionClock(Fraction(240),10*P['timing']['frames']+1);out=[];at=0
    for q in P['shots']:
        a,b=q['f'];need(a==at and a<b,'local shot gap or overlap');at=b
        i,j=a*10,b*10
        need(all(i%C.export_step(r)==j%C.export_step(r)==0 and (offset*10+i)%C.export_step(r)==(offset*10+j)%C.export_step(r)==0 for r in rates),'shot not on exact delivery grid')
        action_ids=[x['id'] for x in P['actions'] if max(a,P['timing']['actions'][x['id']]['f'][0])<min(b,P['timing']['actions'][x['id']]['f'][1])]
        out.append(dict(id=q['id'],source_units=q['units'],focus=q['focus'],extra=q['extra'],action_ids=action_ids,native_range=[i,j],editorial_native_range=[offset*10+i,offset*10+j],exports={str(r):[(offset*10+i)//C.export_step(r),(offset*10+j)//C.export_step(r)] for r in rates},actual_visibility=None))
    need(at==P['timing']['frames'],'local shot terminal missing')
    return out

def local(P,pr,scope,known,*,offset=0,projected=False):
    cast=[x['id'] for x in P['characters']];props=[x['id'] for x in P['props']];places=[x['id'] for x in P['places']]
    need(len(cast)==len(set(cast)) and len(props)==len(set(props)) and len(places)==len(set(places)) and not(set(cast)&set(props) or set(cast+props)&set(places)),'source actor/prop/location identity collision')
    rates=pr['rates'];req=PC.requirements(pr['source_mode'],pr['audio_mode'],cast,rates,pr['sound_mode'],pr['character_mode'],pr['render_mode'])
    shots=shot_scope(P,rates,offset);turn=turn_force_scope(P);seat=seat_force_scope(P)
    known={k:v for k,v in known.items() if k in req};rows=[]
    for i,q in req.items():
        d=plain(dataclasses.asdict(q));mode=PC.expected_coordinator(i,pr['sound_mode'],pr['audio_mode'],pr['character_mode'],pr['source_mode'],pr['render_mode'])
        # Role ID actor suffix is canonical PC convention, not guessed from
        # display name or a shared kind. Pose slots retain the same actor.
        actor=[a for a in cast if '@' in i and (i.endswith('@'+a) or i.split('@',1)[1].startswith(a+':'))]
        need(len(actor)<=1,'ambiguous canonical actor role')
        fixed=DG.SINGLE.get(mode)
        known_context=known.get(i);guards=active_guards(d,turn);applicable=(i not in TURN_ROLES or turn_owed(turn)) and (i not in SEAT_ROLES or seat_owed(seat));inactive=turn['status'] if i in TURN_ROLES else seat['status'];unknown=[r for r in (*q.direct,*guards,*q.ancestors,*q.per_request) if r not in known] if applicable else []
        candidate=bool(fixed and fixed[0] in q.workers and dict(q.kinds).get(fixed[2])==1)
        # Never fabricate output declarations, provider parameters or desk
        # quotes. A fixed coordinator is only metadata, even when all source
        # prerequisites have appeared.
        rows.append(dict(id=scope+':'+i,role=i,scene=scope,contract=d,actor=actor[0] if actor else None,rate=q.rate,source_plan_sha256=P['plan_sha256'],known_input=known_context,
            known_prerequisites={r:known[r] for r in (*q.direct,*guards,*q.ancestors,*q.per_request) if r in known} if applicable else {},unknown_prerequisites=sorted(set(unknown)),
            any_direct_choices=list(q.any_direct),any_ancestor_choices=list(q.any_ancestors),
            coordinator=mode,fixed_declaration_known=candidate,output=None,command=None,params=None,
            next_action=('NO_TURN_WORK_ORDER' if i in TURN_ROLES else 'NO_SEAT_WORK_ORDER') if not applicable else ('REVIEW_SOURCE_SEATING_AND_DIAGNOSTIC_CAPABILITY_ONLY' if i in SEAT_ROLES else 'VERIFY_EXISTING_SCOPE_AND_REUSE' if known_context else 'PROCURE_EXACT_SOURCE_OR_REVIEW' if q.mode in ('source','supplied') else 'AUTHOR_EXACT_DEPENDENCIES_AND_DEPARTMENT_PARAMETERS'),
            state=inactive if not applicable else seat['status'] if i in SEAT_ROLES else 'KNOWN_CONTEXT_NOT_ROLE_APPROVAL' if known_context else 'HELD_OPTIONAL_UNTIL_REQUIRED' if q.optional else 'HELD_REQUIRED_INPUTS',
            desk=dict(state='NOT_CLAIMABLE',stage_binding=None,quote_micro=None,credits_units=None,estimated_wall_ns=None,reason='Production Desk requires actual validated stage, exact typed input witnesses and explicit resources/budget/worker configuration'),
            production_blocking=applicable))
    need({row['role'] for row in rows}==set(req),'missing or duplicated canonical department role')
    holds=['EXACT_CURRENT_DESIGN_RIG_METRIC_AND_WORLD_AUTHORING','INDEPENDENT_ACTUAL_ART_VISUAL_AUDIO_AND_OWNER_REVIEW','ACTUAL_DEPARTMENT_STAGE_PARAMETERS_AND_DESK_BUDGET']
    if TURN_AUTHORITY in req and turn_owed(turn):holds.append(turn['status'])
    if SEAT_ROLES&set(req) and seat_owed(seat):holds.append(seat['status'])
    if props and pr['render_mode']!='ordinary-prop':holds.append('SOURCE_PROPS_REQUIRE_EXPLICIT_PROP_AWARE_PROFILE_OR_INDEPENDENT_RENDER_SCOPE_REVIEW')
    if projected:holds+=['PROJECTED_SCENE_PLAN_IS_NOT_NEW_INDEPENDENT_SOURCE_APPROVAL','NO_CANONICAL_GLOBAL_MULTISCENE_MASTER']
    return dict(scene=scope,source_plan_sha256=P['plan_sha256'],source_units=[u['id'] for u in P['source']['units']],turn_force_scope=turn,seat_force_scope=seat,actors=cast,props=props,locations=places,source_actions=[dict(id=x['id'],event=x.get('event'),actor=x['actor'],target=x.get('target'),role=x['role'],verb=x['verb']) for x in P['actions']],shots=shots,clock=dict(native_samples=10*P['timing']['frames']+1,editorial_offset_native=offset*10,rates=rates),
        roles=rows,departments=dict(sorted(Counter(x['contract']['department'] for x in rows).items())),holds=holds,production_blocking=True)

def reference_candidates(research,history):
    """Use current canonical series metadata and actual panel occurrence IDs.
    No opening historical image/asset files. Approval labels and reference
    hashes are *candidates* only; exact current re-adoption gates are owed."""
    need(research.get('format')=='series-research-1','exact current series research metadata required')
    entities={x['id']:x for x in research['known_entities']};need(len(entities)==len(research['known_entities']),'duplicate canonical reference entity')
    seen={}
    for p in research['chapter_visual_context']:
        for kind,rows in [('character',p['figures']),('prop',p['elements']),('location',[p['location']])]:
            for x in rows:
                if not isinstance(x,dict):continue
                i=x.get('entity');c=x.get('candidates') or []
                if i in entities and entities[i]['kind']==kind and c==[i]:
                    seen.setdefault(i,[]).append(dict(panel=p['panel'],kind=kind,index=x.get('index')))
    prior={}
    if history is not None:
        need(history.get('format')=='series-research-continuity-1' and all(history[k]==research[k] for k in ('series_id','edition','variant','chapter')),'foreign current series history scope')
        for x in history['asset_reuse']:
            k=(x['entity'],x['asset_id'],x['state']);need(k not in prior,'duplicate historical asset reference');prior[k]=x['disposition']
    out=[]
    for i,occ in sorted(seen.items()):
        e=entities[i];candidates=[]
        for a in e['reuse_candidates']:
            cached=prior.get((i,a['asset_id'],a['state']))
            if a['status']!='approved':continue
            candidates.append(dict(asset=a,history_disposition=cached,authority='APPROVED_CATALOG_LABEL_REFERENCE_ONLY_NO_CURRENT_APPROVAL',
                status='EXACT_HISTORICAL_REFERENCE_REVIEW_REQUIRED' if history is not None and history['status']=='MATCH' and cached=='EXACT_REUSABLE_REFERENCE_ONLY_CURRENT_ART_REVIEW_REQUIRED' else 'CURRENT_REFERENCE_STATE_OR_HISTORY_REVIEW_REQUIRED',
                needs=['CURRENT_SOURCE_CANONICAL_IDENTITY','CURRENT_STATE_MATERIAL_AND_PALETTE','CURRENT_POSE_AND_ARTICULATION' if e['kind']=='character' else 'CURRENT_FINITE_GEOMETRY_AND_MATERIAL','INDEPENDENT_CURRENT_ART_OBSERVATION_AND_SOURCE_READ_AUTHORIZATION']))
        out.append(dict(entity=i,kind=e['kind'],occurrences=occ,state=e['state'],unknowns=e['unknowns'],registry_sha256=e['registry_sha256'],references=candidates,
            decision='REVIEW_REFERENCE_REUSE_BEFORE_NEW_ART' if candidates else 'SOURCE_DESIGN_OR_REUSE_REVIEW_REQUIRED',new_art_ordered=False,approval_transferred=False,media_read_authorized=False))
    return out

def compile(source,reading,P,pr,known,*,assembly=None,jobs=None,join=None,research=None,history=None,chapter_request=None):
    need(source['sha256']==X.sha(source['units']) and reading['source_sha256']==source['sha256'],'exact original source and compared reading required')
    need(type(known) is dict,'explicit known registered context only')
    if P is not None:
        need(assembly is None and jobs is None and join is None and P['source']['sha256']==source['sha256'] and P['reader']['events']==__import__('plan.story',fromlist=['ledger']).ledger(reading),'source/plan identity mismatch')
        need(P['plan_sha256']==X.sha({k:v for k,v in P.items() if k!='plan_sha256'}) and not P['unresolved'] and not any(x['verdict']=='FAIL' for x in X.check(P)),'exact complete plan required')
        need(pr['source_mode']=='chapter-package' or not SA.requires_scene_assembly(reading),'typed multi-location source needs separate scene roster')
        pr=profile(pr,source,reading,P['plan_sha256']);scenes=[local(P,pr,'single-world',known)];cross=None
        if pr['source_mode']=='chapter-package':
            from assets import design_jobs as DJ
            from plan import chapter_intent as CI
            need(research is not None and chapter_request is not None,'exact current chapter source reference metadata required')
            ctx=CI.verify_plan_context(P,chapter_request);need(research['context_sha256']==ctx['context_sha256'],'current series research differs from source plan context')
            refs=reference_candidates(research,history);by={x['entity']:x for x in refs};subjects=[]
            for kind,key in [('character','characters'),('prop','props'),('location','places')]:
                for x in P[key]:
                    q=DJ.identity_coverage(x,kind,P,ctx,DJ._source_spans(x,P,ctx));ent=q['entity']
                    subjects.append(dict(plan_subject=x['id'],kind=kind,canonical_entity=ent,identity=q,reference=by.get(ent),decision=by[ent]['decision'] if ent in by else 'SOURCE_IDENTITY_OR_REFERENCE_REVIEW_REQUIRED',new_art_ordered=False))
            scenes[0]['source_reference_candidates']=refs;scenes[0]['reference_subjects']=subjects
            if any(x['references'] for x in refs):
                scenes[0]['holds'].append('CURRENT_REFERENCE_REUSE_REVIEW_BEFORE_NEW_ART')
                actor_ids={s['plan_subject'] for s in subjects if s['kind']=='character' and s['reference'] and s['reference']['references']}
                for row in scenes[0]['roles']:
                    if row['actor'] in actor_ids and row['contract']['department']=='character-design' and row['known_input'] is None:row['next_action']='REVIEW_EXACT_CURRENT_REUSE_OR_RE_ADOPTION_BEFORE_NEW_ART'
        else:need(research is None and history is None and chapter_request is None,'typed original source cannot claim unrelated canonical series reference')
    else:
        need(assembly is not None and jobs is not None and join is not None,'separate scene source/roster/join required')
        need(SC.compile(source,reading,assembly,jobs)==join,'typed editorial join differs from exact source replay')
        pr=profile(pr,source,reading,join['join_sha256']);need(pr['source_mode']=='typed-text','original typed scene context only')
        scenes=[local(s['plan'],pr,s['id'],{},offset=s['global_frames'][0],projected=True) for s in assembly['scenes']]
        need([u for s in scenes for u in s['source_units']]==[u['id'] for u in source['units']],'missing or reordered scene source work')
        from series import scene_asset_source as SAS
        cross=dict(source_first_design_actions=[dict(role=SAS.SOURCE,mode=SAS.SOURCE,worker=SAS.WORKER,selected_roles=['raw-original-source','source-normalized','reading-comparison'],required='CURRENT_OWNER_ORIGINAL_TYPED_SOURCE_GRANT_AND_INDEPENDENT_READER_WITNESSES'),dict(role=SAS.WORK,mode=SAS.WORK,worker=SAS.WORKER,selected_roles=[SAS.SOURCE],required='CURRENT_INDEPENDENT_SOURCE_AUTHORITY_WITNESS')],
            join_sha256=join['join_sha256'],cuts=join['cuts'],recurrences=join['recurrences'],narration=join['narration'],source_asset_requirements=AB.requirements(jobs),
            source_asset_binding_action=dict(mode=AB.MODE,worker=AB.WORKER,selected_roles=[AB.JR.KIND,'all-current-source-rigs','all-source-intrinsic-prop-geometry'],status='HOLD_EXACT_CURRENT_SELECTED_INPUTS_AND_BINDING_REPLAY_REQUIRED'),
            holds=['GLOBAL_SOURCE_ASSET_BINDING_AND_INDEPENDENT_DESIGN_CALIBRATION_REQUIRED','GLOBAL_MULTISCENE_NARRATION_AND_MASTER_EDITORIAL_ASSEMBLY_NOT_AUTHORIZED'])
    need(len({r['id'] for s in scenes for r in s['roles']})==sum(len(s['roles']) for s in scenes),'duplicate scene department work item')
    return SA.seal(dict(format=FORMAT,profile=pr,known_context=known,scenes=scenes,cross_scene=cross,status='NEEDS REVIEW',production_blocking=True,authority='CANONICAL_SOURCE_SCOPED_WORK_ORDERS_ONLY_NO_COMMAND_OUTPUT_LEASE_COST_OR_RELEASE_AUTHORITY'),'roster_sha256')

def desk_context(project,home):
    """Use the actual Desk's path inventory for existing declared graph only.
    No scheduling or new process lease, and no guessed missing stages."""
    a,b,c,d=DESK.actual_paths(project,home)
    return dict(source_stages=a,code_stages=b,registered_path_requirements={i:dict(path=str(p),kind=k,sha256=h) for i,(p,k,h) in c.items()},static_issues=d,claimable=False)

def extend_declared(project,home,scene,role_id,request,role_stages):
    """One exact role resolved by caller with real stage parameters. The
    actual DG declares worker output; no guessed IDs/params or role binding.
    Direct selected artifact IDs must be the existing exact role outputs."""
    items={x['role']:x for x in scene['roles']};need(len(items)==len(scene['roles']) and role_id in items,'exact canonical local department role required');work_order=items[role_id]
    role=work_order['contract'];mode=work_order['coordinator']
    if role_id in SEAT_ROLES:
        need(scene['seat_force_scope']['status']==SEAT_CYCLE,'seat diagnostic proof/work needs exact current complete native cycle first; no inferred support or authority')
    need(work_order['production_blocking'] and mode and request['mode']==mode,'fixed coordinator must match canonical role')
    allowed_guards=active_guards(role,scene['turn_force_scope'])
    need(set(role_stages)==set(role['direct'])|set(allowed_guards) and all(type(v) is list and v for v in role_stages.values()),'exact declared direct/guard role stage bindings required')
    need(not role['any_direct'],'alternative direct roles need independently resolved exact scope before graph extension')
    from studio import policy as PL
    by,out,*_=PC.project_structure(project,PL.POLICY,DG.ROOT,home)
    direct=[i for k in role['direct'] for i in role_stages[k]];guards=[i for k in allowed_guards for i in role_stages[k]]
    need(len(set(direct+guards))==len(direct+guards) and all(i in by for i in direct+guards) and set(request['needs'])==set(direct+guards),'foreign declared stage dependency')
    for k,stages in role_stages.items():
        need(k in items,'foreign role binding');r=items[k];contract=r['contract'];outputs=[o for n in stages for o in out[n]]
        need(contract['many'] or len(stages)==1,'singleton role has multiple declared stages')
        expected=dict(contract['kinds']);counts=Counter(o['kind'] for o in outputs)
        need(set(counts)==set(expected) and all(counts[x]>=expected[x] if contract['many'] else counts[x]==expected[x] for x in expected),'bound stage kind inventory differs from canonical role')
        if r['known_input'] is not None:need(r['known_input']['id'] in {o['id'] for o in outputs},'known current role artifact not selected')
        if contract['workers']:need(all(by[n].get('run',[None,None])[1] in contract['workers'] for n in stages),'role stage worker differs')
        if contract['rate'] is not None:need(all(o.get('fps')==contract['rate'] for o in outputs),'role stage delivery rate differs')
    available={o['id'] for n in direct for o in out[n]};selected=set(request['inputs']);need(selected<=available and all(selected&{o['id'] for o in out[n]} for n in direct),'selected artifact missing exact direct role stage')
    doc=DG.extend(project,[request],home)['project'];new=doc['stages'][-1]
    need(Counter(o['kind'] for o in new['makes'])==Counter(dict(role['kinds'])) and (not role['workers'] or new['run'][1] in role['workers']),'actual department declaration differs from canonical output kind/worker')
    need(role['rate'] is None or all(o.get('fps')==role['rate'] for o in new['makes']),'foreign actual delivery rate')
    return doc
