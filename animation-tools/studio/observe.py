"""THE LAUNCHER OF OBSERVERS. It starts the process, hands over the decoded picture and nothing else, and keeps the receipt. Who is enrolled, what a receipt is and
whether one is believed is studio/observer.py's, and only there.

  look(m, name, picture, folder, clock, bound_to, units)   run one enrolled observer on one picture -> the `observed` part of a parts-2 record, receipt inside.
                                                           Order: the picture is on record first; then look(); then the record is written, registered and judged
  confirm(m, records, folder)                              in a later process, before the gate: every record that carries a receipt of an enrolled observer is looked at
                                                           again, so that studio/observer.py can hold the record against a run of this process. The record is not touched

Nobody is enrolled, so today look() refuses and confirm() does nothing: every picture waits for a person. No project file, option or variable can change that."""
import json, os, subprocess, sys, tempfile
from pathlib import Path
import cv2
import observer as OB

TIMEOUT = 600


def look(m, name, picture, folder, clock, bound_to, units):
    job = OB.begin(name); picture = Path(picture); pixels = cv2.imread(str(picture), cv2.IMREAD_COLOR)
    if pixels is None: raise ValueError('the picture cannot be decoded')
    with tempfile.TemporaryDirectory() as d:
        cv2.imwrite(str(Path(d) / 'picture.png'), pixels)                       # written again from its pixels: no name, no text, no labels travel with it
        run = subprocess.Popen([sys.executable, '-I', job['script'], *job['command'], 'picture.png', 'seen.json'], cwd=d, env=dict(PATH=os.environ.get('PATH', ''), PYTHONDONTWRITEBYTECODE='1'), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try: exit = run.wait(TIMEOUT)
        except subprocess.TimeoutExpired: run.kill(); run.wait(); raise RuntimeError(f'the observer {name} did not finish in {TIMEOUT} s')
        if exit or not (Path(d) / 'seen.json').is_file(): raise RuntimeError(f'the observer {name} stopped without an answer (exit {exit})')
        answer = json.loads((Path(d) / 'seen.json').read_text())
    parts = OB.parts_of(answer, folder); receipt = OB.finish(job, picture.read_bytes(), pixels.tobytes(), clock, bound_to, units, parts, run.pid, exit)
    with m._tx(): m.d.setdefault('receipts', []).append(receipt)
    return dict(source='observer', observer=dict(name=name, version=job['version']), parts=parts, receipt=receipt)


def confirm(m, records, folder):
    for r in records:
        seen = r.get('observed') if isinstance(r, dict) else None; slip = seen.get('receipt') if isinstance(seen, dict) else None
        if not isinstance(slip, dict) or OB.enrolled(slip.get('observer'))[0] is None: continue
        with tempfile.TemporaryDirectory() as d:                                # its masks are only compared: nothing is written beside the record
            look(m, slip['observer'], Path(folder) / r['image']['path'], d, {k: r.get(k) for k in ('shot', 'frame', 'i', 'fps')}, r.get('bound_to'), slip.get('units') or [])
