"""Exact per-shot sound planning work, not a schedule, mixer or silence proof.
Every source/native task keeps its existing identity; cross-cut fragments are
references to one event, never repeated hits or independent sound assets.
"""
from fractions import Fraction
import math
from grey3d.motion3_clock import MotionClock,exact_index,rational
from motion import worker as W
RULES='sound-scene-coverage-work-5'
RATE=48000

def need(ok,msg):
    if not ok:raise ValueError(msg)
def unique(rows,k='id'):
    d={x[k]:x for x in rows};need(len(d)==len(rows),'duplicate exact sound scope identity');return d
def intersect(a,b):
    x,y=max(a[0],b[0]),min(a[1],b[1]);return [x,y] if x<y else None

def derive(ed,docs,task_rows,context_rows,word_rows,gap_rows,silence_source_rows):
    C=MotionClock.from_motion(docs['motion']);sample=lambda i:exact_index(C.time(i)*RATE,'sound scene sample')
    N=sample(C.terminal_i);need(ed['samples_per_channel']==N and ed['sample_rate']==RATE and ed['rates']==[24,48,60],'wrong scene sound clock')
    P=docs['plan'];M=docs['motion'];SP=docs['sound']
    st=docs['stage'];need(st['source']['plan_sha256']==P['plan_sha256'] and M['parents']['stage']==W.sha(W.canon(st)) and docs['shots']['shots']==[dict(id=x['id'],i=x['i']) for x in st['shots']],'foreign exact registered source stage/cut')
    shots=unique(docs['shots']['shots']);ps=unique(P['shots'])
    need(list(shots)==list(ps),'foreign source/native shot order')
    cursor=0;sh=[]
    for i,q in shots.items():
        a,b=q['i'];need(a==cursor and a<b and [a,b]==[exact_index(Fraction(f)*C.hz/rational(P['fps'],positive=True),'source sound shot') for f in ps[i]['f']],'missing, overlapping or shifted source cut')
        sh.append(dict(id=i,native=[a,b],samples=[sample(a),sample(b)],source_units=ps[i]['units'],focus=ps[i].get('focus'),extras=ps[i].get('extra',[]),off_camera=[x['who'] for x in ps[i].get('off_camera',[])]));cursor=b
    need(cursor==C.terminal_i,'incomplete source film sound coverage')
    src=unique(ed['source_events']);native=unique(SP['cues']);cues=unique(ed['cues']);slots=unique(ed['voice_slots']);native_slots=unique(SP['slots'])
    need(set(cues)==set(native) and set(slots)==set(native_slots),'missing or foreign exact native cue/voice identity')
    task=unique(task_rows);context=unique(context_rows)
    need(set(task)=={'cue:'+i for i in cues}|{'voice:'+i for i in slots}|{'source:'+i for i in src}|{'object:'+r['id'] for r in ed['object_events']}|{'environment:'+r['id'] for r in ed['environment']}|{'unheard:'+r['event'] for r in ed['unheard']},'incomplete existing acoustic task roster')
    for e in src.values():
        lo,hi=e['native_window'];need(e['sample_window']==[sample(lo),sample(hi)] and 0<=lo<hi<=C.terminal_i,'wrong source action event clock')
        need(len(e['candidate_cues'])==len(set(e['candidate_cues'])) and set(e['candidate_cues'])<=set(cues),'duplicate/phantom source event cue')
    for sid,s in slots.items():
        z=native_slots[sid];need(s['kind']==z['kind'] and s.get('speaker')==z.get('speaker') and s['samples']==list(map(sample,z['i'])) and 0<=s['samples'][0]<s['samples'][1]<=N,'missing/shifted original voice slot')
    beds=unique(ed['wind_timing']['bed_coverage'],'cue');need(set(beds)=={k for k,c in cues.items() if c['kind']=='wind'},'missing exact wind bed source partition')
    contacts=unique(M.get('contacts',[]));surfaces=unique(M.get('surfaces',[]));placements=unique(ed['controlled_placements']);all_cues=[];causes=set()
    for k,c in cues.items():
        n=native[k];cause=n['cause'];a=sample(n['i']);b=sample(n['bed_i'][1]) if n.get('bed_i') else a+math.ceil(Fraction(str(n['source']['seconds_min']))*RATE)
        need(c['cause']==cause and c['native_i']==n['i'] and c['samples']==[a,b] and c['kind']==n['kind'] and c.get('actor')==n.get('actor'),'foreign/shifted actual cue or tail')
        key=(cause['type'],cause['id']);need(key not in causes,'duplicate exact causal sound event');causes.add(key)
        linked=[x for x in src.values() if k in x['candidate_cues']]
        related={x['id'] for x in linked}
        if c.get('controlled_placement') in placements:related.update(placements[c['controlled_placement']]['source_events'])
        need(set(task['cue:'+k]['source_event_ids'])==related,'foreign source cue task link')
        receiver=None;force=None;material=c.get('material')
        if cause['type']=='contact':
            ct=contacts[cause['id']];need(ct['i']['acquire']==n['i'] and ct['a'].get('actor')==c.get('actor'),'wrong native contact actor/clock')
            sf=surfaces.get(ct['b'].get('surface'));receiver=dict(contact=ct['id'],actor=ct['a'].get('actor'),part=ct['a'].get('part'),patch=ct['a'].get('patch'),object=ct['b'].get('object'),surface=ct['b'].get('surface'),material=sf.get('material') if sf else None)
            need((sf.get('material') if sf else None)==material,'wrong exact native receiver material')
            force=dict(record=ct.get('load'),contact_kind=ct.get('contact_kind'),actual_acoustic_force=None,authority='NATIVE_LOAD_CLAIM_NOT_MEASURED_ACOUSTIC_FORCE')
        bed=beds.get(k)
        if bed:
            need(bed['samples']==[a,b] and bed['fragments'],'foreign exact wind bed source scope')
            claims=[(r['source_event'],h['scope']['candidate_sample_window']) for r in ed['wind_timing']['source_links'] for h in r['cue_links'] if h['cue']==k]
            need(set(i for i,_ in claims)==related and all(a<=w[0]<w[1]<=b for _,w in claims),'foreign exact wind source claim')
            boundaries=sorted({a,b,*[v for _,w in claims for v in w]})
            need([f['samples'] for f in bed['fragments']]==[list(w) for w in zip(boundaries,boundaries[1:])],'wind source partition differs from exact claim boundaries')
            cursor=a
            for f in bed['fragments']:
                lo,hi=f['samples'];need(lo==cursor<hi<=b and set(f['source_event_ids'])<=related and f['scheduled'] is False and f['continuous_bed_no_restart'] is True,'invalid exact wind source partition')
                need(f['source_event_ids']==sorted({i for i,w in claims if w[0]<=lo<hi<=w[1]}),'wind source fragment owner differs from exact source link')
                from finish.sound_world_events import protect_candidate_window
                need(f['voice_protection']==protect_candidate_window([lo,hi],list(slots.values()),N),'wind fragment voice protection differs')
                expected='EXACT_MODEL_SOURCE_FRAGMENT_NOT_ACOUSTIC' if len(f['source_event_ids'])==1 else 'HOLD_SHARED_SOURCE_WIND_FRAGMENT' if f['source_event_ids'] else 'HOLD_UNBOUND_SOURCE_WIND_FRAGMENT'
                need(f['status']==expected and len(f['source_event_ids'])==len(set(f['source_event_ids'])),'foreign wind source partition claim')
                cursor=hi
            need(cursor==b and bed['fully_source_bound']==all(len(f['source_event_ids'])==1 for f in bed['fragments']),'incomplete wind bed sample partition')
        parts=[]
        for s in sh:
            x=intersect([a,b],s['samples'])
            if x:
                role='WORLD_OR_UNKNOWN' if c.get('actor') is None else 'FOCUS' if s['focus']==c['actor'] else 'BACKGROUND_EXTRA' if c['actor'] in s['extras'] else 'OFF_CAMERA' if c['actor'] in s['off_camera'] else 'UNSPECIFIED'
                row=dict(shot=s['id'],samples=x,role='ONSET_FRAGMENT' if x[0]==a else 'CONTINUING_BED_NO_RESTART' if n.get('bed_i') else 'CONTINUING_TAIL_NOT_NEW_EVENT',planned_actor_role=role,source_units_present=[z['source']['unit'] for z in linked if z['source']['unit'] in s['source_units']])
                if bed:
                    f=[dict(samples=w,source_event_ids=z['source_event_ids'],status=z['status'],no_new_cue=True) for z in bed['fragments'] if (w:=intersect(x,z['samples']))]
                    need(sum(y['samples'][1]-y['samples'][0] for y in f)==x[1]-x[0],'wind source fragment missing at cut')
                    row['wind_source_fragments']=f
                    ids={i for y in f for i in y['source_event_ids']}
                    row['source_units_present']=[z['source']['unit'] for z in linked if z['id'] in ids and z['source']['unit'] in s['source_units']]
                parts.append(row)
        inside=sum(p['samples'][1]-p['samples'][0] for p in parts);out=max(0,b-N)
        need(0<=a<=N and inside+out==b-a,'missing exact cue tail coverage')
        flags=[]
        if len(parts)>1:flags.append('REVIEW_PERSISTENT_BED_CROSS_SHOT_NO_RESTART' if n.get('bed_i') else 'REVIEW_CROSS_SHOT_ACOUSTIC_BRIDGE_NO_RESET')
        if out:flags.append('HOLD_TAIL_BEYOND_FILM_NO_TRUNCATION')
        if not linked:flags.append('HOLD_UNBOUND_SOURCE_EVENT')
        elif len(linked)>1:flags.append('HOLD_SHARED_SOURCE_EVENT')
        elif b>linked[0]['sample_window'][1]:flags.append('REVIEW_PERSISTENT_BED_OUTSIDE_SOURCE_WINDOW' if n.get('bed_i') else 'REVIEW_TAIL_AFTER_SOURCE_ACTION_NO_NEW_CAUSE')
        if bed and any(not f['source_event_ids'] for f in bed['fragments']):flags.append('HOLD_UNBOUND_WIND_BED_FRAGMENT')
        if bed and any(len(f['source_event_ids'])>1 for f in bed['fragments']):flags.append('HOLD_SHARED_WIND_BED_FRAGMENT')
        if material in (None,'not stated','unknown','unknown material'):flags.append('HOLD_UNKNOWN_OR_UNBOUND_MATERIAL')
        if force is None or force['record'] is None or force['record'].get('claim') is None:flags.append('HOLD_NO_NATIVE_LOAD_CLAIM')
        if c['status']!='CANDIDATE_EXACT_CAUSE':flags.append('HOLD_EXISTING_EDITORIAL_CAUSE')
        if c['voice_overlap']:flags.append('HOLD_PROTECTED_VOICE_OVERLAP')
        all_cues.append(dict(task='cue:'+k,cue=k,cause=cause,span_type='PERSISTENT_BED' if n.get('bed_i') else 'ONE_SHOT',samples=[a,b],source_event_ids=[z['id'] for z in linked],material=material,native_receiver=receiver,native_load_context=force,fragments=parts,uncovered_tail_samples=out,flags=flags,actual_occurrence_audio=None,acoustic_force=None,scheduled=False))
    slide_groups=[]
    for x in ed.get('relative_slides',[]):
        ids=[c['id'] for c in cues.values() if c.get('relative_slide')==x['id']]
        need(all(cues[i]['status']=='HOLD' and cues[i]['cause']['id'] in x['related_contact_ids'] for i in ids),'relative slide components not held')
        if x['source_event'] is not None:need(x['source_event'] in src,'foreign exact source slide')
        slide_groups.append(dict(source_task=None if x['source_event'] is None else 'source:'+x['source_event'],cue_tasks=['cue:'+i for i in ids],native_slide=x,no_new_cue_scheduled=True))
    landing_groups=[]
    for x in ed.get('grounded_landings',[]):
        source=x['source_event'];need(source in src and src[source].get('grounded_landing')==x['id'] and x['landing_sample']==sample(x['landing_i']),'foreign exact source landing group')
        ids=[c['id'] for c in cues.values() if c.get('grounded_landing')==x['id']]
        need(ids and all(cues[i]['status']=='HOLD' and cues[i]['native_i']==x['landing_i'] and cues[i]['cause']['id'] in x['related_contact_ids'] for i in ids),'landing component cues not held on exact onset')
        landing_groups.append(dict(source_task='source:'+source,cue_tasks=['cue:'+i for i in ids],native_landing=x,no_new_cue_scheduled=True))
    # Physical occurrence groups carry exact measured timing into every
    # intersecting cut; never turn those fragments into independent cues.
    physical=[]
    for e in ed['environment']:
        field=e.get('field');g=e.get('native_group')
        if field not in ('grounded_landing_group','relative_slide_group','loose_material_group','loose_material_unattributed'):continue
        tid='environment:'+e['id'];need(tid in task and e['status']=='HOLD' and e['cues']==[],'missing held physical group task')
        windows=[]
        if field=='grounded_landing_group':
            need(g['landing_sample']==sample(g['landing_i']),'wrong group landing clock')
            windows=[g['absorb_samples']]
        elif field=='relative_slide_group' and g['native_geometry']:
            windows=[g['native_geometry']['sample_scope']]
        elif field=='loose_material_group' and g['model_response']:
            windows=[b['samples'] for p in g['model_response']['parcels'] for b in p['arrival_brackets']]
        elif field=='loose_material_unattributed':
            windows=[list(map(sample,x['native_ticks'])) for x in g['arrivals']]
        windows=sorted({tuple(x) for x in windows})
        for a,b in windows:need(0<=a<b<=N,'invalid physical group sample bracket')
        fragments=[dict(shot=s['id'],samples=f) for w in windows for s in sh if (f:=intersect(w,s['samples']))]
        physical.append(dict(task=tid,field=field,samples=[list(w) for w in windows],fragments=fragments,no_new_cue_scheduled=True))
    # Exact source speech treatment from canonical intent; no supplied
    # dialogue is authorized by this narrator-only route.
    from finish import speech_performance as Speech
    speech=Speech.treatment(P,docs['intent']);speech_rows=[]
    for r in speech['events']:
        e=src[r['event']];need(e['actor']==r['actor'] and e['action']==r['action'],'foreign source speech role')
        speech_rows.append(dict(source_task='source:'+e['id'],actor=r['actor'],words=r['words'],samples=e['sample_window'],mode=speech['mode'],actual_dialogue_slot=None,actual_voice_approved=False,status='NARRATOR_ONLY_MEANING_REVIEW_NOT_DIEGETIC_VOICE' if speech['mode']=='narrator_only' else 'HOLD_SEPARATE_SPEAKER_WORD_AUDIO'))
    # Partition exact film using existing cue/voice boundaries only. Source
    # meaning/gap obligation fragments remain separate metadata, no waveform.
    rows=[]
    for s in sh:
        F=[dict(task=x['task'],**f) for x in all_cues for f in x['fragments'] if f['shot']==s['id']]
        voice=[dict(task='voice:'+i,kind=z['kind'],speaker=z.get('speaker'),samples=f) for i,z in slots.items() if (f:=intersect(z['samples'],s['samples']))]
        source=[dict(task='source:'+i,samples=f,actor=e['actor']) for i,e in src.items() if (f:=intersect(e['sample_window'],s['samples']))]
        gap=[dict(id=g['id'],samples=g['samples'],visual_intent=g['visual_intent'],quiet_verified=False) for g in gap_rows if g['shot']==s['id']]
        word=[dict(word_i=w['word_i'],samples=w['samples']) for w in word_rows if w['shot']==s['id']]
        for w in gap+word:need(intersect(w['samples'],s['samples'])==w['samples'],'word/gap crosses exact cut')
        context_tasks=[i for i,x in task.items() if set(x['source_units'])&set(s['source_units'])]
        relation_tasks=[i for i,x in context.items() if any(t['id']==s['id'] for t in x['source_shot_scopes'])]
        # Boundary sweep: intervals explicitly distinguish protected voice
        # from effect requests and genuinely unassigned time, never silence.
        events={s['samples'][0]:[],s['samples'][1]:[]}
        for kind,items,key in [('cue',F,'task'),('voice',voice,'task'),('gap',gap,'id')]:
            for z in items:
                a,b=z['samples'];events.setdefault(a,[]).append((kind,z[key],1));events.setdefault(b,[]).append((kind,z[key],-1))
        active={k:set() for k in ('cue','voice','gap')};intervals=[];times=sorted(events)
        for a,b in zip(times,times[1:]):
            for kind,i,sign in sorted(events[a],key=lambda x:x[2]):
                if sign<0:need(i in active[kind],'unbalanced sound scope');active[kind].remove(i)
                else:need(i not in active[kind],'duplicate active sound fragment');active[kind].add(i)
            intervals.append(dict(samples=[a,b],cue_tasks=sorted(active['cue']),protected_voice_tasks=sorted(active['voice']),declared_visual_gap_ids=sorted(active['gap']),status='PROTECTED_VOICE_AND_EFFECT_CONFLICT' if active['cue'] and active['voice'] else 'PROTECTED_VOICE' if active['voice'] else 'EFFECT_REQUEST_NOT_ACOUSTIC_PROOF' if active['cue'] else 'UNASSIGNED_NO_INFERRED_SILENCE',quiet_verified=False))
        rows.append(dict(**s,cue_fragments=F,voice_fragments=voice,source_action_fragments=source,source_context_tasks=context_tasks,world_context_tasks=relation_tasks,physical_cause_fragments=[dict(task=x['task'],**f) for x in physical for f in x['fragments'] if f['shot']==s['id']],declared_words=word,declared_visual_gaps=gap,source_silence_language=[r for r in silence_source_rows if r['unit'] in s['source_units']],intervals=intervals))
    need(sum(x['samples'][1]-x['samples'][0] for s in rows for x in s['intervals'])==N,'missing exact film sound interval')
    return dict(format=RULES,scope=[0,N],sample_rate=RATE,shots=rows,cue_context=all_cues,grounded_landing_groups=landing_groups,relative_slide_groups=slide_groups,physical_cause_groups=physical,source_speech=speech_rows,source_silence_language=silence_source_rows,unscheduled_source_events=[e['id'] for e in src.values() if not e['candidate_cues']],unlocalized_existing_tasks=[x['id'] for x in task.values() if not x['source_units']],actual_audio_verified=False,actual_quiet_verified=False,automatic_mix=False,production_eligible=False)
