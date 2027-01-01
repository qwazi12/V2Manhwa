"""Two independently read source-story metadata controls. No media, owner keys,
actual source grants or provider invocation in this downstream fixture."""
import sys,unittest,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.typed_story_scene_assembly import pair,A,B
from series import scene_asset_source as S
from assets import original_authoring as OA,original_provenance as OP,design_dispatch as DD,design_adoption as DA,scene_design_intent_worker as SI
from motion import worker as W

def pin(i,k='data',sha='a'*64):return dict(id=i,kind=k,version=1,fp='b'*64,sha256=sha)
def auth(p):return dict(id=p['id'],kind=p['kind'],version=p['version'],fingerprint=p['fp'],sha256=p['sha256'])
def fixture(text):
    src,R,*_=pair(text);R=copy.deepcopy(R);R['recorded_as']='live' # fixture-only pure schema, no actual signed source authority
    sp=pin('raw',sha=W.sha(text.encode()));rp=pin('right',S.SOURCE);wp=pin('work',S.WORK);ap=pin('owner-intent',OA.KIND);ip=pin('dispatch-intent');scope=S.source_scope(src,R,sp['sha256']);jobs=S.design_jobs(scope)
    work=dict(format=S.WORK_RULE,source=sp,source_authority=rp,jobs=jobs,source_artwork=False,art_approved=False,metric_calibrated=False,provider_authorized=False,production_release=False)
    subjects=[]
    for j in jobs:
        x=j['subject'];kind=x['kind'];is_actor=kind=='character';subjects.append(dict(plan_subject=x['source_entity'],canonical_entity=x['canonical_entity'],kind=kind,style='explicit fixture owner design choice',metric={'height_m':1.7} if is_actor else {'width_m':2.,'height_m':2.,'depth_m':2.},palette={'head':[10,20,30]},state='coat' if is_actor else None,costume='fixture coat' if is_actor else None,hair={'status':'present','description':'fixture hair'} if is_actor else None))
    author=dict(format=OA.SCENE_FORMAT,source=auth(sp),source_record=auth(rp),work_order=auth(wp),choices=auth(pin('choices')),subjects=subjects)
    model=dict(provider='fixture',model='fixture-model',version='1',adapter='fixture-adapter',tool='fixture-tool',executable_sha256='c'*64)
    intent=dict(format=DD.INTENT,model=model,canvas=[128,128],work_jobs=sorted(j['job_id'] for j in jobs if j['subject']['kind']=='character'))
    return work,wp,author,ap,sp,intent,ip,rp
class Tests(unittest.TestCase):
    def test_two_source_only_design_authoring_and_exact_candidate_work(self):
        for text in (A,B):
            work,wp,author,ap,sp,I,ip,rp=fixture(text);a=dict(source_artwork=False,metric_calibrated=False,art_approved=False);choices=dict(format=SI.CHOICES,source_sha256=sp['sha256'],subjects=author['subjects']);self.assertEqual(SI.compile_choices(work,a,auth(sp),auth(wp),auth(rp),author['choices'],choices),author);by=OA.scene_validate(author,work,auth(sp),auth(rp),auth(wp));self.assertEqual(len(by),len(work['jobs']))
            d=DD.scene_recipe(work,wp,author,ap,sp,I,ip);self.assertTrue(d['jobs']);self.assertFalse(d['provider_authorized']);self.assertFalse(d['art_approved']);self.assertEqual(d['work_order'],wp)
            context=dict(source_record=auth(rp),source=auth(sp),intent=auth(ap),subjects=author['subjects']);entity=d['jobs'][0]['subject']['canonical_entity'];who=OP.subject(context,entity,'coat');self.assertEqual(who['metric']['height_m'],1.7)
            ref=OP.role_ref(context,d['jobs'][0]['role'],dict(sha256='d'*64),entity);self.assertEqual(ref['source_record'],auth(rp));self.assertEqual(OP.check_asset(dict(id='z',authored=ref,sources=[],inferred=False,sha256='d'*64),None)[0],'NEEDS REVIEW')
            for mode in ('metric','source','job','conflict','owner','entity'):
                x=copy.deepcopy(work);a=copy.deepcopy(author);it=copy.deepcopy(I)
                if mode=='metric':a['subjects'][0]['metric']={}
                elif mode=='source':a['source']['sha256']='e'*64
                elif mode=='job':it['work_jobs']=['scene-design:'+'f'*64]
                elif mode=='conflict':next(j for j in x['jobs'] if j['job_id'] in it['work_jobs'])['holds'].append('UNMAPPED_SOURCE_EXPRESSION_ROLE')
                elif mode=='owner':a['work_order']['id']='foreign'
                elif mode=='entity':a['subjects'][0]['canonical_entity']='foreign'
                with self.assertRaises(ValueError):DD.scene_recipe(x,wp,a,ap,sp,it,ip)
if __name__=='__main__':unittest.main()
