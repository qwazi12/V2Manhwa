"""Pure numeric original receiver/capsule tests, no media files."""
import sys,unittest,copy
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import actor_shadow as A
from regress.environment_frame_plan import work
from finish import production_cels as PC,background_observation as V
class Test(unittest.TestCase):
    def test_ray_segment_analytic(self):
        p=np.array([[0,0,0],[2,0,0],[1,0,0],[0,2,0]],float);d=np.array([0.,0.,1.]);a=np.array([0.,-1.,3.]);b=np.array([0.,1.,3.])
        np.testing.assert_allclose(A.distances(p,d,a,b,10),[0,2,1,1])
        np.testing.assert_allclose(A.distances(p,d,a,b,1),[2,np.sqrt(8),np.sqrt(5),np.sqrt(5)])
        hit,edge=A.capsule_hits(p,d,a,b,1.,10)
        np.testing.assert_array_equal(hit,[1,0,0,0]);np.testing.assert_array_equal(edge,[0,0,1,1])
    def test_independent_scalar_capsule_rays(self):
        # Compare the vectorized ray-cylinder distance to the existing
        # independent quadratic native guide hit implementation.
        rng=np.random.default_rng(8)
        for _ in range(60):
            a=rng.normal(size=3);b=rng.normal(size=3);o=rng.normal(size=3)*3;d=rng.normal(size=3);d/=np.linalg.norm(d)
            r=.4
            # Test away from start-inside/tangent and bound at far plane.
            dist=A.distances(o[None,:],d,a,b,100)[0]
            hit,edge=A.capsule_hits(o[None,:],d,a,b,r,100)
            scalar=A.NG.capsule_hit(o,d,a,b,r)
            if not edge[0]:self.assertEqual(bool(hit[0]),scalar is not None)
    def test_parallel_and_sphere(self):
        p=np.array([[0,0,0],[1,0,0]],float);d=np.array([0.,0.,1.]);a=np.array([0.,0.,2.]);b=np.array([0.,0.,3.])
        np.testing.assert_allclose(A.distances(p,d,a,b,4),[0,1])
        np.testing.assert_allclose(A.distances(p,d,a,a,1),[1,np.sqrt(2)])
    def test_contact_uncertainty(self):
        p=np.array([[0,0,0]],float);a=np.array([0.,0.,1.])
        h,e=A.capsule_hits(p,np.array([0.,0.,1.]),a,a,1.,4)
        self.assertFalse(h[0]);self.assertTrue(e[0])
    def test_two_layouts(self):
        for other in (False,True):
            L,f,p,light,mp,env=work(other)
            g=V.rays(L,f['shot'],f['i']);v=np.asarray(light['toward_world'])
            j=g['ids'].index('wallface');valid=(g['labels']==j)&env['background_known']&~g['tie']
            self.assertTrue(valid.any())
            y,x=np.argwhere(valid)[len(np.argwhere(valid))//2];point=g['cam'][1]+g['dirs'][y,x]*g['depth'][y,x]
            a=point+v*.7;body={'person.torso':('person',a,a+np.array([0,.25,0]),.2)}
            m,parts=A.geometry(g,env['background_known'],light,body)
            self.assertTrue(m['body_hit'][y,x]);self.assertTrue(parts['person.torso'][y,x])
            self.assertFalse(np.any(m['visible_proxy_candidate']&m['static_blocked']))
            self.assertFalse(np.any(m['visible_proxy_candidate']&m['source_unknown']))
            unknown=env['background_known'].copy();unknown[y,x]=False
            m2,_=A.geometry(g,unknown,light,body);self.assertTrue(m2['source_unknown'][y,x]);self.assertFalse(m2['visible_proxy_candidate'][y,x])
            # Same actor, moving physically away along x, no baked shadow.
            moved={k:(z,a+np.array([100,0,0]),b+np.array([100,0,0]),r) for k,(z,a,b,r) in body.items()}
            m3,_=A.geometry(g,env['background_known'],light,moved);self.assertFalse(m3['body_hit'].any())
    def test_pose_and_presence(self):
        J={'a':[0,0,1],'b':[0,1,1]};M=dict(skeletons={'p':{}},samples=[dict(actors={'p':{'joints':J}})])
        f=dict(i=0,shot='s',physical_actors={'p':dict(present=True,joints={k:dict(world_m=x) for k,x in J.items()},parts=[dict(id='p.torso',a_m=J['a'],b_m=J['b'],radius_m=.2)])},drawing_actors={'p':{'drawn_i':0}})
        caps,held=A.capsules(f,M,0);self.assertEqual(set(caps),{'p.torso'});self.assertEqual(held,{'p':0})
        bad=copy.deepcopy(f);bad['physical_actors']['p']['parts'][0]['b_m']=[0,1,2]
        with self.assertRaises(PC.Invalid):A.capsules(bad,M,0)
        bad=copy.deepcopy(f);bad['physical_actors']={}
        with self.assertRaises(PC.Invalid):A.capsules(bad,M,0)
        with self.assertRaises(PC.Invalid):A.capsules(f,dict(M,presence={'p':[dict(state='absent',i=[0,0])]}),0)
    def test_foreign_material(self):
        L,f,p,light,mp,env=work();g=V.rays(L,f['shot'],f['i']);light['casters'].pop('cartface')
        with self.assertRaises(PC.Invalid):A.geometry(g,env['background_known'],light,{})
if __name__=='__main__':unittest.main()
