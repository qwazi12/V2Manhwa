"""Focused gate adapter controls. No production media, observer/model invocation."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

R=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(R/d) for d in ('gates','studio','character','grey3d')]
import bodies as B
import assembly as AS


def sha(raw):return hashlib.sha256(raw).hexdigest()


class Controls(unittest.TestCase):
    def test_01_half_open_export_and_folded_units(self):
        context=SimpleNamespace(project={})
        timed=B.timed(context,dict(verdict='PASS'),24,3,'fixture')
        self.assertEqual(timed['units'],[[0,3]])
        rows=B.folded('BND-05','ada',[(('s',0),'PASS','ok','measured'),(('s',1),'PASS','ok','measured')])
        self.assertEqual(rows[0]['units'],[[0,1],[1,2]])
        self.assertEqual(rows[0]['frames'],[0,2])

    def test_02_canonical_layer_roster_is_manifest_scoped_not_producer_selected(self):
        def layer(actor,side,part,shot,frames):
            return dict(kind='cel',draws=dict(actor=actor,side=side,part=part),shot=shot,frames=frames,version=3,fp='a'*64,sha256='b'*64)
        m=SimpleNamespace(d={'artifacts':{'good':layer('ada','L','hand','shot',[0,10]),'late':layer('ada','L','hand','shot',[10,20]),
                                          'other':layer('kim','R','hand','shot',[0,10]),'wrong-shot':layer('ada','R','hand','other',[0,10])}},
                          _upstream=lambda _:{'good','late','other','wrong-shot'})
        c=SimpleNamespace(m=m,id='drawing')
        self.assertEqual([x['id'] for x in B.canonical(c,shot='shot',frame=9,actors={'ada'})],['good'])
        self.assertEqual([x['id'] for x in B.canonical(c,shot='shot',frame=10,actors={'ada'})],['late'])
        self.assertEqual(B.canonical(c,shot='shot',frame=20,actors={'ada'}),[])

    def test_03_independent_mapping_only_after_real_settle_success(self):
        ev={'observed':{'source':'observer'}}
        canonical={'hashes':'runner owned'};units=['ada.L.hand'];when={'shot':'x','i':0,'frame':0,'fps':[24,1]}
        context=SimpleNamespace(m=object(),id='drawings')
        with patch.object(AS,'observation_artifact',return_value=canonical), patch.object(AS,'observation_units',return_value=units), patch.object(AS,'observation_mapping',return_value={'runner_map':'yes'}) as mapping:
            with patch.object(B.observe,'settle',return_value=(ev,False)) as settle:
                self.assertIsNone(B.observed_mapping(context,ev,'.',object(),{},'ada',{},when))
                mapping.assert_not_called()
                self.assertEqual(settle.call_args.kwargs,dict(bound=canonical,units=units,clock=when))
            with patch.object(B.observe,'settle',return_value=(ev,True)):
                self.assertEqual(B.observed_mapping(context,ev,'.',object(),{},'ada',{},when),{'runner_map':'yes'})
                self.assertIs(mapping.call_args.args[0],ev)

    def test_04_bad_canonical_scope_cannot_call_observer(self):
        with patch.object(AS,'observation_artifact',side_effect=ValueError('invalid layer roster')),patch.object(B.observe,'settle') as settle:
            self.assertIsNone(B.observed_mapping(SimpleNamespace(),{},'.',object(),{},'ada',{},{}))
            settle.assert_not_called()

    def test_05_verified_motion_adapter_exact_hash_and_no_foreign_path(self):
        with tempfile.TemporaryDirectory() as d:
            d=Path(d); sk=d/'ske.json';sk.write_text('{}')
            motion=d/'motion.json'; data={'skeletons':{'hero':{'sha256':sha(sk.read_bytes()),'path':'not-an-input.json'}}}
            motion.write_text(json.dumps(data))
            h=sha(sk.read_bytes());r=dict(id='ske',sha256=h,version=1,fp='a'*64);m=SimpleNamespace(d={'artifacts':{'move':{'sha256':sha(motion.read_bytes()),'parents':[r]},'ske':dict(r)}})
            c=SimpleNamespace(m=m,id='move',file=motion,parents=lambda k:[('ske',sk)] if k=='skeleton' else [],_c={})
            rebound,blobs,lost=B.movement_of(c,motion)
            self.assertEqual(lost,[])
            name='skeleton-'+h+'.json';self.assertEqual(rebound['skeletons']['hero']['path'],name);self.assertEqual(blobs[name],b'{}')
            def real_relative_check(data,base):
                rel=Path(data['skeletons']['hero']['path']);self.assertFalse(rel.is_absolute());self.assertEqual((Path(base)/rel).read_bytes(),b'{}');self.assertNotEqual(Path(base),d);return ['measured']
            self.assertEqual(B.checked_motion(c,real_relative_check),['measured'])
            self.assertEqual(c._c['verified_motion_sha'],sha(json.dumps(rebound,sort_keys=True).encode()))
            sk.write_text('{"changed":true}')
            rebound,_,lost=B.movement_of(c,motion)
            self.assertEqual(lost,['hero']); self.assertNotIn('path',rebound['skeletons']['hero'])
            self.assertNotIn('verified_motion_sha',c._c)
            motion.write_text('{}')
            with self.assertRaises(ValueError):B.movement_of(c,motion)

    def test_06_actual_kernel_with_registered_relative_rig(self):
        # No video, only an actual numeric guard fixture, live manifest and
        # actual strict temporal checker. Raw path is deliberately unusable.
        from f6_motion import numeric_skeleton,fixture,S
        from manifest import Manifest
        import gateset
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder); rig=Path(numeric_skeleton(base,'tall'))
            _,_,stage=fixture(0); motion,ref=S.solve(stage,{'tall':str(rig)})
            self.assertIsNotNone(motion,ref)
            who=next(iter(motion['skeletons']));motion['skeletons'][who]['path']='/untrusted/producer/skeleton.json'
            mpath=base/'motion.json';mpath.write_text(S.text(motion))
            man=Manifest(base/'manifest.json',project='relative-rig-test')
            man.register('rig','skeleton',rig.name);man.register('movement','motion',mpath.name,parents=['rig'],draft=True)
            c=gateset.Ctx(base,{},mpath,m=man,id='movement')
            F=B.g_temporal(c)
            self.assertFalse([x for x in F if x['rule']=='TMP-03' and x['verdict']=='FAIL'],F)
            self.assertTrue(any(x['rule']=='TMP-03' and x['verdict']=='PASS' for x in F),F)
            self.assertIn('verified_motion_sha',c._c)
            self.assertIn('/untrusted/producer/skeleton.json',mpath.read_text())
            def changes_parent(data,temp):
                rig.write_text('{}');return []
            with self.assertRaises(ValueError):B.checked_motion(c,changes_parent)
            self.assertNotIn('verified_motion_sha',c._c)


if __name__=='__main__':unittest.main(verbosity=2)
