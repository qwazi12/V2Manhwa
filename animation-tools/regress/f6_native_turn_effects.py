"""Exact source-clock native loaded turn, separately versioned diagnostic."""
import copy,tempfile,unittest
from pathlib import Path
from regress import f6_native_loaded_turn as T
from motion import native_loaded_turn as N, native_turn_source_lifecycle as LC
from world import rigid_angular as A

def fixture(k,root):
    old,rig,p,l,w=T.source(k,root)
    c=old['native_loaded_turn']['contract']
    l=copy.deepcopy(l);l['requests'][w['release']].pop('motion_phases')
    i=copy.deepcopy(c['intent']);i['layout_sha256']=A.digest(l)
    s=N.stage(p,l,{old['people'][0]['skeleton']:rig},c['geometry'],c['calibration'],i,c['first_feet'],c['body_calibration'],source_aligned=True)
    return s,rig,p,l,w

class Tests(unittest.TestCase):
    def test_actual_native_source_effects_two_unrelated_cases(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,3):
                h=Path(d)/str(k);h.mkdir()
                s,rig,p,l,w=fixture(k,h)
                self.assertFalse(T.F.ST.problems(s),T.F.ST.problems(s))
                M,why=T.F.S.solve(s,{s['people'][0]['skeleton']:rig})
                print('native turn effects',k,why if M is None else M['solver']['source_effect_alignment']['event_effects'],flush=True)
                self.assertIsNotNone(M,why)
                self.assertEqual(M['solver']['independent_native_checks']['failed'],0)
                self.assertEqual(LC.compare(p,l,w,M)['status'],'MATCH')
                self.assertEqual(M['solver']['source_effect_alignment'],LC.compare(p,l,w,M))
                clock=T.F.MotionClock.from_motion(M)
                for fps in (24,48,60):self.assertEqual(len(clock.full_export(fps)),int(p['seconds']*fps))
                altered=copy.deepcopy(M);next(e for e in altered['things'][w['target']]['events'] if e['kind']=='grasp_released')['i']+=1
                # Exact event tamper never invalidates original source.
                self.assertEqual(LC.compare(p,l,w,altered)['status'],'MISMATCH')
    def test_registered_typed_v2_author(self):
        from regress import f6_native_turn_runner as R
        with tempfile.TemporaryDirectory() as d:
            h=Path(d).resolve();pf,out,P=R.project(h,full=False,source_aligned=True)
            _,rep,m=R.run(pf,out)
            author=R.row(rep,'author')
            self.assertEqual(author['gates']['turn-author']['turn-author'],'PASS',author)
            a=R.artifact(out,m,'turn-author')
            self.assertEqual(a['contract']['format'],N.FORMAT2)
            self.assertFalse(a['production_eligible'])
            self.assertTrue(rep['release']['blocked'])
    def test_old_layout_release_phase_mismatch_refused_without_retiming(self):
        with tempfile.TemporaryDirectory() as d:
            s,rig,p,l,w=T.source(0,Path(d))
            c=s['native_loaded_turn']['contract'];self.assertEqual(c['format'],N.FORMAT)
            with self.assertRaises(ValueError):
                N.stage(p,l,{s['people'][0]['skeleton']:rig},c['geometry'],c['calibration'],c['intent'],c['first_feet'],c['body_calibration'],source_aligned=True)

if __name__=='__main__':unittest.main()
