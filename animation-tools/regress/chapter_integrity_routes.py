"""Ordinary exact draft source-integrity preparation, no provider or media."""
import json,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import chapter_source_integrity as FX
from series import source_integrity as SI
from studio import project_factory as PF,run as RUN,reader_work_orders as RO,source_normalization as SN
from motion import worker as W
from manifest import Manifest
import manifest as MF,gateset as GS
class Tests(unittest.TestCase):
    def test_actual_integrity_only_reader_preparation(self):
        Fixture=FX.Tests;Fixture.setUpClass();self.addCleanup(Fixture.tearDownClass);f=Fixture();f.setUp();self.addCleanup(f.doCleanups);f.setup_case(draft_art=True,no_narration=True);rows=f.rows
        refs=[dict(path=r['path'],sha256=r['sha256']) for i,r in rows.items() if i not in ('package','spec')]
        spec=dict(format=PF.FORMAT,name='chapter-integrity',source=dict(format='chapter-package',ref=f.package),chapter_source=dict(spec=dict(path=rows['spec']['path'],sha256=rows['spec']['sha256']),original_refs=refs),source_integrity_only=True,reader_roster=dict(path=str(f.d/'actual-roster.json'),sha256=''),fps=[24]);p=Path(spec['reader_roster']['path']);p.write_bytes(W.canon(dict(format=RO.ROSTER,readers=[dict(principal='reader-a',kind='person'),dict(principal='reader-b',kind='person')])));spec['reader_roster']['sha256']=W.sha(p.read_bytes());raw=PF.canon(spec);P=PF.create(raw,W.sha(raw),f.d)['project'];self.assertFalse(any(o['kind'] in ('plan-2','chapter-source-record','series-research','motion','film') for s in P['stages'] for o in s.get('makes',[])));self.assertTrue(all(s.get('diagnostic') is True for s in P['stages'] if s.get('run')));bad=dict(spec,derive_plan=True);self.assertRaises(ValueError,PF.create,PF.canon(bad),W.sha(PF.canon(bad)),f.d)
        p=f.d/'integrity-project.json';p.write_bytes(W.canon(P));out=f.d/'integrity-out'
        with patch.object(MF.SG,'TRUST',Path(f.trust)):
            rep,_=RUN.run(p,out,quiet=True);m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);self.assertNotIn(RO.KIND,m.d['artifacts']);m.source(P['source']['origin'],True,by=f.people['owner']);rep,_=RUN.run(p,out,quiet=True)
        m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);states={x['stage']:x for x in rep['stages']};self.assertTrue(rep['release']['blocked'])
        for kind,fn in [(SI.KIND,SI.gate),(SN.SOURCE,SN.source_gate),(RO.KIND,RO.gate)]:
            a=m.d['artifacts'].get(kind);self.assertIsNotNone(a,(kind,{k:v.get('state') for k,v in states.items()}));self.assertTrue(a['draft']);self.assertEqual(fn(GS.Ctx(ROOT,P,m.file(kind),m=m,id=kind))[0]['verdict'],'PASS');q=out/(kind+'-fake-production.json');q.write_bytes(m.file(kind).read_bytes());m.register(kind+'-non-draft',kind,q.name,parents=[x['id'] for x in a['parents']],guard_parents=[x['id'] for x in a.get('guard_parents',[])],draft=False);self.assertEqual(fn(GS.Ctx(ROOT,P,q,m=m,id=kind+'-non-draft'))[0]['verdict'],'FAIL')
        d=json.loads(m.file(RO.KIND).read_bytes());self.assertEqual(d['chapter_source']['kind'],SI.KIND);self.assertFalse(d['provider_authorized']);self.assertEqual(RO.payload(d,d['jobs'][0]['id']),RO.payload(d,d['jobs'][1]['id']));self.assertFalse(d['reading_completed'])
if __name__=='__main__':unittest.main(verbosity=2)
