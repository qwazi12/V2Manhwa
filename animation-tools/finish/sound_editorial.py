"""Source action / world event sound editorial work orders, not synthesis.
Exact existing sound-plan cue timing is replayed. Source actions and secondary
materials are obligations, not acoustic evidence. Never invent source events,
ambience, dialogue, impact, music or waveforms; preserve unknowns.
"""
import argparse,hashlib,json,sys,math,re
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'finish',ROOT/'studio'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from motion import worker as W
from world import record_worker as REC,source_state_effects as SSE,state_gate as WG
from finish import sound_world_events as SWORLD,sound_spatial_context as SSC
import soundplan as SP,sound_worker as SW,shot_plan as SH
RULES='sound-editorial-21';KIND='sound-editorial';FORMAT=KIND+'-1'
FILENAME='sound-editorial.json'
# Conservative semantic questions only, not sound profile assignment.
FAMILIES={
 'walk':'footsteps','run':'footsteps','come_near':'footsteps','stop':'footsteps',
 'jump':'takeoff_or_landing','land':'landing','fall':'body_or_surface_contact','slip':'slip_or_surface_contact',
 'hit':'impact','strike':'impact','punch':'impact','kick':'impact','impact':'impact',
 'open':'mechanism','close':'mechanism','break':'fracture','drop':'object_landing','put_down':'object_contact',
 'grip':'handling','hold':'handling','carry':'handling','reach':'handling','touch':'handling','take':'handling','give':'handling','offer':'handling','release':'handling','forced_release':'handling','lift':'handling',
 'gust':'wind','calm':'ambient_transition','rain':'precipitation','snow':'precipitation','rain_stop':'precipitation_transition','runoff':'residual_water',
 'speak':'voice','say':'voice','shout':'voice','whisper':'voice','cry':'voice','laugh':'voice','cough':'voice',
 'wait':'no_intrinsic_sound','idle':'no_intrinsic_sound','look':'no_intrinsic_sound','notice':'no_intrinsic_sound','turn':'no_intrinsic_sound'
}
def need(ok,why):
    if not ok:raise ValueError(why)
def same(a,b):return W.canon(a)==W.canon(b)
def equivalent_source(source,plan):
    # The ordinary typed-text normalizer uses the inert title 'typed story',
    # while the offline reader's text_source default is 'untitled'. These two
    # fixed labels are not story content. No arbitrary title alias, source
    # unit, exclusion, gap, format, kind, or digest may differ.
    bound=plan['source']
    need(type(source) is dict and type(bound) is dict,'exact source records required')
    if not same(source,bound):
        need(source.get('kind')==bound.get('kind')=='text' and source.get('title')=='typed story' and bound.get('title')=='untitled' and same({k:v for k,v in source.items() if k!='title'},{k:v for k,v in bound.items() if k!='title'}),'registered source differs from sealed plan beyond deterministic placeholder title')
    return bound,dict(registered_title=source.get('title'),plan_title=bound.get('title'),registered_source_sha256=W.sha(W.canon(source)),plan_source_sha256=W.sha(W.canon(bound)),same_units_sha256=source.get('sha256'),placeholder_title_equivalent=not same(source,bound))
# Bounded sentinel vocabulary, not a general semantic/acoustic reader.
# Exact source words can lie outside the reader's action-verb anchor.
ACOUSTIC_CLAIM=re.compile(r'\b(?:sounds?|noises?|noisy|noisily|audible|inaudible|silence|silent(?:ly)?|quiet(?:ly)?|loud(?:ly)?|hear(?:s|ing|d)?|heard|listen(?:s|ed|ing)?|bang(?:s|ed|ing)?|clatter(?:s|ed|ing)?|thud(?:s|ded|ding)?|click(?:s|ed|ing)?|squeak(?:s|ed|ing)?|rattle(?:s|d|ing)?|clang(?:s|ed|ing)?|crash(?:es|ed|ing)?|ring(?:s|ing)?|rang|echo(?:es|ed|ing)?|hiss(?:es|ed|ing)?|whistle(?:s|d|ing)?|footsteps?|rustl(?:e|es|ed|ing)|creak(?:s|ed|ing)?|drip(?:s|ped|ping)?|trickl(?:e|es|ed|ing)|splash(?:es|ed|ing)?|murmur(?:s|ed|ing)?|chirp(?:s|ed|ing)?|buzz(?:es|ed|ing)?|hum(?:s|med|ming)?|roar(?:s|ed|ing)?|rumbl(?:e|es|ed|ing)|whisper(?:s|ed|ing)?|crackl(?:e|es|ed|ing)|scrap(?:e|es|ed|ing)|drag(?:s|ged|ging)?|scuff(?:s|ed|ing)?|rub(?:s|bed|bing)?|breath(?:s|e|es|ed|ing)?|cough(?:s|ed|ing)?|sob(?:s|bed|bing)?|groan(?:s|ed|ing)?|scream(?:s|ed|ing)?)\b',re.I)
def acoustic_source_obligations(units,source_rows,shots=()):
    """One raw-source acoustic question per unit, retaining every exact hit.
    Lexical evidence may describe a sound, its absence, dialogue, a name or
    metaphor. No claim that it was audible, and no guessed onset, emitter,
    scene-wide acoustic continuity, silence or duplicated scheduled cue.
    """
    result=[]
    for uid,u in units.items():
        hits=[SSE.source_anchor(units,uid,m.group(),list(m.span())) for m in ACOUSTIC_CLAIM.finditer(u['text'])]
        if not hits:continue
        actions=[dict(event=x['id'],action=x['action'],actor=x['actor'],native_window=x['native_window'],sample_window=x['sample_window'],candidate_cues=x['candidate_cues'],intersecting_native_shots=[s['id'] for s in shots if max(x['native_window'][0],s['i'][0])<min(x['native_window'][1],s['i'][1])]) for x in source_rows if x['source']['unit']==uid]
        result.append(dict(id='source-acoustics:'+uid,field='source_acoustic_language',source_unit=uid,source_text_sha256=W.sha(u['text'].encode('utf-8')),source_spans=hits,related_source_actions=actions,
            scheduled_cues=[],acoustic_onset_sample=None,acoustic_end_sample=None,audible_source=None,quiet_verified=False,status='HOLD',reason='Exact acoustic-language evidence requires independent meaning/emitter/timing review; an action verb, same-unit cue or quiet expression does not resolve this source claim. No sound or cancellation scheduled.'))
    return result

def staged_receiver_material(stage,motion,cues):
    """Bind each actual contact cue receiver to the current staged identity.
    Native surface records are not independent source material authority.
    Static stage surfaces are copied verbatim by the native solver; generated
    prop faces take their material from the exact staged prop, never from a
    second, self-consistent cue/material label in the motion.
    """
    def unique(rows):
        out={x['id']:x for x in rows}
        need(len(out)==len(rows),'duplicate staged/native receiver identity')
        return out
    stages=unique(stage.get('surfaces',[]));props=unique(stage.get('things',[]))
    native=unique(motion.get('surfaces',[]));contacts=unique(motion.get('contacts',[]))
    for q in cues:
        if q['cause']['type']!='contact':continue
        contact=contacts[q['cause']['id']];receiver=contact['b'];sid=receiver.get('surface')
        if sid is None:
            need(q.get('material') is None,'material claim without exact receiver surface')
            continue
        sf=native.get(sid)
        need(sf is not None and sf.get('object')==receiver.get('object') and sf.get('material')==q.get('material'),'foreign native sound receiver material or object')
        if sid in stages:
            st=stages[sid]
            need(st.get('object')==sf.get('object') and st.get('material')==sf.get('material'),'sound receiver identity/material differs from exact staged surface')
        else:
            obj=props.get(sf.get('object'))
            need(obj is not None and obj.get('material','not stated')==sf.get('material'),'sound receiver identity/material differs from exact staged prop')

def contact_source_target_matches(event,family,contact):
    # Locomotion target may be a place, not a struck object. For source
    # handling/impact of a named entity the actual receiver must match it;
    # an unrelated same-actor, same-time contact is not that source action.
    target=event.get('target')
    if target is None or family not in ('handling','impact','object_contact','object_landing'):return True
    b=contact['b'];return target in (b.get('object'),b.get('actor'))

def build_ledger(source,plan,reading,stage,motion,shots,intent,sound,motion_sha,wind,skeletons,weather=None,ambient=None):
    bound,source_binding=equivalent_source(source,plan)
    units,events,actions,independent=SSE.event_map(bound,plan,reading)
    obligations=SSE.compile_obligations(bound,plan,reading)
    need(independent,'exact independent reader source required (offline rederive allowed)')
    need(stage['source']['plan_sha256']==plan['plan_sha256'] and motion['parents']['stage']==W.sha(W.canon(stage)),'foreign native stage/movement')
    C=SP.XS.Motion(motion); N=SW.at(C.clock.duration); end=C.n-1
    need(shots.get('format')=='shots-1' and shots.get('parents')==dict(plan=SH.semantic_plan(plan),stage=W.sha(W.canon(stage)),motion=W.sha(W.canon(motion)),intent=W.sha(W.canon(intent))),'foreign shots/audio intent')
    need(shots['shots']==[dict(id=s['id'],i=s['i']) for s in stage['shots']],'native shot cuts differ')
    from finish import local_audio_scope as LA
    local=LA.local(intent);has_voice=LA.voice_required(intent,samples=N)
    need((shots.get('local_audio_scope')==LA.marker(intent)) if local else 'local_audio_scope' not in shots,'foreign scene-local audio scope in native shots')
    speech=LA.speech(plan,intent,samples=N)
    need(speech['mode'] in ('narrator_only','no_source_speech') and shots.get('dialogue')==[] and (shots.get('source_speech')==speech if intent.get('source_speech') is not None else 'source_speech' not in shots),'unsupported/foreign source speech or dialogue: canonical narrator-only route cannot invent diegetic slots')
    from finish import mix_requirements as MIX
    req=MIX.declared(intent.get('mix_requirements'),SP.XS.Motion(motion).clock,shots['shots'],plan['shots'])
    need(shots.get('mix_requirements')==req,'authored mix requirements differ from exact source audio intent')
    expected=SP.build(motion,shots,wind,skeletons,motion_sha)
    need(same(expected,sound),'sound-plan differs from exact native cue replay')
    need(all(f['verdict']!='FAIL' for f in SP.check(sound,motion,shots,wind,skeletons,motion_sha)),'causal sound plan failed')
    staged_receiver_material(stage,motion,sound['cues'])
    def sample(i):return SW.at(C.clock.time(i))
    rate=Fraction(*plan['timing']['hz'])
    def window(a):
        f=plan['timing']['actions'][a['id']]['f'];out=[C.clock.sample_i(int(Fraction(x)*C.hz/rate)) for x in f]
        need(all(Fraction(x)*C.hz/rate==y for x,y in zip(f,out)) and 0<=out[0]<out[1]<=end,'nonexact source native action clock')
        return out
    slots=[]
    for s in sound['slots']:
        a,b=map(sample,s['i']);need(0<=a<b<=N,'invalid voice slot')
        slots.append(dict(id=s['id'],kind=s['kind'],samples=[a,b],speaker=s.get('speaker'),status='SUPPLIED_SOURCE_VOICE_REQUIRED'))
    need(len({s['id'] for s in slots})==len(slots),'duplicate protected voice slot identity')
    ordered=sorted(slots,key=lambda s:s['samples']);need(all(x['samples'][1]<=y['samples'][0] for x,y in zip(ordered,ordered[1:])),'overlapping protected speech slots')
    need(has_voice or not slots,'wordless intent with voice slots')
    slides=SWORLD.sliding_occurrences(plan,stage,motion,events,actions,skeletons)
    byslide={i:x for x in slides for i in x['related_contact_ids']}
    need(len(byslide)==sum(len(x['related_contact_ids']) for x in slides),'same slide contact belongs to multiple source occurrences')
    landings=SWORLD.grounded_landings(plan,stage,motion,events,actions,skeletons)
    bylanding={i:x for x in landings for i in x['related_contact_ids']}
    need(len(bylanding)==sum(len(x['related_contact_ids']) for x in landings),'same contact belongs to multiple source landings')
    landing_sources={x['source_event']:x['id'] for x in landings}
    controlled=SWORLD.controlled_placements(plan,stage,motion,events,actions)
    bycontact={c:x for x in controlled for c in x['nonbearing_contact_ids'] if not x['explicit_sound_lexical_guard']}
    bysource={e:x for x in controlled for e in x['source_events'] if not x['explicit_sound_lexical_guard']}
    byobj={e:x for x in controlled for e in x['native_object_events'] if not x['explicit_sound_lexical_guard']}
    holds=[];cue_rows=[];Ck={c['id']:c for c in motion.get('contacts',[])}
    def contact_key(c):
        side=c['a'];part=str(side.get('part',''));patch=str(side.get('patch',''));lr=part[:1]
        if lr not in ('L','R') or not any(x in part.lower() for x in ('foot','toe')):return None
        return (side.get('actor'),lr,c['b'].get('object'),c['b'].get('surface'))
    # Auxiliary heel/toe/ball geometry is not independent acoustic onset.
    # Overlapping same-foot, same-surface primary sole windows identify a
    # possible redundant cue; no automatic deletion from canonical soundplan.
    primary=[c for c in Ck.values() if contact_key(c) and str(c['a'].get('patch','')).lower().endswith('sole') and c['mode'] in ('plant','slide')]
    for c in sound['cues']:
        lo=sample(c['i']);hi=sample(c['bed_i'][1]) if c.get('bed_i') else lo+math.ceil(Fraction(str(c['source']['seconds_min']))*SW.RATE)
        cause=c['cause'];profile,why=SW.profile(c);dup=[]
        if cause['type']=='contact':
            ct=Ck[cause['id']];key=contact_key(ct)
            if key and ct not in primary:
                ca,_,cb=C.contact_span(ct)
                dup=[p['id'] for p in primary if contact_key(p)==key and max(ca,C.contact_span(p)[0])<=min(cb,C.contact_span(p)[2])]
        overlap=[s['id'] for s in slots if max(lo,s['samples'][0])<min(hi,s['samples'][1])]
        reasons=[]
        if cause['type']=='contact' and c['kind'] not in ('footstep','slide'):
            _,life_reasons=SSC.contact_presence_context(motion,ct,c['kind']);reasons.extend(life_reasons)
        if not profile:reasons.append(why)
        if not 0<=lo<hi<=N:reasons.append('asset interval outside exact film; no truncation')
        if overlap:reasons.append('protected voice overlap: independent sound mix decision required')
        if dup:reasons.append('possible same-stance auxiliary contact duplicate; consolidate only after independent acoustic event review')
        if cause['type']=='event' and c['kind'] in ('bodyfall','impact','pushoff'):reasons.append('native event label alone does not prove measured surface collision/acoustic onset')
        cp=bycontact.get(cause['id']) if cause['type']=='contact' else None
        if cp:reasons.append('controlled support/grasp is not a measured impact; no automatic acoustic onset')
        landing=bylanding.get(cause['id']) if cause['type']=='contact' else None
        if landing:reasons.append('simultaneous two-foot landing is one native occurrence; exact independent acoustic grouping required, no automatic gait cue')
        slide=byslide.get(cause['id']) if cause['type']=='contact' else None
        if slide:reasons.append('receiver-relative slide geometry is not acoustic force/timbre; exact independent contact/source grouping and acoustic review required')
        if cause['type']=='wind':reasons.append('continuous wind field is not measured audible acoustic placement')
        if reasons:holds.extend(dict(id=c['id'],reason=r) for r in reasons)
        cue_rows.append(dict(id=c['id'],kind=c['kind'],cause=cause,native_i=c['i'],samples=[lo,hi],asset_offset_samples=0,source_requirement=c['source'],actor=c.get('actor'),material=c.get('material'),voice_overlap=overlap,possible_duplicate_contacts=dup,**({'controlled_placement':cp['id']} if cp else {}),**({'grounded_landing':landing['id']} if landing else {}),**({'relative_slide':slide['id']} if slide else {}),status='HOLD' if reasons else 'CANDIDATE_EXACT_CAUSE',reasons=reasons))
    wind_timing=SWORLD.wind_source_links(plan,motion,events,actions,SP.wind_field(motion,wind),cue_rows,slots)
    carry_sources={x['carry']['source_event']:x['carry'] for x in controlled if 'carry' in x}
    wind_links={x['source_event']:{q['cue'] for q in x['cue_links']} for x in wind_timing['source_links']}
    # Map only exact same actor/native action request coverage; this is a
    # candidate relation, not automatic proof the source event caused sound.
    srcrows=[];linked=set()
    for eid,e in events.items():
        a=actions[eid];lo,hi=window(a);verb=e['verb'];family=FAMILIES.get(verb,'unclassified')
        if e.get('words'):family='voice'
        carry=carry_sources.get(eid)
        if carry:family='controlled_carry'
        candidates=[]
        for q in cue_rows:
            i=q['native_i'];iswind=q['id'] in wind_links.get(eid,set())
            types={'footsteps':('footstep','slide'),'takeoff_or_landing':('pushoff','footstep'),'landing':('footstep','bodyfall','impact'),'body_or_surface_contact':('bodyfall','impact'),'slip_or_surface_contact':('slide','impact'),'impact':('impact',),'handling':('grip','impact','slide'),'object_contact':('impact',),'object_landing':('impact',)}
            states=motion.get('state',{}).get(e['actor'],[])
            owned=any(z.get('request')==a['id'] and z['i'][0]<=i<=z['i'][1] for z in states)
            if carry:
                steps={r['contact']:r for r in carry['steps']}
                step=steps.get(q['cause']['id']) if q['cause']['type']=='contact' else None
                if step:
                    need(q['kind']=='footstep' and q['actor']==e['actor'] and i==step['native_i'] and q['samples'][0]==step['sample'] and lo<=i<hi and owned and q['material']==carry['ground_material'],'wrong loaded gait cue timing or material')
                    candidates.append(q['id']);linked.add(q['id'])
                continue
            if iswind or (q['actor']==e['actor'] and lo<=i<hi and owned and q['kind'] in types.get(family,())):
                if q['cause']['type']=='contact' and not contact_source_target_matches(e,family,Ck[q['cause']['id']]):continue
                candidates.append(q['id']);linked.add(q['id'])
        if carry:
            need(len(candidates)==len(carry['steps']),'incomplete actual loaded gait sound cue roster')
            reason='exact loaded gait contacts only; no prop impulse or audible onset inferred'
        elif family=='no_intrinsic_sound':reason='no automatic intrinsic sound; independent environment still needs review'
        elif family=='voice':reason='source voice or vocal action needs exact separately supplied speaker/text/timing; narration cannot substitute'
        elif family in ('precipitation','precipitation_transition','residual_water','ambient_transition','mechanism','fracture','unclassified'):reason='source event requires separately verified material/environment acoustic event; no inferred sound'
        elif candidates:reason='candidate native action/time relation only; independent source/material/acoustic review required'
        else:reason='missing exact native causal event for source action; no guessed timing'
        srcrows.append(dict(id=eid,action=a['id'],actor=e['actor'],verb=verb,target=e.get('target'),source=a['prov'],family=family,already=bool(e.get('already')),native_window=[lo,hi],sample_window=[sample(lo),sample(hi)],candidate_cues=candidates,**({'controlled_placement':bysource[eid]['id']} if eid in bysource else {}),**({'grounded_landing':landing_sources[eid]} if eid in landing_sources else {}),**({'carry':carry} if carry else {}),status='NO_INTRINSIC_CUE' if family=='no_intrinsic_sound' else 'HOLD',reason=reason))
    # A native contact is not a generic cue for the lead actor. Preserve
    # current actor, source event, receiver and exact planned cut context.
    spatial=SSC.derive(plan,motion,shots,srcrows,cue_rows)
    for q in cue_rows:
        if q['id'] not in spatial:continue
        ctx=spatial[q['id']];q['source_spatial_context']=ctx
        if ctx['reasons']:
            q['status']='HOLD';q['reasons'].extend(ctx['reasons'])
            holds.extend(dict(id=q['id'],reason=r) for r in ctx['reasons'])
    # All contact candidates, not only feet, must have a unique exact source
    # action owner before either local binding or procedural source review.
    # Keep unmatched model events in the roster, never delete them or infer
    # silence. Supported no-added-impact model dispositions remain separate.
    for q in cue_rows:
        if q['cause']['type']!='contact':continue
        owners=[e['id'] for e in srcrows if q['id'] in e['candidate_cues']]
        q['source_contact_owner_ids']=owners
        if len(owners)!=1:
            reason='no unique exact source action owner for contact cue'
            q['status']='HOLD'
            if reason not in q['reasons']:
                q['reasons'].append(reason);holds.append(dict(id=q['id'],reason=reason))
    # Native object collision events are not registered contact cues merely
    # because an actor was nearby. Explicit missing foley work order.
    props=[]
    for prop,t in motion.get('things',{}).items():
        for j,e in enumerate(t.get('events',[])):
            i=C.clock.sample_i(e['i'])
            key=f'{prop}:event:{j}';cp=byobj.get(key)
            props.append(dict(id=key,prop=prop,record=e,sample=sample(i),status='HOLD',**({'controlled_placement':cp['id']} if cp else {}),reason='controlled load transfer does not establish an impact; exact no-added-impact review only' if cp else 'object event has no canonical exact contact/event audio mapping; no derived audible impact'))
    env=[dict(id='acoustics:'+p['id'],field='place_acoustics',entity=p['id'],status='HOLD',reason='source place identity is not a measured room tone, exterior noise, reverb, listener or acoustic receiver; no generic ambience scheduled') for p in plan['places']]
    if wind is None:env.append(dict(id='wind-field:unbound',field='wind_field_unbound',status='HOLD',cues=[],quiet_verified=False,automatic_sound=False,reason='no exact selected native wind field; no wind bed, calm, acoustic silence, material response or environmental approval inferred'))
    acoustic=acoustic_source_obligations(units,srcrows,shots['shots'])
    env.extend(acoustic)
    for x in srcrows:
        linked_acoustic=[q['id'] for q in acoustic if q['source_unit']==x['source']['unit']]
        if linked_acoustic:
            x['source_acoustic_holds']=linked_acoustic
            x['status']='HOLD'
            x['reason']+='; source unit contains independently unresolved acoustic language'
    for o in obligations['obligations']:
        if o['field']=='weather_fact':
            # Existing source weather is a distinct initial/ongoing state,
            # not a gust, rain onset, measured wind or optional vague room
            # tone. Preserve exact source identity without inventing sound
            # or requiring a particular acoustic waveform.
            env.append(dict(id=o['id'],source=o['source'],field=o['field'],event=o['event'],entity=o['entity'],value=o['value'],
                source_phase=o['phase'],source_state_start_frame=o['starts_at'],acoustic_onset_sample=None,scheduled_cues=[],
                quiet_verified=False,status='HOLD',reason='exact source weather description requires independent acoustic meaning/location/material review; calm model or no cues is not proof of silence'))
        elif o['field'] in ('precipitation','residual_water','wind_state','precipitation_cessation','condition','aperture','forced_grip_loss'):
            env.append(dict(id=o['id'],source=o['source'],field=o['field'],event=o['event'],entity=o['entity'],value=o['value'],status='HOLD',reason=o.get('compiler_hold') or 'independent material and acoustic event proof required'))
    for q in sound.get('cloth_review',[]):env.append(dict(id='cloth:'+q['actor']+':'+q['wind_event'],field='cloth',status='HOLD',reason=q['reason'],native_window=q['i']))
    if weather is not None:
        raw,pins,tracks=weather;need(pins['motion']['sha256']==motion_sha,'weather candidate belongs to another native movement')
        for e in SWORLD.weather_candidate(raw,pins,tracks):
            timing=SWORLD.protect_candidate_window(e.get('possible_receiver_activity'),slots,N)
            env.append(dict(id='weather-candidate:'+e['event'],field='weather_acoustic_candidate',receiver_activity_is_envelope_only=True,voice_protection=timing,**e))
    # Group-level holds survive even when the native sound plan emitted no
    # component cues. They reuse ordinary environment semantic work orders.
    from finish import sound_cause_completeness as CC
    env.extend(CC.holds(bound,plan,reading,motion,wind,slides,landings,slots,ambient))
    return dict(format=FORMAT,version=RULES,source_binding=source_binding,authority='SOURCE_AND_NATIVE_EDITORIAL_WORK_ORDERS_ONLY',scope=[0,end],samples_per_channel=N,sample_rate=48000,rates=[24,48,60],source_events=srcrows,cues=cue_rows,unlinked_native_cues=[q['id'] for q in cue_rows if q['id'] not in linked],unheard=sound['unheard'],object_events=props,controlled_placements=controlled,grounded_landings=landings,relative_slides=slides,wind_timing=wind_timing,environment=env,voice_slots=slots,voice_status='HOLD_EXACT_SOURCE_VOICE_REQUIRED' if has_voice else 'GLOBAL_ORIGINAL_NARRATOR_SEPARATE_LOCAL_EFFECTS_ONLY' if local else 'DECLARED_WORDLESS_NO_VOICE',holds=holds,production_eligible=False,status='NEEDS REVIEW')

ROLES={'source':(('data','story-source'),('story-source-1',)),'reading':(('data','reading','story-reading'),('reading-1','readings-compared-1')),'plan':(('plan-2',),('plan-2',)),'stage':(('stage',),('stage-1',)),'motion':(('motion',),('motion-3',)),'shots':(('shot-plan',),('shots-1',)),'intent':(('audio-intent',),('audio-intent-1',)),'sound':(('sound-plan',),('sound-plan-2',)),'wind_source':(('wind-source',),('wind-1',)),'wind_contract':(('wind-contract',),(SP.WA.CONTRACT,)),'wind_pin':(('wind-pin',),('wind-adapter-pin-1',)),'wind_field':(('wind-field',),(None,))}
WIND_ROLES=('wind_source','wind_contract','wind_pin','wind_field')
OPTIONAL_ROLES={'reading',*WIND_ROLES}
def runtime_ancestry(entries,ids,doc,intent):
    """Verify each selected link without promoting review metadata to audio inputs."""
    from motion import scene_runtime as RT
    root=ids['runtime_plan']
    links=entries[root]['runtime_ancestry']
    need(type(links) is dict and len(links)==4 and not links.keys() & entries.keys(),
         'incomplete, aliased or extra runtime links')
    tree={**entries,**links}
    pins={}
    child=root
    for kind in (RT.REVIEW,RT.L.RETURN,RT.L.REVIEW,RT.M.KIND):
        i,=[i for i,a in links.items() if a['kind']==kind]
        a=links[i]
        need(set(a)=={'kind','version','fingerprint','sha256','parents'}
             and type(a['parents']) is list and len(a['parents'])==(2 if kind==RT.M.KIND else 1),
             'foreign typed runtime link shape')
        refs=[r for r in tree[child]['parents'] if r['id']==i]
        need(len(refs)==1 and W.ref_matches(refs[0],i,tree),'missing or stale selected runtime link')
        pins[kind]=REC.pin(i,tree)
        child=i
    need({p['id'] for p in tree[child]['parents']}=={ids['source'],ids['reading']},
         'different metric work source parents')
    REC.require_ancestors(tree,root,[*links,ids['source'],ids['reading']])
    scope=doc['scope']
    need(doc['review']==pins[RT.REVIEW] and scope['metric_return']==pins[RT.L.RETURN]
         and scope['work']==pins[RT.M.KIND] and scope['scene']==intent['scene']
         and all(scope[k]==intent[k]==REC.pin(ids[k],entries) for k in ('source','reading')),
         'different reviewed runtime source, metric or scene')
    return pins

def selected(entries):
    from finish import local_audio_scope as LA
    from motion import scene_runtime as RT
    schema=dict(ROLES);ks=[a['kind'] for a in entries.values() if a['kind'] in LA.KINDS];need(len(ks)<=1,'ambiguous local source intent');local=bool(ks)
    if local:
        schema['intent']=((ks[0],),(LA.intent_format(ks[0]),));schema['runtime_plan']=((LA.runtime_kind(ks[0]),),(LA.runtime_format(ks[0]),))
    pairs={r:REC.pick(entries,k,f,optional=r in OPTIONAL_ROLES) for r,(k,f) in schema.items()}
    ids={r:i for r,(i,_) in pairs.items() if i}; docs={r:d for r,(i,d) in pairs.items() if i}
    used=set(ids.values());need(len(used)==len(ids),'aliased role')
    winds=[r for r in WIND_ROLES if r in ids];need(not winds or len(winds)==len(WIND_ROLES),'partial selected native wind contract')
    # Absence is not a default calm field. An explicit but malformed/partial
    # selected wind role cannot disappear into the no-field diagnostic.
    need(all(r['kind'] not in ('wind-source','wind-contract','wind-pin','wind-field') or i in used for i,r in entries.items()),'malformed or foreign selected wind role')
    chain=None
    def anc(child,*parents):REC.require_ancestors(entries,ids[child],[ids[p] for p in parents])
    if local:
        need('reading' in ids and not any(q['kind']=='audio-intent' for q in entries.values()),'local effects-only source requires one scoped original intent, no alias')
        anc('plan','runtime_plan');anc('intent','runtime_plan')
        q=docs['runtime_plan'];rp=REC.pin(ids['runtime_plan'],entries);intent=docs['intent']
        need(intent['plan']==rp and intent['source_event']==q['scope']['source_event'],'foreign local audio source plan/event')
        if ks[0]==LA.CHAPTER_KIND:
            # Exact source pins from the independently approved chapter runtime
            # and canonical selected local plan. Intermediate metric package
            # need not be a duplicate semantic direct sound input.
            r=q['scope'];need(q['origin']=='canonical-chapter-panels' if 'origin' in q else r['origin']=='canonical-chapter-panels','foreign runtime origin')
            need(intent['ordinary_plan']==REC.pin(ids['plan'],entries) and intent['normalized']==r['normalized']==REC.pin(ids['source'],entries) and intent['reading']==r['reading']==REC.pin(ids['reading'],entries) and intent['source']==r['source'] and docs['plan']==r['plan'] and intent['source_panels']==r['source_panels'],'foreign canonical chapter local source projection')
        else:
            if 'runtime_ancestry' in entries[ids['runtime_plan']]:
                chain=runtime_ancestry(entries,ids,q,intent)
            else:
                # Direct ancestry is still mandatory for isolated editorial
                # snapshots. Typed procedural preflight requires the full chain.
                anc('runtime_plan','source','reading')
            from studio import scene_ordinary_plan as OP
            need(docs['plan']==OP.scope(q,rp,docs['source'],docs['reading'],q['scope']['source_event']),'local source projection differs from canonical original source')
        docs['source']=q['scope']['projection_source'];docs['reading']=q['scope']['projected_reader']
    else:anc('plan','source',*(['reading'] if 'reading' in ids else []))
    anc('stage','plan');anc('motion','stage');anc('shots','plan','stage','motion','intent');anc('sound','motion','shots',*winds)
    sk={}
    for actor,ref in docs['motion']['skeletons'].items():
        hit=[i for i,a in entries.items() if a['kind']=='skeleton' and a['sha256']==ref['sha256']]
        need(len(hit)==1,'missing or ambiguous exact native skeleton '+actor)
        i=hit[0];REC.require_ancestors(entries,ids['sound'],[i]);sk[actor]=W.read_json(entries,i,{'skeleton'})[0];used.add(i)
    weather=None
    from world import precipitation_record as PRR
    spec=[i for i,r in entries.items() if r['kind']==PRR.SPEC];tracks=[i for i,r in entries.items() if r['kind']==PRR.TRACK]
    need(len(spec)==len(tracks) and len(spec)<=1,'partial or ambiguous weather candidate data')
    if spec:
        need('reading' in ids and len(winds)==len(WIND_ROLES),'weather requires exact separate source reading and full wind contract')
        Wids=[ids[k] for k in ('source','reading','plan','motion','wind_source','wind_contract','wind_pin','wind_field')]+spec
        raw0,pins0,_=PRR.selected({i:entries[i] for i in Wids});REC.require_ancestors(entries,tracks[0],Wids)
        track,_raw=W.read_json(entries,tracks[0],{PRR.TRACK});weather=(raw0,pins0,track);used.update(spec+tracks)
    from finish import sound_cause_completeness as CC
    ambient,ambient_used=CC.selected_ambient(entries,ids)
    used.update(ambient_used)
    need(all(i in used or q['kind'] in ('code','report') for i,q in entries.items()),'unexpected selected data role')
    wind=None
    if winds:
        _,raw=W.read_json(entries,ids['wind_source'],{'wind-source'})
        p=docs['wind_pin']['pin'];s=entries[ids['wind_source']]
        need(p['source']['id']==ids['wind_source'] and p['source']['version']==str(s['version']) and p['source']['sha256']==s['sha256'],'stale exact wind identity')
        wind=dict(raw=raw,pin=p,contract=docs['wind_contract'])
        need(same(SP.wind_field(docs['motion'],wind),docs['wind_field']),'registered wind field differs from replay')
    data=build_ledger(**{k:docs.get(k) for k in ('source','plan','reading','stage','motion','shots','intent','sound')},motion_sha=entries[ids['motion']]['sha256'],wind=wind,skeletons=sk,weather=weather,ambient=ambient)
    if chain is not None:data['runtime_ancestry']=chain
    data['parents']={i:REC.pin(i,entries) for i in sorted(used)}
    return data

def build(entries,*,diagnostic=False):
    need(diagnostic is True,'sound editorial is diagnostic metadata only')
    return {FILENAME:W.canon(selected(entries))+b'\n'}

def gate(c):
    def row(rule,v,msg):
        return dict(rule=rule,verdict=v,shot='all',frames=None,observed=str(msg)[:500],expected='exact registered source and causal timing review only')
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'distinct editorial review draft required')
        E={p['id']:dict(path=path,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draws=b.get('draws'),draft=bool(b.get('draft'))) for p in a['parents'] for b,path in [S[p['id']]]}
        D=selected(E);need(same(D,WG.read(c.file)),'stale or altered editorial work orders')
        need(WG.snapshot(c)[1]==S,'parent changed during independent replay')
        return [row('SE-01','PASS',f"{len(D['source_events'])} exact source-event work orders and {len(D['cues'])} exact native candidate cues"),row('SE-02','NEEDS REVIEW',f"{len(D['holds'])} cue holds; {len(D['environment'])} environment and {len(D['object_events'])} object-event reviews; source, material, listening, voice and production acceptance separate")]
    except (Exception,SystemExit) as e:return [row('SE-01','FAIL',e)]
REGISTRY=[dict(id=i,family='sound-editorial',department='sound',purpose=p,applies_to=['studio','sound-cue'],checker='finish/sound_editorial.py:gate',inputs=['story-source-1','plan-2','motion-3','shots-1','sound-plan-2'],unit='source-event',tolerance='exact source/native clock and candidate cue replay',tolerance_source='source action and native record; no measured acoustics',severity='blocking',controls=['sound_editorial:test_two_native','sound_weather_fact:test_two_weather_fact_controls','sound_world_events:test_two_actual_controlled_placements','sound_world_events:test_weather_two_unrelated_and_false_timing','sound_wind_clock:test_two_original_source_persistent_beds','sound_wind_clock:test_exact_voice_protection_and_no_quiet_claim','sound_acoustic_source:test_two_real_native_source_units','sound_editorial:test_two_actual_registered_no_wind_diagnostic'],faults=['sound_editorial:test_tamper','sound_weather_fact:test_two_weather_fact_controls','sound_contact_owner:test_two_actual_unlinked_impact_candidates','sound_contact_owner:test_named_contact_receiver_scope','sound_contact_lifecycle:test_two_native_source_reappearance','sound_receiver_material:test_two_exact_source_receivers','sound_editorial:test_deterministic_placeholder_title_only','sound_world_events:test_false_onset_material_or_load','sound_wind_clock:test_overlapping_wrong_source_clock_does_not_link','sound_wind_clock:test_foreign_transition_cannot_supply_source_gust_or_settle','sound_wind_clock:test_multiple_source_gusts_single_persistent_bed','sound_wind_clock:test_weather_model_clock_not_source_effect','sound_weather_residual:test_two_repeated_source_precipitation_phases','sound_acoustic_source:test_no_waiver_or_fabricated_timing','sound_editorial:test_two_actual_registered_no_wind_diagnostic']) for i,p in [('SE-01','complete exact source/native editorial cue inventory'),('SE-02','material, environment, voice and acoustic uncertainty remain explicit hold')]]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);D=build(E,diagnostic=a.diagnostic);W.fresh(path,h,E);W.atomic_output(Path(a.output),D)
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
