"""THE LAUNCHER OF OBSERVERS. It starts the process, hands over the decoded picture and nothing else, and keeps the receipt. Who is enrolled, what a receipt is and
whether one is believed is studio/observer.py's, and only there.

  look(m, name, picture, folder, clock, bound_to, units)   run one enrolled observer on one picture -> the `observed` part of a parts-2 record, receipt inside.
                                                           Order: the picture is on record first; then look(); then the record is written, registered and judged
  confirm(m, records, folder)                              in a later process, before the gate: every record that carries a receipt of an enrolled observer is looked at
                                                           again, so that studio/observer.py can hold the record against a run of this process. The record is not touched

This historical launcher is kept only for the explicitly lent regression
observer protocol. Real independent source/visual observation uses the current
media-authorized native acquisition workers. A real enrollment cannot enable
this old direct image-read path; it must remain held."""
import hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path
import cv2
import numpy as np
import observer as OB

TIMEOUT = 600


def _fixture_observer(name):
    """No current real production role may invoke the historical launcher.

    The original D4 protocol fixture still explicitly lends its own observer
    in a regression program. No real production enrollment, caller-supplied
    project data or approved-looking receipt reactivates this pathway.
    """
    entry=OB.enrollment(name)
    return entry['entry'] is not None and entry['origin']=='test' and OB._testing()


def look(m, name, picture, folder, clock, bound_to, units, *, record_receipt=True,registered_masks=None):
    if not _fixture_observer(name):raise OB.Refused("historical observer launcher is test-only; use the current independently authorized native observation worker")
    job = OB.begin(name); picture = Path(picture); raw=picture.read_bytes(); pixels = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR)
    if pixels is None: raise ValueError('the picture cannot be decoded')
    with tempfile.TemporaryDirectory() as d:
        cv2.imwrite(str(Path(d) / 'picture.png'), pixels)                       # written again from its pixels: no name, no text, no labels travel with it
        run = subprocess.Popen([sys.executable, '-I', job['script'], *job['command'], 'picture.png', 'seen.json'], cwd=d, env=dict(PATH=os.environ.get('PATH', ''), PYTHONDONTWRITEBYTECODE='1'), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try: exit = run.wait(TIMEOUT)
        except subprocess.TimeoutExpired: run.kill(); run.wait(); raise RuntimeError(f'the observer {name} did not finish in {TIMEOUT} s')
        if exit or not (Path(d) / 'seen.json').is_file(): raise RuntimeError(f'the observer {name} stopped without an answer (exit {exit})')
        answer = json.loads((Path(d) / 'seen.json').read_text())
    parts = OB.parts_of(answer, folder) if registered_masks is None else OB.parts_of(answer, folder,registered_masks=registered_masks); receipt = OB.finish(job, raw, pixels.tobytes(), clock, bound_to, units, parts, run.pid, exit)
    if record_receipt:
        with m._tx(): m.d.setdefault('receipts', []).append(receipt)
    return dict(source='observer', observer=dict(name=name, version=job['version']), parts=parts, receipt=receipt)


def settle(m, record, folder, artifact=None, *, bound=None, units=None, clock=None,registered_masks=None):
    """Rerun only with an independently supplied *expected* binding, exact units
    and clock. Never take these from a receipt. Return raw record unchanged and
    whether its observation was genuinely witnessed in this process.
    `artifact` is retained for callers describing the registered record; it is
    not a substitute for `bound` (which includes exact input versions).
    """
    if not isinstance(record,dict) or bound is None or units is None or clock is None:return record,False
    if not isinstance(units,(list,tuple,set)) or not units or not all(isinstance(u,str) and u for u in units) or len(units)!=len(set(units)):return record,False
    try:
        seen=record.get('observed');slip=seen.get('receipt') if isinstance(seen,dict) else None
        if not isinstance(slip,dict) or seen.get('source')!='observer' or not _fixture_observer(slip.get('observer')):return record,False
        image=record['image'];rel=Path(image['path']);root=Path(folder).resolve();p=root/rel
        if rel.is_absolute() or '..' in rel.parts or not p.resolve().is_relative_to(root):return record,False
        t=root
        for part in rel.parts:
            t=t/part
            if t.is_symlink():return record,False
        h=hashlib.sha256(p.read_bytes()).hexdigest()
        if image.get('sha256')!=h or slip.get('picture')!=h:return record,False
        if OB.canon(slip.get('clock'))!=OB.canon(OB._clock(clock)) or slip.get('artifact')!=OB.digest(bound) or slip.get('units')!=sorted(set(units)):return record,False
        # Masks from the new answer are written to a throwaway folder only;
        # the immutable original evidence and manifest are not edited.
        if registered_masks is None:
            with tempfile.TemporaryDirectory() as d:
                look(m,slip['observer'],p,d,clock,bound,units,record_receipt=False)
        else:
            if {x['id']:x['visible'] for x in seen.get('parts',[]) if x.get('visible') is not None}!=registered_masks:return record,False
            look(m,slip['observer'],p,root,clock,bound,units,record_receipt=False,registered_masks=registered_masks)
        return record,OB.trusted(seen,h,clock,bound,units)[0]
    except (Exception,SystemExit):return record,False


def confirm(m, records, folder, *, expected=None):
    """Compatibility helper. `expected(record)` must return independently
    derived (binding, units, clock). Missing expected context means no witness.
    This deliberately does not 'confirm' labels supplied by producers."""
    if not callable(expected):return []
    results=[]
    for r in records:
        try:
            bound,units,clock=expected(r)
            results.append(settle(m,r,folder,bound=bound,units=units,clock=clock))
        except (Exception,SystemExit):results.append((r,False))
    return results
