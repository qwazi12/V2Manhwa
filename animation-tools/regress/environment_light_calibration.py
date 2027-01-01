"""Data-only radiometric fixture physics; no real instrument or media."""
import copy,sys,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from render import environment_light_calibration as C,environment_frame_plan as E
from finish import production_cels as PC
from unittest.mock import patch
from types import SimpleNamespace

def face(x,z,obj):return dict(world=np.array([[x-1.,-1.,z],[x+1.,-1.,z],[x+1.,1.,z],[x-1.,1.,z]]),normal=np.array([0.,0.,1.]),object=obj,role='set-static')
class Layout:
    def __init__(self,blocked):
        self.loc='studio' if blocked else 'hall';self.mat={'receiver':'plaster','caster':'wood'}
        self.roles={k:dict(location=self.loc) for k in self.mat}
        self.locations={self.loc:dict(states=[dict(id='day',lighting='sun') for _ in range(3)])}
        self.blocked=blocked
    def geometry(self,loc,i):
        return {'receiver':face(0.,0.,'receiver'),'caster':face(0. if self.blocked else 8.,2.,'caster')}

def fixture(blocked):
    L=Layout(blocked);state=dict(receivers=['receiver'],toward_world=[0.,0.,1.],casters={k:dict(material=v,opacity='opaque') for k,v in L.mat.items()})
    states={(L.loc,'day'):state};layout={'id':'layout','sha256':'a'*64,'kind':'background-layout','fp':'b'*64,'version':1};g=L.geometry(L.loc,0);h=C.geometry_pin(g)
    light=dict(basis='rh-yup-m',model='uniform-single-directional-hard-lambertian',irradiance_unit='W/m2',direction=[0.,0.,1.],direction_error=0.0001,ambient=10.,ambient_error=.1,direct=100.,direct_error=.1,probes=[dict(normal=[int(a) for a in np.eye(3)[i]*s],irradiance=110. if i==2 and s==1 else 10.,error=.1) for i in range(3) for s in (-1,1)])
    mat={k:dict(material=v,source=dict(material=v,surface=k,layout=copy.deepcopy(layout),geometry_sha256=h),reflectance=.5,reflectance_error=.001,transmission=0.,transmission_error=0.,model='opaque-lambertian') for k,v in L.mat.items()}
    e=10. if blocked else 110.
    receiver=dict(world_m=[0.,0.,0.],irradiance=e,irradiance_error=.1,radiance=e*.5/np.pi,radiance_error=.1,shadow='BLOCKED' if blocked else 'CLEAR')
    row=dict(location=L.loc,state='day',geometry_sha256=h,light=light,materials=mat,receivers={'receiver':receiver})
    packet=dict(format=C.RULES,capability='fixture-text-not-enrollment',samples=[row],instrument_receipt={})
    return L,states,packet,layout
class Test(unittest.TestCase):
    def test_two_numerical_source_worlds(self):
        for b in (True,False):
            L,s,p,l=fixture(b);r=C.replay(L,s,p,l);self.assertEqual((r['samples'],r['receiver_samples']),(1,1))
            # Repeated identical geometry at native ticks is deduplicated,
            # not a pretend 3 independent instrument measurements.
            self.assertEqual(len(C.expected_scope(L,s)),1)
    def test_missing_and_duplicate_geometry(self):
        L,s,p,l=fixture(False)
        q=copy.deepcopy(p);q['samples']*=2
        with self.assertRaisesRegex(PC.Invalid,'duplicate'):C.replay(L,s,q,l)
        original=L.geometry
        L.geometry=lambda loc,i: {'receiver':face(.5,0.,'receiver'),'caster':face(8.,2.,'caster')} if i==2 else original(loc,i)
        with self.assertRaisesRegex(PC.Hold,'missing source'):C.replay(L,s,p,l)
    def test_false_probe_and_material(self):
        for bad in ('probe','material','shadow','source','position'):
            L,s,p,l=fixture(True);row=p['samples'][0]
            if bad=='probe':row['light']['probes'][0]['irradiance']=50.
            elif bad=='material':row['materials']['caster']['reflectance']=.99;row['materials']['caster']['transmission']=.02
            elif bad=='shadow':row['receivers']['receiver']['shadow']='CLEAR'
            elif bad=='position':row['receivers']['receiver']['world_m']=[0,0,1]
            else:row['materials']['receiver']['source']['layout']['version']=2
            with self.assertRaises((PC.Invalid,PC.Hold),msg=bad):C.replay(L,s,p,l)
    def test_no_instrument_or_author_only(self):
        L,s,p,l=fixture(False);r=C.replay(L,s,p,l)
        m=SimpleNamespace(project='fixture');d=dict(physical=p,layout=l,sources=[],owner={},reviewer={})
        with self.assertRaisesRegex(PC.Hold,'not enrolled'):C.verify_instrument(m,d,r)
        self.assertFalse(C.ENROLLED)
        # Author-only carries no physical evidence; packet format must be
        # distinct, not a rebranded signed direction.
        with self.assertRaises(PC.Invalid):C.packet_shape(dict(format=E.LIGHT+'-1'))
    def test_unknown_material_and_unmodeled_world(self):
        L,s,p,l=fixture(False);s[(L.loc,'day')]['casters']['caster']['opacity']='unknown'
        with self.assertRaisesRegex(PC.Hold,'unknown or nonopaque'):C.replay(L,s,p,l)
        s[(L.loc,'day')]['casters']['caster']['opacity']='opaque';L.roles['unmeasured']={'location':L.loc}
        with self.assertRaisesRegex(PC.Hold,'lacks finite'):C.replay(L,s,p,l)
    def test_instrument_source_independence(self):
        L,s,p,l=fixture(False);r=C.replay(L,s,p,l);m=SimpleNamespace(project='fixture')
        d=dict(physical=p,layout=l,sources=[],owner={'signer':'owner','key_id':'o'},reviewer={'signer':'reviewer','key_id':'r'})
        facts=dict(project=m.project,layout=l,sources=[],samples_sha256=C.B.digest(p['samples']),scope_sha256=r['scope_sha256'])
        # Mock an enrollment only to prove same-person/readback mismatch fails.
        # No success case is claimed as independent real instrument evidence.
        with patch.object(C,'ENROLLED',{p['capability']:lambda *a:dict(facts=facts,principal='owner',key_id='x',verified=True)}):
            with self.assertRaisesRegex(PC.Invalid,'independent'):C.verify_instrument(m,d,r)
        changed=dict(facts,scope_sha256='x')
        with patch.object(C,'ENROLLED',{p['capability']:lambda *a:dict(facts=changed,principal='calibrator',key_id='c',verified=True)}):
            with self.assertRaisesRegex(PC.Invalid,'foreign'):C.verify_instrument(m,d,r)
if __name__=='__main__':unittest.main()
