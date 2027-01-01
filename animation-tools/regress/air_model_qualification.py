"""Two actual independent numerical model scenes; no keys, media, signatures."""
import copy,sys,unittest,tempfile
from unittest.mock import Mock,patch
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'regress'),str(R/'studio')]
from world import air_model_qualification as A,motion3_air as AIR
from motion import worker as W
from finish import production_cels as PC
from f6_air import fixture
def pin(i,kind='data',sha=None):
    return dict(id=i,kind=kind,version=1,fp=W.sha(i.encode()),sha256=sha or W.sha((i+'source').encode()))
class Tests(unittest.TestCase):
    def fixture(self,k):
        if k==0:
            M,S=fixture(120,2,wind=True,moving=False);actor='hero';floor='deck';rigid='wall'
            S['entities']=[S['entities'][0],S['entities'][3],S['entities'][5]]
        else:
            M,S=fixture(240,1,wind=False,moving=False);actor='porter';floor='quay';rigid='sign'
            for row in M['samples']:row['actors'][actor]=row['actors'].pop('hero')
            M['objects'][0]['id']=floor;M['surfaces'][0].update(id='quay-top',object=floor)
            S['entities']=[S['entities'][1],S['entities'][4],S['entities'][5]]
            S['entities'][0].update(id='coat',mass_kg=.07,anchor=dict(actor=actor,joint='chest'))
            S['entities'][1].update(id='grit',mass_kg=.003,settle_surface='quay-top')
            S['entities'][2].update(id='sign',position_m=[1.,0.,-1.])
            for r in S['field']['samples']:r['velocity_mps']=[0,0,-2.]
        M['skeletons']={actor:{'sha256':W.sha(actor.encode())}}
        M['objects'].append(dict(id=rigid,static=True,transforms=[dict(p=S['entities'][-1]['position_m'],q=[1,0,0,0])]))
        mp={e['id']:pin('material-'+e['id']) for e in S['entities']}
        roster=dict(format='air-roster-1',entities=[dict(id=e['id'],kind=e['kind'],mode=e['mode'],anchor=e.get('anchor'),source=e['material_source'],source_sha256=mp[e['id']]['sha256']) for e in S['entities']])
        coverage=[dict(id=actor,effects=[S['entities'][0]['id']]),dict(id=floor,effects=[S['entities'][1]['id']]),dict(id=rigid,effects=[S['entities'][2]['id']])]
        D={'air':{'coverage':coverage}};field_pin=pin('field-source')
        scope=A.numeric_scope(M,S,roster,D,mp,field_pin,S['field'])
        req=dict(scope=scope,project_identity={'project':'fixture','scope_id':'0'*32});rp=pin('request',A.REQUEST)
        refs={}
        for e in scope['entities']:
            c={n:dict(unit=r['unit'],nominal=r['value'],lower=r['value'],upper=r['value']) for n,r in e['coefficient_values'].items()}
            fit={n:[dict(input=x,input_unit=A.FORCES[n],force_N=x*r['nominal'],uncertainty_N=0.) for x in (0.1,0.2)] for n,r in c.items() if n in A.FORCES}
            dom=copy.deepcopy(e['model_envelope'])
            d=dict(format=A.REFERENCE,method=A.METHOD,entity=e['id'],kind=e['kind'],mode=e['mode'],source_material=e['material'],geometry_sha256=e['geometry_sha256'],reference_locator='original test reference only, no real calibration',coefficients=c,force_fit=fit,domain=dom,exposure_sha256=e['exposure_sha256'])
            i='ref-'+e['id'];refs[i]=(pin(i),d)
        field=scope['field'];rd=dict(format=A.FIELD,method=A.METHOD,source_field=field['source'],reference_locator='original test field reference, no instrument',samples=field['samples'],gravity_mps2=field['gravity_mps2'],velocity_uncertainty_mps=0.)
        refs['field-ref']=(pin('field-ref'),rd)
        packet=dict(format=A.PACKET,request=rp,project_identity=req['project_identity'],references=sorted([r[0] for r in refs.values()],key=lambda p:p['id']),signature=None)
        return M,S,roster,D,mp,field_pin,req,rp,packet,refs
    def check(self,f):return A.calibration_scope(*f[-4:])
    def test_two_independent_numeric_models(self):
        for k in (0,1):
            f=self.fixture(k);M,S=f[:2];scope=f[-4]['scope'];a=self.check(f)
            self.assertEqual(scope['expected_track_sha256'],W.sha(W.canon(AIR.simulate(M,S))+b'\n'))
            self.assertTrue(a['calibrated_model_only']);self.assertFalse(a['actual_force_verified']);self.assertFalse(a['physical_instrument_verified']);self.assertFalse(a['visual_verified'])
            self.assertTrue(any(e['model_envelope']['max_sampled_unconstrained_force_N']>0 for e in scope['entities']))
    def test_missing_foreign_or_bad_reference(self):
        f=self.fixture(0);req,rp,packet,refs=f[-4:];i=next(x for x in refs if x!='field-ref');p,d=refs[i]
        refs.pop(i);packet['references']=[x for x in packet['references'] if x['id']!=i]
        with self.assertRaises(PC.Hold):A.calibration_scope(req,rp,packet,refs)
        refs[i]=(p,d);packet['references']=sorted([r[0] for r in refs.values()],key=lambda x:x['id']);d['source_material']=pin('another-material')
        with self.assertRaisesRegex(ValueError,'foreign material'):self.check(f)
        f=self.fixture(0);d=next(v[1] for v in f[-1].values() if v[1].get('mode')=='tether');d['coefficients']['mass_kg']['unit']='g'
        with self.assertRaisesRegex(ValueError,'SI coefficient'):self.check(f)
    def test_wrong_field_force_or_geometry(self):
        # Copy the reference before mutation; immutable expected fixture is distinct.
        f=self.fixture(0);d=f[-1]['field-ref'][1];d['samples']=copy.deepcopy(d['samples']);d['samples'][-1]['velocity_mps']=[99.,0,0]
        with self.assertRaisesRegex(ValueError,'nominal velocity'):self.check(f)
        f=self.fixture(1);d=next(v[1] for v in f[-1].values() if v[1].get('mode')=='tether');d['force_fit']['drag_kg_s'][0]['force_N']+=1
        with self.assertRaisesRegex(ValueError,'reference fit'):self.check(f)
        f=self.fixture(0);d=next(v[1] for v in f[-1].values() if v[1].get('mode')=='free');d['domain']['max_sampled_unconstrained_force_N']=0
        with self.assertRaisesRegex(ValueError,'exceeds independent'):self.check(f)
        f=self.fixture(1);d=next(v[1] for v in f[-1].values() if v[1].get('mode')=='rigid');d['geometry_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'geometry'):self.check(f)
    def test_wrong_review_scope(self):
        f=self.fixture(0);f[-2]['project_identity']={'project':'different'}
        with self.assertRaisesRegex(ValueError,'project'):self.check(f)
        f=self.fixture(1);f[-2]['references'].pop()
        with self.assertRaisesRegex(ValueError,'reference pins'):self.check(f)
    def test_missing_or_wrong_independent_reviewer(self):
        f=self.fixture(0);packet=f[-2];m=Mock();m.d={'source':{'key_id':'SHA256:owner'}}
        with self.assertRaisesRegex(PC.Hold,'reviewer'):A.verify_review(m,packet)
        stamp={'signer':'reviewer','key_id':'SHA256:reviewer','event':'fixture','time':'2026-12-31T00:00:00Z'}
        packet['signature']={**A.review_facts(packet,stamp),'sig':'mock fixture, never actual signature'}
        with patch.object(A.SRI,'role',return_value='SHA256:reviewer') as role:
            self.assertEqual(A.verify_review(m,packet),('SHA256:reviewer','fixture'));role.assert_called_once()
            packet['signature']['sha256']='0'*64
            with self.assertRaisesRegex(ValueError,'signature facts'):A.verify_review(m,packet)
            packet['signature']={**A.review_facts(packet,stamp),'sig':'mock fixture'}
        with patch.object(A.SRI,'role',return_value='SHA256:owner'):
            with self.assertRaisesRegex(ValueError,'aliases'):A.verify_review(m,packet)
    def test_exact_declared_routes_and_code_only(self):
        from world import approved_wind as AW
        for mode in A.MODES:
            d=A.declaration(mode,'result')
            c=Mock();c.project={'stages':[dict(id='x',run=['{py}',A.WORKER,mode],makes=[d],diagnostic=True)]}
            with self.assertRaisesRegex(ValueError,'trusted AIR model'):A.stage_declared(c,d,mode)
            c.project['stages'][0]['diagnostic']=False;self.assertEqual(A.stage_declared(c,d,mode),c.project['stages'][0])
            self.assertFalse(A.stage_metadata(None,None,None,[],[],None,{},mode=mode,code_only=True)['production_release'])
        self.assertEqual(AW.declaration('approved-wind-field','field')['kind'],'wind-field')
        self.assertIn('tracks',AW.role_set('wind-field'))
        self.assertFalse(AW.stage_metadata(None,None,None,[],[],None,{},mode='approved-wind-field',code_only=True)['production_release'])
    def test_actual_track_requires_exact_calibrated_scope(self):
        f=self.fixture(0);M,S,ro=f[:3];qual=self.check(f);expected=f[-4]['scope']
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);rec={}
            def reg(i,k,d):
                p=root/(i+'.json');p.write_bytes(W.canon(d)+b'\n')
                a={**pin(i,k,W.sha(p.read_bytes())),'draft':False,'parents':[],'guard_parents':[]};rec[i]=(p,a);return PC.pin(a)
            roles={k:reg(k,kind,d) for k,kind,d in [('motion','motion',M),('stage','stage',{}),('spec','air-spec',S),('roster','air-roster',ro)]}
            d=dict(roles=roles,scope=expected,calibration=qual)
            reg('cal','air-model-calibration',d);reg('track','air-tracks',AIR.simulate(M,S))
            a=rec['track'][1];a['parents']=[dict(id=i) for i in [*roles,'cal']]
            c=Mock(root=root,project={});m=Mock()
            # Only the independently verified calibration gate state is
            # substituted. Exact actual track and numerical invariants run.
            with patch.object(PC,'approved'),patch.object(PC,'exact',return_value=rec),patch.object(A,'replay',return_value=d):
                self.assertEqual(A.qualified_track(c,m,rec,a,rec['track'][0]),d)
                d['roles']['spec']=pin('foreign','air-spec')
                with self.assertRaisesRegex(ValueError,'another native'):A.qualified_track(c,m,rec,a,rec['track'][0])
                d['roles']['spec']=PC.pin(rec['spec'][1]);rec['track'][0].write_bytes(rec['track'][0].read_bytes()+b' ')
                with self.assertRaisesRegex(ValueError,'track differs'):A.qualified_track(c,m,rec,a,rec['track'][0])
    def test_no_inferred_geometry(self):
        f=self.fixture(0);M,S,R,D,mp,fieldpin=f[:6]
        M['objects'].pop()
        with self.assertRaisesRegex(PC.Hold,'no exact registered'):A.numeric_scope(M,S,R,D,mp,fieldpin,S['field'])
        f=self.fixture(1);M,S,R,D,mp,fieldpin=f[:6];D['air']['coverage'][0]['id']='wrong-actor'
        with self.assertRaisesRegex(ValueError,'tether owner'):A.numeric_scope(M,S,R,D,mp,fieldpin,S['field'])
if __name__=='__main__':unittest.main()
