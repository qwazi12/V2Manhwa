"""Real ordinary diagnostic chapter source/series research/coverage routes."""
import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import f5_scene_assembly_routes as F
from series import chapter_coverage_record as C
from manifest import Manifest
import gateset as GS
class Tests(unittest.TestCase):
    def test_actual_ordinary_coverage(self):
        # Distinct fixtures and location counts. Existing signed source fixture
        # constructs independent raw readings and uses real runner, not mocked
        # gate verdicts. Test trust scope stays outside project.
        f=F.Tests('test_actual_factory_two_chapters');f.setUp();self.addCleanup(f.doCleanups)
        for args in [('juniper','Rina','walks',['shop','shop'],['cup','crate']),('rowan','Niko','runs',['orchard','station','orchard'],['basket','lamp','bench'])]:
            h,r=f.entry(*args);out,rep=f.run_entry(h,r);states={x['stage']:x for x in rep['stages']};self.assertTrue(rep['release']['blocked'])
            for k in ('chapter-source','series-research','source-normalization','reading-normalization',C.KIND):self.assertIn(states[k]['state'],('RAN','CURRENT'),states[k])
            m=Manifest(out/'manifest.json',project=args[0],trust=f.trust);write=m.file(C.KIND);d=json.loads(write.read_bytes());self.assertTrue(m.d['artifacts'][C.KIND]['draft']);self.assertEqual(d['coverage']['counts']['covered'],len(args[3]));self.assertEqual(d['coverage']['counts']['MISSING'],0);self.assertTrue(d['production_blocking'])
            rows=C.gate(GS.Ctx(ROOT,{},write,m=m,id=C.KIND));self.assertEqual([x['verdict'] for x in rows],['PASS','PASS','NEEDS REVIEW'],rows)
            self.assertEqual(d['assembly_sha256'] is not None,len(set(args[3]))>1)
    def test_spoken_preretime_coverage_graph(self):
        from unittest.mock import patch
        f=F.Tests('test_actual_factory_two_chapters');f.setUp();self.addCleanup(f.doCleanups)
        original=F.E.entry
        def retime(raw,digest,home,**kwargs):
            a=json.loads(raw);a['factory']['retime_narration']=True;raw=F.RB.canon(a);return original(raw,F.RB.sha(raw),home,**kwargs)
        with patch.object(F.E,'entry',side_effect=retime):
            h,r=f.entry('maple','Kara','walks',['hall','hall'],['book','chair'])
        p,_,_=F.RUN.load(r['project']['path'],h/'retime-run')
        stages={s['id']:s for s in p['stages']}
        self.assertIn('original-plan',stages);self.assertNotIn('plan',stages)
        cov=stages[C.KIND];self.assertIn('original-plan',cov['inputs']);self.assertNotIn('plan',cov['inputs']);self.assertTrue(cov['diagnostic'])
    def test_planted_coverage_faults(self):
        # A second immutable source graph is shared among all actual attacks.
        f=F.Tests('test_bad_or_guard_only_scene_source');f.setUp();self.addCleanup(f.doCleanups)
        h,r=f.entry('hazel','Tari','walks',['room','garden'],['box','pail']);out,rep=f.run_entry(h,r)
        m=Manifest(out/'manifest.json',project='hazel',trust=f.trust);p=m.file(C.KIND);d=json.loads(p.read_bytes());A=m.d['artifacts'][C.KIND];par=[x['id'] for x in A['parents']]
        for label in ('omitted','foreign','double','forged-owner'):
            v=copy.deepcopy(d)
            if label=='omitted':v['downstream']['reader_units'].pop()
            elif label=='foreign':v['downstream']['reader_units'][0]['panel']='page999_panel_999'
            elif label=='double':v['downstream']['reader_units'].append(v['downstream']['reader_units'][0])
            else:v['downstream']['omitted'].append(dict(kind='unit',id=v['downstream']['reader_units'][0]['id'],by='owner',reason='source claimer said omit'))
            path=out/(label+'.json');path.write_bytes(C.canon(v));m.register(label,C.KIND,path.name,parents=par,draft=True);self.assertEqual(C.gate(GS.Ctx(ROOT,{},path,m=m,id=label))[0]['verdict'],'FAIL')
        path=out/'guard-only.json';path.write_bytes(p.read_bytes());m.register('guard-only',C.KIND,path.name,parents=[i for i in par if i!='series-research'],guard_parents=['series-research'],draft=True);self.assertEqual(C.gate(GS.Ctx(ROOT,{},path,m=m,id='guard-only'))[0]['verdict'],'FAIL')
        (Path(f.trust)/'revoked').write_text(Path(str(f.people['owner'].key)+'.pub').read_text());self.assertEqual(C.gate(GS.Ctx(ROOT,{},p,m=m,id=C.KIND))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
