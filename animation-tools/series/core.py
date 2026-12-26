"""Shared small things: canonical JSON, hashes, gate records, the original project's slug rule."""
import hashlib, json, os, re
from pathlib import Path
ORDER = {'PASS': 0, 'NEEDS REVIEW': 1, 'FAIL': 2}
def canon(o): return json.dumps(o, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
def sha_obj(o): return hashlib.sha256(canon(o).encode()).hexdigest()
def sha_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def is_sha(x): return isinstance(x, str) and re.fullmatch(r'[0-9a-f]{64}', x) is not None
def rec(rule, verdict, subject, expected, observed): return dict(rule=rule, verdict=verdict, subject=subject, expected=expected, observed=observed)
def worst(R): return max((r['verdict'] for r in R), key=ORDER.get, default='PASS')
def slugify(text):
    """Same rule as the original project's series_bible.slugify (lower, drop a trailing -xxxxxxxx edition hash, non-alphanumerics to '-').
    Kept identical so one series has one id in both projects; regress/m12_series.py compares the two when the original is on disk."""
    text = (text or '').lower().strip(); text = re.sub(r'-[a-f0-9]{8}$', '', text); text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-') or 'unknown-series'
def write_json(path, obj):
    """Atomic, and untouched when the content is already there (so a second identical run changes no file)."""
    path = Path(path); s = json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=1) + '\n'
    if path.exists() and path.read_text(encoding='utf-8') == s: return False
    path.parent.mkdir(parents=True, exist_ok=True); t = path.with_name(path.name + '.tmp'); t.write_text(s, encoding='utf-8'); os.replace(t, path); return True
def short(panel_id):
    """'page006_panel_003' -> '006_003' (the id the panel analysis records and the shot plans use)."""
    m = re.fullmatch(r'page(\d+)_panel_(\d+)', panel_id or ''); return f'{int(m[1]):03d}_{int(m[2]):03d}' if m else None
def long(short_id):
    m = re.fullmatch(r'(\d{3})_(\d{3})', short_id or ''); return f'page{m[1]}_panel_{m[2]}' if m else None
def root():
    r = os.environ.get('SERIES_ROOT')
    if not r: raise SystemExit('SERIES_ROOT is not set: name the private folder that holds the series registries (never inside the repository)')
    return Path(r)
