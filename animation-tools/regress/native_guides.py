"""Two independent numerical stories; no image, video, or renderer output."""
import copy,json,sys,tempfile,unittest,math,os,subprocess
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'finish')]
from finish import native_guides as G
from motion.camera import solve_camera
from manifest import Manifest,sha
import gateset as GS,policy as PL
import keys

def fixture(which):
    # Separate scene IDs, prop geometry, positions and camera cuts. No approved
    # source character or physical result is implied by miniature numeric data.
    w='porter' if which==0 else 'gardener';o='stone-yard' if which==0 else 'garden-bed';prop='crate' if which==0 else 'pot'
    n=41
    shape=dict(kind='box',size=[.6,.8,.6]) if which==0 else dict(kind='prism',radius=.25,height=.5,sides=6)
    floor=dict(id=o+'-face',object=o,material='stone' if which==0 else 'soil',friction=dict(value=.5,source='numerical fixture'),local=[[-4,0,-4],[-4,0,4],[4,0,4],[4,0,-4]])
    sk=dict(format='skeleton-1',version=1,basis='rh-yup-m',quaternion='wxyz',species='human',topology='numeric-fixture',character=w,fixture=True,
            joints=[dict(name='pelvis',parent=None,offset=[0,.7,0]),dict(name='chest',parent='pelvis',offset=[0,.4,0]),dict(name='head_top',parent='chest',offset=[0,.45,0])],
            parts=dict(torso=dict(frame='pelvis',a=[0,0,0],b=[0,.4,0],radius=.16),head=dict(frame='chest',a=[0,0,0],b=[0,.45,0],radius=.12)),patches={})
    shots=[dict(id='wide',i=[0,20],size='full',angle='eye',move='static',lens=50,subject=[w],axis=None),
           dict(id='side',i=[20,40],size='full',angle='high',move='static',lens=35,subject=[w],axis=None)] if which==0 else [
           dict(id='garden',i=[0,40],size='full',angle='eye',move='tracking',lens=45,subject=[w],axis=None)]
    S=dict(format='stage-1',hz=[240,1],samples_n=n,people=[dict(id=w,skeleton=w,at=[0,0],surface=floor['id'],facing=0,posture='standing')],
        things=[dict(id=prop,shape=shape,mass=dict(value=2.,source='numerical fixture'),material='wood' if which==0 else 'clay',at=dict(surface=floor['id'],p=[1,0]))],
        objects=[dict(id=o,static=True,p=[0,0,0],q=[1,0,0,0])],surfaces=[floor],requests=[],shots=shots,wind=None,tracks=None,declared=[],unresolved=[])
    rc=math.hypot(.6,.6)/2 if which==0 else .25;m=4 if which==0 else 6;h=.8 if which==0 else .5
    def pt(j,y):a=2*math.pi*(j+.5)/m;return [rc*math.cos(a),y,rc*math.sin(a)]
    polys={f'{prop}_side{j}':[pt(j-1,0),pt(j-1,h),pt(j,h),pt(j,0)] for j in range(m)}
    polys[f'{prop}_top']=[pt(j,h) for j in range(m)][::-1];polys[f'{prop}_base']=[pt(j,0) for j in range(m)]
    surfaces=[floor]+[dict(id=k,object=prop,material=S['things'][0]['material'],friction=dict(value=None,source=''),local=np.round(p,6).tolist()) for k,p in polys.items()]
    rows=[]
    for i in range(n):
        x=(i/100 if which else 0.)
        J=dict(pelvis=[x,.7,0],chest=[x,1.1,0],head_top=[x,1.55,0])
        rows.append(dict(i=i,actors={w:dict(root=dict(p=[x,.7,0],q=[1,0,0,0]),joints=J,local={})}))
    M=dict(format='motion-3',hz=[240,1],samples_n=n,basis='rh-yup-m',skeletons={},parents=dict(stage=G.MC.digest(S)),samples=rows,
           surfaces=surfaces,objects=[dict(id=o,static=True,transforms=[dict(p=[0,0,0],q=[1,0,0,0])]),
               dict(id=prop,static=False,transforms=[dict(p=[1+i/100,0,.5 if which==0 else -.7],q=[1,0,0,0]) for i in range(n)])],
           contacts=[dict(id='fixture-touch',a=dict(actor=w,part='torso',patch='test'),b=dict(object=prop,surface=prop+'_top',patch=None),mode='touch',i=dict(approach=None,acquire=0,hold=[0,n-1],release=None),load=dict(claim=None,unit='N'),reason='numeric fixture only')],events=[],presence={w:[dict(i=[0,n-1],state='present',reason='fixture')]},declared=[],unknown=[])
    return S,M,sk,w,prop

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve();trust,_=keys.make(self.root/'keys',{'owner':'owner'})
        self.project={};self.base=self.root/'project';self.base.mkdir();self.m=Manifest(self.base/'manifest.json',project='numeric-original',trust=trust)
    def tearDown(self):self.tmp.cleanup()
    def put(self,i,k,d,parents=(),draft=False):
        p=self.base/(i+'.json');p.write_bytes(G.CEL.canonical(d));self.m.register(i,k,p.name,parents=parents,draft=draft)
    def setup_story(self,which):
        S,M,sk,w,prop=fixture(which)
        self.put('stage','stage',S)
        self.put('sk','skeleton',sk)
        M['skeletons']={w:dict(path='sk.json',sha256=sha(self.m.file('sk')),species='human')}
        self.put('motion','motion',M,['stage','sk'])
        C=solve_camera(S,M,width=160,height=90)
        self.put('camera','camera',C,['stage','motion'])
        h={k:sha(self.m.file(k)) for k in ('motion','camera')};h['skeletons']={w:sha(self.m.file('sk'))}
        X=G.XS.build(M,S,motion_sha=h['motion'])
        self.put('xsheet','xsheet',X,['motion']);h['xsheet']=sha(self.m.file('xsheet'))
        P=G.LP.build(M,C,X,{w:sk},(160,90),hashes=h)
        self.put('plan','picture-plan',P,['motion','camera','xsheet','sk'])
        self.parents=['stage','motion','camera','xsheet','plan','sk']
        self.m0=M;self.s0=S;self.w=w;self.prop=prop
    def make(self):
        self.out=G.prepare(self.m,self.parents,R,self.project)
        self.put('guides','native-guides',self.out,self.parents,draft=True)
    def verdict(self):
        route=GS.ROUTES.get('native-guides');pol=PL.POLICY['gates'].get('native-guides')
        try:
            GS.ROUTES['native-guides']={'native-guides':(G.gate,['finish/native_guides.py','finish/cel_on_record.py','world/background_plan.py','gates/motion_camera.py','finish/layerplan.py','finish/xsheet.py'])}
            PL.POLICY['gates']['native-guides']={'native-guides':G.RULES,'renderer':'not-built'}
            GS.run_gates(self.m,'guides',PL.POLICY,GS.Ctx(R,self.project,self.m.file('guides'),m=self.m,id='guides'))
            return self.m.verdict('guides','native-guides',G.RULES)
        finally:
            if route is None:GS.ROUTES.pop('native-guides',None)
            else:GS.ROUTES['native-guides']=route
            if pol is None:PL.POLICY['gates'].pop('native-guides',None)
            else:PL.POLICY['gates']['native-guides']=pol
    def test_two_numeric_stories(self):
        results=[]
        for which in (0,1):
            self.setup_story(which);self.make();d=self.out;v=self.verdict()
            self.assertEqual(v['verdict'],'NEEDS REVIEW',v);self.assertEqual(v['evidence'][0]['verdict'],'PASS')
            self.assertFalse(d['production_eligible']);self.assertIsNone(d['scene_contract']['command'])
            self.assertTrue(all(self.prop in f['objects'] for f in d['frames']))
            self.assertNotEqual(d['frames'][0]['objects'][self.prop]['transform'],d['frames'][-1]['objects'][self.prop]['transform'])
            self.assertEqual(sum(len(f['uses']) for f in d['frames']),22)
            self.assertTrue(all(f['recorded_contacts'][0]['i']['release'] is None for f in d['frames']))
            for f in d['frames']:
                mat=np.array(f['camera']['matrix_world']);self.assertAlmostEqual(np.linalg.det(mat[:3,:3]),1.)
                # Independent Blender projection: local negative-z pinhole.
                P=np.array(f['camera']['projection_matrix']);cam=np.linalg.inv(mat);j=f['physical_actors'][self.w]['joints']['pelvis'];world=np.array(j['world_m'])
                local=cam@np.r_[G.B2Z@world,1.]
                k=f['camera']['lens_mm']*160/f['camera']['sensor_width_mm']
                pix=[80+k*local[0]/-local[2],45-k*local[1]/-local[2]]
                self.assertTrue(np.allclose(pix,j['pixel'],atol=1e-8))
                self.assertAlmostEqual(-local[2],j['depth_m'])
            results.append(d)
        self.assertNotEqual(results[0]['frames'][0]['objects'],results[1]['frames'][0]['objects'])
    def test_world_shape_mutation(self):
        self.setup_story(0);M=self.m0;M['surfaces'][-1]['local'][0][0]+=.2
        with self.assertRaisesRegex(ValueError,'prop surface missing/changed'):G.exact_stage(self.s0,M)
        self.put('motion','motion',M,['stage','sk'])
        with self.assertRaisesRegex(ValueError,'stale registered parent'):G.prepare(self.m,self.parents,R,self.project)
    def test_artifact_tamper(self):
        self.setup_story(0);self.make();self.out['frames'][0]['camera']['lens_mm']*=1.2
        self.put('guides','native-guides',self.out,self.parents,draft=True)
        self.assertEqual(self.verdict()['verdict'],'FAIL')
    def test_ray_capsule(self):
        a=np.array([0.,0.,2.]);b=np.array([0.,1.,2.]);o=np.array([0.,.5,0.]);d=np.array([0.,0.,1.])
        self.assertAlmostEqual(G.capsule_hit(o,d,a,b,.2),1.8)
        self.assertIsNone(G.capsule_hit(o+np.array([1.,0,0]),d,a,b,.2))
    def test_scoped_subset(self):
        self.setup_story(0)
        self.put('scope','data',dict(format=G.SCOPE,ranges=[dict(shot='side',i=[20,30])]))
        self.parents.append('scope');self.make()
        self.assertFalse(self.out['scope']['full_export_union'])
        self.assertTrue(all(f['shot']=='side' and 20<=f['i']<30 for f in self.out['frames']))
        self.assertEqual(self.verdict()['verdict'],'NEEDS REVIEW')
        self.put('scope','data',dict(format=G.SCOPE,ranges=[dict(shot='side',i=[10,30])]))
        with self.assertRaisesRegex(ValueError,'outside guide scope'):G.prepare(self.m,self.parents,R,self.project)
    def test_unsampled_camera_invalid(self):
        self.setup_story(0)
        C=G.CEL.read(self.m.file('camera'))
        C['samples']['wide'][1]['matrix'][2][2]*=2
        with self.assertRaises(ValueError):G.MC.read_projection(C['samples']['wide'][1],160,90)
        self.put('camera','camera',C,['stage','motion'])
        P=G.LP.build(self.m0,C,G.CEL.read(self.m.file('xsheet')),{self.w:G.CEL.read(self.m.file('sk'))},(160,90),
                     hashes=dict(motion=sha(self.m.file('motion')),camera=sha(self.m.file('camera')),xsheet=sha(self.m.file('xsheet')),skeletons={self.w:sha(self.m.file('sk'))}))
        self.put('plan','picture-plan',P,['motion','camera','xsheet','sk'])
        with self.assertRaisesRegex(ValueError,'metric/unit'):G.prepare(self.m,self.parents,R,self.project)
    def test_prop_depth_order(self):
        # Analytic ray, actual finite front plane and capsule. No renderer.
        cam,_=G.camera_description(dict(i=0,matrix=[[60,0,-80,0],[0,-60,-45,0],[0,0,-1,0]],eye_m=[0,0,0],target_m=[0,0,-1],horizontal_fov_deg=2*math.degrees(math.atan(80/60))),160,90,36.)
        # Use a known central-ish grid ray, put a finite plane and capsule on it.
        px=[(5+.5)*160/G.GRID[0],(3+.5)*90/G.GRID[1]]
        d=G.MC.unit(np.linalg.inv(cam['M'][:,:3])@np.array([*px,1.]))
        p=d*1.0;n=d;u=np.array([0.,1.,0.]);v=np.cross(n,u)
        poly=np.array([p-u-v,p+u-v,p+u+v,p-u+v])
        Q=G.depth_queries(cam,{'opaque-wall':(poly,n)},[('body',d*2,d*2,.15)],160,90)
        row=next(q for q in Q if np.allclose(q['pixel'],px))
        self.assertEqual([x['id'] for x in row['hits']][:2],['opaque-wall','body'])
        self.assertLess(row['hits'][0]['depth_m'],row['hits'][1]['depth_m'])
    def snapshot(self):
        self.code_files=[p.relative_to(R).as_posix() for p in G.guide_code_paths()]
        self.project={'stages':[{'files':[str(R/x) for x in self.code_files]}]}
        for rel in self.code_files:
            id='code:'+rel;self.m.register(id,'code',os.path.relpath(R/rel,self.base));self.parents.append(id)
        data={}
        for id in self.parents:
            a=self.m.d['artifacts'][id]
            data[id]=dict(path=str(self.m.file(id).resolve()),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],draft=a.get('draft',False),draws=a.get('draws'),parents=a['parents'])
        p=self.base/'inputs.json';p.write_bytes(G.CEL.canonical(data));return p,data
    def test_snapshot_cli(self):
        self.setup_story(1);self.receipt_siblings();p,data=self.snapshot()
        dest=self.base/'worker'
        run=subprocess.run([sys.executable,str(R/'finish/native_guides.py'),'--inputs',str(p),'--output',str(dest),'--diagnostic'],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stdout+run.stderr)
        self.assertEqual([x.name for x in dest.iterdir()],['native-guides.json'])
        self.out=G.CEL.read(dest/'native-guides.json')
        self.assertEqual(self.out,G.prepare(self.m,self.parents,R,self.project))
        self.m.register('guides','native-guides','worker/native-guides.json',parents=self.parents,draft=True)
        self.assertEqual(self.verdict()['verdict'],'NEEDS REVIEW')
        self.assertEqual(len(self.out['code_inputs']),len(self.code_files))
        # Missing exact implementation source is refused before publishing.
        data.pop('code:'+G.GUIDE_CODE_FILES[0]);p.write_bytes(G.CEL.canonical(data))
        with self.assertRaisesRegex(ValueError,'implementation code'):G.snapshot_worker(p,self.base/'bad',diagnostic=True)
        self.assertFalse((self.base/'bad').exists())
    def receipt_siblings(self):
        from motion import worker as MW
        for mode in ('stage','motion','camera'):
            a=self.m.d['artifacts'][mode];parents=[r['id'] for r in a['parents']]
            snap={}
            for i in parents:
                v=self.m.d['artifacts'][i];snap[i]=dict(path=str(self.m.file(i)),kind=v['kind'],version=v['version'],fingerprint=v['fp'],sha256=v['sha256'],draws=v.get('draws'),draft=v.get('draft',False),parents=v['parents'])
            raw=self.m.file(mode).read_bytes()
            receipt=MW.common_receipt(mode,True,'0'*64,snap,G.ST.clock(self.s0),self.s0,{mode+'.json':raw},{'fixture':'numeric exact sibling'})
            id=mode+'-evidence';self.put(id,'report',receipt,parents);self.parents.append(id)
    def test_exact_motion_worker_receipt_siblings(self):
        self.setup_story(0);self.receipt_siblings();self.make();self.assertEqual(self.verdict()['verdict'],'NEEDS REVIEW')
        self.assertEqual(set(self.out['worker_receipts']),{'stage','motion','camera'})
        p=self.base/'camera-evidence.json';receipt=G.CEL.read(p);receipt['outputs']['camera.json']='0'*64
        a=self.m.d['artifacts']['camera-evidence'];self.put('camera-evidence','report',receipt,[r['id'] for r in a['parents']])
        with self.assertRaisesRegex(ValueError,'exact diagnostic output/clock'):G.prepare(self.m,self.parents,R,self.project)
    def test_missing_skeleton(self):
        self.setup_story(1);self.parents.remove('sk')
        with self.assertRaisesRegex(ValueError,'missing exact skeleton'):G.prepare(self.m,self.parents,R,self.project)
if __name__=='__main__':unittest.main(verbosity=2)
