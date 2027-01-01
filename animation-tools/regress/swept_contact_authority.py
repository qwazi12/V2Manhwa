"""Pure numeric bearing scope controls; no source enrollment or media."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress'),str(ROOT/'studio')]
from world import swept_contact_authority as C,swept_source_intent as SI
from gates import swept_world_support as SWW,swept_world_solids as SWO
from regress.swept_world_support import rect,box,obj

def trace(i=0,force=10.,pressure=1000.,area=.1):
    return dict(i=i,force_N=[0.,force,0.],moment_Nm=[0.,0.,0.],normal_lower_N=force,normal_upper_N=force,tangential_upper_N=0.,peak_pressure_upper_Pa=pressure,gap_upper_m=0.,penetration_upper_m=0.,area_lower_m2=area,whole_material_negative_extent_upper_m=0.,unlocalized_contact_upper_area_m2=0.,evidence_ref='synthetic arithmetic only')
def poly(oid,h):
    return SWW.Polygon(rect(oid,h=h))
class Bounds:
    def __init__(self,e=0.):self.e=e
    def one(self,*a):return dict(outer_error_upper_m=self.e,nominal_travel_upper_m=0.)
    def pair(self,*a):return dict(source_outer_path_error_sum_m=self.e,nominal_relative_travel_upper_m=0.)
class Tests(unittest.TestCase):
    def test_finite_sole_bearing_geometry_and_pressure_faults(self):
        G=poly('floor',1.);region=poly('floor',.2);O=SWW.WorldObject(obj('floor',[0,0,0]),2)
        # A synthetic conservatively enclosing capsule above a finite sole
        # polygon, with independent idealized flat contact localization.
        # Both rows stationary. No actual human anatomy claim.
        X=np.array([[[0.,.05,0.],[0.,.05,0.]],[[0.,.05,0.],[0.,.05,0.]]]);A=SimpleNamespace(parts={'Lfoot':(X,.08)},bounds={'Lfoot':np.zeros(1)},use=np.ones(2,bool))
        small=poly('floor',.04);pt=np.stack([small.points,small.points]);cl=dict(mode='plant',i=dict(hold=[0,1]))
        limits=dict(mu=.5,capacity_N=20.,pressure_Pa=1000.)
        self.assertTrue(C.sole_interval(SimpleNamespace(n=2),A,'Lfoot',O,G,region,trace(force=1.,area=.002),limits,Bounds(),cl,pt))
        for change in ('pressure','penetration','friction','uncertainty','wrong_patch','outside','tangent','unlocalized','measured_penetration'):
            t=trace(force=1.,area=.002);lim=copy.deepcopy(limits);aa=copy.deepcopy(A);p=pt.copy();b=Bounds()
            if change=='pressure':t['peak_pressure_upper_Pa']=2000.
            elif change=='penetration':aa.parts['Lfoot'][0][:,:,1]-=.06
            elif change=='friction':t['force_N']=[20.,10.,0.];t['tangential_upper_N']=20.
            elif change=='uncertainty':b=Bounds(.1)
            elif change=='wrong_patch':p[:,:,0]+=.5
            elif change=='outside':aa.parts['Lfoot'][0][:,:,0]+=.3
            elif change=='tangent':aa.parts['Lfoot']=(aa.parts['Lfoot'][0],.05)
            elif change=='unlocalized':t['unlocalized_contact_upper_area_m2']=.001
            elif change=='measured_penetration':t['whole_material_negative_extent_upper_m']=.001
            self.assertFalse(C.sole_interval(SimpleNamespace(n=2),aa,'Lfoot',O,G,region,t,lim,b,cl,p),change)
    def test_exact_static_closed_base_not_wrong_face_or_penetration(self):
        from regress.swept_world_solids import solid,plane
        a=solid('box',obj('box',[0,.06,0]));b=plane('floor',obj('floor',[0,0,0]),poly=rect('floor',h=1.))
        M=SimpleNamespace(n=2,contacts=[],data=dict(things={'box':dict(mass_kg=1.,events=[])}))
        S=dict(things=[dict(id='box',at=dict(surface=b.id,p=[0.,0.]),mass=dict(value=1.))])
        base=next(v for v in a.G.faces if np.allclose(v.n,[0.,-1.,0.]))
        r=poly('floor',.2);t=trace(force=9.81,area=.01,pressure=1000.);limits=dict(mu=.5,capacity_N=20.,pressure_Pa=1000.)
        self.assertTrue(C.prop_interval(M,S,a,b,base.id,r,t,limits,Bounds()))
        with self.assertRaises(ValueError):C.prop_interval(M,S,a,b,next(v.id for v in a.G.faces if v.id!=base.id),r,t,limits,Bounds())
        self.assertFalse(C.prop_interval(M,S,a,b,base.id,r,t,limits,Bounds(.001)))
        t['peak_pressure_upper_Pa']=2000.
        self.assertFalse(C.prop_interval(M,S,a,b,base.id,r,t,limits,Bounds()))
        s=copy.deepcopy(S);s['things'][0]['at']['surface']='foreign'
        with self.assertRaises(Exception):C.prop_interval(M,s,a,b,base.id,r,t,limits,Bounds())
    def test_actual_native_source_static_prop_bearing_replay(self):
        from f6_motion import fixture,numeric_skeleton,S
        from regress.swept_world_authority import docs
        from world import swept_world_authority as WA
        from motion import worker as W
        from gates import temporal as T
        with tempfile.TemporaryDirectory() as t:
            base=Path(t).resolve();P,L,stage=fixture(1)
            for f in stage['surfaces']:f['material']='synthetic-floor'
            for p in stage['things']:
                p['material']='synthetic-material-'+p['id'];p['material_source']=dict(id=p['material'],source='numeric fixture only',sha256='a'*64)
            M,why=S.solve(stage,{k:numeric_skeleton(base,k) for k in ('small','tall')});self.assertIsNotNone(M,why)
            mat,path=docs(P,stage,M)
            for row in mat.values():
                for f in row['faces']:f['outer_error_m']=0.
            for o in path['objects'].values():
                for z in o['intervals']:z['origin_error_m']=z['orientation_error_rad']=0.
            bounds=WA.WorldBounds(M,WA.numeric(P,stage,M,mat,path,capture='SYNTHETIC_NUMERIC'))
            N=T.Motion(M,base);shapes,_=SWW.geometry(N);by={(o.id,g.id):(o,g) for o,g in shapes}
            docs0={}
            for q in stage['things']:
                oid=q['id'];sid=q['at']['surface'];src=next(f for f in M['surfaces'] if f['id']==sid);o,g=by[oid,oid+'/closed-volume']
                f=next(f for f in g.faces if np.allclose(f.n,[0.,-1.,0.]))
                V=f.points@o.R[0].T+o.p[0];center=V.mean(0);R=list(reversed((center+1.1*(V-center)).tolist()))
                mass=q['mass']['value'];force=mass*9.81;area=sum(x['area_m2'] for x in C.PCAL.pressure_cells(V))
                docs0['static-prop:'+oid+':'+sid]=dict(kind='static-prop-base',receiver=sid,region=R,limits=dict(mu=.3,capacity_N=force*2,pressure_Pa=10000.),scope=[0,N.n-1],traces=[trace(i,force=force,pressure=10000.,area=area*.9) for i in range(N.n-1)],actor=None,part=None,patch=None,prop=oid,base=f.id,center_of_mass_local_m=[0.,0.,0.],material_contact_model='INDEPENDENT_FINITE_STATIC_BASE_CONTACT')
            d=dict(motion_commitment=bounds.motion_commitment,capture_class='SYNTHETIC_NUMERIC',contacts=docs0)
            world=dict(stage=stage,plan=P,materials=mat)
            q=C.prove(M,base,bounds,world,None,d);self.assertFalse(q['physical_release'])
            print('native static bearing synthetic source scope',[(x['objects'],x['clear_intervals']) for x in q['scope']],flush=True)
            self.assertTrue(all(z['full_contact_scope_clear'] for z in q['scope']),q)
            # Actual same numeric pair universe with fictional temporary
            # packet callback, not actual current enrolled source standing.
            from world import swept_clearance_authority as SC
            from unittest.mock import patch
            x=SC.derive(M,base,bounds);a=dict(doc=dict(d,body_parcels={},body_review_sha256=None),packet_sha256='a'*64,record_scope={},parcel_calibrations={})
            with patch.object(C,'live_review',return_value=a):
                x=C.apply(None,M,base,x,bounds,world,None)
            self.assertTrue(x['full_clear']);self.assertEqual(x['categories']['CALIBRATED_BEARING_CONTACT'],1440);self.assertFalse(x['production_release'])
            name=next(iter(docs0));d['contacts'][name]['traces'][0]['whole_material_negative_extent_upper_m']=.002
            b=C.prove(M,base,bounds,world,None,d)
            self.assertIn([0,0],next(z for z in b['scope'] if z['source_contact']==name)['held_intervals'])
    def test_parcel_source_exact_raw_bytes_and_mixed_lane_scoping(self):
        from f6_motion import fixture,numeric_skeleton,SK
        from f6_native_loaded_turn import body_model
        from motion import worker as W
        with tempfile.TemporaryDirectory() as t:
            base=Path(t).resolve();P,L,stage=fixture(1);rig=numeric_skeleton(base,'small');sk=SK.load(rig);who=stage['people'][0]['id'];h=W.sha(Path(rig).read_bytes())
            model=body_model(sk,who,rig);d=dict(format=C.PARCEL_SOURCE,capture_class='SYNTHETIC_NUMERIC',actor=who,rig_sha256=h,plan_sha256=P['plan_sha256'],stage_sha256=C.sha(stage),motion_commitment='a'*64,mass_kg=model['mass_kg'],parcels=model['parcels'],instrument='test fixture',source_reference='fixture-only',method='artificial numeric model')
            raw=W.canon(d)
            def verify(v):return C.parcel_source(v,capture='SYNTHETIC_NUMERIC',actor=who,rig_sha=h,sk=sk,plan=P,stage=stage,motion='a'*64)
            cal=verify(raw);self.assertEqual(cal['evidence'],dict(kind='synthetic-fixture',sha256=W.sha(raw)))
            for field,val in [('rig_sha256','b'*64),('motion_commitment','b'*64),('mass_kg',model['mass_kg']+1),('evidence',{'kind':'unverified-calibration','sha256':'a'*64})]:
                x=dict(d,**{field:val})
                with self.subTest(field=field),self.assertRaises(ValueError):verify(W.canon(x))
            planted=dict(d,capture_class='INDEPENDENT_MEASURED',method='INDEPENDENT_MEASURED_ARTICULATED_MASS_PARCELS')
            with self.assertRaises(ValueError):C.parcel_source(W.canon(planted),capture='INDEPENDENT_MEASURED',actor=who,rig_sha=h,sk=sk,plan=P,stage=stage,motion='a'*64)
            # Actual raw documentary pin and exact dual-lane packet schema
            # cannot be replaced with arbitrary embedded parcel bytes.
            ref=dict(id='parcel',sha256=W.sha(raw))
            a=dict(doc=dict(contacts={'sole':dict(kind='sole',actor=who),'base':dict(kind='static-prop-base')},body_parcels={who:ref},body_review_sha256='b'*64),parcel_calibrations={who:cal})
            before=copy.deepcopy(a);v,n=C.lane_scope(a,False);self.assertEqual(set(v['contacts']),{'base'});self.assertFalse(n);self.assertEqual(v['body_parcels'],{})
            v,n=C.lane_scope(a,True);self.assertEqual(set(v['contacts']),{'sole'});self.assertEqual(n,{who:cal});self.assertEqual(a,before)
            with self.assertRaises(ValueError):C.lane_scope(dict(a,parcel_calibrations={}),True)
            p=base/'packet.json';p.write_bytes(W.canon(dict(format=C.PACKET,body_parcels={who:ref})));f=base/'parcel.json';f.write_bytes(raw)
            rec={'packet':(p,dict(kind='data')),'parcel':(f,dict(kind='data'))}
            self.assertEqual(C.guard_roster(rec,['packet','parcel']),{'packet','parcel'})
            with self.assertRaises(ValueError):C.guard_roster(rec,['packet'])
    def test_disposable_signature_scope_and_synthetic_guard_denied(self):
        from manifest import Manifest
        from gateset import Ctx
        from character.common import signed
        import keys,uuid
        with tempfile.TemporaryDirectory() as t:
            base=Path(t).resolve();h=base/'project';h.mkdir()
            trust,people=keys.make(base/'keys',{'author':'reviewer','reviewer':'reviewer','owner':'owner'})
            m=Manifest(h/'manifest.json',project='original-bearing-control',trust=trust)
            def put(i,k,d,parents=()):
                f=h/(i+'.json');f.write_bytes(C.W.canon(d));m.register(i,k,f.name,parents=parents);return C.PC.pin(m.d['artifacts'][i])
            p=put('plan','plan-2',{'fixture':'plan'});s=put('stage','stage',{'fixture':'stage'},['plan'])
            d=dict(format=C.PACKET,capture_class='SYNTHETIC_NUMERIC',project_identity=m.source_scope()['identity'],plan=SI.target('plan','plan-2',p['version'],{'fixture':'plan'}),stage=SI.target('stage','stage',s['version'],{'fixture':'stage'}),motion_commitment='a'*64,world_review_sha256='b'*64,body_review_sha256=None,instrument='disposable synthetic fixture',method='INDEPENDENT_CONTINUOUS_CONTACT_FORCE_PRESSURE_INTERVAL_BOUNDS',contacts={'fixture':{'kind':'static-prop-base'}},body_parcels={},author='author',author_statement=None,approval=None)
            def sign(f,who):return signed(f,people[who],'2026-12-31T00:00:00Z',uuid.uuid4().hex)
            d['author_statement']=sign(C.facts(d,m.project,s,False),'author');d['approval']=sign(C.facts(d,m.project,s,True),'reviewer')
            put('packet','data',d);m.source('DISPOSABLE numeric bearing source only',True,people['owner'])
            C.verify_signers(d,m,s)
            for fault in ('stale','same','owner','foreign-stage','semantic'):
                x=copy.deepcopy(d)
                if fault=='stale':x['motion_commitment']='0'*64
                elif fault=='foreign-stage':x['stage']['id']='foreign'
                elif fault=='semantic':x['stage']['semantic_sha256']='f'*64
                else:x['approval']=sign(C.facts(x,m.project,s,True),'author' if fault=='same' else 'owner')
                with self.assertRaises(ValueError):C.verify_signers(x,m,s)
            rec={i:(m.file(i),v) for i,v in m.d['artifacts'].items()};self.assertEqual(C.guard_roster(rec,['packet']),{'packet'})
            c=Ctx(ROOT,dict(name=m.project),m.path,m=m,id=None)
            with self.assertRaises(C.PC.Hold):C.review_scope(m,c,rec,['plan','stage'],['packet'],{'expected_motion':'a'*64})
            d['capture_class']='INDEPENDENT_MEASURED';put('packet','data',d);rec['packet']=(m.file('packet'),m.d['artifacts']['packet'])
            with self.assertRaises(C.PC.Hold):C.review_scope(m,c,rec,['plan','stage'],['packet'],{'expected_motion':'a'*64})
    def test_pressure_wrench_cannot_hide_outside_support_torque(self):
        r=poly('floor',.2);t=trace();lim=dict(mu=.5,capacity_N=20.,pressure_Pa=1000.)
        self.assertTrue(C.pressure(t,lim,r.points,r.n,r.points.mean(0)))
        t['moment_Nm']=[0.,0.,100.]
        self.assertFalse(C.pressure(t,lim,r.points,r.n,r.points.mean(0)))
if __name__=='__main__':unittest.main(verbosity=2)
