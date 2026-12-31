"""Data-only actual Manifest layout/catalog gates. No PNG fixture generation."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
from world import background_contracts as C,background_plan as B,background_gate as BG
from e3_backgrounds import Fixtures
from manifest import Manifest
import policy as P,gateset as G
class Tests(unittest.TestCase):
 def test_registered_layout_and_empty_catalog(self):
  with tempfile.TemporaryDirectory(prefix='background-data-only-') as temp:
   h=Path(temp);m=Manifest(h/'manifest.json',project='background-layout')
   f=Fixtures(h,None)
   # Simulated native camera metadata only, no generated imagery.
   for rows in f.c['samples'].values():
    for r in rows:r.update(eye_m=[0,0,0],target_m=[0,0,1],horizontal_fov_deg=60)
   def reg(i,k,d,parents=()):
    p=h/(i+'.json');p.write_bytes(B.canon(d));a=m.register(i,k,p.name,parents);return p,BG.pin(a)
   pins={}
   for role,kind,d in [('motion','motion',f.m),('camera','camera',f.c),('plan','picture-plan',f.p)]:_,pins[role]=reg(role,kind,d)
   f.l['parents']=pins;lp,_=reg('layout','background-layout',f.l,list(pins));g=G.run_gates(m,'layout',P.POLICY,G.Ctx(R,{},lp,m=m,id='layout'));self.assertEqual(g['layout'],'NEEDS REVIEW',m.verdict('layout','layout')['evidence']);self.assertTrue(any(x['verdict']=='PASS' for x in m.verdict('layout','layout')['evidence']))
   cd=dict(format=B.PLATES,plates=[]);cp,_=reg('catalog','background-plate-catalog',cd,[*pins,'layout']);g=G.run_gates(m,'catalog',P.POLICY,G.Ctx(R,{},cp,m=m,id='catalog'));self.assertEqual(g['catalog'],'NEEDS REVIEW');self.assertIn('missing independent approved',m.verdict('catalog','catalog')['evidence'][-1]['observed'])
   cd['plates']=[dict(asset=dict(id='nonexistent'))];cp,_=reg('catalog','background-plate-catalog',cd,[*pins,'layout']);g=G.run_gates(m,'catalog',P.POLICY,G.Ctx(R,{},cp,m=m,id='catalog'));self.assertEqual(g['catalog'],'FAIL')
   f.l['surface_materials'].pop('wallface');lp,_=reg('layout','background-layout',f.l,list(pins));g=G.run_gates(m,'layout',P.POLICY,G.Ctx(R,{},lp,m=m,id='layout'));self.assertEqual(g['layout'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
