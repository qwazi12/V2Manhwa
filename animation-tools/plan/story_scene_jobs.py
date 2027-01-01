"""Exact scene execution work roster. Draft metadata only.

Each local world is scoped by independently compared original source. Reuse
the generic layout/stage compiler; no shared physical scene root, no timing
retime, no new approvals. Missing metric/transport/audio proof remains owed.
"""
from plan import story_scene_assembly as SA, schema as X
from grey3d.motion3_clock import MotionClock
from fractions import Fraction
from motion import worker as W,stage as ST,layout_requirements as Q
from collections import Counter
FORMAT='typed-story-scene-jobs-2'; ASSET_BINDING='typed-story-scene-asset-binding-1'
need=SA.need

def compile(source,reading,assembly):
    need(SA.compile(source,reading)==assembly,'assembly differs from independent complete typed source replay')
    E={e['id']:e for e in reading['entities']}
    roster=[]; jobs=[]; locations={};seen_units=[];seen_events=[];cursor=0
    clock=MotionClock(Fraction(240),assembly['clock']['native_samples'])
    for s in assembly['scenes']:
        p=s['plan'];sid=s['id'];a,b=s['global_frames'];n=b-a
        need(a==cursor and s['window']['native_range']==[a*10,b*10] and p['timing']['frames']==n,'scene editorial window not exact')
        cursor=b
        units=s['source_units'];seen_units+=units
        ev=[x['event'] for x in p['actions'] if x['role']=='told'];seen_events+=ev
        actors=[v['id'] for v in p['characters']];props=[v['id'] for v in p['props']]
        scope=set(actors+props+[s['location']]);need(scope=={i['id'] for i in s['identities']},'local actor/prop scope differs from source identity')
        need(len(scope)==len(actors)+len(props)+1,'duplicated local entity')
        lif=[]
        for ident in s['identities']:
            i=ident['id'];role=E[i]['kind'];old=locations.get(i);item=dict(entity=i,kind=role,source=ident,scene=sid,location=s['location'],prior_occurrence=old,
                elapsed=None,physical_transfer=None,authority='LOCAL_SOURCE_OCCURRENCE_ONLY',
                holds=['SOURCE_ACTOR_OR_PROP_LIFECYCLE_AND_STATE_REVIEW'] if role!='place' else ['INDEPENDENT_LOCATION_GEOMETRY'])
            if old is not None and role!='place':item['holds']+=['CROSS_CUT_TRANSPORT_AND_ELAPSED_TIME_REVIEW']
            lif.append(item);locations[i]=dict(scene=sid,location=s['location'])
        req=Q.request(W.canon(s['source']),W.canon(p))
        local=dict(scene=sid,location=s['location'],scene_sha256=s['scene_sha256'],plan_sha256=p['plan_sha256'],source_sha256=s['source']['sha256'],reading_sha256=X.sha(s['reading']),source_units=units,source_events=ev,
            actor_ids=actors,prop_ids=props,identity=lif,opening=s['opening_semantics'],closing=s['closing_semantics'],window=s['window'],local_native_samples=n*10+1,metric_request=req,
            action_ids=[x['id'] for x in p['actions']],shot_ids=[x['id'] for x in p['shots']],production_blocking=True)
        roster.append(SA.seal(local,'job_sha256'))
        # Data-source prerequisites are explicit rather than a fictional runnable
        # graph with unnamed dependency IDs. Scene-local obligations retain the
        # shared global source roles but never another location's metric inputs.
        graph=[('source-plan',[],[]),('metric-layout',['source-plan'],['current-designs','current-rigs','global-source-asset-binding','metric-constraints','independent-layout-review']),
               ('native-stage',['source-plan','metric-layout'],['current-rigs','global-source-asset-binding']),('motion',['native-stage'],['current-rigs','global-source-asset-binding']),
               ('camera',['native-stage','motion'],[]),('world',['native-stage','motion','camera'],['world-directives','material-proof'])]
        for kind,deps,inputs in graph:
            jobs.append(dict(id=sid+':'+kind,scene=sid,kind=kind,needs=[sid+':'+x for x in deps],required_input_roles=inputs,
                state='DRAFT_SOURCE_PLAN' if kind=='source-plan' else 'BLOCKED_PENDING_EXACT_SCENE_INPUTS',production_blocking=True))
    need(seen_units==[x['id'] for x in source['units']],'missing duplicated or reordered original source unit')
    need(Counter(seen_events)==Counter(x['id'] for x in reading['events']),'missing or duplicated original source action')
    need(cursor==assembly['clock']['plan_frames'] and cursor*10+1==clock.samples_n,'wrong global terminal clock')
    need({x['entity'] for j in roster for x in j['identity']}==set(E),'source identity omitted')
    # Stable source identity roster is global; geometry/support/position is
    # not. A repeated actor/prop must use the same one intrinsic asset binding
    # in every independently staged local scene.
    assets=[]
    for i,e in sorted(E.items()):
        if e['kind'] not in ('character','prop'):continue
        hits=[dict(scene=j['scene'],identity=x['source']) for j in roster for x in j['identity'] if x['entity']==i]
        need(hits,'source asset occurrence omitted')
        assets.append(dict(entity=i,kind=e['kind'],source_identity=e['prov'],occurrences=hits,design=None,source_calibration=None,
            authority='ONE_GLOBAL_SOURCE_IDENTITY_NOT_METRIC_LOCATION_OR_APPROVED_DESIGN'))
    source_assets=SA.seal(dict(source_sha256=source['sha256'],reading_sha256=X.sha(reading),assets=assets),'asset_roster_sha256')
    narration=assembly['narration'];need([u for a in narration['coverage'] for u in a['source_units']]==seen_units,'narration omitted source units')
    return SA.seal(dict(format=FORMAT,assembly_sha256=assembly['assembly_sha256'],source_sha256=source['sha256'],reading_sha256=X.sha(reading),clock=assembly['clock'],scenes=roster,jobs=jobs,source_assets=source_assets,
        cross_scene_source_relations=assembly['cross_scene_source_relations'],transitions=assembly['transitions'],narration=narration,
        status='NEEDS REVIEW',holds=assembly['holds'],production_blocking=True,authority='EXACT_DRAFT_LOCAL_EXECUTION_WORK_ORDERS_NO_METRIC_AUDIO_OR_RELEASE_APPROVAL'),'roster_sha256')

def verify(source,reading,assembly,roster):
    need(compile(source,reading,assembly)==roster,'scene work roster differs from exact source replay')
    return roster

def verify_scene_asset_binding(roster,scene_id,document,binding,props,skeletons):
    """Data-only current intrinsic asset hash equality, never visual approval.

    One shared source-root packet is required by the registered native worker.
    Each scene independently compares the actual selected rig bytes and exact
    intrinsic prop row, without transferring locations/placement/ownership.
    """
    need(type(document) is dict and set(document)=={'format','jobs_sha256','asset_roster_sha256','actors','props'} and document['format']==ASSET_BINDING and document['jobs_sha256']==roster['roster_sha256'] and document['asset_roster_sha256']==roster['source_assets']['asset_roster_sha256'],'foreign global source asset binding')
    need(type(document['actors']) is dict and type(document['props']) is dict,'global asset maps required')
    assets=roster['source_assets']['assets']
    expected={k:{x['entity'] for x in assets if x['kind']==v} for k,v in [('actors','character'),('props','prop')]}
    for key in expected:
        need(set(document[key])==expected[key] and all(type(h) is str and len(h)==64 and all(z in '0123456789abcdef' for z in h) for h in document[key].values()),'global source asset roster missing/foreign or invalid hash')
    hits=[j for j in roster['scenes'] if j['scene']==scene_id];need(len(hits)==1,'unknown scene source asset scope');j=hits[0]
    b=binding.get('bindings',{});p=props.get('props',{})
    need(set(b)==set(j['actor_ids']) and set(b.values())==set(skeletons) and set(p)==set(j['prop_ids']),'scene local asset roster differs')
    actor_hashes={i:W.sha(skeletons[k]) for i,k in b.items()}
    prop_hashes={i:W.sha(W.canon(v)) for i,v in p.items()}
    need(all(document['actors'][i]==h for i,h in actor_hashes.items()),'local rig bytes differ from global source actor asset binding')
    need(all(document['props'][i]==h for i,h in prop_hashes.items()),'local intrinsic prop geometry differs from global source prop asset binding')
    return dict(actor_rig_sha256=actor_hashes,prop_intrinsic_sha256=prop_hashes,asset_roster_sha256=document['asset_roster_sha256'],
        authority='EXACT_SHARED_INTRINSIC_ASSET_BINDING_ONLY_NO_DESIGN_OR_CALIBRATION_APPROVAL',production_blocking=True)

def stage_candidate(source,reading,assembly,roster,scene_id,kit_raw,binding_raw,prop_raw,skeletons,*,stage=None):
    """Independent numerical input scope: use existing procurement/layout
    rederivation, then actual native stage compiler. No media or approval."""
    verify(source,reading,assembly,roster)
    hits=[(s,j) for s,j in zip(assembly['scenes'],roster['scenes']) if s['id']==scene_id]
    need(len(hits)==1,'unknown scene job');s,j=hits[0]
    B=W.exact_json(binding_raw,'scene local rig binding');mapping=B.get('bindings',{})
    need(type(skeletons) is dict and type(mapping) is dict and set(mapping)==set(j['actor_ids']) and set(mapping.values())==set(skeletons),'exact scene-local skeleton roster required')
    req=j['metric_request'];sr=W.canon(s['source']);pr=W.canon(s['plan'])
    _,_,L=Q.compare_candidate(req,sr,pr,kit_raw,binding_raw,prop_raw,skeletons)
    native=ST.from_plan(s['plan'],L['layout']);need(not ST.problems(native),'native stage rejected: '+str(ST.problems(native)[:2]))
    need(native['source']['plan_sha256']==j['plan_sha256'] and native['samples_n']==j['local_native_samples'],'local stage plan/clock mismatch')
    need({x['id'] for x in native['people']}==set(j['actor_ids']) and {x['id'] for x in native['things']}==set(j['prop_ids']),'local stage lost or invented actor/prop')
    if stage is not None:need(stage==native,'supplied native stage differs from exact local metric replay')
    return dict(scene=scene_id,job_sha256=j['job_sha256'],layout=L,stage=native,production_blocking=True)
