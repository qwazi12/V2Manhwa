"""Pure fake worker regression: no subprocess, provider, media or filesystem."""
import sys,unittest,copy,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
import dag_scheduler as D
H=lambda x:D.digest(x)
def ref(i,n=1):return D.Ref(i,n,H([i,n,'fp']),H([i,n,'bytes']))
def stage(i,needs=(),*,outputs=None,cpu=1,gpu=0,provider=0,max_attempts=2,timeout=10,diag=False,definition='v1'):
    resources=(('cpu',cpu),)+(('gpu',gpu),) if gpu else (('cpu',cpu),)
    if provider:resources+=(('provider:gemini',provider),)
    return D.Stage(i,tuple(needs),tuple(outputs or (D.Output(i+'.out','stages/'+i+'.json'),)),resources,H([i,definition]),max_attempts,timeout,diag)
class Clock:
    def __init__(self):self.t=0
    def __call__(self):return self.t
    def sleep(self,s):self.t+=s
class Fake:
    def __init__(self,c):
        self.c=c;self.reg={'source':ref('source')};self.started=[];self.active={};self.published=[];self.cancelled=[];self.discarded=[];self.durations={};self.failures={};self.gate_blocks=set();self.mutations={};self.peak=0;self.reject=False;self.uncertain=False;self.bad_cancel=False;self.current_calls=[]
    def snapshot(self,s,deps):
        expected={'source'}
        for r in deps.values():expected.update(x.id for x in r.outputs);expected.update(x.id for x in r.snapshot.refs)
        # Expected refs must come from current actual registered storage, never
        # merely from the old receipt's claims.
        return D.Snapshot(tuple(self.reg[i] for i in sorted(expected)),H('policy-v1'))
    def start(self,t):
        h=t.id;self.active[h]=(t,self.c()+self.durations.get(t.stage.id,1.));self.started.append((t.stage.id,t.number,self.c(),t.key));self.peak=max(self.peak,len(self.active));return h
    def poll(self,h):
        t,end=self.active[h]
        if self.c()+1e-9<end:return None
        self.active.pop(h);i=t.stage.id
        if i in self.mutations:self.mutations.pop(i)()
        if self.failures.get(i,0)>0:self.failures[i]-=1;return D.Completed(False,detail='planted worker error')
        return D.Completed(True,payload=h)
    def cancel(self,h):
        if self.bad_cancel:raise RuntimeError('not proven reaped')
        self.active.pop(h);self.cancelled.append(h)
    def discard(self,t,result):self.discarded.append(t.id)
    def publish(self,t,result):
        if self.reject:self.reject=False;raise D.PublishRejected('atomic transaction not started')
        if self.uncertain:raise RuntimeError('publish may have happened')
        # Real adapter must reverify inside manifest's lock too.
        for r in t.snapshot.refs:
            if self.reg.get(r.id)!=r:raise D.PublishRejected('stale snapshot inside lock')
        outs=[]
        for o in t.stage.outputs:
            r=ref(o.id,self.reg[o.id].version+1 if o.id in self.reg else 1);self.reg[o.id]=r;outs.append(r)
        self.published.append((t.stage.id,self.c(),t.id));return D.Published(tuple(outs),t.stage.id in self.gate_blocks)
    def current(self,s,snap,r):
        self.current_calls.append(s.id)
        return all(self.reg.get(x.id)==x for x in r.outputs) and r.blocked==(s.id in self.gate_blocks or s.diagnostic)
class Tests(unittest.TestCase):
    def setUp(self):self.c=Clock();self.a=Fake(self.c)
    def run_(self,S,*,quotas=None,resume=(),**kwargs):
        return D.Scheduler(S,quotas or {'workers':3,'cpu':3,'gpu':1,'provider:gemini':1},self.a,clock=self.c,sleep=self.c.sleep,poll_interval=.05,retry_base=.2).run(resume=resume,**kwargs)
    def test_parallel_wall_clock(self):
        R=self.run_([stage('a'),stage('b'),stage('c',('a','b'))])
        self.assertEqual(R['states'],{'a':'RAN','b':'RAN','c':'RAN'});self.assertEqual(self.a.peak,2);self.assertAlmostEqual(R['elapsed'],2.,places=5)
        self.setUp();R=self.run_([stage('a'),stage('b'),stage('c',('a','b'))],quotas={'workers':1,'cpu':1})
        self.assertEqual(self.a.peak,1);self.assertAlmostEqual(R['elapsed'],3.,places=5)
    def test_actual_monotonic_fake_handles(self):
        # Real wall clock, no subprocess or thread; fake nonblocking completion.
        a=Fake(time.monotonic);a.durations={'a':.12,'b':.12}
        R=D.Scheduler([stage('a'),stage('b')],{'workers':2,'cpu':2},a,poll_interval=.005).run()
        self.assertEqual(a.peak,2);self.assertLess(abs(a.started[0][2]-a.started[1][2]),.10)
        self.assertGreaterEqual(R['elapsed'],.11)
    def test_quotas(self):
        R=self.run_([stage('a',gpu=1),stage('b',gpu=1),stage('c',provider=1),stage('d',provider=1)])
        self.assertEqual(R['states'],dict.fromkeys('abcd','RAN'));self.assertEqual(self.a.peak,2);self.assertAlmostEqual(R['elapsed'],2.,places=5)
        self.assertEqual(R['held_resources'],dict(workers=0,cpu=0,gpu=0,**{'provider:gemini':0}))
    def test_failure_cascade_and_retry(self):
        self.a.failures={'a':2,'b':1}
        R=self.run_([stage('a'),stage('a2',('a',)),stage('a3',('a2',)),stage('b'),stage('b2',('b',)),stage('c')])
        self.assertEqual(R['states'],{'a':'FAILED','a2':'BLOCKED','a3':'BLOCKED','b':'RAN','b2':'RAN','c':'RAN'})
        self.assertEqual(R['attempts']['a'],2);self.assertEqual(R['attempts']['b'],2);self.assertEqual(R['attempts']['a2'],0)
    def test_gate_blocked_and_diagnostic(self):
        self.a.gate_blocks={'a'}
        R=self.run_([stage('a'),stage('normal',('a',)),stage('diag',('a',),diag=True),stage('release',('diag',))])
        self.assertEqual(R['states'],{'a':'RAN','normal':'BLOCKED','diag':'RAN','release':'BLOCKED'});self.assertTrue(R['receipts']['diag'].blocked)
    def test_stale_snapshot_retries_and_closure(self):
        self.a.mutations['a']=lambda:self.a.reg.update(source=ref('source',2))
        R=self.run_([stage('a'),stage('b',('a',))]);self.assertEqual(R['states'],{'a':'RAN','b':'RAN'});self.assertEqual(R['attempts']['a'],2)
        self.assertEqual(R['receipts']['b'].snapshot.by_id()['source'].version,2)
        self.assertNotEqual(self.a.started[0][3],self.a.started[1][3])
    def test_dependency_drift_blocks_child(self):
        self.a.gate_blocks=set();self.a.durations={'a':.5,'barrier':1}
        # Change dependency output while independent barrier completes.
        self.a.mutations['barrier']=lambda:self.a.reg.update({'a.out':ref('a.out',2)})
        R=self.run_([stage('a'),stage('barrier'),stage('child',('a','barrier'))])
        self.assertEqual(R['states']['child'],'BLOCKED');self.assertEqual(R['attempts']['child'],0)
    def test_resume_exact_and_stale(self):
        S=[stage('a'),stage('b',('a',)),stage('independent')]
        R=self.run_(S);resume=[D.Receipt.from_dict(r.record()) for r in R['receipts'].values()]
        count=len(self.a.started);R=self.run_(S,resume=resume);self.assertEqual(R['states'],dict.fromkeys(('a','b','independent'),'CURRENT'));self.assertEqual(len(self.a.started),count)
        self.a.reg['a.out']=ref('a.out',2);R=self.run_(S,resume=resume)
        self.assertEqual(R['states'],{'a':'RAN','b':'RAN','independent':'CURRENT'})
        self.assertNotEqual(R['receipts']['a'].outputs,resume[0].outputs)
    def test_changed_policy_definition_invalidates(self):
        S=[stage('a'),stage('b',('a',))];R=self.run_(S)
        R2=self.run_([stage('a',definition='v2'),stage('b',('a',))],resume=list(R['receipts'].values()))
        self.assertEqual(R2['states'],{'a':'RAN','b':'RAN'});self.assertNotEqual(R['receipts']['a'].key,R2['receipts']['a'].key)
    def test_timeout_cancel_deadline(self):
        R=self.run_([stage('a',timeout=.2),stage('b')]);self.assertEqual(R['states'],{'a':'FAILED','b':'RAN'});self.assertEqual(len(self.a.cancelled),2)
        self.setUp();R=self.run_([stage('a'),stage('b',('a',)),stage('c')],budget_seconds=.2)
        self.assertEqual(R['states'],dict.fromkeys(('a','b','c'),'DEADLINE'));self.assertFalse(self.a.published);self.assertFalse(self.a.active)
        self.setUp();R=self.run_([stage('a'),stage('b',('a',))],cancelled=lambda:self.c()>=.3)
        self.assertEqual(R['states'],dict.fromkeys(('a','b'),'CANCELLED'));self.assertFalse(self.a.published)
        self.setUp();self.a.bad_cancel=True;R=self.run_([stage('a'),stage('b',('a',))],budget_seconds=.2)
        self.assertTrue(R['fatal']);self.assertEqual(R['states']['a'],'CANCEL_FAILED');self.assertEqual(R['held_resources']['workers'],1)
    def test_publish_boundary(self):
        self.a.reject=True;R=self.run_([stage('a')]);self.assertEqual(R['states']['a'],'RAN');self.assertEqual(R['attempts']['a'],2)
        self.setUp();self.a.uncertain=True;R=self.run_([stage('a'),stage('b',('a',))]);self.assertTrue(R['fatal']);self.assertEqual(R['states']['a'],'PUBLISH_UNCERTAIN');self.assertEqual(R['attempts']['a'],1);self.assertEqual(R['attempts']['b'],0)
    def test_launch_uncertainty_and_interrupted_coordinator(self):
        self.a.start=lambda _:None
        R=self.run_([stage('a'),stage('b')])
        self.assertTrue(R['fatal']);self.assertEqual(R['states']['a'],'LAUNCH_UNCERTAIN');self.assertEqual(R['attempts']['a'],1);self.assertEqual(R['attempts']['b'],0);self.assertEqual(R['held_resources']['workers'],1)
        self.setUp();start=self.a.start;tries=[0]
        def rejected(t):
            tries[0]+=1
            if tries[0]==1:raise D.LaunchRejected('no process left')
            return start(t)
        self.a.start=rejected;R=self.run_([stage('a')]);self.assertEqual(R['states']['a'],'RAN');self.assertEqual(R['attempts']['a'],2)
        self.setUp()
        def interrupt(_):raise KeyboardInterrupt()
        R=D.Scheduler([stage('a'),stage('b')],{'workers':2,'cpu':2},self.a,clock=self.c,sleep=interrupt).run()
        self.assertTrue(R['fatal']);self.assertFalse(self.a.active);self.assertEqual(R['states'],{'a':'ABORTED','b':'ABORTED'})
    def test_dropped_transitive_source_and_bad_cached_claim(self):
        S=[stage('a'),stage('b',('a',)),stage('c',('b',))];R=self.run_(S)
        cached=[r.record() for r in R['receipts'].values()];cached[0]['outputs'][0]['version']=99
        R=self.run_(S,resume=cached);self.assertEqual(R['states'],{'a':'RAN','b':'RAN','c':'RAN'})
        self.setUp();old=self.a.snapshot
        def omit(s,deps):
            r=old(s,deps)
            if s.id=='c':return D.Snapshot(tuple(x for x in r.refs if x.id!='source'),r.policy_key)
            return r
        self.a.snapshot=omit;R=self.run_(S);self.assertEqual(R['states']['c'],'BLOCKED');self.assertEqual(R['attempts']['c'],0)
    def test_conflicts_bad_schema(self):
        cases=[
            [stage('a',('b',)),stage('b',('a',))],
            [stage('a',('missing',))],
            [stage('a'),stage('a')],
            [stage('a'),stage('A')],
            [stage('a',outputs=(D.Output('same','A'),)),stage('b',outputs=(D.Output('same','B'),))],
            [stage('a',outputs=(D.Output('x','Folder/Foo'),)),stage('b',outputs=(D.Output('y','folder/foo'),))],
            [stage('a',outputs=(D.Output('x','cels'),)),stage('b',outputs=(D.Output('y','cels/frame.json'),))],
            [stage('a',outputs=(D.Output('x','K'),)),stage('b',outputs=(D.Output('y','k'),))],
        ]
        for S in cases:
            with self.assertRaises(D.ScheduleError):self.run_(S)
        with self.assertRaises(D.ScheduleError):self.run_([stage('a',gpu=2)])
        with self.assertRaises(D.ScheduleError):D.Output('x','../escape')
        with self.assertRaises(D.ScheduleError):D.Ref('a',True,H('a'),H('b'))
        self.assertFalse(self.a.started)
if __name__=='__main__':unittest.main(verbosity=2)
