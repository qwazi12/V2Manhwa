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
    def test_actual_two_numeric_worlds(self):
        with tempfile.TemporaryDirectory() as t:
            paths={n:numeric_skeleton(Path(t),n) for n in ('tall','small')}
            for k in (0,1):
                p,s,d,c,proof,records=self.fixture(k)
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
