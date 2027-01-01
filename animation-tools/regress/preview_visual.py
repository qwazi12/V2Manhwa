"""Scalar, RLE interval and role metadata controls only. No image array is
created or decoded; no model, renderer, provider or other media invocation.
No enrollment or real media/signature approval is fabricated.
"""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'finish')]
from motion import preview_visual as V,preview_technical as T
from studio import production_contract as P
import run as RUN,policy as PL,gateset as GS,studio_app as APP,department_graph as DG,lineage as LIN
class Controls(unittest.TestCase):
    def fixture(self):
        e={'actor::one':dict(kind='actor',visible=[[0,10]],joints={'head':dict(state='visible',pixel=[1.,1.]),'Lwrist':dict(state='occluded',pixel=None)}),'prop::box':dict(kind='prop',visible=[[20,10]],joints={})}
        pair={('actor::one','prop::box'):'a-front'};known=[[0,100]]
        a=dict(format=V.ANSWER,canvas=[10,10],regions=[dict(id='seen-x',kind='actor',runs=[[0,10]],landmarks={'head':dict(state='visible',pixel=[1.,1.]),'Lwrist':dict(state='occluded',pixel=None)}),dict(id='seen-y',kind='prop',runs=[[20,10]],landmarks={})],relations=[dict(a='seen-x',b='seen-y',state='a-front')],unknown=[])
        return e,pair,known,a
    def test_independent_metadata_match_unknown_and_wrong(self):
        e,p,k,a=self.fixture();V.answer_scope(a,a['canvas']);v=V.compare_regions(e,p,k,a);self.assertEqual(v['verdict'],'PASS');self.assertFalse(v['production_release']);self.assertEqual(v['metrics']['actor::one']['observed_region'],'seen-x') # anonymous id, never expected actor label
        for mutate in (lambda q:q['regions'][0].update(runs=[[50,10]]),lambda q:q['regions'][0]['landmarks']['head'].update(pixel=[8.,8.]),lambda q:q['relations'][0].update(state='b-front'),lambda q:q['regions'][0]['landmarks']['Lwrist'].update(state='visible',pixel=[1.,1.])):
            b=copy.deepcopy(a);mutate(b);V.answer_scope(b,b['canvas']);self.assertEqual(V.compare_regions(e,p,k,b)['verdict'],'FAIL')
        for mutate in (lambda q:q['unknown'].append('joint'),lambda q:q['regions'][0].update(kind='unknown'),lambda q:q['regions'][0]['landmarks']['Lwrist'].update(state='unknown'),lambda q:q['relations'].clear(),lambda q:q['regions'].append(dict(id='duplicate-mask',kind='actor',runs=[[0,10]],landmarks={}))):
            b=copy.deepcopy(a);mutate(b);V.answer_scope(b,b['canvas']);self.assertEqual(V.compare_regions(e,p,k,b)['verdict'],'NEEDS REVIEW')
    def test_scalar_rle_and_anonymous_protocol_faults(self):
        self.assertEqual(V.intersect([[0,4],[8,2]],[[2,7]]),[[2,2],[8,1]])
        for bad in ([[0,5],[5,5]],[[0,6],[3,1]],[[99,2]],[[0,0]],[[0,True]]):
            with self.assertRaises(ValueError):V.runs_valid(bad,100)
        e,p,k,a=self.fixture();a['regions'][0]['landmarks']['Lwrist']['pixel']=[2,2]
        with self.assertRaises(ValueError):V.answer_scope(a,a['canvas'])
        e,p,k,a=self.fixture();a['regions'][0]['expected_actor_id']='hero'
        with self.assertRaises(ValueError):V.answer_scope(a,a['canvas'])
    def test_closed_scope_unenrolled_refused(self):
        doc=dict(format=V.CAP_RULE,name='anonymous-unenrolled',version='1',code='a'*64,capabilities=list(V.CAPABILITIES),tested_sha256='b'*64,protocol=V.ANSWER,interpreter={},resources=[],thresholds=V.THRESHOLDS)
        self.assertFalse(V.ENROLLED)
        with self.assertRaises(V.Hold):V.capability(doc)
        with patch.object(V.subprocess,'Popen',side_effect=AssertionError('no actual observer launch')),patch.object(V,'context',side_effect=AssertionError('no actual media access')):
            with self.assertRaises(ValueError):V.stage(None,R,{},[],[],None,{},mode=V.OBS,approved_media=True)
            with self.assertRaises(ValueError):V.acquire({}, {}, None)
            a=dict(id='o',kind=V.OBS,version=1,fp='a'*64,sha256='b'*64,shot='s',frames=[0,0]);c=SimpleNamespace(id='o',m=SimpleNamespace(d={'artifacts':{'o':a}}))
            self.assertEqual(V.gate(c)[0]['verdict'],'FAIL')
        # Renderer ID/depth/joint labels and even numerical alignment must not
        # be selected or used as guards by an independent visual observer.
        for kind in (T.LABEL,T.DEPTH,T.JOINTS,T.ALIGN):
            rec={'bad':(None,{'kind':kind})}
            for a in (dict(parents=[dict(id='bad')]),dict(parents=[],guard_parents=[dict(id='bad')])):
                with self.assertRaises(ValueError):V.forbidden(a,rec)
    def test_self_labelled_receipt_cannot_substitute_actual_supervision(self):
        obs=dict(receipt={'run':'fake'},supervision=dict(profile_sha256='a'*64,argv_sha256='b'*64,anonymous_picture_sha256='c'*64,started_ns=1,ended_ns=2,exit=0,group_reaped=True,picture_only=True))
        with self.assertRaises(V.Hold):V.supervision_ok(obs)
        obs['supervision']['picture_only']=False
        with self.assertRaises(ValueError):V.supervision_ok(obs)
    def test_exact_route_and_mandatory_independent_acceptance(self):
        q=P.requirements('typed-text','wordless',['hero'],[24,48,60],character_mode='native-generated')
        for rate in (24,48,60):
            for pose in ('physical','drawing'):
                t=f'@{rate}:{pose}';ob=q['preview-visual-observation'+t];j=q['preview-visual-judgement'+t];ac=q['preview-acceptance'+t]
                self.assertIn('preview-visual-judgement'+t,ac.direct);self.assertIn('preview-alignment'+t,ac.direct)
                self.assertTrue(all(not any(s in x for s in ('preview-labels','preview-depth','preview-joints','preview-alignment')) for x in (*ob.direct,*ob.any_direct,*j.direct,*j.any_direct)))
                self.assertIn('preview-rgba'+t,ob.any_direct)
        for mode,n in ((V.JOB,4),(V.OBS,3),(V.JUDGE,6)):
            d=DG.declaration(mode,'stage',dict(output_id='record',fps=24,shot='s',frame=0))[2][0];st=dict(id='stage',run=['{py}',V.COMMAND,mode],inputs=[str(i) for i in range(n)],makes=[d]);self.assertEqual(RUN.coordinator_mode(st),mode);self.assertIn(mode,RUN.MEDIA_MODES);self.assertIn(mode,RUN.PRIVATE_GATE_READ_MODES);self.assertEqual(RUN.coordinator_execution(mode),'in-process-preview-visual')
            with self.assertRaises(ValueError):APP.verify_data_graph(dict(stages=[st]))
            w=dict(mode=mode,output=dict(d,sha256='a'*64),production_release=False);files={d['path']:dict(sha256='a'*64,bytes=1)}
            if mode==V.OBS:self.assertFalse(LIN.preview_visual_matches(st,w,files));w['observer_receipt_sha256']='c'*64;w['supervision_sha256']='d'*64
            self.assertTrue(LIN.preview_visual_matches(st,w,files));self.assertFalse(LIN.preview_visual_matches(st,w,dict(files,foreign={})))
        self.assertEqual(PL.POLICY['human'][V.REVIEW],'reviewer');self.assertIsNotNone(GS.routed(V.JUDGE,'preview-visual-judgement'))
if __name__=='__main__':unittest.main(verbosity=2)
