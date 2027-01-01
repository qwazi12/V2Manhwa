"""Pure tiny numeric arrays; no output media or generation."""
import sys,unittest,copy
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import planar_shadow as S,background_observation as V
from world import background_plan as B
from regress.background_projection_preflight import Layout,plane

def fixture(with_prop=True):
    L=Layout();b=plane('back',5,0,8);b['world']=b['world'][::-1];b['normal']=-b['normal']
    L.old={'back':b}
    if with_prop:L.old['crate']=plane('crate',3,0,.45,'prop')
    g=V.rays(L,'a',0);known=np.ones(g['labels'].shape,bool)
    return L,g,known
def run(g,k,d=None,actors=(),cas=None):
    direction=np.array([.6,0,-.8]) if d is None else np.asarray(d,float)
    return S.shadow_geometry(g,k,direction,['back'],cas or {i:'opaque' for i in g['geometry']},actors)
class Tests(unittest.TestCase):
    def test_no_blocker(self):
        _,g,k=fixture(False);r=run(g,k)
        self.assertTrue(r['lit'].all());self.assertFalse(r['shadow'].any() or r['unknown'].any())
    def test_shadow_and_foreground(self):
        _,g,k=fixture();r=run(g,k)
        self.assertTrue(r['shadow'].any());self.assertTrue(r['lit'].any())
        # Light ray from shadowed receiver points goes through finite crate.
        y,x=np.where(r['shadow']);q=g['cam'][1]+g['dirs'][y,x]*g['depth'][y,x,None]
        at=q+(q[:,2]-3)[:,None]/.8*np.array([.6,0,-.8])
        self.assertTrue(np.all(np.abs(at[:,:2])<.45))
        matte=S.illustrative_matte(r,91)
        self.assertTrue(np.all(matte[:,:,3][~r['visible_receiver']]==0));self.assertTrue(np.any(matte[:,:,3]==91))
    def test_camera_depth_occlusion(self):
        _,g,k=fixture();r=run(g,k,[0,0,-1])
        self.assertTrue(np.any(r['shadow']&~r['visible_receiver']))
        self.assertFalse(S.illustrative_matte(r,100).any())
    def test_unsupported_actors(self):
        _,g,k=fixture();r=run(g,k,actors=['actor'])
        self.assertFalse(r['lit'].any());self.assertTrue(r['unknown'].any())
        self.assertTrue(r['shadow'].any()) # independent opaque blocker sufficient
    def test_opaque_vs_unknown(self):
        _,g,k=fixture();r=run(g,k,cas={'back':'opaque','crate':'unknown'})
        self.assertFalse(r['shadow'].any());self.assertTrue(r['unknown'].any())
        r=run(g,k,cas={'back':'opaque','crate':'nonblocking'})
        self.assertTrue(r['lit'].all())
    def test_unknown_receiver(self):
        _,g,k=fixture(False);k[0,0]=False;r=run(g,k)
        self.assertTrue(r['unknown'][0,0]);self.assertFalse(r['lit'][0,0])
    def test_wrong_direction(self):
        _,g,k=fixture();r=run(g,k,[0,0,1]);self.assertTrue(r['unknown'].all())
        with self.assertRaisesRegex(ValueError,'vector'):run(g,k,[0,0,-2])
    def test_geometry_tamper(self):
        _,g,k=fixture();g['geometry']['crate']['normal']*=-1
        with self.assertRaisesRegex(ValueError,'normal differs'):run(g,k)
    def test_finite_edge(self):
        q=np.array([[.45,0,5],[0,0,5],[.46,0,5]])
        poly=plane('crate',3,0,.45)['world']
        hit,edge=S.hard_hits(q,np.array([0,0,-1]),poly,np.array([0.,0,1.]))
        np.testing.assert_array_equal(hit,[False,True,False]);np.testing.assert_array_equal(edge,[True,False,False])
    def test_finite_near_parallel_moving_set(self):
        # Distinct vertical shutter and overhead panel orientations; exact
        # finite numeric positions, not source art or measured light. A tiny
        # angular component still reaches a finite interior at positive t.
        for normal_axis,eps,distance in ((0,1e-8,20.),(1,5e-8,16.)):
            L=Layout(w=1,h=1);receiver=plane('back',5,0,8)
            receiver['world']=receiver['world'][::-1];receiver['normal']=-receiver['normal']
            light=np.array([0.,0.,-1.]);light[normal_axis]=eps;light/=np.linalg.norm(light)
            origin=np.array([0.,0.,5.]);center=origin+distance*light
            tangent=1-normal_axis;u=np.eye(3)[tangent];v=np.array([0.,0.,1.])
            poly=np.array([center-u-v,center+u-v,center+u+v,center-u+v])
            poly,n=B.polygon(poly.tolist(),'moving-caster')
            caster=dict(world=poly,normal=n,role='set-dynamic',object='moving-caster',R=np.eye(3),p=center)
            L.old={'back':receiver,'moving-caster':caster}
            den=float(n@light);num=float(n@(poly[0]-origin))
            self.assertTrue(0<abs(den)<=S.EPS and abs(num)>S.EPS)
            t=num/den;hit=origin+t*light
            self.assertAlmostEqual(t,distance);self.assertTrue(B.inside(poly,n,hit))
            g=V.rays(L,'a',0);known=np.ones(g['labels'].shape,bool)
            r=run(g,known,light)
            self.assertTrue(r['unknown'][0,0]);self.assertFalse(r['lit'][0,0]);self.assertFalse(r['shadow'][0,0])
            # Move the same source caster away transversely, retaining
            # receiver/light/state and identity. Its finite bounding sphere
            # now proves the positive ray disjoint, so no stale shadow.
            offset=4*u;caster['world']=poly+offset;caster['p']=center+offset
            g=V.rays(L,'a',0);r=run(g,known,light)
            self.assertTrue(r['lit'][0,0]);self.assertFalse(r['unknown'][0,0])
            self.assertFalse(B.inside(caster['world'],n,hit))
            # Exactly parallel coplanar rays: off-plane and distant finite
            # polygon are clear; actually intersecting finite bound is held.
            parallel=np.array([0.,0.,-1.]);shift=np.eye(3)[normal_axis]*(-center[normal_axis])
            cp=poly+shift;normal=n
            points=np.array([origin,origin+4*u,origin+2*np.eye(3)[normal_axis]])
            blocked,uncertain=S.hard_hits(points,parallel,cp,normal)
            np.testing.assert_array_equal(blocked,[False]*3);np.testing.assert_array_equal(uncertain,[True,False,False])
    def test_exact_declaration(self):
        L,g,k=fixture()
        f=dict(frame=0,shot='a',i=0,location='loc',state={'id':'x'},camera_matrix=L.cams['a'][0][0].tolist(),object_ledger={})
        d=dict(format=S.KIND,**{k:f[k] for k in ('frame','shot','i','location','state')},
            camera_sha256=B.digest(f['camera_matrix']),world_sha256=B.digest(f['object_ledger']),geometry_sha256=S.geometry_sha(g['geometry']),
            actor_ids=['a'],unsupported_actors=['a'],light=dict(kind='directional-hard',toward_world=[0,0,-1],source_ref=dict(id='light',kind='data',version=1,fp='1'*64,sha256='2'*64),opacity_u8=91),receivers=['back'],casters={i:'opaque' for i in g['geometry']},authority='AUTHOR_DECLARED_DIRECTIONAL_LIGHT_CANDIDATE')
        S.declaration(d,f,g['geometry'],['a'])
        evidence=dict(format='directional-light-evidence-1',location=d['location'],state=d['state'],basis='rh-yup-m',kind=d['light']['kind'],toward_world=d['light']['toward_world'],opacity_u8=d['light']['opacity_u8'],provenance=dict(kind='AUTHOR_INFERRED',source_ref=d['light']['source_ref']),authority='AUTHOR_DECLARED_NOT_PHYSICAL_APPROVAL')
        S.light_record(d,evidence)
        with self.assertRaisesRegex(ValueError,'vector/strength'):S.light_record(d,dict(evidence,toward_world=[0,1,0]))
        for k,v in [('i',1),('camera_sha256','x'),('unsupported_actors',[]),('casters',{'back':'opaque'})]:
            bad=dict(d);bad[k]=v
            with self.assertRaises(ValueError):S.declaration(bad,f,g['geometry'],['a'])
if __name__=='__main__':unittest.main()
