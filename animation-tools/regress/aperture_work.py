"""Independent original numerical hinged lid/gate contexts, no media."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from world import aperture_work as A
from regress.f5_source_plan_effects import make,entity,event,ref
from motion import camera as C
import numpy as np
def fixture(k):
    person,prop,place=('clerk','box','room') if k==0 else ('gardener','gate','yard')
    text=f'A {person} opens a {prop} in a {place}. The {person} waits. The {person} closes the {prop}.'
    rows=[entity(person,1,'A '+person,'person',person),entity(prop,1,'a '+prop,'thing',prop),entity(place,1,'a '+place,'place',place),
        event('opening',1,'opens','open',person,target=prop,places=[['in',place]]),ref('p2',2,'The '+person,person),event('waiting',2,'waits','wait',person),
        ref('p3',3,'The '+person,person),ref('r3',3,'the '+prop,prop),event('closing',3,'closes','close',person,target=prop)]
    reading,plan=make(text,rows);s=plan['source'];sid=plan['places'][0]['surfaces'][0]['id']
    height=.6 if k==0 else 1.5
    layout=dict(people={person:dict(skeleton='fixture-rig',at=[0,0],surface=sid,facing=0)},things={prop:dict(shape=dict(kind='box',size=[.8,height,.8]),mass=dict(value=2,source='fixture author metric assumption'),at=dict(surface=sid,p=[1.,0.]))},surfaces={sid:dict(object='platform',friction=dict(value=.8,source='fixture finite surface'),local=[[-4,0,-4],[-4,0,4],[4,0,4],[4,0,-4]])},objects=[dict(id='platform',static=True,p=[0,0,0],q=[1,0,0,0])],requests={a['id']:dict(target=dict(point=[0,0,0])) for a in plan['actions']})
    ops=[q for q in A.SSE.compile_obligations(s,plan,reading)['obligations'] if q['field']=='aperture'];per=10
    d=dict(target=prop,geometry_source='independent original author finite hinge candidate',initial_state='closed',initial_state_authority='AUTHOR_INFERRED_CANDIDATE',hinge_axis_local=[-1,0,0] if not k else [0,1,0],hinge_pivot_local_m=[0,.55,-.4] if not k else [-.4,.5,-.4],leaf_min_local_m=[-.4,.55,-.4] if not k else [-.4,.02,-.4],leaf_max_local_m=[.4,.6,.4] if not k else [.4,1.5,-.32],open_angle_deg=75. if not k else 95.,max_speed_deg_s=1000.,max_accel_deg_s2=10000.,transitions=[dict(obligation=q['id'],start_i=q['plan_window'][0]*per,end_i=q['effect_frame']*per) for q in ops])
    author=dict(format=A.AUTHOR,authority='AUTHOR_GEOMETRY_CANDIDATE',plan_semantic_sha256=plan['plan_sha256'],mechanisms=[d])
    return s,reading,plan,layout,author
class Tests(unittest.TestCase):
    def test_two_reversible_sources(self):
        for k in (0,1):
            f=fixture(k);r=A.work(*f);m=r['mechanisms'][0];rows=m['samples'];events=m['events']
            self.assertEqual([x['to_state'] for x in events],['open','closed'])
            self.assertAlmostEqual(rows[events[0]['i'][1]]['angle_deg'],f[-1]['mechanisms'][0]['open_angle_deg'])
            self.assertEqual(rows[-1]['angle_deg'],0.)
            self.assertTrue(all(x['angle_deg']==rows[events[0]['i'][1]]['angle_deg'] for x in rows[events[0]['i'][1]:events[1]['i'][0]]))
            self.assertEqual(rows[0]['leaf_vertices_world_m'],rows[-1]['leaf_vertices_world_m'])
            for x,y in zip(m['cuts'],m['cuts'][1:]):
                self.assertEqual(x['i'][1],y['i'][0]);self.assertEqual(x['exit_angle_deg'],y['entry_angle_deg'])
            self.assertFalse(r['physical_verified']);self.assertFalse(r['production_eligible']);self.assertTrue(m['requires_native_rigid_prop_replacement'])
            self.assertTrue(any('not built' in x['why'] or 'no movement' in x['why'] or 'unsupported' in x['why'] for x in r['stage_unresolved']))
            # Two camera viewpoints project the same world geometry. Camera
            # change does not mutate the persistent source geometry.
            q=np.asarray(rows[events[0]['i'][1]]['leaf_vertices_world_m'])
            pix=[]
            for eye in ([4.,3.,5.],[-3.,2.,5.]):
                M=C.projection(np.array(eye),np.array([1.,.5,0.]),50.,960,540);at=rows[events[0]['i'][1]]
                c=dict(i=at['i'],eye_m=list(eye),target_m=[1.,.5,0.],horizontal_fov_deg=50.,matrix=M.tolist());z=A.project_sample(at,c,[960,540])
                self.assertFalse(z['actual_visibility_verified']);self.assertEqual(z['world_sample_sha256'],A.SSE.ACT.digest(at))
                pix.append([v['pixel'] for v in z['vertices']])
            self.assertFalse(np.allclose(pix[0],pix[1]))
    def test_wrong_geometry_and_clock(self):
        for k in ('axis','pivot','leaf','timing','speed','support','floor'):
            s,r,p,l,d=fixture(0);a=d['mechanisms'][0]
            if k=='axis':a['hinge_axis_local']=[2,0,0]
            elif k=='pivot':a['hinge_pivot_local_m']=[0,0,0]
            elif k=='leaf':a['leaf_max_local_m'][0]=2
            elif k=='timing':a['transitions'][0]['end_i']-=1
            elif k=='speed':a['max_speed_deg_s']=.001
            elif k=='support':l['things']['box']['at']['p']=[99.,0.]
            else:a['hinge_axis_local']=[1,0,0];a['open_angle_deg']=170.
            with self.subTest(k=k),self.assertRaises((ValueError,A.PC.Hold)):A.work(s,r,p,l,d)
    def test_wrong_identity_state_and_mode(self):
        for k in ('target','missing','source','initial','duplicate','version'):
            s,r,p,l,d=fixture(1);a=d['mechanisms'][0]
            if k=='target':a['target']='foreign'
            elif k=='missing':a['transitions'].pop()
            elif k=='source':a['transitions'][0]['obligation']='f'*64
            elif k=='initial':a['initial_state']='open'
            elif k=='duplicate':d['mechanisms'].append(a)
            else:d['plan_semantic_sha256']='0'*64
            with self.subTest(k=k),self.assertRaises((ValueError,A.PC.Hold)):A.work(s,r,p,l,d)
        self.assertFalse(A.stage_metadata(None,None,None,[],[],None,None)['production_release'])
        with self.assertRaises(ValueError):A.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
if __name__=='__main__':unittest.main(verbosity=2)
