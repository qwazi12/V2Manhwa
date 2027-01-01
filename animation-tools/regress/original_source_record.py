"""Original typed text rights and fixture source rejection; no media."""
import json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from studio import source_normalization as SN
from studio.manifest import Manifest
from series import original_source_record as OS
from motion import worker as W
from plan import readings as RD,story
import keys
class Tests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);d=Path(t.name).resolve();self.d=d/'project';self.d.mkdir()
        trust,S=keys.make(d/'keys-test',{'owner':'owner','reviewer':'reviewer'});self.S=S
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
