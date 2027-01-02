"""Whole-source AV mux admission and future exact private codec interface.

Never aliases local film/ordinary renderer records or treats source-only
visual assembly as actual video. Actual mixed output remains distinct and
requires an enrolled runtime, current signed owner scope, and independent
aggregate cross-cut review, exact RGB/PTS/PCM readback, then separate final
whole-film semantic/playback approval. No media is executed by import/tests.
"""
from pathlib import Path
from fractions import Fraction
from collections import Counter
from types import MappingProxyType
import platform,tempfile,time,shutil,os
from manifest import Manifest
from finish import scene_global_audio_production as A,scene_global_audio_mix as AM,production_cels as PC,production_cel_worker as CW
from narration import global_narrator_production as G,source_review as SR
from studio import media_authority as MA,role_output as RO
from motion import scene_runtime as RT,worker as W
from world import precipitation_coordinator as TREE
WORKER='film/scene_global_mux.py';VERSION='scene-global-mux-module-2'
ADMISSION='approved-scene-global-mux-admission';OUTPUT='approved-scene-global-mux-output';DECODED='approved-scene-global-mux-decoded';MODES=(ADMISSION,OUTPUT,DECODED)
V_ADMISSION='approved-scene-global-visual-admission';V_MASTER='approved-scene-global-visual-master';V_CLIP='scene-global-visual-clip';V_REVIEW='approved-scene-global-visual-review';STATE='approved-scene-global-state-admission'
CHAPTER_STATE='approved-chapter-global-state-admission'
CHAPTER_KEYS=('origin','normalized','chapter_record','metric_work','chapter_scope_sha256','canonical_panels','credit_only_panels')
PROFILE='MOV_COPY_VERIFIED_RGB_H264_PCM16_48K_STEREO'
QUALIFIED=MappingProxyType({})
need=PC.need
BASE={'visual_admission':V_ADMISSION,'visual_master':V_MASTER,'visual_clip':V_CLIP,'visual_review':V_REVIEW,'state_admission':STATE,'audio_admission':A.KIND,'audio_master':AM.MASTER,'audio_pcm':AM.PCM}
def rules(mode):
    need(mode in MODES,'unknown whole-source mux mode');return mode+'-2'
def declaration(mode,i,rate):
    need(mode in MODES and PC.AD.ident(i) and type(rate) is int and rate in (24,48,60),'invalid exact whole-source mux mode/rate identity')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+('-'+str(rate))+('.mov' if mode==OUTPUT else '.json')),fps=rate)
def roles(mode,kinds):
    kinds=list(kinds);C=Counter(BASE.values())
    if CHAPTER_STATE in kinds:C[STATE]-=1;C[CHAPTER_STATE]+=1
    if mode in (OUTPUT,DECODED):C[ADMISSION]=1
    if mode==DECODED:C[OUTPUT]=1
    return mode in MODES and Counter(kinds)==C
def dsha(x):return W.sha(W.canon(x))
def expected_pixels(v,rate):
    if v.get('origin')=='canonical-chapter-panels':
        from film import scene_global_visual_admission as V
        V.verify_chapter_frames(v,rate)
    k=str(rate);step=240//rate;end=v['global_native_range'][1];need(type(end) is int and end>0 and end%step==0,'nonintegral canonical global visual export')
    out=[];at=0
    for s in v['scenes']:
        lo,hi=s['global_native_range'];r=s['rates'][k];count=(hi-lo)//step
        need(lo==at*step and hi>lo and lo%step==hi%step==0 and r['source_frames']==[0,count] and r['destination_frames']==[at,at+count] and r['frame_count']==count and r['native_step']==step and r['global_native_range']==[lo,hi] and len(r['ordered_bgr_sha256'])==count and all(W.ishex(p) for p in r['ordered_bgr_sha256']) and r['frame_roster_sha256']==dsha(r['ordered_bgr_sha256']),'foreign missing/reordered global visual frame scope')
        out.extend(r['ordered_bgr_sha256']);at+=count
    need(at*step==end and at==v['rates'][k]['frames'] and v['rates'][k]['native_step']==step and v['rates'][k]['fps']==[rate,1] and Fraction(*v['rates'][k]['duration'])==Fraction(at,rate) and W.ishex(v['rates'][k]['ordered_frame_roster_sha256']),'incomplete exact source global visual frame scope')
    return out
def state_review_scope(state,source_review):
    # SGSA v2 keeps its original immutable transition work and HOLD rows even
    # after a separately signed documentary recurrence review. It never
    # measures transport or physical elapsed. The caller must independently
    # replay the current SGSA gate and supply its exact verified evidence.
    from world import scene_global_state_admission as GS,source_recurrence_review as RR
    need(state['format']==GS.RULES,'foreign obsolete state-admission rule version')
    w=state['transition_work'];need(type(w) is dict and w['format']==RR.WORK and all(w[k]==state[k] for k in ('source','reading','source_event','assembly_sha256')) and w['actual_global_transport_verified'] is False and w['actual_diegetic_elapsed_verified'] is False and w['production_release'] is False,'foreign source recurrence work scope')
    expected=state['source_identity_transitions']+state['recurring_location_transitions'];debts=[dict(scene=r['scene'],debt=x) for r in state['scenes'] for x in r['local_review_debts']]
    need(w['local_debts']==debts and [r['transition'] for r in w['rows']]==expected and state['holds']==debts+[dict(transition=x) for x in expected],'omitted or changed exact state transition/debt roster')
    PC.wait(not debts and all(not r['hold_reasons'] for r in w['rows']),'unresolved local physical/world or recurring source state transition proof; no mux')
    if not expected:
        need(state['status']=='CURRENT_LOCAL_PHYSICAL_AND_GLOBAL_EDITORIAL_SCOPE_ONLY' and source_review is None,'foreign unnecessary source recurrence review or raw status')
        return None
    need(state['status']=='HOLD_EXACT_LOCAL_PHYSICAL_OR_SOURCE_TRANSITION_PROOF' and all(r['role']=='entity' and r['source_elapsed'] is not None and r['source_state_change_cause'] is None and r['actual_boundary_elapsed'] is None and r['actual_transport'] is None and r['coverage']=='SOURCE_EDITORIAL_IDENTITY_ONLY' for r in w['rows']),'unsupported physical recurrence or transport')
    PC.wait(type(source_review) is dict and set(source_review)=={'event','by','key_id','evidence_sha256'} and all(type(source_review[k]) is str and source_review[k] for k in ('event','by','key_id')) and W.ishex(source_review['evidence_sha256']),'current independently signed source recurrence review absent')
    return dict(source_review=source_review,work_sha256=dsha(w),authority='INDEPENDENT_REVIEWED_SOURCE_ELAPSED_HARD_CUT_IDENTITY_ONLY_NO_PHYSICAL_TRANSFER')

def chapter_state_review_scope(state,source_review=None):
    from world import chapter_global_state_admission as CS
    need(state['format']==CS.RULES and state['origin']=='canonical-chapter-panels' and state['authority']=='EXACT_CURRENT_CHAPTER_LOCAL_NUMERICAL_AND_EDITORIAL_SOURCE_STATE_ONLY','foreign exact chapter state scope')
    PC.wait(state['source_panel_coverage_verified'] is True and not state['holds'] and not state['source_identity_transitions'] and not state['recurring_location_transitions'] and all(not r['local_review_debts'] for r in state['scenes']),'unresolved chapter local physical or recurring source debt; no mux')
    need(state['status']=='CURRENT_LOCAL_PHYSICAL_AND_CHAPTER_EDITORIAL_SCOPE_ONLY' and source_review is None and state['physical_verified'] is False and state['visual_verified'] is False,'foreign chapter state standing or invented transfer')
    return None

def chapter_join(rate, refs, visual, audio):
    """Verify the pinned source records and each scene's exact common interval."""
    from studio import chapter_global_source_scope as CG
    need(type(rate) is int and rate in (24, 48, 60), 'unsupported chapter delivery rate')
    G.pin_shape(refs['visual_admission'], V_ADMISSION)
    CG.docpin(visual, refs['visual_admission'], V_ADMISSION)
    AM.chapter_admission(audio, refs['audio_admission'])
    need(visual.get('origin') == 'canonical-chapter-panels' and
         visual['global_samples'] == audio['global_samples'] and
         visual['global_native_range'] == audio['global_native_range'] and
         [s['scene'] for s in visual['scenes']] == [s['scene'] for s in audio['scenes']],
         'missing or reordered chapter picture and sound scenes')
    for scene, track in zip(visual['scenes'], audio['scenes']):
        frames = scene['rates'][str(rate)]['destination_frames']
        need(scene['global_native_range'] == track['global_native_range'] and
             scene['global_samples'] == track['global_samples'] == [n * (48000 // rate) for n in frames],
             'chapter picture and sound disagree at an exact scene boundary')

def scope(rate,refs,v,vm,vr,state,a,am,source_review=None):
    """Pure current metadata cross-contract; no media access/approval."""
    need(type(rate) is int and rate in (24,48,60) and set(refs)==set(BASE),'wrong exact whole-source selected visual/audio roles')
    chapter=refs['state_admission']['kind']==CHAPTER_STATE
    need(all('visual_profile' not in x for x in (v,vm,vr))
         or (not chapter and all(x.get('visual_profile')=='ordinary-prop' for x in (v,vm,vr))),
         'mixed whole-source visual profiles')
    for k,t in BASE.items():G.pin_shape(refs[k],CHAPTER_STATE if chapter and k=='state_admission' else t)
    need(len({p['id'] for p in refs.values()})==len(refs),'aliased whole-source visual/audio roles')
    from film import scene_global_visual_admission as V
    from plan import scene_metric_work as MW
    from studio import chapter_global_source_scope as CG
    chapter_keys=set(CHAPTER_KEYS)
    if chapter:
        chapter_join(rate,refs,v,a)
        need(all(d.get('origin')=='canonical-chapter-panels' and all(d[k]==v[k] for k in CHAPTER_KEYS) for d in (vm,vr,a,am)) and v['origin']=='canonical-chapter-panels' and v['source_work']['kind']==CG.KIND and a['source_work']==am['source_work']==v['source_work'] and v['assembly_sha256']==v['join_sha256']==v['chapter_scope_sha256']==a['assembly_sha256']==am['assembly_sha256'],'foreign chapter visual/audio source cohort')
    else:
        need(not any(chapter_keys&set(d) for d in (v,vm,vr,a,am)) and not ((chapter_keys-{'metric_work'})&set(state)) and v['source_work']['kind']==MW.KIND and v['source']['kind']=='story-source' and v['reading']['kind']=='story-reading','foreign chapter/typed origin mix; no chapter mux admission')
    need(v['format']==V.RULES and v['authority']=='EXACT_CURRENT_LOCAL_VISUAL_SOURCE_ASSEMBLY_ADMISSION_ONLY' and v['actual_video_written'] is False and v['whole_video_decoded'] is False and v['whole_visual_reviewed'] is False and v['audio_verified'] is False and v['production_release'] is False,'foreign visual admission or falsely relabelled source-only visual')
    need(a['format']==A.RULES and a['authority']=='CURRENT_APPROVED_WHOLE_SOURCE_EXACT_LOCAL_EFFECTS_AND_ORIGINAL_NARRATOR_ADMISSION_ONLY' and a['actual_mix_verified'] is False and a['actual_listening_verified'] is False and a['production_release'] is False,'foreign audio admission or previously draft source work')
    common=('source','reading','source_event','join_sha256','global_native_range','global_samples')
    need(all(v[k]==a[k] for k in common),'visual and audio belong to different approved original source/reader/scene/clock')
    if chapter:
        need(state['source_work']==v['source_work'] and state['chapter_metric_work']==v['metric_work'] and all(state[k]==v[k] for k in ('source','normalized','reading','chapter_record','source_event','join_sha256','canonical_panels','global_native_range')) and state['production_release'] is False and state['global_physical_world'] is None and state['actual_global_transport_verified'] is False and state['actual_diegetic_elapsed_verified'] is False,'foreign exact current chapter state cohort')
        reviewed_state=chapter_state_review_scope(state,source_review)
    else:
        need(state['format']==STATE+'-2' and state['metric_work']==v['source_work'] and all(state[k]==v[k] for k in ('source','reading','source_event','assembly_sha256','global_native_range')) and state['production_release'] is False and state['global_physical_world'] is None and state['actual_global_transport_verified'] is False and state['actual_diegetic_elapsed_verified'] is False,'foreign exact independently checked source-global physical/world admission')
        reviewed_state=state_review_scope(state,source_review)


    if chapter:
        voice=a['original_narrator']
        if voice is not None:
            bind=v.get('narration_clock_binding');PC.wait(v.get('original_narrator_clock_verified') is True and type(bind) is dict,'actual adopted independently reviewed original chapter narrator clock required')
            need(v['narration_timing']==bind['pin']==voice['original_narrator'] and bind['global_native_range']==v['global_native_range'] and bind['global_pcm_samples']==v['global_samples'] and bind['original_pcm']['pcm_sha256']==voice['pcm_sha256'] and bind['original_pcm']['raw_sha256']==voice['source_audio']['sha256'] and voice['source_samples']==voice['destination_samples']==v['global_samples'] and voice['once'] is True and voice['retime'] is False,'foreign chapter adopted narrator clock/PCM')
        else:need('narration_timing' not in v and not v.get('original_narrator_clock_verified',False),'wordless global audio cannot alias measured chapter source')
    n=a['global_native_range'][1];N=a['global_samples'][1];size=v['canvas']
    need(a['global_native_range']==[0,n] and a['global_samples']==[0,N]==[0,n*200] and type(n) is int and type(N) is int and 0<N<=512*1024*1024//4 and a['sample_rate']==48000 and a['channels']==2 and a['rates']==[24,48,60] and type(size) is list and len(size)==2 and all(type(x) is int and 16<=x<=3840 for x in size) and size[0]*9==size[1]*16,'unsupported whole-source native video/audio exact clock/canvas')
    need(type(v['scenes']) is type(a['scenes']) is list and len(v['scenes'])==len(a['scenes'])==len(state['scenes'])>=1,'missing complete canonical visual and audio scene roster')
    scenes=[];cursor=0
    for vs,as_,st in zip(v['scenes'],a['scenes'],state['scenes']):
        names=('scene','location','source_units','source_events','global_native_range','global_samples')
        need(all(vs[k]==as_[k] for k in names) and vs['roles']['plan']==as_['ordinary_plan'] and vs['roles']['motion']==as_['native_motion'],'foreign same-duration local plan, motion or source scene identity')
        if chapter:
            need(st['canonical_location']==vs['location'] and all(st[k]==vs[k] for k in ('scene','source_units','source_events','source_panels')) and vs['source_panels']==as_['source_panels'] and st['global_editorial_i']==vs['global_native_range'] and all(st['roles'][k]==vs['roles'][k] for k in ('plan','motion','camera')) and not st['local_review_debts'] and st['production_release'] is False and st['actual_physical_transfer_verified'] is False,'foreign exact chapter source-local state proof')
        else:
            need(all(st[k]==vs[k] for k in ('scene','location','source_units','source_events')) and st['global_editorial_i']==vs['global_native_range'] and all(st['roles'][k]==vs['roles'][k] for k in ('plan','motion','camera')) and st['local_review_debts']==[] and st['production_release'] is False and st['global_physical_world'] is None and st['global_transport_verified'] is False,'foreign exact source-local physical/state join or unresolved local debt')
        lo,hi=vs['global_native_range'];need(lo==cursor<hi<=n and vs['global_samples']==[lo*200,hi*200],'exact editorial source scene timeline gap or overlap');cursor=hi
        scenes.append({k:vs[k] for k in names}|({'source_panels':vs['source_panels']} if chapter else {})|dict(ordinary_plan=vs['roles']['plan'],native_motion=vs['roles']['motion'],visual=vs['roles']['rendered'],state_join=st['join'],local_effects_master=as_['local_effects_master'],source_frames=vs['rates'][str(rate)]['source_frames'],destination_frames=vs['rates'][str(rate)]['destination_frames']))
    need(cursor==n and len({s['scene'] for s in scenes})==len(scenes),'canonical visual/audio source scenes incomplete')
    pix=expected_pixels(v,rate);count=len(pix);seconds=Fraction(count,rate);need(seconds==Fraction(N,48000)==Fraction(n,240),'global AV exact duration mismatch')
    # Distinct actual visual master proof, not visual admission or raw file alone.
    need(vm['format']==V_MASTER+'-1' and vm['authority']=='CURRENT_INDEPENDENT_DECODED_VISUAL_MASTER_INPUT_ONLY' and vm['admission']==refs['visual_admission'] and vm['clip']==refs['visual_clip'] and all(vm[k]==v[k] for k in common) and vm['rate']==[rate,1] and vm['size']==size and vm['frames_n']==count and vm['frames_sha256']==v['rates'][str(rate)]['ordered_frame_roster_sha256'] and vm['source_work']==v['source_work'] and vm['assembly_sha256']==v['assembly_sha256'] and vm['source_scope_sha256']==a['source_scope_sha256'] and vm['actual_video_decoded'] is True and vm['cut_review']==v['cut_review'] and vm['visual_reviewed'] is False and vm['audio_verified'] is False and vm['production_release'] is False,'missing exact distinct independently decoded global visual master scope')
    # The independently decoded visual record must bind the actual selected clip
    # and expected ordered pixels, not just output count/duration.
    meas=vm['measurement'];need(meas['clip_identity']['sha256']==refs['visual_clip']['sha256'] and type(meas['clip_identity']['bytes']) is int and meas['clip_identity']['bytes']>0 and meas['ordered_decoded_bgr_sha256']==dsha(pix) and meas['pts_roster_sha256']==dsha([[i*24000//rate,24000//rate] for i in range(count)]) and meas['streams']==1 and meas['pixel_format']=='decoded-bgr24' and meas['time_base']==[1,24000] and W.ishex(meas['codec_tools_sha256']),'actual global visual master pixel/clip identity differs')
    units=sum((s['rates'][str(rate)]['frame_count']+2*rate-1)//(2*rate) for s in v['scenes'])+len(v['cut_review'])+(len(V.chapter_semantic_roster(v,rate)) if chapter else 0)
    need(vr['format']==V_REVIEW+'-1' and vr['authority']=='CURRENT_INDEPENDENT_SOURCE_GLOBAL_VISUAL_REVIEW_ONLY' and vr['admission']==refs['visual_admission'] and vr['clip']==refs['visual_clip'] and vr['visual_master']==refs['visual_master'] and all(vr[k]==v[k] for k in common+('source_work',)) and vr['size']==size and vr['cut_review_sha256']==dsha(v['cut_review']) and vr['source_scope_sha256']==a['source_scope_sha256'] and vr['rate']==[rate,1] and vr['frames_n']==count and vr['frames_sha256']==vm['frames_sha256'] and type(vr['reviewed_units']) is int and vr['reviewed_units']==units and all(W.ishex(vr[k]) for k in ('request_sha256','review_sha256','unit_roster_sha256')) and all(type(vr[k]) is str and vr[k] for k in ('review_event','reviewer','reviewer_key_id')) and vr['actual_global_visual_reviewed'] is True and vr['audio_verified'] is False and vr['production_release'] is False,'missing exact independently signed global visual continuity review')
    need(am['format']==AM.rules(AM.MASTER) and am['authority']=='CURRENT_APPROVED_GLOBAL_SCENE_PCM_AND_INDEPENDENT_LISTENING_ONLY_NO_MUX_OR_RELEASE' and am['admission']==refs['audio_admission'] and am['pcm']==refs['audio_pcm'] and all(am[k]==a[k] for k in common) and am['source_scope_sha256']==a['source_scope_sha256'] and am['sample_rate']==48000 and am['channels']==2 and am['rates']==[24,48,60] and am['actual_mix_verified'] is True and am['production_release'] is False and am['original_narrator']==a['original_narrator'],'missing exact distinct independently listened global audio master scope')
    want=[dict(scene=x['scene'],global_native_range=x['global_native_range'],global_samples=x['global_samples'],effects_master=x['local_effects_master']) for x in a['scenes']]
    need(am['scene_clocks']==want,'global approved audio master local scene authority differs')
    p=am['pcm_measurement'];need(p['raw_sha256']==refs['audio_pcm']['sha256'] and W.ishex(p['pcm_sha256']) and p['rate']==48000 and p['width']==2 and p['channels']==2 and p['samples_per_channel']==N and Fraction(*p['duration'])==seconds,'actual global PCM master bytes/sample clock differs')
    for x in ('transition_review','independent_listening'):
        y=am[x];need(type(y) is dict and set(y)=={'event','by','key_id','evidence_sha256'} and all(type(y[k]) is str and y[k] for k in ('event','by','key_id')) and W.ishex(y['evidence_sha256']),'actual independently signed audio transition/listening proof missing')
    cuts=[];visual_cuts=[x for x in v['cut_review'] if x['kind']=='source-cut'];need(len(visual_cuts)==len(a['cuts'])==len(state['editorial_cuts'])==len(scenes)-1,'missing aggregate actual source-cut obligations')
    for x,y,stc in zip(visual_cuts,a['cuts'],state['editorial_cuts']):
        z=x['source'];need(z['id']==y['cut'] and z['from_scene']==y['from_scene'] and z['to_scene']==y['to_scene'] and z['native_tick']*200==y['global_sample'] and dsha(z)==y['source_cut_sha256'] and x['actual_cross_cut_reviewed'] is False and y['method']=='NO_IMPLICIT_CARRY_EXACT_HARD_BOUNDARY_ONLY','foreign exact source crossing/transition identity')
        if chapter:
            raw=stc['source_cut'];canonical=dict(raw,origin='canonical-chapter-panels',id='chapter-cut:'+raw['from_scene']+':'+raw['to_scene'],native_tick=raw['global_native_i'])
            need(canonical==z and stc['global_editorial_i']==z['native_tick'] and all(stc[k] is None for k in ('physical_elapsed','physical_transport','shared_metric_world')) and stc['actual_transition_verified'] is False,'foreign chapter state cut or invented transfer')
        else:
            need(stc['from_scene']==z['from_scene'] and stc['to_scene']==z['to_scene'] and stc['global_editorial_tick']==z['native_tick'] and stc['physical_elapsed'] is None and stc['physical_transport'] is None and stc['shared_metric_world'] is None and stc['authority']=='EXACT_EDITORIAL_ORDER_ONLY','foreign exact independently checked state editorial cut or inferred physical transport')
        cuts.append(dict(visual=x,audio=y,state=stc))
    recurrence=[x for x in v['cut_review'] if x['kind']=='source-recurrence'];need(len(visual_cuts)+len(recurrence)==len(v['cut_review']) and all(x['actual_cross_cut_reviewed'] is False for x in recurrence),'wrong original source recurrence review roster')
    return dict(**({k:v[k] for k in CHAPTER_KEYS+('source_work','assembly_sha256')} if chapter else {}),format=rules(ADMISSION),authority='EXACT_CURRENT_APPROVED_WHOLE_SOURCE_AV_MUX_ADMISSION_ONLY',profile=PROFILE,roles=refs,**{k:v[k] for k in common},source_scope_sha256=a['source_scope_sha256'],rate=[rate,1],size=size,frames_n=count,frames_sha256=v['rates'][str(rate)]['ordered_frame_roster_sha256'],ordered_bgr_sha256=dsha(pix),seconds_exact=[seconds.numerator,seconds.denominator],samples_per_channel=N,pcm_sha256=p['pcm_sha256'],scenes=scenes,cut_review=cuts,source_recurrence_review=recurrence,state_admission=refs['state_admission'],state_recurrence_review=reviewed_state,visual_independent_review=refs['visual_review'],audio_transition_review=am['transition_review'],audio_independent_listening=am['independent_listening'],original_narrator=am['original_narrator'],actual_mux_written=False,actual_final_decoded=False,actual_aggregate_playback_review=False,production_release=False)
def command(intent,clip,mix,out,exe):
    need(intent['format']==rules(ADMISSION) and intent['profile']==PROFILE and intent['actual_mux_written'] is False and Path(out).suffix=='.mov','wrong exact whole-source lossless mux command intent')
    return [str(exe),'-nostdin','-v','error','-n','-protocol_whitelist','file,pipe','-i',str(clip),'-i',str(mix),'-map','0:v:0','-map','1:a:0','-sn','-dn','-map_metadata','-1','-map_chapters','-1','-c:v','copy','-video_track_timescale','24000','-c:a','pcm_s16le','-f','mov',str(out)]
def decoded_scope(intent,v,streams,video_pts,video_hashes,audio_pts,source_pcm_sha,decoded_pcm_sha,decoded_pcm_samples,identity):
    """Pure exact independent numeric decode check; no media input."""
    from film import visual_video as VV,ordinary_prop_master as OP
    need(intent['format']==rules(ADMISSION) and intent['actual_mux_written'] is False and intent['production_release'] is False and type(streams) is list and len(streams)==2,'exact one video plus one audio stream required, no extra')
    vs=[s for s in streams if s['codec_type']=='video'];au=[s for s in streams if s['codec_type']=='audio'];need(len(vs)==len(au)==1,'wrong exact global AV stream roles')
    s=vs[0];need(s.get('sample_aspect_ratio') in (None,'N/A','1:1') and s.get('field_order') in (None,'unknown','progressive') and not (s.get('disposition') or {}).get('attached_pic') and not (s.get('tags') or {}).get('rotate') and not any('Display Matrix' in str(x.get('side_data_type','')) or 'rotation' in x for x in s.get('side_data_list',[])),'foreign video aspect/interlace/display transform')
    r=intent['rate'][0];pix=expected_pixels(v,r)
    need(len(pix)==intent['frames_n'] and dsha(pix)==intent['ordered_bgr_sha256'] and Fraction(len(pix),r)==Fraction(intent['samples_per_channel'],48000)==Fraction(*intent['seconds_exact']),'global final AV source pixels/clock differs')
    VV.verify_records(vs,video_hashes,intent['size'],r,[dict(decoded_bgr_sha256=x) for x in pix]);VV.verify_pts(video_pts,r,len(pix));N=intent['samples_per_channel'];need(OP.audio_clock(au[0],audio_pts,N)==N,'decoded audio exact sample clock differs')
    need(type(decoded_pcm_samples) is int and decoded_pcm_samples==N and source_pcm_sha==decoded_pcm_sha==intent['pcm_sha256'],'actual decoded stereo PCM differs from approved global audio master')
    need(type(identity) is dict and set(identity)=={'sha256','bytes'} and W.ishex(identity['sha256']) and type(identity['bytes']) is int and 0<identity['bytes']<=16*1024**3,'invalid exact mixed global output identity')
    return dict(identity=identity,rate=intent['rate'],size=intent['size'],frames_n=len(pix),ordered_bgr_sha256=dsha(pix),video_pts_sha256=dsha(video_pts),audio_pts_sha256=dsha(audio_pts),framehash_sha256=dsha([[str(a),str(b),z,h] for a,b,z,h in video_hashes]),pcm_sha256=decoded_pcm_sha,samples_per_channel=N,seconds_exact=intent['seconds_exact'],exact_av_sync=True,authority='ACTUAL_DECODED_GLOBAL_AV_NUMERICAL_EQUALITY_ONLY_NO_FINAL_PLAYBACK_OR_RELEASE')

def qualify(mode):
    """Actual future independently qualified sandboxed codec only.
    No caller-supplied executable/qualification or ordinary mode fallback."""
    need(mode in (OUTPUT,DECODED),'not an actual global codec mode')
    MA.active(mode)
    from film import visual_video as VV,mux_coordinator as MC
    from studio import signer as SG
    ctx=MA.isolated_child_scope(mode);tools=ctx['tools']
    need(type(tools) is dict and set(tools)=={'ffmpeg','ffprobe'},'exact approved codec tools required')
    scope=dict(mode=mode,tools=tools,host=dict(system=platform.system(),machine=platform.machine()),supervisor_sha256=W.sha(Path(VV.__file__).read_bytes()),worker_sha256=W.sha(Path(__file__).read_bytes()))
    PC.wait(QUALIFIED.get(SG.digest(scope))==scope,'no independently qualified enrolled isolated whole-source AV codec runtime')
    return MC.tool_pins(tools)
def declared_scope(project,mode,o,s,g,rec):
    need(RO.matches(o,declaration(mode,o['id'],o['fps'])),'wrong exact scoped global AV mux output/rate')
    ids=[i for i in s if rec[i][1]['kind']!='code']
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,mode] and st.get('makes')==[o]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['inputs']==ids and not hits[0].get('guard_inputs') and not any(rec[i][1]['kind']!='code' for i in g) and roles(mode,[rec[i][1]['kind'] for i in ids]),'exact whole-source AV mux selected roles required')
    return hits[0]
def actual_review_scope(d,dp,mp,measurement):
    """Exact future aggregate full-film reviewer scope. No reviewer approval.
    A local per-scene FIN/OBL result must never stand in for this global scope."""
    G.pin_shape(dp,DECODED);G.pin_shape(mp,OUTPUT)
    need(d['format']==rules(ADMISSION) and d['production_release'] is False and measurement['exact_av_sync'] is True and measurement['frames_n']==d['frames_n'] and measurement['samples_per_channel']==d['samples_per_channel'],'foreign actual global decoded aggregate review scope')
    scenes=[dict(scene=s['scene'],location=s['location'],source_units=s['source_units'],source_events=s['source_events'],ordinary_plan=s['ordinary_plan'],native_motion=s['native_motion'],global_native_range=s['global_native_range'],global_samples=s['global_samples'],destination_frames=s['destination_frames'],visual=s['visual'],local_effects_master=s['local_effects_master'],required='ACTUAL_COMPLETE_SOURCE_SCENE_MIXED_AUDIENCE_PLAYBACK_AND_CAUSAL_SEMANTICS') for s in d['scenes']]
    return dict(**({k:d[k] for k in CHAPTER_KEYS+('source_work','assembly_sha256')} if d.get('origin')=='canonical-chapter-panels' else {}),format='global-av-final-review-scope-2',decoded=dp,mixed_output=mp,source=d['source'],reading=d['reading'],source_event=d['source_event'],source_scope_sha256=d['source_scope_sha256'],join_sha256=d['join_sha256'],rate=d['rate'],global_samples=d['global_samples'],global_native_range=d['global_native_range'],frames_n=d['frames_n'],scenes=scenes,cuts=d['cut_review'],source_recurrences=d['source_recurrence_review'],original_narrator=d['original_narrator'],state_admission=d['state_admission'],state_recurrence_review=d['state_recurrence_review'],visual_review=d['visual_independent_review'],audio_transition_review=d['audio_transition_review'],audio_listening=d['audio_independent_listening'],measurement_sha256=dsha(measurement),actual_full_mixed_playback_reviewed=False,production_release=False)
def prepare(m,c,rec,s,g,mode,o):
    MA.active(mode);MA.require(m,c.project,mode,o);declared_scope(c.project,mode,o,s,g,rec)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(m.source_ok() and all(not a['draft'] for _,a in rec.values()),'current independently approved whole-source AV roles only')
    by={rec[i][1]['kind']:i for i in ids};g0={k:by[CHAPTER_STATE if CHAPTER_STATE in by and k=='state_admission' else v] for k,v in BASE.items()}
    if mode!=ADMISSION:g0['intent']=by[ADMISSION]
    if mode==DECODED:g0['output']=by[OUTPUT]
    pin=lambda i:RT.pin(rec,i);read=lambda i:RT.read(rec,i)
    refs={k:pin(i) for k,i in g0.items() if k in BASE};v,vm,vr,state,a,am=[read(g0[k]) for k in ('visual_admission','visual_master','visual_review','state_admission','audio_admission','audio_master')]
    need(v['source_event']==m.d['source']['event'] and a['source_scope_sha256']==W.sha(W.canon(m.source_scope())),'foreign current original whole-source AV consent')
    for key,parents in [('visual_master',('visual_admission','visual_clip')),('visual_review',('visual_admission','visual_clip','visual_master')),('audio_master',('audio_admission','audio_pcm'))]:
        p=rec[g0[key]][1];need(set(k for k in PC.selected(p) if rec[k][1]['kind']!='code')=={g0[x] for x in parents},'foreign or guard-only exact approved whole-source '+key+' ancestor')
    PC.approved(c,m,ids)
    from film import scene_global_visual_admission as V,scene_global_visual_master as VM,scene_global_visual_review as VR
    from world import scene_global_state_admission as GS
    from gateset import Ctx
    def replay(module,key,mo,decl,wanted):
        i=g0[key]
        with MA.stage_scope(m,c.project,mo,decl):
            F=module.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait([(x['rule'],x['verdict']) for x in F]==wanted,'current independent '+key+' proof held')
        MA.active(mode);return F
    replay(V,'visual_admission',V.MODE,V.declaration(g0['visual_admission']),[('TSGVA-01','PASS')])
    replay(VM,'visual_master',VM.MASTER,VM.declaration(VM.MASTER,g0['visual_master'],o['fps']),[('TSGVM-01','PASS')])
    replay(VR,'visual_review',VR.MODE,VR.declaration(g0['visual_review'],o['fps']),[('TSGVR-01','PASS')])
    if CHAPTER_STATE in by:
        from world import chapter_global_state_admission as CS
        replay(CS,'state_admission',CS.MODE,CS.declaration(g0['state_admission']),[('CGSA-01','PASS'),('CGSA-02','PASS')]);source_review=None
    else:
        state_rows=replay(GS,'state_admission',GS.MODE,GS.declaration(g0['state_admission']),[('SGSA-01','PASS'),('SGSA-02','PASS')]);source_review=state_rows[1]['evidence'].get('source_review')
    d=scope(o['fps'],refs,v,vm,vr,state,a,am,source_review)
    from studio import chapter_scene_completion as CSCO
    if CHAPTER_STATE not in by:
        d.update(source_work=v['source_work'],assembly_sha256=v['assembly_sha256'])
    d['scene_records']=CSCO.current_delivery(m,c.project,d)
    MA.active(mode)
    replay(AM,'audio_master',AM.MASTER,AM.declaration(AM.MASTER,g0['audio_master']),[('GAM-02','PASS')])
    if mode!=ADMISSION:
        i=g0['intent'];need(read(i)==d and set(k for k in PC.selected(rec[i][1]) if rec[k][1]['kind']!='code')==set(x['id'] for x in refs.values()),'foreign exact signed whole-source AV admission')
        replay(__import__(__name__,fromlist=['gate']),'intent',ADMISSION,declaration(ADMISSION,i,o['fps']),[('GMUX-01','PASS')])
    if mode==DECODED:
        i=g0['output'];need(set(k for k in PC.selected(rec[i][1]) if rec[k][1]['kind']!='code')==set(x['id'] for x in refs.values())|{g0['intent']},'whole-source mixed output has foreign source/role lineage')
    return d,g0,v

def actual_source_pcm(rec,g,d,mode):
    MA.active(mode)
    from finish import sound_master as SM
    p=d['roles']['audio_pcm'];need(RT.pin(rec,g['audio_pcm'])==p,'foreign exact global PCM selected source')
    b=SM.read(rec[g['audio_pcm']][0],p['sha256']);z=SR.pcm_proof(b);need(z['pcm_sha256']==d['pcm_sha256'] and z['samples_per_channel']==d['samples_per_channel'] and z['channels']==2 and z['rate']==48000 and z['width']==2,'actual approved global stereo PCM differs')
    return SM.pcm(b,d['samples_per_channel'])
def decode(m,rec,g,d,v,movie,private,tools,deadline,mode):
    """Future actual isolated independent RGB/PTS/PCM readback only."""
    MA.active(mode);qualify(mode)
    from film import visual_video as VV,ordinary_prop_master as OP,mux_coordinator as MC
    from render import proof_on_record as RP
    import final_on_record as FIN
    import numpy as np
    identity=MC.MW._file_identity(movie);source=actual_source_pcm(rec,g,d,mode)
    ffprobe=tools['ffprobe']['path'];ffmpeg=tools['ffmpeg']['path']
    def probe(args):return RP.json_bytes(VV.isolated([ffprobe,'-v','error','-protocol_whitelist','file,pipe',*args,'-of','json',str(movie)],private,tools,deadline,mode=mode))
    streams=probe(['-show_streams'])['streams']
    vp=probe(['-select_streams','v:0','-show_frames','-show_entries','frame=media_type,pts,best_effort_timestamp,duration'])['frames']
    ap=probe(['-select_streams','a:0','-show_frames','-show_entries','frame=media_type,pts,best_effort_timestamp,nb_samples'])['frames']
    hashes=VV.parse_framehash(VV.isolated([ffmpeg,'-nostdin','-v','error','-copyts','-noautorotate','-protocol_whitelist','file,pipe','-i',str(movie),'-map','0:v:0','-an','-sn','-dn','-fps_mode','passthrough','-c:v','rawvideo','-pix_fmt','bgr24','-threads','1','-f','framehash','-hash','sha256','-'],private,tools,deadline,mode=mode))
    path=private/'decoded.pcm'
    VV.isolated([ffmpeg,'-nostdin','-v','error','-n','-protocol_whitelist','file,pipe','-i',str(movie),'-map','0:a:0','-vn','-sn','-dn','-c:a','pcm_s16le','-f','s16le',str(path)],private,tools,deadline,mode=mode)
    need(path.resolve()==path and path.is_file() and path.stat().st_nlink==1 and path.stat().st_size==d['samples_per_channel']*4<=512*1024*1024,'actual decoded global PCM size differs')
    raw=RP.safe_bytes(path,512*1024*1024);actual=np.frombuffer(raw,dtype='<i2').reshape(-1,2);N,blocks=FIN.pcm_identity(source,actual,d['samples_per_channel'])
    f=decoded_scope(d,v,streams,vp,hashes,ap,W.sha(source.tobytes()),W.sha(actual.tobytes()),N,identity)
    need(MC.MW._file_identity(movie)==identity,'global mixed movie changed during independent actual decode')
    MA.active(mode);qualify(mode);return f
def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False,timeout=1800):
    need(mode in MODES and approved_media is True,'explicit separately signed global AV source/codec scope required')
    MA.active(mode);MA.require(m,project,mode,declared);need(declared==declaration(mode,declared['id'],declared['fps']),'wrong exact per-rate global AV declaration')
    tools=qualify(mode) if mode!=ADMISSION else None
    need(type(timeout) in (int,float) and 0<timeout<=1800,'bounded exact whole-source AV codec time')
    p=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);d,g,v=prepare(live,c,rec,selected,guards,mode,declared)
    from film import visual_video as VV,ordinary_prop_master as OP,mux_coordinator as MC
    def fresh():CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode)
    if mode==OUTPUT:
        deadline=time.monotonic()+timeout;out=MC.target(p,declared);MC.create_parent(p,out)
        with tempfile.TemporaryDirectory(prefix='global-av-mux-') as tmp:
            private=Path(tmp).resolve();clip=private/'visual.mov';audio=private/'audio.wav';movie=private/'master.mov'
            ci=OP.copy_exact(rec[g['visual_clip']][0],clip,d['roles']['visual_clip']);ai=OP.copy_exact(rec[g['audio_pcm']][0],audio,d['roles']['audio_pcm'])
            VV.isolated(command(d,clip,audio,movie,tools['ffmpeg']['path']),private,tools,deadline,mode=mode)
            f=decode(live,rec,g,d,v,movie,private,tools,deadline,mode);need(MC.MW._file_identity(clip)==ci and MC.MW._file_identity(audio)==ai,'private mux input changed during execution')
            fid=f['identity'];fresh();qualify(mode);need(not out.exists(),'global AV output destination appeared')
            with movie.open('rb') as a,out.open('xb') as b:shutil.copyfileobj(a,b,4*1024*1024)
        try:MC.assert_only(p,out);need(MC.MW._file_identity(out)==fid,'published mixed global output bytes differ');fresh()
        except Exception:MC.cleanup_exact(p,out,fid['sha256']);raise
        return dict(format=rules(mode),mode=mode,authority='EXACT_PRIVATE_GLOBAL_AV_CANDIDATE_NOT_RELEASE',output={**declared,**fid},selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),measurement=f,production_release=False)
    if mode==DECODED:
        deadline=time.monotonic()+timeout;mp=RT.pin(rec,g['output'])
        with tempfile.TemporaryDirectory(prefix='global-av-decode-') as tmp:
            private=Path(tmp).resolve();movie=private/'master.mov';identity=OP.copy_exact(rec[g['output']][0],movie,mp)
            f=decode(live,rec,g,d,v,movie,private,tools,deadline,mode);need(f['identity']==identity,'actual decoded global AV output identity differs')
        d=dict(**({k:d[k] for k in CHAPTER_KEYS+('source_work','assembly_sha256')} if d.get('origin')=='canonical-chapter-panels' else {}),format=rules(DECODED),authority='ACTUAL_INDEPENDENT_GLOBAL_AV_DECODE_TECHNICAL_ONLY',admission=RT.pin(rec,g['intent']),mixed_output=mp,source=d['source'],reading=d['reading'],source_event=d['source_event'],source_scope_sha256=d['source_scope_sha256'],join_sha256=d['join_sha256'],rate=d['rate'],global_samples=d['global_samples'],global_native_range=d['global_native_range'],measurement=f,aggregate_review_scope=dict(scenes=d['scenes'],cuts=d['cut_review'],source_recurrences=d['source_recurrence_review'],original_narrator=d['original_narrator'],state_admission=d['state_admission'],state_recurrence_review=d['state_recurrence_review'],visual_review=d['visual_independent_review'],audio_transition_review=d['audio_transition_review'],audio_listening=d['audio_independent_listening'],actual_full_mixed_playback_reviewed=False),actual_final_aggregate_review=False,production_release=False)
    fresh();raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});fresh();need((p/declared['path']).read_bytes()==raw,'global AV metadata changed')
    return dict(format=rules(mode),mode=mode,authority='EXACT_GLOBAL_AV_SCOPE_NO_RELEASE',output={**declared,'sha256':W.sha(raw),'bytes':len(raw)},selected=MC.selected_pins(rec,selected),guards=MC.selected_pins(rec,guards),production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule={ADMISSION:'GMUX-01',OUTPUT:'GMUX-02',DECODED:'GMUX-03'}.get(mode,'GMUX-01')
    def row(v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact approved whole-source AV admission and actual independent global decode, final mixed aggregate playback and release separate',evidence=dict(kind='measured',source='current independently approved whole-source visual/audio and exact isolated AV readback',checker=WORKER,checker_version=rules(mode),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(mode in MODES and not a['draft'],'distinct non-draft whole-source AV output required');MA.active(mode)
        o=RO.declared_output(c.project,c.id,mode);need(o==declaration(mode,c.id,o['fps']),'foreign exact global AV rate declaration');MA.require(c.m,c.project,mode,o)
        tools=qualify(mode) if mode!=ADMISSION else None
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale whole-source AV artifact')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,mode,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign whole-source AV output path')
        d,gg,v=prepare(m,c,rec,s,g,mode,o)
        if mode==ADMISSION:need(c.file.read_bytes()==W.canon(d)+b'\n','whole-source AV admission differs from independent replay')
        else:
            from film import ordinary_prop_master as OP
            i=c.id if mode==OUTPUT else gg['output'];p=RT.pin(rec,i);deadline=time.monotonic()+1800
            with tempfile.TemporaryDirectory(prefix='global-av-gate-') as tmp:
                private=Path(tmp).resolve();movie=private/'master.mov';identity=OP.copy_exact(rec[i][0],movie,p)
                f=decode(m,rec,gg,d,v,movie,private,tools,deadline,mode);need(f['identity']==identity,'actual global AV output bytes changed')
            if mode==DECODED:
                expected=dict(**({k:d[k] for k in CHAPTER_KEYS+('source_work','assembly_sha256')} if d.get('origin')=='canonical-chapter-panels' else {}),format=rules(DECODED),authority='ACTUAL_INDEPENDENT_GLOBAL_AV_DECODE_TECHNICAL_ONLY',admission=RT.pin(rec,gg['intent']),mixed_output=p,source=d['source'],reading=d['reading'],source_event=d['source_event'],source_scope_sha256=d['source_scope_sha256'],join_sha256=d['join_sha256'],rate=d['rate'],global_samples=d['global_samples'],global_native_range=d['global_native_range'],measurement=f,aggregate_review_scope=dict(scenes=d['scenes'],cuts=d['cut_review'],source_recurrences=d['source_recurrence_review'],original_narrator=d['original_narrator'],state_admission=d['state_admission'],state_recurrence_review=d['state_recurrence_review'],visual_review=d['visual_independent_review'],audio_transition_review=d['audio_transition_review'],audio_listening=d['audio_independent_listening'],actual_full_mixed_playback_reviewed=False),actual_final_aggregate_review=False,production_release=False)
                need(c.file.read_bytes()==W.canon(expected)+b'\n','global decoded AV record differs from actual independent readback')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'whole-source AV source/review/byte ancestry changed')
        return [row('PASS','exact current source-global AV admission only' if mode==ADMISSION else 'exact actual independently decoded global source AV RGB/PTS/PCM; separate aggregate final playback review still owed')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id=i,family='source-global-av-mux',department='final',purpose=p,applies_to=['studio'],inputs=list(BASE.values())+[ADMISSION,OUTPUT],unit='artifact',tolerance='exact complete original source scene/native/frame/sample identity and actual decoded BGR/PTS/PCM',tolerance_source='actual independent whole-source visual/audio review and separately qualified isolated codec',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual separately approved whole-source video/audio and enrolled codec unavailable; no real media invoked',faults=['scene_global_mux:test_two_sources_all_rates','scene_global_mux:test_numeric_decode','scene_global_mux:test_no_scope']) for i,p in [('GMUX-01','exact source-global AV mux admission'),('GMUX-02','exact mixed global output numerical decode'),('GMUX-03','exact global independent technical AV decode, final aggregate review held')]]

EXECUTION='in-process-global-av'
def receipt_matches(st,receipt,files,inputs,guards,artifacts,output_artifact=None):
    """Exact registered coordinator receipt, with no decode or release claim
    inferred from a receipt self-report. The actual independent gate still
    replays all current approved source and mixed media separately."""
    try:
        mode=st['run'][2];o=st['makes'][0]
        need(mode in MODES and st['run']==['{py}',WORKER,mode] and len(st['makes'])==1 and o==declaration(mode,o['id'],o['fps']) and not st.get('diagnostic') and not st.get('guard_inputs'),'invalid exact whole-source AV declaration')
        keys={'format','mode','authority','output','selected','guards','production_release'}|({'measurement'} if mode==OUTPUT else set())
        need(type(receipt) is dict and set(receipt)==keys and receipt['format']==rules(mode) and receipt['mode']==mode and receipt['authority']==('EXACT_PRIVATE_GLOBAL_AV_CANDIDATE_NOT_RELEASE' if mode==OUTPUT else 'EXACT_GLOBAL_AV_SCOPE_NO_RELEASE') and receipt['production_release'] is False,'foreign exact global AV worker receipt')
        need(type(files) is dict and set(files)=={o['path']} and set(receipt['output'])==set(o)|{'sha256','bytes'} and all(receipt['output'][k]==x for k,x in o.items()) and all(receipt['output'][k]==files[o['path']][k] for k in ('sha256','bytes')) and W.ishex(receipt['output']['sha256']) and type(receipt['output']['bytes']) is int and receipt['output']['bytes']>0,'global AV receipt exact output bytes differ')
        def norm(rows):
            need(type(rows) is list and len({x['id'] for x in rows})==len(rows),'duplicate global AV input pins')
            q=sorted(rows,key=lambda x:x['id'])
            from studio import scene_runtime_receipts as RR
            for x in q:
                # Implementation IDs legitimately include src: and path
                # separators; source semantic IDs remain strictly typed.
                if x['kind']=='code':need(x==RR.pin(x) and x['id'].startswith('src:'),'invalid implementation guard pin')
                else:G.pin_shape(x,x['kind'])
                need(PC.pin(artifacts[x['id']])==x and not artifacts[x['id']]['draft'],'stale/draft exact global AV receipt parent')
            return q
        S=norm(inputs);H=norm(guards);need(receipt['selected']==S and receipt['guards']==H and not ({x['id'] for x in S}&{x['id'] for x in H}) and all(x['kind']!='code' for x in S) and all(x['kind']=='code' for x in H) and 'src:'+WORKER in {x['id'] for x in H} and roles(mode,[x['kind'] for x in S]) and {x['id'] for x in S}==set(st['inputs']),'wrong exact global AV receipt selected or guard roles')
        if mode==OUTPUT:
            m=receipt['measurement'];need(m['identity']=={k:receipt['output'][k] for k in ('sha256','bytes')} and m['rate']==[o['fps'],1] and m['exact_av_sync'] is True and type(m['frames_n']) is int and m['frames_n']>0 and type(m['samples_per_channel']) is int and Fraction(m['frames_n'],o['fps'])==Fraction(m['samples_per_channel'],48000) and all(W.ishex(m[k]) for k in ('ordered_bgr_sha256','video_pts_sha256','audio_pts_sha256','framehash_sha256','pcm_sha256')) and m['authority']=='ACTUAL_DECODED_GLOBAL_AV_NUMERICAL_EQUALITY_ONLY_NO_FINAL_PLAYBACK_OR_RELEASE','wrong global mixed output measured receipt identity')
        if output_artifact is not None:
            need(output_artifact['kind']==mode and output_artifact['id']==o['id'] and output_artifact['draft'] is False and output_artifact['sha256']==receipt['output']['sha256'],'foreign current global AV registered output')
        return True
    except (ValueError,KeyError,TypeError,AttributeError):return False
