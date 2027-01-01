"""Independent measured source head-action work for reaction gate.

Uses existing source-conditioned native head proof, not hemisphere labels,
serialized action purpose or a producer witness. No actual eye or art proof.
"""
from pathlib import Path
import tempfile
from motion import head_action_record as HEAD,worker as W

def measure(P,S,M,rigs,required):
    """Only current exact named head actions can discharge their obligation.

    Existing HEAD proof requires explicit source-aligned phases and calibrated
    *diagnostic* nod amplitude. A generic default remains HOLD. Actual
    mismatched trajectory/rig/F3 raises an independently measured defect.
    """
    if not required:return {}
    try:
        scope=HEAD.source_actions(P,S)
    except (ValueError,TypeError,KeyError,ArithmeticError) as e:
        return {i:dict(status='HOLD',reason='exact source-timed head motion scope unavailable: '+str(e),eye_fixation_verified=False) for i in required}
    if not required<=set(scope):
        return {i:dict(status='HOLD',reason='exact source-timed head action absent from supported calibrated request roster',eye_fixation_verified=False) for i in required}
    # No media: only already selected registered numeric rig JSON bytes.
    with tempfile.TemporaryDirectory(prefix='source-reaction-head-') as td:
        root=Path(td)
        for r in M['skeletons'].values():
            rel=Path(r['path']);HEAD.need(not rel.is_absolute() and len(rel.parts)==1 and rel.name==str(rel),'unsafe native skeletal source path')
            raw=rigs[r['sha256']];HEAD.need(W.sha(raw)==r['sha256'],'foreign exact selected rig bytes')
            out=root/rel.name;HEAD.need(not out.exists() or out.read_bytes()==raw,'ambiguous native rig filename');out.write_bytes(raw)
        measured=HEAD.measure(P,S,M,root)
    HEAD.need(required<=set(measured['actions']),'independent exact head measurement roster absent')
    return {i:dict(status='ACTUAL_SOURCE_TIMED_HEAD_PROXY_MEASURED',measurement=measured['actions'][i],eye_fixation_verified=False,physical_calibration_verified=False) for i in sorted(required)}
