"""Exact previous source stance candidate and bounded original ready pose."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from motion import aperture_ready_arm as R
from regress.aperture_stance import fixture,author
from regress.native_aperture import pin
from regress.f6_motion import numeric_skeleton
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.f=fixture(1);cls.a=author(1,cls.f)
        # Exact previously feasible option, already part of original bounded
        # source lattice. Re-run actual coupled path and preserve its HOLD.
        cls.a.update(positions_xz_m=[[.22,.38]],facings_deg=[45.],allowed_handle_faces=[6])
        cls.paths={'rig':numeric_skeleton(Path(cls.tmp.name),'small')};cls.prior=R.S.run(*cls.f,cls.a,cls.paths);cls.pp=pin('prior',R.S.KIND,cls.prior)
        cls.rd=dict(format=R.AUTHOR,authority='AUTHOR_BOUNDED_INITIAL_READY_ARM_CANDIDATE',prior_stance=cls.pp,actor=cls.a['actor'],target=cls.a['target'],side='L',near_event=cls.a['near_event'],near_source=cls.a['near_source'],source_ref='original bounded numerical ready pose during source initial wait',joint_offsets_deg=[{'Lshoulder':{'abd':x}} for x in (1.,2.,3.,4.,6.,8.,10.)],max_abs_offset_deg=10.)
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_source_ready_arm_bounds(self):
        src,r,p,l,q,state,sp,hd=self.f
        self.assertEqual(self.prior['status'],'HOLD_ACTUAL_COUPLED_PATH')
        R.author_scope(src,r,p,self.prior,self.pp,self.a,hd['handles'][0],self.rd)
        for k in ('hand','source','joint','angle','prior'):
            d=copy.deepcopy(self.rd)
            if k=='hand':d['side']='R'
            elif k=='source':d['near_event']='fake'
            elif k=='joint':d['joint_offsets_deg'][0]={'Rhip':{'flex':1.}}
            elif k=='angle':d['joint_offsets_deg'][0]={'Lshoulder':{'abd':200.}}
            else:d['prior_stance']['version']=2
            with self.subTest(k=k),self.assertRaises((ValueError,R.PC.Hold)):R.author_scope(src,r,p,self.prior,self.pp,self.a,hd['handles'][0],d)
    def test_code_only_guard(self):
        self.assertFalse(R.stage_metadata(None,None,None,[],[],None,None)['production_release'])
        with self.assertRaises(ValueError):R.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
    def test_actual_ready_arm_and_coupled_rerun(self):
        d=R.run(*self.f,self.a,self.prior,self.pp,self.rd,self.paths)
        print('READY',d['status'],d['trials'],'COUPLED',None if d['coupled_attempt'] is None else d['coupled_attempt']['faults'],flush=True)
        self.assertFalse(d['production_release']);self.assertFalse(d['physical_force_approved'])
        self.assertEqual(d['prior_failure'],self.prior['coupled_attempt']['faults'])
        if d['chosen_offset']:
            self.assertEqual(d['chosen_offset'],{'Lshoulder':{'abd':1.0}});self.assertTrue(d['ready_arm_rows_sha256'])
            self.assertEqual(d['status'],'HOLD_ACTUAL_COUPLED_PATH')
            self.assertEqual(d['coupled_attempt']['faults'][0]['i'],163)
            self.assertIn('hard joint limits',d['coupled_attempt']['faults'][0]['why'])
            self.assertFalse(d['coupled_attempt']['event_tracks'])
        else:self.assertEqual(d['status'],'HOLD_NO_SAFE_READY_ARM_CANDIDATE')
if __name__=='__main__':unittest.main(verbosity=2)
