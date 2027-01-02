"""One ordinary scene from the existing C3 catalog into the metric planner.

Only declarations and inert JSON. No packet files, observations, private reads,
approvals, worker execution or media. The live runner must hold without a grant.
"""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import character_setup as F, typed_single_catalog as C, typed_design_requests as design
from regress import typed_metric_integrity as MI
from regress.source_fixture_helpers import pin
from studio import typed_metric_discovery as discovery, typed_pose_requests as poses

PC,TA,TM = C.PC,C.TA,discovery.TM


def fixture(test,fps=24):
    """Use the exact single-actor catalog members to derive guarded assembly."""
    h,_,_,_,_,pins,plan,_ = C.fixture(test,fps)
    p = plan['project']
    s = TA.runtime_scope(p,h)
    graph = TA.TR._graph(p,h)
    by,out = graph[:2]
    who, = s['cast']
    roles = deepcopy(plan['actor_stages'])
    work = TA.CSR._current(s,p['character_order_scope'])
    rows = {k:[(sid,out[sid][0]) for sid in ids] for k,ids in roles.items() if k.endswith('@'+who)}
    with test.assertRaises(ValueError):
        TA.adoption(None,p,h,s,[],{})
    requests = TA._adoption_requests(work,who,rows)
    test.assertEqual([q['mode'] for q in requests],['canonical-asset-catalog','canonical-asset-pack',
        TA.A.CC.LINK_KIND,TA.DA.ADOPT_KIND,TA.A.AP.JOBS])
    doc,missing = TA._extend(p,h,requests)
    test.assertEqual(missing,requests)
    test.assertEqual(TA._extend(doc,h,requests),(doc,[]))
    test.assertEqual(doc['stages'][:len(by)],p['stages'])
    for k,v in rows.items():
        roles[k] = [sid for sid,_ in v]
    return h,doc,TA.runtime_scope(doc,h),roles,plan,pins


def _poses(test,h,p,s,roles,plan,pins):
    """Use the catalog's actual component job IDs and the native pose slots."""
    work = TA.CSR._current(s,p['character_order_scope'])
    who, = s['cast']
    def who_roles(stem):
        return roles[stem+'@'+who]
    project = deepcopy(p)
    graph = TA.TR._graph(project,h)
    owners = {}
    for sid,outputs in graph[1].items():
        for o in outputs:
            i = o['id']
            owners[i] = sid
            if i not in pins:
                pins[i] = pin(i,o['kind'],o.get('hash') or PC.digest(['TEST_ONLY',i]))
            test.assertEqual(pins[i]['kind'],o['kind'])
            if o.get('source'):
                test.assertEqual(pins[i]['sha256'],o['hash'])
    declarations = []
    record,emit,pose_declarations = MI.declaration_fixture(
        work,project,h,owners,pins,declarations,work['actors'][who]['subject'])
    for stem in ('character-sheet','skeleton','component-observation','component-materialized'):
        for sid in who_roles(stem):
            record(stem+'@'+who,sid)
    jobs = plan['component_jobs'][who]['jobs']
    units = [(j['side'],j['component']['part']) for j in jobs]
    assembly, = who_roles('assembly-jobs')
    evs = pose_declarations(assembly,[j['id'] for j in jobs],units)
    final = emit('articulation@'+who,scoped=True)
    doc = TA.DG.extend(project,declarations,h)['project']
    graph = TA.TR._graph(doc,h)
    test.assertEqual(list(graph[4][final]),[*who_roles('character-sheet'),*who_roles('skeleton'),assembly,*evs])
    # Replay the same per-pose identities and packet ownership as the actor
    # planner. Each external packet is an absent declaration, never a file.
    _,index = poses._index(work,graph)
    packets,suites = {},{}
    slots = iter(TM.pose_slots())
    for q in declarations:
        if q['mode']==MI.PR.PLAN_MODE:
            groups = {}
            suites[next(slots)] = (dict(job=q['params']['job']),groups)
        elif q['mode']==MI.PR.LAYER_MODE:
            groups[MI.P._unit(q['params'])] = q['params']
        elif q['mode']==MI.AMI.SOURCE:
            observer,_,packet = q['needs']
            packets[packet] = observer
            test.assertFalse(Path(graph[1][packet][0]['path']).exists())
    actors = {k:v for k,v in roles.items() if k.endswith('@'+who)}
    bound = poses._bindings(work,graph,actors,index,{who:suites},packets)
    test.assertEqual(bound['articulation@'+who],[final])
    return doc


def metric_fixture(test,fps=24):
    """Return the actual extended graph and its unsigned metric input envelopes."""
    h,p,s,roles,plan,pins = fixture(test,fps)
    who, = s['cast']
    target, = plan['measurements']
    test.assertEqual(target['source_entity'],who)
    _,packet = design.design_document(p,h,s,with_inputs=True)
    test.assertEqual(plan['component_jobs'][who]['component_basis']['source_record'],
                     packet['source_authority']['pin'])
    for env in packet.values():
        test.assertEqual(pins[env['pin']['id']],env['pin'])
    source = PC.strict(packet['source_authority']['raw'])
    test.assertEqual(source['authority'],C.single.SINGLE)
    for k in ('normalized','reading'):
        pins[source[k]['id']] = source[k]
    def one(stem):
        i, = roles[stem+'@'+who]
        return i
    doc = _poses(test,h,p,s,roles,plan,pins)
    ident = one('design-adoption')
    def member(stem):
        return pins[one(stem)]
    inert = dict(format=TA.DA.ADOPT,authority='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS',
        actor=target['actor'],canonical_entity=target['canonical_entity'],state=target['state'],
        recipe=member('design-recipe'),sheet=member('character-sheet'),skeleton=member('skeleton'),
        asset_pack=member('asset-pack'),multiview_pack=member('multiview-link'),
        renderer_multiview_verified=False,provider_authorized=False,production_release=False)
    raw = PC.canon(inert)+b'\n'
    pins[ident] = pin(ident,TA.DA.ADOPT_KIND,PC.sha(raw))
    packet['adoptions'] = [dict(pin=pins[ident],raw=raw)]
    return h,doc,packet,pins


class Tests(unittest.TestCase):
    def test_guarded_adoption_and_metric_handoff(self):
        home,p,packet,pins = metric_fixture(self)
        self.assertEqual(PC.rates_of(p),[24,48,60])
        ref = F.ref(home,'adoption-graph.json',p)
        loaded,_,_ = TA.RUN.load(ref['path'],None,expected_project_sha=ref['sha256'])
        self.assertEqual(p,loaded)
        graph = TA.TR._graph(loaded,home)
        fields,_,_,_ = discovery.selection(graph)
        adopt, = fields['adoptions']
        self.assertEqual([adopt],[env['pin']['id'] for env in packet['adoptions']])
        assembly, = [sid for sid,items in graph[1].items() if any(o['kind']==TA.A.AP.JOBS for o in items)]
        self.assertEqual(list(graph[5][assembly]),[adopt])
        self.assertNotIn(adopt,graph[4][assembly])
        self.assertTrue(discovery.applies(p))
        for advance,reason in ((discovery.CA.after_run,'signed private stage roster'),
                               (discovery.after_run,'signed original source')):
            stop = advance(None,p,home,ref['path'],ref['sha256'],[])
            self.assertEqual((stop['status'],stop['next_project']),('HELD',None))
            self.assertIn(reason,stop['holds'][0]['reason'])
            self.assertFalse(stop['executed_next_graph'] or stop['production_ready'] or stop['release_authorized'])
        plan = TM.continuation(p,home,packet,pins)
        self.assertEqual(tuple(q['mode'] for q in plan['requests']),TM.MODES)
        self.assertFalse(any(plan[k] for k in ('actual_source_grant_verified','provider_authorized',
                                             'can_execute','production_release','media_authorized')))
        missing = TM.continuation(p,home,dict(packet,adoptions=[]),pins)
        self.assertEqual((missing['project'],missing['requests']),(None,[]))
        stale = dict(pins)
        stale[adopt] = dict(stale[adopt],version=2)
        with self.assertRaises(ValueError):
            TM.continuation(p,home,packet,stale)
        def encode(env):
            return dict(pin=env['pin'],raw_utf8=env['raw'].decode())
        data = {k:encode(v) for k,v in packet.items() if k!='adoptions'}
        data['adoptions'] = [encode(v) for v in packet['adoptions']]
        request = F.ref(home,'metric-inputs.json',dict(format=TM.SP.REQUEST_FORMAT,current_pins=pins,
                        inputs=data,source_event=PC.strict(packet['source_work']['raw'])['source_event']))
        dest = home/'metric-handoff.json'
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            rc = F.APP.main(['continue-scene','--project',ref['path'],'--project-sha256',ref['sha256'],
                            '--request',request['path'],'--request-sha256',request['sha256'],'--output',str(dest)])
        self.assertEqual(rc,0,err.getvalue())
        result = PC.strict(out.getvalue())
        self.assertFalse(result['media_authorized'] or result['release_authorized'])
        actual,_,_ = TA.RUN.load(dest,None,expected_project_sha=result['project_sha256'])
        self.assertEqual(actual,plan['project'])
        self.assertEqual(actual['stages'][:-len(TM.MODES)],p['stages'])
        self.assertTrue(discovery.D.applies(actual))
        self.assertFalse(list(home.rglob('*.png')))


if __name__=='__main__':
    unittest.main(verbosity=2)
