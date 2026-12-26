"""python3 series/cli.py COMMAND ...        Private root: --root, else SERIES_ROOT (one of them must be given). No API is called by any command.

  intake CHAPTER_DIR [--crops FOLDER_OR_LIST] [--records DIR]            write <root>/<series>/chNNN[-variant]/manifest.json, register the chapter
  load   --series ID [--recap-bible FILE] [--dot-bible FILE] [--bindings FILE] [--cast FILE] [--sheets VIEW_MANIFEST] [--chapter N --records-of MANIFEST]
                                                                         map existing bibles, cast, model sheets and sightings into the registry
  asset  --series ID CHARACTER [--state S] [--chapter N]                 the lookup the design stage and the drawing worker use
  resolve --series ID MANIFEST [--dot-bible FILE]                        which of the chapter's needs are existing assets, which are new work
  seed   MANIFEST [--cast FILE] [--series ID] [--plan SHOTS.py] [--out FILE]      draft shot list; with --plan, what it recovers of that plan
  check  --series ID [--no-files]                                        the gate over the whole registry
Exit 0 when the worst verdict is PASS, 3 when NEEDS REVIEW, 1 when FAIL."""
import argparse, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from series import intake, adapters, reuse, shotseed
from series.registry import Registry
from series.core import worst, write_json, root as ROOT

def show(G, quiet=False):
    for g in G:
        if not quiet or g['verdict'] != 'PASS': print(f"{g['verdict']:13}{g['rule']:8}{g['subject']}  |  expected {g['expected']}  |  observed {g['observed']}")
    w = worst(G); print('VERDICT', w); return {'PASS': 0, 'NEEDS REVIEW': 3, 'FAIL': 1}[w]
def load_into(R, recap_bible=None, dot_bible=None, bindings=None, cast=None, sheets=None, manifest=None):
    """The whole mapping, in the order that lets later sources add to earlier ones. -> gate records. Used by the CLI and by a runner."""
    G = []; B = json.loads(Path(bindings).read_text()) if bindings else {}; actors = {}
    if recap_bible:
        s, E = adapters.from_recap_bible(json.loads(Path(recap_bible).read_text(encoding='utf-8')), R.series_id)
        for k, v in s.items():
            if not R.d['series'].get(k): R.d['series'][k] = v
        for e in E: G += R.put(e)[0]
    if dot_bible:
        E, K, A = adapters.from_dot_bible(json.loads(Path(dot_bible).read_text(encoding='utf-8')), B)
        for e in E:
            old = R.get(e['id']); g, _ = R.put(e, mode='add'); G += g
            if old and old['status'] == 'inferred' and e['status'] == 'source-confirmed':      # research knew the name; a panel now shows the person
                g, _ = R.put(dict(id=e['id'], kind=old['kind'], status='source-confirmed'), mode='set'); G += g
        for k in K: G += R.put(k)[0]
    for i, b in sorted(B.items()):
        if b.get('actor'):
            actors[b['actor']] = i
            if R.get(i) and b['actor'] not in R.get(i)['aliases']: R.put(dict(id=i, kind=R.get(i)['kind'], aliases=[b['actor']]))      # the plan's and the rig's word for this person finds the entry
    C = adapters.from_cast(cast) if cast else {}
    for a, c in C.items():
        e = R.get(actors.get(a, ''))
        if e and e['level'] is None and c['level'] in (1, 2, 3): G += R.put(dict(id=e['id'], kind=e['kind'], level=c['level']), mode='set')[0]
    if manifest and C:
        seen, un = adapters.sightings(manifest, C)
        for a, ps in seen.items():
            if actors.get(a) and R.get(actors[a]): R.sighting(actors[a], manifest['chapter'], ps)
    if sheets:
        for a, asset in adapters.from_model_sheets(sheets).items():
            i = actors.get(a) or (R.find(a) or {}).get('id')
            if not i: G.append(dict(rule='SER-01', verdict='NEEDS REVIEW', subject=f'model sheet {a}', expected='an entry for the actor the sheet is of', observed='no entry or binding names this actor: the sheet is not linked')); continue
            st = (B.get(i) or {}).get('sheet_state'); asset['state'] = st; g, _ = R.add_asset(i, asset); G += [x for x in g if x['rule'] == 'SER-07']
    return G

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); ap.add_argument('--root'); sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('intake'); p.add_argument('chapter_dir'); p.add_argument('--crops'); p.add_argument('--records'); p.add_argument('--no-register', action='store_true')
    p = sub.add_parser('load'); p.add_argument('--series', required=True)
    for k in ('recap-bible', 'dot-bible', 'bindings', 'cast', 'sheets', 'manifest'): p.add_argument('--' + k)
    p = sub.add_parser('asset'); p.add_argument('--series', required=True); p.add_argument('character'); p.add_argument('--state'); p.add_argument('--chapter', type=int)
    p = sub.add_parser('resolve'); p.add_argument('--series', required=True); p.add_argument('manifest'); p.add_argument('--dot-bible'); p.add_argument('--out')
    p = sub.add_parser('seed'); p.add_argument('manifest'); p.add_argument('--cast'); p.add_argument('--series'); p.add_argument('--plan'); p.add_argument('--out')
    p = sub.add_parser('check'); p.add_argument('--series', required=True); p.add_argument('--no-files', action='store_true')
    a = ap.parse_args(argv); root = Path(a.root) if a.root else ROOT()
    if a.cmd == 'intake':
        M = intake.manifest(a.chapter_dir, a.crops, a.records); p = intake.write(M, root)
        if not a.no_register: R = Registry(root, M['series_id']); hit = R.register_chapter(M); R.save(); print('evidence changed in:', ', '.join(hit) or 'nothing')
        print(p); print(json.dumps(M['counts'])); print('manifest', M['manifest_sha256']); return show(M['gates'])
    if a.cmd == 'load':
        R = Registry(root, a.series); M = intake.load(a.manifest) if a.manifest else None
        G = load_into(R, a.recap_bible, a.dot_bible, a.bindings, a.cast, a.sheets, M); print('written' if R.save() else 'unchanged', R.path, 'revision', R.d['revision']); print(json.dumps(R.counts())); return show(G, quiet=True)
    if a.cmd == 'asset':
        r = Registry(root, a.series).design_asset(a.character, a.state, a.chapter); print(json.dumps(r, indent=1, ensure_ascii=False)); return {'PASS': 0, 'NEEDS REVIEW': 3, 'FAIL': 1}[r['verdict']]
    if a.cmd == 'resolve':
        R = Registry(root, a.series); M = intake.load(a.manifest); facts = json.loads(Path(a.dot_bible).read_text())['facts'] if a.dot_bible else None
        r = reuse.resolve(R, M['chapter'], reuse.needs(R, M, facts))
        if a.out: write_json(a.out, r)
        for x in r['rows']: print(f"{x['outcome']:15}{x['kind']:10}{str(x['entity'] or x['ref']):60}{str(x['state'] or ''):24}{x['why']}")
        print(json.dumps(r['total'])); return 0
    if a.cmd == 'seed':
        M = intake.load(a.manifest); C = adapters.from_cast(a.cast) if a.cast else {}; S = shotseed.seed(M, C, Registry(root, a.series) if a.series else None)
        out = Path(a.out) if a.out else Path(a.manifest).parent / 'shot-seed.json'; write_json(out, S); print(out); print(json.dumps(S['counts']))
        if a.plan: r = shotseed.recovery(S, a.plan); write_json(out.with_name('shot-seed-recovery.json'), r); print(json.dumps({k: v for k, v in r.items() if k != 'rows'}, indent=1))
        return 0
    if a.cmd == 'check': return show(Registry(root, a.series).check(files=not a.no_files), quiet=True)
if __name__ == '__main__': sys.exit(main())
