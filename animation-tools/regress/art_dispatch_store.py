"""Pure journal/guard/CAS controls. No artwork, renderer or provider calls."""
import sys,tempfile,unittest,copy
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
import f4_provider_guard as F
from finish import art_dispatch_store as S,art_dispatch as A
from studio import provider_guard as G,art_executor_runtime as RT
from studio.manifest import Manifest
NOW=F.NOW
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):F.Controls.setUpClass()
    @classmethod
    def tearDownClass(cls):F.Controls.tearDownClass()
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.p=Path(self.t.name).resolve();self.addCleanup(self.t.cleanup);self.m=Manifest(self.p/'manifest.json','test-project');self.now=NOW
        self.f=F.Controls();self.q,self.b,self.pre,self.ready,self.l,refs=self.f.fixture('gemini-api');new={}
        for x in refs:
            p=self.p/(x['id']+'.json');p.write_text('{}');self.m.register(x['id'],x['kind'],p.name);new[x['id']]=A.ref(self.m.d['artifacts'][x['id']])
        def swap(v):
            if type(v) is dict:
                if set(v)==set(next(iter(new.values()))):return new[v['id']]
                return {k:swap(z) for k,z in v.items()}
            if type(v) is list:return [swap(z) for z in v]
            return v
        self.q=swap(self.q);self.b=swap(self.b);self.pre=swap(self.pre);self.ready=swap(self.ready)
        s=self.q['scope'];er={x['kind']:x['sha256'] for x in s['execution_refs']};s.update(executable_sha256=er['provider-executable'],config_sha256=er['provider-config'],command_sha256=er['provider-command'],stage='art-dispatch',role='painter',operation='generate-image')
        self.b['scope']=copy.deepcopy(s);self.pre['scope_sha256']=self.ready['scope_sha256']=G.digest(s);self.pre['quota_unit']=self.b['quota_unit']='images';self.store=S.Store(self.m,'fixture',clock=lambda:self.now);self.head=self.store.initialize()
    def guard(self,head=None):
        l=self.store.provider_ledger(head or self.head,self.b,self.q['scope']);self.q['ordinal']=len(l['rows'])+1
        env=[self.q,self.f.sign('provider-budget',self.b,'owner'),self.f.sign('provider-preflight',self.pre,'reviewer'),self.f.sign('provider-readiness',self.ready,'reviewer'),l];keys=('request','budget','preflight','readiness','ledger');raw={k:G.canon(v) for k,v in zip(keys,env)};return dict(raw,pins={k:G.sha(v) for k,v in raw.items()})
    def authorization(self,g,jobs=('job-a',)):
        q=self.q;reservation=dict(attempt_id=q['attempt_id'],ordinal=q['ordinal'],reserved_micro=q['quote_micro'],quota_units=q['quota_units'],credit_units=q['credit_units'],deadline_ns=self.now+q['timeout_ms']*10**6)
        a=dict(format=S.AUTH,issued_ns=self.now,project='test-project',job_set={'id':'jobs'},jobs=list(jobs),closure_sha256='a'*64,adapter='fixture-no-transport',executable_sha256=self.q['scope']['executable_sha256'],command_sha256=self.q['scope']['command_sha256'],scope_sha256=G.digest(q['scope']),provider_request_sha256=g['pins']['request'],reservation=reservation,may_launch=False,provider_invoked=False)
        return dict(a,authorization_sha256=S.sha(a))
    def reserve(self,head=None,g=None,a=None,jobs=('job-a',)):
        head=head or self.head;g=g or self.guard(head);a=a or self.authorization(g,jobs)
        return self.store.reserve(head,a,g,verify_authorization=lambda m,a,g,t:a,code_only=False,test_trust=F.Controls.trust)
    def backend(self,a):
        b=dict(format=RT.BACKEND,adapter=a['adapter'],executor_id='isolated-fixture',code_sha256='1'*64,executable_sha256=a['executable_sha256'],command_sha256=a['command_sha256'],isolation_sha256='2'*64,attestation=None,fixture=True)
        return RT.FixtureBackend(b)
    def begin(self,g,a):
        v=self.backend(a);self.head=self.store.begin(self.head,'attempt-1',v.identity,g,lease_sha256='3'*64,code_only=False,fixture_backend=v,test_trust=F.Controls.trust);return v
    def start(self,g,a):
        v=self.begin(g,a);x=dict(format=RT.START,authorization_sha256=a['authorization_sha256'],attempt_id='attempt-1',lease_sha256='3'*64,backend_sha256=S.sha(v.identity),process_id=12,process_group=12,boot_sha256='4'*64,process_start_ns=self.now,observed_ns=self.now,receipt_sha256='5'*64,receipt=None,isolation_verified=True)
        self.head=self.store.record_started(self.head,'attempt-1',x,fixture_backend=v);return v,x
    def terminal(self,v,x,outcome='completed',reaped=True,reconcile=False):
        return dict(format=RT.TERMINAL,authorization_sha256=x['authorization_sha256'],attempt_id='attempt-1',lease_sha256='3'*64,backend_sha256=S.sha(v.identity),process_sha256=S.sha(x),outcome=outcome,observed_ns=self.now,receipt_sha256='6'*64,receipt=None,group_reaped=reaped,independent_reconciliation=reconcile)
    def test_runtime_crash_before_started_and_guard_mutation(self):
        g=self.guard();a=self.authorization(g);self.head=self.reserve(g=g,a=a)
        old=self.head
        p=self.p/'story.json';p.write_text('changed');self.m.register('story','source',p.name);p.write_text('{}');self.m.register('story','source',p.name)
        with self.assertRaisesRegex(ValueError,'guard refused'):self.begin(g,a)
        self.assertEqual(self.store.snapshot(old)['attempts']['attempt-1']['begin'],None)
        self.q['attempt_id']='attempt-2'
        with self.assertRaises(ValueError):self.reserve(jobs=('other',))
    def test_runtime_crash_after_begin_holds_lease_and_cap_reconciliation(self):
        g=self.guard();a=self.authorization(g);self.head=self.reserve(g=g,a=a);v=self.begin(g,a)
        state=self.store.snapshot(self.head);self.assertIsNotNone(state['attempts']['attempt-1']['begin']);self.assertIsNone(state['attempts']['attempt-1']['started'])
        with self.assertRaises(ValueError):self.begin(g,a)
        self.q['attempt_id']='attempt-2'
        with self.assertRaisesRegex(ValueError,'no independent started'):self.reserve(jobs=('other',))
        x=dict(format=RT.TERMINAL,authorization_sha256=a['authorization_sha256'],attempt_id='attempt-1',lease_sha256='3'*64,backend_sha256=S.sha(v.identity),process_sha256=None,outcome='unknown',observed_ns=self.now,receipt_sha256='6'*64,receipt=None,group_reaped=False,independent_reconciliation=False)
        self.head=self.store.observe_terminal(self.head,'attempt-1',x,fixture_backend=v);self.assertTrue(self.store.snapshot(self.head)['attempts']['attempt-1']['uncertain'])
        x.update(outcome='cap',group_reaped=True)
        with self.assertRaises(ValueError):self.store.observe_terminal(self.head,'attempt-1',x,fixture_backend=v)
        x['independent_reconciliation']=True;self.head=self.store.observe_terminal(self.head,'attempt-1',x,fixture_backend=v);self.assertEqual(self.store.snapshot(self.head)['attempts']['attempt-1']['terminal']['outcome'],'cap')
    def test_runtime_fixture_cannot_enter_live_backend(self):
        g=self.guard();a=self.authorization(g);v=self.backend(a)
        with self.assertRaises(ValueError):RT.backend_scope(self.m,a,v.identity,'live',v)
        b=dict(v.identity,fixture=False)
        with self.assertRaises(ValueError):RT.backend_scope(self.m,a,b,'live')
    def test_runtime_expired_reservation_before_begin(self):
        g=self.guard();a=self.authorization(g);self.head=self.reserve(g=g,a=a);self.now+=2*10**9
        with self.assertRaises(ValueError):self.begin(g,a)
        self.assertIsNone(self.store.snapshot(self.head)['attempts']['attempt-1']['begin'])
    def test_fixture_reserve_cas_and_restart(self):
        old=self.head;g=self.guard();a=self.authorization(g);self.head=self.reserve(g=g,a=a)
        state=S.Store(self.m,'fixture',clock=lambda:self.now).snapshot(self.head);self.assertEqual(len(state['attempts']),1);self.assertEqual(next(iter(state['ledgers'].values()))['rows'][0]['status'],'reserved')
        with self.assertRaisesRegex(ValueError,'head'):self.reserve(old,g,a)
        with self.assertRaises(ValueError):self.store.initialize()
    def test_issued_time_delay_preserves_shorter_deadline(self):
        g=self.guard();a=self.authorization(g);deadline=a['reservation']['deadline_ns'];self.now+=250_000_000
        self.head=self.reserve(g=g,a=a);row=next(iter(self.store.snapshot(self.head)['ledgers'].values()))['rows'][0]
        self.assertEqual(row['started_ns'],self.now);self.assertEqual(row['deadline_ns'],deadline)
        self.assertLess(row['deadline_ns'],self.now+self.q['timeout_ms']*10**6)
    def test_expired_future_and_tampered_issue_time(self):
        g=self.guard();a=self.authorization(g);old=self.now;self.now+=2*10**9
        with self.assertRaisesRegex(ValueError,'expired or issued in future'):self.reserve(g=g,a=a)
        self.now=old-1
        with self.assertRaisesRegex(ValueError,'expired or issued in future'):self.reserve(g=g,a=a)
        self.now=old;a['issued_ns']-=100
        with self.assertRaisesRegex(ValueError,'digest mismatch'):self.reserve(g=g,a=a)
        a['authorization_sha256']=S.sha({k:v for k,v in a.items() if k!='authorization_sha256'})
        with self.assertRaisesRegex(ValueError,'scope mismatch'):self.reserve(g=g,a=a)
    def test_dry_run_cannot_promote_and_actual_code_only(self):
        live=S.Store(self.m,'live',clock=lambda:self.now);h=live.initialize();g=self.guard();a=self.authorization(g)
        with self.assertRaises(ValueError):live.reserve(h,a,g,verify_authorization=lambda *x:a)
        with self.assertRaisesRegex(ValueError,'fixture/live'):live.reserve(h,a,g,verify_authorization=lambda *x:a,code_only=False,test_trust=F.Controls.trust)
        dry=S.Store(self.m,'dry-run',clock=lambda:self.now);d=dry.initialize()
        with self.assertRaises(ValueError):dry.reserve(d,a,g,verify_authorization=lambda *x:a,code_only=False,test_trust=F.Controls.trust)
        q=dict(format=A.REQUEST,provider={'adapter':'dry_run'},may_dispatch=False,provider_invoked=False,project='test-project');l=A.new_ledger(q['project']);new=A._append(l,kind='dispatched',key='dry',attempt=1,request_sha256=A.digest(q),receipt_sha256=None,outcome=None,adapter='dry_run',time_ns=self.now,who='fixture',run_id='fixture')
        result=dict(status='DRY_RUN_PLANNED',may_dispatch=False,provider_invoked=False,ledger=new,request=q,request_sha256=A.digest(q),ledger_head=new['head'],audit=[A.audit('art-dispatch-planned','fixture','fixture',self.now,l,new,{})]);d=dry.record_dry_run(d,result);self.assertEqual(len(dry.snapshot(d)['dry']['rows']),1)
        with self.assertRaises(ValueError):live.record_dry_run(h,result)
        with self.assertRaises(ValueError):live.snapshot(d)
    def test_expired_unknown_never_retry(self):
        self.head=self.reserve();self.now+=2*10**9;self.q['attempt_id']='attempt-2'
        with self.assertRaisesRegex(ValueError,'unknown expired'):self.reserve(jobs=('different',))
        with self.assertRaises(ValueError):self.store.settle(self.head,'attempt-1',status='timeout',charged_micro=0,charge_basis='provider-ledger',charge_evidence={},terminal_evidence_sha256='b'*64,verify_settlement=lambda *x:True)
        self.assertEqual(len(self.store.snapshot(self.head)['attempts']),1)
    def test_same_work_different_attempt_no_retry_while_open(self):
        g=self.guard();a=self.authorization(g);self.head=self.reserve(g=g,a=a);self.q['attempt_id']='attempt-2'
        with self.assertRaisesRegex(ValueError,'same work'):self.reserve()
        with self.assertRaisesRegex(ValueError,'no independent started'):self.reserve(jobs=('job-b',))
        self.start(g,a);self.head=self.reserve(jobs=('job-b',));self.assertEqual(len(self.store.snapshot(self.head)['attempts']),2)
    def test_guard_cannot_use_replayed_ledger(self):
        g=self.guard();self.head=self.reserve(g=g);self.q['attempt_id']='attempt-2';g2=self.guard();g2['ledger']=g['ledger'];g2['pins']['ledger']=G.sha(g2['ledger'])
        with self.assertRaisesRegex(ValueError,'durable current'):self.reserve(g=g2,jobs=('other',))
    def test_guard_scope_stale_charge_and_no_forged_auth(self):
        g=self.guard();a=self.authorization(g);a['reservation']['reserved_micro']=1;a['authorization_sha256']=S.sha({k:v for k,v in a.items() if k!='authorization_sha256'})
        with self.assertRaisesRegex(ValueError,'scope mismatch'):self.reserve(g=g,a=a)
        a=self.authorization(g);p=self.p/'story.json';p.write_text('changed');self.m.register('story','source',p.name)
        with self.assertRaisesRegex(ValueError,'provider guard refused'):self.reserve(g=g,a=a)
    def test_exact_charge_settlement(self):
        g=self.guard();auth=self.authorization(g);self.head=self.reserve(g=g,a=auth);backend,started=self.start(g,auth);terminal=self.terminal(backend,started);self.head=self.store.observe_terminal(self.head,'attempt-1',terminal,fixture_backend=backend);term_sha=S.digest_terminal(terminal);s=self.store.snapshot(self.head);k=next(iter(s['ledgers']));a=s['attempts']['attempt-1'];proof=dict(format='provider-art-charge-1',project='test-project',budget_key=k,authorization_sha256=a['authorization']['authorization_sha256'],provider_request_sha256=a['request_sha256'],attempt_id='attempt-1',status='completed',charged_micro=50,charge_basis='provider-ledger',terminal_evidence_sha256=term_sha);p=self.p/'charge-proof.json';p.write_bytes(G.canon(proof));self.m.register('charge-proof','provider-charge-attestation',p.name);ev=A.ref(self.m.d['artifacts']['charge-proof'])
        def settle(head,c=50,check=True):return self.store.settle(head,'attempt-1',status='completed',charged_micro=c,charge_basis='provider-ledger',charge_evidence=ev,terminal_evidence_sha256=term_sha,verify_settlement=lambda *x:check)
        with self.assertRaisesRegex(ValueError,'content'):settle(self.head,25)
        with self.assertRaisesRegex(ValueError,'attestation missing'):settle(self.head,check=False)
        self.head=settle(self.head);self.assertEqual(self.store.snapshot(self.head)['ledgers'][k]['rows'][0]['charged_micro'],50)
        with self.assertRaises(ValueError):settle(self.head)
        self.q['attempt_id']='attempt-2'
        with self.assertRaisesRegex(ValueError,'same work'):self.reserve()
    def test_environment_same_view_cross_partition_durable_reserve(self):
        # Disposable fixture journal: no provider, actual live trust or media.
        from world import environment_art_partition as EP
        def env(g,id,job):
            a=self.authorization(g,jobs=(job,))
            a['job_set']=dict(id=id,kind='design-art-job-set',version=1,fp='a'*64,sha256='b'*64)
            a['work_claims']=dict(format=EP.FORMAT,work_order=dict(id='work',kind='environment-art-work-orders',version=1,fp='a'*64,sha256='b'*64),
                rows=[dict(job=job,work_job='c'*64,source_view_sha256='d'*64)])
            a['authorization_sha256']=S.sha({k:v for k,v in a.items() if k!='authorization_sha256'})
            return a
        g=self.guard();a=env(g,'partition1','e'*64);self.head=self.reserve(g=g,a=a)
        self.q['attempt_id']='attempt-2';g2=self.guard();a2=env(g2,'partition2','f'*64)
        with self.assertRaisesRegex(ValueError,'environment source-view already reserved'):self.reserve(g=g2,a=a2)
        state=self.store.snapshot(self.head);self.assertEqual(len(state['attempts']),1)
        self.assertEqual(state['attempts']['attempt-1']['authorization']['work_claims'],a['work_claims'])
    def test_nonprivate_or_foreign_journal(self):
        self.store.path.chmod(0o644)
        with self.assertRaisesRegex(ValueError,'unsafe'):self.store.snapshot(self.head)
        self.store.path.chmod(0o600);d=S.strict(self.store.path.read_bytes());d['identity']['scope_id']='0'*32;self.store.path.write_bytes(A.canon(d))
        with self.assertRaisesRegex(ValueError,'foreign'):self.store.snapshot(self.head)
if __name__=='__main__':unittest.main(verbosity=2)
