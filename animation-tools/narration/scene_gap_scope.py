"""Exact original narrator no-speech gaps and source-local editorial roles.

A no-untranscribed-speech interval is not measured zero PCM, local scene
silence, room tone, source sound-effect authority or acoustic continuity.
"""
from fractions import Fraction
from narration import align as AL
FORMAT='scene-original-narrator-gap-scope-1'
def need(v,m):
    if not v:raise ValueError(m)
def derive(Q,join):
    need(Q['total_samples']==join['clock']['plan_frames']*2000 and Q['shots']==join['narration']['shots'],'foreign exact narrator gap source/cut scope')
    shots=Q['shots'];words=Q['words'];gaps=Q['gaps'];limit=Q['total_samples']
    # Independently reconstruct maximal *original* gaps from ordered word
    # intervals. An aligned metadata producer cannot rename or split an
    # original gap, reuse its ID across separated words, or change visual
    # ownership at a cut.
    expected=[];cursor=0
    for i,w in enumerate(words):
        a,b=w['samples'];need(w['word']['i']==i and type(a) is type(b) is int and cursor<=a<b<=limit and w['word']['native_exact']==AL.span(Fraction(a,200),Fraction(b,200)),'invalid original word partition or native clock')
        if a>cursor:expected.append((f'gap:{i}',cursor,a))
        cursor=b
    if cursor<limit:expected.append((f'gap:{len(words)}',cursor,limit))
    groups={}
    for q in gaps:groups.setdefault(q['gap']['id'],[]).append(q)
    need(list(groups)==[i for i,_,_ in expected],'original no-speech gap IDs missing, reused or reordered')
    rows=[];cuts=[]
    for gid,a,b in expected:
        original=groups[gid];g0=original[0]['gap'];refs=g0['source_ids'];kind=g0['kind'];intent=g0['intent']
        need(type(refs) is list and refs and len(refs)==len(set(refs)) and type(intent) is str and intent.strip() and kind in AL.KINDS,'missing exact original gap visual source intent')
        intersects=[(s,max(a,s['native_range'][0]*200),min(b,s['native_range'][1]*200)) for s in shots if max(a,s['native_range'][0]*200)<min(b,s['native_range'][1]*200)]
        need(len(intersects)==len(original),'duplicate/missing original gap shot fragment')
        need(set(refs)<={u for s,_,_ in intersects for u in s['source_ids']},'original gap source outside exact intersecting shots')
        fragments=[]
        for z,(s,x,y) in zip(original,intersects):
            g=z['gap'];need(g['id']==gid and g['shot_id']==s['id'] and g['source_ids']==refs and g['kind']==kind and g['intent']==intent and z['samples']==[x,y] and g['native_exact']==AL.span(Fraction(x,200),Fraction(y,200)),'original gap identity, intent or exact shot split changed')
            local=[u for u in refs if u in s['source_ids']]
            fr=dict(gap=gid,scene=s['scene'],shot=s['id'],original_samples=[x,y],original_gap_samples=[a,b],original_source_ids=refs,local_source_ids=local,
              original_visual_kind=kind,original_visual_intent=intent,local_visual_source_intent=kind if local else None,
              local_source_reference_status='ORIGINAL_LOCAL_SOURCE_REFERENCES_PRESENT_NOT_VISUAL_APPROVAL' if local else 'HOLD_NO_LOCAL_SOURCE_REFERENCE_FOR_GAP_FRAGMENT',
              actual_zero_pcm=None,actual_scene_silence=None,ambient_bed_authorized=False,sfx_authorized=False,room_response=None,original_narrator_gap_only=True)
            fragments.append(fr)
        for p,q in zip(fragments,fragments[1:]):
            if p['scene']==q['scene']:continue
            boundary=p['original_samples'][1]
            hit=[c for c in join['cuts'] if c['from_scene']==p['scene'] and c['to_scene']==q['scene'] and c['native_tick']*200==boundary]
            need(len(hit)==1 and boundary==q['original_samples'][0],'original gap crosses foreign/missing exact source scene cut')
            cuts.append(dict(gap=gid,cut=hit[0]['id'],from_scene=p['scene'],to_scene=q['scene'],global_sample=boundary,original_gap_samples=[a,b],
                prior_local_source_ids=p['local_source_ids'],next_local_source_ids=q['local_source_ids'],same_original_narrator_no_speech_interval=True,
                prior_tail_carry_authorized=False,next_bed_inherited=False,actual_diegetic_elapsed=None,actual_acoustic_continuity=None,actual_listener_world_position=None,
                status='HOLD_INDEPENDENT_CROSS_CUT_ACOUSTIC_AND_VISUAL_TRANSITION_REQUIRED'))
        rows.append(dict(id=gid,original_samples=[a,b],original_visual_kind=kind,original_visual_intent=intent,original_source_ids=refs,fragments=fragments))
    pending=[dict(gap=f['gap'],scene=f['scene'],shot=f['shot'],original_samples=f['original_samples']) for g in rows for f in g['fragments'] if not f['local_source_ids']]
    return dict(format=FORMAT,join_sha256=join['join_sha256'],sample_rate=48000,original_samples=[0,limit],original_gaps=rows,cross_cut_obligations=cuts,missing_local_source_fragments=pending,
      original_gap_timing_only=True,actual_narrator_waveform_silence_verified=False,actual_scene_silence_verified=False,acoustic_carry_authorized=False,sfx_authorized=False,production_eligible=False)
def fragment(scope,gap,shot):
    hits=[x for g in scope['original_gaps'] for x in g['fragments'] if x['gap']==gap and x['shot']==shot]
    need(len(hits)==1,'missing exact original narrator gap fragment provenance')
    return hits[0]
