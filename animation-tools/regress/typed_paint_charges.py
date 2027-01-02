"""Unsigned serial accounting examples. No journal, live guards or workers."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import typed_cel_settlement as F
from studio import typed_paint_charges as T


def fixture():
    """Two settled metadata examples, followed by one unissued attempt."""
    p,jid,pins,jobs,approved,rows = F.serial(257)
    target = rows.pop()
    rid = target['request_id']
    # No future authorization, receipt, charge or terminal pin is needed.
    for i in T.PBS._ids(T.S.ROLE,rid).values():
        if i!=rid:
            pins.pop(i,None)
    for n,row in enumerate(rows,1):
        row['authorization']['reservation'].update(quota_units=n+1,credit_units=n-1)
        row['charge']['charged_micro'] = 10*n
        F._seal(row,pins)
    auth = rows[0]['authorization']
    b = auth['budget']
    ledger = dict(format='provider-ledger-1',project=p['name'],budget_id=b['id'],
                  budget_version=b['version'],budget_sha256=b['sha256'],
                  scope_sha256=auth['scope_sha256'],rows=[])
    ids = []
    for row in rows:
        pin = row['settlement']['charge_evidence']
        ids.append(pin['id'])
        charge,auth = row['charge'],row['authorization']
        ledger['rows'].append(dict(auth['reservation'],started_ns=auth['issued_ns'],
            status='completed',charged_micro=charge['charged_micro'],
            charge_evidence=T.C.P.AD.ref(pin),charge_basis=charge['charge_basis']))
    counts = dict(prior_spent_micro=30,prior_quota_units=5,prior_credit_units=1,
                  active_attempts=0,active_reserved_micro=0)
    return dict(project=p,jid=jid,pins=pins,jobs=jobs,approved=approved,rows=rows,
                request_id=rid,charge_ids=ids,ledger=ledger,counters=counts)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = fixture()

    def test_held_prior_cost_and_independent_roster(self):
        a = deepcopy(self.base)
        result = T.checked(**a)
        self.assertEqual(a,self.base)
        self.assertEqual(result['status'],'HELD')
        self.assertTrue(all(result[k] is False for k in ('execution_authorized','provider_authorized',
                         'media_authorized','spend_authorized','release_authorized','art_approved')))
        self.assertEqual(result['counters'],a['counters'])
        self.assertEqual(result['ledger_sha256'],T.G.digest(a['ledger']))
        self.assertEqual(result['charge_ids'],a['charge_ids'])
        stages = T.roster(a['jobs'],a['pins'][a['jid']],a['approved'])
        self.assertEqual([s['request_id'] for s in stages],[r['request_id'] for r in a['rows']]+[a['request_id']])
        self.assertEqual([s['charge_id'] for s in stages[:-1]],a['charge_ids'])
        with self.assertRaises(ValueError):
            T.C.history(*(a[k] for k in ('project','jid','pins','jobs','approved','rows')))

    def test_exact_prior_batches_and_direct_charge_order(self):
        for change in ('target','empty','gap','swap','duplicate','parent','receipt','unapproved',
                       'subset','terminal','source','authorization','settlement','charge','reused'):
            a = deepcopy(self.base)
            first,second = a['rows']
            if change=='target':
                a['request_id'] = second['request_id']
            elif change=='empty':
                a['rows'].clear()
            elif change=='gap':
                a['rows'].pop()
            elif change=='swap':
                a['charge_ids'].reverse()
            elif change=='duplicate':
                a['charge_ids'][0] = a['charge_ids'][1]
            elif change=='parent':
                a['charge_ids'].pop()
            elif change=='receipt':
                a['rows'].reverse()
            elif change=='unapproved':
                a['approved'].pop()
            elif change=='subset':
                first['authorization']['jobs'].pop()
                F._seal(first,a['pins'])
            elif change=='source':
                del a['pins'][a['jobs']['guard_inputs'][0]['id']]
            elif change=='reused':
                first['settlement']['terminal_event_sha256'] = second['settlement']['terminal_event_sha256']
                F._seal(first,a['pins'])
            else:
                kind = dict(terminal=T.PBS.TERMINAL,authorization=T.PBS.AUTH,
                            settlement=T.PBS.SETTLEMENT,charge=T.PBS.CHARGE)[change]
                del a['pins'][T.PBS._ids(T.S.ROLE,second['request_id'])[kind]]
            with self.subTest(change=change),self.assertRaises(ValueError):
                T.checked(**a)

    def test_current_exact_charges_and_counters(self):
        for change in ('budget','ref','draft','order','amount','reservation','unsettled',
                       'alias','ordinal','clock','boolean','scope','missing','quota','credits'):
            a = deepcopy(self.base)
            ledger = a['ledger']
            first,second = ledger['rows']
            if change=='budget':
                ledger['budget_version'] += 1
            elif change=='ref':
                first['charge_evidence']['version'] += 1
            elif change=='draft':
                first['charge_evidence']['draft'] = True
            elif change=='order':
                ledger['rows'].reverse()
            elif change=='amount':
                first['charged_micro'] += 1
                a['counters']['prior_spent_micro'] += 1
            elif change=='reservation':
                first['reserved_micro'] += 1
            elif change=='unsettled':
                first['status'] = 'running'
            elif change=='alias':
                first['charge_evidence'] = second['charge_evidence']
            elif change=='ordinal':
                second['ordinal'] = 1
            elif change=='clock':
                first['started_ns'] = first['deadline_ns']
            elif change=='boolean':
                first['ordinal'] = True
            elif change=='scope':
                ledger['scope_sha256'] = T.G.digest('other')
            elif change=='missing':
                ledger['rows'].pop()
            else:
                first['quota_units' if change=='quota' else 'credit_units'] += 1
            with self.subTest(change=change),self.assertRaises(ValueError):
                T._account(a['project'],a['pins'],a['rows'],ledger,a['charge_ids'])
        for k in self.base['counters']:
            wrong = dict(self.base['counters'])
            wrong[k] += 1
            with self.subTest(counter=k),self.assertRaises(ValueError):
                T.checked(**dict(self.base,counters=wrong))
        for counts in ({},dict(self.base['counters'],active_attempts=False),
                       dict(self.base['counters'],extra=0)):
            with self.assertRaises(ValueError):
                T.checked(**dict(self.base,counters=counts))


if __name__=='__main__':
    unittest.main()
