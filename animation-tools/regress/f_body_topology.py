"""Numerical local topology controls only; no media, observer or source reads."""
import sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from collections import defaultdict
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from gates import body_topology as B
from finish import layerplan as L
from f_component_jobs import data

class Tests(unittest.TestCase):
    def arrays(self):
        a=np.zeros((30,30),bool);b=a.copy();a[12:19,10:15]=True;b[12:19,15:20]=True
        return a,b,np.zeros_like(a)
    def check(self,a,b,z,**kw):
        return B.local_contact(kw.pop('site',[14.5,15]),6,kw.pop('pa',a),kw.pop('pb',b),a,b,kw.pop('wa',a),kw.pop('wb',b),kw.pop('occ',z),states=kw.pop('states',('visible','visible')))
    def test_local_gap_and_wrong_site(self):
        a,b,z=self.arrays();self.assertEqual(self.check(a,b,z)['state'],'visible')
        pa=a.copy();pa[:,14]=False
        self.assertEqual(self.check(a,b,z,pa=pa)['state'],'fail')
        a=np.roll(a,10,axis=1);b=np.roll(b,10,axis=1)
        self.assertEqual(self.check(a,b,z)['state'],'fail')
        # Contact in the local crop but away from exact joint, not center.
        a=z.copy();b=z.copy();a[14:16,19:20]=True;b[14:16,20:21]=True
        self.assertEqual(self.check(a,b,z,site=[14,14])['state'],'fail')
    def test_occlusion_and_temporal_residual(self):
        a,b,z=self.arrays();occ=z.copy();occ[14:17,14:16]=True
        self.assertEqual(self.check(a,z,z,wb=b,occ=occ,states=('partial','occluded'))['state'],'hidden')
        self.assertEqual(self.check(a,z,z,wb=b,states=('partial','occluded'))['state'],'unknown')
        far=np.roll(occ,7,axis=1)
        self.assertEqual(self.check(a,z,z,wb=b,occ=far,states=('partial','occluded'))['state'],'unknown')
        x=dict(state='visible',residual=[0,0],radius=6)
        y=dict(x,residual=[1,0]);self.assertFalse(B.temporal(x,y,before=1,after=2)['fault'])
        y=dict(x,residual=[5,0]);self.assertTrue(B.temporal(x,y,before=1,after=2)['fault'])
        self.assertIsNone(B.temporal(x,y,before=1,after=3));self.assertIsNone(B.temporal(x,dict(state='hidden'),before=1,after=2))
        p=dict(x,residual=[3,0],baseline=[0,0]);q=dict(x,residual=[4,0]);t=B.temporal(p,q,before=2,after=3)
        self.assertFalse(t['fault']);self.assertTrue(t['drift_fault'])
    def test_exact_canonical_side_and_sequence(self):
        _,k,*_=data();a=k['character'];parts={p['id']:p for p in L.parts_of(a,k)}
        pairs=B.canonical_pairs(a,parts);self.assertEqual(len(pairs),17)
        for side in 'LR':
            for j in ('shoulder','elbow','wrist','hip','knee','ankle','ball'):
                pair=next(q for q in pairs if q[2]==side+j)
                self.assertTrue(any(x.startswith(a+'.'+side) for x in pair[:2]))
                self.assertFalse(any(x.startswith(a+'.'+('R' if side=='L' else 'L')) for x in pair[:2]))
        with self.assertRaises(ValueError):B.canonical_pairs(a,{i:p for i,p in parts.items() if i!=a+'.Lshin'})
        with self.assertRaises(ValueError):B.canonical_pairs('foreign',parts)
        M=np.array([[1,0,0,0],[0,1,0,0],[0,0,0,1.]])
        points=[[10,10,0],[20,10,0],[20,20,0],[10,20,0]]
        self.assertTrue(B.projected_patch([15,15],points,M,2));self.assertFalse(B.projected_patch([3,3],points,M,2))
        self.assertIsNone(B.projected_patch([15,15],[[10,10,0],[20,10,0],[30,10,0]],M,2))
    def test_no_current_independent_observer(self):
        _,k,*_=data();a=k['character'];parts={p['id']:p for p in L.parts_of(a,k)}
        joints={p[2]:[15,15,0] for p in B.canonical_pairs(a,parts)};calls=[]
        P=NS(h=30,w=30,parts=parts,m={},S=[{'actors':{a:{'joints':joints}}}])
        s=NS(P=P,none=defaultdict(list),native_assets={},optical=False)
        f=NS(d={'expected':{'parts':[]}},drawn={a:0},seen=False,M=np.array([[1,0,0,0],[0,1,0,0],[0,0,0,1.]]),G={i:{'w':6} for i in parts},i=0,r=24,n=0,shot='x',tick=lambda *x:None,say=lambda *x:calls.append(x))
        B.frame(s,f,{})
        self.assertEqual(len(calls),17);self.assertTrue(all(r[1]=='NEEDS REVIEW' and 'observer' in r[4] for r in calls))
    def test_registered_skeleton_scope(self):
        _,k,*_=data();a=k['character'];m=NS(d={'artifacts':{'rig':{'kind':'skeleton','sha256':'a','draft':False},'alias':{'kind':'skeleton','sha256':'a','draft':False}}},_upstream=lambda _: {'rig'})
        motion={'skeletons':{a:{'sha256':'a'}}}
        from finish.production_cels import Hold
        with patch('assets.design_adoption.approved_live',return_value=False):
            with self.assertRaises(Hold):B.registered_skeletons(m,{'rig':None},'motion',motion)
        with patch('assets.design_adoption.approved_live',return_value=True),patch('render.raster_provenance.jd',return_value=k):
            self.assertEqual(B.registered_skeletons(m,{'rig':None,'alias':None},'motion',motion),{a:k})
            m._upstream=lambda _: {'rig','alias'}
            with self.assertRaises(Hold):B.registered_skeletons(m,{'rig':None,'alias':None},'motion',motion)
        with self.assertRaises(Hold):B.registered_skeletons(m,{},'motion',motion)
if __name__=='__main__':unittest.main()
