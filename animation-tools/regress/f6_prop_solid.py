"""Independent real native closed-prop geometry controls, no media."""
import copy,unittest,tempfile
from pathlib import Path
from unittest.mock import patch
import numpy as np
import f6_hand_continuity as HC
import f6_motion as F
from convex_solid import Solid

def failures(report,rule):return [r for r in report if r['rule']==rule and r['verdict']=='FAIL']
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        # Preserve the actual historical radial-model counterexample,
        # even though the production fitter now refuses it before baking.
        # This test-local injection is NOT a production fallback.
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name);c.controls=[]
        def old_radial(sk,side,faces,R,p,seed,palm_face):return seed,(R,p),dict(pressure='unmeasured')
        with patch('prop_grasp.fit_initial',side_effect=old_radial):
            for k in (0,1):
                s,w,side=HC.stage_for(k,legacy=True);rig=F.numeric_skeleton(c.root,s['people'][0]['skeleton']);sol=F.S.Solver(s,{s['people'][0]['skeleton']:rig});sol.stage_sha=F.S.stage_sha(s);m=sol.run()
                if m is None:raise AssertionError(sol.refused)
                c.controls.append((s,w,side,rig,sol,m))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_finite_material_vs_infinite_opposite_plane(self):
        for s,w,side,rig,sol,m in self.controls:
            obj=s['things'][0]['id'];obs=F.temporal.Motion(m,self.root);K=F.support.Contacts(obs)
            vol=K.solids[obj];self.assertFalse(K.solid_problems)
            self.assertGreaterEqual(len(vol.faces),6)
            # Opposite side negative halfspace is NOT inside closed volume.
            f=vol.faces[0];p=f.points.mean(0)-f.n*2
            self.assertLess(f.height(p),-.1);self.assertFalse(vol.segment_inside(p,p,0));self.assertFalse(vol.capsule_hits(p,p,.01,.001))
            # Segment traverses the entire volume despite two exterior endpoints.
            center=vol.vertices.mean(0);a=center-np.array([2.,0,0]);b=center+np.array([2.,0,0])
            self.assertTrue(vol.capsule_hits(a,b,.002,.001))
            patch=np.asarray([center+[-2,0,-2],center+[2,0,-2],center+[2,0,2],center+[-2,0,2]])
            self.assertTrue(vol.patch_depth(patch,.001))
            # Actual old grip is not approved: opposite-plane alarms are
            # gone, but real thumb/finger/forearm penetration remains.
            f3=F.support.check(m,base=self.root);bad=failures(f3,'SUP-02')
            self.assertTrue(bad);self.assertIn('capsule',bad[0]['observed']);self.assertNotIn('belly',bad[0]['observed'])
            self.assertTrue(any('lack measured opposing digital contacts' in r['observed'] for r in failures(f3,'SUP-03')))
            self.assertTrue(any(r['rule']=='SUP-11' and r['verdict']=='NEEDS REVIEW' and 'pressure' in r['observed'] for r in f3))
    def test_actual_closed_props_clear_of_actor_and_intersect_body(self):
        for s,w,side,rig,sol,m in self.controls:
            obj=s['things'][0]['id'];q=copy.deepcopy(m);q['contacts']=[c for c in q['contacts'] if c['b']['object']!=obj]
            rec=next(o for o in q['objects'] if o['id']==obj)
            # Same valid geometry, static prop at a distant location.
            rec.update(static=True,transforms=[dict(p=[4.,.2,4.],q=[1.,0,0,0])])
            f3=F.support.check(q,base=self.root)
            self.assertFalse(failures(f3,'SUP-02'),[r['observed'] for r in failures(f3,'SUP-02')]);self.assertFalse(failures(f3,'SUP-04'))
            # Move the identical solid directly into actual pelvis.
            rec['transforms'][0]['p']=q['samples'][0]['actors'][w]['joints']['pelvis']
            f3=F.support.check(q,base=self.root)
            self.assertTrue(failures(f3,'SUP-02'))
    def test_malformed_closed_prop_missing_or_reversed_face(self):
        s,w,side,rig,sol,m=self.controls[0];obj=s['things'][0]['id']
        for bad in ('remove','reverse','shift'):
            q=copy.deepcopy(m);f=next(x for x in q['surfaces'] if x['object']==obj)
            if bad=='remove':q['surfaces'].remove(f)
            elif bad=='reverse':f['local'].reverse()
            else:f['local'][0][0]+=.02
            self.assertTrue(failures(F.support.check(q,base=self.root),'SUP-01'))
    def test_wrong_hand_patch_or_forged_contact_refused(self):
        s,w,side,rig,sol,m=self.controls[1];obj=s['things'][0]['id']
        q=copy.deepcopy(m);g=next(c for c in q['contacts'] if c['mode']=='grip')
        g['a']['part']=('R' if side=='L' else 'L')+'hand'
        self.assertTrue(failures(F.support.check(q,base=self.root),'SUP-03'))
        q=copy.deepcopy(m)
        # Deleting actual independently observed finger-pad claims must
        # expose unclaimed contacts rather than magically improve a grip.
        aux=[c for c in q['contacts'] if c['b']['object']==obj and c['mode']=='touch']
        self.assertTrue(aux);q['contacts']=[c for c in q['contacts'] if c not in aux]
        self.assertTrue(failures(F.support.check(q,base=self.root),'SUP-04'))
if __name__=='__main__':unittest.main(verbosity=2)
