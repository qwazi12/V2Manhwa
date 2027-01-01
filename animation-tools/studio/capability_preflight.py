"""Story-general capability/demand audit; no animation or provider invocation.

Reads independent exact source/plan/stage bytes. Re-runs the actual reader,
plan schema and stage contract. Links scene-specific demands (not scene names
in code) to current solver handlers and policy routes. Existence of a handler
or connected gate is only CONDITIONAL, never proof of physical realization,
artist approval, actual renderer execution, enrollment or release. Unknown
source semantics, unimplemented actions/materials, missing native inputs and
unbuilt downstream gates remain explicit blocking requirements.
"""
import argparse,hashlib,json,math,sys
from collections import Counter
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'plan')]
from plan import schema as P,story as STORY,planner as PL,readings as RD
from motion import stage as ST,actions as ACT
from world import actor_state as AS,source_state_effects as SSE
from studio import project_factory as PF
FORMAT='native-capability-preflight-1';RULES='native-capability-preflight-6'
class Refused(ValueError):pass
def need(x,msg):
    if not x:raise Refused(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canonical(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
def strict(raw):
    def pairs(v):
        o={}
        for k,x in v:need(k not in o,'duplicate input JSON key');o[k]=x
        return o
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(Refused('invalid nonfinite JSON')))
def pinned(raw,h,label):need(type(raw) is bytes and type(h) is str and sha(raw)==h,'independent '+label+' SHA differs');return raw

# Capability families are engineering interfaces, not promises that any pose,
# contact, material response or visual output is valid. Gates are actual names.
GROUPS={
 'motion':{'motion':('bound','temporal','support','grasp','export')},
 'camera':{'camera':('camera',)},
 'world':{'world-source-evidence':('source-evidence',),'world-directives':('source-proof',),'world-compile':('compile','source-proof')},
 'actors':{'actor-state-plan':('plan','source-proof'),'actor-state-tracks':('actors','actor-art'),'actor-visibility':('visibility',)},
 'props':{'prop-continuity-production':('production',)},
 'air':{'air-roster':('roster','material-proof'),'air-spec':('spec','material-proof'),'air-tracks':('air','physical-air'),'wind-field':('wind','physical-wind','source-proof')},
 'precipitation':{'precipitation-authoring':('author','source-authority'),'precipitation-spec':('spec','source-authority'),'precipitation-tracks':('transport','physical-execution'),'precipitation-exposure':('exposure','physical-execution')},
 'source-effects':{'source-state-effects':('source-state-effects','physical-execution')},
 'visual':{'character-sheet':('character-sheet',),'asset-pack':('pack','visual-art'),'production-cel-job-set':('cel-jobs','art-dispatch'),'art-execution-authorization':('live-authority',),'production-art-raw':('raw-delivery','live-delivery'),'production-cel-delivery':('delivery','live-delivery'),'production-cel':('visual-art',),'production-cel-return-set':('visual-art',),'background-layout':('layout','source-proof'),'background-plate-catalog':('catalog','visual-art'),'background-observation':('background-observation','production-visual')},
 'render':{'bloodshotlayers':('bloodshot-pixels','raster-provenance','bloodshot-art'),'bloodshot-render-candidate':('bloodshot-render-worker','render-proof','render-raster-provenance'),'rendered':('rendered',)},
 'audio':{'audio-intent':('audio-intent',),'sound-plan':('soundplan',),'sound-worker-report':('sound-worker-report','listening'),'sound-master':('sound-master',)},
 'final':{'film':('timeline','final-decoded','sequence','shot','continuity','audiovisual-review','playback')},
}
# Known target/state limitations of current real action/solver implementation.
# No scene IDs or story constants. Keep these checked against actual routes;
# they do not override later independent solver confirmation.
PROP_HANDLERS={'grab','reach','carry','give','release','prop_lift','prop_carry','prop_place'}
KINEMATIC_ONLY={'fall','slip','support','pull','release','give','carry','grab','reach','walk','run','plant','brace','stand_up','recover','look','turn','stop','idle'}
NOOP_INITIAL={'wait','breathe','notice','look'}

def actual_routes():
    import render
    from studio import policy,gateset
    return policy.POLICY,gateset.ROUTES

def route_inventory(policy,routes,group):
    rows=[]
    for k,gs in GROUPS[group].items():
        for g in gs:
            v=policy.get('gates',{}).get(k,{}).get(g);role=policy.get('human',{}).get(g);route=routes.get(k,{}).get(g);files=[]
            if not v or str(v).startswith('not-'):state='UNBUILT'
            elif role:state='HUMAN_REQUIRED'
            elif type(route) in (tuple,list) and len(route)==2 and callable(route[0]):
                state='CONNECTED_CONDITIONAL'
                for name in route[1]:
                    p=(ROOT/name).resolve();files.append(dict(path=name,sha256=sha(p.read_bytes()) if p.is_file() and p.is_relative_to(ROOT) else None))
                if not files or any(f['sha256'] is None for f in files):state='MISSING_CHECKER_SOURCE'
            else:state='MISSING_ROUTE'
            rows.append(dict(kind=k,gate=g,rule_version=v,state=state,role=role,checker_files=files))
    return rows

def probe(source_raw,source_sha256,source_mode,*,plan_raw=None,plan_sha256=None,pair=None,pair_sha256=None,stage_raw=None,stage_sha256=None,policy=None,routes=None):
    pinned(source_raw,source_sha256,'source');text,chapter=PF.source_text(source_raw,source_mode);need(bool(text.strip()),'empty source');source=STORY.text_source(text,'typed story');offline=STORY.OfflineReader().read(source)
    plan=None;reading=offline;issues=[];demands=[];families=set()
    def add(scope,feature,status,why,*,group=None,source=None,action=None,entity=None,detail=None):
        row=dict(scope=scope,feature=feature,status=status,why=why,group=group,source=source,action=action,entity=entity,detail=detail);row['id']=sha(canonical(row));demands.append(row)
        if group:families.add(group)
    def hold(scope,feature,why,**kw):add(scope,feature,'BLOCKED',why,**kw)
    def conditional(scope,feature,why,**kw):add(scope,feature,'CONDITIONAL',why,**kw)
    if pair is not None:
        need(type(pair) is dict and set(pair) in ({'responses','register'},{'responses','register','review'}) and type(pair['responses']) is list and all(type(x) is bytes for x in pair['responses']),'exact independent reader response bytes and register required')
        need(pair_sha256==sha(canonical(dict(responses=[sha(x) for x in pair['responses']],register=pair['register'],**({'review':pair['review']} if 'review' in pair else {})))),'independent reader pair pin differs')
        try:reading=RD.compare(text,pair['responses'],pair['register'],review=pair.get('review'),chapter_request=chapter)['reading']
        except (Exception,SystemExit) as e:hold('source','independent-readers','independent reader pair refused',detail=str(e)[:250])
    else:hold('source','independent-readers','offline grammar is not independent dual-reader production evidence')
    for u in reading.get('unresolved',[]):hold('source','unresolved-reading',u.get('why','unresolved source grammar/semantics'),source=u.get('unit'),detail=u.get('words'))
    if plan_raw is None:hold('plan','missing-plan','no independently pinned derived plan; recognized source requirements only')
    else:
        pinned(plan_raw,plan_sha256,'plan')
        try:
            plan=PF.validate_plan(plan_raw,source_raw,source_mode,pair=pair)
            # Self-prose never establishes reading. Actual source reconstruction
            # and schema findings are checked separately.
            if pair is None and plan['reader']['worker']!='offline-rules':hold('source','missing-reader-pair','non-offline plan has no exact independent reader pair')
            findings=P.check(plan)
            for f in findings:
                if f['verdict'] in ('FAIL','NEEDS REVIEW'):issues.append(dict(rule=f['rule'],verdict=f['verdict'],entity=f['entity'],observed=str(f.get('observed'))[:250]))
            if issues:hold('plan','plan-gates','plan has unresolved/failed current schema findings',detail=issues)
        except (Exception,SystemExit) as e:hold('plan','invalid-plan','actual plan/source derivation refused',detail=str(e)[:300]);plan=None
    if plan is not None:
        for u in plan.get('unresolved',[]):hold('plan','unresolved-plan',u.get('why','unknown source requirement'),source=u.get('unit'),detail=u.get('words'))
    p_actions={a['id']:a for a in (plan or {}).get('actions',[])};by_event={a['event']:a for a in p_actions.values() if a.get('event')};cast={c['id']:c for c in (plan or {}).get('characters',[])};props={c['id']:c for c in (plan or {}).get('props',[])};places={c['id']:c for c in (plan or {}).get('places',[])}
    if plan is None:
        cast={e['id']:e for e in reading.get('entities',[]) if e['kind']=='character'};props={e['id']:e for e in reading.get('entities',[]) if e['kind']=='prop'};places={e['id']:e for e in reading.get('entities',[]) if e['kind']=='place'}
    from motion import action_envelope as AE,approved_native as AN,action_specialization as SPECIAL
    source_transport,_=AE.source_transport(plan);source_transport_handlers=AN.supported_action_map(source_transport)
    if plan:
        V=P.View(plan)
        for a in plan['actions']:
            spec=SPECIAL.source_role(plan,V,a)
            if spec:source_transport_handlers[a['id']]=spec['expected_handler']
    # Derive event demands from the independent source read, not planner's
    # possibly simplified verb. Initial ongoing posture/action is preserved.
    event_ids=set()
    for e in reading.get('events',[]):
        eid=e['id'];event_ids.add(eid);verb=e['read_as'];actor=e['actor'];target=e.get('target');a=by_event.get(eid);pr=e.get('prov') or {};source_ref=dict(unit=pr.get('unit'),span=pr.get('span'),quote=pr.get('quote'))
        common=dict(source=source_ref,action=a['id'] if a else None,entity=actor,detail=dict(target=target,recipient=e.get('recipient'),read_as=verb,planned_verb=a['verb'] if a else None,already=e.get('already')))
        if plan and a is None:hold(eid,'missing-source-action','independent event not represented in plan',**common)
        spec=P.ACTIONS.get(verb)
        if not spec:hold(eid,'unknown-action','source verb absent from actual plan vocabulary',**common);continue
        channel=spec.get('channel');eff=spec.get('source_effect');native=source_transport_handlers.get(a['id'],ST.VERB.get(verb)) if a and a['verb']==verb else ST.VERB.get(verb)
        if eff:
            hold(eid,'source-effect:'+str(eff.get('field')),eff.get('why','unimplemented physical source state'),group='precipitation' if eff.get('field') in ('precipitation','residual_water') else 'source-effects',**common)
        if actor not in cast:
            if channel=='wind':conditional(eid,'wind-event','actual wind source/air chain required; body solver not evidence',group='air',**common)
            elif channel=='sky':hold(eid,'sky-event','source sky or precipitation needs exact physical/visual world realization',group='precipitation' if verb.startswith(('rain','snow','runoff')) else 'source-effects',**common)
            elif channel=='light':conditional(eid,'light-event','exact world light and independent rendered projection required',group='world',**common)
            else:hold(eid,'non-body-event','no generic solved non-body interaction for this source action',group='source-effects',**common)
            continue
        if native not in ACT.VERBS or not callable(ACT.VERBS.get(native)):
            group='audio' if channel=='voice' else 'visual' if channel in ('face','eyes','head') else 'motion'
            hold(eid,'unimplemented-action:'+verb,'no exact native body handler for independently read action; a planned substitute or hold does not implement it',group=group,**common);continue
        if a and a['verb']!=verb and source_transport_handlers.get(a['id'],ST.VERB.get(a['verb']))!=native:
            special=SPECIAL.source_role(plan,V,a)
            if special and special['lane']=='supported-seat' and verb=='sit' and a['verb']=='wait':
                hold(eid,'source-initial-seat-treatment','source opens seated, so the exact source-bound seat geometry and posture authority remain owed rather than assuming an ordinary standing idle',group='motion',**common)
            else:hold(eid,'action-proxy:'+verb,'planned action reduces the independently read action to another native handler',group='motion',**common)
        conditional(eid,'native-action:'+native,'actual callable diagnostic native handler exists; ordinary approved admission and exact physical checks are separate',group='motion',**common)
        if target in props:
            if native not in PROP_HANDLERS:hold(eid,'prop-target:'+native,'actual handler is not a general prop interaction',group='props',**common)
            if verb=='drop':hold(eid,'rigid-drop','unsupported free rigid-body drop/impact/landing, voluntary detach is not a physical drop',group='props',**common)
            if native in ('carry','give','prop_carry','prop_lift','prop_place'):conditional(eid,'exact-prop-attachment','exact named prop, holder hand, mass, attachment and transfer lineage required; handler existence never proves transfer',group='props',**common)
        if native in ('fall','support','pull'):conditional(eid,'fall/load-branch','horizontal/vertical support, landing and full articulated contact branches require actual current solver proof; no generic fall success',group='motion',**common)
        if channel in ('voice','face','eyes','head') or e.get('expression') or e.get('words'):
            hold(eid,'visible-expression-or-speech','source expression/speech needs separate mouth/face/voice/eye performance and decoded evidence, not an idle proxy',group='audio' if channel=='voice' else 'visual',**common)
    if plan:
        for a in p_actions.values():
            if a.get('role')=='told' and a.get('event') not in event_ids:hold(a['id'],'extra-told-action','plan claims independent source event not found in source reading',action=a['id'],entity=a['actor'])
            if a.get('role')!='told':
                v=a['verb'];native=ST.VERB.get(v)
                if v=='show' and a['actor']=='world' and a['role']=='connecting' and not P.ACTIONS.get(v,{}).get('effects'):conditional(a['id'],'connecting-visual-hold','source-preserving connecting hold is visual timing only, not physical action',group='visual',action=a['id'])
                elif a['actor'] in cast and native in ACT.VERBS:conditional(a['id'],'inferred-native-action:'+native,'inferred action still requires native physical proof',group='motion',action=a['id'],entity=a['actor'])
                elif a['actor'] in cast:hold(a['id'],'unimplemented-inferred-action:'+v,'inferred/connecting human action has no native handler',group='motion',action=a['id'],entity=a['actor'])
        try:
            need({k:v for k,v in source.items() if k!='title'}=={k:v for k,v in plan['source'].items() if k!='title'},'source semantics differ')
            q=SSE.compile_obligations(plan['source'],plan,reading)
            for row in q['obligations']:
                hold(row['id'],'source-state:'+row['field'],row['compiler_hold'] or 'independent exact native state/continuation/physical implementation must be measured',group='source-effects',source=row['source'],action=row.get('action'),entity=row['entity'],detail=row['value'])
        except (Exception,SystemExit) as e:hold('world','source-state-compile','independent source state compiler refused',group='source-effects',detail=str(e)[:250])
    # Every separate source actor, including off-camera/background, needs a
    # stable body/pose/location/skeletal and visible art contract.
    for id,c in cast.items():
        conditional(id,'actor-identity','distinct actor definition, skeleton, independent body/face/hair/clothing, world state and visible/occluded continuity required',group='actors',entity=id,detail=dict(level=c.get('level'),count=c.get('count')))
        if type(c.get('count')) is int and c['count']>1:hold(id,'distinct-actor-roster','source group count exceeds one native actor identity; expand each person or prove distinct registered instance roster',group='actors',entity=id,detail=c['count'])
        if plan:
            op=plan['opening']['people'].get(id,{});post=op.get('posture');presence=plan.get('presence',{}).get(id,[])
            seat=False
            if post=='sitting' and stage_raw is not None:
                try:
                    from motion import posture_stage as PS
                    seat=PS.validate(strict(stage_raw))['actor']==id
                except (ValueError,TypeError,KeyError,AttributeError,StopIteration):seat=False
            if post not in ST.POSTURES or post=='sitting' and not seat:hold(id,'unsupported-initial-posture','explicit initial seated posture requires finite current source-bound chair/support geometry and calibrated actor; no standing idle proxy',group='motion',entity=id,detail=post)
            elif seat:conditional(id,'native-seated-support','actual bounded supported-posture handler and finite authored seat geometry present; measured contact, source calibration and physical record still required',group='motion',entity=id)
            if any(x.get('state')!='present' for x in presence):hold(id,'entry-exit-presence','current native solver requires continuous actor presence; actor arrival/departure must be physically represented',group='actors',entity=id,detail=presence)
    for id,o in props.items():conditional(id,'prop-identity','exact separate shape/material/mass/support/holder/interaction needed; no copied prop or arbitrary dimensions',group='props',entity=id,detail=dict(kind=o.get('kind') or o.get('sub'),owner=o.get('owner')))
    for id,p in places.items():
        conditional(id,'world-geometry','finite metric surfaces, elevation, friction, material, projection/background and offscreen geometry required',group='world',entity=id,detail=p.get('kind') or p.get('sub'))
        for sf in p.get('surfaces',[]):
            conditional(sf['id'],'surface-material-and-boundary','exact finite surface dimensions/elevation, source material, support/friction and edge continuity required',group='world',entity=sf['id'],detail={k:sf.get(k) for k in ('edge','material','wet')})
            if sf.get('wet'):hold(sf['id'],'wet-surface-response','source wet surface requires exact material water/friction/runoff dynamics and rendered evidence',group='precipitation',entity=sf['id'])
    st=None
    if stage_raw is None:hold('stage','missing-native-stage','no independently pinned actual native movement/world stage; handler availability is not simulated motion',group='motion')
    elif plan is None:hold('stage','stage-without-source-plan','cannot credit a native stage without exact source plan',group='motion')
    else:
        pinned(stage_raw,stage_sha256,'stage');st=strict(stage_raw)
        need(type(st) is dict,'native stage must be a JSON object')
        if st.get('source',{}).get('plan_sha256')!=plan['plan_sha256']:hold('stage','foreign-native-stage','native stage belongs to a changed/different source plan',group='motion')
        try:stage_issues=ST.problems(st,ACT.VERBS)
        except (KeyError,TypeError,ValueError,AttributeError) as e:stage_issues=['malformed native stage: '+str(e)]
        for why in stage_issues:hold('stage','stage-contract',why,group='motion')
        def stage_rows(k):
            x=st.get(k);return [r for r in x if isinstance(r,dict) and isinstance(r.get('id'),str)] if isinstance(x,list) else []
        for k,expected in [('people',set(cast)),('things',set(props))]:
            ids={x['id'] for x in stage_rows(k)}
            if k=='things' and source_transport is not None:
                # Exact approved-source fixed support is represented by a
                # static object+finite surface, not a movable thing.
                try:
                    from world import source_fixed_support as FS
                    ids|=set(FS.derive(plan,st)['fixed'])
                except (Exception,SystemExit):pass
            if ids!=expected:hold('stage','native-'+k+'-roster','source and actual native roster differ',group='motion',detail=dict(missing=sorted(expected-ids),extra=sorted(ids-expected)))
        for o in stage_rows('things'):
            if not ST.known(o.get('mass')):hold(o['id'],'unknown-prop-mass','missing measured/source-linked mass',group='props',entity=o['id'])
        for s in stage_rows('surfaces'):
            if not ST.known(s.get('friction')):hold(s['id'],'unknown-surface-friction','native physical contact material friction unresolved',group='world',entity=s['id'])
        rq={r['id']:r for r in stage_rows('requests')};per=Fraction(*ST.HZ)/Fraction(*plan['timing']['hz'])
        for id,a in p_actions.items():
            if a['actor'] not in cast or a['verb'] not in ST.VERB and not source_transport_handlers.get(id):continue
            r=rq.get(id);native=source_transport_handlers.get(id,ST.VERB.get(a['verb']));tim=plan['timing']['actions'][id]['f'];want=[int(Fraction(x)*per) for x in tim]
            if not r or r.get('actor')!=a['actor'] or r.get('verb')!=native or r.get('i')!=want:hold(id,'native-action-missing-or-substituted','native request must use exact action ID, actor, handler and frame range',group='motion',action=id,entity=a['actor']);continue
            target=r.get('target') or {};p=a.get('target')
            if p in props and target.get('thing')!=p or p in cast and target.get('person')!=p:hold(id,'native-action-target-mismatch','native body request names other prop/person than the source action',group='motion',action=id,entity=a['actor'])
            if p in props and native in ('carry','give') and r.get('part') not in ('L','R'):
                hold(id,'native-prop-hand-unresolved','exact held prop/hand binding not declared on this native transfer request',group='props',action=id,entity=a['actor'])
        for id,r in rq.items():
            if id not in p_actions:hold(id,'extra-native-request','native request has no source or inferred plan action',group='motion',action=id)
    if plan:
        for sh in plan['shots']:
            if sh.get('move') not in ST.MOVES or sh.get('size') not in ST.SIZES or sh.get('angle') not in ST.ANGLES:hold(sh['id'],'unsupported-camera','shot not representable by actual native camera vocabulary',group='camera')
            else:conditional(sh['id'],'native-camera','camera move/angle handler exists; finite world projections and independently measured framing still required',group='camera')
    # Symbolic room membership can be exact even while the global metric
    # planner refuses a cross-location transition. Never adopt its origin
    # floor as destination support, or invent a transport/cut.
    from plan import source_location_state as LS
    try:
        location_scope=LS.derive(source,reading,plan)
        for q in location_scope['holds']:
            hold(q['event'],'source-location-transition',q['why'],group='world',entity=q['actor'])
    except (ValueError,KeyError,TypeError) as e:
        location_scope=dict(format=LS.FORMAT,authority='SOURCE_LOCATION_SCOPE_UNRESOLVED',holds=[str(e)],physical_transport_verified=False,production_ready=False)
        hold('source','source-location-transition','symbolic source location unresolved: '+str(e),group='world')
    ordinary=AE.roster(plan,reading,st)
    for row in ordinary['actions']:
        fn=conditional if row['ordinary_status']=='CONDITIONAL_EXACT_REQUEST' else hold
        fn(row.get('action') or row.get('event') or 'source','ordinary-action:'+row['ordinary_status'],row['why'],group='motion',action=row.get('action'),entity=(row.get('planned') or {}).get('actor'),detail=row)
    for why in ordinary['issues']:hold('stage','ordinary-stage-scope',why,group='motion')
    # Production departments are actual obligations even when a short action
    # fits numeric motion. They require separate current signed/observed proof.
    for group in ('visual','render','audio','final'):hold('production',group+'-proof','actual independent accepted artifacts/executable evidence not supplied to static capability preflight',group=group)
    if policy is None or routes is None:policy,routes=actual_routes()
    route_rows={g:route_inventory(policy,routes,g) for g in sorted(families)}
    for g,rows in route_rows.items():
        for r in rows:
            if r['state'] in ('UNBUILT','MISSING_ROUTE','MISSING_CHECKER_SOURCE'):hold('route',r['kind']+':'+r['gate'],'actual current required gate unavailable: '+r['state'],group=g,detail=r['rule_version'])
    handlers=[dict(source_verb=v,native_handler=ST.VERB.get(v),implemented=bool(ST.VERB.get(v) in ACT.VERBS and callable(ACT.VERBS.get(ST.VERB.get(v)))),channel=P.ACTIONS[v].get('channel')) for v in sorted(P.ACTIONS)]
    counts=Counter(d['status'] for d in demands);return dict(format=FORMAT,version=RULES,source_sha256=source_sha256,normalized_source_sha256=source['sha256'],plan_sha256=plan_sha256,pair_sha256=pair_sha256,stage_sha256=stage_sha256,reading='independent-pair' if pair is not None and reading is not offline else 'deterministic-offline-diagnostic',status='BLOCKED' if counts['BLOCKED'] else 'CONDITIONAL_ONLY',production_ready=False,provider_invoked=False,media_generated=False,counts=dict(counts),demands=demands,handlers=handlers,ordinary_action_envelope=ordinary,source_location_scope=location_scope,routes=route_rows,authority='DATA_ONLY_CAPABILITY_INVENTORY_NOT_PHYSICAL_OR_RELEASE_PROOF')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True);p.add_argument('--source-sha256',required=True);p.add_argument('--source-mode',choices=('typed-text','chapter-package'),required=True);p.add_argument('--plan');p.add_argument('--plan-sha256');p.add_argument('--stage');p.add_argument('--stage-sha256');a=p.parse_args();doc=probe(Path(a.source).read_bytes(),a.source_sha256,a.source_mode,plan_raw=Path(a.plan).read_bytes() if a.plan else None,plan_sha256=a.plan_sha256,stage_raw=Path(a.stage).read_bytes() if a.stage else None,stage_sha256=a.stage_sha256);print(canonical(doc).decode());sys.exit(3 if doc['status']=='BLOCKED' else 0)
