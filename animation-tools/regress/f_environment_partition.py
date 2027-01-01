"""Actual temporary Manifest source metadata and pure reserve-history controls.
No media, source rights, providers or production keys."""
import sys,copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from studio import run
from manifest import Manifest
from finish import production_cels as PC,art_dispatch as AD
from world import environment_art_partition as P,environment_art_dispatch as E,environment_art_jobs as J
from motion import worker as W
import f_environment_art_jobs as F
H='a'*64;B='b'*64
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.base=Path(self.tmp.name);self.m=Manifest(self.base/'manifest.json','test-env')
        f=F.Tests();f.setUp();f.ref=dict(id='source',kind='data',fp=H,version=1,sha256=H);f.proof['claims']['/locations/0/id']['evidence']['artifact']=f.ref
        self.work=f.work();self.ref=f.ref;self.wp=self.reg('work',J.KIND,self.work)
    def reg(self,id,kind,d,parents=()):
        name=id+'.json';(self.base/name).write_bytes(W.canon(d));self.m.register(id,kind,name,parents=list(parents));return PC.pin(self.m.d['artifacts'][id])
    def dispatch(self,id,jobs):
        intent=dict(format=E.INTENT,model=dict(provider='provider',model='model',version='one',adapter='adapter',tool='tool',executable_sha256=H),work_jobs=sorted(jobs))
        d=E.recipe(self.work,self.wp,intent,self.ref,[self.ref]);self.reg(id,'design-art-job-set',d,['work']);return d
    def test_actual_current_partition_overlap(self):
        jobs=[x['id'] for x in self.work['jobs']]
        a=self.dispatch('a',jobs[:1]);b=self.dispatch('b',jobs[1:2])
        claim=P.claim_current(self.m,'a',[x['id'] for x in a['jobs']],a['jobs'])
        self.assertEqual(P.shape(claim,[x['id'] for x in a['jobs']]),claim)
        self.dispatch('c',jobs[:1])
        with self.assertRaisesRegex(ValueError,'duplicate environment'):P.claim_current(self.m,'a',[x['id'] for x in a['jobs']],a['jobs'])
    def test_cross_work_registration_alias_refused(self):
        jobs=[x['id'] for x in self.work['jobs']]
        a=self.dispatch('a',jobs[:1])
        wp2=self.reg('other-work',J.KIND,self.work)
        intent=dict(format=E.INTENT,model=dict(provider='provider',model='different-model',version='two',adapter='adapter',tool='tool',executable_sha256=B),work_jobs=jobs[:1])
        d=E.recipe(self.work,wp2,intent,self.ref,[self.ref]);self.reg('other-partition','design-art-job-set',d,['other-work'])
        with self.assertRaisesRegex(ValueError,'duplicate environment'):P.claim_current(self.m,'a',[x['id'] for x in a['jobs']],a['jobs'])
    def test_stale_current_partition_refused(self):
        jobs=[x['id'] for x in self.work['jobs']]
        a=self.dispatch('a',jobs[:1]);self.dispatch('b',jobs[1:2]);(self.base/'b.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'bytes changed'):P.claim_current(self.m,'a',[x['id'] for x in a['jobs']],a['jobs'])
    def test_same_source_content_alias_and_mutate_revert(self):
        s=copy.deepcopy(self.work['jobs'][0]['scope']);old=P.source_view(s)
        s['source_refs'][0].update(id='other',version=7,fp=B);self.assertEqual(P.source_view(s),old)
        s['source_refs'][0]['sha256']=B;self.assertNotEqual(P.source_view(s),old)
        s['source_refs'][0]['sha256']=H;self.assertEqual(P.source_view(s),old)
        s['state']['lighting']='night';self.assertNotEqual(P.source_view(s),old)
    def auth(self,id,job,key):
        return dict(job_set=dict(id=id,kind='design-art-job-set',version=1,fp=H,sha256=B),jobs=[job],work_claims=dict(format=P.FORMAT,work_order=self.wp,rows=[dict(job=job,work_job=H,source_view_sha256=key)]))
    def test_global_history_cost_and_zero_retry(self):
        a=self.auth('set1',H,B);b=self.auth('set2',B,B);other=self.auth('set2',B,H)
        attempts={'old':dict(authorization=a,key='budget1',terminal={'outcome':'failed'},uncertain=False)}
        row=dict(attempt_id='old',status='reserved',charged_micro=None,charge_basis='pending')
        ledgers={'budget1':dict(rows=[row])}
        with self.assertRaisesRegex(ValueError,'reserved/charged'):P.check_history_claims(b,attempts,ledgers)
        P.check_history_claims(other,attempts,ledgers)
        row.update(status='failed',charged_micro=0,charge_basis='provider-ledger')
        P.check_history_claims(a,attempts,ledgers)
        with self.assertRaisesRegex(ValueError,'another job-set'):P.check_history_claims(b,attempts,ledgers)
        row['charged_micro']=1
        with self.assertRaisesRegex(ValueError,'charged'):P.check_history_claims(a,attempts,ledgers)
        row['charged_micro']=0;attempts['old']['uncertain']=True
        with self.assertRaisesRegex(ValueError,'uncertain'):P.check_history_claims(a,attempts,ledgers)
    def test_legacy_exact_classification_or_hold(self):
        j=[self.work['jobs'][0]['id']];d=self.dispatch('a',j);a=self.auth('other',H,B)
        old={'old':dict(authorization={'job_set':PC.pin(self.m.d['artifacts']['a'])})}
        with self.assertRaisesRegex(ValueError,'legacy environment'):P.check_legacy_history(self.m,a,old)
        old['old']['authorization']['job_set']['sha256']=H
        with self.assertRaisesRegex(ValueError,'historical work identity'):P.check_legacy_history(self.m,a,old)
if __name__=='__main__':unittest.main()
