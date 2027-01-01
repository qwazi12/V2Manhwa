"""Independent whole-source final mixed audience playback and all-rate review.

The technical AV decoder establishes exact pixels, PCM and clocks, not the
quality or meaning of the assembled film. The reviewer sees the actual
finished mixed master and canonical source; every exact scene/shot/cut,
return, sound cue, narration word or deliberate gap is owed. Existing local
physical, visual, acoustic and source gates remain prerequisites, never
replaced by this human review. No media execution, owner release or
automatic artistic judgement is performed here.
"""
from collections import Counter
from fractions import Fraction
from pathlib import Path
import copy,sys
ROOT=Path(__file__).resolve().parents[1]
for p in (ROOT,ROOT/'studio',ROOT/'film'):
    if str(p) not in sys.path:sys.path.insert(0,str(p))
from manifest import Manifest
from film import scene_global_mux as MUX,scene_global_visual_admission as V,semantic_manual_review as SEM
from finish import production_cels as PC,production_cel_worker as CW
from plan import story_scene_assembly as SA,story_scene_jobs as J,story_scene_join as JOIN
from motion import worker as W
from studio import media_authority as MA,role_output as RO,signer as SG
from world import precipitation_coordinator as TREE,scene_global_state_admission as STATE
from assets import design_adoption as DA
WORKER='film/scene_global_final_review.py'
REVIEW='approved-scene-global-final-playback-review';COMPLETE='approved-scene-global-final-playback-complete';MODES=(REVIEW,COMPLETE)
HUMAN='global-final-av-playback-observation';HUMAN_RULE=HUMAN+'-2'
need=PC.need;hold=PC.wait
CHAPTER_KEYS=('origin','normalized','chapter_record','metric_work','chapter_scope_sha256','canonical_panels','credit_only_panels')
def rules(mode):
    need(mode in MODES,'unknown whole-source final playback mode');return mode+'-2'
def declaration(mode,i,rate=None):
    need(mode in MODES and PC.AD.ident(i) and ((mode==REVIEW and type(rate) is int and rate in V.RATES) or (mode==COMPLETE and rate is None)),'invalid exact final whole-source playback declaration')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'),**({'fps':rate} if mode==REVIEW else {}))
def roles(mode,kinds):
    return (mode==REVIEW and Counter(kinds)==Counter({MUX.ADMISSION:1,MUX.OUTPUT:1,MUX.DECODED:1})) or (mode==COMPLETE and Counter(kinds)==Counter({REVIEW:3}))
def read(rec,i):return V.read(rec,i)
def pin(rec,i):return V.pins(rec,i)
def semantic_ids(rec,s):return [i for i in s if rec[i][1]['kind']!='code']
def exact_parents(rec,i,wanted):
    need(set(semantic_ids(rec,PC.selected(rec[i][1])))==set(wanted) and len(semantic_ids(rec,PC.selected(rec[i][1])))==len(wanted),'foreign, duplicate or guard-only exact final mixed source role')

def declared_scope(project,mode,o,s,g,rec):
    ids=semantic_ids(rec,s);hold(all(not a.get('draft') for _,a in rec.values()),'draft final mixed playback predecessor held')
    need(o==declaration(mode,o['id'],o.get('fps')) and roles(mode,(rec[i][1]['kind'] for i in ids)) and not semantic_ids(rec,g),'wrong exact complete final mixed playback declaration')
    hs=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,mode] and st.get('makes')==[o]]
    need(len(hs)==1 and not hs[0].get('diagnostic') and set(hs[0].get('inputs',[]))==set(ids) and not hs[0].get('guard_inputs'),'wrong exact current final playback stage')
    return hs[0],ids

def source_docs(d,D,dp,op,ap,v,a,state,source,reading,chapter=None):
    """Independent exact current original whole-source metadata contract.
    The live caller independently checks the actual technical decoder gate;
    these shape/clock checks cannot confer any media authority in isolation."""
    V.fullpin(dp,MUX.DECODED);V.fullpin(op,MUX.OUTPUT);V.fullpin(ap,MUX.ADMISSION)
    rate=d['rate'][0];need(type(rate) is int and rate in V.RATES and d['rate']==[rate,1] and d['format']==MUX.rules(MUX.ADMISSION) and d['authority']=='EXACT_CURRENT_APPROVED_WHOLE_SOURCE_AV_MUX_ADMISSION_ONLY' and d['actual_mux_written'] is d['actual_final_decoded'] is d['actual_aggregate_playback_review'] is d['production_release'] is False,'invalid exact global final mux admission')
    common=('source','reading','source_event','join_sha256','global_samples','global_native_range')
    need(all(d[k]==D[k]==v[k]==a[k] for k in common) and D['source_scope_sha256']==d['source_scope_sha256']==a['source_scope_sha256'],'foreign source grant, canonical scene or global clock')
    f=D['measurement'];need(D['format']==MUX.rules(MUX.DECODED) and D['authority']=='ACTUAL_INDEPENDENT_GLOBAL_AV_DECODE_TECHNICAL_ONLY' and D['admission']==ap and D['mixed_output']==op and D['rate']==d['rate'] and D['actual_final_aggregate_review'] is D['production_release'] is False and f['authority']=='ACTUAL_DECODED_GLOBAL_AV_NUMERICAL_EQUALITY_ONLY_NO_FINAL_PLAYBACK_OR_RELEASE' and f['exact_av_sync'] is True and f['identity']['sha256']==op['sha256'] and type(f['identity']['bytes']) is int and f['identity']['bytes']>0,'foreign actual mixed output technical proof')
    for k in ('rate','size','frames_n','ordered_bgr_sha256','pcm_sha256','samples_per_channel','seconds_exact'):need(f[k]==d[k],'actual independently decoded '+k+' differs from exact admitted source')
    need(all(PC.hx(f[k]) for k in ('video_pts_sha256','audio_pts_sha256','framehash_sha256','ordered_bgr_sha256','pcm_sha256')),'missing independent actual decoded frame/sample evidence hashes')
    if chapter is not None:return chapter_source_docs(d,D,dp,op,ap,v,a,state,source,reading,chapter,rate)
    need(v.get('origin')!='canonical-chapter-panels' and a.get('origin')!='canonical-chapter-panels' and d.get('origin')!='canonical-chapter-panels','chapter source cannot use typed original final playback path')
    s=SA.compile(source,reading);j=J.compile(source,reading,s);join=JOIN.compile(source,reading,s,j);clock=s['clock'];N=clock['native_samples']-1;F=clock['exports'][str(rate)];samples=N*200
    need(join['join_sha256']==d['join_sha256'] and v['assembly_sha256']==s['assembly_sha256'] and v['clock']==clock and d['global_samples']==[0,samples] and d['global_native_range']==[0,N] and d['frames_n']==F and d['samples_per_channel']==samples and Fraction(F,rate)==Fraction(samples,48000)==Fraction(*d['seconds_exact']),'foreign exact canonical whole-source frame/sample partition')
    need(state['format']==STATE.RULES and state['source']==d['source'] and state['reading']==d['reading'] and state['source_event']==d['source_event'] and state['metric_work']==v['source_work'] and state['assembly_sha256']==s['assembly_sha256'] and state['global_native_range']==[0,N] and state['production_release'] is False and state['global_physical_world'] is None and state['actual_global_transport_verified'] is state['actual_diegetic_elapsed_verified'] is False,'foreign current source-global local state admission')
    sr=d['state_recurrence_review']
    need(sr==MUX.state_review_scope(state,sr['source_review'] if sr is not None else None),'foreign current independently reviewed source recurrence, unresolved local physics or unsupported physical transfer')
    need(d['state_admission']==d['roles']['state_admission'],'foreign exact admitted local/global state role')
    expected=dict(scenes=d['scenes'],cuts=d['cut_review'],source_recurrences=d['source_recurrence_review'],original_narrator=d['original_narrator'],state_admission=d['state_admission'],state_recurrence_review=d['state_recurrence_review'],visual_review=d['visual_independent_review'],audio_transition_review=d['audio_transition_review'],audio_listening=d['audio_independent_listening'],actual_full_mixed_playback_reviewed=False)
    need(D['aggregate_review_scope']==expected,'foreign/incomplete mixed aggregate review scope')
    sceneids=[x['id'] for x in s['scenes']]
    need(all([x['scene'] for x in z]==sceneids for z in (j['scenes'],d['scenes'],v['scenes'],a['scenes'],state['scenes'])),'omitted/duplicated/reordered actual source scene scope')
    for x,y,z,v0,a0,st in zip(s['scenes'],j['scenes'],d['scenes'],v['scenes'],a['scenes'],state['scenes']):
        need(all(z[k]==v0[k]==a0[k] for k in ('scene','location','source_units','source_events','global_native_range','global_samples')) and z['scene']==x['id'] and z['location']==y['location']==st['location'] and z['source_units']==y['source_units']==st['source_units'] and z['source_events']==y['source_events']==st['source_events'] and z['global_native_range']==x['window']['native_range']==st['global_editorial_i'] and z['destination_frames']==x['window']['exports'][str(rate)] and z['ordinary_plan']==v0['roles']['plan']==a0['ordinary_plan']==st['roles']['plan'] and z['native_motion']==v0['roles']['motion']==a0['native_motion']==st['roles']['motion'] and z['local_effects_master']==a0['local_effects_master'],'foreign source-local state/motion/visual/effects or actual global frame identity')
    need([z['visual']['source'] for z in d['cut_review']]==join['cuts'] and [z['source'] for z in d['source_recurrence_review']]==join['recurrences'],'foreign or missing exact canonical source cut/return obligation')
    need(all(z['audio']['global_sample']==z['visual']['source']['native_tick']*200 and z['audio']['cut']==z['visual']['source']['id'] for z in d['cut_review']),'foreign mixed source transition audio/visual clock')
    need(d['frames_sha256']==v['rates'][str(rate)]['ordered_frame_roster_sha256'] and V.hashrows(MUX.expected_pixels(v,rate))==d['ordered_bgr_sha256'],'foreign admitted source BGR frame roster')
    return rate,s,j,join

def chapter_source_docs(d,D,dp,op,ap,v,a,state,source,reading,chapter,rate):
    """Exact chapter-origin final source/clock/actor-state cohort, not a
    typed-story alias. The live caller independently replays CGSS and all
    actual local/state/audio/visual/mixed technical gate witnesses."""
    from world import chapter_global_state_admission as CS
    cg,cp=chapter;clock,join=V.chapter_inputs(cg,cp);N=clock['native_samples']-1;F=clock['exports'][str(rate)];samples=N*200
    expected=dict(origin=cg['origin'],normalized=cg['normalized'],chapter_record=cg['chapter_record'],metric_work=cg['source_work'],chapter_scope_sha256=cg['scope_sha256'],canonical_panels=cg['canonical_panels'],credit_only_panels=cg['credit_only_panels'])
    need(all({k:z[k] for k in CHAPTER_KEYS}==expected for z in (v,a,d,D)) and v['source_work']==a['source_work']==d['source_work']==D['source_work']==cp and v['assembly_sha256']==d['assembly_sha256']==D['assembly_sha256']==cg['scope_sha256'] and d['source']==cg['source'] and d['reading']==cg['reading'] and d['source_event']==cg['source_event'],'foreign raw chapter/normalized reader/source grant or canonical chapter cohort in actual final AV')
    hold(cg['current_source_scope_verified'] is cg['source_panel_coverage_verified'] is True,'current actual canonical chapter source and panel coverage missing')
    need(d['join_sha256']==v['assembly_sha256']==cg['scope_sha256'] and v['clock']==clock and d['global_samples']==cg['global_samples']==[0,samples] and d['global_native_range']==cg['global_native_range']==[0,N] and d['frames_n']==F and d['samples_per_channel']==samples and Fraction(F,rate)==Fraction(samples,48000)==Fraction(*d['seconds_exact']),'foreign exact canonical chapter measured-or-wordless editorial final frame/sample clock')
    need(state['format']==CS.RULES and state['origin']==cg['origin'] and state['source_work']==cp and state['chapter_metric_work']==cg['source_work'] and state['join_sha256']==cg['scope_sha256'] and state['canonical_panels']==cg['canonical_panels'] and state['source_units']==cg['source_units'] and state['source_events']==cg['source_events'] and state['global_native_range']==cg['global_native_range'] and all(state[k]==cg[k] for k in ('source','normalized','reading','chapter_record','source_event')) and state['source_panel_coverage_verified'] is True and state['global_physical_world'] is None and state['actual_global_transport_verified'] is state['actual_diegetic_elapsed_verified'] is state['production_release'] is False,'foreign current independent canonical chapter local physical/editorial source state')
    sr=d['state_recurrence_review']
    # Existing mux is the independently current technical predecessor; its
    # chapter-specific state proof must exist and be independently replayed.
    checker=getattr(MUX,'chapter_state_review_scope',None) or getattr(MUX,'state_review_scope',None)
    hold(checker is not None,'current independently reviewed chapter state/recurrence verifier unavailable')
    need(sr==checker(state,sr['source_review'] if sr is not None else None),'foreign chapter state/recurrence reviewer scope')
    expected_scope=dict(scenes=d['scenes'],cuts=d['cut_review'],source_recurrences=d['source_recurrence_review'],original_narrator=d['original_narrator'],state_admission=d['state_admission'],state_recurrence_review=d['state_recurrence_review'],visual_review=d['visual_independent_review'],audio_transition_review=d['audio_transition_review'],audio_listening=d['audio_independent_listening'],actual_full_mixed_playback_reviewed=False)
    need(D['aggregate_review_scope']==expected_scope and d['state_admission']==d['roles']['state_admission'],'foreign actual decoded chapter final review scope')
    ids=[q['scene'] for q in cg['scenes']];need(all([q['scene'] for q in z]==ids for z in (d['scenes'],v['scenes'],a['scenes'],state['scenes'])),'missing foreign or reordered canonical chapter source scene')
    shots=[];actions=[]
    for x,y,v0,a0,st in zip(cg['scenes'],d['scenes'],v['scenes'],a['scenes'],state['scenes']):
        need(all(y[k]==v0[k]==a0[k]==x[k] for k in ('scene','source_units','source_events','global_native_range','global_samples')) and y['location']==v0['location']==a0['location']==x['canonical_location']==st['canonical_location'] and all(v0[k]==x[k]==st[k] for k in ('source_panels','source_panel_roles','source_occurrences','source_action_map')) and y['global_native_range']==st['global_editorial_i'] and y['destination_frames']==x['exports'][str(rate)] and y['ordinary_plan']==v0['roles']['plan']==a0['ordinary_plan']==st['roles']['plan']==x['plan'] and y['native_motion']==v0['roles']['motion']==a0['native_motion']==st['roles']['motion'] and y['local_effects_master']==a0['local_effects_master'],'foreign canonical chapter local panel/plan/motion/effects scene')
        for sh in x['source_shots']:
            lo,hi=sh['new_global_frames'];shots.append(dict(scene=x['scene'],local_shot=sh['local_shot'],source_units=sh['source_units'],source_panels=sh['panels'],window={'native_range':[lo*10,hi*10]}))
        for e in x['source_action_map']:
            lo,hi=e['local_timing']['f'];actions.append(dict(role='told',event=e['event'],global_frames=[lo+x['global_frames'][0],hi+x['global_frames'][0]],origin='canonical-chapter-panels',local_action=e['local_action'],global_action=e['global_action'],source_panels=x['source_panels'],source_timing=e))
    need([q['event'] for q in actions]==cg['source_events'] and {e['id'] for e in reading['events']}==set(cg['source_events']),'foreign chapter original event/reader partition')
    need([q['visual']['source'] for q in d['cut_review']]==join['cuts'] and [q['source'] for q in d['source_recurrence_review']]==join['recurrences'] and len(state['editorial_cuts'])==len(cg['cuts']),'missing canonical chapter source cut/return review')
    for q,c,st in zip(d['cut_review'],cg['cuts'],state['editorial_cuts']):
        need(st['source_cut']==c and st['physical_elapsed'] is st['physical_transport'] is st['shared_metric_world'] is None and q['audio']['global_sample']==c['global_sample'] and q['audio']['cut']==q['visual']['source']['id'],'foreign exact canonical chapter source cut audio or fabricated physical transfer')
    need(d['frames_sha256']==v['rates'][str(rate)]['ordered_frame_roster_sha256'] and V.hashrows(MUX.expected_pixels(v,rate))==d['ordered_bgr_sha256'],'foreign admitted chapter BGR frame roster')
    return rate,dict(global_shots=shots,global_actions=actions),None,dict(join,cross_scene_source_order=[])

def chapter_narrator_duties(cg,v,a,narrator):
    """Exact existing approved chapter CNTR reviewed words and gaps at the
    re-fitted canonical local frame clock, never narration retime or actor lip."""
    from narration import chapter_scene_narration_record as CNTR
    from plan import schema as X
    nv=a['original_narrator'];need(nv is not None and narrator['format']==CNTR.rules(CNTR.NARRATOR) and narrator['authority']=='CURRENT_CHAPTER_ORIGINAL_NARRATOR_CLOCK_ONLY_NO_METRIC_OR_RELEASE' and narrator['reviewed_global_original_clock'] is narrator['actual_pcm_identity_replayed'] is True and narrator['production_release'] is False and narrator['source']==cg['source'] and narrator['reading']==cg['reading'] and narrator['source_event']==cg['source_event'] and narrator['source_scope_sha256']==a['source_scope_sha256'],'foreign exact reviewed original chapter narrator source')
    timing=narrator['timing'];N=cg['global_samples'][1];need(v.get('origin')==cg['origin'] and v.get('narration_timing')==cg['narration_timing'] and v.get('narration_clock_binding')==cg['narration_clock_binding'] and v.get('original_narrator_clock_verified') is True,'actual chapter visual master is not mapped to current independently reviewed original narrator clock');need(timing['timing_sha256']==X.sha({k:v for k,v in timing.items() if k!='timing_sha256'}) and cg['narration_timing']==nv['original_narrator'] and cg['narration_clock_binding']['pin']==cg['narration_timing'] and cg['original_narrator_clock_verified'] is True and timing['timing_sha256']==cg['narration_clock_binding']['timing_sha256'] and narrator['original_audio']==nv['source_audio'] and narrator['original_pcm']['pcm_sha256']==nv['pcm_sha256'] and nv['once'] is True and nv['retime'] is False and nv['source_samples']==nv['destination_samples']==cg['global_samples']==timing['global_pcm_samples'],'unreviewed/retimed, missing or stale chapter narrator clock/PCM')
    need([s['scene'] for s in timing['scenes']]==[s['scene'] for s in cg['scenes']],'wrong chapter narrator scene scope')
    out=[];at=0;words=[];gaps=set()
    for q,x in zip(timing['scenes'],cg['scenes']):
        lo,hi=x['global_samples'];need(q['global_pcm_samples']==[lo,hi] and q['retimed_plan']['plan_sha256']==x['local_plan_sha256'] and q['source_panels']==x['source_panels'] and q['global_native_range']==x['global_native_range'],'canonical chapter independently reviewed narration timing not re-fitted to exact current visual plan')
        spans=[]
        for f in q['fragments']:
            orig,local=f['original'],f['local'];u,w=[Fraction(*z)*48000 for z in orig['time']];u0,w0=[Fraction(*z)*48000 for z in local['time']]
            need(u.denominator==w.denominator==u0.denominator==w0.denominator==1 and lo<=u<w<=hi and (u0,w0)==(u-lo,w-lo),'foreign exact chapter narrator word/gap sample subspan')
            spans.append((int(u),int(w),f))
        for u,w,f in sorted(spans,key=lambda y:(y[0],y[1])):
            orig=f['original'];need(u==at,'missing overlapping or invented original chapter narrator intervals');at=w
            if f['kind']=='NARRATOR_WORD':
                i=orig['i'];need(type(i) is int and i==len(words),'missing reordered original chapter narrator word');words.append(i);id0='chapter-narrator-word/'+str(i);kind='actual-original-narrator-word'
            else:
                need(f['kind']=='NO_NARRATOR_SPEECH_GAP','foreign original chapter narrator interval kind')
                k=(orig['id'],orig['shot_id']);need(k not in gaps,'duplicate original chapter narrator gap');gaps.add(k);id0='chapter-narrator-gap/'+k[0]+'/'+k[1];kind='actual-original-narrator-gap'
            out.append(dict(id=id0,kind=kind,samples=[u,w],source=dict(scene=x['scene'],source_panels=x['source_panels'],fragment=f,narrator=nv['original_narrator'],non_diegetic=True,actor_mouth_authorized=False)))
    need(at==N and words,'missing actual original chapter narrator complete word/gap clock')
    return out


def sound_source_records(audio,soundplans):
    # Every local actual source sound plan comes from exact independently
    # approved effects master role. This is not inferred from the mixer.
    need(len(soundplans)==len(audio['scenes']),'complete exact source-local sound plan records required')
    out={}
    for x,a in zip(soundplans,audio['scenes']):
        need(set(x)=={'scene','pin','plan','motion','master'} and x['scene']==a['scene'] and x['master']==a['local_effects_master'],'foreign exact local source sound plan/master')
        V.fullpin(x['pin'],'sound-plan');d=x['plan'];mo=x['motion']
        need(d['format']=='sound-plan-2' and d['sample_rate']==48000 and d['motion']['sha256']==a['native_motion']['sha256'] and Fraction(*d['seconds_exact'])==Fraction(a['local_samples'][1],48000) and d.get('slots')==[],'foreign source-local sound/motion clock or invented local voice')
        need(type(d['cues']) is type(d['unheard']) is type(d['silences']) is list and len({c['id'] for c in d['cues']})==len(d['cues']) and len({c['event'] for c in d['unheard']})==len(d['unheard']),'duplicate/malformed local sound cue, unheard or silence roster')
        # The local sound master retains soundplan's ordered cue list. Set
        # equality would discard multiplicity and allow a swapped pair.
        need(a['scene'] not in out and type(a.get('cues')) is list and
             [(q['id'], q['cause']) for q in a['cues']] == [(q['id'], q['cause']) for q in d['cues']],
             'whole-source effects omit, repeat, reorder or replace a planned cue or scene')
        out[a['scene']]=x
    return out

def units(d,D,dp,op,ap,v,a,state,source,reading,narrator,soundplans,chapter=None):
    """Exact final-review roster. All playback evidence is still owed, even
    when this pure source/time function validates inert test metadata."""
    rate,asm,j,join=source_docs(d,D,dp,op,ap,v,a,state,source,reading,chapter);total=d['samples_per_channel'];F=d['frames_n'];pixels=MUX.expected_pixels(v,rate);step=48000//rate
    sr=sound_source_records(a,soundplans);out=[];by={x['scene']:x for x in d['scenes']};ab={x['scene']:x for x in a['scenes']};sb={x['scene']:x for x in state['scenes']}
    def add(id,kind,samples,source_records,question,*,frame_ids=None):
        # A recurrence across an unobserved gap has two endpoints only;
        # all intermediate physical elapsed/state remains unknown.
        lo,hi=samples;need(type(lo) is type(hi) is int and 0<=lo<hi<=total,'foreign exact final mixed sample review interval')
        fs=list(range(lo//step,(hi+step-1)//step)) if frame_ids is None else frame_ids
        need(fs and len(fs)==len(set(fs)) and fs==sorted(fs) and all(type(i) is int and 0<=i<F for i in fs),'foreign actual global frame review identities')
        span=[min(fs),max(fs)+1];scope=dict(id=id,kind=kind,rate=rate,frames=span,frame_ids=fs,samples=[lo,hi],source_records=source_records,admission=ap,decoded=dp,mixed_output=op,decoded_bgr_scope_sha256=V.hashrows([[i,pixels[i]] for i in fs]),approved_pcm_sha256=d['pcm_sha256'],measurement_sha256=SEM.sha(D['measurement']))
        out.append(dict(id=id,scope=scope,scope_sha256=SEM.sha(scope),frames=span,frame_ids_sha256=SEM.sha(fs),rate=rate,question=question))
    shots=asm['global_shots'];last=None
    for sh in shots:
        sid=sh['scene'];q=by[sid];lo,hi=[x*200 for x in sh['window']['native_range']];srec=dict(scene=sid,shot=sh['local_shot'],source_units=sh['source_units'],source_events=q['source_events'],visual=q['visual'],local_effects_master=q['local_effects_master'],source_state=sb[sid]['roles'])
        for x0 in range(lo,hi,96000):
            x1=min(x0+96000,hi);tag=f'{sid}/{sh["local_shot"]}/{x0}-{x1}'
            add('av-picture/'+tag,'mixed-picture-with-sound',[x0,x1],srec,'Watch the entire actual mixed interval: source event, character/anatomy/prop/world/lighting and camera state remain faithful; movement and audible causes synchronize, no unwanted cuts, holds, artifacts or missing planned action.')
            add('av-listen/'+tag,'mixed-listening',[x0,x1],srec,'Listen to this complete actual mixed interval: clear original narration where owed, correct effects and acoustic location, no clicks, clipping, dropout, unintended silence, unplanned sound or voice.')
        if last is not None:
            prior=last;cut=lo;need(cut%step==0 and cut>0 and cut<total,'exact global shot cut not delivery aligned')
            add('av-cut/'+sid+'/'+sh['local_shot'],'mixed-shot-cut',[cut-step,cut+step],dict(previous=prior,current=sh,scene_change=prior['scene']!=sid),'Watch/listen either side of the exact cut: source order, character and prop state, appropriate visual change, no invented location or physical elapsed time, no click/gap/tail carry beyond approved acoustic treatment.')
        last=sh
    # Canonical full event roster, independent of source-local stage labels.
    events={e['id']:e for e in reading['events']};seen=[]
    for z in asm['global_actions']:
        if z['role']!='told':continue
        ev=z['event'];need(ev in events and ev not in seen,'duplicate or missing original source event');seen.append(ev);lo,hi=z['global_frames']
        add('source-event/'+ev,'source-event',[lo*2000,hi*2000],dict(event=events[ev],action=z),'Confirm the exact original source event is visibly told with intended causal performance/reaction and appropriate sound or explicitly reviewed quiet treatment; no omitted, reordered or invented story.')
    need(Counter(seen)==Counter(events.keys()),'original source event coverage incomplete')
    if chapter is not None:
        for q in V.chapter_semantic_roster(v,rate):
            lo,hi=q['frames'];add(q['id'],q['kind'],[lo*step,hi*step],q['source'],'Confirm actual mixed image and audible or explicitly quiet source treatment for this exact canonical panel, scene shot and source event, without invented actor voice, source meaning or physical travel.')
    for cut in d['cut_review']:
        q=cut['visual']['source'];i=q['native_tick']*200
        add('source-cut/'+q['id'],'source-scene-cut',[i-step,i+step],cut,'Confirm source-specific editorial scene boundary and independently reviewed hard-boundary acoustic treatment in the actual mixed master; no inferred physical transfer or unapproved tail.')
    for q in d['source_recurrence_review']:
        z=q['source'];left,right=by[z['from_scene']],by[z['to_scene']];l=left['destination_frames'][1]-1;r=right['destination_frames'][0]
        if chapter is None:need(len([x for x in state['source_identity_transitions'] if all(x.get(k)==z[k] for k in ('entity','role','from_scene','to_scene'))])==1,'missing current independent source-state recurrence scope')
        else:
            matches=[x for x in state['source_identity_transitions'] if (x.get('canonical_entity'),x['from_scene'],x['to_scene'])==(z['entity'],z['from_scene'],z['to_scene'])]
            matches += [x for x in state['recurring_location_transitions'] if (x.get('canonical_location'),x['from_scene'],x['to_scene'])==(z['entity'],z['from_scene'],z['to_scene'])]
            need(len(matches)==1,'missing exact independently current chapter identity/location recurrence scope')
        add('return/'+z['entity']+'/'+z['from_scene']+'/'+z['to_scene'],'source-return',[l*step,(r+1)*step],dict(source_transition=z,state_recurrence_review=d['state_recurrence_review']),'Compare the actual returning actor/prop identities, costume, condition, ownership and source state at both exact visible endpoints. Do not infer unobserved intervening physical travel, state, duration or sound.',frame_ids=[l,r])
    # Recurring locations need explicit visual/environment and sound state
    # review in addition to returning actor/prop identities.
    for z in state['recurring_location_transitions']:
        l=by[z['from_scene']]['destination_frames'][1]-1;r=by[z['to_scene']]['destination_frames'][0]
        add('location-return/'+(z['canonical_location'] if chapter is not None else z['location'])+'/'+z['from_scene']+'/'+z['to_scene'],'source-location-return',[l*step,(r+1)*step],z,'Compare actual returning location identity, geometry, materials, changing weather/light and acoustic context as source permits; no inferred offscreen physical evolution or automatic audio carry.',frame_ids=[l,r])
    for z in join['cross_scene_source_order']:
        lo=z['from_editorial_frames'][0]*2000;hi=z['to_editorial_frames'][1]*2000
        add('source-order/'+z['relation_sha256'],'source-relative-order',[lo,hi],z,'Verify the exact relative source event order and visible/narrated meaning, never invent elapsed physical time or a transition that the source does not state.')
    for s in a['scenes']:
        sid=s['scene'];lo,hi=s['global_samples'];q=sr[sid];doc=q['plan'];mo=q['motion'];scene_n=(hi-lo)//200
        for cue in s['cues']:
            x,y=cue['global_samples'];u,w=cue['local_samples'];need([x,y]==[lo+u,lo+w] and 0<=u<w<=hi-lo and PC.hx(cue['asset_pcm_sha256']),'foreign exact approved causal effect sample')
            add(sid+'/cue/'+cue['id'],'actual-causal-sound',[x,y],dict(cue=cue,sound_plan=q['pin']),'Listen to the exact actual merged cue at its independently approved source cause, local acoustic context and level; no extra cue, missing effect or wrong synchronization.')
        # Soundplan's explicit unheard events and deliberate silence remain
        # duties. If native event timing cannot be resolved, the entire
        # known local scene is an explicit review scope, not invented timing.
        for z in doc['unheard']:
            ev=z['event'];need(type(ev) is str and ev and type(z.get('reason')) is str and z['reason'].strip(),'missing explicit source unheard reason')
            spans=[]
            for e in mo.get('events',[]):
                if e['id']==ev and isinstance(e.get('i'),list) and len(e['i'])==2:spans.append(e['i'])
            for e in mo.get('contacts',[]):
                if e['id']==ev and isinstance(e.get('i'),dict):
                    h=e['i'].get('hold');u=e['i'].get('acquire')
                    if isinstance(h,list) and len(h)==2:spans.append([h[0],min(scene_n,h[1]+1)])
                    elif type(u) is int:spans.append([u,min(scene_n,u+1)])
            exact=len(spans)==1 and all(type(i) is int for i in spans[0]) and 0<=spans[0][0]<spans[0][1]<=scene_n
            x,y=[lo+u*200 for u in spans[0]] if exact else (lo,hi)
            add(sid+'/unheard/'+ev,'explicitly-unheard-source-event',[x,y],dict(unheard=z,sound_plan=q['pin'],timing='EXACT_NATIVE_EVENT' if exact else 'WHOLE_EXACT_LOCAL_SCENE_NO_INFERRED_EVENT_TIME'),'Confirm the explicit event-specific reason for no separate sound at its source meaning; do not treat absence of narration or a quiet effect as whole-film silence.')
        for i,z in enumerate(doc['silences']):
            # Current mix_requirements uses exact native/sample-derived
            # reasoned intervals; float seconds are interpreted as declared
            # decimal only and refused if not integral on 48k sample grid.
            u,w=[Fraction(str(k))*48000 for k in z['t']];need(u.denominator==w.denominator==1 and 0<=u<w<=hi-lo and type(z.get('reason')) is str and z['reason'].strip(),'unresolved actual authored silence interval')
            add(sid+'/silence/'+str(i),'explicit-authored-silence',[lo+int(u),lo+int(w)],dict(silence=z,sound_plan=q['pin']),'Check the reasoned source-approved silence is not an unplanned dropout; do not import narration or an omitted effects bed into this exact interval.')
    nv=a['original_narrator'];need(d['original_narrator']==nv and (narrator is None)==(nv is None),'missing or invented global narrator review scope')
    if narrator is not None and chapter is not None:
        for q in chapter_narrator_duties(chapter[0],v,a,narrator):
            add(q['id'],q['kind'],q['samples'],q['source'],'Listen to this exact original independently reviewed chapter narrator word or deliberate gap once, synchronized to its canonical panel/source scene. Non-diegetic narrator only, no invented actor voice/lip sync.')
    elif narrator is not None:
        need(narrator['authority']=='CURRENT_APPROVED_ORIGINAL_GLOBAL_NARRATOR_ONLY_NO_MIX_OR_RELEASE' and all(narrator[k]==a[k] for k in ('source','reading','source_event','join_sha256','global_samples')) and narrator['original_audio']==nv['source_audio'] and narrator['original_pcm']['pcm_sha256']==nv['pcm_sha256'] and nv['once'] is True and nv['retime'] is False and nv['source_samples']==nv['destination_samples']==[0,total],'foreign approved original narrator PCM/clock')
        pr=narrator['projection'];need(pr['join_sha256']==join['join_sha256'] and pr['original_global_samples']==[0,total] and [z['scene'] for z in pr['scenes']]==[z['scene'] for z in a['scenes']],'foreign approved original narrator word/gap source projection')
        words=[];gaps=set();at=0
        for q,ar in zip(pr['scenes'],a['scenes']):
            sid=q['scene'];lo,hi=ar['global_samples'];need(q['original_samples']==[lo,hi] and q['local_samples']==[0,hi-lo] and q['source_units']==ar['source_units'],'foreign local original narrator timing/meaning')
            for x in q['original_narrator_fragments']:
                u,w=x['original_samples'];need(u==at and lo<=u<w<=hi and x['local_samples']==[u-lo,w-lo] and x['speaker'] is None and x['actor_mouth_authorized'] is False,'lost/overlapping/retimed or misattributed original narrator interval');at=w
                orig=x['original']
                if x['kind']=='NARRATOR_WORD':
                    i=orig['i'];need(type(i) is int and i==len(words),'missing/duplicate/reordered original narrator word');words.append(i)
                    add('narrator-word/'+str(i),'actual-original-narrator-word',[u,w],x,'Hear the exact original independently reviewed narrator word once, intelligible and synchronized to its source/canonical image meaning; no newly invented actor voice or lip sync.')
                else:
                    need(x['kind']=='NO_NARRATOR_SPEECH_GAP' and 'gap_source_ownership' in x,'unknown original narrator gap/word role')
                    k=(orig['id'],orig['shot_id']);need(k not in gaps,'duplicate original narrator gap');gaps.add(k)
                    add('narrator-gap/'+orig['id']+'/'+orig['shot_id'],'actual-original-narrator-gap',[u,w],x,'Preserve this precise original narrator gap and source ownership; it is not necessarily silence in the final mix, and no extra speech or duplicate word is allowed.')
            for x in q['source_speaker_obligations']:
                hold(x['status']=='NARRATOR_ONLY_NO_ACTOR_VOICE_REQUEST' and x['actor_mouth_authorized'] is False,'source diegetic speaker/meaning remains independently held')
                add(sid+'/source-speaker/'+x['source_event'],'source-speaker-narrator-only',x['global_editorial_action_window'],x,'Confirm the source speaker/action is visually represented as planned, while recap voice remains non-diegetic; no invented actual actor speech or lip synchronization.')
        need(at==total and words,'complete original narrator exact words and gaps required')
    else:
        if chapter is not None:need('narration_timing' not in chapter[0],'chapter reviewed original narrator omitted from final master')
        add('no-original-narrator','explicit-source-wordless',[0,total],dict(audio_admission=d['roles']['audio_admission'],wordless=True),'Confirm no invented narrator or unsupported actor voice; wordless is not an authorization for unexplained silence or missing source effects.')
    need(out and len({q['id'] for q in out})==len(out),'missing/duplicate exact whole-source final review duties')
    return out

def prior_defect(m,a,req):
    for v in m.d['verdicts']:
        if (v.get('artifact'),v.get('gate'),v.get('rule_version'),v.get('version'),v.get('fp'),v.get('verdict'))!=(a['id'],HUMAN,HUMAN_RULE,a['version'],a['fp'],'FAIL'):continue
        try:
            SEM.reviewer_allowed(m,req,v['by'],v['key_id'])
            if not m._signed(v,'reviewer',action='verdict',i=a['id'],gate=HUMAN,rule_version=HUMAN_RULE,finding='',decision='FAIL',evidence=v['evidence']):return v
        except (ValueError,KeyError,TypeError):continue
    return None

def request(c,m,rec,s,g,o,*,recorded=False):
    MA.active(REVIEW);_,ids=declared_scope(c.project,REVIEW,o,s,g,rec);by={rec[i][1]['kind']:i for i in ids};ai,oi,di=(by[k] for k in (MUX.ADMISSION,MUX.OUTPUT,MUX.DECODED));ap,op,dp=(pin(rec,i) for i in (ai,oi,di));d,D=read(rec,ai),read(rec,di)
    need(set(d['roles'])==set(MUX.BASE) and 'state_admission' in d['roles'],'new exact source global state role mandatory for final review')
    from world import chapter_global_state_admission as CS
    chapter_mode=d.get('origin')=='canonical-chapter-panels';base={k:p['id'] for k,p in d['roles'].items()};need(all(p==pin(rec,base[k]) and p['kind']==(CS.KIND if chapter_mode and k=='state_admission' else MUX.BASE[k]) for k,p in d['roles'].items()),'foreign exact current source global AV input role')
    exact_parents(rec,ai,base.values());exact_parents(rec,oi,[ai,*base.values()]);exact_parents(rec,di,[ai,oi,*base.values()])
    need(o['fps']==d['rate'][0] and d['source_event']==m.d['source']['event'] and d['source_scope_sha256']==SG.digest(m.source_scope()) and m.source_ok(),'foreign current exact source grant/final mixed rate')
    import gateset,policy
    from studio import lineage as LN
    rv=policy.POLICY['gates'][MUX.DECODED]['global-av-mux-decoded'];route=gateset.routed(MUX.DECODED,'global-av-mux-decoded')
    need(rv==MUX.rules(MUX.DECODED) and route and route[0] is MUX.gate,'wrong exact independent whole-source technical mixed decode gate')
    if recorded:
        hs=[st for st in c.project['stages'] if st.get('run')==['{py}',MUX.WORKER,MUX.DECODED] and st.get('makes')==[MUX.declaration(MUX.DECODED,di,o['fps'])] and not st.get('diagnostic')]
        need(len(hs)==1 and LN.proven(m,di,hs[0]),'current immutable actual global mixed decoder receipt missing')
        z=m.verdict(di,'global-av-mux-decoded',rv);live=z['evidence'] if z and z.get('tool')=='global-av-mux-decoded@'+gateset.ident(route[1]) and z.get('sha256')==dp['sha256'] and z.get('version')==dp['version'] and z.get('fp')==dp['fp'] and z.get('verdict')=='PASS' else None
    else:
        # Current local native, source, visual, audio, state, actual mixed
        # and independent decoded technical gates. Human final review is a
        # separate successor, never a waiver of those gate obligations.
        PC.approved(c,m,ids);live=gateset.witness_rows(m,di,dp['version'],dp['fp'],'global-av-mux-decoded',rv)
        hold(DA.approved_live(m,oi,'global-av-mux-output') and DA.approved_live(m,ai,'global-av-mux-admission'),'current actual whole-source mixed source admission/output missing')
    hold(isinstance(live,list) and len(live)==1,'actual current independent final mixed decoder witness missing')
    f=live[0];ev=f['evidence'];need(f['rule']=='GMUX-03' and f['verdict']=='PASS' and ev['kind']=='measured' and ev['checker']==MUX.WORKER and ev['checker_version']==rv and (ev['artifact'],ev['version'],ev['fingerprint'],ev['sha256'])==(di,dp['version'],dp['fp'],dp['sha256']),'foreign actual independent global AV decode witness')
    v,a,state=read(rec,base['visual_admission']),read(rec,base['audio_admission']),read(rec,base['state_admission']);si,ri=(d[k]['id'] for k in ('source','reading'))
    need(d['source']==pin(rec,si) and d['reading']==pin(rec,ri) and {si,ri}<=set(m._upstream(di)),'foreign original current normalized source/reader lineage')
    chapter=None
    if chapter_mode:
        from studio import chapter_global_source_scope as CG
        from gateset import Ctx
        sp=v['source_work'];ci=sp['id'];need(sp==pin(rec,ci) and sp['kind']==CG.KIND and ci in PC.selected(rec[base['visual_admission']][1]),'foreign exact selected canonical chapter global source role')
        go=CG.declaration(ci);CG.producer(c,ci,CG.WORKER,CG.MODE,go)
        with MA.stage_scope(m,c.project,CG.MODE,go):hold([x['verdict'] for x in CG.gate(Ctx(c.root,c.project,rec[ci][0],m=m,id=ci))]==['PASS'],'current actual canonical chapter source/clock/coverage review held')
        MA.active(REVIEW);cg=read(rec,ci);ni=cg['normalized']['id'];need(cg['source']==pin(rec,si) and cg['reading']==pin(rec,ri) and cg['normalized']==pin(rec,ni) and ni in m._upstream(ci),'foreign current chapter raw/normalized/independent reader cohort');source,reading=read(rec,ni),read(rec,ri);chapter=(cg,sp)
    else:source,reading=read(rec,si),read(rec,ri)
    nv=a['original_narrator'];narrator=None
    if nv is not None:
        n=nv['original_narrator']['id'];need(nv['original_narrator']==pin(rec,n) and n in PC.selected(rec[base['audio_admission']][1]),'foreign/guard-only original narrator source');narrator=read(rec,n)
    soundplans=[]
    for q in a['scenes']:
        li=q['local_effects_master']['id'];mi=q['native_motion']['id'];need(q['local_effects_master']==pin(rec,li) and q['native_motion']==pin(rec,mi) and li in PC.selected(rec[base['audio_admission']][1]),'foreign local approved effects/motion source')
        lm=read(rec,li);p=lm['master']['roles']['sound_plan'];sp=p['id'];pp=pin(rec,sp)
        need(sp in PC.selected(rec[li][1]) and pp['kind']=='sound-plan' and p=={k:pp[k] for k in ('id','version','sha256')}|{'fingerprint':pp['fp']} and mi in PC.selected(rec[sp][1]),'foreign/guard-only exact approved local source sound plan')
        soundplans.append(dict(scene=q['scene'],pin=pp,plan=read(rec,sp),motion=read(rec,mi),master=q['local_effects_master']))
    U=units(d,D,dp,op,ap,v,a,state,source,reading,narrator,soundplans,chapter)
    return dict(**({**{k:d[k] for k in CHAPTER_KEYS},**({k:chapter[0][k] for k in ('narration_timing','narration_clock_binding','original_narrator_clock_verified')} if 'narration_timing' in chapter[0] else {})} if chapter_mode else {}),format=HUMAN_RULE,project=m.project,source_scope_sha256=d['source_scope_sha256'],source_event=d['source_event'],source=d['source'],reading=d['reading'],join_sha256=d['join_sha256'],source_work=v['source_work'],roles=d['roles'],state_recurrence_review=d['state_recurrence_review'],admission=ap,decoded=dp,mixed_output=op,rate=o['fps'],size=d['size'],frames_n=d['frames_n'],frames_sha256=d['frames_sha256'],global_samples=d['global_samples'],global_native_range=d['global_native_range'],pcm_sha256=d['pcm_sha256'],measurement_sha256=SEM.sha(D['measurement']),decoded_witness_sha256=SEM.sha(live),units=U,excluded_owners=SEM.owners(m,di,policy.POLICY),authority='EXACT_ACTUAL_WHOLE_SOURCE_MIXED_PLAYBACK_REVIEW_WORK_ORDER_ONLY',approved=False,release=False)

def consume(m,a,req):
    need(prior_defect(m,a,req) is None,'prior independently verified mixed playback defect requires changed retake')
    v=m.verdict(a['id'],HUMAN,HUMAN_RULE);hold(v is not None,'actual independent whole-source mixed playback review missing')
    SEM.reviewer_allowed(m,req,v['by'],v['key_id']);need(v['verdict'] in ('PASS','FAIL','NEEDS REVIEW') and not m._signed(v,'reviewer',action='verdict',i=a['id'],gate=HUMAN,rule_version=HUMAN_RULE,finding='',decision=v['verdict'],evidence=v['evidence']),'invalid exact actual mixed playback independent signature')
    rows=[x['observation'] for x in v['evidence']];E=SEM.validate_observations(req,rows);clean=lambda x:{k:y for k,y in x.items() if k!='finding'}
    need([clean(x) for x in v['evidence']]==E,'independent source/actual mixed response stale or foreign')
    need(v['verdict']==('FAIL' if any(z['verdict']=='FAIL' for z in rows) else 'NEEDS REVIEW' if any(z['verdict']=='NEEDS REVIEW' for z in rows) else 'PASS'),'actual independent final playback verdict differs from complete reviewed duties')
    need(v['verdict']!='FAIL','actual mixed playback defect requires changed retake');hold(v['verdict']=='PASS','uncertain actual final mixed playback remains independently held')
    keys=('source','reading','source_event','source_scope_sha256','source_work','join_sha256','roles','state_recurrence_review','admission','decoded','mixed_output','size','frames_n','frames_sha256','global_samples','global_native_range','pcm_sha256','measurement_sha256')
    return dict(**({k:req[k] for k in (*CHAPTER_KEYS,*(['narration_timing','narration_clock_binding','original_narrator_clock_verified'] if 'narration_timing' in req else []))} if req.get('origin')=='canonical-chapter-panels' else {}),format=rules(REVIEW),authority='CURRENT_INDEPENDENT_ACTUAL_WHOLE_SOURCE_MIXED_PLAYBACK_REVIEW_ONLY',**{k:req[k] for k in keys},rate=[req['rate'],1],request_sha256=SEM.sha(req),review_sha256=SEM.sha(v),review_event=v['event'],reviewer=v['by'],reviewer_key_id=v['key_id'],reviewed_units=len(rows),unit_roster_sha256=SEM.sha(req['units']),actual_full_mixed_playback_reviewed=True,actual_final_aggregate_review=True,owner_release_required=True,production_release=False)

def submit(c,m,rec,s,g,o,expected,rows,reviewer):
    need(isinstance(reviewer,SG.Signer),'explicit actual enrolled independent reviewer signer required');req=request(c,m,rec,s,g,o,recorded=True)
    need(req==expected,'stale exact whole-source final mixed playback work order')
    a=rec[req['decoded']['id']][1];SEM.reviewer_allowed(m,req,reviewer.principal,reviewer.id);need(prior_defect(m,a,req) is None,'unchanged actual mixed playback defect requires retake')
    E=SEM.validate_observations(req,rows);v='FAIL' if any(x['verdict']=='FAIL' for x in rows) else 'NEEDS REVIEW' if any(x['verdict']=='NEEDS REVIEW' for x in rows) else 'PASS'
    snap=copy.deepcopy(m.d);stamp=SG.stamp(m.trust)
    with m._tx():
        need(m.d==snap and m.source_ok() and SG.stamp(m.trust)==stamp and request(c,m,rec,s,g,o,recorded=True)==req,'current source/manifest/reviewer trust changed')
        m._record(a['id'],HUMAN,v,E,HUMAN_RULE,'manual-independent-global-final-mixed-playback',reviewer);z=m.verdict(a['id'],HUMAN,HUMAN_RULE);need(not m._signed(z,'reviewer',action='verdict',i=a['id'],gate=HUMAN,rule_version=HUMAN_RULE,finding='',decision=v,evidence=z['evidence']),'actual independent final mixed playback signature refused')
    return dict(format=HUMAN_RULE,request_sha256=SEM.sha(req),decoded=req['decoded'],verdict=v,review_event=z['event'],machine_gate_approved=False,production_release=False)

def complete(visual,records):
    """Exact all rates reviewed separately; same-source pixels/PCM identity
    and no singleton review, no reused delivery rate or final release."""
    need(type(records) is list and len(records)==3,'exact every 24/48/60 reviewed mixed playback required')
    seen={};used=set();common=None
    for pin0,d in records:
        V.fullpin(pin0,REVIEW);r=d['rate'][0];need(type(r) is int and r in V.RATES and d['rate']==[r,1] and r not in seen and d['format']==rules(REVIEW) and d['authority']=='CURRENT_INDEPENDENT_ACTUAL_WHOLE_SOURCE_MIXED_PLAYBACK_REVIEW_ONLY' and d['actual_full_mixed_playback_reviewed'] is d['actual_final_aggregate_review'] is d['owner_release_required'] is True and d['production_release'] is False,'foreign/duplicate or unreviewed delivery rate')
        q={k:d[k] for k in ('source','reading','source_event','source_scope_sha256','source_work','join_sha256','global_samples','global_native_range','size','pcm_sha256','state_recurrence_review')}
        if d.get('origin')=='canonical-chapter-panels':
            ks=(*CHAPTER_KEYS,*(['narration_timing','narration_clock_binding','original_narrator_clock_verified'] if 'narration_timing' in visual else []));need(all(d[k]==visual[k] for k in ks) and ('narration_timing' in d)==('narration_timing' in visual),'foreign canonical chapter all-rate source/clock cohort');q.update({k:d[k] for k in ks})
        elif visual.get('origin')=='canonical-chapter-panels':raise ValueError('typed final review cannot satisfy chapter source all-rate aggregate')
        q['common_roles']={k:p for k,p in d['roles'].items() if k in ('state_admission','visual_admission','audio_admission','audio_master','audio_pcm')}
        need(set(q['common_roles'])=={'state_admission','visual_admission','audio_admission','audio_master','audio_pcm'} and all(q[k]==visual[k] for k in ('source','reading','source_event','source_work','join_sha256','global_samples','global_native_range')) and q['size']==visual['canvas'],'foreign source global state/clock/visual input')
        if common is None:common=q
        need(common==q,'three actual final mixed rates have different source/state/audio/mix clock')
        k=str(r);need(d['frames_n']==visual['rates'][k]['frames'] and d['frames_sha256']==visual['rates'][k]['ordered_frame_roster_sha256'] and Fraction(d['frames_n'],r)==Fraction(d['global_samples'][1],48000),'foreign exact reviewed final delivery-rate frame/sample identity')
        for p0,kind in ((d['admission'],MUX.ADMISSION),(d['decoded'],MUX.DECODED),(d['mixed_output'],MUX.OUTPUT)):V.fullpin(p0,kind)
        for k,t0 in (('visual_master',MUX.V_MASTER),('visual_clip',MUX.V_CLIP),('visual_review',MUX.V_REVIEW)):V.fullpin(d['roles'][k],t0)
        refs={pin0['id'],d['admission']['id'],d['decoded']['id'],d['mixed_output']['id'],*(d['roles'][k]['id'] for k in ('visual_master','visual_clip','visual_review'))}
        need(len(refs)==7 and not refs&used and type(d['reviewed_units']) is int and d['reviewed_units']>0 and all(PC.hx(d[k]) for k in ('request_sha256','review_sha256','unit_roster_sha256','measurement_sha256')),'foreign/aliased actual independent per-rate playback evidence')
        used|=refs;seen[r]=dict(review=pin0,admission=d['admission'],decoded=d['decoded'],mixed_output=d['mixed_output'],rate=d['rate'],frames_n=d['frames_n'],frames_sha256=d['frames_sha256'],review_event=d['review_event'],review_sha256=d['review_sha256'],units_sha256=d['unit_roster_sha256'],measurement_sha256=d['measurement_sha256'])
    need(set(seen)==set(V.RATES),'missing exact required independently reviewed delivery rate')
    return dict(format=rules(COMPLETE),authority='CURRENT_ALL_RATE_INDEPENDENT_WHOLE_SOURCE_AV_PLAYBACK_REVIEW_ONLY_NO_RELEASE',**common,rates={str(i):seen[i] for i in sorted(seen)},all_rates_independently_reviewed=True,owner_release_required=True,production_release=False)

def derive(c,m,rec,s,g,mode,o):
    MA.active(mode);_,ids=declared_scope(c.project,mode,o,s,g,rec)
    if mode==REVIEW:
        req=request(c,m,rec,s,g,o);return consume(m,rec[req['decoded']['id']][1],req)
    PC.approved(c,m,ids);records=[];vi=None
    for i in ids:
        hold(DA.approved_live(m,i,'global-final-playback-review'),'current exact independent mixed playback review missing');d=read(rec,i);p=pin(rec,i);exact_parents(rec,i,[d['admission']['id'],d['decoded']['id'],d['mixed_output']['id']])
        need(all(d[k]==pin(rec,d[k]['id']) for k in ('admission','decoded','mixed_output')) and all(d['roles'][k]==pin(rec,d['roles'][k]['id']) for k in ('state_admission','visual_admission','audio_admission','audio_master','audio_pcm')),'foreign exact current global mixed source/review role')
        if vi is None:vi=d['roles']['visual_admission']['id']
        need(vi==d['roles']['visual_admission']['id'] and d['source_event']==m.d['source']['event'] and d['source_scope_sha256']==SG.digest(m.source_scope()) and m.source_ok(),'foreign current source grant or visual admission')
        records.append((p,d))
    return complete(read(rec,vi),records)
def stage_metadata(m,root,project,s,g,output,declared,*,mode,approved_media=False):
    need(approved_media is True,'explicit separate signed private whole-source mixed playback evidence scope required');MA.active(mode);MA.require(m,project,mode,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);d=derive(c,live,rec,s,g,mode,declared);CW.snapshot_same(live,c,rec,s,g);b=W.canon(d)+b'\n';W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:CW.snapshot_same(live,c,rec,s,g);need(f.read_bytes()==b,'actual current final review metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as REC
    return REC.build(mode,False,declared,b,rec,s,g)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='TSGF-01' if mode==REVIEW else 'TSGF-02'
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current independent actual source-global final mixed playback; exact complete all-rate review only and owner release separate',evidence=dict(kind='reviewed' if v=='PASS' else 'declared' if v=='NEEDS REVIEW' else 'measured',source='actual decoded global mixed media and independent enrolled human source review; no automatic release',checker=WORKER,checker_version=rules(mode),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in MODES and a['draft'] is False,'wrong actual final whole-source review kind');MA.active(mode);o=RO.declared_output(c.project,c.id,mode);need(o==declaration(mode,c.id,o.get('fps')),'wrong exact final playback declaration');MA.require(c.m,c.project,mode,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st,_=declared_scope(c.project,mode,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign actual final whole-source review output')
        d=derive(c,m,rec,s,g,mode,o);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'stale or foreign exact current final whole-source review')
        return row('PASS','current complete independent exact mixed playback review; no generic release authority')
    except (PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id=i,family='source-global-final-playback',department='final',purpose=p,applies_to=['studio'],inputs=[MUX.ADMISSION,MUX.OUTPUT,MUX.DECODED,REVIEW],unit='artifact',tolerance='complete source/scene/sample/frame scope, distinct actual enrolled human playback review at every rate',tolerance_source='current approved original source and exact independently decoded mixed global AV media',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='no actual independently enrolled final mixed media or independent global playback review available',faults=['scene_global_final_review:test_two_source_exact_final_duties','scene_global_final_review:test_all_rate_aggregate_and_missing_review','chapter_final_playback_scope:test_two_canonical_source_state_visual_and_mixed_review_contracts','chapter_final_playback_scope:test_two_exact_chapter_measured_source_clocks_and_original_narrator_duties']) for i,p in [('TSGF-01','current independent actual mixed global final playback'),('TSGF-02','complete exact all-rate final mixed playback review')]]

def main(argv=None):
    """Actual manual work-order / submit entry point. Exact existing signed
    private stage grant required before reading any predecessor/clip hash.
    This CLI never invokes a codec, renders, reviews media automatically or
    grants release. Reviewer supplies observations after actual playback."""
    import argparse,json,sys
    from studio import production_launch as PL,run as RUN
    import gateset
    q=argparse.ArgumentParser(description=__doc__);sub=q.add_subparsers(dest='action',required=True)
    for cmd in ('request','submit'):
        p=sub.add_parser(cmd)
        for k in ('project','project-sha256','manifest','manifest-sha256','authorization','authorization-sha256','review-stage'):p.add_argument('--'+k,required=True)
        p.add_argument('--tools');p.add_argument('--tools-sha256')
        if cmd=='submit':
            for k in ('request','request-sha256','observations','observations-sha256','reviewer-principal','reviewer-key'):p.add_argument('--'+k,required=True)
    n=q.parse_args(argv)
    try:
        pp,raw=PL.pinned(n.project,n.project_sha256);P=PL.PC.strict(raw);mp,mraw=PL.pinned(n.manifest,n.manifest_sha256,pp.parent)
        doc=PL.PC.strict(PL.pinned(n.authorization,n.authorization_sha256,pp.parent)[1]);need((n.tools is None)==(n.tools_sha256 is None),'exact codec tools document and pin together required')
        tools=PL.PC.strict(PL.pinned(n.tools,n.tools_sha256,pp.parent)[1]) if n.tools is not None else None
        MA.ordinary_scene_graph_before_read(P,raw,doc,tools,RUN.coordinator_mode,RUN.MEDIA_MODES)
        m=Manifest(mp,project=P['name'],trust=SG.PINNED);hs=[st for st in P['stages'] if st.get('id')==n.review_stage and RUN.coordinator_mode(st)==REVIEW]
        need(len(hs)==1 and not hs[0].get('diagnostic') and len(hs[0]['makes'])==1 and pp.read_bytes()==raw and mp.read_bytes()==mraw,'exact current review stage/project/manifest required')
        st=hs[0];o=st['makes'][0]
        with MA.scope(doc,raw,tools,RUN.coordinator_mode,RUN.MEDIA_MODES,pp):
            with MA.stage_scope(m,P,REVIEW,o):
                live,c,rec=TREE.selected_tree(m,RUN.R,P,st['inputs'],[]);declared_scope(P,REVIEW,o,st['inputs'],[],rec)
                req=request(c,live,rec,st['inputs'],[],o,recorded=True)
                if n.action=='request':out=req
                else:
                    req0=PL.PC.strict(PL.pinned(n.request,n.request_sha256,pp.parent)[1]);obs=PL.PC.strict(PL.pinned(n.observations,n.observations_sha256,pp.parent)[1]);need(req==req0,'stale whole-source mixed playback reviewer packet')
                    reviewer=SG.Signer(n.reviewer_key,n.reviewer_principal);out=submit(c,live,rec,st['inputs'],[],o,req0,obs,reviewer)
        print(json.dumps(out,indent=1));return 0
    except (Exception,SystemExit) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:300],production_release=False)));return 3
if __name__=='__main__':raise SystemExit(main())
