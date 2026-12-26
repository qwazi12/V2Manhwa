"""WHAT WAS JUDGED. A test result is evidence only for the exact files it read, so each suite records them.
sources(root) -> {path: sha256} of the scene, plan, rig and baker the movement data is made from.
stamp(root, data=None, fresh=None) -> dict to store with a result: those hashes, the sha256 of the movement data if a file was judged,
and whether that data was baked now from these sources (True), was a file handed in (False: not known to match them) or made in process (None)."""
import hashlib; from pathlib import Path
FILES=['grey3d/scene34.py','grey3d/shots34.py','grey3d/figure.py','grey3d/bake.py','grey3d/cam.py','grey3d/run_table.json','gates/movement.py','gates/blocking.py','gates/continuity.py','gates/interaction_check.py']
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def sources(root): return {f:(sha(Path(root)/f) if (Path(root)/f).exists() else 'MISSING') for f in FILES}
def stamp(root,data=None,fresh=None):
    s=sources(root); allh=hashlib.sha256('\n'.join(f'{k} {v}' for k,v in sorted(s.items())).encode()).hexdigest()
    return dict(sources=s,sources_sha256=allh,data_sha256=sha(data) if data else None,data='baked now from these sources' if fresh else 'made in process from these sources' if fresh is None else 'a file handed in: NOT known to match these sources')
def line(st): return f"EVIDENCE sources {st['sources_sha256']} | movement data {st['data_sha256'] or 'in process'} ({st['data']})"
