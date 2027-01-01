"""Real disposable signature and current data capability controls; no subprocess."""
import sys,tempfile,unittest,copy
from dataclasses import asdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import keys,dag_process_worker as W,manager as M
from studio import data_worker_review as R,signer as SG
from manifest import Manifest
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);h=Path(t.name).resolve();self.h=h/'project';self.h.mkdir()
        trust,self.people=keys.make(h/'keys',{'owner':'owner','reviewer':'reviewer','other':'owner'})
        self.m=Manifest(self.h/'manifest.json','fixture',trust=trust)
        self.put('source','data',b'{"source":1}')
        self.s=self.put('script','code',b'import json\n',suffix='.py')
        self.cap=dict(format=W.FORMAT,authority=W.AUTHORITY,stage_id='one',definition_sha256='a'*64,script=asdict(self.s),code_refs=[asdict(self.s)],command_args=['{stage}/one.json'],declared_cwd=str(ROOT),outputs=[dict(id='one',path='one.json')],max_output_bytes=1024,max_seconds=5)
        self.p=self.put('cap','data',M.canonical(self.cap),parents=['script'])
    def put(self,i,k,raw,parents=(),suffix='.json'):
        f=self.h/(i+suffix);f.write_bytes(raw);self.m.register(i,k,f.name,parents=parents,draft=False);return M.fresh_ref(self.m,i)
    def record(self,who='reviewer',body=None):
        body=R.subject(self.m,self.p,self.cap) if body is None else body
        k=self.people[who];stamp=dict(by=k.principal,key_id=k.id,event='worker-review-'+who,time='2027-01-01T04:00:00Z')
        stamp['sig']=k.sign(SG.canon(R.fact(self.m.project,body,stamp)));return dict(subject=body,signed=stamp)
    def grant(self,d):
        q=self.put('review','data',M.canonical(d));self.m.source('fixture',True,by=self.people['owner'],note='disposable source only')
        return q
    def test_current_review(self):
        q=self.grant(self.record());self.assertTrue(R.verify(self.m,self.p,self.cap,q,fixture=True))
        # Fresh manifest sees persisted review event.
        self.m=Manifest(self.m.path,'fixture',trust=self.m.trust)
        self.assertTrue(R.verify(self.m,self.p,self.cap,q,fixture=True))
        self.assertIn('worker-review-reviewer',self.m.ledger())
        with self.assertRaises(ValueError):R.verify(self.m,self.p,self.cap,q)
    def test_owner_or_tampered_ref_rejected(self):
        q=self.grant(self.record('other'))
        with self.assertRaises(ValueError):R.verify(self.m,self.p,self.cap,q,fixture=True)
        d=self.record();d['subject']['definition_sha256']='b'*64;q=self.grant(d)
        with self.assertRaises(ValueError):R.verify(self.m,self.p,self.cap,q,fixture=True)
    def test_authorized_source_stale_or_wrong_script(self):
        q=self.grant(self.record())
        (self.h/'script.py').write_text('import sys\n')
        with self.assertRaises(ValueError):R.verify(self.m,self.p,self.cap,q,fixture=True)
        self.m.source('fixture',False)
        with self.assertRaises(ValueError):R.verify(self.m,self.p,self.cap,q,fixture=True)
if __name__=='__main__':unittest.main(verbosity=2)
