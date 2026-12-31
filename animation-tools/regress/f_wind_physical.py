"""Data-only actual manifest cross-wind AIR proof, no media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
from world import wind_adapter as W,motion3_air as A
from f6_wind_adapter import gust_fixture
from manifest import Manifest
import gateset as G,policy as P
class Tests(unittest.TestCase):
 def test_registered_shared_field(self):
  with tempfile.TemporaryDirectory(prefix='cross-wind-') as t:
   h=Path(t);m=Manifest(h/'manifest.json',project='cross-wind')
   M,S,raw,p,c=gust_fixture(120);f=W.adapt(M,raw,p,c);S['field']=f;T=A.simulate(M,S)
   def reg(i,k,d,parents=()):
    q=h/(i+'.json');q.write_bytes(d if isinstance(d,bytes) else json.dumps(d).encode());m.register(i,k,q.name,parents);return q
   reg('motion','motion',M);reg('wind-fixture','data',raw);reg('pin','data',dict(format='wind-adapter-pin-1',pin=p));reg('contract','data',c);reg('spec','air-spec',S);reg('tracks','air-tracks',T,['motion','spec'])
   parts=['motion','wind-fixture','pin','contract','spec','tracks'];q=reg('field','wind-field',f,parts)
   def run():return G.run_gates(m,'field',P.POLICY,G.Ctx(R,{},q,m=m,id='field'))
   self.assertEqual(run()['physical-wind'],'NEEDS REVIEW');e=m.verdict('field','physical-wind')['evidence'];self.assertTrue(any(x['verdict']=='PASS' for x in e),e)
   other=copy.deepcopy(S);other['field']['samples'][20]['velocity_mps']=[1.,0.,0.];reg('spec','air-spec',other);reg('tracks','air-tracks',T,['motion','spec']);q=reg('field','wind-field',f,parts)
   self.assertEqual(run()['physical-wind'],'FAIL')
   q=reg('field','wind-field',f,parts[:4]);self.assertEqual(run()['physical-wind'],'NEEDS REVIEW');self.assertFalse(any(x['verdict']=='PASS' for x in m.verdict('field','physical-wind')['evidence']))
if __name__=='__main__':unittest.main(verbosity=2)
