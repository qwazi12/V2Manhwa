"""Inert refusal cases. No signatures, journal writes, workers or media."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import production_cels as F
from studio import typed_paint_sequence as T


def fixture(count=129):
    numeric,selected,guards,*_ = F.data()
    sample, = numeric['jobs']
    rows = []
    for i in range(count):
        row = dict(sample,i=i,drawn_i=i,uses=[dict(sample['uses'][0],i=i,frame=i)])
        row['id'] = T.P.digest({k:v for k,v in row.items() if k not in ('uses','id')})
        rows.append(row)
    jobs = T.P.recipe(dict(numeric,jobs=rows),selected,guards)
    pin = F.pin('jobs',T.P.JOB_KIND,T.W.sha(T.W.canon(jobs)+b'\n'))
    return jobs,pin,sorted(r['id'] for r in rows)


class Tests(unittest.TestCase):
    def test_original_order_must_be_large_whole_and_exact(self):
        with self.assertRaises(ValueError):
            T.sequence(*fixture(128))
        jobs,pin,approved = fixture()
        for ids in (approved[:-1],approved+[approved[0]],list(reversed(approved)),
                    sorted(approved[1:]+['d'*64])):
            with self.assertRaises(ValueError):
                T.sequence(jobs,pin,ids)
        for change in (dict(sha256='e'*64),dict(version=True),dict(kind='cel-job-set'),
                       dict(id=jobs['selected_inputs'][0]['id'])):
            with self.assertRaises(ValueError):
                T.sequence(jobs,dict(pin,**change),approved)
        changed = deepcopy(jobs)
        changed['jobs'][0]['uses'][0]['frame'] += 1
        changed_pin = dict(pin,sha256=T.W.sha(T.W.canon(changed)+b'\n'))
        with self.assertRaises(ValueError):
            T.sequence(changed,changed_pin,approved)

    def test_missing_or_swapped_batches_and_different_original_pin(self):
        jobs,pin,approved = fixture()
        first,second = T.sequence(jobs,pin,approved)
        other = T.sequence(jobs,dict(pin,version=2),approved)[1]
        body = dict(project='inert',job_set=pin,jobs=second['jobs'])
        for rid,bad in ((first['request_id'],body),(other['request_id'],body),
                        (second['request_id'],dict(body,jobs=first['jobs'])),
                        (second['request_id'],dict(body,jobs=first['jobs'][:-1])),
                        (second['request_id'],dict(body,job_set=dict(pin,version=2)))):
            with self.assertRaisesRegex(ValueError,'different paint batch'):
                T._request(second,(rid,bad),'inert',F.H,jobs,None)
        for requests,settlements in (([],[]),([{}],[{}]),([{},{}],[]),([{}]*3,[{}]*2)):
            with self.assertRaisesRegex(ValueError,'complete settled prefix'):
                T.prefix(jobs,pin,approved,requests,settlements,{},project='inert',scope_sha256=F.H)

    def test_foreign_predecessor_or_stale_journal(self):
        first,second = T.sequence(*fixture())
        predecessor = T.PBS._ids(T.ROLE,first['request_id'])[T.PBS.SETTLEMENT]
        body = dict(position=dict(store_head=F.H))
        for prev,head in ((None,F.H),('other',F.H),(predecessor,F.H2),(predecessor,None)):
            with self.assertRaises(ValueError):
                T._edge(second,body,prev,head)
        with self.assertRaises(ValueError):
            T._edge(first,body,predecessor,F.H)
        for journal in ({'identity':{'project':'foreign'}},
                        dict(identity=dict(project='inert'),mode='fixture',format=T.S.STORE.FORMAT,
                             head=F.H,events=[])):
            with self.assertRaisesRegex(ValueError,'Foreign paint journal|foreign store or mode'):
                T.prefix(*fixture(),[('request',{})],[],journal,project='inert',scope_sha256=F.H)

    def test_previous_settlement_must_be_the_exact_terminal_document(self):
        from studio import art_terminal_verifier as AT
        jobs,pin,approved = fixture()
        first,second = T.sequence(jobs,pin,approved)
        identity = dict(project='inert')
        doc = dict(format=AT.SETTLEMENT,project='inert',identity=identity,
                   authorization_sha256=F.H,attempt_id='inert',reservation_event_sha256=F.H2,
                   terminal_event_sha256=F.H3,terminal_attestation={},charge_evidence={},
                   terminal_evidence={})
        proof = F.pin(second['predecessor'],T.PBS.SETTLEMENT,T.G.digest(doc))
        for bad in (dict(proof,id='other'),dict(proof,sha256=F.H),dict(proof,version=False)):
            with self.assertRaises(ValueError):
                T._settled(first,dict(project='inert'),(bad,doc),dict(identity=identity),{},jobs)
        with self.assertRaisesRegex(ValueError,'physical project'):
            T._settled(first,dict(project='inert'),(proof,doc),dict(identity={}),{},jobs)

    def test_partial_repeated_or_relabelled_prior_charge(self):
        _,pin,approved = fixture()
        def entry(name,subset):
            return dict(authorization=dict(job_set=dict(pin,id=name),jobs=subset))
        a = entry(pin['id'],approved[:128])
        for extra in (a,entry('other',approved[:1]),entry('other',approved[-1:]),
                      entry(pin['id'],['e'*64])):
            with self.assertRaises(ValueError):
                T._history(dict(attempts={'a':a,'b':extra}),pin,approved,['a'])
        with self.assertRaises(ValueError):
            T._history(dict(attempts={'a':a}),pin,approved,['a','b'])


if __name__=='__main__':
    unittest.main()
