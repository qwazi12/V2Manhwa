"""Two exact source model controls, no media or real calibration."""
import copy,os,sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
import grounded_jump_force as fixture
from motion import grounded_jump_force_diagnostics as GD,grounded_jump_force as GJF,layout_approved as AAG
import gateset as GS,policy as PL,run as RUN
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.Tests.setUpClass();cls.addClassCleanup(fixture.Tests.doClassCleanups)
    def test_two_model_failed_scopes_exactly_localized(self):
        for m,project,put,sign,L,P,S,order,cal,raw,proof,out,status,rig in fixture.Tests.controls:
            selected=['model-proof','motion','work','force-review'];o=GD.declaration('diagnosis')
            st=dict(id='diagnosis-stage',run=['{py}',GD.WORKER,GD.KIND],inputs=selected,guard_inputs=[],makes=[o],diagnostic=True)
            project['stages'].append(st);self.assertEqual(RUN.coordinator_mode(st),GD.KIND)
            folder=m.root/'.staging'/('fixture-'+str(os.getpid()))/'diagnosis-1';folder.mkdir(parents=True)
            with patch.object(AAG.PC,'approved'),patch.object(AAG,'rig_guard'),patch.object(AAG,'layout',return_value=L):
                GD.stage_metadata(m,R,project,selected,[],folder,o,code_only=False)
                v=put('diagnosis',GD.KIND,(folder/o['path']).read_bytes(),selected,draft=True)
                status=GS.run_gates(m,'diagnosis',PL.POLICY,v)
                self.assertEqual(status['force-diagnosis'],'NEEDS REVIEW',status)
                d=AAG.CEL.read(v.file)['diagnosis'];rows=m.verdict('diagnosis','force-diagnosis',GD.RULES)['evidence'];self.assertEqual(rows[0]['verdict'],'PASS');self.assertTrue(rows[1]['missing_units'])
                q=next(iter(d['jumps'].values()));old=next(iter(out['report']['jumps'].values()))
                self.assertEqual(q['localized_ticks'],q['original_failed_ticks']);self.assertGreater(q['localized_ticks'],0);self.assertFalse(d['model_repaired']);self.assertFalse(d['physical_force_approved'])
                print('actual force causes',q['category_counts'],'intervals',q['intervals'],'COM peak',q['calibrated_vs_nominal_COM_peak_m'],'accel peak',q['calibrated_vs_nominal_accel_peak_mps2'],flush=True)
                print('first correction target',q['rows'][0],flush=True)
    def test_bad_source_model_failure_roster_refused(self):
        m,project,put,sign,L,P,S,order,cal,raw,proof,out,status,rig=fixture.Tests.controls[0]
        M=AAG.CEL.read(m.file('motion'));bad=copy.deepcopy(out['report']);bad['failures'].pop()
        with self.assertRaises(Exception):GD.localize(S,M,order,{cal['action']:cal},m.root,bad)
class PureControls(unittest.TestCase):
    def test_analytic_force_moment_pressure_localizations(self):
        ps=[]
        for side,x in (('L',.15),('R',-.15)):
            v=[[x-.1,0.,-.1],[x-.1,0.,.1],[x+.1,0.,.1],[x+.1,0.,-.1]]
            ps.append(dict(group=side,vertices=v,normal=[0.,1.,0.],capacity_N=600.,pressure_Pa=100000.,mu=.65))
        def check(F,T,p=ps):
            return GD.ground_failure(p,F,T,[0.,1.,0.],mass=70.,force_uncertainty_N=.001,angular_uncertainty_Nm=.001)
        self.assertEqual(check([0.,700.,0.],[0.,0.,0.])['status'],'FEASIBLE')
        for F,T,field,val,cat in [([0.,-50.,0.],[0.,0.,0.],None,None,'NEGATIVE_NORMAL_REQUIRED'),([0.,700.,0.],[0.,0.,0.],'pressure_Pa',1.,'PRESSURE_CAP'),([0.,700.,0.],[0.,0.,0.],'capacity_N',100.,'NORMAL_CAP'),([1000.,700.,0.],[0.,0.,0.],None,None,'FRICTION_CONE'),([0.,700.,0.],[10000.,0.,0.],None,None,'MOMENT_COMPONENT_OUTSIDE')]:
            p=copy.deepcopy(ps)
            if field:
                for x in p:x[field]=val
            d=check(F,T,p);self.assertIn(cat,d['categories']);self.assertFalse(d['serialization_box_possible_overlap'])
            self.assertTrue(d['nearest_force_constraint'] or d['nearest_moment_constraint'])
        self.assertEqual(GD.air_failure([0.,-9.81,0.],[0.,0.,0.],.01,mass=70.,force_uncertainty_N=.001)['status'],'FEASIBLE')
if __name__=='__main__':unittest.main(verbosity=2)
