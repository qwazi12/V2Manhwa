"""ONE FORM FOR EVERY FINDING (FOUNDATION.md 2.1, Findings). Used by every gate, by the runner and by the coverage check.

  finding_key()  the one place where a key is put together
  shaped()       what studio/gateset.py does to whatever a gate returned, before it goes on record: ties it to the file ON RECORD (id, version, fingerprint,
                 sha256), names the checker, its version and the hash of its code, writes the key, and gives every reason a type

A gate from before the contract says a rule, a verdict and a sentence, and not what it judged. shaped() adds what is truly known (which file, which version, which
checker) and marks the evidence `proxy`: such a line still fails or holds back a file, and can never cover an obligation. Units are never made up: they are empty.
Those lines carry legacy=True, and studio/manifest.py gives them the finding id they always had."""
import hashlib, json
from pathlib import Path
import observer
ROOT = Path(__file__).resolve().parent.parent

VERDICTS = ('PASS', 'FAIL', 'NEEDS REVIEW', 'NOT APPLICABLE')
PROVEN = ('measured', 'reviewed')
WHOLE = ('all', 'file')                                     # what a gate calls the file as a whole


def finding_key(rule, entity, unit_id, artifact, version, fingerprint, sha256, rule_version, checker_version):
    """the key of FOUNDATION.md 2.1, item 4. unit_id is any short name that tells this finding from the others of that rule and entity"""
    return '|'.join(str(x) for x in (rule, entity, str(unit_id).replace('|', '/'), artifact, version, fingerprint, sha256, rule_version, checker_version))


def reason_of(f):
    """{type, text} of a NOT APPLICABLE, or None when it gives none"""
    r = f.get('reason')
    if isinstance(r, str) and r.strip(): r = dict(type=r.strip(), text=str(f.get('observed') or r))
    return dict(r, type=str(r['type']).strip()) if isinstance(r, dict) and str(r.get('type') or '').strip() else None


def in_form(f):
    """whether a gate said what it judged"""
    return bool(f.get('entity')) and isinstance(f.get('units'), (list, tuple)) and isinstance(f.get('evidence'), dict) and bool(f['evidence'].get('kind'))


def short(units):
    text = ','.join('-'.join(map(str, u)) if isinstance(u, (list, tuple)) else str(u) for u in units)
    return text if len(text) <= 60 else f'{len(units)} units {hashlib.sha256(text.encode()).hexdigest()[:12]}'


def shaped(findings, file, checker, checker_version, rule_version=None, allowed_checkers=None, verified_transforms=None):
    """file: {artifact, version, fingerprint, sha256} on record. checker, checker_version: of the module that ran, for findings that do not name their own"""
    out, seen, digests = [], {}, {}
    allowed=set(allowed_checkers or [checker]);verified_transforms=verified_transforms or {}
    for f in findings:
        f = dict(f)
        if not in_form(f):
            f.update(entity=f.get('entity') or file['artifact'], unit=f.get('unit') or 'not stated', units=[], legacy=True,
                     evidence=dict(kind='proxy', source='the gate does not say exactly what it judged'))
        e = f['evidence'] = dict(f['evidence'])
        if f['entity'] in WHOLE: f['entity'] = file['artifact']
        # A gate may name its local filename and local fingerprint; the live
        # runner binds it to the enclosing record. It may not launder a hash
        # that is about different bytes or a stale explicitly registered ID.
        issues=[]; named=e.get('artifact'); named_checker=e.get('checker') or checker
        if e.get('sha256') and e['sha256']!=file['sha256']:
            if named not in verified_transforms or verified_transforms[named]!=e['sha256']:
                issues.append('the evidence explicitly judged different bytes')
        if named==file['artifact'] and 'version' in e:
            for k in ('version','fingerprint','sha256'):
                if e.get(k) not in (None,'') and e[k]!=file[k]:issues.append('stale explicitly registered '+k)
        h=''
        if named_checker not in allowed: issues.append('checker not in this routed gate')
        else:
            try:
                if named_checker not in digests:digests[named_checker]=observer.code_of(ROOT / named_checker)
                h=digests[named_checker]
                if e.get('checker_sha256') and e['checker_sha256']!=h:issues.append('checker code digest differs from the running code')
            except Exception:issues.append('checker code could not be bound')
        if issues:
            e['original_binding']={k:e.get(k) for k in ('artifact','sha256','version','fingerprint','checker','checker_sha256')}
            f['verdict']='FAIL';f['observed']=str(f.get('observed',''))+' [invalid evidence: '+ '; '.join(issues)+']';e['kind']='proxy'
        elif named and named!=file['artifact']:
            e['looked_at']={k:e.get(k) for k in ('artifact','sha256','artifact_version','fingerprint')}
        e.pop('artifact_version', None); f.pop('artifact_version', None); f.pop('fingerprint', None)
        e.update(file, checker=named_checker, checker_version=e.get('checker_version') or checker_version, checker_sha256=h)
        f['rule_version'] = str(f.get('rule_version') or (e['checker_version'] if not f.get('legacy') else rule_version) or checker_version)
        if f['verdict'] == 'NOT APPLICABLE' and reason_of(f): f['reason'] = reason_of(f)
        unit_id = f.get('unit_id') or f"{f.get('unit')}:{short(f['units'] or f.get('missing') or f.get('missing_units') or [])}" + (f":{f['shot']}" if f.get('shot') not in (None, 'all') else '') + (f":rate={f['rate']}" if f.get('rate') is not None else '')
        key = lambda u: finding_key(f['rule'], f['entity'], u, *[file[k] for k in ('artifact', 'version', 'fingerprint', 'sha256')], f['rule_version'], e['checker_version'])
        n = seen[key(unit_id)] = seen.get(key(unit_id), 0) + 1
        f['key'] = key(unit_id if n == 1 else f'{unit_id}#{n}')
        out.append(f)
    return out
