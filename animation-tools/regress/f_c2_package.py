"""Pure metadata root-scope tests; no media files generated or copied."""
import sys,unittest,copy,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from assets import c2_package as P,design_adoption as D,design_paths as DP
from f_design_adoption import data
from character import sheet as SH
from design import provenance as PV
class Tests(unittest.TestCase):
    def args(self):
        o,p,j,f=data();R=D.recipe(o,p,j,f);refs=[]
        for n,b in enumerate(R['bindings']):refs.append(dict(role=b['role'],job=b['job'],raw=b['raw'],pin=dict(id='view-'+str(n),kind='design-view-materialized',version=1,fp='8'*64,sha256=b['raw']['sha256']),path='.store/view-stage/gen-'+str(n)+'/'+b['file']))
        return R,refs
    def test_exact_package(self):
        R,refs=self.args()
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();p=P.recipe(R,root,refs);self.assertFalse(p['art_approved']);self.assertEqual(len(p['views']),len(refs));self.assertEqual(p['design_set']['path_scope'],DP.SCOPE)
            self.assertEqual(DP.normalized_design(p['design_set']),R['design_set']);self.assertNotIn('design_set',p['character_sheet_template']);self.assertNotIn('approval',p['design_set'])
            s=P.bind_sheet(p,root,dict(path='.store/d/gen/design-set.json',sha256='1'*64),dict(path='.store/m/gen/model-sheet.json',sha256='2'*64));self.assertFalse(SH.shape_problems(s));self.assertNotIn('approval',s)
            self.assertEqual(DP.scoped_base(s,root/'stage',root),root)
            self.assertFalse(PV.problems(p['design_set'],root))
    def test_invalid_path_or_role(self):
        for mutate in (lambda r,x:x.pop(),lambda r,x:x[0].update(path='../escape/'+Path(x[0]['path']).name),lambda r,x:x[0]['pin'].update(kind='data'),lambda r,x:x[0].update(role='turnaround:fake'),lambda r,x:x[0]['pin'].update(sha256='9'*64),lambda r,x:r['design_set'].update(approval={'fake':True})):
            R,refs=self.args();mutate(R,refs)
            with self.assertRaises(ValueError):P.recipe(R,Path('/tmp'),refs)
        with self.assertRaises(ValueError):DP.scoped_base({'path_scope':DP.SCOPE},Path('/tmp'),None)
    def test_noncanonical_paths_refused(self):
        for path in ('../x','/tmp/x','a/../x','a//b','a/./b'):
            with self.assertRaises(ValueError):DP.resolve(Path('/tmp').resolve(),path)
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();(root/'alias').symlink_to('/tmp')
            with self.assertRaises(ValueError):DP.resolve(root,'alias/anything')
    def test_legacy_scope_unchanged(self):
        local=Path('/tmp');self.assertEqual(DP.scoped_base({},local,Path('/')),local)
if __name__=='__main__':unittest.main()
