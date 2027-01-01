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
    def projected_rig(self,shape,actor,joint):
        from character import fixture as FX,skeleton as SK
        S,_,_,*_=data();body=FX.BODIES[shape];S.update(character=actor,height=body['height'],offsets=FX.offsets(body),widths=FX.widths(body))
        K=SK.build(S,'1'*64,1);sk=SK.Skeleton(K);pose=sk.grounded({});J=sk.fk(pose)
        parts={p['id']:p for p in L.parts_of(actor,K)}
        a,b,j=next(x for x in B.canonical_pairs(actor,parts) if x[2]==joint)
        w=min(parts[a]['width'],parts[b]['width']);scale=12./(B.TOL['socket_radius_width']*w);x,y,z=J[j]
        M=np.array([[scale,0,0,40-scale*x],[0,-scale,0,40+scale*y],[0,0,0,1.]])
        site=B.project(M,J[j],80,80);radius=max(B.TOL['min_radius_px'],min(B.TOL['max_radius_px'],B.TOL['socket_radius_width']*w*scale))
        return K,parts,a,b,j,J,M,site,radius,scale
    def test_actual_unrelated_rig_symmetric_false_join_and_isolated_fragment(self):
        for shape,actor,joint in (('tall','station-clerk','Lelbow'),('small','harbor-sailor','Rankle')):
            with self.subTest(shape=shape,joint=joint):
                _,parts,a,b,j,J,M,site,r,scale=self.projected_rig(shape,actor,joint);self.assertAlmostEqual(r,12.);np.testing.assert_allclose(site,[40,40])
                A=np.zeros((80,80),bool);C=A.copy();Z=A.copy()
                A[35:46,32:40]=True;C[35:46,40:48]=True
                def run(A,C,states=('visible','visible')):
                    win,off,_=B.local_window(site,r,A.shape)
                    return B.local_contact(site-off,r,A[win],C[win],A[win],C[win],A[win],C[win],Z[win],states=states,supports=(B.support_components(A),B.support_components(C)),frame_offset=off)
                self.assertEqual(run(A,C)['state'],'visible')
                # Two off-site contacts average to x=39.5, y=40, which
                # passed the old criterion on both different native joints.
                A[:]=False;C[:]=False
                for y in (32,48):
                    A[y-1:y+2,38:40]=True;C[y-1:y+2,40:42]=True
                self.assertEqual(run(A,C)['state'],'fail')
                # A tiny isolated socket fragment contacts the other while
                # both actual primary masks are elsewhere, outside crop.
                A[:]=False;C[:]=False;A[39:42,39]=True;C[39:42,40]=True
                A[8:24,9:25]=True;C[57:72,55:72]=True
                self.assertEqual(run(A,C)['state'],'fail')
                self.assertEqual(run(A,C,('partial','occluded'))['state'],'unknown')
                # Actual frame path calls the full-mask attachment checker,
                # not only the cropped fragment or the renderer geometry.
                calls=[];ticks=[];prev={};P=NS(h=80,w=80,parts=parts,m={},S=[{'actors':{actor:{'joints':{k:v.tolist() for k,v in J.items()}}}}],colours=lambda *_:[[30,30,30]])
                scope=NS(P=P,none=defaultdict(list),native_assets={},optical=False)
                f=NS(d={'expected':{'parts':[dict(id=a,state='visible',occluded_by=[]),dict(id=b,state='visible',occluded_by=[])]}},drawn={actor:0},seen=True,M=M,G={k:{'w':v['width']*scale} for k,v in parts.items()},i=0,r=24,n=0,shot='source',tick=lambda *x:ticks.append(x),say=lambda *x:calls.append(x),plate=np.zeros((80,80),bool),im=np.zeros((80,80),bool),vis={a:A,b:C},whole={a:A,b:C},ordinary={},obs={a:{'landmarks':{j:site.tolist()}},b:{'landmarks':{j:site.tolist()}}})
                from gates import rendered as RD
                # Only numerical palette/plate comparison stubs; masks and
                # source skeleton/side/projection and seam gate are real.
                with patch.object(RD,'spread',side_effect=lambda im,bare:np.full(im.shape,999.)),patch.object(RD,'off_palette',side_effect=lambda im,c:np.zeros(im.shape)):
                    B.frame(scope,f,prev)
                ent=f'{actor}:{j}:{a}|{b}';self.assertTrue(any(v[1]=='FAIL' and v[3]==ent for v in calls),calls);self.assertNotIn(ent,prev)
                A[:]=False;C[:]=False;A[35:46,32:40]=True;C[35:46,40:48]=True;calls.clear();ticks.clear()
                with patch.object(RD,'spread',side_effect=lambda im,bare:np.full(im.shape,999.)),patch.object(RD,'off_palette',side_effect=lambda im,c:np.zeros(im.shape)):
                    B.frame(scope,f,prev)
                self.assertTrue(any(v[1]==ent and v[2] for v in ticks));self.assertIn(ent,prev);self.assertFalse(any(v[3]==ent for v in calls))
    def test_hidden_actual_amodal_contact_not_dilated_cross_gap(self):
        # Near the canonical joint both amodal masks get within one pixel
        # of an occluder, but do not touch. Their only contact is far away.
        A=np.zeros((40,40),bool);C=A.copy();Z=A.copy();O=A.copy()
        A[18:22,17:20]=True;C[18:22,21:24]=True;O[19:22,20]=True
        A[27:30,18:20]=True;C[27:30,20:22]=True
        r=B.local_contact([20,20],12,Z,Z,Z,Z,A,C,O,states=('occluded','occluded'))
        self.assertEqual(r['state'],'unknown')
        # A real amodal adjacency at the socket under the actual occluder
        # remains explicitly hidden, not falsely detached.
        A[18:22,20]=True
        one=Z.copy();one[20,20]=True
        r=B.local_contact([20,20],12,Z,Z,Z,Z,A,C,one,states=('occluded','occluded'));self.assertEqual(r['state'],'unknown')
        r=B.local_contact([20,20],12,Z,Z,Z,Z,A,C,O,states=('occluded','occluded'));self.assertEqual(r['state'],'hidden')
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
