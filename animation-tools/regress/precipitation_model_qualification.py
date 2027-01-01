"""Data-only numerical model tests; no actual source permission or signatures."""
import copy,json,sys,tempfile,unittest
from unittest.mock import patch
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import render.native_raster_worker
from world import precipitation_model_qualification as Q, precipitation as P, wind_adapter as WA
from regress.precipitation_exposure import actual,enc
class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.f=[]
        for k in (0,1):
            h=Path(cls.tmp.name).resolve()/str(k);h.mkdir()
            m,ids,plan,stage=actual(k,h)
            raw={x:m.file(ids[x]).read_bytes() for x in P.KINDS};D={x:json.loads(b) for x,b in raw.items()}
            pins={x:{j:m.d['artifacts'][ids[x]][j] for j in ('id','kind','version','fp','sha256')} for x in P.KINDS}
            sid=D['spec']['receiver_surface'];mat=D['spec']['receiver_material']['name']
            for d in (stage,D['motion']):
                next(s for s in d['surfaces'] if s['id']==sid)['material']=mat
            D['motion']['parents']['stage']=P.AIR.digest(stage)
            D['wind-contract']['motion_sha256']=WA.digest(D['motion']);D['wind-pin']['pin']['contract_sha256']=WA.digest(D['wind-contract'])
            D['wind-field']=WA.adapt(D['motion'],raw['wind-source'],D['wind-pin']['pin'],D['wind-contract'])
            for x in ('motion','wind-contract','wind-pin','wind-field'):
                raw[x]=enc(D[x]);pins[x]['sha256']=P.sha(raw[x]);D['spec']['parents'][x]=copy.deepcopy(pins[x])
            raw['spec']=enc(D['spec']);pins['spec']['sha256']=P.sha(raw['spec'])
            rig=m.file(ids['rig']).read_bytes()
            scope=Q.numeric(raw,pins,stage,{P.sha(rig):rig})
            cls.f.append((raw,pins,stage,{P.sha(rig):rig},dict(scope=scope,roles={'source':pins['source']})))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def ref(self,req):
        s=req['scope'];coef={k:dict(unit=w['unit'],nominal=w['value'],lower=w['value'],upper=w['value']) for k,w in s['params'].items()}
        fit={}
        for k,units in [('drag_kg_s',('m/s','N')),('outlet_rate_s_inv',('kg','kg/s'))]:
            fit[k]=[dict(input=x,input_unit=units[0],output=x*coef[k]['nominal'],output_unit=units[1],uncertainty=0.) for x in (1.,2.)]
        return dict(format=Q.REFERENCE,method=Q.A.METHOD,source_roles=req['roles'],**{k:s[k] for k in ('receiver','receiver_geometry_sha256','receiver_material','drop_material','events','emitter','drain','gravity_mps2')},reference_locator='original numeric fixture documentary reference',coefficients=coef,fit=fit,domain=s['envelope'].copy())
    def test_two_native_models(self):
        for k,(_,_,_,_,req) in enumerate(self.f):
            s=req['scope'];self.assertGreater(s['birth_mass_kg'],0);self.assertGreater(s['weighted_contacts'],0);self.assertGreater(s['drained_mass_kg'],0)
            self.assertEqual(s['possible_interception_samples']>0,bool(k))
            self.assertAlmostEqual(s['flux_integral_kg'],s['birth_mass_kg'],places=10)
            self.assertFalse(Q.reference_scope(req,self.ref(req))['production_release'])
    def test_foreign_reference_and_domain(self):
        req=self.f[0][-1]
        for which in ('receiver','receiver_material','events','source_roles','domain','fit','unit'):
            d=copy.deepcopy(self.ref(req))
            if which=='domain':d['domain']['max_incident_mps']=0
            elif which=='fit':d['fit']['drag_kg_s'][0]['output']+=1
            elif which=='unit':d['coefficients']['representative_mass_kg']['unit']='g'
            else:d[which]='foreign'
            with self.subTest(which=which),self.assertRaises(ValueError):Q.reference_scope(req,d)
    def test_missing_geometry_and_bad_mode(self):
        raw,p,stage,rigs,req=self.f[0]
        with self.assertRaises(ValueError):Q.numeric(raw,p,stage,{})
        with self.assertRaises(ValueError):Q.numeric(raw,p,dict(stage,surfaces=[]),rigs)
        with self.assertRaises(ValueError):Q.stage_metadata(None,None,None,[],[],Path('/invalid'),None,mode=Q.REQUEST,code_only=True)
        self.assertFalse(Q.stage_metadata(None,None,None,[],[],None,None,mode=Q.KIND)['production_release'])
        with self.assertRaises(Q.PC.Hold):Q.verify_review(None,{'signature':None})
    def test_wrong_review_scope(self):
        from types import SimpleNamespace
        req=self.f[0][-1]
        packet=dict(format=Q.PACKET,request=dict(id='request',kind=Q.REQUEST,version=1,fp='a'*64,sha256='b'*64),project_identity=dict(project='fixture'),reference=dict(id='reference',kind='data',version=1,fp='c'*64,sha256='d'*64))
        stamp=dict(signer='fixture reviewer',key_id='SHA256:reviewer',event='fixture-event',time='2027-01-01T00:00:00Z')
        packet['signature']=dict(Q.facts(packet,stamp),sig='fixture-not-signature')
        m=SimpleNamespace(d={'source':{'key_id':'SHA256:owner'}})
        with patch.object(Q.SRI,'role',return_value='SHA256:reviewer'):
            self.assertEqual(Q.verify_review(m,packet)[0],'SHA256:reviewer')
            changed=copy.deepcopy(packet);changed['reference']['sha256']='f'*64
            with self.assertRaises(ValueError):Q.verify_review(m,changed)
        with patch.object(Q.SRI,'role',return_value='SHA256:owner'):
            with self.assertRaises(ValueError):Q.verify_review(m,packet)
class ProjectionTests(unittest.TestCase):
    def test_exact_scoped_weather_roles(self):
        from studio import run as RUN,department_graph as DG,role_output as RO
        for mode,n,diag in ((Q.REQUEST,len(Q.BASE)+1,False),(Q.KIND,3,False),(RUN.QUAL_PRECIP_MODE,3,True),(RUN.PRECIP_RETENTION_MODE,3,True)):
            for i in ('a','b'):
                worker,dept,makes=DG.declaration(mode,i,{'output_id':i,'scoped':True})
                st=dict(id=i,run=['{py}',worker,mode],inputs=['role-'+str(x) for x in range(n)],diagnostic=diag,makes=makes)
                self.assertEqual(RUN.coordinator_mode(st),mode)
                st['makes'][0]['path']=RO.scoped('foreign',DG.SINGLE[mode][3]);self.assertRaises(ValueError,RUN.coordinator_mode,st)
    def test_unlocated_source_weather_cannot_be_promoted_to_local_scene(self):
        from regress.precipitation import fixture,raw,repin
        from finish import qualified_precipitation_work as QW
        for k in (0,1):
            D,pins=fixture(k);pins['source']['kind']='story-source';pins['reading']['kind']='story-reading';repin(D,pins,'source');repin(D,pins,'reading');b=raw(D);p=D['plan'];self.assertTrue(p['reader']['source_effects'])
            old=P.simulate(b,pins);self.assertEqual(P.verify(b,pins,old),'NEEDS REVIEW');self.assertTrue(old['births'])
            q=dict(runtime=dict(id='runtime',kind='approved-typed-scene-runtime-plan',version=1,sha256='1'*64,fp='2'*64),source=pins['source'],reading=pins['reading'],source_event='fixture-inert-grant',scene='typed-scene-001',global_frames=[0,p['timing']['frames']],global_native_range=[0,D['motion']['samples_n']-1],source_units=[u['id'] for u in D['source']['units']])
            self.assertRaises(ValueError,Q.numeric,b,pins,{}, {},source_projection=q)
            from plan import story_scene_assembly as SA
            self.assertRaises(ValueError,SA.compile,D['source'],D['reading'])
            self.assertRaises(ValueError,QW.rebuild,b,pins,{}, {},dict(source_projection=q))
            self.assertRaises(ValueError,P.verify,b,pins,old,source_projection=q)
            self.assertRaises(ValueError,P.verify,b,pins,dict(old,source_projection=q))
            from world import precipitation_exposure as PPE,precipitation_contact as PCB
            self.assertRaises(ValueError,PPE.derive,b,pins,old,{}, {},source_projection=q)
            self.assertRaises(ValueError,PCB.derive,b,pins,old,source_projection=q)
if __name__=='__main__':unittest.main(verbosity=2)
