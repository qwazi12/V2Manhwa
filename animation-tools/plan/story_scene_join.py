"""Source-grounded typed scene join and narration contract.

A cut is not a movement. No source evidence means unknown elapsed, ownership,
condition or location during the off-screen gap. Review can confirm an
editorial discontinuity; it cannot sign an invented native transit trajectory.
"""
from plan import story_scene_jobs as J,story_scene_assembly as SA,schema as X
from narration import align as AL
from motion import worker as W
from fractions import Fraction
import copy
FORMAT='typed-story-scene-join-1'
need=SA.need

def compile(S,R,A,roster):
    J.verify(S,R,A,roster);U={u['id']:u for u in S['units']}
    jobs=roster['scenes'];transitions=[];cuts=[];last={}
    for job in jobs:
        sid=job['scene']
        for role in ('people','props'):
            for i,after in job['opening'][role].items():
                if i in last:
                    prev,before=last[i]
                    transitions.append(dict(entity=i,role=role,from_scene=prev['scene'],to_scene=sid,from_location=prev['location'],to_location=job['location'],
                        before=before,after=after,changed_fields=sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k)),
                        prior_source_units=prev['source_units'],current_source_units=job['source_units'],
                        elapsed=None,transport=None,authority='SOURCE_SEMANTIC_BOUNDARIES_ONLY_NOT_NATIVE_STATE_TRANSFER'))
            for i,state in job['closing'][role].items():last[i]=(job,state)
    for a,b in zip(jobs,jobs[1:]):
        need(a['window']['native_range'][1]==b['window']['native_range'][0],'cut timing differs from scene job')
        # Different sets of actors/props do not prove entry or exit. Keep
        # both source-known endpoints separately; do not claim disappearance.
        aa={i for v in a['closing'].values() for i in v};bb={i for v in b['opening'].values() for i in v}
        cuts.append(dict(id=a['scene']+':'+b['scene'],from_scene=a['scene'],to_scene=b['scene'],native_tick=b['window']['native_range'][0],from_location=a['location'],to_location=b['location'],
            shared_entities=sorted(aa&bb),not_seen_in_next=sorted(aa-bb),not_seen_in_prior=sorted(bb-aa),
            before=a['closing'],after=b['opening'],elapsed=None,transport=None,disposition='EDITORIAL_CUT_PHYSICAL_CONTINUITY_UNRESOLVED',
            holds=['DIEGETIC_ELAPSED_AND_OFFSCREEN_LIFECYCLE','SOURCE_CAUSAL_AND_NATIVE_STATE_REVIEW']))
    shots=[dict(id=x['scene']+':'+x['local_shot'],scene=x['scene'],local_shot=x['local_shot'],source_ids=x['source_units'],native_range=x['window']['native_range'],exports=x['window']['exports']) for x in A['global_shots']]
    # Retain original source text; narration may paraphrase only through
    # independently signed source-meaning review, not by treating text as audio.
    narration=dict(source_ids=list(U),source_units=list(U.values()),shots=shots,clock=A['clock'],required=['EXACT_AUTHORIZED_NARRATION_TEXT_AND_PCM','MEASURED_WORD_AND_SILENCE_INTERVALS','COMPLETE_INDEPENDENT_WORD_AND_SOURCE_MEANING_REVIEW'],status='HOLD_NO_ACTUAL_ALIGNMENT')
    need(set(u for x in shots for u in x['source_ids'])==set(U),'editorial shot coverage omits source unit')
    need([x['entity'] for x in transitions]==[x['entity'] for x in A['transitions']],'recurring identity transition roster changed')
    return SA.seal(dict(format=FORMAT,source_sha256=S['sha256'],reading_sha256=X.sha(R),assembly_sha256=A['assembly_sha256'],jobs_sha256=roster['roster_sha256'],clock=A['clock'],cuts=cuts,recurrences=transitions,narration=narration,production_blocking=True,status='NEEDS REVIEW'),'join_sha256')

def review_row(contract,review):
    """Only signed-ready scope: explicit discontinuity acknowledged, all
    unknowns stay unknown. Reviewer cannot clear native or audio gates here."""
    need(set(review)=={'cuts','recurrences'} and contract['production_blocking'],'exact editorial review shape')
    for key,rows in [('cuts',contract['cuts']),('recurrences',contract['recurrences'])]:
        q=review[key];need(type(q) is list and len(q)==len(rows),'missing or duplicate continuity review')
        for a,b in zip(q,rows):
            need(type(a) is dict and set(a)=={'scope','decision','observed'} and a['scope']==b,'review differs from exact source boundary')
            need(a['decision']=='ACKNOWLEDGE_EDITORIAL_DISCONTINUITY_KEEP_PHYSICAL_STATE_UNRESOLVED','review cannot invent/approve elapsed, transit, possession or condition')
            need(type(a['observed']) is str and 8<=len(a['observed'].strip())<=2000,'specific independent observation required')
    return dict(rule='TSJ-REVIEW',verdict='PASS',observed='Exact editorial discontinuities reviewed; physical state, transport, narration and release remain held',scope=contract,review=review)

def align_candidate(S,R,A,roster,contract,raw,hashes):
    need(compile(S,R,A,roster)==contract,'stale scene join contract')
    roles=('text','audio','words','scope','plan');need(set(raw)==set(hashes)==set(roles),'exact narration input roles required')
    aligned=AL.align(*(raw[k] for k in roles),hashes,240);scope=W.exact_json(raw['scope'],'narration source scope')
    need(scope['source_ids']==contract['narration']['source_ids'],'narration source inventory differs from independent source')
    shots=aligned['shots'];expected=contract['narration']['shots']
    need([x['id'] for x in shots]==[x['id'] for x in expected],'narration shot roster missing/duplicate/out of order')
    need(all(x['source_ids']==y['source_ids'] for x,y in zip(shots,expected)),'narration shot source scope differs')
    # Measured audio can change plan duration only through a distinct
    # independently approved retiming successor. Never move a cut silently.
    mismatch=[dict(shot=x['id'],expected=y['native_range'],measured=x['native_range']) for x,y in zip(shots,expected) if x['native_range']!=y['native_range']]
    count=aligned['samples_n'];clock=contract['clock']
    holds=['INDEPENDENT_WORD_TIME_AND_SOURCE_MEANING_WITNESS','LOCAL_PHYSICAL_AND_VISUAL_CONTINUITY_REVIEW']
    if count!=clock['native_samples'] or mismatch:holds.append('INDEPENDENT_SCENE_TIMING_RETARGET_REQUIRED_BEFORE_MOTION')
    if aligned['blocking']:holds.append('NARRATION_PACE_OR_TIMING_UNRESOLVED')
    return dict(format='typed-story-scene-narration-candidate-1',join_sha256=contract['join_sha256'],aligned=aligned,cut_mismatches=mismatch,expected_samples=clock['native_samples'],holds=holds,production_blocking=True,status='BLOCKED' if mismatch or count!=clock['native_samples'] or aligned['blocking'] else 'NEEDS REVIEW')
