"""Exact same-artifact canonical chapter documentary recurrence review.

Panel/source identities, source-plan state *candidates* and measured local
native endpoints are separate. Chapter source chronology is editorial only:
even independent signed documentary identity review cannot establish an
unshown physical state change, time interval, causal mechanism or transport.
"""
from pathlib import Path
from finish import production_cels as PC
from motion import worker as W
from plan import schema as X
from studio import signer as SG
from studio.reader_attestation import principal_identity
from studio.source_review_identity import apart
from manifest import Manifest
from world import source_recurrence_review as original_review
WORK='chapter-recurrence-documentary-work-1'
KIND='approved-chapter-global-state-admission'
GATE='chapter-source-recurrence-independent-documentary-review'
RULES=GATE+'-1'
need=PC.need
def pinshape(p,kind):
    need(type(p) is dict and set(p)=={'id','kind','version','fp','sha256'} and p['kind']==kind and PC.AD.ident(p['id']) and type(p['version']) is int and p['version']>=1 and PC.hx(p['fp']) and PC.hx(p['sha256']),'malformed exact chapter source proof pin')
    return p
def digest(d):return W.sha(W.canon(d))
def state_candidate(x,scene):
    # Compare known local candidates and measured endpoint labels in canonical
    # entity terms. A difference is a review obligation, not evidence of a
    # transfer or cause between the two separate metric worlds.
    v=x['state'];ids={i:r['canonical'] for i,r in scene['identities'].items()}
    def ref(y):
        if type(y) is str:return ids.get(y,y)
        if type(y) is list:return [ref(z) for z in y]
        if type(y) is dict:return {k:ref(z) for k,z in y.items()}
        return y
    o={k:v[k] for k in ('present','condition','conscious','posture','breathing','mode') if k in v}
    if 'owner' in v:o['owner']=ref(v['owner'])
    if 'attachment' in v:o['attachment']=dict(v['attachment'],actor=ref(v['attachment']['actor'])) if v['attachment'] is not None else None
    sem=v['semantic'];o['source_plan_candidate']={k:ref(z) if k in ('hands','held_by') else z for k,z in sem.items()}
    return o

def panel_evidence(scene,canonical,role):
    # The current independent CGSS/CILM gates already verified these exact
    # canonical panel crop/analysis and source-role descriptors on record.
    # Here enforce complete current endpoint scope, not new panel observation.
    occ=[v for v in scene['source_occurrences'] if v['canonical_id']==canonical]
    need(len(occ)==1,'unknown, duplicate or foreign canonical chapter source occurrence')
    occ=occ[0];prov=occ['local_provenance']
    need(prov['kind']=='source' and prov['unit'] in scene['source_units'] and type(prov['span']) is list and len(prov['span'])==2 and all(type(z) is int for z in prov['span']) and 0<=prov['span'][0]<prov['span'][1] and type(prov['quote']) is str and prov['quote'],'foreign exact chapter-local source occurrence quotation')
    groups=scene['source_panel_roles']
    need([q['panel'] for q in groups]==scene['source_panels'] and len({q['panel'] for q in groups})==len(groups),'missing/duplicate ordered current canonical panel roles')
    refs=[]
    wanted='character' if role=='actor' else role
    for p in groups:
        need(PC.hx(p['crop_sha256']) and PC.hx(p['analysis_sha256']) and set(p['source_units'])<=set(scene['source_units']),'foreign current chapter panel hash/source unit scope')
        hit=[r for r in p['roles'] if r['entity']==canonical]
        need(len(hit)<=1,'duplicate exact panel occurrence of canonical entity')
        for r in hit:
            need(r['kind']==wanted and r['panel']==p['panel'] and r['chapter']==p['chapter'] and r['crop_sha256']==p['crop_sha256'] and r['analysis_sha256']==p['analysis_sha256'] and r['source_units']==p['source_units'] and r['authority']=='CANONICAL_PANEL_METADATA_NOT_APPROVED_ART_OR_METRIC','foreign current exact canonical chapter documentary panel role')
            refs.append(dict(panel=p['panel'],crop_sha256=p['crop_sha256'],analysis_sha256=p['analysis_sha256'],role=r,source_units=p['source_units'],source_action_ids=p['source_action_ids'],effects=p['effects']))
    return dict(scene=scene['scene'],location=scene['canonical_location'],occurrence=occ,panel_evidence=refs,local_join=scene['join'],motion=scene['roles']['motion'],actor_tracks=scene['roles']['actor-tracks'],air_tracks=scene['roles']['air-tracks'],prop_proof=scene['roles']['prop-proof'],physical_gate_witnesses=scene['physical_gate_witnesses'],documentary_panel_occurrence_known=bool(refs),actual_panel_pixels_reviewed=False)

def work(d,cg,chapter_work):
    """Current chapter-local documentary work, no independent review standing."""
    need(d['format']==KIND+'-2' and d['origin']==cg['origin']==chapter_work['origin']=='canonical-chapter-panels' and d['join_sha256']==cg['scope_sha256'] and d['chapter_metric_work']==cg['source_work'] and d['source_panel_coverage_verified']==cg['source_panel_coverage_verified'] and d['source_event']==cg['source_event']==chapter_work['source_event'],'foreign exact canonical chapter global source/metric scope')
    for k in ('source','normalized','reading','chapter_record','series','chapter','request_sha256','schedule_sha256'):
        need(d[k]==cg[k]==chapter_work[k],'foreign exact chapter recurrence source cohort '+k)
    rows=d['scenes'];need([v['scene'] for v in rows]==[v['scene'] for v in cg['scenes']]==[v['scene'] for v in chapter_work['scenes']],'missing canonical chapter recurrence scene')
    for s,c,m in zip(rows,cg['scenes'],chapter_work['scenes']):
        need(s['source_panel_roles']==c['source_panel_roles']==m['source_panel_roles'] and s['source_occurrences']==c['source_occurrences'] and s['source_panels']==c['source_panels']==m['source_panels'],'foreign exact canonical chapter panel occurrence data')
        ids=s['identities'];occ={q['entity']:q['canonical_id'] for q in s['source_occurrences']};want={q['canonical']:i for i,q in ids.items()}
        need(len(want)==len(ids) and all(occ[i]==v['canonical'] for i,v in ids.items()),'foreign canonical chapter local endpoint identity roster')
        for ep in (s['opening'],s['closing']):
            need(set(ep['entities'])==set(ids) and set(ep['canonical_identities'])==set(want),'missing exact actual local chapter endpoint identity')
            for cid,x in ep['canonical_identities'].items():
                i=want[cid];need(x['local_entity']==i and x['identity']==ids[i] and x['role']==ids[i]['role'] and x['state']==ep['entities'][i],'foreign exact canonical/native chapter endpoint mapping')

    by={r['scene']:r for r in rows};order={r['scene']:i for i,r in enumerate(rows)}
    crosswalk=chapter_work.get('source_panel_crosswalk')
    if cg['source_panel_coverage_verified']:
        need(type(crosswalk) is dict and crosswalk['authority']=='CURRENT_CANONICAL_SOURCE_PANEL_READER_BEAT_SHOT_MAPPING_ONLY_NO_VISUAL_OR_NARRATION_APPROVAL','actual independent canonical chapter panel coverage missing')
    # Reconstruct every recurrence independently from source-local identity
    # roster, including a recurrence after intervening scenes. No omitted
    # entity may disappear from this review work.
    expected=[];last={};locs=[];old={}
    for r in rows:
        for i,v in r['opening']['canonical_identities'].items():
            if i in last:expected.append((i,last[i],r))
        for i in r['closing']['canonical_identities']:last[i]=r
        if r['canonical_location'] in old:locs.append((r['canonical_location'],old[r['canonical_location']],r))
        old[r['canonical_location']]=r
    actual=d['source_identity_transitions'];locations=d['recurring_location_transitions']
    need(len(expected)==len(actual) and len(locs)==len(locations),'missing exact chapter recurrence/documentary environment review unit')
    need([v['source_cut'] for v in d['editorial_cuts']]==cg['cuts'],'foreign canonical chapter cut work scope')
    out=[]
    for (cid,a,b),q in zip(expected,actual):
        x=a['closing']['canonical_identities'][cid];y=b['opening']['canonical_identities'][cid]
        need(q['canonical_entity']==cid and q['role']==x['role']==y['role'] and q['from_scene']==a['scene'] and q['to_scene']==b['scene'] and q['before']==x and q['after']==y and q['intervening_source_scenes']==[s['scene'] for s in rows[order[a['scene']]+1:order[b['scene']]]] and q['local_join_pins']==[a['join'],b['join']],'foreign exact canonical chapter recurrence boundary')
        need(x['identity']==y['identity'] and q['physical_elapsed'] is None and q['physical_transfer'] is None and q['source_causal_state_change'] is None,'invented cross-chapter recurrence physical/time/cause scope')
        oldstate,newstate=state_candidate(x,a),state_candidate(y,b)
        delta={k:dict(before=oldstate.get(k),after=newstate.get(k)) for k in set(oldstate)|set(newstate) if oldstate.get(k)!=newstate.get(k)}
        left,right=panel_evidence(a,cid,x['role']),panel_evidence(b,cid,y['role'])
        cuts=[v for v in cg['cuts'] if order[a['scene']]<=order[v['from_scene']]<order[b['scene']]]
        need(all(c['diegetic_elapsed'] is None and c['transport'] is None for c in cuts),'chapter documentary scope cannot assert unmeasured cross-cut time/transport')
        out.append(dict(role='entity',canonical=cid,recurrence=q,previous=left,current=right,local_boundary_state_candidates=dict(before=oldstate,after=newstate,delta=delta,authority='LOCAL_SOURCE_PLAN_AND_NUMERIC_ENDPOINT_LABELS_NOT_GLOBAL_PHYSICAL_OBSERVATION'),crossed_source_cuts=cuts,documentary_identity_evidence_complete=left['documentary_panel_occurrence_known'] and right['documentary_panel_occurrence_known'],documentary_hold_reasons=[] if left['documentary_panel_occurrence_known'] and right['documentary_panel_occurrence_known'] else ['MISSING_EXACT_VISIBLE_CANONICAL_PANEL_ROLE_EVIDENCE'],actual_documentary_review_verified=False,source_explicit_elapsed=None,source_causal_state_change=None,actual_physical_state_transfer_verified=False,actual_transport=None,actual_diegetic_elapsed=None,required=['EXACT_INDEPENDENT_CHAPTER_DOCUMENTARY_IDENTITY_AND_PANEL_OCCURRENCE_REVIEW','EXACT_CURRENT_SOURCE_ELAPSED_CAUSAL_AND_STATE_TRANSITION_EVIDENCE','INDEPENDENT_ACTUAL_PHYSICAL_ACTION_STATE_FORCE_AND_TRANSPORT_IF_OWED']))
    for (cid,a,b),q in zip(locs,locations):
        need(q['canonical_location']==cid and q['from_scene']==a['scene'] and q['to_scene']==b['scene'] and q['world_before']==a['closing']['world_object_state'] and q['world_after']==b['opening']['world_object_state'] and q['air_before']==a['closing']['air_state'] and q['air_after']==b['opening']['air_state'] and q['physical_elapsed'] is None and q['environment_transfer'] is None,'foreign exact chapter recurring location endpoint')
        left,right=panel_evidence(a,cid,'location'),panel_evidence(b,cid,'location');cuts=[v for v in cg['cuts'] if order[a['scene']]<=order[v['from_scene']]<order[b['scene']]]
        need(all(c['diegetic_elapsed'] is None and c['transport'] is None for c in cuts),'foreign chapter environment physical/elapsed claim')
        out.append(dict(role='location',canonical=cid,recurrence=q,previous=left,current=right,crossed_source_cuts=cuts,documentary_identity_evidence_complete=left['documentary_panel_occurrence_known'] and right['documentary_panel_occurrence_known'],documentary_hold_reasons=[] if left['documentary_panel_occurrence_known'] and right['documentary_panel_occurrence_known'] else ['MISSING_EXACT_VISIBLE_CANONICAL_PANEL_ROLE_EVIDENCE'],actual_documentary_review_verified=False,source_explicit_elapsed=None,source_causal_state_change=None,actual_physical_state_transfer_verified=False,actual_transport=None,actual_diegetic_elapsed=None,required=['EXACT_INDEPENDENT_CHAPTER_DOCUMENTARY_LOCATION_AND_PANEL_OCCURRENCE_REVIEW','EXACT_CURRENT_SOURCE_ENVIRONMENT_ELAPSED_CAUSAL_AND_STATE_EVIDENCE','INDEPENDENT_ACTUAL_WEATHER_LIGHT_MATERIAL_WORLD_STATE_CONTINUITY_IF_OWED']))
    return dict(format=WORK,origin='canonical-chapter-panels',source_work=d['source_work'],chapter_metric_work=d['chapter_metric_work'],source=d['source'],normalized=d['normalized'],reading=d['reading'],chapter_record=d['chapter_record'],source_event=d['source_event'],series=d['series'],chapter=d['chapter'],join_sha256=d['join_sha256'],schedule_sha256=d['schedule_sha256'],chapter_panel_crosswalk_sha256=digest(crosswalk) if crosswalk is not None else None,source_panel_coverage_verified=cg['source_panel_coverage_verified'],local_review_debts=[dict(scene=r['scene'],debt=q) for r in rows for q in r['local_review_debts']],rows=out,review_contract=dict(required=bool(out),gate=GATE,rule_version=RULES,role='independently enrolled reviewer distinct from source owner principal/key',exact_same_artifact=True,response_decision='INDEPENDENT_CHAPTER_CANONICAL_DOCUMENTARY_IDENTITY_ONLY_NO_STATE_TIME_OR_TRANSFER',authorized_effect='DOCUMENTARY_SCOPE_ONLY_NO_PHYSICAL_OR_TIME_OR_SOURCE_STATE_CLEARANCE'),current_independent_documentary_review_verified=False,actual_physical_state_transfer_verified=False,actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,production_release=False)

def validate_decisions(w,review):
    """Pure unsigned panel identity response shape, no physical approval."""
    need(w['rows'] and all(r['documentary_identity_evidence_complete'] for r in w['rows']),'missing exact documentary panel identity occurrence evidence')
    need(type(review) is dict and set(review)=={'rows','observed'} and type(review['rows']) is list and len(review['rows'])==len(w['rows']),'complete exact independent chapter documentary review scope required')
    for a,b in zip(w['rows'],review['rows']):
        need(type(b) is dict and set(b)=={'scope','decision','observed'} and b['scope']==a and b['decision']=='INDEPENDENT_CHAPTER_CANONICAL_DOCUMENTARY_IDENTITY_ONLY_NO_STATE_TIME_OR_TRANSFER','foreign/unsupported chapter recurrence documentary decision')
        original_review.statement(b['observed'])
    original_review.statement(review['observed'])
    return dict(documentary_scope_only=True,actual_physical_state_transfer_verified=False,actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,production_release=False)
def review_witness(admission,p,cg,chapter_work,review):
    pinshape(p,KIND);need(p['sha256']==W.sha(W.canon(admission)+b'\n') and admission['production_release'] is False,'stale exact immutable chapter state artifact')
    w=work(admission,cg,chapter_work);need(admission['chapter_recurrence_work']==w,'stale chapter recurrence documentary work')
    need(w['source_panel_coverage_verified'] is True and w['chapter_panel_crosswalk_sha256'] and not w['local_review_debts'] and all(r['physical_gate_witnesses'] is not None for r in admission['scenes']),'actual current independent canonical source and local physical proof remains held')
    validate_decisions(w,review)
    return dict(rule='CHAPTER-RECURRENCE-DOCUMENTARY-WITNESS',verdict='PASS',observed='Independent canonical chapter panel identity and occurrence documentary review only; actual causal state change, elapsed and transfer remain unverified.',witness=dict(format=RULES,admission=p,source_event=w['source_event'],source=w['source'],normalized=w['normalized'],reading=w['reading'],chapter_record=w['chapter_record'],work_sha256=digest(w),chapter_panel_crosswalk_sha256=w['chapter_panel_crosswalk_sha256'],review=review,actual_physical_state_transfer_verified=False,actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,production_release=False))

def independent(m,i,admission,p,cg,chapter_work):
    v=m.verdict(i,GATE,RULES);PC.wait(v is not None and v['verdict']=='PASS' and len(v['evidence'])==1,'actual independent chapter documentary identity review unavailable')
    e=v['evidence'][0];need(e==review_witness(admission,p,cg,chapter_work,e['witness']['review']),'foreign/stale exact independent chapter documentary review')
    owner=m.d['source'];need(Path(m.trust).resolve()==Path(SG.PINNED).resolve() and type(v.get('by')) is str and type(owner.get('by')) is str and principal_identity(v['by']) and principal_identity(owner['by']) and principal_identity(v['by'])!=principal_identity(owner['by']),'independent enrolled chapter documentary reviewer cannot alias source owner')
    apart(v.get('key_id'),owner.get('key_id'))
    args=dict(action='verdict',i=i,gate=GATE,rule_version=RULES,finding='',decision='PASS',evidence=v['evidence'])
    need(not m._signed(v,'reviewer',**args),'invalid or stale exact chapter documentary signature')
    facts=m._facts(who=v['by'],key=v['key_id'],event=v['event'],time=v['time'],**args)
    need(SG.verify(facts,v['sig'],m.trust,'reviewer')=='reviewer','actual distinct enrolled chapter documentary reviewer required')
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d and live.source_ok(),'current exact chapter source/reviewer changed')
    return {k:v[k] for k in ('event','by','key_id')}|{'evidence_sha256':digest(e),'actual_physical_state_transfer_verified':False,'actual_global_transport_verified':False,'actual_diegetic_elapsed_verified':False}
