"""Inert-data reproducer: the per-frame physical-light assessment accepts
measurements that cannot coexist in one ambient/direct field.

render/optical_physical_light.py qualify() calls assess(), which holds every
incident probe and receiver to its own marginal interval. The source-stage
calibration checker (render/environment_light_calibration.py) additionally
requires one shared field through joint_irradiance(). This test feeds the
exact argument shape qualify() passes to assess() and shows, on made-up
numbers only, that the same joint check can be applied to it unchanged.

No picture, instrument, renderer or file is involved, nothing is approved, and
unknown or occluded evidence is not relaxed: the joint check only ever refuses
more. The proposed caller change is in finish/department_PENDING_REGISTRATIONS.md.

    python3 regress/finishing_department_light_field.py
"""
import copy,sys,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from render import environment_light_calibration as C
from finish import production_cels as PC
from regress import environment_light_calibration as FIX   # the existing test's made-up source fields
O=C.O

def frames():
    """Every made-up source field as the per-frame caller sees it:
    (measurement, geometry, state, source materials)."""
    for k in (0,1):
        L,s,p,l=FIX.dynamic_fixture(k)
        for tick,row in enumerate(p['samples']):
            state=s[(row['location'],row['state'])];g=L.geometry(row['location'],10*tick)
            src={sid:dict(material=L.mat[sid],surface=sid,layout=l,geometry_sha256=row['geometry_sha256']) for sid in g}
            yield dict(light=row['light'],materials=row['materials'],receivers=row['receivers']),g,state,src
def per_frame(p,g,state,src):
    """Exactly what qualify() does today with an independent measurement."""
    return O.assess(p['light'],p['materials'],p['receivers'],g,{},state['receivers'],src,state['toward_world'])
def proposed(p,g,state,src):
    """The same call followed by the shared-field check the calibration uses."""
    samples=per_frame(p,g,state,src);return samples,C.joint_irradiance(dict(light=p['light'],materials=p['materials'],receivers=p['receivers']),state,g,samples)
def contradict(p,fault):
    q=copy.deepcopy(p);light=q['light'];light['ambient_error']=4.;light['direct_error']=4.
    rid=next(iter(q['receivers']));r=q['receivers'][rid];rho=q['materials'][rid]['reflectance'];A,D=light['ambient'],light['direct'];blocked=r['shadow']=='BLOCKED';E=A if blocked else A+D
    if fault=='opposed-ambient':
        z=[v for v in light['probes'] if np.dot(v['normal'],light['direction'])<=0];z[0]['irradiance']=A-3.8;z[1]['irradiance']=A+3.8
    elif fault=='same-receiver-reflectance':
        for v in light['probes']:v['error']=4.
        r['irradiance']=E-(3.6 if blocked else 7.);r['radiance']=(E+(3.2 if blocked else 6.))*rho/np.pi
    else:
        r['irradiance']=E+(3. if blocked else 5.);r['radiance']=r['irradiance']*rho/np.pi
    return q
FAULTS=('opposed-ambient','same-receiver-reflectance','shared-receiver-field')

class Test(unittest.TestCase):
    def test_positive_consistent_measurements_pass_both(s):
        n=0;shadows=set()
        for p,g,state,src in frames():
            samples,joint=proposed(p,g,state,src);n+=1;shadows|={v['shadow'] for v in samples.values()}
            s.assertEqual(samples,per_frame(p,g,state,src));s.assertEqual(joint['authority'],'NECESSARY_FIELD_FEASIBILITY_ONLY')
            s.assertEqual(joint['constraints'],6+len(p['receivers']))
        s.assertEqual(n,4);s.assertEqual(shadows,{'CLEAR','BLOCKED'})      # lit and occluded receivers, two unrelated fields
    def test_negative_marginal_only_caller_accepts_what_no_single_field_explains(s):
        n=0
        for p,g,state,src in frames():
            for fault in FAULTS:
                q=contradict(p,fault);n+=1
                s.assertTrue(per_frame(q,g,state,src),fault)               # today's per-frame caller: accepted
                with s.assertRaisesRegex(PC.Invalid,'no common ambient/direct|incompatible with same calibrated reflectance',msg=fault):proposed(q,g,state,src)
        s.assertEqual(n,12)
    def test_joint_check_never_relaxes_unknown_occluded_or_foreign_evidence(s):
        for p,g,state,src in frames():
            rid=next(iter(p['receivers']))
            q=copy.deepcopy(p);q['receivers'][rid]['shadow']='CLEAR' if q['receivers'][rid]['shadow']=='BLOCKED' else 'BLOCKED'
            with s.assertRaises(PC.Invalid):proposed(q,g,state,src)        # measured shadow against finite geometry: still refused first
            q=copy.deepcopy(p);q['light']['direct_error']=q['light']['direct']
            with s.assertRaises((PC.Hold,PC.Invalid)):proposed(q,g,state,src)  # unbounded uncertainty: still held, never a pass
            q=copy.deepcopy(p);q['receivers']={}
            with s.assertRaises(PC.Invalid):proposed(q,g,state,src)        # no receiver sample: nothing to approve
            q=copy.deepcopy(p);del q['materials'][rid]
            with s.assertRaises(PC.Invalid):proposed(q,g,state,src)        # material authority stays separate and required
if __name__=='__main__':unittest.main(verbosity=1)
