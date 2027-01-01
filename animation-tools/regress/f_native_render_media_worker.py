"""Data-only independent final mask and plate controls. No media/codec."""
import sys,unittest,copy
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from render import native_render_media_worker as M,native_render_assets as NA
from finish import production_cels as PC
from studio import run as RUN,media_authority as MA
from assets import historical_character_archive as HA
H='1'*64;F='2'*64
def pin(i):return dict(id=i,version=1,fingerprint=F,sha256=H)
def scope():
    return dict(candidate=pin('candidate'),rate='24',n=2,i=20,shot='s',ledger_id='ledger',logical={'hand':dict(kind='part',actor='actor',side='L',part='hand',raster=pin('r-hand')),'background':dict(kind='background',actor=None,side=None,part=None,raster=pin('r-bg'),source=pin('source'),catalog=pin('catalog'))},candidate_image=dict(path='24/f2.png',sha256=H,width=32,height=32),layers=[pin('r-hand'),pin('r-bg')])
class Tests(unittest.TestCase):
    def test_scope_and_roles(self):
        s=scope()
        for mode,logical,n in ((NA.VISIBLE,'hand',2),(M.JOB,'hand',6),(NA.AMODAL,'hand',2),(NA.PLATE,'empty-plate',7)):
            d=M.declaration(mode,'out',s,logical);self.assertEqual(M.declaration_shape(mode,d),d)
            st=dict(run=['{py}',M.WORKER,mode],inputs=[str(i) for i in range(n)],makes=[d])
            self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st))
            with self.assertRaises(ValueError):RUN.coordinator_mode({**st,'inputs':[]})
            with self.assertRaises(ValueError):M.declaration_shape(mode,{**d,'path':'wrong.png'})
        a=M.declaration(NA.VISIBLE,'out',s,'hand')|dict(draft=False,parents=[dict(id='candidate'),dict(id='acq')])
        rec={'candidate':(None,{'kind':'bloodshot-render-candidate'}),'acq':(None,{'kind':'native-render-visible-acquisition'})}
        NA.check_scope(a,s,NA.VISIBLE,'hand',{'out'},records=rec)
        rec['acq'][1]['kind']='articulation-renderer-mask'
        with self.assertRaises(ValueError):NA.check_scope(a,s,NA.VISIBLE,'hand',{'out'},records=rec)
    def test_amodal_packet(self):
        job=dict(logical='hand',canvas=[32,32],visible_runs=[[2,4]],allowed_inputs={'flattened_candidate':{'sha256':H},'approved_geometry':{'sha256':F}})
        pin_=dict(id='job',kind=M.JOB,version=1,fp=F,sha256=H)
        p=dict(format=M.PACKET,job=pin_,logical='hand',runs=[[1,6]],method='manual-independent-expected-amodal',hidden_regions='fully-resolved-independent',receipt=dict(evaluator='external',key_id='key',event='event',time='x',sig='not-real',inputs=job['allowed_inputs'],isolation_sha256=H))
        self.assertEqual(M.packet_shape(job,pin_,p),[[1,6]])
        for f in (lambda p:p.update(hidden_regions='unknown'),lambda p:p.update(runs=[[10,2]]),lambda p:p['receipt'].update(inputs={'rendered_layer':H}),lambda p:p.update(logical='other')):
            q=copy.deepcopy(p);f(q)
            with self.assertRaises(ValueError):M.packet_shape(job,pin_,q)
        with self.assertRaises(M.Hold):M.copied_alpha([[1,6]],[[1,6]])
        M.copied_alpha([[1,6]],[[1,7]])
        M.copied_alpha([[1,6]],[[1,6]],{'expected_visibility':{'state':'visible','occluded_by':[]},'visible_runs':[[1,6]]})
        with self.assertRaises(M.Hold):M.copied_alpha([[1,6]],[[1,6]],{'expected_visibility':{'state':'partial','occluded_by':['other']},'visible_runs':[[1,6]]})
    def test_current_acquisition_and_alias_raster(self):
        from render import native_render_acquisition as AQ
        with patch.object(AQ,'read_current',return_value={'format':AQ.ACQ_RULE}):
            self.assertEqual(M.acquired(None,None,{},'acq')['format'],AQ.ACQ_RULE)
        with patch.object(AQ,'read_current',return_value={'format':'native-render-visible-acquisition-1'}):
            with self.assertRaises(ValueError):M.acquired(None,None,{},'acq')
        s=scope();s['nonactors']={'effect.1':dict(raster=pin('r-effects'))}
        self.assertEqual(M.amodal_raster_id(s,'effect.1'),'r-effects')
        self.assertEqual(M.amodal_raster_id(s,'hand'),'r-hand')
        with self.assertRaises(ValueError):M.amodal_raster_id(s,'foreign')
    def test_nonactor_scope_dust_no_renderer_alpha(self):
        x=dict(id='effect.1',kind='dust',source_material='dust',source_track='particle',source_plan=pin('plan'),source_stage=pin('stage'),raster=pin('rendered'),paint=pin('paint'))
        d=dict(style=dict(mode='finite-foreground-dust',particles=[dict(id='particle',material_source='dust')]),geometry=dict(primitives=[dict(id='particle',center=[1,2,3],radius=.1,rgba=[1,2,3,255]),dict(id='foreign')]))
        o=M.nonactor_shape(x,d,None)
        self.assertEqual(o['source_track'],'particle');self.assertNotIn('raster',o);self.assertNotIn('paint',o);self.assertEqual(o['geometry'],dict(primitive='sphere',center=[1,2,3],radius=.1))
        x['source_material']='foreign'
        with self.assertRaises(ValueError):M.nonactor_shape(x,d,None)
    def test_nonactor_set_prop_exact_independent_source(self):
        x=dict(id='face',kind='set',source_material='stone',surface='face',source_object='wall',source_plan=pin('plan'),source_stage=pin('stage'))
        d=dict(style=dict(mode='same-view-set'),geometry=dict(surface='face',surfaces={'face':{'p':[0,0,0]}}))
        src=dict(plate=pin('source'),catalog=pin('catalog'),surfaces=['face'])
        self.assertEqual(M.nonactor_shape(x,d,src)['source_art'],src)
        with self.assertRaises(M.Hold):M.nonactor_shape(x,d,{**src,'surfaces':['foreign']})
        x['kind']='prop'
        with self.assertRaises(M.Hold):M.nonactor_shape(x,d,src)
        with self.assertRaises(M.Hold):M.nonactor_shape(x,d,{**src,'prop':{'source_object':'foreign'}})
        self.assertEqual(M.nonactor_shape(x,d,{**src,'prop':{'source_object':'wall'}})['source_object'],'wall')
    def test_plate_scope(self):
        s=scope();self.assertEqual(M.plate_source(s)['source']['id'],'source')
        ids={k:k for k in ('bloodshotlayers','motion','camera','picture-plan')};rec={i:(None,dict(id=i,version=1,fp=F,sha256=H)) for i in ids}
        d=M.empty_plate_record(s,ids,rec,{'path':'plate.png','sha256':H})
        self.assertEqual(d['removed'],['r-hand']);self.assertEqual(d['made_from']['layers'],[pin('r-bg')]);self.assertNotIn('light',d['made_from'])
        s['logical']['new']={'kind':'shadow'}
        with self.assertRaises(M.Hold):M.plate_source(s)
    def test_scope_precedes_reads(self):
        c=SimpleNamespace(m=None,project={},id='mask')
        with patch.object(HA,'require_read_scope',side_effect=HA.Hold('missing')),patch.object(PC,'exact',side_effect=AssertionError('private hash')):
            with self.assertRaises(M.Hold):M.declared_for(c,None,'mask',NA.VISIBLE)
        with patch.object(MA,'active',side_effect=MA.Refused('missing')),patch.object(M.CW,'selected_tree',side_effect=AssertionError('private read')):
            with self.assertRaises(ValueError):M.stage(None,None,None,[],[],None,None,mode=NA.PLATE,approved_media=True)
    def test_native_plate_descriptor_branch(self):
        import rendered as RD
        from unittest.mock import Mock
        z=dict(path='plate',sha256=H,made_from={'format':M.PLATE_RULE},removed=[])
        f=SimpleNamespace(d=dict(plate=z,image={'path':'frame'}),r='24',n=2,i=20,shot='s',say=Mock())
        judge=SimpleNamespace(native_layers={('24',2):scope()},native_assets={'plates':{('24',2):('plate-id',z)}},picture=Mock(return_value=object()),path=Mock(return_value='dummy'),check_plate_paint=Mock())
        with patch.object(RD,'steady',return_value=b'non-media dummy'),patch.object(RD,'space',return_value=('exact-color',)):
            RD.Judge.empty(judge,f);self.assertIsNotNone(f.plate);judge.check_plate_paint.assert_called_once()
            judge.native_assets={'plates':{}}
            RD.Judge.empty(judge,f);self.assertIsNone(f.plate);self.assertIn('NEEDS REVIEW',f.say.call_args.args)
if __name__=='__main__':unittest.main()
