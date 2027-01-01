"""Actual manifest provenance checks, only numeric and JSON metadata.
No generated art, observer enrollment, or production signatures.
"""
import json,sys,tempfile,unittest,copy
from unittest.mock import patch
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
import gateset as GS
from manifest import Manifest,sha
import bodies as B
from f6_motion import numeric_skeleton,fixture,S
import skeleton as SK
from character import fixture as F

class Controls(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name).resolve();self.m=Manifest(self.p/'manifest.json',project='numeric-binding')
    def put(self,i,k,d,parents=(),**kw):
        p=self.p/(i+'.json');p.write_text(json.dumps(d,sort_keys=True));self.m.register(i,k,p.name,parents=parents,draft=True,**kw);return p
    def ctx(self,i):return GS.Ctx(self.p,{},self.m.file(i),m=self.m,id=i)
    def assert_rule(self,F,r,v):
        self.assertTrue(any(x['rule']==r and x['verdict']==v for x in F),F)
    def test_sheet_exact_registered(self):
        b=F.BODIES['tall'];s=dict(character='fixture-tall',id='fixture-sheet',version=1,fixture=True,height=b['height'],offsets=F.offsets(b),widths=F.widths(b))
        p=self.put('sheet','character-sheet',s)
        rig=SK.build(s,sha(p));self.put('rig','skeleton',rig,['sheet'])
        self.assert_rule(B.skeleton(self.ctx('rig')),'BND-01','PASS')
    def test_sheet_foreign_or_guard_only(self):
        b=F.BODIES['tall'];s=dict(character='fixture-tall',id='fixture-sheet',version=1,fixture=True,height=b['height'],offsets=F.offsets(b),widths=F.widths(b))
        p=self.put('sheet','character-sheet',s);rig=SK.build(s,sha(p))
        self.put('other','character-sheet',dict(s,version=2))
        self.put('rig','skeleton',rig,['other'],guard_parents=['sheet'])
        self.assert_rule(B.skeleton(self.ctx('rig')),'BND-01','FAIL')
    def test_duplicate_sheet_alias_refused(self):
        b=F.BODIES['tall'];s=dict(character='fixture-tall',id='fixture-sheet',version=1,fixture=True,height=b['height'],offsets=F.offsets(b),widths=F.widths(b))
        p=self.put('sheet','character-sheet',s);self.put('alias','character-sheet',s)
        self.put('rig','skeleton',SK.build(s,sha(p)),['sheet','alias'])
        self.assert_rule(B.skeleton(self.ctx('rig')),'BND-01','FAIL')
    def motion(self):
        rig=Path(numeric_skeleton(self.p,'tall'));self.m.register('rig','skeleton',rig.name,draft=True)
        _,_,stage=fixture(0);motion,report=S.solve(stage,{'tall':str(rig)});self.assertIsNotNone(motion,report);return motion
    def test_native_motion_exact_rig_and_basis(self):
        m=self.motion();self.put('motion','motion',m,['rig']);f=B.bound(self.ctx('motion'))
        self.assert_rule(f,'BND-02','PASS');self.assert_rule(f,'BND-04','PASS')
        self.assert_rule(f,'BND-03','NEEDS REVIEW') # no actual approved articulation
    def test_foreign_guard_rig_and_left_handed(self):
        m=self.motion();m['basis']='lh-yup-m';self.put('motion','motion',m,guard_parents=['rig']);f=B.bound(self.ctx('motion'))
        self.assert_rule(f,'BND-02','FAIL');self.assert_rule(f,'BND-04','FAIL')
    def test_duplicate_rig_alias_refused(self):
        m=self.motion();self.m.register('alias','skeleton',self.m.file('rig').name,draft=True)
        self.put('motion','motion',m,['rig','alias']);f=B.bound(self.ctx('motion'))
        self.assert_rule(f,'BND-02','FAIL')
    def test_alias_articulation_does_not_authorize_rig(self):
        m=self.motion();self.m.register('alias','skeleton',self.m.file('rig').name,draft=True)
        self.put('articulation','articulation',{'format':'articulation-1'},['alias'])
        self.put('motion','motion',m,['rig','articulation']);c=self.ctx('motion')
        # Negative contract control only: even a hypothetical fresh approval
        # of another rig identity cannot grant this selected rig readiness.
        # No manifest PASS, no live observer, no actual art.
        with patch.object(c,'found',return_value='PASS'):
            f=B.bound(c)
        self.assert_rule(f,'BND-02','PASS')
        self.assert_rule(f,'BND-03','NEEDS REVIEW')
        self.assertTrue(all(x['evidence']['kind']=='declared' for x in f if x['rule']=='BND-03'))
    def test_exact_selected_articulation_conditional_binding(self):
        # Numeric scope only: two real source-native morphologies. Art is
        # inert metadata; simulate solely the upstream fresh gate predicate,
        # never record an art PASS or claim 45 independently observed poses.
        for k,name in enumerate(('tall','small')):
            rig=Path(numeric_skeleton(self.p,name));rid=f'rig-{k}';aid=f'art-{k}';mid=f'motion-{k}'
            self.m.register(rid,'skeleton',rig.name,draft=True)
            _,_,stage=fixture(k);motion,report=S.solve(stage,{name:str(rig)});self.assertIsNotNone(motion,report)
            self.put(aid,'articulation',{'format':'articulation-1','fixture':'structural conditional control only'},[rid])
            self.put(mid,'motion',motion,[rid,aid]);c=self.ctx(mid)
            with patch.object(c,'found',side_effect=lambda i,g:'PASS' if (i,g)==(aid,'articulation') else None):
                f=B.bound(c)
            for r in ('BND-02','BND-03'):
                rows=[x for x in f if x['rule']==r];self.assertEqual(len(rows),len(motion['skeletons']));self.assertTrue(all(x['verdict']=='PASS' and x['units']==[[0,motion['samples_n']-1]] for x in rows))
            f=B.bound(c);self.assert_rule(f,'BND-03','NEEDS REVIEW')
            # Same bytes/identity is insufficient if the exact articulation
            # enters only as a guard rather than a selected direct motion role.
            self.put(mid,'motion',motion,[rid],guard_parents=[aid]);c=self.ctx(mid)
            with patch.object(c,'found',return_value='PASS'):
                self.assert_rule(B.bound(c),'BND-03','NEEDS REVIEW')
    def test_missing_actual_drawings_unwaivable(self):
        self.put('draw','drawings',dict(format='drawings-1',frames=[]))
        f=B.drawings(self.ctx('draw'));self.assert_rule(f,'BND-05','FAIL')
        self.assertTrue(f[0]['missing'])
    def test_exact_layer_metadata_and_foreign_layer_scope(self):
        # JSON sentinels test only layer identity, never art approval/pixels.
        self.put('left','cel',{},draws=dict(actor='ada',side='L',part='hand'))
        self.put('right','cel',{},draws=dict(actor='ada',side='R',part='hand'))
        self.put('pictures','rendered',{},['left','right'])
        a=self.m.d['artifacts']['left'];pin=dict(id='left',version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])
        ev=dict(shot='s',frame=0,bound_to=dict(layers=[pin]),expected=dict(parts=[dict(id='hand',actor='ada',side='L',name='hand')]),observed=dict(parts=[dict(id='hand',layer='left')]))
        self.assert_rule(B.layer_lines(self.ctx('pictures'),[ev]),'BND-06','PASS')
        bad=copy.deepcopy(ev);bad['observed']['parts'][0]['layer']='right'
        self.assert_rule(B.layer_lines(self.ctx('pictures'),[bad]),'BND-06','FAIL')
        bad=copy.deepcopy(ev);bad['bound_to']['layers'][0]['version']+=1
        self.assert_rule(B.layer_lines(self.ctx('pictures'),[bad]),'BND-06','FAIL')

if __name__=='__main__':unittest.main(verbosity=2)
