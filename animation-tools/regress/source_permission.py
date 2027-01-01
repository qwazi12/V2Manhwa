"""Data-only source permission and delivery boundary controls.
Disposable test identities. All 'movie' bytes below are deliberately tiny
non-playable container-prefix data, never encoding, upload or real release.
"""
import copy,json,sys,tempfile,unittest,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress')]
from manifest import Manifest,Blocked,promote,delivery_kind,SOURCE_RULE
import keys
POL=dict(raw=['panel','data','code','report'],internal=['renderresult'],human={'playback':'owner'},gates={'film':{'timeline':'mock-t','final-decoded':'mock-d','sequence':'mock-s','shot':'mock-sh','playback':'owner-1'},'renderresult':{'backend':'mock-b'}})
# Deliberately incomplete non-media container prefix. No actual codec proof.
PREFIX=b'\x00\x00\x00\x14ftypqt  \x00\x00\x00\x00qt  '+b'metadata fixture only'
E=[dict(rule='TEST',verdict='PASS',observed='throwaway test stub, no codec or release authority')]
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name)
        self.trust,self.people=keys.make(self.base/'throwaway-signers',{'owner':'owner','reviewer':'reviewer'})
        self.p=self.base/'one';self.p.mkdir();self.m=self.project(self.p)
    def project(self,p,raw=b'source bytes'):
        p.mkdir(exist_ok=True);m=Manifest(p/'manifest.json',project='same name',trust=self.trust)
        (p/'source.txt').write_bytes(raw);m.register('src:A','data','source.txt')
        return m
    def sign(self,m=None):m=m or self.m;m.source('synthetic original',True,by=self.people['owner'],note='unit test only');self.assertTrue(m.source_ok())
    def mock_film(self,m=None):
        m=m or self.m;(m.root/'internal-prefix.mov').write_bytes(PREFIX);m.register('final','film','internal-prefix.mov',parents=['src:A'])
        for gate,rv in POL['gates']['film'].items():m.record('final',gate,'PASS',E,rule_version=rv,by=self.people['owner'] if gate=='playback' else None)
    @staticmethod
    def witness(i,v,fp,g,rv):return 'PASS'
    def test_valid_scope_and_nonplayable_boundary_control(self):
        self.sign();old=self.m.d['source']['scope'];self.mock_film();self.assertTrue(self.m.source_ok())
        self.assertEqual(self.m.d['source']['scope'],old);q=self.p/'fixture-copy.mov'
        # Historical generic owner PASS is no longer a final delivery proof.
        with self.assertRaises(Blocked):promote(self.m,'final',POL,q,self.witness)
        self.assertFalse(q.exists());self.assertFalse(self.m.d['releases'])
    def test_source_changed_then_restored_reregister(self):
        self.sign();q=self.p/'source.txt';old=q.read_bytes()
        q.write_bytes(b'different');self.assertFalse(self.m.source_ok())
        self.m.register('src:A','data',q.name);self.assertFalse(self.m.source_ok())
        q.write_bytes(old);self.m.register('src:A','data',q.name);self.assertFalse(self.m.source_ok())
        self.assertEqual(self.m.d['artifacts']['src:A']['version'],3)
        self.sign()
        # Idempotent register exact same path/version/bytes is not a change.
        self.m.register('src:A','data',q.name);self.assertTrue(self.m.source_ok())
    def test_source_record_scope_copy_and_manifest_clone(self):
        self.sign();a=self.project(self.base/'two',b'other source')
        a.d['source']=copy.deepcopy(self.m.d['source']);a.save();self.assertFalse(a.source_ok())
        b=self.project(self.base/'three');b.d['source']=copy.deepcopy(self.m.d['source']);b.save();self.assertFalse(b.source_ok())
        # Whole manifest (including identity nonce) cloned into another root.
        dest=self.base/'clone';shutil.copytree(self.p,dest)
        c=Manifest(dest/'manifest.json',project='same name',trust=self.trust);self.assertFalse(c.source_ok())
    def test_added_roots_path_substitution_and_stale_snapshot(self):
        self.sign();stale=Manifest(self.m.path,project='same name',trust=self.trust)
        (self.p/'new.txt').write_text('added');self.m.register('other','data','new.txt');self.assertFalse(self.m.source_ok());self.assertFalse(stale.source_ok())
        self.sign();(self.p/'replacement.txt').write_bytes((self.p/'source.txt').read_bytes());self.m.register('src:A','data','replacement.txt')
        self.assertFalse(self.m.source_ok())
        self.sign();stale=Manifest(self.m.path,project='same name',trust=self.trust);self.m.source('synthetic original',False)
        self.assertFalse(stale.source_ok());self.assertFalse(self.m.source_ok())
    def test_resealed_scope_and_exact_file_replacement(self):
        self.sign();old=copy.deepcopy(self.m.d['source']);q=self.p/'source.txt'
        raw=q.read_bytes();q.write_bytes(b'changed');q.write_bytes(raw)
        self.assertFalse(self.m.source_ok()) # even unregistered rewrite-back
        self.m.d['source']['scope']=self.m.source_scope();self.m.save()
        self.assertFalse(self.m.source_ok()) # can't edit scope and retain signature
        self.sign();r=self.p/'tmp.txt';r.write_bytes(raw);r.replace(q)
        self.assertFalse(self.m.source_ok()) # exact bytes, different file identity
    def test_parented_source_and_revoked_scope(self):
        self.sign();(self.p/'panel.txt').write_text('new source panel');self.m.register('panel','panel','panel.txt',parents=['src:A'])
        self.assertFalse(self.m.source_ok());self.sign()
        (self.p/'source.txt').write_text('changed upstream');self.assertFalse(self.m.source_ok())
    def test_old_signature_empty_scope_and_wrong_role(self):
        # Construct a genuine old-format test signature, not a fake key or
        # altered production signature. It must be denied now.
        with self.m._tx():
            sg=self.m._sign(self.people['owner'],'owner',action='source',i=None,gate='',rule_version='',finding='',decision='authorised',evidence={'origin':'legacy','note':'test'})
            self.m.d['source']=dict(origin='legacy',note='test',authorised=True,**sg)
        self.assertFalse(self.m.source_ok());self.sign()
        with self.assertRaises(ValueError):self.m.source('synthetic original',True,by=self.people['reviewer'],note='wrong role')
        ghost=self.base/'empty';ghost.mkdir();m=Manifest(ghost/'manifest.json',project='same name',trust=self.trust)
        with self.assertRaises(ValueError):m.source('synthetic original',True,by=self.people['owner'])
        self.assertFalse(m.source_ok())
    def test_release_only_final_kind_and_complete_owner_gate(self):
        self.sign();q=self.p/'raw-prefix.mov';q.write_bytes(PREFIX)
        self.m.register('raw','data',q.name,parents=['src:A'])
        self.m.register('internal','renderresult',q.name,parents=['src:A'])
        self.mock_film();bad=copy.deepcopy(POL);bad['human'].pop('playback')
        for i,p in [('raw',POL),('internal',POL),('final',bad)]:
            dest=self.p/('refused-'+i+'.mov')
            with self.assertRaises(Blocked):promote(self.m,i,p,dest,self.witness)
            self.assertFalse(dest.exists())
        self.assertFalse(delivery_kind('data',POL));self.assertFalse(delivery_kind('film',bad))
        self.assertFalse(delivery_kind('film',POL))
        with self.assertRaises(Blocked):promote(self.m,'final',POL,self.p/'wrong.mp4',self.witness)
        q=self.p/'invalid.mov';q.write_text('not a movie');self.m.register('badfilm','film',q.name,parents=['src:A'])
        for g,rv in POL['gates']['film'].items():self.m.record('badfilm',g,'PASS',E,rule_version=rv,by=self.people['owner'] if g=='playback' else None)
        with self.assertRaises(Blocked):promote(self.m,'badfilm',POL,self.p/'wrong.mov',self.witness)
        self.assertFalse(self.m.d['releases'])
if __name__=='__main__':unittest.main(verbosity=2)
