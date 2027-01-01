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
    def test_unregistered_background_receiver(self):
        # Two distinct independent finite geometry contexts. No real art,
        # source image or observer; a tiny synthetic numeric RGBA envelope
        # represents already known receiver ownership only.
        from regress.background_projection_preflight import Layout,plane
        from render import optical_metric_worker as M,optical_metric_proof as MP
        for w,h,name,z,extent in ((16,12,'courtyard-wall',5.,.8),(23,15,'station-screen',8.,1.6)):
            L=Layout(w=w,h=h)
            L.old=L.cur={name:plane(name,z,0,extent)}
            # Separate ray implementation, not copied from EV's computation.
            q=V.rays(L,'a',0);known=q['labels']>=0
            self.assertTrue(known.any());self.assertTrue((~known).any())
            rgba=np.zeros((h,w,4),np.uint8);rgba[known,3]=255
            projected=dict(surface_ids=q['ids'],front_labels=q['front'],front_depth=q['front_depth'],ambiguous=q['tie'],background_labels=q['labels'],background_depth=q['depth'],background_rgba=rgba,background_known=known,prop_rgba={})
            g,ls=E.expected(L,'a',0,projected);layer=ls[E.BACKGROUND]
            self.assertTrue(np.array_equal(layer['geometric'],known))
            self.assertTrue(np.all(layer['labels'][~known]==-1));self.assertTrue(np.isinf(layer['depth'][~known]).all())
            self.assertEqual(E.measure(layer,g['ids'],rgba,reported(g,layer))['unknown'],int((~known).sum()))
            with self.assertRaisesRegex(PC.Hold,'unknown source/receiver'):M.require_complete_surface(layer,g)
            # Actual independent measurement entry must refuse before any
            # observer, pixel access or fabricated metric reference.
            with patch.object(MP,'actual_observer',side_effect=AssertionError('no observer on unknown receiver')):
                with self.assertRaisesRegex(PC.Hold,'unknown hidden paint'):
                    MP.env_observation(None,None,{'raw':(None,{'id':'raw','kind':'environment-layer-rgba','version':1,'fp':'1'*64,'sha256':'2'*64})},
                        {'raster':{'id':'raw','kind':'environment-layer-rgba','version':1,'fp':'1'*64,'sha256':'2'*64}},g,layer,None,[w,h],None)
            forged=copy.deepcopy(projected);forged['background_known'][:]=True;forged['background_rgba'][:,:,3]=255
            with self.assertRaisesRegex(PC.Invalid,'background alpha differs'):E.expected(L,'a',0,forged)
            # Same logical receiver ID, but wrong physical plane depth:
            # existing independent geometry must still fail the stale layer.
            L.old=L.cur={name:plane(name,z+1.,0,extent)}
            with self.assertRaisesRegex(PC.Invalid,'independent geometry'):E.expected(L,'a',0,projected)
            L.old=L.cur={name:plane(name,z,0,extent)}
            # A separately declared sky is a legitimate *geometric*
            # receiver model, not evidence of its art or physical depth.
            L.locations['loc']['sky']={'id':name+'-sky','material':'fixture-sky','source':'fixture authored sky'}
            q=V.rays(L,'a',0);self.assertTrue((q['labels']>=0).all())
            rgba=np.zeros((h,w,4),np.uint8);rgba[:,:,3]=255
            projected=dict(surface_ids=q['ids'],front_labels=q['front'],front_depth=q['front_depth'],ambiguous=q['tie'],background_labels=q['labels'],background_depth=q['depth'],background_rgba=rgba,background_known=np.ones((h,w),bool),prop_rgba={})
            g,ls=E.expected(L,'a',0,projected);M.require_complete_surface(ls[E.BACKGROUND],g)
            self.assertEqual(E.measure(ls[E.BACKGROUND],g['ids'],rgba,reported(g,ls[E.BACKGROUND]))['unknown'],0)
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
