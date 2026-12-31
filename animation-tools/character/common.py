"""Shared by the character department: findings in the FOUNDATION.md form (revision 2.1), the registry form, and the camera.
Files here find each other through sys.path, as the rest of this repository does."""
import hashlib, json, math, sys
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
for folder in ('design', 'gates', 'grey3d', 'studio', 'character'):
    if str(ROOT / folder) not in sys.path: sys.path.insert(0, str(ROOT / folder))

import signer as SG
from findings import finding_key

PROVEN = ('measured', 'reviewed')
SPECIES = json.loads((ROOT / 'gate' / 'species.json').read_text())


def finding(rule, verdict, entity, expected, observed, units=(), need=None, unit='item', kind='measured'):
    """One finding. units: exactly what was judged. need: exactly what had to be (the same when left out).
    A PASS with no proof, or that judged something else than it had to, becomes NEEDS REVIEW here, so no rule can forget it."""
    units = [str(u) for u in units]; need = units if need is None else [str(u) for u in need]
    missing, extra = sorted(set(need) - set(units)), sorted(set(units) - set(need)); twice = sorted({u for u in units if units.count(u) > 1})
    if verdict == 'PASS' and (kind not in PROVEN or not need or missing or extra or twice):
        verdict = 'NEEDS REVIEW'; observed += f' [held back from PASS: evidence is {kind}; {len(missing)} missing, {len(extra)} unexpected, {len(twice)} counted twice of {len(need)} {unit}(s)]'
    return dict(rule=rule, verdict=verdict, shot='all', frames=[0, 0], entity=entity, expected=expected, observed=observed, unit=unit,
                units=units, missing=missing, extra=extra, duplicate=twice, evidence=dict(kind=kind))


def stamp(findings, artifact, sha256, checker, version, source, shot='all', frame=0, artifact_version=1, parents=()):
    """say what was looked at, and give every finding its key (contract 2.1, item 4). parents: SHA-256 of everything the artifact was made from."""
    fingerprint = sha_data([sha256, artifact_version] + sorted(str(p) for p in parents))
    out = []
    for f in findings:
        f = dict(f, shot=shot if f['shot'] == 'all' else f['shot'], frames=[frame, frame] if f['frames'] == [0, 0] else f['frames'])
        f['evidence'] = {**dict(artifact=artifact, sha256=sha256, checker=checker, checker_version=version, source=source, artifact_version=artifact_version, fingerprint=fingerprint), **f['evidence']}
        told = f['units'] + f['missing']; ident = '+'.join(told) if len(told) <= 3 else f'{len(told)} units {sha_data(told)[:12]}'
        f['key'] = finding_key(f['rule'], f['entity'], ident, artifact, artifact_version, fingerprint, sha256 or 'no-artifact', version, version)
        out.append(f)
    return out


class Tally:
    """collects the findings of one rule while it goes through the units it has to judge"""
    def __init__(self, rule, who, want, need, unit): self.rule, self.who, self.want, self.need, self.unit = rule, who, want, [str(n) for n in need], unit; self.good, self.told, self.out, self.notes = [], set(), [], []
    def bad(self, entity, why): self.told.add(str(entity)); self.out.append(finding(self.rule, 'FAIL', f'{self.who}|{entity}', self.want, why, [entity], unit=self.unit))
    def ask(self, entity, why, kind='measured'): self.told.add(str(entity)); self.out.append(finding(self.rule, 'NEEDS REVIEW', f'{self.who}|{entity}', self.want, why, [], [entity], self.unit, kind))
    def ok(self, entity, note=''):
        self.good.append(str(entity))
        if note: self.notes.append(note)
    def skip(self, entity, reason):
        """NOT APPLICABLE, with its reason: 'occluded' or 'out', and only once that was shown. Never a pass."""
        self.told.add(str(entity)); f = finding(self.rule, 'NOT APPLICABLE', f'{self.who}|{entity}', self.want, f'not judged: {reason}', [entity], unit=self.unit); f['reason'] = dict(type=reason, text=f'{entity} is {reason}'); self.out.append(f)
    def close(self, text):
        """the failures and open questions, and one PASS naming every other unit. A unit nobody judged is missing there, and holds it back."""
        rest = [n for n in self.need if n not in self.told]; good = [g for g in self.good if g not in self.told]
        if not rest and not good: return self.out
        notes = f" ({'; '.join(self.notes)[:200]})" if self.notes else ''
        return self.out + [finding(self.rule, 'PASS', self.who, self.want, (text if not self.out else 'the other units are right') + notes, good, rest, self.unit)]


def verdict(findings):
    """One verdict for a list. No finding at all, or nothing but NOT APPLICABLE, is not a pass."""
    kinds = {f['verdict'] for f in findings} - {'NOT APPLICABLE'}
    if 'FAIL' in kinds: return 'FAIL'
    return 'PASS' if kinds == {'PASS'} else 'NEEDS REVIEW'


def guarded(rule, entity, expected, check, *args, **kw):
    """Run one check. A check that raises is a FAIL, never a silence."""
    try: out = check(*args, **kw)
    except Exception as x: return [finding(rule, 'FAIL', entity, expected, f'the check itself broke: {type(x).__name__}: {str(x)[:160]}', [], ['check'])]
    return out or [finding(rule, 'NEEDS REVIEW', entity, expected, 'the check judged nothing', [], ['check'])]


def register(id, purpose, applies_to, inputs, unit, tolerance, tolerance_source, controls, faults, family='character', severity='blocking'):
    return dict(id=id, family=family, purpose=purpose, applies_to=applies_to, inputs=inputs, unit=unit, tolerance=tolerance,
                tolerance_source=tolerance_source, department='character', severity=severity, controls=controls, faults=faults)


def signed(facts, person, at, event):
    """facts with a person's signature on them, in the one form of studio/signer.py. person: Signer. event: an id used for this decision only"""
    facts = SG.facts(**{**{k: v for k, v in facts.items() if k != 'ns'}, 'signer': person.principal, 'key_id': person.id, 'time': at, 'event': event}); return dict(facts, sig=person.sign(SG.canon(facts)))


def signature_problem(record, need, trust=None, ledger=None):
    """'' when the record is signed by someone enrolled who may take this decision, else why not. A typed name is never enough."""
    if not isinstance(record, dict) or not record.get('sig'): return 'it is not signed'
    return SG.counts({k: v for k, v in record.items() if k != 'sig'}, record['sig'], trust or SG.TRUST, need, ledger)


def review_facts(f):
    """what a review of this finding is limited to: file, version, fingerprint, rule, entity and units"""
    e = f['evidence']; return dict(action='review', rule=f['rule'], entity=f['entity'], unit=f['unit'], units=f['missing'], artifact=e['artifact'], version=e['artifact_version'], sha256=e['sha256'], fingerprint=e['fingerprint'], checker_version=e['checker_version'], decision='PASS')


def reviewed(findings, reviews, trust=None, never=(), ledger=None):
    """Turn NEEDS REVIEW into PASS where a signed review covers exactly that finding, artifact, fingerprint and units. Never touches a FAIL, nor the rules in `never`, unless all that is open there is who said it (kind "proxy")."""
    out, used = [], set()
    for f in findings:
        if f['verdict'] == 'NEEDS REVIEW' and (f['rule'] not in never or f['evidence']['kind'] == 'proxy') and f['missing'] and f['evidence']['sha256']:
            facts = review_facts(f); r = next((r for r in reviews if isinstance(r, dict) and all(r.get(k) == v for k, v in facts.items()) and r.get('event') not in used and not signature_problem(r, 'reviewer', trust, ledger)), None)
            if r: used.add(r['event']); f = dict(f, verdict='PASS', units=f['missing'], missing=[], observed=f"{f['observed']}. Reviewed: {r.get('note', 'accepted')}", evidence=dict(f['evidence'], kind='reviewed', reviewer=r['signer'], event=r['event']))
        out.append(f)
    return out


def sha_bytes(data): return hashlib.sha256(data).hexdigest()
def sha_file(path): return sha_bytes(Path(path).read_bytes())
def sha_data(data): return sha_bytes(json.dumps(data, sort_keys=True, separators=(',', ':')).encode())


def number(v): return isinstance(v, (int, float, np.number)) and not isinstance(v, bool) and math.isfinite(v)
def point(v, n):
    try: a = np.asarray(v, float)
    except (TypeError, ValueError): return False
    return a.shape == (n,) and bool(np.isfinite(a).all())
def unit(v):
    v = np.asarray(v, float); n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v * 0
def angle(a, b): return math.degrees(math.acos(float(np.clip(unit(a) @ unit(b), -1, 1))))


def look_at(eye, look, fov, width, height, roll=0):
    """parts-2 projection from a camera: {matrix 3x4, width, height}. Right-handed world, y up. fov: degrees across the width.
    (grey3d/cam.py assumes a LEFT-handed world and would mirror this one, so it is not used.)"""
    eye = np.array(eye, float); f = unit(np.array(look, float) - eye); r = unit(np.cross(f, [0, 1, 0])); d = np.cross(f, r); a = math.radians(roll)
    r, d = r * math.cos(a) + d * math.sin(a), d * math.cos(a) - r * math.sin(a); k = width / 2 / math.tan(math.radians(fov) / 2)
    R = np.stack([r, d, f]); K = np.array([[k, 0, width / 2], [0, k, height / 2], [0, 0, 1]])
    return dict(matrix=(K @ np.column_stack([R, -R @ eye])).tolist(), width=width, height=height)


class Camera:
    """a parts-2 projection: {matrix 3x4, width, height}. Pixel rows run down."""
    def __init__(self, spec):
        M = np.array(spec['matrix'], float)
        if M.shape != (3, 4) or not np.isfinite(M).all(): raise ValueError('the projection is not a 3x4 matrix of finite numbers')
        self.M = M / np.linalg.norm(M[2, :3]); self.w, self.h = int(spec['width']), int(spec['height'])
        self.mirrored = np.linalg.det(self.M[:, :3]) <= 0           # a true camera of a right-handed world never mirrors it
        self.forward = self.M[2, :3]; self.eye = -np.linalg.solve(self.M[:, :3], self.M[:, 3]); self.focal = math.sqrt(abs(np.linalg.det(self.M[:, :3])))
        self.across = unit(self.M[0, :3] - self.forward * (self.M[0, :3] @ self.forward)); self.down = np.cross(self.forward, self.across)
    def project(self, p):
        """-> (pixel [x, y], pixels per metre there). Pixels per metre is not positive for a point behind the camera."""
        q = self.M @ np.append(np.asarray(p, float), 1); return q[:2] / q[2], self.focal / q[2]
    def depth(self, p): return float((np.asarray(p, float) - self.eye) @ self.forward)
