"""Source acoustic/SFX departmental review packets, not audio generation.
Native cue/receiver/acoustic evidence and local supplied-sound workflow are
owed; metadata alone never schedules an onset or asserts actual silence.
"""
from pathlib import Path
from manifest import Manifest
from finish import scene_runtime_sound_roster as R,sound_editorial as E,source_acoustic_coverage as AC,production_cels as PC,production_cel_worker as CW
from motion import scene_runtime as RT,worker as W
from studio import media_authority as MA,role_output as RO
from world import precipitation_coordinator as TREE
WORKER='finish/scene_runtime_acoustic_work.py';KIND=MODE='typed-scene-runtime-acoustic-work';RULES=KIND+'-2'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid source acoustic work identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return list(kinds)==[R.KIND]
def digest(d):return W.sha(W.canon(d))
def lexical_anchors(units,u):
    t=units[u]['text'];hits=sorted(set((m.start(),m.end(),m.group()) for pat in (E.ACOUSTIC_CLAIM,AC.LOCATIVE) for m in pat.finditer(t)))
    return [E.SSE.source_anchor(units,u,x,[lo,hi]) for lo,hi,x in hits]
def work(source,reading,roster,roster_pin):
    """Exact witnessed roster is independently replayed by registered caller."""
    need(roster['format']==R.RULES and roster['source_sha256']==source['sha256'] and roster['source_work_only'] is True and roster['production_blocking'] is True and roster['production_release'] is False and roster['actual_audio_verified'] is False and roster['automatic_mix'] is False,'foreign source acoustic roster or actual audio assertion')
    A=R.S.SA.compile(source,reading);J=R.S.J.compile(source,reading,A);join=R.S.JOIN.compile(source,reading,A,J)
    need(roster['join_sha256']==join['join_sha256'] and roster['reading_sha256']==join['reading_sha256'] and roster['global_samples']==[0,A['clock']['plan_frames']*2000] and len(roster['scenes'])==len(J['scenes']),'foreign exact original acoustic/source clock')
    packets=[];scenes=[];source_units={q['id']:q for q in source['units']};need(len(source_units)==len(source['units']),'duplicate original source unit')
    for row,j,s in zip(roster['scenes'],J['scenes'],A['scenes']):
        a,b=[i*200 for i in j['window']['native_range']];sid=j['scene'];place=j['location']
        need(row['scene']==sid and row['location']==place and row['global_samples']==[a,b] and row['source_units']==j['source_units'] and row['local_samples']==[0,b-a] and row['actual_sounds']==[] and row['actual_silence'] is None and row['automatic_carry'] is False,'foreign source scene sound context')
        P=s['plan'];units,events,acts,independent=E.SSE.event_map(s['source'],P,s['reading'])
        need(independent and list(units)==j['source_units'] and set(events)==set(j['source_events']) and [x['event'] for x in row['source_events']]==list(events),'incomplete exact source event scope')
        obligations=E.SSE.compile_obligations(s['source'],P,s['reading'])['obligations'];need(row['source_constraints']==obligations,'source state/acoustic context lost')
        by={x['event']:x for x in row['source_events']};scene_packet=[]
        def add(kind,identity,unit,source_ref,window,question,evidence,related=(),**extra):
            if unit is not None:need(unit in units,'foreign source acoustic unit')
            war=list(window);need(a<=war[0]<war[1]<=b,'foreign source acoustic review window')
            shots=[x['global_shot'] for x in row['shot_context'] if max(war[0],x['global_samples'][0])<min(war[1],x['global_samples'][1]) and (unit is None or unit in x['source_units'])]
            # Context without measured onset must not acquire a fake shot or duration.
            need(shots,'exact source acoustic review must intersect local source shots')
            q=dict(kind=kind,identity=identity,scene=sid,location=place,source_unit=unit,source=source_ref,related_source_events=list(related),source_editorial_window=war,local_editorial_window=[war[0]-a,war[1]-a],source_shots=shots,question=question,required_independent_evidence=evidence,
                actual_acoustic_onset_sample=None,actual_acoustic_end_sample=None,actual_emitter=None,actual_acoustic_receiver=None,actual_listener=None,actual_room_response=None,actual_quiet_verified=False,scheduled_cue=None,selected_sound_asset=None,provider_authorized=False,metadata_only=True,status='HOLD_INDEPENDENT_SOURCE_ACOUSTIC_REVIEW',**extra)
            q['work_id']=sid+':'+kind+':'+identity+':'+digest(q);packets.append(q);scene_packet.append(q['work_id'])
        for i,e in events.items():
            x=by[i];act=acts[i];u=act['prov']['unit'];f=P['timing']['actions'][act['id']]['f'];w=[a+2000*k for k in f]
            need(x==dict(event=i,actor=e['actor'],verb=e['verb'],target=e.get('target'),source=act['prov'],local_editorial_samples=[v-a for v in w],global_editorial_samples=w,actual_acoustic_onset=None,actual_sound_asset=None,scheduled=False),'foreign exact source acoustic event')
            family=E.FAMILIES.get(e['verb'],'unclassified')
            if family=='no_intrinsic_sound':
                evidence=['INDEPENDENT_SOURCE_MEANING_AND_NO_ADDED_ACTION_CUE_DISPOSITION'];question='Is there any independently source-supported sound owed by this action? No intrinsic cue is not silence.'
            elif family=='voice':
                evidence=['EXACT_SOURCE_SPEAKER_ADDRESSEE_AND_SPEECH_TREATMENT','INDEPENDENT_LOCAL_WORD_PHONE_ALIGNMENT_IF_DIEGETIC','ORIGINAL_NARRATOR_NEVER_ACTOR_VOICE'];question='Resolve narrator/actor speech treatment; no inferred local voice or mouth.'
            else:
                evidence=['EXACT_NATIVE_SOURCE_CAUSAL_EVENT_AND_ACTUAL_CUE_SCOPE','INDEPENDENT_EMITTER_RECEIVER_MATERIAL_AND_LISTENER_PERSPECTIVE','ACTUAL_ASSET_RIGHTS_AND_INDEPENDENT_LISTENING_IF_CUE_REQUIRED'];question='Resolve whether/where this source action warrants sound; actual event timing, material and sound asset remain owed.'
            add('source-event',i,u,act['prov'],w,question,evidence,[i],source_family=family,source_actor=e['actor'],source_target=e.get('target'),no_intrinsic_action_cue=family=='no_intrinsic_sound')
        for q in obligations:
            u=q['source']['unit'];ev=q.get('event');w=by[ev]['global_editorial_samples'] if ev in by else None
            if w is None:
                ss=[x['global_samples'] for x in row['shot_context'] if u in x['source_units']];need(ss,'source context missing local shot');w=[ss[0][0],ss[-1][1]]
            add('source-context',q['id'],u,q['source'],w,'Review source state/material/causal context; no sound or cancellation inferred.', ['EXACT_SOURCE_STATE_AND_NATIVE_CAUSAL_SCOPE','INDEPENDENT_ACOUSTIC_CONTEXT_AND_MATERIAL_IF_RELEVANT'],[ev] if ev in by else [],source_field=q['field'],source_context=q,context_is_acoustic_onset=False)
        # Exact lexical cues may express audio, negation, figurative language
        # or a named entity. Retain them without classifying sound by word.
        for u,x in units.items():
            spans=lexical_anchors(units,u)
            if not spans:continue
            ss=[z['global_samples'] for z in row['shot_context'] if u in z['source_units']];need(ss,'source acoustic lexical scope missing shot')
            add('source-language',u,u,dict(unit=u,text_sha256=W.sha(source_units[u]['text'].encode()),spans=spans),[ss[0][0],ss[-1][1]],'Is each exact source phrase actual sound, its absence, location, speech or nonacoustic language?',['INDEPENDENT_EXACT_WORD_SPAN_MEANING_EMITTER_AND_NEGATION_REVIEW','ACTUAL_NATIVE_ACOUSTIC_CUE_OR_EXPLICIT_NO_ADDED_CUE_DISPOSITION'],[i for i,x in by.items() if x['source']['unit']==u],lexical_hits_only=True)
        add('scene-ambience','room',None,row['room_source'],[a,b],'Resolve local ambience or no added bed; location alone does not establish actual audible emitter or quiet.',['INDEPENDENT_LOCAL_ROOM_AND_AMBIENT_SOURCE_MATERIAL_PERSPECTIVE','EXACT_NATIVE_BED_SCOPE_OR_EXPLICIT_NO_ADDED_BED','AUTHORIZED_EXISTING_LOCAL_NONVOICE_NONMUSICAL_ASSET_IF_REQUIRED_AND_INDEPENDENT_LISTENING'],source_surface_material_claims=row['source_surface_material_claims'])
        nr=row['original_narrator_local']
        if nr:
            for n,z in enumerate(nr['original_narrator_fragments']):
                if z['kind']!='NO_NARRATOR_SPEECH_GAP':continue
                add('narrator-gap',str(n),None,z['gap_source_ownership'],z['original_samples'],'No narrator speech is not actual room silence, SFX or ambient cue. Preserve original interval.',['INDEPENDENT_LOCAL_SOURCE_GAP_OWNERSHIP','INDEPENDENT_SCENE_ACOUSTIC_DISPOSITION_WITHOUT_NARRATOR_RETIME'],original_gap_id=z['original']['id'],original_narrator_interval=z,voice_gap_is_actual_silence=False)
        scenes.append(dict(scene=sid,location=place,global_samples=[a,b],sound_work=row['local_sound_work'],work_ids=scene_packet,narrator_mode='spoken' if nr else 'wordless',actual_scene_silence=None))
    cuts=[]
    need(len(roster['cuts'])==len(join['cuts'])==len(scenes)-1,'foreign or missing source acoustic cut')
    for q,z in zip(roster['cuts'],join['cuts']):
        need(q['cut']==z['id'] and q['global_sample']==z['native_tick']*200 and q['actual_acoustic_continuity'] is None and q['previous_bed_reused'] is False and q['tail_carry_authorized'] is False,'foreign cross-scene acoustic review scope')
        cuts.append(dict(cut=q['cut'],from_scene=q['from_scene'],to_scene=q['to_scene'],from_location=q['from_location'],to_location=q['to_location'],global_sample=q['global_sample'],required_independent_evidence=['EXACT_SOURCE_EDITORIAL_BRIDGE_AND_LOCAL_ACOUSTIC_PERSPECTIVE','INDEPENDENT_ACTUAL_TAIL_OR_BED_DISPOSITION','ORIGINAL_NARRATOR_CLOCK_AND_VOICE_PROTECTION'],actual_acoustic_continuity=None,actual_tail=None,actual_transition=None,scheduled=False,status='HOLD_NO_ASSUMED_GLOBAL_WORLD_OR_AUDIO_CARRY'))
    need(len(cuts)==len(scenes)-1 and len({q['work_id'] for q in packets})==len(packets),'incomplete or duplicated exact source acoustic work')
    return dict(format=RULES,source=roster['source'],reading=roster['reading'],source_event=roster['source_event'],source_roster=roster_pin,global_audio_intent=roster['global_audio_intent'],local_narrator_timing=roster['local_narrator_timing'],join_sha256=join['join_sha256'],global_samples=roster['global_samples'],sample_rate=48000,scenes=scenes,packets=packets,cross_cut_review=cuts,
        future_supplied_sound_handoff=dict(required_current_native_editorial='sound-editorial',procurement='sound-procurement-draft',owner_assignment='local-sfx-assignment-request',independent_semantic_review='local-sfx-semantic-review',status='HOLD_NO_NATIVE_CUE_OR_SUPPLIED_SOUND_BINDING',automatic_procurement=False),actual_audio_verified=False,media_authorized=False,production_blocking=True,production_release=False)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and m.source_ok(),'exact current source acoustic roster input required')
    from gateset import Ctx
    i=ids[0];need(rec[i][1]['draft'],'global sound roster stays diagnostic')
    ds=[o for st in c.project['stages'] if st.get('run')==['{py}',R.WORKER,R.MODE] for o in st.get('makes',[]) if o['id']==i];need(ds==[R.declaration(i)],'exact trusted global source sound roster producer required')
    with MA.stage_scope(m,c.project,R.MODE,ds[0]):
        F=R.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait([(q['rule'],q['verdict']) for q in F]==[('TSRSR-01','PASS'),('TSRSR-02','NEEDS REVIEW')],'current global source acoustic roster held')
    MA.active(MODE);read=lambda i:RT.read(rec,i);pin=lambda i:RT.pin(rec,i);d=read(i)
    si=d['source']['id'];ri=d['reading']['id'];need(d['source']==pin(si) and d['reading']==pin(ri) and d['source_event']==m.d['source']['event'],'stale exact source acoustic evidence')
    return work(read(si),read(ri),d,pin(i))
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact source acoustic work declaration')
    hits=[x for x in project['stages'] if x.get('makes')==[o] and x.get('run')==['{py}',WORKER,MODE]];ids=[i for i in s if rec[i][1]['kind']!='code']
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0]['inputs']==ids and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact source acoustic work roles required')
    return hits[0]
def receipt(o,sha,selected,guards):
    need(o==declaration(o['id']) and W.ishex(sha) and roles(x['kind'] for x in selected if x['kind']!='code') and all(x['kind']=='code' for x in guards) and len({x['id'] for x in selected+guards})==len(selected+guards),'wrong source acoustic work receipt')
    return dict(format=RULES,mode=MODE,diagnostic=True,output={**o,'sha256':sha},selected=selected,guards=guards,production_release=False)
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private acoustic source work scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);raw=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d,'acoustic source work changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'acoustic source work changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return receipt(declared,W.sha(raw),[RT.pin(rec,i) for i in selected],[RT.pin(rec,i) for i in guards])
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact source acoustic work packet; no actual audio or resource assignment',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='independent exact source scope and whole runtime sound roster replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'diagnostic source acoustic work only');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale source acoustic work')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign source acoustic work path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','source acoustic work differs from independent exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'source acoustic ancestry changed')
        return [row('TSRAW-01','PASS','exact source acoustic review work only'),row('TSRAW-02','NEEDS REVIEW','native cue/receiver/material, supplied sound rights/listening and actual cross-cut perspective held')]
    except (PC.Hold,MA.Refused) as e:return [row('TSRAW-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSRAW-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-runtime-sound',department='sound',purpose=p,applies_to=['studio'],inputs=[R.KIND],unit='artifact',tolerance='exact current source scene, event, context, lexical and immutable narrator sample scope',tolerance_source='independently replayed whole-source runtime roster and current source event/lexical metadata',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent licensed source and acoustic review unavailable; numerical controls only',faults=['scene_runtime_acoustic_work:test_two_source_work_packets','scene_runtime_acoustic_work:test_no_scope']) for i,p in [('TSRAW-01','exact source acoustic review work'),('TSRAW-02','actual native acoustic evidence and local supplied sound remain held')]]
