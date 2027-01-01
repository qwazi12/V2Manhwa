"""Same-artifact independently signed exact source recurrence witness.

The immutable SGSA admission is made first from current independently checked
local scene state. A later reviewer signs THIS exact version, original source
and state endpoint scope. No generic resolution, no new raw root (which would
invalidate source authorization), and no inferred cross-cut physical travel.
"""
from pathlib import Path
from finish import production_cels as PC
from motion import worker as W
from plan import story_scene_assembly as SA
from studio import signer as SG
from studio.reader_attestation import principal_identity
from studio.source_review_identity import apart
from manifest import Manifest
KIND='approved-scene-global-state-admission'
GATE='global-source-recurrence-independent-review'
RULES=GATE+'-1'
WORKER='world/source_recurrence_review.py'
WORK='source-recurrence-review-work-1'
need=PC.need
def digest(d):return W.sha(W.canon(d))
# Deliberately narrow; "a while", "an hour or so", "before", two
# possible anchors, ranges and approximate elapsed are not exact evidence.
from plan.source_elapsed import duration,valid as elapsed_valid
from plan import source_causal_order as CL

def source_work(d,S,R):
    need(d['source']['kind']=='story-source' and d['reading']['kind']=='story-reading' and d['source']['sha256']==W.sha(W.canon(S,ascii=False)+b'\n') and d['reading']['sha256']==W.sha(W.canon(R,ascii=False)+b'\n'),'foreign original source/reader in recurrence work')
    asm=SA.compile(S,R);need(asm['assembly_sha256']==d['assembly_sha256'] and d['source_cross_scene_event_order']==asm['cross_scene_source_relations'],'foreign canonical source order in recurrence work')
    U={v['id']:v for v in S['units']};E={v['id']:v for v in R['events']};rows=d['scenes'];lookup={r['scene']:r for r in rows}
    need([r['scene'] for r in rows]==[r['id'] for r in asm['scenes']],'missing canonical recurrence scene')
    order={r['scene']:i for i,r in enumerate(rows)}
    expected=asm['transitions'];actual=d['source_identity_transitions'];need(len(expected)==len(actual),'missing canonical recurring identity transition')
    work=[]
    for x,y in zip(expected,actual):
        need(all(x[k]==y[k] for k in ('entity','role','from_scene','to_scene','from_location','to_location')) and x['state_changes']==y['source_state_changes'],'foreign exact canonical recurring source transition')
        a,b=lookup[x['from_scene']],lookup[x['to_scene']];who=x['entity'];need(y['before']==a['closing']['entities'][who] and y['after']==b['opening']['entities'][who],'foreign local endpoint in recurrence work')
        first,last=a['source_events'][-1],b['source_events'][0];adjacent=order[b['scene']]==order[a['scene']]+1
        relations=[r for r in asm['cross_scene_source_relations'] if r['kind']=='explicit-source-order' and r['from_event']==first and r['to_event']==last]
        elapsed=None
        if adjacent and len(relations)==1:
            q=relations[0]['source'];u=U[q['unit']];span=q['span'];expected_seconds=duration(q['quote'])
            if expected_seconds is not None and elapsed_valid(q,{i:v['text'] for i,v in U.items()},R['events'],R['relations']) and q['unit']==E[last]['unit']==b['source_units'][0] and type(span) is list and len(span)==2 and all(type(i) is int for i in span) and 0<=span[0]<span[1]<=len(u['text']) and u['text'][slice(*span)]==q['quote']:
                elapsed=dict(unit=q['unit'],span=span,quote=q['quote'],source_order=relations[0],from_event=first,to_event=last,seconds=expected_seconds,authority='EXACT_ORIGINAL_SOURCE_EVENT_TO_EVENT_ELAPSED_NOT_MEASURED_CUT_TRAVEL')
        independent_change={k:dict(previous=y['before'].get(k),current=y['after'].get(k)) for k in set(y['before'])|set(y['after']) if k not in ('role','semantic','source_state_digest') and y['before'].get(k)!=y['after'].get(k)}
        need(independent_change==y['observed_local_boundary_changes'],'foreign source recurrence actual endpoint state delta')
        changed=bool(y['source_state_changes'] or independent_change)
        issues=[]
        if elapsed is None:issues.append('EXACT_EXPLICIT_ADJACENT_SOURCE_EVENT_ELAPSED_EVIDENCE_MISSING_OR_AMBIGUOUS')
        if changed:issues.append('INDEPENDENT_CAUSAL_PHYSICAL_STATE_CHANGE_EVIDENCE_REQUIRED')
        if not y['before']['present'] or not y['after']['present']:issues.append('INDEPENDENT_SOURCE_EXISTENCE_TRANSITION_EVIDENCE_REQUIRED')
        if x['role']=='people':need(a['rigs'][who]==b['rigs'][who],'recurring actor rig identity changed')
        else:need(a['prop_intrinsics'][who]==b['prop_intrinsics'][who],'recurring prop intrinsic identity changed')
        # A stable known identity can be reintroduced by an explicitly timed
        # hard cut; this never measures unshown transport or elapsed physical
        # time between the last rendered and first rendered poses.
        work.append(dict(role='entity',transition=y,local_joins=[a['join'],b['join']],local_motion=[a['roles']['motion'],b['roles']['motion']],intrinsic_identity=a['rigs'][who] if x['role']=='people' else a['prop_intrinsics'][who],source_elapsed=elapsed,source_state_change_cause=None,actual_boundary_elapsed=None,actual_transport=None,coverage='SOURCE_EDITORIAL_IDENTITY_ONLY',hold_reasons=issues))
    action={q['event']:q for q in asm['global_actions'] if q['role']=='told'}
    for q in asm['cross_scene_source_relations']:
        if q['kind']!='explicit-source-causal-order':continue
        src=q['source'];need(CL.valid(src,{i:v['text'] for i,v in U.items()},R['events'],R['relations']),'foreign canonical explicit source event causal relation')
        l,r=action[q['from_event']],action[q['to_event']];a,b=lookup[l['scene']],lookup[r['scene']]
        need(l['event'] in a['source_events'] and r['event'] in b['source_events'] and order[b['scene']]==order[a['scene']]+1,'foreign source causal event scene endpoints')
        work.append(dict(role='causal-event',source_relation=q,local_joins=[a['join'],b['join']],local_motion=[a['roles']['motion'],b['roles']['motion']],source_actions=[l,r],local_boundary_states=[a['closing'],b['opening']],source_state_change_cause=None,actual_physical_cause_verified=False,actual_boundary_elapsed=None,actual_transport=None,coverage='EXPLICIT_ORIGINAL_SOURCE_EVENT_CAUSE_ONLY',hold_reasons=['INDEPENDENT_CROSS_SCENE_CAUSAL_ACTION_FORCE_AND_STATE_PROOF_REQUIRED']))
    locs=d['recurring_location_transitions'];prior={};expected_locs=[]
    for r in rows:
        if r['location'] in prior:
            old=prior[r['location']];expected_locs.append((r['location'],old,r))
        prior[r['location']]=r
    need(len(locs)==len(expected_locs),'missing recurring environment scope')
    for x,(l,a,b) in zip(locs,expected_locs):
        need((x['location'],x['from_scene'],x['to_scene'])==(l,a['scene'],b['scene']) and x['previous_world_state']==a['closing']['world_object_state'] and x['current_world_state']==b['opening']['world_object_state'] and x['previous_air']==a['closing']['air_state'] and x['current_air']==b['opening']['air_state'],'foreign recurring environment local endpoints')
        work.append(dict(role='location',transition=x,local_joins=[a['join'],b['join']],local_motion=[a['roles']['motion'],b['roles']['motion']],source_elapsed=None,source_state_change_cause=None,actual_boundary_elapsed=None,actual_transport=None,coverage='SOURCE_EDITORIAL_LOCATION_ONLY',hold_reasons=['INDEPENDENT_RECURRING_LOCATION_PHYSICAL_ENVIRONMENT_STATE_TIME_AND_CAUSAL_REVIEW_REQUIRED']))
    return dict(format=WORK,source=d['source'],reading=d['reading'],source_event=d['source_event'],assembly_sha256=d['assembly_sha256'],rows=work,local_debts=[dict(scene=r['scene'],debt=q) for r in rows for q in r['local_review_debts']],actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,production_release=False)

def statement(s):
    need(type(s) is str and bool(s.strip()) and len(s)<=4000,'exact independent observed recurrence source statement required')
def review_witness(admission,pin,source,reading,review):
    """Build expected evidence; not a signed review or production approval."""
    need(type(pin) is dict and set(pin)=={'id','kind','version','fp','sha256'} and type(pin['version']) is int and pin['version']>=1 and PC.AD.ident(pin['id']) and PC.hx(pin['fp']) and pin['kind']==KIND and pin['sha256']==W.sha(W.canon(admission)+b'\n') and admission['production_release'] is False,'foreign exact current state admission artifact')
    work=source_work(admission,source,reading);need(admission['transition_work']==work,'stale source recurrence work')
    need(work['rows'] and not work['local_debts'] and all(r['physical_gate_witnesses'] is not None for r in admission['scenes']),'missing actual local independent physical evidence')
    validate_decisions(work,review)
    return dict(rule='SOURCE-RECURRENCE-WITNESS',verdict='PASS',observed='Independent source-declared event elapsed and exact stable source identity at an explicit hard cut only; no physical transport or elapsed verified.',witness=dict(format=RULES,admission=pin,source_event=work['source_event'],source=work['source'],reading=work['reading'],work_sha256=digest(work),review=review,actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,production_release=False))

def validate_decisions(work,review):
    # Pure unsigned source decision shape only, not a signed witness.
    need(work['rows'] and not any(r['hold_reasons'] for r in work['rows']),'unresolved recurring source time/state cause')
    need(type(review) is dict and set(review)=={'rows','observed'} and type(review['rows']) is list and len(review['rows'])==len(work['rows']),'complete exact independent recurring source evidence')
    for want,got in zip(work['rows'],review['rows']):
        need(type(got) is dict and set(got)=={'scope','decision','observed'} and got['scope']==want and got['decision']=='INDEPENDENT_SOURCE_ELAPSED_HARD_CUT_IDENTITY_ONLY','foreign/unsupported recurrence state, inferred travel or missing exact source decision')
        statement(got['observed'])
    statement(review['observed'])
    return dict(source_semantic_scope_only=True,actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,production_release=False)

def independent(m,i,admission,pin,source,reading):
    """Exact same immutable artifact, distinct enrolled current reviewer.
    Read an already present signature only; no signing or source changes."""
    v=m.verdict(i,GATE,RULES);PC.wait(v is not None and v['verdict']=='PASS' and len(v['evidence'])==1,'actual independent current recurring source review missing')
    e=v['evidence'][0];expected=review_witness(admission,pin,source,reading,e['witness']['review'])
    need(e==expected,'foreign exact signed recurring source evidence')
    need(Path(m.trust).resolve()==Path(SG.PINNED).resolve(),'actual source reviewer requires pinned enrolled trust')
    owner=m.d['source'];need(type(v.get('by')) is str and type(owner.get('by')) is str and principal_identity(v.get('by')) and principal_identity(owner.get('by')) and principal_identity(v['by'])!=principal_identity(owner['by']),'source owner principal alias is not independent recurrence reviewer')
    apart(v.get('key_id'),owner.get('key_id'))
    args=dict(action='verdict',i=i,gate=GATE,rule_version=RULES,finding='',decision='PASS',evidence=v['evidence'])
    need(not m._signed(v,'reviewer',**args),'invalid/stale independent recurring source signature')
    facts=m._facts(who=v['by'],key=v['key_id'],event=v['event'],time=v['time'],**args)
    need(SG.verify(facts,v['sig'],m.trust,'reviewer')=='reviewer','exact independently enrolled source reviewer required')
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d and live.source_ok(),'current source/reviewer scope changed')
    return {k:v[k] for k in ('event','by','key_id')}|{'evidence_sha256':digest(expected)}
