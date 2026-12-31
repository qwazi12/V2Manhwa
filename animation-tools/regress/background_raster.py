"""Original tiny arrays only: no files or rendered images."""
import sys,unittest,copy
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import background_raster as C,background_projection_preflight as P,background_observation as V
from regress.background_projection_preflight import Layout,case,plane
def fixture(shift=False,prop=False):
    L=Layout()
    if prop:L.cur['crate']=plane('crate',3,1.25,.5,'prop')
    f,p,o=case(L,'b',1) if shift else case(L)
    q=P.registration(L,f,p,o);r=P.summary(L,f,p,o)
    a=np.arange(L.w*L.h*3,dtype=np.uint16).reshape(L.h,L.w,3).astype(np.uint8)
    return q,r,a
class Tests(unittest.TestCase):
    def test_identity(self):
        q,r,a=fixture();out=C.compose_pixels(q,r,{'one':a},{'one':V.digest(a)})
        np.testing.assert_array_equal(out['rgba'][:,:,:3],a)
        self.assertTrue((out['rgba'][:,:,3]==255).all())
        np.testing.assert_array_equal(C.legacy_bottom(out)[:,:,:3],a[:,:,::-1])
        self.assertFalse(out['production_eligible'])
    def test_shift_holes(self):
        q,r,a=fixture(True);out=C.compose_pixels(q,r,{'one':a},{'one':V.digest(a)})
        np.testing.assert_array_equal(out['rgba'][:,:-5,:3],a[:,5:])
        self.assertFalse(out['rgba'][:,-5:].any())
        with self.assertRaisesRegex(ValueError,'unknown'):C.legacy_bottom(out)
    def test_prop(self):
        q,r,a=fixture(True,True);out=C.compose_pixels(q,r,{'one':a},{'one':V.digest(a)})
        self.assertTrue(out['unknown_foreground'].any())
        self.assertIn('crate',out['visible_prop_receivers'])
        # Original background remains present behind separate prop obligation.
        self.assertTrue(np.any(out['unknown_foreground']&out['background_known']))
    def test_prop_candidate(self):
        q,r,a=fixture(True,True);out=C.compose_pixels(q,r,{'one':a},{'one':V.digest(a)})
        mask=out['visible_prop_receivers']['crate'];fg=np.zeros_like(out['rgba']);fg[mask]=[9,8,7,255]
        x=C.compose_prop_candidates(out,{'crate':fg})
        self.assertTrue(np.all(x['rgba'][mask]==[9,8,7,255]))
        self.assertFalse(x['unknown_foreground'].any())
        self.assertTrue(x['unknown_background'].any())
        self.assertFalse(x['production_eligible'])
        with self.assertRaisesRegex(ValueError,'foreign'):C.compose_prop_candidates(out,{'wrong':fg})
        partial=fg.copy();partial[mask,3]=127
        self.assertTrue(C.compose_prop_candidates(out,{'crate':partial})['unknown_foreground'].any())
    def test_stale(self):
        q,r,a=fixture()
        with self.assertRaisesRegex(ValueError,'RGB differs'):C.compose_pixels(q,r,{'one':a},{'one':'x'*64})
        q['texel'][0,0]=1
        with self.assertRaisesRegex(ValueError,'digest differs'):C.compose_pixels(q,r,{'one':a},{'one':V.digest(a)})
    def test_raw_alpha(self):
        q,r,a=fixture();rgba=np.dstack([a,np.full(a.shape[:2],255,np.uint8)])
        C.compose_pixels(q,r,{'one':rgba},{'one':V.digest(a)})
        rgba[0,0,3]=128
        with self.assertRaisesRegex(ValueError,'nonopaque'):C.compose_pixels(q,r,{'one':rgba},{'one':V.digest(a)})
    def test_missing_source(self):
        q,r,a=fixture()
        with self.assertRaisesRegex(ValueError,'missing, foreign'):C.compose_pixels(q,r,{}, {})
    def test_overlay(self):
        bg=np.array([[[20,40,60,255],[0,0,0,0],[0,0,0,0]]],np.uint8)
        fg=np.array([[[100,120,140,128],[50,60,70,128],[10,20,30,255]]],np.uint8)
        m=np.ones((1,3),bool);known=np.array([[True,False,False]])
        r,k=C.composite_foreground(bg,fg,known,m)
        np.testing.assert_array_equal(r[0,0],[60,80,100,255])
        np.testing.assert_array_equal(r[0,1],[0,0,0,0]);self.assertFalse(k[0,1])
        np.testing.assert_array_equal(r[0,2],fg[0,2]);self.assertTrue(k[0,2])
        self.assertFalse(known[0,2])
        m[0,0]=False
        with self.assertRaisesRegex(ValueError,'outside'):C.composite_foreground(bg,fg,known,m)
    def test_forged_depth(self):
        q,r,a=fixture();q['geometry']['depth'][0,0]+=1
        with self.assertRaisesRegex(ValueError,'depth differs'):C.compose_pixels(q,r,{'one':a},{'one':V.digest(a)})
if __name__=='__main__':unittest.main()
