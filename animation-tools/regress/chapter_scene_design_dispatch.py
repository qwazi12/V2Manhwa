"""Inert source chapter data controls; no pixels, keys or live authorization."""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from assets import chapter_scene_design_dispatch as D
from series import chapter_scene_asset_source as C
from motion import worker as W

def pin(i,k,h=None):return dict(id=i,kind=k,version=1,fp=C.sha(i),sha256=h or C.sha(k+i))
def fixture(series,actor,places,state):
    ent=f'{series}:{actor.lower()}';subject=dict(source_entity=actor,canonical_entity=ent,asset_actor='actor-'+C.sha(ent)[:20],kind='character');panels=[];uses=[]
    for n,loc in enumerate(places):
        p=dict(panel=f'p{n}',chapter=3,crop_sha256=C.sha([series,n]),analysis_sha256=C.sha([loc,n]),entity=ent,index=0,kind='character',label=actor,source_units=['u'+str(n)],source_spans=[],source_box=[0,0,10,20]);panels.append(p);uses.append(dict(scene=f'scene-{n+1:03d}',location=loc,panels=[p]))
    st=dict(state=state,entity=ent,sha256=C.sha([ent,state]),facts=[]);req=dict(views=['front','back','left','right'],expressions=['neutral'],unresolved_expression_roles=[],hand_views=[dict(side=s,face=f) for s in 'LR' for f in ('palm','back')],foot_views=[dict(side=s,view=f) for s in 'LR' for f in ('sole','profile')]);row=dict(subject=subject,registry={},source_panels=panels,scene_uses=uses,identity_coverage=dict(unresolved=[]),source_state_facts=[],source_state_candidate=st,requirements=req,holds=['CURRENT_PANEL_BY_PANEL_WARDROBE_HAIR_PALETTE_REVIEW_REQUIRED'],design_approved=False,provider_authorized=False,reuse_authorized=False,production_ready=False)
    scope=dict(series_id=series,chapter=3,edition='canonical',variant='a',manifest_sha256=C.sha(series),registry_sha256=C.sha(ent),context_sha256=C.sha(places),as_of_sha256=C.sha(st),subjects=[row]);work=dict(format=C.WORK_RULE,scene_scope=scope,jobs=C.jobs(scope));wp=pin(series+'work',C.WORK);rp=pin(series+'intent',D.REQUEST);model=dict(provider='codex',model='image',version='v1',adapter='local',tool='cli',executable_sha256='a'*64);r=dict(work_order=wp,jobs=D.roster(work),model=model);j=work['jobs'][0];p=dict(format=D.REQUEST+'-owner-1',request=rp,author='fixture-only',canvas=[256,256],jobs=[dict(job=j['job_id'],state=st,panel_occurrences=[dict(scene=u['scene'],panel=z['panel'],crop_sha256=z['crop_sha256'],entity=z['entity'],index=z['index'],appearance='SAME_EXACT_CURRENT_STATE') for u in uses for z in u['panels']],new_design_required=True)]);refs=[pin(x['panel'],'panel',x['crop_sha256']) for x in panels];return work,wp,r,rp,p,refs
class Tests(unittest.TestCase):
    def test_two_canonical_chapter_rosters(self):
        for a in [('jade','Mira',['library','door'],'winter'),('oak','Niko',['garage','road','shop'],'work')]:
            args=fixture(*a);d=D.recipe(*args);self.assertEqual(len(d['jobs']),13);self.assertFalse(d['provider_authorized']);self.assertFalse(d['art_approved']);self.assertEqual({j['subject']['canonical_entity'] for j in d['jobs']},{a[0]+':'+a[1].lower()});self.assertEqual({j['state'] for j in d['jobs']},{a[-1]})
            for label in ('foreign','missing_panel','duplicate','crop','state','request','unknown','reuse'):
                w,wp,r,rp,p,refs=copy.deepcopy(args)
                if label=='foreign':p['jobs'][0]['job']='chapter-scene-design:'+'0'*64
                elif label=='missing_panel':p['jobs'][0]['panel_occurrences'].pop()
                elif label=='duplicate':p['jobs'].append(p['jobs'][0])
                elif label=='crop':refs[0]['sha256']='a'*64
                elif label=='state':p['jobs'][0]['state']['state']='other'
                elif label=='request':p['request']=dict(p['request'],sha256='b'*64)
                elif label=='unknown':w['scene_scope']['subjects'][0]['source_state_candidate']=None;w['jobs']=C.jobs(w['scene_scope']);r['jobs']=D.roster(w);p['jobs'][0]['job']=w['jobs'][0]['job_id']
                else:p['jobs'][0]['new_design_required']=False
                with self.subTest(label=label):self.assertRaises(ValueError,D.recipe,w,wp,r,rp,p,refs)
    def test_private_scope_before_source(self):
        c=NS(m=NS(d={'artifacts':{'x':dict(kind=D.REQUEST,draft=False,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
        with patch.object(D.MA,'active',side_effect=D.MA.Refused('no signed scope')),patch.object(D.PC,'exact') as read,patch.object(D.TREE,'selected_tree') as tree:
            self.assertEqual(D.gate(c)[0]['verdict'],'NEEDS REVIEW')
            for mode in D.MODES:
                with self.assertRaises(ValueError):D.stage_metadata(None,None,None,[],[],None,{},mode=mode,approved_media=True)
            with self.assertRaises(ValueError):D.dispatch(None,None,{},[],[])
            read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
