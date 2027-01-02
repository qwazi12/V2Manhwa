"""One prepared story with its actual C2, C3, adoption and pose declarations.

Use only inert JSON for metric inputs. The synthetic observation roots never
exist on disk. No scene, media, worker, signature or approval is produced.
"""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_single_adoption as A, typed_layout_requests as L
from regress.setup_standstill import relocate
from studio import typed_layout_discovery as D

F,PC,TA = L.F,A.PC,A.TA


def fixture(test,fps=24):
    old,p,packet,pins = A.metric_fixture(test,fps)
    prior,inputs,pins = L.fixture(test,old,F.B,metric=(p,packet,pins))
    # The ordinary prepare command must own every local metric document.
    # Use a fresh directory to avoid overwriting any factory output.
    home = F.Tests.home(test)
    spec = relocate(home,F.load(dict(path=old/'spec.json')))
    docs = inputs['metric_documents']
    refs = [F.ref(home,d['pin']['id'].split(':',1)[1],d['raw']) for d in reversed(docs)]
    spec['factory'][D.intake.FIELD] = refs
    report,args = F.Tests.prepare(test,home,spec)
    _,prepared,current = F.APP.prepared(*args)
    test.assertTrue(current['production_blocking'])
    test.assertEqual(PC.rates_of(prepared),[24,48,60])
    scope = F.load(report['outputs']['production-scope.json'])
    declared = {r['id']:r for k,r in current['inputs'].items() if k.startswith(D.intake.PREFIX)}
    test.assertEqual({i:r['sha256'] for i,r in declared.items()},
                     {d['pin']['id']:d['pin']['sha256'] for d in docs})
    test.assertTrue({r['stage'] for r in declared.values()}<=set(scope['auxiliary']))
    # Retain every generated command and unresolved pose input. Replace only
    # the temporary metric fixture roots with the newly prepared sources.
    before = F.load(dict(path=old/'setup-project.json'))
    original = {st['id'] for st in before['stages']}
    test.assertTrue(original<={st['id'] for st in prepared['stages']})
    later = []
    for st in prior['stages']:
        if st['id'] in original:
            continue
        if 'run' in st:
            later.append(st)
            continue
        i, = L.RUN.stage_artifact_ids(st,old)
        if i in declared:
            continue
        test.assertEqual(st['kind'],A.MI.AMI.PACKET)
        path, = st['files']
        target = home/Path(path).name
        test.assertFalse(target.exists())
        later.append(dict(st,files=[str(target)],assets={str(target):st['assets'][path]}))
    project = dict(prepared,stages=prepared['stages']+later)
    graph = TA.TR._graph(project,home)
    # The second prepare adds all fixed layout tables with metric documents.
    from studio import typed_scene_discovery as scene
    model, = graph[1][scene.MODEL]
    test.assertEqual((model['path'],model['hash']), (str(scene.W.MODEL),scene.MODEL_SHA256))
    test.assertEqual(PC.sha(scene.W.MODEL.read_bytes()),scene.MODEL_SHA256)
    test.assertNotIn(model['id'],pins)
    pins[model['id']] = L.pin(model['id'],'data',scene.MODEL_SHA256)
    for label,(path,digest) in scene.IT.TABLES.items():
        if label=='segment-model':
            continue
        table, = graph[1]['src-'+label]
        test.assertEqual((table['id'],table['path'],table['hash']),
                         ('src:'+path,str(ROOT/path),digest))
        test.assertEqual(PC.sha((ROOT/path).read_bytes()),digest)
        test.assertNotIn(table['id'],pins)
        pins[table['id']] = L.pin(table['id'],'data',digest)
    for outputs in graph[1].values():
        for o in outputs:
            if o.get('source'):
                test.assertEqual(pins[o['id']]['sha256'],o['hash'])
    test.assertEqual(TA.runtime_scope(project,home)['rates'],scope['rates'])
    return home,project,graph,inputs,pins


class Tests(unittest.TestCase):
    def test_current_rig_and_articulation_to_layout(self):
        h,p,graph,inputs,pins = fixture(self)
        sid,_ = D._target(p)
        fields,ancestry = D.selection(graph,sid)
        self.assertEqual(fields['metric_work'],inputs['metric_work']['pin']['id'])
        self.assertCountEqual(fields['metric_documents'],[d['pin']['id'] for d in inputs['metric_documents']])
        self.assertEqual(len(fields['metric_documents']),5)
        actor, = PC.strict(inputs['actor_binding']['raw'])['actors']
        self.assertTrue({actor[k]['id'] for k in L.T.A.ROLES}<=ancestry)
        ref = F.ref(h,'layout-base.json',p)
        hold = D.CA.after_run(None,p,h,ref['path'],ref['sha256'],[])
        self.assertEqual((hold['status'],hold['next_project']),('HELD',None))
        self.assertIn('signed original source',hold['holds'][0]['reason'])
        self.assertFalse(hold['executed_next_graph'] or hold['production_ready'] or hold['release_authorized'])
        plan = L.T.continuation(p,h,inputs,pins)
        self.assertEqual(tuple(q['mode'] for q in plan['requests']),tuple(L.LM.MODES))
        self.assertFalse(any(plan[k] for k in ('provider_authorized','actual_source_grant_verified',
                                            'can_execute','media_authorized','production_release')))
        review,returned = plan['requests']
        self.assertEqual(review['inputs'][-2:],[actor[k]['id'] for k in ('rig','articulation')])
        self.assertEqual(returned['inputs'],[review['id']])
        def encode(env):
            return None if env is None else dict(pin=env['pin'],raw_utf8=env['raw'].decode())
        data = {k:encode(v) for k,v in inputs.items() if k!='metric_documents'}
        data['metric_documents'] = [encode(d) for d in inputs['metric_documents']]
        request = F.ref(h,'layout-requests.json',dict(format=L.SP.REQUEST_FORMAT,inputs=data,
                        current_pins=pins,source_event=PC.strict(inputs['metric_work']['raw'])['source_event']))
        target = h/'layout-successor.json'
        with contextlib.redirect_stdout(io.StringIO()) as out,contextlib.redirect_stderr(io.StringIO()) as err:
            rc = F.APP.main(['continue-scene','--project',ref['path'],'--project-sha256',ref['sha256'],
                '--request',request['path'],'--request-sha256',request['sha256'],'--output',str(target)])
        self.assertEqual(rc,0,err.getvalue())
        result = PC.strict(out.getvalue())
        self.assertFalse(result['release_authorized'] or result['media_authorized'])
        actual,_,_ = L.RUN.load(target,None,expected_project_sha=result['project_sha256'])
        self.assertEqual(actual,plan['project'])
        self.assertEqual(L.T.continuation(actual,h,inputs,pins)['requests'],[])
        stale = deepcopy(pins)
        stale[actor['articulation']['id']]['version'] += 1
        with self.assertRaises(ValueError):
            L.T.continuation(p,h,inputs,stale)
        self.assertFalse(list(h.rglob('*.png')))


if __name__=='__main__':
    unittest.main(verbosity=2)
