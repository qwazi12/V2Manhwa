"""Original synthetic source and numerical world-state controls only."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from plan import planner,story,schema as P
from world import source_state_effects as S,actor_state as A,motion3_air as AIR,background_plan as B
from f6_actor_state import fixture
from manifest import Manifest
import gateset as GS,policy as PL

def build(text,seconds=5,relations=None):
    src=story.text_source(text);r=story.OfflineReader().read(src)
    if relations is not None:r['relations']=relations;r['worker']='fixture-reader';r['recorded_as']='fixture'
    p=planner.make(src,seconds=seconds,reading=r)
    return src,p,r

class Tests(unittest.TestCase):
    def test_two_stories(self):
        for text,fields in [('A clerk opens a box. The clerk closes the box.',['aperture','aperture']),
                            ('Rain falls. The rain stops. Water drips. A guard waits.',['precipitation','precipitation_cessation','residual_water'])]:
            src,p,r=build(text);o=S.compile_obligations(src,p,r)
            self.assertEqual([x['field'] for x in o['obligations']],fields)
            self.assertTrue(all(x['source']['unit'] and x['source']['quote'] for x in o['obligations']))
            self.assertTrue(all(x['status']=='HOLD' for x in S.native_check(src,p,o)))
    def test_offer_refusal_and_handoff_are_distinct(self):
        source='In a shop, a clerk holds a cup in his right hand. The clerk offers the cup to a guard.'
        for text,verb in [(source,'offer'),(source+' The guard refuses the cup.','refuse'),(source.replace('offers','gives'),'give')]:
            src,p,r=build(text);o=S.compile_obligations(src,p,r)
            if verb=='give':
                self.assertTrue(any(x['field']=='prop_transfer' and x['compiler_hold'] for x in o['obligations']))
                self.assertTrue(any(x['field']=='prop_owner' and x['value']=='guard' and x['compiler_hold'] for x in o['obligations']))
            else:
                self.assertTrue(all(x['value']=='clerk' for x in o['obligations'] if x['field']=='prop_owner'))
                self.assertTrue(any(x['field']=='prop_owner' and x['event']==r['events'][-1]['id'] for x in o['obligations']))
                if verb=='refuse':self.assertTrue(any(x['field']=='prop_refusal' and x['compiler_hold'] for x in o['obligations']))
    def test_weather(self):
        src,p,r=build('Rain falls. The rain stops. Water drips. A guard waits.')
        o=S.compile_obligations(src,p,r)
        self.assertFalse(any(x['field']=='wind_state' for x in o['obligations']))
        self.assertTrue(any('not' in x['compiler_hold'] or 'no weather' in x['compiler_hold'] for x in o['obligations'] if x['field']=='precipitation_cessation'))
    def test_rain_easing_no_wind_substitute(self):
        src,p,r=build('The rain eases. A guard waits.')
        o=S.compile_obligations(src,p,r)
        self.assertTrue(any(x['field']=='precipitation_cessation' for x in o['obligations']))
        self.assertFalse(any(x['field']=='wind_state' for x in o['obligations']))
    def test_forced_grip_loss_unclassified(self):
        src,p,r=build('A guard grips a cup. The cup slips from his hand.')
        o=S.compile_obligations(src,p,r)
        self.assertTrue(any(x['field']=='forced_grip_loss' and x['compiler_hold'] for x in o['obligations']))
    def test_stale_source(self):
        src,p,r=build('A clerk opens a box. The clerk closes the box.')
        src['units'][0]['text']='A clerk closes a box.'
        with self.assertRaisesRegex(ValueError,'source differs'):S.compile_obligations(src,p,r)
    def test_missing_event(self):
        src,p,r=build('A clerk opens a box. The clerk closes the box.')
        p['actions']=[x for x in p['actions'] if x['event']!=r['events'][0]['id']];P.seal(p)
        with self.assertRaisesRegex(ValueError,'missing a told action'):S.compile_obligations(src,p,r)
    def test_wrong_target(self):
        src,p,r=build('A clerk opens a box. The clerk closes the box.')
        next(x for x in p['actions'] if x['event']==r['events'][0]['id'])['target']='clerk';P.seal(p)
        with self.assertRaisesRegex(ValueError,'identity/target differs'):S.compile_obligations(src,p,r)
    def test_wrong_holding(self):
        # Source initial ownership is now exact. A forged resealed plan must
        # not erase it or rely on the old initial empty-hand bug.
        src,p,r=build('A guard holds a cup. The guard drops the cup.')
        o=S.compile_obligations(src,p,r)
        x=next(q for q in o['obligations'] if q['value']=='guard')
        self.assertEqual(x['phase'],'continuing');self.assertEqual(x['starts_at'],0)
        self.assertEqual(p['opening']['things']['cup']['held_by'],'guard')
        p['opening']['things']['cup'].update(held_by=None);P.seal(p)
        with self.assertRaisesRegex(ValueError,'initial replay state differs'):S.compile_obligations(src,p,r)
    def test_cause_and_state_relation(self):
        rel=[dict(type='state',unit='000_001',quote='holds a cup',of='guard',about='holding',value='cup',when='start'),
             dict(type='cause',unit='000_002',quote='drops',cause='e01',effect='e02')]
        src,p,r=build('A guard holds a cup. The guard drops the cup.',relations=rel)
        o=S.compile_obligations(src,p,r)
        x=next(q for q in o['obligations'] if q['field']=='explicit_cause');self.assertEqual(x['cause']['authority'],'SOURCE_EXPLICIT')
        self.assertEqual(next(q for q in o['obligations'] if q['phase']=='initial')['target'],'cup')
        p['reader']['relations'].pop();P.seal(p)
        with self.assertRaisesRegex(ValueError,'relations differ'):S.compile_obligations(src,p,r)
    def test_foreign_state_entity(self):
        rel=[dict(type='state',unit='000_001',quote='holds a cup',of='other',about='holding',value='cup',when='start')]
        src,p,r=build('A guard holds a cup.',relations=rel)
        with self.assertRaisesRegex(ValueError,'foreign state entity'):S.compile_obligations(src,p,r)
    def native(self,bad=False):
        src,p,r=build('A guard holds a cup. A clerk waits.',seconds=4)
        # Actual new source-derived ownership; no post-hoc manual repair.
        self.assertEqual(p['opening']['things']['cup']['held_by'],'guard')
        M,AP=fixture(hz=120,sec=4);n=M['samples_n']
        names={'hero':'guard','back':'clerk'}
        M['presence']={names[k]:v for k,v in M['presence'].items()}
        for r0 in M['samples']:r0['actors']={names[k]:v for k,v in r0['actors'].items()}
        for c in AP['cast']:c['id']=names[c['id']]
        AP['props'][0]['id']='cup';AP['props'][0]['states'][0]['owner']='guard';AP['props'][0]['states'][0]['attachment']['actor']='guard'
        M['objects'][1]['id']='cup';M['surfaces']=[dict(id='floor-top',object='floor',local=[[-2,0,-2],[-2,0,2],[2,0,2],[2,0,-2]]),dict(id='cup-side',object='cup',local=[[0,0,0],[0,.1,0],[0,.1,.1],[0,0,.1]])]
        M['contacts']=[] if bad else [dict(id='grip',mode='grip',a=dict(actor='guard',part='Rhand',patch='Rpalm'),b=dict(object='cup',surface='cup-side'),i=dict(hold=[0,n-1]))]
        stage=dict(format='stage-1',hz=M['hz'],samples_n=n,source=dict(plan_sha256=p['plan_sha256']),things=[dict(id='cup')],people=[dict(id='guard'),dict(id='clerk')])
        M['parents']=dict(stage=A.digest(stage));AT=A.compile_state(M,AP)
        AR=dict(format='air-roster-1',entities=[dict(id='rigid',kind='rigid',mode='rigid',source='original synthetic material')])
        AS=dict(format=AIR.INPUT,gravity_mps2=[0,-9.81,0],field=dict(source='synthetic calm',samples=[dict(i=i,velocity_mps=[0,0,0]) for i in range(n)]),entities=[dict(id='rigid',kind='rigid',mode='rigid',position_m=[2,0,0],material_source='original synthetic material')])
        AA=AIR.simulate(M,AS);o=S.compile_obligations(src,p,r)
        return S.native_check(src,p,o,stage,M,AP,AT,AR,AS,AA)
    def test_typed_weather_force_and_span_hold(self):
        from f5_source_plan_effects import make,weather,gripping
        for recipe,fields in [(weather,{'precipitation','residual_water'}),(gripping,{'prop_owner','forced_grip_loss','explicit_cause'})]:
            r,p=make(*recipe());o=S.compile_obligations(p['source'],p,r)
            self.assertTrue(fields<={x['field'] for x in o['obligations']},o)
            for x in o['obligations']:
                if x['field'] in ('precipitation','residual_water','forced_grip_loss','explicit_cause'):
                    self.assertTrue(x['compiler_hold'],x)
            self.assertFalse(any(x['field']=='wind_state' and x['value']=='calm' for x in o['obligations']))
            self.assertTrue(all(x['status']!='MEASURED' for x in S.native_check(p['source'],p,o)))
        r,p=make(*weather());o=S.compile_obligations(p['source'],p,r)
        self.assertTrue(any(x['field']=='precipitation' and x['value']=='off' and x['event']=='cessation' for x in o['obligations']))
        self.assertEqual(sum(x['field']=='residual_water' for x in o['obligations']),1)
        q=copy.deepcopy(p);q['reader']['source_effects'].clear();P.seal(q)
        with self.assertRaisesRegex(ValueError,'typed source effects missing'):S.compile_obligations(q['source'],q,r)
    def test_native_grip(self):
        f=self.native();self.assertEqual(f[0]['status'],'MEASURED',f)
    def test_wrong_native_owner(self):
        f=self.native(True);self.assertEqual(f[0]['status'],'FAIL',f)
    def test_normal_gate(self):
        src,p,r=build('A clerk opens a box. The clerk closes the box.')
        with tempfile.TemporaryDirectory() as tmp:
            d=Path(tmp);m=Manifest(d/'manifest.json',project='original-test')
            def put(i,k,o,parents=(),draft=False):
                (d/(i+'.json')).write_bytes(B.canon(o));m.register(i,k,i+'.json',parents=parents,draft=draft)
            put('src','data',src);put('read','data',r,['src']);put('plan','plan-2',p,['src','read'])
            parents=['src','read','plan'];put('result',S.KIND,{},parents,True)
            ctx=lambda:GS.Ctx(d,{},d/'result.json',m=m,id='result')
            o=S.derive(ctx());put('result',S.KIND,o,parents,True)
            old=GS.ROUTES.get(S.KIND);op=PL.POLICY['gates'].get(S.KIND)
            try:
                GS.ROUTES[S.KIND]={'source-state-effects':(S.gate,['world/source_state_effects.py','plan/schema.py','plan/story.py','world/actor_state.py','world/motion3_air.py','world/background_gate.py'])}
                PL.POLICY['gates'][S.KIND]={'source-state-effects':S.RULES,'physical-execution':'not-built'}
                g=GS.run_gates(m,'result',PL.POLICY,ctx());v=m.verdict('result','source-state-effects',S.RULES)
                self.assertEqual(v['verdict'],'NEEDS REVIEW',v);self.assertIn('NOT RUN',g['physical-execution'])
                o['findings'].pop();put('result',S.KIND,o,parents,True)
                self.assertEqual(S.gate(ctx())[0]['verdict'],'FAIL')
            finally:
                if old is None:GS.ROUTES.pop(S.KIND,None)
                else:GS.ROUTES[S.KIND]=old
                if op is None:PL.POLICY['gates'].pop(S.KIND,None)
                else:PL.POLICY['gates'][S.KIND]=op
if __name__=='__main__':unittest.main()
