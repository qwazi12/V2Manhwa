"""Pure data controls for source-phone/head-exposure attachment. No media."""
import copy,sys,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from finish import speech_mouth_work as MW, speech_performance as SP,performance_work_orders as PO


def fixture(actor='clerk',expr='relief',view='front'):
    p=dict(phone='HH',word=0,viseme='C',samples=[200,600]);q=dict(phone='AH0',word=0,viseme='AI',samples=[600,1800])
    e=dict(event='source-event',actor=actor,unit='unit',action='speak',shot='s01',source={'quote':'says Hello'},phones=[p,q])
    rows=[dict(i=i,sample=i*200,actor=actor,event=e['event'],phone=p if 1<=i<3 else q,viseme='C' if 1<=i<3 else 'AI') for i in range(1,9)]
    pins={k:'a'*64 for k in ('plan','stage','motion')};clock={'hz':[240,1],'samples_n':21}
    speech=dict(format=SP.RULES,authority='DIAGNOSTIC_ORIGINAL_DIEGETIC_MOUTH_REQUESTS_ONLY',production_eligible=False,audio_authorized=False,events=[e],tracks={e['event']:rows},holds=[],treatment={'mode':'diegetic_dialogue'},inputs={k:{'sha256':v} for k,v in pins.items()},**clock)
    perf=dict(pins=pins,tracks={actor:[dict(i=i,present=True,geometry={'view':view},expression_role=expr) for i in range(21)]},**clock)
    cam={'native':'mock measured camera'};uses=[dict(rate=24,frame=0),dict(rate=48,frame=0),dict(rate=60,frame=0)]
    scope={'ranges':[{'shot':'s01','i':[0,20]}]}
    guide=dict(clock=clock,scope=scope,frames=[dict(shot='s01',i=0,camera=cam,physical_actors={actor:{'present':True}},uses=uses)])
    j=dict(shot='s01',i=0,actor=actor,role='head',part='head',side='C',destination=['s01',0,actor,'head'],camera_sha256=PO.digest(cam),expression={'role':expr},pack={'id':'candidate-pack'},reference_assets={expr:{'id':'expression-'+actor,'sha256':'b'*64}},performance_pose_sha256='c'*64,geometry={'bone':['neck','head']},uses=uses)
    j['id']=PO.digest(j)
    work=dict(format=PO.FORMAT,production_eligible=False,art_approved=False,provider_authorized=False,scope=scope,performance_sha256=PO.digest(perf),guide_sha256=PO.digest(guide),jobs=[j])
    return speech,work,perf,guide

class Tests(unittest.TestCase):
    def test_exact_export_intersection_no_generic_fallback(self):
        for a,x,v in [('clerk','relief','front'),('driver','fear','side/threequarter')]:
            d=MW.derive(*fixture(a,x,v));self.assertEqual(len(d['jobs']),1);j=d['jobs'][0];self.assertEqual(j['destination'],['s01',0,a,'head']);self.assertIsNone(j['exact_native_phone']) # starts after frame instant
            self.assertEqual({z['viseme'] for z in j['required_components']},{'C','AI'});self.assertTrue(all(z['component_ref'] is None and z['local_geometry'] is None and z['actor']==a and z['expression']==x for z in j['required_components']))
            self.assertEqual([z['sample_interval'] for z in j['export_intersections']],[[0,2000],[0,1000],[0,800]])
            self.assertFalse(d['art_approved']);self.assertTrue(j['production_blocking']);self.assertTrue(all((z['required_role'] is None)==(v=='side/threequarter') for z in j['required_components']))
    def test_signed_source_clock_into_explicit_mock_head_geometry(self):
        # Actual independent disposable source/speaker review; no native
        # body solve for speak exists, so only synthetic head data is used.
        import importlib.util
        spec=importlib.util.spec_from_file_location('speech_source_fixture',R/'regress/speech_performance.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);Source=module.Tests
        Source.setUpClass()
        f=Source('test_actual_source_diagnostic');f.setUp()
        try:
            f.build(f.diegetic,'diegetic_dialogue');s=SP.derive_registered(f.m,['plan-accepted','stage','motion','intent','nset'])
            _,w,p,g=fixture();p['pins']={k:s['inputs'][k]['sha256'] for k in ('plan','stage','motion')};p['samples_n']=s['samples_n'];g['clock']['samples_n']=s['samples_n']
            p['tracks']['clerk']=[dict(i=i,present=True,geometry={'view':'front'},expression_role='relief') for i in range(s['samples_n'])]
            e=s['events'][0];i=e['samples'][0]//200;sid=e['shot'];j=w['jobs'][0];fr=g['frames'][0]
            use=[dict(rate=r,frame=i*200*r//48000) for r in (24,48,60)]
            fr.update(shot=sid,i=i,uses=use);j.update(shot=sid,i=i,uses=use,destination=[sid,i,'clerk','head']);j['id']=PO.digest({k:v for k,v in j.items() if k!='id'})
            w.update(performance_sha256=PO.digest(p),guide_sha256=PO.digest(g));d=MW.derive(s,w,p,g)
            job=d['jobs'][0];self.assertEqual(job['event'],e['event']);self.assertEqual(job['exact_native_phone']['sample'],12000);self.assertEqual(job['required_components'][0]['viseme'],'C');self.assertTrue(job['production_blocking'])
            self.assertTrue(any(x.get('uncovered_sample_ranges') for x in d['holds']))
        finally:f.doCleanups();Source.tearDownClass()
    def test_narrator_never_mouth(self):
        s,w,p,g=fixture();s.update(treatment={'mode':'narrator_only'},authority='NARRATOR_ONLY_NO_LIP_SYNC',tracks={});self.assertFalse(MW.derive(s,w,p,g)['jobs']);s['tracks']={'forged':[]}
        with self.assertRaises(ValueError):MW.derive(s,w,p,g)
    def test_wrong_source_phone_head_and_camera(self):
        for alter in (lambda s,w,p,g:s['inputs']['plan'].update(sha256='f'*64),lambda s,w,p,g:s['tracks']['source-event'][0].update(viseme='O'),lambda s,w,p,g:w['jobs'][0].update(actor='foreign'),lambda s,w,p,g:g['frames'][0]['camera'].update(native='foreign'),lambda s,w,p,g:w['jobs'].append(w['jobs'][0])):
            args=fixture();alter(*args)
            with self.assertRaises(ValueError):MW.derive(*args)
    def test_missing_head_and_narrator_head(self):
        s,w,p,g=fixture();w['jobs']=[];r=MW.derive(s,w,p,g);self.assertFalse(r['jobs']);self.assertIn('missing exact present actor',r['holds'][0]['reason'])
        s,w,p,g=fixture();p['tracks']['clerk'][0]['mouth_policy']='NO_DIEGETIC_LIP_SYNC_KEEP_SOURCE_EXPRESSION';w['performance_sha256']=PO.digest(p)
        with self.assertRaises(ValueError):MW.derive(s,w,p,g)
if __name__=='__main__':unittest.main(verbosity=2)
