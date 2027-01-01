"""Pure source observation obligation and signature/route tests. No images."""
import sys,copy,tempfile,unittest,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import native_optical_proof as N
from finish import production_cels as PC
from regress.native_raster_plan import pin
from studio import media_authority as MA
def fixture():
    pic=pin('panel','panel');plate=pin('wall','plate');actor=pin('actor','bloodshot-raster')
    gd=dict(style=pin('style','native-effect-style'))
    st=dict(styles=[dict(target='hair',visual_source=pic,material_source='source-hair',shape='tether-capsule',rgba_u8=[10,20,30,100],dimensions_m={'radius':.02})])
    recipe=dict(geometry_sha256=N.B.digest(gd),geometry=pin('geometry','native-effect-geometry'),rows=[],source={'scope':{'shot':'s','i':0}},request=pin('request','renderrequest'),receiver_commitment_sha256='a'*64,hidden_clean_underpaint_unknown_pixels=12,hidden_clean_underpaint_unknown_sha256='b'*64,effect_overlap_unknown_pixels=0,actor_coverage_unknown=True)
    ed=dict(environment=dict(depth_rank_candidate=dict(rgba_sha256='c'*64),layers={'actor.part':{'near':'d'*64}}))
    package=dict(observations=[dict(asset=plate,surface_ids=['wallface'],rate='24',shot='s',i=0,runs=[[1,None]],rgba_sha256='e'*64,material_refs={'wallface':'brick'},source_refs=[pic],scope={})])
    actors={'actor.part':dict(raster=actor,coverage=pin('cover','native-actor-coverage-observation'),depth=pin('depth','native-actor-depth-observation'),recipe='f'*64)}
    return recipe,gd,st,ed,package,actors,[pic,plate,actor]
class Test(unittest.TestCase):
    def test_style_units(self):
        r,g,s,e,p,a,refs=fixture();u,h=N.obligations(N.STYLE,r,g,s,e,p,a,refs)
        self.assertEqual([x['unit'] for x in u],['style:hair']);self.assertEqual(u[0]['expected']['material_source'],'source-hair');self.assertFalse(h)
        d=dict(observations=[dict(unit=u[0]['unit'],picture=u[0]['picture'],expected_sha256=u[0]['expected_sha256'],measured=u[0]['expected'],capability=u[0]['capability'],observer=None,status='OBSERVED_MATCH')])
        h=N.assess(d,u,{},pin('recipe',N.R.KIND),refs);self.assertTrue(any('not enrolled' in x for x in h))
    def test_receiver_obligations(self):
        r,g,s,e,p,a,refs=fixture();u,h=N.obligations(N.RECEIVER,r,g,s,e,p,a,refs)
        self.assertEqual({x['unit'] for x in u},{'receiver-source:wall','actor-occlusion:actor.part','receiver-target-complete'})
        self.assertTrue(any('hidden receiver reconstruction' in x for x in h));self.assertTrue(any('metric optical depth' in x for x in h))
        r['actor_coverage_unknown']=False;r['hidden_clean_underpaint_unknown_pixels']=0
        r2=pin('rank','depth-ranked-raster')
        u,h=N.obligations(N.RECEIVER,r,g,s,e,p,{},refs+[r2],r2)
        self.assertEqual(next(x for x in u if x['unit']=='native-actor-absence')['picture'],r2)
        self.assertEqual(next(x for x in u if x['unit']=='receiver-target-complete')['picture'],r2)
        self.assertTrue(N.assess({'observations':[]},u,{},pin('recipe',N.R.KIND),refs+[r2]))
    def test_wrong_source_or_measurement(self):
        r,g,s,e,p,a,refs=fixture();u,h=N.obligations(N.STYLE,r,g,s,e,p,a,refs)
        z=dict(unit=u[0]['unit'],picture=u[0]['picture'],expected_sha256=u[0]['expected_sha256'],measured=u[0]['expected'],capability=u[0]['capability'],observer=None,status='OBSERVED_MATCH')
        for change in (dict(picture=pin('foreign','panel')),dict(measured={'wrong':'material'}),dict(status='MISMATCH'),dict(unit='other')):
            with self.assertRaises(PC.Invalid):N.assess({'observations':[dict(z,**change)]},u,{},pin('recipe',N.R.KIND),refs)
    def test_signature_content(self):
        from regress import keys
        from manifest import Manifest
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);trust,people=keys.make(p/'keys',{'owner':'owner','reviewer':'reviewer'});out=p/'out';out.mkdir();m=Manifest(out/'manifest.json',project='original',trust=trust);(out/'recipe.json').write_text('{}');m.register('recipe',N.R.KIND,'recipe.json',draft=True)
            a=m.d['artifacts']['recipe'];d=dict(format=N.INTENT+'-1',mode=N.STYLE,recipe=PC.pin(a),observations=[],owner=None,reviewer=None,authority='EXTERNAL_OPTICAL_SOURCE_OBSERVATION_CANDIDATE')
            for role in ('owner','reviewer'):
                k=people[role];f=N.facts(m.project,d,a,role);f.update(signer=k.principal,key_id=k.id,event='fixture-'+uuid.uuid4().hex,time='2000-01-01T00:00:00Z');d[role]=dict(f,sig=k.sign(N.SG.canon(f)))
            N.intent_shape(d);N.signatures(m,d,a);d['mode']=N.RECEIVER
            with self.assertRaises(PC.Invalid):N.signatures(m,d,a)
    def test_registered_scope_hold(self):
        from manifest import Manifest
        from studio import run as RUN,gateset as G,policy as P
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=Manifest(p/'manifest.json',project='fixture')
            for k,g in [(N.STYLE,'independent-optical-style'),(N.RECEIVER,'independent-optical-receiver')]:
                f=p/(k+'.json');f.write_text('{}');m.register(k,k,f.name,draft=True,shot='s',frames=[0,0]);c=G.Ctx(ROOT,dict(name='fixture',stages=[]),f,m=m,id=k)
                with patch.object(N.G,'closure') as closure:
                    self.assertEqual(G.run_gates(m,k,P.POLICY,c)[g],'NEEDS REVIEW');closure.assert_not_called()
    def test_route_exact_read_only(self):
        from studio import run as R,department_graph as D,studio_app as APP,lineage as L,registry as REG
        for mode in N.MODES:
            worker,dept,os=D.declaration(mode,'proof',dict(output_id='proof',shot='s',i=0,fps=24));o=os[0];ids=['recipe','intent','picture']
            s=dict(id='proof',run=['{py}',worker,mode],diagnostic=True,inputs=ids,makes=os)
            self.assertEqual(R.coordinator_mode(s),mode);self.assertTrue(R.media_stage(s))
            self.assertEqual(MA.roster({'stages':[s]},['proof'],R.coordinator_mode,R.MEDIA_MODES)[0]['mode'],mode)
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
            with self.assertRaises(MA.Refused):R.coordinator_call(mode,None,{'stages':[s]},ids,[],None,declared=o,approved_media=True)
            w=dict(format=N.RULES,mode=mode,must_register_draft=True,production_eligible=False,authority='PRIVATE_INDEPENDENT_OPTICAL_PROOF_METADATA_ONLY',status='HELD',scope=dict(rate='24',shot='s',frames=[0,0]),selected=[dict(id=i,kind=k) for i,k in zip(ids,[N.R.KIND,N.INTENT,'panel'])],output={k:o[k] for k in ('id','kind','path')}|{'sha256':'a'*64})
            f={o['path']:{'sha256':'a'*64}};self.assertTrue(L.environment_matches(s,w,f));self.assertFalse(L.environment_matches(s,dict(w,status='APPROVED'),f))
        for row in N.REGISTRY:self.assertFalse(REG.checker_problem(row))
if __name__=='__main__':unittest.main()
