"""Actual unrelated source loose props: no cumulative resting pose drift across cuts."""
import copy,math,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from f6_plan_world import data,compile,numeric_skeleton,S
from world import prop_continuity as G,actor_state as ACT,motion3_air as AIR,background_plan as B

def fixtures(root):
    from plan import planner,story
    from motion import stage as ST
    from f5_prop_handoff import layout
    from world import plan_world as PW
    from fractions import Fraction
    for k,text in enumerate(('A cook waits by a wooden table. The cook looks at a cup.','A clerk waits by a wooden counter. The clerk looks at a clock.')):
        p=planner.make(story.text_source(text),seconds=6);assert len(p['shots'])==2
        l=layout(p);who=p['characters'][0]['id'];look=next(a for a in p['actions'] if a['verb']=='look');target=look['target']
        key='tall' if k==0 else 'small';l['people'][who]['skeleton']=key
        t=l['things'][target];x,z=t['at']['p'];l['requests'][look['id']]=dict(target=dict(point=[x,t['shape']['size'][1]/2,z]))
        stage=ST.from_plan(p,l);assert not ST.problems(stage)
        rig=numeric_skeleton(root,key);m,cam,why=S.solve_bundle(stage,{key:rig});assert m is not None,why
        _,_,d=data(1,text);n=m['samples_n'];end=n-1;clock=ACT.MotionClock.from_motion(m);per=clock.hz/Fraction(*p['timing']['hz']);i=int(p['timing']['actions'][look['id']]['effect']*per)
        d['plan_sha256']=PW.raw_sha(PW.canon(p));d['stage_sha256']=PW.raw_sha(PW.canon(stage))
        old=d['actors'][who][0];d['actors'][who]=[dict(old,i=[0,i-1]),dict(old,i=[i,end],attention=dict(kind='prop',prop=target))]
        d['air']['field']['samples']=[dict(i=j,velocity_mps=[0,0,0]) for j in range(n)]
        e=d['air']['entities'][0];e['exposure']['samples']=[dict(i=j,factor=1.) for j in range(n)]
        a,b=AIR.anchor_rows(clock,m,e['anchor'])[:2];e['initial_tip_velocity_mps']=[float((v-u)*clock.hz) for u,v in zip(a,b)]
        d['air']['coverage']=[dict(id=x['id'],effects=[e['id']] if x['id']==who else [],source='synthetic exact effect inventory',fixture=True,none_reason='rigid fixture') for x in stage['people']+stage['things']+stage['objects']]
        w=compile(p,stage,d,m,diagnostic=True);assert w['actor_state_plan'] is not None,w['unresolved'];assert w['air_spec'] is not None,w['unresolved']
        yield (p,stage,m,w['actor_state_plan'],w['tracks']['actor'],w['air_roster'],w['air_spec'],w['tracks']['air']),cam,target

def mutate(q,pid,kind,step):
    P,S,M,AP,AT,AR,AS,AA=q;o=next(o for o in M['objects'] if o['id']==pid);base=copy.deepcopy(o['transforms'][0]);o['static']=False;o['transforms']=[]
    for i in range(M['samples_n']):
        t=copy.deepcopy(base)
        if kind=='position':t['p'][0]+=step*i
        else:t['q']=[math.cos(step*i/2),0.,math.sin(step*i/2),0.]
        o['transforms'].append(t)
    q[4]=ACT.compile_state(M,AP);q[7]=AIR.simulate(M,AS)

class Tests(unittest.TestCase):
    def test_actual_two_source_cut_rest_pose(self):
        with tempfile.TemporaryDirectory() as td:
            for source,cam,pid in fixtures(Path(td)):
                out=G.analyze(*source,CAM=cam);self.assertEqual(len(out['cuts']),2);self.assertFalse(out['production_eligible']);self.assertEqual(out['scope']['props'][pid]['segments'][0]['i'],[0,source[2]['samples_n']-1])
                # Both successive position and rotation changes fit the
                # existing 2 µm per-tick numerical tolerance. Crossing a
                # cut or re-slicing state provenance provides no reset.
                for kind in ('position','rotation'):
                    q=list(copy.deepcopy(source));m=q[2];at=m['samples_n']//2;row=next(p for p in q[3]['props'] if p['id']==pid);old=row['states'][0];self.assertEqual(old['mode'],'rest');row['states']=[dict(old,i=[0,at-1]),dict(old,i=[at,m['samples_n']-1],source='independent rest state provenance continuation')]
                    mutate(q,pid,kind,1.5e-6);f=ACT.check(m,q[3],q[4]);self.assertTrue(any(r['rule']=='ACT-PROP' and r['verdict']=='NEEDS REVIEW' and 'cumulative resting prop '+('displacement' if kind=='position' else 'rotation') in r['observed'] for r in f),f)
                    with self.assertRaisesRegex(ValueError,'resting prop cumulative pose drift'):G.analyze(*q)
                # Within a fixed total serialization tolerance, not a new
                # drift allowance at every tick, legitimate rounding passes.
                q=list(copy.deepcopy(source));mutate(q,pid,'position',.5e-6/source[2]['samples_n']);self.assertFalse(G.analyze(*q)['production_eligible'])
                q=list(copy.deepcopy(source));r=next(r for r in q[3]['props'] if r['id']==pid)['states'][0];r['owner']=q[0]['characters'][0]['id'];self.assertEqual(ACT.verdict(ACT.check(q[2],q[3])),'FAIL')
                print('actual source loose prop',pid,'native cut',out['cuts'][1],flush=True)
if __name__=='__main__':unittest.main(verbosity=2)
