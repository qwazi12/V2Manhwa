"""Pure metric camera/triangle and metadata controls; no image or process."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates')]
from render import optical_metric_proof as M
from studio import run as RUN,registry as REG,policy as PL,gateset as GS
def pin(i):return dict(id=i,kind='optical-calibrated-pose-view',version=1,fp='a'*64,sha256='b'*64)
def camera(x=0,y=0):
    A=np.array([[10.,0,10.],[0,10.,10.],[0,0,1.]])
    return np.c_[A,-A@np.array([x,y,0.])]
def sample(box=False):
    if box:
        v=np.array([[-.6,-.4,3.],[.8,-.4,3.],[.8,.65,3.],[-.6,.65,3.],[-.6,-.4,4.],[.8,-.4,4.],[.8,.65,4.],[-.6,.65,4.]])
        t=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]
    else:
        v=np.array([[-.4,-.45,3.],[.65,-.25,3.],[-.05,.65,3.],[.15,.05,4.]])
        t=[[0,2,1],[0,1,3],[1,2,3],[2,0,3]]
    cs=[camera(-.7),camera(.9,.25)]
    views=[dict(id=str(i),source=pin('view'+str(i)),matrix=c.tolist(),size=[20,20]) for i,c in enumerate(cs)]
    measurements=[]
    for j,p in enumerate(v):
        samples=[]
        for i,c in enumerate(cs):
            u=c@np.r_[p,1.];samples.append(dict(view=str(i),xy=(u[:2]/u[2]).tolist()))
        measurements.append(dict(vertex=j,samples=samples))
    return dict(vertices=v.tolist(),triangles=t,views=views,measurements=measurements)
class T(unittest.TestCase):
    def test_two_calibrated_shapes(self):
        for b in (False,True):
            d=sample(b);v,t=M.calibration(d);support,near,far,unknown=M.ray_intervals(d,camera(.05,.07),[20,20])
            self.assertTrue(support.any());self.assertTrue(np.isfinite(near).any());self.assertTrue((far[np.isfinite(far)]>near[np.isfinite(near)]).all())
            self.assertTrue(np.isnan(near[~support|unknown]).all())
    def test_bad_calibration(self):
        for fault in ('unknown','foreign','reproject','open','metric-scale','collinear'):
            d=sample()
            if fault=='unknown':d['measurements'][0]['samples']=d['measurements'][0]['samples'][:1]
            elif fault=='foreign':d['views'][0]['source']['kind']='native-preview-depth-map'
            elif fault=='reproject':d['measurements'][0]['samples'][0]['xy'][0]+=3
            elif fault=='open':d['triangles'].pop()
            elif fault=='metric-scale':d['views'][0]['matrix']=(np.array(d['views'][0]['matrix'])*2).tolist()
            else:
                d['views'][1]['matrix']=d['views'][0]['matrix'];d['measurements'][0]['samples'][1]['xy']=d['measurements'][0]['samples'][0]['xy']
                for row in d['measurements']:row['samples'][1]['xy']=row['samples'][0]['xy']
            with self.assertRaises(ValueError):M.calibration(d)
    def test_missing_observer(self):
        mask=np.array([[True,False],[True,True]])
        parts=[dict(id=M.UNITS[0],runs=[[1,True],[1,False],[2,True]]),dict(id=M.UNITS[1],role='actor'),dict(id=M.UNITS[2],verdict='COMPLETE')]
        scope=dict(source='exact');clock=dict(shot='a',frame=0,i=0,fps=24)
        witness=dict(format=M.RULES,method='calibrated-posed-surface-rays',capability='fake',scope=scope,clock=clock,observer=dict(source='observer',parts=parts))
        self.assertTrue(np.array_equal(M.parts_shape(parts,'actor',mask,[2,2]),mask))
        with patch.object(M.MA,'active'),patch.object(M.P,'safe_bytes',side_effect=AssertionError('no source media before enrolled observer')),patch.object(M.OR,'observer_process',side_effect=AssertionError('no process')):
            with self.assertRaises(M.PC.Hold):M.actual_observer(None,witness,witness['method'],scope,clock,[2,2],'actor',mask,None,{},M.N.DEPTH)
        with self.assertRaises(ValueError):M.record_shape(witness,witness['method'],{},clock,[2,2],'actor',mask)
        parts[0]['runs']=[[4,True]]
        with self.assertRaises(ValueError):M.parts_shape(parts,'actor',mask,[2,2])
    def test_no_scope_no_actual_bytes(self):
        from types import SimpleNamespace
        for kind,gate in [(M.ER.KIND,M.source_visual),(M.EV.RAW_KIND,M.raw_visual),(M.EV.OBS_KIND,M.environment_depth),(M.EV.KIND,M.environment_aggregate),(M.N.COVER,M.actor_gate),(M.N.DEPTH,M.actor_gate),(M.N.KIND,M.occlusion_gate),(M.REFERENCE,M.reference_gate)]:
            c=SimpleNamespace(id='test',m=SimpleNamespace(d={'artifacts':{'test':dict(kind=kind,version=1,fp='a'*64,sha256='b'*64)}}))
            with patch.object(M.P,'safe_bytes',side_effect=AssertionError('must not read actual media')),patch.object(M.CW,'selected_tree',side_effect=AssertionError('must not access source closure')):
                self.assertEqual(gate(c)[0]['verdict'],'NEEDS REVIEW')
    def test_gates_available_but_no_enrollment(self):
        self.assertFalse(M.CAPABILITIES);self.assertFalse(M.REFERENCE_CAPABILITIES)
        for k,g in [(M.ER.KIND,'production-visual'),(M.EV.RAW_KIND,'source-art'),(M.EV.OBS_KIND,'independent-depth'),(M.EV.KIND,'production-visual'),(M.N.COVER,'independent-observer'),(M.N.DEPTH,'independent-observer'),(M.N.KIND,'production-depth')]:
            self.assertEqual(PL.POLICY['gates'][k][g],M.RULES);self.assertTrue(GS.ROUTES[k][g])
        from render import optical_calibrated_acquisition as CA
        self.assertEqual(PL.POLICY['gates']['optical-calibrated-pose-view']['calibrated-source-acquisition'],CA.RULES);self.assertFalse(CA.CAPABILITIES)
        for r in M.REGISTRY:self.assertFalse(REG.checker_problem(r))
if __name__=='__main__':unittest.main()
