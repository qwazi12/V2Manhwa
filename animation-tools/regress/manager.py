"""Data-only manager against real temporary Manifest records. No media,
process launch, provider calls, paid work, or owner/reviewer key creation."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'studio'))
import manager as M, dag_scheduler as D, accounting as AC
from manifest import Manifest
from regress import f4_accounting as A

class Clock:
    def __init__(self):self.n=1700000000000000000
    def __call__(self):return self.n
    def advance(self,n):self.n+=n
S=10**9
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.mp=self.root/'manifest.json';self.j=self.root/'manager.json';self.clock=Clock()
        self.policy={'raw':['data','report'],'gates':{'design':{'design':'design-1'},'future':{'art':'not-built'},'machine':{'check':'m-1'}},'human':{'design':'owner'}}
        self.m=Manifest(self.mp,'test');self.write('source','data',b'plain source data')
        self.plan=self.make_plan();self.manager=self.make_manager();self.manager.initialize(self.plan)
    def tearDown(self):self.tmp.cleanup()
    def make_manager(self,policy=None,head=None):
        return M.Manager(self.j,self.mp,self.policy if policy is None else policy,clock=self.clock,trusted_head=head)
    def write(self,i,kind,b,parents=(),draft=False):
        p=self.root/(i+'.json');p.write_bytes(b);self.m.register(i,kind,p.name,parents=parents,draft=draft);return M.fresh_ref(self.m,i)
    def job(self,sid,deps=(),dept='motion',cap=('python',),quote=0,kind='data',inputs=('source',),max_attempts=3):
        stage=D.Stage(sid,tuple(deps),(D.Output(sid+'.out',sid+'.json'),),(('cpu',1),),M.digest(sid),max_attempts,30.)
        return dict(stage=stage.record(),department=dept,inputs=list(inputs),output_kinds={sid+'.out':kind},capabilities=list(cap),quote_micro=quote)
    def make_plan(self):
        return dict(format=M.PLAN,project='test',policy_sha256=M.digest(self.policy),budget=dict(cap_micro=0,wall_ns=100*S),quotas=dict(workers=2,cpu=2),departments=dict(motion=1,art=1),workers={'worker1':dict(departments=['motion'],capabilities=['python'],slots=1,no_paid=True),'worker2':dict(departments=['art'],capabilities=['python'],slots=1,no_paid=True)},required_stages=['a','b','c','missing'],release_requested=False,jobs=[self.job('a'),self.job('b',('a',)),self.job('c',dept='art')])
    def replace_plan(self,p):
        self.j.unlink();self.manager=self.make_manager();self.manager.initialize(p)
    def claim(self,sid='a',worker='worker1',**kwargs):
        z=self.manager.snapshot_for(sid);return self.manager.claim(sid,worker,z,5*S,**kwargs)
    def begin(self,c,attempt=None):
        sid=c['stage'];s=M.stage_from(next(x['stage'] for x in self.plan['jobs'] if x['stage']['id']==sid));rs=D.Snapshot(tuple(D.Ref.from_dict(r) for r in c['snapshot']['refs']),c['snapshot']['policy_key'])
        return self.manager.begin(c['claim_id'],c['worker'],attempt or 'attempt-'+c['claim_id'],rs,s.definition_sha256,5*S)
    def publication(self,c,kind='data',blocked=False,begin=True):
        if begin:self.begin(c)
        sid=c['stage'];s=M.stage_from(next(x['stage'] for x in self.plan['jobs'] if x['stage']['id']==sid))
        rs=D.Snapshot(tuple(D.Ref.from_dict(r) for r in c['snapshot']['refs']),c['snapshot']['policy_key'])
        out=self.write(sid+'.out',kind,('output '+sid).encode(),[r.id for r in rs.refs],draft=blocked)
        return D.Receipt(sid,c['key'],'attempt-'+c['claim_id'],1,rs,(out,),blocked)
    def finish(self,c,r=None,**kw):
        e=self.write('terminal-'+c['claim_id'],'report',('test terminal worker evidence '+c['claim_id']).encode()) if r is None else None
        return self.manager.finish(c['claim_id'],c['worker'],receipt=r,error='' if r else 'fake worker failure',verify_receipt=lambda m,s,r:True,terminal_evidence=e,verify_terminal=lambda *_:True,**kw)
    def test_guard_only_claim_receipt_and_reverted_bytes(self):
        self.write('sibling','data',b'guard')
        self.m.register('source','data','source.json',guard_parents=['sibling'])
        c=self.claim();self.begin(c);self.assertIn('sibling',{r['id'] for r in c['snapshot']['refs']})
        rs=D.Snapshot(tuple(D.Ref.from_dict(r) for r in c['snapshot']['refs']),c['snapshot']['policy_key'])
        p=self.root/'a.json';p.write_bytes(b'output a')
        self.m.register('a.out','data',p.name,parents=['source'],guard_parents=['sibling'])
        r=D.Receipt('a',c['key'],'attempt-'+c['claim_id'],1,rs,(M.fresh_ref(self.m,'a.out'),),False)
        self.finish(c,r);self.assertEqual(self.manager.status()['jobs']['a']['state'],'COMPLETE')
        self.assertEqual([x['id'] for x in self.m.d['artifacts']['a.out']['parents']],['source'])
        self.write('sibling','data',b'mutated');self.write('sibling','data',b'guard')
        self.assertEqual(self.manager.status()['jobs']['a']['state'],'STALE')
        self.assertEqual(self.manager.scheduler_receipts(),[])
        with self.assertRaisesRegex(M.ManagerError,'stale parent'):M.read_tree(self.m,['a.out'])
    def test_success_requires_begin_in_live_finish_and_replay(self):
        c=self.claim();r=self.publication(c,begin=False)
        head=self.manager.status()['head']
        with self.assertRaisesRegex(M.ManagerError,'exact consuming attempt'):self.finish(c,r)
        self.assertEqual(self.manager.status()['head'],head)
        # Even a structurally hash-chained, otherwise valid FINISH cannot
        # replay as COMPLETE without a preceding exact BEGIN.
        d,_=self.manager.load();cost=dict(exact_micro=None,measured_micro=None,refs=None,pins=None)
        e=dict(seq=len(d['events']),time_ns=self.clock(),type='FINISH',body=dict(claim_id=c['claim_id'],stage=c['stage'],outcome='COMPLETE',receipt=r.record(),error='',cost=cost,terminal_evidence=None),prev=d['head']);e['sha256']=M.event_hash(e);d['events'].append(e);d['head']=e['sha256']
        with self.assertRaisesRegex(M.ManagerError,'exact consuming attempt'):M.replay(d)
        self.begin(c)
        other=self.make_manager()
        with self.assertRaises(M.ManagerError):other.begin(c['claim_id'],c['worker'],'foreign',r.snapshot,self.plan['jobs'][0]['stage']['definition_sha256'],S)
        wrong=D.Receipt(r.stage,r.key,'different-attempt',r.number,r.snapshot,r.outputs,False)
        with self.assertRaisesRegex(M.ManagerError,'exact consuming attempt'):self.finish(c,wrong)
        self.finish(c,r);self.assertEqual(other.status()['jobs']['a']['state'],'COMPLETE')
    def test_ready_claim_dependencies_restart(self):
        st=self.manager.status();self.assertEqual({i:r['state'] for i,r in st['jobs'].items()},{'a':'READY','b':'BLOCKED','c':'READY'})
        a=self.claim();other=self.make_manager();self.assertEqual(other.status()['jobs']['a']['state'],'CLAIMED')
        with self.assertRaises(M.ManagerError):other.claim('a','worker1',self.manager.snapshot_for('a'),S)
        c=self.claim('c','worker2');self.assertEqual(len(self.manager.status()['budget']['unknown_claims']),0)
        ra=self.publication(a);self.finish(a,ra);self.assertEqual(other.status()['jobs']['b']['state'],'READY')
        self.assertEqual(other.scheduler_receipts(),[ra]);self.assertIsNone(other.status()['budget']['exact_total_micro'])
        rc=self.publication(c);self.finish(c,rc);b=self.claim('b');rb=self.publication(b);self.finish(b,rb)
        self.assertEqual(self.manager.status()['counts'],{'COMPLETE':3})
    def test_exact_claim_stale_version_and_recovery(self):
        c=self.claim();self.write('source','data',b'new');self.write('source','data',b'plain source data')
        self.assertEqual(self.manager.status()['jobs']['a']['state'],'RECOVERY_REQUIRED')
        with self.assertRaises(M.ManagerError):self.manager.renew(c['claim_id'],'worker1',S)
        with self.assertRaises(M.ManagerError):self.claim()
        evidence=self.write('reaped','report',b'fixture proof')
        with self.assertRaises(M.ManagerError):self.manager.recover(c['claim_id'],evidence=evidence,verify_reaped=lambda *_:False)
        self.manager.recover(c['claim_id'],evidence=evidence,verify_reaped=lambda *_:True)
        self.assertEqual(self.manager.status()['jobs']['a']['state'],'READY');c2=self.claim()
        self.assertNotEqual(c2['snapshot']['refs'],c['snapshot']['refs'])
    def test_expired_lease_retains_quota_and_recover(self):
        c=self.claim();self.clock.advance(6*S)
        m=self.make_manager();self.assertEqual(m.status()['jobs']['a']['state'],'RECOVERY_REQUIRED')
        with self.assertRaises(M.ManagerError):m.renew(c['claim_id'],'worker1',S)
        with self.assertRaises(M.ManagerError):m.finish(c['claim_id'],'worker1',error='nope')
        e=self.write('reap','report',b'reaped synthetic')
        m.recover(c['claim_id'],evidence=e,verify_reaped=lambda *_:True)
        self.assertEqual(m.status()['budget']['unknown_claims'],[c['claim_id']]);self.assertEqual(m.status()['jobs']['a']['state'],'READY')
    def test_receipt_cannot_be_forged_or_old(self):
        c=self.claim();r=self.publication(c)
        with self.assertRaises(M.ManagerError):self.manager.finish(c['claim_id'],'worker1',receipt=r)
        bad=D.Receipt(r.stage,'0'*64,r.attempt,r.number,r.snapshot,r.outputs,False)
        with self.assertRaises(M.ManagerError):self.finish(c,bad)
        self.finish(c,r);self.write('source','data',b'changed')
        self.assertEqual(self.manager.status()['jobs']['a']['state'],'STALE');self.assertEqual(self.manager.scheduler_receipts(),[])
        with self.assertRaises(M.ManagerError):self.claim()
        c2=self.claim(retry_stale=True);self.assertEqual(c2['ordinal'],2)
        self.assertEqual(self.manager.status()['jobs']['b']['state'],'BLOCKED')
    def test_wrong_output_lineage_and_kind(self):
        c=self.claim();self.begin(c,'fake');rs=D.Snapshot(tuple(D.Ref.from_dict(x) for x in c['snapshot']['refs']),c['snapshot']['policy_key'])
        out=self.write('a.out','data',b'fake unrelated output')
        r=D.Receipt('a',c['key'],'fake',1,rs,(out,),False)
        with self.assertRaises(M.ManagerError):self.finish(c,r)
        self.tearDown();self.setUp();c=self.claim();self.begin(c,'fake');rs=D.Snapshot(tuple(D.Ref.from_dict(x) for x in c['snapshot']['refs']),c['snapshot']['policy_key'])
        out=self.write('a.out','report',b'wrong kind',['source']);r=D.Receipt('a',c['key'],'fake',1,rs,(out,),False)
        with self.assertRaises(M.ManagerError):self.finish(c,r)
    def test_failure_attempt_bounds_and_unknown_spend(self):
        for _ in range(3):c=self.claim();self.finish(c)
        self.assertEqual(self.manager.status()['jobs']['a']['state'],'FAILED')
        self.assertIsNone(self.manager.status()['budget']['remaining_micro']);self.assertEqual(len(self.manager.status()['budget']['unknown_claims']),3)
        with self.assertRaises(M.ManagerError):self.claim()
        self.assertEqual(self.manager.status()['jobs']['c']['state'],'READY')
    def test_reused_terminal_never_settles_second_attempt(self):
        a=self.claim();e=self.write('term','report',b'first exact synthetic terminal')
        self.manager.finish(a['claim_id'],'worker1',error='test terminal',terminal_evidence=e,verify_terminal=lambda *_:True)
        b=self.claim();self.begin(b);head=self.manager.status()['head']
        for ref in (e,self.write('copied-terminal','report',b'first exact synthetic terminal')):
            with self.assertRaisesRegex(M.ManagerError,'reused'):self.manager.finish(b['claim_id'],'worker1',error='foreign terminal',terminal_evidence=ref,verify_terminal=lambda *_:True)
        self.assertEqual(self.manager.status()['head'],head);self.finish(b)
    def test_prior_terminal_stale_after_reservation_blocks_begin(self):
        a=self.claim();e=self.write('term','report',b'prior exact fixture')
        self.manager.finish(a['claim_id'],'worker1',error='fixture failure',terminal_evidence=e,verify_terminal=lambda *_:True)
        b=self.claim();self.write('term','report',b'changed');self.write('term','report',b'prior exact fixture')
        self.assertEqual(self.manager.status()['jobs']['a']['state'],'RECOVERY_REQUIRED')
        with self.assertRaises(M.ManagerError):self.begin(b)
        recovery=self.write('reaped','report',b'unconsumed reservation reconciled independently')
        self.manager.recover(b['claim_id'],evidence=recovery,verify_reaped=lambda *_:True)
        self.assertEqual(self.manager.status()['jobs']['a']['state'],'BLOCKED')
        with self.assertRaises(M.ManagerError):self.claim()
    def test_completed_retry_history_stale_blocks_consumers(self):
        a=self.claim();e=self.write('term','report',b'failed exact terminal')
        self.manager.finish(a['claim_id'],'worker1',error='fixture failure',terminal_evidence=e,verify_terminal=lambda *_:True)
        b=self.claim();self.finish(b,self.publication(b))
        self.assertEqual(self.manager.status()['jobs']['b']['state'],'READY')
        self.write('term','report',b'changed');self.write('term','report',b'failed exact terminal')
        s=self.manager.status()['jobs'];self.assertEqual(s['a']['state'],'BLOCKED');self.assertEqual(s['b']['state'],'BLOCKED');self.assertEqual(s['c']['state'],'READY')
        self.assertEqual(self.manager.scheduler_receipts(),[])
        with self.assertRaises(M.ManagerError):self.claim('b')
    def test_stale_ancestor_retry_waits_for_active_descendant(self):
        a=self.claim();self.finish(a,self.publication(a));b=self.claim('b');self.begin(b)
        self.write('a.out','data',b'updated stale ancestor',['source'])
        before=self.manager.status()['head']
        with self.assertRaisesRegex(M.ManagerError,'active affected dependent'):self.claim('a',retry_stale=True)
        self.assertEqual(self.manager.status()['head'],before)
        self.assertEqual(self.manager.status()['jobs']['b']['state'],'RECOVERY_REQUIRED')
        self.manager.recover(b['claim_id'],evidence=self.write('reap-b','report',b'actual synthetic stop reconciliation'),verify_reaped=lambda *_:True)
        self.assertEqual(self.claim('a',retry_stale=True)['ordinal'],2)
    def test_doctor_capability_route_owner(self):
        p=self.make_plan();p['jobs'].append(self.job('future',dept='art',cap=('nonexistent',),kind='future'))
        p['jobs'].append(self.job('machine',dept='art',kind='machine'))
        p['jobs'].append(self.job('paid',dept='art',quote=5));p['required_stages'].append('future');p['release_requested']=True
        ref=self.write('design','design',b'{"draft":true}')
        p['jobs'].append(self.job('design-dependent',dept='art',inputs=('design',)))
        self.replace_plan(p);r=self.manager.status(routes={})
        self.assertIn('missing',r['doctor']['missing_stages']);self.assertFalse(r['doctor']['complete'])
        self.assertIn('future',[x['stage'] for x in r['doctor']['missing_worker_capabilities']])
        self.assertIn('not-built',[x['reason'] for x in r['doctor']['gate_gaps']]);self.assertIn('machine route not connected',[x['reason'] for x in r['doctor']['gate_gaps']])
        self.assertEqual(r['jobs']['paid']['state'],'BLOCKED');self.assertIn('design',[x['problem']['artifact'] for x in r['owner_decisions']]);self.assertIn('source',[x['problem']['artifact'] for x in r['owner_decisions']])
    def accounting(self,c,r,unknown=False,mutate=None):
        run=c['claim_id'];source={v.id:v.sha256 for v in r.snapshot.refs};outputs={o.id:o.sha256 for o in r.outputs}
        p=dict(format='accounting-plan-1',version=1,run_id=run,currency='USD',owner_cap_micro=0,providers={'local':dict(paid=False,no_paid=True)},end_to_end=False,workload=dict(kind='shots',measured_units=1,chapter_units=1),stages=[dict(id=r.stage,needs=[],inputs=source,outputs=outputs)],cache=[])
        row=dict(id=r.attempt,stage=r.stage,ordinal=1,work_id='work-'+r.attempt,status='success',start_ns=0,end_ns=S,duration_ns=S,wall_start_utc_ns=self.clock(),wall_end_utc_ns=self.clock()+S,compute_ns=S,labor_ns=0,inputs=source,outputs=outputs,cache_id=None,receipt_sha256='0'*64)
        l=dict(format='accounting-attempt-log-1',version=1,run_id=run,plan_sha256='0'*64,complete=True,clock_id='clock-'+run,start_ns=0,end_ns=S,wall_start_utc_ns=self.clock(),wall_end_utc_ns=self.clock()+S,attempts=[row])
        idx=dict(format='accounting-receipt-index-1',version=1,run_id=run,log_sha256='0'*64,receipts={})
        led=dict(format='accounting-charge-ledger-1',version=1,run_id=run,log_sha256='0'*64,currency='USD',complete=True,charges=[dict(id='charge',attempt_id=r.attempt,provider='local',state='unknown' if unknown else 'measured',micro=None if unknown else 0,basis='unknown' if unknown else 'observed-no-paid',evidence_sha256=None if unknown else 'a'*64)])
        self.clock.advance(S)
        if mutate:mutate(p,l,idx,led)
        raw,pins=A.pack((p,l,idx,led));refs={k:self.write('acct-'+run+'-'+k,'report',v) for k,v in zip(('plan','log','receipts','ledger'),raw)}
        return refs,pins
    def test_accounting_exact_zero_and_unknown(self):
        c=self.claim();r=self.publication(c);bundle,pins=self.accounting(c,r)
        with self.assertRaises(M.ManagerError):self.finish(c,r,bundle=bundle,pins=pins)
        self.finish(c,r,bundle=bundle,pins=pins,verify_accounting=lambda *_:True)
        self.assertEqual(self.manager.status()['budget']['exact_total_micro'],0)
        c=self.claim('b');r=self.publication(c);bundle,pins=self.accounting(c,r,unknown=True)
        self.finish(c,r,bundle=bundle,pins=pins,verify_accounting=lambda *_:True)
        self.assertIsNone(self.manager.status()['budget']['exact_total_micro'])
    def test_stage_execution_evidence_parallel_and_dependency(self):
        # Two parallel departments, then dependent stage; no inferred compute,
        # chapter time or actual cost from the coordinator clock.
        a=self.claim();c=self.claim('c','worker2');ra=self.publication(a);rc=self.publication(c)
        def no_resource(p,l,idx,led):
            l['attempts'][0]['compute_ns']=None;l['attempts'][0]['labor_ns']=None
        ba,pa=self.accounting(a,ra,mutate=no_resource)
        self.finish(a,ra,bundle=ba,pins=pa,verify_accounting=lambda *_:True)
        self.finish(c,rc) # real metadata settlement, cost/time unknowable
        b=self.claim('b');rb=self.publication(b);bb,pb=self.accounting(b,rb,unknown=True)
        self.finish(b,rb,bundle=bb,pins=pb,verify_accounting=lambda *_:True)
        status=self.manager.status();rows={x['stage']:x for x in status['stage_accounting']['stages']}
        self.assertEqual(rows['a']['execution_duration_ns']['exact_total'],S)
        self.assertIsNone(rows['a']['compute_ns']['exact_total']);self.assertEqual(rows['a']['cost_micro']['exact_total'],0)
        self.assertEqual(rows['a']['attempts'][0]['execution']['duration_ns'],S)
        self.assertGreaterEqual(rows['a']['attempts'][0]['begin_to_settlement_wall_ns'],S)
        self.assertIsNone(rows['c']['execution_duration_ns']['exact_total'])
        self.assertIsNone(rows['c']['cost_micro']['exact_total'])
        self.assertEqual(rows['b']['execution_duration_ns']['exact_total'],S)
        self.assertIsNone(rows['b']['cost_micro']['exact_total'])
        self.assertIsNone(status['budget']['exact_total_micro']);self.assertEqual(status['budget']['measured_subtotal_micro'],0)
        self.assertIsNone(status['stage_accounting']['actual_episode_eta_ns'])
        # Same bytes re-registered at later version cannot restore evidence.
        original=self.m.file(ba['log'].id).read_bytes()
        self.write(ba['log'].id,'report',b'changed');self.write(ba['log'].id,'report',original)
        status=self.manager.status();rows={x['stage']:x for x in status['stage_accounting']['stages']}
        self.assertIsNone(rows['a']['execution_duration_ns']['exact_total']);self.assertIsNone(rows['a']['cost_micro']['exact_total'])
        self.assertIn(a['claim_id'],status['budget']['stale_accounting_claims'])
    def test_one_stage_foreign_attempt_time_currency_and_fake_retry(self):
        # Unrelated single-stage graph, same exact ordinary manager path.
        plan=self.make_plan();plan['jobs']=[self.job('only')];plan['required_stages']=['only'];self.plan=plan;self.replace_plan(plan)
        c=self.claim('only');r=self.publication(c)
        def wrong_id(p,l,idx,led):
            l['attempts'][0]['id']='other';led['charges'][0]['attempt_id']='other'
        def wrong_clock(p,l,idx,led):
            for k in ('wall_start_utc_ns','wall_end_utc_ns'):
                l[k]-=4*S;l['attempts'][0][k]-=4*S
        def future_clock(p,l,idx,led):
            for k in ('wall_start_utc_ns','wall_end_utc_ns'):
                l[k]+=4*S;l['attempts'][0][k]+=4*S
        def currency(p,l,idx,led):p['currency']='EUR';led['currency']='EUR'
        def foreign_cap(p,l,idx,led):p['owner_cap_micro']=1
        def phantom_retry(p,l,idx,led):
            x=copy.deepcopy(l['attempts'][0]);x.update(id='fake-retry',work_id='other-work',status='failed',outputs={},end_ns=0,duration_ns=0,wall_end_utc_ns=x['wall_start_utc_ns'])
            l['attempts'][0]['ordinal']=2;l['attempts'].insert(0,x)
            ch=copy.deepcopy(led['charges'][0]);ch.update(id='fake-charge',attempt_id='fake-retry');led['charges'].append(ch)
        def episode_claim(p,l,idx,led):p['end_to_end']=True
        # Test each invalid bundle in a new isolated claim, not extra attempts
        # in one claim. Reset only the synthetic clock after refusal.
        for fault in (wrong_id,wrong_clock,future_clock,currency,foreign_cap,phantom_retry,episode_claim):
            n=self.clock();bundle,pins=self.accounting(c,r,mutate=fault);head=self.manager.status()['head']
            with self.subTest(fault=fault.__name__),self.assertRaises(M.ManagerError):self.finish(c,r,bundle=bundle,pins=pins,verify_accounting=lambda *_:True)
            self.assertEqual(self.manager.status()['head'],head);self.clock.n=n
        bundle,pins=self.accounting(c,r)
        self.finish(c,r,bundle=bundle,pins=pins,verify_accounting=lambda *_:True)
        row=self.manager.status()['stage_accounting']['stages'][0]
        self.assertEqual(row['execution_duration_ns']['exact_total'],S);self.assertEqual(row['cost_micro']['exact_total'],0)
    def test_positive_observed_charge_is_not_permission(self):
        c=self.claim();r=self.publication(c)
        def positive(p,l,idx,led):
            # Synthetic ledger amount, never a provider request or real charge.
            led['charges'][0].update(micro=7,basis='provider-ledger')
        bundle,pins=self.accounting(c,r,mutate=positive)
        self.finish(c,r,bundle=bundle,pins=pins,verify_accounting=lambda *_:True)
        status=self.manager.status();row=status['stage_accounting']['stages'][0]['attempts'][0]
        self.assertTrue(row['execution']['positive_observed_charge'])
        self.assertFalse(row['execution']['manager_paid_authorized'])
        self.assertEqual(status['budget']['exact_total_micro'],7)
        self.assertLess(status['budget']['remaining_micro'],0)
        with self.assertRaises(M.ManagerError):self.claim('b')
    def test_legacy_accounting_not_promoted_to_exact_time(self):
        c=self.claim();r=self.publication(c);bundle,pins=self.accounting(c,r)
        self.finish(c,r,bundle=bundle,pins=pins,verify_accounting=lambda *_:True)
        # Construct a synthetic pre-upgrade journal record: no execution pin.
        # No real old journal or source bytes touched.
        d,_=self.manager.load();d['events'][-1]['body']['cost'].pop('execution')
        d['events'][-1]['sha256']=M.event_hash(d['events'][-1]);d['head']=d['events'][-1]['sha256']
        self.j.write_bytes(M.canonical(d))
        status=self.manager.status();self.assertIsNone(status['budget']['exact_total_micro'])
        self.assertIsNone(status['budget']['measured_subtotal_micro'])
        self.assertIsNone(status['stage_accounting']['stages'][0]['execution_duration_ns']['exact_total'])
    def test_journal_tampering_pin_and_clock(self):
        st=self.manager.status();head=st['head'];pinned=self.make_manager(head=head);self.assertEqual(pinned.status()['head'],head)
        self.claim()
        with self.assertRaises(M.ManagerError):pinned.status()
        data=json.loads(self.j.read_text());data['events'][1]['body']['worker']='other';self.j.write_text(json.dumps(data))
        with self.assertRaises(M.ManagerError):self.manager.status()
    def test_policy_change_and_deadline(self):
        c=self.claim();changed=copy.deepcopy(self.policy);changed['gates']['machine']['check']='m-2'
        self.assertEqual(self.make_manager(changed).status()['jobs']['a']['state'],'RECOVERY_REQUIRED')
        self.clock.advance(101*S);self.assertEqual(self.manager.status()['jobs']['c']['state'],'BLOCKED')
    def test_plan_from_runner_registered_sources(self):
        project={'name':'test','stages':[{'id':'given','files':['source.json'],'kind':'data'},{'id':'a','needs':['given'],'run':['{py}','tool.py'],'makes':[{'id':'a.out','path':'a.json','kind':'data'}]},{'id':'b','needs':['a'],'run':['{py}','tool.py'],'makes':[{'id':'b.out','path':'b.json','kind':'data'}]}]}
        q={x:dict(department='motion',capabilities=['python'],resources={'cpu':1},quote_micro=0) for x in ('a','b')}
        args=dict(source_ids={'given':['source']},code_ids={'a':['code'],'b':['code']},requirements=q,workers=self.plan['workers'],departments=self.plan['departments'],quotas=self.plan['quotas'],budget=self.plan['budget'],required_stages=['given','a','b','missing'])
        p=M.plan_from_validated_project(project,self.policy,**args);self.assertEqual(p['required_stages'],['a','b','missing'])
        self.assertEqual(p['jobs'][0]['inputs'],['source','code']);self.assertEqual(p['jobs'][1]['stage']['needs'],['a'])
        self.assertEqual(p['jobs'][0]['stage']['definition_sha256'],M.digest(dict(project='test',stage=project['stages'][1],requirements=q['a'])))
        args['source_ids']={}
        with self.assertRaises(M.ManagerError):M.plan_from_validated_project(project,self.policy,**args)
    def test_missing_terminal_evidence_and_stale_accounting(self):
        c=self.claim()
        with self.assertRaises(M.ManagerError):self.manager.finish(c['claim_id'],'worker1',error='pretend worker exited')
        self.assertEqual(self.manager.status()['jobs']['a']['state'],'CLAIMED')
        r=self.publication(c);bundle,pins=self.accounting(c,r);self.finish(c,r,bundle=bundle,pins=pins,verify_accounting=lambda *_:True)
        self.write(bundle['log'].id,'report',b'changed account evidence')
        b=self.manager.status()['budget'];self.assertIsNone(b['exact_total_micro']);self.assertEqual(b['stale_accounting_claims'],[c['claim_id']])
    def test_department_quota_and_stale_completed_descendant(self):
        self.plan['jobs'].append(self.job('a-independent'));self.replace_plan(self.plan)
        a=self.claim()
        with self.assertRaises(M.ManagerError):self.claim('a-independent','worker1')
        self.finish(a,self.publication(a));b=self.claim('b');self.finish(b,self.publication(b))
        self.write('a.out','data',b'changed output',['source'])
        status=self.manager.status();self.assertEqual(status['jobs']['a']['state'],'STALE');self.assertEqual(status['jobs']['b']['state'],'STALE')
    def test_duplicate_physical_begin_live_and_replay(self):
        a=self.claim();c=self.claim('c','worker2');r=self.publication(a);attempt=r.attempt
        before=self.manager.status()['head']
        with self.assertRaisesRegex(M.ManagerError,'physical execution attempt id already consumed'):self.begin(c,attempt)
        self.assertEqual(self.manager.status()['head'],before)
        d,q=self.manager.load();body=dict(claim_id=c['claim_id'],stage='c',worker='worker2',attempt=attempt,definition_sha256=q['jobs']['c'][0].definition_sha256,snapshot_sha256=M.digest(c['snapshot']),deadline_ns=self.clock()+S,assignment_event=q['claims'][c['claim_id']]['assignment_event'])
        e=dict(seq=len(d['events']),time_ns=self.clock(),type='BEGIN',body=body,prev=d['head']);e['sha256']=M.event_hash(e);d['events'].append(e);d['head']=e['sha256']
        with self.assertRaisesRegex(M.ManagerError,'physical execution attempt id already consumed'):M.replay(d)
        self.finish(a,r)
        with self.assertRaises(M.ManagerError):self.begin(c,attempt)
        self.begin(c,'distinct-physical-attempt')
    def test_stale_policy_cannot_supply_scheduler_cache(self):
        a=self.claim();r=self.publication(a);self.finish(a,r)
        p=copy.deepcopy(self.policy);p['gates']['machine']['check']='m-new'
        changed=self.make_manager(p);self.assertEqual(changed.status()['jobs']['a']['state'],'STALE')
        self.assertFalse(changed.cache_receipt_current(r));self.assertEqual(changed.scheduler_receipts(),[])
        self.assertTrue(self.manager.cache_receipt_current(r))
    def test_explicit_same_claim_transfer_and_old_handoff_revocation(self):
        p=self.make_plan();p['workers']['backup']=dict(departments=['motion'],capabilities=['python'],slots=1,no_paid=True);self.plan=p;self.replace_plan(p)
        a=self.claim();old=self.manager.status()['head'];snap=self.manager.snapshot_for('a')
        def move(src,dst,head,assignment):
            return self.manager.reassign(a['claim_id'],src,dst,expected_head=head,expected_assignment=assignment,snapshot_sha256=M.digest(snap.record()),reason='fixture operator handoff')
        c=self.claim('c','worker2');head=self.manager.status()['head'];b=move('worker1','backup',head,old)
        self.assertEqual(b['claim_id'],a['claim_id']);self.assertEqual(b['ordinal'],1);self.assertEqual(b['expires_ns'],a['expires_ns'])
        self.assertEqual(len(self.manager.load()[1]['claims']),2)
        tampered,_=self.manager.load();tampered['events'][-1]['body']['prior_assignment']='f'*64;tampered['events'][-1]['sha256']=M.event_hash(tampered['events'][-1]);tampered['head']=tampered['events'][-1]['sha256']
        with self.assertRaises(M.ManagerError):M.replay(tampered)
        with self.assertRaises(M.ManagerError):move('backup','worker1',head,b['assignment_event'])
        again=move('backup','worker1',b['journal_head'],b['assignment_event'])
        # The worker name is back to original, but the old assignment isn't.
        spec=self.manager.load()[1]['jobs']['a'][0]
        for prior in (None,old,b['journal_head']):
            with self.assertRaises(M.ManagerError):self.manager.begin(a['claim_id'],'worker1','attempt-'+a['claim_id'],snap,spec.definition_sha256,S,prior_head=prior)
        with self.assertRaises(M.ManagerError):self.manager.renew(a['claim_id'],'worker1',S,assignment_event=old)
        self.manager.begin(a['claim_id'],'worker1','attempt-'+a['claim_id'],snap,spec.definition_sha256,3*S,prior_head=again['journal_head'])
        with self.assertRaises(M.ManagerError):move('worker1','backup',self.manager.status()['head'],again['assignment_event'])
        r=self.publication(a,begin=False)
        with self.assertRaises(M.ManagerError):self.finish(a,r)
        self.finish(a,r,assignment_event=again['assignment_event'])
        later=self.make_manager();self.assertEqual(later.scheduler_receipts(),[r]);self.assertEqual(later.status()['jobs']['b']['state'],'READY')
        self.assertEqual(later.status()['jobs']['c']['state'],'CLAIMED')
        self.assertEqual(later.load()[1]['ordinals']['a'],1)
    def test_reassignment_quota_expiry_and_source_change(self):
        p=self.make_plan();p['workers']['backup']=dict(departments=['motion','art'],capabilities=['python'],slots=1,no_paid=True);self.plan=p;self.replace_plan(p)
        a=self.claim();c=self.claim('c','backup');q=self.manager.load()[1];pin=q['claims'][a['claim_id']]['assignment_event']
        def request(worker='backup'):
            return self.manager.reassign(a['claim_id'],'worker1',worker,expected_head=self.manager.status()['head'],expected_assignment=pin,snapshot_sha256=M.digest(a['snapshot']),reason='explicit test request')
        with self.assertRaisesRegex(M.ManagerError,'quota'):request()
        with self.assertRaisesRegex(M.ManagerError,'capability'):request('worker2')
        self.manager.recover(c['claim_id'],evidence=self.write('reaped','report',b'exact independent fixture stop'),verify_reaped=lambda *_:True)
        self.write('source','data',b'stale source')
        with self.assertRaises(M.ManagerError):request()
        self.clock.advance(6*S)
        with self.assertRaises(M.ManagerError):request()
    def test_renewal_and_foreign_worker(self):
        c=self.claim();self.clock.advance(S)
        with self.assertRaises(M.ManagerError):self.manager.renew(c['claim_id'],'worker2',2*S)
        self.manager.renew(c['claim_id'],'worker1',5*S);self.clock.advance(4*S)
        self.assertEqual(self.manager.status()['jobs']['a']['state'],'CLAIMED')
        with self.assertRaises(M.ManagerError):self.manager.renew(c['claim_id'],'worker1',30*S)
if __name__=='__main__':unittest.main(verbosity=2)
