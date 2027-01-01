"""Data-only Linux prerequisite and future runtime review controls; no no-op execution."""
import sys,unittest,time,tempfile,copy,uuid
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import dag_linux_qualification as L,signer as SG
import keys
H='a'*64
def fixture(strict=False,origin='REMOTE_REPORTED_DIAGNOSTIC'):
    host=dict(system='Linux',release='fixture',machine='x86_64',python_version='3.12.1',waitid=True,restriction={'CapEff':'0000','NoNewPrivs':'1','Seccomp':'2','Seccomp_filters':'1'})
    tools={k:dict(path=p,sha256=H) for k,p in L.TOOL_PATHS.items()};tools['python']=dict(path='/usr/bin/python3.12',sha256=H)
    mounts=['/usr','/lib','/lib64'];pol={'dag_sandbox_preflight.py':H,'dag_linux_qualification.py':H};p=dict(bubblewrap_strict=dict(status='PASS_NOOP' if strict else 'REFUSED',exit_code=0 if strict else 1,detail='' if strict else 'network denied'),unshare_namespace_only=dict(status='PASS_NOOP',exit_code=0,detail=''))
    return host,tools,mounts,pol,L.report(host,tools,mounts,pol,p,100,origin=origin)
class Tests(unittest.TestCase):
    def test_no_namespace_fallback(self):
        h,t,m,p,d=fixture();self.assertIn('STRICT_BWRAP_UNAVAILABLE_OR_REFUSED',d['blockers']);self.assertIn('UNSHARE_NAMESPACE_ONLY_NOT_FALLBACK',d['blockers'])
        for k in ('available','may_launch','parallel_enabled','actual_isolation_verified','production_eligible'):self.assertFalse(d[k])
        self.assertEqual(L.verify_receipt(d,host=h,tools=t,mounts=m,policy=p),d)
    def test_all_noops_still_hold(self):
        _,_,_,_,d=fixture(True,'LOCAL_FIXED_NOOPS');self.assertFalse(d['available']);self.assertFalse(d['may_launch']);self.assertEqual(set(d['required_independent_runtime']),set(L.REQUIRED))
        self.assertIn('NO_INDEPENDENT_LINUX_BACKEND_ENROLLED',d['blockers'])
    def test_stale_or_forged_receipt(self):
        h,t,m,p,d=fixture()
        for change in ({'available':True},{'commands':{}},{'blockers':[]},{'actual_isolation_verified':True}):
            with self.assertRaises(ValueError):L.verify_receipt(d|change,host=h,tools=t,mounts=m,policy=p)
        for change in [dict(host=h|{'release':'foreign'},tools=t,mounts=m,policy=p),dict(host=h,tools=t|{'bwrap':t['bwrap']|{'sha256':'b'*64}},mounts=m,policy=p),dict(host=h,tools=t,mounts=m,policy=p|{'dag_linux_qualification.py':'c'*64})]:
            with self.assertRaises(ValueError):L.verify_receipt(d,**change)
    def test_bad_probe(self):
        h,t,m,p,d=fixture();pr=copy.deepcopy(d['probes']);pr['bubblewrap_strict']['exit_code']=0
        with self.assertRaises(ValueError):L.report(h,t,m,p,pr,100,origin='REMOTE_REPORTED_DIAGNOSTIC')
        pr.pop('bubblewrap_strict')
        with self.assertRaises(ValueError):L.report(h,t,m,p,pr,100,origin='REMOTE_REPORTED_DIAGNOSTIC')
    def test_no_current_runtime_enrollment(self):
        h,t,m,p,d=fixture(True,'LOCAL_FIXED_NOOPS')
        a=SimpleNamespace(trust=SG.PINNED,source_ok=lambda:True)
        with patch.object(L,'inventory',return_value=(h,t,m,p)):
            with self.assertRaisesRegex(L.Hold,'not enrolled'):L.require_runtime(a,{'capability':'fixture'},d)
        self.assertFalse(L.CAPABILITIES);self.assertFalse(L._OBSERVED)
    def test_runtime_exact_scope_and_signed_role(self):
        h,t,m,p,d=fixture(True,'LOCAL_FIXED_NOOPS');runtime={k:H for k in L.RUNTIME_KEYS};body=dict(format=L.RUNTIME_FORMAT,project_identity={'fixture':'original'},source_scope_sha256=H,report_sha256=d['receipt_sha256'],runtime=runtime,tested_ns=200,capability='original',probes=[dict(id=k,status='PASS_INDEPENDENTLY_OBSERVED',command_sha256=f'{i+1:064x}',evidence_sha256=f'{i+20:064x}',started_ns=110,finished_ns=150,all_processes_reaped=True) for i,k in enumerate(L.REQUIRED)],reviewer=None)
        L.runtime_shape(body,d,body['project_identity'],H,runtime,now_ns=201)
        for x in (body|{'source_scope_sha256':'b'*64},body|{'runtime':runtime|{'profile_sha256':'b'*64}},body|{'probes':body['probes'][:-1]},body|{'tested_ns':202}):
            with self.assertRaises(ValueError):L.runtime_shape(x,d,body['project_identity'],H,runtime,now_ns=201)
        # An off-host reported no-op can never qualify a runtime.
        _,_,_,_,remote=fixture(True)
        with self.assertRaises(L.Hold):L.runtime_shape(body|{'report_sha256':remote['receipt_sha256']},remote,body['project_identity'],H,runtime,now_ns=201)
        with tempfile.TemporaryDirectory() as tmp:
            trust,people=keys.make(Path(tmp)/'keys',{'owner':'owner','owner2':'owner','reviewer':'reviewer'})
            events={};a=SimpleNamespace(project='fixture',trust=trust,ledger=lambda:events)
            for person in ('reviewer','owner2'):
                k=people[person];f=L.runtime_facts(a,body);f.update(signer=k.principal,key_id=k.id,event=uuid.uuid4().hex,time='2000-01-01T00:00:00Z');body['reviewer']=dict(f,sig=k.sign(SG.canon(f)))
                if person=='reviewer':self.assertEqual(L.signed_runtime_review(a,body,people['owner'].id),k.id)
                else:
                    with self.assertRaises(ValueError):L.signed_runtime_review(a,body,people['owner'].id)
if __name__=='__main__':unittest.main()
