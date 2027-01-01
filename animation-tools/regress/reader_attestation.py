"""Disposable cryptographic identity/key/project/replay controls; no real key."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT)]
from studio import reader_attestation as RA,signer as SG
from plan import readings as RD,story,planner as PP
from motion import worker as W
from manifest import Manifest
import keys
T='2026-12-31T00:00:00Z'
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name).resolve();self.trust,self.signers=keys.make(self.h/'keys',{'reader-a':'reader','reader-b':'reader','judge':'reviewer','owner':'owner','alias':'reader'})
        self.home=self.h/'project';self.home.mkdir();self.m=Manifest(self.home/'manifest.json',project='read-proof',trust=self.trust);self.text='A guard waits.';self.ids=['first','second'];self.make_inputs()
    def reg(self,i,b):
        p=self.home/(i+'.json');p.write_bytes(b);self.m.register(i,'data',p.name,draft=False);return i
    def make_inputs(self,reviewer='judge'):
        self.reg('source',self.text.encode());reg=RD.new_register(self.text);files=[]
        for name,i in zip(('reader-a','reader-b'),self.ids):
            raw=W.canon(dict(format=RD.FORMAT,reader=name,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(self.text.encode()),records=[dict(id=i+'actor',type='entity',unit='000_001',quote='A guard',what='person',name='guard'),dict(id=i+'event',type='event',unit='000_001',quote='waits',actor=i+'actor',verb='wait')]));RD.register(reg,raw,self.text,T);files.append(raw);self.reg(i,raw)
        self.reg('register',W.canon(reg));R=RD.compare(self.text,files,reg)['reading'];P=PP.make(story.text_source(self.text,'typed story'),reading=R,delivery_rates=(24,48,60));self.reg('review',W.canon(RD.review(P,self.signers[reviewer],'disposable actual source reviewer proof')))
    def bundle(self,signers=None,reviewer='judge'):
        return RA.create(self.m,'source','register',self.ids,'review',signers or [self.signers['reader-a'],self.signers['reader-b']],self.signers[reviewer])
    def verify(self,d,ledger=None):return RA.verify(self.m,d,'source','register',self.ids,'review',ledger={} if ledger is None else ledger)
    def test_current_exact_accountability_and_replay(self):
        d=self.bundle();ledger={};self.assertTrue(self.verify(d,ledger));self.assertEqual(len(ledger),3);self.assertTrue(self.verify(d,ledger));self.assertEqual(len(ledger),3)
        key=d['readers'][0]['signed']['event'];self.assertRaisesRegex(ValueError,'replay',self.verify,d,{key:'different-signed-facts'})
        for mut in ('missing','foreign','alias','duplicate','raw','register','review','scope'):
            b=copy.deepcopy(d)
            if mut=='missing':b['readers'].pop()
            elif mut=='foreign':b['readers'][0]['input']['id']='another-reading'
            elif mut=='alias':b['readers'][0]['name']='alias'
            elif mut=='duplicate':b['readers'][1]['signed']['event']=key
            elif mut in ('raw','register','review'):(b['readers'][0]['input'] if mut=='raw' else b[mut])['fingerprint']='0'*64
            elif mut=='scope':b['scope']['scope_id']='0'*32
            with self.assertRaises(Exception,msg=mut):self.verify(b)
        # Changed and restored raw bytes still advance version; old signature
        # cannot apply to same bytes under a later registered revision.
        raw=self.m.file('first').read_bytes();self.reg('first',raw+b'\n');self.reg('first',raw)
        with self.assertRaises(ValueError):self.verify(d)
    def test_distinct_enrolled_key_not_free_text_alias_or_owner(self):
        # A registry can mistakenly enroll same public key under two names.
        # Real cryptographic signatures under both names still cannot pass.
        allow=self.trust/'allowed_signers';lines=allow.read_text().splitlines();a=next(x for x in lines if x.startswith('reader-a '));allow.write_text('\n'.join(a.replace('reader-a ','reader-b ',1) if x.startswith('reader-b ') else x for x in lines)+'\n')
        b=SG.Signer(self.signers['reader-a'].key,'reader-b');d=self.bundle([self.signers['reader-a'],b])
        with self.assertRaisesRegex(ValueError,'same event, signing key or accountable identity'):self.verify(d)
        # Owner's real legacy review signature still does not establish an
        # independently enrolled reviewer role for production accountability.
        self.make_inputs(reviewer='owner');d=self.bundle([self.signers['reader-a'],b],reviewer='owner')
        # restore distinct proper reader keys first, then isolate owner refusal
        allow.write_text('\n'.join(lines)+'\n');d=self.bundle(reviewer='owner')
        with self.assertRaisesRegex(ValueError,'accountable role'):self.verify(d)
    def test_punctuation_alias_even_with_separately_enrolled_key(self):
        # Two different enrolled keys under only punctuation-variant names
        # cannot establish independent accountable identity.
        allow=self.trust/'allowed_signers';line=next(x for x in allow.read_text().splitlines() if x.startswith('alias '));allow.write_text(allow.read_text()+line.replace('alias ','reader_a ',1)+'\n')
        roles=self.trust/'roles.json';r=json.loads(roles.read_text());r['reader_a']='reader';roles.write_text(json.dumps(r));raw1=self.m.file('first').read_bytes();d=json.loads(self.m.file('second').read_bytes());d['reader']='reader_a';raw2=W.canon(d);reg=RD.new_register(self.text)
        for raw in (raw1,raw2):RD.register(reg,raw,self.text,T)
        self.reg('second',raw2);self.reg('register',W.canon(reg));R=RD.compare(self.text,[raw1,raw2],reg)['reading'];P=PP.make(story.text_source(self.text,'typed story'),reading=R,delivery_rates=(24,48,60));self.reg('review',W.canon(RD.review(P,self.signers['judge'],'disposable exact alias attack source review')))
        alias=SG.Signer(self.signers['alias'].key,'reader_a');self.assertNotEqual(alias.id,self.signers['reader-a'].id)
        with self.assertRaisesRegex(ValueError,'aliases'):self.bundle([self.signers['reader-a'],alias])
    def test_cross_project_scope_and_unenrolled_reader(self):
        d=self.bundle();m=self.m;other=self.h/'other';other.mkdir();self.m=Manifest(other/'manifest.json',project='read-proof',trust=self.trust);self.home=other
        for i in ('source','first','second','register','review'):self.reg(i,m.file(i).read_bytes())
        with self.assertRaisesRegex(ValueError,'scope'):self.verify(d)
        self.m=m;roles=self.trust/'roles.json';r=json.loads(roles.read_text());r['reader-a']='reviewer';roles.write_text(json.dumps(r))
        with self.assertRaises(Exception):self.verify(d)
if __name__=='__main__':unittest.main(verbosity=2)
