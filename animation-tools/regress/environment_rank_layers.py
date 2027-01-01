"""Two original finite world layouts, source split and numerical illumination tests.
No image files/codec/renderer/provider or genuine source approval.
"""
import sys,unittest,copy,tempfile
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from render import environment_rank_layers as R,native_occlusion as O,environment_visual as EV
from regress.environment_frame_plan import work
from regress.native_occlusion import actor
from regress.native_raster_plan import pin
from finish import production_cels as PC,background_observation as V
from manifest import Manifest
from gateset import Ctx
from unittest.mock import patch

def fixture(other=False,depth=2.5):
    L,f,p,light,mp,env=work(other)
    g,expect=EV.expected(L,f['shot'],f['i'],env)
    layers=O.env_layers(g,expect)
    mask=(g['bg']==g['ids'].index('postface'))&~g['tie']
    layers['person.torso']=actor(mask.shape,mask,depth,depth+.05)
    baseline=O.compose(layers)
    props=sorted(k for k in expect if k!=EV.BACKGROUND)
    return L,f,p,light,mp,env,g,expect,layers,baseline,props
class Test(unittest.TestCase):
    def test_exact_split_two_layouts(self):
        for other in (False,True):
            for depth in (1.,3.):
                L,f,p,light,mp,env,g,e,layers,baseline,props=fixture(other,depth)
                result,passes,owners=R.rank_recipe(g,e,layers,baseline,['postface'],props)
                self.assertEqual(result['depth_rank_candidate']['rgba_sha256'],V.digest(baseline['rgba']))
                self.assertEqual([x['surface'] for x in result['set_layers']],['postface'])
                self.assertGreater(result['hidden_clean_underpaint_unknown_pixels'],0)
                self.assertFalse(result['production_eligible'])
                self.assertEqual(set(x['surface'] for x in result['prop_layers']),set(props))
    def test_no_duplicate_static_source(self):
        *_,g,e,layers,baseline,props=fixture()
        split,rows,hidden=R.split_environment(g,e,layers,['postface'])
        self.assertFalse(np.any(split[O.BACKGROUND]['support']&hidden))
        self.assertTrue(np.array_equal(split['postface']['support'],hidden))
        restored=split[O.BACKGROUND]['rgba'].copy();restored[hidden]=split['postface']['rgba'][hidden]
        np.testing.assert_array_equal(restored,layers[O.BACKGROUND]['rgba'])
        self.assertFalse(rows[0]['hidden_underpaint_known'])
    def test_prop_cannot_be_static_set(self):
        *_,g,e,layers,baseline,props=fixture()
        with self.assertRaises(PC.Invalid):R.split_environment(g,e,layers,['cartface'])
    def test_foreign_noc_source(self):
        *_,g,e,layers,baseline,props=fixture();layers[O.BACKGROUND]['rgba'][0,0,0]^=1
        with self.assertRaisesRegex(PC.Invalid,'NOC environment input differs'):R.split_environment(g,e,layers,['postface'])
    def test_exact_efp_shadow_replay(self):
        L,f,p,light,mp,env,*_=fixture()
        sh,mat=R.shadow_receipt_state(L,f,env,light,['person'],p)
        self.assertEqual(V.digest(mat),p['shadow']['matte_sha256'])
        p['shadow']['matte_sha256']='x'
        with self.assertRaisesRegex(PC.Invalid,'directional shadow differs'):R.shadow_receipt_state(L,f,env,light,['person'],p)
    def test_unshadowed_responsibility_required(self):
        L,f,p,light,mp,env,g,e,layers,baseline,props=fixture()
        split,rows,h=R.split_environment(g,e,layers,['postface'])
        # Original numerical illustrative matte on observed wall receiver,
        # not a real measured light/shadow. No source responsibility -> no edit.
        m=(g['bg']==g['ids'].index('wallface'))&env['background_known']
        matte=np.zeros((*m.shape,4),np.uint8);matte[m,3]=80
        r,ap,held=R.apply_static_shadow(split,g,mp,matte,{})
        self.assertFalse(ap.any());self.assertTrue(np.array_equal(held,m))
        np.testing.assert_array_equal(r[O.BACKGROUND]['rgba'],split[O.BACKGROUND]['rgba'])
        # Pure authored hypothetical responsibility control, not signed actual
        # gate approval. Only matching source plate and receiver modified.
        r,ap,held=R.apply_static_shadow(split,g,mp,matte,{'wallface':{'base'}})
        self.assertTrue(ap.any());self.assertFalse(held.any())
        self.assertTrue(np.all(r[O.BACKGROUND]['rgba'][ap,:3]<split[O.BACKGROUND]['rgba'][ap,:3]))
        np.testing.assert_array_equal(r[O.BACKGROUND]['rgba'][~ap],split[O.BACKGROUND]['rgba'][~ap])
    def test_shadow_receiver_exact_source(self):
        p=pin('package',R.ER.KIND);l=pin('layout','background-layout');lt=pin('light',R.EFP.LIGHT);a=pin('base','plate')
        rows=[dict(asset=a,surface_ids=['wallface'],rgba_sha256='3'*64,location='square',state={'id':'day'})]
        d=dict(format=R.RECEIVER+'-1',package=p,light=lt,layout=l,location='square',state='day',receivers=[dict(surface='wallface',asset=a,rgba_sha256='3'*64,responsibility='BASE_EXCLUDES_DECLARED_STATIC_CAST_SHADOW')],authority='AUTHOR_DECLARED_UNSHADOWED_RECEIVER_FOR_STATIC_SHADOW_ONLY',owner=None,reviewer=None)
        self.assertEqual(R.receiver_shape(d,p,l,lt,rows),{'wallface':{'base'}})
        d['receivers'][0]['rgba_sha256']='4'*64
        with self.assertRaisesRegex(PC.Invalid,'not exact observed'):R.receiver_shape(d,p,l,lt,rows)
    def test_receiver_signature_exactness(self):
        from regress import keys
        import signer as SG,uuid
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);trust,people=keys.make(root/'test-keys',{'owner':'owner','reviewer':'reviewer'});out=root/'project';out.mkdir();m=Manifest(out/'manifest.json',project='original',trust=trust)
            # Typed metadata placeholders, no actual raster or source approval.
            for id,kind in [('pkg',R.ER.KIND),('layout','background-layout'),('light',R.EFP.LIGHT),('art','plate')]:
                (out/(id+'.json')).write_text('{}');m.register(id,kind,id+'.json')
            p=lambda id:R.pin(m.d['artifacts'][id])
            source=[dict(asset=p('art'),surface_ids=['wallface'],rgba_sha256='3'*64,location='square',state={'id':'day'})]
            d=dict(format=R.RECEIVER+'-1',package=p('pkg'),light=p('light'),layout=p('layout'),location='square',state='day',receivers=[dict(surface='wallface',asset=p('art'),rgba_sha256='3'*64,responsibility='BASE_EXCLUDES_DECLARED_STATIC_CAST_SHADOW')],authority='AUTHOR_DECLARED_UNSHADOWED_RECEIVER_FOR_STATIC_SHADOW_ONLY',owner=None,reviewer=None)
            for role in ('owner','reviewer'):
                k=people[role];facts=R.receiver_facts(m.project,d,m.d['artifacts']['pkg'],role)
                facts.update(signer=k.principal,key_id=k.id,event='TEST-shadow-'+uuid.uuid4().hex,time='2000-01-01T00:00:00Z')
                d[role]=dict(facts,sig=k.sign(SG.canon(facts)))
            f=out/'receiver.json';f.write_bytes(R.B.canon(d));m.register('receiver',R.RECEIVER,'receiver.json',['pkg','light','layout','art'])
            rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
            self.assertEqual(R.checked_receiver(None,m,rec,'receiver',p('pkg'),p('light'),p('layout'),source),{'wallface':{'art'}})
            d['reviewer']['evidence']='4'*64;f.write_bytes(R.B.canon(d));m.register('receiver',R.RECEIVER,'receiver.json',['pkg','light','layout','art'])
            rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()}
            with self.assertRaisesRegex(PC.Invalid,'wrong source scope'):R.checked_receiver(None,m,rec,'receiver',p('pkg'),p('light'),p('layout'),source)
    def test_registered_missing_roles(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);m=Manifest(root/'manifest.json',project='original');p=root/'rank.json';p.write_text('{}');m.register('rank',R.KIND,'rank.json',draft=True,shot='s',frames=[0,0])
            c=Ctx(ROOT,{'name':'original'},p,m=m,id='rank');r=R.gate(c)
            self.assertEqual(r[0]['verdict'],'FAIL')
    def route_stage(self):
        from studio import run as RUN
        return dict(id='env-rank',department='compositing',diagnostic=True,inputs=['req','efp','noc','drc'],guard_inputs=[],run=['{py}',RUN.ENV_RANK_WORKER,RUN.ENV_RANK_MODE],
            makes=[dict(id='env-rank',kind=R.KIND,path=R.path_for('env-rank'),shot='s',frames=[10,10])])
    def test_route_is_exact_diagnostic_metadata(self):
        from studio import run as RUN,studio_app as APP,lineage as LIN
        s=self.route_stage();self.assertEqual(RUN.coordinator_mode(s),R.KIND);self.assertFalse(RUN.media_stage(s));self.assertTrue(APP.verify_data_graph({'stages':[s]}))
        self.assertEqual(RUN.coordinator_execution(R.KIND),'in-process-environment-metadata')
        o=s['makes'][0];files={o['path']:{'sha256':'1'*64}};w=dict(format=R.RULES,mode=R.KIND,must_register_draft=True,production_eligible=False,authority='PRIVATE_ENVIRONMENT_RANK_METADATA_ONLY',
            scope={'shot':'s','frames':[10,10]},selected=[dict(id=i,kind=k) for i,k in zip(s['inputs'],['renderrequest','environment-frame-plan','native-occlusion-observation','depth-ranked-layer-ledger'])],
            output={k:o[k] for k in ('id','kind','path')}|{'sha256':'1'*64})
        self.assertTrue(LIN.environment_matches(s,w,files));self.assertFalse(LIN.environment_matches(s,dict(w,must_register_draft=False),files))
        bad=copy.deepcopy(s);bad['diagnostic']=False
        with self.assertRaises(ValueError):RUN.coordinator_mode(bad)
        bad=copy.deepcopy(s);bad['makes'][0]['frames']=[10,11]
        with self.assertRaises(ValueError):RUN.coordinator_mode(bad)
    def test_exact_runner_dispatch(self):
        from studio import run as RUN
        s=self.route_stage()
        with patch.object(R,'stage',return_value={'must_register_draft':True}) as worker:
            x=RUN.coordinator_call(R.KIND,None,{},s['inputs'],[],None,declared=s['makes'][0],approved_media=False)
            self.assertTrue(x['must_register_draft']);worker.assert_called_once();self.assertFalse(worker.call_args.kwargs['code_only'])
    def test_department_exact_source_roles(self):
        from studio import department_graph as D
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=dict(name='original environment rank',fps=24,stages=[dict(id=i,department='planning',diagnostic=True,run=['{py}','motion/worker.py'],makes=[dict(id=i,kind=k,path=i+'.json')]) for i,k in [('req','renderrequest'),('efp','environment-frame-plan'),('noc','native-occlusion-observation'),('drc','depth-ranked-layer-ledger')]])
            req=dict(id='rank-work',mode=R.KIND,needs=['req','efp','noc','drc'],inputs=['req','efp','noc','drc'],params={'output_id':'rank-work','shot':'s','i':10})
            a=D.extend(p,[req],root)['project'];self.assertTrue(a['stages'][-1]['diagnostic'])
            # Two native ticks must be distinct stable paths.
            second=dict(req,id='rank-work2',params={'output_id':'rank-work2','shot':'s','i':20})
            b=D.extend(a,[second],root)['project'];self.assertNotEqual(a['stages'][-1]['makes'][0]['path'],b['stages'][-1]['makes'][0]['path'])
            with self.assertRaises(ValueError):D.extend(p,[dict(req,inputs=['req','noc','efp','drc'])],root)
    def test_registered_policy_distinct_holds(self):
        from studio import policy as P,gateset as G,registry as REG
        self.assertEqual(G.ROUTES[R.KIND]['environment-rank-layers'][0],R.gate)
        self.assertEqual(G.ROUTES[R.RECEIVER]['shadow-receiver-design'][0],R.receiver_gate)
        self.assertEqual(P.POLICY['gates'][R.KIND]['rank-consumer'],'not-built')
        self.assertEqual(P.POLICY['gates'][R.RECEIVER]['physical-light'],'not-built')
        self.assertNotIn(R.RECEIVER,P.POLICY['given'])
        for row in R.REGISTRY:self.assertFalse(REG.checker_problem(row))
    def test_metadata_no_media(self):
        with patch.object(R.W,'atomic_stage',side_effect=AssertionError('no bytes')):
            with self.assertRaises(PC.Invalid):R.stage(None,None,None,[],[],None,{},code_only=True)
if __name__=='__main__':unittest.main()
