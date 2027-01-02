"""Inert observation metadata only. No enrollment, grant, process, pixels or witness."""
import base64
from copy import deepcopy
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from assets import articulation_acquisition as A
from regress.source_fixture_helpers import pin
from studio import run as RUN,source_routes as CSR


def fixture():
    identity=dict(name='not-enrolled-test',code='a'*64,version='1',command=['inert.py'])
    job=dict(job='3'*64,status='NO_ENROLLED_OBSERVER',observer=identity,units=['actor.L.hand','actor.R.hand'],
             picture=pin('picture',A.AO.AP.PICTURE),bound={'numeric_test_only':1},
             clock=dict(shot='pose',i=0,frame=0,fps=[24,1]))
    parent=pin('job',A.AO.JOB)
    parts,masks=A.answer_parts(job,dict(parts=[
        dict(id=job['units'][0],visible_png=base64.b64encode(b'inert text').decode(),landmarks={'test':[1,2]}),
        dict(id=job['units'][1])]))
    # Untrusted historical shapes for the preflight and equivalence functions.
    # Never submitted to OB.finish or the studio witness table.
    r=dict(format='observation-2',observer=identity['name'],code=identity['code'],
           version=identity['version'],picture=job['picture']['sha256'],pixels='b'*64,
           run='0'*32,clock=A.OB._clock(job['clock']),artifact=A.OB.digest(job['bound']),
           units=sorted(job['units']),outputs=A.OB.digest(parts),depends=dict(test=True),
           execution=dict(command=['inert.py'],runner=5,observer=6,exit=0,
                          start='2000-01-01T00:00:00.000000Z',end='2000-01-01T00:00:01.000000Z'))
    obs=dict(source='observer',observer=dict(name=identity['name'],version=identity['version']),
             parts=parts,receipt=r)
    return job,parent,A.record(job,deepcopy(parent),obs,masks),identity


class Tests(unittest.TestCase):
    def test_unsigned_gate_holds_before_read(self):
        self.assertIn(A.ACQUIRE,RUN.PRIVATE_GATE_READ_MODES)
        o=A.declaration(A.ACQUIRE,'inert-stage','0'*64)
        a=pin(o['id'],o['kind'])
        c=SimpleNamespace(id=o['id'],m=SimpleNamespace(d=dict(artifacts={o['id']:a})),
                          project={},file=Path(o['path']))
        with patch.object(A,'blind',side_effect=AssertionError('forbidden')) as launch, \
             patch.object(A.PC,'exact',side_effect=AssertionError('forbidden')) as read:
            with self.assertRaises(A.MA.Refused):
                with A.replay_scope(c.m,c.project,o):
                    self.fail('unauthorized scope')
            finding,=CSR.articulation_acquisition_gate(c)
            self.assertEqual(finding['verdict'],'NEEDS REVIEW')
            self.assertIn(o['id'],finding['observed'])
            self.assertEqual(finding['evidence']['kind'],'declared')
            read.assert_not_called()
            launch.assert_not_called()

    def test_inventory_and_other_refusals_cannot_launch(self):
        job,parent,doc,identity=fixture()
        A._saved_observation(job,parent,doc,identity)
        with self.assertRaises(ValueError):
            A.exact_record(job,parent,doc)
        with self.assertRaises(A.Hold):
            A._replay_key(job,doc['observed'],'inventory-only')
        reason='this process has not run that observer on that picture with that outcome: it has to be run again'
        with patch.object(A.OB,'trusted',return_value=(False,reason)):
            with self.assertRaisesRegex(A.Hold,'inventory-only'):
                A._replay_key(job,doc['observed'],'inventory-only')
        with patch.object(A.OB,'trusted',return_value=(False,'changed dependency')):
            with self.assertRaisesRegex(A.Hold,'changed dependency'):
                A._replay_key(job,doc['observed'],'inventory-only')

    def test_stale_incomplete_or_foreign_record(self):
        for change in (lambda d,r:d['job'].update(version=True),
                       lambda d,r:d['picture'].update(id='foreign'),
                       lambda d,r:d['visible'].clear(),
                       lambda d,r:d['observed']['parts'][0].update(amodal={}),
                       lambda d,r:d['observed']['parts'].reverse(),
                       lambda d,r:r.pop('execution'),
                       lambda d,r:r['execution'].update(command=['other.py']),
                       lambda d,r:r['execution'].update(exit=False),
                       lambda d,r:r['execution'].update(observer=5),
                       lambda d,r:r.update(clock={}),
                       lambda d,r:r.update(artifact='0'*64),
                       lambda d,r:r.update(code='0'*64),
                       lambda d,r:r.update(picture='0'*64),
                       lambda d,r:r.update(units=[]),
                       lambda d,r:r.update(outputs='0'*64)):
            job,parent,doc,identity=fixture()
            doc=deepcopy(doc)
            change(doc,doc['observed']['receipt'])
            with self.assertRaises(ValueError):
                A._saved_observation(job,parent,doc,identity)

    def test_only_independently_identical_outcome_can_confirm(self):
        job,parent,doc,identity=fixture()
        prior=deepcopy(doc)
        observed=deepcopy(doc['observed'])
        observed['receipt'].update(run='1'*32)
        observed['receipt']['execution'].update(runner=8,observer=9)
        A._same_outcome(doc,observed,doc['visible'])
        for change in (lambda o,v:o['receipt'].update(run='0'*32),
                       lambda o,v:o['receipt'].update(pixels='0'*64),
                       lambda o,v:o['receipt'].update(depends={'test':2}),
                       lambda o,v:o['receipt'].update(picture='0'*64),
                       lambda o,v:o['parts'][0]['landmarks'].update(test=[True,2]),
                       lambda o,v:o['parts'].reverse(),
                       lambda o,v:v.clear(),
                       lambda o,v:v['actor.L.hand'].update(base64='other')):
            other=deepcopy(observed)
            masks=deepcopy(doc['visible'])
            change(other,masks)
            with self.assertRaises(ValueError):
                A._same_outcome(doc,other,masks)
        self.assertEqual(prior,doc)
        with self.assertRaises(ValueError):
            A.exact_record(job,parent,doc)


if __name__=='__main__':
    unittest.main()
