"""Explicit compatibility boundary, legacy grey3d world -> motion-3 RH Y-up metres.

The old figure.py says x screen right, y up, z away; figure.fr(yaw) returns
(cos yaw, 0, sin yaw) and (sin yaw, 0, -cos yaw) [forward, anatomical right].
The new character/skeleton.py defines yaw 0 toward +z and positive yaw toward
the character's left. We select one reflected world basis B=diag(1,1,-1):
positions/polar vectors p'=Bp, yaw'=yaw+90 degrees (not wrapped), and anatomical
L/R labels do not change. This is NOT an inference of metric scale or pose from
an image. Callers must already have explicit legacy world metre coordinates.

Axial vectors (angular velocity / torque, NOT ordinary directions) transform
as det(B)*Bv. Active rotation operators in the old coordinates transform by
B R B^-1, which is proper. An orientation frame expressed in mixed local/world
axes, or an old mirrored joint frame, is NOT such a rotation operator; do not
convert it here. Re-solve local rotations on the actual RH skeleton.

For an already-declared oriented convex patch, reverse vertex winding after
reflection so its transformed *physical outward normal* stays consistent.
Camera conversion matches cam.project's horizontal FOV and pixel convention.
Legacy roll rotates image coordinates clockwise for a positive angle;
character/common.look_at instead rotates the world camera basis in the other
direction. Therefore RH roll = -legacy roll. Use the returned parts-2 camera
matrix, not legacy cam.project on RH coordinates. Neither this matrix nor
legacy cam.project decides clipping, occlusion, visibility or source approval.
In particular, the old scale sentinel (-1 when depth <= .05 m) is not a
visibility proof; the homogeneous matrix preserves projection for points
with valid nonzero depth, not that sentinel.

No IO, no renderer, no inferred depth/metric defaults, no native clock logic,
no approval. This math adapter only converts explicitly supplied evidence;
motion-3 gates must still verify skeleton/FK/contact/camera and provenance.
"""
import math
from numbers import Real

import numpy as np

VERSION = 'motion3-coordinates-2'
LEGACY_BASIS = 'legacy-grey3d-lh-yup-m'
MOTION3_BASIS = 'rh-yup-m'
B = np.diag([1., 1., -1.])
B.flags.writeable = False
_UP = np.array([0., 1., 0.])
# Numerical guardrails, not artistic or physical limits. Large values are
# rejected when the double-precision conversion cannot preserve its meaning.
YAW_OFFSET_ABS_TOL_DEG = 1e-9
YAW_DIRECTION_ABS_TOL = 1e-9
MAX_PROJECTION_CONDITION = 1e12
FOCAL_REL_TOL = 1e-8
TARGET_REPROJECTION_TOL_PX = .01


def _real(value):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, Real):
        raise ValueError('expected a finite real number (not bool or string)')
    try:
        result = float(value)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError('invalid real number') from exc
    if not math.isfinite(result):
        raise ValueError('expected a finite real number')
    return result


def _array(value, shape):
    try:
        raw = np.asarray(value, dtype=object)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError('invalid array') from exc
    if raw.shape != shape:
        raise ValueError(f'expected array shape {shape}; got {raw.shape}')
    return np.array([_real(x) for x in raw.flat]).reshape(shape)


def _norm(v):
    return math.hypot(*v)


def _unit(v, what):
    n = _norm(v)
    if not math.isfinite(n) or n <= 1e-12:
        raise ValueError(f'{what} must be a finite nondegenerate vector')
    return v / n


def legacy_position(p):
    """Explicit old metre position -> RH metre position (numpy length-3)."""
    return B @ _array(p, (3,))


def legacy_vector(v):
    """Polar vector (displacement, velocity, force, normal); no renormalising."""
    return B @ _array(v, (3,))


def legacy_direction(v):
    """Nonzero direction, preserving its actual magnitude."""
    q = legacy_vector(v)
    if not math.isfinite(_norm(q)) or _norm(q) <= 1e-12:
        raise ValueError('direction must be finite and nonzero')
    return q


def legacy_axial_vector(v):
    """Pseudovector (angular velocity, torque, ordered cross product)."""
    return -(B @ _array(v, (3,)))


def legacy_yaw(yaw):
    """Old figure.fr yaw degrees -> Skeleton.root_matrix yaw; no wrapping."""
    old = _real(yaw)
    y = old + 90.
    if not math.isfinite(y) or abs((y - old) - 90.) > YAW_OFFSET_ABS_TOL_DEG:
        raise ValueError('converted yaw cannot preserve its unwrapped 90-degree offset')
    # Compare the actual binary64 trigonometric conventions used by
    # figure.fr and skeleton.root_matrix, rather than reducing modulo 360.
    a, b = math.radians(old), math.radians(y)
    expected = np.array([math.cos(a), 0., -math.sin(a)])
    actual = np.array([math.sin(b), 0., math.cos(b)])
    if _norm(expected - actual) > YAW_DIRECTION_ABS_TOL:
        raise ValueError('converted yaw cannot preserve reflected facing direction')
    return y


def legacy_rotation_operator(matrix):
    """Conjugate a proper active 3x3 world rotation, not a raw basis frame."""
    R = _array(matrix, (3, 3))
    # An orthogonal rotation entry cannot exceed 1; this also avoids overflow.
    if np.max(np.abs(R)) > 1. + 1e-8:
        raise ValueError('rotation must be orthonormal with determinant +1')
    if not np.allclose(R.T @ R, np.eye(3), rtol=0., atol=1e-8) or abs(float(np.linalg.det(R)) - 1.) > 1e-8:
        raise ValueError('rotation must be orthonormal with determinant +1')
    return B @ R @ B


def legacy_oriented_patch(vertices, normal):
    """Convert an explicit convex planar CCW patch and unit outward normal.

    Validate given geometry; do not construct, resize, flatten or repair it.
    Preserve vertex 0; invert the remaining order to preserve physical face
    winding. Return (vertices Nx3 ndarray, unit normal ndarray). This does not
    verify material, contact or the source evidence from which it was authored.
    """
    try:
        raw = np.asarray(vertices, dtype=object)
    except (ValueError, TypeError, OverflowError) as exc:
        raise ValueError('invalid patch vertices') from exc
    if raw.ndim != 2 or raw.shape[1:] != (3,) or len(raw) < 3:
        raise ValueError('patch must have at least three 3D vertices')
    V = _array(raw, raw.shape)
    n = _array(normal, (3,))
    if abs(_norm(n) - 1.) > 1e-8:
        raise ValueError('patch needs a unit outward normal')
    with np.errstate(over='ignore', invalid='ignore'):
        relative = V - V[0]
    if not np.isfinite(relative).all():
        raise ValueError('patch extent is not finite')
    scale = max((_norm(v) for v in relative), default=0.)
    if not math.isfinite(scale) or scale <= 1e-9:
        raise ValueError('degenerate patch')
    Q = relative / scale
    eps = 1e-8
    if np.max(np.abs(Q @ n)) > eps:
        raise ValueError('patch must be planar about its stated normal')
    for i, p in enumerate(Q):
        for j in range(i):
            if _norm(p - Q[j]) <= eps:
                raise ValueError('duplicate patch vertex')
        edge = Q[(i + 1) % len(Q)] - p
        # Each other point must be on or inside each directed convex edge.
        # At least one must be strictly inside (not all collinear).
        signed = np.cross(edge, Q - p) @ n
        if signed.min() < -eps or signed.max() <= eps:
            raise ValueError('patch must be convex and CCW about its outward normal')
    order = [0, *range(len(V) - 1, 0, -1)]
    return V[order] @ B, legacy_vector(n)


def _pixel_dimension(value, label):
    if isinstance(value, (bool, np.bool_)) or not isinstance(value, (int, np.integer)) or value <= 0:
        raise ValueError(f'{label} must be a positive integer')
    # Floating-point projection arithmetic must represent the size finitely.
    try:
        if not math.isfinite(float(value)):
            raise ValueError(f'{label} must be finite')
    except OverflowError as exc:
        raise ValueError(f'{label} must be finite') from exc
    return int(value)


def _legacy_camera_parameters(eye, look, fov, roll, width, height):
    """Check basic input parameters, then convert the basis and roll."""
    e, l = legacy_position(eye), legacy_position(look)
    fov, roll = _real(fov), _real(roll)
    width, height = _pixel_dimension(width, 'width'), _pixel_dimension(height, 'height')
    if not 0. < fov < 180.:
        raise ValueError('horizontal FOV must be between 0 and 180 degrees')
    with np.errstate(over='ignore', invalid='ignore'):
        forward = l - e
    if not np.isfinite(forward).all():
        raise ValueError('camera eye-to-look difference must be finite')
    direction = _unit(forward, 'camera forward')
    _unit(np.cross(direction, _UP), 'camera right (vertical view is undefined)')
    return dict(eye=e.tolist(), look=l.tolist(), fov=fov, roll=-roll, width=width, height=height)


def _projection_from_rh(c):
    e = np.array(c['eye'])
    f = _unit(np.array(c['look']) - e, 'camera forward')
    r = _unit(np.cross(f, _UP), 'camera right')
    d = np.cross(f, r)
    a = math.radians(c['roll'])
    rr, dd = r * math.cos(a) + d * math.sin(a), d * math.cos(a) - r * math.sin(a)
    tangent = math.tan(math.radians(c['fov']) / 2.)
    if tangent <= 0. or not math.isfinite(tangent):
        raise ValueError('FOV not representable for a finite camera')
    k = c['width'] / 2. / tangent
    if not math.isfinite(k) or k <= 0.:
        raise ValueError('FOV not representable for a finite camera')
    R = np.stack([rr, dd, f])
    K = np.array([[k, 0., c['width']/2.], [0., k, c['height']/2.], [0., 0., 1.]])
    with np.errstate(over='ignore', invalid='ignore'):
        P = K @ np.column_stack([R, -R @ e])
    if not np.isfinite(P).all():
        raise ValueError('camera projection is not finite')
    _validate_numerical_projection(P, e, np.array(c['look']), k, c['width'], c['height'])
    return dict(matrix=P.tolist(), width=c['width'], height=c['height'])


def _validate_numerical_projection(P, eye, look, intended_focal, width, height):
    """Check the downstream parts-2 Camera's binary64 recoverability.

    Camera normalises by the third-row scale, solves for the eye and recovers
    the focal as sqrt(det(M[:,:3])). Testing only finite matrix entries is not
    sufficient: singular/infinite recovery or cancellation can invalidate them.
    """
    try:
        with np.errstate(all='ignore'):
            scale = float(np.linalg.norm(P[2, :3]))
            if not math.isfinite(scale) or scale <= 0.:
                raise ValueError('camera projection has unresolved depth scale')
            M = P / scale
            Q = M[:, :3]
            condition = float(np.linalg.cond(Q))
            if not math.isfinite(condition) or condition > MAX_PROJECTION_CONDITION:
                raise ValueError('camera projection is ill-conditioned')
            det = float(np.linalg.det(Q))
            if not math.isfinite(det) or det <= 0.:
                raise ValueError('camera projection has nonfinite/nonpositive determinant')
            focal = math.sqrt(det)
            if not math.isfinite(focal) or abs(focal / intended_focal - 1.) > FOCAL_REL_TOL:
                raise ValueError('camera focal length cannot be recovered accurately')
            recovered_eye = -np.linalg.solve(Q, M[:, 3])
            if not np.isfinite(recovered_eye).all():
                raise ValueError('camera eye cannot be recovered finitely')
            target = M @ np.append(look, 1.)
            if not np.isfinite(target).all() or target[2] <= 0.:
                raise ValueError('camera look target cannot be projected at positive depth')
            xy = target[:2] / target[2]
            error = _norm(xy - np.array([width / 2., height / 2.]))
            # Also check the eye recovery error against the scene's optical
            # scale; this bounds a translation-induced numerical shift.
            eye_error_px = focal * _norm(recovered_eye - eye) / _norm(look - eye)
            if (not math.isfinite(error) or error > TARGET_REPROJECTION_TOL_PX
                    or not math.isfinite(eye_error_px) or eye_error_px > TARGET_REPROJECTION_TOL_PX):
                raise ValueError('camera translation/target reprojection exceeds 0.01 pixel')
    except np.linalg.LinAlgError as exc:
        raise ValueError('camera projection cannot be recovered (singular or ill-conditioned)') from exc


def legacy_camera(eye, look, fov, roll, width, height):
    """Return validated kwargs for character/common.look_at in the RH convention."""
    c = _legacy_camera_parameters(eye, look, fov, roll, width, height)
    _projection_from_rh(c)
    return c


def legacy_camera_projection(eye, look, fov, roll, width, height):
    """Convert a legacy camera to a numerically usable RH projection schema."""
    return _projection_from_rh(_legacy_camera_parameters(eye, look, fov, roll, width, height))
