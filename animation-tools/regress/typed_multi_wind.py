"""Two original locations, independent wind declarations and an unsigned stop.

Only the entry fixture supplies inert JSON. No worker is run and no evidence,
asset, approval, signature or private grant is produced.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_scene_successor as R, typed_single_wind as single
from regress import typed_world_inputs as world
from studio import typed_wind_requests as TW


def fixture(test):
    # Supply the documentary roots at original intake. Leave the public
    # prepare, local-plan selection and every declaration check unchanged.
    original = R.TP.I.entry
    def entry(home,story,docs):
        spec = original(home,story,docs)
        spec['factory'][world.T.FIELD] = world.documents(home,world.orders_for(spec))
        return spec
    with patch.object(R.TP.I,'entry',entry):
        h,p,scope,packet,pins = R.fixture(test)
    rows = scope[TW.TP.FIELD]
    test.assertEqual(len(rows),2)
    for _ in range(3):
        _,orders,(p,requests,_) = R.replay(test,h,p,packet,pins,rows)
        test.assertTrue(requests)
    scope = single.repin(p,scope)
    g = R.graph_for(p,h)
    roots = world.T.roots(g,h,orders)
    test.assertEqual(list(roots),[row['scene'] for row in rows])
    test.assertFalse(set(TW.WIND)&scope['bindings'].keys())
    doc,requests,held = TW.batch(p,h,g,scope,orders)
    test.assertFalse(held)
    test.assertEqual([q['mode'] for q in requests if q['mode'].startswith('approved-wind-')],
                     ['approved-wind-source','approved-wind-contract','approved-wind-pin','approved-wind-field']*2)
    test.assertEqual(doc['stages'][:len(p['stages'])],p['stages'])
    test.assertEqual([s['id'] for s in doc['stages'][len(p['stages']):]],[q['id'] for q in requests])
    ref = R.F.ref(h,'two-scene-wind.json',doc)
    loaded,*_ = R.RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
    test.assertEqual(loaded,doc)
    return h,loaded,single.repin(loaded,scope),orders


class Tests(unittest.TestCase):
    def test_separate_wind_routes_and_current_guards(self):
        h,p,scope,orders = fixture(self)
        g = R.graph_for(p,h)
        by,out,_,anc,selected,guards = g
        rows = scope[TW.TP.FIELD]
        roots = world.T.roots(g,h,orders)
        self.assertEqual(TW.batch(p,h,g,scope,orders),(p,[],[]))
        held = R.CA.after_run(None,p,h,None,None,[])
        self.assertEqual((held['status'],held['next_project']),('HELD',None))
        self.assertFalse(held['executed_next_graph'] or held['production_ready'] or held['release_authorized'])
        self.assertTrue(held['holds'])
        fields,authors = [],[]
        all_roots = {s for roles in roots.values() for group in roles.values() for s in group}
        for row in rows:
            local = roots[row['scene']]
            wind = {}
            for kind in TW.WIND:
                sid, = [s for s in by if row['motion'] in selected[s]
                        and any(o['kind']==kind for o in out[s])]
                self.assertIn(sid,scope['auxiliary'])
                self.assertFalse(guards[sid] or by[sid].get('diagnostic'))
                wind[kind] = sid
            field = wind['wind-field']
            fields.append(field)
            self.assertIn(row['stages']['plan'],anc[field])
            self.assertIn(row['stages']['motion'],anc[field])
            self.assertEqual(anc[field]&all_roots,
                {s for key in TW.ROLES.values() for s in local.get(key,[])})
            self.assertIn('air-tracks',[o['kind'] for _,o in selected[field].values()])
            author, = [s for s in anc[field] if out[s][0]['kind']=='approved-continuity-authoring']
            authors.append(author)
            review, = local[TW.ROLES['continuity_author_review']]
            self.assertEqual(list(guards[author]),[out[review][0]['id']])
            self.assertEqual(selected[author][row['plan']][0],row['stages']['plan'])
        self.assertNotEqual(*fields)
        self.assertNotEqual(*authors)

        def reject(doc):
            with self.assertRaises((ValueError,R.RUN.Invalid)):
                TW.batch(doc,h,R.graph_for(doc,h),single.repin(doc,scope),orders)

        a,b = [roots[r['scene']][TW.ROLES['wind_authoring_source']][0] for r in rows]
        for fault in ('missing','swapped','repeated','foreign-guard','wrong-motion','stale-command'):
            with self.subTest(fault=fault):
                doc = deepcopy(p)
                stages = {s['id']:s for s in doc['stages']}
                if fault=='missing':
                    doc['stages'].remove(stages[b])
                if fault=='swapped':
                    for sid,other in ((a,b),(b,a)):
                        f, = by[other]['files']
                        stages[sid].update(files=[f],assets={f:{'sha256':out[other][0]['hash'],
                                            'is':'exact caller-pinned '+sid[4:]}})
                if fault=='repeated':
                    doc['stages'].append(deepcopy(stages[fields[0]]))
                if fault=='foreign-guard':
                    author = stages[authors[1]]
                    foreign, = guards[authors[0]]
                    author['needs'][-1] = guards[authors[0]][foreign][0]
                    author['guard_inputs'] = [foreign]
                if fault=='wrong-motion':
                    field = stages[fields[1]]
                    field['needs'][0] = rows[0]['stages']['motion']
                    field['inputs'][0] = rows[0]['motion']
                if fault=='stale-command':
                    stages[fields[1]]['retries'] = 1
                reject(doc)
        Path(out[b][0]['path']).write_text('{}',encoding='utf-8')
        reject(p)


if __name__=='__main__':
    unittest.main()
