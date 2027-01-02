"""One-scene declaration coverage only. All intake pins are inert test labels.

The original catalog fixture supplies symbolic component returns. No packet,
independent observation, credential, signed event or worker output is created.
"""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_single_adoption as A
from studio import department_stage_requests as DS, typed_pose_projection as V

PC,TA,TP,I = A.PC,A.TA,A.poses,V.I
EVENT = 'test-only-no-source-grant'


def fixture(test):
    home,base,scope,roles,plan,pins = A.fixture(test)
    who, = scope['cast']
    work = TA.CSR._current(scope,base['character_order_scope'])
    owners = {}
    for sid,outputs in TA.TR._graph(base,home)[1].items():
        for o in outputs:
            i = o['id']
            owners[i] = sid
            pins.setdefault(i,A.pin(i,o['kind'],o.get('hash') or PC.digest(['test-only',i])))
    requests = []
    record,emit,poses = A.MI.declaration_fixture(
        work,base,home,owners,pins,requests,work['actors'][who]['subject'],intake_event=EVENT)
    actors = {}
    for stem in ('character-sheet','skeleton','component-observation','component-materialized'):
        key = stem+'@'+who
        actors[key] = roles[key]
        for sid in actors[key]:
            record(key,sid)
    key = 'assembly-jobs@'+who
    actors[key] = roles[key]
    assembly, = actors[key]
    jobs = plan['component_jobs'][who]['jobs']
    units = [(j['side'],j['component']['part']) for j in jobs]
    evidence = poses(assembly,[j['id'] for j in jobs],units)
    final = emit('articulation@'+who,scoped=True)

    # Exercise the public declaration-only command and its independent loader.
    prior = A.F.ref(home,'prior.json',base)
    bundle = A.F.ref(home,'poses.json',dict(format=TA.DG.RULES,requests=requests))
    path = home/'composed-poses.json'
    with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
        code = A.F.APP.main(['compose','--project',prior['path'],'--project-sha256',prior['sha256'],
                             '--requests',bundle['path'],'--requests-sha256',bundle['sha256'],
                             '--output',str(path)])
    test.assertEqual(code,0,err.getvalue())
    result = json.loads(out.getvalue())
    test.assertEqual(result['status'],'UNEXECUTED_PRODUCTION_DECLARATIONS')
    test.assertFalse(result['media_authorized'] or result['release_authorized'])
    doc,_,_ = TA.RUN.load(path,None,expected_project_sha=result['project_sha256'])
    test.assertEqual(doc['stages'][:len(base['stages'])],base['stages'])
    graph = TA.TR._graph(doc,home)
    test.assertEqual(list(graph[4][final])[3:],evidence)
    current = TA.runtime_scope(doc,home)
    test.assertEqual(current['bindings'],scope['bindings'])
    test.assertEqual(current['rates'],[24,48,60])
    native,index = TP._index(work,graph)
    test.assertEqual(list(index),[q['id'] for q in requests])
    suites,packets = {},{}
    slots = TP.P.NC.pose_slots()
    for q in requests:
        params = q['params']
        if q['mode']==A.MI.PR.PLAN_MODE:
            groups = {}
            slot = slots[len(suites)]
            test.assertEqual(params['job'],PC.digest([work['actors'][who]['order_sha256'],slot]))
            suites[slot] = (dict(job=params['job']),groups)
        elif q['mode']==A.MI.PR.LAYER_MODE:
            groups[TP.P._unit(params)] = params
        elif q['mode']==I.MODE:
            packets[q['id']] = q['inputs'][0]
    test.assertEqual(len(packets),len(slots)*len(set(units)))
    test.assertEqual(len(suites),45)
    bound = TP._bindings(work,graph,actors,index,{who:suites},packets)
    rules = PC.requirements(source_mode=work['source_mode'],cast=[who],
                            rates=work['rates'],**work['profile'])
    test.assertEqual(set(bound)-actors.keys(),native.keys())
    return home,doc,current,rules,graph,bound,index,{i:pins[i] for i in index}


class Tests(unittest.TestCase):
    def test_complete_inert_intake_declarations_only(self):
        home,doc,scope,rules,graph,bound,index,pins = fixture(self)
        before = PC.digest([doc,scope,bound,pins])
        V._policy(TP.RUN.PL.POLICY)
        def inventory(mapping=bound,labels=pins,event=EVENT):
            return V._inventory(doc['name'],event,scope,rules,graph,mapping,labels)
        packets = inventory()
        workers = V._declarations(scope,rules,graph,bound,index,packets)
        producers = packets['shared_producers'].keys()
        self.assertTrue(all(TP.RUN.media_stage(graph[0][i]) for i in producers))
        self.assertFalse(packets['execution_authorized'] or packets['provider_authorized']
                         or packets['production_release'])
        waiting = set()
        for key,ids in workers.items():
            DS._bound_role(key,rules[key],ids,graph,scope)
            dependencies = {bool(graph[3][i] & producers) for i in ids}
            self.assertEqual(len(dependencies),1)
            if True in dependencies:
                waiting.add(key)
        independent = workers.keys()-waiting
        sources = packets['roles'].keys()
        self.assertEqual((len(independent),len(waiting),len(sources)),(406,226,45))
        self.assertTrue(workers.keys().isdisjoint(sources))
        self.assertEqual({i for ids in workers.values() for i in ids},index.keys()-producers)
        self.assertTrue(all(k.startswith(V.PREFIX) and bound[k] for k in sources))

        # A complete declaration map cannot authorize even one private role.
        from gateset import ROUTES
        audit = PC.examine(PC.canon(doc),PC.canon(scope),PC.digest(scope),
                           policy=TP.RUN.PL.POLICY,routes=ROUTES,home=home,root=ROOT)
        self.assertFalse(audit['production_ready'])
        self.assertIsNone(audit['contract'])
        self.assertIsNone(audit['current_actor_design_scope'])
        missing = {r['role'] for r in audit['structural_faults'] if r['code']=='MISSING_ROLE'}
        self.assertTrue(workers.keys()|sources <= missing)
        self.assertTrue(index.keys().isdisjoint(r['stage'] for r in audit['bound_rows']))
        with self.assertRaisesRegex(ValueError,'signed one-scene'):
            V.checked(None,doc,home,scope,rules,stages=doc['stages'],policy=TP.RUN.PL.POLICY)
        with self.assertRaises(ValueError):
            TP.checked(None,doc,home,scope,[],None)

        first,second = sorted(sources)[:2]
        a,*rest = bound[first]
        other,*tail = bound[second]
        for case,changed in (
                ('omitted',rest),('duplicate',[a,a,*rest]),('foreign slot',[other,*rest])):
            with self.subTest(case=case),self.assertRaises(ValueError):
                inventory({**bound,first:changed})
        with self.assertRaises(ValueError):
            inventory({**bound,first:[other,*rest],second:[a,*tail]})
        if rest:
            with self.assertRaises(ValueError):
                V._declarations(scope,rules,graph,{**bound,first:[*rest,a]},index,packets)
        with self.assertRaises(ValueError):
            inventory(event='different-test-event')
        with self.assertRaises(ValueError):
            inventory(labels={**pins,a:dict(pins[a],sha256=pins[other]['sha256'])})
        wrong = dict(TP.RUN.PL.POLICY)
        wrong['human'] = {**wrong['human'],V.AMI.PACKET_REVIEW:'owner'}
        with self.assertRaises(ValueError):
            V._policy(wrong)
        self.assertEqual(before,PC.digest([doc,scope,bound,pins]))
        self.assertFalse(list(home.rglob('manifest.json')))
        print('Inert pose declarations only. 406 roles independent of packets, 226 dependent, '
              '45 packet roles. No signed packet, approval or execution.')


if __name__=='__main__':
    unittest.main()
