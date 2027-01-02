"""One-scene world and wind declarations using only inert source references.

The JSON placeholders are explicitly test-only. No source proof, signature,
review, world model, wind, audio or private stage is created or executed.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_resume_scope as single
from studio import typed_wind_requests as T

R,F,PC = single.R,single.F,T.PC


def repin(p,scope):
    claimed = {s for ids in scope['bindings'].values() for s in ids}
    claimed.update(s for r in scope[T.TP.FIELD] for s in r['stages'].values())
    return dict(scope,project_sha256=PC.digest(p),
                auxiliary=[s['id'] for s in p['stages'] if s['id'] not in claimed])


def prepared(test):
    h,p,scope,packet,pins = single.fixture(test)
    rows = scope[T.TP.FIELD]
    for _ in range(3):
        _,orders,(p,requests,_) = R.replay(test,h,p,packet,pins,rows)
        test.assertTrue(requests)
    return h,p,repin(p,scope),orders


def documents(h,p):
    """Append only to this unsigned disposable copy before any runner grant."""
    appended = []
    def source_stage(label,ref,department):
        path = ref['path']
        appended.append(dict(id='src-'+label,kind='data',department=department,files=[path],
            assets={path:{'sha256':ref['sha256'],'is':'exact caller-pinned '+label}}))
    refs = {}
    for key in T.ROLES.values():
        if key in T.OPTIONAL:
            continue
        ref = F.ref(h,key+'.json',dict(format='unsigned-test-only',role=key,approved=False))
        refs[key] = [ref] if key in T.MANY else ref
    T.attach(refs,source_stage)
    return dict(p,stages=p['stages']+appended)


def fixture(test,base=None):
    h,p,scope,orders = base or prepared(test)
    p = documents(h,p)
    scope = repin(p,scope)
    doc,requests,holds = T.batch(p,h,R.graph_for(p,h),scope,orders)
    test.assertFalse(holds)
    test.assertEqual(doc['stages'][:len(p['stages'])],p['stages'])
    test.assertEqual([q['mode'] for q in requests if q['mode'].startswith('approved-wind-')],
                     ['approved-wind-source','approved-wind-contract','approved-wind-pin','approved-wind-field'])
    test.assertTrue(all(not s.get('diagnostic') for s in doc['stages'][len(p['stages']):]))
    return h,doc,repin(doc,scope),orders


class Tests(unittest.TestCase):
    def test_exact_clock_and_independent_world_inputs(self):
        base = prepared(self)
        h,p,scope,orders = base
        rows = scope[T.TP.FIELD]
        row, = rows
        _,partial,held = T.batch(p,h,R.graph_for(p,h),scope,orders)
        self.assertEqual([q['mode'] for q in partial],['approved-source-continuity'])
        self.assertIn('continuity-author-source',held[0]['reason'])
        self.assertIn('continuity-author-review',held[0]['reason'])
        with self.assertRaises(ValueError):
            T.bindings(R.graph_for(p,h),rows)
        h,doc,scope,orders = fixture(self,base)
        ref = F.ref(h,'unsigned-wind-graph.json',doc)
        loaded,*_ = T.RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
        self.assertEqual(loaded,doc)
        graph = R.graph_for(doc,h)
        _,out,_,anc,selected,guards = graph
        self.assertEqual(T.batch(doc,h,graph,scope,orders),(doc,[],[]))
        wind = T.bindings(graph,rows)[row['scene']]
        self.assertEqual(set(wind),set(T.WIND))
        field, = wind['wind-field']
        self.assertIn(row['stages']['motion'],anc[field])
        self.assertIn(row['stages']['plan'],anc[field])
        self.assertNotIn(scope['bindings']['plan'][0],anc[field])
        self.assertTrue(set(wind[k][0] for k in T.WIND)<=set(scope['auxiliary']))
        self.assertIn('air-tracks',[o['kind'] for _,o in selected[field].values()])
        held = T.scenes.CA.after_run(None,doc,h,ref['path'],ref['sha256'],[])
        self.assertEqual((held['status'],held['next_project']),('HELD',None))
        self.assertFalse(held['executed_next_graph'] or held['production_ready'] or held['release_authorized'])
        author, = [s for s in anc[field] if out[s][0]['kind']=='approved-continuity-authoring']
        self.assertEqual(len(guards[author]),1)
        ledger, = [s for s in anc[field] if out[s][0]['kind']=='approved-source-continuity']
        for fault in ('swapped-guard','foreign-ledger','duplicate-original','changed-command'):
            altered = deepcopy(doc)
            stages = {s['id']:s for s in altered['stages']}
            if fault=='swapped-guard':
                st = stages[author]
                st['inputs'][-1],st['guard_inputs'][0] = st['guard_inputs'][0],st['inputs'][-1]
            if fault=='foreign-ledger':
                st = stages[ledger]
                sid, = scope['bindings']['plan']
                st['needs'][0],st['inputs'][0] = sid,out[sid][0]['id']
            if fault=='duplicate-original':
                sid, = scope['bindings']['approved-source-continuity']
                st = stages[ledger]
                for key in ('needs','inputs'):
                    st[key] = stages[sid][key]
            if fault=='changed-command':
                stages[field]['retries'] = 1
            with self.subTest(fault=fault),self.assertRaises((ValueError,T.RUN.Invalid)):
                T.bindings(R.graph_for(altered,h),rows)
        source = Path(out['src-wind-authoring-source'][0]['path'])
        source.write_text('{}',encoding='utf8')
        with self.assertRaises(ValueError):
            T.roots(graph,h)


if __name__=='__main__':
    unittest.main(verbosity=2)
