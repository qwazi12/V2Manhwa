"""Original numeric native roster, scalar source pins, no image array/media."""
import sys,unittest,copy,tempfile,uuid
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import optical_successor as O
from finish import production_cels as PC
from regress.native_raster_worker import controls
from regress.native_raster_plan import pin
from studio import media_authority as MA
def one(key):
    rate,n=key['rate'],key['n'];suffix=rate+'-'+str(n)
    env=pin('env-'+suffix,'environment-rank-layer-plan');receiver=pin('noc-'+suffix,'native-occlusion-observation');geo=pin('geo-'+suffix,'native-effect-geometry')
    base=dict(**key,environment_plan=env,rgba_sha256='a'*64,display_unknown_pixels=0,hidden_clean_underpaint_unknown_pixels=0,passes=[dict(rank=0,raster=pin('old0-'+suffix,O.ERC.RASTER)),dict(rank=1,raster=pin('old1-'+suffix,O.ERC.RASTER))],holds=['actor shadow art separate'])
    recipe=dict(environment_rank=env,receiver=receiver,geometry=geo,actor_coverage_unknown=False,rows=[dict(id='cloth',status='FINITE_PROXY_RAY_RECIPE_ONLY')])
    style=dict(geometry=geo,source_recipe_sha256=O.B.digest(recipe));rp=dict(receiver=receiver,base_rgba_sha256='a'*64)
    candidate=pin('optical-'+suffix,O.C.KIND);review=pin('review-'+suffix,O.REVIEW)
    return base,candidate,review,recipe,style,rp
def fixture():
    q,F,_,_=controls(True);q['size']=[16,9]
    rows={k:O.source_frame(v,*one(v),'b'*64) for k,v in O.D.expected_frames(q,F).items()}
    return q,F,rows
class Test(unittest.TestCase):
    def test_all_native_rates_single_slot(self):
        q,F,r=fixture()
        with patch.object(O.BS,'MAX_IMAGES',2):
            p=O.mapping(q,F,r)
        self.assertFalse(p['execution_ready']);self.assertFalse(p['production_eligible'])
        for rate,chunks in p['rates'].items():
            self.assertEqual(sum(len(c['frames']) for c in chunks),q['rates'][rate]['frames_n'])
            for c in chunks:
                self.assertEqual(c['frames'][0]['local_t_ns'],0)
                for f,d in zip(c['frames'],c['draw_rows']):
                    self.assertEqual(len(d.split()),10)
                    self.assertNotIn(f['optical_candidate'],f['old_rank_provenance'])
                raw=O.scene_bytes(c,Path('/tmp').resolve()/'future-job');self.assertTrue(raw.startswith(f"hybrid2 {len(c['frames'])} {rate} ".encode()))
    def test_no_double_composite_or_omission(self):
        q,F,r=fixture();k=next(iter(r));bad=copy.deepcopy(r)
        bad[k]['passes'].append(dict(rank=1,raster=bad[k]['old_rank_provenance'][0],role='BASE_DUPLICATE'))
        with self.assertRaises(PC.Invalid):O.mapping(q,F,bad)
        bad=copy.deepcopy(r);bad.pop(k)
        with self.assertRaises(PC.Invalid):O.mapping(q,F,bad)
        bad=copy.deepcopy(r);k2=next(x for x in bad if x!=k);bad[k2]['optical_candidate']=bad[k]['optical_candidate'];bad[k2]['passes'][0]['raster']=bad[k]['optical_candidate']
        with self.assertRaises(PC.Invalid):O.mapping(q,F,bad)
    def test_stale_base_or_actor(self):
        q,F,_=fixture();k=next(iter(O.D.expected_frames(q,F).values()));args=list(one(k));args[-1]['base_rgba_sha256']='c'*64
        with self.assertRaises(PC.Invalid):O.source_frame(k,*args,'b'*64)
        args=list(one(k));args[3]['actor_coverage_unknown']=True
        with self.assertRaises(PC.Hold):O.source_frame(k,*args,'b'*64)
        args=list(one(k));args[0]['hidden_clean_underpaint_unknown_pixels']=3
        with self.assertRaises(PC.Invalid):O.source_frame(k,*args,'b'*64)
    def test_foreign_review_scope_and_missing_units(self):
        k=dict(rate='24',n=0,i=0,shot='s');base,can,rev,r,style,rp=one(k);rr=pin('recipe',O.C.R.KIND);s=pin('style',O.C.STYLE_PROOF);v=pin('receiver',O.C.RECEIVER_PROOF)
        clock=dict(shot='s',frame=0,i=0,fps=24);u=O.units(r)
        d=dict(format=O.REVIEW+'-1',candidate=can,recipe=rr,style_proof=s,receiver_proof=v,clock=clock,decoded_rgba_sha256='b'*64,units=u,observations=[dict(id=x,verdict='OBSERVED_MATCH',evidence='fixture shape') for x in u],capability='unavailable',observer=None,owner=None,reviewer=None,authority='INDEPENDENT_ACTUAL_OPTICAL_PIXEL_AND_SEMANTIC_REVIEW_ONLY')
        O.review_shape(d,can,rr,s,v,r,clock,'b'*64)
        with self.assertRaises(PC.Invalid):O.review_shape(dict(d,units=u[:-1]),can,rr,s,v,r,clock,'b'*64)
        with self.assertRaises(PC.Invalid):O.review_shape(d,can,rr,s,v,r,dict(clock,i=1),'b'*64)
        with self.assertRaises(PC.Hold):O.verify_review(None,d,can,rr,s,v,r,clock,'b'*64)
    def test_signed_review_not_enrolled(self):
        from regress import keys
        from manifest import Manifest
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);trust,people=keys.make(p/'keys',{'owner':'owner','reviewer':'reviewer'});out=p/'out';out.mkdir();m=Manifest(out/'manifest.json',project='fixture',trust=trust);(out/'candidate.json').write_text('{}');m.register('candidate',O.C.KIND,'candidate.json',draft=True)
            a=m.d['artifacts']['candidate'];k=dict(rate='24',n=0,i=0,shot='s');_,_,_,r,_,_=one(k);rr=pin('recipe',O.C.R.KIND);s=pin('style',O.C.STYLE_PROOF);v=pin('receiver',O.C.RECEIVER_PROOF);clock=dict(shot='s',frame=0,i=0,fps=24);u=O.units(r)
            d=dict(format=O.REVIEW+'-1',candidate=PC.pin(a),recipe=rr,style_proof=s,receiver_proof=v,clock=clock,decoded_rgba_sha256='b'*64,units=u,observations=[dict(id=x,verdict='OBSERVED_MATCH',evidence='fixture shape') for x in u],capability='unavailable',observer=None,owner=None,reviewer=None,authority='INDEPENDENT_ACTUAL_OPTICAL_PIXEL_AND_SEMANTIC_REVIEW_ONLY')
            for role in ('owner','reviewer'):
                key=people[role];f=O.review_facts(m.project,d,a,role);f.update(signer=key.principal,key_id=key.id,event='fixture-'+uuid.uuid4().hex,time='2000-01-01T00:00:00Z');d[role]=dict(f,sig=key.sign(O.SG.canon(f)))
            with self.assertRaisesRegex(PC.Hold,'not enrolled'):O.verify_review(m,d,a,rr,s,v,r,clock,'b'*64)
            d['observations'][0]['evidence']='changed'
            with self.assertRaises(PC.Invalid):O.verify_review(m,d,a,rr,s,v,r,clock,'b'*64)
    def test_no_media_scope(self):
        with patch.object(O.CW,'selected_tree') as c:
            with self.assertRaises(MA.Refused):O.prepare(None,None,None,[],[],{})
            c.assert_not_called()
        with self.assertRaises(PC.Invalid):O.stage(None,None,None,[],[],None,{})
    def test_route_exact_metadata(self):
        from studio import run as RUN,department_graph as D,studio_app as APP,lineage as L,registry as REG,policy as P,gateset as G
        for mode in (O.REVIEW,O.MODE):
            params=dict(output_id='result',shot='s',i=0,fps=24) if mode==O.REVIEW else dict(output_id='result')
            worker,dept,os=D.declaration(mode,'result',params);o=os[0]
            roles=[O.C.KIND,O.C.R.KIND,O.C.STYLE_PROOF,O.C.RECEIVER_PROOF,O.INTENT] if mode==O.REVIEW else ['renderrequest',O.ERC.LEDGER,O.IB.EXE_KIND,O.C.KIND,O.REVIEW]
            ids=['source'+str(i) for i in range(len(roles))]
            st=dict(id='result',run=['{py}',worker,mode],diagnostic=True,inputs=ids,makes=os)
            self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st))
            self.assertEqual(MA.roster({'stages':[st]},['result'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],mode)
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[st]})
            with self.assertRaises(ValueError):RUN.coordinator_mode(dict(st,diagnostic=False))
            with self.assertRaises(MA.Refused):RUN.coordinator_call(mode,None,{'stages':[st]},ids,[],None,declared=o,approved_media=True)
            w=dict(format=O.RULES,mode=mode,must_register_draft=True,production_eligible=False,authority='PRIVATE_OPTICAL_PIXEL_REVIEW_METADATA_ONLY' if mode==O.REVIEW else 'PRIVATE_OPTICAL_SUCCESSOR_PROVIDER_METADATA_ONLY',selected=[dict(id=i,kind=k) for i,k in zip(ids,roles)],output={k:o[k] for k in ('id','kind','path')}|{'sha256':'a'*64})
            if mode==O.REVIEW:w.update(status='HELD',scope=dict(rate='24',shot='s',frames=[0,0]))
            f={o['path']:{'sha256':'a'*64}};self.assertTrue(L.environment_matches(st,w,f));self.assertFalse(L.environment_matches(st,dict(w,selected=w['selected'][::-1]),f))
        self.assertEqual(P.POLICY['gates'][O.KIND]['render-execution'],'not-built')
        self.assertEqual(G.ROUTES[O.REVIEW]['independent-optical-pixel-review'][0],O.review_gate)
        for r in O.REGISTRY:self.assertFalse(REG.checker_problem(r))
    def test_registered_no_scope(self):
        from manifest import Manifest
        from studio import gateset as G,policy as P
        from world import background_gate as BG
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);m=Manifest(p/'manifest.json',project='fixture')
            for kind,gate in [(O.REVIEW,'independent-optical-pixel-review'),(O.KIND,'optical-successor-provider')]:
                f=p/(kind+'.json');f.write_text('{}');m.register(kind,kind,f.name,draft=True)
                c=G.Ctx(ROOT,dict(name='fixture',stages=[]),f,m=m,id=kind)
                with patch.object(BG,'closure') as closure:
                    self.assertEqual(G.run_gates(m,kind,P.POLICY,c)[gate],'NEEDS REVIEW');closure.assert_not_called()
    def test_review_intent_structure_and_unknown(self):
        k=dict(rate='24',n=0,i=0,shot='s');base,can,rev,r,style,rp=one(k);rr=pin('recipe',O.C.R.KIND);s=pin('style',O.C.STYLE_PROOF);v=pin('receiver',O.C.RECEIVER_PROOF)
        clock=dict(shot='s',frame=0,i=0,fps=24);u=O.units(r)
        d=dict(format=O.REVIEW+'-1',candidate=can,recipe=rr,style_proof=s,receiver_proof=v,clock=clock,decoded_rgba_sha256='b'*64,units=u,observations=[dict(id=x,verdict='UNKNOWN',evidence='fixture unknown') for x in u],capability='unavailable',observer=None,owner=None,reviewer=None,authority='INDEPENDENT_ACTUAL_OPTICAL_PIXEL_AND_SEMANTIC_REVIEW_ONLY')
        with self.assertRaises(PC.Hold):O.intent_shape(d)
        d['owner']={k:None for k in O.SG.FORM}|{'sig':None};d['reviewer']=copy.deepcopy(d['owner'])
        self.assertEqual(O.intent_shape(d),d) # only structure; never actual evidence
        O.review_shape(d,can,rr,s,v,r,clock,'b'*64,allow_unknown=True)
        with self.assertRaises(PC.Hold):O.review_shape(d,can,rr,s,v,r,clock,'b'*64)
if __name__=='__main__':unittest.main()
