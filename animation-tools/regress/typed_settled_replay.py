"""Unsigned in-memory journal rows only. No signer, executor, file or approval."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress.provider_request_input import metadata, NOW, record
from studio import typed_settled_replay as T

G, STORE, RT = T.G, T.STORE, T.STORE.RT


def rows():
    """Build inert event data for the ordinary pure chain scanner."""
    body,_,_,_ = metadata()
    q,pos = body['request'],body['position']
    aid,identity = q['attempt_id'],dict(project=body['project'])
    doc = dict(format=STORE.FORMAT,mode='live',identity=identity,head=pos['store_head'],events=[])

    def append(kind,payload):
        n = len(doc['events'])
        row = dict(seq=n+1,prev=doc['head'],kind=kind,time_ns=NOW+n,body=deepcopy(payload))
        row['hash'] = doc['head'] = STORE.sha(row)
        doc['events'].append(row)
        return row['hash']

    reservation = dict(attempt_id=aid,ordinal=1,reserved_micro=q['quote_micro'],quota_units=q['quota_units'],
                       credit_units=q['credit_units'],deadline_ns=NOW+100)
    auth = {k:body[k] for k in ('project','job_set','jobs','closure_sha256','adapter','source_event','owner_art_event')}
    auth.update(format=STORE.AUTH,issued_ns=NOW,reservation=reservation,scope_sha256=G.digest(q['scope']),
                provider_request_sha256=G.digest(q),may_launch=False,provider_invoked=False)
    auth['authorization_sha256'] = STORE.sha(auth)
    guards = dict(request=G.digest(q),ledger=G.digest(pos['ledger']),budget=G.digest('budget'),
                  preflight=G.digest('preflight'),readiness=G.digest('readiness'))
    decision = dict(reservation=reservation,request_sha256=guards['request'],status='ELIGIBLE_TO_RESERVE',
                    inputs=guards,scope_sha256=auth['scope_sha256'],
                    fixture=False,may_reserve=True,may_launch=False)
    row = dict(reservation,status='reserved',charged_micro=None,charge_basis='pending',
               charge_evidence=None,started_ns=NOW)
    ledger = dict(pos['ledger'],rows=[row])
    key = STORE.budget_key(ledger)
    event = append('RESERVE',dict(authorization=auth,provider_ledger=ledger,budget_key=key,
                                  provider_decision=decision,issued_decision=decision,guard_pins=guards))

    def runtime(kind,evidence):
        append(kind,dict(attempt_id=aid,budget_key=key,provider_ledger=ledger,evidence=evidence))

    backend = dict(test='unsigned')
    begin = RT.begin_scope(auth,backend,event,row,NOW+1,G.digest('lease'))
    runtime('BEGIN',begin)
    common = dict(authorization_sha256=auth['authorization_sha256'],attempt_id=aid,
                  backend_sha256=G.digest(backend),lease_sha256=begin['lease_sha256'])
    started = dict(common,format=RT.START,process_id=1,process_group=1,boot_sha256=G.digest('fake'),
                   process_start_ns=NOW+1,observed_ns=NOW+2,isolation_verified=True,
                   receipt_sha256=G.digest('start'),receipt=None)
    row['status'] = 'running'
    runtime('STARTED',started)
    terminal = dict(common,format=RT.TERMINAL,process_sha256=G.digest(started),outcome='completed',
                    observed_ns=NOW+3,receipt_sha256=G.digest('terminal'),receipt=None,
                    group_reaped=True,independent_reconciliation=False)
    runtime('TERMINAL',terminal)
    proof = dict(status='completed',charged_micro=2,charge_basis='provider-ledger',
                 charge_evidence=STORE.AD.ref(record('charge','provider-charge-attestation')))
    row.update(proof)
    last = append('SETTLE',dict(proof,attempt_id=aid,budget_key=key,provider_ledger=ledger,
                                terminal_evidence_sha256=terminal['receipt_sha256']))
    settled = dict(attempt_id=aid,authorization_sha256=auth['authorization_sha256'],
                   reservation_event_sha256=event,terminal_event_sha256=last,
                   terminal_attestation=dict(sha256=terminal['receipt_sha256']))
    return doc,body,auth,guards,settled


def scan(doc):
    return STORE.scan(doc,doc['identity'],'live',doc['head'])


class Tests(unittest.TestCase):
    def test_only_previous_position_matches_and_no_history_is_changed(self):
        args = rows()
        doc,body,auth,guards,settled = args
        current = scan(doc)
        original = deepcopy((args,current))
        with self.assertRaises(ValueError):
            T.I._position(body,current)
        before = T._cut(doc,current,body,auth,guards,settled)
        self.assertEqual(before,metadata()[2])
        self.assertEqual((args,current),original)
        with self.assertRaises(ValueError):
            T.I._decision(body,NOW)

    def test_only_existing_cast_readback_uses_history(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from studio import typed_design_requests as TD
        stage=TD.PRQ
        m=SimpleNamespace(path='inert')
        project={}
        o=dict(id='shared',role=TD.ROLE)
        args=m,project,TD.JOB,[TD.JOB]
        with patch.object(T.I,'verified',return_value='fresh'),patch.object(T.I,'_verified',return_value='prior') as prior:
            self.assertEqual(stage._pre_request(*args,o,True),'fresh')
            with stage._published_check(m,project):
                self.assertEqual(stage._pre_request(*args,o,False),'fresh')
                self.assertEqual(stage._pre_request(*args,dict(o,role='other'),True),'fresh')
                with self.assertRaises(ValueError):
                    stage._pre_request(m,{},TD.JOB,[TD.JOB],o,True)
                self.assertEqual(stage._pre_request(*args,o,True),'prior')
                prior.assert_called_once_with(*args,published_request='shared')
            self.assertEqual(stage._pre_request(*args,o,True),'fresh')

    def test_substitutions(self):
        doc,body,auth,guards,settled = rows()
        current = scan(doc)
        for i,item in enumerate((guards,settled,auth,body['position'],body['request'])):
            for k in item:
                with self.subTest(group=i,key=k),self.assertRaises((ValueError,TypeError,KeyError)):
                    b,a,g,s = deepcopy((body,auth,guards,settled))
                    target = (g,s,a,b['position'],b['request'])[i]
                    target[k] = G.digest('substitution')
                    T._cut(doc,current,b,a,g,s)

    def test_missing_steps_or_changed_bytes(self):
        doc,body,auth,guards,settled = rows()
        for n in range(len(doc['events'])):
            with self.subTest(count=n), self.assertRaises(ValueError):
                events = doc['events'][:n]
                head = events[-1]['hash'] if events else body['position']['store_head']
                short = dict(doc,events=events,head=head)
                T._cut(short,scan(short),body,auth,guards,settled)
            with self.subTest(index=n),self.assertRaises(ValueError):
                changed = deepcopy(doc)
                changed['events'][n]['time_ns'] += 1
                scan(changed)


if __name__=='__main__':
    unittest.main()
