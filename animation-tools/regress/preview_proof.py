"""Data/metadata controls only. No PNG generation, Blender or FFmpeg.
Numeric native guide fixture and disposable TEST owner key are reused.
"""
import copy,sys,unittest
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT/'finish')]
import render  # explicit root package; base bare import collides with legacy grey3d/render.py
from finish import native_guides as LibraryGuide
sys.modules['native_guides']=LibraryGuide
# Load fixture under an unambiguous alias, then old test helper's bare
# fixture import temporarily; policy already imported actual guide library.
import importlib.util
import gateset as _gs
spec=importlib.util.spec_from_file_location('fixture_native_guides',ROOT/'regress/native_guides.py')
FixtureGuide=importlib.util.module_from_spec(spec);spec.loader.exec_module(FixtureGuide)
sys.modules['native_guides']=FixtureGuide
try:
    import blender_preview_worker as F
finally:sys.modules['native_guides']=LibraryGuide
from motion import preview_proof as P
from motion import blender_preview_worker as BP
from manifest import reviewable
from grey3d.motion3_clock import MotionClock
import gateset as GS

class Tests(unittest.TestCase):
    def test_guarded_diagnostic_closure_not_role(self):
        import tempfile
        from manifest import Manifest
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=Manifest(p/'manifest.json','guarded')
            for id,kind,body in [('selected','data','{}'),('guard','report','{"format":"private-grey-preview-receipt-1"}')]:
                f=p/(id+'.json');f.write_text(body);m.register(id,kind,f.name,draft=True)
            f=p/'proof.json';f.write_text('{}');m.register('proof',P.PROOF_KIND,f.name,parents=['selected'],guard_parents=['guard'],draft=True)
            c=GS.Ctx(ROOT,{},f,m=m,id='proof');live,a,tree,parents=P.typed_parents(c,P.PROOF_KIND)
            self.assertEqual(parents,['selected']);self.assertEqual(set(tree),{'selected','guard','proof'})
            with self.assertRaises(ValueError):P.pick(live,parents,'report',P.RECEIPT)
            P.unchanged(live,tree)
            g=p/'guard.json';orig=g.read_text();g.write_text('{}');m.register('guard','report',g.name,draft=True)
            g.write_text(orig);m.register('guard','report',g.name,draft=True)
            with self.assertRaises(ValueError):P.unchanged(live,tree)
            with self.assertRaises(ValueError):P.typed_parents(c,P.PROOF_KIND)
    def test_exact_live_guide_coverage(self):
        row=dict(rule='NGD-01',entity='guides',verdict='PASS',units=[0,4,10],missing=[],evidence=dict(kind='measured'))
        self.assertTrue(P.exact_guide_witness([row],'guides',[0,4,10]))
        for key,val in [('units',[0,4]),('entity','other'),('evidence',dict(kind='proxy')),('missing',[10]),('verdict','FAIL')]:
            self.assertFalse(P.exact_guide_witness([dict(row,**{key:val})],'guides',[0,4,10]))
    @classmethod
    def setUpClass(cls):
        cls.fix=F.Tests('test_registered_scene');cls.fix.setUp();cls.fix.authorize()
        cls.m=cls.fix.m;cls.plan=cls.fix.plan;cls.guide=BP.read(cls.m.file('guides'));cls.scene=cls.m.d['artifacts']['preview']['sha256']
        cls.receipt=dict(format=P.RECEIPT,scene_sha256=cls.scene,authority='DRAFT_DIAGNOSTIC_NOT_OBSERVED',production_eligible=False,frames=[])
        cls.obs={}
        for f in cls.plan['frames']:
            h=P.sha(('synthetic metadata '+f['output']).encode())
            cls.receipt['frames'].append(dict(n=f['n'],i=f['i'],shot=f['shot'],file=f['output'],sha256=h))
            # In-memory array evidence only; not a PNG, no file/media creation.
            a=np.zeros((cls.plan['canvas'][1],cls.plan['canvas'][0],3),np.uint8);a[0,0,0]=f['n']+1
            cls.obs[f['output']]=dict(sha256=h,bytes=100,**P.pixel_identity(a,*cls.plan['canvas']))
    @classmethod
    def tearDownClass(cls):cls.fix.tearDown()
    def ctx(self):return self.fix.ctx()
    def test_exact_metadata(self):
        clock=MotionClock(Fraction(*self.guide['clock']['hz']),self.guide['clock']['samples_n'])
        expected=P.expected_scope(self.plan,self.guide,clock);rows=P.frame_rows(self.plan,self.receipt,self.obs,self.scene)
        self.assertEqual([r['n'] for r in rows],list(expected));self.assertTrue(all(not r['uniform'] for r in rows))
        for f,r in zip(self.plan['frames'],rows):self.assertEqual(r['source_geometry_sha256'],P.geometry_key(f))
    def test_metadata_faults(self):
        for kind in ('missing','extra','reorder','tick','shot','path','hash','decoded_shape','duplicate','foreign','float'):
            r=copy.deepcopy(self.receipt);o=copy.deepcopy(self.obs);a=r['frames']
            if kind=='missing':a.pop()
            elif kind=='extra':a.append(copy.deepcopy(a[-1]))
            elif kind=='reorder':a[0],a[1]=a[1],a[0]
            elif kind=='tick':a[0]['i']+=1
            elif kind=='shot':a[0]['shot']='other'
            elif kind=='path':a[0]['file']='../outside.png'
            elif kind=='hash':o[a[0]['file']]['sha256']='0'*64
            elif kind=='decoded_shape':o[a[0]['file']]['decoded_shape']=[1,1,3]
            elif kind=='duplicate':a[1]=copy.deepcopy(a[0])
            elif kind=='foreign':o['other.png']=copy.deepcopy(o[a[0]['file']])
            else:a[0]['i']=float(a[0]['i'])
            with self.assertRaises(P.Bad,msg=kind):P.frame_rows(self.plan,r,o,self.scene)
    def test_source_scope_and_pose(self):
        clock=MotionClock(Fraction(*self.guide['clock']['hz']),self.guide['clock']['samples_n'])
        for kind in ('tick','shot','camera','missing','foreign_rate'):
            p=copy.deepcopy(self.plan)
            if kind=='tick':p['frames'][0]['i']+=1
            elif kind=='shot':p['frames'][0]['shot']='foreign'
            elif kind=='camera':p['frames'][0]['camera']['lens_mm']*=2
            elif kind=='missing':p['frames'].pop()
            else:p['rate']=30
            with self.assertRaises(P.Bad,msg=kind):P.expected_scope(p,self.guide,clock)
        g=copy.deepcopy(self.plan['frames'][0]);g['primitives'][0]['id']+='foreign'
        self.assertNotEqual(P.geometry_key(g),P.geometry_key(self.plan['frames'][0]))
    def test_png_shape_and_rejected_invalid_bytes(self):
        w,h=16,16;a=np.zeros((h,w,4),np.uint8);a[:,:,3]=255
        self.assertTrue(P.pixel_identity(a,w,h)['uniform'])
        a[4,4,1]=1;self.assertFalse(P.pixel_identity(a,w,h)['uniform'])
        a[4,4,3]=0
        with self.assertRaises(P.Bad):P.pixel_identity(a,w,h)
        with self.assertRaises(P.Bad):P.png_chunks(b'not PNG',w,h)
        with self.assertRaises(P.Bad):P.png_chunks(b'\x89PNG\r\n\x1a\n',w,h)
    def test_fixture_owner_nonrunnable(self):
        m,d,g,v,exe=P.active_plan(self.ctx(),'preview');self.assertEqual(d,self.plan)
        with patch.object(P,'run_exact',side_effect=AssertionError('renderer invocation forbidden')) as f:
            with self.assertRaises(P.Bad):P.execute(self.ctx(),exe,authorize_media=lambda _:True)
            f.assert_not_called()
        self.assertFalse(BP.destination(m,'preview').exists())
    def test_upstream_gates_remain_review(self):
        c=self.ctx();f=P.plan_visual_gate(c)[0];self.assertEqual(f['verdict'],'NEEDS REVIEW');self.assertFalse(reviewable(f))
        gid='guides';gc=GS.Ctx(ROOT,{},self.m.file(gid),m=self.m,id=gid)
        f=P.guide_renderer_gate(gc)[0];self.assertEqual(f['verdict'],'NEEDS REVIEW');self.assertFalse(reviewable(f))
    def test_mock_supervisor_reaps_without_actual_invocation(self):
        import tempfile,signal
        class Kernel:
            def __init__(self,timeout):
                self.t=0.;self.exited=not timeout;self.reaped=False;self.events=[]
            def waitid(self,*a):return object() if self.exited else None
            def killpg(self,pid,sig):
                if sig==0:
                    if self.reaped:raise ProcessLookupError()
                    return
                self.events.append(('kill',sig));self.exited=True
            def wait(self,timeout):
                self.events.append(('wait',timeout));self.reaped=True;return 0
            @property
            def pid(self):return 43210
            def clock(self):return self.t
            def sleep(self,x):self.t+=x
        for timeout in (False,True):
            k=Kernel(timeout)
            with tempfile.TemporaryDirectory() as d,patch.object(P.subprocess,'Popen',return_value=k) as spawn,patch.object(P.os,'waitid',side_effect=k.waitid),patch.object(P.os,'killpg',side_effect=k.killpg),patch.object(P.time,'monotonic',side_effect=k.clock),patch.object(P.time,'monotonic_ns',side_effect=lambda:int(k.t*1e9)),patch.object(P.time,'sleep',side_effect=k.sleep):
                result=P.run_exact(['mock-no-actual-renderer'],.1,Path(d))
                self.assertEqual(result['exit_code'],-1 if timeout else 0);self.assertTrue(result['reaped']);self.assertTrue(k.reaped);self.assertEqual(k.events[0],('kill',signal.SIGKILL))
                self.assertTrue(spawn.call_args.kwargs['start_new_session']);self.assertFalse(spawn.call_args.kwargs['shell'])
    def test_missing_registered_media_fails(self):
        # Only JSON record assertions, no .png or video files. Such a forged
        # metadata-only receipt MUST NOT pass the actual readback gate.
        m,d,g,v,exe=P.active_plan(self.ctx(),'preview')
        dest=BP.destination(m,'preview');folder=dest/'frames';folder.mkdir(parents=True)
        rp=folder/'receipt.json';rp.write_bytes(BP.canon(self.receipt));m.register('preview-receipt','report',str(rp.relative_to(m.root)),parents=['preview'],draft=True)
        rows=P.frame_rows(d,self.receipt,self.obs,self.scene);e=P.exposure_summary(m,'preview',d,v,exe,self.receipt,rows,1,2)
        # Pure structural contract exact backend/owner/clock/geometry; no
        # current supervised witness and no actual images.
        P.execution_scope(m,'preview',d,self.receipt,rows,v,exe,e)
        for key,value in [('backend',{'path':'foreign','sha256':'0'*64}),('worker_sha256','0'*64),('owner_decision_sha256','0'*64),('argv_sha256','0'*64),('reaped',False)]:
            bad=copy.deepcopy(e);bad[key]=value
            with self.assertRaises(P.Bad,msg=key):P.execution_scope(m,'preview',d,self.receipt,rows,v,exe,bad)
        ep=self.fix.base/'preview-execution.json';ep.write_bytes(BP.canon(e));m.register('preview-execution','report',ep.name,parents=['preview','preview-receipt'],draft=True)
        f=self.fix.base/'preview-proof.json';f.write_text('{}');m.register('preview-proof',P.PROOF_KIND,f.name,parents=['preview','preview-receipt','preview-execution'],draft=True)
        gc=GS.Ctx(ROOT,{},m.file('preview-proof'),m=m,id='preview-proof')
        result=P.gate(gc);self.assertEqual(result[0]['verdict'],'FAIL')
        self.assertFalse(P.SEEN_EXEC)
        self.assertFalse(any(x.suffix=='.png' for x in dest.rglob('*')))
        # Remove only the test-created JSON directory; fixture still handles
        # its own entire temp folder.
        rp.unlink();folder.rmdir();dest.rmdir()
        self.m._load()
if __name__=='__main__':unittest.main(verbosity=2)
