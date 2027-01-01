"""Exact ordinary metadata/media candidate routes: no media invocation."""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
import run as RUN,policy as PL,gateset as GS,department_graph as DG,studio_app as APP,registry as REG
from assets import articulation_raster as PR,articulation_pipeline as AP
from manifest import Manifest
from regress import keys
from studio.art_terminal_verifier import signed
class Tests(unittest.TestCase):
    def test_exact_modes_and_signed_media_boundary(self):
        for mode in PR.MODES:
            j='a'*64;group=dict(job=j,actor='actor',side='L',part='hand');o=PR.declaration(mode,'out',j,group);s=dict(id='stage',inputs=['exact'],run=['{py}',RUN.POSE_RASTER_WORKER,mode],makes=[o]);self.assertEqual(RUN.coordinator_mode(s),mode);self.assertIn(mode,RUN.CODE_GUARD_MODES)
            params=dict(output_id='out',job=j)
            if mode in (PR.LAYER_MODE,PR.MASK_MODE):params.update(actor='actor',side='L',part='hand')
            self.assertEqual(DG.declaration(mode,'stage',params)[2],[o])
            if mode in RUN.POSE_RASTER_META:
                self.assertTrue(APP.verify_data_graph({'stages':[s]}));self.assertFalse(RUN.media_stage(s))
                with patch.object(PR,'stage',return_value={'no_media':True}) as call:
                    self.assertEqual(RUN.coordinator_call(mode,None,{},['exact'],[],None,declared=o),{'no_media':True});self.assertFalse(call.call_args.kwargs['approved_media'])
            else:
                self.assertTrue(RUN.media_stage(s))
                with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[s]})
                with patch.object(PR,'stage') as f,self.assertRaises(ValueError):RUN.coordinator_call(mode,None,{},['exact'],[],None,declared=o)
                f.assert_not_called()
            for bad in ({'diagnostic':True},{'makes':[dict(o,path='wrong.png')]},{'inputs':[]},{'makes':[dict(o,extra='forged')]}):
                with self.assertRaises(ValueError):RUN.coordinator_mode(dict(s,**bad))
    def test_exact_gate_and_independent_art_hold(self):
        for k,g in ((PR.CAL,'calibration-data'),(PR.PLAN,'pose-raster-plan'),(AP.LAYER,'pose-layer'),(AP.PICTURE,'pose-picture'),(PR.RENDER_MASK,'renderer-mask')):
            r=GS.routed(k,g);self.assertIn('assets/articulation_raster.py',r[1]);self.assertIn(('assets/articulation_raster.py','gate'),REG.reach([r[0]],r[1]))
        for k in (AP.MASK,AP.OBS):self.assertEqual(PL.POLICY['gates'][k],{'production':'not-built'});self.assertIsNone(GS.routed(k,'production'))
        self.assertNotEqual(PR.RENDER_MASK,AP.MASK)
    def test_actual_signed_reviewer_source_calibration_no_source_root(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();project=root/'project';project.mkdir();trust,people=keys.make(root/'people',{'owner':'owner','reviewer':'reviewer'});m=Manifest(project/'manifest.json',project='fixture',trust=trust);(project/'source.json').write_text('{}');m.register('source','data','source.json');scope=m.source_scope();(project/'observation.json').write_text('{}');m.register('obs','component-art-observation','observation.json',parents=['source'])
            h='1'*64;raw=dict(id='raw',kind='design-art-raw',version=1,fp='2'*64,sha256=h);pin=dict(id='component',kind='component-materialized',version=1,fp='3'*64,sha256=h);o=dict(job='9'*64,role='component-body:Lupperarm:front',raw=raw);obs={'items':[o]};g=dict(frame='Lshoulder',a=[0,0,0],b=[0,.2,0],radius=.03);src=dict(art=pin,role=o['role'],geometry=g,anchor_xy=[40,20]);r=dict(job=o['job'],raw=raw,role=o['role'],geometry=g,view_local=[0,0,1],source_xy=[[40,20],[40,100],[52,60]],canvas=[128,128],independent_method='fixture signed numeric metadata, not real art measurement');e=[dict(rule='review',verdict='PASS',observed='fixture reviewer exact source landmarks',pose_calibrations=[r])]
            m.record('obs','component-observation-review','PASS',e,rule_version='component-observation-review-1',by=people['reviewer']);v=signed(m,m.d['artifacts']['obs'],'component-observation-review','component-observation-review-1','reviewer');c=PR.reviewer_calibration(src,obs,v,pin,{'id':'obs'});self.assertEqual(c['raw'],raw);self.assertEqual(c['component'],pin);self.assertEqual(m.source_scope(),scope)
            for bad in (dict(v,evidence=[]),dict(v,evidence=[dict(e[0],pose_calibrations=[r,r])]),dict(v,evidence=[dict(e[0],pose_calibrations=[dict(r,raw=dict(raw,sha256='0'*64))])])):
                with self.assertRaises(ValueError):PR.reviewer_calibration(src,obs,bad,pin,{'id':'obs'})
            m.record('obs','component-observation-review','PASS',e,rule_version='component-observation-review-1',by=people['owner'])
            with self.assertRaises(ValueError):signed(m,m.d['artifacts']['obs'],'component-observation-review','component-observation-review-1','reviewer')
if __name__=='__main__':unittest.main()
