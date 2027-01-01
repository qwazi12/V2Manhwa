"""Actual heel-off/toe material contact progression, numerical fixtures only."""
import sys,tempfile,unittest,copy,hashlib
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'motion'),str(ROOT/'regress'),str(ROOT/'studio')]
import f6_motion as F
from motion import foot_roll as FR
def fixture(root,k,old=False,legacy_capsule=False,cross_hinge=False,body_override=None):
    name='adult2' if body_override is not None else 'tall' if k==0 else 'small';b=body_override if body_override is not None else F.F.BODIES[name];o=F.F.offsets(b);w=F.F.widths(b);r=w['foot']/2;side='R' if k==0 else 'L';env={}
    for s in 'LR':
        for kind in ('foot','toes'):
            a=np.array(o[s+'heel'] if kind=='foot' else [0.,0.,0.],float);z=np.array(o[s+'ball'] if kind=='foot' else o[s+'toe'],float);a[1]+=r;z[1]+=r
            if kind=='foot' and not old and not legacy_capsule:z[1]+=.012 if k==0 else .009
            env[s+kind]=dict(a_m=a.tolist(),b_m=z.tolist(),radius_m=r,evidence=dict(kind='synthetic',source='independently declared rolling foot material capsule fixture',sha256='e'*64))
    balls={}
    for s in 'LR':
        ball=o[s+'ball'];length=(ball[2]-o[s+'heel'][2])*.13;balls[s]=dict(center_m=[0.,ball[1],ball[2]-length],half_width_m=w['foot']*.4,half_length_m=length,evidence=dict(kind='synthetic',source='explicit independently calibrated posterior ball bearing',sha256='d'*64))
    sheet=dict(character='fixture-'+name,id='fixture-sheet-'+name,version=1,fixture=True,height=b['height'],offsets=o,widths=w,foot_envelopes=env)
    if cross_hinge:balls[side]['center_m'][2]+=balls[side]['half_length_m']
    if not old:sheet['ball_contacts']=balls
    d=F.SK.build(sheet,'0'*64);d['mass_kg']=58 if body_override is not None else 70 if k==0 else 48;p=root/(name+'.json');F.SK.save(d,p);sk=F.SK.load(p);half=abs(o['Lhip'][0]);leg=sk.length('Lknee')+sk.length('Lankle')
    yaw=0. if k==0 else 65.;R=F.SK.root_matrix(yaw);tr=np.array([0.,0.,0.] if k==0 else [2.,.18,-1.]);fn=lambda x:(R@np.asarray(x)+tr).tolist()
    stand=[0.,-sk.patches['Lsole']['center'][1]+abs(o['Lhip'][1])+.97*leg,-sk.patches['Lsole']['center'][2]];roll=np.asarray(stand)+np.array([(-1 if side=='L' else 1)*half*.15,0.,.012])
    spec=dict(format=FR.KIND,actor='actor'+str(k),skeleton_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),hz=240,samples_n=601,side=side,objects=[dict(id='floor',static=True,transforms=[dict(p=tr.tolist(),q=F.SK.to_quaternion(R))])],surfaces=[dict(id='ground',object='floor',material='fixture floor',friction=dict(value=.8,source='synthetic fixture'),local=[[-1.,0.,-1.],[-1.,0.,1.],[1.,0.,1.],[1.,0.,-1.]])],surface='ground',yaw_deg=yaw,sole_anchors_m={s:fn([half if s=='L' else -half,0,0]) for s in 'LR'},stand_root_m=fn(stand),roll_root_m=fn(roll),phases=dict(raise_start_i=60,raise_end_i=220,lower_start_i=320,lower_end_i=500),pitch_deg=16. if k==0 else 14.,normal_capacity_N={s:d['mass_kg']*20. for s in ('Lsole','Rsole',side+'toe')},min_toe_load_bw=.1,evidence=dict(kind='synthetic-fixture',description='independently declared foot roll geometry and capacity fixture',sha256='f'*64))
    return spec,p
class Tests(unittest.TestCase):
    def test_actual_two_native_heel_rolls(self):
        with tempfile.TemporaryDirectory() as d:
            for k in (0,1):
                h=Path(d)/str(k);h.mkdir();s,r=fixture(h,k);M,z=FR.solve(s,r);print('actual heel roll',k,z['heel_clearance_m'],z['original_reviews'],flush=True)
                mass=F.SK.load(r).data['mass_kg'];self.assertGreaterEqual(min(v['normal_N'].get(s['side']+'toe',0.) for v in z['loads'][220:321])+1e-4,s['min_toe_load_bw']*mass*FR.SP.S.G)
                self.assertEqual(z['original_failures'],0);self.assertFalse(z['production_eligible']);self.assertGreater(z['heel_clearance_m'],.005)
                self.assertTrue(any(c['a']['patch']==s['side']+'toe' and c['mode']=='plant' and c['i']['hold']==[61,499] for c in M['contacts']))
                for fps in (24,48,60):self.assertEqual(len(F.MotionClock.from_motion(M).full_export(fps)),int(2.5*fps))
    def test_old_incompatible_material_and_bad_capacity_refused(self):
        with tempfile.TemporaryDirectory() as d:
            h=Path(d);s,r=fixture(h,0,old=True)
            with self.assertRaises(ValueError):FR.solve(s,r)
            with self.assertRaises(ValueError):fixture(h,0,cross_hinge=True)
            s,r=fixture(h,0,legacy_capsule=True)
            with self.assertRaisesRegex(ValueError,'capsule penetrates'):FR.solve(s,r)
            s,r=fixture(h,0);s['normal_capacity_N']={k:1. for k in s['normal_capacity_N']}
            with self.assertRaises(ValueError):FR.solve(s,r)
if __name__=='__main__':unittest.main()
