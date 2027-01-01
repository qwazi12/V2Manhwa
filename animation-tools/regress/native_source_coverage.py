"""Exact native source-only boundary; full film never waives source faults."""
import sys,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio')]
import obligations as O
from plan import planner,story
class Tests(unittest.TestCase):
    def test_canonical_source_projection(self):
        p=planner.make(story.text_source('In a station, a clerk waits. The clerk looks at a clock.'),delivery_rates=(24,48,60));self.assertFalse(p['unresolved'])
        v=O.native_plan_view(p,{'hz':[240,1]});self.assertEqual(v['cast'],[{'id':'clerk','role':'background'}]);self.assertIn({'id':'clock','kind':'prop'},v['entities']);self.assertIn({'id':'station_ground','kind':'terrain'},v['entities']);self.assertEqual(v['shots'][0]['i'],[0,p['shots'][0]['f'][1]*10-1]);self.assertFalse(set(v)-O.KNOWN_PLAN)
        b=copy.deepcopy(p);b['unknown_story_data']={'fact':'uncertain'};self.assertIn('unknown_story_data',O.native_plan_view(b,{}));b['unresolved']=[{'words':'?'}];self.assertIn('unresolved',O.native_plan_view(b,{}))
    def test_source_only_defer_cannot_be_final_or_motion(self):
        kinds={'story-source','story-reading','plan-2','audio-intent'}
        self.assertTrue(O.native_source_only_construction('source-performance-requirements',['p'],kinds))
        for mode,ids,ks in [('source-performance-requirements',None,kinds),('source-performance-treatment',['p'],kinds|{'motion'}),('render-request',['p'],kinds),('source-performance-treatment',['p'],kinds-{'story-reading'})]:self.assertFalse(O.native_source_only_construction(mode,ids,ks))
        pack={'files':{'plan':{'kind':'plan-2'},'reading':{'kind':'story-reading'},'actor':{'kind':'motion'}}}
        self.assertTrue(O.typed_current_source_artifact_finding(O.problem('UNKNOWN RULE','APC-01 on plan','typed plan'),pack));self.assertTrue(O.typed_current_source_artifact_finding(O.problem('UNREGISTERED ENTITY','reading','typed reading'),pack))
        for x in [O.problem('STORY NOT READ','story','wrong source'),O.problem('UNKNOWN RULE','WRONG on plan','bad'),O.problem('UNREGISTERED ENTITY','actor','actual motion missing')]:self.assertFalse(O.typed_current_source_artifact_finding(x,pack))
if __name__=='__main__':unittest.main()
