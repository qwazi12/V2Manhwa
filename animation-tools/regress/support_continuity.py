import unittest,copy,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from gates import support_continuity as S
def fixture():
 place=dict(id='floor',kind='floor',foot=[-10,-10,10,10],h=0,material='stone')
 B=dict(fps=24,unit='m',places=[place],h={'A':1.8,'B':1.8},frames=[])
 for n in range(12):
  J={a:dict(Lankle=[x,.072,0],Rankle=[x+.15,.072,0],Lhand=[.4,1,0],Rhand=[.4,1,0],Lknee=[x,.4,0],Rknee=[x+.15,.4,0],hip=[x,.9,0]) for a,x in [('A',0),('B',.8)]}
  B['frames'].append(dict(t=n/24,n='s1' if n<6 else 's2',J=J,diag={a:dict(root=[x,0,0]) for a,x in [('A',0),('B',.8)]}))
 def ground(a,id=None,fr=[0,12],feature='Lankle'):
  return dict(id=id or a+'-ground',actor=a,feature=feature,offset_m=[0,-.072,0],target_kind='surface',target_id='floor',target_feature=None,target_offset_m=None,frames=fr,mode='planted',reason='explicit fixture ground')
 def state(a,mode='supported',contacts=None,fr=[0,12],force=None):return dict(actor=a,frames=fr,mode=mode,contacts=contacts if contacts is not None else [a+'-ground'],force_binding=force,reason='explicit fixture support state')
 def attach(a,b):return dict(id=a+'-attach',actor=a,feature='Lhand',offset_m=[0,0,0],target_kind='actor',target_id=b,target_feature='Rhand',target_offset_m=[0,0,0],frames=[0,12],mode='attachment',reason='explicit fixture attached support')
 P=dict(format=S.RULES,bake_sha256=S.digest(B),world_sha256=None,fps=24,scope=[0,12],shots=[dict(id='s1',frames=[0,6]),dict(id='s2',frames=[6,12])],states=[state('A'),state('B')],contacts=[ground('A'),ground('B')],force_bindings=[],transitions=[],draft_only=True)
 return B,P,ground,state,attach
class T(unittest.TestCase):
 def setUp(self):self.B,self.P,self.g,self.s,self.a=fixture();self.W=None
 def runv(self):
  self.P['bake_sha256']=S.digest(self.B);self.P['world_sha256']=S.digest(self.W) if self.W else None
  return S.validate(self.B,self.P,self.P['bake_sha256'],self.W,self.P['world_sha256'])
 def test_ground(self):self.assertEqual(self.runv()['verdict'],'PASS')
 def test_hover_no_force(self):
  self.P['contacts'].pop(0);self.P['states'][0]=self.s('A','ballistic',[])
  self.assertEqual(self.runv()['verdict'],'FAIL')
 def test_ballistic(self):
  self.P['contacts'].pop(0);self.P['states'][0]=self.s('A','ballistic',[])
  for n,f in enumerate(self.B['frames']):
   t=n/24;dy=2+t-.5*9.81*t*t;f['diag']['A']['root']=[0,dy,0]
   for z in f['J']['A'].values():z[1]+=dy
  self.assertEqual(self.runv()['verdict'],'PASS')
 def test_airborne_proxy_not_clear(self):
  self.P['contacts'].pop(0);self.P['states'][0]=self.s('A','ballistic',[])
  for n,f in enumerate(self.B['frames']):t=n/24;f['diag']['A']['root']=[0,2+t-.5*9.81*t*t,0]
  self.assertEqual(self.runv()['verdict'],'FAIL')
 def test_no_samples_air(self):
  self.P['contacts'].pop(0);self.P['states'][0]=self.s('A','ballistic',[])
  for f in self.B['frames']:f['diag']['A'].pop('root')
  self.assertEqual(self.runv()['verdict'],'NEEDS REVIEW')
 def test_off_floor(self):
  self.B['frames'][4]['J']['A']['Lankle'][1]=.2;self.assertEqual(self.runv()['verdict'],'FAIL')
 def test_sole_proxy_forged(self):
  self.P['contacts'][0]['offset_m']=[0,-.2,0];self.assertEqual(self.runv()['verdict'],'FAIL')
 def test_palm_plant(self):
  self.P['contacts'][0].update(feature='Lhand',offset_m=[0,0,0])
  for f in self.B['frames']:f['J']['A']['Lhand']=[0,0,0]
  self.assertEqual(self.runv()['verdict'],'PASS')
 def test_foot_drift(self):
  self.B['frames'][4]['J']['A']['Lankle'][0]=.2;self.assertEqual(self.runv()['verdict'],'FAIL')
 def test_cycle_grounded(self):
  self.P['contacts']=[self.a('A','B'),self.g('B')];self.P['states'][0]=self.s('A',contacts=['A-attach'])
  self.assertEqual(self.runv()['verdict'],'PASS')
 def test_cycle_no_ground(self):
  self.P['contacts']=[self.a('A','B'),self.a('B','A')];self.P['states']=[self.s('A',contacts=['A-attach']),self.s('B',contacts=['B-attach'])]
  r=self.runv();self.assertEqual(r['verdict'],'FAIL');self.assertTrue(any('cyclic' in f['observed'] for f in r['findings']))
 def test_attachment_gap(self):
  self.P['contacts']=[self.a('A','B'),self.g('B')];self.P['states'][0]=self.s('A',contacts=['A-attach']);self.B['frames'][3]['J']['A']['Lhand'][0]=1
  self.assertEqual(self.runv()['verdict'],'FAIL')
 def test_cut_undeclared_release(self):
  self.P['contacts'][0]['frames']=[0,6];self.P['states'][0]=self.s('A',fr=[0,6]);self.P['states'].append(self.s('A','unknown',[],fr=[6,12]))
  r=self.runv();self.assertEqual(r['verdict'],'FAIL');self.assertTrue(any('undeclared' in f['observed'] for f in r['findings']))
  self.P['transitions']=[dict(frame=6,actor='A',released=['A-ground'],acquired=[],reason='explicit cut release')]
  self.assertEqual(self.runv()['verdict'],'NEEDS REVIEW')
 def test_cut_change_supported(self):
  self.P['contacts'][0]['frames']=[0,6];self.P['states'][0]=self.s('A',fr=[0,6]);g=self.g('A','new-foot',[6,12],feature='Rankle');self.P['contacts'].append(g);self.P['states'].append(self.s('A',contacts=['new-foot'],fr=[6,12]))
  self.assertEqual(self.runv()['verdict'],'FAIL')
  self.P['transitions']=[dict(frame=6,actor='A',released=['A-ground'],acquired=['new-foot'],reason='explicit foot switch')]
  self.assertEqual(self.runv()['verdict'],'PASS')
 def test_static_unknown(self):
  self.P['contacts'].pop(0);self.P['states'][0]=self.s('A','unknown',[])
  self.assertEqual(self.runv()['verdict'],'NEEDS REVIEW')
 def test_missing_actor(self):
  self.P['contacts'].pop(0);self.P['states'].pop(0);self.assertEqual(self.runv()['verdict'],'FAIL')
 def test_unresolved_surface(self):
  self.P['contacts'][0].update(target_kind='unresolved-surface',target_id='source-only plane');self.assertEqual(self.runv()['verdict'],'NEEDS REVIEW')
 def test_fake_surface(self):
  self.P['contacts'][0].update(target_id='missing-floor');self.assertEqual(self.runv()['verdict'],'FAIL')
 def test_force_hover(self):
  self.W=dict(places=self.B['places'],laws={'gravity':9.81},forces=[dict(id='updraft',kind='wind',dir=[0,1,0],strength=9.81)])
  self.P['contacts'].pop(0);self.P['force_bindings']=[dict(id='known-updraft',actor='A',frames=[0,12],world_force_id='updraft',response_gain=1,reason='fixture declared field')]
  self.P['states'][0]=self.s('A','force-driven',[],force='known-updraft')
  for f in self.B['frames']:
   f['diag']['A']['root'][1]=1
   for z in f['J']['A'].values():z[1]+=1
  self.assertEqual(self.runv()['verdict'],'NEEDS REVIEW')
  self.W['forces'][0]['strength']=0;self.assertEqual(self.runv()['verdict'],'FAIL')
 def test_unbound_force(self):
  self.P['contacts'].pop(0);self.P['force_bindings']=[dict(id='known-updraft',actor='A',frames=[0,12],world_force_id='updraft',response_gain=1,reason='fixture declared field')]
  self.P['states'][0]=self.s('A','force-driven',[],force='known-updraft');self.assertEqual(self.runv()['verdict'],'FAIL')
 def test_fake_cut(self):
  self.P['shots'][0]['frames'][1]=5;self.assertEqual(self.runv()['verdict'],'FAIL')
 def test_wrong_sha(self):self.assertEqual(S.validate(self.B,self.P,'bad')['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
