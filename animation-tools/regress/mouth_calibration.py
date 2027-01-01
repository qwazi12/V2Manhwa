"""Array-only controls and actual manifest refusal; no artwork or codec."""
import sys,unittest,copy,tempfile,hashlib,importlib.util
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import mouth_calibration as MC,speech_mouth_work as MW
from motion import worker as W
from studio.manifest import Manifest
from keys import make

def fixture(a='clerk',view='front',e='relief',vis='MBP'):
    rgba=np.ones((16,16,4),np.uint8)*255;h=hashlib.sha256(rgba.tobytes()).hexdigest();v={'id':'design:'+a+'-view','sha256':'1'*64,'size':[32,32],'yaw':0 if view=='front' else 45};ex={'id':'design:'+a+'-expression','sha256':'2'*64,'size':[32,32]}
    head=dict(frame='head',a=[0,-.05,0],b=[0,.05,0],radius=.08);pack=dict(actor=a,active_state='normal',body=[dict(actor=a,part='head',side='C',geometry=head)],source_views={'turnarounds':{view:v},'expressions':{e:ex}});link=dict(actor=a,state='normal');multi=dict(actor=a,state='normal');role='mouth:'+view+':'+e+':'+vis;sources=[{'id':x['id'],'sha256':x['sha256']} for x in (v,ex)]
    entry=dict(role=role,view=view,side='C',state='normal',decoded_pixel_sha256=h,art={'size':[16,16],'sources':sources})
    pts=[[.02,0,0],[-.02,0,0],[0,.005,0],[0,-.005,0]];p=[[3,8],[12,8],[8,6],[8,10]]
    marks={k:dict(head_local_m=q,component_px=z,source_view_px=z,source_expression_px=z) for k,q,z in zip(MC.MARKS,pts,p)}
    d=dict(format=MC.RULES,inputs={},actor=a,view=view,expression=e,viseme=vis,role=role,view_yaw=v['yaw'],source_view=v,source_expression=ex,component_sources=sources,decoded_pixel_sha256=h,landmarks=marks,head_geometry=head,mouth_plane=dict(basis='canonical-head-local-m',origin_m=[0,0,0],normal=[0,0,1],left=[1,0,0],up=[0,1,0],max_planar_error_m=.001),observation='Synthetic independent calibration shape control; no actual reviewer or media.')
    return d,pack,link,multi,entry,rgba

class Tests(unittest.TestCase):
    def test_numeric_contract(self):
        self.assertTrue(MC.validate_metadata(*fixture()));self.assertTrue(MC.validate_metadata(*fixture('driver','threequarter','fear','AI')))
    def test_wrong_role_geometry_source(self):
        for mut in (lambda d,p,l,m,e,a:d.update(viseme='O'),lambda d,p,l,m,e,a:d.update(actor='other'),lambda d,p,l,m,e,a:p['source_views']['expressions'].clear(),lambda d,p,l,m,e,a:d['mouth_plane'].update(left=[-1,0,0]),lambda d,p,l,m,e,a:d['landmarks']['upper_lip'].update(head_local_m=[0,0,.02]),lambda d,p,l,m,e,a:d['landmarks']['upper_lip'].update(component_px=[18,6]),lambda d,p,l,m,e,a:a.__setitem__((6,8,3),0),lambda d,p,l,m,e,a:d.update(source_view={'id':'nearest'}),lambda d,p,l,m,e,a:d.update(component_sources=[])):
            args=copy.deepcopy(fixture());mut(*args)
            with self.assertRaises(ValueError):MC.validate_metadata(*args)
    def test_independent_signature_not_owner_or_stale(self):
        from studio.art_terminal_verifier import signed
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();d=root/'p';d.mkdir();trust,ks=make(root/'keys',{'owner':'owner','reviewer':'reviewer'});m=Manifest(d/'manifest.json',project='inert-mouth-signature',trust=trust)
            p=d/'cal.json';p.write_bytes(W.canon({'inert':'signature boundary test only'}));m.register('cal',MC.KIND,p.name)
            # This tests only the independent reviewer signature primitive. It
            # is not a valid component nor a machine calibration PASS.
            e=[dict(rule='fixture-only',verdict='PASS',observed='inert signature boundary test, not component proof')]
            m.record('cal',MC.REVIEW,'PASS',e,rule_version=MC.REVIEW_RULE,by=ks['owner'])
            with self.assertRaises(ValueError):signed(m,m.d['artifacts']['cal'],MC.REVIEW,MC.REVIEW_RULE,'reviewer')
            m.record('cal',MC.REVIEW,'PASS',e,rule_version=MC.REVIEW_RULE,by=ks['reviewer']);self.assertTrue(signed(m,m.d['artifacts']['cal'],MC.REVIEW,MC.REVIEW_RULE,'reviewer'))
            p.write_bytes(W.canon({'inert':'changed'}));m.register('cal',MC.KIND,p.name)
            with self.assertRaises(ValueError):signed(m,m.d['artifacts']['cal'],MC.REVIEW,MC.REVIEW_RULE,'reviewer')
    def test_actual_missing_artwork_gate(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();d=root/'p';d.mkdir();trust,ks=make(root/'keys',{'owner':'owner','reviewer':'reviewer'});m=Manifest(d/'manifest.json',project='mouth-metadata-original',trust=trust)
            def put(i,k,x,parents=(),draft=False):
                p=d/(i+'.json');p.write_bytes(W.canon(x));m.register(i,k,p.name,parents=parents,draft=draft);return p
            put('source','data',{'original':'inert metadata only'});m.source('original test',True,ks['owner'])
            f=put('cal',MC.KIND,fixture()[0],['source']);w=put('mouth',MW.KIND,{'art_approved':True},['source'],True)
            from gateset import Ctx
            import gateset as GS,policy as PL
            for i,p,g in [('cal',f,'mouth-calibration'),('mouth',w,'mouth-work')]:
                actual=GS.run_gates(m,i,PL.POLICY,Ctx(R,{},p,m=m,id=i));self.assertEqual(actual[g],'FAIL')
            # Real trusted runner selects metadata coordinator and rejects
            # non-diagnostic route; no output or media execution.
            entry=R/'studio/run.py';spec=importlib.util.spec_from_file_location('run',entry);RUN=importlib.util.module_from_spec(spec);sys.modules['run']=RUN;spec.loader.exec_module(RUN)
            from studio import department_graph as DG
            worker,dept,makes=DG.declaration('speech-mouth-work','mouth',{'output_id':'mouth'})
            stage=dict(id='mouth',department=dept,run=['{py}',worker,'speech-mouth-work'],inputs=['source'],makes=makes,diagnostic=True)
            self.assertEqual(RUN.coordinator_mode(stage),'speech-mouth-work');self.assertTrue(RUN.media_stage(stage));self.assertIn('speech-mouth-work',RUN.PRIVATE_GATE_READ_MODES)
            # Current diagnostic performance reads are private; code-only
            # callers cannot execute even the metadata worker.
            from unittest.mock import patch
            with patch.object(RUN,'_coordinator_call',side_effect=AssertionError('unauthorized private worker invoked')) as invoke:
                with self.assertRaisesRegex(ValueError,'code-only'):RUN.coordinator_call('speech-mouth-work',m,{'stages':[stage]},['source'],[],None,declared=makes[0])
                invoke.assert_not_called()
            stage['diagnostic']=False
            with self.assertRaises(ValueError):RUN.coordinator_mode(stage)
if __name__=='__main__':unittest.main(verbosity=2)
