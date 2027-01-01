"""Two original typed sources and actual native rig/hinge grasp attempts."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from motion import coupled_aperture as C
from regress.native_aperture import inputs,pin,scope
from regress.f5_source_plan_effects import make,entity,event,ref
from regress.f6_motion import numeric_skeleton
from plan import planner
import numpy as np
def fixture(k):
    f=list(inputs(k));_,_,_,l,a,e,mat,pins=f
    actor,prop,place,side=('clerk','box','room','right') if not k else ('gardener','gate','yard','left')
    text=f'A {actor} waits near a {prop} in a {place}. The {actor} opens the {prop} with his {side} hand. The {actor} waits. The {actor} closes the {prop} with his {side} hand.'
    rows=[entity(actor,1,'A '+actor,'person',actor),entity(prop,1,'a '+prop,'thing',prop),entity(place,1,'a '+place,'place',place),event('nearby',1,'waits','wait',actor,target=prop,places=[['near',prop],['in',place]],already=True),
          ref('p2',2,'The '+actor,actor),ref('t2',2,'the '+prop,prop),event('opening',2,'opens','open',actor,target=prop,hand=side),
          ref('p3',3,'The '+actor,actor),event('waiting',3,'waits','wait',actor),
          ref('p4',4,'The '+actor,actor),ref('t4',4,'the '+prop,prop),event('closing',4,'closes','close',actor,target=prop,hand=side)]
    r,p=make(text,rows);s=p['source'];p=planner.make(s,reading=r,delivery_rates=(24,48,60))
    d=a['mechanisms'][0];a['plan_semantic_sha256']=p['plan_sha256'];ops=[q for q in C.N.A.SSE.compile_obligations(s,p,r)['obligations'] if q['field']=='aperture']
    d['transitions']=[dict(obligation=q['id'],start_i=q['plan_window'][0]*10,end_i=q['effect_frame']*10) for q in ops]
    d['open_angle_deg']=20. if not k else 15.;l['requests']={x['id']:dict(target=dict(point=[0,0,0])) for x in p['actions']};l['people'][actor]['skeleton']='rig'
    if not k:
        l['things'][prop]['shape']['size']=[.38,.98,.38];l['things'][prop]['at']['p']=[-.55,.12]
        d.update(hinge_pivot_local_m=[0,.93,-.19],leaf_min_local_m=[-.19,.93,-.19],leaf_max_local_m=[.19,.98,.19])
        e['mechanisms'][0]['housing_boxes_local_m']=[dict(min_m=[-.19,0,-.19],max_m=[.19,.93,.19])];mount=5;base=[.10,.98,.08];q=[1.,0,0,0];face=0
    else:
        l['things'][prop]['shape']['size']=[.38,1.05,.38];l['things'][prop]['at']['p']=[.50,.20]
        d.update(hinge_pivot_local_m=[-.13,.5,-.19],leaf_min_local_m=[-.13,.02,-.19],leaf_max_local_m=[.19,1.05,-.12])
        e['mechanisms'][0]['housing_boxes_local_m']=[dict(min_m=[-.19,0,-.19],max_m=[-.13,1.05,-.12])];mount=1;base=[.04,.84,-.12];q=[2**-.5,2**-.5,0,0];face=0
    pins['plan']=pin('plan','plan-2',p);pins['layout']=pin('layout','metric-layout',l);pins['author']=pin('author','data',a)
    for x in ('plan','layout','author'):e[x]=copy.deepcopy(pins[x])
    f=[s,r,p,l,a,e,mat,pins];sc=scope(f);state=C.N.native_state(sc);sp=pin('state',C.N.KIND,state)
    lives=[];act={x['event']:x for x in p['actions'] if x['role']=='told'};events={x['id']:x for x in r['events']};allact={x['id']:x for x in p['actions']}
    for x in sc['mechanisms'][0]['events']:
        a0=act[x['event']];reach=next(allact[j['to']] for j in a0['relations'] if j['type']=='after' and allact[j['to']]['verb']=='reach')
        lo,hi=[i*10 for i in p['timing']['actions'][reach['id']]['f']];_,end=[i*10 for i in p['timing']['actions'][a0['id']]['f']]
        aq,rel=x['i'];lives.append(dict(event=x['event'],actor=actor,side=side[0].upper(),side_evidence=C.hand_evidence(s,r,events[x['event']]),approach_i=lo,close_i=(lo+aq)//2,acquire_i=aq,release_i=rel,open_i=(rel+end)//2,withdraw_i=end))
    hd=dict(target=prop,source_ref='original finite authored fixture grip peg',material=sc['mechanisms'][0]['material'],leaf_mount_face=mount,base_leaf_m=base,q_leaf=q,sides=10 if not k else 8,radius_m=.039 if not k else .025,height_m=.24 if not k else .16,palm_face=face,band_m=.09 if not k else .07,approach_clearance_m=.04,events=lives,max_wrist_speed_mps=5.,max_wrist_accel_mps2=150.)
    auth=dict(format=C.AUTHOR,authority='AUTHOR_HANDLE_GEOMETRY_CANDIDATE',state=sp,handles=[hd])
    return s,r,p,l,sc,state,sp,auth
class Cases(unittest.TestCase):
    def test_source_handle_scope(self):
        for k in (0,1):
            s,r,p,l,q,state,sp,a=fixture(k);d=a['handles'][0];scope=q['mechanisms'][0]
            self.assertEqual(len(C.event_contract(s,r,p,scope,d)),2)
            C.exact_handle(d,scope,None)
            bad=copy.deepcopy(d);bad['events'][0]['side']='L' if not k else 'R'
            with self.assertRaises(C.PC.Hold):C.event_contract(s,r,p,scope,bad)
            bad=copy.deepcopy(d);bad['base_leaf_m'][0]+=1
            with self.assertRaises(ValueError):C.exact_handle(bad,scope,None)
            bad=copy.deepcopy(d);bad['events'][0]['acquire_i']+=1
            with self.assertRaises(ValueError):C.event_contract(s,r,p,scope,bad)
    def test_two_actual_source_attempts(self):
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                f=fixture(k);rig=numeric_skeleton(Path(t),'tall' if not k else 'small')
                out=C.run(*f,{'rig':rig})
                print('SOURCE',k,out['status'],out['faults'],flush=True)
                self.assertFalse(out['production_release']);self.assertFalse(out['native_full_motion_approved'])
                if out['status']=='HOLD':
                    self.assertTrue(out['faults']);self.assertFalse(out['event_tracks'])
                    evidence=out['faults'][0]['evidence'];self.assertIn('thumb',evidence['finite_handle_grip_fit']['faces'])
                    self.assertGreaterEqual(len(evidence['finite_handle_grip_fit']['faces']),3)
                    self.assertEqual(evidence['finite_handle_grip_fit']['pressure'],'unmeasured')
                    self.assertEqual(out['faults'][0]['i'],f[-1]['handles'][0]['events'][0]['close_i'])
                else:self.assertEqual(len(out['event_tracks']),2)
    def test_actual_leaf_relative_wrist_primitive(self):
        # Independent already feasible numerical pose controls, not source
        # aperture success. The two actual full source attempts above remain
        # held. Verify our joint update preserves all other actual body rows.
        from regress.f6_vertical_pose import fixture as seed_fixture
        from scipy.spatial.transform import Rotation
        with tempfile.TemporaryDirectory() as t:
            for morph,side in ((0,'L'),(1,'R')):
                sk,_,seed,_,_=seed_fixture(Path(t),morph,side);J,F=C.V.exact_row(sk,seed)
                w,sh,el=side+'wrist',side+'shoulder',side+'elbow';ax=J[w]-J[sh];bend=J[el]-J[sh];bend-=ax*(bend@ax)/(ax@ax)
                # An explicit small test hinge displacement of a rigid
                # material coordinate, not an altered source hinge.
                pivot=J[w]+np.array([.04,.01,0.]);rows=[]
                for i in range(9):
                    R=Rotation.from_rotvec([0.,.015*C.ease(i/8),0.]).as_matrix()
                    target=pivot+R@(J[w]-pivot);orientation=R@F[w]
                    q,X,U=C.pose_target(sk,seed,side,target,orientation,bend,{})
                    self.assertLess(np.linalg.norm(X[w]-target),2e-5);self.assertLess(np.linalg.norm(U[w]-orientation),1e-4)
                    self.assertEqual(q['root'],seed['root'])
                    self.assertTrue(all(q['local'][j]==v for j,v in seed['local'].items() if j not in (sh,el,w)))
                    rows.append(q)
                self.assertEqual(len(rows),9)
        self.assertFalse(C.stage_metadata(None,None,None,[],[],None,None)['production_release'])
        with self.assertRaises(ValueError):C.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
if __name__=='__main__':unittest.main(verbosity=2)
