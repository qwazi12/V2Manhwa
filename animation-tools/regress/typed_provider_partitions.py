"""Sequential environment declarations over inert graph metadata only."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import typed_plate_provider as F
from studio import typed_provider_partitions as V

P,E = V.P,V.E


class Tests(unittest.TestCase):
    def test_exhaustive_mixed_partition_checks(self):
        # The first job has every declaration, the next only one observation.
        # Neither has signed evidence. Exercise the same desk validation on
        # both without simulating an issuer, a delivery or a live ledger.
        doc,scope,req = F.fixture(2)
        for kind in (P.PRQ.KIND,*E.KINDS,P.PRQ.KIND,E.PA.KINDS[0]):
            doc,scope,qs = F.advance(doc,scope,req)
            self.assertEqual(len(qs),1)
            self.assertEqual(doc['stages'][-1]['makes'][0]['kind'],kind)
        g,bound = F.checked(doc,scope,req)
        before = deepcopy((doc,scope,bound))
        roster,requests,done = P.prefix(g)
        self.assertEqual((len(roster),len(requests),done),(2,2,1))
        self.assertEqual((bound[P.JOB],bound[P.ROLE]),(roster,requests))
        groups = P._groups(req,1)
        obs = groups[E.PA.KINDS[0]][0][1]
        settle = groups[E.PBS.SETTLEMENT][0][1]
        self.assertEqual(len(bound[obs]),2)
        self.assertEqual(len(bound[settle]),1)
        kind = E.PA.KINDS[1]
        def offer(k,targets):
            return V.batch(doc,scope,req,bound,g,ROOT,k,targets,None)
        self.assertEqual(offer(kind,groups[kind]),[E.PA.proposal(g[0][requests[1]],kind)])
        self.assertEqual((doc,scope,bound),before)
        for wrong in (E.PA.KINDS[0],E.PA.KINDS[-1],E.AE.KIND,E.PBS.SETTLEMENT):
            with self.subTest(skip=wrong),self.assertRaises(ValueError):
                offer(wrong,groups[wrong])
        with self.assertRaises(ValueError):
            offer(kind,[('art-provider-request',groups[kind][0][1])])

        def reject(p=doc,b=bound,s=scope):
            with self.assertRaises((ValueError,F.RUN.Invalid)):
                V.validate(req,b,F.graph(p),ROOT,s)
        for target in (bound[obs][0],bound[obs][1],bound[P.AUTH][0],bound[settle][0]):
            # Keep the kind, stage ID, request role and direct job correct.
            # A projected verifier must still see both old and new workers.
            bad = deepcopy(doc)
            row = next(st for st in bad['stages'] if st['id']==target)
            row['makes'][0]['path'] = 'substituted.json'
            with self.subTest(changed=target):
                reject(p=bad)
        for key in (P.ROLE,P.JOB,obs):
            bad = deepcopy(bound)
            bad[key].reverse()
            reject(b=bad)
        for key in (P.AUTH,settle,P.TOOLS[0]):
            bad = deepcopy(bound)
            del bad[key]
            reject(b=bad)
        bad = deepcopy(scope)
        bad['auxiliary'].remove(bound[settle][0])
        reject(s=bad)
        bad = deepcopy(bound)
        bad['unrelated'] = [bound[obs][0]]
        reject(b=bad)
        # No edge may be silently removed to form a phase-specific view.
        bad = deepcopy(doc)
        sid, = bound[settle]
        bad['stages'][-1]['needs'].append(sid)
        bad['stages'][-1]['inputs'].append(sid)
        reject(p=bad)
        # A different family hidden outside the named environment roles
        # must remain visible to the ordinary provider fault checks.
        bad = deepcopy(doc)
        bad['stages'].append(dict(id='unbound',kind=E.PA.KINDS[0],department='drawing',
                                  files=[str(ROOT/'absent-unbound.json')]))
        reject(p=bad)
        self.assertEqual((doc,scope,bound),before)


if __name__=='__main__':
    unittest.main()
