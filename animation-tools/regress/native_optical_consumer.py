"""Scalar arithmetic and sparse numeric work metadata only. No image arrays."""
import sys,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import native_optical_consumer as C
from finish import production_cels as PC
from studio import media_authority as MA
from regress.native_raster_plan import pin

def support(r,n=12):return dict(runs=r,pixels=sum(x[1] for x in r),mask_sha256=C.mask_sha(C.canon_runs(r,n),n))
def fixture():
    def row(id,front,hidden):
        proxy=sorted(front+hidden)
        return dict(id=id,status='FINITE_PROXY_RAY_RECIPE_ONLY',style_sha256='a'*64,geometry_sha256='b'*64,near_sha256='c'*64,far_sha256='d'*64,optical_rgba_u8=[100,50,0,128],support=dict(proxy_hit=support(proxy),withheld=support([]),hidden=support(hidden),front_candidate=support(front)))
    def rank(id,j,r):return dict(id=id,rank_from_far=j,support_runs=r,support_sha256=support(r)['mask_sha256'])
    return dict(format=C.R.RULES,authority='FINITE_OPTICAL_RAY_RECIPE_METADATA_ONLY',production_eligible=False,raster_authorized=False,size=[4,3],actor_coverage_unknown=False,hidden_clean_underpaint_unknown_pixels=0,hidden_clean_underpaint_unknown_sha256=C.mask_sha([],12),effect_overlap_unknown_pixels=0,effect_overlap_unknown_sha256=C.mask_sha([],12),
        rows=[row('far',[[1,2]],[[7,1]]),row('near',[[1,2],[5,1]],[])],rank_recipe=[rank('far',0,[[1,2]]),rank('near',1,[[1,2]]),rank('near',0,[[5,1]])])
class Test(unittest.TestCase):
    def test_scalar_color(self):
        self.assertEqual(C.scalar_over((0,100,200),[100,50,0,128]),(50,75,100))
        self.assertEqual(C.scalar_over((0,100,200),[7,8,9,255]),(7,8,9))
        a=C.scalar_over(C.scalar_over((10,20,30),[100,0,0,128]),[0,100,0,128])
        b=C.scalar_over(C.scalar_over((10,20,30),[0,100,0,128]),[100,0,0,128]);self.assertNotEqual(a,b)
        with self.assertRaises(PC.Invalid):C.scalar_over((0,0,0),[0,0,0,0])
    def test_exact_sparse_order(self):
        r=C.schedule(fixture())
        self.assertEqual(r['boundary_order'],[dict(start=1,far_to_near=['far','near']),dict(start=3,far_to_near=[]),dict(start=5,far_to_near=['near']),dict(start=6,far_to_near=[])])
        self.assertEqual([x['rank'] for x in r['runs']],[0,0,1])
    def test_unknown_unwaivable(self):
        for key,val in [('actor_coverage_unknown',True),('hidden_clean_underpaint_unknown_pixels',1),('effect_overlap_unknown_pixels',1)]:
            r=fixture();r[key]=val
            with self.assertRaises(PC.Hold):C.schedule(r)
        r=fixture();r['rows'].append(dict(id='unknown',status='HOLD_MISSING_EXPLICIT_STYLE',support=None))
        with self.assertRaises(PC.Hold):C.schedule(r)
    def test_rank_and_support_faults(self):
        for x in ('missing','same','hash','native','duplicate'):
            r=fixture()
            if x=='missing':r['rank_recipe'].pop()
            elif x=='same':r['rank_recipe'][1]['rank_from_far']=0
            elif x=='hash':r['rows'][0]['support']['front_candidate']['mask_sha256']='0'*64
            elif x=='native':r['rank_recipe'][0]['support_runs']=[[3,2]];r['rank_recipe'][0]['support_sha256']=support([[3,2]])['mask_sha256']
            else:r['rows'].append(copy.deepcopy(r['rows'][0]))
            with self.subTest(x=x),self.assertRaises(PC.Invalid):C.schedule(r)
    def test_proof_scope(self):
        r=fixture();r.update(geometry=pin('geometry','native-effect-geometry'),receiver=pin('receiver','native-occlusion-observation'),environment_rank=pin('env','environment-rank-layer-plan'),source={},receiver_commitment_sha256='e'*64)
        rp=pin('recipe',C.R.KIND);st=pin('style','native-effect-style');base='f'*64
        s=dict(format=C.STYLE_PROOF+'-1',recipe=rp,geometry=r['geometry'],style=st,source_recipe_sha256=C.B.digest(r),blend_mode='STRAIGHT_SRGB8_CEL_OVER_ONLY',authority='INDEPENDENT_OPTICAL_SOURCE_STYLE_APPROVAL')
        v=dict(format=C.RECEIVER_PROOF+'-1',recipe=rp,receiver=r['receiver'],environment_rank=r['environment_rank'],source_sha256=C.B.digest(r['source']),receiver_commitment_sha256=r['receiver_commitment_sha256'],hidden_clean_underpaint_unknown_sha256=r['hidden_clean_underpaint_unknown_sha256'],actor_coverage_unknown=False,base_rgba_sha256=base,authority='INDEPENDENT_RECEIVER_AND_ACTOR_DEPTH_APPROVAL')
        C.proof_scope(s,v,rp,r,st,base)
        with self.assertRaises(PC.Invalid):C.proof_scope(dict(s,blend_mode='ADDITIVE'),v,rp,r,st,base)
        with self.assertRaises(PC.Invalid):C.proof_scope(s,dict(v,base_rgba_sha256='0'*64),rp,r,st,base)
    def test_actual_proof_enrollment_missing(self):
        rec={'style':(None,dict(kind=C.STYLE_PROOF,draft=True)),'receiver':(None,dict(kind=C.RECEIVER_PROOF,draft=True))}
        with patch.object(PC,'approved') as a:
            with self.assertRaises(PC.Hold):C.approved_input_proofs(None,None,rec,'style','receiver')
            a.assert_not_called()
        rec['style'][1]['draft']=False
        with self.assertRaises(PC.Invalid):C.approved_input_proofs(None,None,rec,'style','receiver')
    def test_no_scope_no_access(self):
        o=dict(id='raster',kind=C.KIND,path='native-optical-rasters/raster-24-0.png',shot='s',frames=[0,0],fps=24)
        self.assertEqual(C.declaration(o),o)
        with self.assertRaises(PC.Invalid):C.declaration(dict(o,fps=48))
        with patch.object(C.CW,'selected_tree') as a,patch.object(C.N,'inputs') as b:
            with self.assertRaises(PC.Invalid):C.stage(None,None,None,[],[],None,o)
            with self.assertRaises(MA.Refused):C.stage(None,None,None,[],[],None,o,approved_media=True)
            a.assert_not_called();b.assert_not_called()
    def test_actual_route(self):
        from studio import run as R,department_graph as D,studio_app as APP,lineage as L,policy as P,gateset as G,registry as REG
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            ids=['request','recipe','style','receiver'];roles=['renderrequest',C.R.KIND,C.STYLE_PROOF,C.RECEIVER_PROOF]
            p=dict(name='original',fps=24,stages=[dict(id=i,department='planning',diagnostic=True,run=['{py}','motion/worker.py'],makes=[dict(id=i,kind=k,path=i+'.json')]) for i,k in zip(ids,roles)])
            r=dict(id='raster',mode=C.MODE,needs=ids,inputs=ids,params=dict(output_id='raster',shot='s',i=0,fps=24))
            q=D.extend(p,[r],Path(tmp))['project'];s=q['stages'][-1];o=s['makes'][0]
            self.assertEqual(R.coordinator_mode(s),C.MODE);self.assertTrue(R.media_stage(s))
            self.assertEqual(MA.roster(q,['raster'],R.coordinator_mode,R.MEDIA_MODES)[0]['mode'],C.MODE)
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
            with self.assertRaises(ValueError):R.coordinator_mode(dict(s,diagnostic=False))
            with self.assertRaises(ValueError):D.extend(p,[dict(r,inputs=ids[::-1])],Path(tmp))
            with self.assertRaises(MA.Refused):R.coordinator_call(C.MODE,None,q,ids,[],None,declared=o,approved_media=True)
            with self.assertRaises(ValueError):R.coordinator_call(C.MODE,None,q,ids,[],None,declared=o)
            w=dict(format=C.RULES,mode=C.MODE,must_register_draft=True,production_eligible=False,authority='PRIVATE_OPTICAL_RASTER_CANDIDATE_ONLY',scope=dict(rate='24',shot='s',frames=[0,0]),source_recipe_sha256='1'*64,schedule_sha256='2'*64,decoded_rgba_sha256='3'*64,selected=[dict(id=i,kind=k,version=1,fp='b'*64,sha256='c'*64) for i,k in zip(ids,roles)],guards=[],holds=['visual observer unavailable'],output={k:o[k] for k in ('id','kind','path')}|{'sha256':'a'*64})
            f={o['path']:{'sha256':'a'*64,'bytes':10}};self.assertTrue(L.depth_rank_matches(s,w,f,w['selected'],[]));self.assertFalse(L.depth_rank_matches(s,dict(w,selected=w['selected'][::-1]),f,w['selected'],[]));self.assertFalse(L.depth_rank_matches(s,dict(w,production_eligible=True),f,w['selected'],[]))
            self.assertEqual(G.ROUTES[C.KIND]['native-optical-raster'][0],C.gate);self.assertEqual(P.POLICY['gates'][C.KIND]['effect-visual'],'not-built')
            for z in C.REGISTRY:self.assertFalse(REG.checker_problem(z))
    def test_registered_no_scope(self):
        from manifest import Manifest
        from studio import gateset as G,policy as P
        import tempfile
        from world import background_gate as BG
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);f=p/'placeholder.json';f.write_text('{}');m=Manifest(p/'manifest.json',project='fixture')
            # Registration of metadata only deliberately exercises refusal
            # before actual candidate bytes; no PNG or image is made.
            m.register('raster',C.KIND,f.name,draft=True,shot='s',frames=[0,0]);c=G.Ctx(ROOT,dict(name='fixture',stages=[]),f,m=m,id='raster')
            with patch.object(BG,'closure') as closure,patch.object(C.RPV,'decode_image') as decode:
                self.assertEqual(G.run_gates(m,'raster',P.POLICY,c)['native-optical-raster'],'NEEDS REVIEW');closure.assert_not_called();decode.assert_not_called()
            with self.assertRaises(MA.Refused):C.verify_decoded(None,None,{},None,None,{})
if __name__=='__main__':unittest.main()
