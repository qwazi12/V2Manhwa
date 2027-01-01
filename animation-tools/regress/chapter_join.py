"""Whole chapter join checks on inert Python records, never media bytes.

Only the metadata validators are called. No stage, file, process, codec,
provider, key, sign-off, or real permission is used here.
"""
import copy
from fractions import Fraction
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from film import scene_global_visual_admission as V, scene_global_visual_master as VM
from film import scene_global_mux as M


RATES = (24, 48, 60)
FAULTS = ('missing', 'swapped', 'repeated')


def corrupt(items, fault):
    if fault == 'missing':
        items.pop(0)
    elif fault == 'swapped':
        items[0], items[1] = items[1], items[0]
    else:
        items[1] = items[0]


def pin(name, kind):
    return dict(id=name, kind=kind, version=1, fp=V.hashrows(['pin', name]),
                sha256=V.hashrows(['record', name]))


def visual(durations):
    """Durations use the 240 Hz native clock. No terminal frame is exported."""
    total = sum(durations)
    v = dict(format=V.RULES, origin='canonical-chapter-panels',
             authority='EXACT_CURRENT_LOCAL_VISUAL_SOURCE_ASSEMBLY_ADMISSION_ONLY',
             actual_video_written=False, whole_video_decoded=False, whole_visual_reviewed=False,
             audio_verified=False, production_release=False, canvas=[32, 18],
             global_native_range=[0, total], global_samples=[0, total * 200],
             clock=dict(exports={}), scenes=[], rates={})
    cursor = 0
    for index, length in enumerate(durations):
        start, stop = cursor, cursor + length
        sid = 'part-' + str(index)
        shots = [dict(local_shot='start', new_global_frames=[start // 10, start // 10 + 2]),
                 dict(local_shot='end', new_global_frames=[start // 10 + 2, stop // 10])]
        v['scenes'].append(dict(scene=sid, source_shots=shots, global_native_range=[start, stop],
                                global_samples=[start * 200, stop * 200], rates={}))
        cursor = stop
    for rate in RATES:
        key = str(rate)
        step = 240 // rate
        roster = []
        for scene in v['scenes']:
            start, stop = scene['global_native_range']
            pixels = []
            for tick in range(start, stop, step):
                digest = V.hashrows(['placeholder', tick])
                pixels.append(digest)
                shot = 'start' if tick < start + 20 else 'end'
                roster.append([scene['scene'], tick // step, tick, shot, digest])
            scene['rates'][key] = dict(clip=pin(scene['scene']+'-'+key, 'video'),
                source_frames=[0, len(pixels)], destination_frames=[start // step, stop // step],
                native_step=step, source_native_range=[0, stop-start], global_native_range=[start, stop],
                frame_count=len(pixels), ordered_bgr_sha256=pixels, frame_roster_sha256=V.hashrows(pixels))
        seconds = Fraction(total, 240)
        v['clock']['exports'][key] = len(roster)
        v['rates'][key] = dict(frames=len(roster), fps=[rate, 1], native_step=step,
            duration=[seconds.numerator, seconds.denominator], ordered_frame_roster_sha256=V.hashrows(roster))
    return v


def measurements(v, rate):
    """Synthetic timestamps, counts and digest labels for the pure sync validator."""
    pixels = M.expected_pixels(v, rate)
    width, height = v['canvas']
    n = len(pixels)
    samples = v['global_samples'][1]
    step = 24000 // rate
    pcm = V.hashrows(['inert'])
    intent = dict(format=M.rules(M.ADMISSION), actual_mux_written=False, production_release=False,
                  ordered_bgr_sha256=V.hashrows(pixels), frames_n=n, rate=[rate, 1], size=v['canvas'],
                  samples_per_channel=samples, seconds_exact=v['rates'][str(rate)]['duration'],
                  pcm_sha256=pcm)
    streams = [dict(codec_type='video', codec_name='h264', pix_fmt='gbrp', width=width, height=height,
                    avg_frame_rate=str(rate), r_frame_rate=str(rate), start_pts=0,
                    time_base='1/24000', duration_ts=n*step),
               dict(codec_type='audio', codec_name='pcm_s16le', sample_rate=48000, channels=2,
                    time_base='1/48000', start_pts=0, duration_ts=samples)]
    times = [dict(media_type='video', pts=i*step, best_effort_timestamp=i*step, duration=step)
             for i in range(n)]
    frames = [(Fraction(i, rate), Fraction(1, rate), width*height*3, digest)
              for i, digest in enumerate(pixels)]
    audio = [dict(media_type='audio', pts=a, best_effort_timestamp=a, nb_samples=b-a)
             for a, b in (s['global_samples'] for s in v['scenes'])]
    return dict(intent=intent, v=v, streams=streams, video_pts=times, video_hashes=frames,
                audio_pts=audio, source_pcm_sha=pcm, decoded_pcm_sha=pcm,
                decoded_pcm_samples=samples, identity=dict(sha256='e'*64, bytes=1))


class Tests(unittest.TestCase):
    def test_exact_one_and_many_scenes(self):
        for lengths in ((40,), (40, 60, 40)):
            v = visual(lengths)
            for rate in RATES:
                size, rows = VM.expected_rows(v, rate)
                self.assertEqual(size, v['canvas'])
                self.assertEqual(len(rows) * 48000 // rate, v['global_samples'][1])
                self.assertEqual([r['decoded_bgr_sha256'] for r in rows], M.expected_pixels(v, rate))
                data = measurements(v, rate)
                self.assertEqual(V.verify_decoded_rows(v, rate, data['video_hashes']),
                                 data['intent']['ordered_bgr_sha256'])
                self.assertTrue(M.decoded_scope(**data)['exact_av_sync'])
                self.assertFalse(v['production_release'] or v['actual_video_written'])

    def test_scene_clip_and_frame_order_at_every_rate(self):
        v = visual((40, 60, 40))
        for rate in RATES:
            key = str(rate)
            clips = [s['rates'][key]['clip'] for s in v['scenes']]
            VM.ordered_clips(clips, copy.deepcopy(clips))
            for fault in FAULTS:
                with self.subTest(rate=rate, fault=fault):
                    actual = copy.deepcopy(clips)
                    corrupt(actual, fault)
                    self.assertRaises(ValueError, VM.ordered_clips, clips, actual)
                    for target in ('scene', 'shot', 'frame'):
                        bad = copy.deepcopy(v)
                        local = bad['scenes'][0]['rates'][key]
                        if target == 'scene':
                            corrupt(bad['scenes'], fault)
                        elif target == 'shot':
                            corrupt(bad['scenes'][0]['source_shots'], fault)
                        else:
                            corrupt(local['ordered_bgr_sha256'], fault)
                            # A recomputed local hash cannot supersede the approved whole chapter.
                            local['frame_roster_sha256'] = V.hashrows(local['ordered_bgr_sha256'])
                        self.assertRaises(ValueError, VM.expected_rows, bad, rate)
                        self.assertRaises(ValueError, M.expected_pixels, bad, rate)
                    for field in ('video_pts', 'video_hashes', 'audio_pts'):
                        bad = measurements(v, rate)
                        corrupt(bad[field], fault)
                        self.assertRaises(ValueError, M.decoded_scope, **bad)


if __name__ == '__main__':
    unittest.main(verbosity=2)
