"""Disposable metadata. No enrollment, signing, reader dispatch or approval."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_reader_commitments as F
from studio import typed_reader_pair as P


class Tests(unittest.TestCase):
    def setUp(self):
        F.B.Tests.setUp(self)
        self.current,_,pairs = F.documents(self.home)
        self.refs = [ref for ref,_ in pairs]
        self.docs = [d for _,d in pairs]
        self.expanded,self.ids = P.C._declarations(self.project,self.home,self.refs)

    def test_exact_project_and_unsigned_preflight(self):
        self.assertEqual(P._graph(self.expanded,self.home,self.out,self.project),
                         (self.refs,self.ids))
        ref = F.B.A.T.CA.store_next(self.ref['path'],self.expanded,self.ref['sha256'])
        path = self.out/P.SI.NAME
        # Empty unsigned manifest data only. No registration or worker.
        F.B.A.F.ref(self.out,P.SI.NAME,P.SI.Manifest(path,project=self.project['name']).d)
        before = {p:p.read_bytes() for p in self.home.rglob('*') if p.is_file()}
        for check in (P.preflight,P.checked):
            with self.assertRaisesRegex(ValueError,'Missing original owner source permission'):
                check(self.expanded,self.home,ref,self.out,self.project,self.ref)
        self.assertEqual(before,{p:p.read_bytes() for p in self.home.rglob('*') if p.is_file()})

    def test_wrong_roots_selection_and_receipt_scope(self):
        for fault in ('duplicated','foreign','changed','reordered','guard','command','draft','extra'):
            candidate = deepcopy(self.expanded)
            s = candidate['stages']
            if fault=='duplicated':s[4]['files'][1] = s[4]['files'][0]
            if fault=='foreign':candidate['name'] = 'other'
            if fault=='changed':s[0]['department'] = 'other'
            if fault=='reordered':s[5]['inputs'].reverse()
            if fault=='guard':s[5]['guard_inputs'] = [self.ids[0]]
            if fault=='command':s[5]['run'][-1] = P.CR.REVEAL_SET
            if fault=='draft':s[5]['diagnostic'] = True
            if fault=='extra':s.append(s[-1])
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                P._graph(candidate,self.home,self.out,self.project)
        roots = {'src:source.txt','src:roster.json',*self.ids}
        base = {P.R.SN.SOURCE,P.RO.KIND}
        self.assertEqual(P._outputs(roots|base,roots),base)
        self.assertEqual(P._outputs(roots|base|{P.PAIR},roots),base|{P.PAIR})
        for bad in (roots|{P.PAIR},(roots|base)-{self.ids[0]},roots|base|{P.CR.REVEAL_SET}):
            with self.assertRaises(ValueError):
                P._outputs(bad,roots)

    def test_only_source_event_can_be_pending(self):
        old,new = 'a'*32,'b'*32
        prior = {old:'a'*64}
        complete = {**prior,new:'b'*64}
        self.assertTrue(P._ledger(prior,complete,new,allow_pending=True))
        self.assertFalse(P._ledger(complete,complete,new,allow_pending=False))
        with self.assertRaises(ValueError):
            P._ledger(prior,complete,new,allow_pending=False)
        for disk,seen in ((prior,prior),(complete,prior),({old:'c'*64},complete),
                          (prior,{**complete,'c'*32:'c'*64}),({**prior,new:'c'*64},complete)):
            with self.assertRaises(ValueError):
                P._ledger(disk,seen,new,allow_pending=True)

    def test_partial_or_rolled_back_protocol(self):
        # Check slot shape only. Actual acceptance also requires commit_selected.
        state,docs = self.current,self.docs
        when = '2027-01-01T06:06:00.200Z'
        self.assertIsNone(P._durable({},state,docs,False))
        ledger = {}
        for d in docs:
            ledger[d['signed']['event']] = 'a'*64
            P.CR.freeze_slot(ledger,state,'commitment',P.SG.digest(d),d['job_id'])
        P.CR.freeze_time(ledger,state,'pair',when)
        P.CR.freeze_slot(ledger,state,'pair','b'*64)
        self.assertEqual(P._durable(ledger,state,docs,True),when)
        for k in ledger:
            partial = dict(ledger)
            del partial[k]
            with self.assertRaises(ValueError):
                P._durable(partial,state,docs,True)
            with self.assertRaises(ValueError):
                P._durable({k:ledger[k]},state,docs,False)
        with self.assertRaises(ValueError):
            P._durable({**ledger,'rcr:foreign':'c'*64},state,docs,True)
        with self.assertRaises(ValueError):
            P._durable(ledger,dict(state,scope={}),docs,True)
        ledger[P.CR.time_prefix(state,'pair')+when] = 'd'*64
        with self.assertRaises(ValueError):
            P._durable(ledger,state,docs,True)

    def test_registration_and_consent_order(self):
        t = '2027-01-01T06:'
        records = {i:dict(registered=t+'03:00Z') for i in self.ids}
        records[P.RO.KIND] = dict(registered=t+'00:00Z')
        records[P.PAIR] = dict(registered=t+'05:00Z')
        now,grant,at = t+'06:00Z',t+'04:00Z',t+'05:00.500Z'
        P._clock(records,self.ids,self.docs,grant,now,at)
        for owner,accept in ((t+'02:00Z',at),(grant,t+'03:59Z'),(grant,t+'05:02Z'),
                             (t+'07:00Z',None)):
            with self.assertRaises(ValueError):
                P._clock(records,self.ids,self.docs,owner,now,accept)
        records[self.ids[1]]['registered'] = t+'01:59Z'
        with self.assertRaises(ValueError):
            P._clock(records,self.ids,self.docs,grant,now,None)


if __name__=='__main__':
    unittest.main()
