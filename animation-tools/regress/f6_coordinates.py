"""Offline synthetic regression tests against actual pinned legacy and RH code.

Run: python3 regress/f6_coordinates.py from animation-tools/. No rendering,
source art, provider requests, workspace writes or native time resampling.
"""
import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
for folder in ('grey3d', 'character'):
    sys.path.insert(0, str(ROOT / folder))

import cam
import figure
import skeleton
import common as character_common
import motion3_coordinates as C


def rotate(axis, angle):
    """Independent Rodrigues formula for a proper active world rotation."""
    n = np.asarray(axis, dtype=float)
    n /= np.linalg.norm(n)
    t = math.radians(angle)
    x, y, z = n
    skew = np.array([[0., -z, y], [z, 0., -x], [-y, x, 0.]])
    return np.eye(3) * math.cos(t) + np.outer(n, n) * (1-math.cos(t)) + skew * math.sin(t)


class F6Coordinates(unittest.TestCase):
    def close(self, a, b, atol=1e-9):
        np.testing.assert_allclose(a, b, rtol=1e-10, atol=atol)

    def test_01_basis_is_reflection_not_rotation(self):
        self.close(C.B, np.diag([1, 1, -1]))
        self.close(C.B.T @ C.B, np.eye(3))
        self.assertEqual(np.linalg.det(C.B), -1)
        self.assertEqual(C.MOTION3_BASIS, 'rh-yup-m')

    def test_02_coordinates_explicit_metres_no_scale_or_translation(self):
        p = [1.25, -2.4, 3.8]
        self.close(C.legacy_position(p), [1.25, -2.4, -3.8])
        self.close(C.legacy_position([0, 0, 0]), np.zeros(3))
        self.close(C.legacy_position(C.legacy_position(p)), p)
        self.assertEqual(p, [1.25, -2.4, 3.8])

    def test_03_vectors_keep_magnitude_and_dot_products(self):
        a, b = [1.25, 3.25, -2.5], [-7.5, 2.0, 6.25]
        self.assertAlmostEqual(np.dot(a,b), np.dot(C.legacy_vector(a), C.legacy_vector(b)))
        self.assertAlmostEqual(np.linalg.norm(a), np.linalg.norm(C.legacy_direction(a)))
        self.close(C.legacy_vector([0,0,0]), [0,0,0])

    def test_04_cross_product_uses_axial_not_polar_conversion(self):
        a, b = [1.2, 4.0, -2.6], [3.9, 1.25, 1.7]
        cross = np.cross(a,b)
        self.close(np.cross(C.legacy_vector(a), C.legacy_vector(b)), C.legacy_axial_vector(cross))
        self.close(C.legacy_axial_vector(cross), -C.legacy_vector(cross))
        self.assertFalse(np.allclose(C.legacy_vector(cross), C.legacy_axial_vector(cross)))

    def test_05_yaw_matches_actual_legacy_figure_and_rh_skeleton(self):
        for yaw in [-720,-181,-135,-90,-45,0,30,90,135,180,270,360,725.5]:
            with self.subTest(yaw=yaw):
                f, right = figure.fr(yaw)
                R = skeleton.root_matrix(C.legacy_yaw(yaw))
                self.close(R @ [0.,0.,1.], C.legacy_direction(f))
                self.close(R @ [-1.,0.,0.], C.legacy_direction(right))
                self.close(R @ [1.,0.,0.], -C.legacy_direction(right))
                self.assertAlmostEqual(np.linalg.det(R), 1.)

    def test_06_yaw_not_wrapped_at_cut(self):
        self.assertEqual(C.legacy_yaw(270), 360)
        self.assertAlmostEqual(C.legacy_yaw(271.)-C.legacy_yaw(269.),2.)

    def test_07_conjugation_preserves_rotation_and_vector_action(self):
        p = np.array([2.3, -4.5, .8])
        for axis, angle in [([1,0,0],50),([0,1,0],120),([0,0,1],180),([1,2,3],72.5)]:
            R = rotate(axis,angle)
            M = C.legacy_rotation_operator(R)
            self.close(M @ C.legacy_vector(p), C.legacy_vector(R @ p))
            self.close(M.T @ M, np.eye(3))
            self.assertAlmostEqual(np.linalg.det(M),1.)
            self.close(C.legacy_rotation_operator(M),R)
            q = skeleton.to_quaternion(M)
            self.close(skeleton.from_quaternion(q),M)

    def test_08_winding_reflects_and_outward_normal_is_polar(self):
        # Elevation and depth are both nonzero; rotate to an arbitrary plane.
        source = np.array([[0,0,0],[0,0,1],[2,0,1],[2,0,0]],dtype=float)
        R = rotate([1,1,2],43)
        points = source @ R.T + [1.4,3.2,-4.8]
        normal = R @ [0,1,0]
        poly,n = C.legacy_oriented_patch(points,normal)
        self.close(poly, points[[0,3,2,1]] @ C.B)
        self.close(n, C.legacy_vector(normal))
        self.assertGreater(np.cross(poly[1]-poly[0],poly[2]-poly[0]) @ n,0.)
        self.assertLess(np.cross(C.legacy_position(points[1])-poly[0], C.legacy_position(points[2])-poly[0]) @ n,0.)
        self.close(C.legacy_oriented_patch(poly,n)[0],points)
        self.close(C.legacy_oriented_patch(poly,n)[1],normal)

    def test_09_triangle_patch_preserves_area(self):
        source = np.array([[0,0,0],[1,0,0],[0,1,0]],dtype=float)
        out,n = C.legacy_oriented_patch(source,[0,0,1])
        self.assertAlmostEqual(np.linalg.norm(np.cross(out[1]-out[0],out[2]-out[0])),1.)
        self.assertGreater(np.cross(out[1]-out[0],out[2]-out[0]) @ n,0.)

    def test_10_camera_parameter_conversion(self):
        params = C.legacy_camera([1,2,3],[2,4,7],70,12,1280,720)
        self.assertEqual(params,dict(eye=[1.,2.,-3.],look=[2.,4.,-7.],fov=70.,roll=-12.,width=1280,height=720))

    def test_11_projection_actual_old_and_new_camera_equivalence(self):
        cameras=[
            ([0,0,-5],[0,0,0],60,0,1280,720),
            ([2,3,-5],[-.5,1,4],55,30,1920,1080),
            ([-3.4,4.8,8.5],[2.1,-1.2,4.8],87,-47,1080,1920),
            ([4,-1,2],[0,7,1],33,115,1001,577),
            ([0,10,1],[0,1,0],15,180,1920,1080)]
        for eye,look,fov,roll,W,H in cameras:
            with self.subTest(eye=eye,roll=roll):
                e,l=np.array(eye,dtype=float),np.array(look,dtype=float)
                f=(l-e)/np.linalg.norm(l-e)
                right=np.cross([0,1,0],f);right/=np.linalg.norm(right)
                up=np.cross(f,right)
                P=C.legacy_camera_projection(e,l,fov,roll,W,H)
                reference=character_common.look_at(**C.legacy_camera(e,l,fov,roll,W,H))
                self.close(P['matrix'],reference['matrix'],atol=1e-7)
                camera=character_common.Camera(P)
                self.assertFalse(camera.mirrored)
                self.close(camera.eye,C.legacy_position(e))
                self.close(camera.forward,C.legacy_direction(f))
                for depth,x,y in [(1.,.3,.4),(2.,-.2,1.3),(4.5,0,0),(10,5,-2),(0.1,-.04,.06)]:
                    p=e+f*depth+right*x+up*y
                    xy,k=cam.project(e,l,fov,roll,p,W,H)
                    converted_xy,converted_k=camera.project(C.legacy_position(p))
                    self.close(converted_xy,xy,atol=1e-7)
                    self.assertAlmostEqual(converted_k,k,places=7)

    def test_12_wrong_roll_sign_is_rejected_by_independent_projection(self):
        e,l=np.array([1.,2.,-3.]),np.array([0.,.5,4.])
        p=np.array([1.25,1.,3.])
        ref,_=cam.project(e,l,70,32,p,1280,720)
        good=C.legacy_camera(e,l,70,32,1280,720)
        wrong={**good,'roll':32.}
        result,_=character_common.Camera(character_common.look_at(**wrong)).project(C.legacy_position(p))
        self.assertGreater(np.linalg.norm(ref-result),10.)

    def test_13_wrong_unreflected_camera_is_not_equivalent(self):
        e,l=np.array([0.,1.,-5.]),np.array([0.,1.,0.])
        p=np.array([.65,1.5,2.])
        ref,_=cam.project(e,l,63,0,p,1280,720)
        result,_=character_common.Camera(character_common.look_at(eye=e,look=l,fov=63,width=1280,height=720)).project(p)
        self.assertGreater(np.linalg.norm(ref-result),10.)

    def test_14_invalid_numeric_and_shape_are_rejected(self):
        for bad in [[1,2],[1,2,3,4],[[1,2,3]],['1',2,3],[True,2,3],[np.bool_(False),1,2],[1,float('nan'),3],[1,float('inf'),3],[1,complex(2,1),3],None,{'x':1,'y':2,'z':3}]:
            with self.subTest(bad=bad):
                for func in (C.legacy_position,C.legacy_vector,C.legacy_direction,C.legacy_axial_vector):
                    with self.assertRaises(ValueError):
                        func(bad)
        for bad in [True,'90',float('nan'),float('inf'),[],None]:
            with self.assertRaises(ValueError):
                C.legacy_yaw(bad)
        with self.assertRaises(ValueError):
            C.legacy_direction([0,0,0])

    def test_15_invalid_rotation_is_not_fixed_or_silently_reflected(self):
        bads=[C.B, np.diag([1.,1.,1.01]), np.zeros((3,3)),np.ones((3,3)),
              np.array([[1,.1,0],[0,1,0],[0,0,1]]),np.eye(4),
              [[1,0,0],[0,float('nan'),0],[0,0,1]],
              [[True,0,0],[0,1,0],[0,0,1]]]
        for bad in bads:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    C.legacy_rotation_operator(bad)

    def test_16_invalid_patch_geometry_cannot_be_repaired(self):
        good=[[0,0,0],[1,0,0],[1,1,0],[0,1,0]]
        bads=[(good,[0,0,-1]),(good,[0,0,2]),
              (good[:2],[0,0,1]),(good[:3]+[good[0]],[0,0,1]),
              ([[0,0,0],[1,0,0],[2,0,0]],[0,0,1]),
              ([[0,0,0],[1,0,0],[1,1,.1],[0,1,0]],[0,0,1]),
              ([[0,0,0],[1,0,0],[.3,.3,0],[1,1,0],[0,1,0]],[0,0,1]),
              ([good[i] for i in [0,2,1,3]],[0,0,1]),
              (good,[0,0,float('nan')])]
        for poly,n in bads:
            with self.subTest(poly=poly,n=n):
                with self.assertRaises(ValueError):
                    C.legacy_oriented_patch(poly,n)

    def test_17_invalid_camera_inputs_do_not_become_fake_defaults(self):
        good=dict(eye=[0.,1.,-3.],look=[0.,1.,0.],fov=60.,roll=0.,width=1280,height=720)
        changes=[
            dict(look=good['eye']),dict(look=[0,2,-3]),dict(look=[0,0,-3]),
            dict(look=[0,2,-3+1e-15]),dict(look=[0,1]),dict(eye=[0,1,float('nan')]),
            dict(fov=0),dict(fov=180),dict(fov=-1),dict(fov=float('inf')),
            dict(roll='45'),dict(roll=True),dict(width=0),dict(width=-5),dict(width=12.5),
            dict(width=True),dict(height='720'),dict(height=0)]
        for change in changes:
            with self.subTest(change=change):
                for f in (C.legacy_camera,C.legacy_camera_projection):
                    with self.assertRaises(ValueError):
                        f(**{**good,**change})

    def test_18_degenerate_projection_range_fails(self):
        good=dict(eye=[0.,1.,-3.],look=[0.,1.,0.],fov=60.,roll=0.,width=1280,height=720)
        for changes in (dict(fov=1e-320),dict(eye=[1e308,1e308,1e308],look=[-1e308,0,0]),dict(width=10**500)):
            with self.subTest(changes=changes):
                with self.assertRaises(ValueError):
                    C.legacy_camera_projection(**{**good,**changes})

    def test_19_extreme_fov_is_not_usable_camera(self):
        control=dict(eye=[0,0,0],look=[1,1,1],fov=60.,roll=-90.,width=100,height=1000)
        spec=C.legacy_camera_projection(**control)
        native=character_common.Camera(spec)
        self.assertFalse(native.mirrored)
        self.assertAlmostEqual(native.focal,100/2/math.tan(math.radians(60)/2))
        self.close(native.project(C.legacy_position(control['look']))[0],[50,500])
        for fov in (math.nextafter(180.,0.),1e-160):
            with self.subTest(fov=fov):
                for func in (C.legacy_camera,C.legacy_camera_projection):
                    with self.assertRaises(ValueError):
                        func(**{**control,'fov':fov})

    def test_20_extreme_translation_is_not_silently_accepted(self):
        control=dict(eye=[0,0,0],look=[1,1,1],fov=70.,roll=23.,width=1920,height=1080)
        P=C.legacy_camera_projection(**control)
        self.close(character_common.Camera(P).project(C.legacy_position(control['look']))[0],[960,540])
        # Moderate authored metric translation is not forbidden.
        translated={**control,'eye':[1000]*3,'look':[1001]*3}
        T=C.legacy_camera_projection(**translated)
        self.close(character_common.Camera(T).project(C.legacy_position(translated['look']))[0],[960,540],atol=1e-7)
        bad={**control,'eye':[10**14]*3,'look':[10**14+1]*3}
        for func in (C.legacy_camera,C.legacy_camera_projection):
            with self.assertRaises(ValueError):
                func(**bad)

    def test_21_extreme_yaw_cannot_preserve_offset_or_basis(self):
        self.assertEqual(C.legacy_yaw(270),360)
        self.assertEqual(C.legacy_yaw(-450),-360)
        for yaw in (10**18,-10**18,10**12):
            with self.subTest(yaw=yaw),self.assertRaises(ValueError):
                C.legacy_yaw(yaw)

if __name__ == '__main__':
    unittest.main(verbosity=2)
