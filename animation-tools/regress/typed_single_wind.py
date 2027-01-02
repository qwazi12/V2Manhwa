"""One-scene world and wind declarations using only inert source references.

The JSON placeholders are explicitly test-only. No source proof, signature,
review, world model, wind, audio or private stage is created or executed.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import design_work_inputs as inputs, typed_resume_scope as single
from studio import typed_state_requests as state, typed_wind_requests as T

R,F,PC = single.R,single.F,T.PC


def repin(p,scope):
    claimed = {s for ids in scope['bindings'].values() for s in ids}
    claimed.update(s for r in scope[T.TP.FIELD] for s in r['stages'].values())
    return dict(scope,project_sha256=PC.digest(p),
                auxiliary=[s['id'] for s in p['stages'] if s['id'] not in claimed])


def assert_scene_lineage(test,project,scope,graph,target):
    """Only exact actor design authorizations can link the design plan to a scene."""
    from studio import typed_actor_inputs as actor, typed_component_inputs as component
    by,out,edges,anc,selected,guards = graph
    row, = scope[T.TP.FIELD]
    design, = scope['bindings']['plan']
    pair = set(component.planned(by))
    test.assertEqual(len(pair),2)
    test.assertIn(design,anc[target])
    test.assertTrue(pair<=anc[target])
    actor.validate_project(project)
    used,visited = set(),set()
    pending = [target]
    while pending:
        sid = pending.pop()
        if sid in visited:
            continue
        visited.add(sid)
        direct = edges[sid]
        if direct & pair:
            test.assertEqual(direct & pair,pair)
            test.assertTrue(pair<={p for p,_ in selected[sid].values()})
            mode = T.RUN.coordinator_mode(by[sid])
            from studio import typed_component_transport as transport
            if mode==transport.PRQ.MODE:
                role = by[sid]['makes'][0]['role']
                test.assertIn(role,{transport.ROLE+a for a in scope['cast']})
                direct_job = selected[sid][by[sid]['inputs'][0]][0]
                transport._job(project,role.split('@')[1],by[direct_job])
                test.assertEqual(set(guards[sid]),{
                    out[scope['bindings'][k][0]][0]['id'] for k in transport.TD.TOOLS})
                test.assertTrue(transport.PRQ.validate_inputs(
                    by[sid],by,selected[sid],transport.TD._home(by)))
            elif mode=='design-art-jobs':
                test.assertTrue(component.references(by,by[sid]))
            else:
                test.assertFalse(guards[sid])
                test.assertIn(mode,(actor.TA.GO.C2,actor.TA.DA.RECIPE_KIND))
                test.assertIn(actor.TR.PACK,selected[sid])
            used.add(mode)
            direct = direct-pair
        pending.extend(direct)
    test.assertEqual(used,{actor.TA.GO.C2,actor.TA.DA.RECIPE_KIND,'design-art-jobs','provider-request'})
    test.assertNotIn(design,visited)
    test.assertEqual({s for s in visited if any(o['kind']=='plan-2' for o in out[s])},
                     {row['stages']['plan']})
    test.assertEqual(list(selected[row['stages']['plan']]),[row['runtime_plan']])


def source(h):
    return F.ref(h,'native-prop-review.json',dict(format='state-test-only',approved=False))


def documents(h):
    """Only inert original references. The factory owns every source stage."""
    refs = {}
    for key in T.ROLES.values():
        if key in T.OPTIONAL:
            continue
        ref = F.ref(h,key+'.json',dict(format='unsigned-test-only',role=key,approved=False))
        refs[key] = [ref] if key in T.MANY else ref
    return {T.FIELD:refs,state.FIELD:{state.REVIEW:source(h)}}


def intake_args(h):
    entry,report = h/'spec.json',h/'setup-entry-report.json'
    return str(entry),PC.sha(entry.read_bytes()),str(report),PC.sha(report.read_bytes())


def prepared(test):
    # Extend only the test story before its initial prepare. All production
    # readers, the layout relocation and both prepares run unchanged.
    original = inputs.entry
    refs = {}
    def entry(home,*args,**kwargs):
        spec,other = original(home,*args,**kwargs)
        test.assertFalse({T.FIELD,state.FIELD}.intersection(spec['factory']))
        refs.update(documents(home))
        spec['factory'].update(refs)
        return spec,other
    with patch.object(inputs,'entry',entry):
        h,p,scope,packet,pins = single.fixture(test)
    report,base,current = F.APP.prepared(*intake_args(h))
    test.assertTrue(current['production_blocking'])
    test.assertEqual(p['stages'][:len(base['stages'])],base['stages'])
    factory = F.load(report['outputs']['factory-spec.json'])
    graph = R.graph_for(p,h)
    for field,resolve in ((T.FIELD,T.roots),(state.FIELD,state.roots)):
        roots = resolve(graph,h)
        test.assertEqual(set(roots),set(refs[field]))
        for role,ref in refs[field].items():
            sid, = roots[role]
            o, = graph[1][sid]
            old = ref[0] if role in T.MANY else ref
            item = dict(old,path=str(h/Path(old['path']).name))
            test.assertEqual(factory[field][role],[item] if role in T.MANY else item)
            test.assertEqual(current['inputs'][sid[4:]],dict(item,id=o['id'],stage=sid))
            test.assertEqual(pins[o['id']]['sha256'],item['sha256'])
    rows = scope[T.TP.FIELD]
    for _ in range(3):
        _,orders,(p,requests,_) = R.replay(test,h,p,packet,pins,rows)
        test.assertTrue(requests)
    return h,p,repin(p,scope),orders


def fixture(test,base=None):
    h,p,scope,orders = base or prepared(test)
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
        roots = T.roots(R.graph_for(p,h),h)
        omitted = {s for group in roots.values() for s in group}
        missing = dict(p,stages=[st for st in p['stages'] if st['id'] not in omitted])
        _,partial,held = T.batch(missing,h,R.graph_for(missing,h),repin(missing,scope),orders)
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
        assert_scene_lineage(self,doc,scope,graph,field)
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
        args = intake_args(h)
        source.write_text('{}',encoding='utf8')
        with self.assertRaises(ValueError):
            F.APP.prepared(*args)
        with self.assertRaises(ValueError):
            T.roots(graph,h)
        with self.assertRaises(ValueError):
            T.batch(doc,h,graph,scope,orders)


if __name__=='__main__':
    unittest.main(verbosity=2)
