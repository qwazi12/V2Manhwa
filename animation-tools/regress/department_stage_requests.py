"""Only temporary JSON/text, the actual entry, and closed graph declarations."""
import copy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from motion import worker as W
from plan import schema as X
from regress import character_setup as F
from studio import department_stage_requests as DS, department_graph as DG
from studio import project_factory as PF, studio_app as APP

PROFILE = dict(audio_mode='wordless',sound_mode='procedural',character_mode='native-generated',
               render_mode='ordinary-prop',environment_mode='native-generated')


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare

    def fixture(self, scenes):
        home = self.home()
        spec,_ = F.fixture(home,scenes)
        f = spec['factory']
        profile = F.load(f['typed_scene_design_profile'])
        f['typed_scene_design_profile'] = F.ref(home,'choices-profile.json',dict(profile,production=PROFILE))
        report,args = self.prepare(home,spec)
        _,project,current = APP.prepared(*args)
        orders = F.load(report['outputs']['department-orders.json'])
        pin = current['department_orders_sha256']
        setup = DS.prepare(project,home,orders,pin)
        self.assertEqual(report['department_stage_setup'],setup)
        self.assertFalse(setup['execution_authorized'] or setup['media_authorized'] or setup['provider_authorized']
                         or setup['production_ready'] or setup['production_release'])
        self.assertEqual(setup['bundle']['requests'],[])
        return home,project,orders,pin,setup

    def test_resealed_report_cannot_add_executable_requests(self):
        home=self.home()
        spec,_=F.fixture(home,F.B)
        f=spec['factory']
        profile=F.load(f['typed_scene_design_profile'])
        f['typed_scene_design_profile']=F.ref(home,'choices-profile.json',dict(profile,production=PROFILE))
        report,args=self.prepare(home,spec)
        report['department_stage_setup']['execution_authorized']=True
        ref=F.ref(home,'altered.json',report)
        with self.assertRaisesRegex(ValueError,'department stage setup differs'):
            APP.prepared(*args[:2],ref['path'],ref['sha256'])

    def test_ordinary_front_door_and_local_change(self):
        prior = []
        for story in (F.A,F.B,[F.A[0],('workshop','Mara')]):
            home,project,orders,pin,setup = self.fixture(story)
            self.assertEqual(len(setup['scenes']),len(story))
            fingerprints = []
            for scene, report in zip(orders['scenes'],setup['scenes']):
                actual = report['roles']
                self.assertEqual(set(actual),{r['role'] for r in scene['orders']})
                self.assertTrue(report['manual_stage_types'])
                self.assertFalse(any(r['department']=='character-design' for r in actual.values()))
                self.assertIn('reader-roster',actual['reader-work-orders']['missing'])
                self.assertEqual(actual['reader-roster']['status'],'EVIDENCE_REQUIRED')
                self.assertIn('reader-reveal-register',actual['reading-comparison']['missing'])
                self.assertEqual(actual['typed-story-scene-join']['status'],'DIAGNOSTIC_DECLARATION_ONLY')
                self.assertEqual(actual['camera']['guards'],['articulation@'+a for a in scene['actors']])
                self.assertTrue(all(r['proposal'] is None for r in actual.values()))
                self.assertTrue(setup['checks']['camera'])
                fingerprints.append({name:r['order_sha256'] for name,r in actual.items()})
            prior.append(fingerprints)
        self.assertEqual(prior[0][0],prior[2][0])
        self.assertNotEqual(prior[0][1],prior[2][1])

    def test_missing_source_and_typed_tail_are_closed_graph_requests(self):
        home,p,orders,pin,_ = self.fixture(F.B)
        # Preserve every original pinned root. No arbitrary role bindings or
        # replacement inputs are provided to the automatic setup.
        base = dict(name=p['name'],fps=p['fps'],stages=[s for s in p['stages'] if 'files' in s])
        with self.assertRaisesRegex(ValueError,'typed audio source/check'):
            DS.prepare(base,home,orders,pin)
        base = dict(base,source=p['source'],stages=[s for s in p['stages']
                    if 'files' in s or s['id']=='typed-audio-intent-check'])
        setup = DS.prepare(base,home,orders,pin)
        requests = setup['bundle']['requests']
        self.assertEqual([q['mode'] for q in requests],['normalize-source'])
        self.assertEqual(requests[0]['inputs'],['src:source.txt'])
        self.assertEqual(requests[0]['needs'],['src-story'])
        self.assertEqual(requests[0]['id'],'auto-source-normalized')
        graph = DG.extend(base,requests,home)['project']
        self.assertEqual(APP.RUN.coordinator_mode(graph['stages'][-1]),'normalize-source')
        self.assertFalse(APP.RUN.media_stage(graph['stages'][-1]))
        expected = list(DS.TYPED[:-1])+['department-work-roster']
        stripped = dict(p,stages=[s for s in p['stages'] if s['id'] not in expected])
        setup = DS.prepare(stripped,home,orders,pin)
        requests = setup['bundle']['requests']
        self.assertEqual([q['mode'] for q in requests],expected)
        graph = DG.extend(stripped,requests,home)['project']
        APP.verify_data_graph(graph)
        tail = graph['stages'][-len(expected):]
        self.assertEqual([APP.RUN.coordinator_mode(s) for s in tail],expected)
        self.assertTrue(all(s['diagnostic'] and not APP.RUN.media_stage(s) for s in tail))
        self.assertEqual(DS.prepare(graph,home,orders,pin)['bundle']['requests'],[])

    def test_dynamic_metadata_scopes_all_frames_without_execution(self):
        _,_,orders,_,setup = self.fixture(F.B)
        scene = orders['scenes'][0]
        role = 'ordinary-prop-actor-frame-semantics'
        row = next(r for r in scene['orders'] if r['role']==role)
        work = setup['scenes'][0]['roles'][role]
        self.assertIsNone(work['proposal'])
        self.assertIn('ordinary-prop-scene-frame-proof',work['missing'])
        docs = list(DS.frame_orders(row,scene))
        self.assertEqual(len(docs),work['frame_count'])
        self.assertEqual(len(set(d['output']['id'] for d in docs)),len(docs))
        for rate in (24,48,60):
            outputs = [d['output'] for d in docs if d['output']['fps']==rate]
            ticks = list(range(0,scene['clock']['native_samples']-1,240//rate))
            self.assertEqual([o['frames'] for o in outputs],[[i,i+1] for i in ticks])
            self.assertEqual([o['frame'] for o in outputs],list(range(len(ticks))))
        bad=copy.deepcopy(scene)
        bad['shots'][0]['exports']['48'][1] -= 1
        with self.assertRaisesRegex(ValueError,'local clock'):
            list(DS.frame_orders(row,bad))

    def test_freshly_resealed_missing_guard_and_foreign_profile_block(self):
        home,p,orders,pin,_ = self.fixture(F.B)
        broken=copy.deepcopy(orders)
        scene=broken['scenes'][0]
        next(r for r in scene['orders'] if r['role']=='camera')['dependencies']['guards']=[]
        broken['orders_sha256']=X.sha({k:v for k,v in broken.items() if k!='orders_sha256'})
        with self.assertRaisesRegex(ValueError,'frozen factory'):
            DS.prepare(p,home,broken,pin)
        with self.assertRaisesRegex(ValueError,'guards'):
            DS.prepare(p,home,broken,W.sha(PF.canon(broken)))
        with self.assertRaisesRegex(ValueError,'delivery profile'):
            DS.prepare(dict(p,fps=[24]),home,orders,pin)
        bad=copy.deepcopy(p)
        read=next(s for s in bad['stages'] if s['id']=='reading-normalization')
        read['inputs'].remove('src:attest.json')
        read['needs'].remove('src-reader-attestations')
        with self.assertRaisesRegex(ValueError,'independent evidence'):
            DS.prepare(bad,home,orders,pin)
        F.ref(home,'first.json',dict(unrelated=True))
        with self.assertRaisesRegex(ValueError,'changed current reader'):
            DS.prepare(p,home,orders,pin)


if __name__=='__main__':
    unittest.main()
