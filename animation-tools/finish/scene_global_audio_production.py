"""Non-draft whole-source audio admission from approved local effect masters.

No diagnostic R/G ancestry, local narrator duplication, auto-tail, fade,
resampling, normalization, new synthesis or release. The canonical source
assembly is freshly derived from original current independently read source.
Actual composition can run only in a distinct future signed execution stage.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from finish import scene_local_audio_intent as I,scene_local_effects_master as LM,local_audio_scope as LA,sound_master as SM,production_cels as PC,production_cel_worker as CW
from narration import global_narrator_production as G
from plan import story_scene_assembly as SA,story_scene_jobs as J,story_scene_join as JOIN
from studio import signer as SG,media_authority as MA,role_output as RO
from studio.reader_attestation import principal_identity
from studio.source_review_identity import apart
from motion import scene_runtime as RT,worker as W
from world import precipitation_coordinator as TREE
WORKER='finish/scene_global_audio_production.py';ADMISSION='approved-scene-global-audio-admission'
MODE=KIND=ADMISSION;RULES=ADMISSION+'-1';REVIEW='global-audio-transition-independent-review';REVIEW_RULES=REVIEW+'-1'
VERSION='global-scene-audio-admission-module-1'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid whole-source audio admission identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    kinds=list(kinds)
    from finish import chapter_local_audio_intent as CI
    from studio import chapter_global_source_scope as CG
    from narration import chapter_scene_narration_record as CN
    C=Counter(kinds)
    if CG.KIND in C:
        n=C.pop(CI.KIND,0);m=C.pop(LM.KIND,0);v=C.pop(CN.NARRATOR,0)
        return n>=1 and n==m and v in (0,1) and C==Counter({CG.KIND:1,'audio-intent':1})
    C=Counter(kinds);n=C.pop(I.KIND,0);m=C.pop(LM.KIND,0);v=C.pop(G.NARRATOR,0)
    return n>=1 and n==m and v in (0,1) and C==Counter({'story-source':1,'story-reading':1,'audio-intent':1})
def oldpin(p):return {k:v for k,v in p.items() if k not in ('kind','fp')}|{'fingerprint':p['fp']}
def source_scope(src,rd,intent,sp,rp,ip,event,scope_sha,records,narrator=None,np=None):
    """Exact fresh canonical source sample scope, never approval by shape.

    Caller verifies every independently approved local master and original
    narrator before accepting this metadata in the non-draft coordinator.
    """
    for p,k in ((sp,'story-source'),(rp,'story-reading'),(ip,'audio-intent')):G.pin_shape(p,k)
    need(type(event) is str and event and W.ishex(scope_sha),'exact current source grant required')
    need(intent.get('format')=='audio-intent-1' and intent.get('narration') in ('spoken','wordless') and intent.get('effects') is True and isinstance(intent.get('reason'),str) and intent['reason'].strip() and 'mix_requirements' not in intent,'exact original global audio intent; authored mix requirements need explicit scoped projection')
    a=SA.compile(src,rd);j=J.compile(src,rd,a);join=JOIN.compile(src,rd,a,j)
    total=a['clock']['plan_frames']*2000;need(type(total) is int and 0<total<=SM.MAX_N,'invalid canonical full source sample clock')
    spoken=intent['narration']=='spoken';need((narrator is not None)==(np is not None)==spoken,'missing or foreign independently approved original global narrator')
    nvoice=None;protected=[];all_words=[]
    if spoken:
        G.pin_shape(np,G.NARRATOR);need(narrator['format']==G.rules(G.NARRATOR) and narrator['authority']=='CURRENT_APPROVED_ORIGINAL_GLOBAL_NARRATOR_ONLY_NO_MIX_OR_RELEASE' and narrator['source']==sp and narrator['reading']==rp and narrator['global_audio_intent']==ip and narrator['source_event']==event and narrator['source_scope_sha256']==scope_sha and narrator['join_sha256']==join['join_sha256'] and narrator['global_samples']==[0,total] and narrator['retimed'] is False and narrator['actual_mix_verified'] is False and narrator['production_release'] is False,'foreign or relabelled original approved global narrator')
        ap=G.pin_shape(narrator['original_audio'],G.AUDIO);pcm=narrator['original_pcm']
        need(pcm['raw_sha256']==ap['sha256'] and W.ishex(pcm['pcm_sha256']) and pcm['rate']==48000 and pcm['width']==2 and pcm['channels'] in (1,2) and pcm['samples_per_channel']==total,'foreign exact original PCM identity')
        nvoice=dict(original_narrator=np,source_audio=ap,pcm_sha256=pcm['pcm_sha256'],channels=pcm['channels'],source_samples=[0,total],destination_samples=[0,total],channel_mapping='UNCHANGED_STEREO' if pcm['channels']==2 else 'DUPLICATE_MONO_EXACT',once=True,gain=[1,1],retime=False)
        p=narrator['projection'];need(p['source_sha256']==src['sha256'] and p['reading_sha256']==join['reading_sha256'] and p['join_sha256']==join['join_sha256'] and p['original_global_samples']==[0,total] and not p['gap_ownership']['missing_local_source_fragments'] and p['retimed'] is False and [x['scene'] for x in p['scenes']]==[x['id'] for x in a['scenes']],'foreign approved global narrator original/local source projection')
    need(type(records) is list and len(records)==len(a['scenes'])>=1,'every canonical source scene independently approved local effects master required')
    used=set();out=[];cursor=0
    for n,(s,k,x) in enumerate(zip(a['scenes'],j['scenes'],records)):
        sid=s['id'];lo,hi=k['window']['native_range'];start,end=lo*200,hi*200
        need(start==cursor and start<end<=total and k['scene']==sid,'canonical source scene sample gap/overlap');cursor=end
        need(set(x)=={'intent','intent_pin','master','master_pin','motion','effects','plan'},'wrong exact local master record scope')
        li=G.pin_shape(x['intent_pin'],I.KIND);lm=G.pin_shape(x['master_pin'],LM.KIND);mo=G.pin_shape(x['motion'],'motion');ep=G.pin_shape(x['effects'],'sound-worker-pcm');pl=G.pin_shape(x['plan'],'plan-2')
        refs=[z['id'] for z in (li,lm,mo,ep,pl)];need(len(set(refs))==len(refs) and not used&set(refs),'foreign duplicate/aliased scene effect source artifact');used.update(refs)
        z=x['intent'];need(LA.local(z) and not LA.voice_required(z,samples=end-start) and z['source']==sp and z['reading']==rp and z['global_audio_intent']==ip and z['source_event']==event and z['join_sha256']==join['join_sha256'] and z['scene']==sid and z['location']==k['location'] and z['source_units']==k['source_units'] and z['source_events']==k['source_events'] and z['scene_job_sha256']==k['job_sha256'] and z['local_native_range']==[0,hi-lo] and z['global_native_range']==[lo,hi] and z['global_samples']==[start,end] and z['original_global_samples']==[0,total] and z['global_narration']==intent['narration'],'foreign exact approved source scene audio scope')
        m=x['master'];d=m['master'];need(m==LM.scope(z,li,d,d['roles']) and d['roles']['motion']==oldpin(mo) and d['roles']['effects']==oldpin(ep),'foreign local approved master native/effects exact source')
        local_protected=[]
        shots=[q for q in join['narration']['shots'] if q['scene']==sid]
        if spoken:
            p=narrator['projection']['scenes'][n];need(p['scene']==sid and p['location']==k['location'] and p['source_plan_sha256']==s['plan']['plan_sha256'] and p['original_samples']==[start,end] and p['local_samples']==[0,end-start] and p['acoustic_carry_authorized'] is False and p['actual_scene_silence'] is None,'foreign exact narrator local source fragment scope')
            words=[q for q in p['original_narrator_fragments'] if q['kind']=='NARRATOR_WORD'];all_words.extend(q['original']['i'] for q in words)
            shotids={q['global_shot'] for q in words}
            local_protected=[[v*200 for v in q['native_range']] for q in shots if q['id'] in shotids]
            need(len(local_protected)==len(shotids),'narrator word lacks exact current native source shot')
            protected.extend(local_protected)
        cues=[]
        for q in d['cue_scope']:
            u,v=q['samples'];gs=[start+u,start+v]
            need(not any(max(gs[0],x0)<min(gs[1],y0) for x0,y0 in local_protected),'local effect cue enters original narrator protected source shot; no auto-duck or drop')
            cues.append(dict(id=q['id'],cause=q['cause'],local_samples=q['samples'],global_samples=gs,asset_pcm_sha256=q['asset_pcm_sha256']))
        out.append(dict(scene=sid,location=k['location'],source_units=k['source_units'],source_events=k['source_events'],scene_job_sha256=k['job_sha256'],source_plan_sha256=s['plan']['plan_sha256'],global_native_range=[lo,hi],local_native_range=[0,hi-lo],global_samples=[start,end],local_samples=[0,end-start],local_audio_intent=li,local_effects_master=lm,ordinary_plan=pl,native_motion=mo,effects=ep,effects_pcm_sha256=d['pcm']['pcm_sha256']['effects'],cues=cues,protected_original_narrator_samples=local_protected,local_voice_included=False,tail_imported=False,gain=[1,1],resample=False,fade=False))
    need(cursor==total and all_words==list(range(len(all_words))),'canonical full original sample/word identity incomplete')
    if spoken:need(len(all_words)==sum(q['kind']=='NARRATOR_WORD' for p in narrator['projection']['scenes'] for q in p['original_narrator_fragments']),'duplicate or omitted narrator word')
    cuts=[]
    need(len(join['cuts'])==len(out)-1,'exact canonical source cuts differ')
    for left,right,c in zip(out,out[1:],join['cuts']):
        cut=c['native_tick']*200;need(c['from_scene']==left['scene'] and c['to_scene']==right['scene'] and cut==left['global_samples'][1]==right['global_samples'][0],'foreign source cut identity')
        cuts.append(dict(cut=c['id'],from_scene=left['scene'],to_scene=right['scene'],from_location=left['location'],to_location=right['location'],global_sample=cut,source_cut_sha256=W.sha(W.canon(c)),method='NO_IMPLICIT_CARRY_EXACT_HARD_BOUNDARY_ONLY',actual_tail=None,automatic_crossfade=False,actual_boundary_listening_verified=False))
    return dict(format=RULES,authority='CURRENT_APPROVED_WHOLE_SOURCE_EXACT_LOCAL_EFFECTS_AND_ORIGINAL_NARRATOR_ADMISSION_ONLY',source=sp,reading=rp,source_event=event,source_scope_sha256=scope_sha,source_sha256=src['sha256'],reading_sha256=join['reading_sha256'],global_audio_intent=ip,join_sha256=join['join_sha256'],global_native_range=[0,total//200],global_samples=[0,total],sample_rate=48000,channels=2,rates=[24,48,60],scenes=out,cuts=cuts,original_narrator=nvoice,protected_original_narrator_samples=protected,transition_review_required=REVIEW,actual_mix_verified=False,actual_listening_verified=False,production_release=False)

def chapter_source_scope(cg,cgp,intent,ip,scope_sha,records,narrator=None,np=None):
    """Exact common chapter source-global audio admission, never a typed alias."""
    from studio import chapter_global_source_scope as CG
    from finish import chapter_local_audio_intent as CI
    from narration import chapter_scene_narration_record as CN,chapter_scene_timing as NT
    CG.docpin(cg,cgp,CG.KIND)
    need(cg['format']==CG.RULES and cg['origin']=='canonical-chapter-panels' and cg['scope_sha256']==CG.X.sha({k:v for k,v in cg.items() if k!='scope_sha256'}) and cg['production_release'] is False and cg['narration_timing_verified'] is False and cg['physical_verified'] is False and cg['visual_verified'] is False and W.ishex(scope_sha),'foreign exact chapter source clock')
    need(intent.get('format')=='audio-intent-1' and intent.get('narration') in ('wordless','spoken') and intent.get('effects') is True and type(intent.get('reason')) is str and intent['reason'].strip() and 'mix_requirements' not in intent,'exact original chapter global audio intent')
    G.pin_shape(ip,'audio-intent');spoken=intent['narration']=='spoken';N=cg['global_samples'][1]
    need(cg['global_samples']==[0,N] and cg['global_native_range']==[0,N//200] and N>0 and N%200==0 and N<=SM.MAX_N,'invalid exact canonical chapter audio sample terminal')
    need((narrator is not None)==(np is not None)==spoken,'missing or foreign original global chapter narrator')
    voice=None;protected=[];all_words=[];all_gaps=set()
    if spoken:
        CG.docpin(narrator,np,CN.NARRATOR)
        need(cg.get('original_narrator_clock_verified') is True and cg.get('narration_timing')==np and cg['clock']['authority']==NT.MEASURED and narrator['format']==CN.rules(CN.NARRATOR) and narrator['authority']=='CURRENT_CHAPTER_ORIGINAL_NARRATOR_CLOCK_ONLY_NO_METRIC_OR_RELEASE' and narrator['source']==cg['source'] and narrator['reading']==cg['reading'] and narrator['source_event']==cg['source_event'] and narrator['source_scope_sha256']==scope_sha and narrator['global_audio_intent']==ip and narrator['actual_pcm_identity_replayed'] is True and narrator['reviewed_global_original_clock'] is True and narrator['actual_mix_verified'] is False and narrator['production_release'] is False,'actual approved current chapter original narrator not bound to adopted clock')
        t=narrator['timing'];pcm=narrator['original_pcm'];ap=CN.pin_shape(narrator['original_audio'],CN.AUDIO)
        need(t['global_pcm_samples']==[0,N] and pcm['samples_per_channel']==N and pcm['rate']==48000 and pcm['width']==2 and pcm['channels'] in (1,2) and pcm['raw_sha256']==ap['sha256'] and W.ishex(pcm['pcm_sha256']),'foreign exact original narrator PCM')
        voice=dict(original_narrator=np,source_audio=ap,pcm_sha256=pcm['pcm_sha256'],channels=pcm['channels'],source_samples=[0,N],destination_samples=[0,N],channel_mapping='UNCHANGED_STEREO' if pcm['channels']==2 else 'DUPLICATE_MONO_EXACT',once=True,gain=[1,1],retime=False)
        need([r['scene'] for r in t['scenes']]==[r['scene'] for r in cg['scenes']],'missing exact chapter narrator scene samples')
    else:need(cg['clock']['authority']=='NEW_NATURAL_LOCAL_PROPOSAL_NOT_MEASURED_NARRATION' and cg.get('original_narrator_clock_verified',False) is False and 'narration_timing' not in cg,'wordless chapter cannot alias narrated source')
    need(type(records) is list and len(records)==len(cg['scenes'])>=1,'complete independently approved per-scene chapter effects roster required')
    out=[];used=set();cursor=0
    for j,(s,x) in enumerate(zip(cg['scenes'],records)):
        need(set(x)=={'intent','intent_pin','master','master_pin','motion','effects','plan'},'foreign chapter local effect record')
        li=G.pin_shape(x['intent_pin'],CI.KIND);lm=G.pin_shape(x['master_pin'],LM.KIND);mo=G.pin_shape(x['motion'],'motion');ep=G.pin_shape(x['effects'],'sound-worker-pcm');pl=G.pin_shape(x['plan'],'plan-2')
        refs={p['id'] for p in (li,lm,mo,ep,pl)};need(len(refs)==5 and not used&refs,'duplicate or aliased chapter source scene');used|=refs
        z=x['intent'];m=x['master'];d=m['master'];CG.docpin(z,li,CI.KIND);CG.docpin(m,lm,LM.KIND);a,b=s['global_samples'];lo,hi=s['global_native_range']
        need(a==cursor<b and [a,b]==[lo*200,hi*200] and z['format']==CI.RULES and z['chapter_scope']==cgp and z['join_sha256']==cg['scope_sha256'] and z['global_audio_intent']==ip and z['source']==cg['source'] and z['reading']==cg['reading'] and z['source_event']==cg['source_event'] and z['ordinary_plan']==pl==s['plan'] and z['plan']==s['runtime'] and z['scene']==s['scene'] and z['location']==s['canonical_location'] and all(z[k]==s[k] for k in ('source_units','source_events','source_panels','global_samples','global_native_range','local_samples','local_native_range')) and z['global_narration']==intent['narration'] and not LA.voice_required(z,samples=b-a),'foreign exact chapter local source/plan/clock/no-voice authorization')
        need(m==LM.scope(z,li,d,d['roles']) and d['roles']['motion']==oldpin(mo) and d['roles']['effects']==oldpin(ep),'foreign independently approved chapter local effects master')
        cursor=b;local_protected=[]
        if spoken:
            r=t['scenes'][j];v=z['reviewed_original_narrator']
            need(v['narrator']==np and v['timing_sha256']==t['timing_sha256'] and v['original_audio']==ap and v['original_fragments_sha256']==W.sha(W.canon(r['fragments'])) and r['global_pcm_samples']==[a,b],'foreign exact once-only chapter narrator local fragment')
            words=[f for f in r['fragments'] if f['kind']=='NARRATOR_WORD'];all_words.extend(f['original']['i'] for f in words);shotids={f['original']['shot_id'] for f in words}
            local_protected=[[q['global_frames'][0]*2000,q['global_frames'][1]*2000] for q in r['shots'] if q['global_shot'] in shotids]
            need(len(local_protected)==len(shotids),'chapter narrator word lacks exact source shot');protected.extend(local_protected)
            for f in r['fragments']:
                if f['kind']=='NO_NARRATOR_SPEECH_GAP':
                    g=(f['original']['id'],f['original']['shot_id']);need(g not in all_gaps,'duplicate original narrator gap');all_gaps.add(g)
        cues=[]
        for q in d['cue_scope']:
            u,v=q['samples'];gs=[a+u,a+v];need(not any(max(gs[0],x)<min(gs[1],y) for x,y in local_protected),'chapter cue enters protected original narrator shot; no auto-duck')
            cues.append(dict(id=q['id'],cause=q['cause'],local_samples=[u,v],global_samples=gs,asset_pcm_sha256=q['asset_pcm_sha256']))
        out.append(dict(scene=s['scene'],location=s['canonical_location'],source_units=s['source_units'],source_events=s['source_events'],source_panels=s['source_panels'],source_panel_roles=s['source_panel_roles'],source_plan_sha256=s['local_plan_sha256'],global_native_range=[lo,hi],local_native_range=[0,hi-lo],global_samples=[a,b],local_samples=[0,b-a],local_audio_intent=li,local_effects_master=lm,ordinary_plan=pl,native_motion=mo,effects=ep,effects_pcm_sha256=d['pcm']['pcm_sha256']['effects'],cues=cues,protected_original_narrator_samples=local_protected,local_voice_included=False,tail_imported=False,gain=[1,1],resample=False,fade=False))
    need(cursor==N,'incomplete chapter global effect sample coverage')
    if spoken:need(all_words==list(range(len(t['independent_review_scope']['words']))) and all_gaps=={(f['gap']['id'],f['gap']['shot_id']) for f in t['independent_review_scope']['gaps']},'incomplete original narrator words/gaps')
    cuts=[];need(len(cg['cuts'])==len(out)-1,'missing canonical chapter cut roster')
    for l,r,c in zip(out,out[1:],cg['cuts']):
        cut=dict(c,id='chapter-cut:'+c['from_scene']+':'+c['to_scene'],native_tick=c['global_native_i'],origin='canonical-chapter-panels')
        need(c['from_scene']==l['scene'] and c['to_scene']==r['scene'] and c['global_sample']==l['global_samples'][1]==r['global_samples'][0] and c['actual_transition_verified'] is False and c['diegetic_elapsed'] is None and c['transport'] is None,'foreign exact chapter hard cut')
        cuts.append(dict(cut=cut['id'],from_scene=l['scene'],to_scene=r['scene'],from_location=l['location'],to_location=r['location'],global_sample=c['global_sample'],source_cut_sha256=W.sha(W.canon(cut)),method='NO_IMPLICIT_CARRY_EXACT_HARD_BOUNDARY_ONLY',actual_tail=None,automatic_crossfade=False,actual_boundary_listening_verified=False))
    return dict(format=RULES,authority='CURRENT_APPROVED_WHOLE_SOURCE_EXACT_LOCAL_EFFECTS_AND_ORIGINAL_NARRATOR_ADMISSION_ONLY',origin='canonical-chapter-panels',source_work=cgp,metric_work=cg['source_work'],chapter_scope_sha256=cg['scope_sha256'],assembly_sha256=cg['scope_sha256'],**{k:cg[k] for k in ('source','normalized','reading','chapter_record','source_event','canonical_panels','credit_only_panels','global_native_range','global_samples')},source_scope_sha256=scope_sha,global_audio_intent=ip,join_sha256=cg['scope_sha256'],sample_rate=48000,channels=2,rates=[24,48,60],scenes=out,cuts=cuts,original_narrator=voice,protected_original_narrator_samples=protected,transition_review_required=REVIEW,actual_mix_verified=False,actual_listening_verified=False,production_release=False)

def transition_witness(admission,pin,review):
    """Unsigned exact source/acoustic transition intent; actual mix listening
    remains a separate successor. Does not authorize tails or implicit fade."""
    G.pin_shape(pin,KIND)
    need(admission['format']==RULES and admission['actual_mix_verified'] is False and admission['production_release'] is False,'wrong exact source admission subject')
    need(type(review) is dict and set(review)=={'cuts','observed'} and type(review['cuts']) is list and len(review['cuts'])==len(admission['cuts']),'full independent exact boundary transition scope required')
    for want,got in zip(admission['cuts'],review['cuts']):
        need(type(got) is dict and set(got)=={'cut_scope','decision','observed'} and got['cut_scope']==want and got['decision']=='INDEPENDENTLY_APPROVED_HARD_BOUNDARY_NO_CARRY','foreign or unsupported source acoustic carry/tail/crossfade decision')
        G.SR.statement(got['observed'])
    G.SR.statement(review['observed'])
    return dict(rule='GLOBAL-AUDIO-TRANSITION-WITNESS',verdict='PASS',observed='Independent exact source location and hard-boundary acoustic treatment approval, no implicit carry or actual mixed listening.',witness=dict(format=REVIEW_RULES,admission=pin,source_event=admission['source_event'],source_scope_sha256=admission['source_scope_sha256'],join_sha256=admission['join_sha256'],global_samples=admission['global_samples'],scene_master_pins=[x['local_effects_master'] for x in admission['scenes']],original_narrator=admission['original_narrator'],review=review))
def combine_sample(effects,original=None,*,protected=False):
    """Future scalar exact arithmetic only; no media read/write here."""
    need(type(effects) in (list,tuple) and len(effects)==2 and all(type(x) is int and -32766<=x<=32766 for x in effects) and type(protected) is bool,'invalid exact local effects sample')
    if original is None:v=(0,0)
    else:
        need(type(original) in (list,tuple) and len(original) in (1,2) and all(type(x) is int and -32766<=x<=32766 for x in original),'invalid exact original narrator sample')
        v=(original[0],original[-1])
    need(not protected or tuple(effects)==(0,0),'protected original narrator changed by local effect')
    result=tuple(x+y for x,y in zip(effects,v));need(all(-32766<=x<=32766 for x in result),'global PCM would clip; explicit source rework required')
    return result

def independent(m,i,gate,version,expected):
    v=m.verdict(i,gate,version);PC.wait(v is not None and v['verdict']=='PASS' and v['evidence']==[expected],'missing exact independent original global audio review')
    need(Path(m.trust).resolve()==Path(SG.PINNED).resolve(),'actual reviewer requires enrolled pinned production trust')
    owner=m.d['source'];need(principal_identity(v.get('by')) and principal_identity(owner.get('by')) and principal_identity(v['by'])!=principal_identity(owner['by']),'source owner cannot be own independent global audio reviewer')
    apart(v.get('key_id'),owner.get('key_id'))
    args=dict(action='verdict',i=i,gate=gate,rule_version=version,finding='',decision='PASS',evidence=v['evidence'])
    need(not m._signed(v,'reviewer',**args),'invalid/stale independent global audio signature')
    facts=m._facts(who=v['by'],key=v['key_id'],event=v['event'],time=v['time'],**args)
    need(SG.verify(facts,v['sig'],m.trust,'reviewer')=='reviewer','exact independent enrolled global audio reviewer required')
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d and live.source_ok(),'source and reviewer changed during global audio proof')
    return {k:v[k] for k in ('event','by','key_id')}|{'evidence_sha256':W.sha(W.canon(expected))}

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong approved source-global audio admission output')
    ids=[i for i in s if rec[i][1]['kind']!='code']
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and hits[0]['inputs']==ids and not hits[0].get('guard_inputs') and not any(rec[i][1]['kind']!='code' for i in g) and roles(rec[i][1]['kind'] for i in ids),'exact non-draft whole-source audio admission selected roles')
    return hits[0]
def derive(m,c,rec,s,g,declared):
    MA.active(MODE);MA.require(m,c.project,MODE,declared);declared_scope(c.project,declared,s,g,rec)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(m.source_ok() and all(not a['draft'] for _,a in rec.values()),'current approved whole-source audio input only, diagnostic ancestry forbidden')
    pin=lambda i:RT.pin(rec,i);read=lambda i:RT.read(rec,i)
    def select(k):return [i for i in ids if rec[i][1]['kind']==k]
    from gateset import Ctx
    from gates import voice
    def replay(module,i,wanted,new_mode=None):
        mo=new_mode or module.MODE;dec=module.declaration(mo,i) if new_mode else module.declaration(i)
        with MA.stage_scope(m,c.project,mo,dec):
            F=module.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait([(q['rule'],q['verdict']) for q in F]==wanted,'current independently approved source-global audio predecessor held')
        MA.active(MODE)
    def ancestors(i):
        seen=set()
        def walk(j):
            for k in PC.selected(rec[j][1]):
                if k not in seen:seen.add(k);walk(k)
        walk(i);return seen
    from studio import chapter_global_source_scope as CG
    from finish import chapter_local_audio_intent as CI
    from narration import chapter_scene_narration_record as CN
    chapter=bool(select(CG.KIND))
    if chapter:
        ci,ai=select(CG.KIND)[0],select('audio-intent')[0];cg=read(ci);intent=read(ai)
        need([i for i,b in m.d['artifacts'].items() if b['kind']=='audio-intent']==[ai] and not PC.selected(rec[ai][1]) and not PC.guarded(rec[ai][1]),'exact original chapter global audio intent')
        F=voice.intent(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai));need(F and F[0]['rule']=='NAR-01' and F[0]['verdict']=='PASS','original chapter audio intent refused')
        PC.approved(c,m,ids);replay(CG,ci,[('CGSS-01','PASS')]);need(cg['current_source_scope_verified'] is True and cg['source_event']==m.d['source']['event'],'current canonical chapter source held')
        li={read(i)['scene']:i for i in select(CI.KIND)};lm={read(i)['scene']:i for i in select(LM.KIND)};scenes=[j['scene'] for j in cg['scenes']]
        need(len(scenes)==len(li)==len(lm)==len(select(CI.KIND))==len(select(LM.KIND)) and set(scenes)==set(li)==set(lm),'missing/duplicate canonical chapter local effects')
        records=[]
        for sid in scenes:
            l,mi=li[sid],lm[sid];z=read(l);d=read(mi);need(l in PC.selected(rec[mi][1]) and ci in PC.selected(rec[l][1]),'foreign chapter local sound source role')
            refs=d['master']['roles'];mo,ep,sh=[refs[k]['id'] for k in ('motion','effects','shots')]
            need({mo,ep,sh}<=set(PC.selected(rec[mi][1])) and all(refs[k]==oldpin(pin(i)) for k,i in [('motion',mo),('effects',ep),('shots',sh)]),'foreign exact chapter native motion/effects/shot source')
            p=[i for i in PC.selected(rec[sh][1]) if rec[i][1]['kind']=='plan-2'];need(len(p)==1 and l in PC.selected(rec[sh][1]) and p[0] in ancestors(mo),'foreign exact chapter plan/shot/native motion')
            LA.registered_bind(m,c.project,p[0],l)
            replay(CI,l,[('CLAI-01','PASS')]);replay(LM,mi,[('TSLEM-01','PASS')])
            records.append(dict(intent=z,intent_pin=pin(l),master=d,master_pin=pin(mi),motion=pin(mo),effects=pin(ep),plan=pin(p[0])))
        n=select(CN.NARRATOR);need(len(n)==(1 if intent['narration']=='spoken' else 0),'wrong original chapter narrator count')
        if n:replay(CN,n[0],[('CNTR-02','PASS')],CN.NARRATOR)
        return chapter_source_scope(cg,pin(ci),intent,pin(ai),W.sha(W.canon(m.source_scope())),records,read(n[0]) if n else None,pin(n[0]) if n else None)
    si,ri,ai=[select(k)[0] for k in ('story-source','story-reading','audio-intent')]
    need([i for i,b in m.d['artifacts'].items() if b['kind']=='audio-intent']==[ai] and not PC.selected(rec[ai][1]) and not PC.guarded(rec[ai][1]),'exact original global audio intent required')
    F=voice.intent(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai));need(F and F[0]['rule']=='NAR-01' and F[0]['verdict']=='PASS','global original audio intent refused')
    src,rd,intent=read(si),read(ri),read(ai);a=SA.compile(src,rd);scenes=[q['id'] for q in a['scenes']]
    li={read(i)['scene']:i for i in select(I.KIND)};lm={read(i)['scene']:i for i in select(LM.KIND)}
    need(len(scenes)==len(li)==len(lm)==len(select(I.KIND))==len(select(LM.KIND)) and set(scenes)==set(li)==set(lm),'missing, duplicate or foreign canonical scene audio master')
    records=[];checks=[]
    for sid in scenes:
        l,mi=li[sid],lm[sid];q=read(l);d=read(mi)
        need(l in PC.selected(rec[mi][1]) and d['local_audio_intent']==pin(l),'local master does not select exact current local intent')
        refs=d['master']['roles'];mo,ep,sh=[refs[k]['id'] for k in ('motion','effects','shots')]
        need({mo,ep,sh}<=set(PC.selected(rec[mi][1])) and all(refs[k]==oldpin(pin(i)) for k,i in [('motion',mo),('effects',ep),('shots',sh)]),'foreign exact local master motion/effects/shot source')
        p=[i for i in PC.selected(rec[sh][1]) if rec[i][1]['kind']=='plan-2'];need(len(p)==1 and l in PC.selected(rec[sh][1]) and p[0] in ancestors(mo),'foreign local native scene plan/shot/motion')
        LA.registered_bind(m,c.project,p[0],l)
        records.append(dict(intent=q,intent_pin=pin(l),master=d,master_pin=pin(mi),motion=pin(mo),effects=pin(ep),plan=pin(p[0])))
        checks.append((l,mi))
    n=select(G.NARRATOR);need(len(n)==(1 if intent.get('narration')=='spoken' else 0),'wrong current original global narrator count')
    d=source_scope(src,rd,intent,pin(si),pin(ri),pin(ai),m.d['source']['event'],W.sha(W.canon(m.source_scope())),records,read(n[0]) if n else None,pin(n[0]) if n else None)
    PC.approved(c,m,ids)
    for l,mi in checks:replay(I,l,[('TSLAI-01','PASS')]);replay(LM,mi,[('TSLEM-01','PASS')])
    if n:replay(G,n[0],[('GNR-02','PASS')],G.NARRATOR)
    return d

def chapter_preflight(m,project,selected):
    from narration import chapter_scene_narration_record as CN
    ns=[i for i in selected if m.d['artifacts'][i]['kind']==CN.NARRATOR];need(len(ns)<=1,'duplicate chapter narrator')
    if ns:
        i=ns[0];o=CN.declaration(CN.NARRATOR,i)
        with MA.stage_scope(m,project,CN.NARRATOR,o):CN.preflight(m,project,CN.NARRATOR,o,PC.selected(m.d['artifacts'][i]))
        MA.active(MODE)

def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'separate signed private whole-source audio admission scope required')
    MA.active(MODE);MA.require(m,project,MODE,declared);chapter_preflight(m,project,selected)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards)
    d=derive(live,c,rec,selected,guards,declared);raw=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d,'whole-source audio admission ancestry changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'whole-source audio admission bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,False,declared,raw,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return dict(rule='GAA-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current whole-source original narrator and independently approved per-scene effects, admission only',evidence=dict(kind='measured',source='independent exact current canonical source/narrator/local PCM listening replay; no global mix',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and not a['draft'],'new nondraft global audio admission required')
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);chapter_preflight(m,c.project,PC.selected(a));rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale whole-source audio admission')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign whole-source audio admission path')
        d=derive(m,c,rec,s,g,o);need(c.file.read_bytes()==W.canon(d)+b'\n','whole-source audio admission differs from exact approved replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'whole-source audio admission ancestry changed')
        return [row('PASS','exact independently approved original source/local effects and original narrator once; transition, actual mixed listening and release remain separate')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id='GAA-01',family='typed-scene-runtime-sound',department='sound',purpose='exact non-draft approved local effects and original narrator global sample admission',applies_to=['studio'],inputs=['story-source','story-reading','audio-intent',I.KIND,LM.KIND,G.NARRATOR],unit='artifact',tolerance='canonical complete source scene/native sample spans and independent actual local effects/narrator proof',tolerance_source='current independently approved source reader, local listened effects and original narrator review',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent source/PCM permissions and review not enrolled; pure source metadata controls only',faults=['scene_global_audio_production:test_two_sources','scene_global_audio_production:test_no_scope'])]
