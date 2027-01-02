"""Inert rejection, job pins and accounting rows. No trust, journal or worker."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import provider_spending_envelope as F, typed_design_requests as D
from regress import typed_actor_requests as A
from studio import typed_cast_retake as T
from studio import typed_cast_retake_inputs as RI

E,TA,TD,PC = T.E,T.TA,T.TD,T.PC


def fixture(test,scenes):
    home,project,scope = test.prepared(scenes)
    shared = D.design_document(project,home,scope)
    _,pins = A._data(shared)
    views,approvals = {},{}
    targets = TA.requirements(shared)
    for actor in targets:
        who = actor['source_entity']
        jobs = sorted(actor['jobs'].values())
        views[who] = dict(format=T.VIEW,source_entity=who,shared_job_set=pins[TD.JOB],
                         jobs=jobs,raw=[pins[T.TR.raw_id(j)] for j in jobs],
                         provider_authorized=False,execution_authorized=False,production_release=False)
        pin = E.AD.pin(F.F.record(actor['output_id'],TA.DA.OBS_KIND))
        approvals[who] = dict(artifact=pin,decision=None)
    who = targets[0]['source_entity']
    observation = approvals[who]['artifact']
    gate = dict(gate=T.GATE,rule_version=T.RULE)
    finding = dict(verdict='FAIL',observed='inert rejection only')
    decision = dict(artifact=observation['id'],verdict='FAIL',evidence=[finding],**gate,
                    **{k:observation[k] for k in ('version','fp','sha256')})
    approvals[who]['decision'] = decision
    impact = dict(active_affected_stages=[],artifact_ids=[observation['id']],
                  atomic_output_ids=[observation['id']])
    failure = dict(category='HUMAN_REJECTED_RETAKE_REQUIRED',role='reviewer',artifact=observation,
                   verdict_sha256=T.RQ.MG.digest(decision),finding_sha256=T.RQ.MG.digest(finding),
                   impact=impact,impact_sha256=T.RQ.MG.digest(impact),**gate)
    before = dict(views=views,approvals=approvals)
    env,b,budget,flight,snapshot,_,_ = F.fixture()
    project = dict(project,name=b['project'])
    env['source'], = [p for p in shared['references'] if p['kind']=='data']
    b.update(id=TD.JOB,job_set=pins[TD.JOB],jobs=list(views[who]['jobs']))
    q = b['request']
    scope = q['scope']
    scope['source_refs'] = [E.AD.ref(p) for p in (b['job_set'],shared['work_order'],
                                                 shared['intent'],*shared['references'])]
    flight['scope_sha256'] = E.G.digest(scope)
    ledger = E.STORE.base_ledger(budget,scope)
    key = E.STORE.budget_key(ledger)
    all_jobs = [j['id'] for j in shared['jobs']]
    def attempt(jobs,n):
        work = E.AD.work_key(b['project'],b['job_set'],jobs,b['closure_sha256'],E.G.digest(scope),b['adapter'])
        return E.AD.attempt_id(work,n)
    old = attempt(all_jobs,1)
    # Only fields consumed by the read-only accounting projection. No signed
    # authorization, fabricated journal event or positive review is supplied.
    history = dict(project=b['project'],job_set=b['job_set'],jobs=all_jobs,source_event=b['source_event'],
                   adapter=b['adapter'],scope_sha256=E.G.digest(scope),closure_sha256=b['closure_sha256'],
                   reservation=dict(attempt_id=old,reserved_micro=1))
    ledger['rows'].append(dict(attempt_id=old,ordinal=1,reserved_micro=1,charged_micro=1,
        status='completed',charge_basis='provider-ledger',
        charge_evidence=E.AD.ref(F.F.record('inert-charge','provider-charge-attestation'))))
    snapshot['ledgers'][key] = ledger
    snapshot['attempts'][old] = dict(key=key,authorization=history,uncertain=False,
                                     terminal=dict(outcome='completed'))
    snapshot['head'] = E.G.digest(ledger)
    b['position'] = dict(store_head=snapshot['head'],ledger=deepcopy(ledger))
    b['attempt'] = 2 if len(targets)==1 else 1
    q.update(ordinal=2,attempt_id=attempt(b['jobs'],b['attempt']))
    return dict(project=project,shared=shared,before=before,after=deepcopy(before),failure=failure,
                envelope=env,body=b,budget=budget,flight=flight,snapshot=snapshot,now_ns=F.NOW)


class Tests(unittest.TestCase):
    home = D.Tests.home
    prepare = D.Tests.prepare
    prepared = D.Tests.prepared

    def test_held_rejection_preserves_issued_position(self):
        data = fixture(self,D.F.A)
        args = {k:data[k] for k in ('project','shared','before','after','envelope','snapshot','now_ns')}
        snapshot = args['snapshot']
        old, = snapshot['attempts']
        historical = args['published'] = deepcopy(data['body'])
        historical.update(attempt=1,jobs=[j['id'] for j in args['shared']['jobs']])
        historical['position'].update(store_head=PC.digest('issued'))
        historical['position']['ledger']['rows'].clear()
        historical['request'].update(attempt_id=old,ordinal=1,quote_micro=1)
        snapshot['attempts'][old]['request_sha256'] = E.G.digest(historical['request'])
        saved = deepcopy(args)
        report = RI._proposal(**args)
        self.assertEqual(args,saved)
        self.assertEqual(report['status'],'HELD')
        self.assertIsNone(report['next_project'])
        self.assertEqual(report['retake']['jobs'],data['body']['jobs'])
        self.assertFalse(report['retake']['resume_eligible'])
        self.assertFalse(set(report['retake']) & {'decision','views','request','approval','attempt_id'})
        self.assertTrue(all(report[k] is False for k in ('provider_authorized','execution_authorized',
            'executed_next_graph','release_authorized','production_ready','media_authorized')))
        who,other = args['before']['views']
        for change in (
                lambda d:d['after']['approvals'][other]['artifact'].update(version=2),
                lambda d:d['after']['views'][who]['raw'].pop(),
                lambda d:d['published']['position'].update(store_head=d['snapshot']['head']),
                lambda d:d['snapshot']['attempts'][old].update(request_sha256=PC.digest('replaced')),
                lambda d:d['envelope'].update(max_job_micro=1),
                lambda d:d['snapshot']['attempts'][old].update(terminal=None),
                lambda d:d['published']['jobs'].pop()):
            bad = deepcopy(args)
            change(bad)
            with self.subTest(line=change.__code__.co_firstlineno),self.assertRaises(ValueError):
                RI._proposal(**bad)
        # An unsigned proposal never qualifies for the live handoff.
        plan = dict(actor_views=args['before']['views'],measurements=TA.requirements(args['shared']))
        held = RI.after_actor_check(None,args['project'],None,None,None,[],None,plan)
        self.assertEqual(held['status'],'HELD')
        self.assertNotIn('retake',held)

    def test_new_attempt_only_for_rejected_actor(self):
        data = fixture(self,D.F.A)
        saved = deepcopy(data)
        result = T.check(**data)
        self.assertEqual(saved,data)
        who,other = data['before']['views']
        self.assertEqual((result['source_entity'],result['jobs']),(who,data['before']['views'][who]['jobs']))
        self.assertEqual(result['status'],'HELD')
        self.assertFalse(any(result[k] for k in ('provider_authorized','execution_authorized',
                                                 'production_release','release_authorized')))
        self.assertNotIn(result['attempt_id'],data['snapshot']['attempts'])
        for change in (
                lambda d:d['after']['views'][other]['raw'][0].update(version=2),
                lambda d:d['after']['approvals'][other].update(decision={'verdict':'FAIL'}),
                lambda d:d['after']['views'].pop(other),
                lambda d:d['after']['views'][who].update(execution_authorized=True),
                lambda d:d['body']['jobs'].pop(),
                lambda d:d['body']['jobs'].extend(d['before']['views'][other]['jobs']),
                lambda d:d['body'].update(jobs=d['before']['views'][other]['jobs']),
                lambda d:d['failure'].update(finding_sha256=PC.digest('other')),
                lambda d:d['failure'].update(artifact=d['before']['approvals'][other]['artifact']),
                lambda d:d['envelope'].update(max_job_micro=3),
                lambda d:d['body']['request'].update(attempt_id=next(iter(d['snapshot']['attempts']))),
                lambda d:next(iter(d['snapshot']['attempts'].values())).update(uncertain=True),
                lambda d:next(iter(d['snapshot']['attempts'].values()))['authorization']['jobs'].pop()):
            bad = deepcopy(data)
            change(bad)
            with self.subTest(line=change.__code__.co_firstlineno),self.assertRaises(ValueError):
                T.check(**bad)
        # Matching both snapshots cannot hide a swap or an attempt to execute.
        for change in (lambda d:d['views'][other]['raw'].reverse(),
                       lambda d:d['views'][other].update(provider_authorized=True),
                       lambda d:d['views'][who]['shared_job_set'].update(version=True),
                       lambda d:d['approvals'][who].update(decision=None)):
            bad = deepcopy(data)
            change(bad['before'])
            bad['after'] = deepcopy(bad['before'])
            with self.subTest(line=change.__code__.co_firstlineno),self.assertRaises(ValueError):
                T.check(**bad)
        impact = data['failure']['impact']
        impact['artifact_ids'].append(data['before']['approvals'][other]['artifact']['id'])
        data['failure']['impact_sha256'] = T.RQ.MG.digest(impact)
        with self.assertRaises(ValueError):
            T.check(**data)

        # The cap is per job, including previous failed attempts under
        # different work keys. Here the accounting comparison ran above.
        attempts = data['snapshot']['attempts']
        original, = attempts.values()
        for n in range(3):
            failed = deepcopy(original)
            failed['authorization'].update(adapter='previous-'+str(n),jobs=result['jobs'])
            failed['terminal']['outcome'] = 'failed'
            attempts['failed-'+str(n)] = failed
        with self.assertRaisesRegex(ValueError,'retake limit exhausted'):
            T._history(data['snapshot'],data['body'],set(original['authorization']['jobs']))

    def test_completed_identical_single_actor_cannot_repeat(self):
        data = fixture(self,D.F.B)
        self.assertEqual(len(data['before']['views']),1)
        with self.assertRaisesRegex(ValueError,'work already completed'):
            T.check(**data)


if __name__=='__main__':
    unittest.main()
