"""Pure numeric Blender preview controls; no Blender, media, or model call."""
import copy,sys,unittest,math
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio'),str(R/'finish')]
import native_guides as N
from motion import blender_preview_worker as W
from manifest import Manifest
import gateset as GS,policy as PL,keys

class Tests(unittest.TestCase):
    def setUp(self):
        self.fixture=N.Tests('test_two_numeric_stories');self.fixture.setUp()
        self.fixture.setup_story(0);self.fixture.make()
        self.base=self.fixture.base
        trust,self.people=keys.make(self.fixture.root/'preview-keys',{'owner':'owner','reviewer':'reviewer'})
        self.m=Manifest(self.fixture.m.path,project='numeric-original',trust=trust)
        self.parents=['guides','request']
        self.request=dict(format=W.REQUEST,rate=24,pose='physical',engine='WORKBENCH')
        self.put('request','data',self.request)
        self.make()
    def tearDown(self):self.fixture.tearDown()
    def put(self,id,kind,d,parents=(),draft=False):
        f=self.base/(id+'.json')
        f.write_bytes(W.canon(d));self.m.register(id,kind,f.name,parents=parents,draft=draft)
    def make(self):
        self.plan=W.prepare(self.m,self.parents,R,{})
        self.put('preview','native-preview-plan',self.plan,self.parents,draft=True)
    def ctx(self):
        return GS.Ctx(R,{},self.m.file('preview'),m=self.m,id='preview')
    def verdict(self):
        kind=W.KIND;old=GS.ROUTES.get(kind);pol=PL.POLICY['gates'].get(kind)
        try:
            GS.ROUTES[kind]={'preview-plan':(W.gate,['motion/blender_preview_worker.py','finish/native_guides.py','finish/cel_on_record.py'])}
            PL.POLICY['gates'][kind]={'preview-plan':W.RULES,'preview-render':W.OWNER_RULE}
            GS.run_gates(self.m,'preview',PL.POLICY,self.ctx())
            return self.m.verdict('preview','preview-plan',W.RULES)
        finally:
            if old is None:GS.ROUTES.pop(kind,None)
            else:GS.ROUTES[kind]=old
            if pol is None:PL.POLICY['gates'].pop(kind,None)
            else:PL.POLICY['gates'][kind]=pol
    def authorize(self,person='owner',exe='/usr/bin/false'):
        self.assertEqual(self.verdict()['verdict'],'NEEDS REVIEW')
        ev=W.permission_evidence(self.m,'preview',exe)
        self.m.record('preview',W.OWNER_GATE,'PASS',ev,rule_version=W.OWNER_RULE,by=self.people[person])
    def test_registered_scene(self):
        v=self.verdict();self.assertEqual(v['verdict'],'NEEDS REVIEW',v);self.assertEqual(v['evidence'][0]['verdict'],'PASS')
        self.assertEqual([f['n'] for f in self.plan['frames']],[0,1,2,3])
        self.assertFalse(self.plan['production_eligible']);self.assertFalse(W.destination(self.m,'preview').exists())
        for f in self.plan['frames']:
            self.assertTrue(any(p['primitive']=='capsule' for p in f['primitives']))
            self.assertTrue(any(p['primitive']=='finite_polygon' and p['object']=='crate' for p in f['primitives']))
        # Atomic data write only; repeated name refuses, no .blend/png/video.
        path=W.write_atomic(self.base/'scene-data.json',self.plan)
        self.assertEqual(W.read(path),self.plan)
        with self.assertRaisesRegex(ValueError,'exists'):W.write_atomic(path,self.plan)
        compile(Path(W.__file__).read_text(),str(W.__file__),'exec')
        self.assertFalse(any(p.suffix in ('.png','.mov','.mp4','.blend') for p in self.base.rglob('*')))
    def test_unsigned_and_reviewer_refused(self):
        with self.assertRaisesRegex(ValueError,'owner diagnostic permission'):W.command(self.ctx(),'/usr/bin/false')
        self.authorize('reviewer')
        with self.assertRaisesRegex(ValueError,'owner diagnostic permission'):W.command(self.ctx(),'/usr/bin/false')
    def test_exact_owner_command_no_launch(self):
        self.authorize();d=W.command(self.ctx(),'/usr/bin/false')
        self.assertFalse(d['runnable']);self.assertTrue(d['diagnostic_only'])
        self.assertEqual(d['argv'][0],str(Path('/usr/bin/false').resolve()))
        self.assertIn('--disable-autoexec',d['argv']);self.assertIn('--approved-grey-preview',d['argv'])
        self.assertFalse(Path(d['output']).exists())
        # Exact different binary path/hash not approved.
        with self.assertRaisesRegex(ValueError,'scope/backend/output'):W.command(self.ctx(),'/usr/bin/true')
    def test_tampered_scene(self):
        p=copy.deepcopy(self.plan);p['frames'][0]['camera']['lens_mm']*=2
        self.put('preview','native-preview-plan',p,self.parents,draft=True)
        self.assertEqual(self.verdict()['verdict'],'FAIL')
    def test_stale_permission(self):
        self.authorize()
        self.request['pose']='drawing';self.put('request','data',self.request);self.make()
        with self.assertRaisesRegex(ValueError,'owner diagnostic permission'):W.command(self.ctx(),'/usr/bin/false')
    def test_guard_only_scene_exact_permission(self):
        self.put('sibling','data',{'format':'nonrole-control','value':1})
        self.plan=W.prepare(self.m,self.parents,R,{},guard_ids=['sibling'])
        p=self.base/'preview.json';p.write_bytes(W.canon(self.plan))
        self.m.register('preview','native-preview-plan',p.name,parents=self.parents,guard_parents=['sibling'],draft=True)
        self.assertIn('sibling',{x['id'] for x in self.plan['ancestors']})
        self.assertEqual({x['id'] for x in self.m.d['artifacts']['preview']['parents']},set(self.parents))
        self.authorize();self.assertFalse(W.command(self.ctx(),'/usr/bin/false')['runnable'])
        self.put('sibling','data',{'format':'nonrole-control','value':2})
        self.put('sibling','data',{'format':'nonrole-control','value':1})
        with self.assertRaises(ValueError):W.runtime_manifest(self.m.path,'preview','/usr/bin/false',self.m.d['artifacts']['preview']['sha256'],trust=self.m.trust)
    def test_guard_cannot_be_required_request(self):
        with self.assertRaises(ValueError):W.prepare(self.m,['guides'],R,{},guard_ids=['request'])
    def test_current_failed_ancestor(self):
        self.authorize()
        self.m.record('motion','test-fixture-failure','FAIL',[dict(rule='TEST',verdict='FAIL',observed='planted native fail')],rule_version='test')
        with self.assertRaisesRegex(ValueError,'failed registered preview input'):W.command(self.ctx(),'/usr/bin/false')
    def test_rate_exact_shared_physical_geometry(self):
        frames={}
        for rate in (24,48,60):
            self.request['rate']=rate;self.put('request','data',self.request);self.make()
            for f in self.plan['frames']:
                key=f['i'];scope=(f['camera'],f['primitives'])
                if key in frames:self.assertEqual(frames[key],scope)
                frames[key]=scope
        self.assertEqual(len(frames),16)
    def test_missing_camera_rig_prop(self):
        source=W.read(self.m.file('guides'));r=self.request
        for change in ('camera','rig','prop'):
            g=copy.deepcopy(source)
            if change=='camera':g['frames'][0].pop('camera')
            else:g['frames'][0]['blender_objects']=[p for p in g['frames'][0]['blender_objects'] if p['primitive']!=('capsule' if change=='rig' else 'finite_polygon')]
            with self.assertRaises((KeyError,ValueError)):
                W.build_scene(g,r,self.plan['guide'],self.plan['request'],self.plan['ancestors'])
    def test_capsule_closed_mesh(self):
        for a,b,r in [((1,0,0),(1,0,2),.25),((0,0,0),(0,0,0),.4)]:
            V,F=W.capsule_mesh(a,b,r);edges={}
            for f in F:
                for x,y in zip(f,f[1:]+f[:1]):
                    e=tuple(sorted((x,y)));edges[e]=edges.get(e,0)+1
            self.assertTrue(all(n==2 for n in edges.values()))
            self.assertEqual(len(V)-len(edges)+len(F),2)
            self.assertAlmostEqual(min(v[2] for v in V),a[2]-r)
            self.assertAlmostEqual(max(v[2] for v in V),b[2]+r)
if __name__=='__main__':unittest.main(verbosity=2)
