"""In-memory numerical controls, no rendering, images or media files."""
import sys, unittest, copy
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import environment_raster as E
from finish import background_observation as V
from regress.background_projection_preflight import Layout,case,plane

def sample(w=16,h=12):
    L=Layout(w=w,h=h)
    L.old['crate']=plane('crate',3,0,.45,'prop')
    L.cur['crate']=plane('crate',3,1.25,.45,'prop')
    def f(s,i):
        d,p,o=case(L,s,i)
        d['surface_materials']['crate']='red'
        d['palette']['red']=[66,7,8]
        d['object_ledger']['crate']={'p':L.geometry('loc',i)['crate']['p'].tolist()}
        return d,p,o
    source,p,o=f('a',0); target,_,_=f('b',1)
    base=np.arange(h*w*3,dtype=np.uint16).reshape(h,w,3).astype(np.uint8)
    g=V.rays(L,'a',0);m=g['front']==g['ids'].index('crate')
    a=np.zeros((h,w,4),np.uint8);a[m,:3]=base[m];a[m,3]=255
    d=dict(source_frame=source,surface='crate',rgba=a,mask=m,receipt=E.observe(L,source,'crate',a,m))
    return L,source,target,p,o,base,d

def run(x,faces=None,light=None,actors=()):
    L,s,t,p,o,b,d=x
    return E.frame(L,t,p,o,{'one':b},{'one':V.digest(b)},[d] if faces is None else faces,light=light,unsupported_actors=actors)

class Tests(unittest.TestCase):
    def test_moving_camera_and_prop(self):
        x=sample();L,s,t,p,o,b,d=x;r=run(x)
        # camera/tracked crate shift by same 1.25 m. Background parallax 5 px;
        # prop returns exact same face pixels, no arbitrary painter order.
        np.testing.assert_array_equal(r['prop_rgba']['crate'],d['rgba'])
        self.assertFalse(r['unknown_foreground'].any())
        self.assertTrue(r['unknown_background'][:,-5:].all())
        self.assertTrue(np.all(r['front_depth'][d['mask']]==3))
        self.assertFalse(r['production_eligible'])
    def test_relative_motion_and_disocclusion(self):
        x=sample(24,16);L,s,t,p,o,b,d=x
        L.cur['crate']=plane('crate',3,.65,.45,'prop')
        t['object_ledger']['crate']['p']=[.65,0,3]
        r=run(x); idx=r['prop_texels']['crate'];m=idx>=0
        self.assertTrue(m.any());self.assertFalse(np.array_equal(r['prop_rgba']['crate'],d['rgba']))
        np.testing.assert_array_equal(r['prop_rgba']['crate'][m],d['rgba'].reshape(-1,4)[idx[m]])
        self.assertTrue((r['front_depth'][m]==3).all())
    def test_continuous_front_scalar(self):
        x=sample(24,16);L,s,t,p,o,b,d=x
        L.cur['crate']=plane('crate',3,.65,.45,'prop')
        t['object_ledger']['crate']['p']=[.65,0,3]
        result=run(x)['prop_texels']['crate']
        from world import background_plan as B
        for y,x in np.ndindex(result.shape):
            hits=B.hits(L.cams['b'][1],x+.5,y+.5,L.cur)
            want=-1
            if hits and not B.depth_tie(hits) and hits[0][1]=='crate':
                p=hits[0][2]-L.cur['crate']['p']+L.old['crate']['p']
                uv=B.project(L.cams['a'][0],p)
                if uv is not None and 0<=uv[0]<L.w and 0<=uv[1]<L.h:
                    xx,yy=int(uv[0]),int(uv[1]);h=B.hits(L.cams['a'][0],uv[0],uv[1],L.old)
                    if h and not B.depth_tie(h) and h[0][1]=='crate' and d['mask'][yy,xx]:want=yy*L.w+xx
            self.assertEqual(result[y,x],want)
    def test_near_occluder(self):
        x=sample();L,s,t,p,o,b,d=x
        L.cur['screen']=plane('screen',2,1.25,.2,'prop')
        t['surface_materials']['screen']='black';t['object_ledger']['screen']={'p':[1.25,0,2]}
        r=run(x);m=r['front_labels']==r['surface_ids'].index('screen')
        self.assertTrue(m.any());self.assertTrue(r['unknown_foreground'][m].all())
        self.assertFalse(r['prop_rgba']['crate'][m].any())
        self.assertFalse(r['rgba'][m].any())
    def test_missing_face(self):
        x=sample();r=run(x,[])
        self.assertTrue(r['unknown_foreground'].any())
        self.assertFalse(r['rgba'][r['unknown_foreground']].any())
    def test_stale(self):
        x=sample();d=x[-1];d['rgba'][d['mask'],0]=4
        with self.assertRaisesRegex(ValueError,'changed source'):run(x)
    def test_source_mask_occluded(self):
        L,s,t,p,o,b,d=sample()
        m=d['mask'].copy();m[0,0]=True; a=d['rgba'].copy();a[0,0]=[2,3,4,255]
        with self.assertRaisesRegex(ValueError,'ownership'):E.observe(L,s,'crate',a,m)
    def test_material_change(self):
        x=sample();x[2]['surface_materials']['crate']='changed'
        self.assertTrue(run(x)['unknown_foreground'].any())
    def test_geometry_change(self):
        x=sample();x[0].cur['crate']=plane('crate',3,1.25,.6,'prop')
        self.assertTrue(run(x)['unknown_foreground'].any())
    def test_foreign_identity(self):
        x=sample();x[0].cur['crate']['object']='new'
        with self.assertRaisesRegex(ValueError,'identity'):run(x)
    def test_shadow_and_actors_separate(self):
        x=sample()
        light=dict(toward_world=[0,0,1],receivers=['back'],casters={'back':'opaque','crate':'opaque'},opacity_u8=50)
        r=run(x,light=light,actors=('unobserved-actor',))
        self.assertTrue(r['shadow_geometry']['unknown'].any())
        self.assertEqual(r['unsupported_actors'],['unobserved-actor'])
        self.assertFalse(r['production_eligible'])
    def test_conflicting_source_views(self):
        x=sample();L,s,t,p,o,b,d=x
        e=copy.deepcopy(d);e['rgba'][e['mask'],0]^=255
        e['receipt']=E.observe(L,s,'crate',e['rgba'],e['mask'])
        r=run(x,[e,d])
        self.assertTrue(r['prop_source_conflicts']['crate'].any())
        self.assertTrue(r['unknown_foreground'][d['mask']].all())
        self.assertFalse(r['rgba'][d['mask']].any())
    def test_tie(self):
        x=sample();L,s,t,p,o,b,d=x
        L.cur['twin']=copy.deepcopy(L.cur['crate']);t['surface_materials']['twin']='red'
        r=run(x);self.assertTrue(r['ambiguous'].any())
        self.assertFalse(r['rgba'][r['ambiguous']].any())
if __name__=='__main__':unittest.main()
