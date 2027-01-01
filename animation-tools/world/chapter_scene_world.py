"""Independent scene-local world/shot replay and cross-location continuity.
Never sew unrelated physical coordinates together. A chapter edit changes the
world; source identity is preserved but elapsed time, transit and any state
change require exact evidence. No media or production approval is emitted.
"""
import copy,re
from fractions import Fraction
from plan import schema as X,continuity_obligations as CO,chapter_scene_native as CN
from world import continuity_directives as CD,plan_world as PW,actor_state as ACT,visibility_worker as VIS
from motion import solve as S,camera as C,worker as W
from grey3d.motion3_clock import MotionClock
FORMAT='chapter-scene-world-1';EPISODE='chapter-episode-world-1';AUTHOR='chapter-scene-transition-authoring-1'
class Refused(ValueError):pass
def need(x,msg):
    if not x:raise Refused(msg)
def canon(d):return W.canon(d)+b'\n'
def seal(d,key):return dict(d,**{key:X.sha(d)})
def pins(scene,b):
    P=scene['plan'];Ss=b['stage'];M=b['motion'];Cam=b['camera'];L=CO.derive(P);raw=[PW.canon(x) for x in (P,Ss,M,L)]
    return raw,{k:PW.raw_sha(x) for k,x in zip(('plan','stage','motion','ledger'),raw)}
def compile_scene(scene,bundle,author,rig_bytes,*,audio_intent=None,alignment=None):
    need(scene['format']==CN.LOCAL and scene['local_sha256']==X.sha({k:v for k,v in scene.items() if k!='local_sha256'}),'stale scene-local source plan')
    need(bundle['format']==CN.BUNDLE and bundle['scene']==scene['scene'] and bundle['local_sha256']==scene['local_sha256'] and bundle['production_blocking'],'foreign scene-native bundle')
    P=scene['plan'];Ss=bundle['stage'];M=bundle['motion'];Cam=bundle['camera'];clock=MotionClock.from_motion(M)
    need(P['plan_sha256']==Ss['source']['plan_sha256'] and M['parents']['stage']==S.stage_sha(Ss) and Cam['parents']['motion_sha256']==C.sha(M),'native scene lineage mismatch')
    need(clock.terminal_i==10*P['timing']['frames'] and scene['new_global_frames'][1]-scene['new_global_frames'][0]==P['timing']['frames'],'scene local/global clock mismatch')
    # Independent world authoring. Do not construct neutral air, actor gaze,
    # breathing, or material inventory from the absence of a source event.
    raw,base=pins(scene,bundle);auth=PW.canon(author);base['author']=PW.raw_sha(auth)
    w=CD.compile(*raw,auth,base,diagnostic=True);need(w['production_blocking'] and not w['production_eligible'],'world diagnostic authority enlarged')
    visibility=VIS.derive(M,Cam,rig_bytes);world=w['world'];states=world.get('actor_state_plan');observed=None;findings=[]
    if states is not None:
        observed=ACT.compile_state(M,states,visibility);findings=ACT.check(M,states,observed,visibility=visibility)
        # Keep all existing world checks; measured native visibility never
        # replaces the actor's existence or independently measured motion.
    shots=[];origin=scene['new_global_frames'][0]*10
    smap={s['local_shot']:s for s in scene['shots']};need(set(smap)=={s['id'] for s in P['shots']},'scene source shot scope differs')
    need(len(P['shots'])==len(Ss['shots'])==len(Cam['shots']),'scene camera shot roster differs')
    for plan_shot,st,cam in zip(P['shots'],Ss['shots'],Cam['shots']):
        need(plan_shot['id']==st['id']==cam['id'] and st['i']==cam['i']==[10*i for i in plan_shot['f']],'scene camera/plan shot clock mismatch')
        units=smap[plan_shot['id']]['units'];need(units==plan_shot['units'],'source shot unit scope differs')
        shots.append(dict(scene=scene['scene'],local_shot=plan_shot['id'],source_units=units,panels=smap[plan_shot['id']]['panels'],local_native_range=st['i'],episode_native_range=[origin+x for x in st['i']],exports={str(r):[(origin+x)//clock.export_step(r) for x in st['i']] for r in (24,48,60)},authority='ACTUAL_NUMERICAL_CAMERA_SHOT_SCOPE_NOT_PIXEL_PROOF'))
    sound=None;holds=[]
    if audio_intent is not None:
        from finish import shot_plan as SH
        try:sound=SH.derive(P,Ss,M,audio_intent,aligned=alignment)
        except (ValueError,TypeError,KeyError) as ex:holds.append(dict(lane='narration',why='actual source audio/shot contract unresolved: '+str(ex)[:200]))
    else:holds.append(dict(lane='narration',why='no independently authored scene audio intent and exact aligned narrated speech'))
    if not isinstance(world.get('air_roster'),dict) or not isinstance(world.get('air_spec'),dict):holds.append(dict(lane='air',why='approved independent hair/cloth/particle/material roster not established'))
    # Even a diagnostic fixture's air numerical solution does not authorize
    # actual depicted assets. Always retain the exact material review debt.
    holds.append(dict(lane='air_review',why='independent native material and actual rendered source fidelity still required'))
    if states is None or observed is None:holds.append(dict(lane='actor',why='actual source world actor state or camera-linked visibility unavailable'))
    for r in w['holds']+world['unresolved']:holds.append(dict(lane='world',detail=r))
    for lane,fs in [('actor',findings),('actor',world['tracks'].get('actor_findings',[])),('air',world['tracks'].get('air_findings',[]))]:
        for f in fs:
            if f['verdict']=='FAIL':
                record=dict(lane=lane,detail=f)
                if record not in holds:holds.append(record)
    return seal(dict(format=FORMAT,scene=scene['scene'],location=scene['location'],local_sha256=scene['local_sha256'],bundle_sha256=X.sha(bundle),native_lineage=dict(stage_sha256=S.stage_sha(Ss),motion_sha256=C.sha(M),camera_sha256=C.sha(Cam)),author_sha256=base['author'],rig_sha256=sorted(rig_bytes),clock=dict(native_hz=[240,1],samples_n=clock.samples_n,episode_range=[origin,origin+clock.terminal_i]),world=w,actor_with_visibility=observed,actor_visibility_findings=findings,visibility=visibility,shots=shots,sound_shot_plan=sound,holds=holds,status='BLOCKED' if w['status']=='BLOCKED' or any(f['verdict']=='FAIL' for f in findings) else 'NEEDS REVIEW',production_blocking=True,authority='SEPARATE_SCENE_PHYSICS_AND_VISIBILITY_ONLY_NO_SHARED_WORLD_OR_APPROVED_ART'),'world_sha256')

def _state(scene,world,terminal):
    out={};lookup={x['entity']:x['canonical_id'] for x in scene['identity']};track=world['actor_with_visibility'];P=scene['plan'];V=X.View(P);semantic=V.state_at(V.N if terminal else 0)
    if track is None:return None
    for r in track['tracks']:
        x=r['samples'][-1 if terminal else 0];st=x['state'] or {};ss=semantic['people'][r['id']];source_state=dict(conscious=ss['conscious'],expression=ss['expression'],eyes=ss['eyes'],balance=ss['balance'],hands={k:lookup.get(v) for k,v in ss['hands'].items()},held_by={lookup[k]:v for k,v in ss['held_by'].items() if k in lookup});out[lookup[r['id']]]=dict(kind='character',present=x['present'],condition=st.get('condition'),breathing=st.get('breathing'),posture=st.get('posture'),source_semantic_state=source_state,source_local_actor=r['id'])
    for r in track['props']:
        x=r['samples'][-1 if terminal else 0];st=x['state'];attach=st.get('attachment');out[lookup[r['id']]]=dict(kind='prop',owner=lookup.get(st.get('owner')),mode=st.get('mode'),source_semantic_condition=semantic['things'][r['id']]['condition'],attachment=dict(actor=lookup.get(attach.get('actor')),joint=attach.get('joint')) if attach else None,source_local_prop=r['id'])
    # Root/metric coordinates, local attention points, offsets and velocities
    # do not have cross-world meaning and are deliberately not copied.
    return out
DURATION=re.compile(r'(?i)^\s*(\d+)\s+(second|minute|hour|day)s?\s+later[.!]?\s*$')
def elapsed(source,e):
    need(type(e) is dict and set(e)=={'unit','span','quote','seconds'},'exact elapsed evidence fields required');u=source.get(e['unit']);need(u is not None and type(e['span']) is list and len(e['span'])==2 and all(type(x) is int for x in e['span']),'elapsed source span missing')
    a,b=e['span'];need(0<=a<b<=len(u['text']) and u['text'][a:b]==e['quote'] and u['text'].strip()==e['quote'].strip(),'elapsed quote differs from exact standalone source cue')
    m=DURATION.fullmatch(e['quote']);need(m is not None and int(m[1])>0,'unsupported or ambiguous source elapsed-time phrase')
    value=int(m[1])*{'second':1,'minute':60,'hour':3600,'day':86400}[m[2].lower()];need(e['seconds']==[value,1],'elapsed authoring disagrees with literal source time')
    return dict(**e,authority='EXACT_LITERAL_SOURCE_ELAPSED_CUE_NOT_DIEGETIC_CLOCK_APPROVAL')

def episode(schedule,placement,worlds,*,transitions=None):
    need(schedule['format']==CN.SCHEDULE and schedule['schedule_sha256']==X.sha({k:v for k,v in schedule.items() if k!='schedule_sha256'}) and schedule['status']=='NEEDS REVIEW','stale or unresolved scene schedule')
    need(placement['schedule_sha256']==schedule['schedule_sha256'] and placement['placement_sha256']==X.sha({k:v for k,v in placement.items() if k!='placement_sha256'}) and placement['production_blocking'],'stale or foreign native edit placement')
    scenes=schedule['scenes'];need([w['scene'] for w in worlds]==[s['scene'] for s in scenes]==[p['scene'] for p in placement['scenes']],'scene world roster missing, duplicated, or reordered')
    need(len(worlds)==len(scenes) and all(w['format']==FORMAT and w['world_sha256']==X.sha({k:v for k,v in w.items() if k!='world_sha256'}) and w['local_sha256']==s['local_sha256'] and w['clock']['episode_range']==p['native_range'] and all(w['native_lineage'][k]==p[k] for k in ('stage_sha256','motion_sha256','camera_sha256')) and w['production_blocking'] for s,p,w in zip(scenes,placement['scenes'],worlds)),'world record stale or wrong edit scope')
    if transitions is not None:
        need(set(transitions)=={'format','schedule_sha256','placement_sha256','world_sha256','edits'} and transitions['format']==AUTHOR and transitions['schedule_sha256']==schedule['schedule_sha256'] and transitions['placement_sha256']==placement['placement_sha256'] and transitions['world_sha256']==[w['world_sha256'] for w in worlds],'transition author changed current world/edit scope')
        need(type(transitions['edits']) is list and len(transitions['edits'])==len(schedule['edits']),'transition authoring incomplete')
    links=[]
    for i,(a,b) in enumerate(zip(scenes,scenes[1:])):
        w,v=worlds[i:i+2];ed=schedule['edits'][i];need(ed['from_scene']==a['scene'] and ed['to_scene']==b['scene'] and ed['at_frame']==a['new_global_frames'][1]==b['new_global_frames'][0],'episode cross-scene edit differs')
        u,z=_state(a,w,True),_state(b,v,False);u=u or {};z=z or {};shared=set(ed['shared_identity']);changes=[];states=[]
        for ent in sorted(set(u)|set(z)|shared):
            bef=u.get(ent);aft=z.get(ent);identity=ent in shared;delta=[]
            if bef and aft:
                delta=[k for k in bef.keys()|aft.keys() if k not in ('source_local_actor','source_local_prop') and bef.get(k)!=aft.get(k)]
            if delta:changes.append(dict(entity=ent,fields=sorted(delta)))
            states.append(dict(entity=ent,before=bef,after=aft,shared_identity=identity,review='SOURCE_AND_NATIVE_LOCAL_STATE_ONLY' if bef and aft else 'OFF_SCENE_LOCATION_OR_STATE_UNKNOWN'))
        local_hold=[];evidence=None;travel=[]
        if transitions is not None:
            t=transitions['edits'][i];need(set(t)=={'from_scene','to_scene','elapsed','transport'} and (t['from_scene'],t['to_scene'])==(a['scene'],b['scene']),'transition author moved scene boundary')
            source={r['id']:r for r in b['source']['units']}
            if t['elapsed'] is not None:evidence=elapsed(source,t['elapsed'])
            need(type(t['transport']) is list,'transport evidence must be explicit list')
            seen=set();by={x['entity']:x['canonical_id'] for x in b['identity']}
            for r in t['transport']:
                need(set(r)=={'entity','event','unit','span','quote','destination'} and r['entity'] in shared and r['entity'] not in seen,'foreign or duplicated transport evidence');seen.add(r['entity'])
                e=next((x for x in b['reading']['events'] if x['id']==r['event']),None)
                need(e and e['unit']==r['unit'] and e['prov']['span']==r['span'] and e['prov']['quote']==r['quote'] and e.get('arrives') is True and e['verb'] in ('walk','run','enter') and by.get(e['actor'])==r['entity'] and by.get(e.get('target'))==r['destination']==b['location'],'transport not exact source event arrival at destination')
                travel.append(dict(**r,authority='SOURCE_ASSERTED_ARRIVAL_ONLY_NO_PHYSICAL_PATH'))
        if evidence is None:local_hold.append('DIEGETIC_ELAPSED_TIME_UNRESOLVED')
        if shared-{t['entity'] for t in travel}:local_hold.append('SHARED_ENTITY_TRANSPORT_OR_LOCATION_CONTINUITY_UNRESOLVED')
        if travel:local_hold.append('SOURCE_ASSERTED_ARRIVAL_STILL_REQUIRES_UNSHOWN_TRANSIT_AND_TIMING_REVIEW')
        if changes:local_hold.append('CROSS_SCENE_ACTOR_PROP_STATE_CHANGES_REQUIRE_SOURCE_CAUSAL_REVIEW')
        if any(x['before'] is None or x['after'] is None for x in states):local_hold.append('OFF_SCENE_ACTOR_PROP_STATE_UNKNOWN_NO_IMPLICIT_DISAPPEARANCE')
        local_hold.append('INDEPENDENT_REVIEW_OF_TRANSITION_SOURCE_AND_VISUAL_CONTINUITY_REQUIRED')
        links.append(dict(**ed,state_comparison=states,changed_state=changes,elapsed_source=evidence,transport_source=travel,holds=local_hold,authority='EDITORIAL_CUT_NO_SHARED_PHYSICAL_COORDINATES'))
    shots=[x for w in worlds for x in w['shots']];cursor=0
    for x in shots:a,b=x['episode_native_range'];need(a==cursor<b,'global shot gap or overlap');cursor=b
    need(cursor==10*schedule['new_frames'],'global source shot coverage incomplete')
    return seal(dict(format=EPISODE,schedule_sha256=schedule['schedule_sha256'],placement_sha256=placement['placement_sha256'],world_sha256=[w['world_sha256'] for w in worlds],global_native_range=[0,cursor],shots=shots,transitions=links,world_holds=[dict(scene=w['scene'],holds=w['holds']) for w in worlds],narration_status='EXACT_GLOBAL_SPOKEN_WORD_AND_SOURCE_TIMING_REVIEW_REQUIRED',production_blocking=True,status='BLOCKED' if any(w['status']=='BLOCKED' for w in worlds) else 'NEEDS REVIEW',authority='LOCAL_WORLD_REPLAY_AND_GLOBAL_EDITORIAL_SCOPE_ONLY'),'episode_world_sha256')
