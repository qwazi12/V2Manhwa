"""Actual source-bound motion controls; no media or production signers.

Existing visual C2/C3 standing mocked only as in approved_native fixture;
disposable actual source/geometry owner and reviewer signatures. Actual
moving torso native numerical solve and strict independent F3, not real
authority, human breathing measurements, or approved animation output.
"""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
import approved_native as F
from motion import moving_respiration as MR,approved_native as N,layout_approved as A
from studio import native_gates as NG
from gates import motion_camera
class Test(unittest.TestCase):
    def fixture(self,k):
        cases=[dict(text='A courier walks along a stone path.',actors={'courier':('tall',0,0,0)},props={},route=('path',0,.4)),dict(text='A clerk walks along a wooden hallway.',actors={'clerk':('small',0,0,0)},props={},route=('hallway',0,.3))]
        configs=[dict(amplitude_deg=1.2,period_s=2.,phase_rad=.1,chest_excursion_m=[.001,.02]),dict(amplitude_deg=1.4,period_s=2.4,phase_rad=.7,chest_excursion_m=[.001,.02])]
        f=F.Tests();self.addCleanup(f.doCleanups);return f.fixture(cases[k],respiration=configs[k])
    def test_two_actual_calibrated_walks(self):
        for k in (0,1):
            with patch.object(A.PC,'approved'),patch.object(A,'rig_guard'),patch.object(A,'current_actor_bindings',return_value=[]):
                m,p,put,stage,rigs,sheets,arts=self.fixture(k)
                s=stage(N,N.STAGE,'stage',['plan','layout'],[]);self.assertEqual(NG.stage(s)[0]['verdict'],'PASS',NG.stage(s))
                q=stage(N,N.MOTION,'motion',['plan','layout','stage',*rigs,*sheets,*arts,'segment-model'],[])
                S=A.CEL.read(s.file);M=A.CEL.read(q.file);a=S['people'][0]['id'];raw=m.file(rigs[0]).read_bytes()
                self.assertFalse(M['unknown']);self.assertEqual(M['declared'],S['declared'])
                proof=MR.measure(S,M,{a:raw});self.assertEqual(proof,M['solver']['moving_respiration_witness']);self.assertIn(a,proof['actors'])
                self.assertGreater(proof['actors'][a]['actual_chest_excursion_m'],.001);self.assertEqual(M['solver']['independent_native_checks']['failed'],0);self.assertTrue(M['solver']['diagnostic_only'])
                self.assertEqual(N.motion_bound(q)['verdict'],'PASS')
                f=N.moving_respiration_bound(q);self.assertEqual(len(f),1);self.assertEqual(f[0]['verdict'],'PASS',f)
                self.assertEqual(f[0]['moving_respiration_geometry'],proof['actors'][a]);print('actual numeric fixture',a,proof['actors'][a])
                c=stage(N,N.CAMERA,'camera',['plan','stage','motion',*rigs],arts);f=motion_camera.gate(c);self.assertFalse(any(z['verdict']=='FAIL' for z in f),f)
                self.assertEqual(A.CEL.read(c.file)['samples_n'],M['samples_n'])
    def test_exact_scope_forgery_and_frozen_native(self):
        with patch.object(A.PC,'approved'),patch.object(A,'rig_guard'),patch.object(A,'current_actor_bindings',return_value=[]):
            m,p,put,stage,rigs,sheets,arts=self.fixture(0)
            s=stage(N,N.STAGE,'stage',['plan','layout'],[]);S=A.CEL.read(s.file);a=S['people'][0]['id'];raw=m.file(rigs[0]).read_bytes()
            for field,value in [('phase_rad',99),('rig_sha256','0'*64),('source',{}),('torso_length_m',.4)]:
                t=copy.deepcopy(S);t['requests'][0]['params'][MR.PARAM][field]=value
                with self.assertRaises(ValueError):MR.rig(MR.model(t,a),raw)
            q=stage(N,N.MOTION,'motion',['plan','layout','stage',*rigs,*sheets,*arts,'segment-model'],[]);M=A.CEL.read(q.file)
            bad=copy.deepcopy(M);bad['samples'][2]['actors'][a]['local']['spine1']=[1,0,0,0]
            with self.assertRaisesRegex(ValueError,'torso joint'):MR.measure(S,bad,{a:raw})
            t=copy.deepcopy(S);t['requests'][0]['params'][MR.PARAM]['phase_rad']+=.25
            with self.assertRaisesRegex(ValueError,'torso joint'):MR.measure(t,M,{a:raw})
if __name__=='__main__':unittest.main(verbosity=2)
