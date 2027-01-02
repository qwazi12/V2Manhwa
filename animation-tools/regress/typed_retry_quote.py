"""Inert proposal terms and accounting metadata. No signers, live journal or worker."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_cast_retake as F
from studio import typed_retry_quote as Q

G,E,AD = Q.G,Q.E,Q.AD


def fixture(test,scenes):
    data = F.fixture(test,scenes)
    b = data['body']
    snapshot = data['snapshot']
    aid, = snapshot['attempts']
    old = snapshot['attempts'][aid]
    old['authorization']['reservation']['ordinal'] = 1
    old['terminal']['receipt_sha256'] = G.digest('inert terminal')
    ledger = snapshot['ledgers'][old['key']]
    ledger['rows'][0].update(credit_units=1,quota_units=2)
    b['position']['ledger'] = deepcopy(ledger)
    who = next(iter(data['before']['views']))
    for cast in (data['before'],data['after']):
        cast['approvals'][who]['decision'].update(event='inert-rejection',time=E._stamp(data['now_ns']-1))
    original = deepcopy(b)
    original.update(attempt=1,jobs=old['authorization']['jobs'])
    original['position'].update(store_head=G.digest('prior position'))
    original['position']['ledger']['rows'].clear()
    original['request'].update(attempt_id=aid,ordinal=1,quote_micro=1)
    old['request_sha256'] = old['authorization']['provider_request_sha256'] = G.digest(original['request'])
    key = AD.work_key(b['project'],b['job_set'],b['jobs'],b['closure_sha256'],
                      G.digest(b['request']['scope']),b['adapter'])
    b.update(attempt=2)
    b['request'].update(attempt_id=AD.attempt_id(key,2))
    settle = dict(kind='SETTLE',time_ns=data['now_ns']-2,hash=G.digest('inert settlement'),
                  body=dict(attempt_id=aid,status='completed',
                            terminal_evidence_sha256=old['terminal']['receipt_sha256']))
    data.update(published=original,journal=dict(identity=dict(project=b['project']),mode='live',
                                               head=snapshot['head'],events=[settle]))
    return data


def scope(d):
    return Q._scope(**{k:d[k] for k in ('project','shared','before','after','envelope','published',
                                        'journal','snapshot')})


def check(d,binding):
    return Q._check(binding,scope(d),**{k:d[k] for k in ('published','envelope','body','budget','flight',
                                                         'snapshot','now_ns')})


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare
    prepared = F.Tests.prepared

    def test_separate_work_never_ordinary_replay(self):
        for scenes in (F.D.F.A,F.D.F.B):
            data = fixture(self,scenes)
            saved = deepcopy(data)
            binding = scope(data)
            self.assertIsNone(check(data,binding))
            self.assertEqual(data,saved)
            self.assertEqual(binding['attempt'],2)
            self.assertNotIn(binding['attempt_id'],data['snapshot']['attempts'])
            self.assertNotEqual(binding['attempt_id'],data['body']['request']['attempt_id'])
            self.assertEqual(binding['jobs'],data['body']['jobs'])
            if len(data['before']['views'])==1:
                with self.assertRaisesRegex(ValueError,'work already completed'):
                    E.I._position(data['body'],data['snapshot'])
            else:
                with self.assertRaises(ValueError):
                    Q.R.TD.subject(data['project'],data['shared'],binding['jobs'])

    def test_quote_request_only_binds_the_observation(self):
        from regress import provider_quote_input as original
        from studio import independent_reviewer as reviewer
        from types import SimpleNamespace
        data = fixture(self,F.D.F.B)
        b = data['body']
        env = data['envelope']
        source = F.F.fixture()[5]['source']
        job = dict(b['job_set'],draft=False)
        pos = b['position']
        packet = F.F.terms(env,b)
        packet.update(budget=original.document(data['budget'],'owner','label','budget'),
                      preflight=original.document(data['flight'],'observer','other','flight'))
        quote = dict(format=Q.Q.RULES,project=b['project'],source_scope_sha256=b['source_scope_sha256'],
                     envelope_event='original-envelope',packet=packet)
        args = {k:data[k] for k in ('project','shared','before','after','envelope','published',
                                    'journal','snapshot','now_ns')}
        args.update(job=job,source=source,decision=dict(event=quote['envelope_event']))
        item,rows = Q.review_terms(quote,**args)
        pin = scope(data)['observation']
        self.assertEqual(item['artifact'],pin)
        self.assertEqual(item['request_sha256'],G.digest(rows[0]['input']))
        self.assertEqual(rows[0]['input']['binding'],scope(data))
        m = SimpleNamespace(project=b['project'],d=dict(source=source,scope_id='test',
                            artifacts={pin['id']:dict(pin,draft=False)}))
        group = reviewer.groups(m,[item])
        self.assertIn(dict(item,role='reviewer'),group['actions'][reviewer.REVIEW])
        self.assertFalse(group['approved'] or group['release'] or group['provider_authorized'])
        with self.assertRaises(ValueError):
            reviewer.groups(m,[item,item])
        for edit in (dict(attempt=1),dict(jobs=[G.digest('other')]),
                     dict(store_head=G.digest('other')),dict(ledger=dict(pos['ledger'],rows=[]))):
            with self.assertRaises(ValueError):
                Q.review_terms(dict(quote,packet=dict(packet,**edit)),**args)
        with self.assertRaises(ValueError):
            Q.review_terms(dict(quote,envelope_event='different'),**args)

    def test_reject_swapped_missing_duplicate_and_stale(self):
        data = fixture(self,F.D.F.A)
        binding = scope(data)
        who,other = data['before']['views']
        approval = data['before']['approvals'][who]
        v,pin = approval['decision'],approval['artifact']
        # Metadata filtering is not signature verification.
        item = dict(artifact=pin['id'],gate=Q.GATE,rule_version=Q.RULES,verdict='PASS',
                    evidence=[dict(input=dict(binding=binding))],
                    **{k:pin[k] for k in ('version','fp','sha256')})
        self.assertIsNone(Q._one([v],pin,v))
        with self.assertRaisesRegex(ValueError,'missing signed retry quote'):
            Q._evidence(Q._one([v,item],pin,v))
        for rows in ([item,item],[dict(item,version=2)],[dict(item,verdict='FAIL')],
                     [item,dict(item,artifact='other')],[dict(item,rule_version=Q.Q.RULES)]):
            with self.assertRaises(ValueError):
                Q._one(rows,pin,v)
        for edit in (dict(rejection_event='different'),dict(attempt=1),dict(attempt=True),
                     dict(work_sha256=G.digest('foreign')),dict(settlement_sha256=G.digest('other')),
                     dict(attempt_id=binding['original_attempt']),dict(source_entity=other),
                     dict(jobs=data['before']['views'][other]['jobs']),dict(store_head=G.digest('stale'))):
            with self.subTest(field=list(edit)),self.assertRaises(ValueError):
                check(data,dict(binding,**edit))
        for change in (
                lambda d:d['before']['approvals'][who].update(decision=None),
                lambda d:d['after']['views'][other]['raw'].pop(),
                lambda d:d['after']['approvals'][other]['artifact'].update(version=2),
                lambda d:d['body'].update(jobs=d['before']['views'][other]['jobs']),
                lambda d:d['body']['jobs'].pop(),
                lambda d:d['journal']['events'][0].update(hash=G.digest('different')),
                lambda d:d['journal']['events'][0]['body'].update(status='failed'),
                lambda d:d['published']['jobs'].pop()):
            bad = deepcopy(data)
            change(bad)
            with self.subTest(line=change.__code__.co_firstlineno),self.assertRaises(ValueError):
                check(bad,binding)
        bad = deepcopy(data)
        for k in ('before','after'):
            bad[k]['approvals'][who]['decision'] = None
        with self.assertRaisesRegex(ValueError,'one exact rejected actor'):
            scope(bad)

    def test_no_count_budget_or_handoff_reset(self):
        data = fixture(self,F.D.F.B)
        binding = scope(data)
        aid = binding['original_attempt']
        for change in (
                lambda d:d['body'].update(attempt=1),
                lambda d:d['body']['position']['ledger']['rows'].clear(),
                lambda d:d['body']['position'].update(store_head=G.digest('changed')),
                lambda d:d['body']['request'].update(ordinal=1),
                lambda d:d['budget'].update(max_attempts=4),
                lambda d:d['budget'].update(max_total_micro=1000),
                lambda d:d['snapshot']['attempts'][aid].update(uncertain=True),
                lambda d:d['snapshot']['attempts'][aid]['terminal'].update(outcome='timeout'),
                lambda d:d['snapshot']['attempts'][aid]['terminal'].update(outcome='cap')):
            bad = deepcopy(data)
            change(bad)
            with self.subTest(line=change.__code__.co_firstlineno),self.assertRaises(ValueError):
                check(bad,binding)
        bad = deepcopy(data)
        bad['envelope']['max_job_micro'] = 3
        with self.assertRaisesRegex(ValueError,'job spending limit'):
            check(bad,scope(bad))
        bad = deepcopy(data)
        bad['body']['position']['ledger']['rows'][0]['quota_units'] = 3
        bad['snapshot']['ledgers'][binding['budget_key']]['rows'][0]['quota_units'] = 3
        with self.assertRaisesRegex(ValueError,'insufficient signed cumulative'):
            check(bad,binding)
        # Even a failed subsequent attempt on this cast cannot reuse the event.
        bad = deepcopy(data)
        prior = deepcopy(bad['snapshot']['attempts'][aid])
        prior['authorization']['reservation'].update(ordinal=2,attempt_id=binding['attempt_id'])
        prior['terminal'].update(outcome='failed')
        bad['snapshot']['attempts'][binding['attempt_id']] = prior
        with self.assertRaisesRegex(ValueError,'already consumed'):
            scope(bad)


if __name__=='__main__':
    unittest.main()
