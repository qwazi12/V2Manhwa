"""Data-only root registration controls; no production source key or media."""
import json,sys,tempfile,time,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
from manifest import Manifest,Blocked
import keys

class Tests(unittest.TestCase):
    def test_exact_atomic_roots_and_stale_source(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();p=root/'project';p.mkdir()
            trust,people=keys.make(root/'keys',{'owner':'owner'});m=Manifest(p/'manifest.json',project='source batch fixture',trust=trust)
            (p/'a.txt').write_text('first');(p/'b.py').write_text('x=1')
            rows=[('src:a.txt','data','a.txt'),('src:b.py','code','b.py')]
            self.assertEqual(m.register_source_batch(rows),[x[0] for x in rows])
            m.source('synthetic source',True,by=people['owner']);self.assertTrue(m.source_ok())
            rev=m.d['rev'];self.assertEqual(m.register_source_batch(rows*2),[x[0] for x in rows]);self.assertEqual(m.d['rev'],rev)
            self.assertTrue(m.source_ok());(p/'b.py').write_text('x=2')
            m.register_source_batch(rows);self.assertEqual(m.d['artifacts']['src:b.py']['version'],2);self.assertFalse(m.source_ok())
            prev=m.path.read_bytes();(p/'new.txt').write_text('new')
            with self.assertRaises(ValueError):m.register_source_batch([('src:new.txt','data','new.txt'),('src:a.txt','panel','a.txt')])
            self.assertEqual(m.path.read_bytes(),prev);self.assertNotIn('src:new.txt',m.d['artifacts'])
            with self.assertRaises((Blocked,FileNotFoundError)):m.register_source_batch([('src:new.txt','data','new.txt'),('src:missing.txt','data','missing.txt')])
            self.assertEqual(m.path.read_bytes(),prev)
            with self.assertRaises(ValueError):m.register_source_batch([('src:a.txt','data','a.txt'),('src:a.txt','data','new.txt')])
            with self.assertRaises(ValueError):m.register_source_batch([('film','film','a.txt')])
    def test_actual_runner_import_edit_and_revert(self):
        import run
        with tempfile.TemporaryDirectory() as d:
            h=Path(d).resolve();p=h/'project.json';out=h/'out'
            (h/'helper_x.py').write_text("VALUE='one'\n")
            (h/'tool.py').write_text("import sys,pathlib,helper_x; pathlib.Path(sys.argv[1]).write_text(helper_x.VALUE)\n")
            spec=dict(name='source-batch-integration',source=dict(origin='synthetic'),stages=[dict(id='build',diagnostic=True,retries=0,run=['{py}',str(h/'tool.py'),'{stage}/value.txt'],makes=[dict(id='value',kind='data',path='value.txt')])])
            p.write_text(json.dumps(spec));last=0
            for n,value in enumerate(('one','one','two','one')):
                if n>=2:(h/'helper_x.py').write_text(f"VALUE={value!r}\n")
                rep,_=run.run(p,out,quiet=True);m=Manifest(out/'manifest.json',project=spec['name'])
                self.assertTrue(rep['release']['blocked']);self.assertEqual(rep['stages'][0]['state'],'CURRENT' if n==1 else 'RAN',rep)
                a=m.d['artifacts']['value'];self.assertIn('src:helper_x.py',{r['id'] for r in a['parents']});self.assertIn('src:tool.py',{r['id'] for r in a['parents']})
                self.assertEqual(m.file('value').read_text(),value)
                self.assertEqual(a['version'],last if n==1 else last+1);last=a['version']
    def test_same_exact_source_records_batch_and_sequential(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();a=root/'one';b=root/'two';a.mkdir();b.mkdir()
            ma=Manifest(a/'manifest.json',project='one');mb=Manifest(b/'manifest.json',project='two')
            rows=[]
            for n in range(329):
                f=f'module-{n}.py';raw=f'# isolated fixture {n}\nx={n}\n';(a/f).write_text(raw);(b/f).write_text(raw);rows.append(('src:'+f,'code',f))
            t=time.monotonic()
            for i,k,p in rows:ma.register(i,k,p)
            sequential=time.monotonic()-t;t=time.monotonic();mb.register_source_batch(rows);batch=time.monotonic()-t
            def identities(m):return {i:{k:v for k,v in a.items() if k!='registered'} for i,a in m.d['artifacts'].items()}
            self.assertEqual(identities(ma),identities(mb));self.assertEqual(len(mb.d['artifacts']),329)
            self.assertEqual(mb.d['rev'],1);self.assertEqual(ma.d['rev'],329)
            print(f'329 root files: sequential {sequential:.3f}s; atomic batch {batch:.3f}s (isolated data fixture only)')
if __name__=='__main__':unittest.main(verbosity=2)
