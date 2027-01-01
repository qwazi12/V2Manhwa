"""Opt-in canonical single or multiscene chapter graph; inert source only."""
import json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import f5_scene_assembly_routes as F
from plan import chapter_scene_record as SR,chapter_native_record as NR
from series import chapter_coverage_record as COV
from manifest import Manifest
import gateset as GS

class Tests(unittest.TestCase):
    def test_exact_two_source_opt_in_graphs(self):
        for args in [('maple','Mira','waits',['gallery'],['clock']),('birch','Niko','walks',['room','garden'],['cup','pail'])]:
            f=F.Tests('test_actual_factory_two_chapters');f.setUp();self.addCleanup(f.doCleanups)
            h,r=f.entry(*args,chapter_pipeline=True);p=json.loads(Path(r['project']['path']).read_bytes());st={s['id']:s for s in p['stages']}
            self.assertNotIn('plan',st);self.assertNotIn('scene-plan',st);self.assertNotIn('native-scene-source',st)
            self.assertEqual(len(st[SR.SOURCE]['inputs']),4)
            self.assertEqual(set(st[NR.SCHEDULE]['inputs']),{st[SR.SOURCE]['inputs'][0],SR.SOURCE,COV.KIND,'chapter-source-record','story-source','story-reading','series-research'})
            self.assertEqual(sum(any(o['kind']==NR.LOCAL for o in x.get('makes',[])) for x in p['stages']),len(args[-2]))
            self.assertTrue(st[NR.SCHEDULE]['diagnostic'])
    def test_ordinary_registered_single_source_opt_in(self):
        f=F.Tests('test_actual_factory_two_chapters');f.setUp();self.addCleanup(f.doCleanups)
        h,r=f.entry('maple','Mira','waits',['gallery'],['clock'],chapter_pipeline=True)
        out,rep=f.run_entry(h,r);m=Manifest(out/'manifest.json',project='maple',trust=f.trust)
        states={x['stage']:x for x in rep['stages']}
        for i in (SR.SOURCE,SR.KIND,COV.KIND,NR.SCHEDULE,NR.out_id(NR.LOCAL,'scene-001')):
            self.assertIn(states[i]['state'],('RAN','CURRENT'),states[i]);self.assertTrue(m.d['artifacts'][i]['draft'])
        self.assertEqual([x['verdict'] for x in NR.gate(GS.Ctx(ROOT,{},m.file(NR.SCHEDULE),m=m,id=NR.SCHEDULE))],['PASS','NEEDS REVIEW'])
        direct=NR.direct(m,NR.SCHEDULE)
        with self.assertRaises(NR.Refused):NR.source_selected(m,ROOT,{},[i for i in direct if i!=COV.KIND])
        self.assertTrue(rep['release']['blocked'])
if __name__=='__main__':unittest.main(verbosity=2)
