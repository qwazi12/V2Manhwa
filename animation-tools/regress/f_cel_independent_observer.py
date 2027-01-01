"""Data-only controls. No observer, PNG, codec, process or model invoked."""
import sys,copy,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import cel_independent_observer as I,production_cels as PC
from regress import production_cels as F
from studio import run as RUN,media_authority as MA
from assets import historical_character_archive as HA
def j():
    _,_,_,o,*_=F.data();p=copy.deepcopy(o['jobs'][0]);p['geometry']={'p':[[2.,2.],[10.,10.]]};return p
def a(p):
    return dict(format=I.ANSWER,canvas=p['canvas'],regions=[dict(id='anonymous',part=p['part'],side=p['side'],runs=[[0,1],[4,2]],landmarks={'proximal':{'state':'visible','pixel':[2,2]},'distal':{'state':'visible','pixel':[10,10]}},samples=[dict(pixel=[1,1],rgb=[20,30,40])])],unknown=['identity','anatomy','contact','occlusion','hand','face','palette-material'])
def doc(p,ans):
    return dict(bound=dict(job=p['id'],job_sha256=I.W.sha(I.W.canon(p)),uses=p['uses']),observed=dict(parts=[dict(answer=ans)]),reconciliation=I.reconcile(ans,p,{'neutral':[20,30,40]},I.CAPS))
class Tests(unittest.TestCase):
    def test_only_visible_geometry_numeric_control(self):
        p=j();q=I.reconcile(a(p),p,{'neutral':[20,30,40]},I.CAPS)
        self.assertFalse(q['faults']);self.assertIn('two-visible-endpoints',q['known']);self.assertIn('identity',q['unknown']);self.assertIn('contact',q['unknown']);self.assertFalse(q['semantic_approval'])
    def test_wrong_side_part_landmark(self):
        p=j()
        for key,value,why in (('side','R','wrong-side'),('part','foreign','wrong-part-class')):
            o=a(p);o['regions'][0][key]=value;self.assertIn(why,I.reconcile(o,p,{'neutral':[20,30,40]},I.CAPS)['faults'])
        o=a(p);o['regions'][0]['landmarks']['distal']['pixel']=[0,0];self.assertIn('landmark-registration',I.reconcile(o,p,{},I.CAPS)['faults'])
    def test_hidden_or_bad_schema(self):
        p=j()
        for f in (lambda x:x['regions'][0]['landmarks']['distal'].update(state='occluded'),lambda x:x['regions'][0].update(runs=[[0,2],[1,3]]),lambda x:x['regions'][0].update(renderer_label=True),lambda x:x.update(unknown=['unsupported-claim'])):
            o=a(p);f(o)
            with self.assertRaises(ValueError):I.answer_scope(o,p['canvas'])
    def test_temporal_scope_and_fault(self):
        p=j();q=copy.deepcopy(p);q.update(id='2'*64,i=10);q['uses']=[dict(rate='24',frame=1,i=10,shot=q['shot'])]
        x,y=doc(p,a(p)),doc(q,a(q));r=I.sequence_numeric([p,q],{p['id']:x,q['id']:y});self.assertEqual(r['sequence_links'],1);self.assertFalse(r['semantic_approval'])
        with self.assertRaises(ValueError):I.sequence_numeric([p,q],{p['id']:x})
        ans=a(q);ans['regions'][0]['side']='R';y=doc(q,ans)
        self.assertTrue(any(z['reason']=='observed-side-changes' for z in I.sequence_numeric([p,q],{p['id']:x,q['id']:y})['faults']))
        y['bound']['uses']=[]
        with self.assertRaises(ValueError):I.sequence_numeric([p,q],{p['id']:x,q['id']:y})
    def test_unapproved_no_private_read(self):
        c=SimpleNamespace(m=None,project={},id='obs')
        with patch.object(HA,'require_read_scope',side_effect=HA.Hold('missing')),patch.object(PC,'exact',side_effect=AssertionError('private hash')):
            with self.assertRaises(I.Hold):I.read_scope(c,I.OBS)
        with patch.object(MA,'active',side_effect=MA.Refused('missing')),patch.object(I.CW,'selected_tree',side_effect=AssertionError('private read')):
            with self.assertRaises(ValueError):I.stage(None,None,None,[],[],None,None,mode=I.OBS,approved_media=True)
    def test_no_enrollment_and_modes(self):
        cap=dict(format=I.CAP_RULE,name='none',version='1',code='0'*64,capabilities=['visible-region'],tested_sha256='1'*64,protocol=I.ANSWER,interpreter={},resources=[],sandbox_sha256='2'*64,host={})
        with self.assertRaises(I.Hold):I.capability(cap)
        for mode,n in ((I.OBS,4),(I.SEQ,3)):
            d=I.declaration(mode,'obs','2'*64 if mode==I.OBS else None);s=dict(run=['{py}',I.WORKER,mode],makes=[d],inputs=[str(i) for i in range(n)])
            self.assertEqual(RUN.coordinator_mode(s),mode);self.assertTrue(RUN.media_stage(s))
            with self.assertRaises(ValueError):RUN.coordinator_mode({**s,'inputs':[]})
    def test_sequence_independent_review_scope(self):
        d=dict(review_scope=[dict(unit='unit',scope_sha256='a'*64)])
        obs=[dict(unit='unit',scope_sha256='a'*64,verdict='PASS',observed='Observed exact visible limb sequence')]
        self.assertEqual(I.sequence_review_evidence(d,obs)[0]['scope_sha256'],'a'*64)
        with self.assertRaises(ValueError):I.sequence_review_evidence(d,[])
        obs[0]['scope_sha256']='b'*64
        with self.assertRaises(ValueError):I.sequence_review_evidence(d,obs)
if __name__=='__main__':unittest.main()
