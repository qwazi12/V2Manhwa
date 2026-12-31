"""THE OLDER DRAWING CHECK (finish/art_actors.py) ON A FILE OF A PROJECT.

It judges points that a table of names maps to joints of the older movement data. left_wrist and left_hand are one joint there, and so are left_foot and left_ankle
(LM in that file). Two names on one joint cannot show that a hand is joined to a wrist, or a foot to an ankle. So here:
  * everything it says about a person stays evidence `proxy`. A failure fails the file; agreement is NEEDS REVIEW and never a pass, whoever the observer was
  * it covers no wrist, hand, ankle, foot or seam. character/assembly.py judges those, on parts-2 evidence
  * what it checks about the records themselves is measured: ART-00 with the drawn files there (their hashes), and ART-07 (the plan's list)

  art-records-1  {format, pack: folder with guides.json and movement.json, observations: file, cels: folder}      all beside this file or below it
The plan's list of who is drawn when is an input ON RECORD, a data file {"expected": [{shot, exposure, members}]}; a list inside the records is not asked for one."""
import json, sys
from collections import Counter
from pathlib import Path
R = Path(__file__).resolve().parent.parent
for d in ('finish', 'gates', 'studio'):
    if str(R / d) not in sys.path: sys.path.append(str(R / d))
import art_actors as AA
from manifest import sha
VERSION = RULES = AA.RULES + '+rec-1'
SHARED = {j: sorted(n for n in AA.LM if AA.LM[n] == j) for j, k in Counter(AA.LM.values()).items() if k > 1}      # joints two names stand for
ABOUT_RECORDS = ('ART-00', 'ART-07')
SAYS = 'agrees by mapped points only (' + '; '.join(' and '.join(v) for v in SHARED.values()) + ' are one point each): says nothing about wrists, hands, ankles, feet or seams. '


def inside(folder, name):
    p = (folder / str(name)).resolve()
    if folder.resolve() not in p.parents: raise ValueError(f'{name} is outside the folder of the file that names it')
    return p


def gate(c):
    d = json.loads(c.file.read_text()); base = c.file.parent.resolve()
    if d.get('format') != 'art-records-1': raise ValueError('the file is not art-records-1')
    pack = inside(base, d['pack']); M = json.loads((pack / 'guides.json').read_text())
    if sha(pack / 'movement.json') != M['movement']['sha256']: return [line(AA.rec('ART-00', 'FAIL', None, [0, 0], None, 'the movement the pack was made of', 'movement.json in the pack is not the movement the pack says it was made of'), c.id)]
    lists = [x for _, p in c.parents('data') if p.suffix == '.json' for x in [json.loads(p.read_text())] if isinstance(x, dict) and isinstance(x.get('expected'), list)]
    return [line(f, c.id) for f in AA.check(M, json.loads((pack / 'movement.json').read_text()), json.loads(inside(base, d['observations']).read_text()), inside(base, d['cels']), None, AA.ledger(lists[0]) if len(lists) == 1 else None)]


def line(f, artifact):
    known = f['rule'] in ABOUT_RECORDS; v = f['verdict'] if known or f['verdict'] != 'PASS' else 'NEEDS REVIEW'; span = [list(f['frames'])]; done = v == 'PASS'
    return dict(rule=f['rule'], verdict=v, shot=f['shot'] or 'all', frames=f['frames'], entity=f['who'] or artifact, unit='frame', units=span if done else [], missing=[] if done else span, expected=f['expected'],
                observed=(SAYS if v != f['verdict'] else '') + f['observed'], evidence=dict(kind='measured' if known else 'proxy', source="the plan's list and the drawn files" if known else 'points named by an observer, mapped to joints of the older movement data', checker='finish/art_on_record.py', checker_version=VERSION))
