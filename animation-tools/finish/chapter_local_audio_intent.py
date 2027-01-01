"""Non-draft current chapter documentary effects-only intent.
Never promotes draft audio work. Spoken requires exact current independently
reviewed chapter narrator *and* measured metric/runtime/global source clock.
No actual local sound or narrator generation, mixing or listening.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from studio import chapter_global_source_scope as C,media_authority as MA,role_output as RO
from motion import worker as W
from finish import chapter_local_audio_work as L,production_cels as PC,production_cel_worker as CW,speech_performance as SP
from narration import chapter_scene_narration_record as N,chapter_scene_timing as NT
from world import precipitation_coordinator as TREE
KIND=MODE='approved-chapter-local-audio-intent';RULES=KIND+'-1';WORKER='finish/chapter_local_audio_intent.py'
AUTHORITY='CURRENT_CANONICAL_CHAPTER_LOCAL_EFFECTS_DOCUMENTARY_SCOPE_ONLY_NO_AUDIO_ADMISSION'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid exact chapter local audio intent ID');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return L.roles(kinds)

def scope(source,sp,metric,mp,plan,pp,runtime,rp,intent,ip,narrator=None,np=None,intent_raw=None):
    C.docpin(source,sp,C.KIND);C.docpin(metric,mp,C.M.KIND);C.docpin(plan,pp,'plan-2',False);C.docpin(runtime,rp,C.RT.PLAN)
    if intent_raw is None:need(ip['kind']=='audio-intent' and ip['sha256'] in (W.sha(W.canon(intent)),W.sha(W.canon(intent)+b'\n')),'foreign original given chapter audio intent')
    else:need(ip['kind']=='audio-intent' and W.sha(intent_raw)==ip['sha256'] and W.exact_json(intent_raw,'given chapter audio intent')==intent,'foreign exact original intent bytes')
    need(source['format']==C.RULES and source['origin']=='canonical-chapter-panels' and source['scope_sha256']==C.X.sha({k:v for k,v in source.items() if k!='scope_sha256'}) and source['source_work']==mp and source['production_release'] is False and source['physical_verified'] is False and source['visual_verified'] is False,'foreign exact canonical chapter source scope')
    need(metric['format']==C.M.RULES and metric['scope_sha256']==C.X.sha({k:v for k,v in metric.items() if k!='scope_sha256'}) and all(metric[k]==source[k] for k in ('source','normalized','reading','chapter_record','source_event','schedule_sha256','clock')),'foreign exact canonical chapter metric work')
    need(runtime['format']==C.RT.rules(C.RT.PLAN) and runtime['authority']=='CURRENT_SIGNED_CHAPTER_LOCAL_RUNTIME_PLAN_ONLY' and runtime['production_release'] is False and runtime['physical_state_verified'] is False,'wrong exact approved current chapter runtime')
    r=runtime['scope'];sid=r['scene'];ss=[s for s in source['scenes'] if s['plan']==pp and s['runtime']==rp and s['scene']==sid];need(len(ss)==1,'foreign current chapter local ordinary plan/runtime');s=ss[0]
    need(r['work']==mp and all(r[k]==source[k] for k in ('source','normalized','reading','chapter_record','source_event')) and plan==r['plan'] and s['local_plan_sha256']==plan['plan_sha256'] and not plan['unresolved'] and r['source_panels']==s['source_panels'] and r['source_events']==s['source_events'] and r['source_units']==s['source_units'],'foreign chapter-local source panel/event plan')
    need(intent.get('format')=='audio-intent-1' and intent.get('narration') in ('spoken','wordless') and intent.get('effects') is True and type(intent.get('reason')) is str and intent['reason'].strip() and 'mix_requirements' not in intent,'explicit original chapter audio intent required; unsupported global mix held')
    lo,hi=s['global_native_range'];a,b=s['global_samples'];n=b-a
    need([a,b]==[lo*200,hi*200] and 0<=a<b<=source['global_samples'][1] and [0,n]==s['local_samples'] and [0,hi-lo]==s['local_native_range']==r['local_native_range'] and r['global_frames']==s['global_frames'] and plan['timing']['frames']*10==hi-lo,'foreign local zero/current global sample clock')
    speech=SP.treatment(plan,intent);PC.wait(speech['mode'] in ('narrator_only','no_source_speech') and (not speech['events'] or speech['mode']=='narrator_only'),'separate exact source speech disposition held')
    spoken=intent['narration']=='spoken';reviewed=None
    if spoken:
        PC.wait(narrator is not None and np is not None and source.get('original_narrator_clock_verified') is True and source['narration_timing_verified'] is False and source['clock']['authority']==NT.MEASURED and metric.get('narration_timing')==np and source.get('narration_timing')==np,'approved original chapter narration must first be adopted in current timed metric/global source clock')
        C.docpin(narrator,np,N.NARRATOR)
        need(narrator['format']==N.rules(N.NARRATOR) and narrator['authority']=='CURRENT_CHAPTER_ORIGINAL_NARRATOR_CLOCK_ONLY_NO_METRIC_OR_RELEASE' and narrator['reviewed_global_original_clock'] is True and narrator['actual_pcm_identity_replayed'] is True and narrator['actual_mix_verified'] is False and narrator['production_release'] is False and narrator['global_audio_intent']==ip and narrator['work']==metric['source_work'] and all(narrator[k]==source[k] for k in ('source','reading','source_event')) and metric['narration_record']==narrator,'foreign current independently reviewed global original narrator')
        t=narrator['timing'];pcm=narrator['original_pcm'];need(t['format']==NT.FORMAT and t['timing_sha256']==C.X.sha({k:v for k,v in t.items() if k!='timing_sha256'}) and t['global_pcm_samples']==source['global_samples'] and t['global_native_range']==source['global_native_range'] and source.get('narration_clock_binding')==dict(pin=np,timing_sha256=t['timing_sha256'],authority=NT.MEASURED,global_frames=source['global_frames'],global_native_range=source['global_native_range'],global_pcm_samples=source['global_samples'],original_pcm=pcm,actual_local_audio_verified=False) and pcm['samples_per_channel']==source['global_samples'][1] and pcm['rate']==48000 and pcm['width']==2 and pcm['raw_sha256']==narrator['original_audio']['sha256'] and W.ishex(pcm['pcm_sha256']),'foreign exact original global narrator/PCM clock')
        z=[z for z in t['scenes'] if z['scene']==sid];need(len(z)==1,'missing current exact local narrator partition');z=z[0]
        bind=dict(pin=np,timing_sha256=t['timing_sha256'],authority=NT.MEASURED,global_frames=s['global_frames'],local_native_range=s['local_native_range'],actual_local_audio_verified=False)
        need(r.get('narration_clock_binding')==bind and z['retimed_plan']==plan and z['source_panels']==s['source_panels'] and z['global_pcm_samples']==[a,b] and z['global_native_range']==[lo,hi] and z['local_native_range']==[0,hi-lo],'foreign or stale natural chapter plan: refit before local effects')
        reviewed=dict(narrator=np,original_audio=narrator['original_audio'],timing_sha256=t['timing_sha256'],original_pcm_sha256=pcm['pcm_sha256'],original_word_range=z['original_word_range'],original_fragments_sha256=W.sha(W.canon(z['fragments'])),local_voice_copy_authorized=False)
    else:
        need(narrator is None and np is None and source['narration_timing_verified'] is False and source.get('original_narrator_clock_verified',False) is False and source['clock']['authority']=='NEW_NATURAL_LOCAL_PROPOSAL_NOT_MEASURED_NARRATION' and 'narration_timing' not in metric and 'narration_clock_binding' not in r,'wordless cannot reuse spoken/timed chapter source')
    return dict(format=RULES,authority=AUTHORITY,origin='canonical-chapter-panels',chapter_scope=sp,source_work=sp,metric_work=mp,chapter_scope_sha256=source['scope_sha256'],join_sha256=source['scope_sha256'],source=source['source'],normalized=source['normalized'],reading=source['reading'],chapter_record=source['chapter_record'],source_event=source['source_event'],scene=sid,location=s['canonical_location'],source_panels=s['source_panels'],source_panel_roles=s['source_panel_roles'],source_units=s['source_units'],source_events=s['source_events'],plan=rp,ordinary_plan=pp,global_audio_intent=ip,local_native_range=[0,hi-lo],global_native_range=[lo,hi],local_samples=[0,n],global_samples=[a,b],original_global_samples=source['global_samples'],sample_rate=48000,rates=[24,48,60],source_speech_treatment=speech,global_narration=intent['narration'],reviewed_original_narrator=reviewed,narrator_policy='GLOBAL_ORIGINAL_NARRATOR_EXACT_ONCE_NOT_LOCAL_VOICE' if spoken else 'NO_GLOBAL_NARRATOR_NOT_SCENE_SILENCE',local_voice_authorized=False,local_effects_scope='LOCAL_SOURCE_EFFECTS_ONLY_NOT_A_SCHEDULE',local_speech_action_hold=False,actual_sound_approved=False,actual_narration_verified=False,provider_authorized=False,production_release=False)

def declared_scope(project,o,s,g,rec):
    ids=[i for i in s if rec[i][1]['kind']!='code'];hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(o==declaration(o['id']) and len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])==set(ids) and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact approved chapter-local audio selected roles');return hits[0]

def preflight(m,project,s):
    a=m.d['artifacts'];ni=[i for i in s if a[i]['kind']==N.NARRATOR];need(len(ni)<=1,'duplicate global narrator')
    if ni:
        i=ni[0];o=N.declaration(N.NARRATOR,i)
        with MA.stage_scope(m,project,N.NARRATOR,o):N.preflight(m,project,N.NARRATOR,o,PC.selected(a[i]))
        MA.active(MODE)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()) and m.source_ok(),'exact approved chapter source only')
    PC.approved(c,m,ids);by={rec[i][1]['kind']:i for i in ids};ci,pi,ai=[by[k] for k in (C.KIND,'plan-2','audio-intent')]
    from gateset import Ctx
    from gates import voice
    with MA.stage_scope(m,c.project,C.MODE,C.declaration(ci)):
        F=C.gate(Ctx(c.root,c.project,rec[ci][0],m=m,id=ci));PC.wait([(x['rule'],x['verdict']) for x in F]==[('CGSS-01','PASS')],'actual independent chapter global source scope held')
    MA.active(MODE);need(pi in PC.selected(rec[ci][1]),'foreign chapter local plan, guard-only')
    need([i for i,a in m.d['artifacts'].items() if a['kind']=='audio-intent']==[ai] and not PC.selected(rec[ai][1]) and not PC.guarded(rec[ai][1]),'exact one original given audio intent')
    F=voice.intent(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai));need(F and F[0]['rule']=='NAR-01' and F[0]['verdict']=='PASS','original chapter audio intent refused')
    source=C.read(rec,ci);need(source['current_source_scope_verified'] is True and source['source_panel_coverage_verified'] is True and source['source_event']==m.d['source']['event'],'current canonical chapter source review held')
    mi=source['source_work']['id'];rs=[i for i in PC.selected(rec[pi][1]) if rec[i][1]['kind']!='code'];need(len(rs)==1 and rec[rs[0]][1]['kind']==C.RT.PLAN and rs[0] in PC.selected(rec[ci][1]) and mi in PC.selected(rec[ci][1]),'foreign chapter plan runtime/metric source')
    ri=rs[0];n=np=None
    if N.NARRATOR in by:
        ni=by[N.NARRATOR]
        with MA.stage_scope(m,c.project,N.NARRATOR,N.declaration(N.NARRATOR,ni)):
            F=N.gate(Ctx(c.root,c.project,rec[ni][0],m=m,id=ni));PC.wait([(x['rule'],x['verdict']) for x in F]==[('CNTR-02','PASS')],'current independently reviewed original narrator held')
        MA.active(MODE);n=C.read(rec,ni);np=C.pin(rec,ni);need(n['source_scope_sha256']==W.sha(W.canon(m.source_scope())),'foreign current original narrator consent')
    return scope(source,C.pin(rec,ci),C.read(rec,mi),C.pin(rec,mi),C.read(rec,pi),C.pin(rec,pi),C.read(rec,ri),C.pin(rec,ri),C.read(rec,ai),C.pin(rec,ai),n,np,rec[ai][0].read_bytes())

def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit private chapter-local documentary source scope required');MA.active(MODE);MA.require(m,project,MODE,declared);preflight(m,project,s)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec);d=derive(live,c,rec,s,g);raw=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.d==live.d,'current chapter-local audio source changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'chapter-local intent bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,False,declared,raw,rec,s,g)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='CLAI-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current canonical chapter local effects-only intent; spoken requires adopted measured global original narrator; no actual effects or release',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current canonical chapter source and independent original narrator timing when spoken',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(a['kind']==KIND and a['draft'] is False,'distinct approved source-only chapter local intent required');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);s=PC.selected(a);g=PC.guarded(a);preflight(m,c.project,s);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale chapter-local audio intent')
        st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);need(rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==Path(o['path']).parts and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign chapter-local intent path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'chapter-local intent differs from exact replay');return row('PASS','exact canonical chapter local documentary effects-only intent; actual audio separately owed')
    except (PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except Exception as e:return row('FAIL',e)
REGISTRY=[dict(id='CLAI-01',family=KIND,department='sound',purpose='exact approved chapter local documentary source audio intent with current measured global narrator only when spoken',applies_to=['studio'],inputs=[C.KIND,'plan-2','audio-intent',N.NARRATOR],unit='artifact',tolerance='exact canonical chapter local plan and source clock, no local voice copy',tolerance_source='current canonical chapter source and actual independently reviewed original narrator when spoken',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent authorized canonical chapter source and narrator not available; numerical fixture is not production approval',faults=['chapter_local_audio_intent:test_wordless_current_and_spoken_natural_hold','chapter_local_audio_intent:test_no_scope'])]
