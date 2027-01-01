"""Metadata and mocked registry checks only; no media/bytes produced."""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from assets import design_view_materialization as V,design_adoption as D
from f_design_adoption import data
class Tests(unittest.TestCase):
    def source(self):
        o,p,j,f=data();R=D.recipe(o,p,j,f);b=R['bindings'][0];return R,b
    def test_exact_binding(self):
        R,b=self.source();self.assertEqual(V.binding(R,b['file'],b['raw']),b);self.assertEqual(V.declaration(b,'view-one'),{'kind':V.KIND,'id':'view-one','path':b['file']})
    def test_bad_binding(self):
        for mutate in (lambda r,b:r['holds'].append('unknown'),lambda r,b:r['design_set'].update(approval={'fake':True}),lambda r,b:r['bindings'].append(b),lambda r,b:b.update(file='../escape.png')):
            R,b=self.source();mutate(R,b)
            with self.assertRaises(ValueError):V.binding(R,b['file'],b['raw'])
        R,b=self.source();x=dict(b['raw'],sha256='9'*64)
        with self.assertRaises(ValueError):V.binding(R,b['file'],x)
    def test_selected_not_guard_ancestry(self):
        R,b=self.source();raw=b['raw'];rid='recipe';rec={rid:(None,dict(kind=D.RECIPE_KIND,draft=False)),raw['id']:(None,dict(raw,draft=False,draws={'item':b['job']}))}
        class ManifestMock:
            def __init__(self,selected):self.selected=selected
            def _upstream(self,i):return {raw['id']} if self.selected else set()
            def _all_upstream(self,i):return {raw['id']}
        with patch.object(D,'approved_live',return_value=True),patch.object(D,'_read',return_value=R):
            m=ManifestMock(True);self.assertEqual(V.selected_inputs(m,None,rec,[rid,raw['id']],b['file'])[0],b)
            with self.assertRaises(ValueError):V.selected_inputs(ManifestMock(False),None,rec,[rid,raw['id']],b['file'])
            with self.assertRaises(ValueError):V.selected_inputs(m,None,rec,[rid],b['file'])
    def test_bare_true_refused(self):
        with self.assertRaisesRegex(ValueError,'authorized current stage'):V.stage(None,None,None,[],[],None,{},approved_media=True)
if __name__=='__main__':unittest.main()
