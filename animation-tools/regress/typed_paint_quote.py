"""Unsigned paint-quote metadata only. No files, signers, store or provider."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import provider_quote_input as F, typed_reserved_replay as H
from studio import typed_paint_quote as T


def terms():
    a = H.paint_history()
    slot = T.charges.S.sequence(a['jobs'],a['pins'][a['jid']],a['approved'])[1]
    data = F.fixture(False)[0]
    first = dict(data['v'],artifact=a['jid'])
    packet = T.Q._value(first)['packet']
    packet.update(job_set=slot['job_set'],jobs=a['requests'][0][1]['jobs'])
    now = data['now_ns']
    pin = a['pins'][slot['predecessor']]
    settled = dict(artifact=pin['id'],event='settlement',by='settlement-reviewer',key_id='settlement-label',
                   time=T.E._stamp(now),**{k:pin[k] for k in ('version','fp','sha256')})
    offer = dict(deepcopy(first),event='next-offer',
                 **{k:settled[k] for k in ('artifact','version','fp','sha256')})
    next_packet = T.Q._value(offer)['packet']
    head = a['rows'][0]['settlement']['terminal_event_sha256']
    next_packet.update(issued_ns=now,jobs=slot['jobs'],store_head=head,
                       ledger=a['requests'][1][1]['position']['ledger'])
    late = next_packet['preflight']
    late['event'] = 'next-preflight'
    late['body'].update(id='another-flight',issued_ns=now)
    return dict(original=first,offer=offer,settled=settled,slot=slot,head=head,last=now)


class Tests(unittest.TestCase):
    def test_inert_metadata_cannot_enter_private_replay(self):
        with self.assertRaises(ValueError):
            T.replay(None,{},None,'missing',{})

    def test_only_exact_ordinary_quote_on_the_predecessor(self):
        a = terms()
        before = deepcopy(a)
        self.assertIsNone(T._next(**a))
        self.assertEqual(a,before)
        for fault in ('original','wrong-settlement','version','same-reviewer','stale','event','flight',
                      'changed-budget','job-set','jobs','head','ledger','retry','source','refused'):
            b = deepcopy(a)
            offer = b['offer']
            packet = T.Q._value(offer)['packet']
            if fault=='original':
                b['original']['artifact'] = 'other-job'
            elif fault=='wrong-settlement':
                offer['artifact'] = 'another-settlement'
            elif fault=='version':
                b['settled']['version'] += 1
            elif fault=='same-reviewer':
                offer['by'] = b['settled']['by']
            elif fault=='stale':
                packet['preflight']['body']['issued_ns'] -= 1
            elif fault=='event':
                offer['event'] = b['original']['event']
            elif fault=='flight':
                packet['preflight']['body']['id'] = T.Q._value(b['original'])['packet']['preflight']['body']['id']
            elif fault=='changed-budget':
                packet['budget']['body']['max_total_micro'] += 1
            elif fault=='job-set':
                packet['job_set'] = dict(packet['job_set'],version=2)
            elif fault=='jobs':
                packet['jobs'] = T.Q._value(b['original'])['packet']['jobs']
            elif fault=='head':
                packet['store_head'] = T.G.digest('another-head')
            elif fault=='ledger':
                packet['ledger']['rows'].clear()
            elif fault=='retry':
                packet['attempt'] = 2
            elif fault=='source':
                packet['source_event'] = 'other-source'
            else:
                offer['verdict'] = 'FAIL'
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                T._next(**b)

    def test_reconcile_prior_charges_without_target_registration(self):
        a = H.paint_history()
        target = a['requests'][-1][0]
        self.assertEqual(a['project']['stages'].pop()['id'],target)
        a['pins'].pop(target)
        a.pop('charge_ids')
        a.pop('counters')
        before = deepcopy(a)
        held = T._compare(**a)
        self.assertEqual(before,a)
        self.assertEqual(held['status'],'HELD')
        self.assertEqual(held['proposed_batch']['request_id'],target)
        self.assertTrue(all(held[k] is False for k in ('issuable','provider_authorized',
            'spend_authorized','execution_authorized','media_authorized','production_release')))
        a['rows'].pop(0)
        with self.assertRaises(ValueError):
            T._compare(**a)


if __name__=='__main__':
    unittest.main()
