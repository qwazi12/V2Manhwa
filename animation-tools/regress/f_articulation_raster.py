"""Numeric calibration/depth and media authorization boundary only. No raster IO."""
import sys,unittest,math
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'character'),str(R/'regress')]
from assets import articulation_raster as A
class Tests(unittest.TestCase):
    def test_similarity_exact(self):
        src=[[0,0],[0,10],[4,5]];angle=.25;M=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]])*2;t=np.array([5,3]);target=np.array(src)@M.T+t;got=A.fit_similarity(src,target);self.assertTrue(np.allclose(got,np.column_stack((M,t))))
    def test_mirror_and_stretch(self):
        src=[[0,0],[0,10],[4,5]]
        for dst in ([[-x,y] for x,y in src],[[x,y*2] for x,y in src],[[0,0],[0,0],[0,0]]):
            with self.assertRaises(ValueError):A.fit_similarity(src,dst)
    def test_ray_capsule_near_surface_and_outside(self):
        o=np.array([0,0,5]);a=np.array([0,-1,0]);b=np.array([0,1,0]);d=np.array([[0,0,-1],[1,0,0],[0,0,1]],float);out=A.ray_capsule(o,d,a,b,.5);self.assertAlmostEqual(out[0],4.5);self.assertTrue(np.isinf(out[1:] ).all())
        o=np.array([0,3,0]);d=np.array([[0,-1,0],[0,1,0]],float);out=A.ray_capsule(o,d,a,b,.5);self.assertAlmostEqual(out[0],1.5);self.assertTrue(np.isinf(out[1]))
    def test_calibration_unmodeled_or_wrong_source(self):
        src=dict(art={'id':'c','sha256':'1'*64},role='component-body:Lupperarm:front',geometry=dict(frame='Lshoulder',a=[0,0,0],b=[0,.2,0],radius=.03),anchor_xy=[40,20]);d=dict(format=A.CAL_RULE,component=src['art'],role=src['role'],geometry=src['geometry'],view_local=[0,0,1],source_xy=[[40,20],[40,100],[52,60]],canvas=[128,128],independent_method='fixture numeric metadata only');self.assertEqual(A.calibration_shape(d,src),d)
        for bad in (dict(d,role='other'),dict(d,source_xy=[[90,90],[40,100],[52,60]]),dict(d,view_local=[0,1,0]),dict(d,geometry={'anchor':'neck'})):
            with self.assertRaises(ValueError):A.calibration_shape(bad,src)
    def test_native_pose_projection_no_nearest_view(self):
        from f_rig_successors import Tests as fixture
        from assets import rig_successors as RS
        from character import skeleton as SK,common as CM
        S,K,sp,kp=fixture().args();q=RS.work_orders(S,K,sp,kp)['items'][0];geom=K['parts']['Lupperarm'];p,m=SK.Skeleton(K).fk(q['pose'],frames=True);origin=p[geom['frame']];rot=m[geom['frame']];cam=CM.Camera(q['camera']);mid=(np.asarray(geom['a'])+np.asarray(geom['b']))/2;view=A.unit(rot.T@(cam.eye-(origin+rot@mid)));triple=A.native_triple(geom,view);xy=[cam.project(origin+rot@x)[0].tolist() for x in triple];src=dict(art={'id':'calibrated','sha256':'1'*64},role='component-body:Lupperarm:front',geometry=geom,anchor_xy=xy[0]);c=dict(format=A.CAL_RULE,component=src['art'],role=src['role'],geometry=geom,view_local=view.tolist(),source_xy=xy,canvas=[q['camera']['width'],q['camera']['height']],independent_method='numeric self-projection fixture, never actual observed art')
        answer=A.projection(K,q,src,c);self.assertTrue(np.allclose(answer['matrix'],[[1,0,0],[0,1,0]]));bad=dict(c,view_local=(-view).tolist())
        with self.assertRaisesRegex(ValueError,'actual local view'):A.projection(K,q,src,bad)
    def test_media_requires_signed_scope(self):
        for m in (A.LAYER_MODE,A.PICTURE_MODE,A.MASK_MODE):
            with self.assertRaises(ValueError):A.stage(None,None,None,[],[],None,{},mode=m,approved_media=False,code_only=False)
            with self.assertRaisesRegex(ValueError,'authorized current stage'):A.stage(None,None,None,[],[],None,{},mode=m,approved_media=True,code_only=False)
if __name__=='__main__':unittest.main()
