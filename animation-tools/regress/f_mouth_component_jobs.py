"""Actual source-role derivation fixtures with no image/audio/signature acquisition."""
import sys,copy,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'regress')]
from finish import mouth_source_requirements as MS,mouth_calibration as MC,production_cels as PC,speech_performance as SP
from assets import component_jobs as CJ,design_returns as DR,component_catalog as CC,design_dispatch as DD
from studio import run as RUN,department_graph as DG,studio_app as APP,media_authority as MA,production_contract as PR
from assets import historical_character_archive as HA
from f_component_jobs import data,pin
import policy,gateset

class Tests(unittest.TestCase):
    def source(self):
        actor='actor-test';other='other'
        p={'characters':[{'id':actor},{'id':other}]}
        e=dict(event='event-a',actor=actor,action='act',unit='unit',shot='shot',source={'quote':'hi'},frame_window=[0,24],phones=[dict(viseme='AI'),dict(viseme='AI'),dict(viseme='O')])
        t=dict(mode='diegetic_dialogue',events=[{k:v for k,v in e.items() if k!='phones'}])
        state={'people':{actor:{'expression':'at rest','present':True},other:{'expression':'at rest','present':True}}}
        view=SimpleNamespace(state_at=lambda f:state,order=[],after={},T={})
        return p,t,[e],view
    def req(self):
        p,t,e,v=self.source();d=MS.requirements(p,t,e,view=v)
        return dict(format=MS.RULES,inputs={},review_sha256='a'*64,requirements=d,provider_authorized=False,art_approved=False,production_release=False)
    def fixture(self):
        S,K,D,O,A,I,pins,refs=data()
        S['views']={v:{'yaw':a} for v,a in [('front',0),('side',90),('threequarter',45),('back',180)]}
        pins['mouth_source']=pin('mouth',MS.KIND)
        return S,K,D,O,A,I,pins,refs
    def test_all_needed_source_roles_reusable(self):
        d=self.req();self.assertEqual(len(d['requirements']['actors']['actor-test']),6);self.assertFalse(d['requirements']['actors']['other'])
        result=CJ.recipe(*self.fixture(),mouth=d)
        z=[j for j in result['jobs'] if j['role'].startswith('mouth:')];self.assertEqual(len(z),6)
        self.assertEqual({j['view'] for j in z},set(MS.VIEWS));self.assertEqual({j['side'] for j in z},{'C'})
        self.assertEqual({j['component']['mouth']['viseme'] for j in z},{'AI','O'})
        self.assertTrue(all(j['component']['material']['palette_key']=='head' and len(j['component']['source_roles'])==2 and j['component']['geometry']['frame']=='head' and DR.draws(j)['side']=='C' for j in z))
        self.assertFalse(result['provider_authorized']);self.assertFalse(result['art_approved'])
    def test_omitted_or_wrong_speaker_and_narrator(self):
        p,t,e,v=self.source()
        with self.assertRaises(ValueError):MS.requirements(p,t,[],view=v)
        e[0]['actor']='other'
        with self.assertRaises(ValueError):MS.requirements(p,t,e,view=v)
        t['mode']='narrator_only'
        with self.assertRaises(ValueError):MS.requirements(p,t,e,view=v)
        d=MS.requirements(p,t,[],view=v);self.assertFalse(any(d['actors'].values()))
    def test_missing_source_view_expression_or_role_ref(self):
        for fault in ('yaw','expression','wrong-view','wrong-viseme','wrong-reference'):
            a=self.fixture();d=self.req();S,K,D,O,A,I,pins,refs=a
            if fault=='yaw':S['views'].pop('side')
            elif fault=='expression':d['requirements']['actors']['actor-test'][0]['expression']='missing';d['requirements']['actors']['actor-test'][0]['role']='mouth:'+d['requirements']['actors']['actor-test'][0]['view']+':missing:'+d['requirements']['actors']['actor-test'][0]['viseme']
            elif fault=='wrong-view':d['requirements']['actors']['actor-test'][0]['view']='back'
            elif fault=='wrong-viseme':d['requirements']['actors']['actor-test'][0]['viseme']='unknown'
            else:refs.pop()
            with self.assertRaises(ValueError):CJ.recipe(*a,mouth=d)
    def test_actual_catalog_keeps_mouth_as_distinct_candidate_role(self):
        S,K,D,O,A,I,pins,refs=self.fixture();jobs=CJ.recipe(S,K,D,O,A,I,pins,refs,mouth=self.req())
        pp=dict(pins,jobs=pin('jobs',DD.JOB_KIND),pack=pin('pack',DR.PACK_KIND));items=[];obs=[]
        for n,j in enumerate(jobs['jobs']):
            raw=pin('raw-'+str(n),DD.RAW_KIND,sha=f'{n+1000:064x}');pix=f'{n+2000:064x}'
            items.append(dict(job=j['id'],subject=j['subject'],role=j['role'],state=j['state'],raw=raw,measurement=dict(sha256=raw['sha256'],decoded_pixel_sha256=pix,canvas=j['canvas'],channels=4,visible_pixels=100)))
            obs.append(dict(job=j['id'],raw=raw,role=j['role'],side=j['side'],view=j['view'],decoded_pixel_sha256=pix,anchor_xy=[10,10],reason='inert observed source role fixture',source_roles=j['component']['source_roles']))
        pack=dict(format=DR.PACK_FORMAT,job_set=pp['jobs'],items=items,art_approved=False);o=dict(format=CC.OBS,pack=pp['pack'],job_set=pp['jobs'],items=obs)
        d=CC.recipe(jobs,pack,o,S,K,D,pp);mouth=[x for x in d['multiview']['entries'] if x['role'].startswith('mouth:')]
        self.assertEqual(len(mouth),6);self.assertEqual(len(d['base_catalog']['body']),len(K['parts']));self.assertFalse(d['art_approved'])
        jobs['component_basis']['mouth_source']['roles'].pop()
        with self.assertRaises(ValueError):CC.recipe(jobs,pack,o,S,K,D,pp)
    def test_raw_local_calibration_requires_independent_scope(self):
        a={'sha256':'a'*64};x={'decoded_pixel_sha256':'b'*64}
        with patch('studio.art_terminal_verifier.signed',side_effect=ValueError('no independent review')):
            with self.assertRaises(PC.Hold):MC.raw_measurement(None,a,'mouth:front:neutral:AI','front',x)
        d=dict(role='mouth:front:neutral:AI',view='front',component_sha256='b'*64,decoded_pixel_sha256='b'*64,landmarks={},mouth_plane={},observation='fixture only')
        with patch('studio.art_terminal_verifier.signed',return_value={'evidence':[dict(rule=MC.RAW_REVIEW,verdict='PASS',observed='fixture',measurement=d)]}):
            with self.assertRaises(ValueError):MC.raw_measurement(None,a,d['role'],'front',x)
        with patch.object(MA,'active',side_effect=MA.Refused('missing')),patch.object(HA,'require_read_scope') as old:
            with self.assertRaises(PC.Hold):MC.authorization(None,None,id='x')
            old.assert_not_called()
    def test_native_profile_and_private_routes(self):
        for mode,src,key in (('native-generated','typed-text','component-art-jobs@a'),('native-reuse','chapter-package','historical-component-geometry@a')):
            q=PR.requirements(src,'spoken',['a'],[24,48,60],character_mode=mode)
            self.assertIn('mouth-source-requirements',q[key].direct);self.assertEqual(q['mouth-source-requirements'].direct,('plan','audio-intent','narration'))
            self.assertEqual(q['mouth-calibration'].workers,(MC.WORKER,))
        for mod,n in ((MS,3),(MC,4)):
            worker,dept,out=DG.declaration(mod.KIND,'s',dict(output_id='id'));st=dict(id='s',run=['{py}',worker,mod.KIND],makes=out,inputs=list(map(str,range(n))),department=dept)
            self.assertEqual(RUN.coordinator_mode(st),mod.KIND);self.assertTrue(RUN.media_stage(st));self.assertIn(mod.KIND,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(mod.KIND,gateset.ROUTES)
            with self.assertRaises(APP.Held):APP.verify_data_graph({'stages':[st]})
        self.assertEqual(policy.POLICY['human'][MC.RAW_REVIEW],'reviewer')
if __name__=='__main__':unittest.main()
