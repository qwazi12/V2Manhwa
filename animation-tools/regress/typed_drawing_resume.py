"""Original unsigned scene replay with private drawing held."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import typed_cel_provider as T

E,PC,R = T.E,T.PC,T.R


class Tests(unittest.TestCase):
    def test_original_preview_rebuild(self):
        # Capture the existing unsigned packet as it passes through the real
        # one-scene fixture. Never substitute a scope or approval on resume.
        from unittest.mock import patch
        from regress import typed_single_cels as B, typed_resume_scope as U
        original = U.fixture
        packets = []
        def capture(test):
            result = original(test)
            packets.append(result[-2:])
            return result
        with patch.object(U,'fixture',capture):
            h,p,scope,orders,batches = B.fixture(self)
        (packet,pins), = packets
        doc,requests,_ = T.C.batch(p,h,E.TR._graph(p,h),scope,orders,batches)
        self.assertEqual([q['mode'] for q in requests],[T.C.INTENT,'jobs'])
        jid = requests[-1]['id']
        profile = {k:scope[k] for k in E.TA.CSR.CO.PROFILE_FIELDS}
        req = PC.requirements('typed-text',cast=scope['cast'],rates=scope['rates'],**profile)

        def replay(project):
            graph = E.TR._graph(project,h)
            local = T.C.TP.TL.continuation(project,h,packet,pins)
            current,replayed = U.S.rebuild(project,h,graph,packet,pins,local,scope[T.C.TP.FIELD])
            self.assertEqual(replayed,orders)
            self.assertEqual(current['bindings'],E.TA.runtime_scope(project,h)['bindings'])
            checks,bound = T.TD.context(project,current,req,graph,h)
            proofs = T._tools(project,current,checks,graph,h)
            E._validate(checks,bound,graph,h,current)
            qs = T._next(project,h,graph,current,checks,bound,jid,proofs,manifest=None)
            return current,bound,qs

        actor = {'auto-'+key for key in T.TD.TOOLS}
        art = {'auto-'+key for key in T.TOOLS}
        self.assertTrue(actor.isdisjoint(art))
        # Normal prepare already declared these proofs. Also exercise a
        # partial graph containing just the actor proofs and drawing roots.
        self.assertTrue(art|actor<={s['id'] for s in doc['stages']})
        early = dict(doc,stages=[s for s in doc['stages'] if s['id'] not in art])
        basis,_,tools = replay(early)
        self.assertEqual({q['id'] for q in tools},art)
        self.assertTrue(all(k not in basis['bindings'] for k in T.TOOLS))
        restored = R.DG.extend(early,tools,h)['project']
        current,bound,batch = replay(restored)
        self.assertEqual(current['bindings'],scope['bindings'])
        self.assertEqual(batch,replay(doc)[2])
        request, = batch
        self.assertEqual(request['inputs'][0],jid)
        self.assertEqual(request['params']['role'],T.ROLE)
        successor = R.DG.extend(restored,batch,h)['project']
        rebuilt,verified,observations = replay(successor)
        st = successor['stages'][-1]
        self.assertEqual(set(st['guard_inputs']),art)
        self.assertTrue(actor.isdisjoint(st['needs']))
        self.assertEqual(verified[T.ROLE],[st['id']])
        self.assertEqual(verified[T.C.JOBS],[jid])
        self.assertTrue({jid,st['id']}<=set(rebuilt['auxiliary']))
        self.assertFalse({T.ROLE,T.C.JOBS}.intersection(rebuilt['bindings']))
        self.assertEqual(observations,[E.PA.proposal(st,E.PA.KINDS[0])])
        self.assertIn(T.TD.ROLE,bound)
        for key in T.TD.TOOLS:
            self.assertEqual(bound[key],['auto-'+key])
        for key in T.TOOLS:
            self.assertEqual(verified[key],['auto-'+key])
            self.assertNotIn('auto-'+key,rebuilt['auxiliary'])
        graph = E.TR._graph(successor,h)
        self.assertEqual(T.pending(None,successor,h,None,[],graph,rebuilt,orders,jid,None)[1],[])
        altered = deepcopy(successor)
        proof = next(s for s in altered['stages'] if s['id']=='auto-'+T.TOOLS[0])
        proof['makes'][0]['role'] = T.TD.TOOLS[0]
        with self.assertRaises(ValueError):
            E.TA.runtime_scope(altered,h)


if __name__=='__main__':
    unittest.main()
