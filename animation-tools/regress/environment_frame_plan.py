"""Two distinct original numerical layouts and registered metadata refusals; no media."""
import sys,copy,unittest,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import environment_frame_plan as R,environment_raster as E,environment_recipe as ER
from world import background_plan as B
from finish import background_observation as V,background_projection_preflight as BP,background_raster as BR,production_cels as PC
from regress.e3_backgrounds import Fixtures
from regress.native_raster_worker import controls
from regress.native_raster_plan import pin
from manifest import Manifest
from gateset import Ctx
from unittest.mock import patch
def layout(other=False,receiver_material=None):
    x=Fixtures('/tmp',None) # no build(), no media or files
    if other:
        x.l['scene']='warehouse'
        x.l['locations'][0]['id']='hall';x.l['locations'][0]['palette']={'brick':[80,50,30],'metal':[70,60,90]}
        x.l['locations'][0]['states']=[dict(i=i,id='night',weather='still',lighting='lamp') for i in range(len(x.m['samples']))]
        for r in x.l['objects']:r['location']='hall'
        for r in x.l['shots']:r['location']='hall'
        for r in x.m['surfaces']:r['material']='metal' if r['object']=='cart' else 'brick'
        x.l['surface_materials']={r['id']:r['material'] for r in x.m['surfaces']}
        # Distinct environment arrangement, camera projection and source pose.
        x.m['objects'][1]['transforms'][0]['p']=[-1.,0,0]
        x.m['objects'][2]['transforms']=[dict(p=[.3+i*.05,.1,0],q=[1,0,0,0]) for i in range(len(x.m['samples']))]
    if receiver_material is not None:
        x.l['locations'][0]['palette'][receiver_material]=[100,100,100] # explicit numeric fixture, not material inference
        next(r for r in x.m['surfaces'] if r['id']=='wallface')['material']=receiver_material
        x.l['surface_materials']['wallface']=receiver_material
    L=B.Layout(x.m,x.l,x.p,x.c,B.MotionClock.from_motion(x.m),B.export_rate(24),32,20)
    return L,x
def work(other=False,tick=0,lit=True,receiver_material=None):
    L,x=layout(other,receiver_material);shot='first' if tick<20 else 'second';f=ER.frame_record(L,shot,tick)
    sf=ER.frame_record(L,'first',0);g=V.rays(L,'first',0)
    plate={'base':dict(location=sf['location'],state=sf['state']['id'],surfaces=['wallface','postface'])}
    obs={'base':(g,np.where(g['tie'],-1,g['labels']),True)}
    b=np.empty((L.h,L.w,3),np.uint8);b[:]=[30,45,55];m=(g['front']==g['ids'].index('cartface'))&~g['tie']
    a=np.zeros((L.h,L.w,4),np.uint8);a[m]=[90,60,10,255]
    faces=[]
    if m.any():faces=[dict(source_frame=sf,surface='cartface',rgba=a,mask=m,receipt=E.observe(L,sf,'cartface',a,m))]
    mp=BP.registration(L,f,plate,obs);used=np.any(mp['which']>=0);sources={'base':b} if used else {};hashes={'base':V.digest(b)} if used else {}
    env=E.frame(L,f,plate,obs,sources,hashes,faces);base=BR.compose_pixels(mp,BP.summary(L,f,plate,obs),sources,hashes)
    env.update(background_rgba=base['rgba'],background_labels=mp['geometry']['labels'],background_depth=mp['geometry']['depth'])
    layers=[dict(id='bg',kind='background'),dict(id='postface',kind='set'),dict(id='shadow.person',kind='shadow',actor='person'),dict(id='fx',kind='effects')]
    light=dict(location=f['location'],state=f['state']['id'],lighting=f['state']['lighting'],toward_world=[0.,0.,1.],opacity_u8=80,
        receivers=['postface','wallface'],casters={sid:dict(material=L.mat[sid],opacity='opaque') for sid in L.surfaces})
    p=R.surface_work(L,f,env,{'format':'NUMERIC_FIXTURE'},mp,layers,['person'],light if lit else None)
    return L,f,p,light,mp,env

class Test(unittest.TestCase):
    def test_two_layouts_source_and_occluder(self):
        for other in (False,True):
            L,f,p,light,mp,env=work(other)
            self.assertEqual({x['surface'] for x in p['surfaces']},{'wallface','postface','cartface'})
            row=next(x for x in p['layers'] if x['id']=='postface')
            self.assertTrue(row['retained_in_background']);self.assertFalse(row['independent_occluder_art'])
            self.assertEqual(next(x for x in p['layers'] if x['role']=='shadow')['status'],'HOLD_NO_INDEPENDENT_ACTOR_SHADOW_SILHOUETTE')
            self.assertIsNotNone(p['shadow']);self.assertEqual(p['shadow']['unsupported_actors'],['person'])
            self.assertFalse(p['production_eligible'])
    def test_persistent_offview_prop(self):
        _,_,a,_,_,_=work(False,0);_,_,b,_,_,_=work(False,20)
        pa=next(x for x in a['objects'] if x['id']=='cart');pb=next(x for x in b['objects'] if x['id']=='cart')
        self.assertNotEqual(pa['state'],pb['state']);self.assertEqual(pb['visible_pixels'],0)
        self.assertIn('cartface',pb['surfaces'])
    def test_missing_light(self):
        _,_,p,_,_,_=work(lit=False);self.assertIsNone(p['shadow'])
        self.assertTrue(any('no source-bound' in x for x in p['holds']))
    def test_light_source_state_material(self):
        for other in (False,True):
            L,f,_,light,_,_=work(other);lref=pin('layout','background-layout');src=[pin('s','panel')]
            d=dict(format=R.LIGHT+'-1',layout=lref,sources=src,states=[light],authority='AUTHOR_DECLARED_DIRECTIONAL_CANDIDATE',owner=None,reviewer=None)
            self.assertIn((f['location'],f['state']['id']),R.light_shape(d,lref,src,L))
            bad=copy.deepcopy(d);bad['states'][0]['casters']['cartface']['material']='foreign'
            with self.assertRaisesRegex(PC.Invalid,'material/opacity'):R.light_shape(bad,lref,src,L)
            bad=copy.deepcopy(d);bad['states'][0]['lighting']='fiction'
            with self.assertRaisesRegex(PC.Invalid,'state absent'):R.light_shape(bad,lref,src,L)
            bad=copy.deepcopy(d);bad['states'][0]['toward_world']=[1,1,1]
            with self.assertRaisesRegex(PC.Invalid,'unit vector'):R.light_shape(bad,lref,src,L)
    def test_nonopaque_receiver_is_not_hard_shadow_surface(self):
        # Two distinct actual numerical layout fixtures. Material names
        # alone do not establish optics: explicit authored opaque/nonblocking/
        # unknown declares only a candidate; no real BRDF or device evidence.
        from render import actor_shadow as AS,ordinary_auxiliary as OA
        for other,material,opacity in [(False,'fixture-glass','nonblocking'),(True,'fixture-water','unknown')]:
            L,f,_,light,mp,env=work(other,receiver_material=material)
            light['receivers']=['wallface']
            g=V.rays(L,f['shot'],f['i']);known=env['background_known'];j=g['ids'].index('wallface')
            valid=(g['labels']==j)&known&~g['tie']&np.isfinite(g['depth']);self.assertTrue(valid.any())
            toward=light['toward_world'];casters={sid:r['opacity'] for sid,r in light['casters'].items()}
            good=R.S.shadow_geometry(g,known,toward,light['receivers'],casters)
            self.assertTrue(((good['lit']|good['shadow'])&valid).any())
            y,x=np.argwhere(valid)[len(np.argwhere(valid))//2];point=g['cam'][1]+g['dirs'][y,x]*g['depth'][y,x];a=point+np.array(toward)*.7
            body={'person.torso':('person',a,a+np.array([0,.25,0]),.2)}
            ag,_=AS.geometry(g,known,light,body);self.assertTrue(ag['body_hit'][y,x])
            light['casters']['wallface']['opacity']=opacity;casters['wallface']=opacity
            lref=pin('layout','background-layout');src=[pin('s','panel')]
            d=dict(format=R.LIGHT+'-1',layout=lref,sources=src,states=[light],authority='AUTHOR_DECLARED_DIRECTIONAL_CANDIDATE',owner=None,reviewer=None)
            self.assertIn((f['location'],f['state']['id']),R.light_shape(d,lref,src,L))
            held=R.S.shadow_geometry(g,known,toward,light['receivers'],casters)
            self.assertTrue(held['unknown'][valid].all());self.assertFalse((held['lit']|held['shadow']).any());self.assertFalse(R.S.illustrative_matte(held,80).any())
            actor,_=AS.geometry(g,known,light,body)
            self.assertTrue(actor['geometry_unknown'][valid].all());self.assertFalse(actor['body_hit'].any());self.assertFalse(actor['visible_proxy_candidate'].any())
            p=R.surface_work(L,f,env,{'format':'NUMERIC_FIXTURE'},mp,[dict(id='bg',kind='background')],[],light)
            self.assertEqual(p['shadow']['shadow_pixels'],0);self.assertGreater(p['shadow']['unknown_pixels'],0)
            self.assertTrue(any('nonopaque/unknown receiver material' in h for h in p['holds']))
            with self.assertRaisesRegex(OA.Hold,'nonopaque/unknown receiver material'):
                OA.shadow_mask(None,None,{'receiver':'wallface'},{'static_casters':casters})
    def test_native_scope_not_omission(self):
        q,F,_,_=controls(True);keys={(e['entry']['rate'],e['entry']['n'],e['entry']['shot'],e['entry']['i']) for e in R.W.native(q,F).values()}
        self.assertEqual(R.scoped_keys(q,keys),keys)
        self.assertTrue(R.scoped_keys(q,keys,'s',[0,0]))
        with self.assertRaises(PC.Invalid):R.scoped_keys(q,keys,'foreign',[0,0])
    def test_metadata_refusal(self):
        with patch.object(R.W,'atomic_stage',side_effect=AssertionError('never write')):
            with self.assertRaises(PC.Invalid):R.stage(None,None,None,[],[],None,{},code_only=True)
    def test_registered_missing(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=Manifest(root/'manifest.json',project='original');p=root/'work.json';p.write_text('{}')
            m.register('work',R.KIND,'work.json',draft=True);c=Ctx(ROOT,{'name':'original'},p,m=m,id='work')
            f=R.gate(c);self.assertEqual(f[0]['verdict'],'FAIL')
    def test_light_missing_layout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=Manifest(root/'manifest.json',project='original');p=root/'light.json';p.write_text('{}')
            m.register('light',R.LIGHT,'light.json');c=Ctx(ROOT,{'name':'original'},p,m=m,id='light')
            f=R.light_gate(c);self.assertEqual(f[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main()
