"""Original numeric-only fixtures; no media files or renderer."""
import copy,json,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from finish import effect_raster as E
from world import motion3_air as AIR
from motion import camera as CAM
from f6_air import fixture

def serialize(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def roles(idx):
    m,a=fixture(hz=240,sec=.25,wind=True,moving=not idx)
    sid='quay-view' if idx==0 else 'workshop-view'
    if idx:
        # Different subject, field, particle positions, topology and view.
        for row in m['samples']:row['actors']['clerk']=row['actors'].pop('hero')
        for e in a['entities']:
            if e['mode']=='tether':e['anchor']['actor']='clerk'
            if e['kind']=='dust':e['kind']='leaf';e['initial_position_m'][0]+=.15
        for row in a['field']['samples']:row['velocity_mps']=[-2,0,0]
    actor='clerk' if idx else 'hero'
    for row in m['samples']:row['actors'][actor]['root']={'q':[1,0,0,0]}
    s=dict(hz=240,samples_n=m['samples_n'],shots=[dict(id=sid,i=[0,60],subject=[actor],size='full',angle='high' if idx else 'eye',move='static',lens=45)])
    m['parents']={'stage':CAM.sha(s)}
    c=CAM.solve_camera(s,m,width=320,height=180)
    t=AIR.simulate(m,a);D=dict(zip(E.ROLES,(m,s,c,a,t)))
    def ref(k,v):return dict(id='fixture:'+k,kind='effect-appearance' if k=='appearance' else k,version=1,fp='a'*64,sha256=E.sha(serialize(v)))
    p={k:ref(k,v) for k,v in D.items()}
    styles=[dict(id=x['id'],kind=x['kind'],mode=x['mode'],material_source=x['material_source'],visual_source='original '+sid+' author proxy palette',role='effects',shape='point' if x['mode']=='free' else 'segment',diameter_m=.08,bgra=[40,70,100,120]) for x in a['entities'] if x['mode']!='rigid']
    D['appearance']=dict(format='effect-appearance-1',authority='AUTHOR_INFERRED_PROXY_ONLY',parents=copy.deepcopy(p),styles=styles,unresolved=['no verified precipitation or physical shadows'])
    p['appearance']=ref('appearance',D['appearance'])
    return D,p

def raw(D):return {k:serialize(v) for k,v in D.items()}
def repin(D,p,k):
    p[k]['sha256']=E.sha(serialize(D[k]))
    if k!='appearance':
        D['appearance']['parents'][k]=copy.deepcopy(p[k])
        p['appearance']['sha256']=E.sha(serialize(D['appearance']))
class Tests(unittest.TestCase):
    def test_unrelated_exact(self):
        for idx in (0,1):
            D,p=roles(idx);b=E.build(raw(D),p)
            self.assertEqual(E.verify(raw(D),p,b)['verdict'],'NEEDS REVIEW')
            self.assertEqual(len(b["rows"]),60)
            self.assertEqual(len(b['rows'][0]['entities']),6)
            self.assertTrue(any(x['status']=='PROJECTED_PROXY' for r in b['rows'] for x in r['entities']))
            self.assertTrue(all(next(x for x in r['entities'] if x['id']=='wall')['status']=='NON_EFFECT_RIGID' for r in b['rows']))
            self.assertFalse(b['release'])
    def test_negative_tracks(self):
        for what in ('missing','direction','teleport'):
            D,p=roles(0)
            if what=='missing':D['air-tracks']['tracks'].pop()
            else:
                z=D['air-tracks']['tracks'][0]['samples'][23]
                if what=='direction':
                    z['points_m'][1][0]=2*z['points_m'][0][0]-z['points_m'][1][0]
                else:z['points_m'][1][1]+=2
            repin(D,p,'air-tracks')
            with self.subTest(what=what),self.assertRaises(E.Refused):E.build(raw(D),p)
    def test_invalid_appearance(self):
        D,p=roles(1);D['appearance']['styles'][0]['material_source']='different material';repin(D,p,'appearance')
        with self.assertRaises(E.Refused):E.build(raw(D),p)
        D,p=roles(1);D['appearance']['styles'].pop();repin(D,p,'appearance')
        b=E.build(raw(D),p);self.assertTrue(any('missing authored style' in x for x in b['holds']))
    def test_stale_and_camera_forgery(self):
        D,p=roles(0);D['camera']['samples']['quay-view'][0]['matrix'][0][0]+=3
        with self.assertRaises(E.Refused):E.build(raw(D),p)
        repin(D,p,'camera')
        with self.assertRaises(E.Refused):E.build(raw(D),p)
    def test_wrong_kind_and_invented_entity(self):
        D,p=roles(0);p['appearance']['kind']='data'
        with self.assertRaises(E.Refused):E.build(raw(D),p)
        D,p=roles(1);r=copy.deepcopy(D['appearance']['styles'][0]);r['id']='fake-rain';D['appearance']['styles'].append(r);repin(D,p,'appearance')
        with self.assertRaises(E.Refused):E.build(raw(D),p)
    def test_receipt_changed(self):
        D,p=roles(1);b=E.build(raw(D),p);b['rows'].pop()
        with self.assertRaises(E.Refused):E.verify(raw(D),p,b)
    def test_array_depth_unknown(self):
        D,p=roles(0);b=E.build(raw(D),p)
        i,x=next((r['i'],x) for r in b['rows'] for x in r['entities'] if x['status']=='PROJECTED_PROXY' and all(20<q[0]<300 and 20<q[1]<160 for q in x['xy']))
        style=b['styles'][x['id']];depth=np.full((180,320),x['depth_m'][1]+1);unknown=np.zeros(depth.shape,bool)
        img,r=E.derive_array(raw(D),p,b,i,x['id'],depth_m=depth,unknown=unknown)
        self.assertGreater(r['opaque_proxy_pixels'],0)
        self.assertEqual(np.count_nonzero(img[:,:,3]),r['opaque_proxy_pixels'])
        unknown[:]=True;img,r=E.derive_array(raw(D),p,b,i,x['id'],depth_m=depth,unknown=unknown);self.assertFalse(img.any());self.assertGreater(r['unknown_or_depth_blocked_pixels'],0)
        unknown[:]=False;depth[:]=x['depth_m'][0]/2;img,r=E.derive_array(raw(D),p,b,i,x['id'],depth_m=depth,unknown=unknown);self.assertFalse(img.any())
        self.assertFalse(r['release'])
if __name__=='__main__':unittest.main()
