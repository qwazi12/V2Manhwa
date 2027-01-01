"""Actual runner declarations from reusable artifact roles. No media."""
import sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from studio import department_graph as D,production_contract as PC,policy as P
import run as R
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.home=Path(self.t.name).resolve()
        self.project=dict(name='generic fixture',fps=[24,48,60],stages=[dict(id='inputs',department='planning',kind='data',files=[str(self.home/'source.json'),str(self.home/'guard.json')])])
        self.req=dict(id='work',mode='design-jobs',needs=['inputs'],inputs=['src:source.json'],params={'output_id':'work-orders'})
    def test_real_exact_selected_and_guard_stage(self):
        r=D.extend(self.project,[self.req],self.home);s=r['project']['stages'][-1]
        self.assertEqual(R.coordinator_mode(s),'design-jobs')
        self.assertEqual(s['inputs'],['src:source.json']);self.assertEqual(s['guard_inputs'],['src:guard.json'])
        self.assertFalse(r['media_authorized']);self.assertFalse(r['release_authorized'])
        self.assertEqual(len(self.project['stages']),1)
    def test_closed_foreign_and_arbitrary_output_refusals(self):
        for patch in ({'inputs':['foreign']},{'needs':['future']},{'params':{'output_id':'good','path':'private.png'}},{'mode':'other'}, {'params':{'output_id':'../outside'}}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):D.extend(self.project,[dict(self.req,**patch)],self.home)
    def test_sound_and_film_exact_declarations(self):
        from finish import sound_coordinator as S
        s=dict(self.req,mode='sound-stems',params={'output_ids':{p:'stem-'+str(i) for i,p in enumerate(S.STEMS)}})
        d=D.extend(self.project,[s],self.home)['project']['stages'][-1]
        self.assertEqual(R.coordinator_mode(d),'sound-stems');self.assertTrue(R.media_stage(d))
        f=dict(self.req,mode='master',params={'output_id':'film-48','fps':48})
        d=D.extend(self.project,[f],self.home)['project']['stages'][-1]
        self.assertEqual(R.coordinator_mode(d),'master')
        with self.assertRaises(ValueError):D.extend(dict(self.project,fps=24),[f],self.home)
if __name__=='__main__':unittest.main()
