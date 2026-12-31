"""Numeric data only, no raster/video generation."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'gates'),str(R/'regress')]
from world import visibility_worker as V
from world import actor_state as A
from motion import worker as W
from manifest import Manifest
from types import SimpleNamespace

def fixture(block=False,opaque=True,move=False):
    sk=dict(format='skeleton-1',basis='rh-yup-m',joints=[dict(name='root',parent=None,offset=[0,0,0]),dict(name='head',parent='root',offset=[0,1,0])],parts={'trunk':dict(frame='root',a=[0,0,0],b=[0,1,0],radius=.12)})
    raw=W.canon(sk);h=W.sha(raw)
    m=dict(format='motion-3',basis='rh-yup-m',hz=[240,1],samples_n=3,parents={'stage':'stage'},skeletons={a:{'sha256':h} for a in ('a','b')},presence={a:[dict(i=[0,2],state='present')] for a in ('a','b')},samples=[],objects=[],surfaces=[])
    for i in range(3):
        m['samples'].append(dict(i=i,actors={a:dict(joints={'root':[x,-.5,4],'head':[x,.5,4]}) for a,x in [('a',0),('b',30 if i==0 else 1.9)]}))
    if block:
        m['objects']=[dict(id='wall',static=not move,transforms=[dict(p=[0,0,0],q=[1,0,0,0])] if not move else [dict(i=i,p=[10*i,0,0],q=[1,0,0,0]) for i in range(3)])]
        m['surfaces']=[dict(id='wallface',object='wall',local=[[-1,-1,2],[-1,1,2],[1,1,2],[1,-1,2]],opaque=opaque)]
    def cam(i):
        d=dict(eye=[0.,0.,0.],look=[0.,0.,1.],fov=60.,roll=0.,width=320,height=240)
        return dict(i=i,matrix=V._projection_from_rh(d)['matrix'],eye_m=d['eye'],target_m=d['look'],horizontal_fov_deg=d['fov'])
    c=dict(format='camera-1',basis='rh-yup-m',hz=m['hz'],samples_n=m['samples_n'],width=320,height=240,parents=dict(motion_sha256=A.digest(m),stage_sha256='stage'),shots=[dict(id='s',i=[0,2])],samples={'s':[cam(i) for i in range(2)]})
    return m,c,{h:raw}
class Tests(unittest.TestCase):
    def test_frustum(self):
        m,c,r=fixture();d=V.derive(m,c,r)
        self.assertEqual([x['state'] for x in d['actors']['a']],['visible','visible','unknown'])
        self.assertEqual(d['actors']['b'][0]['state'],'out')
        self.assertEqual(len(d['actors']['b']),3)
    def test_opaque_moving_surface(self):
        m,c,r=fixture(True,True,True);d=V.derive(m,c,r)
        self.assertEqual(d['actors']['a'][0]['state'],'occluded')
        self.assertEqual(d['actors']['a'][1]['state'],'visible')
        m,c,r=fixture(True,False);self.assertEqual(V.derive(m,c,r)['actors']['a'][0]['state'],'unknown')
    def test_plane_disjoint_proof_and_star_rejection(self):
        import numpy as np
        Q=np.array([[-3.,0,-3],[-3,0,3],[3,0,3],[3,0,-3]])
        eye=np.array([0.,1.,-3])
        self.assertTrue(V.plane_clear(Q,eye,V.box([-.2,.5,-.2],[.2,1.,.2])))
        self.assertFalse(V.plane_clear(Q,eye,V.box([-.2,-.01,-.2],[.2,1.,.2])))
        self.assertFalse(V.plane_clear(Q,eye,V.box([-.2,-1.,-.2],[.2,-.5,.2])))
        star=np.array([[np.cos(2*np.pi*i/5),np.sin(2*np.pi*i/5)] for i in (0,2,4,1,3)])
        self.assertFalse(V.polygon_contains(star,np.array([[-.01,-.01],[.01,.01]])))
    def test_two_actual_generic_native_fixtures(self):
        from f6_motion import fixture,numeric_skeleton,S
        import collections
        with tempfile.TemporaryDirectory() as d:
            paths={n:numeric_skeleton(Path(d),n) for n in ('tall','small')}
            for k in (0,1):
                p,_,stage=fixture(k);m,c,e=S.solve_bundle(stage,paths);self.assertIsNotNone(m,e)
                needed={v['sha256'] for v in m['skeletons'].values()}
                r={W.sha(raw):raw for path in paths.values() for raw in [Path(path).read_bytes()] if W.sha(raw) in needed}
                v=V.derive(m,c,r);who=p['characters'][0]['id'];rows=v['actors'][who]
                self.assertEqual(len(rows),721);self.assertEqual(rows[-1]['state'],'unknown')
                self.assertEqual(collections.Counter(x['state'] for x in rows),{'partial':720,'unknown':1})
                self.assertGreaterEqual(min(x['geometry']['capsule_counts']['visible'] for x in rows[:-1]),44)
                self.assertEqual(rows[0]['geometry']['capsule_counts']['unknown'],4)
                print('actual',who,collections.Counter(x['state'] for x in rows),'first capsule counts',rows[0]['geometry']['capsule_counts'],'digest',W.sha(W.canon(v)),flush=True)
    def test_stale_camera_or_roster(self):
        m,c,r=fixture();m['samples'][0]['actors']['a']['joints']['head'][0]=1
        with self.assertRaises(ValueError):V.derive(m,c,r)
        m,c,r=fixture();c['samples']['s'][0]['matrix'][0][0]+=1
        with self.assertRaises(ValueError):V.derive(m,c,r)
        m,c,r=fixture();m['samples'][0]['actors'].pop('a');c['parents']['motion_sha256']=A.digest(m)
        with self.assertRaises(ValueError):V.derive(m,c,r)
    def test_registered_replay_forgery(self):
        m,c,r=fixture(True);h,raw=next(iter(r.items()))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d);mf=Manifest(p/'manifest.json',project='vis-control')
            def reg(i,k,raw,parents=()):
                f=p/(i+'.json');f.write_bytes(raw);mf.register(i,k,f.name,parents);return f
            reg('rig','skeleton',raw);reg('motion','motion',W.canon(m),['rig']);reg('camera','camera',W.canon(c),['motion'])
            def E(ids):
                return {i:dict(path=str(mf.file(i).resolve()),kind=mf.d['artifacts'][i]['kind'],version=mf.d['artifacts'][i]['version'],fingerprint=mf.d['artifacts'][i]['fp'],sha256=mf.d['artifacts'][i]['sha256'],draws=None,draft=mf.d['artifacts'][i]['draft'],parents=mf.d['artifacts'][i]['parents']) for i in ids}
            ids=['motion','camera','rig'];b=V.build(E(ids))['actor-visibility.json']
            f=reg('v','actor-visibility',b,ids)
            a=V.gate(SimpleNamespace(m=mf,id='v',file=f));self.assertEqual([x['verdict'] for x in a],['PASS','NEEDS REVIEW'],a)
            z=json.loads(b);z['actors']['a'][0]['state']='visible'
            ff=reg('fake','actor-visibility',W.canon(z),ids)
            self.assertEqual(V.gate(SimpleNamespace(m=mf,id='fake',file=ff))[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
