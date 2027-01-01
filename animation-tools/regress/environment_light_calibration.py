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
def dynamic_fixture(k):
    """Two distinct finite native source worlds, each with an actual
    authored moving opaque set surface and exact change of lighting state.
    Source metadata and numbers only, never art or instrument measurement.
    """
    from world import background_plan as B
    from grey3d.motion3_clock import MotionClock
    loc,receiver,caster,rm,cm=('library','reading-wall','shutter','plaster','wood') if k==0 else ('market','clay-floor','canopy','clay','canvas')
    U=np.array([1.,0.,0.]) if k==0 else np.array([0.,0.,1.]);V=np.array([0.,1.,0.]) if k==0 else np.array([1.,0.,0.]);N=np.cross(U,V)
    scale=1. if k==0 else 1.7;T=21
    def shape(centre,s):return [(centre+s*(a*U+b*V)).tolist() for a,b in ((-1,-1),(1,-1),(1,1),(-1,1))]
    def transform(p):return dict(p=p.tolist(),q=[1.,0.,0.,0.])
    def is_blocked(i):return i>=10 if k==0 else i<10
    M=dict(format='motion-3',basis='rh-yup-m',hz=240,samples_n=T,skeletons={},samples=[dict(i=i,actors={}) for i in range(T)],objects=[dict(id=receiver,static=True,transforms=[transform(np.zeros(3))]),dict(id=caster,static=False,transforms=[transform((np.zeros(3) if is_blocked(i) else 8.*scale*U)) for i in range(T)])],surfaces=[dict(id=receiver+'-surface',object=receiver,material=rm,local=shape(np.zeros(3),scale)),dict(id=caster+'-surface',object=caster,material=cm,local=shape(2.*scale*N,scale*.7))])
    P=dict(format='picture-plan-2',size=[32,20],fps=[24,48,60],shots=[dict(id='shot',i=[0,T-1])]);camera=dict(format='camera-1',samples={'shot':[dict(i=i,matrix=[[20.,0.,16.,0.],[0.,20.,10.,0.],[0.,0.,1.,0.]]) for i in range(T-1)]})
    materials={r['id']:r['material'] for r in M['surfaces']};layout=dict(format=B.LAYOUT,scene=loc,parents={},locations=[dict(id=loc,palette={rm:[110,100,90],cm:[70,80,90]},sky=None,states=[dict(i=i,id='morning' if i<10 else 'later',weather='declared-clear' if i<10 else 'declared-haze',lighting='day' if i<10 else 'later-light') for i in range(T)])],objects=[dict(id=receiver,location=loc,role='set-static'),dict(id=caster,location=loc,role='set-dynamic')],surface_materials=materials,anchors=[],shots=[dict(id='shot',location=loc)])
    L=B.Layout(M,layout,P,camera,MotionClock.from_motion(M),B.export_rate(24),32,20)
    pin=dict(id='layout-'+loc,kind='background-layout',version=1,fp=B.digest({'layout':layout,'motion':M,'camera':camera}),sha256=B.digest(layout))
    rid=receiver+'-surface';states={};rows=[]
    for i in (0,10):
        name=layout['locations'][0]['states'][i]['id'];g=L.geometry(loc,i);h=C.geometry_pin(g);A,D=(10.,100.) if i==0 else (14.,120.);rho=.4 if k==0 else .6
        state=dict(receivers=[rid],toward_world=N.tolist(),casters={s:dict(material=v,opacity='opaque') for s,v in materials.items()});states[(loc,name)]=state
        light=dict(basis='rh-yup-m',model='uniform-single-directional-hard-lambertian',irradiance_unit='W/m2',direction=N.tolist(),direction_error=.0001,ambient=A,ambient_error=.1,direct=D,direct_error=.1,probes=[dict(normal=(np.eye(3)[j]*sign).astype(int).tolist(),irradiance=A+D*max(0.,float((np.eye(3)[j]*sign)@N)),error=.1) for j in range(3) for sign in (-1,1)])
        mat={sid:dict(material=v,source=dict(material=v,surface=sid,layout=copy.deepcopy(pin),geometry_sha256=h),reflectance=rho,reflectance_error=.001,transmission=0.,transmission_error=0.,model='opaque-lambertian') for sid,v in materials.items()}
        e=A if is_blocked(i) else A+D;r=dict(world_m=[0.,0.,0.],irradiance=e,irradiance_error=.1,radiance=e*rho/np.pi,radiance_error=.01,shadow='BLOCKED' if is_blocked(i) else 'CLEAR')
        rows.append(dict(location=loc,state=name,geometry_sha256=h,light=light,materials=mat,receivers={rid:r}))
    return L,states,dict(format=C.RULES,capability='fixture-no-enrollment',samples=rows,instrument_receipt={}),pin

class Test(unittest.TestCase):
    def test_two_numerical_source_worlds(self):
        for b in (True,False):
            L,s,p,l=fixture(b);r=C.replay(L,s,p,l);self.assertEqual((r['samples'],r['receiver_samples']),(1,1))
            # Repeated identical geometry at native ticks is deduplicated,
            # not a pretend 3 independent instrument measurements.
            self.assertEqual(len(C.expected_scope(L,s)),1)
    def test_two_dynamic_source_fields_reject_marginal_only(self):
        for k in (0,1):
            L,s,p,l=dynamic_fixture(k);self.assertEqual(C.replay(L,s,p,l)['samples'],2)
            self.assertEqual(len(C.expected_scope(L,s)),2)
            self.assertNotEqual(p['samples'][0]['geometry_sha256'],p['samples'][1]['geometry_sha256'])
            for tick in (0,1):
                # Deliberately show each scalar passes the previous marginal
                # O.assess checker before the new joint source check refuses.
                for fault in ('opposed-ambient','same-receiver-reflectance','shared-receiver-field'):
                    q=copy.deepcopy(p);row=q['samples'][tick];light=row['light'];light['ambient_error']=4.;light['direct_error']=4.
                    rid=next(iter(row['receivers']));r=row['receivers'][rid];rho=row['materials'][rid]['reflectance'];A,D=light['ambient'],light['direct'];blocked=r['shadow']=='BLOCKED';E=A if blocked else A+D
                    if fault=='opposed-ambient':
                        z=[v for v in light['probes'] if np.dot(v['normal'],light['direction'])<=0];z[0]['irradiance']=A-3.8;z[1]['irradiance']=A+3.8
                    elif fault=='same-receiver-reflectance':
                        for v in light['probes']:v['error']=4.
                        r['irradiance']=E-(3.6 if blocked else 7.);r['radiance']=(E+(3.2 if blocked else 6.))*rho/np.pi
                    else:
                        r['irradiance']=E+(3. if blocked else 5.);r['radiance']=r['irradiance']*rho/np.pi
                    state=s[(row['location'],row['state'])];g=L.geometry(row['location'],10*tick)
                    src={sid:dict(material=L.mat[sid],surface=sid,layout=l,geometry_sha256=row['geometry_sha256']) for sid in g}
                    self.assertTrue(C.O.assess(light,row['materials'],row['receivers'],g,{},state['receivers'],src,state['toward_world']),fault)
                    with self.assertRaisesRegex(PC.Invalid,'no common ambient/direct|incompatible with same calibrated reflectance',msg=fault):C.replay(L,s,q,l)
            # A prior state's exact sample cannot fill the new world pose.
            bad=copy.deepcopy(p);bad['samples'][1]['geometry_sha256']=bad['samples'][0]['geometry_sha256']
            with self.assertRaisesRegex(PC.Invalid,'foreign or duplicate'):C.replay(L,s,bad,l)
            # No actual calibration authority even for internally consistent
            # numeric source data, and no positive instrument mock.
            summary=C.replay(L,s,p,l)
            with self.assertRaisesRegex(PC.Hold,'not enrolled'):C.verify_instrument(SimpleNamespace(project='fixture'),dict(physical=p,layout=l,sources=[],owner={},reviewer={}),summary)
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
