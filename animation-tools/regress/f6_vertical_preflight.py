"""Two unrelated synthetic body/footprint controls and planted numerical
wrench/clearance/grip faults. Actual solver/F3 integration stays held."""
import copy,sys,tempfile,unittest,json
from pathlib import Path
import numpy as np
from f6_vertical_arrest import spec,E,q
import vertical_preflight as W
import vertical_arrest as V

def control(hz=240,morph=0):
    s=spec(hz,morph);trace=V.solve(s);a=s['contact']['acquire_i'];z=s['contact']['hold_end_i'];n=z-a+1
    h='helper';o='fallen';m=s['held']['mass_kg']['value'];mh=s['holder']['mass_kg']['value']
    # Pure mechanical fixture only: two body masses, independent distinct
    # support polygons, horizontal COM lever arm. No human pose generated.
    x=.16 if morph==0 else .23; width=.22 if morph==0 else .32;depth=.19 if morph==0 else .25
    Y=np.asarray([row['y_m'] for row in trace['samples']])
    comH=np.tile([0.,1.05 if morph==0 else 1.18,0.],(n,1));comO=np.column_stack((np.full(n,x),Y,np.zeros(n)))
    contact=comO+[0.,.40 if morph==0 else .51,0.]
    foot=lambda c:np.asarray([[c-width,0,-depth],[c+width,0,-depth],[c+width,0,depth],[c-width,0,depth]])
    supports=[dict(patch=k,surface='deck',vertices=foot(center).tolist(),normal=[0,1,0],mu=.65) for k,center in [('Lsole',-.09),('Rsole',.09)]]
    cal=dict(format=W.FORMAT,motion_sha256='a'*64,world_sha256=s['holder']['support']['world_sha256'],
        body={w:dict(principal_inertia_kg_m2=[[.1,1.]]*3,evidence=copy.deepcopy(E)) for w in (h,o)},
        support_caps={k:q(3500 if morph else 2000) for k in ('Lsole','Rsole')},
        angular_rates={w:dict(evidence=copy.deepcopy(E),samples=[dict(i=i,dH_dt_Nm=[0.,0.,0.]) for i in range(a,z+1)]) for w in (h,o)},
        world_coverage=copy.deepcopy(E))
    geom=dict(motion_sha256=cal['motion_sha256'],world_sha256=cal['world_sha256'],ticks=list(range(a,z+1)),
        com={h:comH.tolist(),o:comO.tolist()},palm=contact.tolist(),material=contact.tolist(),grip_held=[True]*n,supports=[copy.deepcopy(supports) for _ in range(n)],held_clearance_m=[.2]*n)
    return s,trace,cal,geom

class Tests(unittest.TestCase):
    def test_two_morphologies_and_native_rates(self):
        # Exact continuous model at three native clocks, no media.
        for morph in (0,1):
            reactions=[]
            for hz in (120,240,480):
                s,t,c,g=control(hz,morph);r=W.witness(s,t,c,g)
                self.assertEqual(r['status'],'NEEDS REVIEW');self.assertFalse(r['production_approved'])
                self.assertEqual(r['native_ticks'],len(g['ticks']));self.assertGreater(r['peak_holder_reaction_N'],t['samples'][-1]['holder_ground_N'])
                self.assertTrue(all(np.linalg.norm(np.asarray(w['on_holder_N'])+w['on_held_N'])<1e-9 for w in r['witnesses']))
                reactions.append(r['peak_holder_reaction_N'])
            self.assertLess(max(reactions)-min(reactions),1.)
    def test_overloaded_ground(self):
        s,t,c,g=control(120)
        for val in c['support_caps'].values():val['value']=400
        with self.assertRaisesRegex(ValueError,'finite support wrench'):W.witness(s,t,c,g)
    def test_floating_held_body(self):
        s,t,c,g=control(120)
        for r in g['com']['fallen']:r[1]=1.7
        with self.assertRaisesRegex(ValueError,'COM does not follow'):W.witness(s,t,c,g)
    def test_through_floor(self):
        s,t,c,g=control(120);g['held_clearance_m'][5]=-.03
        with self.assertRaisesRegex(ValueError,'penetrates'):W.witness(s,t,c,g)
    def test_grip_gap_and_wrong_torque(self):
        for f in ('gap','open','torque'):
            s,t,c,g=control(120)
            if f=='gap':g['palm'][0][0]+=.06
            elif f=='open':g['grip_held'][5]=False
            else:
                for p in g['material']:p[0]+=.02
                g['palm']=copy.deepcopy(g['material'])
            with self.assertRaises(ValueError):W.witness(s,t,c,g)
    def test_lever_arm_outside_finite_support(self):
        s,t,c,g=control(120)
        # Grip aligned with suspended COM but outside the holder's support
        # polygon, causing an unbalanced native torque even though vertical
        # net force capacity alone would have passed.
        for p in g['com']['fallen']:p[0]+=1.1
        for p in g['material']:p[0]+=1.1
        g['palm']=copy.deepcopy(g['material'])
        with self.assertRaisesRegex(ValueError,'finite support wrench'):W.witness(s,t,c,g)
    def test_fixed_support_drift(self):
        s,t,c,g=control(120)
        for p in g['supports'][1][0]['vertices']:p[0]+=.01
        with self.assertRaisesRegex(ValueError,'footprint moved'):W.witness(s,t,c,g)
    def test_unknown_material_or_missing_torque(self):
        for f in ('missing','friction','duplicate','tick','world','multi'):
            s,t,c,g=control(120)
            if f=='missing':c['angular_rates']['helper']['samples'].pop()
            elif f=='friction':g['supports'][2][0]['mu']=None
            elif f=='duplicate':g['supports'][0].append(copy.deepcopy(g['supports'][0][0]))
            elif f=='tick':g['ticks'][2]=g['ticks'][1]
            elif f=='world':g['world_sha256']='b'*64
            else:s['contact']['mode']='multiple grips'
            with self.assertRaises((ValueError,TypeError)):W.witness(s,t,c,g)
    def test_actual_articulated_f3_refusal(self):
        # Real existing generic horizontal catch (not a suspended solution)
        # must not be passed off as vertical. Planted pose shift additionally
        # exercises actual unmodified F3 readers before the preflight.
        import f6_motion as F
        from f6_loaded_catch import scene
        with tempfile.TemporaryDirectory() as d:
            root=Path(d);M,reason=F.S.solve(scene(),{'tall':F.numeric_skeleton(root,'tall')});self.assertIsNotNone(M,reason)
            path=root/'motion.json';path.write_text(F.S.text(M))
            s=spec();s['contact'].update(held='receiver',holder='helper',hold_end_i=M['samples_n']-1)
            s['samples_n']=M['samples_n']
            for role,actor in [('held','receiver'),('holder','helper')]:
                s[role]['id']=actor;s[role]['skeleton_sha256']=M['skeletons'][actor]['sha256'];s[role]['mass_kg']=q(70)
            s['holder']['support']['world_sha256']=V.digest(dict(objects=M['objects'],surfaces=M['surfaces']))
            s['capacity'].update(grip_force_N=q(5000),grip_force_rate_N_per_s=q(50000),holder_ground_force_N=q(8000))
            s['holder_accel']['samples']=[dict(i=i,a_y_mps2=0.) for i in range(s['contact']['acquire_i'],s['samples_n'])]
            t=V.solve(s);cal=dict(motion_sha256=W.hashlib.sha256(path.read_bytes()).hexdigest(),world_sha256=s['holder']['support']['world_sha256'])
            with self.assertRaisesRegex(ValueError,'actual grip interval/lifecycle'):W.measured(path,s,t,cal)
            # Inject physically impossible 70 cm instantaneous downward move
            # in exact whole actor FK, i.e. not a stale joint-only mismatch.
            r=M['samples'][300]['actors']['helper'];r['root']['p'][1]-=.7
            for v in r['joints'].values():v[1]-=.7
            path.write_text(F.S.text(M));cal['motion_sha256']=W.hashlib.sha256(path.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError,'strict F3 refuses'):W.measured(path,s,t,cal)
    def test_point_mass_trace_cannot_claim_actual_f3_motion(self):
        s,t,c,g=control(120)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'motion.json';p.write_text(json.dumps(dict(format='motion-3',basis='rh-yup-m',hz=[120,1],samples_n=121,samples=[dict(i=i,actors={}) for i in range(121)],objects=[],surfaces=[],contacts=[],events=[],skeletons={})))
            c['motion_sha256']=W.hashlib.sha256(p.read_bytes()).hexdigest();c['world_sha256']=s['holder']['support']['world_sha256']=V.digest(dict(objects=[],surfaces=[]));t=V.solve(s)
            with self.assertRaises(ValueError):W.measured(p,s,t,c)
if __name__=='__main__':unittest.main(verbosity=2)
