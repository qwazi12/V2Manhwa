"""Two unrelated native numeric stories, explicit author style and faults.
No media files, no renderer and no real owner keys.
"""
import copy,sys,tempfile,unittest,uuid
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import native_effect_geometry as N,production_cels as PC
from regress.native_effect_work import fixture
from regress.native_raster_plan import pin
def setup(idx=0):
    f,M,A,T,W,S,P,C,size=fixture(idx);work=N.NW.frame_work(f,M,A,T,W,S,P,C,size)
    wr=pin('work',N.NW.KIND);sr=[pin('source','panel')];styles=[]
    for r in work['orders']:
        if r['status']=='RIGID_NOT_EFFECT':continue
        kind=r['kind'];mode=r['mode']
        shape='tether-capsule' if kind=='hair' else 'tether-ribbon' if mode=='tether' else 'leaf-quad' if kind=='leaf' else 'sphere'
        dims={'sphere':{'radius':.04},'tether-capsule':{'radius':.03},'tether-ribbon':{'width':.06},'leaf-quad':{'width':.03,'length':.08}}[shape]
        axes=[[1,0,0]] if shape=='tether-ribbon' else [[1,0,0],[0,1,0]] if shape=='leaf-quad' else None
        styles.append(dict(target=r['id'],kind=kind,material_source=r['source']['material_source'],visual_source=sr[0],shape=shape,dimensions_m=dims,axis_world=axes,rgba_u8=[20,30,40,190],authority='AUTHOR_CREATED_OPTICAL_DESIGN_ONLY'))
    d=dict(format=N.STYLE+'-1',work=wr,sources=sr,styles=styles,owner=None,reviewer=None,authority='AUTHOR_DECLARED_FINITE_APPEARANCE_CANDIDATE')
    return wr,sr,work,d,C,size
class Test(unittest.TestCase):
    def test_two_native_layouts(self):
        for idx in (0,1):
            w,s,work,d,c,size=setup(idx);styles=N.style_shape(d,w,work,s)
            r=N.recipe(work,styles,c,size)
            self.assertEqual({x['id'] for x in r['rows']},{x['id'] for x in work['orders']});self.assertFalse(r['raster_authorized'])
            self.assertTrue(any(x['status']=='FINITE_AUTHOR_CANDIDATE_ONLY' for x in r['rows']))
            self.assertTrue(all(x.get('projection',{}).get('status')!='APPROVED' for x in r['rows']))
    def test_missing_style_and_foreign_mat(self):
        w,s,work,d,c,size=setup();r=d['styles'].pop()
        got=N.recipe(work,N.style_shape(d,w,work,s),c,size)
        self.assertEqual(next(x for x in got['rows'] if x['id']==r['target'])['status'],'HOLD_MISSING_EXPLICIT_STYLE')
        d['styles'][0]['material_source']='invented'
        with self.assertRaises(PC.Invalid):N.style_shape(d,w,work,s)
    def test_wrong_source_and_shape(self):
        w,s,work,d,c,size=setup();bad=copy.deepcopy(d);bad['styles'][0]['visual_source']=pin('later','panel')
        with self.assertRaises(PC.Invalid):N.style_shape(bad,w,work,s)
        bad=copy.deepcopy(d);bad['styles'][0]['target']='invented'
        with self.assertRaises(PC.Invalid):N.style_shape(bad,w,work,s)
        bad=copy.deepcopy(d);bad['styles'][0]['dimensions_m']={'radius':100}
        with self.assertRaises(PC.Invalid):N.style_shape(bad,w,work,s)
    def test_explicit_shape_bounds(self):
        cam={'M':np.array([[2,0,10,0],[0,2,10,0],[0,0,1,0]],float)}
        g=dict(primitive='sphere',centers_m=[[0,0,2]],radius_m=.5)
        b=N.bounds(g,cam,[20,20]);self.assertEqual(b['status'],'FINITE_CANDIDATE_OCCLUSION_HOLD');self.assertEqual(b['depth_m'],[1.5,2.5])
        g['centers_m']=[[0,0,.4]];self.assertEqual(N.bounds(g,cam,[20,20])['status'],'HOLD_NEAR_PLANE_INTERSECTION')
        r=dict(shape='tether-ribbon',dimensions_m={'width':.1},axis_world=[[1,0,0]])
        self.assertIsNone(N.finite_shape(r,[[0,0,0],[1,0,0]],[[0,0,0],[0,0,0]]))
    def test_weighted_rain_material_and_direction(self):
        w,s,work,d,c,size=setup();work['precipitation']=dict(source_event_schedule=[dict(event='rain',verb='rain')],weighted_parcels=[dict(id='rain:0:0',source_event='rain',born_i=0,mass_kg=.01,position_m=[0,1,0],velocity_mps=[0,-1,0],projected_center={})])
        d['styles'].append(dict(target='rain',kind='rain',material_source='water author',visual_source=s[0],shape='velocity-capsule',dimensions_m={'radius':.01,'length':.04},axis_world=None,rgba_u8=[10,20,30,90],authority='AUTHOR_CREATED_OPTICAL_DESIGN_ONLY'))
        with self.assertRaises(PC.Invalid):N.style_shape(d,w,work,s,rain_material_source='different')
        z=N.recipe(work,N.style_shape(d,w,work,s,rain_material_source='water author'),c,size)
        r=next(x for x in z['rows'] if x['id']=='rain:0:0')
        self.assertAlmostEqual(r['geometry']['centers_m'][1][1],1.04);self.assertTrue(r['source']['weighted_parcel_not_drop_count'])
    def test_signatures_content_and_role(self):
        from regress import keys
        from manifest import Manifest
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);trust,people=keys.make(p/'keys',{'owner':'owner','reviewer':'reviewer'});out=p/'out';out.mkdir();m=Manifest(out/'manifest.json',project='original',trust=trust);(out/'work.json').write_text('{}');m.register('work',N.NW.KIND,'work.json',draft=True)
            _,_,work,d,_,_=setup();a=m.d['artifacts']['work'];d['work']=PC.pin(a)
            for role in ('owner','reviewer'):
                k=people[role];f=N.style_facts(m.project,d,a,role);f.update(signer=k.principal,key_id=k.id,event='fixture-'+uuid.uuid4().hex,time='2000-01-01T00:00:00Z');d[role]=dict(f,sig=k.sign(N.SG.canon(f)))
            N.verify_signatures(m,d,a)
            from studio import gateset as G,policy as P
            f=out/'intent.json';f.write_bytes(N.B.canon(d));m.register('intent',N.INTENT,'intent.json')
            c=G.Ctx(ROOT,dict(name='original',stages=[]),f,m=m,id='intent')
            self.assertEqual(G.run_gates(m,'intent',P.POLICY,c)['effect-style-intent'],'PASS') # structure, actual signature checked above only against fixture work
            d['styles'][0]['rgba_u8'][3]-=1
            with self.assertRaises(PC.Invalid):N.verify_signatures(m,d,a)
    def test_future_scope_refusal(self):
        from studio import media_authority as MA
        with self.assertRaises(MA.Refused):N.future_raster(None,None,{})
    def test_exact_metadata_routes(self):
        from studio import run as R,department_graph as D,studio_app as APP,lineage as L,policy as P,gateset as G,registry as REG
        for mode in (N.STYLE,N.KIND):
            worker,dept,os=D.declaration(mode,'candidate',dict(output_id='candidate',shot='s',i=8,fps=24))
            o=os[0];ids=['work','intent' if mode==N.STYLE else 'style','source']
            st=dict(id='candidate',run=['{py}',worker,mode],inputs=ids,diagnostic=True,makes=os)
            self.assertEqual(R.coordinator_mode(st),mode);self.assertFalse(R.media_stage(st));self.assertTrue(APP.verify_data_graph({'stages':[st]}))
            roles=[N.NW.KIND,N.INTENT if mode==N.STYLE else N.STYLE,'panel'];w=dict(format=N.RULES,mode=mode,must_register_draft=True,production_eligible=False,authority='PRIVATE_EFFECT_STYLE_OR_GEOMETRY_METADATA_ONLY',scope=dict(rate='24',shot='s',frames=[8,8]),selected=[dict(id=i,kind=k) for i,k in zip(ids,roles)],output={k:o[k] for k in ('id','kind','path')}|{'sha256':'a'*64})
            f={o['path']:{'sha256':'a'*64}};self.assertTrue(L.environment_matches(st,w,f));self.assertFalse(L.environment_matches(st,dict(w,scope=dict(rate='48',shot='s',frames=[8,8])),f))
            with self.assertRaises(ValueError):R.coordinator_mode(dict(st,diagnostic=False))
            with self.assertRaises(PC.Invalid):N.declaration(mode,dict(o,frames=[8,9]))
        self.assertIn(N.INTENT,P.POLICY['given']);self.assertNotIn(N.STYLE,P.POLICY['given']);self.assertEqual(P.POLICY['gates'][N.KIND]['rank-consumer'],'not-built')
        for row in N.REGISTRY:self.assertFalse(REG.checker_problem(row))
    def test_registered_refusal(self):
        from manifest import Manifest
        from gateset import Ctx
        from studio import gateset as G,policy as P
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=Manifest(p/'manifest.json',project='fixture')
            for kind,fn,g in [(N.STYLE,N.style_gate,'effect-style'),(N.KIND,N.gate,'effect-geometry')]:
                f=p/(kind+'.json');f.write_text('{}');m.register(kind,kind,f.name,draft=True,shot='s',frames=[0,0])
                c=Ctx(ROOT,dict(name='fixture',stages=[]),f,m=m,id=kind)
                self.assertEqual(fn(c)[0]['verdict'],'FAIL');self.assertEqual(G.run_gates(m,kind,P.POLICY,c)[g],'FAIL')
    def test_intent_structure_only(self):
        w,s,work,d,c,size=setup()
        with self.assertRaises(PC.Hold):N.intent_shape(d)
        d['owner']={k:None for k in N.SG.FORM}|{'sig':None};d['reviewer']=copy.deepcopy(d['owner'])
        self.assertEqual(N.intent_shape(d),d) # does not grant signature credit
        with self.assertRaises(PC.Invalid):N.style_shape(dict(d,sources=[pin('other','panel')]),w,work,s)
    def test_camera_scope(self):
        w,s,work,d,c,size=setup();r=N.recipe(work,N.style_shape(d,w,work,s),c,size)
        r.update(rate='24')
        o=dict(id='g',kind=N.KIND,path=N.path_for('g','24',work['i'],N.KIND),shot=work['shot'],frames=[work['i'],work['i']],fps=24)
        N.scoped(r,N.KIND,o,None)
        with self.assertRaises(PC.Invalid):N.scoped(r,N.KIND,dict(o,fps=48),None)
if __name__=='__main__':unittest.main()
