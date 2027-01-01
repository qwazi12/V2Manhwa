"""Independent source/ambient/narration timing work-index, metadata only.
Uses existing editorial and world obligations; no duplicated cue schedule,
audio reads, invented acoustic emitter, speech/silence, rights or listening.
"""
from fractions import Fraction
import re
from pathlib import Path
from finish import sound_editorial as E,reviewed_sound as RS,sound_event_reuse as RE,sound_master as SM,shot_plan as SH,narrator_inputs as NI,sound_scene_coverage as SC
from world import record_worker as REC
from narration import align as AL,source_review as SR
from studio.manifest import Manifest
RULES='source-acoustic-coverage-5'
# Additional source-language evidence, not an automatic sound classifier.
# E already preserves familiar explicit acoustic vocabulary; preserve omitted
# material/ambient words without duplicating exact spans or asserting sound.
AMBIENT_WORDS=re.compile(r'\b(?:footsteps?|rustl(?:e|es|ed|ing)|creak(?:s|ed|ing)?|drip(?:s|ped|ping)?|trickl(?:e|es|ed|ing)|splash(?:es|ed|ing)?|murmur(?:s|ed|ing)?|chirp(?:s|ed|ing)?|buzz(?:es|ed|ing)?|hum(?:s|med|ming)?|roar(?:s|ed|ing)?|rumbl(?:e|es|ed|ing)|whisper(?:s|ed|ing)?|crackl(?:e|es|ed|ing)|scrap(?:e|es|ed|ing)|breath(?:s|ing)?|cough(?:s|ed|ing)?|sobb?(?:s|ed|ing)?|groan(?:s|ed|ing)?|scream(?:s|ed|ing)?)\b',re.I)
LOCATIVE=re.compile(r'\b(?:off[ -]?screen|outside|inside|behind|above|below|nearby|distant|far away|from afar|across|within)\b',re.I)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(x):return SM.sha(SM.enc(x))
def uniq(rows,k):
    d={x[k]:x for x in rows};need(len(d)==len(rows),'duplicate exact source/timing identity');return d
def at(q):
    z=Fraction(q)*48000;need(z.denominator==1,'nonexact declared original 48k sample');return z.numerator
def span(t):return [at(AL.rational(q)) for q in t]

def declared_alignment(raw,hashes,clock):
    """Independent replay of *declared metadata only* using the existing
    lexical, plan, silence and exact cut kernels. Audio hash is a registered
    pin, not a read/measurement. Do not expose the reconstructed aligned
    dictionary without its explicit no-audio-verification wrapper.
    """
    keys={'text','words','scope','plan'};need(set(raw)==keys and set(hashes)==keys|{'audio'} and isinstance(hashes['audio'],str) and AL.SHA.fullmatch(hashes['audio']),'exact original archive metadata/hash roster')
    for k in keys:AL._pin(raw[k],hashes[k],k)
    text=raw['text'].decode('utf-8');C=AL.MotionClock(clock.hz,clock.samples_n);duration=C.duration
    for fps in AL.RATES:C.export_step(fps)
    words=AL._words(AL._json(raw['words'],'word alignment'),text,hashes,duration)
    beats,shots,silences=AL._plan(AL._json(raw['plan'],'plan'),AL._json(raw['scope'],'scope'),words,duration,hashes)
    slices,grid=AL._cuts(shots,words,C)
    for g in silences:
        allowed=set()
        for sh,sl in zip(shots,slices):
            if max(g['t'],C.time(sl.start_i))<min(g['u'],C.time(sl.end_i)):allowed.update(sh['source_ids'])
        need(set(g['source_ids'])<=allowed,'declared gap source outside intersecting shot scope')
    out=[];mapped=[];gaps=[];findings=[]
    for sh,sl in zip(shots,slices):
        a,b=sl.start_i,sl.end_i;t,u=C.time(a),C.time(b);x,y=sh['word_range'];fps_ranges={}
        for fps in AL.RATES:
            r=sl.frame_range(fps);fps_ranges[str(fps)]=dict(frame_range=[r.start,r.stop],frames=len(r),drawing_cadence=None,authority='timing-request-only')
        if Fraction(y-x)>AL.WPS_LIMIT*(u-t):
            findings.append(dict(rule='COV-07',verdict='NEEDS REVIEW',shot=sh['id'],native_range=[a,b],words=y-x,words_per_second=AL.rat(Fraction(y-x)/(u-t)),limit=AL.rat(AL.WPS_LIMIT),reason='spoken words exceed inherited 3 words/second shot guideline; do not automatically approve'))
        out.append(dict(id=sh['id'],beat_id=sh['beat_id'],source_ids=sh['source_ids'],word_range=[x,y],time=AL.span(t,u),native_range=[a,b],duration=AL.rat(u-t),exposure_requests=fps_ranges))
        for w in words[x:y]:
            mapped.append(dict(i=w['i'],chars=w['chars'],text=w['text'],shot_id=sh['id'],beat_id=sh['beat_id'],time=AL.span(w['t'],w['u']),native_exact=AL._native_span(w['t'],w['u'],C.hz)))
        for g in silences:
            low=max(g['t'],t);high=min(g['u'],u)
            if low<high:gaps.append(dict(id=g['id'],shot_id=sh['id'],beat_id=sh['beat_id'],time=AL.span(low,high),native_exact=AL._native_span(low,high,C.hz),kind=g['kind'],intent=g['intent'],source_ids=g['source_ids']))
    need([x['i'] for x in mapped]==list(range(len(words))),'missing declared words')
    cursor=0
    for a,b in sorted(span(x['time']) for x in mapped+gaps):
        need(a==cursor and b>a,'declared word/gap coverage incomplete or overlapping');cursor=b
    need(cursor==at(duration),'declared final sample clock mismatch')
    for beat in beats:
        i,j=beat.pop('shot_range');beat['shot_ids']=[s['id'] for s in out[i:j]];beat['native_range']=[out[i]['native_range'][0],out[j-1]['native_range'][1]]
    aligned=dict(format='narration-aligned-timing-1',version=1,rule_version=AL.VERSION,authority='timing-only-no-semantic-or-audio-reading-proof',input_sha256=hashes,duration=AL.rat(duration),hz=AL.rat(C.hz),samples_n=C.samples_n,common_cut_step_native=grid,export_frames={str(f):len(C.full_export(f)) for f in AL.RATES},beats=beats,shots=out,words=mapped,silence_obligations=gaps,verdict='NEEDS REVIEW' if findings else 'PASS',blocking=bool(findings),findings=findings,timing_witness=dict(status='NEEDS REVIEW',provided_alignment_sha256=hashes['words'],independent_verified_transcription_required=True,independent_word_time_witness_required=True,reason='Exact audio/text hashes and valid timestamp metadata do not prove spoken words or timestamp accuracy'),production_blocking=True)
    return dict(aligned=aligned,metadata_sha256=sha(aligned),declared_samples_per_channel=cursor,audio_bytes_read=False,actual_word_timing_verified=False,acoustic_quiet_verified=False)

def native_docs(snapshot):
    ed=E.selected(snapshot);need(set(ed['parents'])==set(snapshot),'unexpected native metadata inputs')
    docs={r:REC.pick(snapshot,k,f,optional=r in E.OPTIONAL_ROLES)[1] for r,(k,f) in E.ROLES.items()}
    bound,_=E.equivalent_source(docs['source'],docs['plan']);units,events,actions,independent=E.SSE.event_map(bound,docs['plan'],docs['reading']);need(independent,'exact source reading required')
    obligations=E.SSE.compile_obligations(bound,docs['plan'],docs['reading']);return ed,docs,bound,units,events,actions,obligations

def stored_meaning(witness,aligned,units,events,plan,text):
    """Check recorded claim/source partitions against exact declared metadata.
    No claim of verifying the signer's actual listening or original PCM."""
    scope=witness['scope'];review=witness['review'];words=aligned['words'];gaps=aligned['silence_obligations']
    need(scope['words']==[dict(word=w,samples=span(w['time'])) for w in words] and scope['gaps']==[dict(gap=g,samples=span(g['time'])) for g in gaps],'stale recorded word/gap review scope')
    for key,expected,decision in (('word_observations',scope['words'],'WORDS_AND_TIME_CONFIRMED'),('gap_observations',scope['gaps'],'NO_UNTRANSCRIBED_SPEECH')):
        r=review[key];need(len(r)==len(expected) and all(x['scope']==y and x['decision']==decision for x,y in zip(r,expected)),'incomplete reported word/gap observation')
    tasks=[]
    def add(k,i,u,v):tasks.append(dict(id=k+':'+str(i),unit=u,source=v,kind=k))
    for i,u in units.items():add('unit',i,i,u)
    for i,e in events.items():add('event',i,e['unit'],e)
    for i,r in enumerate(plan['reader'].get('relations',[])):add('relation',i,r['unit'],r)
    for i,e in enumerate(plan['reader'].get('source_effects',[])):add('effect',i,e.get('relation',e.get('source'))['unit'],e)
    need(scope['source_tasks']==tasks,'stale/omitted recorded source meaning roster')
    by=uniq(tasks,'id');shots=uniq(aligned['shots'],'id');uses={};cursor=0;order={i:j for j,i in enumerate(units)};prior=-1;event_order={i:j for j,i in enumerate(events)};ep=-1
    for c in review['claims']:
        a,b=c['word_range'];need(type(a) is int and type(b) is int and a==cursor and a<b<=len(words),'missing or reordered recorded meaning range')
        need(c['text']==text[words[a]['chars'][0]:words[b-1]['chars'][1]],'changed recorded claim transcript text')
        ids=c['task_ids'];need(len(ids)==len(set(ids)) and all(i in by and i not in uses for i in ids),'duplicate or foreign recorded source meaning')
        need((c['decision']=='SUPPORTED_ASSERTION' and ids) or (c['decision']=='NONASSERTIVE_CONNECTIVE' and not ids),'unknown recorded meaning disposition')
        for i in ids:
            u=by[i]['unit'];need(all(u in shots[w['shot_id']]['source_ids'] for w in words[a:b]) and order[u]>=prior,'recorded claim outside source/shot chronology');prior=order[u]
            if by[i]['kind']=='event':
                j=event_order[i.split(':',1)[1]];need(j>=ep,'recorded source event chronology reversed');ep=j
            uses[i]=[a,b]
        cursor=b
    need(cursor==len(words),'uncovered recorded speech claim')
    dispositions=review['source_dispositions'];need([x['task_id'] for x in dispositions]==list(by),'missing/duplicate recorded source meaning disposition')
    out={}
    for d in dispositions:
        i=d['task_id'];u=by[i]['unit']
        if i in uses:
            a,b=uses[i];need(d['decision']=='NARRATED' and d['word_range']==[a,b] and d['shot_id'] is None,'wrong recorded narrated disposition')
            out[i]=dict(status='REPORTED_NARRATED_MEANING_UNVERIFIED_AUDIO',word_range=[a,b],word_sample_windows=[span(w['time']) for w in words[a:b]],acoustic_onset_sample=None)
        else:
            need(d['decision']=='VISUAL_CARRY_REQUIRED' and d['word_range'] is None and d['shot_id'] in shots and u in shots[d['shot_id']]['source_ids'],'wrong recorded visual carry')
            out[i]=dict(status='REPORTED_VISUAL_CARRY_REQUIRED_NOT_A_SOUND_CUE',shot=d['shot_id'],acoustic_onset_sample=None)
    return out

def coverage(ed,docs,source,units,events,actions,obligations,narration=None,meanings=None):
    C=E.SP.XS.Motion(docs['motion']).clock;N=ed['samples_per_channel'];need(N==at(C.duration),'wrong native acoustic clock')
    P=docs['plan'];M=docs['motion'];ps=uniq(P['shots'],'id');ns=uniq(docs['shots']['shots'],'id');need(set(ps)==set(ns),'source/native shot inventory differs')
    shotrows={i:dict(id=i,source_units=p['units'],native_window=ns[i]['i'],sample_window=[at(C.time(x)) for x in ns[i]['i']],planned_focus=p.get('focus'),planned_off_camera=[x['who'] for x in p.get('off_camera',[])],actual_acoustic_source_visibility=None) for i,p in ps.items()}
    need(all(set(s['source_units'])<=set(units) for s in shotrows.values()),'foreign source shot units')
    E0=uniq(ed['source_events'],'id');need(set(E0)==set(events),'source event missing from editorial')
    contexts=obligations['obligations'];O=uniq(contexts,'id');already={x['id'] for x in ed['environment']}
    objects=uniq(M.get('objects',[]),'id');surfaces=uniq(M.get('surfaces',[]),'id');contacts=uniq(M.get('contacts',[]),'id');places=uniq(P['places'],'id')
    def place_context(i):
        if i in places:return dict(source_place=i,matched_native_surface_ids=[s['id'] for s in places[i]['surfaces'] if s['id'] in surfaces],location_m=None)
        return None
    def native_identity(i):
        if i in surfaces:return dict(kind='native_surface',id=i,object=surfaces[i]['object'],material=surfaces[i].get('material'))
        if i in objects:return dict(kind='native_object',id=i)
        if i in M.get('skeletons',{}):return dict(kind='native_actor',id=i)
        return None
    relation_rows=[]
    for q in contexts:
        u=q['source']['unit'];need(u in units,'foreign exact context source unit');ev=q.get('event');e=E0.get(ev)
        field=q['field'];lexical=bool(E.ACOUSTIC_CLAIM.search(units[u]['text']) or AMBIENT_WORDS.search(units[u]['text']))
        context_review=lexical or field in ('negation','offscreen_state','state_place','prop_owner','prop_transfer','prop_retention','prop_refusal','support','condition','aperture','weather_fact','precipitation','residual_water','wind_state','precipitation_cessation','forced_grip_loss') or bool(e and e['family']!='no_intrinsic_sound')
        # Every world/source constraint appears once, including the fields
        # which the original environment acoustic subset did not retain.
        relation_rows.append(dict(id=q['id'],field=field,source=q['source'],entity=q['entity'],target=q.get('target'),value=q['value'],source_event=ev,
            source_context_sample_window=e['sample_window'] if e else None,source_context_native_window=e['native_window'] if e else None,
            source_state_start_frame=q.get('starts_at'),source_state_start_is_acoustic_onset=False,
            source_shot_scopes=[s for s in shotrows.values() if u in s['source_units']],native_entity=native_identity(q['entity']),native_target=native_identity(q.get('target')),source_place_context=place_context(q.get('target')) or place_context(q['entity']),
            existing_environment_task='environment:'+q['id'] if q['id'] in already else None,requires_sound_context_review=context_review,status='SOURCE_CONTEXT_REVIEW_REQUIRED_NO_ACOUSTIC_PLACEMENT' if context_review else 'CONTEXT_ONLY_NO_AUTOMATIC_SOUND',compiler_hold=q.get('compiler_hold'),audible_emitter=None,actual_visibility=None,acoustic_onset_sample=None,quiet_verified=False))
    # Reuse existing semantic task identifiers and full raw records. No
    # second independent cue roster, no shadow owner/signing or auto mix.
    empty=[dict(cue=c['id'],asset=None,status='HOLD_NO_EXACT_LOCAL_BINDING',reasons=['actual source asset not bound']) for c in ed['cues']]
    tasks=uniq(RS.obligations(ed,{},empty),'id');raw={}
    for domain,field,key in [('cue','cues','id'),('source','source_events','id'),('environment','environment','id'),('object','object_events','id'),('unheard','unheard','event'),('voice','voice_slots','id')]:
        rows=[(domain+':'+r[key],r) for r in ed[field]];need(len({i for i,_ in rows})==len(rows),'duplicate acoustic raw record')
        raw.update(rows)
    need(set(tasks)==set(raw),'existing acoustic task coverage differs')
    placements=uniq(ed['controlled_placements'],'id');task_rows=[]
    for i,t in tasks.items():
        domain=i.split(':',1)[0];r=raw[i];source_ids=set();linked=set()
        if domain=='source':linked.add(r['id'])
        if domain=='cue':linked.update(e['id'] for e in E0.values() if r['id'] in e['candidate_cues'])
        if domain=='environment' and r.get('event') in E0:linked.add(r['event']) # exact source event role, not native ID equality
        linked.update(q['event'] for q in r.get('related_source_actions',[]) if q['event'] in E0)
        if r.get('controlled_placement') in placements:linked.update(placements[r['controlled_placement']]['source_events'])
        for e in linked:source_ids.add(E0[e]['source']['unit'])
        if type(r.get('source')) is dict and r['source'].get('unit') in units:source_ids.add(r['source']['unit'])
        if r.get('source_unit') in units:source_ids.add(r['source_unit'])
        if domain=='environment' and r.get('field')=='place_acoustics':
            place=places.get(r['entity'])
            if place and place.get('prov',{}).get('unit') in units:source_ids.add(place['prov']['unit'])
        if domain=='voice':
            shot=r['id'].removeprefix('narration:')
            if r['kind']=='narration' and shot in shotrows:source_ids.update(shotrows[shot]['source_units'])
        source_ids=[u for u in units if u in source_ids];related=[e for e in E0.values() if e['id'] in linked]
        cause=r.get('cause');receiver=None
        if domain=='cue' and cause and cause['type']=='contact':
            c=contacts[cause['id']];need(c['i']['acquire']==cause['i']==r['native_i'],'native acoustic contact onset differs')
            receiver=dict(actor=c['a'].get('actor'),part=c['a'].get('part'),patch=c['a'].get('patch'),surface=native_identity(c['b'].get('surface')),object=native_identity(c['b'].get('object')))
        task_rows.append(dict(id=i,existing_scope_sha256=t['scope_sha256'],source_record_sha256=sha(r),source_units=source_ids,source_event_ids=[e['id'] for e in related],source_event_sample_windows=[dict(event=e['id'],samples=e['sample_window']) for e in related],native_cue_or_voice_window=r.get('samples') if domain in ('cue','voice') else None,native_object_event_sample=r.get('sample') if domain=='object' else None,native_receiver=receiver,
            source_shot_scopes=[s for s in shotrows.values() if set(s['source_units'])&set(source_ids)],recorded_meaning={e['id']:meanings['event:'+e['id']] for e in related if meanings and 'event:'+e['id'] in meanings},
            status='EXACT_SOURCE_CONTEXT_ONLY_NO_ACOUSTIC_PLACEMENT' if source_ids else 'HOLD_SOURCE_LOCALIZATION_UNKNOWN',actual_acoustic_onset_sample=None,actual_emitter=None,actual_sound_scheduled=False,quiet_verified=False))
    word_rows=[];gap_rows=[]
    if narration is not None:
        al=narration['aligned'];need(narration['audio_bytes_read'] is False and narration['actual_word_timing_verified'] is False,'audio metadata cannot claim listening')
        SH.verify_sound_narration(docs['shots'],docs['sound'],al,SH.MotionClock.from_motion(M))
        need(all(s['source_ids']==ps[s['id']]['units'] for s in al['shots']),'narrator source-shot ownership differs')
        for w in al['words']:
            s=shotrows[w['shot_id']];a,b=span(w['time'])
            word_rows.append(dict(word_i=w['i'],text=w['text'],chars=w['chars'],samples=[a,b],shot=w['shot_id'],source_units=s['source_units'],authority='DECLARED_NARRATOR_WORD_WINDOW_NOT_ACOUSTIC_EVENT',actual_word_timing_verified=False))
        for g in al['silence_obligations']:
            window=span(g['time']);s=shotrows[g['shot_id']]
            protected=E.SWORLD.protect_candidate_window(window,ed['voice_slots'],N)
            gap_rows.append(dict(id=g['id'],shot=g['shot_id'],samples=window,visual_intent=g['kind'],declared_intent=g['intent'],source_units=g['source_ids'],full_slot_protection=protected,authority='DECLARED_INTERWORD_VISUAL_GAP_NOT_ACOUSTIC_SILENCE_OR_AMBIENCE',quiet_verified=False,audio_placement_authorized=False))
    else:need(not ed['voice_slots'] and docs['intent']['narration']=='wordless','spoken archive metadata missing; no wordless substitution')
    unit_rows=[]
    for i,u in units.items():
        hits=[dict(anchor=E.SSE.source_anchor(units,i,m.group(),list(m.span())),category='existing_explicit_acoustic_language') for m in E.ACOUSTIC_CLAIM.finditer(u['text'])]
        for m in AMBIENT_WORDS.finditer(u['text']):
            if not any(x['anchor']['span']==list(m.span()) for x in hits):hits.append(dict(anchor=E.SSE.source_anchor(units,i,m.group(),list(m.span())),category='additional_ambient_material_or_voice_language'))
        if hits:
            for m in LOCATIVE.finditer(u['text']):
                if not any(x['anchor']['span']==list(m.span()) for x in hits):hits.append(dict(anchor=E.SSE.source_anchor(units,i,m.group(),list(m.span())),category='possible_source_location_context_not_emitter'))
        hits.sort(key=lambda x:x['anchor']['span'])
        native=[s for s in shotrows.values() if i in s['source_units']];tr=[t['id'] for t in task_rows if i in t['source_units']]
        unit_rows.append(dict(unit=i,source_text_sha256=SM.sha(u['text'].encode()),source_events=[e['id'] for e in E0.values() if e['source']['unit']==i],context_obligation_ids=[q['id'] for q in relation_rows if q['source']['unit']==i],existing_acoustic_task_ids=tr,source_language=hits,source_shot_scopes=native,
            declared_narration_word_indices=[w['word_i'] for w in word_rows if i in w['source_units']],declared_gap_fragments=[dict(id=g['id'],shot=g['shot'],samples=g['samples']) for g in gap_rows if i in g['source_units']],
            recorded_narration_meaning=meanings.get('unit:'+i) if meanings else None,source_only_or_unplaced=not native,actual_audible_source=None,actual_sound_scheduled=False,quiet_verified=False,
            status='SOURCE_ACOUSTIC_LANGUAGE_REVIEW_REQUIRED' if hits else 'SOURCE_UNIT_CONTEXT_ONLY_NO_AUTOMATIC_SOUND'))
    need([x['unit'] for x in unit_rows]==list(units) and set(tasks)=={x['id'] for x in task_rows},'silent source/acoustic coverage loss')
    silence_rows=[dict(unit=i,source_spans=[E.SSE.source_anchor(units,i,m.group(),list(m.span())) for m in re.finditer(r'\b(?:silence|silent(?:ly)?|quiet(?:ly)?|inaudible)\b',u['text'],re.I)],actual_quiet_verified=False,status='SOURCE_SILENCE_LANGUAGE_REVIEW_ONLY_NOT_AUDIO_TIMING') for i,u in units.items() if re.search(r'\b(?:silence|silent(?:ly)?|quiet(?:ly)?|inaudible)\b',u['text'],re.I)]
    scene=SC.derive(ed,docs,task_rows,relation_rows,word_rows,gap_rows,silence_rows)
    return dict(format=RULES,scene_sound_coverage=scene,editorial_sha256=sha(ed),parents=ed.get('parents',{}),registered_native_parent_roster_present=bool(ed.get('parents')),source_edition=source['sha256'],sample_rate=48000,samples_per_channel=N,source_units=unit_rows,source_exclusions=source.get('excluded',[]),context_obligations=relation_rows,source_context_not_in_editorial_environment=[q['id'] for q in relation_rows if q['requires_sound_context_review'] and q['existing_environment_task'] is None],existing_acoustic_tasks=task_rows,unlocalized_acoustic_tasks=[x['id'] for x in task_rows if not x['source_units']],declared_narration_words=word_rows,declared_narration_gap_fragments=gap_rows,narration_metadata_sha256=narration['metadata_sha256'] if narration else None,stored_meaning_metadata_present=meanings is not None,reported_source_meaning_dispositions=meanings,
        authority='SOURCE_NATIVE_ACOUSTIC_WORK_AND_DECLARED_NARRATION_TIMING_METADATA_ONLY',audio_bytes_read=False,actual_word_timing_verified=False,rights_or_listening_verified=False,actual_silence_verified=False,production_eligible=False)

def read_declared_narration(m,ed,docs,units,events):
    """Original four metadata bytes only; audio file not accessed, hashed,
    decoded or structurally validated. Existing independent witness not
    promoted or verified here."""
    if docs['intent']['narration']=='wordless':
        need(not ed['voice_slots'] and not (docs['shots'].get('registered') or {}).get('narration'),'foreign voice metadata on wordless scene')
        return None,None,{}
    sids=[i for i,r in ed['parents'].items() if r['kind']=='shot-plan'];need(len(sids)==1,'exact registered native shot role required');sid=sids[0]
    shot=docs['shots'];recorded=(shot.get('registered') or {}).get('narration');need(isinstance(recorded,dict),'spoken registered original archive metadata missing')
    n=recorded['id'];A=m.d['artifacts'];direct={r['id'] for r in A[sid]['parents']};need(n in direct and A[n]['kind']=='narration' and not A[n].get('draft') and all(A[n][x]==recorded[y] for x,y in (('version','version'),('sha256','sha256'),('fp','fingerprint'))),'stale exact original archive parent')
    RE.metadata_closure(m,[sid,n]);path=m.file(n);need(path.suffix=='.json','original narration set must be metadata JSON');nset=E.W.exact_json(SM.read(path,A[n]['sha256'],limit=1024*1024),'narration set')
    chosen=NI.select(nset,A[n]['parents'],A,direct,need=need);need(chosen==recorded['inputs'],'foreign original metadata or audio role')
    hashes={k:nset[k] for k in chosen};raw={}
    for k in ('text','words','scope','plan'):
        i=chosen[k];p=m.file(i);need(A[i]['kind']=='data' and (k=='text' or p.suffix=='.json'),'non-metadata archive role')
        raw[k]=SM.read(p,hashes[k],limit=32*1024*1024)
    # Deliberately never call AL.align/pcm_proof/SR.verify or even open the
    # typed original audio source. Its SHA is an unverified registered pin.
    C=E.SP.XS.Motion(docs['motion']).clock;d=declared_alignment(raw,hashes,C);al=d['aligned']
    SH.verify_sound_narration(shot,docs['sound'],al,SH.MotionClock.from_motion(docs['motion']))
    need(E.W.exact_json(raw['scope'],'original narration scope')['source_ids']==list(units),'declared original narration scope omits/reorders source units')
    meaning=None;stored=m.verdict(n,SR.GATE,SR.RULES)
    if stored is not None:
        need(stored['verdict']=='PASS' and len(stored['evidence'])==1,'recorded narration review not affirmative')
        w=stored['evidence'][0]['witness'];need(not w['review'].get('diegetic'),'separate diegetic speech cannot become narrator timing');p=w['scope'];refs=p['inputs']
        for k,i in dict(nset=n,**chosen).items():need(refs[k]==SR.pin(m,i),'recorded meaning uses foreign archive source pin')
        for k,kind in (('source','story-source'),('reader','story-reading')):
            i=refs[k]['id'];need(i in ed['parents'] and ed['parents'][i]['kind']==kind and refs[k]==SR.pin(m,i),'recorded meaning wrong source/reader')
        origin=refs['original_plan']['id'];need(refs['original_plan']==SR.pin(m,origin),'stale original source-plan review scope')
        cur=[i for i,x in ed['parents'].items() if x['kind']=='plan-2'];need(len(cur)==1 and (cur[0]==origin or origin in m._upstream(cur[0])),'recorded meaning from foreign original plan')
        need(p['alignment_sha256']==SM.sha(AL.canonical(al)) and p['pcm']['raw_sha256']==hashes['audio'] and p['pcm']['samples_per_channel']==ed['samples_per_channel'],'recorded audio/word metadata scope differs')
        meaning=stored_meaning(w,al,units,events,docs['plan'],raw['text'].decode('utf-8'))
    return d,meaning,dict(narration_set=SR.pin(m,n),original_archive={k:SR.pin(m,i) for k,i in chosen.items()},original_audio_bytes_verified=False,stored_meaning_record_sha256=sha(stored) if stored else None,stored_signature_verified=False)

def work_live(m,native_ids):
    """Exact source/native data readback and declared narration source
    work only. Does not invoke the ordinary media-hashing manifest checker."""
    m=Manifest(m.path,project=m.project,trust=m.trust);need(len(native_ids)==len(set(native_ids)),'duplicate exact selected native metadata')
    before=RE.metadata_closure(m,native_ids)
    refs={i:dict(id=i,kind=before[i]['kind'],version=before[i]['version'],fp=before[i]['fp'],sha256=before[i]['sha256']) for i in native_ids}
    snap=RE.native_snapshot(m,refs);ed,docs,source,units,events,actions,O=native_docs(snap)
    narrator,meaning,narr_refs=read_declared_narration(m,ed,docs,units,events)
    D=coverage(ed,docs,source,units,events,actions,O,narrator,meaning)
    need(before==RE.metadata_closure(m,native_ids) and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'current source/native/narration metadata changed')
    D['narration_archive_refs']=narr_refs
    return D
