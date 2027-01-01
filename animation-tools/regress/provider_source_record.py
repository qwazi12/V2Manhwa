"""Pure registered provider source controls, no invocation/actual media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from manifest import Manifest
from studio import provider_source_record as P,provider_guard as G
from finish import art_dispatch as AD,production_cels as PC
import gateset as GS,policy as PL
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.h=Path(self.tmp.name).resolve();self.m=Manifest(self.h/'manifest.json','provider-source-fixture')
    def tearDown(self):self.tmp.cleanup()
    def reg(self,i,k,v,parents=(),guards=()):
        f=self.h/(i+'.json');f.write_bytes(v if isinstance(v,bytes) else G.canon(v));self.m.register(i,k,f.name,parents=parents,guard_parents=guards);return f
    def gate(self,i,g):
        return GS.run_gates(self.m,i,PL.POLICY,GS.Ctx(ROOT,{},self.m.file(i),m=self.m,id=i))[g]
    def make_request(self):
        self.reg('story','data',{'fixture':'source'})
        execution=['provider-executable','provider-config','provider-command','provider-model']
        for k in execution:self.reg(k,k,{'fixture':k})
        A=self.m.d['artifacts'];er=[AD.ref(A[k]) for k in execution];src=[AD.ref(A['story'])]
        s=dict(project=self.m.project,stage='drawing',role='painter',provider='codex',operation='generate-image',model='test-model',
               executable='/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex',executable_sha256=er[0]['sha256'],executable_version='test descriptor',config_sha256=er[1]['sha256'],command_sha256=er[2]['sha256'],auth_channel=G.PROVIDERS['codex'],source_refs=src,execution_refs=er,environment=G.ENV.copy())
        q=dict(format='provider-request-1',scope=s,attempt_id='test-attempt',ordinal=1,timeout_ms=1000,quote_micro=0,quota_units=1,credit_units=0)
        ids=['story']+execution;self.reg('request','provider-request',q,ids);return q,ids
    def test_exact_request(self):
        self.make_request();self.assertEqual(self.gate('request','source-record'),'PASS')
        self.assertIn('not a budget',self.m.verdict('request','source-record')['evidence'][0]['observed'])
    def test_guard_only_and_stale_request(self):
        q,ids=self.make_request();self.m.register('request','provider-request','request.json',parents=ids[1:],guard_parents=['story'])
        self.assertEqual(self.gate('request','source-record'),'FAIL')
        self.m.register('request','provider-request','request.json',parents=ids)
        self.m.file('provider-model').write_text('changed');self.assertEqual(self.gate('request','source-record'),'FAIL')
    def make_billing(self):
        self.reg('source','data',{'fixture':'input'});self.reg('jobs',PC.JOB_KIND,{'fixture':'no approval'},['source']);A=self.m.d['artifacts']
        H='1'*64;auth=dict(format=PC.AUTH_FORMAT,version=PC.AUTH_FORMAT,project=self.m.project,issued_ns=1,job_set=AD.pin(A['jobs']),jobs=[H],inputs=[AD.pin(A['source'])],closure_sha256=H,provider_request_sha256=H,scope_sha256=H,budget=dict(id='fixture',version=1,sha256=H,preflight_sha256=H,readiness_sha256=H,signed_events=[],trust_sha256=H),reservation=dict(attempt_id='fixture',ordinal=1,reserved_micro=0,quota_units=1,credit_units=0,deadline_ns=2),owner_art_event='fixture',source_event='fixture',executable_sha256=H,command_sha256=H,adapter='fixture-adapter',may_launch=False,provider_invoked=False)
        auth['authorization_sha256']=AD.digest(auth);PC.auth_shape(auth);self.reg('auth','art-execution-authorization',auth,['jobs']);self.reg('bill','provider-billing-record',b'fixture receipt bytes, origin unproved',['auth'])
    def test_billing_structure_only(self):
        self.make_billing();self.assertEqual(self.gate('bill','source-record'),'PASS')
        self.assertIn('independently verified',self.m.verdict('bill','source-record')['evidence'][0]['observed'])
        self.assertEqual(PL.POLICY['gates']['art-execution-authorization']['live-authority'],'art-live-authority-1')
    def test_billing_media_or_guard_refused(self):
        self.make_billing()
        # Signature-only nonplayable stand-in, never a generated image.
        self.m.file('bill').write_bytes(b'\x89PNG\r\n\x1a\n');self.m.register('bill','provider-billing-record','bill.json',['auth'])
        self.assertEqual(self.gate('bill','source-record'),'FAIL')
        self.m.file('bill').write_bytes(b'fixture billing bytes');self.m.register('bill','provider-billing-record','bill.json',[],guard_parents=['auth'])
        self.assertEqual(self.gate('bill','source-record'),'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
