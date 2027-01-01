"""Ordinary calm scenes, no invented moving effects. Test documentary source
boundary is synthetic; this test cannot supply real owner/material approval.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'studio')]
from regress.approved_world_compile import A,SP,PW,AIR,PC,numeric_skeleton,S
from f5_generality import contract
from plan import planner,story
from motion import layout,stage,worker as W
from world import air_model_qualification as AQ

class Tests(unittest.TestCase):
    def test_two_actual_quiet_native_worlds(self):
        with tempfile.TemporaryDirectory() as t:
            paths={n:numeric_skeleton(Path(t),n) for n in ('tall','small')}
            for where,who,size in [('station','guard','tall'),('yard','clerk','small')]:
                p=planner.make(story.text_source(f'In a {where}, a {who} waits.'),delivery_rates=(24,48,60))
                pb,ct,ss=contract(p,dict(actors={who:(size,0,0,0)},props={}),paths)
                s=stage.from_plan(p,layout.generate(pb,ct,ss)['layout']);m,cam,err=S.solve_bundle(s,paths);self.assertIsNotNone(m,err)
                c=AIR.MotionClock(s['hz'],s['samples_n']);floor=next(x for x in m['objects'] if x['id']=='floor');self.assertTrue(floor['static']);self.assertEqual(len(floor['transforms']),1)
                # The only AIR entity is the *existing* observed native fixed
                # floor, not a synthetic leaf/cloth/particle. The original
                # independently documented material contract is test-only.
                mat=dict(id=where+'-floor-material',kind='data',version=1,fp=W.sha(where.encode()),sha256=W.sha(W.canon(floor)),draft=False);mp=PC.pin(mat)
                src='original test documentary fixed floor material';eid=where+'-floor-rigid'
                scope=dict(id=eid,kind='rigid',mode='rigid',anchor=None,source=src,source_sha256=mat['sha256'])
                entity=dict(id=eid,kind='rigid',mode='rigid',anchor=None,position_m=floor['transforms'][0]['p'],material_source=src)
                field=dict(source='explicit calm fixture field',samples=[dict(i=i,velocity_mps=[0,0,0]) for i in range(c.samples_n)])
                coverage=[dict(id=x['id'],effects=[eid] if x['id']==floor['id'] else [],source='test exact native inventory',none_reason='independently reviewed fixture absence of additional modeled effects') for x in s['people']+s['things']+s['objects']]
                d=dict(format='world-directives-1',plan_sha256=PW.raw_sha(PW.canon(p)),stage_sha256=PW.raw_sha(PW.canon(s)),actors={who:[dict(i=[0,c.terminal_i],condition='healthy',intent='waits in place',attention=dict(kind='point',point_m=[0,1.45,4]),breathing=True,still_reason='source wait',source='fixture authored intent only')]},props={},air=dict(source='explicit independent test effect inventory',scope=[scope],entities=[entity],coverage=coverage,gravity_mps2=[0,-9.81,0],field=field))
                def inputs(d):
                    f,_=SP.slots(d,c.terminal_i,{});q=dict(expected=f,claims={k:dict(v,relation='artifact-hash' if k.endswith('/source_sha256') else 'engineering-assumption',evidence={'artifact':mp,'unit':'test-only'}) for k,v in f.items()},missing=[],raw={'id':'raw'})
                    raw={k:PW.canon(v) for k,v in dict(plan=p,stage=s,directives=d,motion=m).items()};pins={k:PW.raw_sha(v) for k,v in raw.items()};return raw,pins,q
                raw,pins,proof=inputs(d);records={mat['id']:(None,mat)}
                out=PW.strict_json(A.approved_output(raw,pins,proof,records,'world-compile'));self.assertEqual(out['unresolved'],[]);self.assertTrue(out['production_blocking'])
                roster=A.approved_output(raw,pins,proof,records,'air-roster');rp=dict(id='roster',fp='e'*64,version=1,sha256=PW.raw_sha(roster))
                spec=A.approved_output(raw,pins,proof,records,'air-spec',(rp,roster));rs,sspec=PW.strict_json(roster),PW.strict_json(spec)
                q=AQ.numeric_scope(m,sspec,rs,d,{eid:mp},mp,field)
                self.assertEqual([z['mode'] for z in q['entities']],['rigid']);self.assertEqual(q['entities'][0]['owner'],floor['id']);self.assertEqual(q['entities'][0]['model_envelope']['max_sampled_unconstrained_force_N'],0.)
                # No automatic omission or invented material. An empty effect
                # scope and missing source coverage still fail the current path.
                bad=copy.deepcopy(d);bad['air']['scope']=[];bad['air']['entities']=[]
                for row in bad['air']['coverage']:row['effects']=[]
                br,bp,bf=inputs(bad)
                with self.assertRaises(PC.Hold):A.approved_output(br,bp,bf,records,'world-compile')
                bad=copy.deepcopy(d);bad['air']['coverage']=[x for x in bad['air']['coverage'] if x['id']!=who];br,bp,bf=inputs(bad)
                with self.assertRaises(ValueError):A.approved_output(br,bp,bf,records,'world-compile')
if __name__=='__main__':unittest.main()
