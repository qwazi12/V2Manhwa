"""Unsigned one-world metadata only. No production witness or media is supplied."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_metadata_fixture as F
from regress.source_fixture_helpers import pin
from studio import typed_scene_evidence as E

MW,RT,W,SM = E.MW,E.RT,E.W,E.LM.SM


def doc(i,k,value,*,ascii=True):
    return pin(i,k,W.sha(W.canon(value,ascii=ascii)+b'\n'))


def fixture(k):
    """Real story and job compilers, inert test-only intrinsic and runtime records."""
    text,source,reading = F.source(k,single=True)
    work,wp,actor,ap,prop,pp = F.fixture(text,source,reading)
    sp = doc('story-source','story-source',source,ascii=False)
    dp = doc('story-reading','story-reading',reading,ascii=False)
    work.update(normalized=sp,reading=dp)
    intrinsic = MW.I.combine(work,wp,actor,ap,prop,pp)
    metric = MW.compile(source,reading,sp,dp,work,wp,intrinsic,doc('intrinsic',MW.I.KIND,intrinsic))
    mp = doc('metric',MW.KIND,metric)
    job, = metric['scenes']
    plan = E.G.SA.compile(source,reading)['scenes'][0]['plan']
    returned = dict(format=RT.L.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',
        work=mp,source_event=metric['source_event'],physical_state_verified=False,
        physical_support_verified=False,production_release=False,
        proof=dict(scene=job['scene'],source_plan=plan,intent=RT.L.intent(metric,job)))
    projected = RT.source_plan(source,reading,metric,mp,returned,doc('layout',RT.L.RETURN,returned))
    runtime = dict(format=RT.rules(RT.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',
                   production_release=False,physical_state_verified=False,scope=projected)
    return [source,reading,metric,mp,runtime,doc('runtime',RT.PLAN,runtime),
            doc('ordinary','plan-2',plan),metric['source_event']]


def audio_fixture(data):
    source,reading,_,_,runtime,rp,*_ = data
    original = dict(format='audio-intent-1',narration='wordless',effects=True,reason='Unsigned JSON test only')
    op = doc('original','audio-intent',original)
    intent = E.I.scope(source,reading,runtime,rp,original,op)
    ip = doc('local',E.I.KIND,intent)
    refs = {k:SM.pin(k,pin(k,v)) for k,v in SM.BASE.items()}
    refs['audio_intent'] = SM.pin(ip['id'],ip)
    n = intent['local_samples'][1]
    details = dict(format=SM.FORMAT,version=SM.VERSION,
        authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',
        roles=deepcopy(refs),local_audio_scope=E.LM.LA.marker(intent),global_mix_authorized=False,
        clock=dict(sample_rate=48000,channels=2,samples_per_channel=n,rates=[24,48,60]),
        source_voice=None,voice_slots=[],cue_scope=[],pcm=dict(samples_per_channel=n,
        protected_samples=0,pcm_sha256=dict(effects='a'*64,mix='a'*64,voice='c'*64),peak=2))
    mix = E.LM.scope(intent,ip,details,refs)
    return [source,reading,runtime,rp,original,op,intent,ip,mix,refs]


class Tests(unittest.TestCase):
    def test_exact_source_plan_job_and_editorial_window(self):
        for k in (0,1):
            data = fixture(k)
            src,scene,projected,job = E._projection(*data)
            self.assertEqual(src['source_work'],data[3])
            self.assertEqual(scene['runtime'],data[5])
            self.assertEqual(scene['plan'],data[6])
            self.assertEqual(scene['canonical_location'],data[2]['scenes'][0]['canonical_location'])
            self.assertEqual(scene['source_events'],job['source_events'])
            self.assertEqual(scene['source_units'],projected['source_units'])
            self.assertNotIn('source_panels',scene)
            end = projected['global_frames'][1]
            self.assertEqual(scene['local_samples'],[0,end*2000])
            self.assertEqual(scene['exports'],{str(r):[0,end*r//24] for r in (24,48,60)})
        for fault in ('location','job','clock','units','duplicate','event','stale-plan','different-reading'):
            with self.subTest(fault=fault):
                q = deepcopy(data)
                metric = q[2]
                j = metric['scenes'][0]
                if fault=='location':
                    j['canonical_location'] += '-foreign'
                elif fault=='job':
                    j['scene_job_sha256'] = 'a'*64
                elif fault=='clock':
                    j['native_range'][1] += 1
                elif fault=='units':
                    j['source_units'] = []
                elif fault=='duplicate':
                    metric['scenes'].append(j)
                elif fault=='event':
                    q[-1] += '-other'
                elif fault=='stale-plan':
                    q[6]['sha256'] = 'c'*64
                else:
                    q[1] = F.source(0,single=True)[2]
                # Even a re-sealed metric cannot replace a fresh job projection.
                metric['work_sha256'] = E.G.X.sha({k:v for k,v in metric.items() if k!='work_sha256'})
                q[3] = doc('metric',MW.KIND,metric)
                q[4]['scope']['work'] = q[3]
                q[5] = doc('runtime',RT.PLAN,q[4])
                with self.assertRaises(ValueError):
                    E._projection(*q)

    def test_wordless_effects_scope_is_not_live_scene_evidence(self):
        args = audio_fixture(fixture(0))
        E._audio(*args)
        with self.assertRaises(E.G.MA.Refused):
            E.current(None,None,{},{},args[6],args[8])
        for fault in ('spoken','shift','wrong-intent','foreign-motion','release'):
            with self.subTest(fault=fault):
                q = deepcopy(args)
                if fault=='spoken':
                    q[4]['narration'] = 'spoken'
                elif fault=='shift':
                    q[6]['global_samples'][1] += 1
                elif fault=='wrong-intent':
                    q[7]['version'] += 1
                elif fault=='foreign-motion':
                    q[9]['motion']['id'] += '-other'
                else:
                    q[8]['production_release'] = True
                with self.assertRaises(ValueError):
                    E._audio(*q)


if __name__=='__main__':
    unittest.main(verbosity=2)
