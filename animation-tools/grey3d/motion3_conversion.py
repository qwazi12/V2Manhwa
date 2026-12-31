"""Deterministic, provenance-bound conversion of explicitly typed legacy geometry.

This is NOT a legacy bake reader or an automatic motion-3/skeleton upgrader.
A legacy bake with a shared hip/chest, missing fingers/socket geometry or missing
local rotations has insufficient evidence for the articulated motion contract.
It is rejected rather than filling those gaps. No asset/source approval is
conferred. A caller must independently trust the expected SHA-256 of the exact
source bytes and decide whether the explicitly declared metric evidence is valid.
The output is RH geometry only; it is not a native motion artifact.

Input UTF-8 JSON (exact keys, no defaults):
    {"format":"legacy-explicit-metric-geometry-1","version":1,
     "basis":"legacy-grey3d-lh-yup-m","records":[
       {"id":"unique-stable-id","kind":"position_m","value":[1,2,3]}, ...
     ]}
Record kinds are closed; units/semantics are part of their names. All vectors,
rotations and patches are explicit *world* records. camera values are exact
legacy cam.project parameters (eye_m, look_m, horizontal_fov_deg, roll_deg,
width_px, height_px). The camera output contains the parts-2 projection matrix
and converted RH parameters, not a claim about visibility or source likeness.

convert(source_bytes, expected_source_sha256) -> canonical UTF-8 receipt bytes.
verify_receipt(receipt_bytes, source_bytes, expected_source_sha256) -> True only
after independent deterministic replay and byte equality; otherwise ValueError.
No disk writes or external provider calls. A receipt or RH output cannot be
converted again. Reprocessing the *original* pinned source intentionally yields
identical bytes: preventing transaction replay across processes requires a
separate durable registry, not this pure function.

SHA-256 binds exact input bytes, canonical output payload and converter/helper
source files. Code file digests are pinned on import and checked on each call;
this assumes a trusted Python/import environment, not process attestation,
a signature or an approval. A verifier must obtain trusted source bytes and
their expected digest independently of a candidate receipt.
"""
import hashlib
import hmac
import json
import math
import re
from pathlib import Path

if __package__:
    from . import motion3_coordinates as C
else:
    import motion3_coordinates as C

VERSION = 'f6-geometry-conversion-2'
SOURCE_FORMAT = 'legacy-explicit-metric-geometry-1'
OUTPUT_FORMAT = 'rh-explicit-metric-geometry-1'
RECEIPT_FORMAT = 'f6-coordinate-conversion-receipt-1'
SCHEMA_VERSION = 1

_IDS = re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}\Z')
_SHA = re.compile(r'[a-f0-9]{64}\Z')


def sha256(data):
    if not isinstance(data, bytes):
        raise ValueError('hash input must be exact bytes')
    return hashlib.sha256(data).hexdigest()


def _code_digests():
    return {
        'conversion': sha256(Path(__file__).read_bytes()),
        'coordinates': sha256(Path(C.__file__).read_bytes())
    }


_IMPORTED_CODE = _code_digests()


def _converter_identity():
    digests = _code_digests()
    if digests != _IMPORTED_CODE:
        raise ValueError('converter or helper source changed after import; reload trusted code')
    return {
        'version': VERSION,
        'code_sha256': digests['conversion'],
        'helper': {'version': C.VERSION, 'code_sha256': digests['coordinates']}
    }


def canonical_bytes(value):
    """Canonical for this version: UTF-8, sorted keys, compact, no NaN/Inf."""
    try:
        return json.dumps(value, ensure_ascii=True, sort_keys=True,
                          separators=(',', ':'), allow_nan=False).encode('utf-8')
    except (TypeError, ValueError, OverflowError, UnicodeError, RecursionError) as exc:
        raise ValueError('not canonical-serializable JSON data') from exc


def _pairs(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError(f'duplicate JSON key {key!r}')
        out[key] = value
    return out


def _invalid_constant(value):
    raise ValueError(f'non-finite JSON constant {value}')


def _parse(raw):
    if not isinstance(raw, bytes) or not raw:
        raise ValueError('nonempty exact UTF-8 JSON bytes required')
    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=_pairs,
                          parse_constant=_invalid_constant)
    except (TypeError, ValueError, OverflowError, RecursionError) as exc:
        raise ValueError(f'invalid source/receipt JSON: {exc}') from exc


def _shape(value, keys):
    if type(value) is not dict or set(value) != set(keys):
        raise ValueError(f'exact fields required: {sorted(keys)}')


def _pinned_source(source, expected):
    if not isinstance(expected, str) or not _SHA.fullmatch(expected):
        raise ValueError('independently trusted lowercase source SHA-256 required')
    actual = sha256(source)
    if not hmac.compare_digest(actual, expected):
        raise ValueError('source SHA-256 mismatch')
    obj = _parse(source)
    _shape(obj, ('format', 'version', 'basis', 'records'))
    if (obj['format'] != SOURCE_FORMAT or type(obj['version']) is not int
            or obj['version'] != SCHEMA_VERSION or obj['basis'] != C.LEGACY_BASIS):
        raise ValueError('unsupported or already converted source format/version/basis')
    if type(obj['records']) is not list or not obj['records']:
        raise ValueError('nonempty typed source records required')
    return obj, actual


_POLAR = frozenset(('displacement_m', 'velocity_mps', 'acceleration_mps2', 'force_n'))
_AXIAL = frozenset(('angular_velocity_radps', 'torque_nm'))


def _record(record):
    _shape(record, ('id', 'kind', 'value'))
    identity, kind, value = record['id'], record['kind'], record['value']
    if not isinstance(identity, str) or not _IDS.fullmatch(identity):
        raise ValueError('valid stable source record ID required')
    if type(kind) is not str:
        raise ValueError('typed source record kind required')
    new_kind = kind
    if kind == 'position_m':
        result = C.legacy_position(value).tolist()
    elif kind in _POLAR:
        result = C.legacy_vector(value).tolist()
    elif kind in _AXIAL:
        result = C.legacy_axial_vector(value).tolist()
    elif kind == 'unit_direction':
        result = C.legacy_direction(value).tolist()
        if abs(math.hypot(*result) - 1.) > 1e-8:
            raise ValueError('explicit unit direction required; not normalising')
    elif kind == 'yaw_deg':
        result = C.legacy_yaw(value)
    elif kind == 'active_world_rotation':
        result = C.legacy_rotation_operator(value).tolist()
    elif kind == 'convex_patch_m':
        _shape(value, ('vertices_m', 'normal'))
        vertices, normal = C.legacy_oriented_patch(value['vertices_m'], value['normal'])
        result = {'vertices_m': vertices.tolist(), 'normal': normal.tolist()}
    elif kind == 'legacy_camera':
        _shape(value, ('eye_m', 'look_m', 'horizontal_fov_deg', 'roll_deg', 'width_px', 'height_px'))
        args = (value['eye_m'], value['look_m'], value['horizontal_fov_deg'],
                value['roll_deg'], value['width_px'], value['height_px'])
        camera = C.legacy_camera(*args)
        result = {'eye_m': camera['eye'], 'look_m': camera['look'],
                  'horizontal_fov_deg': camera['fov'], 'roll_deg': camera['roll'],
                  'projection': C.legacy_camera_projection(*args)}
        new_kind = 'rh_camera_projection'
    else:
        raise ValueError(f'unknown or unsupported source record kind: {kind!r}')
    return {'id': identity, 'kind': new_kind, 'value': result}


def convert(source_bytes, expected_source_sha256):
    """Convert exact pinned source bytes; return deterministic canonical receipt."""
    obj, digest = _pinned_source(source_bytes, expected_source_sha256)
    identity = _converter_identity()
    records = []
    seen = set()
    for before in obj['records']:
        after = _record(before)
        if after['id'] in seen:
            raise ValueError(f'duplicate source record ID: {after["id"]}')
        seen.add(after['id'])
        records.append(after)
    payload = {'format': OUTPUT_FORMAT, 'version': SCHEMA_VERSION,
               'basis': C.MOTION3_BASIS, 'records': records}
    receipt = {
        'format': RECEIPT_FORMAT, 'version': SCHEMA_VERSION,
        'authority': 'coordinate-conversion-only-not-approved-motion',
        'converter': identity,
        'source': {'format': SOURCE_FORMAT, 'version': SCHEMA_VERSION,
                   'basis': C.LEGACY_BASIS, 'sha256': digest},
        'output': payload,
        'output_sha256': sha256(canonical_bytes(payload))
    }
    if identity != _converter_identity():
        raise ValueError('converter or helper code changed during conversion')
    return canonical_bytes(receipt)


def verify_receipt(receipt_bytes, source_bytes, expected_source_sha256):
    """Check complete canonical replay, not candidate-supplied hashes/claims."""
    if not isinstance(receipt_bytes, bytes) or not receipt_bytes:
        raise ValueError('exact nonempty receipt bytes required')
    expected = convert(source_bytes, expected_source_sha256)
    if not hmac.compare_digest(receipt_bytes, expected):
        raise ValueError('receipt differs from deterministic replay of trusted source/code')
    return True
