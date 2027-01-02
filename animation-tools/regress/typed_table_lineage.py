"""Read back the original setup's implementation tables, without running it.

Only temporary fixture data is written. The test never edits repository
tables, runs a stage, signs a response or registers an approval.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_native_segment as segment
from series import scene_asset_source as SAS
from studio import lineage as LN, reader_commit_reveal as CR, reader_work_orders as RO

F,I,PC = segment.F,segment.I,segment.PC
TABLES = ('grey3d/run_table.json','plan/actions.json','plan/camera.json',
          'plan/lexicon.json','world/anatomical_segment_model_v1.json')


class Tests(unittest.TestCase):
    def test_registered_implementation_snapshot(self):
        from studio import implementation_tables as IT
        home = F.Tests.home(self)
        m = LN.Manifest(home/'manifest.json',project='inert')
        roots = [('src:'+name,'data',str(ROOT/name)) for name in TABLES]
        m.register_source_batch(roots)
        rows = IT.snapshot(m)
        self.assertTrue(IT.matches(m,rows))
        known = ROOT/'plan/actions.json'
        self.assertTrue(IT.reads(ROOT/'plan/schema.py',known.name,known,IT.PINS))
        self.assertFalse(IT.reads(ROOT/'plan/unrecognized.py',known.name,known,IT.PINS))
        self.assertFalse(IT.reads(ROOT/'plan/schema.py',known.name,home/known.name,IT.PINS))
        self.assertFalse(IT.reads(ROOT/'plan/schema.py',known.name,known,{}))
        self.assertFalse(m.source_ok())
        self.assertEqual({q['id']:q['sha256'] for q in rows},dict(IT.PINS))
        self.assertFalse(IT.matches(m,rows[:-1]))
        self.assertFalse(IT.matches(m,rows[::-1]))
        for delta in (dict(version=True),dict(filesystem={}),dict(fp=rows[-1]['fp'])):
            self.assertFalse(IT.matches(m,[dict(rows[0],**delta),*rows[1:]]))
        i = roots[0][0]
        current = m.d['artifacts'].pop(i)
        with self.assertRaises(ValueError):
            IT.snapshot(m)
        for delta in (dict(draft=True),dict(path=roots[1][2]),dict(version=False),
                      dict(kind='code'),dict(sha256=rows[-1]['sha256'])):
            m.d['artifacts'][i] = dict(current,**delta)
            with self.subTest(delta=list(delta)),self.assertRaises(ValueError):
                IT.snapshot(m)

    def test_original_setup_table_pins_and_reader_boundary(self):
        old,home = F.Tests.home(self),F.Tests.home(self)
        _,packet,_ = I.L.fixture(self,old,F.B)
        spec = I.entry(home,F.B,packet['metric_documents'])
        report,args = F.Tests.prepare(self,home,spec)
        _,project,current = F.APP.prepared(*args)
        self.assertTrue(current['production_blocking'])
        target = home/'registered-output'
        doc,folder,out,expected,loose = LN.required(report['project']['path'],target)
        self.assertEqual((doc,folder,out),(project,home,target))
        stages = doc['stages']
        pins = {}
        for name in TABLES:
            path = ROOT/name
            sid = 'src:'+name
            stage, = [s for s in stages if str(path) in s.get('files',())]
            self.assertEqual((stage['kind'],stage['files']),('data',[str(path)]))
            if name=='world/anatomical_segment_model_v1.json':
                self.assertEqual(stage['id'],segment.T.MODEL)
            pins[sid] = PC.sha(path.read_bytes())
            self.assertEqual(stage['assets'][str(path)]['sha256'],pins[sid])
            self.assertEqual(expected[sid]['file'],path)

        # An owner renewing setup must not retroactively change any of the
        # reader commands or require these tables on their earlier receipts.
        for i in ('story-source',RO.KIND,CR.COMMIT_SET,*CR.BIND_KINDS,'story-reading'):
            with self.subTest(reader=i):
                self.assertFalse(expected[i].get('implementation'))
                self.assertTrue(set(pins).isdisjoint(expected[i]['inputs']|expected[i]['guards']))

        direct = {SAS.SOURCE:['src:source.txt','story-source','story-reading'],
                  SAS.WORK:[SAS.SOURCE]}
        self.assertFalse([issue for issue in loose if issue[0] in direct])
        for i,inputs in direct.items():
            with self.subTest(stage=i):
                row = expected[i]
                self.assertEqual(row['stage'],i)
                self.assertEqual(row['implementation'],pins)
                self.assertEqual(row['st']['run'],['{py}',SAS.WORKER,i])
                self.assertEqual(row['st']['inputs'],inputs)
                self.assertEqual(row['inputs'],set(inputs))
                self.assertFalse(row['st'].get('guard_inputs'))
                self.assertIn('src:'+SAS.WORKER,row['guards'])
                self.assertTrue(all(expected[g]['kind']=='code' for g in row['guards']))

        # Leave the real files untouched. A valid SHA from another shipped
        # table must not repair an absent or mismatched dependency.
        for fault,name in (('missing','plan/actions.json'),('changed','grey3d/run_table.json')):
            changed = deepcopy(doc)
            path = str(ROOT/name)
            stage, = [s for s in changed['stages'] if path in s.get('files',())]
            if fault=='missing':
                changed['stages'].remove(stage)
            else:
                stage['assets'][path]['sha256'] = pins['src:plan/camera.json']
            bad = F.ref(home,fault+'-table.json',changed)
            with self.subTest(fault=fault),self.assertRaises((ValueError,LN.RUN.Invalid)):
                LN.required(bad['path'],target)
        self.assertFalse(target.exists())
        self.assertEqual(F.load(report['project']),doc)


if __name__=='__main__':
    unittest.main()
