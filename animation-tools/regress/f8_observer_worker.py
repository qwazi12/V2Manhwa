"""Synthetic actual obs-2 protocol worker checks; no enrollment or production proof."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import cv2
import numpy as np

R=Path(__file__).resolve().parents[1]
W=R/'observer/diagnostic_worker.py'
# Import the exact launcher-side schema by path, without confusing its module
# name with the worker's observer package. No actual observer enrollment.
spec=importlib.util.spec_from_file_location('studio_observer_schema',R/'studio/observer.py')
S=importlib.util.module_from_spec(spec);spec.loader.exec_module(S)

def hash_bytes(x):return hashlib.sha256(x).hexdigest()
def picture(fault=False):
    im=np.full((100,100,3),230,np.uint8)
    cv2.circle(im,(50,20),8,(25,40,55),-1)
    cv2.rectangle(im,(45,27),(55,62),(25,40,55),-1)
    cv2.rectangle(im,(22,31),(78,39),(25,40,55),-1)
    cv2.rectangle(im,(44,61),(48,85),(25,40,55),-1)
    cv2.rectangle(im,(52,61),(56,85),(25,40,55),-1)
    if fault:cv2.rectangle(im,(5,31),(13,39),(25,40,55),-1)
    ok,encoded=cv2.imencode('.png',im);assert ok
    return im,encoded.tobytes()

def launch(root,*args):
    return subprocess.run([sys.executable,'-B',str(W),*args],cwd=root,env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',VECLIB_MAXIMUM_THREADS='1'),capture_output=True,text=True,timeout=20)

class Worker(unittest.TestCase):
    def actual(self,raw):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'picture.png').write_bytes(raw)
            q=launch(p,'picture.png','seen.json')
            self.assertEqual(q.returncode,0,q.stderr)
            return (p/'seen.json').read_bytes(),json.loads(q.stdout)
    def test_exact_answer_and_replay(self):
        im,raw=picture()
        a,log=self.actual(raw);b,replay=self.actual(raw)
        self.assertEqual((a,log),(b,replay));self.assertEqual(json.loads(a),{'parts':[]})
        self.assertEqual(log['answer_sha256'],hash_bytes(a))
        self.assertEqual(log['picture_sha256'],hash_bytes(raw))
        self.assertEqual(log['decoded_bgr_sha256'],hash_bytes(im.tobytes()))
        self.assertEqual(log['status'],'REVIEW');self.assertFalse(log['production_pass']);self.assertFalse(log['approval'])
        self.assertEqual(log['semantic_parts_status'],'UNKNOWN_NOT_OBSERVED')
        self.assertEqual(log['diagnostics_sha256'],hash_bytes((json.dumps(log['diagnostics'],sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)+'\n').encode()))
    def test_pixel_diagnostics_nonsemantic_fault(self):
        a,ordinary=self.actual(picture()[1]);b,fault=self.actual(picture(True)[1])
        self.assertEqual(a,b)
        self.assertNotEqual(ordinary['diagnostics_sha256'],fault['diagnostics_sha256'])
        self.assertEqual(fault['diagnostics']['triage'],'FLAG')
        self.assertFalse(fault['diagnostics']['approval'])
    def test_actual_schema_parts_and_no_enrollment(self):
        raw=picture()[1];answer,log=self.actual(raw);obj=json.loads(answer)
        with tempfile.TemporaryDirectory() as t:
            self.assertEqual(S.parts_of(obj,t),[])
            self.assertEqual(dict(S.ENROLLED),{})
            with self.assertRaises(S.Refused):S.begin('pixel-diagnostic-worker')
            fake=dict(source='observer',parts=[],receipt=dict(format='observation-2',observer='pixel-diagnostic-worker',picture=hash_bytes(raw),clock=S._clock(dict(shot='x',frame=0,i=0,fps=24)),artifact=S.digest({}),units=['hero.hand'],outputs=S.digest([])))
            accepted,reason=S.trusted(fake,hash_bytes(raw),dict(shot='x',frame=0,i=0,fps=24),{},['hero.hand'])
            self.assertFalse(accepted);self.assertIn('not enrolled',reason)
            self.assertFalse(S.trusted(dict(source='renderer',parts=[{'id':'hero.hand'}]),hash_bytes(raw),{}, {},['hero.hand'])[0])
        deps=S.depends_on(W)['files']
        self.assertTrue({'observer/diagnostic_worker.py','observer/acquisition.py','observer/pixel_diagnostics.py','grey3d/motion3_clock.py'}<=set(deps))
    def test_trial_does_not_pass_semantic_controls(self):
        # Exercise actual studio.try_out without lending any test enrollment.
        entry=dict(command=[str(W.relative_to(R))],version='worker-test')
        def run(job,raw):
            ans,_=self.actual(raw);return json.loads(ans)
        cases=[('known-hand','control',picture()[1],lambda parts:'hero.hand' in parts),
               ('known-fault','fault',picture(True)[1],lambda parts:'hero.hand' in parts)]
        r=S.try_out(entry,cases,run)
        self.assertFalse(r['controls'][0]['right']);self.assertFalse(r['faults'][0]['right'])
        self.assertEqual(dict(S.ENROLLED),{})
    def test_refuse_expected_metadata_and_args(self):
        _,raw=picture()
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'picture.png').write_bytes(raw);(p/'expected.json').write_text('{"id":"hero.hand","landmarks":{"thumb":[5,6]}}')
            r=launch(p,'picture.png','seen.json');self.assertEqual(r.returncode,2);self.assertFalse((p/'seen.json').exists())
            (p/'expected.json').unlink()
            r=launch(p,'picture.png','seen.json','hero.hand');self.assertEqual(r.returncode,2);self.assertFalse((p/'seen.json').exists())
            r=launch(p,'picture.png','../seen.json');self.assertEqual(r.returncode,2)
    def test_refuse_malformed_and_translucent(self):
        im,raw=picture()
        rgba=np.dstack([im,np.full(im.shape[:2],254,np.uint8)])
        _,opaque=cv2.imencode('.png',rgba)
        for data in (raw[:-1],raw+b'bad',b'not png',opaque.tobytes()):
            with self.subTest(kind=len(data)),tempfile.TemporaryDirectory() as t:
                p=Path(t);(p/'picture.png').write_bytes(data)
                r=launch(p,'picture.png','seen.json');self.assertEqual(r.returncode,2);self.assertFalse((p/'seen.json').exists())
    def test_refuse_existing_answer_or_links(self):
        _,raw=picture()
        with tempfile.TemporaryDirectory() as t:
            p=Path(t);(p/'picture.png').write_bytes(raw);(p/'seen.json').write_bytes(b'prior evidence')
            r=launch(p,'picture.png','seen.json');self.assertEqual(r.returncode,2);self.assertEqual((p/'seen.json').read_bytes(),b'prior evidence')
            (p/'seen.json').unlink();(p/'seen.json').symlink_to(p/'picture.png')
            r=launch(p,'picture.png','seen.json');self.assertEqual(r.returncode,2);self.assertTrue((p/'seen.json').is_symlink())
            (p/'seen.json').unlink();(p/'picture.png').unlink();(p/'other.png').write_bytes(raw);(p/'picture.png').symlink_to(p/'other.png')
            self.assertEqual(launch(p,'picture.png','seen.json').returncode,2)
if __name__=='__main__':unittest.main(verbosity=2)
