"""Actual two independent source elevations and strict finite pressure check."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from regress.f6_elevated_step import fixture
from regress.f6_native_loaded_turn import body_model
from motion import elevated_step_force as F,stage as ST,solve as SOL
from character import skeleton as SK
class Tests(unittest.TestCase):
    def test_actual_two_source_elevation_force_models(self):
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                h=Path(td).resolve()/str(k);h.mkdir();P,L,rig,a=fixture(h,k);S=ST.from_plan(P,L);M,why=SOL.solve(S,{S['people'][0]['skeleton']:rig});self.assertIsNotNone(M,why)
                order=F.recipe(P,S,M);who=a['actor'];sk=SK.load(rig);q=order['actors'][who]
                cal=dict(format=F.CAL,source_kind='SYNTHETIC_NUMERIC',recipe_sha256=F.sha(order),actor=who,rig_sha256=q['rig_sha256'],body_parcels=body_model(sk,who,rig),contacts={key:dict(material=r['material'],pressure_Pa=250000.,normal_capacity_N=sk.data['mass_kg']*20.,friction=.65,contact_m=dict(max_gap_m=.006,max_compression_m=.001)) for key,r in q['patches'].items()})
                report=F.numeric(P,S,M,order,{who:cal},h);step=report['steps'][a['id']];x,y=step['native_i'];self.assertEqual([v['i'] for v in step['rows']],list(range(x,y+1)));self.assertFalse(report['measurements_verified']);self.assertFalse(report['production_eligible']);self.assertEqual(report['original_F3_failures'],0);self.assertEqual(step['source_effect_i'],P['timing']['actions'][a['id']]['effect']*10);self.assertTrue(all(v>0 for v in step['principal_inertia_min_kg_m2']))
                self.assertFalse(report['model_feasible']);self.assertGreater(len(report['failures']),0);self.assertTrue(all(not v['model_feasible'] for v in step['rows'] if v['i'] in {f['i'] for f in report['failures']}))
                print('actual elevated step full force',k,len(step['rows']),'infeasible',len(report['failures']),report['failures'][:1],flush=True)
                key=next(iter(cal['contacts']))
                for field,value in [('recipe_sha256','0'*64),('rig_sha256','0'*64),('source_kind','INDEPENDENT_MEASURED')]:
                    with self.assertRaises(ValueError):F.validate(dict(cal,**{field:value}),order,sk)
                for field,value in [('material',{}),('friction',2.),('contact_m',dict(max_gap_m=.02,max_compression_m=.001))]:
                    wrong=copy.deepcopy(cal);wrong['contacts'][key][field]=value
                    with self.assertRaises(ValueError):F.validate(wrong,order,sk)
                wrong=copy.deepcopy(cal);wrong['contacts'].pop(key)
                with self.assertRaises(ValueError):F.validate(wrong,order,sk)
                wrong=copy.deepcopy(M);wrong['surfaces'][0]['local'][0][1]+=.01
                with self.assertRaises(ValueError):F.recipe(P,S,wrong)
    def test_actual_pressure_cells_fail_and_good_analytic_control(self):
        import numpy as np
        patch=dict(group='floor|Lsole',vertices=np.array([[-.1,0,-.1],[-.1,0,.1],[.1,0,.1],[.1,0,-.1]]),normal=[0,1,0],capacity_N=1000.,min_N=50.,pressure_Pa=20000.,mu=.6)
        self.assertIsNotNone(F.SF.wrench([patch],[0,400,0],[0,0,0],[0,.8,0]))
        self.assertIsNone(F.SF.wrench([dict(patch,pressure_Pa=100.)],[0,400,0],[0,0,0],[0,.8,0]))
        self.assertIsNone(F.SF.wrench([patch],[0,400,0],[500,0,0],[0,.8,0]))
if __name__=='__main__':unittest.main(verbosity=2)
