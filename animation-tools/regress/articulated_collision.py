import copy,hashlib,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'gates'))
from articulated_collision import *
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def box(c=(0,1,0),d=.1):
    x,y,z=c
    v=[[x+d*i,y+d*j,z+d*k] for i,j,k in ((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))]
    return {'vertices':v,'faces':[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]}
def fixture():
    a='actor';F={'a:hand':{'actor':'a','feature':'hand','kind':'mesh','pieces':1,'joints':['wrist']},'a:shoe':{'actor':'a','feature':'shoe','kind':'mesh','pieces':1,'joints':['ankle']},'a:shoulder':{'actor':'a','feature':'shoulder','kind':'sphere','inner':.05,'outer':.1,'joints':['shoulder']},'a:knee':{'actor':'a','feature':'knee','kind':'sphere','inner':.05,'outer':.1,'joints':['knee']}}
    G=[{'id':'a:hand','kind':'mesh','pieces':[box()]},{'id':'a:shoe','kind':'mesh','pieces':[box((.4,1,0))]},{'id':'a:shoulder','kind':'sphere','center':[0,2,0],'inner':.05,'outer':.1},{'id':'a:knee','kind':'sphere','center':[.4,2,0],'inner':.05,'outer':.1}]
    j={'a':{'wrist':[0,1,0],'ankle':[.4,1,0],'shoulder':[0,2,0],'knee':[.4,2,0]}}
    b={k:'a'*64 for k in ('native_sha256','geometry_sha256','source_sha256','model_sha256')}
    D=dict(b,schema='articulated-collision-1',frames=[{'frame':0,'geometry':G,'joints':j}])
    E=dict(b,schema='articulated-collision-1',frames=[0],features=F,floor_m=0,frame_payload_sha256=digest(D['frames']))
    return D,E
class Tests(unittest.TestCase):
 def replay(self,d,e):
    e['frame_payload_sha256']=digest(d['frames']);return validate(d,e)
 def codes(self,r):return [(x['status'],x['code']) for x in r['findings']]
 def test_clean_review(self):
    d,e=fixture();self.assertEqual(validate(d,e)['status'],'NEEDS_REVIEW')
 def test_hand_shoe(self):
    d,e=fixture();d['frames'][0]['geometry'][1]['pieces']=[box((.05,1,0))];self.assertIn(('FAIL','COLLISION'),self.codes(self.replay(d,e)))
 def test_shoulder_knee(self):
    d,e=fixture();d['frames'][0]['geometry'][3]['center']=[.04,2,0];self.assertIn(('FAIL','COLLISION'),self.codes(self.replay(d,e)))
 def test_possible_outer(self):
    d,e=fixture();d['frames'][0]['geometry'][3]['center']=[.15,2,0];self.assertIn(('NEEDS_REVIEW','COLLISION'),self.codes(self.replay(d,e)))
 def test_forged_adjacent(self):
    d,e=fixture();e['adjacent']=[['a:shoulder','a:knee','shoulder']];self.assertEqual(self.replay(d,e)['status'],'FAIL')
 def test_wrong_winding(self):
    d,e=fixture();d['frames'][0]['geometry'][0]['pieces'][0]['faces'][0].reverse();self.assertEqual(self.replay(d,e)['status'],'FAIL')
 def test_missing_face(self):
    d,e=fixture();d['frames'][0]['geometry'][0]['pieces'][0]['faces'].pop();self.assertEqual(self.replay(d,e)['status'],'FAIL')
 def test_tamper(self):
    d,e=fixture();d['frames'][0]['geometry'][3]['center']=[.04,2,0];self.assertEqual(validate(d,e)['status'],'FAIL')
 def test_wrong_binding(self):
    d,e=fixture();d['source_sha256']='b'*64;self.assertEqual(validate(d,e)['status'],'FAIL')
 def test_missing_frame(self):
    d,e=fixture();d['frames']=[];self.assertEqual(self.replay(d,e)['status'],'FAIL')
 def test_missing_feature(self):
    d,e=fixture();d['frames'][0]['geometry'].pop();self.assertEqual(self.replay(d,e)['status'],'FAIL')
 def test_posture(self):
    d,e=fixture();e['segments']=[{'actor':'a','joints':['shoulder','knee'],'length_m':.3,'tolerance_m':.001}];self.assertIn(('FAIL','POSTURE_SEGMENT'),self.codes(self.replay(d,e)))
 def test_anchor_inside(self):
    d,e=fixture();d['frames'][0]['anchors']={'pad':[0,1,0]};e['anchors']=[{'id':'pad','frames':[0],'feature':'a:hand','world':[0,1,0],'tolerance_m':.001}];self.assertIn(('FAIL','ANCHOR_OFF_GEOMETRY'),self.codes(self.replay(d,e)))
 def test_anchor_surface(self):
    d,e=fixture();d['frames'][0]['anchors']={'pad':[0,.9,0]};e['anchors']=[{'id':'pad','frames':[0],'feature':'a:hand','world':[0,.9,0],'tolerance_m':.001}];self.assertEqual(self.replay(d,e)['status'],'NEEDS_REVIEW')
 def test_cross_actor(self):
    d,e=fixture();f=e['features'].pop('a:knee');f['actor']='b';e['features']['b:knee']=f;row=d['frames'][0];row['geometry'][3]['id']='b:knee';row['geometry'][3]['center']=[.04,2,0];row['joints']['b']={'knee':[.04,2,0]};self.assertIn(('FAIL','COLLISION'),self.codes(self.replay(d,e)))
 def test_required_boundary(self):
    d,e=fixture();e['require_bound_boundary']=True;self.assertIn(('FAIL','UNBOUND_BOUNDARY'),self.codes(self.replay(d,e)))
 def test_motion_limit(self):
    d,e=fixture();row=copy.deepcopy(d['frames'][0]);row['frame']=1;row['joints']['a']['wrist']=[.5,1,0];d['frames'].append(row);e['frames']=[0,1];e['fps']=24;e['motion_limits']=[{'actor':'a','joint':'wrist','max_speed_m_s':3}];self.assertIn(('FAIL','POSTURE_SPEED'),self.codes(self.replay(d,e)))
if __name__=='__main__':unittest.main()
