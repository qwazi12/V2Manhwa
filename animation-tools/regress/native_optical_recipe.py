"""Pure numerical rays and receiver commitments. No RGBA buffer or media."""
import sys,unittest,copy
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import native_optical_recipe as R
from finish import production_cels as PC
from studio import media_authority as MA
def cam():
    return dict(M=np.array([[2,0,2,0],[0,2,2,0],[0,0,1,0]],float),eye=np.zeros(3),d=np.array([0,0,1.]))
def receiver(shape,near=10):
    return dict(active=np.ones(shape,bool),known=np.ones(shape,bool),opaque=np.ones(shape,bool),near=np.full(shape,float(near)),far=np.full(shape,float(near)))
def geometry(rows):
    return dict(authority='FINITE_EFFECT_RASTER_RECIPE_METADATA_ONLY',production_eligible=False,raster_authorized=False,rows=rows,holds=['author-created optical geometry only'])
def row(id,g,c,size):
    return dict(id=id,geometry=g,projection=R.NEG.bounds(g,c,size),style_sha256='a'*64,rgba_u8=[30,40,50,100])
class Test(unittest.TestCase):
    def test_sphere_capsule_and_quad_analytic(self):
        o=np.zeros(3);d=np.array([[0,0,1.],[1,0,0.]])
        for g,near,far in [(dict(primitive='sphere',centers_m=[[0,0,3]],radius_m=1),2,4),(dict(primitive='capsule',centers_m=[[0,0,3],[0,0,5]],radius_m=1),2,6),(dict(primitive='finite-quad',vertices_m=[[-1,-1,3],[1,-1,3],[1,1,3],[-1,1,3]]),3,3)]:
            z=R.intervals(o,d,g);self.assertTrue(z['hit'][0]);self.assertFalse(z['hit'][1]);self.assertAlmostEqual(z['near'][0],near);self.assertAlmostEqual(z['far'][0],far)
    def test_independent_native_capsule_near(self):
        rng=np.random.default_rng(17);o=np.zeros(3)
        for _ in range(60):
            a=rng.normal(size=3)+[0,0,4];b=a+rng.normal(size=3);r=.7;d=rng.normal(size=3);d/=np.linalg.norm(d)
            z=R.intervals(o,d[None,:],dict(primitive='capsule',centers_m=[a.tolist(),b.tolist()],radius_m=r))
            hit=R.ASG.NG.capsule_hit(o,d,a,b,r)
            if not z['unknown'][0]:
                self.assertEqual(bool(z['hit'][0]),hit is not None)
                if hit is not None:self.assertAlmostEqual(z['near'][0],hit,places=6)
    def test_two_layouts_and_unknown(self):
        c=cam();size=[4,4];shape=(4,4);known=np.ones(shape,bool)
        for g in [dict(primitive='sphere',centers_m=[[0,0,3]],radius_m=1.1),dict(primitive='finite-quad',vertices_m=[[-1.5,-1.5,3],[1.5,-1.5,3],[1.5,1.5,3],[-1.5,1.5,3]])]:
            doc=geometry([row('x',g,c,size)])
            r=R.make(doc,c,size,{R.O.BACKGROUND:receiver(shape)},known,unknown_actor_coverage=False);p=r['rows'][0]['support'];self.assertGreater(p['front_candidate']['pixels'],0);self.assertEqual(p['withheld']['pixels'],0)
            r=R.make(doc,c,size,{R.O.BACKGROUND:receiver(shape,1)},known,unknown_actor_coverage=False);p=r['rows'][0]['support'];self.assertGreater(p['hidden']['pixels'],0);self.assertEqual(p['front_candidate']['pixels'],0)
            r=R.make(doc,c,size,{R.O.BACKGROUND:receiver(shape)},known,unknown_actor_coverage=True);p=r['rows'][0]['support'];self.assertEqual(p['withheld']['pixels'],p['proxy_hit']['pixels']);self.assertEqual(p['front_candidate']['pixels'],0)
            known2=known.copy();known2[:]=False;r=R.make(doc,c,size,{R.O.BACKGROUND:receiver(shape)},known2,unknown_actor_coverage=False);self.assertEqual(r['rows'][0]['support']['front_candidate']['pixels'],0)
    def test_effect_overlap_and_wrong_camera(self):
        c=cam();size=[4,4];shape=(4,4);g=dict(primitive='sphere',centers_m=[[0,0,3]],radius_m=1.2)
        doc=geometry([row('a',g,c,size),row('b',g,c,size)])
        r=R.make(doc,c,size,{R.O.BACKGROUND:receiver(shape)},np.ones(shape,bool),unknown_actor_coverage=False)
        self.assertGreater(r['effect_overlap_unknown_pixels'],0)
        self.assertTrue(all(x['support']['front_candidate']['pixels']==0 for x in r['rows']))
        bad=copy.deepcopy(doc);bad['rows'][0]['projection']['depth_m'][0]-=.1
        with self.assertRaises(PC.Invalid):R.make(bad,c,size,{R.O.BACKGROUND:receiver(shape)},np.ones(shape,bool),unknown_actor_coverage=False)
    def test_ordered_two_rank_recipe(self):
        c=cam();size=[4,4];shape=(4,4)
        a=dict(primitive='sphere',centers_m=[[0,0,3]],radius_m=1.2);b=dict(primitive='sphere',centers_m=[[0,0,7]],radius_m=2.5)
        doc=geometry([row('near',a,c,size),row('far',b,c,size)])
        r=R.make(doc,c,size,{R.O.BACKGROUND:receiver(shape)},np.ones(shape,bool),unknown_actor_coverage=False)
        self.assertEqual(r['effect_overlap_unknown_pixels'],0)
        self.assertTrue(any(x['id']=='near' and x['rank_from_far']==1 for x in r['rank_recipe']))
        self.assertTrue(any(x['id']=='far' and x['rank_from_far']==0 for x in r['rank_recipe']))
    def test_declaration_and_stage_refusal(self):
        o=dict(id='candidate',kind=R.KIND,path='native-optical-recipes/candidate-24-0.json',shot='s',frames=[0,0],fps=24)
        self.assertEqual(R.declaration(o),o)
        with self.assertRaises(PC.Invalid):R.declaration(dict(o,fps=48))
        with self.assertRaises(PC.Invalid):R.stage(None,None,None,[],[],None,o)
        with self.assertRaises(MA.Refused):R.stage(None,None,None,[],[],None,o,approved_media=True)
    def test_tangent_and_origin_inside(self):
        o=np.zeros(3);d=np.array([[0,0,1.]])
        z=R.intervals(o,d,dict(primitive='sphere',centers_m=[[0,0,0]],radius_m=1));self.assertTrue(z['unknown'][0])
        z=R.intervals(o,d,dict(primitive='capsule',centers_m=[[1,0,3],[1,0,5]],radius_m=1));self.assertTrue(z['unknown'][0])
    def test_no_registered_access_without_owner(self):
        from unittest.mock import patch
        with patch.object(R.CW,'selected_tree') as worker,patch.object(R.N,'inputs') as n:
            with self.assertRaises(MA.Refused):R.authorized_prepare(None,None,None,[],[],{})
            worker.assert_not_called();n.assert_not_called()
    def test_actual_route_scope(self):
        from studio import run as RUN,department_graph as D,studio_app as APP,lineage as L,policy as P,gateset as G,registry as REG
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            ids=['request','geometry','noc','environment'];roles=['renderrequest','native-effect-geometry','native-occlusion-observation','environment-rank-layer-plan']
            p=dict(name='original',fps=24,stages=[dict(id=i,department='planning',diagnostic=True,run=['{py}','motion/worker.py'],makes=[dict(id=i,kind=k,path=i+'.json')]) for i,k in zip(ids,roles)])
            r=dict(id='recipe',mode=R.MODE,needs=ids,inputs=ids,params=dict(output_id='recipe',shot='s',i=0,fps=24))
            q=D.extend(p,[r],Path(tmp))['project'];st=q['stages'][-1];o=st['makes'][0]
            self.assertEqual(RUN.coordinator_mode(st),R.MODE);self.assertTrue(RUN.media_stage(st))
            self.assertEqual(MA.roster(q,['recipe'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],R.MODE)
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[st]})
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=False))
            with self.assertRaises(ValueError):D.extend(p,[dict(r,inputs=ids[::-1])],Path(tmp))
            with self.assertRaises(MA.Refused):RUN.coordinator_call(R.MODE,None,q,ids,[],None,declared=o,approved_media=True)
            with self.assertRaises(ValueError):RUN.coordinator_call(R.MODE,None,q,ids,[],None,declared=o)
            w=dict(format=R.RULES,mode=R.MODE,must_register_draft=True,production_eligible=False,authority='PRIVATE_FINITE_OPTICAL_RECIPE_METADATA_ONLY',scope=dict(rate='24',shot='s',frames=[0,0]),selected=[dict(id=i,kind=k) for i,k in zip(ids,roles)],output={k:o[k] for k in ('id','kind','path')}|{'sha256':'a'*64})
            f={o['path']:{'sha256':'a'*64}};self.assertTrue(L.environment_matches(st,w,f));self.assertFalse(L.environment_matches(st,dict(w,selected=w['selected'][::-1]),f))
            self.assertEqual(G.ROUTES[R.KIND]['native-optical-recipe'][0],R.gate);self.assertEqual(P.POLICY['gates'][R.KIND]['rank-consumer'],'not-built')
            for z in R.REGISTRY:self.assertFalse(REG.checker_problem(z))
    def test_registered_no_scope(self):
        from manifest import Manifest
        from gateset import Ctx
        from studio import gateset as G,policy as P
        from world import background_gate as BG
        import tempfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);f=p/'recipe.json';f.write_text('{}');m=Manifest(p/'manifest.json',project='fixture');m.register('recipe',R.KIND,f.name,draft=True,shot='s',frames=[0,0])
            c=Ctx(ROOT,dict(name='fixture',stages=[]),f,m=m,id='recipe')
            with patch.object(BG,'closure') as closure,patch.object(R.N,'inputs') as receiver:
                r=G.run_gates(m,'recipe',P.POLICY,c);self.assertEqual(r['native-optical-recipe'],'NEEDS REVIEW')
                closure.assert_not_called();receiver.assert_not_called()
            self.assertEqual(m.verdict('recipe','native-optical-recipe',R.RULES)['verdict'],'NEEDS REVIEW')
if __name__=='__main__':unittest.main()
