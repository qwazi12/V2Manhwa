"""Pure JSON records and disposable keys, no media or provider execution."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from studio import art_terminal_verifier as V,art_executor_runtime as RT
from finish import art_dispatch as AD,production_cels as PC
from studio.manifest import Manifest
from regress import keys
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);root=Path(self.tmp.name).resolve();self.p=root/'project';self.p.mkdir();trust,self.people=keys.make(root/'keys',{'owner':'owner','reviewer':'reviewer','stranger':None});self.m=Manifest(self.p/'manifest.json','proof-test',trust=trust);self.job='1'*64
        self.put('source','source',{'original':True});self.put('jobs',PC.JOB_KIND,{'jobs':[self.job]},['source']);self.m.source('original synthetic test',True,by=self.people['owner'],note='test only');self.sign('jobs',AD.AUTH_GATE,AD.AUTH_RULES,who='owner')
        q=dict(format='provider-request-1',scope=dict(operation='generate-image',project='proof-test',provider='gemini-api'),attempt_id='attempt-1',ordinal=1,timeout_ms=1,quote_micro=100,quota_units=1,credit_units=0);self.put('request','provider-request',q,['jobs'])
        a=dict(format=PC.AUTH_FORMAT,version=PC.AUTH_FORMAT,project='proof-test',issued_ns=10,job_set=self.pin('jobs'),jobs=[self.job],inputs=[self.pin('source')],closure_sha256=PC.closure_digest(self.m,'jobs'),provider_request_sha256=self.pin('request')['sha256'],scope_sha256=AD.digest(q['scope']),budget=dict(id='budget',version=1,sha256='4'*64,preflight_sha256='5'*64,readiness_sha256='6'*64,signed_events=['e'],trust_sha256='7'*64),reservation=dict(attempt_id='attempt-1',ordinal=1,reserved_micro=100,quota_units=1,credit_units=0,deadline_ns=50),owner_art_event=self.m.verdict('jobs',AD.AUTH_GATE,AD.AUTH_RULES)['event'],source_event=self.m.d['source']['event'],executable_sha256='8'*64,command_sha256='9'*64,adapter='future-executor',may_launch=False,provider_invoked=False)
        a['authorization_sha256']=AD.digest(a);self.a=a;self.put('auth','art-execution-authorization',a,['jobs']);common=V.common(a);term=dict(format=PC.RECEIPT_EVIDENCE,**{k:common[k] for k in ('project','authorization_sha256','provider_request_sha256','attempt_id','adapter','executable_sha256','command_sha256')},status='completed',files=[dict(job=self.job,canvas=[16,16],sha256='a'*64,bytes=20)])
        self.put('delivery','provider-terminal-delivery-evidence',term,['auth','jobs']);self.sign('delivery','executor-delivery-content','executor-delivery-content-1')
        backend={'fixture-record-only':True};begin=dict(format=RT.BEGIN,authorization_sha256=a['authorization_sha256'],reservation_event_sha256='d'*64,attempt_id='attempt-1',backend=backend,lease_sha256='b'*64,started_intent_ns=12,deadline_ns=50,may_launch=False,provider_invoked=False);started=dict(format=RT.START,authorization_sha256=a['authorization_sha256'],attempt_id='attempt-1',lease_sha256='b'*64,backend_sha256=AD.digest(backend),process_id=77,process_group=77,boot_sha256='c'*64,process_start_ns=13,observed_ns=14,receipt_sha256='f'*64,receipt=None,isolation_verified=True)
        terminal=dict(format=V.TERMINAL,**common,backend=backend,lease_sha256='b'*64,process_sha256=AD.digest(started),outcome='completed',observed_ns=30,group_reaped=True,independent_reconciliation=False,delivery_evidence=self.pin('delivery'));self.put('terminal','provider-terminal-attestation',terminal,['auth','delivery']);self.sign('terminal','executor-terminal','executor-terminal-1')
        observed=dict(format=RT.TERMINAL,authorization_sha256=a['authorization_sha256'],attempt_id='attempt-1',lease_sha256='b'*64,backend_sha256=AD.digest(backend),process_sha256=AD.digest(started),outcome='completed',observed_ns=30,receipt_sha256=self.pin('terminal')['sha256'],receipt=AD.ref(self.m.d['artifacts']['terminal']),group_reaped=True,independent_reconciliation=False);self.runtime=dict(begin=begin,started=started,terminal=observed)
        self.put('billing-record','provider-billing-record',{'synthetic':'provider billing evidence bytes'},['auth']);bill=dict(format=V.BILL,**{k:common[k] for k in ('project','authorization_sha256','provider_request_sha256','attempt_id','scope_sha256')},budget_key=V.budget_key(a),raw_billing=self.pin('billing-record'),provider='gemini-api',charge_basis='provider-ledger',charged_micro=20,provider_receipt_id='test-receipt',observed_ns=31)
        self.put('billing-source','provider-charge-source',bill,['auth','billing-record','request']);self.sign('billing-source','provider-charge-source','provider-charge-source-1')
        charge=dict(format='provider-art-charge-1',project=a['project'],budget_key=V.budget_key(a),authorization_sha256=a['authorization_sha256'],provider_request_sha256=a['provider_request_sha256'],attempt_id='attempt-1',status='completed',charged_micro=20,charge_basis='provider-ledger',terminal_evidence_sha256=self.pin('terminal')['sha256'])
        self.put('charge','provider-charge-attestation',charge,['auth','terminal','billing-source']);self.sign('charge','provider-art-charge','provider-art-charge-1');self.proof=dict(attempt_id='attempt-1',status='completed',charged_micro=20,charge_basis='provider-ledger',charge_evidence=AD.ref(self.m.d['artifacts']['charge']),terminal_evidence_sha256=self.pin('terminal')['sha256'])
    def put(self,id,kind,body,parents=(),guards=()):p=self.p/(id+'.json');p.write_bytes(AD.canon(body));self.m.register(id,kind,p.name,parents=parents,guard_parents=guards)
    def pin(self,i):return AD.pin(self.m.d['artifacts'][i])
    def sign(self,i,g,r,who='reviewer'):self.m.record(i,g,'PASS',[dict(rule='reviewed-independent-fixture',verdict='PASS',observed='test only')],rule_version=r,by=self.people[who])
    def check(self):return V.fixture_validate(self.m,self.a,self.proof)
    def test_positive_fixture_never_live(self):
        x=self.check();self.assertEqual(x['status'],'FIXTURE_ONLY_VALIDATED');self.assertFalse(x['production_eligible']);self.assertFalse(V.verify_terminal_charge(self.m,self.a,self.proof))
    def test_runtime_exact_process_and_terminal_receipt(self):
        b=V.fixture_validate(self.m,self.a,self.proof,runtime=self.runtime);self.assertFalse(b['production_eligible'])
        bad=copy.deepcopy(self.runtime);bad['started']['process_id']+=1
        with self.assertRaisesRegex(ValueError,'process identity differs'):V.fixture_validate(self.m,self.a,self.proof,runtime=bad)
        bad=copy.deepcopy(self.runtime);bad['terminal']['group_reaped']=False
        with self.assertRaisesRegex(ValueError,'not independently reaped'):V.fixture_validate(self.m,self.a,self.proof,runtime=bad)
        bad=copy.deepcopy(self.runtime);bad['terminal']['receipt_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'persisted terminal witness'):V.fixture_validate(self.m,self.a,self.proof,runtime=bad)
    def test_provider_request_derived_guard_stale(self):
        p=self.m.file('request');orig=p.read_bytes();p.write_bytes(b'changed');self.m.register('request','provider-request',p.name,parents=['jobs']);p.write_bytes(orig);self.m.register('request','provider-request',p.name,parents=['jobs'])
        with self.assertRaises(ValueError):self.check()
    def test_charge_forged_amount_or_status(self):
        self.proof['charged_micro']=21
        with self.assertRaisesRegex(ValueError,'charge content'):self.check()
        self.proof['charged_micro']=20;self.proof['status']='failed'
        with self.assertRaisesRegex(ValueError,'charge content'):self.check()
    def test_altered_terminal_or_raw_billing_stale(self):
        p=self.m.file('billing-record');orig=p.read_bytes();p.write_bytes(b'bad');self.m.register('billing-record','provider-billing-record',p.name,parents=['auth']);p.write_bytes(orig);self.m.register('billing-record','provider-billing-record',p.name,parents=['auth'])
        with self.assertRaises(ValueError):self.check()
    def test_unsigned_or_reviewer_wrong_role(self):
        self.sign('charge','provider-art-charge','provider-art-charge-1',who='owner')
        with self.assertRaisesRegex(ValueError,'independent reviewer'):self.check()
    def test_guard_only_terminal_cannot_satisfy_role(self):
        p=self.m.file('charge');self.m.register('charge','provider-charge-attestation',p.name,parents=['auth','billing-source'],guard_parents=['terminal']);self.sign('charge','provider-art-charge','provider-art-charge-1');self.proof['charge_evidence']=AD.ref(self.m.d['artifacts']['charge'])
        with self.assertRaisesRegex(ValueError,'one exact selected provider-terminal'):self.check()
    def test_wrong_settlement_scope_and_signed_head(self):
        b=self.check()['proof'];a=self.a;d=dict(reservation_event_sha256='d'*64,terminal_event_sha256='e'*64);from finish.art_dispatch_store import identity
        s=dict(format=V.SETTLEMENT,project=a['project'],identity=identity(self.m),authorization_sha256=a['authorization_sha256'],attempt_id='attempt-1',reservation_event_sha256=d['reservation_event_sha256'],terminal_event_sha256=d['terminal_event_sha256'],terminal_attestation=b['terminal'],charge_evidence=b['charge'],terminal_evidence=b['delivery']);self.put('settled','provider-settlement-attestation',s,['auth','terminal','charge','delivery']);self.sign('settled','executor-settlement','executor-settlement-1');d['settlement_attestation']=self.pin('settled');settled=dict(identity=s['identity'],mode='live',event_sha256=s['terminal_event_sha256'],authorization=a,proof=self.proof)
        # Structure and signature only: this is not actual store settlement.
        self.assertEqual(V._settlement(self.m,a,d,settled,b),s)
        d['terminal_event_sha256']='f'*64
        with self.assertRaisesRegex(ValueError,'signed settlement'):V._settlement(self.m,a,d,settled,b)
        self.assertFalse(V.verify_terminal_delivery(self.m,a,d,settled))
    def test_owner_source_revoked(self):
        self.m.source('synthetic revoked',False)
        with self.assertRaisesRegex(ValueError,'source scope'):self.check()
if __name__=='__main__':unittest.main(verbosity=2)
