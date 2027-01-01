"""Original typed text rights and fixture source rejection; no media."""
import json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from studio import source_normalization as SN
from studio.manifest import Manifest
from series import original_source_record as OS
from motion import worker as W
from plan import readings as RD,story,planner
import keys
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);d=Path(t.name).resolve();self.d=d/'project';self.d.mkdir()
        trust,S=keys.make(d/'keys-test',{'owner':'owner','reviewer':'reviewer','reader-a':'reader','reader-b':'reader'});self.S=S
        self.m=Manifest(self.d/'manifest.json',project='original-source-fixture',trust=trust)
        text='A guard waits in a hall.'
        self.put('raw','data',text.encode())
        pair=[]
        for pre in ('a','b'):
            v=dict(format=RD.FORMAT,reader='reader-'+pre,kind='person',recorded_as='fixture',made_at='2026-12-31T14:00:00Z',source_sha256=W.sha(text.encode()),records=[dict(id=pre+'person',type='entity',unit='000_001',quote='A guard',what='person',name='guard'),dict(id=pre+'place',type='entity',unit='000_001',quote='a hall',what='place',name='hall'),dict(id=pre+'act',type='event',unit='000_001',quote='waits',verb='wait',actor=pre+'person',places=[['in',pre+'place']],already=True)])
            b=W.canon(v);self.put(pre,'data',b);pair.append(b)
        reg=RD.new_register(text)
        for b in pair:RD.register(reg,b,text,'2026-12-31T14:00:00Z')
        self.put('register','data',reg)
        source=story.text_source(text,'typed story');self.put('source',SN.SOURCE,source,['raw'])
        reading=RD.compare(text,pair,reg)['reading'];self.put('reading',SN.READING,reading,['raw','source','a','b','register'])
        self.put('plan','plan-2',{},['source','reading'])
    def put(self,i,k,d,parents=()):
        name=i+'.json';(self.d/name).write_bytes(d if type(d) is bytes else W.canon(d));self.m.register(i,k,name,parents=parents)
    def signed_synthetic(self,reader_owner=False,reviewer='reviewer',foreign=False):
        """Disjoint throwaway test trust and simulated source envelopes only.
        Never use these records as actual enrolled live provider evidence."""
        from studio import signer as SG,reader_attestation as RA
        self.assertNotEqual(self.m.trust,SG.PINNED.resolve())
        text=self.m.file('raw').read_text();source=story.text_source(text,'typed story');pair=[];reg=RD.new_register(text)
        for key in ('a','b'):
            d=json.loads(self.m.file(key).read_bytes());d['recorded_as']='live'
            if reader_owner and key=='a':d['reader']='owner'
            raw=W.canon(d);self.put(key,'data',raw);pair.append(raw)
            RD.register(reg,raw,text,'2026-12-31T14:00:00Z')
        self.put('register','data',reg)
        reading=RD.compare(text,pair,reg)['reading'];plan=planner.make(source,reading=reading,delivery_rates=(24,48,60))
        review=RD.review(plan,self.S[reviewer],'Disposable signed contract, no actual live source evidence')
        self.put('review','data',review)
        reading=RD.compare(text,pair,reg,review=review)['reading'];plan=planner.make(source,reading=reading,delivery_rates=(24,48,60))
        self.assertFalse(plan['unresolved'],plan['unresolved'])
        if foreign:self.put('foreign','data',text.encode())
        self.m.source(OS.ORIGIN,True,self.S['owner'],'Disposable synthetic original text fixture only')
        att=RA.create(self.m,'raw','register',['a','b'],'review',[self.S['owner' if reader_owner else 'reader-a'],self.S['reader-b']],self.S[reviewer]);self.put('attest','data',att)
        self.put('reading',SN.READING,reading,['raw','source','a','b','register','review','attest'])
        self.put('plan','plan-2',plan,['source','reading','a','b','register','review','attest'])
        self.m.source(OS.ORIGIN,True,self.S['owner'],'Disposable synthetic original text fixture only')
    def test_disposable_signed_contract(self):
        self.signed_synthetic();d=OS.derive(self.m,['raw','source','reading','plan'],R,{})
        self.assertEqual(d['authority'],'ORIGINAL_TYPED_TEXT_SOURCE_ONLY');self.assertFalse(d['source_artwork'])
        self.assertFalse(d['art_approved']);self.assertFalse(d['production_release'])
        self.put('source-proof',OS.KIND,d,['raw','source','reading','plan'])
        from gateset import Ctx
        self.assertEqual(OS.gate(Ctx(R,{},self.m.file('source-proof'),m=self.m,id='source-proof'))[0]['verdict'],'PASS')
    def test_foreign_or_changed_signed_source(self):
        self.signed_synthetic(foreign=True)
        with self.assertRaisesRegex(ValueError,'plan lacks exact selected original'):OS.derive(self.m,['foreign','source','reading','plan'],R,{})
        self.m.file('raw').write_text('A guard runs in a hall.')
        with self.assertRaises(ValueError):OS.derive(self.m,['raw','source','reading','plan'],R,{})
    def test_owner_or_reader_cannot_review(self):
        self.signed_synthetic(reader_owner=True)
        with self.assertRaisesRegex(ValueError,'independent reading is unresolved, fixture or stale'):OS.derive(self.m,['raw','source','reading','plan'],R,{})
    def test_owner_as_reviewer_refused(self):
        self.signed_synthetic(reviewer='owner')
        with self.assertRaisesRegex(ValueError,'independent reading is unresolved, fixture or stale'):OS.derive(self.m,['raw','source','reading','plan'],R,{})
    def test_reader_as_reviewer_refused(self):
        self.signed_synthetic(reviewer='reader-a')
        with self.assertRaisesRegex(ValueError,'independent reading is unresolved, fixture or stale'):OS.derive(self.m,['raw','source','reading','plan'],R,{})
    def test_source_without_current_original_rights(self):
        with self.assertRaisesRegex(ValueError,'owner-signed'):OS.derive(self.m,['raw','source','reading','plan'],R,{})
        self.m.source('generic',True,self.S['owner'],'fixture generic rights')
        with self.assertRaisesRegex(ValueError,'owner-signed'):OS.derive(self.m,['raw','source','reading','plan'],R,{})
    def test_fixture_reader_rejected(self):
        self.m.source(OS.ORIGIN,True,self.S['owner'],'fixture original rights only')
        self.assertTrue(self.m.source_ok())
        with self.assertRaisesRegex(ValueError,'fixture or stale'):OS.derive(self.m,['raw','source','reading','plan'],R,{})
        with self.assertRaisesRegex(ValueError,'exact selected'):OS.derive(self.m,['raw','source','plan'],R,{})
if __name__=='__main__':unittest.main(verbosity=2)
