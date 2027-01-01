"""Exercise chapter-folder through studio_app with synthetic text and JSON.

No crop file, signed approval, reader job, keys or private source is used.
"""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from series import catalog as CAT, reader_bridge as RB, registry as REG, intake
from series.core import sha_obj, short
from studio import studio_app as APP, chapter_project_entry as ENTRY


AT = '2026-01-01T00:00:00Z'


def put(home, name, value):
    data = value.encode('utf-8') if isinstance(value, str) else RB.canon(value)
    path = home / name
    path.write_text(data.decode('utf-8'), encoding='utf-8', newline='')
    return ENTRY.stable_ref(path, data)


def basic(home, panels=2):
    rows = [dict(panel_id=f'page001_panel_{i:03d}', width=12, height=9, role='art',
                 visual_description=f'Disposable description {i}.') for i in range(1, panels+1)]
    script = [dict(scene_id=i, panel_ids=[r['panel_id']], text=f'Disposable script {i}.')
              for i, r in enumerate(rows)]
    put(home, 'descriptions.json', rows)
    put(home, 'script.json', script)
    return rows, script


def metadata(home):
    """A catalog/manifest claim about a deliberately absent panel file."""
    rows, script = basic(home, 1)
    desc = rows[0]
    pid = desc['panel_id']
    artifacts = {name:put(home, name, body) for name,body in [('descriptions.json',rows),('script.json',script)]}
    claim = dict(path=str(home/'absent'), sha256='a'*64, status='present')
    analysis = put(home, 'record.json', dict(panel=short(pid), size_px=[12,9], summary='Draft.'))
    panel = dict(id=pid, short=short(pid), order=0, page=1, n=1, width=12, height=9, role='art',
                 record=dict(sha256=sha_obj(desc)), crop=claim, analysis=dict(analysis, agrees=True))
    m = dict(format=intake.FORMAT, series_id='synthetic', chapter=1, layout='recap-project',
             panels=[panel], pages=[], artifacts=artifacts,
             counts=dict(panels=1, pages=0, analysis_records=1, crops_on_disk=1, script_scenes=1, recap_segments=0))
    m['manifest_sha256'] = sha_obj(m)
    put(home, 'manifest.json', m)
    registry = REG.Registry(home/'private', m['series_id'])
    registry.register_chapter(m)
    registry.save()
    put(home, 'registry.json', registry.d)
    scope = dict(format='chapter-reading-scope-1', version=1, chapter=1, series_id=m['series_id'],
                 edition=None, variant=None, ordered_panels=[pid], manifest_sha256=m['manifest_sha256'],
                 registry_sha256=registry.d['registry_sha256'], registry_as_of_chapter=1,
                 prior_manifests=[], cast_bindings=[])
    put(home, 'scope.json', scope)
    doc = put(home, 'permission.txt', 'Synthetic declaration only.')
    c = CAT.new(m['series_id'])
    CAT.permit(c, 'grant', 'owner', AT, doc['sha256'])
    CAT.chapter(c, 1, m['manifest_sha256'])
    crop, line = 'loc:'+'1'*32, 'loc:'+'2'*32
    CAT.add_item(c, 1, 'panel', 'fixture', AT, crop, 'grant', page=1, number=1,
                 sha256=claim['sha256'], ledger=RB.panel_ledger(m)[pid])
    CAT.add_item(c, 1, 'script', 'fixture', AT, line, 'grant', id='script.json',
                 sha256=artifacts['script.json']['sha256'])
    put(home, 'catalog.json', c)
    put(home, 'locators.json', {crop:claim['path'], line:artifacts['script.json']['path']})
    return c


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()

    def invoke(self, expected=3, argv=None):
        args = argv or ['chapter-folder', '--folder', str(self.home), '--name', 'test', '--at', AT]
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = APP.main(args)
        self.assertEqual(code, expected, out.getvalue()+err.getvalue())
        return json.loads(out.getvalue() or err.getvalue())

    def test_raw_folders_account_for_each_panel_and_question_missing_evidence(self):
        for count in (1,3):
            rows, script = basic(self.home, count)
            result = self.invoke()
            self.assertEqual(result['status'], 'BLOCKED')
            self.assertFalse(result['can_execute'])
            self.assertIsNone(result['entry_spec'])
            work = result['work_orders']
            self.assertEqual(work['readers'], ['first','second'])
            self.assertIn('chapter-scene-source-plan', work['planning'])
            self.assertIn('chapter-scene-design-work-orders', work['planning'])
            self.assertEqual(work['panels'], [dict(panel=r['panel_id'], order=i, description_sha256=sha_obj(r),
                script_rows=[dict(index=i, sha256=sha_obj(script[i]))]) for i,r in enumerate(rows)])
            codes = {q['code'] for q in result['questions']}
            self.assertTrue({'MISSING_SOURCE_RECORD','SIGNED_PERMISSION','READER_PAIR','READER_ROSTER',
                             'READING_REVIEW','READER_ATTESTATIONS'} <= codes)
            self.assertNotIn('Disposable', json.dumps(result))
            self.assertFalse((self.home/'test-entry.json').exists())

    def test_no_drop_reorder_or_duplicate_and_no_symlink(self):
        rows, script = basic(self.home)
        for bad in (rows[::-1], [rows[0], rows[0]]):
            put(self.home, 'descriptions.json', bad)
            self.assertIn('reordered', self.invoke(2)['reason'])
        put(self.home, 'descriptions.json', rows)
        put(self.home, 'script.json', script[::-1])
        self.assertIn('rewinds', self.invoke(2)['reason'])
        put(self.home, 'script.json', script[:1])
        unresolved = self.invoke()['questions']
        self.assertIn(rows[1]['panel_id'], [q['panel'] for q in unresolved if q['code']=='NO_SCRIPT_LINK'])
        (self.home/'registry.json').symlink_to(self.home/'descriptions.json')
        self.assertIn('symlinks', self.invoke(2)['reason'])

    def test_missing_signed_permission_and_revocation_block_proposal(self):
        c = metadata(self.home)
        report = self.invoke()
        self.assertIn('SIGNED_PERMISSION', [q['code'] for q in report['questions']])
        self.assertIsNone(report['entry_spec'])
        put(self.home, 'sig.json', dict(unsigned=True))
        CAT.revoke(c, 'grant', 'owner', AT, 'Synthetic revocation')
        put(self.home, 'catalog.json', c)
        report = self.invoke()
        self.assertEqual(report['status'], 'BLOCKED')
        self.assertIn('SOURCE_PERMISSION', [q['code'] for q in report['questions']])
        self.assertFalse((self.home/'test-entry.json').exists())

    def test_metadata_pins_only_and_existing_prepare_refuses_changed_registry(self):
        metadata(self.home)
        sig = put(self.home, 'sig.json', dict(unsigned=True))
        result = self.invoke()
        self.assertEqual(result['status'], 'ENTRY_PIN_REVIEW_REQUIRED')
        self.assertFalse(result['source_verified'] or result['can_execute'] or result['provider_authorized'])
        path = self.home/'test-entry.json'
        raw = path.read_bytes()
        self.assertEqual(result['entry_spec'], ENTRY.stable_ref(path,raw))
        spec = json.loads(raw)
        self.assertEqual(spec['source']['permission_records']['grant']['signature'], sig)
        self.assertNotIn('reader_pair', spec)
        self.assertNotIn('chapter_scene_source_authority', spec['factory'])
        self.assertIn('already exists', self.invoke(2)['reason'])
        self.assertEqual(path.read_bytes(), raw)
        # The stale pin fails before trust, permission or panel checks.
        put(self.home, 'registry.json', {})
        held = self.invoke(2, result['prepare_args'])
        self.assertIn('registry', held['reason'])
        self.assertFalse((self.home/'test-project.json').exists())

    def test_matching_sealed_inputs_only_request_the_native_route(self):
        metadata(self.home)
        for filename in ('sig.json','first.json','second.json','register.json','review.json','attest.json'):
            put(self.home, filename, dict(record=filename, unsigned=True))
        result = self.invoke()
        spec = json.loads(Path(result['entry_spec']['path']).read_text(encoding='utf-8'))
        self.assertEqual(set(spec['reader_pair']), {'first','second','register'})
        self.assertTrue(spec['factory']['chapter_scene_pipeline'])
        self.assertTrue(spec['factory']['chapter_scene_source_authority'])
        self.assertFalse(result['can_execute'] or result['source_verified'])
        self.assertFalse((self.home/'absent').exists())
        self.assertFalse((self.home/'test-project.json').exists())


if __name__ == '__main__':
    unittest.main()
