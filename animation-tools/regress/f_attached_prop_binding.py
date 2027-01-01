"""Actual canonical-rig calibrated grip numeric and independent metadata fixtures only."""
import sys,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'gates')]
from assets import attached_prop_binding as A,component_jobs as CJ
from character import skeleton as SK,fixture as FX
from f_component_jobs import data
from motion import worker as W
from finish import production_cels as PC

def fixture(shape,actor,side,world,alias,entity):
    S,*_=data();b=FX.BODIES[shape];S.update(character=actor,height=b['height'],offsets=FX.offsets(b),widths=FX.widths(b));K=SK.build(S,'1'*64,1);sk=SK.Skeleton(K);pose=sk.grounded({});root,rot=sk.to_local(pose);J,F=sk.fk_local(root,rot,frames=True);hand=side+'hand';patch=side+'palm';center=sk.patch(patch,J,F)['center'].tolist();local=[0.,0.,0.]
    source={'id':'design:'+alias,'sha256':'2'*64};p=dict(id=alias,owner=actor,side=side,socket=side+'wrist',grip_patch=patch,hand_grip_point=K['patches'][patch]['center'],prop_grip_point=local,source=source)
    pack=dict(actor=actor,active_state='current',props=[p]);intent=dict(format=CJ.HISTORICAL_INTENT,canvas=[128,128],active_state='current',views=list(CJ.VIEWS),hair=dict(status='absent',material=None,source_fact='hair-fact'),props=[dict(id=alias,canonical_prop=entity,side=side,material='metal',source_fact='grip-fact-'+entity,prop_grip_point=local)])
    scope=dict(kind='character',canonical_entity='source-'+actor,actor=actor);j=dict(role='component-prop:'+alias+':front',subject=scope,state='current',side=side,component=dict(prop=alias,source_fact='grip-fact-'+entity,source_roles=[source],material={'palette_key':'metal'},geometry={k:p[k] for k in ('socket','grip_patch','hand_grip_point','prop_grip_point')}));jobs=dict(component_basis=dict(state='current'),jobs=[j]);bind={actor:A.aliases(pack,intent,jobs,scope['canonical_entity'])}
    plan=dict(plan_sha256='a'*64,props=[dict(id=world)]);work=dict(format=A.DJ.FORMAT,plan_sha256=plan['plan_sha256'],source_authorized=True,plan_reviewed=True,jobs=[dict(scope=dict(kind='prop',plan_subject=world,canonical_entity=entity),holds=[])])
    face=world+'.face';motion=dict(objects=[dict(id=world,static=True,transforms=[dict(p=center,q=[1,0,0,0])])],surfaces=[dict(id=face,object=world,local=[[-.05,-.05,0.],[.05,-.05,0.],[.05,.05,0.],[-.05,.05,0.]])],samples=[dict(actors={actor:dict(root=root,local=rot,joints={k:v.tolist() for k,v in J.items()})})],contacts=[dict(id='grip',mode='grip',a=dict(actor=actor,part=hand,patch=patch),b=dict(object=world,surface=face),i=dict(hold=[0,0]))]);states={actor:dict(hands={hand:world})}
    return pack,intent,jobs,scope,plan,work,bind,motion,states,{actor:sk}

class Tests(unittest.TestCase):
    def test_two_current_actor_prop_aliases_and_actual_local_point(self):
        for shape,actor,side,world,alias,entity in [('tall','clerk','L','local-umbrella','umbrella-art','canon-umbrella'),('small','sailor','R','local-cup','cup-drawing','canon-cup')]:
            p,I,J,s,P,D,b,M,S,sk=fixture(shape,actor,side,world,alias,entity);local=A.source_roster(P,D,b);self.assertNotEqual(world,alias)
            out=A.check_frame(local,b,M,0,S,sk);self.assertEqual(out[0]['alias'],alias);self.assertAlmostEqual(out[0]['gap_m'],0.)
            wrong=copy.deepcopy(S);wrong[actor]['hands']={('R' if side=='L' else 'L')+'hand':world}
            with self.assertRaisesRegex(ValueError,'wrong C3 approved socket'):A.check_frame(local,b,M,0,wrong,sk)
            wrong=copy.deepcopy(M);wrong['objects'][0]['transforms'][0]['p'][0]+=.04
            with self.assertRaisesRegex(PC.Hold,'differs from approved local'):A.check_frame(local,b,wrong,0,S,sk)
            wrong=copy.deepcopy(b);wrong[actor][entity]['prop_grip_point']=[0,0,.05]
            with self.assertRaisesRegex(ValueError,'face does not contain'):A.check_frame(local,wrong,M,0,S,sk)
            wrong=copy.deepcopy(I);wrong['props'][0]['source_fact']='foreign'
            with self.assertRaisesRegex(ValueError,'foreign C3 source prop work'):A.aliases(p,wrong,J,s['canonical_entity'])
            wrong=copy.deepcopy(D);wrong['jobs'][0]['scope']['canonical_entity']=None
            with self.assertRaises(PC.Hold):A.check_frame(A.source_roster(P,wrong,b),b,M,0,S,sk)
            with self.assertRaisesRegex(ValueError,'lacks current source holder'):A.check_frame(local,b,M,0,{actor:{'hands':{}}},sk)
            wrong=copy.deepcopy(P);wrong['props'].append({'id':'duplicate-world'});dd=copy.deepcopy(D);dd['jobs'].append(dict(scope=dict(kind='prop',plan_subject='duplicate-world',canonical_entity=entity),holds=[]))
            with self.assertRaisesRegex(ValueError,'multiple current world prop instances'):A.source_roster(wrong,dd,b)
if __name__=='__main__':unittest.main()
