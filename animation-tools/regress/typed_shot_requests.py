"""Scoped typed shots and exposures. Temporary text/JSON and declarations only.

The factory's synthetic reader and metric fixture issues no signature, real
source grant, private approval, picture or sound. No workers run.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_plan_bindings as T
from studio import typed_shot_requests as R, project_factory as PF

DS, DG, RUN, PC = R.DS, R.DG, R.RUN, R.PC
W, F = T.W, T.F


def prepare(h,project,scope,orders):
    return DS.prepare(project,h,orders,W.sha(PF.canon(orders)),scope=(PC.canon(scope),PC.digest(scope)))


def successor(h,project,scope,requests):
    doc = DG.extend(project,requests,h)['project']
    s = dict(scope,project_sha256=PC.digest(doc),auxiliary=[*scope['auxiliary'],*[q['id'] for q in requests]])
    return doc,s


def fixture(test,story=F.A):
    h,p,s,d,pins = T.fixture(test,story)
    result = T.B.advance(p,h,d,pins,scope=s)
    project,scope = result['project'],result['scope']
    orders = F.load(F.load(dict(path=h/'setup-entry-report.json'))['outputs']['department-orders.json'])
    setup = prepare(h,project,scope,orders)
    prior = [q for q in setup['bundle']['requests'] if q['mode'] in R.PRIOR]
    test.assertEqual(len(prior),2*len(story))
    private = []
    for scene,row in zip(setup['scenes'],scope[T.B.FIELD]):
        detail = scene['shot_setup']
        test.assertFalse(detail['execution_authorized'] or detail['media_authorized'] or detail['production_release'])
        test.assertIn(R.KIND,detail['holds'])
        test.assertIsNone(scene['roles']['shots']['proposal'])
        test.assertIsNone(scene['roles']['exposure']['proposal'])
        q, = detail['private_requests']
        test.assertEqual(q['mode'],RUN.SCENE_LOCAL_AUDIO_INTENT_MODE)
        test.assertEqual(q['inputs'],[row['runtime_plan'],d['audio_intent']['pin']['id']])
        test.assertNotIn(q,setup['bundle']['requests'])
        private.append(q)
    return h,project,scope,orders,prior,private


class Tests(unittest.TestCase):
    def test_exact_scene_cuts_and_implicit_cli_resume(self):
        h,p,s,orders,prior,private = fixture(self)
        current,sc = successor(h,p,s,[*prior,*private])
        self.assertTrue(all(RUN.media_stage(st) for st in current['stages'][-len(private):]))
        setup = prepare(h,current,sc,orders)
        self.assertFalse(setup['execution_authorized'] or setup['media_authorized'] or setup['production_ready'])
        requests = [q for q in setup['bundle']['requests'] if q['mode'] in (R.SHOT,R.EXPOSURE)]
        self.assertEqual([q['mode'] for q in requests],[R.SHOT,R.EXPOSURE]*len(private))
        doc,saved = successor(h,current,sc,requests)
        by,_,_,_,selected,guards = PC.project_structure(doc,RUN.PL.POLICY,ROOT,h)
        for local,scene,audio,order in zip(s[T.B.FIELD],setup['scenes'],private,orders['scenes']):
            setup_info = scene['shot_setup']
            self.assertFalse(setup_info['holds'] or setup_info['private_requests'])
            self.assertEqual(setup_info['local_audio_stage'],audio['id'])
            self.assertEqual(scene['frame_scopes'],list(DS.frame_scopes(order)))
            self.assertEqual({f['fps'] for f in scene['frame_scopes']},{24,48,60})
            shot,xs = [scene['roles'][k]['proposal'] for k in R.SLOTS]
            self.assertEqual(shot['inputs'],[local['plan'],local['stage'],local['motion'],audio['id']])
            self.assertEqual(xs['inputs'],[local['motion'],shot['id'],local['plan']])
            for q in (shot,xs):
                sid = q['id']
                self.assertTrue(q['params']['scoped'])
                self.assertNotIn('inputs',by[sid])
                self.assertFalse(guards[sid] or RUN.media_stage(by[sid]) or by[sid].get('diagnostic'))
                self.assertEqual(list(selected[sid]),q['inputs'])
        replay = prepare(h,doc,saved,orders)
        self.assertFalse([q for q in replay['bundle']['requests'] if q['mode'] in (R.SHOT,R.EXPOSURE)])
        for scene in replay['scenes']:
            for k in R.SLOTS:
                self.assertEqual(scene['roles'][k]['status'],'DECLARED_NOT_APPROVED')
        for kind in (R.SHOT,R.EXPOSURE):
            altered = deepcopy(doc)
            first,second = [next(st for st in altered['stages'] if st['id']==q['id'])
                            for q in requests if q['mode']==kind]
            first['needs'][-1] = second['needs'][-1]
            with self.subTest(swapped=kind),self.assertRaises(ValueError):
                prepare(h,altered,dict(saved,project_sha256=PC.digest(altered)),orders)

    def test_reject_alias_and_missing_predecessors(self):
        h,p,s,orders,prior,private = fixture(self,[('hangar','Mika'),('quarry','Ali')])
        doc,scope = successor(h,p,s,private)
        held = prepare(h,doc,scope,orders)
        for scene in held['scenes']:
            self.assertEqual(set(scene['shot_setup']['holds']),set(R.PRIOR))
            self.assertIsNone(scene['roles']['shots']['proposal'])
        swapped = deepcopy(private)
        for key in ('inputs','needs'):
            swapped[0][key],swapped[1][key]=swapped[1][key],swapped[0][key]
        doc,scope = successor(h,p,s,[*prior,*swapped])
        with self.assertRaises(ValueError):
            prepare(h,doc,scope,orders)
        extra = dict(private[0],id='repeat-local',params=dict(output_id='repeat-local'))
        doc,scope = successor(h,p,s,[*prior,*private,extra])
        with self.assertRaises(ValueError):
            prepare(h,doc,scope,orders)
        partial,scope = successor(h,p,s,[*prior,private[0]])
        report = prepare(h,partial,scope,orders)
        first,second = report['scenes']
        self.assertEqual(first['roles']['shots']['proposal']['inputs'][-1],private[0]['id'])
        self.assertIsNone(second['roles']['shots']['proposal'])
        self.assertEqual(second['shot_setup']['private_requests'],[private[1]])
        q = deepcopy(first['roles']['shots']['proposal'])
        q['inputs'][-1] = private[0]['inputs'][-1]
        q['needs'][-1] = private[0]['needs'][-1]
        bad,sc = successor(h,partial,scope,[q])
        with self.assertRaises(ValueError):
            prepare(h,bad,sc,orders)

    def test_timing_and_unsupported_speech_or_turn(self):
        h,p,s,orders,prior,private = fixture(self)
        doc,scope = successor(h,p,s,[*prior,*private])
        for key in ('native_range','editorial_native_range','exports'):
            changed = deepcopy(orders)
            cut = changed['scenes'][1]['shots'][0]
            if key=='exports':cut[key]['60'][1]+=1
            else:cut[key][0]+=1
            changed['orders_sha256']=DS.X.sha({k:v for k,v in changed.items() if k!='orders_sha256'})
            with self.subTest(key=key),self.assertRaises(ValueError):
                prepare(h,doc,scope,changed)
        graph = PC.project_structure(doc,RUN.PL.POLICY,ROOT,h)
        _,_,assembly = T.B._original(doc,h,graph,scope)
        plan = assembly['scenes'][0]['plan']
        intent = W.exact_json(Path(graph[1]['src-audio-intent'][0]['path']).read_bytes(),'fixture intent')
        self.assertFalse(R._holds(plan,intent))
        self.assertIn('reviewed-narration-timing',R._holds(plan,dict(intent,narration='spoken')))
        self.assertIn('source-speech',R._holds(plan,dict(intent,source_speech='silent_source')))
        turned = deepcopy(plan)
        turned['actions'][0]['verb']='turn'
        turned['plan_sha256']=DS.X.sha({k:v for k,v in turned.items() if k!='plan_sha256'})
        self.assertIn(R.DW.TURN_AUTHORITY,R._holds(turned,intent))


if __name__=='__main__':
    unittest.main(verbosity=2)
