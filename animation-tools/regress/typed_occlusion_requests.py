"""Inert typed declaration clocks only, no private observations or signatures."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_receiver as B
from regress.typed_single_render_request import graph
from studio import typed_occlusion_requests as T

DG,R,PC = B.DG,T.R,T.PC


def prepared(home):
    p,args = B.fixture(home)
    p = B.with_reference_declarations(home,p,args)
    for _ in range(2):
        g = graph(p,home)
        batches,bound,_,_ = R._orders(g,**args)
        p,_,_ = R._replay(p,home,g,batches,bound)
    g = graph(p,home)
    batches,bound,refs,holds = R._orders(g,**args)
    _,pending,_ = R._replay(p,home,g,batches,bound)
    PC.need(not holds and not pending,'inert receiver topology incomplete')
    return p,{k:args[k] for k in ('z','scene','profile','package','groups','designs','F')}|dict(
        batches=batches,refs=refs)


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.home = Path(tmp.name).resolve()
        cls.p,cls.args = prepared(cls.home)

    def test_ordered_replay_and_no_unsigned_successor(self):
        p = deepcopy(self.p)
        a = self.args
        stages,frames = T._orders(graph(p,self.home),**a)
        self.assertEqual(list(frames),[(int(rate),f['shot'],f['i'])
            for rate,rows in R.S.ER.FR.clocks(a['scene']).items() for f in rows])
        self.assertEqual([len(batch) for batch in stages],[11,11,22])
        for key,bg,noc,ask,proof in zip(frames,stages[0],stages[1],stages[2][::2],stages[2][1::2]):
            self.assertEqual([r['mode'] for r in (bg,noc,ask,proof)],
                             [T.EV.KIND,T.N.KIND,T.L.REQUEST,T.L.KIND])
            self.assertEqual(noc['inputs'][:4],[a['z']['render_request'],a['package'],
                                             bg['id'],a['z']['prop_layer_scope']])
            self.assertEqual(ask['inputs'][2:4],[bg['id'],noc['id']])
            self.assertEqual(ask['inputs'][-1],a['refs'][(*key,'part')])
            self.assertEqual(proof['inputs'],[*ask['inputs'],ask['id']])
            self.assertEqual(frames[key],[a['z']['render_request'],noc['id'],proof['id']])
        for expected in stages:
            p,pending,_ = T._replay(p,self.home,graph(p,self.home),stages)
            self.assertEqual(pending,expected)
            self.assertEqual(T._orders(graph(p,self.home),**a),(stages,frames))
        g = graph(p,self.home)
        self.assertEqual(T._replay(p,self.home,g,stages)[:2],(p,[]))
        prior = [dict(scope='local',reason='unverified shadow source')]
        doc,pending,holds = T.after_metrics(None,p,self.home,PC.digest(p),[],g,{},
            dict(scenes=[a['scene']]),a['z'],a['F'],a['groups'],a['designs'],
            a['package'],a['batches'],a['refs'],[],{},prior)
        self.assertEqual((doc,pending,holds[:-1]),(p,[],prior))
        self.assertEqual(holds[-1]['scope'],'typed-occlusion')

    def test_missing_foreign_or_partial_metrics(self):
        g = graph(self.p,self.home)
        for fault in ('missing','swap','duplicate','rate','design'):
            bad = deepcopy(self.args)
            refs = bad['refs']
            k,l = list(refs)[:2]
            group = bad['batches'][R.DEPTH]
            if fault=='missing':
                group.pop()
            elif fault=='swap':
                refs[k],refs[l] = refs[l],refs[k]
            elif fault=='duplicate':
                group.append(group[-1])
            elif fault=='rate':
                group[1]['params']['fps'] = 23
            else:
                bad['designs'].popitem()
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                T._orders(g,**bad)
        batches,_ = T._orders(g,**self.args)
        partial = DG.extend(self.p,batches[0][:-1],self.home)['project']
        with self.assertRaises(ValueError):
            T._replay(partial,self.home,graph(partial,self.home),batches)
        p = DG.extend(self.p,batches[0],self.home)['project']
        q = p['stages'][-1]
        q['makes'][0]['fps'] = 24
        with self.assertRaises(ValueError):
            T._replay(p,self.home,graph(p,self.home),batches)

    def test_prospective_visibility_inputs_are_clock_and_output_bound(self):
        p = deepcopy(self.p)
        stages,frames = T._orders(graph(p,self.home),**self.args)
        for batch in stages:
            p = DG.extend(p,batch,self.home)['project']
        scene = self.args['scene']
        order, = [r for r in scene['orders'] if r['role']==T.SSV.KIND]
        pairs = T._visibility_requests(graph(p,self.home),scene,frames)
        sources = []
        for n in range(len(frames)):
            path = str(self.home/('unavailable-'+str(n)+'.json'))
            stage = dict(id='inert-source-'+str(n),department='quality',kind=T.SSV.INTENT,
                         files=[path],assets={path:{'sha256':PC.digest(n),'is':'inert metadata only'}})
            p['stages'].insert(0,stage)
            sources.append(PC.source_outputs(stage,self.home,R.RUN.PL.POLICY,ROOT)[0]['id'])
        g = graph(p,self.home)
        owners,kinds = T._owners(g)
        with self.assertRaisesRegex(ValueError,'no supplied intent'):
            T._visibility_requests(g,scene,frames)
        docs,pins,expected = {},{},[]
        for (clock,inputs),i in zip(frames.items(),sources):
            self.assertEqual([kinds[j] for j in [*inputs,i]],T.SSV.ROLES)
            self.assertFalse(T.OP.exact_roles(order['role'],T.SSV.ROLES,native=True))
            self.assertTrue(T.OP.exact_roles(order['role'],T.SSV.ROLES,native=False))
            q = pairs[len(expected)*2+1]
            expected.append(q)
            o, = DG.declaration(q['mode'],q['id'],q['params'])[2]
            for j in inputs:
                pins[j] = dict(id=j,kind=kinds[j],fp=PC.digest(j),version=1,sha256=PC.digest([j]))
            docs[i] = dict(format=T.SSV.INTENT+'-1',output=o,inputs=[pins[j] for j in inputs],
                           capability='inert',observer={},observation={},owner=None,reviewer=None)
        def legacy(rows):
            PC.need(rows.keys()==set(sources),'missing supplied observation')
            for i,parents,q in zip(sources,frames.values(),expected,strict=True):
                o, = DG.declaration(q['mode'],q['id'],q['params'])[2]
                T.SSV.intent_shape(rows[i],o,[pins[p] for p in parents])
        legacy(docs)
        from types import SimpleNamespace
        for doc in docs.values():
            with self.assertRaises(T.SSV.PC.Hold):
                T.SSV.OP.signatures(SimpleNamespace(project='unsigned'),doc,T.SSV.facts)
        for fault in ('missing','swap','repeat','stale','output'):
            changed = deepcopy(docs)
            x,y = sources[:2]
            if fault=='missing':
                del changed[x]
            elif fault=='swap':
                changed[x]['inputs'][1] = docs[y]['inputs'][1]
            elif fault=='repeat':
                changed[x] = changed[y]
            elif fault=='stale':
                changed[x]['inputs'][2]['version'] += 1
            else:
                changed[x]['output']['id'] = 'other'
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                legacy(changed)


if __name__=='__main__':
    unittest.main(verbosity=2)
