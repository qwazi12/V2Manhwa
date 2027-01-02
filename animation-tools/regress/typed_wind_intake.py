"""One-scene continuity declarations only. No signature, review, media or worker."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_wind as single
from studio import typed_continuity_intake as I, typed_wind_requests as T
from studio import typed_directive_intake as D

graph_for,repin = single.R.graph_for,single.repin


def prepared(test,*,late=False):
    documents = single.documents
    def deferred(h):
        refs = documents(h)
        del refs[T.FIELD][T.REVIEW]
        if late:
            for key in (T.DIRECTIVE,T.TRANSITION,T.AIR):
                del refs[T.FIELD][key]
            for key in sorted(T.OPTIONAL):
                refs[T.FIELD][key] = [single.F.ref(h,key+'.json',dict(role=key,approved=False))]
        return refs
    with patch.object(single,'documents',deferred):
        home,project,scope,orders = single.prepared(test)
    graph = graph_for(project,home)
    test.assertNotIn(T.REVIEW,T.roots(graph,home))
    test.assertEqual(T.continuity_inputs(graph,scope),[])
    ledger,requests,holds = T.batch(project,home,graph,scope,orders)
    test.assertEqual([q['mode'] for q in requests],['approved-source-continuity'])
    test.assertIn(T.REVIEW,holds[0]['reason'])
    test.assertEqual(ledger['stages'][:-1],project['stages'])
    return home,ledger,repin(ledger,scope),orders


class Tests(unittest.TestCase):
    def test_world_then_wind_wait_for_their_own_pins_and_stop_at_air(self):
        h,p,scope,orders = prepared(self,late=True)
        row, = scope[T.TP.FIELD]
        def advance(project,worker,slot,parents,mode,hold):
            graph = graph_for(project,h)
            current = repin(project,scope)
            self.assertTrue(set(parents)<=set(T.continuity_inputs(graph,current)))
            self.assertNotIn(slot,T.roots(graph,h))
            q = worker.proposal(T.PC.digest(['scope',slot]),T.PC.digest(['packet',slot]),parents,graph)
            draft = T.DG.extend(project,[q],h)['project']
            graph = graph_for(draft,h)
            fresh = repin(draft,scope)
            self.assertIn(q['id'],T.continuity_inputs(graph,fresh))
            result = T.batch(draft,h,graph,fresh,orders)
            doc,requests,waiting = result
            self.assertEqual(requests[-1]['mode'],mode)
            self.assertIn(hold,waiting[0]['reason'])
            self.assertEqual(doc['stages'][:len(draft['stages'])],draft['stages'])
            if worker is D:
                proof = requests[0]
                self.assertEqual(proof['mode'],T.state.WORLD_PROOF)
                self.assertEqual(proof['inputs'],[*parents[:6],q['id'],*parents[6:]])
            with self.assertRaises(ValueError):
                T.resume(None,draft,h,graph,fresh,orders,result)
            return doc,q['id']

        parents = T.continuity_inputs(graph_for(p,h),scope)
        p,continuity = advance(p,I,T.REVIEW,parents,'approved-continuity-compile',T.DIRECTIVE)
        out = graph_for(p,h)[1]
        def packet(raw,support):
            return ['story-source','story-reading',row['plan'],row['stage'],row['motion'],
                    out['src-'+raw][0]['id'],out['src-'+support+'-0001'][0]['id']]
        world = packet(D.WORLD,'world-directive-support')
        wind = packet(D.WIND,'wind-transition-support')
        p,directive = advance(p,D,T.DIRECTIVE,world,'approved-air-spec',T.TRANSITION)
        p,transition = advance(p,D,T.TRANSITION,wind,T.state.AIR_REQUEST,T.AIR)
        graph = graph_for(p,h)
        current = repin(p,scope)
        ids = T.continuity_inputs(graph,current)
        self.assertTrue({continuity,directive,transition,p['stages'][-1]['id']}<=set(ids))
        doc,requests,holds = T.batch(p,h,graph,current,orders)
        self.assertEqual((doc,requests),(p,[]))
        self.assertIn(T.AIR,holds[0]['reason'])
        self.assertFalse(any(o['kind'] in (T.state.AIR_CALIBRATION,'air-tracks','wind-field')
                             for outputs in graph[1].values() for o in outputs))
        with self.assertRaises(ValueError):
            T.bindings(graph,[row])
        ref = single.F.ref(h,'unsigned-review-sequence.json',p)
        loaded,*_ = T.RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
        self.assertEqual(loaded,p)

        for fault in ('wrong-support','wrong-raw','reordered','foreign-wsp','missing-reference'):
            bad = deepcopy(p)
            stages = bad['stages']
            by = {s['id']:s for s in stages}
            st = by[transition]
            if fault in ('wrong-support','wrong-raw'):
                n = 6 if fault=='wrong-support' else 5
                for field in ('inputs','needs'):
                    st[field][n] = by[directive][field][n]
            elif fault=='reordered':
                stages.remove(st)
                stages.insert(stages.index(by[directive]),st)
            elif fault=='foreign-wsp':
                proof = stages[stages.index(st)+1]
                proof['inputs'][6] = directive
                proof['needs'][6] = directive
            else:
                stages.remove(by['src-air-model-field-reference'])
            with self.subTest(fault=fault),self.assertRaises((ValueError,T.RUN.Invalid)):
                g = graph_for(bad,h)
                T._plan(g,[row],T.roots(g,h))

    def test_deferred_guard_never_becomes_a_root_or_approval(self):
        h,p,scope,orders = prepared(self)
        row, = scope[T.TP.FIELD]
        graph = graph_for(p,h)
        parents = T.continuity_inputs(graph,scope)
        self.assertEqual(parents,[row['plan'],row['stage'],p['stages'][-1]['id'],
                                  graph[1]['src-'+T.RAW][0]['id']])
        waiting = T.batch(p,h,graph,scope,orders)
        self.assertEqual(waiting[:2],(p,[]))
        self.assertIn(T.REVIEW,waiting[2][0]['reason'])
        with self.assertRaises(ValueError):
            T.bindings(graph,[row])
        with self.assertRaises(ValueError):
            T.resume(None,p,h,graph,scope,orders,waiting)

        # These arbitrary hashes describe only an unexecuted declaration.
        q = I.proposal('1'*64,'2'*64,parents,graph)
        draft = T.DG.extend(p,[q],h)['project']
        sid = q['id']
        g = graph_for(draft,h)
        fresh = repin(draft,scope)
        self.assertEqual(T.continuity_inputs(g,fresh),[*parents,sid])
        self.assertEqual(list(g[4][sid]),parents)
        self.assertNotIn(T.REVIEW,T.roots(g,h))
        self.assertFalse(g[1][sid][0].get('source'))
        self.assertEqual(g[1][sid][0]['kind'],I.KIND)
        result = T.batch(draft,h,g,fresh,orders)
        doc,requests,holds = result
        self.assertFalse(holds)
        self.assertEqual(requests[0]['mode'],'approved-continuity-authoring')
        self.assertEqual(doc['stages'][:len(p['stages'])+1],draft['stages'])
        with self.assertRaises(ValueError):
            T.resume(None,draft,h,g,fresh,orders,result)
        full = graph_for(doc,h)
        author = requests[0]['id']
        self.assertEqual(list(full[4][author]),parents)
        self.assertEqual(list(full[5][author]),[sid])
        self.assertEqual(set(T.bindings(full,[row])[row['scene']]),set(T.WIND))
        self.assertEqual(T.batch(doc,h,full,repin(doc,scope),orders),(doc,[],[]))
        ref = single.F.ref(h,'unsigned-continuity-intake.json',doc)
        loaded,*_ = T.RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
        self.assertEqual(loaded,doc)

        for fault in ('mixed','missing-raw','missing-air','duplicate','retry','foreign-plan',
                      'foreign-guard','hidden-review','interrupted','as-data'):
            bad = deepcopy(doc)
            stages = bad['stages']
            by = {st['id']:st for st in stages}
            intake = by[sid]
            if fault in ('mixed','hidden-review','interrupted'):
                item = single.F.ref(h,fault+'.json',dict(format='unsigned-test-only',fault=fault))
                name = T.REVIEW if fault=='mixed' else 'foreign-source'
                label = name if fault=='interrupted' else T.REVIEW
                path = item['path']
                root = dict(id='src-'+name,department='world',kind='data',files=[path],
                            assets={path:{'sha256':item['sha256'],'is':'exact caller-pinned '+label}})
                stages.insert(stages.index(intake) if fault=='interrupted' else 0,root)
            elif fault=='missing-raw':
                stages.remove(by['src-'+T.RAW])
            elif fault=='missing-air':
                stages.remove(by['src-air-model-review-packet'])
            elif fault=='duplicate':
                other = I.proposal('1'*64,'3'*64,parents,graph)
                stages.insert(stages.index(intake),T.DG.extend(p,[other],h)['project']['stages'][-1])
            elif fault=='retry':
                intake['retries'] = 1
            elif fault=='as-data':
                intake['makes'][0]['kind'] = 'data'
            elif fault=='foreign-plan':
                original, = scope['bindings']['plan']
                intake['needs'][0] = original
                intake['inputs'][0] = graph[1][original][0]['id']
            else:
                st = by[author]
                st['inputs'][-1],st['guard_inputs'][0] = sid,parents[-1]
            with self.subTest(fault=fault),self.assertRaises((ValueError,T.RUN.Invalid)):
                T.bindings(graph_for(bad,h),[row])


if __name__=='__main__':
    unittest.main(verbosity=2)
