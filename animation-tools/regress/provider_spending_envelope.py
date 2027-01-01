"""Pure made-up limits, detached quote shapes and in-memory accounting only.

No signing, trust reads, private files, provider evidence, store operations,
worker, media, real money or activation. A comparison is never a reservation.
"""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
import gateset
from regress import provider_request_input as F
from studio import provider_spending_envelope as E

G,AD,STORE,NOW = F.G,F.AD,F.STORE,F.NOW


def fixture(design=True):
    body,binding,snapshot,budget = F.metadata(design)
    root = F.record('src:story.txt','data')
    source = binding['source']
    source.update(authorised=True,by='owner-label',key_id='inert-owner-id',time=E._stamp(NOW-2_000_000_000))
    source['scope']['identity'] = dict(project=body['project'])
    body['source_scope_sha256'] = G.digest(source['scope'])
    scope = body['request']['scope']
    envelope = dict(format=E.RULES,project=body['project'],issued_ns=NOW-1_000_000_000,
                    expires_ns=NOW+10_000_000_000,source=AD.pin(root),currency='USD',
                    max_total_micro=8,max_job_micro=4,source_event=source['event'],
                    source_scope_sha256=body['source_scope_sha256'],
                    allowed=[dict(provider=scope['provider'],model=scope['model'])])
    flight = dict(format='provider-preflight-1',id='test-preflight',version=1,project=body['project'],
                  issued_ns=NOW-1,expires_ns=NOW+5_000_000_000,scope_sha256=G.digest(scope),
                  provider=scope['provider'],auth='verified-approved-broker',billing='broker-exact-charge-cap',
                  overage_disabled=True,credits_disabled=False,quota_unit=body['quota_unit'],
                  remaining_units=2,remaining_credits=1,max_charge_micro=3,availability='available',
                  evidence_refs=[AD.ref(F.record(k,k)) for k in E.I.PDR.EVIDENCE[:3]])
    return envelope,body,budget,flight,snapshot,binding,root


def terms(env,b):
    return dict(format=E.PACKET,job_set=b['job_set'],jobs=b['jobs'],adapter=b['adapter'],
                attempt=b['attempt'],issued_ns=b['issued_ns'],expires_ns=b['expires_ns'],
                timeout_ms=b['request']['timeout_ms'],quota_units=b['request']['quota_units'],
                credit_units=b['request']['credit_units'],store_head=b['position']['store_head'],
                ledger=b['position']['ledger'],envelope_sha256=G.digest(env),
                source_event=b['source_event'],owner_art_event=b['owner_art_event'],
                budget=None,preflight=None)


def prior(snapshot,jobs,amount,*,pending=False):
    """Accounting projection only. No signature, durable event or execution record."""
    snapshot = deepcopy(snapshot)
    n = str(len(snapshot['attempts'])+1)
    ledger = dict(project='metadata',budget_id='other-'+n,budget_version=1,
                  budget_sha256=G.digest(['budget',n]),scope_sha256=G.digest(['scope',n]))
    key = STORE.budget_key(ledger)
    aid = 'old-'+n
    row = dict(attempt_id=aid,ordinal=1,reserved_micro=amount,charged_micro=None if pending else amount,
               status='reserved' if pending else 'failed',charge_basis='pending' if pending else 'provider-ledger',
               charge_evidence=None if pending else AD.ref(F.record('old-charge','provider-charge-attestation')))
    snapshot['ledgers'][key] = dict(ledger,rows=[row])
    snapshot['attempts'][aid] = dict(key=key,uncertain=False,terminal=None if pending else dict(outcome='failed'),
        authorization=dict(jobs=jobs,project='metadata',reservation=dict(attempt_id=aid,reserved_micro=amount)))
    snapshot['head'] = G.digest([snapshot['head'],n])
    return snapshot


class Tests(unittest.TestCase):
    def test_project_start_only(self):
        from studio import independent_reviewer as R, production_contract as PC
        env,b,_,_,_,f,root = fixture()
        item = E.conditional_item(env,NOW)
        m = SimpleNamespace(project=b['project'],d=dict(artifacts={root['id']:root},source=f['source'],scope_id='scope'))
        group = R.groups(m,[item])
        self.assertEqual(group['actions'][R.START],[dict(item,role='owner')])
        self.assertIn(E.GATE,PC.OWNER_FLOOR)
        self.assertNotIn(b['id'],m.d['artifacts'])
        self.assertFalse(group['approved'] or group['provider_authorized'] or group['release'])
        self.assertNotEqual(item,E.conditional_item(dict(env,max_job_micro=3),NOW))
        with self.assertRaises(ValueError):R.groups(m,[item,item])

    def test_missing_invalid_or_extra_limits(self):
        env = fixture()[0]
        for field in E.FIELDS.split():
            bad = deepcopy(env)
            del bad[field]
            with self.subTest(missing=field),self.assertRaises(ValueError):E.check_shape(bad,NOW)
        for patch in (dict(jobs=['future']),dict(issued_ns=NOW+1),dict(expires_ns=NOW),dict(currency='other'),
                      dict(max_job_micro=0),dict(max_job_micro=True),dict(max_total_micro=8.0),
                      dict(max_job_micro=9),dict(allowed=[]),dict(allowed=env['allowed']*2),
                      dict(allowed=[dict(provider='unknown',model='x')]),
                      dict(allowed=[dict(provider='codex',model='*')])):
            with self.subTest(patch=patch),self.assertRaises(ValueError):E.check_shape(dict(env,**patch),NOW)

    def test_owner_source_and_project(self):
        env,b,_,_,_,f,root = fixture()
        source = f['source']
        decision = dict(by=source['by'],key_id=source['key_id'],event='envelope',time=E._stamp(NOW),
                        evidence=E.evidence(env,NOW))
        E._source(env,source,root,decision,NOW)
        for patch in (dict(by='reviewer'),dict(key_id='other'),dict(event=source['event']),
                      dict(time=E._stamp(NOW+1_000_000_000)),dict(evidence=[])):
            with self.assertRaises(ValueError):E._source(env,source,root,dict(decision,**patch),NOW)
        for patch in (dict(authorised=False),dict(event='changed'),dict(scope=dict(identity=dict(project='other')))):
            with self.assertRaises(ValueError):E._source(env,dict(source,**patch),root,decision,NOW)
        with self.assertRaises(ValueError):E._source(env,source,dict(root,version=2),decision,NOW)
        with self.assertRaises(ValueError):E.automatic(None,{},b['id'],[],None)
        with self.assertRaises(ValueError):E.automatic(SimpleNamespace(),{},b['id'],[],terms(env,b))

    def test_exact_automatic_fields(self):
        for design in (True,False):
            env,b,budget,flight,s,f,_ = fixture(design)
            packet = terms(env,b)
            def build(q):
                return E._assemble(q,env,budget,flight,f['job'],f['source'],f['art'],f['rows'],f['closure'])
            before = deepcopy((packet,s,budget,flight))
            candidate = build(packet)
            self.assertEqual(candidate,b)
            self.assertIsNone(E.check_job(env,candidate,budget,flight,s,NOW))
            self.assertEqual((packet,s,budget,flight),before)
            for name in E.TERMS.split():
                bad = deepcopy(packet)
                del bad[name]
                with self.subTest(missing=name),self.assertRaises(ValueError):build(bad)
            for changes in (dict(job_set=dict(b['job_set'],id='other')),dict(quote_micro=0),
                            dict(owner_art_event='other'),dict(envelope_sha256=G.digest('other')),
                            dict(issued_ns=NOW-10),dict(attempt=True)):
                with self.assertRaises(ValueError):build(dict(packet,**changes))

    def test_receipt_replay_binds_same_price_replacement(self):
        env,b,budget,flight,s,_,_ = fixture()
        docs = dict(budget=budget,preflight=flight)
        packet = dict(terms(env,b),**docs)
        E._replay(packet,b,env,docs)
        self.assertEqual(E.input_digest(b,None),G.digest(b))
        pin = E.input_digest(b,packet)
        for changes in (dict(preflight=dict(flight,id='same-price-other-quote')),
                        dict(budget=dict(budget,id='another-budget')),
                        dict(issued_ns=NOW),dict(attempt=True),dict(store_head=G.digest('next'))):
            replacement = dict(packet,**changes)
            self.assertNotEqual(E.input_digest(b,replacement),pin)
            with self.assertRaises(ValueError):E._replay(replacement,b,env,docs)
        with self.assertRaises(ValueError):E._replay(None,b,env,docs)
        self.assertEqual(s['head'],packet['store_head'])

    def test_pair_scope_and_expiry(self):
        env,b,budget,flight,s,_,_ = fixture()
        mixed = [dict(provider='codex',model=env['allowed'][0]['model']),
                 dict(provider=env['allowed'][0]['provider'],model='another')]
        for patch in (dict(allowed=mixed),dict(max_job_micro=2),dict(expires_ns=NOW+1),
                      dict(source_event='other'),dict(source_scope_sha256=G.digest('other')),dict(project='other')):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                E.check_job(dict(env,**patch),b,budget,flight,s,NOW)

    def test_quote_substitution_or_unavailable(self):
        env,b,budget,flight,s,_,_ = fixture()
        for patch in (dict(max_charge_micro=2),dict(max_charge_micro=4),dict(max_charge_micro=True),
                      dict(availability='unavailable'),dict(provider='codex'),dict(scope_sha256=G.digest('other')),
                      dict(expires_ns=NOW+1),dict(overage_disabled=False),dict(credits_disabled=True),
                      dict(remaining_credits=0),dict(remaining_units=1),dict(evidence_refs=[]),
                      dict(quota_unit='tokens'),dict(billing='unknown')):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                E.check_job(env,b,budget,dict(flight,**patch),s,NOW)
        with self.assertRaises(ValueError):E.check_job(env,b,dict(budget,version=2),flight,s,NOW)

    def test_cross_budget_cap_and_same_job_retries(self):
        env,b,budget,flight,s,_,_ = fixture()
        other = [G.digest('different job')]
        for jobs,amount,ok in ((other,5,True),(other,6,False),(b['jobs'],1,True),
                               (b['jobs'],2,False),(b['jobs']+other,2,False)):
            live = (prior(prior(s,[G.digest('another job')],3),jobs,amount-3)
                    if amount>4 else prior(s,jobs,amount))
            request = dict(b,position=dict(b['position'],store_head=live['head']))
            with self.subTest(amount=amount,jobs=jobs):
                if ok:E.check_job(env,request,budget,flight,live,NOW)
                else:
                    with self.assertRaises(ValueError):E.check_job(env,request,budget,flight,live,NOW)
        batch = prior(s,b['jobs']+other,2)
        total,per_job = E._usage(batch,b['project'],b['jobs']+other)
        self.assertEqual(total,2)
        self.assertEqual(dict(per_job),{b['jobs'][0]:2,other[0]:2})

    def test_two_jobs_one_head(self):
        env,b,budget,flight,s,_,_ = fixture()
        E.check_job(env,b,budget,flight,s,NOW)
        contender = prior(prior(s,[G.digest('old')],3),[G.digest('other')],3,pending=True)
        total,_ = E._usage(contender,b['project'],b['jobs'])
        self.assertEqual(total,6)
        with self.assertRaises(ValueError):E.check_job(env,b,budget,flight,contender,NOW)
        # Even a fresh head cannot let a second job reuse the same money.
        now = dict(b,position=dict(b['position'],store_head=contender['head']))
        with self.assertRaisesRegex(ValueError,'project spending limit'):
            E.check_job(env,now,budget,flight,contender,NOW)
        settled = prior(s,[G.digest('other')],1)
        with self.assertRaisesRegex(ValueError,'stale journal head'):
            E.check_job(env,b,budget,flight,settled,NOW)
        settled['attempts']['old-1']['uncertain'] = True
        with self.assertRaises(ValueError):E._usage(settled,b['project'],b['jobs'])

    def test_pin_cannot_be_replaced_or_extended(self):
        env,b,_,_,s,_,_ = fixture()
        d = dict(mode='live',head=s['head'],identity=dict(project=b['project']),events=[])
        decision = dict(event='owner-event',by='owner-label',key_id='inert-owner-id')
        token = E._journal_stamp(d,s,s['head'],env,decision)
        live = prior(s,b['jobs'],1)
        event = dict(kind='RESERVE',body=dict(provider_decision={E.STAMP:token}))
        doc = dict(d,head=live['head'],events=[event])
        self.assertEqual(E._journal_stamp(doc,live,live['head'],env,decision),token)
        for bad in (dict(env,max_total_micro=9),dict(env,expires_ns=env['expires_ns']+1)):
            with self.assertRaises(ValueError):E._journal_stamp(doc,live,live['head'],bad,decision)
        with self.assertRaises(ValueError):E._journal_stamp(doc,live,s['head'],env,decision)
        with self.assertRaises(ValueError):E._journal_stamp(doc,live,live['head'],env,dict(decision,event='other'))
        event['body']['provider_decision'].clear()
        with self.assertRaises(ValueError):E._journal_stamp(doc,live,live['head'],env,decision)


if __name__=='__main__':
    unittest.main()
