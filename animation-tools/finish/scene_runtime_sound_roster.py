"""Whole-source sound department work from current source-local runtime work.
No generated sound, PCM, mix, imported tail or inferred cross-location clock.
"""
from pathlib import Path
from manifest import Manifest
from finish import scene_runtime_sound as S,production_cels as PC,production_cel_worker as CW
from motion import scene_runtime as RT,worker as W
from studio import media_authority as MA,role_output as RO
from world import precipitation_coordinator as TREE
WORKER='finish/scene_runtime_sound_roster.py';KIND=MODE='typed-scene-runtime-sound-roster';RULES=KIND+'-2'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid source sound roster id')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    k=list(kinds);return len(k)>=1 and all(x==S.KIND for x in k)
def digest(d):return W.sha(W.canon(d))
def scope(source,reading,sourcepin,readingpin,records,narrator=None):
    """Pure exact source roster. The registered wrapper independently
    verifies each local work; this cannot grant audio or source authority."""
    A=S.SA.compile(source,reading);J=S.J.compile(source,reading,A);join=S.JOIN.compile(source,reading,A,J)
    need(type(records) is list and len(records)==len(J['scenes'])>=1,'every independently compiled source scene required')
    need(len({p['id'] for p,d in records})==len(records) and all(p['kind']==S.KIND for p,d in records),'duplicate/foreign local sound record')
    first=records[0][1];intent=first['global_audio_intent'];event=first['source_event'];ip=first['global_audio_intent_pin'];lp=first['local_narrator_timing_pin']
    need(intent.get('narration') in ('spoken','wordless') and ((lp is not None)==(intent['narration']=='spoken')) and ((narrator is not None)==(lp is not None)),'exact global narrator intent required')
    if narrator:
        need(narrator['format']==S.L.RULES and narrator['source_event']==event and narrator['independent_global_narrator_review_replayed'] is True and narrator['production_blocking'] is True and narrator['production_release'] is False,'foreign original narrator record')
        v=narrator['source_timing'];need(v['source_sha256']==source['sha256'] and v['reading_sha256']==join['reading_sha256'] and v['join_sha256']==join['join_sha256'] and v['original_global_samples']==[0,A['clock']['plan_frames']*2000] and v['retimed'] is False and [x['scene'] for x in v['scenes']]==[x['scene'] for x in J['scenes']],'foreign original immutable global narrator scope')
    work=[];cuts=[];all_words=[];all_gaps=[];all_units=[];all_events=[];cursor=0
    for (p,d),j,s in zip(records,J['scenes'],A['scenes']):
        sid=j['scene'];lo,hi=[x*200 for x in j['window']['native_range']]
        need(d['format']==S.RULES and d['production_blocking'] is True and d['production_release'] is False and d['native_motion_verified'] is False and d['actual_audio_verified'] is False and d['acoustic_carry_authorized'] is False and d['retimed'] is False and d['actual_silence'] is None and d['global_physical_location'] is None,'local sound work cannot be relabelled as execution')
        need(d['source_event']==event and d['source_sha256']==source['sha256'] and d['reading_sha256']==join['reading_sha256'] and d['join_sha256']==join['join_sha256'] and d['global_audio_intent']==intent and d['global_audio_intent_pin']==ip and d['local_narrator_timing_pin']==lp,'foreign source, intent or original narrator scope')
        need(d['scene']==sid and d['location']==j['location'] and d['scene_job_sha256']==j['job_sha256'] and d['source_units']==j['source_units'] and d['global_samples']==[cursor,hi]==[lo,hi] and d['local_samples']==[0,hi-lo] and d['global_editorial_native_range']==j['window']['native_range'] and d['local_native_range']==[0,(hi-lo)//200] and d['original_global_samples']==[0,A['clock']['plan_frames']*2000],'missing/reordered/foreign local scene or original clock')
        cursor=hi;all_units.extend(d['source_units'])
        exact_shots=[z for z in join['narration']['shots'] if z['scene']==sid]
        want_shots=[dict(global_shot=z['id'],local_shot=z['local_shot'],local_native_range=[k-lo//200 for k in z['native_range']],global_samples=[k*200 for k in z['native_range']],source_units=z['source_ids']) for z in exact_shots]
        need(d['shot_context']==want_shots,'local runtime source shot coverage mismatch')
        P=s['plan'];events={x['id']:x for x in s['reading']['events']};acts={x['event']:x for x in P['actions'] if x['role']=='told'}
        need([x['event'] for x in d['source_events']]==list(events) and set(events)==set(j['source_events']),'missing/reordered local acoustic source event')
        for x in d['source_events']:
            e=events[x['event']];ac=acts[x['event']];w=[k*2000 for k in P['timing']['actions'][ac['id']]['f']]
            need(x==dict(event=x['event'],actor=e['actor'],verb=e['verb'],target=e.get('target'),source=ac['prov'],local_editorial_samples=w,global_editorial_samples=[lo+k for k in w],actual_acoustic_onset=None,actual_sound_asset=None,scheduled=False),'source acoustic event identity or schedule changed')
            all_events.append(x['event'])
        need(d['source_constraints']==S.E.SSE.compile_obligations(s['source'],P,s['reading'])['obligations'],'foreign exact source acoustic constraints')
        loc=d['original_narrator_local'];need((loc is not None)==(lp is not None),'missing or invented local narrator')
        if loc:
            need(loc==next(x for x in narrator['source_timing']['scenes'] if x['scene']==sid),'local narrator differs from same original reviewed global handoff')
            need(loc['scene']==sid and loc['location']==j['location'] and loc['job_sha256']==j['job_sha256'] and loc['source_plan_sha256']==P['plan_sha256'] and loc['original_samples']==[lo,hi] and loc['local_samples']==[0,hi-lo] and loc['acoustic_carry_authorized'] is False and loc['sfx_authorized'] is False and loc['actual_scene_silence'] is None and loc['narrator_world_position'] is None,'foreign narrator scene/authority')
            at=lo
            for z in loc['original_narrator_fragments']:
                x,y=z['original_samples'];need(x==at and x<y<=hi and z['local_samples']==[x-lo,y-lo] and z['actor_mouth_authorized'] is False and z['speaker'] is None,'original narrator sample partition changed')
                at=y
                if z['kind']=='NARRATOR_WORD':all_words.append(z['original']['i'])
                else:
                    need(z['kind']=='NO_NARRATOR_SPEECH_GAP','unknown narrator interval kind');all_gaps.append((z['original']['id'],z['global_shot']))
            need(at==hi,'missing local original narrator tail')
        # Keep scene IDs on every task. No implicit duration, silence, cue
        # asset, physical receiver, local bed or emitter may be transferred.
        task=dict(scene=sid,location=j['location'],source_units=d['source_units'],source_events=d['source_events'],source_constraints=d['source_constraints'],global_samples=d['global_samples'],local_samples=d['local_samples'],shot_context=d['shot_context'],room_source=d['room_source'],source_surface_material_claims=d['surface_material_source_claims'],source_speech_treatment=d['source_speech_treatment'],original_narrator_local=loc,local_sound_work=p,holds=d['holds'],actual_sounds=[],actual_acoustic_listener=None,actual_room_response=None,actual_silence=None,automatic_carry=False,production_eligible=False)
        work.append(dict(task,work_id='runtime-sound:'+digest(task)))
    need(all_units==[u['id'] for u in source['units']] and len(all_events)==len(set(all_events)) and set(all_events)=={e['id'] for e in reading['events']} and cursor==A['clock']['plan_frames']*2000,'incomplete global source acoustic ownership')
    need(all_words==list(range(len(all_words))) and len(all_gaps)==len(set(all_gaps)),'duplicate/reordered original narrator identity')
    need(len(join['cuts'])==len(work)-1,'canonical source cut coverage differs')
    for left,right,z in zip(work,work[1:],join['cuts']):
        need(z['from_scene']==left['scene'] and z['to_scene']==right['scene'] and z['native_tick']*200==left['global_samples'][1]==right['global_samples'][0],'foreign editorial cut')
        cuts.append(dict(cut=z['id'],from_scene=left['scene'],to_scene=right['scene'],from_location=left['location'],to_location=right['location'],global_sample=z['native_tick']*200,source_cut_sha256=digest(z),actual_physical_elapsed=None,actual_acoustic_continuity=None,previous_bed_reused=False,tail_carry_authorized=False,automatic_silence=False,status='HOLD_INDEPENDENT_EDITORIAL_AUDIO_TRANSITION_AND_SOURCE_PERSPECTIVE_REQUIRED'))
    return dict(format=RULES,source_event=event,source=sourcepin,reading=readingpin,source_sha256=source['sha256'],reading_sha256=join['reading_sha256'],join_sha256=join['join_sha256'],global_audio_intent=ip,local_narrator_timing=lp,sample_rate=48000,global_samples=[0,cursor],scenes=work,cuts=cuts,original_word_ids=all_words,original_gap_fragments=[list(z) for z in all_gaps],holds=['ALL_LOCAL_INDEPENDENT_ACOUSTIC_AND_SOURCE_ASSET_APPROVALS_REQUIRED','ACTUAL_NATIVE_CONTACT_WIND_AND_RECEIVER_SOUND_EVIDENCE_REQUIRED','ACTUAL_ORIGINAL_NARRATOR_AND_LOCAL_SPEAKER_SCOPE_ONLY_NOT_MIX','ACTUAL_LISTENING_AND_ASSET_RIGHTS_REQUIRED']+(['ACTUAL_CROSS_CUT_PERSPECTIVE_REQUIRED'] if cuts else []),source_work_only=True,actual_audio_verified=False,automatic_mix=False,production_blocking=True,production_release=False)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and m.source_ok(),'exact selected current local source sound work required')
    from gateset import Ctx
    pairs=[];sourcepin=readingpin=None;read=lambda i:RT.read(rec,i);pin=lambda i:RT.pin(rec,i)
    for i in ids:
        need(rec[i][1]['draft'],'local runtime sound must remain diagnostic')
        ds=[o for st in c.project['stages'] if st.get('run')==['{py}',S.WORKER,S.MODE] for o in st.get('makes',[]) if o['id']==i]
        need(ds==[S.declaration(i)],'exact trusted runtime sound predecessor required')
        with MA.stage_scope(m,c.project,S.MODE,ds[0]):
            F=S.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait([(x['rule'],x['verdict']) for x in F]==[('TSRS-01','PASS'),('TSRS-02','NEEDS REVIEW')],'local runtime sound proof held')
        MA.active(MODE);d=read(i);p=d['plan']['id'];need(p in PC.selected(rec[i][1]) and d['plan']==pin(p),'wrong local sound plan pin')
        r=read(p)['scope'];need(r['source']==pin(r['source']['id']) and r['reading']==pin(r['reading']['id']) and d['source_event']==m.d['source']['event'],'foreign original source lineage')
        if sourcepin is None:sourcepin,readingpin=r['source'],r['reading']
        need(r['source']==sourcepin and r['reading']==readingpin,'multiple original source/reading artifacts forbidden')
        pairs.append((pin(i),d))
    lp=pairs[0][1]['local_narrator_timing_pin'];narrator=None
    if lp is not None:
        ni=lp['id'];need(lp==pin(ni) and all(ni in PC.selected(rec[i][1]) for i in ids),'foreign original narrator selected ancestry')
        narrator=read(ni)
    return scope(read(sourcepin['id']),read(readingpin['id']),sourcepin,readingpin,pairs,narrator)

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong runtime sound roster declaration')
    hits=[x for x in project['stages'] if x.get('makes')==[o] and x.get('run')==['{py}',WORKER,MODE]];ids=[i for i in s if rec[i][1]['kind']!='code']
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0]['inputs']==ids and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact ordered scene sound roster roles required')
    return hits[0]
def receipt(o,sha,selected,guards):
    need(o==declaration(o['id']) and W.ishex(sha) and roles(x['kind'] for x in selected if x['kind']!='code') and all(x['kind']=='code' for x in guards) and len({x['id'] for x in selected+guards})==len(selected+guards),'wrong runtime sound roster receipt')
    return dict(format=RULES,mode=MODE,diagnostic=True,output={**o,'sha256':sha},selected=selected,guards=guards,production_release=False)
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private source sound roster scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);raw=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d,'runtime sound roster source unchanged required')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'runtime sound roster changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return receipt(declared,W.sha(raw),[RT.pin(rec,i) for i in selected],[RT.pin(rec,i) for i in guards])
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact whole-source runtime sound department roster; no audio or release',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='independent source and per-scene runtime work replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'diagnostic runtime sound roster only');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale runtime sound roster')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign runtime sound roster path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','runtime sound roster differs from exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'runtime sound roster ancestry changed')
        return [row('TSRSR-01','PASS','exact full source runtime sound work roster only'),row('TSRSR-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSRSR-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSRSR-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-runtime-sound',department='sound',purpose=p,applies_to=['studio'],inputs=[S.KIND],unit='artifact',tolerance='exact current source roster and immutable original global editorial sample clock',tolerance_source='independent local sound work and canonical scene source join',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independently signed private runtime source and sound scope unavailable; numeric fixtures only',faults=['scene_runtime_sound_roster:test_two_complete_source_rosters','scene_runtime_sound_roster:test_no_scope']) for i,p in [('TSRSR-01','complete independent runtime sound work roster'),('TSRSR-02','actual source acoustic work and listening held')]]
