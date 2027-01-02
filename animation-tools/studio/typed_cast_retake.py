"""Read-only scope check for an independently rejected C2 actor observation.

Call on the current complete cast views, before proposing any replacement.
A check never invalidates an approval, dispatches, reserves or yields a grant.
The normal provider, return and new independent review gates remain required.
"""
from collections import Counter
import time

from studio import provider_spending_envelope as E, retake_queue as RQ
from studio import typed_actor_requests as TA

TD,TR,PC,need = TA.TD,TA.TR,TA.PC,TA.need
VIEW = 'typed-cast-actor-view-1'
GATE = 'design-observation-review'
RULE = 'design-observation-review-1'


def _failed(before, actors):
    """Map one exact current rejection to its observation, never a shared pack."""
    approvals = before['approvals']
    failed = []
    for actor in actors:
        who = actor['source_entity']
        row = approvals[who]
        pin = TA.SP.pin_shape(row['artifact'],TA.DA.OBS_KIND)
        need(pin['id']==actor['output_id'],'missing or swapped actor observation')
        v = row['decision']
        if v is None:
            continue
        need(v['artifact']==pin['id'] and v['gate']==GATE and v['rule_version']==RULE
             and all(PC.canon(v[k])==PC.canon(pin[k]) for k in ('version','sha256','fp')),
             'stale or foreign actor review')
        if v['verdict']=='FAIL':
            failed.append((who,pin,v))
    need(len(failed)==1,'one exact rejected actor required')
    need(any(e['verdict']=='FAIL' for e in failed[0][2]['evidence']),
         'current actor review has no negative finding')
    return failed[0]


def _rejected(before, failure, actors):
    """The private runner's diagnostic alone cannot replace a Manager task."""
    approvals = before['approvals']
    who,pin,v = _failed(before,actors)
    impact = failure['impact']
    need(failure['category']=='HUMAN_REJECTED_RETAKE_REQUIRED' and failure['role']=='reviewer'
         and failure['gate']==GATE and failure['rule_version']==RULE
         and PC.canon(failure['artifact'])==PC.canon(pin)
         and failure['verdict_sha256']==RQ.MG.digest(v)
         and sum(e['verdict']=='FAIL' and RQ.MG.digest(e)==failure['finding_sha256']
                 for e in v['evidence'])==1
         and failure['impact_sha256']==RQ.MG.digest(impact) and not impact['active_affected_stages']
         and pin['id'] in impact['artifact_ids'] and set(impact['atomic_output_ids'])<={pin['id']},
         'wrong, stale, ambiguous or busy actor rejection')
    protected = {TD.JOB,TR.BATCH,TR.PACK}
    for other,view in before['views'].items():
        if other!=who:
            protected.add(approvals[other]['artifact']['id'])
            protected.update(p['id'] for p in view['raw'])
    need(protected.isdisjoint(impact['artifact_ids']),'shared or unrelated actor invalidation')
    return who


def _history(snapshot,body,jobs,*,target=None):
    """Completed cast coverage and cumulative attempts across all work keys."""
    done,counts = Counter(),Counter()
    for attempt in snapshot['attempts'].values():
        a = attempt['authorization']
        if not set(a['jobs']).intersection(jobs) and a.get('job_set',{}).get('id')!=TD.JOB:
            continue
        need(PC.canon(a['job_set'])==PC.canon(body['job_set']) and set(a['jobs'])<=jobs
             and a['source_event']==body['source_event'] and a['closure_sha256']==body['closure_sha256'],
             'stale or mixed cast attempt')
        counts.update(a['jobs'])
        if attempt['terminal']['outcome']=='completed':
            done.update(a['jobs'])
    need(done==Counter(jobs),'missing or repeated settled cast job')
    # One original and at most three retries, even if a subset changes work key.
    owed = body['jobs'] if target is None else target
    need(owed and set(owed)<=jobs and all(counts[j]<min(4,E.AD.HARD_MAX_ATTEMPTS) for j in owed),
         'actor retake limit exhausted')
    return counts


def _cast(project,shared,before,after,envelope,body):
    """Use the same complete cast comparison ahead of or after a fresh quote."""
    jobs = [j['id'] for j in shared['jobs']]
    TD.subject(project,shared,jobs)
    actors = TA.requirements(shared)
    names = {t['source_entity'] for t in actors}
    need(set(before)=={'views','approvals'} and before['views'].keys()==before['approvals'].keys()==names
         and PC.canon(before)==PC.canon(after),'changed cast, pin or approval before retake')
    jp = TA.SP.pin_shape(body['job_set'],TD.DD.JOB_KIND)
    source, = [p for p in shared['references'] if p['kind']=='data']
    refs = [E.AD.ref(p) for p in (jp,shared['work_order'],shared['intent'],*shared['references'])]
    need(body['project']==project['name'] and jp['id']==TD.JOB
         and jp['sha256']==TA.W.sha(TA.W.canon(shared)+b'\n')
         and PC.canon(envelope['source'])==PC.canon(source)
         and Counter(map(PC.canon,body['request']['scope']['source_refs']))==Counter(map(PC.canon,refs)),
         'wrong shared job pin, source or project')
    used,raw_ids = set(),set()
    for actor in actors:
        who = actor['source_entity']
        view = before['views'][who]
        ids = sorted(actor['jobs'].values())
        need(view['format']==VIEW and view['source_entity']==who and view['jobs']==ids
             and PC.canon(view['shared_job_set'])==PC.canon(jp)
             and view['provider_authorized'] is view['execution_authorized'] is view['production_release'] is False
             and type(view['raw']) is list and len(view['raw'])==len(ids),
             'foreign, incomplete or dispatching actor view')
        for j,p in zip(ids,view['raw'],strict=True):
            need(TA.SP.pin_shape(p,TD.DD.RAW_KIND)['id']==TR.raw_id(j)
                 and p['id'] not in raw_ids and p['sha256'] not in used,
                 'swapped or reused actor raw')
            raw_ids.add(p['id'])
            used.add(p['sha256'])
    return jobs,actors


def check(project,shared,before,after,failure,*,envelope,body,budget,flight,snapshot,now_ns):
    """Pure metadata check. Only current() re-reads independent signed records."""
    jobs,actors = _cast(project,shared,before,after,envelope,body)
    who = _rejected(before,failure,actors)
    need(body['jobs']==before['views'][who]['jobs'],'retake must cover exactly the rejected actor')
    E.check_job(envelope,body,budget,flight,snapshot,now_ns)
    _history(snapshot,body,set(jobs))
    return dict(status='HELD',authority='COORDINATION_ONLY',source_entity=who,jobs=list(body['jobs']),
                attempt_id=body['request']['attempt_id'],provider_authorized=False,
                execution_authorized=False,production_release=False,release_authorized=False)


def current(m,project,shared,before,after,failure,*,selected,budget,flight):
    """Inside the signed continuation only, after complete settled actor view replay.

    Read only existing decisions and the checked live journal. The caller supplies
    the ordinary independently verified position and preflight documents.
    """
    from studio import typed_actor_inputs as AI
    body = E.I.verified(m,project,TD.JOB,selected)
    envelope,decision = E._current(m,project,time.time_ns())
    head = body['position']['store_head']
    journal,snapshot = E.STORE.Store(m,'live')._load(head)
    E._journal_stamp(journal,snapshot,head,envelope,decision)
    result = check(project,shared,before,after,failure,envelope=envelope,body=body,
                   budget=budget,flight=flight,snapshot=snapshot,now_ns=time.time_ns())
    need(failure['source_scope_sha256']==RQ.MG.digest(m.d['source']),
         'retake task belongs to another source grant')
    by = {s['id']:s for s in project['stages']}
    for who,row in before['approvals'].items():
        i = row['artifact']['id']
        AI.check_declaration(project,by[i])
        a = TA.RI.current(m,i,TA.DA.OBS_KIND)
        v = m.verdict(i,GATE,RULE)
        need(RQ.pin(a)==row['artifact'] and PC.canon(v)==PC.canon(row['decision']),
             'actor observation or review changed')
        if v is not None:
            need(not m._signed(v,'reviewer',action='verdict',i=i,gate=GATE,rule_version=RULE,
                               finding='',decision=v['verdict'],evidence=v['evidence']),
                 'independent actor review signature missing')
            TA._independent(m,m.d['artifacts'][TR.PACK],v)
        if who==result['source_entity']:
            finding, = [e for e in v['evidence'] if RQ.MG.digest(e)==failure['finding_sha256']]
            need(PC.canon(failure['scope'])==PC.canon(RQ.scope(a,finding)),
                 'actor failure references a different review scope')
        for p in before['views'][who]['raw']:
            need(RQ.pin(TA.RI.current(m,p['id'],TD.DD.RAW_KIND))==p,'stale actor raw pin')
    need(PC.canon(E.I._journal(m,head))==PC.canon(snapshot)
         and E.STORE.live_manifest(m).d==m.d,'cast retake state changed during check')
    return result
