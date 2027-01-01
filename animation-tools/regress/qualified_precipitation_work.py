"""Two exact numeric source models, no pixel or renderer execution."""
import copy,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from finish import qualified_precipitation_work as Q
from regress import precipitation_model_qualification as MODELS
from motion import camera as C
from finish import layerplan as LP
import numpy as np
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        MODELS.Cases.setUpClass();cls.f=[]
        for k,(raw,p,stage,rigs,req) in enumerate(MODELS.Cases.f):
            m=json.loads(raw['motion']);t,e,b=Q.rebuild(raw,p,stage,rigs,req['scope'])
            width,height=960,540;camera=dict(width=width,height=height,samples={})
            picture=dict(size=[width,height],layers=[dict(id='weather-effect-layer',kind='effects')])
            # Exact native delivery samples around rain onset, cessation and residual drainage.
            ticks=sorted({x['i'] for x in t['event_schedule']}|{t['event_schedule'][0]['i']+20,t['event_schedule'][1]['i']+20})
            frames=[];objs={x['id']:x for x in m['objects']};surfs={x['id']:x for x in m['surfaces']};props={x['id']:x for x in stage['things']}
            parts={a:[dict(q,radius_exact=sk['parts'][q['name']]['radius']) for q in LP.parts_of(a,sk)] for a,r in m['skeletons'].items() for sk in [json.loads(rigs[r['sha256']])]}
            for i in ticks:
                shot=next(s['id'] for s in stage['shots'] if s['i'][0]<=i<s['i'][1]);eye=np.array([4.+k,3.,5.]);target=np.array([0.,1.,0.]);fov=50.
                row=dict(i=i,eye_m=eye.tolist(),target_m=target.tolist(),horizontal_fov_deg=fov,matrix=C.projection(eye,target,fov,width,height).tolist())
                camera['samples'].setdefault(shot,[]).append(row);cam=Q.CAM.read_projection(row,width,height)
                world,*_=Q.NG.world_at(objs,surfs,props,i,cam,width,height)
                a,d,*_=Q.NG.actor_at(m,parts,i,{a:i for a in parts},cam,width,height)
                frames.append(dict(i=i,shot=shot,uses=[dict(rate=str(rate),frame=i*rate//240) for rate in (24,48,60) if i*rate%240==0],objects=world,physical_actors=a,drawing_actors=d))
            guide=dict(canvas=[width,height],clock=dict(hz=[240,1],samples_n=m['samples_n']),frames=frames,scope=dict(ranges=[dict(shot=f['shot'],i=[f['i'],f['i']+1]) for f in frames]))
            cls.f.append((guide,m,camera,picture,t,e,b))
    @classmethod
    def tearDownClass(cls):MODELS.Cases.tearDownClass()
    def test_two_source_scopes(self):
        for g,m,c,p,t,e,b in self.f:
            w=Q.native_scope(g,m,c,p,t,e,b);self.assertEqual(len(w['frames']),len(g['frames']));self.assertGreater(w['weighted_parcel_samples'],0)
            self.assertFalse(w['production_eligible']);self.assertFalse(w['physical_verified'])
            stop=t['event_schedule'][1]['i'];r=next(f for f in w['frames'] if f['i']==stop)
            self.assertEqual(r['state']['precipitation'],'off');self.assertTrue(all(q['born_i']<stop for q in r['weighted_parcels']))
            self.assertTrue(all(q['status'].startswith('HOLD') for f in w['frames'] for q in f['weighted_parcels']))
            self.assertTrue(all(f['effect_layer_assignment'] is None for f in w['frames']))
    def test_foreign_source_geometry_clock(self):
        g,m,c,p,t,e,b=self.f[0]
        for which in ('geometry','rate','camera','source'):
            gg,cc,ee=copy.deepcopy(g),copy.deepcopy(c),copy.deepcopy(e)
            if which=='geometry':next(iter(gg['frames'][0]['objects'].values()))['surfaces'][0]['world_m'][0][0]+=1
            elif which=='rate':gg['frames'][0]['uses'][0]['frame']+=1
            elif which=='camera':cc['samples'].pop(gg['frames'][0]['shot'])
            else:ee['transport_sha256']='f'*64
            with self.subTest(which=which),self.assertRaises(ValueError):Q.native_scope(gg,m,cc,p,t,ee,b)
        r=MODELS.Cases.f[0];scope=copy.deepcopy(r[-1]['scope']);scope['model_contact_sha256']='0'*64
        with self.assertRaises(ValueError):Q.rebuild(*r[:4],scope)
    def test_stale_identity(self):
        pin=lambda i:dict(id=i,kind=i,version=1,fp='a'*64,sha256='b'*64)
        req=dict(roles={k:pin(k) for k in ('motion','stage')},rigs=[pin('rig')])
        g=dict(numerical_guide_approved_inputs=True,inputs=dict(req['roles'],plan=pin('picture-plan')),skeletons={'actor':pin('rig')})
        Q.guide_identity(g,req,pin('picture-plan'))
        for k in ('stage','motion','rig','picture-plan'):
            x=copy.deepcopy(g)
            if k=='rig':x['skeletons']['actor']['version']=2
            elif k=='picture-plan':x['inputs']['plan']['version']=2
            else:x['inputs'][k]['version']=2
            with self.subTest(k=k),self.assertRaises(ValueError):Q.guide_identity(x,req,pin('picture-plan'))
    def test_chord_frustum(self):
        # Simple exact camera-facing coordinate frame for scalar clip only.
        cam={'M':np.array([[1.,0.,5.,0.],[0.,1.,5.,0.],[0.,0.,1.,0.]])}
        seg=Q.projected_chord(cam,[[-10.,0.,1.],[10.,0.,1.]],[10,10])
        self.assertEqual(seg['status'],'CHORD_IN_FRUSTUM_OCCLUSION_UNPROVED')
        self.assertTrue(np.allclose(seg['pixels'],[[0,5],[10,5]]))
        self.assertEqual(Q.projected_chord(cam,[[-10.,0.,1.],[-9.,0.,1.]],[10,10])['status'],'CHORD_OUTSIDE_FRUSTUM')
    def test_mode_scope(self):
        self.assertFalse(Q.stage_metadata(None,None,None,[],[],None,None,code_only=True)['production_release'])
        with self.assertRaises(ValueError):Q.stage_metadata(None,None,None,[],[],Path('/invalid'),None,code_only=True)
        with self.assertRaises(ValueError):Q.stage_metadata(None,None,None,[],[],None,None,mode='foreign')
if __name__=='__main__':unittest.main(verbosity=2)
