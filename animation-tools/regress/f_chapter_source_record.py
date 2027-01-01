"""Real signed catalog + registered source replay, data/header-only fixtures."""
import json,unittest
from pathlib import Path
from types import SimpleNamespace
import f_chapter_project_entry as F
from f_chapter_project_entry import j,sha,RB,E,C,T
from series import chapter_source_record as CSR
from studio.manifest import Manifest
from studio import signer as SG

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):F.Tests.setUpClass.__func__(cls)
    @classmethod
    def tearDownClass(cls):F.Tests.tearDownClass.__func__(cls)
    def setUp(self):F.Tests.setUp(self)
    make_manifest=F.Tests.make_manifest
    chapter=F.Tests.chapter
    def build(self):
        x=self.chapter();source=x['source']
        package,status,refs=CSR.collect(source,self.d,trust=self.trust,checked_at=T)
        self.assertEqual(status['status'],'AUTHORIZED_LOCAL_SOURCE')
        s=j(self.d/'source-replay.json',CSR.spec(source));p=j(self.d/'package.json',package)
        m=Manifest(self.d/'manifest.json',project='source-proof',trust=self.trust)
        for i,r in [('spec',s),('package',p)]+[(f'raw-{n}',r) for n,r in enumerate(refs)]:
            m.register(i,'data',str(Path(r['path']).relative_to(self.d)))
        def row(i):
            a=m.d['artifacts'][i]
            return dict(version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],path=str(m.file(i)),kind=a['kind'],draft=a['draft'],draws=a.get('draws'),parents=a['parents'])
        rows={i:row(i) for i in m.d['artifacts']}
        d=CSR.derive(rows,'spec','package',trust=self.trust,checked_at=T)
        p=j(self.d/'replay-record.json',d)
        m.register('record',CSR.KIND,'replay-record.json',parents=list(rows))
        self.m=m;self.rows=rows;self.dout=d;self.source=source
        self.ctx=SimpleNamespace(m=m,id='record',file=self.d/'replay-record.json')
        return d
    def test_registered_gate_and_live_replay(self):
        d=self.build();self.assertEqual(d['status'],'SOURCE_REPLAY_MATCH',d)
        self.assertEqual(CSR.gate(self.ctx)[0]['verdict'],'PASS')
        self.assertEqual(CSR.derive(self.rows,'spec','package',trust=self.trust,checked_at='2026-12-31T00:01:00Z'),d)
        self.assertFalse(any('cedar-2' in x['path'] for x in self.rows.values()))
    def test_raw_changed_refused(self):
        self.build();p=Path(self.source['catalog']['path']);p.write_bytes(p.read_bytes()+b' ')
        self.assertEqual(CSR.gate(self.ctx)[0]['verdict'],'FAIL')
    def test_missing_or_extra_refused(self):
        self.build();rows=dict(self.rows);i=next(i for i,r in rows.items() if r['path']==self.source['locator_map']['path']);rows.pop(i)
        with self.assertRaises(ValueError):CSR.derive(rows,'spec','package',trust=self.trust,checked_at=T)
        extra=j(self.d/'extra.json',{'not':'used'})
        rows=dict(self.rows);rows['extra']=dict(self.rows['spec'],path=extra['path'],sha256=extra['sha256'])
        with self.assertRaises(ValueError):CSR.derive(rows,'spec','package',trust=self.trust,checked_at=T)
    def test_permission_revoked_refused(self):
        self.build()
        # Independent current signature trust loss; exact source bytes remain.
        # Existing signer trust fixture revocation list invalidates old grant.
        p=Path(self.trust)/'revoked';self.addCleanup(p.write_text,'');p.write_text(Path(str(self.people['owner'].key)+'.pub').read_text())
        self.assertEqual(CSR.gate(self.ctx)[0]['verdict'],'FAIL')
    def test_package_swap_refused(self):
        self.build();raw=json.loads(Path(self.rows['package']['path']).read_bytes());raw['status']='FAKE'
        p=j(Path(self.rows['package']['path']),raw);rows=dict(self.rows);rows['package']=dict(rows['package'],sha256=p['sha256'])
        with self.assertRaises(ValueError):CSR.derive(rows,'spec','package',trust=self.trust,checked_at=T)

if __name__=='__main__':unittest.main()
