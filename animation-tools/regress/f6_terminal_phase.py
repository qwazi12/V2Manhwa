"""Real source-bounded phase remap + native stop reproof, no media."""
import sys,tempfile,unittest,copy
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'motion'),str(R/'studio')]
from regress.f6_terminal_walk_source import inputs
from motion import terminal_proposal as P,terminal_phase as PH,terminal_balance as TB,locomotion_chain as LC

def fixture(root,k):
    raw,I0,a0=inputs(root,k,seconds=6);b,h=I0['stop_effect_i'],I0['held_through_i']
    intervals={g['id']:g['stance'] for g in I0['groups']}
    # These are independently authored synthetic control candidate phases,
    # not generated values or production actor calibration.
    if k:intervals.update({'L:136':[136,260],'L:346':[315,h],'L:556':None,'R:241':[241,340],'R:451':[410,h]})
    else:intervals.update({'L:299':[280,h],'L:556':None,'R:171':[171,305],'R:428':[405,h]})
    phase=dict(format=PH.FORMAT,inspection_sha256=TB.sha(I0),pins=I0['pins'],source_actions=I0['source_actions'],actor=I0['actor'],stop_effect_i=b,stance_intervals=[dict(id=g['id'],original=g['stance'],selected=intervals[g['id']],source_sha256='c'*64) for g in I0['groups']],evidence=a0['evidence'])
    I=P.inspect(*raw,phase);author=dict(a0,inspection_sha256=TB.sha(I),future_anchors=[],reach=[])
    yaw=90 if k else 0;forward=LC.A.heading(yaw)[[0,2]];side=np.array([forward[1],-forward[0]]);goal=np.asarray(I['terminal']['terminal_position_m'])
    for g in I['groups']:
        if not g['future']:continue
        o=np.array(g['nominal_m']);v=goal-(.014375 if k else .018)*forward+side*np.sign((o-goal)@side)*(.04 if k else .055)
        if k and g['id']=='R:241':v=o.copy()
        E=.24;poly=[(o+x*side+z*forward).tolist() for x,z in ((-E,-E),(E,-E),(E,E),(-E,E))]
        author['future_anchors'].append(dict(id=g['id'],foot=g['foot'],nominal_m=g['nominal_m'],candidates_m=[v.tolist()],admissible_polygon_xz_m=poly,source_sha256='e'*64))
    author['reach']=[dict(a=x,b=y,max_distance_m=.75*I['leg_length_m'],source_sha256='c'*64) for x,y in I['reach_pairs']]
    return raw,I0,I,phase,author
class Tests(unittest.TestCase):
    def test_actual_distinct_feet_source_stop_native(self):
        with tempfile.TemporaryDirectory() as d:
            raw,I0,I,phase,a=fixture(Path(d),0)
            self.assertEqual(I0['stop_effect_i'],I['stop_effect_i'])
            q=P.propose(*raw,a,phase);self.assertEqual(q['status'],'REDUCED_ORDER_FOOTFALL_CANDIDATE')
            rb=P.rebuild(*raw,a,q,phase);pf=P.native_proof(*raw,a,q,rb,phase);print('actual phase native independent control',pf,flush=True)
            self.assertEqual(pf['status'],'HOLD_ACTUAL_CALIBRATED_WRENCH_SOURCE_AUTHORITY')
            self.assertFalse(pf['production_eligible']);self.assertFalse(pf['original_f3_failures']);self.assertTrue(any(f['verdict']=='PASS' for f in pf['material_foot_witness']))
            self.assertLess(pf['source_stop_witness']['actual_stop_speed_mps'],.001)
            self.assertEqual(pf['export_frame_counts'],{'24':144,'48':288,'60':360})
            with self.assertRaises(TB.Refused):P.rebuild(*raw,a,q)
    def test_altered_phase_source_clocks_and_prior_scope_refused(self):
        with tempfile.TemporaryDirectory() as d:
            raw,I0,I,p,a=fixture(Path(d),1)
            self.assertEqual(I['phase_author_sha256'],TB.sha(p));self.assertEqual(I['stop_effect_i'],I0['stop_effect_i'])
            for edit in (lambda x:x.update(stop_effect_i=x['stop_effect_i']+1),lambda x:x['stance_intervals'][0].update(selected=None),lambda x:x['stance_intervals'][-1].update(selected=[I['stop_effect_i']+1,I['held_through_i']]),lambda x:x['stance_intervals'].pop(),lambda x:x['stance_intervals'][1].update(original=[True,False]),lambda x:x['stance_intervals'][0].update(selected=[136,239])):
                q=copy.deepcopy(p);edit(q)
                with self.assertRaises(TB.Refused):PH.validate(I0,q)
    def test_other_morphology_explicit_bound_or_hold(self):
        with tempfile.TemporaryDirectory() as d:
            raw,I0,I,p,a=fixture(Path(d),1);q=P.propose(*raw,a,p);print('second morphology',q['status'],q.get('candidate',{}).get('attempts'),flush=True)
            self.assertEqual(q['status'],'REDUCED_ORDER_FOOTFALL_CANDIDATE')
            rb=P.rebuild(*raw,a,q,p);pf=P.native_proof(*raw,a,q,rb,p);print('actual second morphology',pf,flush=True)
            self.assertFalse(pf['production_eligible']);self.assertFalse(pf['original_f3_failures'])
            self.assertEqual(pf['status'],'HOLD_ACTUAL_CALIBRATED_WRENCH_SOURCE_AUTHORITY')
            self.assertTrue(any(f['verdict']=='PASS' for f in pf['material_foot_witness']))
            self.assertLess(pf['source_stop_witness']['actual_stop_speed_mps'],.001)
if __name__=='__main__':unittest.main(verbosity=2)
