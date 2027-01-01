"""Exact marker boundary only; no witness, approval or media generated."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import native_chapter_coverage as NC

class Tests(unittest.TestCase):
    def test_exact_spoken_constructor_marker(self):
        for mode,timed in [('approved-chapter-coverage',False),('reviewed-narration-timing',True),('reviewed-narration-plan',True)]:
            st=dict(id='stage',makes=[dict(id='artifact')])
            d=['plan','source'];g=['panel-proof'] if timed else [];key='pre_retime' if timed else 'pre_chapter'
            mark=dict(authority='PRE_RETIME_CONSTRUCTION_ONLY_NOT_FINAL' if timed else 'PRE_CHAPTER_COVERAGE_CONSTRUCTION_ONLY_NOT_FINAL',mode=mode,stage_id='stage',output='artifact',original_plan='plan',inputs=sorted(d),guards=g)
            pack=dict(native_role_selection=dict(applicable=True,roles=dict(plan='plan'),**{key:mark}))
            self.assertTrue(NC.exact_constructor_marker(pack,st,mode,'plan',d,g,timed))
            self.assertFalse(NC.exact_constructor_marker(pack,st,mode,'plan',d,['foreign'],timed))
            self.assertFalse(NC.exact_constructor_marker(pack,st,mode,'plan',['plan','source','transitive'],g,timed))
            for k,v in [('authority','FINAL'),('stage_id','foreign'),('output','foreign'),('original_plan','other'),('inputs',[]),('guards',['foreign']),('mode','foreign')]:
                bad=copy.deepcopy(pack);bad['native_role_selection'][key][k]=v
                self.assertFalse(NC.exact_constructor_marker(bad,st,mode,'plan',d,g,timed))
            bad=copy.deepcopy(pack);bad['native_role_selection']['roles']['plan']='foreign'
            self.assertFalse(NC.exact_constructor_marker(bad,st,mode,'plan',d,g,timed))
if __name__=='__main__':unittest.main(verbosity=2)
