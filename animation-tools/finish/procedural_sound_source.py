"""Exact source/native authority boundary for procedural effects (metadata only).
Never substitutes for independent listening or authorizes synthesis. Existing
source editorial ledger is independently rederived, not promoted from draft.
"""
from finish import sound_editorial as E
RULES='procedural-source-sound-3'
KINDS={'story-source','story-reading','plan-2','stage','motion','shot-plan','audio-intent','sound-plan','wind-source','wind-contract','wind-pin','wind-field','skeleton'}
EXTRA={'story-source','story-reading','plan-2','stage'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def attach_runtime_ancestry(snapshot,artifacts):
    """Carry only the selected intermediate pins, never extra worker inputs.

    The coordinator and registered report gates first replay LA.current_scope,
    including the signed runtime and metric reviews. Reconstruct the links
    independently from each current artifact tree, never from the report.
    """
    from motion import scene_runtime as RT
    roots=[i for i,a in snapshot.items() if a['kind']==RT.PLAN]
    if not roots:return snapshot
    root,=roots
    need('runtime_ancestry' not in snapshot[root],'unexpected supplied runtime ancestry')
    def current(i):
        a=artifacts.get(i)
        need(a and a['id']==i and a['draft'] is False,'missing, foreign or draft runtime ancestor')
        return a
    def parents(i):
        a=current(i)
        refs=a['parents']
        need(len({p['id'] for p in refs})==len(refs),'duplicate runtime parent')
        need(all(current(p['id'])['kind']=='code' for p in a.get('guard_parents',[])),
             'guard cannot supply typed runtime ancestry')
        result=[]
        for ref in refs:
            E.W.parent_ref(ref,i)
            parent=current(ref['id'])
            need(all(parent[k]==ref[k] for k in ('version','fp','sha256')),'stale runtime parent')
            if parent['kind']!='code':result.append(ref)
        kinds=[artifacts[p['id']]['kind'] for p in result]
        mode=a['kind']
        valid=(RT.roles(mode,kinds) if mode in (RT.PLAN,RT.REVIEW)
               else RT.L.roles(mode,kinds) if mode in (RT.L.RETURN,RT.L.REVIEW)
               else mode==RT.M.KIND and RT.M.roles(kinds))
        need(valid,'wrong typed runtime source roles')
        return result
    need(RT.PC.pin(current(root))==E.REC.pin(root,snapshot)
         and current(root)['parents']==snapshot[root]['parents'],'different selected runtime plan')
    links={}
    previous=root
    for kind in (RT.REVIEW,RT.L.RETURN,RT.L.REVIEW,RT.M.KIND):
        ref,=[p for p in parents(previous) if artifacts[p['id']]['kind']==kind]
        i=ref['id']
        need(i not in snapshot and i not in links,'runtime ancestor cannot be a direct worker input')
        if previous!=root:links[previous]['parents']=[dict(ref)]
        links[i]=dict(kind=kind,version=ref['version'],fingerprint=ref['fp'],sha256=ref['sha256'])
        previous=i
    refs=[p for p in parents(previous) if artifacts[p['id']]['kind'] in ('story-source','story-reading')]
    need(all(p['id'] in snapshot and E.W.ref_matches(p,p['id'],snapshot) and
             snapshot[p['id']]['kind']==artifacts[p['id']]['kind'] for p in refs),
         'runtime metric work uses a different normalized story or reading')
    links[previous]['parents']=[dict(p) for p in refs]
    return {**snapshot,root:dict(snapshot[root],runtime_ancestry=links)}

def require_focused_contact(q,source_events):
    # Existing procedural profile applies no independently measured spatial
    # perspective. A different actor's contact cannot use it by default.
    ctx=q.get('source_spatial_context')
    need(ctx and ctx['actor']==q['actor'] and ctx['contact']==q['cause']['id'] and ctx['native_i']==q['native_i'] and ctx['sample']==q['samples'][0] and ctx['source_event_ids']==source_events and len(source_events)==1 and ctx['status']=='SOURCE_AND_PLANNED_SHOT_CONTEXT_ONLY' and not ctx['reasons'],'missing exact procedural contact source localization')
    cuts=ctx['shot_intersections']
    need(cuts and all(x['planned_role']=='FOCUS' for x in cuts),'background/off-camera acoustic perspective is not supported by the generic procedural profile')
    need(len(cuts)==1,'cross-shot tail needs exact independent acoustic bridge; no automatic procedural gain/reset')

def preflight(snapshot):
    from finish import local_audio_scope as LA
    from motion import scene_runtime as RT
    local_kinds=[r['kind'] for r in snapshot.values() if r['kind'] in LA.KINDS];need(len(local_kinds)<=1,'ambiguous local source audio intent');local=bool(local_kinds);kinds=KINDS-{'audio-intent'}|{local_kinds[0],LA.runtime_kind(local_kinds[0])} if local else KINDS
    need(not local or not any(r['kind']=='audio-intent' for r in snapshot.values()),'local effects-only scope cannot alias original intent')
    entries={i:r for i,r in snapshot.items() if r['kind'] in kinds}
    if LA.KIND in local_kinds:
        runtime=[a for a in entries.values() if a['kind']==RT.PLAN]
        need(len(runtime)==1 and 'runtime_ancestry' in runtime[0],'registered typed runtime ancestry required')
    for kind in kinds-{'skeleton'}:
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
        require_focused_contact(q,links[i])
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
