"""Typed-story scene-local sound work join. Source/native metadata only.

Offsets are editorial, not shared physical position, elapsed time, audible
continuity, acoustic material measurement or audio synthesis. Callers of the
pure helper must supply independently replayed current native scene records;
a future on-record wrapper must replay source/job/native gates before use.
"""
from fractions import Fraction
from grey3d.motion3_clock import MotionClock,exact_index
from motion import camera as CAM,worker as W
from plan import story_scene_jobs as JOBS,story_scene_join as JOIN,schema as X
from finish import sound_editorial as E,source_acoustic_coverage as AC

RULES='typed-story-scene-sound-work-1'
RATE=48000
def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(x):return W.sha(W.canon(x))
def exact(x,keys):need(type(x) is dict and set(x)==set(keys.split()),'wrong exact scene sound input fields')
def local_source(source,reading,scene,job,payload,join_shots):
    exact(payload,'scene job_sha256 stage motion camera rigs audio_intent wind')
    sid=scene['id'];need(payload['scene']==sid and payload['job_sha256']==job['job_sha256'],'foreign local source sound job')
    P=scene['plan'];st=payload['stage'];M=payload['motion'];cam=payload['camera'];intent=payload['audio_intent']
    C=MotionClock.from_motion(M);a,b=job['window']['native_range']
    need(C.hz==Fraction(240) and C.samples_n==job['local_native_samples']==b-a+1,'foreign local/native editorial sound clock')
    need(st['source']['plan_sha256']==P['plan_sha256'] and M['parents']['stage']==digest(st) and M['solver']['diagnostic_only'] is True,'foreign actual local stage/motion')
    need(cam['format']=='camera-1' and cam['parents']==dict(stage_sha256=CAM.sha(st),motion_sha256=CAM.sha(M)) and cam['samples_n']==C.samples_n and cam['hz']==M['hz'] and cam['diagnostic_only'] is True,'foreign actual local camera')
    native_shots=st['shots'];need(list(cam['samples'])==[q['id'] for q in native_shots] and all([r['i'] for r in cam['samples'][q['id']]]==list(range(*q['i'])) for q in native_shots),'local camera cut/tick coverage differs')
    need(len(join_shots)==len(native_shots),'missing exact local editorial shot')
    step=exact_index(Fraction(RATE,C.hz),'native sound sample step')
    def mapped(z):return [a*step+x for x in z]
    shot_rows=[]
    for q,p,r in zip(native_shots,P['shots'],join_shots):
        i,j=q['i'];need(q['id']==p['id']==r['local_shot'] and r['scene']==sid and r['id']==sid+':'+q['id'] and r['source_ids']==p['units'] and r['native_range']==[a+i,a+j],'foreign global/local sound shot placement')
        shot_rows.append(dict(id=r['id'],local_shot=q['id'],source_units=p['units'],local_native_range=[i,j],global_native_range=[a+i,a+j],global_samples=mapped([i*step,j*step])))
    rigs=payload['rigs'];need(type(rigs) is dict and set(rigs)==set(M['skeletons'])==set(job['actor_ids']),'incomplete or foreign scene-local rig roster')
    sk={}
    for who,raw in rigs.items():
        need(type(raw) is bytes and W.sha(raw)==M['skeletons'][who]['sha256'],'stale exact local rig bytes')
        sk[who]=W.exact_json(raw,'current scene-local skeleton')
    # Exact local source scope is projected by the existing assembly, not
    # read a second time or inherited from another scene.
    src=scene['source'];r=scene['reading'];units,events,acts,independent=E.SSE.event_map(src,P,r)
    need(independent and list(units)==job['source_units'] and set(events)==set(job['source_events']),'local sound omits independent source units/events')
    need(intent.get('format')=='audio-intent-1' and intent.get('narration') in ('wordless','spoken') and intent.get('effects') is True and isinstance(intent.get('reason'),str) and intent['reason'].strip(),'explicit local audio work intent required')
    need(len(P['places'])==1 and P['places'][0]['id']==job['location'],'foreign local source location')
    place=P['places'][0]
    context=dict(scene=sid,location=job['location'],source_place_anchor=place['prov'],
      source_surface_material_claims=[dict(surface=z['id'],material=z.get('material'),source=z['prov'],actual_material_verified=False) for z in place['surfaces']],scene_sha256=scene['scene_sha256'],job_sha256=job['job_sha256'],source_units=job['source_units'],
      local_stage_sha256=digest(st),local_motion_sha256=digest(M),local_camera_sha256=digest(cam),local_native_samples=C.samples_n,
      local_sample_scope=[0,C.terminal_i*step],global_sample_scope=mapped([0,C.terminal_i*step]),global_native_range=[a,b],shot_context=shot_rows,
      native_scope_authority='LOCAL_COORDINATES_ONLY_NOT_GLOBAL_ACOUSTIC_POSITION',global_physical_location=None,acoustic_listener_position=None,
      actual_room_response=None,actual_sound_continuity=None)
    source_events=[]
    for i,e in events.items():
        z=P['timing']['actions'][acts[i]['id']]['f'];w=[v*10*step for v in z]
        source_events.append(dict(event=i,actor=e['actor'],verb=e['verb'],target=e.get('target'),source=acts[i]['prov'],local_samples=w,global_samples=mapped(w),acoustic_onset_sample=None))
    context['source_events']=source_events
    context['source_constraints']=E.SSE.compile_obligations(src,P,r)['obligations']
    from finish import speech_performance as Speech
    context['source_speech_treatment']=Speech.treatment(P,intent)
    # A narrator-bearing scene requires exact original global/local alignment.
    # Never pretend it is wordless just to make an effects plan.
    if intent['narration']=='spoken':
        return dict(context,local_sound_plan_sha256=None,editorial_sha256=None,coverage_sha256=None,cues=[],environment_tasks=[],local_audio_intent=intent,
          holds=['EXACT_ORIGINAL_NARRATION_ALIGNMENT_AND_SOURCE_MEANING_REQUIRED_BEFORE_LOCAL_AUDIO_PLAN'],status='HOLD_NO_LOCAL_VOICE_CLOCK',production_eligible=False)
    shots=E.SH.derive(P,st,M,intent);sp=E.SP.build(M,shots,payload['wind'],sk,digest(M))
    ed=E.build_ledger(src,P,r,st,M,shots,intent,sp,digest(M),payload['wind'],sk)
    docs=dict(plan=P,stage=st,motion=M,shots=shots,sound=sp,intent=intent)
    O=E.SSE.compile_obligations(src,P,r)
    cov=AC.coverage(ed,docs,src,units,events,acts,O)['scene_sound_coverage']
    rows=[]
    for q in cov['cue_context']:
        ident=sid+':'+q['cue'];receiver=q['native_receiver'];w=q['samples']
        # Preserve local source identity even for same actor/part/contact ID
        # in separate worlds. Never offset local geometry as if it were time.
        rec=None if receiver is None else dict(scene=sid,location=job['location'],local_surface=receiver['surface'],local_object=receiver['object'],material=receiver['material'])
        fr=[]
        for f in q['fragments']:
            z=dict(shot=sid+':'+f['shot'],local_samples=f['samples'],global_samples=mapped(f['samples']),role=f['role'],planned_actor_role=f['planned_actor_role'],source_units_present=f['source_units_present'])
            if 'wind_source_fragments' in f:
                z['wind_source_fragments']=[dict(local_samples=x['samples'],global_samples=mapped(x['samples']),source_event_ids=x['source_event_ids'],status=x['status'],no_new_cue=True) for x in f['wind_source_fragments']]
            fr.append(z)
        need(all(v['shot'] in {x['id'] for x in shot_rows} for v in fr),'foreign local cue cut')
        rows.append(dict(id=ident,local_cue=q['cue'],scene=sid,location=job['location'],cause=q['cause'],source_event_ids=q['source_event_ids'],span_type=q['span_type'],
              local_requested_samples=w,global_requested_samples=mapped(w),local_scene_fragments=fr,local_receiver=rec,
              acoustic_continuity_across_scene=None,cross_scene_reuse_authorized=False,uncovered_tail_samples=q['uncovered_tail_samples'],
              holds=list(q['flags'])+['ACTUAL_INDEPENDENT_SOURCE_ASSET_LISTENING_AND_MIX_REQUIRED'],scheduled=False))
    environment=[dict(id=sid+':environment:'+e['id'],local_task='environment:'+e['id'],field=e['field'],source_record_sha256=digest(e),
                      scene=sid,location=job['location'],source=e.get('source'),actual_acoustic_emitter=None,actual_audio_scheduled=False) for e in ed['environment']]
    return dict(context,local_sound_plan_sha256=digest(sp),editorial_sha256=digest(ed),coverage_sha256=digest(cov),cues=rows,environment_tasks=environment,
        local_audio_intent=intent,holds=['ACTUAL_UNVERIFIED_LOCAL_SOURCE_ACOUSTIC_MEANING_ASSET_MATERIAL_PERSPECTIVE_AND_LISTENING'],status='LOCAL_WORDLESS_DIAGNOSTIC_SOUND_WORK_ONLY',production_eligible=False)

def derive(source,reading,assembly,roster,join,inputs):
    """Recompute exact shared source/job/join; offset only local editorial
    clocks. Native inputs must already be independently replayed by the
    calling coordinator (this helper does not grant registry authority)."""
    JOBS.verify(source,reading,assembly,roster)
    need(JOIN.compile(source,reading,assembly,roster)==join,'stale exact source scene join')
    need(type(inputs) is list and [q['scene'] for q in inputs]==[s['id'] for s in assembly['scenes']],'missing duplicated or reordered local sound scene inputs')
    out=[]
    for s,j,p in zip(assembly['scenes'],roster['scenes'],inputs):
        out.append(local_source(source,reading,s,j,p,[x for x in join['narration']['shots'] if x['scene']==s['id']]))
    need([u for s in out for u in s['source_units']]==[u['id'] for u in source['units']],'missing source sound unit coverage')
    need({x['event'] for s in out for x in s['source_events']}=={x['id'] for x in reading['events']},'missing independent source sound event')
    need(all(x['global_sample_scope'][1]==y['global_sample_scope'][0] for x,y in zip(out,out[1:])),'incomplete global source sound cut coverage')
    cues=[q for s in out for q in s['cues']];need(len({q['id'] for q in cues})==len(cues),'duplicate scene-scoped cue identity')
    cuts=[]
    for left,right,cut in zip(out,out[1:],join['cuts']):
        n=left['global_sample_scope'][1];need(cut['from_scene']==left['scene'] and cut['to_scene']==right['scene'] and cut['native_tick']*200==n,'foreign source sound cut identity')
        tails=[q['id'] for q in left['cues'] if q['uncovered_tail_samples']>0]
        cuts.append(dict(id=cut['id'],from_scene=left['scene'],to_scene=right['scene'],from_location=left['location'],to_location=right['location'],
            global_sample=n,source_join_cut_sha256=digest(cut),pending_prior_tail_cues=tails,
            prior_terminal_bed_candidates=[q['id'] for q in left['cues'] if q['span_type']=='PERSISTENT_BED' and q['global_requested_samples'][1]>=n],
            next_opening_bed_candidates=[q['id'] for q in right['cues'] if q['span_type']=='PERSISTENT_BED' and q['global_requested_samples'][0]==n],
            physical_elapsed=None,acoustic_continuity=None,global_position=None,prior_bed_reused=False,automatic_tail_truncation=False,
            authority='EDITORIAL_OFFSET_ONLY_INDEPENDENT_ACOUSTIC_TRANSITION_AND_LISTENING_REQUIRED',status='HOLD_NO_CROSS_SCENE_ACOUSTIC_BRIDGE'))
    need(len(cuts)==len(out)-1,'missing source acoustic cuts')
    need(out[0]['global_sample_scope'][0]==0 and out[-1]['global_sample_scope'][1]==assembly['clock']['plan_frames']*RATE//24,'wrong final exact source acoustic clock')
    return dict(format=RULES,source_sha256=source['sha256'],reading_sha256=X.sha(reading),assembly_sha256=assembly['assembly_sha256'],
        jobs_sha256=roster['roster_sha256'],join_sha256=join['join_sha256'],sample_rate=RATE,global_sample_scope=[0,out[-1]['global_sample_scope'][1]],scenes=out,cuts=cuts,
        global_narration=join['narration'],actual_narration_verified=False,actual_audio_verified=False,automatic_mix=False,production_eligible=False,
        authority='SOURCE_SCENE_LOCAL_SOUND_WORK_ONLY_NO_ACTUAL_AUDIO_OR_GLOBAL_WORLD')
