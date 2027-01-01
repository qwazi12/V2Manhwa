"""Data-only adapter fixtures. Real temporary Manifest/lineage publication
of tiny TEXT JSON outputs; injected fake worker handles, no subprocess/media."""
import json,os,sys,tempfile,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'studio'))
import dag_runner_adapter as A,dag_scheduler as D,manager as M
from manifest import Manifest

class Clock:
    def __init__(self):self.t=0.
    def __call__(self):return self.t
    def sleep(self,x):self.t+=x
    def wall(self):return 1700000000000000000+int(self.t*1e9)
class FakeBackend:
    def __init__(self,clock):
        self.clock=clock;self.live={};self.launched=[];self.peak=0;self.faults={};self.delay={};self.mutations={};self.stopped=[]
    def start(self,spec):
        self.launched.append(spec);self.live[spec.attempt_id]=(spec,self.clock()+self.delay.get(spec.stage_id,.2));self.peak=max(self.peak,len(self.live))
        return spec.attempt_id
    def poll(self,h):
        spec,end=self.live[h]
        if self.clock()+1e-9<end:return None
        self.live.pop(h)
        if spec.stage_id in self.mutations:self.mutations.pop(spec.stage_id)()
        kind=self.faults.pop(spec.stage_id,None)
        if kind=='exit':return A.Exit(1,True,'fixture error')
        if kind=='missing':return A.Exit(0,True)
        target=spec.output/(spec.stage_id+'.json')
        if kind=='symlink':target.symlink_to(spec.input_file)
        elif kind=='hardlink':os.link(spec.input_file,target)
        else:target.write_text(json.dumps({'fixture':spec.stage_id,'inputs':json.loads(spec.input_file.read_text())}))
        if kind=='snapshot':
            spec.input_file.chmod(0o644);spec.input_file.write_text('{}')
        elif kind=='fake_receipt':(spec.output/'.receipt.json').write_text('{}')
        elif kind=='view':
            spec.view.chmod(0o755);(spec.view/'rogue').write_text('fake')
        return A.Exit(0,True)
    def cancel(self,h):self.live.pop(h);self.stopped.append(h);return A.Exit(-1,True,'fixture reaped')
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();base=Path(self.tmp.name).resolve();self.out=base/'out';self.out.mkdir();self.home=base/'project';self.home.mkdir();self.clock=Clock()
        self.m=Manifest(self.out/'manifest.json','fixture');self.source=self.out/'source.json';self.source.write_text('{"fixture":1}');self.m.register('source','data',self.source.name)
        self.tool=self.home/'fixture_worker.py';self.tool.write_text('# fixture only; never executed\n');self.m.register('src:fixture_worker.py','code',os.path.relpath(self.tool,self.out))
        self.stg=self.out/'.staging'/f'fixture1234-{os.getpid()}';self.stg.mkdir(parents=True)
        self.backend=FakeBackend(self.clock);self.logs=[];self.gates=[];self.views_called=[];self.restrictions={}
        self.project={'name':'fixture','stages':[self.raw('a'),self.raw('b'),self.raw('c',('a','b'))]}
        self.requirements={z['id']:dict(department='test',capabilities=['python'],resources={'cpu':1},quote_micro=0) for z in self.project['stages']}
        self.stages=self.build()
    def tearDown(self):
        if self.out.exists():
            for d,_,_ in os.walk(self.out):os.chmod(d,0o755)
        self.tmp.cleanup()
    def raw(self,i,needs=(),kind='data',diag=False):
        return dict(id=i,needs=list(needs),run=['{py}',str(self.tool),'{inputs}',*['{out}/'+d+'.json' for d in needs],'{stage}/'+i+'.json'],cwd='.',makes=[dict(id=i+'.out',path=i+'.json',kind=kind)],retries=1,timeout=2,diagnostic=diag)
    def build(self):
        return [D.Stage(z['id'],tuple(z['needs']),tuple(D.Output(o['id'],o['path']) for o in z['makes']),tuple(self.requirements[z['id']]['resources'].items()),M.digest(dict(project=self.project['name'],stage=z,requirements=self.requirements[z['id']])),1+z['retries'],z['timeout'],z['diagnostic']) for z in self.project['stages']]
    def direct(self,z,deps):
        return ['source','src:fixture_worker.py']+list(dict.fromkeys(r.id for d in z['needs'] for r in deps[d].outputs))
    def blockers(self,ids,makes):
        return self.m.problems(ids,A.PL.POLICY)+self.restrictions.get(tuple(makes),[])
    def gate(self,z,ids,p):self.gates.append((z['id'],tuple(ids),p.attempt.id if p else 'resume'))
    def views(self):self.views_called.append(True);return []
    def log(self,a,b,**k):self.logs.append(dict(level=a,msg=b,runId='fixture1234',**k))
    def adapter(self,run_id='fixture1234',staging=None,backend=None,**kwargs):return A.Adapter(manifest=self.m,project=self.project,home=self.home,out=self.out,staging=staging or self.stg,run_id=run_id,stages=self.stages,requirements=self.requirements,direct_inputs=self.direct,blockers=self.blockers,gate_outputs=self.gate,views=self.views,log=self.log,backend=backend or self.backend,clock=self.clock,**kwargs)
    def run_(self,adapter=None,**kwargs):
        return D.Scheduler(self.stages,{'workers':2,'cpu':2},adapter or self.adapter(),clock=self.clock,sleep=self.clock.sleep,poll_interval=.02,retry_base=.02).run(**kwargs)
    def test_actual_atomic_lineage_independent_and_resume(self):
        R=self.run_();self.assertEqual(R['states'],{'a':'RAN','b':'RAN','c':'RAN'});self.assertEqual(self.backend.peak,2)
        self.assertEqual(len({str(x.input_file) for x in self.backend.launched}),3);self.assertEqual(len({str(x.view) for x in self.backend.launched}),3)
        for z in self.project['stages']:
            i=z['id']+'.out';self.assertTrue(A.lineage.proven(self.m,i,z));self.assertTrue(self.m.file(i).is_file())
            self.assertTrue(any(x.get('stage')==z['id'] and x.get('state')=='RAN' for x in self.logs))
        c=json.loads(self.m.file('c.out').read_text());self.assertEqual(set(c['inputs']),{'source','src:fixture_worker.py','a.out','b.out'})
        old=len(self.backend.launched);r=self.run_(resume=[x.record() for x in R['receipts'].values()])
        self.assertEqual(r['states'],dict.fromkeys(('a','b','c'),'CURRENT'));self.assertEqual(len(self.backend.launched),old);self.assertEqual(len(self.gates),6)
    def test_stale_changed_back_before_publish(self):
        def mutate():
            self.source.write_text('{"fixture":2}');self.m.register('source','data',self.source.name)
            self.source.write_text('{"fixture":1}');self.m.register('source','data',self.source.name)
        self.backend.mutations['a']=mutate
        R=self.run_();self.assertEqual(R['states'],dict.fromkeys(('a','b','c'),'RAN'));self.assertEqual(R['attempts']['a'],2);self.assertEqual(R['attempts']['b'],2)
        self.assertEqual(R['receipts']['c'].snapshot.by_id()['source'].version,3)
    def test_faults_only_current_attempt(self):
        for fault in ('exit','missing','symlink','hardlink','snapshot','fake_receipt','view'):
            self.tearDown();self.setUp();self.backend.faults['a']=fault;R=self.run_()
            self.assertEqual(R['states']['a'],'RAN',(fault,R));self.assertEqual(R['attempts']['a'],2);self.assertEqual(R['attempts']['b'],1)
            self.assertFalse(any(x.is_symlink() for x in self.m.file('a.out').parent.rglob('*')))
    def test_gate_blocked_no_descendant(self):
        self.project['stages'][0]=self.raw('a',kind='design');self.stages=self.build()
        R=self.run_();self.assertEqual(R['states'],{'a':'RAN','b':'RAN','c':'BLOCKED'});self.assertTrue(R['receipts']['a'].blocked)
        self.assertEqual(R['attempts']['c'],0)
    def test_diag_draft_and_gate_block(self):
        self.project['stages'][0]=self.raw('a',diag=True);self.stages=self.build()
        R=self.run_();self.assertEqual(R['states']['a'],'RAN');self.assertEqual(R['states']['c'],'BLOCKED');self.assertTrue(self.m.d['artifacts']['a.out']['draft'])
    def test_timeout_and_cancel_reap(self):
        self.backend.delay['a']=4.;R=self.run_(budget_seconds=.25)
        self.assertEqual(R['states']['a'],'DEADLINE');self.assertEqual(R['states']['b'],'RAN');self.assertFalse(self.backend.live)
        self.assertNotIn('a.out',self.m.d['artifacts']);self.assertTrue(self.backend.stopped)
    def start_one(self,adapter,sid='a'):
        s=next(x for x in self.stages if x.id==sid);snap=adapter.snapshot(s,{})
        t=D.Attempt(s,os.urandom(16).hex(),1,D.key(s,snap),snap,self.clock(),self.clock()+2)
        h=adapter.start(t);return t,h
    def test_concurrent_same_stage_dedup_and_foreign_conflict(self):
        a=self.adapter();directory=self.out/'.staging'/f'fixture9876-{os.getpid()}';directory.mkdir();b=self.adapter(run_id='fixture9876',staging=directory,backend=FakeBackend(self.clock))
        t,h=self.start_one(a);u,j=self.start_one(b);self.clock.sleep(.25)
        r=a.poll(h);q=b.poll(j);p=a.publish(t,r);v=b.publish(u,q)
        self.assertEqual(p.outputs,v.outputs);self.assertEqual(p.outputs[0].version,1)
        self.assertEqual(len(list((self.out/'.store'/'a').iterdir())),1)
        self.tearDown();self.setUp();a=self.adapter();t,h=self.start_one(a)
        # Another actor has registered conflicting work after launch, not the
        # exact older output this attempt intended to replace.
        external=self.out/'alien.json';external.write_text('alien fixture')
        self.m.register('a.out','data',external.name,parents=['source'])
        self.clock.sleep(.25);r=a.poll(h)
        with self.assertRaises(D.PublishRejected):a.publish(t,r)
        a.discard(t,r);self.assertEqual(self.m.file('a.out').read_text(),'alien fixture')
    def test_missing_registered_code_ref_refused(self):
        a=self.adapter();a.direct_inputs=lambda z,deps:['source']
        R=self.run_(a);self.assertEqual(R['states']['a'],'BLOCKED');self.assertFalse(self.backend.launched)
    def test_mismatched_definition_refused(self):
        self.stages[0]=D.Stage('a',(),(D.Output('a.out','a.json'),),(('cpu',1),),'0'*64,max_attempts=2,timeout=2)
        with self.assertRaises(A.AdapterError):self.adapter()
    def test_manager_actual_claim_and_receipt(self):
        jobs=[]
        for z,s in zip(self.project['stages'],self.stages):
            jobs.append(dict(stage=s.record(),department='test',inputs=['source','src:fixture_worker.py'],output_kinds={o.id:'data' for o in s.outputs},capabilities=['python'],quote_micro=0))
        plan=dict(format=M.PLAN,project='fixture',policy_sha256=M.digest(A.PL.POLICY),budget=dict(cap_micro=0,wall_ns=10**10),quotas={'workers':2,'cpu':2},departments={'test':2},workers={'worker':dict(departments=['test'],capabilities=['python'],slots=2,no_paid=True)},required_stages=['a','b','c'],release_requested=False,jobs=jobs)
        manager=M.Manager(self.out/'manager.json',self.out/'manifest.json',A.PL.POLICY,clock=self.clock.wall);manager.initialize(plan)
        def evidence(p,res):
            i='term-'+p.attempt.id;q=self.out/(i+'.json');q.write_text('{"terminal_fixture":true}');self.m.register(i,'report',q.name)
            return M.fresh_ref(self.m,i)
        self.backend.faults['a']='exit'
        adapter=self.adapter(manager=manager,worker_for=lambda s:'worker',terminal_evidence=evidence)
        R=self.run_(adapter)
        self.assertEqual(R['states'],dict.fromkeys(('a','b','c'),'RAN'),R)
        self.assertEqual(manager.status()['counts'],{'COMPLETE':3})
        self.assertEqual(len(manager.scheduler_receipts()),3);self.assertIsNone(manager.status()['budget']['exact_total_micro'])
        self.assertEqual(manager.status()['jobs']['a']['attempts'],2)
        self.assertTrue(all(x.claim_id for x in self.backend.launched))
        # A stale exact terminal record invalidates completed retry and its
        # dependent, including a caller-supplied old scheduler receipt.
        _,q=manager.load();old=next(c for c in q['claims'].values() if c['stage']=='a' and c['status']=='FAILED')
        i=old['settlement']['terminal_evidence']['id'];f=self.m.file(i);raw=f.read_bytes()
        f.write_bytes(b'changed terminal');self.m.register(i,'report',f.name);f.write_bytes(raw);self.m.register(i,'report',f.name)
        self.assertEqual({r.stage for r in manager.scheduler_receipts()},{'b'})
        r=R['receipts']['a'];self.assertFalse(adapter.current(self.stages[0],r.snapshot,r))

    def test_retry_prior_terminal_changed_before_publish_refuses(self):
        jobs=[dict(stage=s.record(),department='test',inputs=['source','src:fixture_worker.py'],output_kinds={o.id:'data' for o in s.outputs},capabilities=['python'],quote_micro=0) for s in self.stages]
        plan=dict(format=M.PLAN,project='fixture',policy_sha256=M.digest(A.PL.POLICY),budget=dict(cap_micro=0,wall_ns=10**10),quotas={'workers':2,'cpu':2},departments={'test':2},workers={'worker':dict(departments=['test'],capabilities=['python'],slots=2,no_paid=True)},required_stages=['a','b','c'],release_requested=False,jobs=jobs)
        manager=M.Manager(self.out/'manager.json',self.out/'manifest.json',A.PL.POLICY,clock=self.clock.wall);manager.initialize(plan)
        def evidence(p,res):
            i='term-'+p.attempt.id;f=self.out/(i+'.json');f.write_text(json.dumps(dict(fixture_terminal=p.attempt.id)));self.m.register(i,'report',f.name)
            return M.fresh_ref(self.m,i)
        a=self.adapter(manager=manager,worker_for=lambda s:'worker',terminal_evidence=evidence)
        self.backend.faults['a']='exit';t,h=self.start_one(a);self.clock.sleep(.25);res=a.poll(h);self.assertFalse(res.ok);a.discard(t,res)
        u,j=self.start_one(a);term='term-'+t.id;f=self.m.file(term);old=f.read_bytes();f.write_bytes(b'changed evidence');self.m.register(term,'report',f.name);f.write_bytes(old);self.m.register(term,'report',f.name)
        self.clock.sleep(.25);res=a.poll(j);self.assertTrue(res.ok)
        with self.assertRaises(D.PublishRejected):a.publish(u,res)
        self.assertNotIn('a.out',manager.manifest('fixture').d['artifacts']);a.discard(u,res)
        self.assertNotEqual(manager.status()['jobs']['a']['state'],'READY')
    def test_exact_preclaimed_handoff_consumed_once(self):
        jobs=[dict(stage=s.record(),department='test',inputs=['source','src:fixture_worker.py'],output_kinds={o.id:'data' for o in s.outputs},capabilities=['python'],quote_micro=0) for s in self.stages]
        plan=dict(format=M.PLAN,project='fixture',policy_sha256=M.digest(A.PL.POLICY),budget=dict(cap_micro=0,wall_ns=10**10),quotas={'workers':2,'cpu':2},departments={'test':2},workers={'worker':dict(departments=['test'],capabilities=['python'],slots=2,no_paid=True)},required_stages=['a','b','c'],release_requested=False,jobs=jobs)
        manager=M.Manager(self.out/'manager.json',self.out/'manifest.json',A.PL.POLICY,clock=self.clock.wall);manager.initialize(plan)
        handoffs={}
        for sid in ('a','b'):
            c=manager.claim(sid,'worker',manager.snapshot_for(sid),2*10**9)
            _,rec=manager.load();handoffs[sid]=dict(claim_id=c['claim_id'],journal_head=rec['head'])
        def evidence(p,res):
            i='term-'+p.attempt.id;q=self.out/(i+'.json');q.write_text('{"terminal_fixture":true}');self.m.register(i,'report',q.name)
            return M.fresh_ref(self.m,i)
        # Snapshot pinned at a’s old journal head still valid after b reserves.
        a=self.adapter(manager=manager,worker_for=lambda s:'worker',terminal_evidence=evidence,preclaimed=handoffs)
        t,h=self.start_one(a)
        with self.assertRaises(M.ManagerError):
            manager.begin(handoffs['a']['claim_id'],'worker','duplicate',t.snapshot,t.stage.definition_sha256,10**9,prior_head=handoffs['a']['journal_head'])
        self.assertEqual(len(self.backend.launched),1)
        u,j=self.start_one(a,'b');self.clock.sleep(.25)
        a.publish(t,a.poll(h));a.publish(u,a.poll(j))
        _,rec=manager.load()
        for sid in ('a','b'):
            c=rec['claims'][handoffs[sid]['claim_id']]
            self.assertEqual(c['status'],'COMPLETE')
            self.assertEqual(c['begin']['attempt'],c['settlement']['receipt']['attempt'])
        self.assertEqual(rec['ordinals']['a'],1);self.assertEqual(rec['ordinals']['b'],1)
    def test_manager_review_scope_adapter_exact_snapshot_and_mutation(self):
        from unittest.mock import patch
        policy=copy.deepcopy(A.PL.POLICY);policy['gates']['fixture-human']={'fixture-review':'fixture-review-1'};policy['human']['fixture-review']='reviewer'
        f=self.out/'review.json';f.write_text('{"fixture":true}');self.m.register('review','fixture-human',f.name)
        evidence=[dict(rule='fixture-review',verdict='NEEDS REVIEW',observed='original pending diagnostic metadata review')]
        self.m.record('review','fixture-review','NEEDS REVIEW',evidence,'fixture-review-1')
        raw=self.direct;self.direct=lambda z,deps:raw(z,deps)+['review']
        self.project['stages'][0]['diagnostic']=True;self.stages=self.build()
        jobs=[dict(stage=s.record(),department='test',inputs=['source','src:fixture_worker.py','review'],output_kinds={o.id:'data' for o in s.outputs},capabilities=['python'],quote_micro=0) for s in self.stages]
        plan=dict(format=M.PLAN,project='fixture',policy_sha256=M.digest(policy),budget=dict(cap_micro=0,wall_ns=10**10),quotas={'workers':2,'cpu':2},departments={'test':2},workers={'worker':dict(departments=['test'],capabilities=['python'],slots=2,no_paid=True)},required_stages=['a','b','c'],release_requested=False,jobs=jobs)
        manager=M.Manager(self.out/'manager.json',self.out/'manifest.json',policy,clock=self.clock.wall);manager.initialize(plan)
        with patch.object(A.PL,'POLICY',policy):
            adapter=self.adapter(manager=manager,worker_for=lambda s:'worker',terminal_evidence=lambda *_:None,policy=policy)
            s=self.stages[0];snap=adapter.snapshot(s,{})
            self.assertEqual(snap,manager.snapshot_for('a'));self.assertNotEqual(snap.policy_key,M.digest({'policy':M.digest(policy),'definition':s.definition_sha256}))
            t=D.Attempt(s,'fixture-old-attempt',1,D.key(s,snap),snap,self.clock(),self.clock()+2)
            self.m.record('review','fixture-review','NEEDS REVIEW',[dict(rule='fixture-review',verdict='NEEDS REVIEW',observed='updated pending diagnostic metadata review')],'fixture-review-1')
            with self.assertRaises(D.LaunchRejected):adapter.start(t)
            self.assertEqual(len(self.backend.launched),0)
            u,h=self.start_one(adapter);self.assertNotEqual(u.snapshot.policy_key,snap.policy_key)
            self.clock.sleep(.25);adapter.publish(u,adapter.poll(h))
            self.assertEqual(manager.load()[1]['ordinals']['a'],1);self.assertTrue(manager.load()[1]['receipts']['a'].blocked)
    def test_reassigned_preclaim_actual_metadata_publication(self):
        jobs=[dict(stage=s.record(),department='test',inputs=['source','src:fixture_worker.py'],output_kinds={o.id:'data' for o in s.outputs},capabilities=['python'],quote_micro=0) for s in self.stages]
        plan=dict(format=M.PLAN,project='fixture',policy_sha256=M.digest(A.PL.POLICY),budget=dict(cap_micro=0,wall_ns=10**10),quotas={'workers':2,'cpu':2},departments={'test':2},workers={'worker':dict(departments=['test'],capabilities=['python'],slots=2,no_paid=True),'backup':dict(departments=['test'],capabilities=['python'],slots=1,no_paid=True)},required_stages=['a','b','c'],release_requested=False,jobs=jobs)
        manager=M.Manager(self.out/'manager.json',self.out/'manifest.json',A.PL.POLICY,clock=self.clock.wall);manager.initialize(plan)
        a=manager.claim('a','worker',manager.snapshot_for('a'),2*10**9);old=manager.status()['head']
        b=manager.claim('b','worker',manager.snapshot_for('b'),2*10**9);head=manager.status()['head']
        moved=manager.reassign(a['claim_id'],'worker','backup',expected_head=head,expected_assignment=old,snapshot_sha256=M.digest(a['snapshot']),reason='fixture operator transfers unstarted reservation')
        handoffs={'a':dict(claim_id=a['claim_id'],journal_head=moved['journal_head']),'b':dict(claim_id=b['claim_id'],journal_head=head)}
        adapter=self.adapter(manager=manager,worker_for=lambda s:'backup' if s.id=='a' else 'worker',preclaimed=handoffs,terminal_evidence=lambda *_:None)
        # New worker consumes same durable claim. Independent peer starts
        # under its older still-valid assignment head; no reclaims.
        t,h=self.start_one(adapter);u,j=self.start_one(adapter,'b');self.clock.sleep(.25)
        adapter.publish(t,adapter.poll(h));adapter.publish(u,adapter.poll(j))
        _,q=manager.load();self.assertEqual(len(q['claims']),2);self.assertEqual(q['ordinals'],{'a':1,'b':1})
        self.assertEqual(q['claims'][a['claim_id']]['worker'],'backup');self.assertEqual(q['claims'][a['claim_id']]['status'],'COMPLETE')
        self.assertEqual({r.stage for r in manager.scheduler_receipts()},{'a','b'})
        self.assertEqual(manager.status()['jobs']['c']['state'],'READY')
        self.assertEqual({z.claim_id for z in self.backend.launched},{a['claim_id'],b['claim_id']})
    def test_private_view_not_mutable_out_alias(self):
        a=self.adapter();R=self.run_(a)
        # All launch paths are private even when a previous output exists.
        for spec in self.backend.launched:
            self.assertNotIn(str(self.out/'a.json'),spec.command)
            if spec.stage_id=='c':self.assertIn(str(spec.view/'a.json'),spec.command)
            self.assertIn(str(spec.input_file),spec.command)
        self.assertFalse((self.out/'a.json').exists())
    def test_missing_gate_witness_and_bad_current_record(self):
        # Machine-gated output not witnessed by callback stays blocked even if
        # an old record says PASS; real raw controls do not require a gate.
        self.project['stages'][0]=self.raw('a',kind='plan-2');self.stages=self.build()
        R=self.run_();self.assertTrue(R['receipts']['a'].blocked);self.assertEqual(R['states']['c'],'BLOCKED')
        self.tearDown();self.setUp();R=self.run_()
        p=self.m.file('a.out');p.chmod(0o644);p.write_text('tampered old output');p.chmod(0o444)
        R2=self.run_(resume=list(R['receipts'].values()))
        self.assertNotEqual(R2['states']['a'],'CURRENT')

if __name__=='__main__':unittest.main(verbosity=2)
