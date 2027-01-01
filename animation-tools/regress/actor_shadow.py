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
    def test_two_registered_intervening_materials_remain_camera_unknown(self):
        import tempfile
        from regress.f_environment_prop_set_state import Tests as Fixture
        for k,kind in ((0,'unknown'),(1,'nonblocking')):
            with self.subTest(scene=k),tempfile.TemporaryDirectory() as tmp:
                L,sid=Fixture().native(Path(tmp),k,False)
                g=V.rays(L,'first',0)
                front=g['front']==g['ids'].index(sid)
                known=(g['labels']>=0)&~g['tie']&np.isfinite(g['depth'])
                overlap=known&front
                self.assertTrue(overlap.any())
                y,x=np.argwhere(overlap)[len(np.argwhere(overlap))//2]
                receiver=g['ids'][g['labels'][y,x]]
                self.assertNotEqual(receiver,sid)
                v=np.array([0.,0.,1.]);p=g['cam'][1]+g['dirs'][y,x]*g['depth'][y,x]
                body={'actor.torso':('actor',p+.7*v,p+.7*v+np.array([0,.1,0]),.08)}
                light=dict(toward_world=v.tolist(),receivers=[receiver],casters={i:dict(opacity='opaque',material=L.mat[i]) for i in g['geometry']})
                before,_=A.geometry(g,known,light,body)
                self.assertFalse(before['camera_material_unknown'].any())
                light['casters'][sid]['opacity']=kind
                held,_=A.geometry(g,known,light,body)
                expected=overlap&(g['labels']==g['ids'].index(receiver))
                np.testing.assert_array_equal(held['camera_material_unknown'],expected)
                self.assertTrue(held['camera_unknown'][expected].all())
                self.assertFalse(held['camera_visible_world'][expected].any())
                self.assertFalse(held['visible_proxy_candidate'][expected].any())
                np.testing.assert_array_equal(held['camera_visible_world'],before['camera_visible_world'])
                np.testing.assert_array_equal(held['camera_unknown']&~expected,before['camera_unknown']&~expected)
                # No invented capsule or opacity/physical authority.
                np.testing.assert_array_equal(held['body_hit'],before['body_hit'])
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
        L,f,p,light,mp,env=work();g=V.rays(L,f['shot'],f['i']);light['receivers']=['cartface']
        with self.assertRaises(PC.Invalid):A.geometry(g,env['background_known'],light,{})
    def route(self):
        from studio import run as RUN
        return dict(id='shadow',diagnostic=True,department='lighting',inputs=['request','env','guide'],run=['{py}',RUN.ACTOR_SHADOW_WORKER,A.KIND],makes=[dict(id='shadow',kind=A.KIND,path=A.path_for('shadow','24',0),shot='s',frames=[0,0],fps=24)])
    def test_route_and_receipt(self):
        from studio import run as RUN,studio_app as APP,lineage as L
        s=self.route();self.assertEqual(RUN.coordinator_mode(s),A.KIND);self.assertFalse(RUN.media_stage(s));self.assertTrue(APP.verify_data_graph({'stages':[s]}))
        o=s['makes'][0];files={o['path']:{'sha256':'a'*64}}
        w=dict(format=A.RULES,mode=A.KIND,must_register_draft=True,production_eligible=False,authority='PRIVATE_ACTOR_SHADOW_GEOMETRY_METADATA_ONLY',scope=dict(rate='24',shot='s',frames=[0,0]),selected=[dict(id=i,kind=k) for i,k in zip(s['inputs'],['renderrequest','environment-frame-plan','native-guides'])],output={k:o[k] for k in ('id','kind','path')}|{'sha256':'a'*64})
        self.assertTrue(L.environment_matches(s,w,files));self.assertFalse(L.environment_matches(s,dict(w,scope=dict(rate='48',shot='s',frames=[0,0])),files))
        with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,diagnostic=False))
        with self.assertRaises(PC.Invalid):A.declaration(dict(o,frames=[0,1]))
        with self.assertRaises(PC.Invalid):A.declaration(dict(o,fps=48))
    def test_department_scope_source(self):
        from studio import department_graph as D
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=dict(name='original numeric shadow',fps=[24,48],stages=[dict(id=i,department='planning',diagnostic=True,run=['{py}','motion/worker.py'],makes=[dict(id=i,kind=k,path=i+'.json')]) for i,k in [('request','renderrequest'),('env','environment-frame-plan'),('guide','native-guides')]])
            r=dict(id='shadow',mode=A.KIND,needs=['request','env','guide'],inputs=['request','env','guide'],params=dict(output_id='shadow',shot='s',i=0,fps=24))
            a=D.extend(p,[r],Path(tmp))['project']
            b=D.extend(a,[dict(r,id='shadow2',params=dict(output_id='shadow2',shot='s',i=0,fps=48))],Path(tmp))['project']
            self.assertNotEqual(a['stages'][-1]['makes'][0]['path'],b['stages'][-1]['makes'][0]['path'])
            with self.assertRaises(ValueError):D.extend(p,[dict(r,inputs=['request','guide','env'])],Path(tmp))
            with self.assertRaises(ValueError):D.extend(p,[dict(r,params=dict(output_id='shadow',shot='s',i=0,fps=60))],Path(tmp))
    def test_registered_missing_source(self):
        from manifest import Manifest
        from gateset import Ctx
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'shadow.json').write_text('{}')
            m=Manifest(p/'manifest.json',project='original');m.register('shadow',A.KIND,'shadow.json',shot='s',frames=[0,0],draft=True)
            c=Ctx(ROOT,dict(name='original',stages=[self.route()]),p/'shadow.json',m=m,id='shadow')
            self.assertEqual(A.gate(c)[0]['verdict'],'FAIL')
            from studio import gateset as G,policy as P
            result=G.run_gates(m,'shadow',P.POLICY,c)
            self.assertEqual(result['actor-shadow-geometry'],'FAIL')
            self.assertEqual(m.verdict('shadow','actor-shadow-geometry',A.RULES)['verdict'],'FAIL')
    def test_policy_and_no_media_dispatch(self):
        from studio import run as RUN,policy as P,gateset as G,registry as REG
        from unittest.mock import patch
        s=self.route()
        self.assertEqual(G.ROUTES[A.KIND]['actor-shadow-geometry'][0],A.gate)
        self.assertEqual(P.POLICY['gates'][A.KIND]['physical-light'],'not-built')
        self.assertEqual(P.POLICY['gates'][A.KIND]['costume-shadow'],'not-built')
        self.assertNotIn(A.KIND,P.POLICY['given'])
        for r in A.REGISTRY:self.assertFalse(REG.checker_problem(r))
        with patch.object(A,'stage',return_value={'must_register_draft':True}) as worker:
            self.assertTrue(RUN.coordinator_call(A.KIND,None,{},s['inputs'],[],None,declared=s['makes'][0])['must_register_draft'])
            self.assertFalse(worker.call_args.kwargs['code_only'])
if __name__=='__main__':unittest.main()
