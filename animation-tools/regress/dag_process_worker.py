"""Non-media process backend controls. Real Seatbelt availability probe;
all process lifecycle and parallel publication cases use explicitly mocked
kernel/backend when nested sandbox unavailable. No unisolated fallback.
"""
import copy,json,os,signal,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'studio'))
import dag_process_worker as W,dag_runner_adapter as A,dag_scheduler as D,manager as M
from manifest import Manifest
import dag_runner_adapter as AD

# Simple original data-only JSON fixture script; no media/provider calls.
SCRIPT="""import json,sys
from pathlib import Path
inputs=json.loads(Path(sys.argv[1]).read_text())
out=Path(sys.argv[2])
deps=[json.loads(Path(x).read_text())['value'] for x in sys.argv[3:]]
out.write_text(json.dumps({'value':sum(deps) if deps else (1 if out.stem=='a' else 2)},sort_keys=True))
"""
class Clock:
    def __init__(self):self.t=0.
    def __call__(self):return self.t
    def sleep(self,x):self.t+=x
class FakeProc:
    def __init__(self,k,pid):self.k=k;self.pid=pid
    def wait(self,timeout):
        row=self.k.groups[self.pid];assert row['exited'];row['reaped']=True;self.k.events.append(('wait',self.pid,self.k.clock()));return row['rc']
class Kernel:
    def __init__(self,clock):
        self.clock=clock;self.groups={};self.events=[];self.pid=10000;self.duration={};self.faults={};self.peak=0
    def popen(self,args,**kw):
        assert kw['start_new_session'] and not kw['shell'] and kw['close_fds']
        assert not any(k in kw['env'] for k in ('OPENAI_API_KEY','ANTHROPIC_API_KEY','GEMINI_API_KEY'))
        assert args[0]==str(W.SANDBOX) and tuple(args[4:7])==('-I','-S','-B')
        self.pid+=1;target=Path(args[12]);stage=target.stem;assert target.parent.name=='work'
        fault=self.faults.pop(stage,None);self.groups[self.pid]=dict(target=target,args=args,stage=stage,end=self.clock()+self.duration.get(stage,.2),exited=False,reaped=False,children=fault in ('child','unreaped'),rc=0,fault=fault)
        self.events.append(('start',self.pid,self.clock(),stage));self.peak=max(self.peak,sum(not r['reaped'] for r in self.groups.values()))
        return FakeProc(self,self.pid)
    def waitid(self,which,pid,flags):
        assert flags&W.os.WNOWAIT
        r=self.groups[pid];assert not r['reaped']
        if not r['exited'] and self.clock()+1e-9>=r['end']:
            r['exited']=True
            if r['fault']=='exit':r['rc']=9
            elif r['fault']=='missing':pass
            else:
                deps=[json.loads(Path(x).read_text())['value'] for x in r['args'][13:]]
                r['target'].write_text(json.dumps({'value':sum(deps) if deps else (1 if r['stage']=='a' else 2)},sort_keys=True))
                if r['fault']=='extra':(r['target'].parent/'rogue.txt').write_text('extra')
        return object() if r['exited'] else None
    def killpg(self,pid,sig):
        r=self.groups[pid]
        if sig==0:
            if r['reaped'] and not r['children']:raise ProcessLookupError()
            return
        assert not r['reaped'];self.events.append(('signal',pid,self.clock(),sig))
        if sig==signal.SIGTERM and r['fault']=='child':return # synthetic stubborn child model
        if sig==signal.SIGKILL and r['fault']!='unreaped':r['children']=False
        if not r['exited']:r['exited']=True;r['rc']=-int(sig)
    def context(self):
        from contextlib import ExitStack
        stack=ExitStack();stack.enter_context(patch.object(W.subprocess,'Popen',side_effect=self.popen));stack.enter_context(patch.object(W.os,'waitid',side_effect=self.waitid));stack.enter_context(patch.object(W.os,'killpg',side_effect=self.killpg));return stack
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();base=Path(self.tmp.name).resolve();self.out=base/'out';self.out.mkdir();self.home=base/'project';self.home.mkdir();self.clock=Clock();self.kernel=Kernel(self.clock)
        self.m=Manifest(self.out/'manifest.json','fixture');self.tool=self.home/'data_fixture.py';self.tool.write_text(SCRIPT)
        self.script=self.register('src:data_fixture.py','code',self.tool)
        self.srcfile=self.home/'source.json';self.srcfile.write_text('{"source":1}');self.src=self.register('src:source.json','data',self.srcfile)
        self.stg=self.out/'.staging'/f'worker1234-{os.getpid()}';self.stg.mkdir(parents=True)
        self.raw=[self.stage('a'),self.stage('b'),self.stage('c',('a','b'))];self.P={'name':'fixture','stages':self.raw}
        self.req={z['id']:dict(department='test',capabilities=['data-only'],resources={'cpu':1},quote_micro=0) for z in self.raw}
        self.stages=[];self.pins={};self.capfiles={}
        for z in self.raw:
            i=z['id'];spec=D.Stage(i,tuple(z['needs']),tuple(D.Output(o['id'],o['path']) for o in z['makes']),(('cpu',1),),M.digest(dict(project='fixture',stage=z,requirements=self.req[i])),1+z['retries'],z['timeout'])
            self.stages.append(spec)
            cap=dict(format=W.FORMAT,authority=W.AUTHORITY,stage_id=i,definition_sha256=spec.definition_sha256,script=D.asdict(self.script),code_refs=[D.asdict(self.script)],command_args=z['run'][2:],declared_cwd=str(A.RUN.R.resolve()),outputs=[dict(id=o.id,path=o.path) for o in spec.outputs],max_output_bytes=4096,max_seconds=2)
            path=self.home/f'{i}.cap.json';path.write_bytes(M.canonical(cap));self.pins[i]=self.register('src:'+path.name,'data',path,[self.script.id]);self.capfiles[i]=path
        self.logs=[];self.gates=[]
    def tearDown(self):
        if self.out.exists():
            for d,_,_ in os.walk(self.out):os.chmod(d,0o755)
        self.tmp.cleanup()
    def register(self,i,k,p,parents=()):
        self.m.register(i,k,os.path.relpath(p,self.out),parents=parents);return M.fresh_ref(self.m,i)
    def stage(self,i,needs=()):
        return dict(id=i,needs=list(needs),run=['{py}',str(self.tool),'{inputs}','{stage}/'+i+'.json',*['{out}/'+d+'.json' for d in needs]],cwd='.',makes=[dict(id=i+'.out',path=i+'.json',kind='data')],retries=0,timeout=2)
    def backend(self):return W.ProcessWorker(self.out/'manifest.json','fixture',self.pins,verify_capability=lambda m,p,d:True,clock=self.clock,sleep=self.clock.sleep,term_grace=.1,kill_grace=.1)
    def adapter(self,w):return A.Adapter(manifest=self.m,project=self.P,home=self.home,out=self.out,staging=self.stg,run_id='worker1234',stages=self.stages,requirements=self.req,direct_inputs=lambda z,d:[self.script.id,self.src.id,self.pins[z['id']].id]+[r.id for dep in z['needs'] for r in d[dep].outputs],blockers=lambda ids,k:self.m.problems(ids,A.PL.POLICY),gate_outputs=lambda z,ids,p:self.gates.append(z['id']),views=lambda:[],log=lambda *a,**k:self.logs.append(k),backend=w,clock=self.clock)
    def run_mock(self,workers):
        w=self.backend();a=self.adapter(w)
        with self.kernel.context(),patch.object(w,'doctor',return_value={'available':True,'reason':'explicitly mocked sandbox proof'}):
            R=D.Scheduler(self.stages,{'workers':workers,'cpu':workers},a,clock=self.clock,sleep=self.clock.sleep,poll_interval=.02).run()
        return R
    def launch(self,w,i='a'):
        a=self.adapter(w);s=next(x for x in self.stages if x.id==i);snap=a.snapshot(s,{})
        t=D.Attempt(s,'abcdef0123456789',1,D.key(s,snap),snap,self.clock(),self.clock()+2)
        p=a.prepare(t)
        return A.Launch(t.id,i,p.command,p.cwd,p.output,p.input_file,p.view,p.input_hash,t.deadline,tuple(sorted(s.demand().items())),None,s.definition_sha256,tuple((o.id,o.path) for o in s.outputs))
    def test_actual_sandbox_availability_fail_closed(self):
        w=self.backend();r=w.doctor();print('REAL SEATBELT:',r)
        L=self.launch(w)
        if not r['available']:
            with patch.object(W.subprocess,'Popen',side_effect=AssertionError('unsandboxed process launch forbidden')):
                with self.assertRaises(D.LaunchRejected):w.start(L)
            self.assertFalse(any(L.output.iterdir()))
        else:
            # If a future machine permits nested Seatbelt, this is one tiny
            # permitted text fixture only. No test media or paid call.
            actual=W.ProcessWorker(self.out/'manifest.json','fixture',self.pins,verify_capability=lambda *_:True)
            # Convert virtual deadline to actual monotonic domain.
            from dataclasses import replace
            L=replace(L,deadline=W.time.monotonic()+2)
            h=actual.start(L);end=W.time.monotonic()+3
            while W.time.monotonic()<end:
                x=actual.poll(h)
                if x is not None:break
                W.time.sleep(.02)
            else:actual.cancel(h);self.fail('data fixture did not finish')
            self.assertEqual(x.returncode,0,x.detail)
    def test_parallel_serial_manifest_data_equivalence(self):
        r=self.run_mock(2);self.assertEqual(r['states'],dict.fromkeys(('a','b','c'),'RAN'),r);self.assertEqual(self.kernel.peak,2)
        first={i:self.m.file(i+'.out').read_bytes() for i in ('a','b','c')};self.assertEqual(json.loads(first['c'])['value'],3)
        for z in self.raw:self.assertTrue(A.lineage.proven(self.m,z['id']+'.out',z))
        self.assertEqual(self.gates,['a','b','c'])
        self.tearDown();self.setUp();r=self.run_mock(1);self.assertEqual(r['states'],dict.fromkeys(('a','b','c'),'RAN'));self.assertEqual(self.kernel.peak,1)
        self.assertEqual(first,{i:self.m.file(i+'.out').read_bytes() for i in ('a','b','c')});self.assertEqual(self.gates,['a','b','c'])
    def test_fault_and_timeout_child_reap_before_lease(self):
        self.kernel.faults['a']='exit';r=self.run_mock(2);self.assertEqual(r['states'],{'a':'FAILED','b':'RAN','c':'BLOCKED'});self.assertNotIn('a.out',self.m.d['artifacts'])
        self.tearDown();self.setUp();self.kernel.faults['a']='child';self.kernel.duration['a']=9
        r=self.run_mock(1);self.assertEqual(r['states'],{'a':'FAILED','b':'RAN','c':'BLOCKED'},r)
        starts=[x for x in self.kernel.events if x[0]=='start'];first=starts[0][1];reaped=next(x for x in self.kernel.events if x[0]=='wait' and x[1]==first)
        self.assertLessEqual(reaped[2],starts[1][2]);self.assertFalse(self.kernel.groups[first]['children'])
        self.assertTrue(any(x[:2]==('signal',first) and x[3]==signal.SIGKILL for x in self.kernel.events))
    def test_refuse_unapproved_capability_and_media(self):
        from dataclasses import replace
        w=self.backend();L=self.launch(w)
        for bad in (replace(L,definition_sha256='0'*64),replace(L,command=(str(W.PY),'-c','print(1)')),replace(L,outputs=(('a.out','movie.mp4'),)),replace(L,resources=(('workers',1),('cpu',1),('provider:api',1))),replace(L,command=(*L.command,'--surprise'))):
            with self.assertRaises((W.WorkerError,M.ManagerError)):w._validate_launch(bad)
        self.capfiles['a'].write_text('{}')
        with self.assertRaises((W.WorkerError,M.ManagerError)):w._validate_launch(L)
    def test_capability_snapshot_and_output_limits(self):
        w=self.backend();L=self.launch(w);s=w.prepare(L)
        self.assertIn('(deny network*)',s.profile.read_text());self.assertIn('(deny process-fork)',s.profile.read_text());self.assertNotIn(os.environ.get('HOME','impossible')+'/Library',s.profile.read_text())
        (L.output/'a.json').write_text('{"value":1}');w._outputs(s)
        (L.output/'extra.txt').write_text('extra')
        with self.assertRaises(W.WorkerError):w._outputs(s)
        (L.output/'extra.txt').unlink();(L.output/'a.json').write_text('x'*5000)
        with self.assertRaises(W.WorkerError):w._outputs(s)
    def test_unverified_group_holds_lease_fatal(self):
        self.kernel.faults['a']='unreaped';self.kernel.duration['a']=9
        R=self.run_mock(1);self.assertTrue(R['fatal']);self.assertEqual(R['states']['a'],'CANCEL_FAILED');self.assertEqual(R['held_resources']['workers'],1)
        self.assertFalse(any(x[0]=='start' and x[3]=='b' for x in self.kernel.events))
    def test_conservative_media_provider_source_screen(self):
        for code in (b'import subprocess',b'import socket',b'import ffmpeg',b'import os\nos.system("ffmpeg")',b'__import__("requests")',b'eval("1")'):
            with self.assertRaises(W.WorkerError):W.conservative_source_check(code)
        W.conservative_source_check(SCRIPT.encode())
    def test_mock_unexpected_extra_output_fails(self):
        self.kernel.faults['a']='extra';r=self.run_mock(2);self.assertEqual(r['states'],{'a':'FAILED','b':'RAN','c':'BLOCKED'});self.assertNotIn('a.out',self.m.d['artifacts'])
if __name__=='__main__':unittest.main(verbosity=2)
