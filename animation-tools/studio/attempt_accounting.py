"""One durable manager BEGIN ↔ one externally pinned accounting attempt.

UTC journal elapsed is lease/coordinator time, not process compute. Only an
independently pinned accounting bundle can supply a monotonic duration or
charge amount. Missing/stale/legacy records remain unknown. No billing,
provider, clock sampling, process execution, or throughput authority here.
"""
from studio import accounting as A

FORMAT='manager-attempt-accounting-1'
def need(ok,msg):
    if not ok:raise ValueError(msg)

def exact(raw,pins,claim,receipt,upper_ns):
    report=A.account(*(raw[k] for k in ('plan','log','receipts','ledger')),pins)
    p=A.parse(raw['plan'],pins['plan'],'attempt accounting plan')
    log=A.parse(raw['log'],pins['log'],'attempt accounting log')
    begin=claim.get('begin')
    need(begin and type(claim.get('begin_event_ns')) is int,'accounting requires exact durable BEGIN')
    need(p['run_id']==claim['claim_id'] and log['run_id']==claim['claim_id'],'accounting belongs to another claim')
    need(p['currency']=='USD' and p['end_to_end'] is False and p['owner_cap_micro']==claim['reserved_micro'],'manager attempt is USD stage accounting within exact claim cap, not end-to-end episode')
    need(len(p['stages'])==len(log['attempts'])==1,'one physical attempt per durable BEGIN')
    stage=p['stages'][0];r=log['attempts'][0];inputs={x['id']:x['sha256'] for x in claim['snapshot']['refs']}
    need(stage['id']==r['stage']==claim['stage'] and r['id']==begin['attempt'] and r['ordinal']==1 and r['inputs']==inputs,'foreign exact consuming attempt/stage/input closure')
    need(set(stage['outputs'])==set(claim['target_ids']),'wrong planned output roster')
    if receipt is None:need(r['status']=='failed' and not r['outputs'],'failed/recovered claim cannot publish or charge a successful attempt')
    else:
        outputs={x.id:x.sha256 for x in receipt.outputs}
        need(receipt.attempt==r['id'] and r['status'] in ('success','cached') and r['outputs']==outputs,'accounting proof missing exact scheduler attempt/output')
    need(claim['begin_event_ns']<=log['wall_start_utc_ns']<=r['wall_start_utc_ns']<=r['wall_end_utc_ns']<=log['wall_end_utc_ns']<=upper_ns,'accounting wall interval outside durable BEGIN/settlement')
    # Monotonic domain is *not* the manager UTC clock. Keep both durations.
    E=dict(format=FORMAT,claim_id=claim['claim_id'],begin_event=begin['event'],attempt=r['id'],stage=r['stage'],status=r['status'],
        clock_id=log['clock_id'],monotonic_ns=[r['start_ns'],r['end_ns']],wall_utc_ns=[r['wall_start_utc_ns'],r['wall_end_utc_ns']],
        duration_ns=r['duration_ns'],wall_elapsed_ns=r['wall_end_utc_ns']-r['wall_start_utc_ns'],
        wall_minus_monotonic_ns=r['wall_end_utc_ns']-r['wall_start_utc_ns']-r['duration_ns'],compute_ns=r['compute_ns'],labor_ns=r['labor_ns'],receipt_sha256=r['receipt_sha256'],outputs=r['outputs'],manager_paid_authorized=False,
        positive_observed_charge=bool((report['cost']['measured_subtotal_micro'] or 0)>0))
    return report,log,E

def current_summary(q,verified,*,head_pinned=False):
    """Join accepted or missing external evidence with exact journal span.
    `verified` maps claim ids to current re-derived cost records only.
    Stage duration sums are not episode wall times and never a deadline."""
    out=[]
    for sid in q['jobs']:
        rows=[]
        for i,c in q['claims'].items():
            if c['stage']!=sid:continue
            v=verified.get(i);e=v.get('execution') if v else None
            end=c.get('ended_ns');begin=c.get('begin_event_ns')
            rows.append(dict(claim_id=i,ordinal=c['ordinal'],state=c['status'],attempt=c.get('begin',{}).get('attempt'),
              lease_wall_ns=None if end is None else end-c['started_ns'],
              begin_to_settlement_wall_ns=None if begin is None or end is None else end-begin,
              execution=e,exact_cost_micro=v['exact_micro'] if v else None,measured_cost_subtotal_micro=v['measured_micro'] if v else None,
              accounting_report_sha256=v['report_sha256'] if v else None,
              accounting_inputs=v['refs'] if v else None,
              evidence_status='CURRENT_STRUCTURAL_REPLAY_OF_PREVIOUSLY_PINNED_RECORD' if e else 'UNKNOWN_NO_CURRENT_EXECUTION_EVIDENCE'))
        def total(field,subfield=None):
            vals=[(r.get(field) or {}).get(subfield) if subfield else r.get(field) for r in rows]
            known=[x for x in vals if x is not None]
            return dict(known_subtotal=sum(known) if known else None,exact_total=sum(known) if rows and len(known)==len(rows) else None,
                  unknown_claims=[r['claim_id'] for r,x in zip(rows,vals) if x is None])
        out.append(dict(stage=sid,attempts=rows,execution_duration_ns=total('execution','duration_ns'),
          compute_ns=total('execution','compute_ns'),labor_ns=total('execution','labor_ns'),cost_micro=total('exact_cost_micro'),
          measured_cost_subtotal_micro=total('measured_cost_subtotal_micro')['known_subtotal']))
    return dict(format='manager-stage-accounting-status-1',journal_head=q['head'],journal_head_independently_pinned=head_pinned,stages=out,authority='OBSERVED_COORDINATOR_AND_PINNED_STRUCTURAL_STAGE_EVIDENCE_ONLY',actual_episode_eta_ns=None,throughput_guarantee=False,production_ready=False)
