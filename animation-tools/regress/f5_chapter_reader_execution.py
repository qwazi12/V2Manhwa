"""Executable dual-reader whole chapter context tests; only local mock commands."""
import copy,json,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(R))
sys.path.insert(0,str(R/'regress'))
import f5_chapter_reader_bridge as F
from plan import reader_launch as L,readings as A

MOCK=r"""
import json,re,sys
name,mode,prefix=sys.argv[1:]
q=json.load(sys.stdin);c=q['chapter_context']
rows=[dict(kind=r['kind'],id=r['id'],sha256=r['sha256'],status='context-only' if 'context-only' in r['allowed'] else 'credit-only' if 'credit-only' in r['allowed'] else 'unresolved') for r in c['response_contract']['required']]
records=[dict(id=prefix+str(n),type='unresolved',unit=u['id'],quote=u['text'],reason='unsupported',why='mock has no semantic reader') for n,u in enumerate(q['units'])]
if mode=='omit-panel': rows.remove(next(r for r in rows if r['kind']=='panel'))
if mode=='omit-registry': rows.remove(next(r for r in rows if r['kind']=='registry-descriptor'))
if mode=='wrong-hash': rows[0]['sha256']='0'*64
if mode=='duplicate': rows.append(rows[0].copy())
if mode=='false-read': next(r for r in rows if r['kind']=='span')['status']='read'
if mode=='foreign':rows[0]['id']='foreign'
print(json.dumps(dict(format='story-reading-1',reader=name,kind='model',recorded_as='fixture',made_at='1970-01-01T00:00:00Z',source_sha256=q['source_sha256'],request_sha256=q['request_sha256'],chapter_context_sha256=('0'*64 if mode=='wrong-context' else c['context_sha256']),chapter_coverage=rows,records=records)))
"""

class Controls(unittest.TestCase):
    def setUp(self):
        self.f=F.Controls();self.f.setUp();self.addCleanup(self.f.tearDown)
        self.root=self.f.root
        self.mock=self.root/'reader.py';self.mock.write_text(MOCK)
        self.exe=Path(sys.executable).resolve()
    def req(self,series='copper',name='Mira',prop='cup'):
        m,r,s,_,_=self.f.fixture(series,name,prop)
        return self.f.build(m,r,s)['request']
    def conf(self,mode='ok'):
        pins={str(self.exe):L.sha(self.exe.read_bytes()),str(self.mock):L.sha(self.mock.read_bytes())}
        return L.canon(dict(format='reader-command-pair-1',version=1,mode='mock',readers=[
            dict(name='Reader '+str(i),argv=[str(self.exe),'-I','-B',str(self.mock),'Reader '+str(i),md,prefix],files=pins,timeout_seconds=10,attempts=1)
            for i,(md,prefix) in enumerate([('ok','alpha'),(mode,'beta')],1)]))
    def run_job(self,q,job='job',mode='ok',pin=None):
        raw=L.canon(q);source=q['text'].encode();c=self.conf(mode)
        return L.launch(source,L.sha(source),c,L.sha(c),self.root,job,chapter_request_bytes=raw,chapter_request_sha256=L.sha(raw) if pin is None else pin)
    def test_01_whole_context_two_unrelated_chapters(self):
        for series,name,prop in [('copper','Mira','cup'),('river','Niko','lamp')]:
            q=self.req(series,name,prop);status,path=self.run_job(q,series)
            self.assertEqual(status['status'],'BLOCKED',status)
            self.assertEqual((path/'request.json').read_bytes(),L.canon(q))
            self.assertEqual(status['chapter_context_sha256'],q['chapter_context']['context_sha256'])
            self.assertEqual({x['request_sha256'] for x in status['attempts']},{L.sha(L.canon(q))})
            reg=json.loads((path/'register.json').read_bytes());cmp=json.loads((path/'comparison.json').read_bytes())
            self.assertEqual([x['did'] for x in reg['entries']],['registered','registered','opened','opened'])
            self.assertTrue(all(x['chapter_context_sha256']==status['chapter_context_sha256'] for x in reg['entries']))
            self.assertEqual(cmp['chapter_context_sha256'],status['chapter_context_sha256'])
            self.assertTrue(cmp['chapter_context_findings'])
            self.assertTrue(cmp['reading']['unresolved'])
            for i in (1,2):
                r=json.loads((path/f'reading-{i}.json').read_bytes());self.assertEqual(len(r['chapter_coverage']),len(q['chapter_context']['response_contract']['required']))
    def test_02_raw_pin_and_resealed_bad_unit_mapping(self):
        q=self.req()
        with self.assertRaises(L.LaunchError):self.run_job(q,pin='0'*64)
        self.assertFalse((self.root/'job').exists())
        q['chapter_context']['reader_unit_map'].pop()
        q['chapter_context']['context_sha256']=A.X.sha({k:v for k,v in q['chapter_context'].items() if k!='context_sha256'})
        q['request_sha256']=A.X.sha({k:v for k,v in q.items() if k!='request_sha256'})
        with self.assertRaises(A.ReadingsError):self.run_job(q)
        self.assertFalse((self.root/'job').exists())
    def test_03_response_faults_publish_only_status(self):
        q=self.req()
        for n,mode in enumerate(('omit-panel','omit-registry','wrong-context','wrong-hash','duplicate','false-read','foreign')):
            with self.subTest(mode=mode):
                s,p=self.run_job(q,'fault'+str(n),mode)
                self.assertEqual(s['status'],'BLOCKED',s)
                self.assertEqual([f.name for f in p.iterdir()],['status.json'])
    def test_04_compare_cannot_drop_or_swap_context(self):
        q=self.req();s,p=self.run_job(q)
        reg=json.loads((p/'register.json').read_bytes());files=[(p/f'reading-{i}.json').read_bytes() for i in (1,2)]
        with self.assertRaises(A.ReadingsError):A.compare(q['text'],files,reg)
        other=copy.deepcopy(q);ctx=other['chapter_context'];ctx['world_authority']='different context'
        ctx['context_sha256']=A.X.sha({k:v for k,v in ctx.items() if k!='context_sha256'})
        other['request_sha256']=A.X.sha({k:v for k,v in other.items() if k!='request_sha256'})
        with self.assertRaises(A.ReadingsError):A.compare(q['text'],files,reg,chapter_request=other)
        reg['chapter_context_sha256']='0'*64
        with self.assertRaises(A.ReadingsError):A.compare(q['text'],files,reg,chapter_request=q)
    def test_05_resealed_contract_omission_rejected(self):
        q=self.req();ctx=q['chapter_context'];ctx['response_contract']['required'].pop()
        ctx['context_sha256']=A.X.sha({k:v for k,v in ctx.items() if k!='context_sha256'})
        q['request_sha256']=A.X.sha({k:v for k,v in q.items() if k!='request_sha256'})
        with self.assertRaises(A.ReadingsError):self.run_job(q)
        self.assertFalse((self.root/'job').exists())
if __name__=='__main__':unittest.main(verbosity=2)
