"""Original tiny array and metadata controls only, no media files/observer process."""
import sys,copy,unittest,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import environment_visual as E
from regress.environment_raster import sample,run
from finish import background_observation as V,background_projection_preflight as BP,background_raster as BR,production_cels as PC
from world import background_plan as B
from manifest import Manifest
from gateset import Ctx
from unittest.mock import patch
def runs(a):
    r=[]
    for v in a.ravel():
        if r and r[-1][1]==v:r[-1][0]+=1
        else:r.append([1,v])
    return r

def example(size=(16,12),no_face=False):
    x=sample(*size);L,s,t,p,o,b,d=x
    out=run(x,[] if no_face else None)
    q=BP.registration(L,t,p,o);summary=BP.summary(L,t,p,o)
    out['background_rgba']=BR.compose_pixels(q,summary,{'one':b},{'one':V.digest(b)})['rgba']
    out['background_labels']=q['geometry']['labels'];out['background_depth']=q['geometry']['depth']
    g,layers=E.expected(L,'b',1,out)
    return L,g,layers,out

def reported(g,l):
    known=l['known'];labels=l['labels'];z=l['depth']
    owners=np.empty(known.shape,object);owners[:]=None
    for j,k in enumerate(g['ids']):owners[known&(labels==j)]=k
    zz=np.empty(known.shape,object);zz[:]=None
    good=known&np.isfinite(z);zz[good]=z[good]
    return dict(surface_runs=runs(owners),depth_runs=runs(zz))

class Test(unittest.TestCase):
    def test_control(self):
        for size in [(16,12),(24,16)]:
            _,g,ls,_=example(size)
            self.assertEqual(set(ls),{E.BACKGROUND,'crate'})
            for l in ls.values():
                v=E.measure(l,g['ids'],l['rgba'],reported(g,l))
                self.assertEqual(v['known'],int(l['known'].sum()))
                self.assertEqual(v['authority'],'NUMERIC_COMPARISON_ONLY')
    def test_scalar_ray_oracle(self):
        L,g,layers,out=example((24,16))
        for y,x in np.ndindex(g['front'].shape):
            for key,dep,bg in [('front','front_depth',False),('bg','bg_depth',True)]:
                h=B.hits(L.cams['b'][1],x+.5,y+.5,L.cur,background_only=bg)
                if h:
                    self.assertEqual(g['ids'][g[key][y,x]],h[0][1])
                    self.assertAlmostEqual(g[dep][y,x],h[0][0],places=8)
                else:self.assertEqual(g[key][y,x],-1)
    def test_changed_candidate(self):
        _,g,ls,_=example();l=ls['crate'];a=l['rgba'].copy();a[l['known'],0]^=1
        with self.assertRaisesRegex(PC.Invalid,'decoded pixels differ'):E.measure(l,g['ids'],a,reported(g,l))
    def test_mask_forgery(self):
        _,g,ls,_=example();l=ls['crate'];r=reported(g,l)
        r['surface_runs']=[[l['known'].size,'crate']]
        with self.assertRaisesRegex(PC.Invalid,'ownership/mask'):E.measure(l,g['ids'],l['rgba'],r)
    def test_depth_forgery(self):
        _,g,ls,_=example();l=ls['crate'];r=reported(g,l)
        for z in r['depth_runs']:
            if z[1] is not None:z[1]+=1
        with self.assertRaisesRegex(PC.Invalid,'depth differs'):E.measure(l,g['ids'],l['rgba'],r)
    def test_unknown_retained(self):
        _,g,ls,_=example(no_face=True);l=ls['crate']
        v=E.measure(l,g['ids'],l['rgba'],reported(g,l));self.assertEqual(v['known'],0);self.assertGreater(v['unknown'],0)
        a=l['rgba'].copy();a[l['geometric']]=[1,2,3,255]
        with self.assertRaisesRegex(PC.Invalid,'decoded pixels differ'):E.measure(l,g['ids'],a,reported(g,l))
    def test_forged_expected(self):
        L,g,ls,out=example();out['front_depth'][0,0]+=1
        with self.assertRaisesRegex(PC.Invalid,'independent geometry'):E.expected(L,'b',1,out)
    def test_forged_background_depth(self):
        L,g,ls,out=example();out['background_depth'][0,0]+=1
        with self.assertRaisesRegex(PC.Invalid,'independent geometry'):E.expected(L,'b',1,out)
    def test_receipt_absent(self):
        ok,why=E.OB.trusted(None,'x',dict(shot='b',i=1,frame=1,fps=24),{},['surface'])
        self.assertFalse(ok)
    def test_manifest_missing_parents(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=Manifest(root/'manifest.json',project='original');p=root/'obs.json';p.write_text('{}');m.register('obs',E.KIND,'obs.json')
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='obs')
            with patch.object(E.RPV,'decode_image',side_effect=AssertionError('must not decode')):
                f=E.gate(c)
            self.assertEqual(f[0]['verdict'],'FAIL');self.assertIn('exact package/request',f[0]['observed'])
if __name__=='__main__':unittest.main()
