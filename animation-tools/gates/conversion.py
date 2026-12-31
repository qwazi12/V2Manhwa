"""OLDER LEFT-HANDED GEOMETRY, CONVERTED ONCE. The converter is grey3d/motion3_conversion.py; this only decides whether its receipt counts in a project.

  CNV-01 replay   the receipt is byte for byte what the converter makes, now, of the source on record
  CNV-02 role     its one input is older geometry, by its own format, and is the file the plan names by hash; nothing already converted is passed off as old
  CNV-03 once     a source is converted once in a project: a second receipt for it, under any name, is refused (also after the first is gone: the manifest remembers)"""
import json, sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
for d in ('studio', 'gates', 'grey3d'):
    if str(R / d) not in sys.path: sys.path.append(str(R / d))
import motion3_conversion as MC
from bodies import finding
VERSION = RULES = 'cnv-1'
WANT = {'CNV-01': 'exactly what the converter makes of this source', 'CNV-02': 'one input of the older kind, named by hash in the plan', 'CNV-03': 'the only conversion of this source in the project'}


def say(rule, bad, who, good): return finding(rule, 'FAIL' if bad else 'PASS', who, bad or good, [] if bad else [who], [who] if bad else [], expected=WANT[rule], evidence=dict(kind='measured', source='the receipt, its source and the plan', checker='gates/conversion.py', checker_version=VERSION))
def loads(p):
    try: d = json.loads(Path(p).read_bytes()); return d if isinstance(d, dict) else {}
    except (OSError, UnicodeDecodeError, ValueError): return {}
def values(d): return sorted(json.dumps([r.get('id'), r.get('kind'), r.get('value')], sort_keys=True) for r in d.get('records', []) if isinstance(r, dict))
def named(project, m, i):
    """the hash the plan names for a source file on record"""
    here = m.file(i).resolve(); return next((v.get('sha256') for st in project.get('stages', []) for f, v in (st.get('assets') or {}).items() if (R / f).resolve() == here), None)


def gate(c):
    A = c.m.d['artifacts']; old = [p['id'] for p in A[c.id]['parents'] if loads(c.m.file(p['id'])).get('format') == MC.SOURCE_FORMAT]; ups = [p['id'] for p in A[c.id]['parents'] if A[p['id']]['kind'] not in ('code',)]
    if len(old) != 1: return [say('CNV-02', f"of its {len(ups)} inputs, {len(old)} are older geometry ({MC.SOURCE_FORMAT})", c.id, '')]
    src = old[0]; pin = named(c.project, c.m, src); raw = c.m.file(src).read_bytes(); have = values(loads(c.m.file(src)))
    outs = [i for i, a in A.items() if a['kind'] == 'conversion' and i != c.id and have and values((loads(c.m.file(i)).get('output') or {})) == have]
    F = [say('CNV-02', 'the plan does not name this source by its hash' if not pin else 'the source on record is not the file the plan names' if pin != A[src]['sha256'] else f'what is given as older geometry is what {outs[0]} already converted' if outs else '', c.id, f'{src}, as named')]
    try: MC.verify_receipt(c.file.read_bytes(), raw, pin or ''); why = ''
    except (ValueError, TypeError) as x: why = str(x)
    F.append(say('CNV-01', why, c.id, 'made again from its source: the same bytes'))
    first = c.m.d.get('conversions', {}).get(A[src]['sha256']); F.append(say('CNV-03', f'{src} was already converted, as {first}' if first and first != c.id else '', c.id, 'first and only'))
    if not first and all(f['verdict'] == 'PASS' for f in F):
        with c.m._tx(): c.m.d.setdefault('conversions', {})[A[src]['sha256']] = c.id
    return F


def unconverted(m, ins, makes):
    """for studio/run.py: older geometry handed, directly or through copies, to a stage that makes a movement"""
    if 'motion' not in makes: return []
    A = m.d['artifacts']; todo = list(ins); seen = set(); out = []
    while todo:                                                       # everything upstream, but not what lies behind a conversion: that has its receipt
        i = todo.pop()
        if i in seen or i not in A or A[i]['kind'] == 'conversion': continue
        seen.add(i); todo += [p['id'] for p in A[i]['parents']]
        if A[i]['kind'] != 'code' and loads(m.file(i)).get('format') == MC.SOURCE_FORMAT: out.append(dict(code='MIXED HANDS', artifact=i, gate='conversion', detail='older left-handed geometry goes into a movement without a conversion receipt'))
    return out


def _r(id, faults): return dict(id=id, family='conversion', purpose=WANT[id], applies_to=['studio'], inputs=['f6-coordinate-conversion-receipt-1'], unit='item', tolerance='exact', tolerance_source='exact comparison', department='animation', severity='blocking', controls=['fall:converted'], faults=['fall:' + f for f in faults], checker='gates/conversion.py')
REGISTRY = [_r('CNV-01', ['receipt changed']), _r('CNV-02', ['converted passed off as old', 'source swapped']), _r('CNV-03', ['converted twice'])]
