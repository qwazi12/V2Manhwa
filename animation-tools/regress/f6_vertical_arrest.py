"""Independent vertical point-mass numerical controls; not a 3-D studio catch."""
import copy,json,subprocess,sys,tempfile,unittest
from pathlib import Path
import f6_motion as F
import vertical_arrest as V
from f6_loaded_catch import scene

E=dict(kind='synthetic',source='independent numerical fixture; no physical calibration',sha256='1'*64)
def q(x):return dict(value=x,evidence=copy.deepcopy(E))
def spec(hz=240,kind=0):
    a=hz//10;b=a+2*hz//5;z=hz
    m,mh=(48,75) if not kind else (82,95)
    return dict(format=V.FORMAT,version=1,basis='rh-yup-m',hz=[hz,1],samples_n=z+1,
        contact=dict(id='contact',held='fallen',holder='helper',holder_hand='Lhand' if not kind else 'Rhand',part='forearm',patch='wrist_ring_front',acquire_i=a,arrest_end_i=b,hold_end_i=z,mode='single-suspended-grip',evidence=copy.deepcopy(E)),
        held=dict(id='fallen',mass_kg=q(m),skeleton_sha256='2'*64),
        holder=dict(id='helper',mass_kg=q(mh),skeleton_sha256='3'*64,support=dict(mode='declared-fixed-ground',surface_id='deck',world_sha256='4'*64,evidence=copy.deepcopy(E))),
        capacity=dict(grip_force_N=q(1800 if not kind else 3500),grip_force_rate_N_per_s=q(20000 if not kind else 40000),holder_ground_force_N=q(3000 if not kind else 5000)),
        gravity=q(9.81),initial=dict(com_y_m=1.7,velocity_y_mps=-1.5,velocity_xz_mps=[0,0],evidence=copy.deepcopy(E)),
        clearance=q(.8),holder_accel=dict(evidence=copy.deepcopy(E),samples=[dict(i=i,a_y_mps2=0.) for i in range(a,z+1)]),terminal=dict(state='suspended',release=False))

class Tests(unittest.TestCase):
    def test_two_masses_three_native_rates_continuous_arrest(self):
        for k in (0,1):
            controls=[]
            for hz in (120,240,480):
                s=spec(hz,k);o=V.solve(s);c=V.validate_trace(s,o);controls.append(o)
                self.assertEqual(c['status'],'NEEDS REVIEW');self.assertTrue(c['requires_coupled_3d'])
                self.assertEqual(o['samples'][0]['i'],s['contact']['acquire_i']);self.assertEqual(o['samples'][-1]['i'],hz)
                self.assertAlmostEqual(o['samples'][-1]['v_y_mps'],0.,places=7)
                self.assertAlmostEqual(o['samples'][-1]['on_held_N'][1],s['held']['mass_kg']['value']*9.81,places=7)
                self.assertGreater(o['metrics']['peak_force_N'],o['samples'][-1]['on_held_N'][1])
                self.assertGreater(o['metrics']['arrest_travel_m'],.1)
            for o in controls[1:]:
                self.assertEqual(controls[0]['metrics'],o['metrics'])
        a=V.solve(spec(kind=0));b=V.solve(spec(kind=1))
        self.assertAlmostEqual(b['metrics']['peak_force_N']/a['metrics']['peak_force_N'],82/48,places=7)
        self.assertAlmostEqual(b['metrics']['arrest_travel_m'],a['metrics']['arrest_travel_m'],places=7)
    def test_unmeasured_or_impossible_refused(self):
        for kind in ('capacity','rise','ground','clearance','multi','horizontal','release','wrong-holder','missing-sample','duplicate-tick','gravity','support','float-index','evidence'):
            s=spec()
            if kind=='capacity':s['capacity']['grip_force_N']['value']=500
            elif kind=='rise':s['capacity']['grip_force_rate_N_per_s']['value']=100
            elif kind=='ground':s['capacity']['holder_ground_force_N']['value']=1500
            elif kind=='clearance':s['clearance']['value']=.1
            elif kind=='multi':s['contact']['mode']='multiple'
            elif kind=='horizontal':s['initial']['velocity_xz_mps']=[.1,0]
            elif kind=='release':s['terminal']['release']=True
            elif kind=='wrong-holder':s['contact']['holder']='another'
            elif kind=='missing-sample':s['holder_accel']['samples'].pop(2)
            elif kind=='duplicate-tick':s['holder_accel']['samples'][2]['i']-=1
            elif kind=='gravity':s['gravity']['value']=0
            elif kind=='support':s['holder']['support']['mode']='unknown'
            elif kind=='float-index':s['contact']['acquire_i']=24.0
            else:s['held']['mass_kg']['evidence']['sha256']='not measured'
            with self.subTest(kind=kind),self.assertRaises(ValueError):V.solve(s)
    def test_independent_trace_faults(self):
        s=spec();good=V.solve(s);self.assertEqual(V.validate_trace(s,good)['status'],'NEEDS REVIEW')
        for kind in ('offset','delete','force','position','velocity','reaction','summary','release','approval','continuous'):
            o=copy.deepcopy(good);r=o['samples'][20]
            if kind=='offset':r['i']+=1
            elif kind=='delete':o['samples'].pop(20)
            elif kind=='force':r['on_holder_N'][1]+=5
            elif kind=='position':r['y_m']+=.01
            elif kind=='velocity':r['v_y_mps']+=.2
            elif kind=='reaction':r['holder_ground_N']+=1
            elif kind=='summary':o['metrics']['peak_force_N']=100
            elif kind=='release':o['samples'][-1]['on_held_N'][1]=0
            elif kind=='continuous':o['continuous']['force_N_coefficients'][3]+=1.
            else:o['diagnostic_only']=False
            with self.subTest(kind=kind),self.assertRaises(ValueError):V.validate_trace(s,o)
    def test_cli_validates_and_does_not_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);a=p/'source.json';b=p/'trace.json';a.write_text(json.dumps(spec()))
            cli=[sys.executable,str(Path(V.__file__))]
            self.assertEqual(subprocess.run(cli+[str(a),str(b)],capture_output=True).returncode,0)
            raw=b.read_bytes()
            self.assertEqual(subprocess.run(cli+['--validate',str(a),str(b)],capture_output=True).returncode,0)
            self.assertEqual(subprocess.run(cli+[str(a),str(b)],capture_output=True).returncode,2)
            self.assertEqual(b.read_bytes(),raw)
            o=json.loads(raw);o['continuous']['force_N_coefficients'][3]+=1.;b.write_text(json.dumps(o))
            self.assertEqual(subprocess.run(cli+['--validate',str(a),str(b)],capture_output=True).returncode,2)
    def test_main_solver_never_silently_accepts_vertical_proxy(self):
        s=scene();r=next(x for x in s['requests'] if x['verb']=='slip');r['verb']='fall';r['i']=[400,700];r['phases']={'lean':[400,450],'tip':[450,500],'flight':[500,700]};r['params']={}
        req=next(x for x in s['requests'] if x['verb']=='support');req['params']={'vertical_arrest':spec()}
        with tempfile.TemporaryDirectory() as d:
            m,r=F.S.solve(s,{'tall':F.numeric_skeleton(Path(d),'tall')});self.assertIsNone(m);self.assertTrue(any('vertical fall arrest' in q['why'] for q in r),r)
        # Same contract attached to a purely horizontal slip is not interpreted as valid.
        s=scene();req=next(x for x in s['requests'] if x['verb']=='support');req['params']={'vertical_arrest':spec()}
        with tempfile.TemporaryDirectory() as d:
            m,r=F.S.solve(s,{'tall':F.numeric_skeleton(Path(d),'tall')});self.assertIsNone(m);self.assertTrue(any('cannot be silently interpreted' in q['why'] for q in r),r)
if __name__=='__main__':unittest.main(verbosity=2)
