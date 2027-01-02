"""Public one-story command on disposable unsigned text and JSON only."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import character_setup as F, design_work_inputs as D
from regress import provider_tool_inputs as P, stage_one_coverage as S
from studio import studio_app as APP, typed_story_advance as T


def fixture(test):
    maker = P.Tests()
    test.addCleanup(maker.doCleanups)
    home,spec = maker.fixture(F.B,sorted(P.V.ROLES))
    S.add_action(home,spec)
    spec['factory']['fps'] = [24,48,60]
    spec,_ = D.entry(home,given=spec)
    return home,spec


class Tests(unittest.TestCase):
    def command(self,entry,*args):
        out,err = io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
             patch.object(APP.RUN,'run',side_effect=AssertionError('no worker on unsigned setup')), \
             patch.object(T.AE,'advance',side_effect=AssertionError('no private execution')):
            code = APP.main(['advance-story','--entry-spec',entry['path'],
                             '--entry-sha256',entry['sha256'],*args])
        self.assertEqual(code,3,err.getvalue())
        report = json.loads(out.getvalue())
        self.assertEqual((report['format'],report['status']),(T.FORMAT,'HELD'))
        for key in ('production_ready','executed_next_graph','provider_authorized',
                    'production_release','release_authorized'):
            self.assertIs(report[key],False)
        return report

    def test_ordinary_setup_and_pinned_resume(self):
        home,spec = fixture(self)
        entry = F.ref(home,'original-entry.json',spec)
        row = self.command(entry)
        self.assertIn('owner-signed',row['reason'],row)
        self.assertEqual(row['setup_layout_missing'],['typed_layout_inputs','src-segment-model'])
        self.assertIn('CURRENT_SETTLED_DESIGN_REQUIRED',[h['code'] for h in row['holds']])
        self.assertIn('DESIGN_EXECUTOR_NOT_ENROLLED',[h['code'] for h in row['holds']])
        p,r = row['project'],row['report']
        original = Path(p['path']).read_bytes()
        self.assertEqual(T.PC.sha(original),p['sha256'])
        doc = T.PC.strict(original)
        self.assertTrue(T.TR.applies(doc))
        self.assertTrue(APP.verify_data_graph(doc))
        self.assertEqual(T.PC.rates_of(doc),[24,48,60])
        self.assertTrue(p['requires_fresh_exact_scope'])
        out = home/'registered-output'
        out.mkdir()
        args = ['--report-sha256',r['sha256'],'--project',p['path'],
                '--project-sha256',p['sha256'],'--out',str(out)]
        again = self.command(entry,*args)
        self.assertEqual(again['project'],p)
        self.assertEqual(again['report'],r)
        self.assertIn('owner-signed',again['reason'])
        self.assertEqual(list(out.iterdir()),[])
        self.assertEqual(Path(p['path']).read_bytes(),original)
        bad = F.ref(home,'untrusted-review.json',dict(proof=None,reply=None))
        review = ['--review-request',bad['path'],'--review-request-sha256',bad['sha256']]
        self.assertIn('Independent review',self.command(entry,*args,*review)['reason'])
        self.assertIn('Independent review',self.command(entry,*args,*review[:2])['reason'])
        auth = ['--authorization',bad['path'],'--authorization-sha256',bad['sha256']]
        with self.assertRaisesRegex(ValueError,'review fields'):
            T._review(bad['path'],bad['sha256'],home)
        with self.assertRaisesRegex(ValueError,'pin mismatch'):
            T._review(bad['path'],'0'*64,home)
        with patch.object(T,'_review',side_effect=AssertionError('review opened without a pending stage')):
            for pin in (bad['sha256'],'0'*64):
                self.assertIn('pending visual or playback',self.command(entry,*args,*auth,*review[:3],pin)['reason'])
        self.assertIn('Resume',self.command(entry)['reason'])
        self.assertNotIn('project',self.command(entry,'--report-sha256','0'*64))

        # Even newly pinned metadata cannot replace the original source grant.
        changed = dict(doc,source=dict(doc['source'],authorised=True))
        forged = F.ref(home,'different.json',APP.FACTORY.canon(changed))
        refusal = self.command(entry,*args[:2],'--project',forged['path'],
                               '--project-sha256',forged['sha256'],'--out',str(out))
        self.assertNotIn('project',refusal)
        self.assertIn('rights',refusal['reason'])
        self.assertNotIn('project',self.command(entry,*args[:5],'1'*64,*args[6:]))
        Path(spec['source']['ref']['path']).write_text('A different original.',encoding='utf-8')
        self.assertNotIn('project',self.command(entry,*args))
        self.assertEqual(list(out.iterdir()),[])
        self.assertEqual(Path(p['path']).read_bytes(),original)

    def test_prepare_before_receiving_readings(self):
        home,spec = fixture(self)
        for k in ('reader_pair','reading_review','reader_attestations','reader_protocol'):
            del spec[k]
        entry = F.ref(home,'reader-start.json',spec)
        row = self.command(entry)
        self.assertIn('reader work orders',row['reason'],row)
        ref = row['project']
        path = Path(ref['path'])
        raw = path.read_bytes()
        self.assertEqual(T.PC.sha(raw),ref['sha256'])
        project = T.PC.strict(raw)
        self.assertTrue(APP.verify_data_graph(project))
        self.assertFalse(T.TR.applies(project))
        self.assertEqual(len([s for s in project['stages'] if 'run' in s]),2)
        self.assertFalse(any(s.get('diagnostic') for s in project['stages']))
        out = home/'reader-out'
        out.mkdir()
        args = ['--report-sha256',row['report']['sha256'],'--project',str(path),
                '--project-sha256',ref['sha256'],'--out',str(out)]
        self.assertEqual(self.command(entry,*args)['project'],ref)
        self.assertFalse(list(out.iterdir()))
        self.assertNotIn('source_inventory',self.command(entry,*args[:5],'f'*64,*args[6:],'--prepare-source'))
        self.assertFalse(list(out.iterdir()))
        manifest = out/'manifest.json'
        first = self.command(entry,*args,'--prepare-source')
        self.assertIn('source_inventory',first,first)
        inventory = first['source_inventory']
        self.assertTrue(inventory['source_authorization_required'])
        self.assertEqual(inventory['reader_hold']['code'],'READER_WORK_ORDERS_REQUIRED')
        self.assertFalse(inventory['source_on_record'] or inventory['execution_authorized'])
        before = manifest.read_bytes(),manifest.stat().st_ino
        self.assertEqual(self.command(entry,*args,'--prepare-source')['source_inventory'],inventory)
        held = self.command(entry,*args)
        self.assertIn('owner',held['reason'])
        self.assertNotIn('reader_step',held)
        Path(spec['reader_roster']['path']).write_text('{}')
        self.assertNotIn('source_inventory',self.command(entry,*args,'--prepare-source'))
        self.assertEqual(before,(manifest.read_bytes(),manifest.stat().st_ino))
        self.assertEqual(path.read_bytes(),raw)

    def test_missing_reader_evidence(self):
        home = F.Tests.home(self)
        spec,_ = F.fixture(home,F.B)
        for name in ('reader_pair','reading_review','reader_attestations'):
            del spec[name]
        entry = F.ref(home,'unresolved-entry.json',spec)
        row = self.command(entry)
        self.assertNotIn('project',row)
        self.assertTrue(row['questions'])
        self.assertIn('reader-accountability',[item['stage'] for item in row['holds']])
        self.assertNotIn('project',self.command(entry,'--project',entry['path']))


if __name__ == '__main__':
    unittest.main()
