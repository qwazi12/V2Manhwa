"""One-scene sound handoff, with unsigned test-only JSON clock stand-ins.

No media, workers, signatures or substitute verdicts. Clock matching alone
cannot provide a current record to the signed continuation.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_stems as F
from regress.source_fixture_helpers import pin

S,CS,PC = F.S,F.CS,F.PC


def fixture(test):
    h,p,scope,orders = F.fixture(test)
    graph = F.graph_for(p,h)
    record = S.record_bindings(p,h,graph,scope,orders)
    row, = scope[S.TP.FIELD]
    stems,effects,admit,pcm,master = p['stages'][-5:]
    test.assertEqual(record['local'],dict(scene=row['scene'],runtime_plan=row['runtime_plan'],
        plan=row['plan'],stage=row['stage'],motion=row['motion'],shot_plan=effects['inputs'][1],
        sound_plan=effects['inputs'][2],audio_intent=admit['inputs'][2],
        sound_stems=CS._package(stems['makes']),effects_master=effects['id']))
    test.assertEqual(record['global_roles'],dict(audio_admission=admit['id'],
                      audio_pcm=pcm['id'],audio_master=master['id']))
    test.assertFalse(record['can_execute'] or record['production_release'])
    test.assertNotIn('pins',record)
    return h,p,scope,orders,graph,record


def unsigned_clocks(graph,record,row):
    local,roles = record['local'],record['global_roles']
    pins = {o['id']:pin(o['id'],o['kind'],PC.digest(o['id']))
            for items in graph[1].values() for o in items}
    clocks = dict(global_native_range=row['native_range'],global_samples=[0,row['native_range'][1]*200])
    common = dict(**clocks,source=pins[graph[1]['source-normalization'][0]['id']],
        reading=pins[graph[1]['reading-normalization'][0]['id']],source_event='unsigned-test-only',
        source_scope_sha256='c'*64,join_sha256='d'*64,sample_rate=48000,channels=2,
        rates=[24,48,60],original_narrator=None,production_release=False)
    scene = dict(**clocks,scene=row['scene'],location=row['location'],
        source_plan_sha256=row['source_plan_sha256'],ordinary_plan=pins[local['plan']],
        native_motion=pins[local['motion']],local_audio_intent=pins[local['audio_intent']],
        local_effects_master=pins[local['effects_master']],effects=pins[local['sound_stems'][CS.EFFECTS]],
        local_samples=clocks['global_samples'],local_voice_included=False,tail_imported=False,
        gain=[1,1],resample=False,fade=False)
    admission = dict(**common,format=CS.A.RULES,actual_mix_verified=False,cuts=[],scenes=[scene],
        authority='CURRENT_APPROVED_WHOLE_SOURCE_EXACT_LOCAL_EFFECTS_AND_ORIGINAL_NARRATOR_ADMISSION_ONLY')
    master = dict(**common,format=CS.MIX.rules(CS.MIX.MASTER),actual_mix_verified=True,
        authority='CURRENT_APPROVED_GLOBAL_SCENE_PCM_AND_INDEPENDENT_LISTENING_ONLY_NO_MUX_OR_RELEASE',
        admission=pins[roles['audio_admission']],pcm=pins[roles['audio_pcm']],
        scene_clocks=[dict(**clocks,scene=row['scene'],effects_master=scene['local_effects_master'])])
    return pins,admission,master


class Tests(unittest.TestCase):
    def test_signed_continuation_refuses_declarations_alone_and_wrong_metadata(self):
        h,p,scope,orders,graph,record = fixture(self)
        with self.assertRaisesRegex(ValueError,'signed typed sound scope'):
            S.current_record(None,p,h,PC.digest(p),[],graph,scope,orders)
        partial = dict(p,stages=p['stages'][:-1])
        with self.assertRaisesRegex(ValueError,'complete native sound declarations'):
            S.record_bindings(partial,h,F.graph_for(partial,h),F.repin(partial,scope),orders)
        row, = scope[S.TP.FIELD]
        pins,a,m = unsigned_clocks(graph,record,row)
        S._check_clocks(record,row,pins,a,m)
        for fault in ('scene','duplicate','missing','foreign-plan','shift','voice','wrong-stem',
                      '24-only','wrong-local-master','stale-pcm','source','release'):
            with self.subTest(fault=fault):
                q,r = deepcopy(a),deepcopy(m)
                scene = q['scenes'][0]
                if fault=='scene':
                    scene['scene'] += '-other'
                elif fault=='duplicate':
                    q['scenes'].append(scene)
                elif fault=='missing':
                    q['scenes'].clear()
                elif fault=='foreign-plan':
                    scene['ordinary_plan'] = pins[record['local']['runtime_plan']]
                elif fault=='shift':
                    r['global_samples'][-1] += 1
                elif fault=='voice':
                    scene['local_voice_included'] = True
                elif fault=='wrong-stem':
                    scene['effects'] = pins[next(i for k,i in record['local']['sound_stems'].items()
                                                 if k.endswith('/voice.wav'))]
                elif fault=='24-only':
                    r['rates'] = [24]
                elif fault=='wrong-local-master':
                    r['scene_clocks'][0]['effects_master'] = r['admission']
                elif fault=='stale-pcm':
                    r['pcm']['version'] += 1
                elif fault=='source':
                    r['source_event'] += '-other'
                else:
                    r['production_release'] = True
                with self.assertRaises(ValueError):
                    S._check_clocks(record,row,pins,q,r)


if __name__=='__main__':
    unittest.main(verbosity=2)
