"""Exact source-only dialogue ownership and timing obligations.
Independent read metadata is not audio. Repeated quotes, unresolved addressee,
cross-location concurrency and explicit interruption vocabulary stay held.
"""
import re
from plan import story,story_scene_jobs as JOBS,story_scene_join as JOIN,schema as X
from motion import worker as W
from finish import speech_performance as SP

FORMAT='source-dialogue-work-1'
def need(v,m):
    if not v:raise ValueError(m)
def digest(x):return W.sha(W.canon(x))
def anchor(units,u,span):
    need(u in units and type(span) is list and len(span)==2 and all(type(v) is int for v in span),'invalid dialogue source anchor')
    a,b=span;need(0<=a<b<=len(units[u]['text']),'foreign source dialogue anchor')
    return dict(unit=u,span=span,quote=units[u]['text'][a:b])
def raw_quotes(units):
    out={}
    for u in units.values():
        for t in story.tokens(u['text']):
            if t.k!='q':continue
            # Preserve exact raw quoted span and content (no punctuation or
            # case normalization for ownership). Unsupported quote syntax is
            # never assigned by lexical similarity.
            q=anchor(units,u['id'],[t.s,t.e]);need(q['quote']==t.w,'source token/quote mismatch')
            text=t.w[1:-1];need(t.w[0] in ('"','“') and t.w[-1] in ('"','”'),'unsupported quotation delimiter')
            out[(u['id'],t.s,t.e)]=dict(**q,text=text)
    return out

def derive(source,reading,*,assembly=None,roster=None,join=None):
    """Pure source metadata inventory; no caller-supplied physical timing.
    Optional exact current JOIN/JOBS only supplies editorial windows."""
    need(source['format']=='story-source-1' and source['sha256']==X.sha(source['units']) and reading.get('source_sha256')==source['sha256'] and reading.get('worker')=='compared-readings','exact independently compared dialogue source required')
    need(not story.check_reading(reading,source),'independent dialogue source reading invalid')
    units={x['id']:x for x in source['units']};entities={x['id']:x for x in reading['entities']};events={x['id']:x for x in reading['events']}
    quotes=raw_quotes(units);speech={e['id']:e for e in events.values() if e['verb'] in ('speak','shout')}
    use={}
    for q in reading['account']:
        if q['how']!='words':continue
        a=anchor(units,q['unit'],q['span']);key=(q['unit'],*q['span'])
        need(key in quotes,'word account not an exact quoted source span')
        need(q['event'] in events and events[q['event']]['unit']==q['unit'],'foreign quoted source event account')
        need(q['event'] not in use.setdefault(key,[]),'duplicate source quote account')
        use[key].append(q['event'])
    def refs(e,role,who):
        return [anchor(units,q['unit'],q['span']) for q in reading['account'] if q['event']==e['id'] and q['unit']==e['unit'] and q['entity']==who and q['how']==role]
    def in_place(e):
        out=[]
        for x in e['manner']:
            pre,_,i=x.rpartition(' ')
            if pre not in ('in','inside','at','on') or entities.get(i,{}).get('kind')!='place':continue
            marks=refs(e,'manner',i)
            if marks:out.append(dict(entity=i,source=marks,source_predicate=x))
        return out
    scopes={};clock=None
    if any(v is not None for v in (assembly,roster,join)):
        need(all(v is not None for v in (assembly,roster,join)),'partial source editorial dialogue scope')
        JOBS.verify(source,reading,assembly,roster);need(JOIN.compile(source,reading,assembly,roster)==join,'stale exact dialogue source join')
        clock=join['clock']
        for s,j in zip(assembly['scenes'],roster['scenes']):
            a,b=[v*200 for v in j['window']['native_range']]
            for e in SP.roster(s['plan']):
                lo,hi=[v*2000 for v in e['frame_window']];sh=next(x for x in join['narration']['shots'] if x['scene']==s['id'] and x['local_shot']==e['shot'])
                need(e['event'] not in scopes and 0<=lo<hi<=b-a and sh['native_range'][0]*200<=a+lo<a+hi<=sh['native_range'][1]*200,'foreign/duplicate exact dialogue editorial role')
                scopes[e['event']]=dict(scene=s['id'],location=j['location'],job_sha256=j['job_sha256'],source_plan_sha256=s['plan']['plan_sha256'],local_shot=e['shot'],global_shot=sh['id'],local_editorial_action_samples=[lo,hi],global_editorial_action_samples=[a+lo,a+hi])
        need(set(scopes)==set(speech),'source editorial dialogue roster incomplete')
    rows=[]
    for i,e in speech.items():
        need(e['verb'] in ('speak','shout'),'quoted words attached to nonspeech event; independent source role unresolved')
        who=e['actor'];u=e['unit'];prov=e['prov'];v=anchor(units,u,prov['span']);need(prov['kind']=='source' and prov['unit']==u and prov['quote']==v['quote'],'foreign exact source speech verb')
        actor_refs=refs(e,'actor',who);speaker=who if entities.get(who,{}).get('kind')=='character' and actor_refs else None
        holds=[]
        if speaker is None:holds.append('SOURCE_SPEAKER_IDENTITY_UNRESOLVED')
        candidates=[k for k,x in use.items() if i in x]
        # Independent reader currently matches repeated normalized words to
        # all equal quote tokens in a unit. Exactly one unique quote owner
        # is mandatory; never infer mapping from speaker order/proximity.
        exact_quote=None
        if len(candidates)==1 and use[candidates[0]]==[i] and e.get('words')==quotes[candidates[0]]['text']:exact_quote=quotes[candidates[0]]
        else:holds.append('SOURCE_QUOTE_OWNERSHIP_AMBIGUOUS_OR_WORDS_DIFFER')
        addressees=[]
        for role in ('target','recipient'):
            target=e.get(role)
            if entities.get(target,{}).get('kind')!='character':continue
            marks=refs(e,role,target);manner=refs(e,'manner',target);direct=[q for q in manner if q['quote'].lower() in ('to','at','toward','towards')]
            if marks and direct and any(z in e['manner'] for z in ('to '+target,'at '+target,'toward '+target,'towards '+target)):
                addressees.append(dict(entity=target,source_role=role,source_entity_mentions=marks,source_direction_mentions=direct))
        listeners={q['entity'] for q in addressees}
        if len(listeners)!=1:holds.append('EXACT_SOURCE_ADDRESSEE_UNRESOLVED')
        loc=in_place(e)
        if len(loc)!=1:holds.append('EXACT_SOURCE_SPEAKER_LOCATION_UNRESOLVED')
        # Any independent unresolved reading remains an explicit source
        # obligation, even where particular quote/actor evidence is unique.
        unresolved=[q for q in reading.get('unresolved',[]) if q['unit']==u]
        if unresolved:holds.append('INDEPENDENT_SOURCE_READING_UNRESOLVED')
        editorial=scopes.get(i)
        if editorial is None:holds.append('EXACT_SCENE_EDITORIAL_WINDOW_UNRESOLVED')
        else:
            need(editorial['location'] in {q['entity'] for q in loc} or not loc,'foreign source speaker location in scene editorial role')
        rows.append(dict(event=i,unit=u,verb=e['verb'],source_verb=v,source_speaker=speaker,speaker_candidates=[who],speaker_mentions=actor_refs,source_addressee=next(iter(listeners)) if len(listeners)==1 else None,
          addressee_candidates=addressees,source_place_candidates=loc,source_utterance=e.get('words'),exact_quote=exact_quote,quote_candidates=[dict(**quotes[k],source_event_claims=use[k]) for k in candidates],
          source_unresolved=unresolved,editorial=editorial,actual_speaker_presence=None,actual_listener_hearing=None,actual_voice_asset=None,actual_word_sample_range=None,actual_overlap_samples=None,actual_phones=None,narrator_identity_transfer_allowed=False,
          holds=holds+['INDEPENDENT_LOCAL_ACTUAL_SPEAKER_WORD_PHONE_AND_NATIVE_ACTION_PROOF_REQUIRED']))
    by={r['event']:r for r in rows};relations=[]
    for q in reading.get('relations',[]):
        if q['type'] not in ('order','cause'):continue
        a,b=(q.get('first'),q.get('second')) if q['type']=='order' else (q.get('cause'),q.get('effect'))
        if a not in by and b not in by:continue
        need(a in events and b in events,'foreign speech relation')
        z=anchor(units,q['unit'],q['span']);need(z['quote']==q['quote'],'changed source dialogue timing relation')
        account=[x for x in reading['account'] if x['unit']==q['unit'] and x['span']==q['span'] and x['event']==b and x['how'] in ('join','cause')]
        x=by.get(a);y=by.get(b);loc_a={v['entity'] for v in x['source_place_candidates']} if x else set();loc_b={v['entity'] for v in y['source_place_candidates']} if y else set()
        cross=bool(len(loc_a)==len(loc_b)==1 and loc_a!=loc_b)
        if x and y and x['editorial'] and y['editorial']:cross=x['editorial']['scene']!=y['editorial']['scene']
        simultaneous=q['type']=='order' and q['relation'] in ('during','together')
        holds=['ORIGINAL_WORD_TIMING_AND_ACOUSTIC_OVERLAP_UNMEASURED']
        if not account:holds.append('SOURCE_RELATION_WORD_ACCOUNT_UNRESOLVED')
        if simultaneous and cross:holds.append('CROSS_LOCATION_CONCURRENT_SPEECH_REQUIRES_EXPLICIT_EDITORIAL_AND_DIEGETIC_CONTEXT')
        relations.append(dict(first=a,second=b,source=q,source_anchor=z,source_word_account=account,both_speech_events=x is not None and y is not None,
          source_event_relation=q.get('relation',q['type']),source_simultaneous_event_claim=bool(simultaneous and account and x and y),distinct_source_locations=cross,
          exact_acoustic_overlap=None,exact_interrupt_sample=None,actual_cross_cut_elapsed=None,actual_audio_bridge=None,holds=holds))
    # Unsupported interruption/overlap terms stay visible with exact source
    # span. No automatic relation to a particular event based on adjacency.
    untyped=[]
    for u in units.values():
        for m in re.finditer(r'\b(?:interrupt(?:s|ed|ing|ion)?|cut(?:s|ting)?\s+off|talk(?:s|ed|ing)?\s+over|overlap(?:s|ped|ping)?)\b',u['text'],flags=re.I):
            if any(k[0]==u['id'] and k[1]<=m.start()<m.end()<=k[2] for k in quotes):continue
            z=anchor(units,u['id'],list(m.span()))
            untyped.append(dict(source=z,source_event=None,actual_interrupt_sample=None,exact_acoustic_overlap=None,status='INTERRUPTION_OR_OVERLAP_WORDING_NEEDS_EXACT_INDEPENDENT_TYPED_SOURCE_EVENT_RELATION'))
    inventory=[]
    for k,q in quotes.items():
        owner=next((x['event'] for x in rows if x['exact_quote']==q),None)
        inventory.append(dict(**q,source_event_claims=use.get(k,[]),unique_exact_speech_owner=owner,status='EXACT_UNIQUE_SOURCE_SPEECH_QUOTE' if owner is not None else 'HOLD_UNASSIGNED_OR_AMBIGUOUS_SPEECH_VS_THOUGHT_OR_NARRATION'))
    return dict(format=FORMAT,source_sha256=source['sha256'],reading_sha256=X.sha(reading),join_sha256=None if join is None else join['join_sha256'],editorial_clock=clock,
      source_quote_inventory=inventory,speech_events=rows,source_timing_relations=relations,untyped_interruptions_or_overlap=untyped,source_reading_unresolved=reading.get('unresolved',[]),
      global_dialogue_position=None,actual_word_or_gap_timing_verified=False,actual_voice_verified=False,actual_mouth_authorized=False,production_eligible=False,
      holds=['INDEPENDENT_QUOTE_SPEAKER_ADDRESSEE_AND_TEMPORAL_SOURCE_REVIEW','ACTUAL_ORIGINAL_DIEGETIC_WORD_PHONE_AND_SPEAKER_WITNESS_REQUIRED','NO_INFERRED_AUDIO_OR_GLOBAL_WORLD'])

def review_scope(work):
    """Machine identity completeness only. Explicit source overlap/order is
    retained as a separate actual diegetic timing hold, not cleared by a
    narrator listening signature."""
    need(work['format']==FORMAT and work['actual_word_or_gap_timing_verified'] is False and work['actual_voice_verified'] is False and work['actual_mouth_authorized'] is False and work['production_eligible'] is False,'wrong current source-only dialogue inventory')
    rows=work['speech_events'];quotes=work['source_quote_inventory']
    ids=[r['event'] for r in rows];need(len(ids)==len(set(ids)),'duplicate speech event identity')
    unknown_quote=[dict(unit=q['unit'],span=q['span'],quote=q['quote'],source_event_claims=q['source_event_claims']) for q in quotes if q['unique_exact_speech_owner'] is None]
    unknown_speaker=[r['event'] for r in rows if r['exact_quote'] is None or r['source_speaker'] is None or r['source_addressee'] is None]
    ambiguous_relations=[r['source_anchor'] for r in work['source_timing_relations'] if not r['source_word_account']]
    untyped=[r['source'] for r in work['untyped_interruptions_or_overlap']]
    relations=[dict(first=r['first'],second=r['second'],source=r['source'],source_simultaneous_event_claim=r['source_simultaneous_event_claim'],distinct_source_locations=r['distinct_source_locations'],actual_acoustic_overlap=None,actual_interrupt_sample=None,actual_cross_cut_elapsed=None) for r in work['source_timing_relations']]
    return dict(format='source-dialogue-review-scope-1',source_dialogue_work_sha256=digest(work),source_sha256=work['source_sha256'],reading_sha256=work['reading_sha256'],join_sha256=work['join_sha256'],
       source_identity_complete=not (unknown_quote or unknown_speaker),source_timing_relation_identity_complete=not (ambiguous_relations or untyped or work['source_reading_unresolved']),
       unresolved_quote_spans=unknown_quote,unresolved_source_speaker_events=unknown_speaker,unresolved_relation_spans=ambiguous_relations,untyped_interruption_or_overlap_spans=untyped,
       source_timing_relations=relations,actual_diegetic_word_timing_verified=False,actual_diegetic_overlap_verified=False,narrator_signature_can_resolve_source_identity=False,production_eligible=False)
