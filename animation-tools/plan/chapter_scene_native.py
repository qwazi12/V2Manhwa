"""Derive individually scoped native *draft* plans from exact scene intents.
Scene-local source units are original chapter units, not new prompts. An
independent global reading can be projected, never forged into a new live
reading/signature. Metric layout, real movement and diegetic transition are
separately owed; no assumption of continuous physical space across cuts.
"""
import copy
from fractions import Fraction
from plan import chapter_scene_assembly as CS,chapter_intent as CI,planner as PP,schema as X,story
FORMAT='chapter-native-scene-project-1';LOCAL='chapter-native-scene-plan-1'
class Refused(ValueError):pass
def need(x,s):
    if not x:raise Refused(s)
def sealed(d,key):return dict(d,**{key:X.sha(d)})
def project_reading(P,R,q,s):
    ctx=CI.verify_plan_context(P,q);U={u['id']:u for u in P['source']['units']};units=s['source_units'];D=set(units)
    need(len(D)==len(units) and units==[u['id'] for u in P['source']['units'] if u['id'] in D],'scene source units differ in reading order')
    src=story._source('text','canonical chapter scene '+s['id'],[copy.deepcopy(U[i]) for i in units])
    # Original IDs remain *global* semantic identity IDs. Each location
    # occurrence carries separate metrically measured positions later.
    labels={CS.names(P,ctx)[p['id']]:p['id'] for p in P['places']};need(s['location'] in labels,'scene has no canonical location identity')
    scope={r['plan_id'] for r in s['roster']}|{labels[s['location']]};known={e['id'] for e in R['entities']};need(scope<=known,'foreign scene entity')
    out=copy.deepcopy(R);out.update(source_sha256=src['sha256'],worker='canonical-scene-projection',recorded_as='fixture',review=None,text_sha256=None)
    for k in ('events','noted','account','choices','relations','unresolved'):out[k]=[copy.deepcopy(x) for x in R.get(k,[]) if x['unit'] in D]
    out['facts']=[copy.deepcopy(x) for x in R['facts'] if x.get('prov',{}).get('unit') in D]
    need(not out['unresolved'],'scene reading retains unresolved source obligations')
    ev={x['id'] for x in out['events']};foreign=(known-scope)|({x['id'] for x in R['events']}-ev)
    def contains(x):
        if isinstance(x,str):return x in foreign
        if isinstance(x,list):return any(contains(z) for z in x)
        if isinstance(x,dict):return any(contains(v) for k,v in x.items() if k not in ('quote','why','words','observed'))
        return False
    for e in out['events']:
        j=e['join'];target=j.get('to')
        if target in foreign:
            need(j['type']=='next','simultaneous causal join straddles separate locations');e['join']={'type':'next','to':None}
        need(not contains(e),'physical actor/event refers outside scene scope')
    for k in ('account','choices','relations','facts'):
        need(not any(contains(x) for x in out[k]),'scene source relation/fact references outside scene; independent contextual review required')
    out['entities']=[];pins=[]
    for e in R['entities']:
        if e['id'] not in scope:continue
        item=copy.deepcopy(e);p=item['prov'];old=copy.deepcopy(p)
        if p.get('unit') not in D:
            # Only a separately read exact local name, not a guessed pronoun,
            # can relocate a canonical identity anchor. Carrying attributes
            # across a cut would need separately scoped state provenance.
            need(not item['traits'] and not item['marks'] and not item['owner'] and not item['wet'] and item['posture'] is None and item['present'] is True and item['edge'] is None,'persistent entity state/trait provenance not independently local')
            hits=[]
            for a in out['account']:
                if a['entity']!=item['id'] or a['how'] not in ('actor','named','target','recipient'):continue
                lo,hi=a['span'];w=U[a['unit']]['text'][lo:hi]
                if CI._label(w)==CI._label(item['name']):hits.append(dict(kind='source',unit=a['unit'],span=[lo,hi],quote=w))
            need(hits,'actor/prop/location not explicitly named in scene; canonical identity alone cannot infer local presence')
            item['prov']=hits[0]
        need(not contains(item),'entity references outside local source')
        pins.append(dict(entity=item['id'],canonical_id=CS.names(P,ctx)[item['id']],global_provenance=old,local_provenance=item['prov']))
        out['entities'].append(item)
    need(set(x['id'] for x in out['entities'])==scope,'scene source cast not exact')
    bad=story.check_reading(out,src);need(not bad,'projected independent reading invalid: '+str(bad[:3]))
    return src,out,pins

def native_scene(P,R,q,s):
    S,reading,pins=project_reading(P,R,q,s);lo,hi=s['window']['plan_frames'];Q=PP.make(S,seconds=Fraction(hi-lo,24),reading=reading,delivery_rates=(24,48,60))
    need(Q['status']=='COMPLETE' and not Q['unresolved'],'native local scene plan has unresolved source obligations')
    A=s['actions'];B=Q['actions'];need(len(A)==len(B),'source local stage added or removed actions; no automatic invented action')
    alias={a['source_action']['id']:b['id'] for a,b in zip(A,B)};action_map=[]
    # Compare exact semantic fields and source spans, allowing only scene-local
    # action/beat renumbering and explicitly recorded cross-edit order removal.
    for a,b in zip(A,B):
        orig=a['source_action'];left={k:v for k,v in orig.items() if k not in ('id','beat','relations','because_of')};right={k:v for k,v in b.items() if k not in ('id','beat','relations','because_of')};need(left==right,'local semantic action differs from source event '+orig['id'])
        want=[]
        for link in orig['relations']:
            if link['to'] in alias:want.append(dict(link,to=alias[link['to']]))
            else:need(link['type']=='once','unsupported cross-location physical relation')
        need(want==b['relations'] and (alias.get(orig.get('because_of'))==b.get('because_of')),'local relation/causal provenance changed')
        need(Q['timing']['actions'][b['id']]==a['local_timing'],'local action phases/timing differ from original global edit partition; no time warp')
        action_map.append(dict(global_id=orig['id'],local_id=b['id'],event=orig.get('event'),local_timing=a['local_timing'],global_timing=a['global_timing']))
    # Exact local shot windows must agree with chapter scene editing. The
    # normal local plan chooses checked camera intent independently; a conflict
    # cannot be silently imported as a metric camera override.
    need([x['f'] for x in Q['shots']]==[x['local_frames'] for x in s['shots']],'local camera/edit partition differs from exact scene windows')
    shot_map=[]
    for x,y in zip(Q['shots'],s['shots']):
        need((x['focus'],x['size'],x['angle'],x['move'])==(y['focus'],y['size'],y['angle'],y['move']),'local camera intent differs from parent scene shot; review reframe')
        need(set(y['source_units'])<=set(x['units']) and set(y['extra'])<=set(x['extra']),'local camera/shot lost canonical source context or visible people')
        shot_map.append(dict(scene_shot=y['id'],local_shot=x['id'],window=y['window']))
    bad=[r for r in X.check(Q) if r['verdict']=='FAIL'];need(not bad,'native local plan contract failed')
    # Never silently reset a known held object, injury or source emotion at
    # a cut. Other positional and moving/rest posture states are unproved
    # until independently reviewed local metric staging.
    for who,v in s['opening_semantics']['people'].items():
        w=Q['opening']['people'].get(who);need(w is not None,'missing opening identity')
        need(all(v[k]==w[k] for k in ('conscious','hands','held_by','expression','eyes')),'cross-location actor opening semantic state lacks exact local continuity proof')
    for who,v in s['opening_semantics']['props'].items():
        w=Q['opening']['things'].get(who);need(w is not None and all(v[k]==w[k] for k in ('held_by','condition')),'cross-location prop ownership/condition lacks exact local continuity proof')
    return sealed(dict(format=LOCAL,scene=s['id'],location=s['location'],source_scene_sha256=s['scene_sha256'],source_plan_sha256=P['plan_sha256'],source_reading_sha256=X.sha(R),request_sha256=q['request_sha256'],window=s['window'],identity=pins,source=S,reading=reading,plan=Q,action_map=action_map,shot_map=shot_map,authority='EXACT_SCENE_LOCAL_SOURCE_PROJECTION_NO_NEW_INDEPENDENT_READING_OR_METRIC_APPROVAL',holds=['INDEPENDENT_SCENE_NATIVE_METRIC_LAYOUT','CROSS_SCENE_DIEGETIC_TIME_TRANSPORT_AND_OPENING_STATE_REVIEW','NARRATION_AND_RENDERED_SOURCE_REVIEW'],production_blocking=True),'local_sha256')

def compile(P,R,q,assembly):
    need(CS.merge(P,q,assembly['scenes'])==assembly,'stale or forged canonical scene assembly')
    need(P['reader']['events']==story.ledger(R) and P['reader'].get('relations')==R.get('relations') and not PP.validate_source_effects(P,R),'actual independently compared global reading differs from source plan')
    results=[];holds=[]
    for s in assembly['scenes']:
        try:results.append(native_scene(P,R,q,s))
        except (Refused,PP.PlanError):
            import sys
            holds.append(dict(scene=s['id'],reason=str(sys.exc_info()[1])[:350]))
    return sealed(dict(format=FORMAT,request_sha256=q['request_sha256'],source_plan_sha256=P['plan_sha256'],assembly_sha256=assembly['assembly_sha256'],clock=assembly['clock'],scenes=results,editorial_links=assembly['edits'],unresolved=holds,status='BLOCKED' if holds else 'NEEDS REVIEW',production_blocking=True),'native_project_sha256')

def verify(P,R,q,assembly,d):
    need(compile(P,R,q,assembly)==d,'native scene-local project differs from exact parent replay');return d

SCHEDULE='chapter-native-scene-schedule-1';BUNDLE='chapter-native-scene-bundle-1'
def propose_schedule(P,R,q):
    """Separate-scene *new* natural scheduling proposal before any motion.
    Never rescale a fixed narration/owner duration or silently modify P. The
    single-world legacy timing is not reused for physically separate places.
    """
    need(P['seconds_prov']['why'].startswith('natural '),'only an unmeasured natural draft can receive a new scene-aware duration proposal')
    need(P['reader']['events']==story.ledger(R) and P['reader'].get('relations')==R.get('relations') and not PP.validate_source_effects(P,R),'independent global reading differs')
    ctx,rows,groups,holds=CI.visual_rows(P,q);need(len(groups)>1 and not [h for h in holds if h['code']!='SEPARATE_CANONICAL_LOCATION_SCENES_REQUIRE_NATIVE_SCENE_ASSEMBLY'],'scene scope ambiguous or not multiple locations')
    I=CS.names(P,ctx);A={x['id']:x for x in P['actions']};V=X.View(P);T=P['timing']['actions'];row={r['panel']:r for r in rows};result=[];un=[];at=0;all_ids=set()
    for n,g in enumerate(groups):
        sid=f'scene-{n+1:03d}';ids=[i for i,a in A.items() if a['unit'] in g['units']];need(ids and not all_ids.intersection(ids),'duplicated/missing scene actions');all_ids.update(ids)
        refs={i for p in g['panels'] for i in row[p]['actors']+row[p]['props']}
        for i in ids:
            a=A[i];refs.update(x for x in (a['actor'],a.get('target'),a.get('recipient'),*(a.get('affects') or [])) if isinstance(x,str) and x in I)
        # Refuse an actual simultaneous dependency across locations; ordinary
        # source order is an editorial relation, never a spatial transition.
        for i in ids:
            need(all(z['to'] in ids or z['type']=='once' for z in A[i]['relations']),'cross-location simultaneous physical dependency')
        sc=dict(id=sid,location=g['location'],source_units=g['units'],roster=[dict(plan_id=i,entity=I[i]) for i in sorted(refs)])
        try:
            S,reading,pins=project_reading(P,R,q,sc);Q=PP.make(S,reading=reading,delivery_rates=(24,48,60));need(Q['status']=='COMPLETE' and not Q['unresolved'],'new natural scene not executable by local plan')
            B=Q['actions'];need(len(ids)==len(B),'local natural scheduling added/removed semantic actions');alias=dict(zip(ids,[b['id'] for b in B]));mapping=[]
            for i,b in zip(ids,B):
                a=A[i];need({k:v for k,v in a.items() if k not in ('id','beat','relations','because_of')}=={k:v for k,v in b.items() if k not in ('id','beat','relations','because_of')},'local natural action semantics changed')
                need([dict(z,to=alias[z['to']]) for z in a['relations'] if z['to'] in alias]==b['relations'] and alias.get(a.get('because_of'))==b.get('because_of'),'local action causal link changed')
                mapping.append(dict(global_action=i,local_action=b['id'],event=b.get('event'),prior_timing=T[i],local_timing=Q['timing']['actions'][b['id']]))
            opening=V.state_at(g['i'][0]);local=Q['opening']
            for who in refs&opening['people'].keys():
                need(who in local['people'] and all(opening['people'][who][k]==local['people'][who][k] for k in ('conscious','hands','held_by','expression','eyes')),'local opening actor state differs; independent continuity treatment required')
            for who in refs&opening['things'].keys():
                need(who in local['things'] and all(opening['things'][who][k]==local['things'][who][k] for k in ('held_by','condition')),'local opening prop ownership/condition differs; independent continuity treatment required')
            shots=[]
            for z in Q['shots']:
                hits=[p for p in g['panels'] if set(row[p]['units'])&set(z['units'])];need(hits,'local natural shot has no canonical panel scope')
                visible={w for p in hits for w in row[p]['actors']};need(visible<={z['focus'],*z['extra']},'local natural shot lacks source-visible actor framing')
                shots.append(dict(local_shot=z['id'],panels=hits,units=z['units'],local_frames=z['f']))
            need({p for z in shots for p in z['panels']}==set(g['panels']),'local natural schedule lost source panel')
            end=at+Q['timing']['frames'];need(at%2==end%2==0,'separate natural common-rate clock not exact')
            result.append(sealed(dict(format=LOCAL,scene=sid,location=g['location'],source_plan_sha256=P['plan_sha256'],request_sha256=q['request_sha256'],source_reading_sha256=X.sha(R),source=S,reading=reading,identity=pins,plan=Q,action_map=mapping,shots=shots,panels=g['panels'],prior_global_frames=g['i'],new_global_frames=[at,end],production_blocking=True,authority='NEW_NATURAL_SCENE_SOURCE_PROJECTION_NO_TIMING_OR_PHYSICAL_TRANSITION_APPROVAL'),'local_sha256'));at=end
        except (Refused,PP.PlanError) as ex:un.append(dict(scene=sid,reason=str(ex)[:300]))
    need(all_ids==set(A),'scene schedule omitted a global semantic action')
    edits=[]
    for a,b in zip(result,result[1:]):
        need(a['new_global_frames'][1]==b['new_global_frames'][0],'local schedule gap')
        edits.append(dict(from_scene=a['scene'],to_scene=b['scene'],at_frame=a['new_global_frames'][1],shared_identity=sorted({x['canonical_id'] for x in a['identity']}&{x['canonical_id'] for x in b['identity']}),diegetic_elapsed=None,transport=None))
    # Native worker graph contract: one independent local world per scene;
    # not executable without exact per-scene design/rig/layout and source world
    # directives. Render/voice release remains separate.
    graph=[]
    for s in result:
        prefix=s['scene'];roles=[('scene-plan',[]),('metric-layout',['scene-plan','metric-constraints','approved-rigs']),('native-stage',['scene-plan','metric-layout','approved-rigs']),('motion',['native-stage','approved-rigs']),('camera',['motion','native-stage']),('world',['motion','native-stage','camera','world-directives'])]
        graph.extend(dict(id=prefix+':'+role,scene=prefix,kind=role,needs=[prefix+':'+r for r in deps],state='DRAFT_PLAN_READY' if role=='scene-plan' else 'BLOCKED_PENDING_EXACT_REGISTERED_SCENE_INPUTS') for role,deps in roles)
    return sealed(dict(format=SCHEDULE,source_plan_sha256=P['plan_sha256'],source_reading_sha256=X.sha(R),request_sha256=q['request_sha256'],prior_frames=P['timing']['frames'],new_frames=at,native_hz=[240,1],native_range=[0,at*10],exports={str(r):at*r//24 for r in CS.RATES},scenes=result,edits=edits,graph=graph,unresolved=un,status='BLOCKED' if un else 'NEEDS REVIEW',authority='NEW_NATURAL_DURATION_PROPOSAL_NOT_EXISTING_AUDIO_OR_OWNER_TIMING_APPROVAL',production_blocking=True),'schedule_sha256')

def numerical_scene(scene,metric,skeleton_paths,width=160,height=120):
    """Use the actual existing numerical layout/stage/motion/camera engines.
    All geometry and rig files supplied independently by caller. No media.
    Caller still owes registration and world/visual approval; raw diagnostics
    do not get an independently reviewed production designation.
    """
    from motion import layout as ML,stage as ST,solve as S,camera as C,worker as W
    from grey3d.motion3_clock import MotionClock
    from pathlib import Path
    P=scene['plan'];need(scene['format']==LOCAL and scene['local_sha256']==X.sha({k:v for k,v in scene.items() if k!='local_sha256'}),'scene source plan record changed')
    raw=W.canon(P)+b'\n';rigs={k:Path(p).read_bytes() for k,p in skeleton_paths.items()}
    L=ML.generate(raw,metric,rigs);stage=ST.from_plan(P,L['layout']);bad=ST.problems(stage);need(not bad,'actual local native-stage refused: '+str(bad[:2]));m,c,why=S.solve_bundle(stage,skeleton_paths,width=width,height=height)
    need(m is not None and c is not None,'actual native scene motion/camera refused: '+str(why[:2]))
    clock=MotionClock.from_motion(m);need(clock.samples_n==P['timing']['frames']*10+1 and m['solver']['diagnostic_only'] and c['diagnostic_only'],'wrong native clock or diagnostic authority')
    return dict(format=BUNDLE,width=width,height=height,scene=scene['scene'],local_sha256=scene['local_sha256'],metric_sha256=X.sha(metric),rig_sha256={k:W.sha(v) for k,v in rigs.items()},layout=L,stage=stage,motion=m,camera=c,production_blocking=True)

def join_numerical(schedule,bundles,authored_inputs):
    """Exact edit placement, not concatenation of unrelated world roots.
    The terminal native sample remains local physics evidence, never a double
    exported frame at the next independent scene's first tick.
    """
    from motion import solve as S,camera as C
    from grey3d.motion3_clock import MotionClock
    need(schedule['status']=='NEEDS REVIEW' and schedule['production_blocking'] and schedule['schedule_sha256']==X.sha({k:v for k,v in schedule.items() if k!='schedule_sha256'}),'unresolved or stale scene schedule')
    need([b['scene'] for b in bundles]==[s['scene'] for s in schedule['scenes']],'missing, duplicated, or reordered native scene bundle')
    need(type(authored_inputs) is dict and set(authored_inputs)=={s['scene'] for s in schedule['scenes']},'exact independent authored per-scene metric/rig inputs required for replay')
    out=[];at=0
    for s,b in zip(schedule['scenes'],bundles):
        need(b['format']==BUNDLE and b['local_sha256']==s['local_sha256'] and b['production_blocking'],'stale or substituted local scene bundle')
        a=authored_inputs[s['scene']];need(type(a) is dict and set(a)=={'metric','skeleton_paths'},'exact metric and rig input roles required')
        need(X.sha(numerical_scene(s,a['metric'],a['skeleton_paths'],width=b['width'],height=b['height']))==X.sha(b),'native local numerical scene differs from exact independent input replay')
        m=b['motion'];c=b['camera'];stage=b['stage'];clock=MotionClock.from_motion(m);begin,end=s['new_global_frames'];need(begin==at and clock.samples_n==10*(end-begin)+1,'independent local native clock differs from global editorial placement')
        need(stage['source']['plan_sha256']==s['plan']['plan_sha256'] and m['parents']['stage']==S.stage_sha(stage) and c['parents']['motion_sha256']==C.sha(m),'native scene lineage mismatch')
        frames=[x['i'] for key,values in c['samples'].items() for x in values];need(len(frames)==clock.terminal_i and set(frames)==set(range(clock.terminal_i)),'local camera frame coverage missing or overlapping terminal')
        out.append(dict(scene=s['scene'],location=s['location'],native_range=[10*begin,10*end],local_terminal_sample=clock.terminal_i,exports={str(r):[begin*r//24,end*r//24] for r in CS.RATES},motion_sha256=C.sha(m),camera_sha256=C.sha(c),stage_sha256=S.stage_sha(stage),world_authority='SCENE_LOCAL_STAGE_ONLY_SEPARATE_ACTOR_STATE_AIR_AND_TRANSITION_REVIEW_REQUIRED'))
        at=end
    need(at==schedule['new_frames'],'global editorial end mismatch')
    return sealed(dict(format='chapter-native-edit-placements-1',schedule_sha256=schedule['schedule_sha256'],scenes=out,edits=schedule['edits'],global_frames=at,exports=schedule['exports'],production_blocking=True,authority='NUMERICAL_EDIT_PLACEMENT_ONLY_NO_SHARED_WORLD_PHYSICAL_TRAJECTORY_OR_RELEASE'),'placement_sha256')
