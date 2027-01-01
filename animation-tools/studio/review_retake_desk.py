"""Discover current recorded whole-playback reviewer defects in the existing
production desk, then request a scoped repair proposal only inside its exact
already authorized live review context. No new manager queue, retry, fake
witness, media reads in discovery, signing, execution or release.
"""
from studio import review_retake as RR
from motion import worker as W
from film import ordinary_prop_playback as AV
from render import ordinary_prop_visual_story_review as VS
from finish import production_cels as PC
from studio import media_authority as MA
from assets import historical_character_archive as HA
FORMAT='desk-reviewed-defect-retakes-1'
MAX_ROWS=200
need=PC.need
CHECKERS={AV.JOB:AV,VS.JOB:VS}

def review_role(kind,gate):
    c=CHECKERS.get(kind)
    return c is not None and gate==c.HUMAN

def managed(q):
    out={}
    for sid,(s,r) in q['jobs'].items():
        for o in s.outputs:
            need(o.id not in out,'duplicate managed review producer')
            out[o.id]=sid
    return out

def discover(m,q,*,artifact=None,stage=None,max_rows=MAX_ROWS):
    """Metadata only. A current recorded FAIL is a useful notification, not
    independently re-witnessed evidence or a verified target. Never opens
    art/movie/source bytes, calls the codec, or generates repair orders."""
    need(type(max_rows) is int and 1<=max_rows<=MAX_ROWS,'bounded review retake discovery')
    A=m.d['artifacts'];prod=managed(q);rows=[]
    need(not (artifact is not None and stage is not None),'select exact review artifact or stage, not both')
    if stage is not None:need(stage in q['jobs'],'unknown exact managed review stage')
    if artifact is not None:need(artifact in prod and artifact in A and A[artifact]['kind'] in CHECKERS,'exact managed registered playback review job required')
    for i in sorted([artifact] if artifact is not None else {i for i in set(prod)&set(A) if stage is None or prod[i]==stage}):
        a=A[i];c=CHECKERS.get(a['kind'])
        if c is None or a.get('draft'):continue
        v=m.verdict(i,c.HUMAN,c.HUMAN_RULE)
        if not v or v['verdict']!='FAIL':continue
        need(all(v.get(k)==a[k] for k in ('version','fp','sha256')),'recorded failed review version/hash differs')
        # Display only bounded symptom metadata from existing recorded evidence.
        # Never treat unverified embedded observations as an actual current
        # approved diagnosis. Do not include image/mask/attachment data.
        symptoms=[];count=0
        for e in v.get('evidence',[]):
            if e.get('verdict')!='FAIL':continue
            o=e.get('observation')
            if not isinstance(o,dict):continue
            rate=o.get('rate')
            ds=o.get('defects')
            if not isinstance(ds,list):continue
            for d in ds:
                if not isinstance(d,dict):continue
                n=d.get('frame')
                if type(rate) is not int or rate not in (24,48,60) or type(n) is not int or n<0 or not isinstance(d.get('category'),str) or not isinstance(d.get('observed'),str):continue
                count+=1
                if len(symptoms)<MAX_ROWS:symptoms.append(dict(unit=o.get('id') if isinstance(o.get('id'),str) else None,rate=rate,frame=n,native_i=n*(240//rate),sample=d.get('sample') if type(d.get('sample')) is int else None,category=d['category'][:100],observed=d['observed'][:500],finding=e.get('finding') if isinstance(e.get('finding'),str) else None))
        facts=dict(job=RR.pin(a),gate=c.HUMAN,rule_version=c.HUMAN_RULE,review_verdict_sha256=PC.digest(v),source_scope_sha256=PC.digest(m.d.get('source',{})),manager_head=q['head'],recorded_symptoms_sha256=PC.digest(symptoms))
        rows.append(dict(id=PC.digest(facts),**facts,stage=prod[i],state='RECORDED_FAILED_REVIEW_REWITNESS_REQUIRED',symptoms=symptoms,recorded_symptom_count=count,omitted_symptoms=max(0,count-len(symptoms)),target_stage=None,actionable=False,reason='Current recorded negative review only; live exact signed private work-order witness and enrolled independent diagnosis required. Do not rerun the review job as a repair.',authority='DISCOVERY_ONLY_NOT_INDEPENDENT_REPAIR_EVIDENCE'))
    return dict(format=FORMAT,project=m.project,head=q['head'],recorded_reviews=rows[:max_rows],total=len(rows),omitted=max(0,len(rows)-max_rows),production_ready=False,release_authorized=False,may_execute=False)

def handoff(q,order):
    """Validate exact atomic stage against existing managed job record.
    This is a read-only proposal, not a claim or a scheduler input."""
    sid=order.get('stage');need(sid in q['jobs'],'diagnosed target stage is not managed')
    spec,row=q['jobs'][sid];scope=order['scope'];ids={o.id for o in spec.outputs}
    need(ids==set(scope['atomic_output_ids']) and order['selected']['target']['id'] in ids,'manager exact atomic outputs differ from reviewed retake scope')
    need(set(scope['affected_stages'])<=set(q['jobs']),'reviewed retake invalidation includes unmanaged stage')
    # Whole stage dependency closure also includes as-yet unregistered future
    # children of exact source. Never hide later jobs behind a current receipt.
    affected=set(scope['affected_stages']);future={s for s in q['jobs'] if affected&set(q['closure'][s])}
    prior=q['latest'].get(sid);ordinal=q['ordinals'].get(sid,0)
    active=sorted({c['stage'] for c in q['claims'].values() if c['status']=='CLAIMED'}&(affected|future))
    facts=dict(head=q['head'],stage=sid,definition_sha256=spec.definition_sha256,target=order['selected']['target'],prior_claim=prior,ordinal=ordinal,remaining_attempts=max(0,spec.max_attempts-ordinal),atomic_outputs=sorted(ids),affected_stages=sorted(affected),future_dependent_stages=sorted(future-affected),active_affected_stages=active,review_verdict_sha256=order['review_verdict_sha256'],diagnosis_sha256=PC.digest(order['diagnosis']),retake_scope_sha256=PC.digest(scope))
    return dict(id=PC.digest(facts),**facts,actionable=False,requires_changed_source_or_new_review=True,authority='EXACT_MANAGER_RETAKE_HANDOFF_PROPOSAL_ONLY_NO_RESERVATION',next_action='After independently authorized exact work-source correction and existing lease reconciliation, inspect the ordinary desk retakes for the selected artifact. Never claim from this proposal.')

def status(desk,*,artifact=None,diagnoses=(),verify_current=False):
    q,m=desk._record();out=discover(m,q,artifact=artifact)
    need(not diagnoses or (verify_current is True and artifact is not None),'diagnosis requires exact selected current review scope')
    if verify_current:
        need(artifact is not None,'select one exact recorded review for actual current replay')
        hits=out['recorded_reviews'];need(len(hits)==1,'current registered failed review absent')
        c=CHECKERS[hits[0]['job']['kind']]
        try:
            # Never open the current graph or registered job JSON for a live
            # proposal before an actual existing signed review-stage context.
            MA.active(c.JOB);HA.require_read_scope(m,desk.P,artifact,c.WORKER,c.JOB)
            from studio import repair
            G=repair.Project(desk.project_file,desk.out)
            plan=RR.plan_current(G,m,artifact,diagnoses)
            need(plan['original_signed_review_sha256']==hits[0]['review_verdict_sha256'],'recorded and live signed negative review differ')
            orders=[]
            for v in plan['orders']:
                if v.get('selected'):
                    v=dict(v,manager_handoff=handoff(q,v))
                orders.append(v)
            out['current_proposal']=dict(plan,orders=orders)
            out['state']='CURRENT_PROPOSAL_HELD_FOR_AUTHORIZED_REPAIR'
        except (MA.Refused,HA.Hold,PC.Hold) as e:
            out['state']='LIVE_REVIEW_REWITNESS_REQUIRED'
            out['hold']=str(e)[:400]
    else:out['state']='RECORDED_REVIEW_DISCOVERY_ONLY'
    q2,m2=desk._record();need(q2['head']==q['head'] and m2.d==m.d,'current review/manager scope changed; refresh')
    return dict(**out,project_sha256=W.sha(desk.project_raw),scope_sha256=desk.scope_sha,config_sha256=desk.config_sha)
