"""Registered source-only and historical signed provider records. No launch."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import importlib.util
spec=importlib.util.spec_from_file_location("source_fixture",ROOT/"regress/provider_source_record.py");SOURCE=importlib.util.module_from_spec(spec);spec.loader.exec_module(SOURCE)
import f4_provider_guard as F
from studio import provider_doc_record as R,provider_guard as G
from finish import art_dispatch as AD
from manifest import Manifest
class Tests(SOURCE.Tests):
    @classmethod
    def setUpClass(cls):F.Controls.setUpClass();cls.signer=F.Controls()
    @classmethod
    def tearDownClass(cls):F.Controls.tearDownClass()
    def setup(self):
        self.m=Manifest(self.h/'manifest.json',self.m.project,trust=self.signer.trust)
        q,ids=self.make_request()
        _,b,p,r,l,_=self.signer.fixture()
        for z in (b,p,r,l):z['project']=self.m.project
        b['scope']=q['scope'];p['scope_sha256']=r['scope_sha256']=l['scope_sha256']=G.digest(q['scope']);l['budget_sha256']=G.digest(b)
        for k in R.EVIDENCE:self.reg(k,k,{'fixture':'independent review still owed'})
        p['evidence_refs']=[AD.ref(self.m.d['artifacts'][k]) for k in R.EVIDENCE[:3]]
        r['evidence_refs']=[AD.ref(self.m.d['artifacts'][R.EVIDENCE[3]])]
        for k,z,role,ps in [('provider-budget',b,'owner',['request']),('provider-preflight',p,'reviewer',['request',*R.EVIDENCE[:3]]),('provider-readiness',r,'reviewer',['request',R.EVIDENCE[3]])]:
            self.reg(k,k,self.signer.sign(k,z,role),ps)
        self.reg('provider-ledger','provider-ledger',l,['request','provider-budget'])
        return b,p,r,l
    def test_structural_source(self):
        self.reg('tool','provider-executable',b'fixture only');self.m.file('tool').chmod(0o700)
        self.assertEqual(self.gate('tool','source-record'),'PASS')
        self.reg('proof','provider-quota-attestation',{'fixture':True})
        self.assertEqual(self.gate('proof','source-record'),'PASS')
        from studio import policy as PL
        self.assertIn('provider-quota-attestation-review',PL.POLICY['human'])
    def test_nonmedia_and_executable(self):
        self.reg('tool','provider-executable',b'fixture only');self.assertEqual(self.gate('tool','source-record'),'FAIL')
        self.reg('proof','provider-quota-attestation',b'\x89PNG\r\n\x1a\n');self.assertEqual(self.gate('proof','source-record'),'FAIL')
    def test_signed_documents(self):
        self.setup()
        for k in R.DOC:self.assertEqual(self.gate(k,'document'),'PASS',self.m.verdict(k,'document'))
    def test_wrong_scope_signature_and_guard(self):
        b,p,r,l=self.setup();k='provider-readiness'
        self.m.register(k,k,k+'.json',['request'],guard_parents=[R.EVIDENCE[3]])
        self.assertEqual(self.gate(k,'document'),'FAIL')
        r['scope_sha256']='0'*64;self.reg(k,k,self.signer.sign(k,r,'reviewer'),['request',R.EVIDENCE[3]])
        self.assertEqual(self.gate(k,'document'),'FAIL')
        k='provider-budget';self.reg(k,k,self.signer.sign(k,b,'reviewer'),['request'])
        self.assertEqual(self.gate(k,'document'),'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
