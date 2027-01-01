"""Pure numerical and metadata controls, no source art, media file or codec."""
import sys,unittest,tempfile,copy
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import native_occlusion_record as R,native_occlusion as O
from regress.native_occlusion import scene,run,actor
from finish import background_observation as V,production_cels as PC
from manifest import Manifest
from gateset import Ctx
from unittest.mock import patch
def runs(a):
    out=[]
    for v in a.ravel():
        if isinstance(v,np.generic):v=v.item()
        if out and out[-1][1]==v:out[-1][0]+=1
        else:out.append([1,v])
    return out
def obs():
    x=scene();scope=x[3]['target'];a=x[5];source=x[-2]['actor:left:torso']['source'];p=dict(id='req',kind='renderrequest',version=1,fp='1'*64,sha256='2'*64)
    common=dict(request=p,raster=dict(p,id='raster',kind='bloodshot-raster'),cel=source,rate='24',shot='b',i=1,layer='actor:left:torso',scope_sha256=R.B.digest(scope))
    cover_exp=dict(common,plan=dict(p,id='plan',kind='picture-plan'),expected_part_sha256='3'*64)
    cd=dict(format=R.COVER+'-1',**cover_exp,support_runs=runs(a['support']),source_basis='INDEPENDENT_EXPECTED_SUPPORT',reviewer=None)
    exp=dict(common,coverage=dict(p,id='cover',kind=R.COVER))
    near=np.empty(a['near'].shape,object);far=near.copy()
    near[:]=None;far[:]=None;m=a['support'];near[m]=a['near'][m];far[m]=a['far'][m]
    dd=dict(format=R.DEPTH+'-1',**exp,observed_alpha_known_runs=runs(a['alpha_known']),near_runs=runs(near),far_runs=runs(far),observer=None,metric_depth_witness=None)
    return x,scope,a,source,cover_exp,cd,exp,dd
class Test(unittest.TestCase):
    def test_declared_numeric(self):
        x,scope,a,s,expected,cd,exp,dd=obs();mask=R.coverage(cd,expected,a['support'].shape)
        result=R.actor_measure(dd,exp,mask,a['rgba'],s,scope)
        self.assertEqual(result['receipt'],x[-1]['actor:left:torso']['receipt'])
        with self.assertRaises(PC.Hold):R.checked_review(None,cd,cd['raster'])
    def test_candidate_self_support(self):
        x,scope,a,s,expected,cd,exp,dd=obs();cd['source_basis']='CANDIDATE_ALPHA'
        with self.assertRaisesRegex(PC.Invalid,'cannot establish'):R.coverage(cd,expected,a['support'].shape)
    def test_stale_scope(self):
        x,scope,a,s,expected,cd,exp,dd=obs();cd['scope_sha256']='4'*64
        with self.assertRaisesRegex(PC.Invalid,'scope differs'):R.coverage(cd,expected,a['support'].shape)
    def test_alpha_unknown(self):
        x,scope,a,s,expected,cd,exp,dd=obs()
        dd['observed_alpha_known_runs']=[[a['support'].size,False]]
        with self.assertRaises(PC.Hold):R.actor_measure(dd,exp,a['support'],a['rgba'],s,scope)
    def test_fake_depth_witness(self):
        x,scope,a,s,expected,cd,exp,dd=obs();dd['metric_depth_witness']={'approved':True}
        with self.assertRaisesRegex(PC.Invalid,'cannot self-certify'):R.actor_measure(dd,exp,a['support'],a['rgba'],s,scope)
    def test_source_swap(self):
        x,scope,a,s,expected,cd,exp,dd=obs();dd['cel']=dict(s,id='other')
        with self.assertRaisesRegex(PC.Invalid,'scope differs'):R.actor_measure(dd,exp,a['support'],a['rgba'],s,scope)
    def test_complete_mask(self):
        with self.assertRaisesRegex(PC.Invalid,'incomplete'):R.binary([[2,False]],(2,2))
    def test_distinct_rank_passes(self):
        for depth in [(2.,2.1),(4.,4.1),(2.9,3.1)]:
            x=scene(depth=depth,alpha=128);result=run(x)
            L,g,ls,out,m,a,req,observations=x;layers={**O.env_layers(g,ls),'actor:left:torso':a}
            passes,owners=R.depth_passes(layers,result)
            self.assertTrue(passes)
            for p,o in zip(passes,owners):self.assertTrue(np.all((o>=0)==(p[:,:,3]>0)))
            if depth==(2.9,3.1):self.assertFalse(any(p[m].any() for p in passes))
    def test_unresolved_export_refused(self):
        with patch.object(R,'recipe',return_value=({'holds':['independent depth missing'],'unresolved_pixels':0},[],[])):
            with self.assertRaises(PC.Hold):R.export_passes(None)
    def support_missing(self,kind,gate,rule):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=Manifest(root/'manifest.json',project='original');p=root/'obs.json';p.write_text('{}');m.register('obs',kind,'obs.json')
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='obs')
            f=gate(c);self.assertEqual(f[0]['rule'],rule);self.assertEqual(f[0]['verdict'],'FAIL')
    def test_coverage_gate_missing(self):self.support_missing(R.COVER,R.coverage_gate,R.COVER_RULE)
    def test_depth_gate_missing(self):self.support_missing(R.DEPTH,R.depth_gate,R.DEPTH_RULE)
    def test_registered_missing(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);m=Manifest(root/'manifest.json',project='original');p=root/'obs.json';p.write_text('{}');m.register('obs',R.KIND,'obs.json')
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='obs')
            with patch.object(R.RPV,'decode_image',side_effect=AssertionError('must not decode')):
                f=R.gate(c)
            self.assertEqual(f[0]['verdict'],'FAIL');self.assertIn('exact selected',f[0]['observed'])
if __name__=='__main__':unittest.main()
