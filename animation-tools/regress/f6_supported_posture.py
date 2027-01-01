"""Actual seated and rising native motion with two metric body/location cases.
No production art or media. Synthetic seat calibration explicitly fixture."""
import copy,tempfile,unittest
from pathlib import Path
import numpy as np
import f6_motion as F
import supported_posture as P
SK=P.SK
E=dict(kind='synthetic',source='numeric contact fixture only',sha256='1'*64)
def q(v):return dict(value=v,evidence=dict(E))

def fixture(root,name,mode='sit_to_stand'):
    b=F.F.BODIES[name];o=F.F.offsets(b);w=F.F.widths(b);h=b['height'];half=abs(o['Lhip'][0]);width=w['pelvis']
    cal=dict(center_m=[0,-width/2,-width*.2],half_width_m=half*.85,half_depth_m=width*.32,evidence=dict(E))
    sheet=dict(character='fixture-'+name,id='fixture-'+name,version=1,fixture=True,height=h,offsets=o,widths=w,seat_contact=cal)
    d=SK.build(sheet,'0'*64);d['mass_kg']=70 if name=='tall' else 48
    p=root/(name+'.json');SK.save(d,p);sk=SK.load(p)
    tall=name=='tall';chair=h*(.285 if tall else .245);foot_z=h*(.16 if tall else .15)
    ankle_y=-sk.patches['Lsole']['center'][1];root1=[0,ankle_y+abs(o['Lhip'][1])+.97*(sk.length('Lknee')+sk.length('Lankle')),foot_z-sk.patches['Lsole']['center'][2]]
    def surf(i,y,x0,x1,z0,z1):return dict(id=i,object='world',material='synthetic',friction=dict(value=.7,source='fixture'),local=[[x0,y,z0],[x0,y,z1],[x1,y,z1],[x1,y,z0]])
    hz=240;rise=mode=='sit_to_stand';stop=3. if tall else 2.5
    n=int(hz*(stop+.5))+1 if rise else hz*3+1
    s=dict(format=P.RULES,actor='fixture-'+name,skeleton_sha256=P.hashlib.sha256(p.read_bytes()).hexdigest(),hz=hz,samples_n=n,mode=mode,
        objects=[dict(id='world',static=True,transforms=[dict(p=[0,0,0],q=[1,0,0,0])])],
        surfaces=[surf('floor',0,-1,1,-1,1),surf('chair',chair,-half*.94,half*.94,-width*.58,width*.1)],seat_surface='chair',floor_surface='floor',yaw_deg=0,seat_anchor_m=[0,chair,-width*.2],
        sole_anchors_m={side:[half if side=='L' else -half,0,foot_z] for side in 'LR'},stand_root_m=root1 if rise else None,
        phases=dict(sit_end_i=int(hz*.5),lean_end_i=int(hz*1.25),rise_end_i=int(hz*stop)) if rise else {},
        lean_deg=50. if tall else 40.,breath=dict(amplitude_deg=2.,period_s=4.,evidence=dict(E)),
        normal_capacity_N={k:q(d['mass_kg']*20) for k in ('Lsole','Rsole','seat_bottom')},initial_min_seat_bw=.25)
    if not tall:
        # Entire unrelated location moves in 3D. Nothing in the solver is
        # fixed to a global y=0 plane or particular facing.
        yaw=90.;R=SK.root_matrix(yaw);d=np.array([2.,.18,-1.]);s['yaw_deg']=yaw
        s['objects'][0]['transforms']=[dict(p=d.tolist(),q=SK.to_quaternion(R))]
        f=lambda x:(R@np.asarray(x)+d).tolist()
        s['seat_anchor_m']=f(s['seat_anchor_m']);s['sole_anchors_m']={k:f(x) for k,x in s['sole_anchors_m'].items()}
        if rise:s['stand_root_m']=f(s['stand_root_m'])
    return sheet,s,p

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.C={}
        for name in ('tall','small'):
            sheet,s,p=fixture(c.root,name);m,r=P.solve(s,p);c.C[name]=(sheet,s,p,m,r)
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_two_morphologies_actual_stand_and_support(self):
        for name,(sheet,s,p,m,r) in self.C.items():
            self.assertEqual(r['strict_f3_failures'],[]);self.assertTrue(r['usable']);self.assertFalse(r['production_approved'])
            self.assertLess(r['seat_last_touch_i'],s['phases']['rise_end_i']);self.assertGreaterEqual(r['seat_last_touch_i'],s['phases']['lean_end_i'])
            load=r['provisional_loads'];self.assertGreater(load[0]['seat_N'],0);self.assertEqual(load[-1]['seat_N'],0);self.assertGreater(load[-1]['feet_N'],load[0]['feet_N'])
            M=P.T.Motion(m,p.parent);who=s['actor']
            self.assertGreater(M.joint(who,'pelvis')[-1,1]-M.joint(who,'pelvis')[0,1],.1)
            for side in 'LR':
                pts=M.place(who,M.patch(who,side+'sole'),M.patch(who,side+'sole')['points'])
                self.assertLess(float(np.max(np.linalg.norm(pts-pts[0],axis=2))),.00002)
            for rate in (24,48,60):
                self.assertEqual(len(list(P.MotionClock.from_motion(m).full_export(rate))),int((m['samples_n']-1)/m['hz']*rate))
    def test_actual_seated_idle_breath_and_support(self):
        _,s,p=fixture(self.root,'small','seated_idle');m,r=P.solve(s,p);self.assertEqual(r['strict_f3_failures'],[])
        self.assertEqual(r['seat_last_touch_i'],s['samples_n']-1)
        self.assertGreater(r['actual_seated_chest_range_m'],.004)
        self.assertTrue(all(x['seat_N']>0 for x in r['provisional_loads']))
    def test_legacy_seat_geometry_not_invented(self):
        sh,s,p,*_=self.C['tall'];old=copy.deepcopy(sh);old.pop('seat_contact');d=SK.build(old,'0'*64);self.assertNotIn('seat_bottom',d['patches']);self.assertIn('seat',d['patches'])
        oldpath=self.root/'old.json';SK.save(d,oldpath);s=copy.deepcopy(s);s['skeleton_sha256']=P.hashlib.sha256(oldpath.read_bytes()).hexdigest()
        with self.assertRaisesRegex(ValueError,'no calibrated'):P.solve(s,oldpath)
        # Backward source rederivation remains exact when optional geometry absent.
        self.assertFalse(SK.problems(d));self.assertFalse(any(x['verdict']=='FAIL' for x in SK.check_build(d,old,'0'*64)))
    def test_seat_geometry_wrong_or_uncalibrated(self):
        sh,*_=self.C['tall']
        for fault in ('intersect','source','nonfixture'):
            x=copy.deepcopy(sh)
            if fault=='intersect':x['seat_contact']['center_m'][1]=0.
            elif fault=='source':x['seat_contact']['evidence']['sha256']='not-sha'
            else:x['fixture']=False
            with self.assertRaises(ValueError):SK.build(x,'0'*64)
    def test_actual_wrong_chair_anchor_and_missing_capacity(self):
        _,s,p,*_=self.C['small'];x=copy.deepcopy(s);x['seat_anchor_m'][1]+=.07
        with self.assertRaisesRegex(ValueError,'outside finite'):P.solve(x,p)
        x=copy.deepcopy(s);x['normal_capacity_N'].pop('seat_bottom')
        with self.assertRaisesRegex(ValueError,'support requires explicit'):P.solve(x,p)
    def test_actual_ground_wrench_overload_rejected(self):
        _,s,p,m,r=self.C['small'];x=copy.deepcopy(s)
        for v in x['normal_capacity_N'].values():v['value']=1.
        with self.assertRaisesRegex(ValueError,'support wrench not possible'):P.wrench(m,p.parent,x,r['seat_last_touch_i'])
    def test_independent_strict_f3_plant_fault(self):
        _,s,p,m,r=self.C['small'];x=copy.deepcopy(m);a=x['samples'][200]['actors'][s['actor']];a['root']['p'][1]-=.5
        for j in a['joints'].values():j[1]-=.5
        findings=P.T.check(x,base=p.parent)+P.S.check(x,base=p.parent)
        self.assertTrue(any(v['verdict']=='FAIL' for v in findings))
if __name__=='__main__':unittest.main(verbosity=2)
