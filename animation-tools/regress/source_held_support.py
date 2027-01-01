"""Exact source-held support lifecycle and camera cuts; numeric fixtures only."""
import copy,sys,tempfile,unittest,json
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from plan import schema as PS
from world import source_fixed_support as FS,actor_state as ACT,prop_continuity as PC,plan_world as PW,motion3_air as AIR
from regress.f6_prop_carry import source
from regress.f6_plan_world import data,compile
from motion import solve as SOL

def semantic(P,clock):
    per=int(clock.hz/24);V=PS.View(P);states=[];i=0;cur=P['opening']
    for k in range(clock.samples_n):
        while i<len(V.order) and P['timing']['actions'][V.order[i]]['effect']*per<=k:cur=V.after[V.order[i]];i+=1
        states.append(cur)
    return states

def exact_fixture_ledger(P,S,w):
    # Independent source-only metadata control, not actual geometry motion.
    clock=ACT.MotionClock(S['hz'],S['samples_n']);roles=FS.derive(P,S);states=semantic(P,clock);pid=w['target'];fixed={i:q['surface'] for i,q in roles['fixed'].items()};rows=[]
    for k,st in enumerate(states):
        state=st['things'][pid];owner=state.get('held_by');hand=next(h[0] for h,j in st['people'][owner]['hands'].items() if j==pid) if owner else None;support=fixed.get(state['at']);r=dict(holder=owner,hand=hand,support=support)
        if not rows or any(rows[-1][key]!=v for key,v in r.items()):rows.append(dict(i=[k,k],**r))
        else:rows[-1]['i'][1]=k
    return {'things':{pid:{'grip_state':rows}}},roles,states,clock

def world_record(P,S,M,w):
    _,_,d=data(1);who=w['actor'];n=M['samples_n'];obj=w['target'];g=next(iter(M['supported_grips'].values()));a,b=g['hold'];joint=g['side']+'wrist';o=next(o for o in M['objects'] if o['id']==obj)
    d['stage_sha256']=PW.raw_sha(PW.canon(S));d['plan_sha256']=PW.raw_sha(PW.canon(P));head=M['samples'][0]['actors'][who]['joints']['head'];point=ACT.add(head,ACT.mul(ACT.head_dir(M,0,who),3.))
    d['actors']={who:[dict(i=[0,n-1],condition='healthy',intent='independent source-motion numerical fixture',attention=dict(kind='point',point_m=list(point)),breathing=True,still_reason='source waiting and held prop',source='synthetic fixture no actual physiology authority')]}
    d['props']={obj:dict(source='synthetic native attachment only',max_speed_mps=5.,attachments=[dict(i=[a,b],actor=who,joint=joint,offset_world_m=(np.asarray(o['transforms'][a]['p'])-np.asarray(M['samples'][a]['actors'][who]['joints'][joint])).tolist())])}
    air=d['air'];eid=who+'-hair';air['scope']=[dict(id=eid,kind='hair',mode='tether',anchor=dict(actor=who,joint='head'),source='synthetic material fixture',source_sha256='1'*64,fixture=True)];e=air['entities'][0];e.update(id=eid,anchor=dict(actor=who,joint='head'));e['exposure']['samples']=[dict(i=j,factor=1.) for j in range(n)];q,r=AIR.anchor_rows(ACT.MotionClock.from_motion(M),M,e['anchor'])[:2];e['initial_tip_velocity_mps']=[float((y-x)*240) for x,y in zip(q,r)]
    air['field']['samples']=[dict(i=i,velocity_mps=[0,0,0]) for i in range(n)];air['coverage']=[dict(id=x['id'],effects=[eid] if x['id']==who else [],source='synthetic exact material roster',fixture=True,none_reason='rigid fixed source item') for x in S['people']+S['things']+S['objects']]
    out=compile(P,S,d,M,diagnostic=True);assert out['native_prop_owner_conflicts']==[],out['unresolved'];assert out['actor_state_plan'] is not None and out['air_spec'] is not None,out['unresolved']
    return P,S,M,out['actor_state_plan'],out['tracks']['actor'],out['air_roster'],out['air_spec'],out['tracks']['air']

def replace_sample_field(rows,k,key,value):
    r=next(r for r in rows if r['i'][0]<=k<=r['i'][1]);a,b=r['i'];i=rows.index(r);out=[]
    if a<k:out.append(dict(r,i=[a,k-1]))
    q=dict(r,i=[k,k]);q[key]=value;out.append(q)
    if k<b:out.append(dict(r,i=[k+1,b]))
    rows[i:i+1]=out

class Tests(unittest.TestCase):
    def test_actual_two_native_carry_source_support(self):
        with tempfile.TemporaryDirectory() as td:
            for k in (0,1):
                h=Path(td)/str(k);h.mkdir();S,rig,P,l,w=source(k,h);M,why=SOL.solve(S,{S['people'][0]['skeleton']:rig});self.assertIsNotNone(M,why);S,M,P=[json.loads(PW.canon(x)) for x in (S,M,P)];pid=w['target'];clock=ACT.MotionClock.from_motion(M);roles=FS.derive(P,S);states=semantic(P,clock);self.assertFalse(FS.owner_conflicts(P,M,roles,states,clock))
                args=world_record(P,S,M,w);result=PC.analyze(*args);self.assertFalse(result['production_eligible']);self.assertGreater(result['props'][pid]['attached'],0)
                src=roles['fixed'][w['source_support']]['surface'];dst=roles['fixed'][w['destination_support']]['surface'];per=int(clock.hz/24);g=P['timing']['actions'][w['grip']]['effect']*per;lift=P['timing']['actions'][w['lift']]['effect']*per;place=P['timing']['actions'][w['put_down']]['effect']*per
                cuts=[s['i'][0] for s in S['shots'][1:]];held_cut=next((i for i in cuts if lift<=i<place),None);self.assertIsNotNone(held_cut,cuts)
                for i,wrong in [(g,None),(lift,src),(held_cut,dst),(place,None)]:
                    q=list(copy.deepcopy(args));m=q[2];rows=m['things'][pid]['grip_state'];replace_sample_field(rows,i,'support',wrong);fault=FS.owner_conflicts(P,m,roles,states,clock);self.assertEqual(len(fault),1,fault);self.assertEqual(fault[0]['i'],[i,i]);self.assertEqual(fault[0]['source_owner'],fault[0]['native_owner']);self.assertTrue(fault[0]['source_support_known']);q[4]=ACT.compile_state(m,q[3]);q[7]=AIR.simulate(m,q[6]);self.assertRaisesRegex(ValueError,'native exact source grip/support lifecycle differs',PC.analyze,*q)
                q=list(copy.deepcopy(args));q[2]['things'][pid].pop('grip_state');q[4]=ACT.compile_state(q[2],q[3]);q[7]=AIR.simulate(q[2],q[6]);self.assertRaisesRegex(ValueError,'native exact source grip/support lifecycle differs',PC.analyze,*q)
                print('actual source held support',pid,'offscreen/native cut',held_cut,'exact support events',g,lift,place,flush=True)
    def test_stationary_and_ordered_turn_role(self):
        from regress.f6_supported_acquisition import source as reach
        from regress.f6_native_turn_effects import fixture as turn
        with tempfile.TemporaryDirectory() as td:
            for f in (reach,turn):
                h=Path(td)/f.__name__;h.mkdir();S,rig,P,l,w=f(0,h);m,roles,states,clock=exact_fixture_ledger(P,S,w);pid=w['target'];self.assertFalse(FS.owner_conflicts(P,m,roles,states,clock));i=next(i for i,r in enumerate(states) if r['things'][pid]['held_by'] is not None and r['things'][pid]['at'] in roles['fixed']);rows=m['things'][pid]['grip_state'];replace_sample_field(rows,i,'support',None);fault=FS.owner_conflicts(P,m,roles,states,clock);self.assertEqual(len(fault),1,fault);self.assertEqual(fault[0]['i'],[i,i]);self.assertTrue(fault[0]['source_support_known'])
                m['things'][pid].pop('grip_state');self.assertTrue(all(r['native_state_missing'] for r in FS.owner_conflicts(P,m,roles,states,clock)))
if __name__=='__main__':unittest.main(verbosity=2)
