"""Episode planning over the existing Desk and Manager, not a second queue.

Estimates are declared planning assumptions, not measured throughput or an
ETA. Only the current disjoint zero-cost CODE_ONLY dispatch wave can be
reserved; future human, review, production, and repair gates remain unknown.
"""
from collections import Counter
from studio import manager as MG

H=3600*10**9
DONE={'CURRENT_RECEIPT_ONLY'}
ACTIVE={'CLAIMED','RECOVERY_REQUIRED'}
def need(ok,msg):
    if not ok:raise ValueError(msg)

def build(q,desk):
    need(q['head']==desk['head'],'stale manager/desk snapshot')
    plan=q['plan'];rows={r['stage']:r for r in desk['queue']}
    need(set(rows)==set(q['jobs']),'incomplete stage inventory')
    elapsed=desk['budget']['elapsed_wall_ns'];remaining=max(0,desk['budget']['wall_budget_ns']-elapsed)
    active=[c for c in q['claims'].values() if c['status']=='CLAIMED']
    used=Counter();depts=Counter();workers=Counter()
    for c in active:
        used.update(q['jobs'][c['stage']][0].demand());depts[c['department']]+=1;workers[c['worker']]+=1
    residual={k:v-used[k] for k,v in plan['quotas'].items()}
    # Rank only real current dispatchable work. Allocate constrained workers
    # first when ties exist, preserving unique stages and resource quotas.
    ready=sorted((r for r in rows.values() if r['state']=='READY_CODE_ONLY'),key=lambda r:(-r['priority'],-r['downstream_count'],len(r['eligible_workers']),r['estimated_wall_ns'],r['stage']))
    wave=[];not_selected=[]
    for r in ready:
        sid=r['stage'];s,job=q['jobs'][sid];d=s.demand();dep=r['department']
        candidates=[w for w in r['eligible_workers'] if workers[w]<plan['workers'][w]['slots']]
        if not all(used[k]+v<=plan['quotas'][k] for k,v in d.items()) or depts[dep]>=plan['departments'][dep] or not candidates:
            not_selected.append(sid);continue
        # Least flexible worker first leaves cross-department workers available.
        w=min(candidates,key=lambda w:(len(plan['workers'][w]['departments']),len(plan['workers'][w]['capabilities']),workers[w],w))
        need(r['quote_micro']==r['credits_units']==0 and r['estimated_wall_ns']<=remaining,'unsafe dispatch candidate')
        rec=dict(stage=sid,worker=w,department=dep,resources=d,lease_ns=r['estimated_wall_ns'],snapshot_sha256=r['snapshot_sha256'],definition_sha256=s.definition_sha256,ordinal=r['attempts']+1,head=q['head'])
        wave.append(dict(**rec,id=MG.digest(rec)));used.update(d);depts[dep]+=1;workers[w]+=1
    backlog={i:r for i,r in rows.items() if r['state'] not in DONE}
    # Idealized dependency path and aggregate resource bounds use declared
    # unmeasured estimates. Active jobs have unknown remaining time, hence
    # zero here, explicitly NOT a measured estimate or promised lower bound.
    memo={};choice={}
    def path(i):
        if i in memo:return memo[i]
        r=rows[i];deps=q['jobs'][i][0].needs
        prior=max(deps,key=lambda j:(path(j),j)) if deps else None
        duration=0 if r['state'] in DONE|ACTIVE else r['estimated_wall_ns']
        choice[i]=prior;memo[i]=duration+(memo[prior] if prior else 0);return memo[i]
    tail=max(rows,key=lambda i:(path(i),i),default=None);chain=[]
    while tail is not None:
        chain.append(tail);tail=choice[tail]
    chain.reverse();cp=max(memo.values(),default=0)
    workloads=Counter();department_work=Counter()
    for i,r in backlog.items():
        if r['state'] in ACTIVE:continue
        duration=r['estimated_wall_ns'];department_work[r['department']]+=duration
        for k,v in q['jobs'][i][0].demand().items():workloads[k]+=v*duration
    ceildiv=lambda v,n:(v+n-1)//n
    limits={k:ceildiv(workloads[k],v) for k,v in plan['quotas'].items()}
    department_limits={k:ceildiv(department_work[k],v) for k,v in plan['departments'].items()}
    optimistic=max([cp,*limits.values(),*department_limits.values()])
    first_attempt=[r for r in backlog.values() if r['state'] not in ACTIVE and r['attempts']<r['max_attempts']]
    quote=sum(r['quote_micro'] for r in first_attempt)
    extra=sum(r['quote_micro']*max(0,r['max_attempts']-r['attempts']-(0 if r['state'] in ACTIVE else 1)) for r in backlog.values())
    credits=sum(r['credits_units'] for r in first_attempt)
    retry_credits=sum(r['credits_units']*max(0,r['max_attempts']-r['attempts']-(0 if r['state'] in ACTIVE else 1)) for r in backlog.values())
    repairs=[dict(stage=i,state=r['state'],prior_claim=r['last_claim'],remaining_attempts=max(0,r['max_attempts']-r['attempts']),explicit_scoped_retake_required=True) for i,r in sorted(backlog.items()) if r['state']=='REPAIR_REQUIRED' or r['attempts']>0 and r['state'] not in ACTIVE]
    unknown=[dict(stage=i,state=r['state'],reasons=r['reasons'],needs=r['needs']) for i,r in sorted(backlog.items()) if r['state'] not in ('READY_CODE_ONLY','WAIT_CAPACITY')]
    # The idealized model cannot establish actual delivery feasibility even
    # when the declared schedule fits: external gates, quality, retakes and
    # missing canonical stages are not time-bounded by machine estimates.
    targets=[dict(hours=h,remaining_ns=max(0,h*H-elapsed),declared_estimate_fits=elapsed+optimistic<=h*H,delivery_status='UNPROVEN') for h in (24,32)]
    return dict(format='episode-production-schedule-1',project=desk['project'],head=q['head'],project_sha256=desk['project_sha256'],scope_sha256=desk['scope_sha256'],config_sha256=desk['config_sha256'],dispatch_wave=wave,dispatch_not_selected=not_selected,resources=dict(active_claims=len(active),current_free=residual,projected_wave_used=dict(used),quota=plan['quotas'],department_used=dict(depts),worker_used=dict(workers)),remaining_stages=len(backlog),declared_estimate=dict(critical_path=chain,critical_path_ns=cp,resource_bounds_ns=limits,department_bounds_ns=department_limits,optimistic_remaining_ns=optimistic,active_remaining_time_omitted=True,actual_eta_ns=None),budget=dict(manager=desk['budget'],remaining_single_attempt_quote_micro=quote,additional_bounded_retry_quotes_micro=extra,remaining_single_attempt_credits=credits,additional_bounded_retry_credits=retry_credits,authorized_wave_micro=0,authorized_wave_credits=0,unknown_actual_cost=desk['budget']['exact_total_micro'] is None,quotes_not_spend_authority=True),held_or_unmeasured=unknown,bounded_retake_inventory=repairs,canonical_inventory=desk['canonical_inventory'],targets=targets,authority='COORDINATION_FORECAST_ONLY_NO_MEDIA_SPEND_OR_RELEASE',production_ready=False)
