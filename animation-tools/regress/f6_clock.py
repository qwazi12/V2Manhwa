"""Synthetic exact motion-3 clock regression cases; no media, source or renderer.
Run: python3 animation-tools/regress/f6_clock.py
"""
import copy
from fractions import Fraction
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from grey3d.motion3_clock import (ClockError, MotionClock, ShotClock,
    export_rate, rational, validate_partition, verify_absolute_pts_ticks)


def motion(hz=240, samples_n=241):
    return dict(format='motion-3', hz=hz, samples_n=samples_n,
                samples=[dict(i=k, actors={}) for k in range(samples_n)])


class ClockTests(unittest.TestCase):
    def setUp(self):
        self.movie = MotionClock.from_motion(motion())
        self.source = MotionClock(240, 1001)
        self.a = ShotClock(self.movie, self.source, 0, 120, 37)
        self.b = ShotClock(self.movie, self.source, 120, 240, 700)

    def test_full_duration_and_native_terminal(self):
        c = MotionClock.from_motion(motion(240, 2401))
        self.assertEqual(c.terminal_i, 2400)
        self.assertEqual(c.duration, 10)
        self.assertEqual(c.time(2400), 10)
        self.assertEqual(c.index_at([10, 1]), 2400)
        for fps, expected in ((24, 240), (48, 480), (60, 600)):
            with self.subTest(fps=fps):
                frames = c.full_export(fps)
                self.assertEqual(len(frames), expected)
                self.assertEqual(frames[-1], 2400 - 240 // fps)
                self.assertNotIn(2400, frames)

    def test_fractional_native_rate_and_export_rate(self):
        c = MotionClock.from_motion(motion([480, 2]))
        self.assertEqual(c.hz, 240)
        self.assertEqual(c.full_export([96, 2]), range(0, 240, 5))
        d = MotionClock([240000, 1001], 241)
        self.assertEqual(d.duration, Fraction(1001, 1000))
        self.assertEqual(d.index_at([1001, 240000]), 1)
        for fps in (24, 48, 60):
            with self.assertRaises(ClockError): d.full_export(fps)

    def test_exact_time_not_rounded(self):
        self.assertEqual(self.movie.index_at([1, 240]), 1)
        for t in ([1, 480], [241, 240], -1, .5, True, [1, 0]):
            with self.subTest(time=t), self.assertRaises(ClockError): self.movie.index_at(t)

    def test_native_missing_tick(self):
        d = motion(); del d['samples'][19]
        with self.assertRaises(ClockError): MotionClock.from_motion(d)
        d['samples_n'] -= 1  # changing count must not obscure an internal gap
        with self.assertRaises(ClockError): MotionClock.from_motion(d)

    def test_native_missing_terminal(self):
        d = motion(); d['samples'].pop()
        with self.assertRaises(ClockError): MotionClock.from_motion(d)

    def test_native_duplicate_and_order(self):
        for mutation in ('dup', 'reverse', 'zero_origin', 'extra'):
            d = motion()
            if mutation == 'dup': d['samples'][17]['i'] = 16
            elif mutation == 'reverse': d['samples'][0], d['samples'][1] = d['samples'][1], d['samples'][0]
            elif mutation == 'zero_origin':
                for r in d['samples']: r['i'] += 1
            else: d['samples'].append(dict(i=241))
            with self.subTest(mutation=mutation), self.assertRaises(ClockError): MotionClock.from_motion(d)

    def test_native_strict_index_type(self):
        for bad in (False, True, 1.0, '1', [1, 1], None, -1):
            d = motion(); d['samples'][1]['i'] = bad
            with self.subTest(bad=bad), self.assertRaises(ClockError): MotionClock.from_motion(d)

    def test_bad_native_count_and_rate(self):
        for bad in (True, False, 241.0, '241', 1, 0, -2, None):
            with self.subTest(count=bad), self.assertRaises(ClockError): MotionClock(240, bad)
        for bad in (True, False, 0, -1, 240.0, '240', [240, True], [False, 1], [240,-1], [240,0], [1], [], None):
            with self.subTest(hz=bad), self.assertRaises(ClockError): MotionClock(bad, 241)

    def test_unsupported_and_inexact_exports(self):
        for bad in (True, 24., '24', 25, [60000, 1001], 0, [1, False]):
            with self.subTest(fps=bad), self.assertRaises(ClockError): self.movie.full_export(bad)
        with self.assertRaises(ClockError): MotionClock(120, 121).full_export(48)
        with self.assertRaises(ClockError): MotionClock(240, 242).full_export(24)
        with self.assertRaises(ClockError): MotionClock(12, 13).full_export(24)

    def test_shot_global_frame_and_source_offsets(self):
        for fps in (24, 48, 60):
            with self.subTest(fps=fps):
                validate_partition(self.movie, [self.a, self.b], fps)
                a, b = list(self.a.frames(fps)), list(self.b.frames(fps))
                self.assertEqual(b[0], dict(frame=fps // 2, i=120, source_i=700, pts=Fraction(1,2)))
                self.assertEqual(a[0]['source_i'], 37)
                self.assertEqual(a[-1]['source_i'], self.a.source_terminal_i - 240 // fps)
                self.assertEqual([r['frame'] for r in a+b], list(range(fps)))
                self.assertEqual([r['i'] for r in a+b], list(self.movie.full_export(fps)))
                self.assertNotIn(self.movie.terminal_i, [r['i'] for r in a+b])
        self.assertEqual(self.a.source_i(120), 157)
        self.assertEqual(self.b.source_i(240), 820)

    def test_shot_exact_native_to_source(self):
        with self.assertRaises(ClockError): self.a.source_i(121)
        with self.assertRaises(ClockError): self.b.source_i(119)
        with self.assertRaises(ClockError): self.b.source_i(True)
        for start, end, source_start in ((0,0,0),(121,120,0),(0,241,0),(0,120,900),(0,120,-1),(0,120,True),(False,120,0),(0,True,0),(0,120,1.0)):
            with self.subTest(args=(start,end,source_start)), self.assertRaises(ClockError): ShotClock(self.movie,self.source,start,end,source_start)
        with self.assertRaises(ClockError): ShotClock(self.movie,MotionClock(480,1001),0,120,0)

    def test_shot_internal_cut_must_align_every_requested_rate(self):
        # 1/24s at 240Hz is a valid 24/48fps cut, but not a 60fps cut.
        a = ShotClock(self.movie,self.source,0,10,0)
        b = ShotClock(self.movie,self.source,10,240,100)
        validate_partition(self.movie,[a,b],24)
        validate_partition(self.movie,[a,b],48)
        with self.assertRaises(ClockError): validate_partition(self.movie,[a,b],60)

    def test_partition_gap_overlap_order_omitted_terminal(self):
        for spans in ([self.b,self.a], [self.a], [self.b], [],
                      [self.a,ShotClock(self.movie,self.source,121,240,0)],
                      [self.a,ShotClock(self.movie,self.source,119,240,0)]):
            with self.subTest(spans=spans), self.assertRaises(ClockError): validate_partition(self.movie,spans)

    def test_export_records_correct_absolute_pts(self):
        for fps in (24,48,60):
            rows = list(self.b.frames(fps))
            self.b.verify_export(fps, rows)
            for row in rows: row['pts'] = [row['pts'].numerator,row['pts'].denominator]
            self.b.verify_export(fps, rows)  # strict wire rational

    def test_export_records_wrong_index_source_pts_and_order(self):
        for key,bad in (('frame',0),('frame',True),('frame',12.),('i',0),('i',121),('i',False),('source_i',120),('source_i',0),('source_i',True),('pts',0),('pts',.5),('pts',[500001,1000000])):
            rows = list(self.b.frames(24)); rows[0][key] = bad
            with self.subTest(key=key,bad=bad), self.assertRaises(ClockError): self.b.verify_export(24,rows)
        for op in ('reverse','duplicate','omit','terminal','missing_key'):
            rows = list(self.b.frames(24))
            if op=='reverse': rows.reverse()
            elif op=='duplicate': rows[1]=dict(rows[0])
            elif op=='omit': rows.pop()
            elif op=='terminal': rows.append(dict(frame=24,i=240,source_i=820,pts=1))
            else: del rows[1]['source_i']
            with self.subTest(op=op), self.assertRaises(ClockError): self.b.verify_export(24,rows)

    def test_exact_packet_pts_absolute_origin(self):
        for fps in (24,48,60):
            ticks = [k*(48000//fps) for k in self.b.frame_range(fps)]
            verify_absolute_pts_ticks(self.b,fps,ticks,[1,48000])
            verify_absolute_pts_ticks(self.b,fps,[t+48000 for t in ticks],[1,48000],origin=1)
            for fault in ('rebase','shift','drift','late','duplicate','reverse','missing','terminal','bool'):
                bad = list(ticks)
                if fault=='rebase': bad = [t-ticks[0] for t in bad]
                elif fault=='shift': bad = [t+1 for t in bad]
                elif fault=='drift': bad = [t+j for j,t in enumerate(bad)]
                elif fault=='late': bad[2]+=1
                elif fault=='duplicate': bad[2]=bad[1]
                elif fault=='reverse': bad.reverse()
                elif fault=='missing': bad.pop()
                elif fault=='terminal': bad.append(48000)
                else: bad[0]=True
                with self.subTest(fps=fps,fault=fault), self.assertRaises(ClockError): verify_absolute_pts_ticks(self.b,fps,bad,[1,48000])
        with self.assertRaises(ClockError): verify_absolute_pts_ticks(self.b,24,[0]*12,[1,1000])
        with self.assertRaises(ClockError): verify_absolute_pts_ticks(self.b,24,[0]*12,[1,48000],origin=.5)

    def test_very_long_rational_no_drift(self):
        c = MotionClock(240, 9*60*240+1)
        self.assertEqual(c.duration, 540)
        self.assertEqual(len(c.full_export(60)), 32400)
        self.assertEqual(c.index_at(540), c.terminal_i)
        self.assertEqual(c.time(c.full_export(60)[-1]), Fraction(32399,60))


if __name__ == '__main__':
    unittest.main(verbosity=2)
