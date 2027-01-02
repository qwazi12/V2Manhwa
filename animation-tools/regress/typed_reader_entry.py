"""Inert reader handoff metadata. No signing or worker invocation."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_reader_accountability as F, typed_story_advance as G
from studio import typed_reader_entry as E


class Tests(unittest.TestCase):
    def setUp(self):
        F.Tests.setUp(self)
        self.reviewed,_ = F.A._declarations(self.disclosed,self.home,self.review)
        self.full,_ = F.A._declarations(self.reviewed,self.home,self.bundle)
        self.raw = b'{"inert":"register copy only"}\n'
        self.pin = E.PC.sha(self.raw)

    def test_exact_non_authorizing_projection(self):
        spec = deepcopy(self.spec)
        spec['factory']['width'] = 1024
        before = deepcopy(spec)
        with patch.object(Path,'read_bytes',side_effect=AssertionError('no input reads')), \
             patch.object(Path,'resolve',side_effect=AssertionError('no file resolution')):
            result = E.expected(self.full,self.home,spec,self.pin)
        self.assertEqual(spec,before)
        self.assertEqual({k:result[k] for k in spec},before)
        self.assertEqual(set(result)-set(spec),{'reader_prefix','reader_protocol','reader_pair',
                                               'reading_review','reader_attestations'})
        self.assertEqual(result['reading_review'],self.review)
        self.assertEqual(result['reader_attestations'],self.bundle)
        self.assertEqual(result['reader_pair']['first'],self.protocol['responses'][0])
        self.assertEqual(result['reader_pair']['second'],self.protocol['responses'][1])
        self.assertEqual(result['reader_protocol']['reveals'],self.protocol['reveals'])
        self.assertEqual([r['path'] for r in result['reader_protocol']['commitments']],
                         self.expanded['stages'][4]['files'])
        sha = E.PC.sha(E.PF.canon(self.full))
        self.assertEqual(result['reader_prefix'],dict(path=str(self.home/('project.next-'+sha+'.json')),
                                                      sha256=sha))
        self.assertEqual(result['reader_pair']['register'],dict(
            path=str(self.home/('reader-register-copy-'+self.pin+'.json')),sha256=self.pin))
        result['factory']['width'] = 32
        self.assertEqual(spec,before)
        self.assertFalse(list(self.out.iterdir()))

    def test_reject_wrong_original_and_aliased_or_incomplete_inputs(self):
        for wrong in (dict(self.spec,name='other'),dict(self.spec,reader_pair={}),
                      dict(self.spec,source=dict(ref=self.roster)),dict(self.spec,reader_roster=self.story),
                      dict(self.spec,factory=dict(self.spec['factory'],fps=[24,60]))):
            with self.assertRaises(ValueError):
                E.expected(self.full,self.home,wrong,self.pin)
        for fault in ('short','repeat','order','alias','changed_pin'):
            wrong = deepcopy(self.full)
            stages = wrong['stages']
            if fault=='short':stages.pop()
            if fault=='repeat':stages.append(stages[-1])
            if fault=='order':stages[7],stages[8] = stages[8],stages[7]
            if fault=='alias':stages[8] = dict(stages[7],id=stages[8]['id'])
            if fault=='changed_pin':stages[0]['assets'][self.story['path']]['sha256'] = 'f'*64
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                E.expected(wrong,self.home,self.spec,self.pin)

    def test_exclusive_copy_and_saved_spec(self):
        result = E.expected(self.full,self.home,self.spec,self.pin)
        original = Path(self.entry['path'])
        before = original.read_bytes()
        saved = E._save(self.home,result,self.raw)
        p = Path(saved['path'])
        q = Path(result['reader_pair']['register']['path'])
        self.assertEqual(q.read_bytes(),self.raw)
        self.assertEqual(p.read_bytes(),E.PF.canon(result))
        self.assertEqual(saved['sha256'],E.PC.sha(p.read_bytes()))
        records = E.R._local(p),E.R._local(q)
        self.assertEqual(E._save(self.home,result,self.raw),saved)
        self.assertEqual((E.R._local(p),E.R._local(q)),records)
        self.assertEqual(original.read_bytes(),before)
        with self.assertRaises(ValueError):
            E._save(self.home,result,b'changed')
        q.write_bytes(b'foreign')
        with self.assertRaises(ValueError):
            E._save(self.home,result,self.raw)
        self.assertEqual(q.read_bytes(),b'foreign')
        self.assertEqual(E.R._local(p),records[0])
        self.assertFalse(list(self.out.iterdir()))

    def test_alias_or_conflicting_entry_blocks_both_outputs(self):
        result = E.expected(self.full,self.home,self.spec,self.pin)
        q = Path(result['reader_pair']['register']['path'])
        p = self.home/('reader-entry-'+E.PC.sha(E.PF.canon(result))+'.json')
        original = Path(self.entry['path'])
        before = original.read_bytes()
        p.symlink_to(original)
        with self.assertRaises(ValueError):
            E._save(self.home,result,self.raw)
        self.assertTrue(p.is_symlink())
        self.assertFalse(q.exists())
        self.assertEqual(original.read_bytes(),before)
        p.unlink()
        p.write_bytes(b'foreign')
        with self.assertRaises(ValueError):
            E._save(self.home,result,self.raw)
        self.assertEqual(p.read_bytes(),b'foreign')
        self.assertFalse(q.exists())

    def test_incomplete_or_unsigned_prefix_precedes_any_response_access(self):
        pair = G.T.CA.store_next(self.ref['path'],self.expanded,self.ref['sha256'])
        ref = pair
        for child in (self.disclosed,self.reviewed,self.full):
            ref = G.T.CA.store_next(ref['path'],child,ref['sha256'])
        p = self.out/E.SI.NAME
        G.F.ref(self.out,p.name,E.SI.Manifest(p,project=self.project['name']).d)
        before = p.read_bytes()
        names = set(self.home.iterdir())
        kw = dict(entry_spec=self.entry['path'],entry_sha256=self.entry['sha256'],
                  report_sha256=self.args[2]['sha256'])
        args = self.home,ref,self.out,self.project,self.ref,self.expanded,pair
        with patch.object(E.D.V,'_read',side_effect=AssertionError('no early response access')), \
             patch.object(E.SI,'reader_project',side_effect=AssertionError('no entry replay')), \
             patch.object(E,'_save',side_effect=AssertionError('no publication')):
            with self.assertRaisesRegex(ValueError,'original entry'):
                E.prepare(self.reviewed,*args,**kw)
            with self.assertRaisesRegex(ValueError,'unsigned disclosure scope'):
                E.prepare(self.full,*args,**kw)
        self.assertEqual(p.read_bytes(),before)
        self.assertEqual(set(self.home.iterdir()),names)
        self.assertEqual(list(self.out.iterdir()),[p])
        with self.assertRaisesRegex(ValueError,'normalized reading'):
            E._ready(dict(status='HELD',missing=E.RS.READ),ref)


if __name__=='__main__':
    unittest.main()
