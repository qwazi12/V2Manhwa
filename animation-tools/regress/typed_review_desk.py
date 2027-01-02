"""Private Desk argument and file controls. Inert JSON only, no signers or grants."""
import sys
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'gates')]
from studio import typed_review_desk as D


def params(home):
    return dict(scope=str(home/'scope.json'),scope_sha256='a'*64,
                config=str(home/'config.json'),config_sha256='b'*64,head='c'*64,
                diagnoses=[dict(category='anatomy',defect_sha256='d'*64,diagnosis=None)])


def example(p):
    """Shape only. No enrollment, usable signature, receipt or observation."""
    from studio import review_retake as RR
    row, = p['diagnoses']
    key = D.TR.digest([D.TR.FORMAT,row['defect_sha256'],row['category'],p['head']])
    pin = dict(kind='production-cel',id='candidate',version=1,fp='e'*64,sha256='f'*64)
    target = dict(target=pin,stage='ink',department='drawing',draws=None,shot='shot',
                  native_frames=[10,11],fps=24,held_source=False,source_unit='interval')
    facts = D.R.SG.facts('diagnose-current-reviewed-artifact-retake',project='inert',
                         artifact='sample',shot='shot',version=1,fingerprint='a'*64,sha256='b'*64,
                         gate='review-retake-diagnosis',rule='RETAKE-REVIEW-01',rule_version=RR.RULES,
                         entity=key,unit='defect',units=[key],decision='PASS',evidence='e'*64,
                         signer='inert',key_id='inert',time='2000-01-01T00:00:00Z',event='2'*32)
    return dict(target=target,reason='Synthetic shape for a stale diagnosis.',
                signature=dict(facts,sig='invalid-test-placeholder'))


class Tests(unittest.TestCase):
    def test_only_pins_and_scoped_diagnoses(self):
        p = params(ROOT)
        self.assertEqual(D.validate(deepcopy(p)),p)
        row, = p['diagnoses']
        for bad in (dict(p,report={}),dict(p,approved=True),dict(p,head='not pinned'),
                    dict(p,scope_sha256=None),dict(p,config=p['scope']),dict(p,scope='relative.json'),
                    dict(p,config=str(ROOT/'..'/'external.json')),dict(p,config=str(ROOT/'media.bin')),
                    dict(p,diagnoses=[]),dict(p,diagnoses=[row,row]),dict(p,diagnoses=[None]),
                    dict(p,diagnoses=[dict(row,stage='guess')]),dict(p,diagnoses=[dict(row,diagnosis={})]),
                    dict(p,diagnoses=[dict(row,category='unregistered')]),
                    dict(p,diagnoses=[dict(row,defect_sha256='missing')])):
            self.assertRaises(ValueError,D.validate,bad)

    def test_binding_changes_require_new_diagnosis(self):
        p = params(ROOT)
        row, = p['diagnoses']
        row['diagnosis'] = example(p)
        self.assertEqual(D.validate(deepcopy(p)),p)
        self.assertRaises(ValueError,D.validate,dict(p,head='9'*64))
        for change in (dict(category='contact'),dict(defect_sha256='1'*64)):
            self.assertRaises(ValueError,D.validate,dict(p,diagnoses=[dict(row,**change)]))
        target = row['diagnosis']['target']
        target['held_source'] = 0
        self.assertRaises(ValueError,D.validate,p)
        target['held_source'] = False
        target['target']['version'] = True
        self.assertRaises(ValueError,D.validate,p)

    def test_no_active_review_no_files(self):
        p = params(ROOT)
        with patch.object(D,'_stamp',side_effect=AssertionError('untrusted file access')), \
                patch.object(D.W,'regular',side_effect=AssertionError('untrusted file access')):
            for diagnosis in (None,example(p)):
                p['diagnoses'][0]['diagnosis'] = diagnosis
                with self.assertRaisesRegex(ValueError,'signed private review'):
                    D.open_current(ROOT/'project.json',ROOT/'out','f'*64,None,p)

    def test_stale_missing_and_aliased_inventory(self):
        with tempfile.TemporaryDirectory() as t:
            home = Path(t).resolve()
            path,out = home/'project.json',home/'out'
            out.mkdir()
            p = params(home)
            scope,config = Path(p['scope']),Path(p['config'])
            journal = out/'manager.json'
            for f in (path,out/'manifest.json',journal,scope,config):
                f.write_bytes(D.PC.canon(dict(inert=f.stem)))
            before = D._inputs(path,out,p)
            raw = scope.read_bytes()
            pin = D.PC.sha(raw)
            self.assertEqual(D._read(scope,pin,'scope'),raw)
            scope.write_bytes(b'{}')
            self.assertRaises(ValueError,D._read,scope,pin,'scope')
            self.assertNotEqual(D._inputs(path,out,p),before)
            self.assertRaises(ValueError,D._inputs,path,out,dict(p,scope=str(journal)))
            self.assertRaises(ValueError,D._inputs,path,out,dict(p,scope=str(ROOT/'other.json')))
            config.unlink()
            config.symlink_to(scope)
            self.assertRaises(ValueError,D._inputs,path,out,p)
            config.unlink()
            config.hardlink_to(scope)
            self.assertRaises(ValueError,D._inputs,path,out,p)
            config.unlink()
            config.write_bytes(b'{}')
            journal.unlink()
            self.assertRaises(ValueError,D._inputs,path,out,p)
            self.assertFalse(journal.exists())


if __name__=='__main__':
    unittest.main()
