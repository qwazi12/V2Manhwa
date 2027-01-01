"""Exact sample-addressed assembly admission; no audio output is performed.

Local independently approved effects-only masters and the one original
global narrator supply known sample spans. No local voice, overlapping
segments, automatic duck/fade, tail import, resampling or PCM modification.
The source scene roster/timing is still diagnostic, so this is a distinct
private assembly candidate, never a production sound-master or mux ancestor.
"""
from pathlib import Path
from fractions import Fraction
from collections import Counter
from manifest import Manifest
from finish import local_audio_scope as LA,scene_local_audio_intent as I,scene_runtime_sound_roster as R,sound_master as SM,scene_local_effects_master as LM,production_cels as PC,production_cel_worker as CW
from narration import scene_narration_review as G,scene_local_timing as L
from motion import scene_runtime as RT,worker as W
from studio import media_authority as MA,role_output as RO
from world import precipitation_coordinator as TREE
WORKER='finish/scene_global_audio_assembly.py';KIND=MODE='typed-scene-global-audio-assembly';RULES=KIND+'-1'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid global audio assembly identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    c=Counter(kinds);n=c.pop(I.KIND,0);m=c.pop(LM.KIND,0);v=c.pop(G.KIND,0)
    return n>=1 and n==m and v in (0,1) and c==Counter({R.KIND:1})
def fullpin(p,k=None):
    need(type(p) is dict and set(p)=={'id','kind','version','fp','sha256'} and type(p['id']) is str and p['id'] and type(p['version']) is int and p['version']>0 and W.ishex(p['fp']) and W.ishex(p['sha256']) and (k is None or p['kind']==k),'invalid exact audio assembly pin')
    return p
def oldpin(p):
    return {k:v for k,v in p.items() if k!='kind' and k!='fp'}|{'fingerprint':p['fp']}
def span(x,N):
    need(type(x) is list and len(x)==2 and all(type(i) is int for i in x) and 0<=x[0]<x[1]<=N,'invalid exact half-open audio sample span')
    return x
def local_master(doc,mp,ep,motion,N,intent,ip):
    """Exact already independently listened local master, no legacy alias."""
    fullpin(mp,LM.KIND);fullpin(ep,'sound-worker-pcm');fullpin(motion,'motion')
    D=doc['master'];need(doc==LM.scope(intent,ip,D,D['roles']),'foreign independently scoped local effects master')
    need(D['roles']['motion']==oldpin(motion) and D['roles']['effects']==oldpin(ep) and D['clock']['samples_per_channel']==N,'foreign exact local effects/native motion source')
    cues=[dict(cue=q['id'],cause=q['cause'],samples=q['samples'],asset_pcm_sha256=q['asset_pcm_sha256']) for q in D['cue_scope']]
    return dict(effects=ep,effects_pcm_sha256=D['pcm']['pcm_sha256']['effects'],local_samples=[0,N],native_motion=motion,cues=cues,local_voice_included=False,local_mix_reused=False,actual_pcm_read=False)

def scope(roster,rosterpin,records,narrator=None,narratorpin=None,local_timing=None):
    """Pure exact sample-addressed global assembly intent. No source or
    PCM access, no signature inference. Live wrapper independently replays
    every current registered predecessor before using this function."""
    fullpin(rosterpin,R.KIND);need(roster['format']==R.RULES and roster['production_blocking'] is True and roster['source_work_only'] is True and roster['production_release'] is False and roster['actual_audio_verified'] is False and roster['automatic_mix'] is False,'foreign or relabelled whole-source sound roster')
    total=roster['global_samples'][1];need(roster['global_samples']==[0,total] and type(total) is int and 0<total<=SM.MAX_N and roster['sample_rate']==48000,'invalid original global audio clock')
    need(type(records) is list and len(records)==len(roster['scenes'])>=1,'missing/extra actual source scene master')
    spoken=roster['local_narrator_timing'] is not None
    need((narrator is not None)==(narratorpin is not None)==(local_timing is not None)==spoken,'missing or foreign original global narrator proof')
    source_voice=None;protected=[];wordids=[];cursor=0;out=[];used=set()
    for s,x in zip(roster['scenes'],records):
        need(set(x)=={'intent','intent_pin','master','master_pin','ordinary_plan','effects_pin','motion_pin'},'wrong exact scene master record shape')
        a,b=span(s['global_samples'],total);need(a==cursor and s['local_samples']==[0,b-a] and s['actual_sounds']==[] and s['actual_silence'] is None and s['automatic_carry'] is False,'global source scene sample gap, overlap or inferred sound carry');cursor=b
        i=x['intent'];ip=fullpin(x['intent_pin'],I.KIND);mp=fullpin(x['master_pin']);plan=fullpin(x['ordinary_plan'],'plan-2')
        ep=fullpin(x['effects_pin']);motion=fullpin(x['motion_pin'],'motion')
        pins=[ip['id'],mp['id'],ep['id'],plan['id'],motion['id']];need(len(set(pins))==len(pins) and not used&set(pins),'duplicate/aliased per-scene master source role');used.update(pins)
        need(i['format']==I.RULES and i['authority']=='CURRENT_SOURCE_DOCUMENTARY_LOCAL_AUDIO_SCOPE_ONLY_NOT_AUDIO_INTENT_ALIAS' and i['source']==roster['source'] and i['reading']==roster['reading'] and i['source_event']==roster['source_event'] and i['join_sha256']==roster['join_sha256'] and i['global_audio_intent']==roster['global_audio_intent'] and i['production_release'] is False and i['local_voice_authorized'] is False and i['actual_sound_approved'] is False,'foreign local approved source audio intent')
        need(i['scene']==s['scene'] and i['location']==s['location'] and i['source_units']==s['source_units'] and i['source_events']==[q['event'] for q in s['source_events']] and i['global_samples']==[a,b] and i['local_samples']==[0,b-a] and i['original_global_samples']==[0,total] and i['global_narration']==('spoken' if spoken else 'wordless'),'foreign scene/source/native/audio window')
        need(i['local_speech_action_hold'] is False,'unresolved local source speech cannot enter effects-only master assembly')
        master=local_master(x['master'],mp,ep,motion,b-a,i,ip)
        nr=s['original_narrator_local'];need((nr is not None)==spoken,'missing or invented local narrator fragment')
        local_protected=[]
        if spoken:
            need(nr['original_samples']==[a,b] and nr['local_samples']==[0,b-a] and nr['acoustic_carry_authorized'] is False and nr['actual_scene_silence'] is None,'foreign original local narrator window')
            words=[q for q in nr['original_narrator_fragments'] if q['kind']=='NARRATOR_WORD'];wordids.extend(q['original']['i'] for q in words)
            shotids={q['global_shot'] for q in words}
            local_protected=[q['global_samples'] for q in s['shot_context'] if q['global_shot'] in shotids]
            need(len(local_protected)==len(shotids),'missing exact protected narrator source shot')
            protected.extend(local_protected)
        cues=[]
        for q in master['cues']:
            x0,y0=q['samples'];z=[a+x0,a+y0]
            need(not any(max(z[0],u)<min(z[1],v) for u,v in local_protected),'actual local effect overlaps original narrator-protected shot; no automatic duck or cue suppression')
            cues.append(dict(**q,global_samples=z))
        out.append(dict(scene=s['scene'],location=s['location'],source_units=s['source_units'],source_events=i['source_events'],local_audio_intent=ip,ordinary_plan=plan,approved_local_master=mp,effects=ep,effects_pcm_sha256=master['effects_pcm_sha256'],native_motion=motion,source_samples=[0,b-a],destination_samples=[a,b],cues=cues,protected_original_narrator_samples=local_protected,local_voice_included=False,local_mix_reused=False,tail_imported=False,gain=[1,1],resample=False,fade=False))
    need(cursor==total and wordids==roster['original_word_ids'] and wordids==list(range(len(wordids))),'global source audio/word sample coverage differs')
    if spoken:
        fullpin(narratorpin,G.KIND);need(narrator['format']==G.RULES and narrator['source_event']==roster['source_event'] and narrator['reviewed_global_original_clock'] is True and narrator['actual_pcm_identity_replayed'] is True and narrator['actual_mix_verified'] is False and narrator['retimed'] is False and narrator['production_blocking'] is True and narrator['production_release'] is False,'missing current independent original narrator scope')
        need(local_timing['reviewed_global']==narratorpin and local_timing['source_event']==roster['source_event'] and local_timing['source_timing']['join_sha256']==roster['join_sha256'] and local_timing['source_timing']['scenes']==[s['original_narrator_local'] for s in roster['scenes']] and local_timing['source_timing']['gap_ownership']==narrator['gap_ownership'],'foreign independent original global timing or gap ownership')
        p=narrator['independent_review']['original_pcm'];ap=fullpin(narrator['original_audio'],G.AUDIO)
        need(p['raw_sha256']==ap['sha256'] and W.ishex(p['pcm_sha256']) and p['samples_per_channel']==total and p['rate']==48000 and p['width']==2 and p['channels'] in (1,2) and Fraction(*p['duration'])==Fraction(total,48000),'foreign exact original narrator PCM identity/clock')
        source_voice=dict(review=narratorpin,source_audio=ap,pcm_sha256=p['pcm_sha256'],source_channels=p['channels'],source_samples=[0,total],destination_samples=[0,total],channel_mapping='DUPLICATE_MONO_EXACT' if p['channels']==1 else 'UNCHANGED_STEREO',gain=[1,1],once=True,retime=False)
    cuts=[];need(len(roster['cuts'])==len(out)-1,'missing exact source cut scope')
    for left,right,c in zip(out,out[1:],roster['cuts']):
        need(c['from_scene']==left['scene'] and c['to_scene']==right['scene'] and c['from_location']==left['location'] and c['to_location']==right['location'] and c['global_sample']==left['destination_samples'][1]==right['destination_samples'][0] and c['tail_carry_authorized'] is False and c['previous_bed_reused'] is False and c['actual_acoustic_continuity'] is None,'foreign or automatically carried source acoustic cut')
        cuts.append(dict(cut=c['cut'],from_scene=left['scene'],to_scene=right['scene'],global_sample=c['global_sample'],method='EXACT_HARD_BOUNDARY_ONLY',actual_tail=None,actual_acoustic_continuity=None,automatic_fade=False,actual_cross_cut_review_verified=False,required='INDEPENDENT_EXACT_BOUNDARY_LISTENING_AND_SOURCE_ACOUSTIC_DISPOSITION'))
    return dict(format=RULES,authority='EXACT_SOURCE_PCM_SAMPLE_ASSEMBLY_ADMISSION_METADATA_ONLY',source_roster=rosterpin,source=roster['source'],reading=roster['reading'],source_event=roster['source_event'],join_sha256=roster['join_sha256'],global_audio_intent=roster['global_audio_intent'],sample_rate=48000,channels=2,samples_per_channel=total,global_samples=[0,total],local_effects=out,original_narrator=source_voice,protected_original_narrator_samples=protected,cut_review=cuts,
        arithmetic='SIGNED_INT16_EXACT_ADDITIVE_NO_CLIPPING_NO_GAIN_NO_FADES',whole_master_pcm_sha256=None,actual_pcm_written=False,actual_mix_verified=False,actual_listening_verified=False,production_blocking=True,production_release=False)

def combine_sample(effects,original=None,*,protected=False):
    """Future deterministic scalar kernel, not an execution or approval API.
    Inputs are integer values, no WAV/codec/arrays or automatic gain.
    """
    need(type(effects) in (tuple,list) and len(effects)==2 and all(type(x) is int and -32766<=x<=32766 for x in effects),'invalid effects sample value')
    need(type(protected) is bool,'exact narrator protection flag required')
    if original is None:voice=(0,0)
    else:
        need(type(original) in (tuple,list) and len(original) in (1,2) and all(type(x) is int and -32766<=x<=32766 for x in original),'invalid original narrator sample value')
        voice=(original[0],original[-1])
    need(not protected or effects==(0,0) or effects==[0,0],'protected narrator cannot be changed by effects')
    v=tuple(a+b for a,b in zip(effects,voice));need(all(-32766<=x<=32766 for x in v),'global audio combination clips; explicit source rework required')
    return v

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong global audio assembly declaration')
    ids=[i for i in s if rec[i][1]['kind']!='code']
    hits=[x for x in project['stages'] if x.get('run')==['{py}',WORKER,MODE] and x.get('makes')==[o]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0]['inputs']==ids and not hits[0].get('guard_inputs') and not any(rec[i][1]['kind']!='code' for i in g) and roles(rec[i][1]['kind'] for i in ids),'exact complete diagnostic source assembly admission required')
    return hits[0]
def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not any(rec[i][1]['kind']!='code' for i in g) and m.source_ok(),'wrong current whole-source audio assembly scope')
    from gateset import Ctx
    def pin(i):return RT.pin(rec,i)
    def read(i):return RT.read(rec,i)
    def select(k):return [i for i in ids if rec[i][1]['kind']==k]
    def replay(module,i,wanted):
        doc=module.declaration(i)
        with MA.stage_scope(m,c.project,module.MODE,doc):
            F=module.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait([(q['rule'],q['verdict']) for q in F]==wanted,'independent exact source/PCM predecessor held')
        MA.active(MODE)
    def ancestors(i):
        seen=set()
        def walk(j):
            for k in PC.selected(rec[j][1]):
                if k not in seen:seen.add(k);walk(k)
        walk(i);return seen
    ri=select(R.KIND)[0];need(rec[ri][1]['draft'],'source roster must remain diagnostic')
    roster=read(ri);local={read(i)['scene']:i for i in select(I.KIND)};masters={read(i)['scene']:i for i in select(LM.KIND)}
    scenes=[x['scene'] for x in roster['scenes']]
    need(len(set(scenes))==len(scenes)==len(local)==len(masters)==len(select(I.KIND))==len(select(LM.KIND)) and set(scenes)==set(local)==set(masters),'missing, foreign or duplicate local approved effects scope')
    records=[];checks=[]
    # Exact semantic current ancestry, roles and source event before any
    # local PCM replay; the distinct LM gate then independently listens/rebinds.
    for scene in roster['scenes']:
        sid=scene['scene'];li=local[sid];mi=masters[sid];a=read(li);d=read(mi)
        need(not rec[li][1]['draft'] and not rec[mi][1]['draft'] and li in PC.selected(rec[mi][1]) and d['local_audio_intent']==pin(li),'local master does not select its exact approved current audio scope')
        r=scene['local_sound_work'];wi=r['id'];need(r==pin(wi) and wi in PC.selected(rec[ri][1]) and read(wi)['plan']==a['plan'],'foreign local sound work plan in source roster')
        refs=d['master']['roles'];mo=refs['motion']['id'];ep=refs['effects']['id'];sh=refs['shots']['id']
        need({mo,ep,sh}<=set(PC.selected(rec[mi][1])) and refs['motion']==oldpin(pin(mo)) and refs['effects']==oldpin(pin(ep)) and refs['shots']==oldpin(pin(sh)),'foreign exact scoped master motion or PCM source')
        ps=[j for j in PC.selected(rec[sh][1]) if rec[j][1]['kind']=='plan-2']
        need(len(ps)==1 and li in PC.selected(rec[sh][1]) and ps[0] in ancestors(mo),'foreign local ordinary plan/shot/motion ancestry')
        LA.registered_bind(m,c.project,ps[0],li)
        records.append(dict(intent=a,intent_pin=pin(li),master=d,master_pin=pin(mi),ordinary_plan=pin(ps[0]),effects_pin=pin(ep),motion_pin=pin(mo)))
        checks.append((li,mi))
    narrator=np=lt=None
    if roster['local_narrator_timing'] is not None:
        need(len(select(G.KIND))==1,'missing original independently reviewed global narrator')
        gi=select(G.KIND)[0];ti=roster['local_narrator_timing']['id'];need(roster['local_narrator_timing']==pin(ti) and ti in ancestors(ri) and gi in PC.selected(rec[ti][1]) and read(ti)['reviewed_global']==pin(gi),'foreign exact global narrator or local source projection')
        narrator=read(gi);np=pin(gi);lt=read(ti)
    else:need(not select(G.KIND),'foreign global narration in wordless source assembly')
    d=scope(roster,pin(ri),records,narrator,np,lt)
    replay(R,ri,[('TSRSR-01','PASS'),('TSRSR-02','NEEDS REVIEW')])
    if narrator is not None:
        replay(G,gi,[('SNRG-01','PASS'),('SNRG-02','NEEDS REVIEW')])
    for li,mi in checks:
        PC.approved(c,m,[li,mi]);replay(I,li,[('TSLAI-01','PASS')]);replay(LM,mi,[('TSLEM-01','PASS')])
    return d
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'separate signed whole-source assembly read scope required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);raw=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d,'whole-source audio assembly ancestry changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'whole-source audio assembly bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,True,declared,raw,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current whole-source effects master + one original narrator sample assembly, actual mix and independent review held',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='independent exact local PCM/listening/source-cut/narrator identity replay; no global audio written',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'whole-source assembly diagnostic only');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale whole-source audio assembly')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign whole-source audio assembly path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','whole-source audio assembly differs from exact independent replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'whole-source audio assembly ancestry changed')
        return [row('TSGAA-01','PASS','exact source master spans plus original narrator once; no global PCM'),row('TSGAA-02','NEEDS REVIEW','actual global mix, original narrator protection, cross-cut acoustic continuity, independent listening and final audiovisual review required')]
    except (PC.Hold,MA.Refused) as e:return [row('TSGAA-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSGAA-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-runtime-sound',department='sound',purpose=p,applies_to=['studio'],inputs=[R.KIND,I.KIND,LM.KIND,G.KIND],unit='artifact',tolerance='exact complete source-local sample spans and independently replayed original narrator once',tolerance_source='current independent source, PCM/listening and original narration timing',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual separately approved local effects masters and original narrator unavailable; inert numeric controls only',faults=['scene_global_audio_assembly:test_two_actual_source_clocks','scene_global_audio_assembly:test_no_scope']) for i,p in [('TSGAA-01','exact global source assembly admission'),('TSGAA-02','actual global mix/listening/final approval still held')]]
