"""Data-only omitted-sibling guard controls; no playable media or real release."""
import copy,hashlib,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress')]
from manifest import Manifest,Blocked,fingerprint,record_fingerprint,dependency_refs,guard,promote
import keys
E=[dict(rule='TEST',verdict='PASS',observed='disposable metadata witness only')]
BAD=[dict(rule='TEST',verdict='FAIL',observed='planted sibling failure')]
POL=dict(raw=['data'],human={'playback':'owner'},gates={'check':{'test':'test-1'},'film':{'timeline':'mock-t','final-decoded':'mock-d','sequence':'mock-s','shot':'mock-sh','playback':'owner-1'}})
PREFIX=b'\x00\x00\x00\x14ftypqt  \x00\x00\x00\x00qt  '+b'inert metadata fixture'
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);base=Path(self.tmp.name)
        self.trust,P=keys.make(base/'keys',{'owner':'owner'});self.owner=P['owner'];d=base/'project';d.mkdir();self.m=Manifest(d/'manifest.json',project='guard-fixture',trust=self.trust);self.d=d
        self.put('source','data',b'source')
        self.put('direct','check',b'actual selected input',['source'])
        self.put('nested','check',b'guard-only ancestor',['source'])
        self.put('sibling','check',b'omitted sibling',['source'],['nested'])
        self.put('film','film',PREFIX,['direct'],['sibling'],name='fixture.mov')
        for i in ('direct','nested','sibling'):self.m.record(i,'test','PASS',E,rule_version='test-1')
        self.approve_film();self.m.source('original fixture',True,self.owner)
    def put(self,i,k,raw,parents=(),guards=(),name=None):
        p=self.d/(name or i+'.txt');p.write_bytes(raw)
        return self.m.register(i,k,p.name,parents=parents,guard_parents=guards)
    def approve_film(self):
        for gate,rv in POL['gates']['film'].items():
            self.m.record('film',gate,'PASS',E,rule_version=rv,by=self.owner if gate=='playback' else None)
    def witness(self,i,v,fp,g,rv):
        a=self.m.d['artifacts'][i];r=self.m.verdict(i,g,rv)
        return None if (a['version'],a['fp'])!=(v,fp) or not r else r['verdict']
    def failures(self,w=None):
        try:guard(self.m,['film'],POL,'release',w or self.witness);return set()
        except Blocked as e:return {(r['code'],r['artifact']) for r in e.problems}
    def test_legacy_exact_fingerprint_and_distinct_closure(self):
        a=self.m.d['artifacts']['direct']
        legacy=hashlib.sha256(json.dumps([a['kind'],a['sha256'],sorted((p['id'],p['fp'],p['version']) for p in a['parents']),None,None,False],sort_keys=True).encode()).hexdigest()
        self.assertEqual(a['fp'],legacy);self.assertEqual(record_fingerprint(a),legacy);self.assertNotIn('guard_parents',a)
        self.assertEqual(fingerprint(a['kind'],a['sha256'],a['parents'],None,None,False,None,[]),legacy)
        f=self.m.d['artifacts']['film'];self.assertEqual([x['id'] for x in f['parents']],['direct'])
        self.assertEqual([x['id'] for x in f['guard_parents']],['sibling'])
        self.assertEqual(self.m._upstream('film'),{'direct','source'})
        self.assertEqual(self.m._all_upstream('film'),{'direct','source','sibling','nested'})
        self.assertEqual(len(dependency_refs(f)),2);self.assertFalse(self.failures())
    def test_guard_and_nested_actual_gate_fail_and_unwitnessed(self):
        missing=self.failures(lambda i,*s:None if i in ('sibling','nested') else self.witness(i,*s))
        self.assertIn(('UNVERIFIED','sibling'),missing);self.assertIn(('UNVERIFIED','nested'),missing)
        self.m.record('nested','test','FAIL',BAD,rule_version='test-1')
        self.assertIn(('FAIL','nested'),self.failures())
        dest=self.d/'no-release.mov'
        with self.assertRaises(Blocked):promote(self.m,'film',POL,dest,self.witness)
        self.assertFalse(dest.exists());self.assertFalse(self.m.d['releases'])
    def test_guard_changed_then_reverted_invalidates_old_film_signatures(self):
        a=copy.deepcopy(self.m.d['artifacts']['film']);old=self.m.file('sibling').read_bytes();self.put('sibling','check',b'changed',['source'],['nested'])
        self.put('sibling','check',old,['source'],['nested'])
        self.assertEqual(self.m.d['artifacts']['sibling']['version'],3)
        self.assertIn(('STALE INPUT','film'),self.failures())
        self.m.record('sibling','test','PASS',E,rule_version='test-1')
        new=self.m.register('film','film','fixture.mov',parents=['direct'],guard_parents=['sibling'])
        self.assertEqual(new['sha256'],a['sha256']);self.assertNotEqual(new['fp'],a['fp']);self.assertEqual(new['version'],a['version']+1)
        self.assertIsNone(self.m.verdict('film','playback','owner-1'))
        self.assertIn(('STALE VERDICT','film'),self.failures())
        # Copy old signed approval onto new version: cannot survive fingerprint.
        v=next(v for v in self.m.d['verdicts'] if v['artifact']=='film' and v['gate']=='playback');v.update(version=new['version'],fp=new['fp']);self.m.save()
        self.assertIn(('BAD SIGNATURE','film'),self.failures())
    def test_invalid_omission_tamper_and_role_overlap(self):
        f=self.m.d['artifacts']['film'];old=copy.deepcopy(f['guard_parents'])
        f.pop('guard_parents');self.m.save();self.assertIn(('RECORD CHANGED','film'),self.failures())
        self.m.d['artifacts']['film']['guard_parents']=old;self.m.save();self.assertFalse(self.failures())
        self.m.d['artifacts']['film']['guard_parents'][0]['sha256']='1'*64;self.m.save()
        self.assertIn(('RECORD CHANGED','film'),self.failures())
        self.m.d['artifacts']['film']['guard_parents']=old;self.m.save()
        with self.assertRaises(ValueError):self.m.register('film','film','fixture.mov',parents=['direct'],guard_parents=['direct'])
        with self.assertRaises(ValueError):self.m.register('film','film','fixture.mov',parents=['direct'],guard_parents=['sibling','sibling'])
        with self.assertRaises(Blocked):self.m.register('film','film','fixture.mov',parents=['direct'])
    def test_guard_stale_registration_and_guard_cycles(self):
        self.m.file('sibling').write_text('changed but not registered')
        with self.assertRaises(Blocked):self.m.register('film','film','fixture.mov',parents=['direct'],guard_parents=['sibling'])
        self.assertIn(('STALE INPUT','film'),self.failures())
        with self.assertRaises(Blocked):self.m.register('source','data','source.txt',guard_parents=['film'])
        with self.assertRaises(Blocked):self.m.register('nested','check','nested.txt',parents=['source'],guard_parents=['film'])
        with self.assertRaises(Blocked):self.m.register('film','film','fixture.mov',guard_parents=['unknown'])
    def test_parented_source_guard_ancestry_permission(self):
        (self.d/'extra.txt').write_text('explicit panel bytes')
        self.m.register('src:extra','data','extra.txt',parents=['source'],guard_parents=['sibling'])
        self.assertFalse(self.m.source_ok());self.m.source('original fixture',True,self.owner)
        self.assertTrue(self.m.source_ok())
        self.put('nested','check',b'changed guard ancestor',['source'])
        self.assertFalse(self.m.source_ok())
if __name__=='__main__':unittest.main(verbosity=2)
