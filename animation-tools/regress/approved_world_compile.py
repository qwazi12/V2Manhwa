"""Actual numerical fixtures and explicit mock reviewed source field boundary.
No real material approval, signing, media or processes.
"""
import copy,sys,tempfile,unittest
from unittest.mock import Mock,patch
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from world import approved_world_compile as A,source_proof as SP,plan_world as PW,motion3_air as AIR
from finish import production_cels as PC
from f6_plan_world import data
from f6_motion import numeric_skeleton,S
H='a'*64
class Tests(unittest.TestCase):
    def fixture(self,k):
        p,s,d=data(k);sc=d['air']['scope'][0];sc.pop('fixture');sc['source']='explicit test material hypothesis';sc['source_sha256']=H
        d['air']['entities'][0]['material_source']=sc['source']
        for r in d['air']['coverage']:r.pop('fixture')
        clock=AIR.MotionClock(s['hz'],s['samples_n'])
        material=dict(id='material',kind='data',version=1,fp='b'*64,sha256=H,draft=False)
        records={'material':(None,material)}
        fields,_=SP.slots(d,clock.terminal_i,{})
        claims={k:dict(v,relation='artifact-hash' if k.endswith('/source_sha256') else 'engineering-assumption',evidence={'artifact':PC.pin(material),'unit':'test-fixture'}) for k,v in fields.items()}
        source=dict(expected=fields,claims=claims,missing=[],raw={'id':'raw'})
        return p,s,d,clock,source,records
    def test_two_exact_reviewed_material_scopes(self):
        for k in (0,1):
            p,s,d,c,proof,records=self.fixture(k)
            f=A.material_verifier(d,proof,records,c)
            for r in d['air']['coverage']:self.assertTrue(f(r,None))
            self.assertTrue(f(d['air']['scope'][0],d['air']['entities'][0]))
            e=copy.deepcopy(d['air']['entities'][0]);e['mass_kg']*=2
            self.assertFalse(f(d['air']['scope'][0],e))
            self.assertFalse(f(dict(d['air']['coverage'][0],source='different'),None))
    def test_missing_foreign_or_fixture_material(self):
        p,s,d,c,proof,records=self.fixture(0)
        proof['missing']=[('x','not approved')]
        with self.assertRaises(PC.Hold):A.material_verifier(d,proof,records,c)
        proof['missing']=[];records['material'][1]['sha256']='c'*64
        with self.assertRaisesRegex(ValueError,'foreign, stale'):A.material_verifier(d,proof,records,c)
        records['material'][1]['sha256']=H;proof['claims'].pop('/air/entities/0/mass_kg')
        with self.assertRaisesRegex(ValueError,'omitted/foreign'):A.material_verifier(d,proof,records,c)
        p,s,d,c,proof,records=self.fixture(0);path='/air/scope/0/source_sha256';proof['claims'][path]['relation']='engineering-assumption'
        with self.assertRaisesRegex(ValueError,'registered material source hash'):A.material_verifier(d,proof,records,c)
    def test_wrong_or_unrelated_material_subject(self):
        p,s,d,c,proof,records=self.fixture(0)
        e=d['air']['scope'][0]['id'];who=next(r for r in d['air']['coverage'] if e in r['effects']);other=next(r for r in d['air']['coverage'] if e not in r['effects']);who['effects']=[];other['effects']=[e]
        fields,_=SP.slots(d,c.terminal_i,{})
        proof['expected']=fields;proof['claims']={k:dict(v,relation='artifact-hash' if k.endswith('/source_sha256') else 'engineering-assumption',evidence={'artifact':PC.pin(records['material'][1]),'unit':'test'}) for k,v in fields.items()}
        with self.assertRaisesRegex(ValueError,'different subject'):A.material_verifier(d,proof,records,c)
        p,s,d,c,proof,records=self.fixture(1)
        extra=dict(records['material'][1],id='other',sha256='d'*64);records['other']=(None,extra)
        for k,v in proof['claims'].items():
            if not k.endswith('/source_sha256'):v['evidence']['artifact']=PC.pin(extra)
        with self.assertRaisesRegex(PC.Hold,'effect-specific'):A.material_verifier(d,proof,records,c)
    def test_exact_null_only_when_explicit_absence(self):
        p,s,d,c,proof,records=self.fixture(0)
        row=d['air']['entities'][0];row.update(mode='free',anchor=None,settle_surface=None,no_surface_reason='explicit offscreen free particle no receiver')
        self.assertTrue(SP.explicit_air_null(d,'/air/entities/0/anchor'))
        self.assertTrue(SP.explicit_air_null(d,'/air/entities/0/settle_surface'))
        self.assertFalse(SP.explicit_air_null(d,'/air/entities/0/mass_kg'))
        row.pop('no_surface_reason');self.assertFalse(SP.explicit_air_null(d,'/air/entities/0/settle_surface'))
    def test_wrong_declared_scope_before_source_approval(self):
        m=Mock();m.d={'artifacts':{}}
        records={}
        for i,k in [('p','plan-2'),('s','stage'),('m','motion'),('d','world-directives'),('r','air-roster')]:
            records[i]=(None,dict(id=i,kind=k,draft=False))
        with patch.object(PC,'approved') as approve:
            with self.assertRaisesRegex(ValueError,'selected roles'):A.derive(m,None,records,['p','s','d','r'],[],'air-roster')
            with self.assertRaisesRegex(ValueError,'guard'):A.derive(m,None,records,['p','s','m','d'],['r'],'air-roster')
            approve.assert_not_called()
        c=Mock();c.project={'stages':[{'id':'x','makes':[A.declaration('approved-air-roster','x')],'diagnostic':True,'run':['{py}',A.WORKER,'approved-air-roster']}]}
        with self.assertRaisesRegex(ValueError,'trusted approved'):A.stage_declared(c,dict(id='x'),'air-roster')
    def test_missing_numeric_coverage_vs_explicit_downstream_review(self):
        from world.actor_state import finding
        m=dict(format='motion-3',basis='rh-yup-m',hz=240,samples_n=3,samples=[dict(i=k,actors={'a':{'joints':{'chest':[0,1,0]}}}) for k in range(3)])
        x=finding('ACT-02','NEEDS REVIEW','a','brief calm span lacks measurable chest-motion proxy',[0,2])
        out={'tracks':{'actor_findings':[x],'air_findings':[dict(verdict='PASS')]}}
        with self.assertRaisesRegex(PC.Hold,'numeric coverage'):A.classify_numeric_reviews(out,m)
        m['samples'][1]['actors']['a']['joints'].clear()
        with self.assertRaisesRegex(PC.Hold,'numeric coverage'):A.classify_numeric_reviews(out,m)
        out['tracks']['actor_findings']=[finding('ACT-05','NEEDS REVIEW','a','condition has source record but is not independently diagnosed by joints',[0,2])]
        rows=A.classify_numeric_reviews(out,m);self.assertEqual(rows[0]['review_kind'],'independent-condition-perception');self.assertFalse(rows[0]['approved']);self.assertTrue(PC.hx(rows[0]['finding_sha256']))
        out['tracks']['actor_findings']=[finding('ACT-05','NEEDS REVIEW','a','unsupported condition/posture/action',[0,2])]
        with self.assertRaisesRegex(PC.Hold,'numeric coverage'):A.classify_numeric_reviews(out,m)
        out['tracks']['actor_findings']=[dict(verdict='PASS')];out['tracks']['air_findings']=[finding('AIR3-01','NEEDS REVIEW','all','missing native field')]
        with self.assertRaisesRegex(PC.Hold,'numeric coverage'):A.classify_numeric_reviews(out,m)
    def test_native_directive_requires_approved_continuity_guard(self):
        records={}
        for i,k,parents in [('p','plan-2',[]),('s','stage',['p']),('m','motion',['s']),('d','world-directives',[])]:
            records[i]=(str(i),dict(id=i,kind=k,draft=False,version=1,fp='a'*64,sha256='b'*64,parents=[dict(id=j) for j in parents],guard_parents=[]))
        m=Mock();m.source_ok.return_value=True;c=Mock();c.root=R;c.project={}
        source={'missing':[],'ledger':{'format':SP.NATIVE_FORMAT,'context':{'plan':PC.pin(records['p'][1]),'stage':PC.pin(records['s'][1]),'motion':PC.pin(records['m'][1])}}}
        with patch.object(PC,'approved'),patch.object(SP,'authored',return_value=source):
            with self.assertRaisesRegex(PC.Hold,'requires exact approved continuity'):A.derive(m,c,records,['p','s','m','d'],[],'world-compile')
    def test_actual_two_numeric_worlds(self):
        with tempfile.TemporaryDirectory() as t:
            paths={n:numeric_skeleton(Path(t),n) for n in ('tall','small')}
            for k in (0,1):
                _,_,d,_,proof,records=self.fixture(k)
                from plan import planner,story
                from f5_generality import contract
                from motion import layout,stage
                text,who,size=(('In a station, a guard waits.','guard','tall') if k==0 else ('In a yard, a clerk waits.','clerk','small'))
                p=planner.make(story.text_source(text),delivery_rates=(24,48,60));pb,ct,ss=contract(p,dict(actors={who:(size,0,0,0)},props={}),paths)
                s=stage.from_plan(p,layout.generate(pb,ct,ss)['layout']);c=AIR.MotionClock(s['hz'],s['samples_n'])
                d['plan_sha256']=PW.raw_sha(PW.canon(p));d['stage_sha256']=PW.raw_sha(PW.canon(s))
                d['actors']={who:[dict(i=[0,c.terminal_i],condition='healthy',intent='waits in place',attention=dict(kind='point',point_m=[0,1.45,4]),breathing=True,still_reason='source wait',source='test authored intent only')]};d['props']={}
                ar=d['air'];eid=who+'-hair';ar['scope'][0].update(id=eid,anchor=dict(actor=who,joint='head'));ar['entities'][0].update(id=eid,anchor=dict(actor=who,joint='head'));ar['entities'][0]['exposure']['samples']=[dict(i=i,factor=1.) for i in range(c.samples_n)];ar['field']['samples']=[dict(i=i,velocity_mps=[0,0,0]) for i in range(c.samples_n)]
                ar['coverage']=[dict(id=x['id'],effects=[eid] if x['id']==who else [],source='explicit test inventory',none_reason='no additional authored effects') for x in s['people']+s['things']+s['objects']]
                m,cam,err=S.solve_bundle(s,paths);self.assertIsNotNone(m,err)
                who=p['characters'][0]['id'];a=m['samples'][0]['actors'][who]['joints']['head'];b=m['samples'][1]['actors'][who]['joints']['head']
                d['air']['entities'][0]['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(a,b)]
                fields,_=SP.slots(d,c.terminal_i,{})
                proof['expected']=fields;proof['claims']={k:dict(v,relation='artifact-hash' if k.endswith('/source_sha256') else 'engineering-assumption',evidence={'artifact':PC.pin(records['material'][1]),'unit':'test'}) for k,v in fields.items()}
                raw={k:PW.canon(v) for k,v in dict(plan=p,stage=s,directives=d,motion=m).items()};pins={k:PW.raw_sha(v) for k,v in raw.items()}
                # Actual production numeric kernel only; mock WSP reviewed
                # boundary is explicit, no manifest or production approval.
                out=A.approved_output(raw,pins,proof,records,'world-compile')
                self.assertEqual(PW.strict_json(out)['diagnostic'],False)
                self.assertEqual(PW.strict_json(out)['production_blocking'],True)
                actors=A.approved_output(raw,pins,proof,records,'actor-state-plan')
                self.assertEqual(PW.strict_json(actors)['format'],'actor-state-plan-1')
                roster=A.approved_output(raw,pins,proof,records,'air-roster')
                rp=dict(id='roster',fp='e'*64,version=1,sha256=PW.raw_sha(roster))
                spec=A.approved_output(raw,pins,proof,records,'air-spec',(rp,roster))
                self.assertEqual(PW.strict_json(spec)['entities'][0]['id'],d['air']['scope'][0]['id'])
                with self.assertRaisesRegex(ValueError,'roster bytes'):A.approved_output(raw,pins,proof,records,'air-spec',(rp,roster+b' '))
if __name__=='__main__':unittest.main()
