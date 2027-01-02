"""Unsigned metadata only. No store, executor or signing operations."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]

from regress import typed_settled_replay as fixture
from studio import typed_reserved_replay as R

STORE, G, NOW = R.STORE, R.G, fixture.NOW


def journal():
    """Add the full issued and reserved decision shapes to the inert scan fixture."""
    doc,body,auth,guards,_ = fixture.rows()
    q, pos = body['request'],body['position']
    _,binding,_,budget = fixture.metadata()
    delta = q['timeout_ms'] * 10**6
    auth.pop('authorization_sha256')
    auth['issued_ns'] = NOW-1
    auth['reservation']['deadline_ns'] = NOW-1+delta
    auth.update(version=STORE.AUTH, inputs=[STORE.AD.pin(binding['records']['selected'])],
                executable_sha256=q['scope']['executable_sha256'],command_sha256=q['scope']['command_sha256'],
                budget=dict(id=budget['id'],version=1,sha256=G.digest(budget),
                            preflight_sha256=G.digest('flight'),readiness_sha256=G.digest('ready'),
                            signed_events=['budget','flight','ready'],trust_sha256=G.digest('untrusted')))
    auth['authorization_sha256'] = STORE.sha(auth)
    b = auth['budget']
    issued = dict(format='provider-decision-1',version=1,guard=G.VERSION,status='ELIGIBLE_TO_RESERVE',
                  production_blocking=True,may_launch=False,may_reserve=True,fixture=False,
                  provider_invoked=False,actual_charge='NOT_INVOKED',inputs=guards,
                  provider=q['scope']['provider'],project=body['project'],attempt_id=q['attempt_id'],
                  scope_sha256=auth['scope_sha256'],request_sha256=guards['request'],
                  budget_id=b['id'],budget_version=b['version'],budget_sha256=b['sha256'],
                  preflight_sha256=b['preflight_sha256'],readiness_sha256=b['readiness_sha256'],
                  signed_events=b['signed_events'],trust_sha256=b['trust_sha256'],
                  reservation=auth['reservation'],counters=dict(prior_spent_micro=0,
                  active_reserved_micro=0,active_attempts=0,prior_quota_units=0,prior_credit_units=0))
    reserved = deepcopy(issued)
    reserved['reservation']['deadline_ns'] = NOW+delta
    reserved[R.E.STAMP] = G.digest('envelope')
    events = doc['events']
    events[0]['body'].update(issued_decision=deepcopy(issued),provider_decision=reserved,
                             authorization=deepcopy(auth))
    head = pos['store_head']
    for n,event in enumerate(events):
        event['prev'] = head
        event['body']['provider_ledger']['rows'][0]['deadline_ns'] = NOW-1+delta
        if 1 <= n <= 3:
            evidence = event['body']['evidence']
            evidence['authorization_sha256'] = auth['authorization_sha256']
            if n == 1:
                evidence.update(deadline_ns=NOW-1+delta,reservation_event_sha256=head)
            if n == 3:
                evidence['process_sha256'] = STORE.sha(events[2]['body']['evidence'])
        event.pop('hash')
        head = event['hash'] = STORE.sha(event)
    doc['head'] = head
    return doc,body,auth,guards


def partial(doc,n):
    return dict(doc,head=doc['events'][n-1]['hash'],events=doc['events'][:n])


class Tests(unittest.TestCase):
    def test_exact_prior_at_every_phase_no_fresh_use(self):
        doc,body,auth,guards = journal()
        original = deepcopy((doc,body,auth,guards))
        for n,phase in enumerate(R.PHASES,1):
            with self.subTest(phase=phase):
                short = partial(doc,n)
                current = fixture.scan(short)
                prior, actual = R._cut(short,current,body,auth,guards)
                self.assertEqual(actual,phase)
                self.assertEqual(prior,fixture.metadata()[2])
                with self.assertRaises(ValueError):
                    R.I._position(body,current)
        self.assertEqual((doc,body,auth,guards),original)

    def test_environment_claims_cannot_be_inferred(self):
        doc,body,auth,guards = journal()
        current = fixture.scan(doc)
        for flags in (dict(plate=True),dict(plate=True,cel=True),dict(plate=1),dict(cel=True)):
            with self.subTest(flags=flags), self.assertRaises(ValueError):
                R._cut(doc,current,body,auth,guards,**flags)

    def test_changed_reservation_or_stale_head(self):
        doc,body,auth,guards = journal()
        now = fixture.scan(doc)
        for k in guards:
            with self.subTest(guard=k),self.assertRaises(ValueError):
                R._cut(doc,now,body,auth,dict(guards,**{k:G.digest('foreign')}))
        with self.assertRaises(ValueError):
            R._cut(doc,fixture.scan(partial(doc,2)),body,auth,guards)
        b = deepcopy(body)
        b['position']['store_head'] = now['head']
        with self.assertRaises(ValueError):
            R._cut(doc,now,b,auth,guards)
        with self.assertRaises(ValueError):
            R._cut(doc,now,dict(body,source_event='elsewhere'),auth,guards)

    def test_chain_valid_conflicting_guard_decisions(self):
        for field,value in (('status','BLOCKED'),('may_launch',True),('may_reserve',False),
                            ('fixture',True),('budget_version',True),('guard','wrong'),
                            ('provider_invoked',True),('trust_sha256',G.digest('foreign')),
                            ('code','refusal'),('signed_events',[]),('inputs',{})):
            doc,body,auth,guards = journal()
            short = partial(doc,1)
            first, = short['events']
            first['body']['issued_decision'][field] = value
            first.pop('hash')
            short['head'] = first['hash'] = STORE.sha(first)
            current = fixture.scan(short)
            with self.subTest(field=field),self.assertRaises(ValueError):
                R._cut(short,current,body,auth,guards)

    def test_changed_deadline_or_uncertain_terminal(self):
        for n in (1,4):
            doc,body,auth,guards = journal()
            short = partial(doc,n)
            last = short['events'][-1]
            if n == 1:
                last['body']['provider_decision']['reservation']['deadline_ns'] += 1
            else:
                last['body']['evidence']['outcome'] = 'unknown'
            last.pop('hash')
            short['head'] = last['hash'] = STORE.sha(last)
            current = fixture.scan(short)
            with self.assertRaises(ValueError):
                R._cut(short,current,body,auth,guards)

    def test_no_fallback_when_settlement_is_registered(self):
        from studio import typed_design_requests as TD, provider_settlement_stage as PBS
        doc,body,_,_ = journal()
        rid = 'shared'
        sid = PBS._ids(TD.ROLE,rid)[PBS.SETTLEMENT]
        m = SimpleNamespace(path='inert',d={'artifacts':{sid:{'draft':True}}})
        p = {}
        args = m,p,TD.JOB,[TD.JOB],dict(body,id=TD.JOB),rid,fixture.scan(doc)
        with self.assertRaises(ValueError):
            R.pending(*args)
        with TD.PRQ._published_check(m,p):
            self.assertIsNone(R.pending(*args))
            with self.assertRaises(ValueError):
                R.pending(m,{},*args[2:])
        with self.assertRaises(ValueError):
            R.pending(*args)


if __name__ == '__main__':
    unittest.main()
