"""Original numeric worlds and independently chosen fixture material values only."""
import copy,json,math,sys,unittest
from unittest.mock import patch
from types import SimpleNamespace
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from world import precipitation_retention as R
from regress import precipitation_model_qualification as MODELS
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        MODELS.Cases.setUpClass();cls.f=[]
        for k,(raw,p,stage,rigs,req) in enumerate(MODELS.Cases.f):
            if k:
                # New independent original fixture authoring BEFORE model qualification:
                # one emitter cell near native actor/prop, others away. No source pixels.
                raw=copy.deepcopy(raw);p=copy.deepcopy(p);spec=json.loads(raw['spec'])
                spec['emitter']['bounds_xz_m']=[-.6,-.2,3.,.2];spec['emitter']['cells_xz']=[3,1]
                raw['spec']=R.W.canon(spec)+b'\n';p['spec']['sha256']=R.W.sha(raw['spec'])
                req=dict(scope=R.Q.numeric(raw,p,stage,rigs))
            q=dict(scope=req['scope']);m=json.loads(raw['motion']);t,e,b=R.QW.rebuild(raw,p,stage,rigs,q['scope']);s=q['scope']
            # Distinct fixture material assumptions by context, explicitly not empirical.
            vals=dict(absorption_capacity_kg_m2=(k+1)*.00001,surface_storage_capacity_kg_m2=(k+1)*.00002,absorption_rate_s_inv=.5+k*.5,drain_rate_s_inv=.6)
            units=dict(absorption_capacity_kg_m2='kg/m2',surface_storage_capacity_kg_m2='kg/m2',absorption_rate_s_inv='1/s',drain_rate_s_inv='1/s')
            ref=dict(format=R.REFERENCE,method=R.Q.A.METHOD,model='FINITE_WELL_MIXED_ALTERNATIVE_RESERVOIR_NO_SPATIAL_WETTING',qualification_scope_sha256=R.Q.digest(s),receiver=R.receiver_geometry(m,s),source_events=s['events'],reference_locator='standalone numerical fixture material reference',coefficients={x:dict(unit=units[x],nominal=v,lower=v,upper=v) for x,v in vals.items()},rate_fit={x:[dict(mobile_mass_kg=u,rate_kg_s=u*vals[x],uncertainty_kg_s=0.) for u in (1.,2.)] for x in ('absorption_rate_s_inv','drain_rate_s_inv')},domain=dict(max_incident_speed_mps=10.,max_weighted_incident_energy_J=1.,max_flux_kg_m2_s=.1,max_total_incident_kg=10.))
            cls.f.append((q,m,t,e,b,ref))
    @classmethod
    def tearDownClass(cls):MODELS.Cases.tearDownClass()
    def test_two_source_models(self):
        for k,f in enumerate(self.f):
            r=R.simulate(*f);end=r['rows'][-1];self.assertAlmostEqual(end['nominal_incident_kg'],f[0]['scope']['arrived_mass_kg'],places=10)
            self.assertTrue(all(abs(q['balance_error_kg'])<=1e-10 for q in r['rows']))
            self.assertGreater(end['absorbed_model_kg'],0)
            self.assertGreater(end['unmodeled_excess_kg'],0)
            self.assertEqual(end['unresolved_interception_kg']>0,bool(k))
            self.assertFalse(r['physical_verified']);self.assertFalse(r['production_eligible']);self.assertFalse(r['visual_verified'])
            start=r['source_events'][-1]['i']
            self.assertTrue(all(q['discharged_model_kg']==0 for q in r['rows'][:start+1]))
            self.assertAlmostEqual(sum(q['model_incident_kg'] for q in r['model_incidents'])+sum(q['mass_kg'] for q in r['unresolved_incidents']),end['nominal_incident_kg'],places=10)
    def test_compartment_analytic(self):
        x,y,d=R.evolve(1.,0.,10.,1.,1.,.5);self.assertAlmostEqual(x,math.exp(-1));self.assertAlmostEqual(y,d);self.assertAlmostEqual(x+y+d,1.)
        x,y,d=R.evolve(1.,0.,.1,1.,1.,1.);self.assertAlmostEqual(y,.1);self.assertAlmostEqual(x+y+d,1.)
        self.assertAlmostEqual(x,.8*math.exp(-(1+math.log(.8)/2)))
        self.assertEqual(R.evolve(1.,0.,0.,0.,0.,1.),(1.,0.,0.))
    def test_foreign_material_scope(self):
        *parts,ref=self.f[0]
        for which in ('geometry','material','source','unit','fit','domain','drain'):
            d=copy.deepcopy(ref)
            if which=='geometry':d['receiver']['area_m2']+=1
            elif which=='material':d['receiver']['material']='other'
            elif which=='source':d['source_events'][0]['i']+=1
            elif which=='unit':d['coefficients']['absorption_capacity_kg_m2']['unit']='g/m2'
            elif which=='fit':d['rate_fit']['absorption_rate_s_inv'][0]['rate_kg_s']+=1
            elif which=='domain':d['domain']['max_total_incident_kg']=0
            else:d['coefficients']['drain_rate_s_inv']=dict(unit='1/s',nominal=.7,lower=.7,upper=.7)
            with self.subTest(which=which),self.assertRaises(ValueError):R.simulate(*parts,d)
    def test_proof_and_mode(self):
        q,m,t,e,b,ref=self.f[0];bad=copy.deepcopy(b);bad['contacts'][0]['mass_kg']*=2
        with self.assertRaises(ValueError):R.simulate(q,m,t,e,bad,ref)
        self.assertFalse(R.stage_metadata(None,None,None,[],[],None,None)['production_release'])
        with self.assertRaises(ValueError):R.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
        with self.assertRaises(R.PC.Hold):R.verify_review(None,{'signature':None})
    def test_review_role_scope(self):
        pin=lambda i:dict(id=i,version=1,fp='a'*64,sha256='b'*64)
        p=dict(format=R.PACKET,qualification=pin('model'),reference=pin('ref'),project_identity=dict(project='fixture'))
        stamp=dict(signer='fixture reviewer',key_id='SHA256:reviewer',event='event',time='2027-01-01T00:00:00Z')
        p['signature']=dict(R.review_facts(p,stamp),sig='mock-only')
        m=SimpleNamespace(d={'source':{'key_id':'SHA256:owner'}})
        with patch.object(R.SRI,'role',return_value='SHA256:reviewer'):
            self.assertEqual(R.verify_review(m,p)[0],'SHA256:reviewer')
            bad=copy.deepcopy(p);bad['reference']['version']=2
            with self.assertRaises(ValueError):R.verify_review(m,bad)
        with patch.object(R.SRI,'role',return_value='SHA256:owner'):
            with self.assertRaises(ValueError):R.verify_review(m,p)
if __name__=='__main__':unittest.main(verbosity=2)
