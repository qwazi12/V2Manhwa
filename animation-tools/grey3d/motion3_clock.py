"""Exact, standalone motion-3 2.1 native and export clock.

No floats, inference, resampling or silent rounding. The production timeline has
native indexes 0..samples_n-1 inclusive. A shot is an inclusive native slice;
its export is half-open, so adjacent shots share the boundary sample but never
the boundary frame. `start_i` and `source_start_i` are explicit independent
native indexes on equal-rate clocks. Native motion time starts at zero;
export PTS is absolute on the production timeline, never rebased to the
first packet. A nonzero offset is supported only by explicitly supplied origin.
This module proves clocks and records, not motion/physics/image/approval quality.
"""
from dataclasses import dataclass
from fractions import Fraction
from typing import Iterator, Mapping, Sequence

ALLOWED_FPS = frozenset((Fraction(24), Fraction(48), Fraction(60)))


class ClockError(ValueError):
    """An exact clock cannot be established."""


def integer(value, label: str, minimum: int = 0) -> int:
    """Strict JSON integer, not bool, float, string or truncated number."""
    if type(value) is not int or value < minimum:
        raise ClockError(f'{label} must be an integer >= {minimum}: {value!r}')
    return value


def rational(value, label: str = 'time', *, positive: bool = False) -> Fraction:
    """Strict exact rational from integer, integer pair or internal Fraction.

    Serialized callers use n or [num, den]. Denominator must be positive;
    negative times are excluded intentionally. Fraction is for in-process use.
    """
    if type(value) is Fraction:
        q = value
    elif type(value) is int:
        q = Fraction(value)
    elif isinstance(value, (list, tuple)) and len(value) == 2:
        n, d = value
        if type(n) is not int or type(d) is not int or d <= 0:
            raise ClockError(f'{label} must contain two integers and positive denominator: {value!r}')
        q = Fraction(n, d)
    else:
        raise ClockError(f'{label} must be an exact rational: {value!r}')
    if q < 0 or (positive and not q):
        raise ClockError(f'{label} must be {"positive" if positive else "nonnegative"}: {value!r}')
    return q


def exact_index(value: Fraction, label: str) -> int:
    if value.denominator != 1:
        raise ClockError(f'{label} falls between ticks: {value}')
    return value.numerator


def export_rate(fps) -> Fraction:
    rate = rational(fps, 'fps', positive=True)
    if rate not in ALLOWED_FPS:
        raise ClockError(f'unsupported fps {rate}; expected one of 24, 48, 60')
    return rate


@dataclass(frozen=True)
class MotionClock:
    hz: Fraction
    samples_n: int

    def __post_init__(self):
        object.__setattr__(self, 'hz', rational(self.hz, 'hz', positive=True))
        integer(self.samples_n, 'samples_n', 2)

    @property
    def terminal_i(self) -> int:
        return self.samples_n - 1

    @property
    def duration(self) -> Fraction:
        return Fraction(self.terminal_i) / self.hz

    def sample_i(self, index) -> int:
        index = integer(index, 'native sample index')
        if index > self.terminal_i:
            raise ClockError(f'native sample {index} beyond terminal {self.terminal_i}')
        return index

    def time(self, index) -> Fraction:
        return Fraction(self.sample_i(index)) / self.hz

    def index_at(self, time) -> int:
        return self.sample_i(exact_index(rational(time) * self.hz, 'native time'))

    def require_ticks(self, rows: Sequence[Mapping]) -> None:
        """Verify actual rows before using a clock (reject missing or extra ticks)."""
        if not isinstance(rows, (list, tuple)) or len(rows) != self.samples_n:
            raise ClockError(f'expected {self.samples_n} native rows including terminal')
        for expected, row in enumerate(rows):
            if not isinstance(row, Mapping):
                raise ClockError(f'native row {expected} is not a mapping')
            i = integer(row.get('i'), f'native row {expected} index')
            if i != expected:
                raise ClockError(f'native tick {expected} is missing, duplicate or out of order: got {i}')

    @classmethod
    def from_motion(cls, data: Mapping):
        if not isinstance(data, Mapping) or data.get('format') != 'motion-3':
            raise ClockError('expected motion-3 data')
        clock = cls(data.get('hz'), data.get('samples_n'))
        clock.require_ticks(data.get('samples'))
        return clock

    def export_step(self, fps) -> int:
        # This also rejects apparently plausible short clips if the next frame
        # cannot be represented in the native clock; never interpolate implicitly.
        step = exact_index(self.hz / export_rate(fps), 'native samples per export frame')
        if step < 1:
            raise ClockError('export is faster than native sampling')
        exact_index(Fraction(self.terminal_i, step), 'production duration in export frames')
        return step

    def full_export(self, fps) -> range:
        return range(0, self.terminal_i, self.export_step(fps))


@dataclass(frozen=True)
class ShotClock:
    """An explicit slice of a production clock and an independent source clock.

    For motion-3 both endpoints are inclusive. Export frame numbers are global
    (the source_i offset applies only to source ticks, never to frame PTS).
    A deliberate source cut can point anywhere in the source with enough ticks.
    No implicit conversion across native rates is permitted.
    """
    timeline: MotionClock
    source: MotionClock
    start_i: int
    end_i: int
    source_start_i: int

    def __post_init__(self):
        if not isinstance(self.timeline, MotionClock) or not isinstance(self.source, MotionClock):
            raise ClockError('shot requires production and source clocks')
        if self.timeline.hz != self.source.hz:
            raise ClockError('shot and source clocks must have exactly equal native rates')
        self.timeline.sample_i(self.start_i)
        self.timeline.sample_i(self.end_i)
        self.source.sample_i(self.source_start_i)
        if self.end_i <= self.start_i:
            raise ClockError('shot must span positive native duration')
        self.source.sample_i(self.source_terminal_i)

    @property
    def source_terminal_i(self) -> int:
        return self.source_start_i + self.end_i - self.start_i

    @property
    def duration(self) -> Fraction:
        return Fraction(self.end_i - self.start_i) / self.timeline.hz

    def source_i(self, timeline_i) -> int:
        i = self.timeline.sample_i(timeline_i)
        if not self.start_i <= i <= self.end_i:
            raise ClockError(f'timeline sample {i} is outside this shot')
        return self.source_start_i + i - self.start_i

    def frame_range(self, fps) -> range:
        step = self.timeline.export_step(fps)
        a = exact_index(Fraction(self.start_i, step), 'shot start in export frames')
        b = exact_index(Fraction(self.end_i, step), 'shot end in export frames')
        return range(a, b)

    def frames(self, fps) -> Iterator[dict]:
        rate = export_rate(fps)
        step = self.timeline.export_step(rate)
        for frame in self.frame_range(rate):
            i = frame * step
            yield dict(frame=frame, i=i, source_i=self.source_i(i), pts=Fraction(frame) / rate)

    def verify_export(self, fps, rows: Sequence[Mapping]) -> None:
        """Verify ordered frame, native index, source index and absolute PTS.

        Records are intentionally complete; no inferred offsets and no missing
        PTS. For actual video packets use verify_absolute_pts_ticks below with
        exact packet time_base rather than decimal pts_time strings.
        """
        expected = self.frame_range(fps)
        if not isinstance(rows, (list, tuple)) or len(rows) != len(expected):
            raise ClockError(f'expected {len(expected)} export rows (terminal excluded)')
        for got, want in zip(rows, self.frames(fps)):
            if not isinstance(got, Mapping):
                raise ClockError('export row is not a mapping')
            for key in ('frame', 'i', 'source_i'):
                if integer(got.get(key), f'export {key}') != want[key]:
                    raise ClockError(f'export {key}: expected {want[key]}, got {got.get(key)!r}')
            if rational(got.get('pts'), 'absolute pts') != want['pts']:
                raise ClockError(f'export pts: expected {want["pts"]}, got {got.get("pts")!r}')


def validate_partition(clock: MotionClock, shots: Sequence[ShotClock], fps=None) -> None:
    """Require ordered shots covering the entire native timeline, shared endpoints.

    If fps is given every cut must lie exactly on an export frame. This prevents
    per-shot rounding accumulating drift or double-export of a shared endpoint.
    """
    if not isinstance(clock, MotionClock) or not isinstance(shots, (list, tuple)) or not shots:
        raise ClockError('an explicit nonempty shot partition is required')
    next_i = 0
    for shot in shots:
        if not isinstance(shot, ShotClock) or shot.timeline != clock or shot.start_i != next_i:
            raise ClockError(f'shot partition has gap, overlap or order mismatch at sample {next_i}')
        if fps is not None:
            shot.frame_range(fps)
        next_i = shot.end_i
    if next_i != clock.terminal_i:
        raise ClockError(f'shot partition ends at {next_i}, expected terminal {clock.terminal_i}')


def verify_absolute_pts_ticks(shot: ShotClock, fps, ticks: Sequence[int], time_base, *, origin=0) -> None:
    """Require exact absolute PTS of an ordered decode, as integer ticks*time_base.

    No sorting, shifting by the first observed timestamp or tolerated drift. The
    explicit origin is a nonnegative rational added to expected production PTS;
    default is production zero. For codecs with B frames the caller must present
    display order, not coded packet order. File timebase must represent every
    expected time exactly; this helper never rounds. No file I/O or ffmpeg.
    """
    base = rational(time_base, 'time_base', positive=True)
    offset = rational(origin, 'PTS origin')
    frames = shot.frame_range(fps)
    if not isinstance(ticks, (list, tuple)) or len(ticks) != len(frames):
        raise ClockError(f'expected {len(frames)} display-order PTS ticks')
    for got, frame in zip(ticks, frames):
        want = exact_index((offset + Fraction(frame) / export_rate(fps)) / base, 'absolute PTS')
        if integer(got, 'PTS tick') != want:
            raise ClockError(f'frame {frame}: absolute PTS tick {got}, expected {want}')
