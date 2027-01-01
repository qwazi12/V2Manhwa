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
    def test_actual_registered_route_and_receipt(self):
        from studio import run as RUN,department_graph as DG,gateset as GS,policy as POL,scene_runtime_receipts as REC,studio_app as APP
        import tempfile
        with tempfile.TemporaryDirectory() as temp:
            h=Path(temp).resolve()
            tools=[dict(id=k,kind=k,files=[str(h/(k+'.json'))]) for k in D.TOOL]
            wi=dict(id='work',run=['{py}',C.WORKER,C.WORK],inputs=['source'],makes=[C.declaration(C.WORK,'work')])
            toolids=[RUN.stage_artifact_ids(x,h)[0] for x in tools]
            rq=dict(id='request',run=['{py}',D.WORKER,D.REQUEST],needs=['work',*[x['id'] for x in tools]],inputs=['work',*toolids],makes=[D.declaration(D.REQUEST,'request')])
            crop=dict(id='crop',kind='panel',files=[str(h/'one.png'),str(h/'two.png')]);cs=RUN.stage_artifact_ids(crop,h)
            js=dict(id='jobs',run=['{py}',D.WORKER,D.JOBS],needs=['request','crop'],inputs=['request',*cs],makes=[D.declaration(D.JOBS,'jobs')])
            self.assertTrue(RUN.chapter_design_inputs(rq,[wi,*tools],rq['inputs'],h));self.assertTrue(RUN.chapter_design_inputs(js,[rq,crop],js['inputs'],h))
            for bad in (dict(wi,diagnostic=True),dict(wi,run=['{py}','fake.py','fake'])):
                self.assertRaises(ValueError,RUN.chapter_design_inputs,rq,[bad,*tools],rq['inputs'],h)
            for st,ks in ((rq,[C.WORK,*D.TOOL]),(js,[D.REQUEST,'panel','panel'])):
                mode=st['run'][2];o=st['makes'][0]
                self.assertEqual(RUN.coordinator_mode(st),mode);self.assertEqual(RUN.coordinator_execution(mode),'in-process-metadata');self.assertTrue(RUN.media_stage(st));self.assertEqual(DG.declaration(mode,st['id'],{'output_id':o['id']}),(D.WORKER,'character-design',[o]))
                self.assertEqual(D.MA.roster({'stages':[st]},[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],mode)
                with patch.object(D.TREE,'selected_tree',side_effect=AssertionError('private read before authorization')) as read:
                    with self.assertRaisesRegex(ValueError,'code-only'):RUN.coordinator_call(mode,None,{},st['inputs'],[],None,declared=o)
                    with self.assertRaises(ValueError):RUN.coordinator_call(mode,None,{},st['inputs'],[],None,declared=o,approved_media=True)
                    with self.assertRaisesRegex(ValueError,'canonical chapter source/cast ancestry'):APP.verify_data_graph({'stages':[st]})
                    read.assert_not_called()
                ps=[pin(i,k) for i,k in zip(st['inputs'],ks)];gs=[pin('src:'+D.WORKER,'code'),pin('src:studio/scene_runtime_receipts.py','code')];A={x['id']:dict(x,draft=False) for x in ps+gs};r={i:(h/i,a) for i,a in A.items()};b=b'inert metadata'
                w=REC.build(mode,False,o,b,r,[x['id'] for x in ps],[x['id'] for x in gs]);files={o['path']:{'sha256':W.sha(b),'bytes':len(b)}}
                self.assertTrue(REC.matches(st,w,files,w['selected'],w['guards'],A))
                for key in ('source','guard','release'):
                    bad=copy.deepcopy(w)
                    if key=='source':bad['selected'][0]['sha256']='f'*64
                    elif key=='guard':bad['guards'].pop()
                    else:bad['production_release']=True
                    self.assertFalse(REC.matches(st,bad,files,w['selected'],w['guards'],A))
            fn,code=GS.routed(D.REQUEST,'chapter-scene-design-request');self.assertIs(fn,D.gate);self.assertIn(D.WORKER,code);self.assertTrue(all((ROOT/f).is_file() for f in code))
            self.assertEqual(POL.POLICY['human'][D.OWNER],'owner');self.assertEqual(POL.POLICY['human'][D.REVIEW],'reviewer');self.assertIn(D.AD.AUTH_GATE,POL.POLICY['gates'][D.DD.JOB_KIND])
    def test_private_scope_before_source(self):
        c=NS(m=NS(d={'artifacts':{'x':dict(kind=D.REQUEST,draft=False,version=1,fp='a'*64,sha256='b'*64)}}),id='x')
        with patch.object(D.MA,'active',side_effect=D.MA.Refused('no signed scope')),patch.object(D.PC,'exact') as read,patch.object(D.TREE,'selected_tree') as tree:
            self.assertEqual(D.gate(c)[0]['verdict'],'NEEDS REVIEW')
            for mode in D.MODES:
                with self.assertRaises(ValueError):D.stage_metadata(None,None,None,[],[],None,{},mode=mode,approved_media=True)
            with self.assertRaises(ValueError):D.dispatch(None,None,{},[],[])
            read.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
