"""Data-only quote comparisons. All identities and documents are inert labels.

No signing or signature verification, account, trust, journal or file lookup,
worker execution, provider or reservation. No fixture passes a live boundary.
"""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import provider_spending_envelope as F
from regress.provider_request_input import record
from studio import provider_quote_input as Q

G,E,NOW = Q.G,Q.E,F.NOW


def document(body,signer,label,event):
    return dict(body=body,signer=signer,key_id=label,event=event,signature='inert unsigned fixture')


def fixture(design=True):
    env,b,budget,flight,s,f,_ = F.fixture(design)
    source = f['source']
    grant = dict(by=source['by'],key_id=source['key_id'],event='limit',time=E._stamp(env['issued_ns']))
    art = dict(grant,event=b['owner_art_event'],time=E._stamp(NOW-1))
    job = f['job']
    packet = dict(F.terms(env,b),
                  budget=document(budget,source['by'],source['key_id'],'budget'),
                  preflight=document(flight,'independent-check','checker-label','preflight'))
    value = dict(format=Q.RULES,project=b['project'],source_scope_sha256=b['source_scope_sha256'],
                 envelope_event=grant['event'],packet=packet)
    v = dict(by='schedule-reviewer',key_id='schedule-label',time=E._stamp(NOW),event='quote',
             gate=Q.GATE,rule_version=Q.RULES,verdict='PASS',evidence=Q.evidence(value,job,source,NOW))
    return dict(v=v,job=job,source=source,envelope=env,grant=grant,art=art,
                local_ids=set(f['records']),now_ns=NOW),b,f,s


def current():
    data,_,_,_ = fixture()
    first = Q._binding(**data)['preflight']
    refs = [Q.AD.ref(record('current-'+k,k)) for k in Q.PA.KINDS]
    live = dict(first['body'],id='current-preflight',issued_ns=NOW,evidence_refs=refs)
    last = document(live,'account-verifier','late-label','current-event')
    obs = dict(by='account-observer',key_id='observer-label',event='observation',time=E._stamp(NOW),
               evidence=[dict(input=dict(issued_ns=NOW))])
    return first,last,data['v'],obs


def manifest(rows):
    return SimpleNamespace(verdict=lambda job,gate:rows.get((job,gate)))


class Tests(unittest.TestCase):
    def test_exact_ordinary_request_inputs(self):
        for design in (True,False):
            data,b,f,s = fixture(design)
            before = deepcopy(data)
            p = Q._binding(**data)
            budget,flight = p['budget']['body'],p['preflight']['body']
            assembled = E._assemble(p,data['envelope'],budget,flight,f['job'],f['source'],
                                    f['art'],f['rows'],f['closure'])
            self.assertEqual(assembled,b)
            E.check_job(data['envelope'],assembled,budget,flight,s,NOW)
            Q._usage(assembled,budget)
            E._replay(p,b,data['envelope'],dict(budget=p['budget'],preflight=p['preflight']))
            self.assertEqual(data,before)
            with self.assertRaises(ValueError):Q.verified(SimpleNamespace(),{},b['id'],list(f['records']))

    def test_quote_is_independent_review_only(self):
        from studio import independent_reviewer as R, production_contract as PC
        data,b,_,_ = fixture()
        job,source = data['job'],data['source']
        value = Q._value(data['v'])
        item = Q.conditional_item(value,job,source,NOW)
        m = SimpleNamespace(project=b['project'],d=dict(artifacts={job['id']:job},source=source,scope_id='scope'))
        roster = R.groups(m,[item])
        self.assertIn(Q.GATE,PC.REVIEWER_FLOOR)
        self.assertEqual(roster['routes'][Q.GATE],R.REVIEW)
        self.assertIn(dict(item,role='reviewer'),roster['actions'][R.REVIEW])
        self.assertFalse(roster['approved'] or roster['provider_authorized'] or roster['release'])
        with self.assertRaises(ValueError):R.groups(m,[item,item])

    def test_no_fallback_or_replacement(self):
        data,b,_,_ = fixture()
        job = b['id']
        old = {(job,Q.I.GATE):dict(gate=Q.I.GATE,verdict='FAIL')}
        new = {(job,Q.GATE):data['v']}
        for rows in ({},old|new):
            with self.assertRaises(ValueError):Q.prior(manifest(rows),job)
        with self.assertRaises(ValueError):Q.prior(manifest(old),job)
        old[(job,Q.I.GATE)]['verdict']='PASS'
        self.assertIsNone(Q.packet_for(manifest(old),b))
        self.assertEqual(Q.input_digest(manifest(old),b),G.digest(b))
        m = manifest(new)
        digest = Q.input_digest(m,b)
        Q.packet_for(m,b)['jobs'].clear()
        self.assertEqual(digest,Q.input_digest(m,b))
        data['v']['event']='replacement'
        self.assertNotEqual(digest,Q.input_digest(m,b))
        data['v']['verdict']='FAIL'
        with self.assertRaises(ValueError):Q.packet_for(m,b)

    def test_exact_issuer_and_owner(self):
        data,_,_,_ = fixture()
        for patch in (dict(by='Owner.Label'),dict(by='Independent_Check'),dict(key_id='checker-label'),
                      dict(event='budget'),dict(event='limit'),dict(time=E._stamp(NOW+1_000_000_000)),
                      dict(time=E._stamp(NOW-2_000_000_000)),dict(verdict='NEEDS REVIEW'),
                      dict(rule_version='foreign'),dict(evidence=[])):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                Q._binding(**dict(data,v=dict(data['v'],**patch)))
        for role in ('source','art','grant'):
            for patch in (dict(by='other'),dict(key_id='different'),dict(event='new')):
                with self.assertRaises(ValueError):
                    Q._binding(**dict(data,**{role:dict(data[role],**patch)}))
        for change in (dict(signer='owner_label'),dict(key_id='inert-owner-id'),
                       dict(event='art-id'),dict(signature='')):
            altered = deepcopy(data)
            Q._value(altered['v'])['packet']['preflight'].update(change)
            with self.assertRaises(ValueError):Q._binding(**altered)

    def test_missing_or_invented_terms(self):
        data,_,_,_ = fixture()
        for field in E.TERMS.split():
            altered = deepcopy(data)
            del Q._value(altered['v'])['packet'][field]
            with self.subTest(missing=field),self.assertRaises(ValueError):Q._binding(**altered)
        for patch in (dict(timeout_ms=0),dict(quota_units=True),dict(credit_units=-1),dict(attempt=0),
                      dict(quote_micro=0),dict(jobs=[]),dict(store_head=''),dict(issued_ns=NOW+1),
                      dict(expires_ns=NOW+1),dict(source_event='new'),dict(owner_art_event='new'),
                      dict(envelope_sha256=G.digest('replacement'))):
            altered = deepcopy(data)
            Q._value(altered['v'])['packet'].update(patch)
            with self.subTest(patch=patch),self.assertRaises(ValueError):Q._binding(**altered)

    def test_stale_or_circular_quote(self):
        data,b,_,_ = fixture()
        first = Q._binding(**data)['preflight']['body']
        for ref in first['evidence_refs']:
            with self.assertRaises(ValueError):
                Q._binding(**dict(data,local_ids=data['local_ids']|{ref['id']}))
        for patch in (dict(evidence_refs=first['evidence_refs'][:-1]),dict(issued_ns=NOW),
                      dict(scope_sha256=G.digest('other')),dict(project='elsewhere'),dict(expires_ns=NOW)):
            altered = deepcopy(data)
            Q._value(altered['v'])['packet']['preflight']['body'].update(patch)
            with self.assertRaises(ValueError):Q._binding(**altered)
        for patch in (dict(budget_version=True),dict(budget_id='other'),dict(project='foreign')):
            altered = deepcopy(data)
            Q._value(altered['v'])['packet']['ledger'].update(patch)
            with self.assertRaises(ValueError):Q._binding(**altered)
        for patch in (dict(draft=True),dict(version=2),dict(id='foreign')):
            with self.assertRaises(ValueError):Q._binding(**dict(data,job=dict(data['job'],**patch)))
        with self.assertRaises(ValueError):
            Q._binding(**dict(data,envelope=dict(data['envelope'],max_total_micro=20)))
        self.assertNotIn(b['id'],{r['id'] for r in first['evidence_refs']})

    def test_cumulative_caps(self):
        data,b,_,_ = fixture()
        budget = Q._binding(**data)['budget']['body']
        row = dict(quota_units=2,credit_units=1,charged_micro=3)
        b['position']['ledger']['rows'] = [row]
        Q._usage(b,budget)
        for patch in (dict(quota_units=3),dict(credit_units=2),dict(charged_micro=6),
                      dict(credit_units=True),dict(charged_micro=None),dict(quota_units=0)):
            b['position']['ledger']['rows'] = [dict(row,**patch)]
            with self.assertRaises(ValueError):Q._usage(b,budget)

    def test_live_commercial_terms_must_match(self):
        first,last,quote,observation = current()
        Q._match(first,last,quote,observation,NOW)
        for field in ('scope_sha256','provider','auth','billing','overage_disabled','credits_disabled',
                      'quota_unit','remaining_units','remaining_credits','max_charge_micro','availability'):
            value = last['body'][field]
            altered = deepcopy(last)
            altered['body'][field] = 'other' if type(value) is str else int(value)+1
            with self.subTest(changed=field),self.assertRaises(ValueError):
                Q._match(first,altered,quote,observation,NOW)
        for change in (dict(issued_ns=NOW-1),dict(evidence_refs=first['body']['evidence_refs']),
                       dict(evidence_refs=[]),dict(id=first['body']['id']),dict(expires_ns=NOW)):
            with self.assertRaises(ValueError):
                Q._match(first,dict(last,body=dict(last['body'],**change)),quote,observation,NOW)

    def test_live_observer_identities_and_events(self):
        first,last,quote,obs = current()
        for change in (dict(signer='Account.Observer'),dict(key_id=quote['key_id']),
                       dict(event=first['event']),dict(event=obs['event'])):
            with self.assertRaises(ValueError):Q._match(first,dict(last,**change),quote,obs,NOW)
        for change in (dict(by='Schedule-Reviewer'),dict(key_id=first['key_id']),
                       dict(time=E._stamp(NOW+1_000_000_000))):
            with self.assertRaises(ValueError):Q._match(first,last,quote,dict(obs,**change),NOW)


if __name__=='__main__':
    unittest.main()
