"""Report one signed C2 rejection during the existing private actor continuation.

The original quote must continue to replay against its issued position. A
diagnostic names the exact jobs owed, but is never a new quote, Manager task,
work order, authorization or reservation.
"""
import time

from studio import typed_cast_retake as R

E,TA,TD,TR,PC,need = R.E,R.TA,R.TD,R.TR,R.PC,R.need


def _defects(m,i):
    # A later verdict can hide an earlier failure from Manifest.verdict().
    # Neither a new version nor a new review rule proves a settled actor retake.
    return [v for v in m.d['verdicts'] if v.get('artifact')==i and v.get('gate')==R.GATE
            and (v.get('verdict')=='FAIL' or any(e.get('verdict')=='FAIL'
                                                 for e in v.get('evidence',())))]


def prior_defect(m,i):
    """A blocking history marker only. No historical row grants retake authority."""
    return bool(_defects(m,i))


def require_clear(m,i):
    need(not prior_defect(m,i),'Prior design rejection requires an independently verified actor retake.')


def _pending(m,i):
    """Only one unsuperseded rejection may proceed to independent signature replay."""
    rows = _defects(m,i)
    if not rows:
        return False
    a = m.d['artifacts'].get(i)
    need(len(rows)==1 and a and a['id']==i and a['kind']==TA.DA.OBS_KIND and a['draft'] is False,
         'ambiguous or unavailable rejected design observation')
    v, = rows
    need(v['verdict']=='FAIL' and v['rule_version']==R.RULE
         and all(PC.canon(v[k])==PC.canon(a[k]) for k in ('version','fp','sha256'))
         and PC.canon(m.verdict(i,R.GATE))==PC.canon(v),
         'unresolved prior design rejection requires a verified actor retake')
    need(v.get('sig') and not m._signed(v,'reviewer',action='verdict',i=i,gate=R.GATE,
         rule_version=R.RULE,finding='',decision='FAIL',evidence=v['evidence']),
         'unsigned or invalid design rejection')
    return True


def _failed_evidence(observation,rows):
    """Reject stale measurement bindings even for a signed negative verdict."""
    from manifest import finding_id
    intake = observation.get('measurement_intake')
    need(type(intake) is dict and set(intake)=={'pack','event','packet_sha256'}
         and type(intake['event']) is str and intake['event'] and PC.hash_ok(intake['packet_sha256'])
         and PC.canon(intake['pack'])==PC.canon(observation['pack']),
         'missing or changed actor measurement intake')
    scope = dict(observation_sha256=TA.W.sha(TA.W.canon(observation)),
                 measurement_intake=intake)
    need(type(rows) is list and rows and all(
        type(e) is dict and set(e)=={'rule','verdict','scope','observed','finding'}
        and e['verdict']=='FAIL' and e['rule']=='independent-generated-observation-review'
        and PC.canon(e['scope'])==PC.canon(scope)
        and type(e['observed']) is str and 8<=len(e['observed'].strip())<=2400
        and e['finding']==finding_id(e) for e in rows)
        and len({e['finding'] for e in rows})==len(rows),'unbound or incomplete actor rejection')


def _proposal(project,shared,before,after,envelope,published,snapshot,now_ns):
    """Bind a held report to a verified historical request and today's head."""
    from studio import chapter_advance as CA
    jobs,actors = R._cast(project,shared,before,after,envelope,published)
    who,pin,v = R._failed(before,actors)
    target = before['views'][who]['jobs']
    E.check_shape(envelope,now_ns)
    q = published['request']
    previous = snapshot['attempts'].get(q['attempt_id'])
    need(published['jobs']==jobs and previous and previous['terminal'] and E.G.hash_ok(snapshot['head'])
         and previous['terminal']['outcome']=='completed'
         and previous['authorization']['jobs']==jobs
         and previous['authorization']['reservation']['reserved_micro']==q['quote_micro']
         and previous['request_sha256']==E.G.digest(q)
         and published['position']['store_head']!=snapshot['head']
         and all(published[k]==envelope[k] for k in ('project','source_event','source_scope_sha256'))
         and not any(E.STORE.pending(r) for ledger in snapshot['ledgers'].values() for r in ledger['rows']),
         'missing original settled cast or unresolved provider attempt')
    total,spent = E._usage(snapshot,project['name'],jobs)
    counts = R._history(snapshot,published,set(jobs),target=target)
    need(total<envelope['max_total_micro'] and all(spent[j]<envelope['max_job_micro'] for j in target),
         'existing spending envelope exhausted')
    # Never print the review, signer, actor name, provider documents or prices.
    # The binding includes all other actors' unchanged views and decisions.
    binding = PC.digest([before,E.G.digest(envelope),snapshot['head'],q['attempt_id'],
                         R.RQ.MG.digest(v),target])
    reason = ('Completed identical provider work cannot be repeated.' if target==jobs else
              'Rejected actor requires a new independently scoped attempt under the existing limit.')
    return dict(CA.held(reason),execution_authorized=False,provider_authorized=False,media_authorized=False,
                retake=dict(status='HELD',authority='COORDINATION_ONLY',scope_sha256=binding,
                            observation=pin['id'],jobs=list(target),attempts=max(counts[j] for j in target),
                            resume_eligible=False,execution_authorized=False,provider_authorized=False,
                            production_release=False,release_authorized=False))


def _observations(m,project,graph,project_path,base_sha,stages,grant,plan):
    from studio import typed_layout_discovery as D, design_independent_review_work_order as review
    by,_,_,anc,_,_ = graph
    observations = {a['source_entity']:a['output_id'] for a in plan['measurements']}
    need(plan['actor_views'].keys()==observations.keys() and grant['project_sha256']==base_sha
         and not plan['requests'] and len(set(observations.values()))==len(plan['measurements']),
         'unbound shared actor declarations')
    ids = set(observations.values())
    D._roster(graph,ids.union(*(anc[i] for i in ids)),stages,grant)
    approvals = {}
    for who,i in observations.items():
        need(plan['actor_stages']['design-observation@'+who]==[i],
             'actor review belongs to another output')
        with D.MA.stage_scope(m,project,TA.GO.C2,by[i]['makes']):
            req = review.request(m,project_path,base_sha,i,'observation')
            a = TA.RI.current(m,i,TA.DA.OBS_KIND)
            _,gate,rule,_,_,_ = review.OBS[TA.GO.C2]
            rows = review.GS.witness_rows(m,i,a['version'],a['fp'],gate,rule)
            need(req['artifact']==R.RQ.pin(a) and req['gate']==R.GATE and req['rule_version']==R.RULE
                 and rows and PC.canon(rows)==PC.canon(m.verdict(i,gate,rule)['evidence']),
                 'missing independent current actor measurement')
            v = m.verdict(i,R.GATE,R.RULE)
            if v is not None:
                need(v['verdict'] in ('PASS','FAIL') and not m._signed(v,'reviewer',
                     action='verdict',i=i,gate=R.GATE,rule_version=R.RULE,finding='',
                     decision=v['verdict'],evidence=v['evidence']),'unverified actor decision')
                TA._independent(m,m.d['artifacts'][TR.PACK],v)
                refs = {p['id']:(m.file(p['id']),m.d['artifacts'][p['id']]) for p in req['selected']}
                review.DI.independent_generated(m,v,refs,list(refs),TD.JOB)
                if v['verdict']=='PASS':
                    TA.GO.reviewed_observation(req['packet_info']['observation'],v)
                else:
                    _failed_evidence(req['packet_info']['observation'],v['evidence'])
            approvals[who] = dict(artifact=req['artifact'],decision=v)
    return approvals


def after_actor_check(m,project,graph,project_path,base_sha,stages,grant,plan):
    """Only from TA.after_run after its checked() replay and before C3."""
    from studio import chapter_advance as CA
    phase = 'Prior design rejection requires independently verified replacement work.'
    try:
        # A missing or pending decision is not a rejection. Keep normal holds.
        rejected = [a['output_id'] for a in plan['measurements']
                    if _pending(m,a['output_id'])]
        if not rejected:
            return None
        phase = 'Current signed actor review required before retake.'
        need(plan.get('actor_views') and len(rejected)==1 and m.source_ok(),'ambiguous actor rejection')
        stamp = E.SG.stamp(m.trust)
        state = PC.digest(m.d)
        approvals = _observations(m,project,graph,project_path,base_sha,stages,grant,plan)
        before = dict(views=plan['actor_views'],approvals=approvals)
        phase = 'Current settled cast, signed spending limit and remaining retries required.'
        envelope,decision = E._current(m,project,time.time_ns())
        snapshot = E.I._journal(m,None)
        head = snapshot['head']
        journal,_ = E.STORE.Store(m,'live')._load(head)
        E._journal_stamp(journal,snapshot,head,envelope,decision)
        _,_,request = TR._selection(project,graph)
        with TD.PRQ._published_check(m,project):
            published = TD.PRQ.verified(m,project,request)
        # Re-derive actor slices from settled evidence. Do not pass a historical
        # body to R.current, which requires a distinct fresh unissued decision.
        views = {}
        shared,_ = TR.for_observation(m,project,TD._home(graph[0]),actor_views=views)
        after = dict(views=views,approvals={who:dict(artifact=R.RQ.pin(m.d['artifacts'][row['artifact']['id']]),
                     decision=m.verdict(row['artifact']['id'],R.GATE,R.RULE))
                     for who,row in approvals.items()})
        result = _proposal(project,shared,before,after,envelope,published,snapshot,time.time_ns())
        from studio import typed_retry_quote as Q
        result = Q.replay(m,project,shared,before,after,envelope,decision,published,journal,snapshot,result)
        need(state==PC.digest(m.d)==PC.digest(E.STORE.live_manifest(m).d) and m.source_ok()
             and E.SG.stamp(m.trust)==stamp and E.I._journal(m,head)==snapshot,
             'actor, source grant, budget or reviewer changed during retake check')
        return result
    except (Exception,SystemExit):
        # Keep private records and signer/provider errors out of the runner report.
        return dict(CA.held(phase),execution_authorized=False,provider_authorized=False,media_authorized=False)
