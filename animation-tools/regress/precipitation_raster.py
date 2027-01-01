"""Tiny numeric arrays only; original source transport + explicit author camera."""
import copy,sys,unittest,importlib.util
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from world import precipitation as R,wind_adapter as WA
from finish import precipitation_raster as V
from motion import camera as CAM
from plan import planner as P
spec=importlib.util.spec_from_file_location('weather_numeric_fixture',Path(__file__).with_name('precipitation.py'));F=importlib.util.module_from_spec(spec);spec.loader.exec_module(F)
def fixture(k=0,wall=False,unknown=False):
    D,p=F.fixture(k);plan=P.make(D['source'],reading=D['reading'],seconds=6.5 if not k else 4.5)
    D['plan']=plan;N=plan['timing']['frames']*10+1;m=D['motion'];m.update(samples_n=N,samples=[dict(i=i,actors={}) for i in range(N)])
    m['surfaces'][0]['opaque']=True
    if wall:
        floor=1. if k else 0.;m['objects'].append(dict(id='wall',static=True,transforms=[dict(p=[0,floor,-1],q=[1,0,0,0])]))
        m['surfaces'].append(dict(id='wall-face',object='wall',opaque=not unknown,local=[[-2,0,0],[2,0,0],[2,3,0],[-2,3,0]]))
    stage=dict(format='stage-1',hz=240,samples_n=N,shots=[dict(id='author-weather-view',i=[0,N-1],subject=['collector'],size='wide',angle='high',move='static',lens=45)])
    m['parents']={'stage':CAM.sha(stage)}
    D['wind-source']['spans'][0]['i']=[0,N-1]
    ws=D['wind-source'];C=D['wind-contract'];C.update(motion_sha256=WA.digest(m),samples_n=N);C['source']['sha256']=R.sha(F.enc(ws))
    D['wind-pin']['pin']=dict(source=copy.deepcopy(C['source']),contract_sha256=WA.digest(C))
    D['wind-field']=WA.adapt(m,F.enc(ws),D['wind-pin']['pin'],C)
    by={x['event']:x for x in plan['actions'] if x['role']=='told'}
    for z in D['spec']['schedule']:z['i']=plan['timing']['actions'][by[z['event']]['id']]['effect']*10
    for k0 in D:
        if k0!='spec':F.repin(D,p,k0)
    F.repin(D,p,'spec')
    weather=F.raw(D);t=R.simulate(weather,p)
    floor=1. if k else 0.;eye=np.array([0.,floor+1.1,-2.8]);target=np.array([0.,floor+.22,0.]);fov=50.;W,H=64,36;M=CAM.projection(eye,target,fov,W,H)
    cam=dict(format='camera-1',version='fixture-author-projection',basis='rh-yup-m',hz=[240,1],samples_n=N,width=W,height=H,sensor_width_mm=36.,parents=dict(stage_sha256=CAM.sha(stage),motion_sha256=CAM.sha(m)),shots=[dict(id='author-weather-view',i=[0,N-1])],samples={'author-weather-view':[dict(i=i,matrix=M.tolist(),eye_m=eye.tolist(),target_m=target.tolist(),horizontal_fov_deg=fov) for i in range(N-1)]},diagnostic_only=True)
    vv=dict(transport=t,stage=stage,camera=cam)
    def pin(k,z):return dict(id='visual:'+k,kind=V.KINDS[k],version=1,fp='9'*64,sha256=R.sha(F.enc(z)))
    vp={k0:pin(k0,z) for k0,z in vv.items()}
    vv['appearance']=dict(format='precipitation-appearance-1',authority='AUTHOR_INFERRED_OPTICAL_PROXY',parents=copy.deepcopy(vp),source='original fixture authored narrow water-streak guide palette/width',bgra=[180,150,130,100],diameter_m=.07,history_ticks=8)
    vp['appearance']=pin('appearance',vv['appearance'])
    # A native tick with actual active particles; no fixed synthetic image row.
    i=next(z['i'] for z in t['rows'] if z['i']>t['event_schedule'][0]['i']+10 and len(z['particles'])>=2)
    return weather,p,vv,vp,i
def draw(q,i=None):w,wp,d,p,n=q;return V.frame(w,wp,F.raw(d),p,n if i is None else i)
def repin(q,k):
    w,wp,d,p,i=q;p[k]['sha256']=R.sha(F.enc(d[k]))
    if k!='appearance':d['appearance']['parents'][k]=copy.deepcopy(p[k]);p['appearance']['sha256']=R.sha(F.enc(d['appearance']))
class Tests(unittest.TestCase):
    def test_two_native_source_numeric_guides(self):
        for k in (0,1):
            q=fixture(k);img,r=draw(q)
            self.assertEqual(img.shape,(36,64,4));self.assertGreater(np.count_nonzero(img[:,:,3]),0)
            self.assertTrue(r['visible']);self.assertFalse(r['release']);self.assertEqual(r['verdict'],'NEEDS REVIEW')
            self.assertEqual(draw(q)[1],r)
    def test_opaque_and_unknown_occluder(self):
        for unknown in (False,True):
            q=fixture(wall=True,unknown=unknown);img,r=draw(q)
            self.assertFalse(img.any());self.assertTrue(r['depth_or_unknown_blocked'])
    def test_near_and_offscreen_clip(self):
        q=fixture();c=q[2]['camera'];W,H=c['width'],c['height'];cam=V.G.read_projection(c['samples']['author-weather-view'][0],W,H)
        E,d,r=cam['eye'],cam['d'],cam['r']
        self.assertIsNone(V.segment_mask(E-d,E-d*2,cam,W,H,.01))
        self.assertIsNone(V.segment_mask(E+d+r*100,E+d+r*101,cam,W,H,.01))
        clip=V.segment_mask(E-d*.1,E+d*.2,cam,W,H,.01);self.assertIsNotNone(clip)
        sl,b,far=clip;self.assertTrue(b.any());self.assertGreater(far,.2);self.assertLessEqual(sl[0].stop,H);self.assertLessEqual(sl[1].stop,W)
    def test_no_splash_or_runoff_after_airborne_empty(self):
        q=fixture();i=next(x['i'] for x in reversed(q[2]['transport']['rows'][:-1]) if not x['particles'])
        img,r=draw(q,i);self.assertFalse(img.any());self.assertEqual(r['active_ids'],[])
    def test_stale_camera_and_forged_transport(self):
        q=fixture();q[2]['camera']['samples']['author-weather-view'][20]['matrix'][0][0]+=1
        with self.assertRaises(V.Refused):draw(q)
        repin(q,'camera')
        with self.assertRaises(ValueError):draw(q)
        q=fixture();q[2]['transport']['births'][0]['mass_kg']+=1;repin(q,'transport')
        with self.assertRaises(R.Refused):draw(q)
    def test_wrong_tick_and_unbound_style(self):
        q=fixture()
        with self.assertRaises(V.Refused):draw(q,q[2]['camera']['samples_n']-1)
        q[2]['appearance']['source']='';repin(q,'appearance')
        with self.assertRaises(V.Refused):draw(q)
if __name__=='__main__':unittest.main()
