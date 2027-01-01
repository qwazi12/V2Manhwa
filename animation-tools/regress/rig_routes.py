"""Actual fixed native rig construction routing and fail-closed boundary.
No production art, media, signatures or enrollment.
"""
import json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R)]
import run as RUN,policy as PL,gateset as GS,department_graph as DG,studio_app as APP
from manifest import Manifest
import bodies as B
from assets import rig_successors as RS,pack_gate as PG,pack as P

class Controls(unittest.TestCase):
    def test_exact_four_metadata_modes(self):
        for mode in RS.MODES:
            o=RS.declaration(mode,'out');st=dict(id='mode',inputs=['exact'],run=['{py}',RUN.RIG_SUCCESSOR_WORKER,mode],makes=[o])
            self.assertEqual(RUN.coordinator_mode(st),mode)
            self.assertNotIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.CODE_GUARD_MODES)
            self.assertEqual(DG.declaration(mode,'mode',{'output_id':'out'})[2],[o])
            self.assertTrue(APP.verify_data_graph({'stages':[st]}))
            for mutation in ({'diagnostic':True},{'makes':[dict(o,path='other.json')]},{'makes':[dict(o,extra='forged')]},{'inputs':[]}):
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,**mutation))
        self.assertEqual(PL.POLICY['gates'][RS.ORDERS]['articulation-work-orders'],RS.ORDER_RULES)
        self.assertIn('assets/rig_successors.py',GS.routed(RS.ORDERS,'articulation-work-orders')[1])
    def test_only_exact_construction_can_use_unarticulated_rig(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder);(p/'rig.json').write_text('{}');m=Manifest(p/'manifest.json',project='rig-mode')
            m.register('rig','skeleton','rig.json')
            for mode,kind in B.PRE_ARTICULATION.items():
                self.assertEqual(B.not_ready(m,['rig'],[kind],lambda *a:None,trusted_construction=mode),[])
                self.assertTrue(B.not_ready(m,['rig'],['motion'],lambda *a:None,trusted_construction=mode))
                self.assertTrue(B.not_ready(m,['rig'],[kind,'drawings'],lambda *a:None,trusted_construction=mode))
            self.assertTrue(B.not_ready(m,['rig'],['asset-pack'],lambda *a:None))
            self.assertTrue(B.not_ready(m,['rig'],['drawings'],lambda *a:None,trusted_construction='canonical-asset-pack'))
    def test_native_catalog_never_falls_back_to_generic_raw(self):
        with tempfile.TemporaryDirectory() as folder:
            p=Path(folder).resolve();m=Manifest(p/'manifest.json',project='root-catalog')
            def put(i,kind,doc,parents=()):
                f=p/(i+'.json');f.write_text(json.dumps(doc));m.register(i,kind,f.name,parents=parents);return f
            put('sheet','character-sheet',dict(path_scope='registered-project-root',character='actor'))
            put('rig','skeleton',dict(character='actor'),['sheet'])
            raw=dict(format=P.CATALOG,actor='actor',sheet_sha256=m.d['artifacts']['sheet']['sha256'],skeleton_sha256=m.d['artifacts']['rig']['sha256'])
            put('raw','data',raw)
            f=put('cat','asset-catalog',raw,['sheet','rig','raw'])
            c=GS.Ctx(p,{},f,m=m,id='cat');r=PG.catalog(c)
            self.assertTrue(any(x['rule']=='PAC-01' and x['verdict']=='FAIL' for x in r),r)
if __name__=='__main__':unittest.main(verbosity=2)
