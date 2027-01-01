"""Synthetic design candidate schema and shared authority negatives; no media."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'finish')]
from assets import design_dispatch as D,design_jobs as DJ
from finish import art_dispatch as AD,art_execution as AE,art_authority_shape as AS,production_cels as PC
from motion import worker as W
import importlib.util
_s=importlib.util.spec_from_file_location("cel_dispatch_fixture",R/"regress"/"production_cels.py");fixture=importlib.util.module_from_spec(_s);_s.loader.exec_module(fixture)
H='a'*64
def data():
    req=dict(views=['front','side','back','threequarter'],expressions=['neutral','head-turn','relief'],hand_views=[dict(side=s,face=f) for s in 'LR' for f in ('palm','back')],foot_views=[dict(side=s,view=v) for s in 'LR' for v in ('sole','profile')],costume_variants=[dict(fact_id='costume-1')])
    j=dict(job_id='design:'+H,status='DESIGN_OR_REUSE_REVIEW',reusable_pack=None,holds=['NO_UNIQUE_CURRENT_APPROVED_PACK'],scope=dict(kind='character',canonical_entity='actor'),source_spans=[dict(panel='panel1',crop_sha256='1'*64)],future_authoring=dict(tool='fixture-tool',model='fixture-model',tool_sha256=H),requirements=req)
    d=dict(format=DJ.FORMAT,version=DJ.RULES,source_authorized=True,plan_reviewed=True,jobs=[j]);d['jobs_sha256']=W.sha(W.canon(d))
    i=dict(format=D.INTENT,model=dict(provider='codex',model='fixture-model',version='v1',adapter='fixture-adapter',tool='fixture-tool',executable_sha256=H),canvas=[640,480],work_jobs=[j['job_id']])
    return d,i
def recipe(d,i):return D.recipe(d,fixture.pin('design','design-job-set'),i,fixture.pin('intent'),[fixture.pin('crop','panel')])
def authret():
    d,i=data();jobs=recipe(d,i);*_,a,ret,t,c=fixture.data()
    a['job_set']=fixture.pin('candidate-jobs',D.JOB_KIND);a['jobs']=[jobs['jobs'][0]['id']]
    a['authorization_sha256']=AD.digest({k:v for k,v in a.items() if k!='authorization_sha256'})
    ret.update(format=D.RETURN_FORMAT,version=D.RETURN_RULES,job_set=a['job_set'],authorization_sha256=a['authorization_sha256'],authorization=fixture.pin('auth','art-execution-authorization'),terminal_evidence=fixture.pin('terminal','provider-terminal-delivery-evidence'),files=[dict(job=a['jobs'][0],raw=fixture.pin('raw',D.RAW_KIND),canvas=[640,480],sha256='1'*64,bytes=20)])
    return a,ret,jobs

class Tests(unittest.TestCase):
    def test_exact_recipe(self):
        d,i=data();j=recipe(d,i);self.assertEqual(len(j['jobs']),15);self.assertEqual(len({x['id'] for x in j['jobs']}),15)
        self.assertFalse(j['provider_authorized']);self.assertFalse(j['art_approved']);self.assertFalse(j['production_release'])
        self.assertEqual(j,recipe(d,i))
    def test_unknown_or_reused_refused(self):
        for k,v in [('holds',['AMBIGUOUS_OR_UNKNOWN_CANONICAL_IDENTITY']),('reusable_pack',{'id':'other'})]:
            d,i=data();d['jobs'][0][k]=v;d['jobs_sha256']=W.sha(W.canon({k:v for k,v in d.items() if k!='jobs_sha256'}))
            with self.assertRaises(ValueError):recipe(d,i)
    def test_model_or_prose_role_refused(self):
        d,i=data();i['model']['model']='other'
        with self.assertRaises(ValueError):recipe(d,i)
        d,i=data();d['jobs'][0]['requirements']['expressions'].append('relief: unknown prose');d['jobs_sha256']=W.sha(W.canon({k:v for k,v in d.items() if k!='jobs_sha256'}))
        with self.assertRaises(ValueError):recipe(d,i)
    def test_candidate_return_shape(self):
        a,d,j=authret();AS.check(a);self.assertEqual(D.delivery_shape(d,a,j),d)
        self.assertFalse(d['art_approved']);self.assertFalse(a['provider_invoked'])
        b=copy.deepcopy(d);b['files'][0]['canvas']=[640,481]
        with self.assertRaises(ValueError):D.delivery_shape(b,a,j)
    def test_code_only_and_missing_actual_authorization(self):
        self.assertFalse(D.stage_jobs(None,None,None,[],code_only=True)['provider_authorized'])
        self.assertEqual(AE.prepare_live(None,'design-job',[],root=None,project=None,adapter='future',attempt=1,guard={},now_ns=0)['code'],'CODE_ONLY')
    def test_cross_kind_return_refused(self):
        a,d,j=authret()
        with self.assertRaises(ValueError):PC.auth_shape(a)
        with self.assertRaises(ValueError):PC.delivery_shape(d,a,j)
        b=copy.deepcopy(d);b['files'][0]['raw']['kind']=PC.RAW_KIND
        with self.assertRaises(ValueError):D.delivery_shape(b,a,j)
        self.assertFalse(AE.launch(a)['provider_invoked'])

if __name__=='__main__':unittest.main()
