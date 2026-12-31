"""Actual native track worker using exact registered data fixtures only."""
import json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
from world import track_worker as W
from f6_plan_world import data,compile
from f6_motion import numeric_skeleton,S
from manifest import Manifest
import policy as P,gateset as G
class Tests(unittest.TestCase):
 def test_unknown_kernel_rule_not_claimed(self):
  from world import state_gate as WG
  with self.assertRaisesRegex(ValueError,'unregistered native kernel rule'):WG.lines(None,[{'rule':'UNREGISTERED','verdict':'PASS'}],None,WG.ACT_RULE_IDS)
 def test_registered_actor_air_workers(self):
  with tempfile.TemporaryDirectory(prefix='world-worker-data-') as temp:
   h=Path(temp).resolve();p,s,d=data(0);paths={'tall':numeric_skeleton(h,'tall')};M,_,why=S.solve_bundle(s,paths);self.assertIsNotNone(M,why)
   who=p['characters'][0]['id'];a=M['samples'][0]['actors'][who]['joints']['head'];b=M['samples'][1]['actors'][who]['joints']['head'];d['air']['entities'][0]['initial_tip_velocity_mps']=[(y-x)*240 for x,y in zip(a,b)]
   out=compile(p,s,d,M,diagnostic=True);self.assertEqual(out['status'],'NEEDS REVIEW');m=Manifest(h/'manifest.json',project='tracks')
   def reg(i,k,v,parents=()):
    q=h/(i+'.json');q.write_bytes(v if isinstance(v,bytes) else json.dumps(v).encode());m.register(i,k,q.name,parents);return q
   reg('plan','plan-2',p);reg('stage','stage',s,['plan']);reg('motion','motion',M,['stage']);reg('actor-plan','actor-state-plan',out['actor_state_plan'],['plan','stage']);reg('roster','air-roster',out['air_roster'],['stage']);reg('spec','air-spec',out['air_spec'],['roster'])
   def entries(ids):
    return {i:dict(path=str(m.file(i).resolve()),kind=m.d['artifacts'][i]['kind'],version=m.d['artifacts'][i]['version'],fingerprint=m.d['artifacts'][i]['fp'],sha256=m.d['artifacts'][i]['sha256'],draws=None,draft=bool(m.d['artifacts'][i]['draft']),parents=m.d['artifacts'][i]['parents']) for i in ids}
   for mode,kind,gate,parents in [('actors','actor-state-tracks','actors',['plan','stage','motion','actor-plan']),('air','air-tracks','air',['stage','motion','roster','spec'])]:
    e=entries(parents);built=W.build(e,mode);q=reg(mode,kind,next(iter(built.values())),parents);v=G.run_gates(m,mode,P.POLICY,G.Ctx(R,{},q,m=m,id=mode));self.assertEqual(v[gate],'NEEDS REVIEW',m.verdict(mode,gate)['evidence']);self.assertTrue(any(x['verdict']=='PASS' for x in m.verdict(mode,gate)['evidence']))
    if mode=='actors':
     self.assertEqual(v['actor-art'],'NEEDS REVIEW');rows=m.verdict(mode,'actor-art')['evidence'];self.assertTrue(any(x['rule']=='ACT-ART01' and x['verdict']=='PASS' for x in rows),rows);self.assertTrue(all(x['evidence']['kind']=='declared' for x in rows if x['rule']=='ACT-ART02'),rows)
    if mode=='air':
     self.assertEqual(v['physical-air'],'NEEDS REVIEW');self.assertTrue(any(x['verdict']=='PASS' for x in m.verdict(mode,'physical-air')['evidence']))
    broken=entries(parents);broken['motion']['parents']=[]
    with self.assertRaises(ValueError):W.build(broken,mode)
if __name__=='__main__':unittest.main(verbosity=2)
