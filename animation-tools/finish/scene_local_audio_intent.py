"""Approved-source symbolic local effects scope; never an audio-intent alias.

Original global narrator belongs to the whole source clock exactly once.
This successor can be non-draft because it derives only from actual approved
source semantics, not from draft motion/audio/visual outputs. It authorizes
neither PCM access nor sound synthesis, mixing, voice or acoustic claims.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from motion import scene_runtime as RT,worker as W
from studio import media_authority as MA,role_output as RO
from world import precipitation_coordinator as TREE
from finish import speech_performance as SP,production_cels as PC,production_cel_worker as CW
from gates import voice
WORKER='finish/scene_local_audio_intent.py';KIND=MODE='approved-scene-local-audio-intent';RULES=KIND+'-1'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid exact local audio scope id')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return Counter(kinds)==Counter({RT.PLAN:1,'audio-intent':1})

def scope(source,reading,plan,pp,intent,ip):
    """Exact documentary local audio partition from original source plan."""
    need(plan['format']==RT.rules(RT.PLAN) and plan['authority']=='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY' and plan['production_release'] is False and plan['physical_state_verified'] is False,'wrong current local source plan envelope')
    r=plan['scope'];sid=r['scene'];from plan import story_scene_assembly as SA,story_scene_jobs as J,story_scene_join as JOIN
    a=SA.compile(source,reading);j=J.compile(source,reading,a);join=JOIN.compile(source,reading,a,j);s=next(x for x in a['scenes'] if x['id']==sid);job=next(x for x in j['scenes'] if x['scene']==sid)
    P=s['plan'];lo,hi=job['window']['native_range'];need(P==r['plan'] and s['scene_sha256']==r['source_projection_sha256'] and r['source_units']==job['source_units'] and r['source_events']==job['source_events'] and r['location']==job['location'] and r['global_frames']==s['global_frames'] and r['local_native_range']==[lo,hi],'foreign current local source scene or editorial clock')
    need(pp['kind']==RT.PLAN and ip['kind']=='audio-intent' and intent.get('format')=='audio-intent-1' and intent.get('narration') in ('spoken','wordless') and intent.get('effects') is True and isinstance(intent.get('reason'),str) and intent['reason'].strip(),'exact explicit original global audio intent required')
    need('mix_requirements' not in intent,'global authored mix scope requires exact independent local projection; no omission')
    speech=SP.treatment(P,intent)
    # This is a local effects-only lane, not a rewriting of the global
    # narrator intent to wordless. Actual actor speech remains separate.
    held=speech['mode'] not in ('narrator_only','no_source_speech') or bool(speech['events'] and speech['mode']!='narrator_only')
    return dict(format=RULES,authority='CURRENT_SOURCE_DOCUMENTARY_LOCAL_AUDIO_SCOPE_ONLY_NOT_AUDIO_INTENT_ALIAS',plan=pp,global_audio_intent=ip,source=r['source'],reading=r['reading'],source_event=r['source_event'],join_sha256=join['join_sha256'],scene=sid,location=job['location'],scene_job_sha256=job['job_sha256'],source_units=job['source_units'],source_events=job['source_events'],local_native_range=[0,hi-lo],global_native_range=[lo,hi],local_samples=[0,(hi-lo)*200],global_samples=[lo*200,hi*200],original_global_samples=[0,a['clock']['plan_frames']*2000],sample_rate=48000,rates=[24,48,60],source_speech_treatment=speech,global_narration=intent['narration'],
         narrator_policy='GLOBAL_ORIGINAL_NARRATOR_EXACT_ONCE_NOT_LOCAL_VOICE' if intent['narration']=='spoken' else 'NO_GLOBAL_NARRATOR_NOT_SCENE_SILENCE',local_voice_authorized=False,local_effects_scope='LOCAL_SOURCE_EFFECTS_ONLY_NOT_A_SCHEDULE',local_speech_action_hold=held,
         holds=['ACTUAL_INDEPENDENT_NATIVE_CUES_AND_ACOUSTIC_MATERIAL_RECEIVER_REQUIRED','ACTUAL_LOCAL_EFFECTS_ASSET_RIGHTS_AND_LISTENING_REQUIRED']+(['ACTUAL_GLOBAL_ORIGINAL_NARRATOR_CLOCK_AND_VOICE_PROTECTION_REQUIRED'] if intent['narration']=='spoken' else [])+(['SEPARATE_SOURCE_DIEGETIC_OR_SILENT_SPEECH_REVIEW_REQUIRED'] if held else []),actual_sound_approved=False,actual_narration_verified=False,provider_authorized=False,production_release=False)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()),'exact non-draft source-local plan and original global audio intent required')
    need(m.source_ok(),'current exact original source permission required');PC.approved(c,m,ids)
    pi=next(i for i in ids if rec[i][1]['kind']==RT.PLAN);ai=next(i for i in ids if rec[i][1]['kind']=='audio-intent')
    RT.prior_gate(c,m,rec,pi,RT,RT.PLAN);MA.active(MODE)
    need([i for i,a in m.d['artifacts'].items() if a['kind']=='audio-intent']==[ai] and not PC.selected(rec[ai][1]) and not PC.guarded(rec[ai][1]),'exact one original audio intent root required')
    from gateset import Ctx
    F=voice.intent(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai));need(F and F[0]['rule']=='NAR-01' and F[0]['verdict']=='PASS','explicit global audio intent refused')
    p=RT.read(rec,pi);r=p['scope'];si,ri=r['source']['id'],r['reading']['id'];need(r['source']==RT.pin(rec,si) and r['reading']==RT.pin(rec,ri) and r['source_event']==m.d['source']['event'],'foreign exact current original source')
    return scope(RT.read(rec,si),RT.read(rec,ri),p,RT.pin(rec,pi),RT.read(rec,ai),RT.pin(rec,ai))
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact local audio scope declaration')
    hits=[x for x in project['stages'] if x.get('run')==['{py}',WORKER,MODE] and x.get('makes')==[o]]
    ids=[i for i in s if rec[i][1]['kind']!='code']
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])==set(ids) and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact approved-source local audio scope roles required')
    return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit separately signed private source metadata scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);raw=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d,'current exact local audio source scope changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'local audio scope changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,False,declared,raw,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return dict(rule='TSLAI-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently reviewed source-local effects scope, no actual acoustic or source media permission',evidence=dict(kind='measured',source='current approved source-local plan and original explicit audio intent replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and not a['draft'],'approved-source local audio scope cannot be diagnostic relabel');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local source audio scope')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign local audio source scope path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','local source audio scope differs from independent exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'local audio source scope ancestry changed')
        return [row('PASS','exact approved source-only local effects scope; actual audio, narrator and acoustic treatment remain held')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id='TSLAI-01',family='typed-scene-runtime-sound',department='sound',purpose='exact source-approved documentary local effects-only intent, original narrator whole-source identity',applies_to=['studio'],inputs=[RT.PLAN,'audio-intent'],unit='artifact',tolerance='exact same current source/local plan and 48k/native/editorial scope',tolerance_source='independent approved source plan and original explicit global audio intent',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual current approved private source scope not enrolled; numerical controls only',faults=['scene_local_audio_intent:test_two_source_local_intents','scene_local_audio_intent:test_no_scope'])]
