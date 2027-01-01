"""Source-pinned acoustic disposition work for existing editorial task IDs.

Metadata only. Timing windows are constraints, not acoustic timestamps.
A reviewer can approve a narrowly supported *editorial metadata proposal*;
no actual sound, source asset, acoustic observation or release is authorized.
"""
from finish import sound_editorial as E,reviewed_sound as RS,sound_master as SM
from world import record_worker as REC
from studio.manifest import Manifest
from fractions import Fraction
RULES='novel-acoustic-work-2'
OWNER='novel-acoustic-intent';REVIEW='novel-acoustic-review'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def digest(x):return E.W.sha(E.W.canon(x))
def gate_name(prefix,task_id):
    # Multiple events must not overwrite one another's latest gate verdict.
    return prefix+':'+digest(task_id)
def unique(rows,key):
    d={q[key]:q for q in rows};need(len(d)==len(rows),'duplicate source acoustic identity');return d

def wind_candidate(ed,sp,e):
    """Only whole exact existing engine bed, not cutting a persistent bed at
    the source event or inventing acoustic onset. Independent reviewer may
    select stylized sound design, never actual acoustic measurement."""
    links=[q for q in ed['wind_timing']['source_links'] if q['source_event']==e['id']]
    if len(links)!=1:return None
    w=links[0]
    if w['status']!='HOLD_EXACT_MODEL_TRANSITION_NOT_ACOUSTIC' or len(w['cue_links'])!=1:return None
    hit=w['cue_links'][0];i=hit['cue'];qs=[q for q in ed['cues'] if q['id']==i];native=[q for q in sp['cues'] if q['id']==i]
    if len(qs)!=1 or len(native)!=1:return None
    q=qs[0];n=native[0];scope=hit['scope']
    beds=[b for b in ed['wind_timing'].get('bed_coverage',[]) if b['cue']==i]
    if len(beds)!=1:return None
    bed=beds[0];parts=bed['fragments']
    if not bed['fully_source_bound'] or bed['samples']!=q['samples'] or len(parts)!=1 or parts[0]['samples']!=q['samples'] or parts[0]['source_event_ids']!=[e['id']] or parts[0]['status']!='EXACT_MODEL_SOURCE_FRAGMENT_NOT_ACOUSTIC':return None
    others=[x for x in ed['wind_timing']['source_links'] if any(h['cue']==i for h in x['cue_links'])]
    # A wider persistent bed with merely an overlapping gust is not a source
    # scoped cue. No overlapping speech or new mask/envelope here.
    if len(others)!=1 or q['samples']!=scope['candidate_sample_window'] or scope['voice_intersections'] or q['voice_overlap'] or q['source_requirement']!=n['source'] or q['cause']!=n['cause'] or q['native_i']!=n['i'] or n['kind']!='wind' or n['cause']['type']!='wind' or not n.get('bed_i') or e.get('source_acoustic_holds'):return None
    tick=Fraction(ed['samples_per_channel'],ed['scope'][1])
    native_samples=[tick*k for k in n['bed_i']]
    field_samples=[tick*k for k in w['field_scope']]
    if any(x.denominator!=1 for x in native_samples+field_samples) or native_samples!=q['samples'] or not field_samples[0]<=native_samples[0]<native_samples[1]<=field_samples[1]:return None
    if any(r!='continuous wind field is not measured audible acoustic placement' for r in q['reasons']):return None
    pr,why=E.SW.profile(n)
    if not pr or why:return None
    return dict(treatment='REVIEW_STYLIZED_EXISTING_WIND_BED_METADATA_ONLY',source_event=e['id'],emitter=dict(entity='world',kind='world_field',spatial_location=None),field_event=w['field_event'],field_native_scope=w['field_scope'],native_cue=i,native_cue_sha256=digest(n),samples=q['samples'],sample_rate=ed['sample_rate'],engine_version=E.SW.VERSION,profile=list(pr),asset_offset_samples=0,
      screen_relation='WORLD_FIELD_VISIBILITY_UNMEASURED',audio_role='DIEGETIC_STYLIZED_ENVIRONMENT_PROPOSAL',mix_intent='SEPARATE_EFFECT_STEM_NO_NARRATOR_CHANGE_NO_AUTO_DUCK',acoustic_onset_verified=False)

def derive(ed,sp,plan,shots,*,existing_tasks=None):
    """Pure enrichment of exact rederived editorial ledger. Caller is trusted
    to supply current selected inputs; the live route below always rederives."""
    need(ed['format']==E.FORMAT and ed['version']==E.RULES and sp['format']=='sound-plan-2','wrong current editorial/native plan')
    cs=unique(ed['cues'],'id');source=unique(ed['source_events'],'id')
    by_task={x['id']:x for x in RS.obligations(ed,{},[dict(cue=c['id'],asset=None,status='HOLD_NO_EXACT_LOCAL_BINDING',reasons=['actual source asset not bound']) for c in cs.values()])}
    if existing_tasks is not None:
        actual=unique(existing_tasks,'id');need(set(by_task)<=set(actual),'existing exact review task roster incomplete')
        by_task=actual
    controlled=unique(ed['controlled_placements'],'id')
    reader_events=unique(plan['reader']['events'],'id');source_shots=unique(plan['shots'],'id');native_shots=unique(shots['shots'],'id')
    need(set(source_shots)==set(native_shots),'source/native shot cuts differ')
    result=[]
    def add(domain,x,context,candidates,window,linked=()):
        ident=domain+':'+x['id'];task=by_task[ident];ids=list(dict.fromkeys(candidates));need(all(i in cs for i in ids),'unknown native acoustic cue')
        native=[dict(cue=i,cause=cs[i]['cause'],actor=cs[i].get('actor'),material=cs[i].get('material'),samples=cs[i]['samples'],protected_voice_slots=cs[i]['voice_overlap'],status=cs[i]['status']) for i in ids]
        linked=list(dict.fromkeys(linked));related=[source[i] for i in linked if i in source];require=window if window is not None else None
        # Planned camera intent only; actor focus/off_camera never proves
        # acoustic source visibility or listener position, especially a prop.
        vis=[]
        for sid,s in native_shots.items():
            if not any(max(r['native_window'][0],s['i'][0])<min(r['native_window'][1],s['i'][1]) for r in related):continue
            p=source_shots[sid];vis.append(dict(shot=sid,native_scope=s['i'],planned_focus=p.get('focus'),planned_off_camera=[z['who'] for z in p.get('off_camera',[])],actual_sound_source_visibility=None))
        q=dict(id=ident,existing_scope_sha256=task['scope_sha256'],source_record_sha256=digest(x),context=context,source_event_ids=list(linked),related_action_sample_window=require,related_source_actions=[dict(event=r['id'],actor=r['actor'],target=r.get('target'),source_speech_words=reader_events[r['id']].get('words'),native_window=r['native_window'],sample_window=r['sample_window'],protected_voice=E.SWORLD.protect_candidate_window(r['sample_window'],ed['voice_slots'],ed['samples_per_channel'])) for r in related],native_object_event_sample=x.get('sample') if domain=='object' else None,source_anchor=x.get('source'),source_spans=x.get('source_spans',[]),source_offscreen_context=[r for r in plan['reader'].get('relations',[]) if r.get('type')=='offscreen' and r.get('unit') in ({a['source']['unit'] for a in related}|({x['source_unit']} if 'source_unit' in x else set()))],native_candidate_cues=native,planned_camera_context=vis,
               exact_acoustic_onset_sample=None,exact_acoustic_end_sample=None,audible_emitter=None,screen_relation='UNKNOWN_NOT_MEASURED',audio_role='SOURCE_SPEECH_REVIEW_NARRATED_OR_SEPARATELY_SUPPLIED_DIEGETIC_ONLY' if x.get('family')=='voice' else 'DIEGETIC_SOUND_OR_SOURCE_LANGUAGE_UNRESOLVED',mix_intent='NO_MIX_NO_NARRATOR_CHANGE_NO_AUTOMATIC_SILENCE',local_library='HOLD_NO_INDEPENDENT_EXACT_ACOUSTIC_ASSET_ASSIGNMENT',provider='HOLD_NO_AUTHORITY',procedural=None,allowed_metadata_dispositions=[],status='HOLD_UNRESOLVED_SOURCE_ACOUSTICS')
        # Existing controlled load semantics are reused; no second approval
        # invents a sound or declares the physical space quiet.
        if any(z.startswith('NO_ADDED_IMPACT_CONTROLLED_') for z in task['allowed']):
            p=controlled[x['controlled_placement']];q.update(status='EXACT_CONTROLLED_NO_IMPULSE_MODEL_METADATA_REVIEW',controlled_load=dict(id=p['id'],actor=p['actor'],prop=p['prop'],contact_sample=p['contact_sample'],unload_samples=p['unload_samples'],support=p['support'],support_material=p['support_material'],object_material=p['object_material']),allowed_metadata_dispositions=task['allowed'],audio_role='NO_ADDED_IMPACT_PROPOSAL_NOT_SILENCE')
        elif domain=='source' and x['family']=='wind' and existing_tasks is None:
            candidate=wind_candidate(ed,sp,x)
            if candidate:q.update(procedural=candidate,allowed_metadata_dispositions=[candidate['treatment']],status='EXACT_EXISTING_PROCEDURAL_PROFILE_METADATA_REVIEW_ONLY')
        q['owner_gate']=gate_name(OWNER,ident);q['reviewer_gate']=gate_name(REVIEW,ident);q['work_scope_sha256']=digest(q);result.append(q)
    for x in source.values():
        if x['family'] not in ('footsteps','no_intrinsic_sound') or x.get('source_acoustic_holds'):
            add('source',x,x['family'],x['candidate_cues'],x['sample_window'],[x['id']])
    for x in cs.values():
        if x['kind'] not in ('footstep','slide'):
            add('cue',x,'native_candidate_cue',[x['id']],None,[r['id'] for r in source.values() if x['id'] in r['candidate_cues']])
    for x in ed['object_events']:
        p=controlled.get(x.get('controlled_placement'));add('object',x,'native_object_event',[],None,p['source_events'] if p else [])
    for x in ed['environment']:
        if x['field']=='place_acoustics':continue # existing ordinary unspecified ambience task
        linked=[r['event'] for r in x.get('related_source_actions',[])];linked+=([x['event']] if x.get('event') in source else [])
        add('environment',x,x['field'],[],None,list(dict.fromkeys(linked)))
    need(len({x['id'] for x in result})==len(result),'duplicate novel task')
    return dict(format=RULES,editorial_sha256=digest(ed),native_sound_plan_sha256=digest(sp),sample_rate=ed['sample_rate'],samples_per_channel=ed['samples_per_channel'],tasks=result,authority='EXACT_SOURCE_ACOUSTIC_EDITORIAL_WORK_ONLY',production_eligible=False,media_authorized=False)

def build(snapshot):
    return from_editorial(E.selected(snapshot),snapshot)

def from_editorial(ed,snapshot,*,existing_tasks=None):
    # Internal trusted ACR caller already independently rederived ed. Verify
    # exact selected parent pin equality before reading exact plans.
    need(all(i in snapshot and REC.pin(i,snapshot)==p for i,p in ed['parents'].items()),'stale exact editorial parents')
    ids={r['kind']:i for i,r in ed['parents'].items() if r['kind'] in ('plan-2','shot-plan','sound-plan')}
    plan=REC.pick(snapshot,('plan-2',),('plan-2',))[1];shots=REC.pick(snapshot,('shot-plan',),('shots-1',))[1];sp=REC.pick(snapshot,('sound-plan',),('sound-plan-2',))[1]
    D=derive(ed,sp,plan,shots,existing_tasks=existing_tasks);D['parents']=ed['parents'];D['carrier']=ed['parents'][ids['sound-plan']];D['review_contract']=dict(owner_gate_prefix=OWNER,reviewer_gate_prefix=REVIEW,rule_version=RULES,carrier=D['carrier'],status='UNSIGNED_EXACT_METADATA_INTENT_THEN_INDEPENDENT_REVIEW_ONLY');return D

def proposal(work,task_id,decision):
    """Exact unsigned selection on one existing task. Never invent an asset,
    onset, emitter, mix, permission, or a reviewer statement."""
    q=[x for x in work['tasks'] if x['id']==task_id];need(len(q)==1,'missing/duplicate exact acoustic task');q=q[0]
    need(decision in q['allowed_metadata_dispositions'],'unsupported acoustic event cannot be waived')
    return dict(format=RULES,work_sha256=digest(work),task_id=task_id,task_scope_sha256=q['work_scope_sha256'],decision=decision,exact_metadata=q,media_authorized=False,production_eligible=False)

def review_row(m,selected,task_id,decision):
    """Actual exact unsigned owner payload; then separate independent
    reviewer on the existing registered sound plan. No new signer/record."""
    live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d and live.source_ok(),'current owner source scope required');before=SM.security_closure(live,selected)
    need(all(not live.d['artifacts'][i]['draft'] for i in before),'draft ancestry cannot become reviewed sound')
    D=build(RS.entries(live,selected));need(set(D['parents'])==set(selected),'unexpected selected artifact')
    p=proposal(D,task_id,decision)
    need(Manifest(live.path,project=live.project,trust=live.trust).d==live.d and before==SM.security_closure(live,selected),'source changed')
    return dict(rule='NAC-OWNER',verdict='PASS',observed='Exact editorial source acoustic metadata intent only; no audio or release.',payload=dict(scope_id=live.d['scope_id'],source_scope_sha256=digest(live.d['source']['scope']),carrier=D['carrier'],parents=D['parents'],proposal=p))

def signed(m,i,gate,role,row):
    v=m.verdict(i,gate,RULES);need(v and v['verdict']=='PASS' and v['evidence']==[row],'missing exact signed '+gate)
    need(not m._signed(v,role,action='verdict',i=i,gate=gate,rule_version=RULES,finding='',decision='PASS',evidence=v['evidence']),'invalid exact signer')
    from studio.art_terminal_verifier import read
    need(read(m.trust/'roles.json').get(v['by'])==role,'wrong signed role')
    return dict(by=v['by'],key_id=v['key_id'],event=v['event'],decision_sha256=digest(v))

def reviewer_row(m,selected,task_id,decision,reason):
    need(isinstance(reason,str) and len(reason.strip())>=20,'explicit independent evidence explanation required')
    owner=review_row(m,selected,task_id,decision);i=owner['payload']['carrier']['id'];o=signed(m,i,gate_name(OWNER,task_id),'owner',owner)
    return dict(rule='NAC-REVIEW',verdict='PASS',observed='Independent editorial source and timing metadata review; no acoustic or media approval.',payload=dict(owner=o,owner_payload_sha256=digest(owner),reason=reason))

def reviewed(m,selected,task_id,decision,reason):
    row=reviewer_row(m,selected,task_id,decision,reason);owner=review_row(m,selected,task_id,decision);i=owner['payload']['carrier']['id'];r=signed(m,i,gate_name(REVIEW,task_id),'reviewer',row);o=row['payload']['owner']
    need(all(o[k]!=r[k] for k in ('by','key_id','event')),'owner and reviewer must be independent')
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'sound decision changed')
    return dict(format=RULES,proposal=owner['payload']['proposal'],owner=o,reviewer=r,authority='REVIEWED_METADATA_ONLY_NO_SOURCE_ASSET_OR_ACOUSTIC_APPROVAL',production_eligible=False,media_authorized=False)
