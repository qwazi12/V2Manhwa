"""Original two-story numeric collector incident evidence, no media."""
import sys,unittest,copy,importlib.util,tempfile,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'studio')]
from world import precipitation_contact as C,precipitation as P
# Avoid collision with world.precipitation module name.
s=importlib.util.spec_from_file_location('_rain_fixture',ROOT/'regress/precipitation.py');F=importlib.util.module_from_spec(s);s.loader.exec_module(F)
class Tests(unittest.TestCase):
    def test_two_source_incident_contacts(self):
        for k in (0,1):
            d,p=F.fixture(k);raw=F.raw(d);t=P.simulate(raw,p);q=C.derive(raw,p,t)
            self.assertEqual(C.verify(raw,p,t,q),'NEEDS REVIEW')
            self.assertEqual(q['weighted_contact_count'],len(t['collector_arrivals']))
            self.assertGreater(q['weighted_contact_count'],0)
            self.assertAlmostEqual(sum(x['mass_kg'] for x in q['contacts']),q['collected_mass_kg'],places=12)
            self.assertTrue(all(x['incident_normal_momentum_magnitude_Ns']>0 and x['incident_kinetic_energy_J']>0 and x['secondary_emitted_mass_kg']==0 and x['force_N'] is None and not x['splash_authorized'] and not x['audio_authorized'] and x['status']=='HOLD_UNKNOWN_GEOMETRY' for x in q['contacts']))
            self.assertTrue(any(x['step_i']>=t['event_schedule'][1]['i'] for x in q['contacts'])) # airborne tail after cessation
            self.assertFalse(q['production_eligible'])
    def test_actual_native_geometry_interception(self):
        from world import precipitation_exposure as E,precipitation_record as R
        from f_world_record_worker import entries
        sp=importlib.util.spec_from_file_location('_exposure_fixture',ROOT/'regress/precipitation_exposure.py')
        fx=importlib.util.module_from_spec(sp);sp.loader.exec_module(fx)
        for k in (0,1):
            with tempfile.TemporaryDirectory() as tmp:
                m,ids,p,stage=fx.actual(k,Path(tmp).resolve());en=entries(m,[ids[x] for x in P.KINDS]);raw,pins,_=R.selected(en)
                track=json.loads(m.file(ids['track']).read_bytes());rig=m.file(ids['rig']).read_bytes();rigs={P.sha(rig):rig}
                exposure=E.derive(raw,pins,track,stage,rigs)
                q=C.derive(raw,pins,track,stage=stage,rigs=rigs,exposure=exposure)
                self.assertTrue(q['contacts'])
                self.assertEqual(any(x['status']=='HOLD_POSSIBLE_INTERCEPTION' for x in q['contacts']),bool(k))
                if not k:self.assertTrue(all(x['status']=='NUMERIC_FINITE_COLLECTOR_INCIDENT_ONLY' for x in q['contacts']))
                else:self.assertTrue(all(x['splash_authorized'] is False for x in q['contacts']))
                bad=copy.deepcopy(exposure);bad['possible_interceptions']=[]
                if k:
                    with self.assertRaises(ValueError):C.derive(raw,pins,track,stage=stage,rigs=rigs,exposure=bad)
    def test_forged_arrival_or_force_fails(self):
        d,p=F.fixture();raw=F.raw(d);t=P.simulate(raw,p);q=C.derive(raw,p,t)
        for key,value in [('offset_s',0.0),('surface','alien'),('mass_kg',99.),('step_i',0)]:
            b=copy.deepcopy(t);b['collector_arrivals'][0][key]=value
            with self.assertRaises(ValueError):C.derive(raw,p,b)
        for key,value in [('force_N',4.),('splash_authorized',True),('secondary_emitted_mass_kg',.01),('incident_velocity_mps',[0,5,0])]:
            b=copy.deepcopy(q);b['contacts'][0][key]=value
            with self.assertRaises(ValueError):C.verify(raw,p,t,b)
        with self.assertRaises(ValueError):C.derive(raw,p,t,exposure={})
if __name__=='__main__':unittest.main()
