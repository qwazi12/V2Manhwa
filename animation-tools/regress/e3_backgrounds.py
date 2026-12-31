"""Synthetic finite polygon/layout and exact registered plate planning regression.
No production images, renders or keys. RGB PNG byte fixtures are generated as
blank synthetic asset bytes solely to exercise the declared file identity.
"""
import copy,sys,tempfile,unittest,uuid
from pathlib import Path
import cv2,numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from world import background_plan as B
import keys
W,H=32,20
def mat(x=0.,z=4.,k=24.):
    # RH camera looking -z. Metric depth row, principal point at canvas centre.
    return [[k,0,-W/2,W/2*z-k*x],[0,-k,-H/2,H/2*z],[0,0,-1,z]]
def surface(s,o,c,z,width,height):
    x,y=c
    return dict(id=s,object=o,material='stone',local=[[x-width,y-height,z],[x+width,y-height,z],[x+width,y+height,z],[x-width,y+height,z]])
def transform(p=(0,0,0)):return dict(p=list(p),q=[1,0,0,0])
class Fixtures:
    def __init__(self,base,owner):
        self.base=Path(base);self.owner=owner
        n=41
        self.m=dict(format='motion-3',basis='rh-yup-m',hz=240,samples_n=n,skeletons={'person':{}},
                    samples=[dict(i=i,actors={'person':{}}) for i in range(n)],
                    objects=[dict(id='wall',static=True,transforms=[transform()]),dict(id='post',static=True,transforms=[transform()]),
                             dict(id='cart',static=False,transforms=[transform((i/4,0,0)) for i in range(n)])],
                    surfaces=[surface('wallface','wall',(0,0),0.,8,8),surface('postface','post',(0,0),2.,.3,1.8),surface('cartface','cart',(0,0),3.,.2,.2)])
        self.c=dict(format='camera-1',samples={'first':[dict(i=i,matrix=mat()) for i in range(20)],'second':[dict(i=i,matrix=mat(.5)) for i in range(20,40)]})
        self.p=dict(format='picture-plan-2',size=[W,H],fps=[24,48,60],shots=[dict(id='first',i=[0,20]),dict(id='second',i=[20,40])])
        self.l=dict(format=B.LAYOUT,scene='scene',parents={},locations=[dict(id='square',palette={'stone':[110,100,90],'sky':[80,140,180]},sky=None,
                    states=[dict(i=i,id='day',weather='calm',lighting='day') for i in range(n)])],
                    objects=[dict(id=o,role=r,location='square') for o,r in [('wall','set-static'),('post','set-static'),('cart','prop')]],
                    surface_materials={s['id']:s['material'] for s in self.m['surfaces']},
                    anchors=[dict(id='wall-centre',surface='wallface',local=[0.,0.,0.]),dict(id='post-centre',surface='postface',local=[0.,0.,2.])],
                    shots=[dict(id=s,location='square') for s in ('first','second')])
        self.plates=[dict(id='p1',guide_shot='first',guide_i=0),dict(id='p2',guide_shot='second',guide_i=20)]
        self.fps=24;self.grid=[16,10]
        self.plate_change=None
    def build(self):
        self.reg={}
        def reg(k,kind,data=None,path=None):
            if path is None:path=self.base/(k+'.json');path.write_bytes(B.canon(data))
            r=dict(id=k,version=1,sha256=B.sha(path.read_bytes()));self.reg[k]=dict(kind=kind,version=1,sha256=r['sha256'],path=path.name);return r
        parent=dict(motion=reg('motion','motion-3',self.m),camera=reg('camera','camera-1',self.c),plan=reg('plan','picture-plan-2',self.p))
        self.l['parents']=copy.deepcopy(parent);parent['layout']=reg('layout',B.LAYOUT,self.l)
        plates=[]
        for j,q in enumerate(self.plates):
            pid=q['id'];path=self.base/(pid+'.png');cv2.imwrite(str(path),np.full((H,W,3),30+j,np.uint8));a=reg(pid,'background-plate',path=path)
            x=dict(id=pid,version=1,asset=a,parents=copy.deepcopy(parent),scene='scene',location='square',state='day',guide_shot=q['guide_shot'],guide_i=q['guide_i'],size=[W,H],surfaces=['wallface','postface'],role='background-only',actor_placeholders=False,approval=None)
            x.update({k:v for k,v in q.items() if k not in ('id','guide_shot','guide_i')})
            if self.plate_change:self.plate_change(x)
            if q.get('approval')!='unsigned' and x.get('approval')!='unsigned':x['approval']=B.CM.signed(B.plate_facts(x),self.owner,'2000-01-01T00:00:00Z','TEST-plate-'+pid+'-'+uuid.uuid4().hex)
            else:x['approval']=None
            plates.append(x)
        parent['plates']=reg('plates',B.PLATES,dict(format=B.PLATES,plates=plates))
        req=dict(format=B.FORMAT,scene='scene',fps=self.fps,grid=self.grid,parents=parent)
        return req,dict(format=B.REGISTRY_FORMAT,artifacts=self.reg)
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.root=Path(cls.tmp.name)
        cls.trust,cls.people=keys.make(cls.root/'test-keys',{'owner':'owner','reviewer':'reviewer'})
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def setUp(self):
        self.d=tempfile.TemporaryDirectory(dir=self.root);self.f=Fixtures(self.d.name,self.people['owner'])
    def tearDown(self):self.d.cleanup()
    def runf(self,f=None):
        f=f or self.f;q,r=f.build();return B.run(q,r,f.base,self.trust)
    def bad(self,mutation,why):
        mutation(self.f)
        with self.assertRaisesRegex(B.BackgroundError,why):self.runf()
    def test_control_complete_sampled_coverage_and_review(self):
        q,r=self.f.build();o=B.run(q,r,self.f.base,self.trust);self.assertEqual(len(o['frames']),4)
        self.assertTrue(all(f['coverage']['covered']==160 for f in o['frames']))
        self.assertFalse(o['production_eligible']);self.assertEqual(o['status'],'NEEDS REVIEW')
        self.assertEqual(o,B.verify(o,q,r,self.f.base,self.trust))
        d=copy.deepcopy(o);d['frames'][0]['location']='invented'
        with self.assertRaisesRegex(B.BackgroundError,'differs from exact'):B.verify(d,q,r,self.f.base,self.trust)
    def test_depth_order_and_prop_not_painted(self):
        o=self.runf();f=o['frames'][0]
        near=next(ray for ray in f['ray_requests'] if any(z[0]=='cartface' for z in ray['front_to_back']))
        self.assertEqual([z[0] for z in near['front_to_back']][:3],['cartface','postface','wallface'])
        self.assertEqual(near['surface'],'postface')
        self.assertNotIn('cartface',f['required_background_surfaces'])
    def test_parallax_and_offscreen_continuity(self):
        frames=self.runf()['frames'];a,b=frames[0],frames[2]
        delta=lambda x:abs(a['anchors'][x]['pixel'][0]-b['anchors'][x]['pixel'][0])
        self.assertGreater(delta('post-centre'),delta('wall-centre'))
        self.assertTrue(all('cart' in f['object_ledger'] for f in frames))
        self.assertNotEqual(a['object_ledger']['cart']['transform_sha256'],b['object_ledger']['cart']['transform_sha256'])
    def test_exact_24_48_60_clocks(self):
        for fps,n,step in ((24,4,10),(48,8,5),(60,10,4)):
            self.f.fps=fps;o=self.runf();self.assertEqual([f['i'] for f in o['frames']],list(range(0,40,step)))
            self.assertEqual(len(o['frames']),n)
    def test_one_guide_disoccludes_review(self):
        self.f.plates.pop();o=self.runf();second=o['frames'][2]
        self.assertLess(second['coverage']['covered'],160);self.assertIn('sampled background view lacks approved plate coverage',second['issues'])
    def test_opposite_surface_face_not_invented(self):
        self.f.plates.pop()
        # Backside of same wall polygon is geometrically visible but its source
        # face was never painted by p1. The plate cannot be reused.
        for row in self.f.c['samples']['second']:
            row['matrix']=[[-24,0,W/2,4*W/2],[0,-24,H/2,4*H/2],[0,0,1,4]]
        o=self.runf();second=o['frames'][2]
        self.assertEqual(second['coverage']['covered'],0)
        self.assertGreater(second['coverage']['missing_counts']['wallface'],0)
    def test_missing_registered_plate_file(self):
        q,r=self.f.build();(self.f.base/'p1.png').unlink()
        with self.assertRaisesRegex(B.BackgroundError,'missing/outside root'):B.run(q,r,self.f.base,self.trust)
    def test_unregistered_plate_asset(self):
        q,r=self.f.build();r['artifacts'].pop('p1')
        with self.assertRaisesRegex(B.BackgroundError,'unregistered artifact'):B.run(q,r,self.f.base,self.trust)
    def test_missing_plate_surfaces_review(self):
        for q in self.f.plates:q['surfaces']=['wallface']
        o=self.runf();self.assertGreater(o['frames'][0]['coverage']['missing_counts']['postface'],0)
    def test_unknown_space_not_infinite_floor(self):
        self.f.m['surfaces'][0]=surface('wallface','wall',(0,0),0.,.5,.5)
        o=self.runf();self.assertGreater(o['frames'][0]['coverage']['missing_counts']['unregistered-space'],0)
    def test_explicit_sky_direction_coverage(self):
        self.f.m['surfaces'][0]=surface('wallface','wall',(0,0),0.,.5,.5)
        self.f.l['locations'][0]['sky']=dict(id='known-sky',material='sky',source='synthetic explicit world source')
        for p in self.f.plates:p['surfaces']=['wallface','postface','known-sky']
        o=self.runf();self.assertGreater(o['frames'][0]['coverage']['required_counts']['known-sky'],0);self.assertFalse(o['production_eligible'])
    def test_missing_or_invented_object_roles(self):
        self.bad(lambda f:f.l['objects'].pop(),'missing or invented world object')
    def test_missing_surface_material(self):
        self.bad(lambda f:f.l['surface_materials'].pop('wallface'),'missing or invented surface material')
    def test_unknown_material(self):
        self.bad(lambda f:f.l['surface_materials'].update(wallface='invented'),'unknown material')
    def test_invalid_surface_geometry(self):
        self.bad(lambda f:f.m['surfaces'][0]['local'][2].__setitem__(2,1),'nonplanar polygon')
    def test_missing_offscreen_prop_transform(self):
        self.bad(lambda f:f.m['objects'][2]['transforms'].pop(),'offscreen continuity')
    def test_bad_projection(self):
        self.bad(lambda f:f.c['samples']['first'][0]['matrix'][0].__setitem__(0,12),'camera basis/focal')
    def test_bad_camera_tick(self):
        self.bad(lambda f:f.c['samples']['first'][0].update(i=20),'wrong/duplicate camera tick')
    def test_wrong_camera_resolution_metadata(self):
        self.bad(lambda f:f.plates[0].update(size=[W+1,H]),'guide dimensions')
    def test_wrong_plate_guide_location(self):
        self.bad(lambda f:f.plates[0].update(location='invented'),'scene/location mismatch')
    def test_wrong_layout_location(self):
        self.bad(lambda f:f.l['shots'][0].update(location='invented'),'shot location unknown')
    def test_actor_placeholder_and_prop_role(self):
        self.bad(lambda f:f.plates[0].update(actor_placeholders=True),'placeholder')
    def test_prop_baked_into_plate_rejected(self):
        self.bad(lambda f:f.plates[0].update(surfaces=['wallface','postface','cartface']),'invented surface or separate prop')
    def test_unregistered_plate_version(self):
        self.bad(lambda f:f.plates[0].update(version=2),'plate/asset identity/version mismatch')
    def test_stale_plate_parents(self):
        self.bad(lambda f:setattr(f,'plate_change',lambda p:p['parents']['motion'].update(sha256='0'*64)),'stale world/layout/camera/plan')
    def test_stale_actual_asset_bytes(self):
        q,r=self.f.build();p=self.f.base/'p1.png';p.write_bytes(p.read_bytes()+b'changed')
        with self.assertRaisesRegex(B.BackgroundError,'actual bytes changed'):B.run(q,r,self.f.base,self.trust)
    def test_stale_actual_camera_world(self):
        for filename in ('camera.json','motion.json'):
            q,r=self.f.build();p=self.f.base/filename;p.write_bytes(p.read_bytes()+b' ')
            with self.assertRaisesRegex(B.BackgroundError,'actual bytes changed'):B.run(q,r,self.f.base,self.trust)
    def test_stale_request_registry_version(self):
        q,r=self.f.build();q['parents']['camera']['version']=2
        with self.assertRaisesRegex(B.BackgroundError,'wrong/stale registered'):B.run(q,r,self.f.base,self.trust)
    def test_missing_approval_review(self):
        self.f.plates[0]['approval']='unsigned';o=self.runf()
        self.assertEqual(o['plate_approval_issues'][0]['plate'],'p1');self.assertNotIn('p1',o['approved_plate_sources'])
    def test_reviewer_approval_review(self):
        self.f.owner=self.people['reviewer'];o=self.runf();self.assertEqual(len(o['plate_approval_issues']),2);self.assertFalse(o['approved_plate_sources'])
    def test_old_or_mutated_signature_cannot_approve(self):
        q,r=self.f.build();p=self.f.base/'plates.json'
        for mutation in ('surface','legacy','foreign'):
            d=B.read(p)
            # Fresh exact outer catalog hash is not an approval of mutated facts.
            a=d['plates'][0]
            if mutation=='surface':a['surfaces']=['wallface']
            elif mutation=='legacy':
                a['approval']['id']=a['id'];a['approval']['digest']=B.digest(a)
            else:a['approval']['artifact']='other'
            p.write_bytes(B.canon(d));q['parents']['plates']['sha256']=r['artifacts']['plates']['sha256']=B.sha(p.read_bytes())
            o=B.run(q,r,self.f.base,self.trust)
            self.assertNotIn('p1',o['approved_plate_sources']);self.assertTrue(o['plate_approval_issues'])
            q,r=self.f.build()
    def test_missing_environment_tick(self):
        self.bad(lambda f:f.l['locations'][0]['states'].pop(),'incomplete native environment state')
    def test_state_change_new_plate_needed(self):
        for x in self.f.l['locations'][0]['states'][20:]:x.update(id='rain',weather='rain')
        self.f.plates[1]['state']='rain';o=self.runf()
        self.assertEqual(o['frames'][2]['state']['id'],'rain')
        self.assertEqual(o['frames'][2]['plate_candidates'],['p2'])
    def test_anchor_wrong_surface(self):
        self.bad(lambda f:f.l['anchors'][0].update(local=[0,0,1]),'anchor not on')
    def test_coplanar_depth_tie_review(self):
        self.f.m['surfaces'].append(surface('duplicate-wall','wall',(0,0),0.,8,8));self.f.l['surface_materials']['duplicate-wall']='stone'
        o=self.runf();self.assertGreater(o['frames'][0]['coverage']['depth_ties'],0)
if __name__=='__main__':unittest.main(verbosity=2)
