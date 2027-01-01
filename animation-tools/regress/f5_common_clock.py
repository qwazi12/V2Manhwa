"""Actual data-only planner->native stage->motion/camera shared-clock tests."""
import copy,json,sys,tempfile,subprocess,unittest
from pathlib import Path
from fractions import Fraction
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R)]
from f6_motion import fixture,numeric_skeleton,S,C,ST,MotionClock,planner,story
import schema as X
RATES=(24,48,60)
class Tests(unittest.TestCase):
    def test_two_native_planner_fixtures(self):
        with tempfile.TemporaryDirectory() as tmp:
            for k,text,seconds,odd in ((0,'A guard walks along a stone corridor.',Fraction(25,4),'cut'),
                                      (1,'A clerk waits by a wooden counter.',None,'terminal')):
                _,layout,_=fixture(k,text);source=story.text_source(text)
                old=planner.make(source,seconds=seconds);p=planner.make(source,seconds=seconds,delivery_rates=RATES)
                with self.subTest(k=k):
                    st_old=ST.from_plan(old,layout)
                    if odd=='terminal':
                        self.assertEqual(old['timing']['frames']%2,1)
                        with self.assertRaises(ValueError):ST.clock(st_old)
                        self.assertEqual(p['timing']['frames'],old['timing']['frames']+1)
                        self.assertIn('extension 1 frame',p['seconds_prov']['why'])
                    else:
                        self.assertEqual(old['shots'][0]['f'][1]%2,1)
                        self.assertTrue(any('shot' in e for e in ST.problems(st_old)))
                        self.assertEqual(old['timing']['frames'],p['timing']['frames'])
                    self.assertEqual(old['reader'],p['reader']);self.assertEqual(old['actions'],p['actions'])
                    self.assertFalse([f for f in X.check(p) if f['verdict']=='FAIL'])
                    self.assertEqual(p,planner.make(source,seconds=seconds,delivery_rates=RATES))
                    key='tall' if k==0 else 'small';path=numeric_skeleton(Path(tmp),key)
                    st=ST.from_plan(p,layout);self.assertFalse(ST.problems(st));self.assertFalse(st['unresolved'])
                    m,cam,ref=S.solve_bundle(st,{key:path},width=160,height=120)
                    self.assertIsNotNone(m,ref);self.assertIsNotNone(cam,ref);clock=MotionClock.from_motion(m)
                    all_rows=[r['i'] for shot in st['shots'] for r in cam['samples'][shot['id']]]
                    self.assertEqual(all_rows,list(range(clock.terminal_i)))
                    for rate in RATES:
                        ticks=list(clock.full_export(rate));self.assertEqual(len(ticks),int(clock.duration*rate))
                        self.assertEqual(len(set(ticks)),len(ticks));self.assertTrue(all(i in all_rows for i in ticks))
                        self.assertTrue(all(x%clock.export_step(rate)==0 for sh in st['shots'] for x in sh['i']))
    def test_exact_requested_duration_not_rounded(self):
        s=story.text_source('A guard walks along a stone corridor.')
        for sec in (Fraction(149,24),Fraction(151,24),Fraction(25,4)+Fraction(1,10**20)):
            with self.assertRaisesRegex(planner.PlanError,'common terminal'):planner.make(s,seconds=sec,delivery_rates=RATES)
        # 24/48 only supports odd authoring frame boundaries.
        p=planner.make(s,seconds=Fraction(151,24),delivery_rates=(24,48))
        self.assertEqual(p['timing']['frames'],151)
        for invalid in ((60,),(),(24,24),(24,30),(24,True)):
            with self.assertRaises(planner.PlanError):planner.make(s,delivery_rates=invalid)
    def test_cli_no_silent_float_rounding_or_old_default_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp);(t/'text').write_text('A clerk waits by a wooden counter.')
            cmd=[sys.executable,str(R/'plan/planner.py')]
            def call(extra,sec,name):
                return subprocess.run(cmd+extra+['text',str(t/'text'),sec,str(t/name)],capture_output=True,text=True)
            self.assertIn(call([], 'natural','old.json').returncode,(0,3))
            self.assertIn(call(['--delivery-rates','24,48,60'],'natural','new.json').returncode,(0,3))
            self.assertEqual(json.loads((t/'old.json').read_bytes())['timing']['frames'],41)
            self.assertEqual(json.loads((t/'new.json').read_bytes())['timing']['frames'],42)
            self.assertEqual(call(['--delivery-rates','24,48,60'],'6.2500000000000000001','bad.json').returncode,1)
            self.assertFalse((t/'bad.json').exists())
if __name__=='__main__':unittest.main(verbosity=2)
