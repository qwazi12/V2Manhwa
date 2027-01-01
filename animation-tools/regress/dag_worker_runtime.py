"""Metadata and temporary-signature controls only. No sandbox/worker invocation."""
import sys,unittest,tempfile,uuid,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import dag_worker_runtime as R,signer as SG
import keys
H='a'*64
def fixture(ok=False):
    h=dict(system='Darwin',release='fixture',machine='arm64',mac_version='15.0',python_version='3.13.2',python_prefix='/opt/python',stdlib='/opt/python/lib/python3.13',waitid=True)
    t={'sandbox':dict(path='/usr/bin/sandbox-exec',sha256=H),'python':dict(path='/opt/python/bin/python3.13',sha256=H)}
    p={k:H for k in ('dag_process_worker.py','dag_runner_adapter.py','dag_scheduler.py','data_worker_review.py','dag_linux_qualification.py','dag_worker_runtime.py')}
    d=R.seatbelt_receipt(h,t,p,dict(available=ok,reason='prerequisite fixture'),100,origin='LOCAL_EXISTING_DOCTOR_REPORTED')
    return h,t,p,d
def runtime(d):
    stage=dict(stage_id='test',definition_sha256=H,capability=dict(id='cap',version=1,fingerprint=H,sha256=H),outputs=[['out','out.json']])
    pins={k:H for k in R.RUNTIME_KEYS};pins['profile_generator_sha256']=R.digest(d['policy'])
    return dict(format=R.RUNTIME_FORMAT,project_identity={'fixture':'original'},source_scope_sha256=H,stage=stage,report_sha256=d['receipt_sha256'],runtime=pins,tested_ns=200,capability='unavailable',probes=[dict(id=k,status='PASS_INDEPENDENTLY_OBSERVED',command_sha256=f'{i+1:064x}',evidence_sha256=f'{i+20:064x}',profile_sha256=H,started_ns=110,finished_ns=150,all_processes_reaped=True) for i,k in enumerate(R.L.REQUIRED)],reviewer=None)
class Tests(unittest.TestCase):
    def test_actual_doctor_not_repeated(self):
        h,t,p,d=fixture()
        with patch.object(R,'inventory',return_value=(h,t,p)),patch('subprocess.run',side_effect=AssertionError('no actual process')):
            q=R.capture_seatbelt();self.assertIsNone(q['doctor']);self.assertFalse(q['may_launch'])
            q=R.capture_seatbelt(d['doctor']);self.assertFalse(q['available']);self.assertIn('SEATBELT_NOOP_NOT_RUN_OR_REFUSED',q['blockers'])
    def test_noop_success_is_not_runtime(self):
        h,t,p,d=fixture(True);self.assertFalse(d['available']);self.assertFalse(d['may_launch']);self.assertIn('SEATBELT_NOOP_ONLY',d['blockers']);self.assertEqual(R.verify_receipt(d,host=h,tools=t,policy=p),d)
        self.assertEqual(d['noop']['argv'][0],'/usr/bin/sandbox-exec');self.assertIn('(deny network*)(deny process-fork)',d['noop']['argv'][2]);self.assertEqual(d['noop']['environment'],{'PATH':'/usr/bin:/bin','LANG':'C'})
    def test_stale_or_tampered_diagnostic(self):
        h,t,p,d=fixture(True)
        for x in (d|{'available':True},d|{'noop':None},d|{'actual_isolation_verified':True}):
            with self.assertRaises(ValueError):R.verify_receipt(x,host=h,tools=t,policy=p)
        with self.assertRaises(ValueError):R.verify_receipt(d,host=h,tools=t|{'python':t['python']|{'sha256':'b'*64}},policy=p)
        with self.assertRaises(ValueError):R.verify_receipt(d,host=h,tools=t,policy=p|{'dag_process_worker.py':'b'*64})
    def test_independent_runtime_exact_scope(self):
        _,_,_,d=fixture(True);b=runtime(d);args=(d,b['project_identity'],H,b['stage'],b['runtime'])
        R.runtime_shape(b,*args,now_ns=201)
        changed=copy.deepcopy(b);changed['probes'][0]['profile_sha256']='b'*64
        for x in (changed,b|{'source_scope_sha256':'b'*64},b|{'stage':b['stage']|{'stage_id':'other'}},b|{'probes':b['probes'][:-1]},b|{'tested_ns':202}):
            with self.assertRaises(ValueError):R.runtime_shape(x,*args,now_ns=201)
        _,_,_,bad=fixture();b['report_sha256']=bad['receipt_sha256']
        with self.assertRaises(R.Hold):R.runtime_shape(b,bad,b['project_identity'],H,b['stage'],b['runtime'],now_ns=201)
    def test_real_signed_independent_role_fixture(self):
        _,_,_,d=fixture(True);b=runtime(d)
        with tempfile.TemporaryDirectory() as tmp:
            trust,people=keys.make(Path(tmp)/'keys',{'owner':'owner','owner2':'owner','reviewer':'reviewer'})
            events={};m=SimpleNamespace(project='fixture',trust=trust,ledger=lambda:events)
            for person in ('reviewer','owner2'):
                k=people[person];f=R.review_facts(m,b);f.update(signer=k.principal,key_id=k.id,event=uuid.uuid4().hex,time='2000-01-01T00:00:00Z');b['reviewer']=dict(f,sig=k.sign(SG.canon(f)))
                if person=='reviewer':self.assertEqual(R.signed_runtime_review(m,b,people['owner'].id),k.id)
                else:
                    with self.assertRaises(ValueError):R.signed_runtime_review(m,b,people['owner'].id)
    def test_missing_guard_no_source_access(self):
        with patch('subprocess.Popen',side_effect=AssertionError('no launch')):
            with self.assertRaises(R.Hold):R.require_start(None,None)
        self.assertFalse(R.CAPABILITIES);self.assertFalse(R._OBSERVED)
    def test_exact_effective_profile_scope(self):
        s=SimpleNamespace(profile_sha256=H,boot_sha256=H,command=('fixed','data'),env={'HOME':'private'})
        R.check_spec(s,H,s.command,s.env,H,H)
        for profile,command,env in [('b'*64,s.command,s.env),(H,('foreign',),s.env),(H,s.command,{'HOME':'host'})]:
            with self.assertRaises(ValueError):R.check_spec(s,profile,command,env,H,H)
    def test_current_guard_only_metadata(self):
        import dag_scheduler as D,manager as M
        from manifest import Manifest
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'diagnostic.json').write_text('{}');m=Manifest(p/'manifest.json',project='fixture');m.register('diagnostic','data','diagnostic.json');r=M.fresh_ref(m,'diagnostic')
            s=SimpleNamespace(launch=SimpleNamespace(guard_refs=(r,)),refs=())
            self.assertEqual(R.guard_document(m,s,r),{})
            with self.assertRaises(ValueError):R.guard_document(m,SimpleNamespace(launch=s.launch,refs=(r,)),r)
            with self.assertRaises(ValueError):R.guard_document(m,SimpleNamespace(launch=SimpleNamespace(guard_refs=()),refs=()),r)
if __name__=='__main__':unittest.main()
