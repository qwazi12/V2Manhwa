"""Numerical outer envelope and actual no-authority gate controls only."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from world import swept_clearance_authority as C,swept_world_authority as WA,swept_body_authority as BA
from regress.swept_world_authority import docs as world_docs
from regress.swept_body_authority import docs as body_docs
from f6_motion import fixture,numeric_skeleton,S
from motion import worker as W

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name).resolve()
        paths={k:numeric_skeleton(cls.root,k) for k in ('small','tall')};cls.controls=[]
        for k in (0,1):
            P,L,stage=fixture(k)
            for f in stage['surfaces']:f['material']='synthetic-surface'
            for p in stage['things']:
                p['material']='synthetic-material-'+p['id'];p['material_source']=dict(id=p['material'],source='synthetic fixture',sha256='a'*64)
            M,why=S.solve(stage,paths);assert M is not None,why
            mat,path=world_docs(P,stage,M);bm,bp,_=body_docs(P,stage,M,cls.root)
            cls.controls.append((P,stage,M,mat,path,bm,bp))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def bounds(self,P,S,M,mat,path):
        return WA.WorldBounds(M,WA.numeric(P,S,M,mat,path,capture='SYNTHETIC_NUMERIC'))
    def test_two_actual_native_source_calibrated_numeric_scopes(self):
        for P,S,M,mat,path,bm,bp in self.controls:
            bounds=self.bounds(P,S,M,mat,path);self.assertTrue(bounds.diagnostic_only)
            for body in ((P,S,bm,bp,'SYNTHETIC_NUMERIC'),None):
                q=C.derive(M,self.root,bounds,body=body)
                self.assertEqual(sum(q['categories'].values()),len(q['pairs'])*(M['samples_n']-1));self.assertFalse(q['production_release']);self.assertFalse(q['physical_contact_force_approved'])
                if body:self.assertGreater(q['categories'].get('CALIBRATED_CLEAR',0),0);self.assertFalse(q['full_clear']);self.assertGreater(q['categories'].get('CONTACT_MATERIAL_HOLD',0),0)
                print('numeric',q['mode'],len(q['pairs']),q['categories'],flush=True)
    def test_calibration_expansion_cannot_create_clearance(self):
        P,S,M,mat,path,bm,bp=self.controls[1];b=self.bounds(P,S,M,mat,path)
        initial=C.derive(M,self.root,b,body=(P,S,bm,bp,'SYNTHETIC_NUMERIC'))
        z=copy.deepcopy(path)
        for o in z['objects'].values():
            for r in o['intervals']:r['origin_error_m']=10.
        b2=self.bounds(P,S,M,mat,z)
        q=C.derive(M,self.root,b2,body=(P,S,bm,bp,'SYNTHETIC_NUMERIC'))
        self.assertEqual(q['categories'].get('CALIBRATED_CLEAR',0),0);self.assertFalse(q['full_clear'])
        self.assertEqual(q['categories']['CONTACT_MATERIAL_HOLD'],initial['categories']['CONTACT_MATERIAL_HOLD'])
        q=C.derive(M,self.root,b2);self.assertEqual(q['categories'].get('CALIBRATED_CLEAR',0),0);self.assertFalse(q['full_clear'])
        with self.assertRaises(Exception):C.derive(self.controls[0][2],self.root,b2)
        z=copy.deepcopy(bp);who=next(iter(z['actors']));z['actors'][who]['part_axis_error_m'].pop('head')
        with self.assertRaises(Exception):C.derive(M,self.root,b,body=(P,S,bm,z,'SYNTHETIC_NUMERIC'))
    def test_exact_disjoint_positive_and_contact_negative(self):
        from types import SimpleNamespace
        from regress.swept_world_solids import solid,obj,box
        a=solid('a',obj('a',[0,0,0],[.1,0,0]));b=solid('b',obj('b',[1,0,0],[1.1,0,0]))
        M=SimpleNamespace(n=2,contacts=[],surfaces=box('a')+box('b'))
        class SyntheticBounds:
            def __init__(self,e):self.e=e
            def one(self,oid,sid,i):
                o={a.O.id:a,b.O.id:b}[oid]
                assert sid==o.id and i==0
                return dict(outer_error_upper_m=self.e,nominal_travel_upper_m=o.bound[i])
        # Conservative pure arithmetic only: no registered source authority.
        self.assertTrue(C.object_pair(M,a,b,SyntheticBounds(.002))['full_clear'])
        self.assertFalse(C.object_pair(M,a,b,SyntheticBounds(.5))['full_clear'])
        M.contacts=[dict(id='wrong-claim',a=dict(object='a',surface='a0'),b=dict(object='b',surface='b1'),i=dict(hold=[0,0]))]
        q=C.object_pair(M,a,b,SyntheticBounds(.002))
        self.assertEqual(q['intervals'],{'CONTACT_MATERIAL_HOLD':[[0,0]]})
        self.assertTrue(C.SWO.classify(M,a,b)['failed'])
    def test_actual_registered_no_source_and_model_fail_never_waived(self):
        from manifest import Manifest
        from gateset import Ctx
        P,S,M,mat,path,bm,bp=self.controls[1];h=self.root
        m=Manifest(h/'manifest.json',project='source-clearance-fixture')
        raw=next(iter(M['skeletons'].values()));m.register('rig','skeleton',Path(raw['path']).name,draft=True)
        f=h/'motion.json';f.write_bytes(W.canon(M));m.register('motion','motion',f.name,parents=['rig'],draft=True);ctx=Ctx(ROOT,{},f,m=m,id='motion')
        for gate in (C.body_gate,C.world_gate):
            rows=gate(ctx);self.assertEqual([r['verdict'] for r in rows],['PASS','NEEDS REVIEW'],rows)
        for gate,module in ((C.body_gate,C.SWW),(C.world_gate,C.SWO)):
            planted=[dict(rule=module.REGISTRY[0]['id'],verdict='FAIL',evidence=dict(kind='measured',checker_version=module.RULES),observed='planted true original model failure')]
            with patch.object(module,'gate',return_value=planted),patch.object(C.SWA,'live_review',side_effect=AssertionError('must not seek authority on failed model')):
                self.assertEqual(gate(ctx)[0]['verdict'],'FAIL')
        # Exact old foreign/guard-only rig failure remains hard before source.
        bad=h/'bad.json';bad.write_bytes(f.read_bytes());m.register('bad','motion',bad.name,guard_parents=['rig'],draft=True)
        for gate in (C.body_gate,C.world_gate):self.assertEqual(gate(Ctx(ROOT,{},bad,m=m,id='bad'))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
