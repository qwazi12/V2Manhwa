"""Inert declarations and unsigned scope data. No observations or grants."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_occlusion_requests as B
from render import source_shadow_request as R

T, S, PC = B.T,R.S,B.PC


def envelope(ask,output,parents):
    def pin(i,kind):
        return dict(id=i,kind=kind,fp=PC.digest(i),version=1,sha256=PC.digest([i]))
    pins = [pin(i,k) for i,k in zip(parents,R.BASE,strict=True)]
    request = pin(ask['id'],R.KIND)
    doc = dict(format=S.INTENT+'-1',inputs=pins,output=output,
               capability='inert',observer={'fixture':True},observation={'fixture':True},
               owner=None,reviewer=None)
    return dict(format=R.PACKET,request=request,output=output,intent=doc),request,pins


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.home = Path(tmp.name).resolve()
        p,args = B.prepared(cls.home)
        cls.scene = args['scene']
        batches,cls.frames = T._orders(B.graph(p,cls.home),**args)
        for batch in batches:
            p = B.DG.extend(p,batch,cls.home)['project']
        cls.g = B.graph(p,cls.home)
        cls.pairs = T._visibility_requests(cls.g,cls.scene,cls.frames)
        cls.all = [*batches,cls.pairs]
        cls.project,_,_ = T._replay(p,cls.home,cls.g,cls.all)
        cls.by = B.graph(cls.project,cls.home)[0]

    def test_paired_native_orders(self):
        self.assertEqual({k[0] for k in self.frames},{24,48,60})
        self.assertEqual(len(self.pairs),2*len(self.frames))
        tail = self.project['stages'][-len(self.pairs):]
        self.assertTrue(all('files' not in s for s in tail))
        for (clock,parents),a,b in zip(self.frames.items(),tail[::2],tail[1::2],strict=True):
            self.assertEqual(a['inputs'],parents)
            self.assertEqual(b['inputs'],[*parents,a['id']])
            ask = R.declaration(a['id'],*clock)
            self.assertEqual(a['makes'],[ask])
            out = R._pair(self.project['stages'],parents,ask)
            self.assertEqual(b['makes'],[out])
            self.assertEqual(out['kind'],S.KIND)
            packet,j,pins = envelope(ask,out,parents)
            self.assertEqual(R._intent(packet,j,out,pins),packet['intent'])
        graph = B.graph(self.project,self.home)
        self.assertEqual(T._visibility_requests(graph,self.scene,self.frames),self.pairs)
        self.assertEqual(T._replay(self.project,self.home,graph,self.all)[:2],(self.project,[]))

    def test_missing_swapped_repeated_or_stale(self):
        k,l = list(self.frames)[:2]
        for fault in ('missing','swapped','repeated','wrong-light'):
            frames = deepcopy(self.frames)
            if fault=='missing':
                del frames[k]
            elif fault=='swapped':
                frames[k],frames[l] = frames[l],frames[k]
            elif fault=='repeated':
                frames[k] = frames[l]
            else:
                frames[k][-1] = frames[l][-1]
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                T._visibility_requests(self.g,self.scene,frames)
        a,b = self.pairs[:2]
        ask = self.by[a['id']]['makes'][0]
        out = self.by[b['id']]['makes'][0]
        parents = a['inputs']
        for fault in ('missing','repeat','wrong-rate','wrong-request','clock'):
            rows = deepcopy(self.project['stages'])
            proof = rows[1-len(self.pairs)]
            if fault=='missing':
                rows.remove(proof)
            elif fault=='repeat':
                rows.append(deepcopy(proof))
            elif fault=='wrong-rate':
                proof['makes'][0]['fps'] = 60
            elif fault=='wrong-request':
                proof['inputs'][-1] = self.pairs[2]['id']
            else:
                proof['makes'][0]['frames'] = [1,1]
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                R._pair(rows,parents,ask)
        packet,j,pins = envelope(ask,out,parents)
        for fault in ('missing','swap','repeat','stale','output','request','nested-output','bool'):
            bad = deepcopy(packet)
            d = bad['intent']
            if fault=='missing':
                d['inputs'].pop()
            elif fault=='swap':
                d['inputs'].reverse()
            elif fault=='repeat':
                d['inputs'][2] = d['inputs'][1]
            elif fault=='stale':
                d['inputs'][1]['version'] += 1
            elif fault=='output':
                bad['output'] = dict(out,id='foreign')
            elif fault=='request':
                bad['request']['version'] += 1
            elif fault=='nested-output':
                d['output'] = dict(out,id='foreign')
            else:
                d['inputs'][0]['version'] = True
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                R._intent(bad,j,out,pins)
        partial = dict(self.project,stages=self.project['stages'][:-1])
        with self.assertRaises(ValueError):
            T._replay(partial,self.home,B.graph(partial,self.home),self.all)

    def test_visibility_and_light_require_distinct_signoffs(self):
        policy = T.R.RUN.PL.POLICY
        for kind in (S.L.REQUEST,R.KIND):
            owner,review = kind+'-owner',kind+'-review'
            self.assertTrue({owner,review} <= set(PC.GATE_FLOOR[kind]))
            self.assertIn(owner,PC.OWNER_FLOOR)
            self.assertIn(review,PC.REVIEWER_FLOOR)
            self.assertNotIn(owner,PC.REVIEWER_FLOOR)
            self.assertNotIn(review,PC.OWNER_FLOOR)
            self.assertEqual(policy['human'][owner],'owner')
            self.assertEqual(policy['human'][review],'reviewer')
            self.assertEqual(set(policy['gates'][kind]),set(PC.GATE_FLOOR[kind]))

    def test_unsigned_response(self):
        a,b = self.pairs[:2]
        ask = self.by[a['id']]['makes'][0]
        out = self.by[b['id']]['makes'][0]
        packet,j,pins = envelope(ask,out,a['inputs'])
        m = SimpleNamespace(verdict=lambda *args: None)
        with self.assertRaisesRegex(R.PC.Hold,'independent reviewer'):
            R._signed_intent(m,j,out,pins)
        with self.assertRaises(R.PC.Hold):
            S.OP.signatures(SimpleNamespace(project='unsigned'),packet['intent'],S.facts)
        self.assertTrue(T.OP.exact_roles(S.KIND,S.NATIVE_ROLES,native=True))
        self.assertFalse(T.OP.exact_roles(S.KIND,S.ROLES,native=True))
        self.assertTrue(T.OP.exact_roles(S.KIND,S.ROLES,native=False))
        self.assertFalse(T.OP.exact_roles(S.KIND,S.NATIVE_ROLES,native=False))
        with self.assertRaises(ValueError):
            S.roles([*S.ROLES,R.KIND])


if __name__=='__main__':
    unittest.main(verbosity=2)
