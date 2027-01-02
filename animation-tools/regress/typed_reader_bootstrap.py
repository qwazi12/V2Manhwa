"""Unsigned intake for a new original story. No readers, signing, or execution."""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_story_advance as A
from studio import reader_attestation as RA, reader_work_orders as RO
from studio import typed_source_inventory as I


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = h = Path(tmp.name).resolve()
        self.story = A.F.ref(h,'source.txt',b'In the courtyard, Mara waits.')
        self.roster = A.F.ref(h,'roster.json',dict(format=RO.ROSTER,readers=[
            dict(principal='reader-a',kind='person'),dict(principal='reader-b',kind='person')]))
        self.spec = dict(format=A.APP.ENTRY.FORMAT,name='original',mode='typed-text',
                         source=dict(ref=self.story),reader_roster=self.roster,seconds='natural',
                         factory=dict(typed_scene_source_authority=True,fps=[24,48,60]))
        self.entry = A.F.ref(h,'entry.json',self.spec)
        first = A.Tests.command(self,self.entry)
        self.args = self.entry['path'],self.entry['sha256'],first['report'],h
        self.project,self.ref = I.reader_project(*self.args)
        self.out = h/'intake'
        self.out.mkdir()

    def prepare(self):
        with patch.object(I.Manifest,'_sign',side_effect=AssertionError('no permission issued')), \
             patch.object(I.RUN,'run',side_effect=AssertionError('no work')):
            return I.prepare_readers(*self.args,self.ref,self.out)

    def test_real_identity_before_returns(self):
        p = self.project
        self.assertTrue(I.reader_prefix(p,self.home))
        self.assertEqual([s['id'] for s in p['stages']],
                         ['src-story','source-normalization','src-reader-roster',RO.KIND])
        self.assertEqual(p['stages'][-1]['inputs'],['src:source.txt','story-source','src:roster.json'])
        for s in p['stages'][1::2]:
            self.assertIs(s['diagnostic'],False)
        result = self.prepare()
        path = self.out/I.NAME
        before = path.read_bytes(),path.stat().st_ino,path.stat().st_mtime_ns
        live = I.Manifest(path,project=p['name'])
        self.assertFalse(live.source_ok())
        self.assertEqual({i for i,a in live.d['artifacts'].items() if a['kind']!='code'},
                         {'src:source.txt','src:roster.json'})
        self.assertEqual(result['reader_hold'],dict(scope_sha256=I.SG.digest(RA.scope(live)),
                         code='READER_WORK_ORDERS_REQUIRED',protocol_verified=False,
                         reader_dispatch_authorized=False))
        self.assertTrue(result['source_authorization_required'])
        for key in ('source_on_record','provider_authorized','execution_authorized',
                    'media_authorized','release_authorized'):
            self.assertIs(result[key],False)
        with self.assertRaises(ValueError):
            A.T._data_manifest(p,self.home,self.out)
        self.assertEqual(self.prepare(),result)
        self.assertEqual(before,(path.read_bytes(),path.stat().st_ino,path.stat().st_mtime_ns))
        copied = self.home/'copy'
        copied.mkdir()
        (copied/I.NAME).write_bytes(before[0])
        with self.assertRaises(ValueError):
            I.prepare_readers(*self.args,self.ref,copied)
        self.assertEqual((copied/I.NAME).read_bytes(),before[0])

    def test_wrong_selection_draft_repeated_root_or_foreign_plan(self):
        for fault in ('draft','selection','roster','add','rate','origin','worker'):
            p = deepcopy(self.project)
            s = p['stages']
            if fault=='draft':s[1]['diagnostic'] = True
            if fault=='selection':s[3]['inputs'].reverse()
            if fault=='roster':s[2] = s[0]
            if fault=='add':s.append(s[-1])
            if fault=='rate':p['fps'] = [24]
            if fault=='origin':p['source']['origin'] = 'other'
            if fault=='worker':s[1]['run'] = s[3]['run']
            with self.subTest(fault=fault), self.assertRaises(ValueError):
                I.reader_prefix(p,self.home)
        with self.assertRaises(ValueError):
            I.prepare_readers(*self.args,dict(self.ref,sha256='0'*64),self.out)
        self.assertEqual(list(self.out.iterdir()),[])

    def test_no_import_of_frozen_returns_or_changed_inputs(self):
        for field in ('reader_pair','reader_protocol','reader_attestations','reading_review'):
            old = A.F.ref(self.home,'old-entry.json',dict(self.spec,**{field:{}}))
            with self.subTest(field=field), self.assertRaises(ValueError):
                I.reader_project(old['path'],old['sha256'],*self.args[2:])
        self.prepare()
        path = self.out/I.NAME
        before = path.read_bytes()
        for name in ('source.txt','roster.json','original-reader-request.json',
                     'original-entry-report.json',Path(self.ref['path']).name):
            p = self.home/name
            saved = p.read_bytes()
            p.write_bytes(saved+b' ')
            with self.subTest(changed=name), self.assertRaises(ValueError):
                self.prepare()
            self.assertEqual(path.read_bytes(),before)
            p.write_bytes(saved)

    def test_aliased_roster_path_and_racing_replacement(self):
        path = Path(self.roster['path'])
        saved = path.rename(self.home/'saved.json')
        path.symlink_to(saved)
        with self.assertRaises(ValueError):
            self.prepare()
        path.unlink()
        saved.rename(path)
        original = I._stage
        def change(*args):
            m = original(*args)
            path.write_bytes(path.read_bytes()+b' ')
            return m
        with patch.object(I,'_stage',side_effect=change),self.assertRaises(ValueError):
            self.prepare()
        self.assertEqual(list(self.out.iterdir()),[])


if __name__=='__main__':
    unittest.main()
