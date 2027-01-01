"""Actual per-scene OBL pack and reconciliation, inert signed-authority boundary.
All source/plan/metric metadata numeric and registered; no actual live approvals.
"""
import sys,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import obligations as OB,scene_production_roles as SRS,policy as PL,native_asset_coverage as NAC
from motion import scene_ordinary_geometry as G
from regress.scene_production_roles import fixture_graph
import registry as REG

class Tests(unittest.TestCase):
    def test_actual_two_scene_local_pack_and_global_scope(self):
        reg=REG.Registry();original=SRS.select
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                h=Path(t)/str(k);h.mkdir();m,project,w=fixture_graph(h,k)
                # Current exact role witness in the test only. Independent
                # raw gate records below remain actual failures, not approved.
                for n in (0,1):
                    i=f'plan-{1-n}';a=m.d['artifacts'][i]
                    bound=dict(rule='PLN-01',entity='plan',verdict='FAIL',observed=f'exact other-scene failure {i}',evidence=dict(kind='measured',artifact=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),unit='field',units=['plan'])
                    loose=dict(rule='PLN-02',entity='unbound-source',verdict='FAIL',observed=f'unbound legacy fault {i}')
                    m.record(i,'plan','FAIL',[bound,loose],PL.POLICY['gates']['plan-2']['plan'],tool='fixture-only')
                    m.d['source']={'event':w['source_event']}
                    with patch.object(m,'source_ok',return_value=True):
                        p=OB.pack_from_run(m,project,ROOT,direct_inputs=[f'plan-{n}',f'metric-{n}'],direct_guards=[],construction=G.LAYOUT,stage_id=f'construct-layout-{n}',role_witness=lambda i,g:True)
                        self.assertEqual(p['artifacts']['plan'],f'plan-{n}');self.assertEqual(p['story'][0],p['plan']['source']);self.assertNotIn(f'plan-{1-n}',p['files'])
                        self.assertFalse(any(x['code']=='MORE THAN ONE' and x['about']=='plan' for x in p['found']))
                        def witnessed(m,project,files,**kw):
                            # Test-only exact scope replay with disposable
                            # current role witness; actual source owner and
                            # other policy/machine witnesses unavailable.
                            kw['witness']=lambda i,g:True
                            return original(m,project,files,**kw)
                        with patch.object(SRS,'select',side_effect=witnessed):
                            probs,result=OB.run_problems(m,project,ROOT,PL.POLICY,inputs=[f'plan-{n}',f'metric-{n}'],registry=reg,witness=lambda *x:None,construction=G.LAYOUT,direct_inputs=[f'plan-{n}',f'metric-{n}'],direct_guards=[],stage_id=f'construct-layout-{n}')
                            self.assertIsNotNone(result,probs);self.assertEqual(result['native_role_selection']['roles']['plan'],f'plan-{n}');self.assertFalse(result['native_scene_global_composition_verified'])
                            audit=result['native_scene_out_of_lane_findings'];self.assertTrue(any(f.get('evidence',{}).get('artifact')==i and f['verdict']=='FAIL' for f in audit));self.assertFalse(any('unbound legacy fault' in str(f) for f in audit));self.assertTrue(any('unbound legacy fault' in str(f) for f in result['native_scene_unbound_findings']))
                            # No actual private source grant or enrolled
                            # current machine/reviewer receipts in fixture.
                            # Real policy / legacy holds remain. No false PASS.
                            self.assertTrue(probs);self.assertNotEqual(result['verdict'],'PASS')
                            global_probs,global_result=OB.run_problems(m,project,ROOT,PL.POLICY,registry=reg,witness=lambda *x:None)
                            self.assertIsNotNone(global_result,global_probs);self.assertNotIn('plan',global_result['native_role_selection']['roles']);self.assertEqual(global_result['native_scene_out_of_lane_findings'],[]);self.assertFalse(global_result['native_scene_global_composition_verified']);self.assertTrue(any('WHOLE SOURCE HOLD' in p['code'] for p in global_probs))
    def test_no_global_first_rate_and_unverified_metadata_retained(self):
        with tempfile.TemporaryDirectory() as t:
            h=Path(t);m,project,w=fixture_graph(h,1,delivery=True)
            with patch.object(m,'source_ok',return_value=True):
                p=OB.pack_from_run(m,project,ROOT,direct_inputs=['plan-1','metric-1'],direct_guards=[],construction=G.LAYOUT,role_witness=lambda i,g:True)
                # The inert NOI fixture is deliberately not full native
                # coverage data; exact shape causes a hold, not fake film.
                self.assertEqual(p['native_role_selection']['projection_rate'],60)
                self.assertFalse('film' in p['artifacts'])
                self.assertTrue(any(x['id']=='metric-1' for x in p['assets']))
                # Source-local table deliberately excludes actual art/body/
                # motion, stage & picture/exposure. No broad asset exemption.
                for kind in ('motion','stage','metric-layout','skeleton','asset-pack','articulation','picture-plan','xsheet','approved-scene-ordinary-actor-binding'):self.assertNotIn(kind,NAC.LOCAL_OWNERS)
if __name__=='__main__':unittest.main(verbosity=2)
