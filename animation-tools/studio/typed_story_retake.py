"""Read the existing Desk for one exact original-story setup failure.

Call after advance-story has rebuilt and compared the initial project. The
caller selects IDs and pins only. There is no input for a saved report, a
reviewer's proposed repair, a worker's self-assessment or a new retry limit.
"""
from studio import production_desk as PD, retake_queue as RQ
from studio import typed_single_design as SD, typed_story_advance as T

PC,MG,need = T.PC,PD.MG,T.need
FORMAT = 'typed-story-retake-1'


def _eligible(desk,q,m,t,row):
    """Narrow Desk eligibility, without reserving a worker or replaying gates."""
    sid = row['stage']
    if not t['actionable'] or sid not in desk._retake_code_only():
        return False
    spec = q['jobs'][sid][0]
    prior = q['claims'].get(t['prior_claim'])
    if not (row['state']=='REPAIR_REQUIRED' and row['eligible_workers'] and prior
            and row['last_claim']==q['latest'][sid]==prior['claim_id']
            and prior['stage']==sid and prior['ordinal']==row['attempts']==q['ordinals'][sid]
            and 1<=prior['ordinal']<min(4,spec.max_attempts)
            and row['max_attempts']==spec.max_attempts
            and spec.definition_sha256==t['definition_sha256']
            and MG.digest(m.d['source'])==t['source_scope_sha256'] and m.source_ok()
            and not t['impact']['active_affected_stages'] and not MG.active_retry_conflicts(q,sid)):
        return False
    if t['category']=='CODE_ONLY_EXECUTION_RETAKE':
        if not (prior['status'] in ('FAILED','PAUSED') and t['terminal_ref']
                and t['evidence_request']['terminal_current'] is True
                and t['current_snapshot_sha256']==row['snapshot_sha256']==MG.digest(prior['snapshot'])):
            return False
        MG.read_tree(m,[t['terminal_ref']['id']])
    elif t['category']=='CODE_ONLY_RETAKE_REQUIRED':
        pin = t['artifact']
        a = m.d['artifacts'][pin['id']]
        if prior['status']!='COMPLETE' or a.get('draft') or RQ.pin(a)!=pin:
            return False
        v = m.verdict(pin['id'],t['gate'],t['rule_version'])
        rows = RQ.GS.witness_rows(m,pin['id'],a['version'],a['fp'],t['gate'],t['rule_version'])
        if not (v and v['verdict']=='FAIL' and MG.digest(v)==t['verdict_sha256'] and rows
                and sum(e['verdict']=='FAIL' and MG.digest(e)==t['finding_sha256'] for e in rows)==1):
            return False
        MG.read_tree(m,[pin['id']])
    else:
        return False
    MG.require_retry_history(m,q,sid)
    snap = desk.manager.stage_snapshot(m,q,sid)
    ids = {r.id for r in snap.refs}
    return (MG.digest(snap.record())==row['snapshot_sha256']
            and not any(ids.intersection(c['target_ids']) for c in q['claims'].values() if c['status']=='CLAIMED')
            and not desk.path_problems(m,ids) and not desk.manager.issues(m,ids)
            and not desk.witness_problems(m,ids))


def _current(desk,live,head,artifact,stage,task_id):
    q,m = desk._record()
    need(q['head']==head==desk.manager.trusted_head and m.trust==live.trust
         and m.d==live.d and m.source_ok(),'Stale Manager head or unapproved story source.')
    queue = desk.retake_status(artifact=artifact,stage=stage)
    status = desk.status()
    need(queue['head']==status['head']==head and not queue['omitted'],
         'Incomplete or changed scoped queue.')
    jobs = {j['stage']:j for j in status['queue']}
    tasks = queue['tasks'] if artifact is not None else queue['execution_tasks']
    if task_id is not None:
        tasks = [t for t in tasks if t['id']==task_id]
        need(len(tasks)==1,'Missing, ambiguous or stale retake task. Refresh this exact scope.')
    results = []
    for t in tasks:
        sid = t.get('target_stage') if artifact is not None else t['stage']
        job = jobs.get(sid)
        impact = t['impact']
        remaining = max(0,min(4,job['max_attempts'])-job['attempts']) if job else 0
        eligible = bool(task_id and job and remaining and _eligible(desk,q,m,t,job))
        reason = ('Declared retry limit exhausted.' if job and not remaining else
                  'Current Desk reservation check required.' if eligible else
                  'Select the exact current task for a fresh check.' if not task_id else
                  'Current evidence, approval or eligible code-only capacity missing.')
        results.append(dict(task_id=t['id'],category=t['category'],stage=sid,
                            department=job['department'] if job else None,gate=t.get('gate'),
                            scope=t.get('scope'),outputs=impact['atomic_output_ids'],
                            affected_stages=impact['affected_stages'],
                            dependents=impact['declared_dependent_stages'],
                            attempts=job['attempts'] if job else None,retries_remaining=remaining,
                            resume_eligible=eligible,reason=reason))
    q2,m2 = desk._record()
    need(q2['head']==head and m2.trust==live.trust and m2.d==live.d and m2.source_ok(),
         'Manager or signed story changed during retake planning.')
    return dict(format=FORMAT,head=head,artifact=artifact,stage=stage,tasks=results,
                resume_eligible=bool(task_id and results[0]['resume_eligible']),
                status='HELD',authority='COORDINATION_ONLY',execution_authorized=False,
                provider_authorized=False,production_ready=False,release_authorized=False)


def report(initial,home,ref,target,*,scope,scope_sha256,config,config_sha256,head,
           artifact=None,stage=None,task_id=None):
    """Inspect one pinned, previously managed data graph. No implicit journal."""
    need((artifact is None)!=(stage is None) and PC.ident(artifact if stage is None else stage)
         and PC.hash_ok(head) and (task_id is None or PC.hash_ok(task_id)),
         'One exact artifact or stage, pinned Manager head and valid optional task ID required.')
    path,raw = T.L.pinned(ref['path'],ref['sha256'],home)
    need(path.parent==home and raw==T.APP.FACTORY.canon(initial) and T.TR.applies(initial)
         and not any(T.RUN.media_stage(s) for s in initial['stages'] if 'run' in s),
         'Retake reporting requires the exact initial data-only project.')
    T.APP.verify_data_graph(initial)
    scope,data = T.L.pinned(scope,scope_sha256,home)
    config,_ = T.L.pinned(config,config_sha256,home)
    basis = PC.scope_data(data,scope_sha256,raw,initial)
    need(basis['rates']==[24,48,60] and basis['render_mode']=='ordinary-prop'
         and basis['audio_mode']=='wordless' and basis['sound_mode']=='procedural'
         and SD.ready(initial,basis,PC.project_structure(initial,PD.PL.POLICY,PD.RUN.R,home),home),
         'Current ordinary one-scene typed scope required.')
    journal = target/'manager.json'
    need(target!=home and target.is_relative_to(home) and journal.is_file()
         and journal.resolve(strict=True)==journal and journal.stat().st_nlink==1,
         'An existing exact project Manager journal is required for retakes.')
    live = T._data_manifest(initial,home,target)
    desk = PD.Desk(path,target,scope,scope_sha256,config,config_sha256,head=head)
    need(desk.project_raw==raw and desk.home==home and desk.out==target and desk.journal==journal,
         'Story project changed while opening retake scope.')
    return _current(desk,live,head,artifact,stage,task_id)
