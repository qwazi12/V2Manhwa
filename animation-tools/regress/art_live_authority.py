"""Actual Manifest readback with isolated mocked eligibility; no live provider."""
import sys,tempfile,unittest,json,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import art_execution as E,art_dispatch as AD,production_cels as PC
from manifest import Manifest
from gateset import Ctx
from regress.production_cels import data
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup);self.p=Path(self.t.name).resolve();self.m=Manifest(self.p/'manifest.json','original-test');self.stages=[]
        *_,o,x,d,t,c=data();self.x=x
        self.add('jobs',PC.JOB_KIND,AD.canon(o));self.x['job_set']=PC.pin(self.m.d['artifacts']['jobs'])
        for k,kind in E.GUARD_KINDS.items():self.add(k,kind,AD.canon({'fixture_only':k}))
        self.x['provider_request_sha256']=self.m.d['artifacts']['request']['sha256'];self.seal()
    def add(self,id,kind,raw,parents=(),guards=()):
        p=self.p/(id+'.json');p.write_bytes(raw);self.m.register(id,kind,p.name,parents=parents,guard_parents=guards)
        if not any(str(p) in s['files'] for s in self.stages):self.stages.append({'files':[str(p)]})
    def seal(self):self.x['authorization_sha256']=AD.digest({k:v for k,v in self.x.items() if k!='authorization_sha256'})
    def gate(self,parents=None,guards=()):
        self.add('auth','art-execution-authorization',AD.canon(self.x),parents=['jobs',*E.GUARD_KINDS] if parents is None else parents,guards=guards)
        return E.authorization_gate(Ctx(ROOT,{'stages':self.stages},self.m.file('auth'),m=self.m,id='auth'))[0]
    def test_actual_missing_enrollment_cannot_pass_even_mock_eligibility(self):
        with patch.object(E,'prepare_live',return_value={'status':'ELIGIBLE_TO_RESERVE','authorization':self.x}) as w:
            f=self.gate();self.assertEqual(f['verdict'],'FAIL');self.assertIn('enrolled',f['observed']);self.assertEqual(w.call_count,1)
    def test_guard_only_pin_cannot_supply_required_role(self):
        with patch.object(E,'prepare_live',side_effect=AssertionError('must not reach eligibility')):
            f=self.gate(['jobs','request','budget','preflight','ledger'],guards=['readiness']);self.assertEqual(f['verdict'],'FAIL');self.assertIn('selected',f['observed'])
    def test_foreign_exact_request_refused(self):
        self.x['provider_request_sha256']='2'*64;self.seal()
        with patch.object(E,'prepare_live',side_effect=AssertionError('must not reach eligibility')):
            f=self.gate();self.assertEqual(f['verdict'],'FAIL');self.assertIn('request differs',f['observed'])
    def test_actual_wrong_authorization_rederivation_refuses(self):
        with patch.object(E,'prepare_live',return_value={'status':'BLOCKED','code':'NO_APPROVAL'}):
            f=self.gate();self.assertEqual(f['verdict'],'FAIL');self.assertIn('NO_APPROVAL',f['observed'])
if __name__=='__main__':unittest.main()
