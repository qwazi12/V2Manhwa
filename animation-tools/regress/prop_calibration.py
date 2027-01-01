"""Original numeric calibration/work-order tests. No measured real-world
source, live signer, rendering or media. Actual source carry candidate remains
explicitly synthetic and no production proof is asserted."""
import sys,tempfile,unittest,copy,json
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress')]
from world import prop_calibration as C
from f6_prop_carry import source
from f6_native_loaded_turn import body_model
from f6_motion import SK

def calibration(w,rig,s):
    # Synthetic pressure/contact bounds are diagnostic controls only.
    ground=s['people'][0]['surface'];surfaces=set(w['surfaces'])-{ground}
    return dict(format=C.FORMAT,source_kind='SYNTHETIC_NUMERIC',work_order_sha256=C.digest(w),rig_sha256=w['rig_sha256'],actor=w['actor'],object=w['object'],side=w['side'],material=w['material'],material_source_sha256=None,
        transport_measurements={k:v for k,v in w['calibration'].items() if k!='evidence'},body_parcels=body_model(SK.load(rig),w['actor'],rig),
        digit_pressure_Pa={k:100000. for k in C.PT.DIGITS},sole_pressure_Pa={k:300000. for k in 'LR'},support_pressure_Pa={k:100000. for k in surfaces},ground_friction={ground:.8},
        digit_contact_m={k:dict(max_gap_m=.006,max_compression_m=.001) for k in C.PT.DIGITS},sole_contact_m={k:dict(max_gap_m=.006,max_compression_m=.001) for k in 'LR'})

class Tests(unittest.TestCase):
    def test_finite_distributed_pressure_and_friction(self):
        for half,pressure in ((.05,10000.),(.1,5000.)):
            V=np.array([[-half,0,-half],[-half,0,half],[half,0,half],[half,0,-half]])
            area=(2*half)**2;capacity=pressure*area
            p=dict(group='sole',vertices=V,normal=np.array([0.,1.,0.]),capacity_N=1000.,pressure_Pa=pressure,mu=.5)
            w=C.distributed_wrench([p],[0,capacity*.5,0],[0,0,0],[0,0,0])
            self.assertIsNotNone(w);self.assertLessEqual(w['peak_pressure_Pa'],pressure+1e-5);self.assertAlmostEqual(w['group_normal_N']['sole'],capacity*.5,places=6)
            self.assertIsNone(C.distributed_wrench([p],[0,capacity*1.1,0],[0,0,0],[0,0,0]))
            self.assertIsNone(C.distributed_wrench([p],[capacity*.6,capacity*.5,0],[0,0,0],[0,0,0]))
            self.assertIsNone(C.distributed_wrench([p],[0,capacity*.5,0],[capacity*half,0,0],[0,0,0]))
    def test_opposed_hand_and_shared_capacity(self):
        # Two material faces oriented oppositely. Both actual areas matter.
        v=np.array([[0.,-.05,-.05],[0.,.05,-.05],[0.,.05,.05],[0.,-.05,.05]])
        p=dict(group='thumb',vertices=v+[-.05,0,0],normal=np.array([1.,0,0]),capacity_N=20.,pressure_Pa=10000.,mu=.5)
        q=dict(group='index',vertices=v+[.05,0,0],normal=np.array([-1.,0,0]),capacity_N=20.,pressure_Pa=10000.,mu=.5)
        self.assertIsNotNone(C.distributed_wrench([p,q],[0,10,0],[0,0,0],[0,0,0]))
        self.assertIsNone(C.distributed_wrench([p],[0,10,0],[0,0,0],[0,0,0]))
        self.assertIsNone(C.distributed_wrench([p,q],[0,25,0],[0,0,0],[0,0,0]))
        bad=dict(p,vertices=np.zeros((3,3)))
        with self.assertRaisesRegex(ValueError,'zero actual'):C.distributed_wrench([bad],[0,1,0],[0,0,0],[0,0,0])
    def test_actual_two_source_work_orders(self):
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                s,rig,p,l,w=source(k,Path(t));key=s['people'][0]['skeleton']
                import hashlib
                rsha=hashlib.sha256(Path(rig).read_bytes()).hexdigest();o=C.work_order(p,s,{key:rsha});r=o['contacts'][0]
                self.assertEqual(r['actor'],w['actor']);self.assertEqual(r['object'],w['target']);self.assertEqual(r['side'],w['hand'][0]);self.assertEqual(o['native_scope'],[0,2400]);self.assertFalse(o['production_eligible'])
                self.assertEqual(r['source_effects'][w['release']],p['timing']['actions'][w['release']]['effect']*10)
                from motion import worker as W
                import subprocess
                e={}
                for name,kind,path,obj in [('plan','plan-2',Path(t)/f'plan-{k}.json',p),('stage','stage',Path(t)/f'stage-{k}.json',s),('rig','skeleton',Path(rig),None)]:
                    if obj is not None:path.write_bytes(W.canon(obj)+b'\n')
                    e[name]=dict(path=str(path.resolve()),kind=kind,version=1,fingerprint='a'*64,sha256=W.sha(path.read_bytes()),parents=[],draws=None,draft=True)
                e['stage']['parents']=[dict(id='plan',version=1,fp='a'*64,sha256=e['plan']['sha256'])]
                expected=C.build_work_order(e);self.assertEqual(expected['contacts'],o['contacts'])
                if k==0:
                    snap=Path(t)/'inputs.json';snap.write_bytes(W.canon(e));out=(Path(t)/'work-orders').resolve()
                    cmd=[sys.executable,str(R/'world/prop_calibration.py'),'--inputs',str(snap.resolve()),'--output',str(out),'--diagnostic']
                    proc=subprocess.run(cmd,capture_output=True,text=True,timeout=30);self.assertEqual(proc.returncode,0,proc.stdout+proc.stderr)
                    self.assertEqual(json.loads((out/'prop-force-work-order.json').read_text()),expected)

                cal=calibration(r,rig,s);C.validate(cal,r,SK.load(rig))
                bad=copy.deepcopy(cal);bad['source_kind']='INDEPENDENT_MEASURED'
                with self.assertRaisesRegex(C.Hold,'source missing'):C.validate(bad,r,SK.load(rig))
                bad=copy.deepcopy(cal);bad['digit_pressure_Pa'].pop('thumb')
                with self.assertRaisesRegex(ValueError,'incomplete'):C.validate(bad,r,SK.load(rig))
                bad=copy.deepcopy(cal);bad['sole_contact_m']['L']['max_gap_m']=.1
                with self.assertRaisesRegex(ValueError,'gap/compression'):C.validate(bad,r,SK.load(rig))
                with self.assertRaisesRegex(ValueError,'rig differs'):C.work_order(p,s,{key:'0'*64})
                with self.assertRaisesRegex(ValueError,'stale'):
                    wrong=copy.deepcopy(s);wrong['source']['plan_sha256']='0'*64;C.work_order(p,wrong,{key:rsha})
    def test_source_observation_and_signature_scopes(self):
        # Incomplete mock metadata never creates actual force authority.
        c=dict(source_kind='SYNTHETIC_NUMERIC',digit_pressure_Pa={},sole_pressure_Pa={},support_pressure_Pa={},ground_friction={},digit_contact_m={},sole_contact_m={},body_parcels={'evidence':{'kind':'synthetic-fixture'}},transport_measurements={})
        spec=C.measured_fields(c)
        with self.assertRaisesRegex(ValueError,'incomplete'):C.source_observations(c,{}, {},{})
        with self.assertRaisesRegex(C.Hold,'synthetic'):C.source_observations(c,{k:{} for k in spec},{k:{} for k in spec},{})
        d=dict(project_identity={'scope_id':'a'},observations={'digit_pressure_Pa':{'sha256':'1'*64}},approval=None)
        stage=dict(id='stage',version=1,fp='b'*64,sha256='c'*64)
        a=C.review_facts(d,'original',stage);b=copy.deepcopy(d);b['project_identity']['scope_id']='other'
        self.assertNotEqual(a,C.review_facts(b,'original',stage));self.assertNotEqual(a,C.review_facts(d,'original',{**stage,'version':2}))
    def test_signed_author_separation(self):
        import keys,uuid
        from character.common import signed
        from studio import signer as SG
        with tempfile.TemporaryDirectory() as t:
            trust,people=keys.make(Path(t)/'throwaway',{'author':'owner','reviewer':'reviewer'})
            stage=dict(id='stage',version=1,fp='b'*64,sha256='c'*64)
            d=dict(format=C.REVIEW,project_identity={'scope_id':'fixture'},author='author',observations={'digit_pressure_Pa':{'sha256':'1'*64}},author_statement=None,approval=None)
            def sign(f,who):return signed(f,who,'2026-12-31T00:00:00Z',uuid.uuid4().hex)
            d['author_statement']=sign(C.author_facts(d,'original',stage),people['author']);d['approval']=sign(C.review_facts(d,'original',stage),people['reviewer'])
            self.assertTrue(C.verify_signers(d,'original',stage,trust,{}))
            q=copy.deepcopy(d);q['author_statement']=None;q['approval']=sign(C.review_facts(q,'original',stage),people['reviewer'])
            with self.assertRaisesRegex(C.Hold,'signed accountable'):C.verify_signers(q,'original',stage,trust,{})
            q=copy.deepcopy(d);q['author']='reviewer';q['approval']=sign(C.review_facts(q,'original',stage),people['reviewer'])
            with self.assertRaisesRegex(C.Invalid,'author calibration facts'):C.verify_signers(q,'original',stage,trust,{})
            q=copy.deepcopy(d);q['observations']={};q['approval']=sign(C.review_facts(q,'original',stage),people['reviewer'])
            with self.assertRaisesRegex(C.Invalid,'author calibration facts'):C.verify_signers(q,'original',stage,trust,{})
            q=copy.deepcopy(d);q['author_statement']=sign(C.author_facts(q,'original',stage),people['author'])
            with self.assertRaisesRegex(C.Invalid,'reviewer calibration facts'):C.verify_signers(q,'original',stage,trust,{})
            with self.assertRaisesRegex(C.Invalid,'author calibration facts'):C.verify_signers(d,'original',{**stage,'version':2},trust,{})
            roles=json.loads((trust/'roles.json').read_text());roles['author-alias']='reviewer';(trust/'roles.json').write_text(json.dumps(roles))
            line=next(x for x in (trust/'allowed_signers').read_text().splitlines() if x.startswith('author '))
            with (trust/'allowed_signers').open('a') as f:f.write(line.replace('author ','author-alias ',1)+'\n')
            alias=SG.Signer(people['author'].key,'author-alias');q=copy.deepcopy(d);q['approval']=sign(C.review_facts(q,'original',stage),alias)
            with self.assertRaisesRegex(C.Invalid,'shared signing key'):C.verify_signers(q,'original',stage,trust,{})
            q=copy.deepcopy(d);q['approval']=sign(C.review_facts(q,'original',stage),people['author'])
            with self.assertRaisesRegex(C.Invalid,'owner alone'):C.verify_signers(q,'original',stage,trust,{})
            q=copy.deepcopy(d);q['author']='reviewer';q['author_statement']=sign(C.author_facts(q,'original',stage),people['reviewer']);q['approval']=sign(C.review_facts(q,'original',stage),people['reviewer'])
            with self.assertRaisesRegex(C.Invalid,'self-authored'):C.verify_signers(q,'original',stage,trust,{})
    def test_guard_only_calibration_packet_and_stale_source(self):
        from manifest import Manifest
        from gateset import Ctx
        with tempfile.TemporaryDirectory() as d:
            root=Path(d).resolve();m=Manifest(root/'manifest.json',project='synthetic-calibration-source')
            def put(i,v):f=root/(i+'.json');f.write_text(json.dumps(v));return f
            p=put('motion',{'format':'mock-only'});review=put('packet',{'format':C.REVIEW,'project_identity':{'foreign':True}})
            m.register('packet','data','packet.json')
            m.register('motion','motion','motion.json',parents=['packet'])
            c=Ctx(root,{},p,m=m,id='motion')
            self.assertIsNone(C.live_review(c)) # selected input is not the explicit independent guard role
            m.register('motion','motion','motion.json',parents=[],guard_parents=['packet'])
            c=Ctx(root,{},p,m=m,id='motion')
            with self.assertRaisesRegex(ValueError,'project scope'):C.live_review(c)
            review.write_text('{}')
            with self.assertRaisesRegex(ValueError,'changed registered bytes'):C.live_review(c)
    def test_production_profile_guard_role(self):
        from studio import production_contract as P
        q=P.requirements('typed-text','wordless',['cook'],[24])
        self.assertTrue(q['prop-force-calibration-inputs'].optional)
        self.assertIn('prop-force-calibration-inputs',q['motion'].guard_direct);self.assertTrue(q['prop-force-work-order'].optional)

    def test_fail_and_unbound_rows_never_adjudicated(self):
        with self.assertRaisesRegex(ValueError,'failed support'):
            C.adjudicate(None,None,None,[{'verdict':'FAIL'}],{})
if __name__=='__main__':unittest.main(verbosity=2)
