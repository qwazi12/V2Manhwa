"""Original two-story numeric collector incident evidence, no media."""
import sys,unittest,copy,importlib.util,tempfile,json,subprocess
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
    @classmethod
    def setUpClass(cls):
        from world import precipitation_exposure as E,precipitation_record as R
        from f_world_record_worker import entries
        cls.tmp=tempfile.TemporaryDirectory();cls.native=[]
        sp=importlib.util.spec_from_file_location('_exposure_fixture',ROOT/'regress/precipitation_exposure.py')
        fx=importlib.util.module_from_spec(sp);sp.loader.exec_module(fx)
        for k in (0,1):
            h=Path(cls.tmp.name).resolve()/str(k);h.mkdir()
            m,ids,p,stage=fx.actual(k,h);en=entries(m,[ids[x] for x in P.KINDS]);raw,pins,_=R.selected(en)
            track=json.loads(m.file(ids['track']).read_bytes());rig=m.file(ids['rig']).read_bytes();rigs={P.sha(rig):rig}
            scope=list(ids.values());exposure=E.selected(entries(m,scope));f=h/'exposure.json';f.write_bytes(E.W.canon(exposure))
            m.register('exposure',E.KIND,f.name,parents=scope,draft=True,frames=track['scope']);scope+=['exposure']
            cls.native.append((m,ids,stage,raw,pins,track,rigs,exposure,scope))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_native_geometry_interception(self):
        for k,(m,ids,stage,raw,pins,track,rigs,exposure,scope) in enumerate(self.native):
            exposure={a:b for a,b in exposure.items() if a!='selected'}
            q=C.derive(raw,pins,track,stage=stage,rigs=rigs,exposure=exposure)
            self.assertTrue(q['contacts'])
            self.assertEqual(any(x['status']=='HOLD_POSSIBLE_INTERCEPTION' for x in q['contacts']),bool(k))
            if not k:self.assertTrue(all(x['status']=='NUMERIC_FINITE_COLLECTOR_INCIDENT_ONLY' for x in q['contacts']))
            else:self.assertTrue(all(x['splash_authorized'] is False for x in q['contacts']))
            bad=copy.deepcopy(exposure);bad['possible_interceptions']=[]
            if k:
                with self.assertRaises(ValueError):C.derive(raw,pins,track,stage=stage,rigs=rigs,exposure=bad)
    def test_registered_worker(self):
        import gateset as GS,policy as PL
        from f_world_record_worker import entries
        from motion import worker as MW
        for m,ids,stage,raw,pins,track,rigs,exposure,scope in self.native:
            snap=m.root/'contact-inputs.json';snap.write_bytes(MW.canon(entries(m,scope)));out=m.root/'contact-out'
            proc=subprocess.run([sys.executable,str(ROOT/'world/precipitation_contact.py'),'--inputs',str(snap),'--output',str(out),'--diagnostic'],capture_output=True,text=True,timeout=90)
            self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
            f=out/'precipitation-contact-budget.json';m.register('contact',C.KIND,str(f.relative_to(m.root)),parents=scope,draft=True,frames=track['scope'])
            g=GS.run_gates(m,'contact',PL.POLICY,GS.Ctx(ROOT,{},f,m=m,id='contact'))
            self.assertEqual(g['contact-budget'],'NEEDS REVIEW',m.verdict('contact','contact-budget')['evidence'])
            ev=m.verdict('contact','contact-budget')['evidence'];self.assertTrue(any(x['rule']=='PCB-01' and x['verdict']=='PASS' for x in ev));self.assertTrue(any(x['rule']=='PCB-02' and x['verdict']=='NEEDS REVIEW' for x in ev))
    def test_registered_faults(self):
        import gateset as GS,policy as PL
        from f_world_record_worker import entries
        from motion import worker as MW
        m,ids,stage,raw,pins,track,rigs,exposure,scope=self.native[0];en=entries(m,scope)
        for omitted in ('exposure',ids['rig'],ids['stage'],ids['track'],ids['source']):
            with self.assertRaises(ValueError):C.build({i:r for i,r in en.items() if i!=omitted},diagnostic=True)
        d=copy.deepcopy(en);d['exposure']['parents']=[r for r in d['exposure']['parents'] if r['id']!=ids['rig']]
        with self.assertRaisesRegex(ValueError,'exact selected direct'):C.build(d,diagnostic=True)
        d=copy.deepcopy(en);d['exposure']['parents'].append(dict(id='omitted-semantic-parent',version=1,fp='a'*64,sha256='b'*64))
        with self.assertRaisesRegex(ValueError,'exact selected direct'):C.build(d,diagnostic=True)
        d=copy.deepcopy(en);x=copy.deepcopy(exposure);x['selected'][ids['stage']]['version']+=1
        f=m.root/'forged-exposure.json';f.write_bytes(MW.canon(x));d['exposure'].update(path=str(f),sha256=MW.sha(f.read_bytes()))
        with self.assertRaisesRegex(ValueError,'stale/foreign'):C.build(d,diagnostic=True)
        q=C.build(en,diagnostic=True);q['contacts'][0]['source_event']='fake';f=m.root/'forged-contact.json';f.write_bytes(MW.canon(q))
        m.register('forged',C.KIND,f.name,parents=scope,draft=True,frames=track['scope'])
        self.assertEqual(GS.run_gates(m,'forged',PL.POLICY,GS.Ctx(ROOT,{},f,m=m,id='forged'))['contact-budget'],'FAIL')
        with self.assertRaises(ValueError):C.build(en,diagnostic=False)
    def test_department_metadata(self):
        from studio import department_graph as D,policy as PL,production_contract as PC
        import registry
        w,d,m=D.declaration(C.KIND,'contact',dict(output_id='receipt',terminal_i=720))
        self.assertEqual((w,d,m[0]['frames']),('world/precipitation_contact.py','world',[0,720]))
        self.assertIn('contact-budget',PL.POLICY['gates'][C.KIND])
        for profile in ('bloodshot','optical'):
            roles=PC.requirements('typed-text','wordless',['guard'],[24,48,60],render_mode=profile)
            q=roles[C.KIND];self.assertTrue(q.optional);self.assertEqual(q.mode,'diagnostic');self.assertIn('precipitation-exposure',q.direct)
            self.assertIsNone(PC.expected_coordinator(C.KIND,render_mode=profile))
            self.assertFalse(any(C.KIND in r.direct or C.KIND in r.guard_direct for r in roles.values()))
        for row in C.REGISTRY:
            self.assertEqual(registry.checker_problem(row),'')
            self.assertTrue(all(not registry.test_exists(t) for t in row['controls']+row['faults']))
        with self.assertRaises(ValueError):D.declaration(C.KIND,'contact',dict(output_id='receipt',terminal_i=True))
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
