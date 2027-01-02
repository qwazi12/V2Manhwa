"""Unsigned typed planning identities. No source approval, worker or media."""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress.source_fixture_helpers import pin
from studio import native_asset_coverage as N, scene_production_roles as R


def fixture():
    """Inert shape of a single typed runtime lane and its whole-source constructor."""
    row = dict(scene='test-only',plan='local',runtime_plan='runtime',metric_work='work',
               local_metric='returned',global_frames=[0,12],native_range=[0,120],
               source_plan_sha256='b'*64)
    plan = pin(row['plan'],'plan-2')
    source = dict(source=pin('source','story-source'),reading=pin('reading','story-reading'),
                  source_event='unsigned-test-only',clock=dict(plan_fps=24,native_hz=240,plan_frames=12))
    current = dict(**source,scene=row['scene'],runtime=pin(row['runtime_plan'],R.RT.PLAN),
                   metric_work=pin(row['metric_work'],R.MW.KIND),metric_return=pin(row['local_metric'],R.G.LM.RETURN),
                   plan_sha256=row['source_plan_sha256'],plan_raw_sha256=plan['sha256'],
                   global_frames=row['global_frames'],global_native_range=row['native_range'],
                   projected_source=dict(sha256='d'*64),projected_reading=dict(source_sha256='d'*64))
    lane = dict(**current,plan_id=plan['id'],plan=plan,roles=dict(plan=plan))
    constructor = dict(constructor='test-mix',source=source,scenes=[dict(scene=row['scene'],plan=plan)])
    scope = dict(scope='whole-source-construction',format=R.RULES,origin='typed-original',
                 canonical_scenes=[row['scene']],lanes=[lane],source_event=source['source_event'],
                 source_work=current['metric_work'],clock=source['clock'],roles={},
                 constructor=constructor['constructor'],global_constructor=constructor)
    return deepcopy(scope),row,plan,current


class Tests(unittest.TestCase):
    def test_exact_design_on_prelocal_input_only(self):
        _,row,_,_ = fixture()
        pre = dict(scope='pre-local-construction',origin='typed-original',format=R.RULES,
                   file_ids=['design'],roles={})
        self.assertEqual(N._typed_plan_role(pre,'design','compile-plan','design',row),'design')
        for bad,i in ((pre,row['plan']),(dict(pre,file_ids=[]),'design'),
                      (dict(pre,origin='canonical-chapter-panels'),'design'),
                      (dict(pre,roles=dict(plan='design')),'design')):
            with self.assertRaises(ValueError):
                N._typed_plan_role(bad,i,'compile-plan','design',row)
        with self.assertRaises(ValueError):
            N._typed_plan_role(pre,'design','compile-plan','design',dict(row,plan='design'))
        with self.assertRaisesRegex(ValueError,'current original source permission'):
            N._typed_plan_evidence(SimpleNamespace(source_ok=lambda:False),{}, {},{},pre,
                                   'design','compile-plan',None)

    def test_projected_lane_never_becomes_a_global_plan(self):
        scope,row,plan,current = fixture()
        event = scope['source_event']
        for mode in ('whole-source-construction','whole-source'):
            wrapper = dict(scope,scope=mode)
            self.assertEqual(N._typed_plan_role(wrapper,plan['id'],R.OP.MODE,'design',row),'projection')
            self.assertEqual(N._projected_story(wrapper,row,plan,current,event),
                             (current['projected_source'],current['projected_reading']))
            self.assertEqual(wrapper['roles'],{})
        for bad,i in ((scope,'design'),(dict(scope,roles=dict(plan='local')),'local'),
                      (dict(scope,lanes=scope['lanes']*2),'local'),
                      (dict(scope,scope='pre-local-construction'),'local')):
            with self.assertRaises(ValueError):
                N._typed_plan_role(bad,i,R.OP.MODE,'design',row)
        for fault in ('stale-plan','runtime','event','metric','clock','reading','constructor','substituted-plan'):
            with self.subTest(fault=fault):
                changed = deepcopy(scope)
                lane = changed['lanes'][0]
                if fault=='stale-plan':
                    lane['plan']['version'] += 1
                elif fault=='runtime':
                    lane['runtime']['id'] = 'foreign'
                elif fault=='event':
                    changed['source_event'] = 'old'
                elif fault=='metric':
                    changed['source_work']['fp'] = 'e'*64
                elif fault=='clock':
                    lane['global_native_range'][-1] += 1
                elif fault=='reading':
                    lane['projected_reading']['source_sha256'] = 'c'*64
                elif fault=='constructor':
                    changed['global_constructor']['scenes'] = []
                else:
                    changed['global_constructor']['scenes'][0]['plan'] = pin('design','plan-2')
                with self.assertRaises(ValueError):
                    N._projected_story(changed,row,plan,current,event)


if __name__=='__main__':
    unittest.main(verbosity=2)
