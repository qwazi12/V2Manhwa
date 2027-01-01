"""Same production-independent native numerical engine, new source and cast.
No image/media calls and no inference about actual source geometry or quality.
Unknown language must fail closed; original reader service can supply a reviewed
semantic reading, but offline grammar cannot be forced to pretend it understood.
"""
import tempfile,sys,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from f5_generality import contract
from f6_motion import numeric_skeleton,S,ST,MotionClock
from plan import planner,story,schema
from motion import layout as L
from studio import production_contract as PC

class Tests(unittest.TestCase):
    def test_fresh_story_roster_and_arbitrary_source_geometry(self):
        cases=[
          ('A tailor walks along a stone path.',dict(actors={'tailor':('tall',.4,0,0)},props={},route=('path',.4,.4))),
          ('In a museum, a curator waits. The curator looks at a statue.',dict(actors={'curator':('small',.8,.5,0)},props={'statue':(.8,3,[.4,1.6,.4])})),
          ('In a library, a curator waits. A writer waits. A janitor waits. The curator looks at the writer. The janitor looks at the curator.',dict(actors={'curator':('small',-.65,0,0),'writer':('tall',0,1,180),'janitor':('small',.65,0,-90)},props={}))]
        with tempfile.TemporaryDirectory() as td:
            paths={k:numeric_skeleton(Path(td),k) for k in ('tall','small')}
            for text,case in cases:
                with self.subTest(text=text):
                    p=planner.make(story.text_source(text),delivery_rates=(24,48,60));self.assertFalse(p['unresolved'],p['unresolved'])
                    raw,c,rigs=contract(p,case,paths);layout=L.generate(raw,c,rigs)['layout'];stage=ST.from_plan(p,layout);self.assertFalse(ST.problems(stage))
                    m,cam,why=S.solve_bundle(stage,paths,width=160,height=120);self.assertIsNotNone(m,why)
                    roster=set(case['actors']);self.assertEqual(set(m['skeletons']),roster);self.assertTrue(all(set(x['actors'])==roster for x in m['samples']))
                    clock=MotionClock.from_motion(m);self.assertEqual(sum(len(v) for v in cam['samples'].values()),clock.terminal_i)
                    for rate in (24,48,60):self.assertEqual(len(list(clock.full_export(rate))),int(clock.duration*rate))
                    self.assertTrue(m['solver']['diagnostic_only']);self.assertTrue(cam['diagnostic_only'])
                    self.assertEqual({x['id'] for x in stage['requests']},{a['id'] for a in p['actions'] if not ST.visual_only(p,a)})
    def test_unknown_language_is_not_rewritten_as_fixture(self):
        p=planner.make(story.text_source('In a courtyard, Nia waits. Oren waits. Sol waits. Nia looks at Oren. Sol looks at Nia.'),delivery_rates=(24,48,60))
        self.assertNotEqual(schema.verdict(schema.check(p)),'PASS');self.assertTrue(any(x['words']=='Sol' for x in p['unresolved']))
        from f5_generality import direct_layout
        stage=ST.from_plan(p,direct_layout(p));self.assertTrue(any('unresolved source ambiguous' in e['why'] and 'Sol' in e['why'] for e in stage['unresolved']))
        self.assertTrue(ST.problems(stage));m,why=S.solve(stage,{})
        self.assertIsNone(m);self.assertTrue(why)
    def test_three_actor_wide_layout_does_not_fake_medium_shot(self):
        text='In a library, a curator waits. A writer waits. A janitor waits. The curator looks at the writer. The janitor looks at the curator.'
        with tempfile.TemporaryDirectory() as td:
            paths={k:numeric_skeleton(Path(td),k) for k in ('tall','small')};p=planner.make(story.text_source(text),delivery_rates=(24,48,60))
            raw,c,rigs=contract(p,dict(actors={'curator':('small',-2,0,0),'writer':('tall',0,2,180),'janitor':('small',2,0,-90)},props={}),paths)
            stage=ST.from_plan(p,L.generate(raw,c,rigs)['layout']);motion,cam,why=S.solve_bundle(stage,paths,width=160,height=120)
            self.assertIsNone(motion);self.assertIsNone(cam);self.assertTrue(any('framing would be too small' in x['why'] for x in why),why)
    def test_static_rectangular_geometry_is_not_substituted(self):
        with tempfile.TemporaryDirectory() as td:
            paths={k:numeric_skeleton(Path(td),k) for k in ('tall','small')}
            p=planner.make(story.text_source('In a museum, a curator waits. The curator looks at a painting.'),delivery_rates=(24,48,60));raw,c,rigs=contract(p,dict(actors={'curator':('small',.8,.5,0)},props={'painting':(.8,3,[.4,1.6,.15])}),paths)
            stage=ST.from_plan(p,L.generate(raw,c,rigs)['layout']);m,cam,why=S.solve_bundle(stage,paths,width=160,height=120);self.assertIsNotNone(m,why)
            from finish import native_guides as NG
            NG.exact_stage(stage,m)
            import numpy as np
            fs=[x for x in m['surfaces'] if x['object']=='painting'];self.assertTrue(np.allclose(np.ptp([p for x in fs for p in x['local']],axis=0),[.4,1.6,.15]))
            wrong=copy.deepcopy(m);next(x for x in wrong['surfaces'] if x['object']=='painting')['local'][0][2]=.2
            with self.assertRaisesRegex(ValueError,'prop surface missing/changed'):NG.exact_stage(stage,wrong)
            wrong=copy.deepcopy(m);wrong['contacts'].append(dict(a={'actor':'curator'},b={'object':'painting'}))
            with self.assertRaisesRegex(ValueError,'rectangular passive prop contact'):NG.exact_stage(stage,wrong)
    def test_role_graph_relabel_roster_is_not_a_sample_switch(self):
        for cast in (['tailor'],['curator','writer','janitor'],['unseen-alpha','unseen-beta']):
            for source in ('typed-text','chapter-package'):
                r=PC.requirements(source,'wordless',cast,[24,48,60],character_mode='native-generated');self.assertNotIn('reader-register',r)
                for a in cast:self.assertIn('character-sheet@'+a,r);self.assertIn('skeleton@'+a,r)
                self.assertFalse(r['reading-comparison'].optional);self.assertIn('reader-reveal-register',r['reading-comparison'].direct)
if __name__=='__main__':unittest.main(verbosity=2)
