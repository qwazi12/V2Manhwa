"""Pure original numeric receiver fixtures; no generated images."""
import sys,unittest,copy
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from finish import background_projection_preflight as P,background_observation as V
from world import background_plan as B

def camera(w,h,x=0):
    K=np.array([[20.,0,w/2],[0,20.,h/2],[0,0,1.]])
    return B.projection(np.c_[K,-K@np.array([x,0,0])].tolist(),w,h)
def plane(name,z,x=0,size=8,role='set-static'):
    p=np.array([x,0,z]);poly=np.array([[-size,-size,0],[size,-size,0],[size,size,0],[-size,size,0]])+p
    return dict(world=poly,normal=np.array([0.,0,1]),role=role,object=name,R=np.eye(3),p=p)
class Layout:
    def __init__(self,other=False,w=16,h=12):
        self.w=w;self.h=h;self.shotloc={'a':{'location':'loc'},'b':{'location':'loc'}}
        self.locations={'loc':{'sky':None}}
        self.cams={'a':{0:camera(w,h)},'b':{1:camera(w,h,1.25)}}
        self.old={'back':plane('back',5,0,2 if other else 8)}
        self.cur=copy.deepcopy(self.old)
    def geometry(self,loc,i):return self.old if i==0 else self.cur
def case(L,s='a',i=0):
    old=V.rays(L,'a',0)
    f=dict(shot=s,i=i,frame=i,location='loc',state={'id':'clear'},camera_matrix=L.cams[s][i][0].tolist(),surface_materials={'back':'wood'},palette={'wood':[10,20,30]},object_ledger={'back':{'p':[0,0,5]}},no_surface_objects=[])
    pl={'one':dict(location='loc',state='clear',surfaces=['back'])}
    ob={'one':(old,np.where(old['tie'],-1,old['labels']),True)}
    return f,pl,ob
class Tests(unittest.TestCase):
    def test_identity(self):
        L=Layout();f,p,o=case(L);r=P.registration(L,f,p,o)
        np.testing.assert_array_equal(r['texel'],np.arange(L.w*L.h).reshape(L.h,L.w))
        self.assertTrue(np.all(r['which']==0))
        self.assertEqual(P.summary(L,f,p,o)['unknown'],0)
    def test_camera_shift(self):
        L=Layout();f,p,o=case(L,'b',1);r=P.registration(L,f,p,o)
        # World x offset1.25 at metric depth5 and f20 => source x+5.
        expected=np.arange(L.w*L.h).reshape(L.h,L.w)+5
        expected[:,-5:]=-1
        np.testing.assert_array_equal(r['texel'],expected)
        self.assertEqual(P.summary(L,f,p,o)['known'],(L.w-5)*L.h)
    def test_occluded(self):
        L=Layout();L.old['screen']=plane('screen',3,0,8)
        f,p,o=case(L,'b',1);r=P.registration(L,f,p,o)
        self.assertTrue(np.all(r['which']<0))
    def test_missing_and_state(self):
        L=Layout();f,p,o=case(L)
        self.assertEqual(P.summary(L,f,p,{})['known'],0)
        p['one']['state']='rain';self.assertEqual(P.summary(L,f,p,o)['known'],0)
    def test_wrong_mask(self):
        L=Layout();f,p,o=case(L)
        g,m,v=o['one'];m[0,0]=-1
        q=P.registration(L,f,p,o);self.assertEqual(q['texel'][0,0],-1)
        self.assertEqual(P.summary(L,f,p,o)['unknown'],1)
    def test_stable_choice(self):
        L=Layout();f,p,o=case(L);p['zero']=p['one'];o['zero']=o['one']
        q=P.registration(L,f,p,o);self.assertEqual(q['plate_ids'],['one','zero'])
        self.assertTrue((q['which']==0).all())
    def test_prop_depth_separate(self):
        L=Layout();L.cur['crate']=plane('crate',3,1.25,.5,'prop')
        f,p,o=case(L,'b',1);q=P.registration(L,f,p,o);g=q['geometry']
        self.assertTrue(np.any(g['front']==g['ids'].index('crate')))
        self.assertFalse(np.any(g['labels']==g['ids'].index('crate')))
        self.assertGreater(P.summary(L,f,p,o)['known'],0)
    def test_tied_receiver(self):
        L=Layout();L.cur['twin']=plane('twin',5,0,8)
        f,p,o=case(L,'b',1);self.assertEqual(P.summary(L,f,p,o)['known'],0)
    def test_foreign_identity(self):
        L=Layout();L.cur['back']['object']='foreign'
        f,p,o=case(L,'b',1)
        with self.assertRaisesRegex(ValueError,'receiver identity'):P.registration(L,f,p,o)
    def test_scalar_independent(self):
        for L in [Layout(),Layout(True,21,13)]:
            f,p,o=case(L,'b',1);r=P.registration(L,f,p,o)
            for y,x in np.ndindex((L.h,L.w)):
                cam=L.cams['b'][1];hits=B.hits(cam,x+.5,y+.5,L.cur,background_only=True)
                uv=None
                if hits and not B.depth_tie(hits):
                    uv=B.guide_pixel(p['one']|{'id':'one'},L,'back',hits[0][2],L.cur,B.ray(cam,x+.5,y+.5),{'one':(L.cams['a'][0],L.old)})
                if uv is None:want=-1
                else:
                    xx,yy=map(int,uv)
                    want=yy*L.w+xx if o['one'][1][yy,xx]>=0 else -1
                self.assertEqual(r['texel'][y,x],want)
if __name__=='__main__':unittest.main()
