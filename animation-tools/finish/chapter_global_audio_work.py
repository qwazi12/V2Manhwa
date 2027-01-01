"""Exact canonical chapter acoustic and original-narrator work, not audio.

The chapter source scope is a natural editorial proposal, never a measured
narrator clock. This diagnostic does not use the typed-story assembly or
promote a scene-local effect, acoustic receiver, voice or source alignment.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from studio import chapter_global_source_scope as C,media_authority as MA,role_output as RO
from motion import worker as W
from finish import production_cels as PC,production_cel_worker as CW,speech_performance as SP
from world import precipitation_coordinator as TREE
KIND=MODE='chapter-global-audio-work'
RULES=KIND+'-1';WORKER='finish/chapter_global_audio_work.py'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid exact chapter acoustic source work ID')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))

def roles(kinds):
    return Counter(kinds)==Counter({C.KIND:1,'audio-intent':1})

def scope(source,sourcepin,intent,intentpin,plans,intent_raw=None):
    """Pure metadata from exact CGSS and original source plan bytes.
    Numerical fixture control does not prove approval or voice.
    """
    C.docpin(source,sourcepin,C.KIND)
    need(source['scope_sha256']==C.X.sha({k:v for k,v in source.items() if k!='scope_sha256'}),'invalid sealed current canonical chapter source scope')
    if intent_raw is not None:need(type(intent_raw) is bytes and W.exact_json(intent_raw,'chapter audio intent')==intent and intentpin['sha256']==W.sha(intent_raw),'foreign original chapter audio intent bytes')
    else:need(intentpin['kind']=='audio-intent' and intentpin['sha256'] in (W.sha(W.canon(intent)),W.sha(W.canon(intent)+b'\n')),'foreign original chapter audio intent bytes')
    need(intentpin['kind']=='audio-intent','foreign original chapter audio role')
    need(source['format']==C.RULES and source['origin']=='canonical-chapter-panels' and source['authority']=='EXACT_CANONICAL_CHAPTER_EDITORIAL_SOURCE_ONLY_NOT_NARRATOR_OR_AV_APPROVAL' and source['production_release'] is False and source['narration_timing_verified'] is False and source['physical_verified'] is False and source['visual_verified'] is False and source['clock']['authority']=='NEW_NATURAL_LOCAL_PROPOSAL_NOT_MEASURED_NARRATION','foreign or falsely approved chapter source clock')
    need(intent.get('format')=='audio-intent-1' and intent.get('narration') in ('spoken','wordless') and type(intent.get('reason')) is str and intent['reason'].strip() and intent.get('effects') is True and 'mix_requirements' not in intent,'exact explicit original global audio intent; no inferred mix')
    n=source['global_frames'][1];N=n*2000
    need(type(n) is int and n>0 and source['global_frames']==[0,n] and source['global_native_range']==[0,n*10] and source['global_samples']==[0,N] and source['exports']=={str(r):n*r//24 for r in C.RATES} and all(n*r%24==0 for r in C.RATES),'foreign canonical chapter natural native/sample clock')
    need(type(plans) is list and len(plans)==len(source['scenes'])>=1,'missing exact canonical chapter local source plans')
    rows=[];cursor=0;seen=set();panels=[];units=[];events=[]
    spoken=intent['narration']=='spoken'
    for s,p in zip(source['scenes'],plans):
        need(set(p)=={'pin','doc'} and p['pin']==s['plan'],'foreign exact chapter local plan role')
        P=p['doc'];C.docpin(P,p['pin'],'plan-2',False)
        need(P['plan_sha256']==s['local_plan_sha256'] and P['format']=='plan-2' and not P['unresolved'] and [x['event'] for x in P['actions'] if x['role']=='told']==s['source_events'] and [x['id'] for x in P['source']['units']]==s['source_units'],'foreign exact original chapter local events/units')
        a,b=s['global_frames'];lo,hi=s['global_native_range'];u,v=s['global_samples'];need(a==cursor<b<=n and [lo,hi]==[a*10,b*10] and [u,v]==[a*2000,b*2000] and s['local_samples']==[0,v-u] and s['local_native_range']==[0,hi-lo] and s['local_terminal_i']==hi-lo and P['timing']['frames']==b-a and s['exports']=={str(r):[a*r//24,b*r//24] for r in C.RATES},'incorrect exact chapter local/global audio ownership')
        need(not seen&{s['scene'],p['pin']['id']} and set(s['source_panels']).isdisjoint(panels) and set(s['source_events']).isdisjoint(events) and set(s['source_units']).isdisjoint(units),'duplicate scene, source event/panel or source unit ownership')
        seen.update([s['scene'],p['pin']['id']]);cursor=b;panels.extend(s['source_panels']);units.extend(s['source_units']);events.extend(s['source_events'])
        # All source speech is explicit and independent of narrator. Unknown
        # treatment remains HOLD; no guessed speaker audio or lips.
        try:speech=SP.treatment(P,intent);speech_hold=bool(speech['events'] and speech['mode']!='narrator_only')
        except ValueError:
            speech=dict(mode='HOLD_SOURCE_SPEECH_TREATMENT',events=SP.roster(P),audio_authority='NONE');speech_hold=True
        event_duties=[]
        for e in s['source_events']:
            acts=[x for x in P['actions'] if x['role']=='told' and x['event']==e];need(len(acts)==1,'exact local chapter event ownership missing')
            act=acts[0];win=P['timing']['actions'][act['id']]['f'];x,y=win
            need(type(x) is type(y) is int and 0<=x<y<=b-a,'invalid source local action timing')
            event_duties.append(dict(event=e,action=act['id'],source_unit=act['unit'],source_provenance=act['prov'],local_plan_frames=win,global_natural_frames=[a+x,a+y],global_natural_samples=[u+x*2000,u+y*2000],actual_sound_required=None,actual_sound_emitter=None,actual_sound_receiver=None,actual_cue_samples=None,actual_silence=None,authority='SOURCE_ACTION_WINDOW_ONLY_INDEPENDENT_NATIVE_ACOUSTIC_WORK_REQUIRED'))
        rows.append(dict(scene=s['scene'],canonical_location=s['canonical_location'],source_units=s['source_units'],source_events=s['source_events'],source_panels=s['source_panels'],source_panel_roles=s['source_panel_roles'],source_action_map=s['source_action_map'],source_shots=s['source_shots'],ordinary_plan=s['plan'],runtime=s['runtime'],metric_return=s['metric_return'],global_natural_frames=[a,b],global_natural_native=[lo,hi],global_natural_samples=[u,v],local_natural_samples=[0,v-u],source_speech=speech,source_speech_held=speech_hold,event_acoustic_work=event_duties,local_narrator_source=None,local_narrator_copy_authorized=False,actual_local_effects_master=None,actual_audio_verified=False))
    need(cursor==n and panels==source['canonical_panels'] and units==source['source_units'] and events==source['source_events'] and set(panels).isdisjoint(source['credit_only_panels']),'incomplete canonical story-panel/audio work coverage')
    cuts=[]
    need(len(source['cuts'])==len(rows)-1,'foreign chapter cuts')
    for a,b,c in zip(rows,rows[1:],source['cuts']):
        need(c['from_scene']==a['scene'] and c['to_scene']==b['scene'] and c['global_sample']==a['global_natural_samples'][1]==b['global_natural_samples'][0] and c['global_native_i']*200==c['global_sample'] and c['diegetic_elapsed'] is None and c['transport'] is None and c['actual_transition_verified'] is False,'foreign editorial acoustic cut or invented transport')
        cut=dict(c,id='chapter-cut:'+c['from_scene']+':'+c['to_scene'],native_tick=c['global_native_i'],origin='canonical-chapter-panels')
        cuts.append(dict(source_cut=cut,previous_bed_reused=False,tail_carry_authorized=False,actual_acoustic_continuity=None,actual_boundary_listening_verified=False))
    narrator=dict(policy='EXACT_ONE_ORIGINAL_GLOBAL_NON_DIEGETIC_NARRATOR_REQUIRED_NOT_LOCAL_VOICE' if spoken else 'EXPLICIT_NO_GLOBAL_NARRATOR_NOT_SCENE_SILENCE',actual_original_audio=None,actual_narrator_review=None,independent_alignment=None,measured_clock=None,physical_elapsed=None,copy_once_when_approved=spoken)
    holds=['CHAPTER_LOCAL_EFFECTS_ONLY_APPROVED_SOURCE_AND_NATIVE_ACOUSTIC_WORK_REQUIRED','ACTUAL_CUE_RECEIVER_ASSET_RIGHTS_LOCAL_LISTENING_REQUIRED','INDEPENDENT_GLOBAL_AUDIO_BOUNDARY_AND_FINAL_LISTENING_REQUIRED']
    if spoken:holds+=['MEASURED_CANONICAL_CHAPTER_NARRATION_CLOCK_AND_SOURCE_WORD_GAP_REVIEW_REQUIRED','REBUILD_LOCAL_METRIC_RUNTIME_AND_ALL_AUDIO_VISUAL_CLOCKS_IF_MEASURED_SCHEDULE_DIFFERS']
    if any(s['source_speech_held'] for s in rows):holds+=['SEPARATE_DIEGETIC_OR_SILENT_SOURCE_SPEECH_REVIEW_REQUIRED']
    return dict(format=RULES,authority='CANONICAL_CHAPTER_AUDIO_WORK_ONLY_NATURAL_NOT_MEASURED',chapter_scope=sourcepin,source_work=sourcepin,metric_work=source['source_work'],join_sha256=source['scope_sha256'],origin='canonical-chapter-panels',**{k:source[k] for k in ('source','normalized','reading','chapter_record','source_event','series','chapter','request_sha256','source_scene_scope_sha256','schedule_sha256','global_frames','global_native_range','global_samples','exports','canonical_panels','credit_only_panels')},global_audio_intent=intentpin,sample_rate=48000,global_narration=intent['narration'],narrator=narrator,scenes=rows,cuts=cuts,holds=holds,actual_narrator_verified=False,actual_global_audio_verified=False,production_release=False)

def measured_timing_compatibility(source,sourcepin,work,q,S,R,text,aligned,timing):
    """Exact future measured chapter fit comparison, no measured audio claim.
    Replays the planner's complete independent timing proposal and never
    aliases an earlier natural local plan or adopts a different clock.
    """
    try:from narration import chapter_scene_timing as T
    except ImportError as e:raise PC.Hold('canonical chapter measured timing producer unavailable; no narrator admission') from e
    C.docpin(source,sourcepin,C.KIND)
    need(source['scope_sha256']==C.X.sha({k:v for k,v in source.items() if k!='scope_sha256'}) and work['format']==RULES and work['global_narration']=='spoken' and work['chapter_scope']==sourcepin and work['join_sha256']==source['scope_sha256'] and work['global_samples']==source['global_samples'] and work['actual_narrator_verified'] is False and work['production_release'] is False,'foreign chapter spoken acoustic work')
    need(q['request_sha256']==source['request_sha256'] and timing['source_schedule_sha256']==source['schedule_sha256'] and timing['format']==T.FORMAT and timing['actual_pcm_verified'] is False and timing['independent_narrator_review_verified'] is False and timing['production_release'] is False,'foreign chapter measured timing proposal, or false media approval')
    need(T.verify(q,S,R,text,aligned,timing)==timing,'stale exact canonical chapter timing fit')
    need([x['scene'] for x in source['scenes']]==[x['scene'] for x in work['scenes']]==[x['scene'] for x in timing['scenes']],'foreign measured chapter scene partition')
    out=[];clock_match=True;plan_match=True
    for s,w,r in zip(source['scenes'],work['scenes'],timing['scenes']):
        need(s['source_panels']==r['source_panels']==w['source_panels'] and s['local_plan_sha256']==r['natural_plan_sha256'] and s['plan']==w['ordinary_plan'] and [x['event'] for x in r['retimed_plan']['actions'] if x['role']=='told']==s['source_events']==w['source_events'],'foreign measured chapter panel/plan/action scope')
        a=s['global_samples'];b=r['global_pcm_samples'];cm=a==b and s['local_native_range']==r['local_native_range'] and s['global_native_range']==r['global_native_range'];pm=s['local_plan_sha256']==r['retimed_plan']['plan_sha256'];clock_match&=cm;plan_match&=pm
        out.append(dict(scene=s['scene'],natural_ordinary_plan=s['plan'],natural_plan_sha256=s['local_plan_sha256'],proposed_retimed_plan_sha256=r['retimed_plan']['plan_sha256'],natural_global_samples=a,measured_proposal_global_samples=b,clock_identical=cm,plan_identical=pm,original_word_range=r['original_word_range'],original_fragments_sha256=W.sha(W.canon(r['fragments'])),requires_refit=not (cm and pm)))
    need(clock_match==(source['global_samples']==timing['global_pcm_samples'] and all(x['clock_identical'] for x in out)),'foreign chapter timing terminal clock')
    return dict(format='chapter-audio-timing-compatibility-1',chapter_scope=sourcepin,join_sha256=source['scope_sha256'],chapter_timing_sha256=timing['timing_sha256'],alignment_sha256=timing['alignment_sha256'],source_event=source['source_event'],natural_global_samples=source['global_samples'],measured_proposal_global_samples=timing['global_pcm_samples'],sample_rate=48000,scenes=out,clock_identical=clock_match,plan_identical=plan_match,requires_source_local_metric_runtime_motion_sound_visual_refit=not (clock_match and plan_match),actual_pcm_verified=False,independent_narrator_review_verified=False,actual_audio_admission=False,production_release=False,status='HOLD_CURRENT_INDEPENDENT_ORIGINAL_NARRATOR_PCM_AND_REVIEW_REQUIRED' if clock_match and plan_match else 'HOLD_REBUILD_SOURCE_LOCAL_CLOCK_AND_PLAN_BEFORE_ANY_AUDIO_OR_VISUAL_ADMISSION')

def declared_scope(project,o,s,g,rec):
    ids=[i for i in s if rec[i][1]['kind']!='code']
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(o==declaration(o['id']) and len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])==set(ids) and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact diagnostic chapter acoustic work selected roles')
    return hits[0]

def derive(m,c,rec,s,g,*,mode=MODE):
    need(mode in (MODE,'chapter-local-audio-work'),'foreign chapter acoustic source rederivation mode');MA.active(mode)
    ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()) and m.source_ok(),'exact current approved chapter source and original audio intent')
    PC.approved(c,m,ids)
    ci=next(i for i in ids if rec[i][1]['kind']==C.KIND);ai=next(i for i in ids if rec[i][1]['kind']=='audio-intent')
    from gateset import Ctx
    from gates import voice
    with MA.stage_scope(m,c.project,C.MODE,C.declaration(ci)):
        F=C.gate(Ctx(c.root,c.project,rec[ci][0],m=m,id=ci));PC.wait([(x['rule'],x['verdict']) for x in F]==[('CGSS-01','PASS')],'actual independent current chapter source gate held')
    MA.active(mode)
    need([i for i,a in m.d['artifacts'].items() if a['kind']=='audio-intent']==[ai] and not PC.selected(rec[ai][1]) and not PC.guarded(rec[ai][1]),'exact one original given chapter audio intent')
    f=voice.intent(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai));need(f and f[0]['rule']=='NAR-01' and f[0]['verdict']=='PASS','original chapter source audio intent refused')
    d=C.read(rec,ci);need(d['source_event']==m.d['source']['event'] and d['current_source_scope_verified'] is True and d['source_panel_coverage_verified'] is True,'canonical chapter source panel coverage held')
    selected=set(PC.selected(rec[ci][1]));p=[]
    for q in d['scenes']:
        i=q['plan']['id'];need(i in selected and C.pin(rec,i)==q['plan'],'foreign or guard-only chapter local plan')
        p.append(dict(pin=C.pin(rec,i),doc=C.read(rec,i)))
    return scope(d,C.pin(rec,ci),C.read(rec,ai),C.pin(rec,ai),p,rec[ai][0].read_bytes())

def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit separately signed private chapter acoustic metadata scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec)
    d=derive(live,c,rec,s,g);raw=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.d==live.d,'canonical chapter sound scope changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'chapter audio work bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,True,declared,raw,rec,s,g)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact chapter natural source acoustic work, actual measured narration/native audio/listening still held',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current chapter source coverage, ordinary local plan and explicit original audio intent',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is True,'distinct draft chapter audio work required');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale canonical chapter acoustic artifact')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);need(rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==Path(o['path']).parts and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign exact chapter acoustic output path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'chapter audio work differs from exact replay')
        return [row('CGAW-01','PASS','exact source-only chapter acoustic work'),row('CGAW-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('CGAW-01','NEEDS REVIEW',e)]
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:return [row('CGAW-01','FAIL',e)]

REGISTRY=[dict(id=i,family=KIND,department='sound',purpose=p,applies_to=['studio'],inputs=[C.KIND,'audio-intent'],unit='artifact',tolerance='exact chapter source panels/events/local natural clock; no audio inference',tolerance_source='current independently approved canonical chapter source and original explicit audio intent',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent source approval and measured narrator/native audio not supplied; pure numerical controls are not production proof',faults=['chapter_global_audio_work:test_exact_canonical_source_and_clock','chapter_global_audio_work:test_no_scope','chapter_global_audio_work:test_registered_diagnostic_route_and_raw_guard_table']) for i,p in [('CGAW-01','exact complete chapter acoustic source ownership'),('CGAW-02','actual chapter narrator, local acoustic cues and mixing independently held')]]
