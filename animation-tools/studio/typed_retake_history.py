"""Validate a proposed extension of a typed story's existing Manager journal.

This module never installs a plan, grants a lease or verifies live authority.
The caller must authenticate the original source and current grant, rederive
both Desks from pinned files, and verify all receipts and witnesses. A digest
or a successful structural replay cannot replace any of those checks.
"""
from copy import deepcopy

import manager as M
from motion.worker import MAX_JSON_BYTES

EVENT = 'APPEND_TYPED'
FORMAT = 'typed-retake-history-1'
PINS = ('project_sha256','scope_sha256','config_sha256')
need = M.need


class MissingHistory(M.ManagerError):
    """The signed run still needs real, completed Manager receipts."""


def _scope(row):
    M.exact_fields(row,'project_sha256 scope_sha256 config_sha256 stage_count job_count',
                   'typed Desk generation')
    need(all(M.hash_ok(row[k]) for k in PINS) and len({row[k] for k in PINS})==3
         and M.int_ge(row['job_count'],1) and M.int_ge(row['stage_count'],row['job_count']+1)
         and row['stage_count']<=MAX_JSON_BYTES,'invalid typed Desk scope or counts')
    return row


def _closed(jobs,claims,latest,receipts,ordinal,history,rewitnesses):
    """Never impute a completed claim from a current file or an elapsed lease."""
    need(not any(c['status']=='CLAIMED' for c in claims.values()),
         'outstanding Manager claim requires settlement or recovery')
    need(set(latest)==set(ordinal)<=set(jobs) and set(receipts)<=set(latest),
         'foreign claim, receipt or attempt count')
    need(set(rewitnesses)<=set(jobs),'foreign re-witness')
    for i,(sid,(spec,row)) in enumerate(jobs.items()):
        claim = claims.get(latest.get(sid))
        receipt = receipts.get(sid)
        if not claim or claim['status']!='COMPLETE' or not receipt or receipt.blocked:
            raise MissingHistory('missing completed, unblocked prior Manager evidence for '+sid)
        # Manager.replay already verifies ordinal progression, all historical
        # settlements and the only allowed change to blocked status (REWITNESS).
        original = claim['settlement']['receipt']
        current = receipt.record()
        if original['blocked']:
            birth = next(h for h in history if i<h['job_count'])
            proof = rewitnesses.get(sid)
            need(proof and proof.get('prior_receipt_sha256')==M.digest(original)
                 and proof.get('project_sha256')==birth['project_sha256']
                 and proof.get('source_sha256')==birth['source_sha256']
                 and all(proof.get('desk',{}).get(k)==birth[k] for k in ('scope_sha256','config_sha256'))
                 and proof.get('outputs')==original['outputs'],
                 'blocked settlement lacks exact prior Desk re-witness')
        else:
            need(sid not in rewitnesses,'unexpected re-witness for unblocked receipt')
        need(claim['stage']==receipt.stage==sid and claim['claim_id']==latest[sid]
             and claim['ordinal']==ordinal[sid] and receipt.attempt==claim['begin']['attempt']
             and claim['key']==receipt.key==M.D.key(spec,receipt.snapshot)
             and M.canonical(claim['snapshot'])==M.canonical(receipt.snapshot.record())
             and set(row['inputs']+row.get('selected_inputs',[]))<=receipt.snapshot.by_id().keys()
             and set(spec.needs)<=receipts.keys()
             and M.canonical(original)==M.canonical(dict(current,blocked=original['blocked']))
             and {r.id for r in receipt.outputs}=={o.id for o in spec.outputs},
             'prior Manager receipt differs from exact claim or declared inputs')
        M.D.check_snapshot(spec,receipt.snapshot,{i:receipts[i] for i in spec.needs})


def verify_definitions(plan,history,definitions):
    """Compare raw stage hashes with their original Desk wrappers, never rekey them."""
    rows = plan['jobs']
    need(history and type(definitions) is list and len(definitions)==len(rows)
         and all(M.hash_ok(x) for x in definitions),'missing ordered stage definition pins')
    first = 0
    for scope in history:
        end = scope['job_count']
        need(first<end<=len(rows),'wrong historical declaration boundary')
        prefix = dict(plan,jobs=rows[:end],required_stages=plan['required_stages'][:end])
        need(M.digest(prefix)==scope['plan_sha256'],'different immutable prior Manager plan')
        for i in range(first,end):
            want = M.digest([definitions[i],scope['config_sha256'],scope['scope_sha256']])
            need(rows[i]['stage']['definition_sha256']==want,
                 'stage definition or original Desk context changed')
        first = end
    need(first==len(rows),'unbound stage roster')


def _extend(plan,claims,latest,receipts,ordinal,history,head,b,rewitnesses):
    M.exact_fields(b,'format prior_head prior_plan_sha256 next_plan_sha256 source_sha256 '
                   'grant_sha256 before after definitions jobs','typed append')
    need(b['format']==FORMAT and M.hash_ok(head) and head==b['prior_head']
         and b['prior_plan_sha256']==M.digest(plan) and M.hash_ok(b['next_plan_sha256'])
         and M.hash_ok(b['source_sha256']) and M.hash_ok(b['grant_sha256'])
         and b['source_sha256']!=b['grant_sha256'] and plan['release_requested'] is False,
         'unbound Manager plan, head, source or private grant')
    before,after = _scope(b['before']),_scope(b['after'])
    delta = b['jobs']
    need(type(delta) is list and delta and len(delta)==after['job_count']-before['job_count']
         ==after['stage_count']-before['stage_count'] and len(plan['jobs'])==before['job_count'],
         'expected only new executable stages after the entire current plan')
    need(all(type(row) is dict and type(row.get('stage')) is dict
             and M.valid_id(row['stage'].get('id')) for row in delta),
         'malformed typed job identity')
    need(type(history) is tuple,'expected Manager replay history')
    if history:
        prev = history[-1]
        need(all(before[k]==prev[k] for k in before) and b['prior_plan_sha256']==prev['plan_sha256']
             and b['source_sha256']==prev['source_sha256'],'stale Desk generation or changed source')
    else:
        history = (dict(before,source_sha256=b['source_sha256'],grant_sha256=None,
                        plan_sha256=b['prior_plan_sha256']),)
    need(all(b['grant_sha256']!=h['grant_sha256'] and all(after[k]!=h[k] for k in PINS)
             for h in history),'reused private scope, project, configuration or grant')
    history = (*history,dict(after,source_sha256=b['source_sha256'],grant_sha256=b['grant_sha256'],
                             plan_sha256=b['next_plan_sha256']))
    jobs,closure = M.normalize_plan(plan)
    need(plan['required_stages']==list(jobs),'expected every prior typed job in project order')
    _closed(jobs,claims,latest,receipts,ordinal,history,rewitnesses)
    # Never mutate INIT or a previous event. All budget, worker, policy,
    # quota, project and release fields are inherited with no overrides.
    combined = deepcopy(plan)
    combined['jobs'].extend(deepcopy(delta))
    combined['required_stages'].extend(row['stage']['id'] for row in delta)
    need(M.digest(combined)==b['next_plan_sha256'],'different complete successor Manager plan')
    updated,new_closure = M.normalize_plan(combined)
    need(all(closure[sid]==new_closure[sid] for sid in jobs),'changed prior stage ancestry')
    seen = set()
    for sid,(spec,_) in updated.items():
        need(not spec.diagnostic and set(spec.needs)<=seen,
             'diagnostic, forward or foreign typed predecessor')
        if sid not in jobs:
            # Newly issued DG declarations have zero automatic command retries.
            need(spec.max_attempts==1,'new typed stage has a changed command retry allowance')
        seen.add(sid)
    verify_definitions(combined,history,b['definitions'])
    return combined,history


def replay(plan,claims,latest,receipts,ordinal,history,e,*,rewitnesses=None):
    """Inside Manager.replay, after checking sequence, predecessor and clock."""
    need(e['type']==EVENT and e['sha256']==M.event_hash(e)
         and len(M.canonical(e))<=MAX_JSON_BYTES,'invalid or oversized typed append event')
    return _extend(plan,claims,latest,receipts,ordinal,history,e['prev'],e['body'],
                   {} if rewitnesses is None else rewitnesses)


def preview(journal,trusted_head,body,*,source_sha256,grant_sha256):
    """Check a proposed body against the independently pinned current prefix.

    Returns a candidate plan only. The caller still has to compare it to the
    authenticated successor Desk, verify the source and receipts live, and
    pin the head again under the Manager lock before any separate append.
    """
    need(M.hash_ok(trusted_head) and journal['head']==trusted_head,
         'independent prior Manager head required')
    need(len(M.canonical(journal))+len(M.canonical(body))<=MAX_JSON_BYTES,
         'oversized typed history')
    need(type(body) is dict and body.get('source_sha256')==source_sha256 and body.get('grant_sha256')==grant_sha256,
         'different signed source or private grant')
    q = M.replay(journal,typed_head=trusted_head)
    need(q['head']==trusted_head,'Manager head changed during replay')
    plan,_ = _extend(q['plan'],q['claims'],q['latest'],q['receipts'],q['ordinals'],
                     q.get('typed_history',()),trusted_head,body,q['rewitnesses'])
    return plan
