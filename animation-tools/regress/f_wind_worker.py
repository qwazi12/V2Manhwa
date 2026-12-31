"""Actual data-only canonical wind stage worker controls, no media."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R/'regress'),str(R)]
from world import wind_worker as WW,wind_adapter as W,motion3_air as AIR
from f6_wind_adapter import gust_fixture
from manifest import Manifest
import policy as P,gateset as G
class Tests(unittest.TestCase):
 def fixture(self):
  m,s,r,p,c=gust_fixture(120);s['field']=W.adapt(m,r,p,c);a=dict(format=WW.AUTHOR,source='explicit synthetic data source',commit=p['source']['commit'],motion_sha256=W.digest(m),field_sha256=W.digest(s['field']),**{k:c[k] for k in ('events','gusts','ramps')});return m,s,a
 def test_registered_split(self):
  M,S,A=self.fixture()
  with tempfile.TemporaryDirectory(prefix='wind-source-data-') as t:
   h=Path(t).resolve();m=Manifest(h/'manifest.json',project='wind-split')
   def reg(i,k,v,parents=()):
    q=h/(i+'.json');q.write_bytes(v if isinstance(v,bytes) else WW.MW.canon(v)+b'\n');m.register(i,k,q.name,parents);return q
   reg('motion','motion',M);reg('spec','air-spec',S);reg('auth','data',A);reg('tracks','air-tracks',AIR.simulate(M,S),['motion','spec'])
   def entries(ids):
    E={}
    for i in ids:
     x=m.d['artifacts'][i];E[i]=dict(path=str(m.file(i).resolve()),kind=x['kind'],version=x['version'],fingerprint=x['fp'],sha256=x['sha256'],draws=None,draft=bool(x['draft']),parents=x['parents'])
    return E
   ids=['motion','spec','auth']
   for kind in ('wind-source','wind-contract','wind-pin','wind-field'):
    name,d=WW.build(entries(ids),kind);q=reg(kind,kind,d,ids+(['tracks'] if kind=='wind-field' else []));g=G.run_gates(m,kind,P.POLICY,G.Ctx(R,{},q,m=m,id=kind))
    gate=kind if kind!='wind-field' else 'physical-wind';self.assertEqual(g[gate],'NEEDS REVIEW',m.verdict(kind,gate)['evidence']);self.assertTrue(any(x['verdict']=='PASS' for x in m.verdict(kind,gate)['evidence']))
    ids.append(kind)
   forged=copy.deepcopy(A);forged['motion_sha256']='0'*64;reg('auth','data',forged)
   with self.assertRaises(ValueError):WW.build(entries(['motion','spec','auth']),'wind-source')
 def test_missing_transition_refused(self):
  M,S,A=self.fixture();A['events']=[];A['gusts']=[]
  with self.assertRaises(ValueError):WW.raw_wind(M,S,A)
  S['field']['samples'][-1]['velocity_mps']=[2.,0.,0.];A['field_sha256']=W.digest(S['field'])
  with self.assertRaises(ValueError):WW.raw_wind(M,S,A)
if __name__=='__main__':unittest.main(verbosity=2)
