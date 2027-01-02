"""One-scene metadata replay only. Reader stamps are deliberately invalid.

Exercise the public intake and its refusal boundary. The intermediate reader
graphs below are declarations, never registered, signed or executed.
"""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from assets import design_jobs as DJ
from regress import character_setup as F, reader_stage_requests as R, typed_story_advance as S
from studio import design_work_inputs as D, studio_app as APP, typed_story_advance as T
from studio import typed_reader_accountability as A, typed_reader_commitments as C
from studio import typed_reader_reveals as V

class Tests(unittest.TestCase):
    def test_original_intake_and_reviewed_declarations(self):
        home, spec = S.fixture(self)
        original = {k:v for k,v in spec.items() if k not in
                    ('reader_pair','reading_review','reader_attestations','reader_protocol')}
        entry = F.ref(home, 'original-entry.json', original)
        first = S.Tests.command(self, entry)
        self.assertIn('reader work orders', first['reason'], first)
        ref = first['project']
        initial = F.load(ref)
        self.assertEqual(len(initial['stages']), 4)
        report = first['report']
        request = F.load(report)['outputs']['reader-request.json']
        kept = [entry, report, request, ref, original['source']['ref'], original['reader_roster'],
                original['factory']['typed_scene_design_profile'], spec['reader_pair']['register']]

        docs = spec['reader_protocol']
        pair,_ = C._declarations(initial, home, docs['commitments'])
        responses = [V._Pin(**spec['reader_pair'][k]) for k in ('first','second')]
        disclosed,_ = V._declarations(pair, home, [V._Pin(**r) for r in docs['reveals']], responses)
        reviewed,_ = A._declarations(disclosed, home, spec['reading_review'])
        # Match the caller's actual fixture register, retaining the inert stamps.
        att = F.load(spec['reader_attestations'])
        for pin in (att['register'], att['protocol']['register']):
            pin['sha256'] = spec['reader_pair']['register']['sha256']
        bundle = F.ref(home, 'attest.json', att)
        ready,_ = A._declarations(reviewed, home, bundle)
        for graph,n in ((pair,6),(disclosed,12),(reviewed,13),(ready,15)):
            self.assertEqual(len(graph['stages']), n)
            ref = T.CA.store_next(ref['path'], graph, ref['sha256'])
            kept.append(ref)
        prefix = {k:ref[k] for k in ('path','sha256')}
        full = dict(spec, reader_prefix=prefix, reader_attestations=bundle)
        second = F.ref(home, 'reviewed.json', full)
        bad = S.Tests.command(self, second)
        self.assertIn('pinned original entry', bad['reason'], bad)
        self.assertNotIn('project', bad)
        self.assertFalse((home/(spec['name']+'-reviewed-entry-report.json')).exists())

        args = second['path'], second['sha256']
        with patch.object(APP.RUN, 'run', side_effect=AssertionError('no worker dispatch')), \
             patch.object(T.AE, 'advance', side_effect=AssertionError('no private execution')):
            _,saved,row,base = T._entry(*args, None, reviewed=True)
            result = T._setup(home, row, base)
            project,path,_,scope,local = result
            _,_,again,replayed = T._entry(*args, saved['sha256'], reviewed=True)
            self.assertEqual(T._setup(home, again, replayed, resume=True), result)

        self.assertIsNone(local)
        self.assertIs(row['production_blocking'], True)
        outputs = row['outputs']
        orders = F.load(outputs['department-orders.json'])
        self.assertEqual(len(orders['scenes']), 1)
        self.assertIs(orders['production_blocking'], True)
        for key in ('provider_authorized','execution_authorized','production_release'):
            self.assertIs(orders[key], False)
        for k in ('department_stage_setup','character_setup'):
            self.assertIs(row[k]['provider_authorized'], False)
        profile = F.load(original['factory']['typed_scene_design_profile'])
        intent = outputs[D.INTENT+'.json']
        self.assertEqual(DJ.intent(Path(intent['path']).read_bytes())['departments'],
                         profile['departments'])
        self.assertEqual(scope['source_sha256'], original['source']['ref']['sha256'])
        self.assertEqual(scope['rates'], [24,48,60])
        self.assertEqual(scope['render_mode'], 'ordinary-prop')
        # The shared work order and the per-scene candidate dispatch are distinct.
        sid = 'char-'+T.PC.digest([D.WORK,None])[:32]
        self.assertEqual(scope['bindings'][D.WORK], [sid])
        work = R.stage(project,sid)
        self.assertEqual(T.RUN.coordinator_mode(work),'design-jobs')
        self.assertIn(R.CR.REGISTER_KIND,work['inputs'])
        self.assertNotIn('src-reader-register',work['needs'])
        self.assertEqual([s['id'] for s in project['stages'] if 'run' in s and
                          T.RUN.coordinator_mode(s)=='design-art-jobs'],['scene-design-art-jobs'])
        self.assertEqual(project['reader_prefix'], prefix)
        self.assertEqual(project['stages'][:15], ready['stages'])
        self.assertEqual(project['stages'][:len(base['stages'])], base['stages'])
        self.assertTrue(T.TR.applies(project))
        self.assertTrue(APP.verify_data_graph(project))
        self.assertEqual(R.RS.prepared_bindings(project, home)['reading-comparison'], [R.RS.READ])
        read = R.stage(project, R.RS.READ)
        self.assertEqual(read['inputs'][-3:], list(R.CR.BIND_KINDS))
        self.assertNotIn('src-reader-register', read['needs'])
        self.assertIs(path['requires_fresh_exact_scope'], True)
        self.assertEqual(F.load(path), project)
        bad = S.Tests.command(self, second, '--report-sha256', saved['sha256'])
        self.assertIn('pinned original entry', bad['reason'], bad)
        self.assertNotIn('project', bad)
        for pin in [*kept, second, saved, path]:
            self.assertEqual(T.PC.sha(Path(pin['path']).read_bytes()), pin['sha256'])
        self.assertFalse(list(home.rglob('manifest.json')))


if __name__ == '__main__':
    unittest.main()
