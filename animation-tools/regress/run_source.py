"""Actual source-to-stage and native numeric run/slip controls; no media."""
import copy,tempfile,unittest
from pathlib import Path
import f6_motion as F
from motion import run_source as RS,action_envelope as AE

def fixture(k,verb='run'):
    word=('runs','sprints')[k] if verb=='run' else ('slips','skids')[k]
    text=('In a station, a guard '+word,'In a garden, a clerk '+word)[k]+(' forward.' if verb=='run' else '.')
    P=F.planner.make(F.story.text_source(text),seconds=4,delivery_rates=(24,48,60));_,L,_=F.fixture(0,text);w=P['characters'][0]['id']
    L['people'][w].update(skeleton=('tall','small')[k],at=([0.,0.],[-1.,1.])[k],facing=(0,90)[k])
    a=next(x for x in P['actions'] if x['verb']==verb);L['requests']={a['id']:dict(target=dict(distance=3.),part=('R','L')[k])} if verb=='run' else {a['id']:dict(part=('R','L')[k])}
    return P,L,F.ST.from_plan(P,L),a,F.story.OfflineReader().read(P['source'])

class Tests(unittest.TestCase):
    def test_actual_source_run_sprint_native_nominal_and_force_refusal(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            for k in (0,1):
                P,L,S,a,R=fixture(k);self.assertFalse(S['unresolved'],S['unresolved'])
                scope=RS.derive(P,R,S,a);self.assertEqual(scope['source_quote'],('runs','sprints')[k]);self.assertFalse(scope['production_ready'])
                n=scope['stage_binding']['skeleton'];path=F.numeric_skeleton(root,n)
                M,why=F.S.solve(S,{n:path})
                if k:
                    self.assertIsNone(M,'future calibrated sprint proof must independently verify actual source');self.assertTrue(any('peak reaction' in q['why'] for q in why),why)
                else:
                    self.assertTrue(M,why)
                    # Removing the producer witness cannot alter independent evidence.
                    M['solver'].pop('airborne_run_witness')
                    q=RS.measure(P,R,S,a,M,root,{n:path});self.assertEqual(q['kinematic_status'],'NOMINAL_SOURCE_RUN_FLIGHT_MEASURED',q)
                    self.assertGreaterEqual(len(q['measured_flights']),1);self.assertTrue(all(f['nominal_ballistic'] for f in q['measured_flights']))
                    self.assertFalse(q['sprint_specific_verified']);self.assertFalse(q['physical_force_verified']);self.assertFalse(q['production_ready'])
                    bad=copy.deepcopy(M);bad['parents']['stage']='0'*64
                    with self.assertRaises(ValueError):RS.measure(P,R,S,a,bad,root,{n:path})
                # A native walk request does not satisfy a source run/sprint.
                bad=copy.deepcopy(S);bad['requests'][0]['verb']='walk'
                for q in (bad,):
                    with self.assertRaises(ValueError):RS.derive(P,R,q,a)
                    r=next(q for q in AE.roster(P,R,bad)['actions'] if q['action']==a['id'])
                    self.assertEqual(r['specialized_source_diagnostic']['binding_status'],'INVALID_EXACT_STAGE_BINDING')
                short=copy.deepcopy(S);short['requests'][0]['target']['distance']=.3
                mm,ref=F.S.solve(short,{n:path});self.assertIsNone(mm);self.assertTrue(ref)
    def test_two_exact_slip_scope_and_no_plant_proxy(self):
        for k in (0,1):
            P,L,S,a,R=fixture(k,'slip');q=RS.derive(P,R,S,a)
            self.assertEqual(q['source_quote'],('slips','skids')[k]);self.assertEqual(q['stage_binding']['request']['verb'],'slip')
            self.assertFalse(q['physical_motion_verified']);self.assertFalse(q['source_material_verified'])
            with tempfile.TemporaryDirectory() as t:
                n=q['stage_binding']['skeleton'];path=F.numeric_skeleton(Path(t),n);M,why=F.S.solve(S,{n:path});self.assertIsNone(M);self.assertTrue(why)
                if k:self.assertTrue(q['source_or_stage_unresolved']);self.assertIn('source ambiguous',str(why))
                else:self.assertTrue(any('past an edge' in z['why'] for z in why),why)
            for fault in ('plant','phase','surface'):
                bad=copy.deepcopy(S)
                if fault=='plant':bad['requests'][0]['verb']='plant'
                elif fault=='phase':bad['requests'][0]['source_phases']['action'][0]+=1
                else:bad['people'][0]['surface']='foreign'
                with self.assertRaises(ValueError):RS.derive(P,R,bad,a)
if __name__=='__main__':unittest.main(verbosity=2)
