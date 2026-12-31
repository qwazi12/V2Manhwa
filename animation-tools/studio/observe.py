"""WHO LOOKED AT A PICTURE. A picture record may say `observed.source: "observer"`. Saying so proves nothing: it counts only when this runner ran that observer itself.

  look(m, name, picture, artifact, clock)   run one enrolled observer in its own process. It is given the decoded pixels and nothing else: no labels, no names, no paths
                                            of the project. What it answered is kept, by hash, as a receipt in the manifest.
  settle(m, record, folder, artifact)       the record as the checks may read it. Without a receipt of ours that studio/observer.py trusted() accepts, "observer" is read
                                            as "renderer": labels, a proxy, which can fail a picture and never pass it. A person's signed review is the other way.

Who is enrolled is studio/observer.py ENROLLED, in the code. It cannot be given from a project file, a command line, the environment or a caller: there is no such
argument here. While that file does not exist, or enrols nobody, every picture is untrusted."""
import copy, hashlib, json, os, subprocess, sys, tempfile
from pathlib import Path
import cv2
from manifest import now, sha

HERE = Path(__file__).resolve().parent
TIMEOUT = 600


def module():
    """studio/observer.py of these tools, or None"""
    if not (HERE / 'observer.py').is_file(): return None
    import observer
    return observer if Path(observer.__file__).resolve() == HERE / 'observer.py' else None
def enrolled():
    """{name: {'command': [file inside these tools, ...], 'version': ...}}"""
    o = module(); return dict(getattr(o, 'ENROLLED', None) or {}) if o else {}


def look(m, name, picture, artifact, clock):
    who = enrolled().get(name)
    if not who: raise PermissionError(f'{name} is not an enrolled observer: it is not run, and what it says does not count')
    script = (HERE.parent / who['command'][0]).resolve()
    if HERE.parent not in script.parents or not script.is_file(): raise PermissionError(f'the observer {name} is not a file of these tools')
    pixels = cv2.imread(str(picture), cv2.IMREAD_COLOR)
    if pixels is None: raise ValueError('the picture cannot be decoded')
    with tempfile.TemporaryDirectory() as d:
        cv2.imwrite(str(Path(d) / 'picture.png'), pixels)                       # written again from its pixels: no name, no text, no labels travel with it
        run = subprocess.run([sys.executable, '-I', str(script), *who['command'][1:], 'picture.png', 'seen.json'], cwd=d, env=dict(PATH=os.environ.get('PATH', ''), PYTHONDONTWRITEBYTECODE='1'), capture_output=True, text=True, timeout=TIMEOUT)
        if run.returncode or not (Path(d) / 'seen.json').is_file(): raise RuntimeError(f'the observer {name} stopped without an answer (exit {run.returncode})')
        answer = json.loads((Path(d) / 'seen.json').read_text())
    a = m.d['artifacts'][artifact]
    receipt = dict(observer=name, version=str(who['version']), code=sha(script), picture_sha256=sha(picture), pixels_sha256=hashlib.sha256(pixels.tobytes()).hexdigest(), clock=dict(clock), artifact=artifact,
                   artifact_version=a['version'], fingerprint=a['fp'], answer_sha256=hashlib.sha256(json.dumps(answer, sort_keys=True).encode()).hexdigest(), time=now())
    with m._tx(): m.d.setdefault('receipts', []).append(receipt)
    return answer, receipt


def settle(m, record, folder, artifact):
    """-> (the record to judge, '' or why its observer does not count)"""
    seen = record.get('observed') if isinstance(record, dict) else None
    if not isinstance(seen, dict) or seen.get('source') != 'observer': return record, ''
    why = trust_problem(m, record, folder, artifact)
    if not why: return record, ''
    out = copy.deepcopy(record); out['observed']['source'] = 'renderer'; return out, why


def trust_problem(m, record, folder, artifact):
    o = module()
    if o is None: return 'no observer is built into the studio yet'
    if not enrolled(): return 'no observer is enrolled'
    try: picture = sha(Path(folder) / record['image']['path'])
    except (KeyError, TypeError, OSError): return 'its picture is not there'
    a = m.d['artifacts'].get(artifact) or {}; clock = {k: record.get(k) for k in ('shot', 'frame', 'i', 'fps')}
    mine = [r for r in m.d.get('receipts', []) if r['picture_sha256'] == picture and r['clock'] == clock and (r['artifact'], r['artifact_version'], r['fingerprint']) == (artifact, a.get('version'), a.get('fp'))]
    if not mine: return 'this runner has no receipt of an observer that looked at this picture'
    ok, why = o.trusted(dict(record['observed'], receipt=mine[-1]), picture, clock, dict(artifact=artifact, version=a.get('version'), fingerprint=a.get('fp'), sha256=a.get('sha256')))
    return '' if ok is True else str(why or 'the observer is not trusted')
