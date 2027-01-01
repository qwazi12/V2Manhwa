"""Privacy gate prehash controls: mocked manifest metadata only, no source bytes."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
from assets import historical_character_archive as HCA,historical_character_readoption as HCR,historical_character_observation as HCO,design_adoption as DA,component_catalog as CC
from studio import run as RUN
class M:
    def __init__(self,rows):self.d={'artifacts':rows};self.path=Path('/private/not-read/manifest.json');self.project='p';self.trust=None
    def _all_upstream(self,i):
        seen=set()
        def visit(j):
            for p in self.d['artifacts'].get(j,{}).get('parents',[]):
                if p['id'] not in seen:seen.add(p['id']);visit(p['id'])
        visit(i);return seen
def artifact(id,kind,path,parents=()):
    return dict(id=id,kind=kind,path=path,draft=False,version=1,fp='a'*64,sha256='b'*64,parents=[dict(id=i) for i in parents])
def ctx(m,mode,worker,makes,inputs):
    return type('C',(),dict(m=m,id=makes['id'],project={'name':'p','stages':[dict(id='stage',run=['{py}',worker,mode],inputs=inputs,makes=[makes])]},file=Path('/private/not-read')/makes['path']))()
class Tests(unittest.TestCase):
    def test_all_no_scope_before_pc_exact(self):
        modes=[(HCA,HCA.ARCHIVE,RUN.HISTORICAL_CHAR_WORKER,HCA.declaration(HCA.ARCHIVE,'out'),['a','b','c','d']),(HCA,HCA.CANDIDATE,RUN.HISTORICAL_CHAR_WORKER,HCA.declaration(HCA.CANDIDATE,'out','a'*64),['archive']),(HCR,HCR.KIND,RUN.HISTORICAL_READOPT_WORKER,HCR.declaration('out'),['a','b','c','d']),(HCO,HCO.IND,RUN.HISTORICAL_OBSERVATION_WORKER,HCO.declaration(HCO.IND,'out','a'*64),['a','b','c','d']),(HCO,HCO.GEOM,RUN.HISTORICAL_OBSERVATION_WORKER,HCO.declaration(HCO.GEOM,'out'),list('abcdefgh'))]
        for module,mode,worker,o,ins in modes:
            m=M({'out':artifact('out',o['kind'],o['path'])});c=ctx(m,mode,worker,o,ins)
            with patch.object(module,'Manifest',return_value=m),patch.object(module.PC,'exact') as read:
                rows=module.gate(c);self.assertEqual(rows[0]['verdict'],'NEEDS REVIEW',(mode,rows));read.assert_not_called()
    def test_historical_existing_recipe_observation_gates_no_scope(self):
        for module,kind,mode,fn in ((DA,DA.OBS_KIND,HCO.C2_MODE,'observation_gate'),(DA,DA.RECIPE_KIND,HCO.C2_RECIPE_MODE,'recipe_gate'),(CC,CC.OBS_KIND,HCO.C3_MODE,'observation_gate'),(CC,CC.RECIPE_KIND,HCO.C3_RECIPE_MODE,'recipe_gate')):
            o=HCO.declaration(mode,'out');m=M({'out':artifact('out',kind,o['path'],['history']),'history':artifact('history',HCR.KIND,'work.json')});c=ctx(m,mode,RUN.HISTORICAL_OBSERVATION_WORKER,o,['x'] if mode.endswith('recipe') else list('abcde'))
            with patch.object(module,'Manifest',return_value=m),patch.object(module.PC,'exact') as read,patch.object(Path,'read_bytes',side_effect=AssertionError('private bytes read')):
                rows=getattr(module,fn)(c);self.assertEqual(rows[0]['verdict'],'NEEDS REVIEW',(mode,rows));read.assert_not_called()
if __name__=='__main__':unittest.main()
