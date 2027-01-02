"""Unsigned metadata only. No worker, signer, pixels or observer execution."""
from collections import Counter
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'render')]
from studio import run as RUN
from render import ordinary_prop_amodal as A
from regress import typed_empty_readback as VR, typed_empty_prop_scope as S
pin=VR.pin


def fixture():
    source=S.fixture()
    A.PP.LED.empty_scope(*source)
    _,q,F,_,_,req,_,_=source
    req,visible,candidate=VR.fixture(req,pin(A.PP.CANDIDATE))
    b=visible['frames'][0]['bound_to']
    pins={k:deepcopy(b[k]) for k in ('request','prop_requests','ledger')}
    pins.update(readback=pin(A.PP.PROOF),capability=pin(A.CAP))
    ledger=dict(format=A.PP.LED.FORMAT,version=A.PP.LED.RULES,
                request=deepcopy(pins['request']),prop_requests=deepcopy(pins['prop_requests']),
                rates={r:[dict(clock=dict(rate=r,**e)) for e in v['frames']]
                       for r,v in q['rates'].items()},prop_measurements=[])
    receipt=dict(format=A.PP.RULES,kind=A.PP.CANDIDATE,rates=A.PP.native_roster(q),
                 scene=deepcopy(b['scene']),**{k:deepcopy(b[k]) for k in ('request','ledger','prop_requests')})
    for f,v in zip(req['frames'],visible['frames']):
        e=f['clock']
        receipt['rates'][e['rate']][e['n']].update(
            image_sha256=v['image']['sha256'],decoded_bgr_sha256=v['pixels_sha256'])
    empty=dict(pins=pins,q=q,ledger=ledger,receipt=receipt,visible=visible,amodal=dict(name='inert-second'))
    motion=F['movement']
    clock=dict(hz=motion['hz'],samples_n=motion['samples_n'],terminal_i=motion['samples_n']-1)
    force=dict(format=A.NF.RULES,authority='ACTOR_PROP_FORCE_OBLIGATION_AND_CALIBRATED_NATIVE_FEASIBILITY_ONLY',
               visual_verified=False,production_release=False,status='PASS',holds=[],force=[],
               scope=dict(clock=clock,holds=[],props={}))
    return dict(req=req,candidate=candidate,proof_rows=[],force=force,force_pin=pin(A.NF.KIND),empty=empty)


class Tests(unittest.TestCase):
    def test_exact_roles(self):
        base=Counter((A.PP.CANDIDATE,A.PR.KIND,A.NF.KIND))
        empty=base+Counter((A.PP.LED.KIND,A.PP.PROOF,A.CAP))
        self.assertFalse(A.complete_roles(base))
        self.assertTrue(A.complete_roles(base+Counter({A.PROOF:2})))
        self.assertTrue(A.complete_roles(empty))
        for role in empty:
            with self.subTest(role=role):
                self.assertFalse(A.complete_roles(empty-Counter([role])))
                self.assertFalse(A.complete_roles(empty+Counter([role])))
        self.assertFalse(A.complete_roles(empty+Counter([A.PROOF])))

    def test_no_fabricated_use_or_release(self):
        data=fixture()
        out=A.completeness(**data)
        self.assertEqual(out['empty_scope'],dict(data['empty']['pins'],frame_counts={'24':2,'48':4,'60':5}))
        self.assertEqual((out['units'],out['force_coverage'],out['holds']),([],[],[]))
        self.assertEqual(out['force_proof'],data['force_pin'])
        self.assertTrue(out['whole_final_semantic_review_required'])
        self.assertFalse(out['production_release'])
        with self.assertRaisesRegex(ValueError,'empty prop roster'):
            A.completeness(**dict(data,empty=None))
        with self.assertRaisesRegex(ValueError,'empty prop roster'):
            A.completeness(**dict(data,force=None))
        # A single missing prop proof is still a missing proof, even with a
        # completely measured negative record for the original empty request.
        data['req']['frames'][0]['props']=[dict(logical='prop.fixture',scope_sha256='b'*64)]
        with self.assertRaisesRegex(ValueError,'missing exact all-rate'):
            A.completeness(**data)
        with self.assertRaisesRegex(ValueError,'missing exact all-rate'):
            A.completeness(**dict(data,empty=None))

    def test_offscreen_and_force_debt(self):
        with self.assertRaises(ValueError):
            A.PP.LED.empty_scope(*S.fixture('other','offscreen'))
        data=fixture()
        for change in (
                lambda f:f['scope']['props'].update(hidden={}),
                lambda f:f['scope']['clock'].update(terminal_i=19),
                lambda f:f['scope']['holds'].append('unknown'),
                lambda f:f['force'].append(dict(prop='foreign')),
                lambda f:f.update(status='NEEDS REVIEW'),
                lambda f:f.update(visual_verified=True)):
            force=deepcopy(data['force'])
            change(force)
            with self.assertRaises(ValueError):
                A.completeness(**dict(data,force=force))

    def test_missing_stale_or_mismatched_evidence(self):
        data=fixture()
        for field in data['empty']['pins']:
            empty=deepcopy(data['empty'])
            del empty['pins'][field]
            with self.subTest(field=field),self.assertRaises(ValueError):
                A.completeness(**dict(data,empty=empty))
        for change in (
                lambda d:d['ledger']['prop_measurements'].append({}),
                lambda d:d['receipt']['ledger'].update(id='foreign'),
                lambda d:d['receipt']['scene'].update(id='foreign'),
                lambda d:d['ledger']['request'].update(version=2),
                lambda d:d['visible']['candidate'].update(version=2),
                lambda d:d['visible']['frames'].pop(),
                lambda d:d['visible']['frames'][0].pop('absence'),
                lambda d:d['amodal'].update(name=d['visible']['frames'][0]['observed']['observer']['name'])):
            empty=deepcopy(data['empty'])
            change(empty)
            with self.assertRaises(ValueError):
                A.completeness(**dict(data,empty=empty))
        for rate in ('24','48','60'):
            for change in (
                    lambda d:d['ledger']['rates'][rate].pop(),
                    lambda d:d['receipt']['rates'][rate].reverse(),
                    lambda d:d['q']['rates'][rate]['frames'][1].update(i=0),
                    lambda d:d['receipt']['rates'][rate][0].update(image_sha256='b'*64)):
                empty=deepcopy(data['empty'])
                change(empty)
                with self.subTest(rate=rate),self.assertRaises(ValueError):
                    A.completeness(**dict(data,empty=empty))


if __name__=='__main__':
    unittest.main()
