"""Private sealed metadata fixture only. No media, runtime, observer or provider."""
import os,sys,unittest,tempfile,hashlib,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from finish import art_dispatch as AD
from studio.transport_backends import selected_package as P,selected_verifier as V
from studio import art_transport as T
def hash(b):return hashlib.sha256(b).hexdigest()
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve();self.art={}
        for i,b in [('job',b'{"work":"original metadata"}'),('source',b'{"story":"original fixture"}'),('guard',b'{"private":"do not disclose"}')]:
            (self.root/(i+'.json')).write_bytes(b);self.art[i]=dict(id=i,version=1,fp='a'*64,sha256=hash(b),kind='data',draft=False,path=i+'.json')
        self.m=SimpleNamespace(root=self.root,d={'artifacts':self.art},trust=self.root/'test-trust')
        refs=[AD.ref(self.art[i]) for i in ('job','source')]
        self.t=dict(ticket_sha256='a'*64,authorization_sha256='b'*64,attempt_id='test',lease_sha256='c'*64,scope_sha256='d'*64,source_refs=refs,source_roster_sha256=AD.digest(refs),fixture=True,actual_binary_verified=False,guard_pins={'private':'guard'})
        self.folder=self.root/'sealed';self.folder.mkdir(mode=0o700)
    def tearDown(self):
        if self.folder.is_dir() and not self.folder.is_symlink():os.chmod(self.folder,0o700)
        self.tmp.cleanup()
    def seal(self):
        d=P.copy_rows(self.folder,self.t,P.rows(self.m,self.t));os.chmod(self.folder,0o500);return d
    def test_exact_selected_not_guard(self):
        d=self.seal();v=V.verify_files(self.m,self.t,self.folder)
        self.assertTrue(v['independent_bytes_verified']);self.assertFalse(v['os_isolation_verified']);self.assertFalse(v['may_launch']);self.assertEqual(v['files'],2)
        self.assertEqual(v['sealed_inputs_sha256'],hash(AD.canon(d)))
        self.assertEqual(set(os.listdir(self.folder)),{P.MANIFEST,'input-0000.json','input-0001.json'})
        self.assertFalse(any(b'private' in (self.folder/z).read_bytes() and b'do not disclose' in (self.folder/z).read_bytes() for z in os.listdir(self.folder)))
        self.assertNotIn('guard_pins',d)
    def test_source_changed(self):
        self.seal();(self.root/'source.json').write_text('changed original source')
        with self.assertRaises(P.Refused):V.verify_files(self.m,self.t,self.folder)
    def test_package_changes(self):
        self.seal();os.chmod(self.folder,0o700)
        (self.folder/'extra').write_text('unexpected');os.chmod(self.folder,0o500)
        with self.assertRaises(P.Refused):V.verify_files(self.m,self.t,self.folder)
        os.chmod(self.folder,0o700);(self.folder/'extra').unlink();os.chmod(self.folder,0o500)
        f=self.folder/'input-0001.json';os.chmod(f,0o600)
        with self.assertRaises(P.Refused):V.verify_files(self.m,self.t,self.folder)
        f.write_text('foreign same output');os.chmod(f,0o400)
        with self.assertRaises(P.Refused):V.verify_files(self.m,self.t,self.folder)
    def test_symlink_and_hardlink(self):
        src=self.root/'source.json';real=self.root/'original.json';src.rename(real);src.symlink_to(real)
        with self.assertRaises(P.Refused):self.seal()
        src.unlink();os.link(real,src)
        with self.assertRaises(P.Refused):
            with P.open_exact(src):pass
    def test_ref_swap(self):
        for mutation in ('version','fingerprint','sha256','kind','draft'):
            t=copy.deepcopy(self.t);t['source_refs'][0][mutation]='changed';t['source_roster_sha256']=AD.digest(t['source_refs'])
            with self.assertRaises(P.Refused):P.rows(self.m,t)
        t=copy.deepcopy(self.t);t['source_refs']=[t['source_refs'][0]]*2;t['source_roster_sha256']=AD.digest(t['source_refs'])
        with self.assertRaises(P.Refused):P.rows(self.m,t)
    def test_no_scope_no_source(self):
        store=SimpleNamespace(mode='fixture')
        with patch.object(P,'copy_rows',side_effect=AssertionError('must not read selected source')),patch.object(V,'verify_files',side_effect=AssertionError('must not read package without live scope')):
            with self.assertRaises(P.Refused):
                with P.live_package(self.m,store,None,self.t,{},ROOT,{}):pass
            with self.assertRaises(P.Refused):V.verify(self.m,store,None,self.t,{},ROOT,{},self.folder)
        with self.assertRaises(P.Refused):P.current_package(self.t)
        with patch.object(P,'live_package',side_effect=AssertionError('not before authorization')):
            self.assertEqual(T.dispatch(None,None,'test',{}, {},root=ROOT,project={},code_only=True)['status'],'BLOCKED_BEFORE_BEGIN')
    def test_replaced_destination_before_copy(self):
        fd=os.open(self.folder,os.O_RDONLY|os.O_DIRECTORY)
        other=self.root/'old';self.folder.rename(other);self.folder.mkdir(mode=0o700)
        try:
            with patch.object(P,'open_exact',side_effect=AssertionError('source read with replaced destination')):
                with self.assertRaises(P.Refused):P.copy_rows(self.folder,self.t,P.rows(self.m,self.t),directory_fd=fd)
        finally:os.close(fd)
    def test_missing_begin_before_source(self):
        from studio import signer as SG
        ident={'fixture':'metadata only'};fake_store=SimpleNamespace(mode='live',ident=ident,_load=lambda h:({},{'head':h}),_runtime_row=lambda s,i:({'begin':None,'started':None,'uncertain':False},None,None))
        with patch.object(P.DS,'identity',return_value=ident),patch.object(T,'guard_current',side_effect=AssertionError('no BEGIN must not read guard/source')):
            self.m.trust=SG.PINNED
            with self.assertRaises(P.Refused):P.authorize(self.m,fake_store,'a'*64,self.t|{'fixture':False,'actual_binary_verified':True},{},ROOT,{})
    def test_attestation_requires_current_helper_code(self):
        b=dict(adapter='fixture',executor_id='fixture',code_sha256='a'*64,executable_sha256='a'*64,command_sha256='a'*64,isolation_sha256='a'*64)
        p=T.selected_code_pins();att=dict(format='art-isolated-transport-attestation-2',**b,**p,verifier_code_sha256='b'*64,verification_scope='INDEPENDENT_SEALED_INPUT_AND_OS_ISOLATION')
        self.assertEqual(T.attestation_shape(att,b,p),att)
        for k,v in [('format','art-isolated-transport-attestation-1'),('selected_packager_sha256','c'*64),('selected_verifier_sha256','d'*64),('supervisor_sha256','e'*64)]:
            with self.assertRaises(T.Refused):T.attestation_shape(att|{k:v},b,p)
    def test_actual_backend_not_enrolled(self):
        from finish import art_execution as AE
        self.assertFalse(AE.EXECUTOR_ENROLLED)
if __name__=='__main__':unittest.main()
