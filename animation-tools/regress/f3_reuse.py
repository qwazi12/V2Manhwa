"""F3: synthetic disk/manifest fixtures and disposable test keys only. No rendering."""
import copy, json, sys, tempfile, unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from assets import reuse as U
from manifest import Manifest
import gateset, keys, rigcontract
POL=gateset.CK.POLICY

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        top=Path(self.tmp.name);self.base=top/'project';self.base.mkdir()
        trust,people=keys.make(top/'people',{'owner':'owner','reviewer':'reviewer'})
        self.m=Manifest(self.base/'manifest.json',project='synthetic-f3',trust=trust);self.owner=people['owner'];self.reviewer=people['reviewer']
        self.put('worker','code',b'worker-v1\n');self.put('rules','code',b'rules-v1\n')
        self.create('ada','panel-ada');self.create('bea','panel-bea');self.renew_source()
    def renew_source(self):
        # Disposable fixture owner explicitly re-approves changed exact roots;
        # this never carries an old permission forward or changes product approvals.
        self.m.source('made-up source for F3 tests',True,self.owner);self.assertTrue(self.m.source_ok())
    def put(self,i,kind,content,parents=(),draft=False):
        p=self.base/(i+'.dat');p.write_bytes(content);return self.m.register(i,kind,p.name,parents,draft=draft)
    def scope(self,actor):return dict(series='synthetic-series',source_chapter=2,actor=actor,side='both',costume='geometry-only',state='geometry-only',prop=None,prop_owner=None,shot=None,camera=None)
    def sheet(self,actor):return dict(format='model-sheet-1',id=actor+'-sheet',version=1,character=actor,fixture=False,skeleton='humanoid',unit='m',rest={k:.3 for k in rigcontract.HUMANOID})
    def approve(self,i,who=None,rule=None):
        rv=rule or POL['gates']['design']['design'];self.m.record(i,'design','PASS',[dict(rule='approval',verdict='PASS',observed='synthetic owner-approved geometry, not real production artwork')],rule_version=rv,by=who or self.owner)
    def witness(self,i):gateset.run_gates(self.m,i,POL,gateset.Ctx(R,{},self.m.file(i),m=self.m,id=i))
    def create(self,actor,panel):
        self.put(panel,'panel',('synthetic '+actor).encode())
        deps=dict(source=[panel],worker=['worker'],rules=['rules']);q=U.request(self.m,'design',self.scope(actor),'design',deps)
        self.put('req-'+actor,'data',U.canonical(q),[r['id'] for r in q['dependencies']]);self.put('asset-'+actor,'design',U.canonical(self.sheet(actor)),[r['id'] for r in q['dependencies']]+['req-'+actor]);self.approve('asset-'+actor);self.witness('asset-'+actor)
        setattr(self,'q_'+actor,q)
    def look(self,actor='ada',q=None,**kw):
        return U.lookup(self.m,q or getattr(self,'q_'+actor),'req-'+actor,'asset-'+actor,policy=kw.get('policy',POL),witness=kw.get('witness',gateset.witness(self.m)),target_chapter=kw.get('target',3))
    def miss(self,*args,**kw):
        r=self.look(*args,**kw);self.assertEqual(r['status'],'MISS',r);self.assertFalse(r['production_eligible']);return r['why']
    def hit(self,*args,**kw):
        r=self.look(*args,**kw);self.assertEqual(r['status'],'HIT',r);self.assertFalse(r['production_eligible']);return r
    def test_exact_hit_repeat_no_write(self):
        before=self.m.path.read_bytes();a=self.hit();b=self.hit();self.assertEqual(a,b);self.assertEqual(before,self.m.path.read_bytes());self.assertEqual(a['request_key'],U.key(self.q_ada))
    def test_selective_source_change(self):
        self.put('panel-ada','panel',b'changed');self.assertIn('source permission',self.miss());self.assertIn('source permission',self.miss('bea'));self.renew_source();self.miss();self.hit('bea')
    def test_worker_rule_change_all_miss(self):
        self.put('worker','code',b'changed');self.assertFalse(self.m.source_ok());self.renew_source();self.miss();self.miss('bea')
    def test_source_restore_version_no_revival(self):
        original=self.m.file('panel-ada').read_bytes();self.put('panel-ada','panel',b'changed');self.put('panel-ada','panel',original);self.assertEqual(self.m.d['artifacts']['panel-ada']['version'],3);self.assertFalse(self.m.source_ok());self.renew_source();self.miss();self.hit('bea')
    def test_wrong_scope_actor_side_series_chapter_costume_state_prop_camera(self):
        for k,v in [('actor','bea'),('side','L'),('series','other-series'),('source_chapter',1),('costume','new'),('state','wounded'),('shot','a'),('camera','other')]:
            q=copy.deepcopy(self.q_ada);q['scope'][k]=v;self.miss(q=q)
        q=copy.deepcopy(self.q_ada);q['scope'].update(prop='staff',prop_owner='bea');self.assertIn('prop owner',self.miss(q=q))
    def test_target_before_source(self):self.assertIn('later than target',self.miss(target=1))
    def test_wrong_candidate_even_valid_other_actor(self):
        r=U.lookup(self.m,self.q_ada,'req-bea','asset-bea',policy=POL,witness=gateset.witness(self.m),target_chapter=3);self.assertEqual(r['status'],'MISS')
    def test_wrong_actual_sheet_signed_with_correct_request(self):
        # Valid differently named geometry, owner signed and real checker PASS; still misses.
        p=[x['id'] for x in self.q_ada['dependencies']]+['req-ada'];self.put('asset-ada','design',U.canonical(self.sheet('bea')),p);self.approve('asset-ada');self.witness('asset-ada');self.assertIn('different actor',self.miss())
    def test_fake_request_change_on_disk(self):
        self.m.file('req-ada').write_bytes(U.canonical(self.q_bea));self.assertIn('content hash',self.miss())
    def test_missing_current_dependency(self):
        self.m.file('panel-ada').unlink();self.assertIn('source permission',self.miss());self.assertIn('source permission',self.miss('bea'))
        # No owner signature can be renewed while a registered source is absent.
        with self.assertRaises((ValueError,OSError)):self.renew_source()
    def test_corrupt_candidate(self):self.m.file('asset-ada').write_bytes(b'changed');self.assertIn('content hash',self.miss())
    def test_duplicate_role_or_missing_role(self):
        q=copy.deepcopy(self.q_ada);q['dependencies'].append(copy.deepcopy(q['dependencies'][0]));self.assertIn('duplicate',self.miss(q=q));q=copy.deepcopy(self.q_ada);q['dependencies'].pop();self.assertIn('missing mandatory',self.miss(q=q))
    def test_missing_machine_witness(self):self.assertIn('gate proof blocked',self.miss(witness=lambda *a:None))
    def test_reviewers_cannot_approve_design(self):
        self.approve('asset-ada',self.reviewer);self.assertIn('BAD SIGNATURE',self.miss())
    def test_source_permission_removed(self):self.m.source('same source',False);self.assertIn('source permission',self.miss())
    def test_rule_version_changed_or_unbuilt(self):
        p=copy.deepcopy(POL);p['gates']['design']['design']='owner-design-2';self.assertIn('STALE VERDICT',self.miss(policy=p));p['gates']['design']['design']='not-built';self.assertIn('NOT BUILT',self.miss(policy=p))
    def test_rollback_output_needs_new_approval(self):
        old=self.m.file('asset-ada').read_bytes();parents=[r['id'] for r in self.q_ada['dependencies']]+['req-ada'];self.put('asset-ada','design',U.canonical(self.sheet('other')),parents);self.put('asset-ada','design',old,parents);self.witness('asset-ada');self.assertIn('STALE VERDICT',self.miss())
    def test_symlink_candidate(self):
        p=self.m.file('asset-ada');q=self.base/'other-file';p.rename(q);p.symlink_to(q);self.assertIn('symlink',self.miss())
    def test_relative_path_escape(self):
        p=self.m.file('asset-ada');q=self.base.parent/'outside.dat';p.rename(q);parents=[r['id'] for r in self.q_ada['dependencies']]+['req-ada'];self.m.register('asset-ada','design','../outside.dat',parents);self.assertIn('unsafe registered path',self.miss())
    def test_hardlink_dependency_alias(self):
        p=self.m.file('rules');p.unlink();p.hardlink_to(self.m.file('worker'));self.m.register('rules','code',p.name)
        q=U.request(self.m,'design',self.scope('ada'),'design',dict(source=['panel-ada'],worker=['worker'],rules=['rules']));self.put('req-ada','data',U.canonical(q),[r['id'] for r in q['dependencies']]);self.put('asset-ada','design',U.canonical(self.sheet('ada')),[r['id'] for r in q['dependencies']]+['req-ada']);self.approve('asset-ada');self.witness('asset-ada');self.assertFalse(self.m.source_ok());self.renew_source();self.assertIn('hard-linked',self.miss(q=q))
    def test_manifest_changed_since_read(self):
        n=Manifest(self.m.path,project=self.m.project,trust=self.m.trust);n.source('changed',False);self.assertIn('manifest changed',self.miss())
    def test_hidden_inputs_in_prior_recipe(self):
        # Re-register a valid, signed artifact with unexpected extra direct parent.
        self.put('hidden','data',b'extra unpublished input');self.renew_source();parents=[r['id'] for r in self.q_ada['dependencies']]+['req-ada','hidden'];self.put('asset-ada','design',U.canonical(self.sheet('ada')),parents);self.approve('asset-ada');self.witness('asset-ada')
        q=U.request(self.m,'rig',self.scope('ada'),'rig',dict(source=['panel-ada'],design=['asset-ada'],worker=['worker'],rules=['rules']));self.put('req-rig','data',U.canonical(q),[r['id'] for r in q['dependencies']]);self.put('rig-ada','rig',U.canonical(rigcontract.extract([self.m.file('asset-ada')])),[r['id'] for r in q['dependencies']]+['req-rig']);self.witness('rig-ada')
        a=U.lookup(self.m,q,'req-rig','rig-ada',policy=POL,witness=gateset.witness(self.m),target_chapter=3);self.assertEqual(a['status'],'MISS',a);self.assertIn('undeclared or missing recipe parents',a['why'])
    def test_hidden_request_parent(self):
        self.put('hidden','data',b'extra unpublished input');self.renew_source();self.put('req-ada','data',U.canonical(self.q_ada),['hidden']);self.put('asset-ada','design',U.canonical(self.sheet('ada')),[r['id'] for r in self.q_ada['dependencies']]+['req-ada']);self.approve('asset-ada');self.witness('asset-ada');self.assertIn('request has undeclared',self.miss())
    def test_cross_series_rig_from_existing_approved_design(self):
        scope=self.scope('ada');scope['series']='other-series';q=U.request(self.m,'rig',scope,'rig',dict(source=['panel-ada'],design=['asset-ada'],worker=['worker'],rules=['rules']));self.put('req-rig','data',U.canonical(q),[r['id'] for r in q['dependencies']]);self.put('rig-ada','rig',U.canonical(rigcontract.extract([self.m.file('asset-ada')])),[r['id'] for r in q['dependencies']]+['req-rig']);self.witness('rig-ada')
        a=U.lookup(self.m,q,'req-rig','rig-ada',policy=POL,witness=gateset.witness(self.m),target_chapter=3);self.assertEqual(a['status'],'MISS',a);self.assertIn('scope differs: asset-ada/series',a['why'])
    def test_bound_rig_reuse(self):
        q=U.request(self.m,'rig',self.scope('ada'),'rig',dict(source=['panel-ada'],design=['asset-ada'],worker=['worker'],rules=['rules']));self.put('req-rig','data',U.canonical(q),[r['id'] for r in q['dependencies']]);self.put('rig-ada','rig',U.canonical(rigcontract.extract([self.m.file('asset-ada')])),[r['id'] for r in q['dependencies']]+['req-rig']);self.witness('rig-ada')
        a=U.lookup(self.m,q,'req-rig','rig-ada',policy=POL,witness=gateset.witness(self.m),target_chapter=3);self.assertEqual(a['status'],'HIT',a)
        self.put('panel-ada','panel',b'changed');self.assertFalse(self.m.source_ok());self.renew_source();a=U.lookup(self.m,q,'req-rig','rig-ada',policy=POL,witness=gateset.witness(self.m),target_chapter=3);self.assertEqual(a['status'],'MISS',a)

if __name__=='__main__':unittest.main(verbosity=2)
