"""One original scene from prepare to actor declarations, all required export rates.

Only text and unsigned JSON. Reader markers and candidate measurements are
inert test inputs. No worker, media, approval, signer or provider is invoked.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import character_setup as F, design_work_inputs as D, provider_tool_inputs as P
from regress import stage_one_coverage as S, typed_stage_requests as TS
from regress import typed_component_requests as C, typed_return_requests as R
from studio import typed_single_design as SD

PC,TA,TR,TD = C.PC,C.TA,C.TR,C.TD


def projection(test,fps=24):
    """Prepare the same one-scene acting input as the setup audit."""
    maker = P.Tests()
    test.addCleanup(maker.doCleanups)
    home,spec = maker.fixture(F.B,sorted(P.V.ROLES))
    S.add_action(home,spec)
    test.assertIn(fps,(24,48,60))
    spec['factory']['fps'] = [24,48,60]
    spec,_ = D.entry(home,given=spec)
    report,args = F.Tests.prepare(test,home,spec)
    _,base,current = F.APP.prepared(*args)
    test.assertTrue(current['production_blocking'])
    test.assertFalse(report['character_setup']['provider_authorized'])
    scope = F.load(report['outputs']['production-scope.json'])
    result = TS.Tests.compose(test,home,base,scope,128)
    test.assertFalse(result['limit_reached'])
    p,s = result['project'],result['scope']
    test.assertEqual((s['rates'],PC.rates_of(p)),([24,48,60],[24,48,60]))
    test.assertEqual(len(s['cast']),1)
    test.assertTrue(SD.ready(p,s,TR._graph(p,home),home))
    hold, = [r for r in result['remaining'] if r['role']==TR.SOURCE]
    test.assertEqual((hold['status'],hold['blocker']),
                     ('EXACT_DECLARATION_HELD','CURRENT_SETTLED_DESIGN_REQUIRED'))
    test.assertFalse(hold['proposal'] or hold.get('proposals') or hold['execution_authorized']
                     or hold['provider_authorized'] or hold['media_authorized'] or hold['production_release'])
    test.assertTrue(TR.applies(p))
    stopped = TR.after_run(None,p,home,None,s['project_sha256'],[])
    test.assertEqual((stopped['status'],stopped['next_project']),('HELD',None))
    test.assertFalse(stopped['executed_next_graph'] or stopped['production_ready'] or stopped['release_authorized'])
    return home,result


def fixture(test,fps=24):
    """Beyond the live hold, derive static stages with the inert C2 fixtures."""
    returns = R.fixture(test,projection=projection(test,fps))
    p,h,s,jobs,pack,pins,recipes = C.fixture(test,returns=returns)
    # Carry the same source record through the C3 job basis and metric handoff.
    rebuilt,inputs = R.F.design_document(p,h,s,with_inputs=True)
    test.assertEqual(jobs,rebuilt)
    pins[TA.SAS.SOURCE] = inputs['source_authority']['pin']
    return p,h,s,jobs,pack,pins,recipes


class Tests(unittest.TestCase):
    home = C.Tests.home
    prepare = C.Tests.prepare
    prepared = C.Tests.prepared
    next_metadata = C.Tests.next_metadata
    compose = C.Tests.compose

    def test_setup(self):
        p,h,s,jobs,pack,pins,recipes = fixture(self)
        who, = s['cast']
        self.assertEqual(set(recipes),{who})
        self.assertEqual(s['rates'],[24,48,60])
        self.assertTrue(SD.MODES.keys()<=s['bindings'].keys())
        record = F.ref(h,'actor-setup.json',p)
        loaded,_,_ = TA.RUN.load(record['path'],None,expected_project_sha=record['sha256'])
        self.assertEqual(loaded,p)
        replay = TA.continuation(loaded,h,s,jobs,pack,pins)
        self.assertEqual((replay['project'],replay['requests']),(p,[]))
        self.assertTrue(replay['holds'])
        self.assertFalse(any(replay[k] for k in ('can_execute','actual_source_grant_verified',
            'provider_authorized','production_release','media_authorized','release_authorized')))
        target, = replay['measurements']
        self.assertEqual(target['source_entity'],who)
        roles = replay['actor_stages']
        by = TR._graph(p,h)[0]
        def one(stem):
            i, = roles[stem+'@'+who]
            return i
        observation,recipe = one('design-observation'),one('design-recipe')
        self.assertEqual(observation,target['output_id'])
        roles_by_stage = SD._stages(by)
        pair = [roles_by_stage[k] for k in (SD.TS.CONTEXT,SD.OA.KIND)]
        self.assertEqual(by[observation]['needs'],[TD.JOB,TR.PACK,TA.SAS.SOURCE,
                                                  TD.STORY,TA.SI.MODE,*pair])
        self.assertEqual(by[observation]['inputs'],[TD.JOB,TR.PACK,TA.SAS.SOURCE,
                                                   by[TD.JOB]['inputs'][2],TA.SI.MODE,
                                                   *(by[sid]['makes'][0]['id'] for sid in pair)])
        self.assertEqual(by[recipe]['inputs'],[*by[observation]['inputs'],observation])
        views = roles['design-view@'+who]
        self.assertEqual([by[i]['inputs'] for i in views],
                         [[recipe,TR.raw_id(j)] for _,j in sorted(target['jobs'].items())])
        self.assertEqual(by[one('c2-package')]['inputs'],[recipe,*views])
        self.assertIn(one('c2-sheet-signature'),by[one('character-sheet')]['inputs'])
        self.assertEqual(by[one('skeleton')]['inputs'],[one('character-sheet')])
        self.assertNotIn('design-adoption@'+who,roles)
        with self.assertRaises(ValueError):
            TA.checked(None,p,h,s)
        missing = deepcopy(pack)
        missing['items'].pop()
        changed = dict(pins)
        changed[TR.PACK] = dict(pins[TR.PACK],sha256=PC.sha(TA.W.canon(missing)+b'\n'))
        with self.assertRaises(ValueError):
            TA.continuation(p,h,s,jobs,missing,changed)
        self.assertFalse(list(h.rglob('*.png')))


if __name__=='__main__':
    unittest.main(verbosity=2)
