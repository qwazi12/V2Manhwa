"""Replay one typed world into ordinary state declarations with unsigned JSON.

No approval, worker, measurement or media is requested by these fixtures.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_wind as W, typed_wind_entry as E
from studio import typed_state_requests as T

F, G, RUN = E.F, W.R.graph_for, T.TW.RUN


def fixture(test,base=None):
    h,p,scope,orders = base or W.fixture(test)
    graph = G(p,h)
    sid, = T.roots(graph,h)[T.REVIEW]
    original = F.load(dict(path=h/'setup-project.json'))
    test.assertEqual(p['stages'][:len(original['stages'])],original['stages'])
    test.assertIn(sid,{st['id'] for st in original['stages']})
    doc,requests,held = T.batch(p,h,graph,scope,orders)
    test.assertEqual(held,[])
    test.assertEqual([q['mode'] for q in requests],[T.TW.state.PROP_PROOF,T.TW.state.STATE_JOIN])
    test.assertEqual(doc['stages'][:-2],p['stages'])
    return h,doc,W.repin(doc,scope),orders


class Tests(unittest.TestCase):
    def test_original_state_packet(self):
        h,spec = E.fixture(self)
        ref = W.source(h)
        spec['factory'][T.FIELD] = {T.REVIEW:ref}
        report,args = F.Tests.prepare(self,h,spec)
        _,p,current = F.APP.prepared(*args)
        self.assertTrue(current['production_blocking'])
        graph = G(p,h)
        self.assertEqual(T.roots(graph,h),{T.REVIEW:['src-'+T.REVIEW]})
        self.assertEqual(current['inputs'][T.REVIEW]['sha256'],ref['sha256'])
        original = deepcopy(spec)
        del original['factory'][T.FIELD]
        entry = F.ref(h,'changed-spec.json',original)
        replacement = F.ref(h,'changed-report.json',dict(report,entry_spec_sha256=entry['sha256']))
        with self.assertRaises(ValueError):
            F.APP.prepared(entry['path'],entry['sha256'],replacement['path'],replacement['sha256'])
        path = Path(ref['path'])
        path.write_text('{}',encoding='utf8')
        with self.assertRaises(ValueError):
            T.roots(graph,h)
        with self.assertRaises(ValueError):
            F.APP.prepared(*args)
        path.unlink()
        with self.assertRaises((ValueError,OSError)):
            T.roots(graph,h)

    def test_native_clock_proof_and_separate_plan(self):
        h,p,scope,orders = base = W.fixture(self)
        self.assertEqual(orders['scenes'][0]['props'],[])
        review, = T.roots(G(p,h),h)[T.REVIEW]
        missing = dict(p,stages=[st for st in p['stages'] if st['id']!=review])
        doc,requests,held = T.batch(missing,h,G(missing,h),W.repin(missing,scope),orders)
        self.assertEqual((doc,requests),(missing,[]))
        self.assertIn(T.REVIEW,held[0]['reason'])
        # Inert packet hashes declare an independent decision, never a witness.
        from studio import typed_prop_intake as PI
        graph = G(missing,h)
        row, = scope[T.TW.TP.FIELD]
        ids = PI.inputs(graph,row)
        self.assertEqual(len(ids),11)
        q = PI.proposal('4'*64,'5'*64,ids,graph)
        draft = T.TW.DG.extend(missing,[q],h)['project']
        graph = G(draft,h)
        repinned = W.repin(draft,scope)
        result = T.batch(draft,h,graph,repinned,orders)
        alternate,proposals,holds = result
        self.assertFalse(holds)
        self.assertEqual([a['mode'] for a in proposals],[T.TW.state.PROP_PROOF,T.TW.state.STATE_JOIN])
        self.assertEqual(proposals[0]['inputs'],[*ids,q['id']])
        with self.assertRaises((ValueError,PI.MA.Refused)):
            T.resume(None,draft,h,graph,repinned,orders,result)
        ref = F.ref(h,'late-state-graph.json',alternate)
        restored = RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])[0]
        self.assertEqual(T.batch(restored,h,G(restored,h),W.repin(restored,scope),orders),(alternate,[],[]))
        conflict = dict(draft,stages=[*p['stages'],draft['stages'][-1]])
        with self.assertRaises((ValueError,RUN.Invalid)):
            T.batch(conflict,h,G(conflict,h),W.repin(conflict,scope),orders)
        h,p,scope,orders = fixture(self,base)
        path = F.ref(h,'state-graph.json',p)
        loaded,*_ = RUN.load(path['path'],None,expected_project_sha=path['sha256'])
        self.assertEqual(loaded,p)
        graph = G(p,h)
        self.assertEqual(T.batch(loaded,h,graph,scope,orders),(p,[],[]))
        row, = scope[T.TW.TP.FIELD]
        by,out,_,anc,selected,guards = graph
        proof,join = [s['id'] for s in p['stages'][-2:]]
        self.assertEqual(by[proof]['makes'][0]['frames'],row['native_range'])
        self.assertIn(out['src-'+T.REVIEW][0]['id'],selected[proof])
        self.assertIn(proof,selected[join])
        for sid in (proof,join):
            self.assertFalse(guards[sid] or by[sid].get('diagnostic') or RUN.media_stage(by[sid]))
            self.assertIn(row['plan'],selected[sid])
            W.assert_scene_lineage(self,p,scope,graph,sid)
        blocked = T.TW.scenes.CA.after_run(None,p,h,path['path'],path['sha256'],[])
        self.assertEqual((blocked['status'],blocked['next_project']),('HELD',None))
        self.assertFalse(blocked['executed_next_graph'] or blocked['release_authorized'])

        for fault in ('duplicate-review','substituted-plan','truncated-clock','missing-review','wrong-props'):
            with self.subTest(fault=fault):
                bad,work = deepcopy((p,orders))
                packet, = [st for st in bad['stages'] if st['id']==review]
                prop,state = bad['stages'][-2:]
                if fault=='duplicate-review':
                    extra = F.ref(h,'duplicate.json',dict(format='second-test-only',approved=False))
                    label = packet['id']+'-0001'
                    bad['stages'].append(dict(id=label,kind='data',department='world',files=[extra['path']],
                        assets={extra['path']:{'sha256':extra['sha256'],'is':'exact caller-pinned '+label[4:]}}))
                elif fault=='substituted-plan':
                    original, = scope['bindings']['plan']
                    idx = state['needs'].index(row['stages']['plan'])
                    state['needs'][idx] = original
                    state['inputs'][idx] = out[original][0]['id']
                elif fault=='truncated-clock':
                    prop['makes'][0]['frames'][1] -= 1
                elif fault=='missing-review':
                    prop['needs'].remove(packet['id'])
                else:
                    work['scenes'][0]['props'] = ['unrelated-prop']
                with self.assertRaises((ValueError,RUN.Invalid)):
                    T.batch(bad,h,G(bad,h),W.repin(bad,scope),work)
        args = W.intake_args(h)
        Path(out[review][0]['path']).write_text('{}',encoding='utf8')
        with self.assertRaises(ValueError):
            F.APP.prepared(*args)
        with self.assertRaises(ValueError):
            T.batch(p,h,graph,scope,orders)


if __name__=='__main__':
    unittest.main(verbosity=2)
