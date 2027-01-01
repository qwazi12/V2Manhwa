"""Exact numerical terminal reduced-order optimizer tests; no media."""
import copy,math,sys,unittest
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'motion')]
from motion import terminal_balance as B

def fixture(k):
    hz=B.HZ;N=241 if k==0 else 289;T=(N-1)/hz;origin=np.array([.1,-.2] if k==0 else [2.5,1.25]);direction=np.array([0.,1.] if k==0 else [.6,.8]);v0=.6 if k==0 else .8;D=v0*T/2;u=np.arange(N)/(N-1);dist=v0*T*(u-u**4*(2.5-3*u+u*u));ref=origin+dist[:,None]*direction;goal=origin+D*direction;start=120 if k==0 else 960
    def corners(center,half,fore):
        side=np.array([direction[1],-direction[0]]);return [(center+side*x+direction*y).tolist() for x,y in ((-half,-fore),(half,-fore),(half,fore),(-half,fore))]
    rows=[]
    for i in range(N):
        # Distinct bounded finite support geometries, one fixed and one
        # two overlapping calibrated patches across the source interval.
        c=origin+direction*(D/2 if k==0 else (.1 if i<N//2 else D*.8));p=corners(c,.22 if k==0 else .15,.42 if k==0 else .33)
        rows.append(dict(i=start+i,height_m=.72 if k==0 else .55,normal_accel_mps2=9.81,friction=.65 if k==0 else .75,external_accel_xz_mps2=[0.,0.],support_polygon_xz_m=p))
    return dict(format=B.FORMAT,hz=hz,ticks=list(range(start,start+N)),support_plane_y_m=.15 if k else 0.,start=dict(position_m=origin.tolist(),velocity_mps=(v0*direction).tolist(),acceleration_mps2=[0.,0.]),terminal_position_m=goal.tolist(),limits=dict(speed_mps=1.3,accel_mps2=2.5,jerk_mps3=12.,support_margin_m=.005),samples=rows,reference_position_m=ref.tolist(),evidence=dict(kind='synthetic-fixture',sha256='9'*64,description='independent finite material support and explicit numeric incoming/source terminal boundary fixture'),assumptions=dict(horizontal_common_plane=True,angular_momentum_rate_Nm_per_kg=[0.,0.,0.]))
class Tests(unittest.TestCase):
    def test_two_independent_finite_terminal_feasibility_controls(self):
        for k in (0,1):
            s=fixture(k);o=B.solve(s);metrics=B.verify(s,o);print('terminal numerical',k,metrics,flush=True);self.assertFalse(o['production_eligible']);self.assertEqual(o['ticks'],s['ticks']);x=np.asarray(o['position_m']);self.assertTrue(np.max(abs(x[-1]-np.asarray(s['terminal_position_m'])))<1e-8);self.assertGreaterEqual(metrics['minimum_support_margin_m'],s['limits']['support_margin_m']-1e-7)
            self.assertLessEqual(np.linalg.norm(o['velocity_mps'][-1]),1e-8);self.assertLessEqual(np.linalg.norm(o['acceleration_mps2'][-1]),1e-8)
            # Independent verifier on published trajectory, not objective.
            bad=copy.deepcopy(o);bad['position_m'][len(x)//2][0]+=.10
            with self.assertRaises(B.Refused):B.verify(s,bad)
            bad=copy.deepcopy(o);bad['velocity_mps'][-1][0]=.05
            with self.assertRaises(B.Refused):B.verify(s,bad)
            bad=copy.deepcopy(o);bad['metrics']['max_speed_mps']=0.
            with self.assertRaises(B.Refused):B.verify(s,bad)
            bad=copy.deepcopy(s);bad['samples'][10]['friction']*=.99
            with self.assertRaises(B.Refused):B.verify(bad,o)
    def test_impossible_boundaries_and_unknown_support_refused(self):
        for v in ('missing','airborne','duplicate','nonconvex','overforce','edge','short','friction','unknown_angular','boolean','lost_margin'):
            s=fixture(0)
            if v=='missing':s['samples'].pop(50)
            elif v=='airborne':s['samples'][50]['normal_accel_mps2']=0.
            elif v=='duplicate':s['ticks'][10]=s['ticks'][9]
            elif v=='nonconvex':p=s['samples'][50]['support_polygon_xz_m'];s['samples'][50]['support_polygon_xz_m']=[p[0],p[2],p[1],p[3]]
            elif v=='overforce':s['samples'][50]['normal_accel_mps2']=4*B.G
            elif v=='edge':s['terminal_position_m'][1]+=2.
            elif v=='short':
                s['ticks']=s['ticks'][:20];s['samples']=s['samples'][:20];s['reference_position_m']=s['reference_position_m'][:20];s['terminal_position_m']=[.1,-.17]
            elif v=='friction':
                for r in s['samples']:r['friction']=.01
            elif v=='unknown_angular':s['assumptions']['angular_momentum_rate_Nm_per_kg']=[0.,.1,0.]
            elif v=='boolean':s['assumptions']['horizontal_common_plane']=1
            else:s['limits']['support_margin_m']=1.
            with self.assertRaises(B.Refused,msg=v):B.solve(s)
if __name__=='__main__':unittest.main(verbosity=2)
