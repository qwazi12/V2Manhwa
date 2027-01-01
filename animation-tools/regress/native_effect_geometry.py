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
            N.verify_signatures(m,d,a);d['styles'][0]['rgba_u8'][3]-=1
            with self.assertRaises(PC.Invalid):N.verify_signatures(m,d,a)
    def test_future_scope_refusal(self):
        from studio import media_authority as MA
        with self.assertRaises(MA.Refused):N.future_raster(None,None,{})
if __name__=='__main__':unittest.main()
