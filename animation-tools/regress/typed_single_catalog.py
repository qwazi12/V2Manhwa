"""One-scene typed story through C3 catalog declarations at 24 fps.

Every return, measurement and pack below is inert test metadata. Only
the ordinary declaration CLI may compose it. Live intake and adoption
still require the actual run, its receipts and independent approvals.
"""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_single_actor_setup as setup, typed_component_returns as F
from studio import typed_component_catalog as catalog, typed_single_design as single

R,TA,PC = catalog.returns,catalog.TA,catalog.PC
E,transport = R.E,R.TCT


def fixture(test,fps=24):
    """Keep the original plan and its guards on the ordinary component route."""
    base,home,scope,*metadata = setup.fixture(test,fps=fps)
    test.assertEqual(scope['rates'],[24,48,60])
    test.assertEqual(len(scope['cast']),1)
    test.assertTrue(single.ready(base,scope,R.TR._graph(base,home),home))
    jobs = transport.continuation(base,home,scope,*metadata)
    test.assertEqual([q['mode'] for q in jobs['requests']],['design-art-jobs'])
    p = jobs['project']
    request = transport.continuation(p,home,TA.runtime_scope(p,home),*metadata)
    test.assertEqual([q['mode'] for q in request['requests']],[transport.PRQ.MODE])
    p = request['project']
    s = TA.runtime_scope(p,home)
    evidence = E.continuation(p,home,s,*metadata,limit=len(E.KINDS))
    test.assertEqual(len(evidence['requests']),len(E.KINDS))
    doc,_,current,plan,pins = F.fixture(test,projection=(p,home,s,metadata,evidence))
    graph = R.TR._graph(doc,home)
    selection = R._selection(graph,plan)
    groups,_ = R._groups(doc,graph,plan,selection,plan['component_jobs'],pins)
    returns = [q for batch in groups.values() for q in batch]
    result = catalog._propose(doc,home,current,plan,pins)
    requests = jobs['requests']+request['requests']+evidence['requests']+returns+result['requests']
    return home,base,scope,doc,plan,pins,result,requests


class Tests(unittest.TestCase):
    home = setup.Tests.home
    prepare = setup.Tests.prepare
    next_metadata = setup.Tests.next_metadata
    compose = setup.Tests.compose
    prepared = setup.Tests.prepared

    def test_single_scene_catalog(self):
        home,base,scope,doc,plan,pins,result,requests = fixture(self)
        project = result['project']
        self.assertTrue(result['holds'])
        self.assertTrue(all(result[k] is False for k in ('can_execute','provider_authorized',
            'actual_source_grant_verified','media_authorized','release_authorized','production_release')))
        self.assertEqual(project['stages'][:len(base['stages'])],base['stages'])
        self.assertEqual([s['id'] for s in project['stages'][len(base['stages']):]],
                         [q['id'] for q in requests])

        # Rebuild the complete C3 extension from the actor setup in one CLI call.
        a = F.entry.ref(home,'single-c3-base.json',base)
        b = F.entry.ref(home,'single-c3-requests.json',dict(format=TA.DG.RULES,requests=requests))
        target = home/'single-c3-project.json'
        with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
            rc = F.entry.APP.main(['compose','--project',a['path'],'--project-sha256',a['sha256'],
                '--requests',b['path'],'--requests-sha256',b['sha256'],'--output',str(target)])
        self.assertEqual(rc,0,err.getvalue())
        loaded,_,_ = TA.RUN.load(target,home/'out',expected_project_sha=PC.sha(target.read_bytes()))
        self.assertEqual(loaded,project)
        self.assertEqual(PC.rates_of(loaded),[24,48,60])
        current = TA.runtime_scope(loaded,home)
        self.assertEqual(current['bindings'],scope['bindings'])
        self.assertTrue({q['id'] for q in requests}<=set(current['auxiliary']))
        graph = R.TR._graph(loaded,home)
        self.assertTrue(single.ready(loaded,current,graph,home))
        by,out,_,anc,selected,guards = graph
        who, = current['cast']
        roles = result['actor_stages']
        def one(stem):
            i, = roles[stem+'@'+who]
            return i
        job,batch,pack = map(one,('component-art-jobs',R.BATCH,R.PACK))
        observation,recipe,multi = map(one,('component-observation','component-recipe','multiview'))
        parts = roles['component-materialized@'+who]
        entries = plan['component_packs'][who]['items']
        self.assertEqual(list(selected[pack]),[job,batch])
        self.assertEqual(list(selected[observation]),[job,pack,one('character-sheet'),one('skeleton')])
        self.assertEqual(list(selected[recipe]),[*selected[observation],observation])
        self.assertEqual(list(selected[multi]),[recipe,*parts])
        self.assertIn(R.TR.PACK,anc[multi])
        self.assertNotIn('design-adoption@'+who,roles)
        self.assertEqual(len(parts),len(entries))
        # Rebuild both IDs independently from the native actor order, the
        # exact role, drawing declaration and all original settlement inputs.
        work = TA.CSR._current(current,project['character_order_scope'])
        order = work['actors'][who]['order_sha256']
        inputs = [job,*(one('component-'+k) for k in
                      ('authorization','terminal-content','terminal','charge','settlement'))]
        for part,item in zip(parts,entries,strict=True):
            raw = item['raw']['id']
            d = out[raw][0]['draws']
            self.assertEqual(d['item'],item['job'])
            def expected(stem,parents):
                return 'char-'+PC.digest([stem+'@'+who,order,dict(draws=d),parents])[:32]
            source = expected(R.SOURCE,inputs)
            self.assertEqual(list(selected[source]),inputs)
            self.assertEqual(raw,expected(R.RAW,[*inputs,source]))
            self.assertEqual(list(selected[raw]),[*inputs,source])
            self.assertEqual(list(selected[raw])[-1],source)
            self.assertIn(raw,selected[batch])
            self.assertIn(source,anc[part])
            self.assertEqual(list(selected[part]),[recipe,raw])
            self.assertEqual(out[part][0]['path'],catalog.CC.filename(dict(id=item['job'])))
            self.assertFalse(guards[part])
            self.assertTrue(TA.RUN.media_stage(by[part]))

        resumed = catalog._propose(loaded,home,current,dict(plan,project=loaded),pins)
        self.assertEqual((resumed['requests'],resumed['project']),([],loaded))
        stopped = TA.after_run(None,loaded,home,target,PC.sha(target.read_bytes()),[])
        self.assertEqual((stopped['status'],stopped['next_project']),('HELD',None))
        self.assertFalse(stopped['executed_next_graph'] or stopped['production_ready'] or stopped['release_authorized'])
        with self.assertRaises(F.entry.APP.Held):
            F.entry.APP.verify_data_graph(loaded)
        with self.assertRaises(ValueError):
            catalog.checked(None,doc,home,TA.runtime_scope(doc,home),[],{})
        with self.assertRaises(ValueError):
            TA.adoption(None,loaded,home,current,[],{})

        # A syntactically valid graph with a different job's raw is still wrong.
        bad = deepcopy(loaded)
        swapped = {st['id']:st for st in bad['stages']}
        for key in ('needs','inputs'):
            swapped[parts[0]][key][-1] = swapped[parts[1]][key][-1]
        bad_scope = TA.runtime_scope(bad,home)
        with self.assertRaises(ValueError):
            catalog._propose(bad,home,bad_scope,dict(plan,project=bad),pins)
        self.assertFalse(list(home.rglob('*.png')))


if __name__=='__main__':
    unittest.main()
