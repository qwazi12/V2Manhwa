"""Offline synthetic controls/faults for F6 geometry provenance boundary.

Run: PYTHONDONTWRITEBYTECODE=1 python3 regress/f6_conversion.py
from animation-tools/. No renderer, provider, source story, or workspace writes.
"""
import copy
import hashlib
import json
import sys
import subprocess
import os
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'grey3d'))
import motion3_coordinates as C
import motion3_conversion as M


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('utf-8')


def fixture():
    return dict(format='legacy-explicit-metric-geometry-1',version=1,basis='legacy-grey3d-lh-yup-m',records=[
        dict(id='pos',kind='position_m',value=[1,2,3]),
        dict(id='delta',kind='displacement_m',value=[-1,0,-4]),
        dict(id='velocity',kind='velocity_mps',value=[2,4,-9]),
        dict(id='accel',kind='acceleration_mps2',value=[0,-9.81,0]),
        dict(id='force',kind='force_n',value=[3,0,7]),
        dict(id='angular',kind='angular_velocity_radps',value=[1,2,3]),
        dict(id='torque',kind='torque_nm',value=[-1,2,-3]),
        dict(id='direction',kind='unit_direction',value=[0,0,1]),
        dict(id='heading',kind='yaw_deg',value=270),
        dict(id='rotation',kind='active_world_rotation',value=[[1,0,0],[0,0,-1],[0,1,0]]),
        dict(id='patch',kind='convex_patch_m',value=dict(vertices_m=[[0,0,0],[0,0,1],[2,0,1],[2,0,0]],normal=[0,1,0])),
        dict(id='cam',kind='legacy_camera',value=dict(eye_m=[2,3,-5],look_m=[0,1,4],horizontal_fov_deg=60,roll_deg=20,width_px=1920,height_px=1080))
    ])


def convert(obj):
    raw = canonical(obj)
    return M.convert(raw,digest(raw))


class F6Conversion(unittest.TestCase):
    def setUp(self):
        self.source=fixture()
        self.raw=canonical(self.source)
        self.sha=digest(self.raw)
        self.receipt=M.convert(self.raw,self.sha)
        self.obj=json.loads(self.receipt)

    def test_01_exact_contract_and_replay(self):
        self.assertEqual(self.obj['format'],'f6-coordinate-conversion-receipt-1')
        self.assertEqual(self.obj['version'],1)
        self.assertEqual(self.obj['source'],dict(format=self.source['format'],version=1,basis=self.source['basis'],sha256=self.sha))
        self.assertEqual(self.obj['output']['format'],'rh-explicit-metric-geometry-1')
        self.assertEqual(self.obj['output']['basis'],'rh-yup-m')
        self.assertEqual(self.obj['authority'],'coordinate-conversion-only-not-approved-motion')
        self.assertEqual(self.receipt,canonical(self.obj))
        self.assertTrue(M.verify_receipt(self.receipt,self.raw,self.sha))

    def test_02_replay_is_byte_deterministic_not_transaction_registry(self):
        self.assertEqual(self.receipt,M.convert(self.raw,self.sha))
        self.assertEqual(self.receipt,M.convert(self.raw,self.sha))

    def test_03_actual_code_files_and_payload_hashes_bound(self):
        self.assertEqual(self.obj['converter']['version'],M.VERSION)
        self.assertEqual(self.obj['converter']['code_sha256'],digest(Path(M.__file__).read_bytes()))
        self.assertEqual(self.obj['converter']['helper']['version'],C.VERSION)
        self.assertEqual(self.obj['converter']['helper']['code_sha256'],digest(Path(C.__file__).read_bytes()))
        self.assertEqual(self.obj['output_sha256'],digest(canonical(self.obj['output'])))

    def test_04_semantic_geometry_conversion_and_ids(self):
        records=self.obj['output']['records']
        self.assertEqual([r['id'] for r in records],[r['id'] for r in self.source['records']])
        byid={r['id']:r for r in records}
        expected={'pos':[1,2,-3],'delta':[-1,0,4],'velocity':[2,4,9],
                  'accel':[0,-9.81,0],'force':[3,0,-7],'angular':[-1,-2,3],
                  'torque':[1,-2,-3],'direction':[0,0,-1],'heading':360,
                  'rotation':[[1,0,0],[0,0,1],[0,-1,0]]}
        for id_,value in expected.items():
            self.assertEqual(byid[id_]['value'],value)
        p=byid['patch']['value']
        self.assertEqual(p['vertices_m'], [[0,0,0],[2,0,0],[2,0,-1],[0,0,-1]])
        self.assertEqual(p['normal'],[0,1,0])
        self.assertEqual(byid['cam']['kind'],'rh_camera_projection')
        c=byid['cam']['value']
        self.assertEqual(c['roll_deg'],-20)
        self.assertEqual(c['eye_m'],[2,3,5])
        self.assertEqual(c['look_m'],[0,1,-4])
        self.assertEqual(c['projection'],C.legacy_camera_projection([2,3,-5],[0,1,4],60,20,1920,1080))
        self.assertGreater(np.linalg.det(np.array(c['projection']['matrix'])[:,:3]),0)

    def test_05_hash_binds_exact_source_not_just_parsed_content(self):
        pretty=json.dumps(self.source,indent=2).encode()
        different=M.convert(pretty,digest(pretty))
        self.assertNotEqual(different,self.receipt)
        self.assertEqual(json.loads(different)['output_sha256'],self.obj['output_sha256'])
        self.assertEqual(json.loads(different)['source']['sha256'],digest(pretty))
        with self.assertRaises(ValueError):
            M.verify_receipt(self.receipt,pretty,digest(pretty))
        with self.assertRaises(ValueError):
            M.convert(pretty,self.sha)

    def test_06_missing_or_bad_independent_source_hash_rejected(self):
        for value in [None,'',self.sha.upper(),'0'*64,'g'*64,self.sha[:-1],True]:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    M.convert(self.raw,value)
        for value in [None,self.raw.decode(),bytearray(self.raw),b'']:
            with self.subTest(value=type(value)):
                with self.assertRaises(ValueError):
                    M.convert(value,self.sha)

    def test_07_source_basis_version_and_kind_are_strict(self):
        for changes in [dict(basis='rh-yup-m'),dict(format='motion-3'),dict(format='motion-2'),dict(format='something'),dict(version=True),dict(version='1'),dict(version=2),dict(basis=None),dict(converted=True),dict(records=[]),dict(records={})]:
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    convert({**self.source,**changes})
        for missing in ('format','basis','records','version'):
            altered={k:v for k,v in self.source.items() if k!=missing}
            with self.assertRaises(ValueError):
                convert(altered)

    def test_08_already_converted_payload_or_receipt_cannot_be_converted(self):
        for raw in (self.receipt,canonical(self.obj['output'])):
            with self.assertRaises(ValueError):
                M.convert(raw,digest(raw))

    def test_09_duplicate_source_record_ids_rejected(self):
        altered=copy.deepcopy(self.source)
        altered['records'].append(dict(id='pos',kind='yaw_deg',value=180))
        with self.assertRaises(ValueError):
            convert(altered)

    def test_10_unknown_joint_or_semantic_record_cannot_be_inferred(self):
        for kind in ('actor_joint','pelvis','camera_pose_quaternion','local_rotation','orientation_frame','rh_camera_projection','arbitrary_vector','world_point','motion-3','skeleton-1',None):
            altered=copy.deepcopy(self.source)
            altered['records'][0]['kind']=kind
            with self.subTest(kind=kind):
                with self.assertRaises(ValueError):
                    convert(altered)

    def test_11_malformed_records_and_ambiguous_extra_fields_rejected(self):
        bads=[dict(id='pos',kind='position_m'),dict(id='pos',kind='position_m',value=[1,2,3],basis='rh-yup-m'),
              dict(id='pos',kind='position_m',value=[1,2,3],converted_from='old'),
              dict(id='',kind='position_m',value=[1,2,3]),dict(id='bad\nID',kind='position_m',value=[1,2,3]),
              dict(id=123,kind='position_m',value=[1,2,3]),None,[]]
        for bad in bads:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    convert({**self.source,'records':[bad]})

    def test_12_bad_values_fail_closed_via_coordinate_helper(self):
        bads=[('position_m',[1,2]),('position_m',[1,True,3]),('position_m',['1',2,3]),
              ('velocity_mps',[1,2,3,4]),('unit_direction',[0,0,2]),('unit_direction',[0,0,0]),
              ('active_world_rotation',[[1,0,0],[0,1,0],[0,0,-1]]),('yaw_deg','23'),
              ('convex_patch_m',dict(vertices_m=[[0,0,0],[1,0,0],[1,1,1]],normal=[0,0,1])),
              ('convex_patch_m',dict(vertices_m=[[0,0,0],[1,0,0],[1,1,0]])),
              ('legacy_camera',dict(eye_m=[0,0,0],look_m=[0,1,0],horizontal_fov_deg=60,roll_deg=0,width_px=1920,height_px=1080)),
              ('legacy_camera',dict(eye_m=[0,0,0],look_m=[0,0,1],horizontal_fov_deg=60,roll_deg=0,width_px=1920))]
        for kind,value in bads:
            with self.subTest(kind=kind,value=value):
                with self.assertRaises(ValueError):
                    convert({**self.source,'records':[dict(id='test',kind=kind,value=value)]})

    def test_13_duplicate_json_keys_and_nonfinite_are_rejected(self):
        duplicate=self.raw.replace(b'"version":1',b'"version":1,"version":1')
        duplicate_nested=self.raw.replace(b'"id":"pos"',b'"id":"pos","id":"pos"')
        values=[duplicate,duplicate_nested,self.raw.replace(b'[1,2,3]',b'[1,2,NaN]',1),
                self.raw.replace(b'[1,2,3]',b'[1,2,Infinity]',1),
                self.raw.replace(b'[1,2,3]',b'[1,2,1e999]',1),b'\xff',b'[]',b'null']
        for raw in values:
            with self.subTest(raw=raw[:80]):
                with self.assertRaises(ValueError):
                    M.convert(raw,digest(raw))

    def test_14_forged_payload_with_recomputed_hash_does_not_verify(self):
        tampered=copy.deepcopy(self.obj)
        tampered['output']['records'][0]['value']=[99,0,0]
        tampered['output_sha256']=digest(canonical(tampered['output']))
        with self.assertRaises(ValueError):
            M.verify_receipt(canonical(tampered),self.raw,self.sha)

    def test_15_wrong_code_claim_source_hash_and_authority_rejected(self):
        for field in ('code','helper','source','authority','version'):
            item=copy.deepcopy(self.obj)
            if field=='code':
                item['converter']['code_sha256']='0'*64
            elif field=='helper':
                item['converter']['helper']['version']='forged-version'
            elif field=='source':
                item['source']['sha256']='b'*64
            elif field=='authority':
                item['authority']='approved-motion'
            else:
                item['version']=2
            with self.subTest(field=field):
                with self.assertRaises(ValueError):
                    M.verify_receipt(canonical(item),self.raw,self.sha)

    def test_16_receipt_canonical_bytes_required(self):
        for bad in (json.dumps(self.obj,indent=2).encode(),self.receipt+b'\n',None,self.receipt.decode(),b''):
            with self.subTest(kind=type(bad)):
                with self.assertRaises(ValueError):
                    M.verify_receipt(bad,self.raw,self.sha)

    def test_17_replay_against_other_trusted_source_fails(self):
        alt=copy.deepcopy(self.source)
        alt['records'][0]['value']=[8,2,3]
        alt=canonical(alt)
        with self.assertRaises(ValueError):
            M.verify_receipt(self.receipt,alt,digest(alt))
        good=M.convert(alt,digest(alt))
        self.assertTrue(M.verify_receipt(good,alt,digest(alt)))

    def test_18_detect_code_change_during_imported_execution(self):
        code={'conversion':'c'*64,'coordinates':'d'*64}
        with patch.object(M,'_code_digests',return_value=code):
            with self.assertRaises(ValueError):
                M.convert(self.raw,self.sha)
            with self.assertRaises(ValueError):
                M.verify_receipt(self.receipt,self.raw,self.sha)


    def test_19_numerical_negative_receipts_and_paired_controls(self):
        import math
        control=dict(eye_m=[0,0,0],look_m=[1,1,1],horizontal_fov_deg=60.,roll_deg=-90.,width_px=100,height_px=1000)
        shifted_control=dict(eye_m=[0,0,0],look_m=[1,1,1],horizontal_fov_deg=70.,roll_deg=23.,width_px=1920,height_px=1080)
        negatives=[('yaw_deg',270,10**18),('yaw_deg',270,10**12),
                   ('legacy_camera',control,{**control,'horizontal_fov_deg':math.nextafter(180.,0.)}),
                   ('legacy_camera',control,{**control,'horizontal_fov_deg':1e-160}),
                   ('legacy_camera',shifted_control,{**shifted_control,'eye_m':[10**14]*3,'look_m':[10**14+1]*3})]
        for kind,good,bad in negatives:
            with self.subTest(kind=kind,bad=bad):
                obj={**self.source,'records':[dict(id='probe',kind=kind,value=good)]}
                raw=canonical(obj)
                receipt=M.convert(raw,digest(raw))
                self.assertTrue(M.verify_receipt(receipt,raw,digest(raw)))
                obj['records'][0]['value']=bad
                broken=canonical(obj)
                with self.assertRaises(ValueError):
                    M.convert(broken,digest(broken))
                with self.assertRaises(ValueError):
                    M.verify_receipt(receipt,broken,digest(broken))

    def test_20_clean_package_import_matches_standalone_receipt(self):
        # Isolated interpreter: no pre-existing flat grey3d sys.path entry or
        # imported sibling module. The package import must find its own helper.
        script=("import sys; sys.path.insert(0,sys.argv[1]); "
                "from grey3d import motion3_conversion as M; "
                "assert M.C.__name__=='grey3d.motion3_coordinates'; "
                "assert 'motion3_coordinates' not in sys.modules; "
                "sys.stdout.buffer.write(M.convert(sys.stdin.buffer.read(),sys.argv[2]))")
        p=subprocess.run([sys.executable,'-I','-B','-c',script,str(ROOT),self.sha],input=self.raw,capture_output=True,
                         env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        self.assertEqual(p.returncode,0,p.stderr.decode(errors='replace'))
        self.assertEqual(p.stdout,self.receipt)

if __name__ == '__main__':
    unittest.main(verbosity=2)
