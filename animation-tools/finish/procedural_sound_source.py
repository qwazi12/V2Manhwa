"""Exact source/native authority boundary for procedural effects (metadata only).
Never substitutes for independent listening or authorizes synthesis. Existing
source editorial ledger is independently rederived, not promoted from draft.
"""
from finish import sound_editorial as E
RULES='procedural-source-sound-1'
KINDS={'story-source','story-reading','plan-2','stage','motion','shot-plan','audio-intent','sound-plan','wind-source','wind-contract','wind-pin','wind-field','skeleton'}
EXTRA={'story-source','story-reading','plan-2','stage'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def preflight(snapshot):
    entries={i:r for i,r in snapshot.items() if r['kind'] in KINDS}
    for kind in KINDS-{'skeleton'}:
        need(sum(r['kind']==kind for r in entries.values())==1,'missing/ambiguous exact procedural source role '+kind)
    need(all(not r.get('draft') for r in entries.values()),'draft source evidence cannot authorize procedural sound')
    D=E.selected(entries)
    need(not D['object_events'],'source object material/acoustic event requires separate reviewed route')
    # Plain unspecified place does not imply ambience; no bed is added. All
    # source acoustic language, weather, materials and garment obligations
    # likewise cannot be interpreted as a silence decision or synthesized.
    bad=[x['id'] for x in D['environment'] if x['field']!='place_acoustics']
    need(not bad,'unresolved source acoustic/environment obligation: '+','.join(bad))
    cs={q['id']:q for q in D['cues']};links={i:[] for i in cs}
    for x in D['source_events']:
        need(not x.get('source_acoustic_holds'),'unresolved explicit source acoustic language')
        c=x['candidate_cues']
        if x['status']=='NO_INTRINSIC_CUE':
            need(not c,'no-intrinsic action cannot claim audible source cue')
            continue
        need(x['family']=='footsteps' and c,'unresolved/unsupported procedural source event '+x['id'])
        need(len(c)==len(set(c)) and all(i in cs for i in c),'duplicate or phantom source cue')
        for i in c:links[i].append(x['id'])
    for i,q in cs.items():
        need(q['kind'] in ('footstep','slide') and q['cause']['type']=='contact' and q['status']=='CANDIDATE_EXACT_CAUSE' and not q['reasons'] and len(links[i])==1,'unbound, shared, late, overlapping or unsupported procedural cue '+i)
    need(not D['unlinked_native_cues'],'unlinked native effects')
    return dict(format=RULES,source_ledger_sha256=E.W.sha(E.W.canon(D)),parents=D['parents'],cue_source_events=links,
        scope=D['scope'],samples_per_channel=D['samples_per_channel'],authority='SOURCE_CAUSE_PREFLIGHT_ONLY_NO_ACOUSTIC_OR_MEDIA_APPROVAL',production_eligible=False)

def verify_worker_report(snapshot,report):
    """Independent metadata replay before any existing report listening/master
    acceptance. A claimed preflight or older report cannot waive source data."""
    need(report.get('input_sha256')=={i:x['sha256'] for i,x in snapshot.items()},'report current source snapshot differs')
    proof=preflight(snapshot)
    need(report.get('source_cause_preflight')==proof,'missing/stale procedural source-cause proof')
    return proof
