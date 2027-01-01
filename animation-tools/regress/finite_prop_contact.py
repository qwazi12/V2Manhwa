"""Exact source native prop shape / support cross-section and closed fixed volume.
Numeric fixture supports/material only; no force, source approval or media.
"""
import copy,sys,tempfile,unittest,math,json
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from regress.f6_passive_support_native import fixture
from regress.f6_plan_world import data,compile
from motion import stage as ST,layout as L,solve as SOL
from world import prop_continuity as PC,actor_state as ACT,motion3_air as AIR,plan_world as PW

def world_record(P,S,M,target):
    # Exact independent synthetic source-world directives with only a
    # separately measured numerical attention/hair proxy, not model truth.
    _,_,d=data(1);w=P['characters'][0]['id'];n=M['samples_n'];look=next(a for a in P['actions'] if a['verb']=='look');per=int(ACT.MotionClock.from_motion(M).hz/24);i=P['timing']['actions'][look['id']]['effect']*per
    d['plan_sha256']=PW.raw_sha(PW.canon(P));d['stage_sha256']=PW.raw_sha(PW.canon(S));a=M['samples'][0]['actors'][w];pt=ACT.add(a['joints']['head'],ACT.mul(ACT.head_dir(M,0,w),3.))
    row=dict(i=[0,i-1],condition='healthy',intent='waiting as source',attention=dict(kind='point',point_m=list(pt)),breathing=True,still_reason='synthetic source waiting',source='independent numeric fixture directive')
    d['actors']={w:[row,dict(row,i=[i,n-1],attention=dict(kind='prop',prop=target))]};d['props']={target:dict(source='synthetic inert shape',max_speed_mps=1.,attachments=[])}
    air=d['air'];eid=w+'-hair';air['scope']=[dict(id=eid,kind='hair',mode='tether',anchor=dict(actor=w,joint='head'),source='synthetic material fixture',source_sha256='1'*64,fixture=True)];e=air['entities'][0];e.update(id=eid,anchor=dict(actor=w,joint='head'));e['exposure']['samples']=[dict(i=j,factor=1.) for j in range(n)];a,b=AIR.anchor_rows(ACT.MotionClock.from_motion(M),M,e['anchor'])[:2];e['initial_tip_velocity_mps']=[float((y-x)*240) for x,y in zip(a,b)]
    air['field']['samples']=[dict(i=j,velocity_mps=[0,0,0]) for j in range(n)];air['coverage']=[dict(id=x['id'],effects=[eid] if x['id']==w else [],source='synthetic independent material roster',fixture=True,none_reason='rigid fixture asset') for x in S['people']+S['things']+S['objects']]
    d=compile(P,S,d,M,diagnostic=True);assert d['actor_state_plan'] is not None,d['unresolved'];assert d['air_spec'] is not None,d['unresolved']
    return (P,S,M,d['actor_state_plan'],d['tracks']['actor'],d['air_roster'],d['air_spec'],d['tracks']['air'])

def patch(x,y,z,r):return np.array([[x-r,y,z-r],[x-r,y,z+r],[x+r,y,z+r],[x+r,y,z-r]],float)
class Tests(unittest.TestCase):
    def test_tilted_corner_projection_is_not_plane_contact(self):
        # Rigid slender box tilted in X/Y: a below-plane corner can project
        # into the patch while the actual body cross-section lies elsewhere.
        a=math.pi/4;Q=np.array([[math.cos(a),-math.sin(a),0.],[math.sin(a),math.cos(a),0.],[0.,0.,1.]])
        V=np.array([[x,y,z] for x in (-.05,.05) for y in (-1.,1.) for z in (-.05,.05)])@Q.T
        v=next(v for v in V if v[1]<-.5);small=patch(float(v[0]),0.,float(v[2]),.02);n=np.array([0.,1.,0.]);self.assertTrue(PC.B.inside(small,n,np.array([v[0],0.,v[2]])))
        self.assertEqual(PC.support(V,{'finite':(small,n)})[1],[])
        self.assertEqual(PC.support(V,{'finite':(patch(0.,0.,0.,.02),n)})[1],['finite'])
    def test_two_actual_source_native_geometry(self):
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                h=Path(td)/str(k);h.mkdir();P,raw,C,ss,paths,claim=fixture(h,k);S=ST.from_plan(P,L.generate(raw,C,ss)['layout']);M,why=SOL.solve(S,paths);self.assertIsNotNone(M,why);target=claim['target'];support=claim['support'];o=next(o for o in M['objects'] if o['id']==target);thing=next(t for t in S['things'] if t['id']==target)
                args=world_record(P,S,M,target);r=PC.analyze(*args);self.assertFalse(r['production_eligible']);self.assertEqual(r['props'][target]['rest'],M['samples_n']);self.assertEqual(r['props'][target]['unknown_support'],0)
                # Exact native target volume and independently authored
                # closed support faces. Positive full top contact is not
                # material penetration; lowered target intersects solid.
                V,F=PC.hull_shape(thing,[v for v in M['surfaces'] if v['object']==target]);Q,p=PC.transform(o,0);A=V@Q.T+p;faces=[(v@Q.T+p,Q@norm) for v,norm in F];wo=next(o for o in M['objects'] if o['id']==support);R0,p0=PC.transform(wo,0);wf=[]
                for f in M['surfaces']:
                    if f['object']==support:
                        v,n=PC.B.polygon(f['local'],f['id']);wf.append((v@R0.T+p0,R0@n))
                W=np.concatenate([v for v,n in wf]);self.assertFalse(PC.overlap(A,faces,W,wf));dy=(A[:,1].max()-A[:,1].min())/2;delta=np.array([0.,-dy,0.]);self.assertTrue(PC.overlap(A+delta,[(v+delta,n) for v,n in faces],W,wf))
                # A tiny finite top inside the actual native prop footprint
                # is crossed at the middle of a hypothetical motion. No
                # below-plane corner projects within it (old false pass).
                x,y,z=p;small=patch(x,y,z,min(np.ptp(A[:,0]),np.ptp(A[:,2]))/8);normal=np.array([0.,1.,0.]);below=A+delta
                self.assertFalse(any(PC.B.inside(small,normal,np.array([v[0],y,v[2]])) for v in below if v[1]<y-PC.EPS));self.assertEqual(PC.support(below,{'finite patch':(small,normal)})[1],['finite patch']);self.assertEqual(PC.support(A,{'finite patch':(small,normal)})[0],[])
                self.assertEqual(PC.support(below+np.array([1.,0.,0.]),{'finite patch':(small,normal)})[1],[]);self.assertEqual(PC.support(A+np.array([0.,.01,0.]),{'finite patch':(small,normal)})[1],[])
                # Exact named support remains a separate source condition;
                # false native claim of another support cannot replace it.
                bad=copy.deepcopy(M);bad['things'][target]['grip_state'][0]['support']=P['opening']['things'][support]['at'];aa=list(args);aa[2]=bad;aa[4]=ACT.compile_state(bad,aa[3]);aa[7]=AIR.simulate(bad,aa[6]);self.assertRaises(ValueError,PC.analyze,*aa)
                print('actual source fixed support',target,support,'finite cross-section and closed contact',flush=True)
    def test_two_actual_declared_carry_shape_crossings(self):
        from regress.f6_prop_carry import source
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                root=Path(td)/str(k);root.mkdir();S,rig,P,lay,w=source(k,root);M,why=SOL.solve(S,{S['people'][0]['skeleton']:rig});self.assertIsNotNone(M,why);S=json.loads(PW.canon(S));M=json.loads(PW.canon(M));pid=w['target'];thing=next(t for t in S['things'] if t['id']==pid);obj=next(o for o in M['objects'] if o['id']==pid);V,F=PC.hull_shape(thing,[f for f in M['surfaces'] if f['object']==pid]);tr=next(iter(M['supported_grips'].values()))['transport'];a,b=tr['phases']['carry'];mid=(a+b)//2;Q,p=PC.transform(obj,mid);A=V@Q.T+p
                # Actual carried rigid prop and exact independently stated
                # source/destination finite planes: no sampled crossing in
                # held transit. Separate adversarial finite narrow plane at
                # the actual moving prop's midpoint, no changed source plan.
                for sid in (tr['source_surface'],tr['destination_surface']):
                    s=next(s for s in S['surfaces'] if s['id']==sid);poly,n=PC.B.polygon(s['local'],sid);R0,p0=PC.transform(next(o for o in M['objects'] if o['id']==s['object']),0);self.assertFalse(PC.support(A,{sid:(poly@R0.T+p0,R0@n)})[1])
                x,y,z=A.mean(axis=0);small=patch(x,y,z,min(np.ptp(A[:,0]),np.ptp(A[:,2]))/10);n=np.array([0.,1.,0.]);self.assertFalse(any(PC.B.inside(small,n,np.array([v[0],y,v[2]])) for v in A if v[1]<y-PC.EPS));self.assertEqual(PC.support(A,{'adversarial calibrated finite top':(small,n)})[1],['adversarial calibrated finite top']);print('actual declared carried prop',pid,'native tick',mid,flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
