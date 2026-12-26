"""M12 SERIES SUITE (series/: intake int-1, registry ser-1, adapters, reuse, shot seed).
  python3 regress/m12_series.py [OUT.json]
A made-up series ("The Lantern Road", two chapters, invented people, invented words, files of random bytes) laid out the way the original
project stores a chapter. No real series data, no source picture, no API, no network. Everything between the made-up folders and the
answers is the real code. Exit 0 only when every test passes; a test that could not run is SKIP and is not a pass."""
import sys, json, os, copy, shutil, struct, tempfile, hashlib, subprocess, re
from pathlib import Path
R_ = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R_)); sys.dont_write_bytecode = True
from series import intake, adapters, reuse, shotseed, cli
from series.registry import Registry, validate
from series.core import sha_obj, sha_file, slugify, worst
T_ = Path(tempfile.mkdtemp(prefix='m12-')); OUT = []
def report(i, name, ok, detail, skip=False): OUT.append(dict(id=i, name=name, state='SKIP' if skip else 'ok' if ok else 'FAIL', detail=detail)); print(('SKIP ' if skip else 'ok   ' if ok else 'FAIL ') + f'{i:8}{name}  |  {detail}', flush=True)
def v(G, rule): X = [g['verdict'] for g in G if g['rule'] == rule]; return worst([dict(verdict=x) for x in X]) if X else 'absent'
def sha(b): return hashlib.sha256(b).hexdigest()
def png(w, h, salt): return b'\x89PNG\r\n\x1a\n' + struct.pack('>I', 13) + b'IHDR' + struct.pack('>II', w, h) + bytes([8, 2, 0, 0, 0]) + hashlib.sha256(salt.encode()).digest() * 4
SID = 'the-lantern-road'; SPOKEN = 'Carry the lantern past the ninth gate'      # a made-up line of dialogue: it must never reach a manifest

# ---------------- the made-up series, in the original project's layout
def person(who, box, action, conf='certain'): return dict(who=who, how_identified='made up', confidence=conf, box=box, action_now=action, pose=action)
def record(short, size, chars=(), elements=(), text=(), setting='a made-up road', changed=''):
    return dict(panel=short, summary='made up', setting=setting, characters=list(chars), elements=[dict(kind=k, name=n) for k, n in elements], text=[dict(kind=k) for k in text],
                what_must_move=[], forces_and_direction='', change_since_previous_panel=changed, unsure_about=[], size_px=list(size))
CH1 = [  # id, role, (w,h), description, record or None
 ('page001_panel_001', 'credits', (40, 20), 'Credits card.', None),
 ('page002_panel_001', 'art', (60, 90), 'Mira Voss runs along the road holding a brass lantern.', record('002_001', (60, 90), [person('MIRA (Mira Voss)', [10, 5, 80, 95], 'Running flat out, holding the lantern')], [('prop', 'Brass lantern')], ['speech'])),
 ('page002_panel_002', 'bubble', (30, 10), '', None),
 ('page002_panel_003', 'art', (60, 40), 'A flash of green fire over the road.', record('002_003', (60, 40), [], [('fire', 'Green fire')], [], changed='the fire appears')),
 ('page002_panel_004', 'art', (60, 40), 'The fire spreads; nobody in view.', record('002_004', (60, 40), [], [('fire', 'Green fire'), ('smoke_dust', 'Smoke')])),
 ('page003_panel_001', 'art', (60, 90), 'Mira Voss catches Old Tobren as he falls. Two gate guards watch.', record('003_001', (60, 90), [person('MIRA (Mira Voss)', [5, 30, 50, 95], 'Catches him as he falls'), person('TOBREN, the old ferryman', [40, 35, 90, 95], 'Collapsing, coughing'), person('Gate guard at left', [0, 10, 12, 40], 'Standing', 'likely'), person('A hooded stranger', [80, 5, 98, 30], 'Watching', 'unsure')], [('weapon', 'Guard spear')], ['speech', 'thought'], changed='they have met')),
 ('page003_panel_002', 'art', (60, 40), 'A quiet street.', None)]
CH2 = [
 ('page001_panel_001', 'art', (60, 90), 'Mira Voss in a grey travelling cloak walks into the Salt Market.', record('001_001', (60, 90), [person('MIRA (Mira Voss)', [20, 10, 70, 95], 'Walking in')], [('building', 'Market arch')])),
 ('page001_panel_002', 'art', (60, 90), 'A stranger called Ilsen Dray lifts the brass lantern from a stall.', record('001_002', (60, 90), [person('Ilsen Dray', [20, 10, 70, 95], 'Lifting the lantern')], [('prop', 'Brass lantern')])),
 ('page002_panel_001', 'art', (60, 90), 'Old Tobren waits by the ferry.', record('002_001', (60, 90), [person('TOBREN', [20, 10, 70, 95], 'Standing by the ferry')], []))]
CAST = [dict(id='mira', level=1, name='Mira Voss', match=['mira']), dict(id='tobren', level=2, name='Old Tobren', match=['tobren']), dict(id='guards', level=3, name='Gate guards', match=['guard']), dict(id='others', level=3, name='Not matched', match=[''])]
BIBLE = dict(series_id=SID, canonical_title='The Lantern Road', aliases=['Lantern Road'], world_setting=dict(universe='A made-up river country.', premise='A girl carries a lantern.'),
             characters=[dict(name='Mira Voss', aliases=['The Lantern Girl'], gender='female', pronouns='she/her', role='Lead', visual_cues='Short dark hair', relationships='Ward of Tobren', origin='research', source_tiers=['official']),
                         dict(name='Old Tobren', aliases=['The Ferryman'], pronouns='he/him', role='Ferryman')], suggested_characters=['Gate'], research=dict(at='made up', model='none', sources=[1], claims=[1, 2], story_verified=False))
def chapter(n, panels, salt='', with_crops=True, extra_script=()):
    D = T_ / f'src{salt}' / f'{SID}_{n}'; shutil.rmtree(D, ignore_errors=True); (D / 'crops').mkdir(parents=True); (D / 'pages').mkdir(); (D / 'records').mkdir()
    desc = []; script = []; segs = []; t = 0.0
    for k, (i, role, (w, h), text, rec_) in enumerate(panels):
        desc.append(dict(panel_id=i, file=f'{i}.png', width=w, height=h, bbox=[0, 0, w, h], ocr_text=SPOKEN if role == 'bubble' else '', visual_description=text, lines=[dict(text=SPOKEN, type='speech', speaker=None)] if role == 'bubble' else [], source='made-up', ok=True, role=role))
        if with_crops: (D / 'crops' / f'{i}.png').write_bytes(png(w, h, f'{n}{i}'))
        if rec_: (D / 'records' / (i[4:7] + '_' + i[14:17] + '.json')).write_text(json.dumps(rec_))
        if role == 'art': script.append(dict(scene_id=k, panel_ids=[i], text='Some made up narration here', silent=False)); segs.append(dict(seg_index=len(segs), panel_id=i, start=t, end=t + 4.0, beats=[dict(index=0)])); t += 4.0
    script += list(extra_script)
    for pg in sorted({i[4:7] for i, *_ in panels}): (D / 'pages' / f'{pg}.webp').write_bytes(hashlib.sha256(f'{n}{pg}'.encode()).digest() * 8)
    for f, o in (('descriptions.json', desc), ('script.json', script), ('segments.json', segs), ('series_bible.json', BIBLE), ('source_review.json', dict(version=1, transfers={'page002_panel_002': 'page002_panel_001'} if n == 1 else {})),
                 ('project.json', dict(id=f'{SID}_{n}', url=f'https://example.test/comics/the-lantern-road-1a2b3c4d/chapter/{n}', series='The Lantern Road', chapter=str(n), duration=t, n_segments=len(segs)))): (D / f).write_text(json.dumps(o))
    return D
D1 = chapter(1, CH1); D2 = chapter(2, CH2); (T_ / 'cast.json').write_text(json.dumps(CAST))
SH = T_ / 'sheets'; (SH / 'mira').mkdir(parents=True); (SH / 'tobren').mkdir()
VM = {}
for a in ('mira', 'tobren'):
    views = []
    for role in ('front', 'side'):
        b = png(48, 96, a + role); (SH / a / f'{role}.png').write_bytes(b); views.append(dict(role=role, file=f'{a}/{role}.png', sha256=sha(b)))
    VM[a] = dict(views=views)
(SH / 'view-manifest.json').write_text(json.dumps(VM))
BIND = {f'{SID}:mira-voss': dict(actor='mira', sheet_state='travel-1'), f'{SID}:old-tobren': dict(actor='tobren')}; (T_ / 'bindings.json').write_text(json.dumps(BIND))
MIRA, TOB = f'{SID}:mira-voss', f'{SID}:old-tobren'
def ev(M, pid, kind='crop', note=None): p = next(x for x in M['panels'] if x['id'] == pid); return dict(chapter=M['chapter'], panel=pid, kind=kind, sha256=p['crop']['sha256'] if kind == 'crop' else p['record']['sha256'], note=note)
def build(root, M1):
    """Chapter 1 into a fresh registry: bible, cast, panel evidence, one costume state, two draft sheets, a prop with no asset."""
    R = Registry(root, SID); R.register_chapter(M1)
    cli.load_into(R, recap_bible=D1 / 'series_bible.json', cast=T_ / 'cast.json', bindings=T_ / 'bindings.json', manifest=M1)
    R.put(dict(id=MIRA, kind='character', status='source-confirmed', evidence=[ev(M1, 'page002_panel_001')]), mode='set')
    R.put(dict(id=TOB, kind='character', status='source-confirmed', evidence=[ev(M1, 'page003_panel_001')]), mode='set')
    R.put(dict(id=f'{MIRA}#travel-1', kind='costume', owner=MIRA, state='travel-1', status='source-confirmed', evidence=[ev(M1, 'page002_panel_001', 'record')]))
    R.put(dict(id=f'{SID}:brass-lantern', kind='prop', name='Brass lantern', status='source-confirmed', evidence=[ev(M1, 'page002_panel_001')]))
    G = cli.load_into(R, bindings=T_ / 'bindings.json', sheets=SH / 'view-manifest.json'); R.save(); return R, G

# ---------------- intake
M1 = intake.manifest(D1, records=D1 / 'records'); M1b = intake.manifest(D1, records=D1 / 'records'); p1 = intake.write(M1, T_ / 'root'); t0 = p1.stat().st_mtime_ns; b0 = p1.read_bytes(); intake.write(M1b, T_ / 'root')
report('M12-01', 'intake is deterministic and idempotent', M1 == M1b and p1.read_bytes() == b0 and p1.stat().st_mtime_ns == t0 and intake.load(p1)['manifest_sha256'] == M1['manifest_sha256'], f"manifest {M1['manifest_sha256'][:12]} twice; the second write touched nothing")
txt = p1.read_text(); made = sorted(str(x.relative_to(T_ / 'root')) for x in (T_ / 'root').rglob('*') if x.is_file())
report('M12-02', 'intake copies no pixels and no words', SPOKEN not in txt and 'made up narration' not in txt and 'Mira' not in txt and made == [f'{SID}/ch001/manifest.json'] and all(p['crop']['sha256'] == sha_file(D1 / 'crops' / f"{p['id']}.png") for p in M1['panels']),
       f'files written: {made}; dialogue, narration and description text absent; 7 crops referenced by path and hash')
report('M12-03', 'reading order, roles, narration and records are carried', [p['short'] for p in M1['panels']][:3] == ['001_001', '002_001', '002_002'] and M1['counts']['roles'] == dict(credits=1, art=5, bubble=1) and M1['panels'][1]['narration']['segments'] == [dict(id=0, start=0.0, end=4.0)]
       and M1['counts']['analysis_records'] == 4 and M1['panels'][2]['transfer_to'] == 'page002_panel_001' and v(M1['gates'], 'INT-06') == 'NEEDS REVIEW' and M1['series_id'] == SID and M1['chapter'] == 1 and M1['recap']['note'] == intake.NOTE,
       f"{M1['counts']}; INT-06 {v(M1['gates'], 'INT-06')} (one art panel has no record)")
Dx = chapter(1, CH1, salt='x', extra_script=[dict(scene_id=99, panel_ids=['page009_panel_009'], text='x')]); os.remove(Dx / 'crops' / 'page003_panel_002.png'); (Dx / 'crops' / 'page002_panel_003.png').write_bytes(png(61, 40, 'wrong size'))
Mx = intake.manifest(Dx)
L = dict(records=[dict(panel_id=p['id'], crop_path=p['crop']['path'], sha256=p['crop']['sha256'], dimensions=[p['width'], p['height']], status='EXACT') for p in M1['panels']]); L['records'][1]['sha256'] = 'f' * 64; (T_ / 'list.json').write_text(json.dumps(L)); Ml = intake.manifest(D1, crops=T_ / 'list.json')
Dy = chapter(1, [CH1[1], CH1[0]] + CH1[2:], salt='y'); My = intake.manifest(Dy)
report('M12-04', 'intake gates catch a broken chapter', v(Mx['gates'], 'INT-04') == 'FAIL' and v(Mx['gates'], 'INT-02') == 'NEEDS REVIEW' and v(Mx['gates'], 'INT-03') == 'FAIL' and v(Ml['gates'], 'INT-03') == 'FAIL' and v(My['gates'], 'INT-01') == 'FAIL' and v(M1['gates'], 'INT-03') == 'PASS' and Ml['panels'][1]['crop']['status'] == 'hash differs from the list',
       f"unknown script panel INT-04 {v(Mx['gates'], 'INT-04')}; missing crop INT-02 {v(Mx['gates'], 'INT-02')}; wrong size INT-03 {v(Mx['gates'], 'INT-03')}; listed hash wrong INT-03 {v(Ml['gates'], 'INT-03')}; out of order INT-01 {v(My['gates'], 'INT-01')}")
Dh = T_ / 'hw' / f'{SID}_3'; Dh.mkdir(parents=True); (Dh / 'panels.json').write_text(json.dumps([dict(panel_id='page001_panel_001', w=60, h=90)])); (Dh / 'handover.json').write_text(json.dumps(dict(panels=[dict(panel_id='page001_panel_001', visual_description='Mira Voss by the river.', ocr_text='')], lines=[dict(panel='page001_panel_001', text='made up', scene=1)])))
(Dh / 'brief.json').write_text(json.dumps(dict(series=dict(title='The Lantern Road', chapter='3'), url='https://example.test/comics/the-lantern-road-1a2b3c4d/chapter/3'))); Mh = intake.manifest(Dh)
report('M12-05', 'the hand-written layout is read; text only is said', Mh['layout'] == 'hand-written' and Mh['chapter'] == 3 and Mh['series_id'] == SID and v(Mh['gates'], 'INT-02') == 'NEEDS REVIEW' and Mh['panels'][0]['crop'] is None and Mh['panels'][0]['narration']['scenes'] == [1], f"chapter {Mh['chapter']}, 1 panel, crop None, INT-02 {v(Mh['gates'], 'INT-02')}")

# ---------------- the original project's data model
ORIG = Path(os.environ['MANHWA_RECAP_SRC']) / 'series_bible.py' if os.environ.get('MANHWA_RECAP_SRC') else None; SB = None      # the original project's source folder, when it is on this machine
if ORIG is not None and ORIG.exists():
    import importlib.util; sp = importlib.util.spec_from_file_location('orig_series_bible', ORIG); SB = importlib.util.module_from_spec(sp); sp.loader.exec_module(SB)      # definitions only; nothing in it is called that writes
W_ = ['A Regressors Tale-3ec3b16f', 'The  Lantern_Road!', '', 'Solo: Leveling 2', 'x-deadbeef']
report('M12-06', "one series id in both projects (the original's slug rule)", SB is not None and all(slugify(w) == SB.slugify(w) for w in W_), f'{len(W_)} titles slug the same as series_bible.slugify' if SB else 'the original project is not on this machine: not compared', skip=SB is None)
ser, E = adapters.from_recap_bible(BIBLE); Rb = Registry(T_ / 'rb', SID); Rb.d['series'].update(ser); G = [g for e in E for g in Rb.put(e)[0]]; back = adapters.to_recap_bible(Rb)
same = all({k: c.get(k) for k in ('name', 'aliases', 'gender', 'pronouns', 'role', 'visual_cues', 'relationships')} == {k: b.get(k) for k in ('name', 'aliases', 'gender', 'pronouns', 'role', 'visual_cues', 'relationships')} for c, b in zip(BIBLE['characters'], back['characters']))
reads = None
if SB: reads = all(n in SB.format_for_vision(back) + SB.format_for_narrator(back) for n in ('Mira Voss', 'Old Tobren'))
report('M12-07', "the original bible maps in and back out; its cast is never 'confirmed'", len(E) == 2 and all(e['status'] == 'inferred' and e['basis'] and not e.get('evidence') for e in E) and same and back['canonical_title'] == 'The Lantern Road' and back['world_setting'] == BIBLE['world_setting'] and reads is not False and Rb.d['series']['upstream']['unresolved_names'] == 1,
       f"2 characters in as inferred with basis; all cast fields come back unchanged; original format_for_vision/narrator accept the export: {reads if SB else 'not run (original absent)'}")
Pb = T_ / 'proj'; (Pb / '_series_bibles').mkdir(parents=True); (Pb / '_series_bibles' / f'{SID}.json').write_text('{}'); before = sorted(str(x) for x in Pb.rglob('*'))
report('M12-08', 'the bible file is found without writing to the original', adapters.recap_bible_file('The Lantern Road-1a2b3c4d', None, Pb) == Pb / '_series_bibles' / f'{SID}.json' and adapters.recap_bible_file('nothing', None, Pb) is None and adapters.recap_bible_file(SID, D1, Pb) == D1 / 'series_bible.json' and sorted(str(x) for x in Pb.rglob('*')) == before,
       'project-local first, then _series_bibles/<slug>.json; an unknown series gives None and no seed file is created')

# ---------------- status rules
Rs = Registry(T_ / 'rs', SID); H = 'a' * 64
bad = [('confirmed with no evidence', dict(id='s:a', kind='character', status='source-confirmed'), 'SER-02'), ('evidence with no hash', dict(id='s:b', kind='prop', status='source-confirmed', evidence=[dict(chapter=1, panel='page001_panel_001')]), 'SER-02'),
       ('inferred with no basis', dict(id='s:c', kind='location', status='inferred'), 'SER-04'), ('designed with no reason', dict(id='s:d', kind='effect', status='designed'), 'SER-04'),
       ('costume with no owner', dict(id='s:e', kind='costume', state='x', status='designed', basis='our own design for the test'), 'SER-06'), ('unknown kind', dict(id='s:f', kind='vehicle', status='designed', basis='our own design'), 'SER-01'), ('unknown status', dict(id='s:g', kind='prop', status='confirmed'), 'SER-01')]
res = [(n, v(Rs.put(e)[0], r), Rs.get(e['id'])) for n, e, r in bad]
report('M12-09', 'entries that break a status rule are refused and not stored', all(x == 'FAIL' and g is None for _, x, g in res) and not Rs.entries(), '; '.join(f'{n}: {x}' for n, x, _ in res))
g1, c1 = Rs.put(dict(id='s:h', kind='character', status='source-confirmed', evidence=[dict(chapter=1, panel='page001_panel_001', kind='record', sha256=H)])); g2, c2 = Rs.put(dict(id='s:i', kind='location', status='designed', basis='our own design: the source never shows the far bank'))
g3, c3 = Rs.put(dict(id='s:j', kind='character', level=2, status='inferred', basis=dict(text='named in the bible only')))
report('M12-10', 'what is allowed, and what is only for review', c1 and c2 and c3 and v(g1, 'SER-03') == 'NEEDS REVIEW' and v(g1, 'SER-05') == 'NEEDS REVIEW' and v(g2, 'SER-04') == 'PASS' and v(g3, 'SER-05') == 'PASS' and Rs.get('s:h')['name'] is None and Rs.get('s:h')['level'] is None and Rs.get('s:i')['status'] == 'designed',
       f"text-only evidence SER-03 {v(g1, 'SER-03')}; no level SER-05 {v(g1, 'SER-05')}; designed with a reason stored as designed; unknown name and level stay None")

# ---------------- versions
Rv = Registry(T_ / 'rv', SID); e0 = dict(id='s:k', kind='prop', name='Oar', status='designed', basis='our own design for the test'); _, a = Rv.put(e0); _, b = Rv.put(e0); s1 = Rv.save(); s2 = Rv.save(); h1 = Rv.get('s:k')['sha256']
_, c = Rv.put(dict(id='s:k', kind='prop', name='Long oar'), mode='set'); _, d = Rv.put(dict(id='s:k', kind='prop', name='Never'), mode='add'); s3 = Rv.save(); e = Registry(T_ / 'rv', SID).get('s:k')
report('M12-11', 'versions: a change makes one, a repeat makes none, old ones stay', a and not b and s1 and not s2 and c and not d and s3 and e['version'] == 2 and e['name'] == 'Long oar' and [x['version'] for x in e['history']] == [1, 2] and Rv.version_of('s:k', 1)['name'] == 'Oar' and Rv.version_of('s:k', 1)['sha256'] == h1 and Rv.d['revision'] == 2 and (Rv.dir / 'objects' / f'{h1}.json').exists(),
       f"put twice: 1 version; changed name: version 2; mode add left the name alone; version 1 read back from objects/{h1[:12]}.json; registry revision {Rv.d['revision']}")
Ra, Ga = build(T_ / 'ra', M1); Rb2, _ = build(T_ / 'rb2', M1); b1 = Ra.path.read_bytes(); t1 = Ra.path.stat().st_mtime_ns; Ra2, _ = build(T_ / 'ra', M1)
report('M12-12', 'loading a chapter is idempotent', b1 == Rb2.path.read_bytes() and Ra.path.read_bytes() == b1 and Ra.path.stat().st_mtime_ns == t1 and Ra2.d['revision'] == Ra.d['revision'], f"two fresh loads give the same bytes ({Ra.d['registry_sha256'][:12]}); a second load of the same folder wrote nothing; revision stays {Ra.d['revision']}")

# ---------------- the lookup
k0 = Ra.design_asset('mira', 'travel-1'); k1 = Ra.design_asset('Mira Voss', chapter=1); k2 = Ra.design_asset('The Lantern Girl', 'travel-1', chapter=7); kt = Ra.design_asset('tobren')
report('M12-13', 'lookup: a draft is a draft, by id, name or alias, with one cache key', k0['verdict'] == 'NEEDS REVIEW' and k0['rule'] == 'SER-12' and k0['action'] == 'reuse' and k0['asset_status'] == 'draft' and len(k0['asset']['files']) == 2 and k0['cache_key'] == k1['cache_key'] == k2['cache_key'] and k1['state'] == 'travel-1' and 'state_basis' in k1 and kt['action'] == 'reuse' and kt['cache_key'] != k0['cache_key'] and 'descriptor' not in k0 and k0['level'] == 1,
       f"mira/travel-1 {k0['verdict']} ({k0['rule']}); same key {k0['cache_key'][:12]} asked by actor id, name, alias, at chapter 1 and 7; state found from the chapter when not named")
ku = Ra.design_asset('nobody'); kn = Ra.design_asset('mira', 'festival'); kp = Ra.design_asset('Brass lantern'); kb = Ra.design_asset('mira')
report('M12-14', 'lookup: nothing is invented when there is nothing', ku['verdict'] == 'FAIL' and ku['asset'] is None and ku['action'] == 'none' and ku['entity'] is None and kn['action'] == 'design' and kn['asset'] is None and kn['other_states'] == ['travel-1'] and kp['action'] == 'design' and kp['asset'] is None and kp['cache_key'] and kb['action'] == 'design' and kb['asset'] is None,
       f"unknown name: {ku['action']}, asset None; a state with no design: {kn['action']} (assets exist for {kn['other_states']}, not substituted); a prop with no asset: {kp['action']}; no state named and no chapter: {kb['action']}")
Rp = Registry(T_ / 'ra', SID); ga, ca = Rp.approve(MIRA, 'model-sheet', 'made-up art director', 'test approval', state='travel-1'); kA = Rp.design_asset('mira', 'travel-1'); gf, cf = Rp.approve(MIRA, 'model-sheet', '', 'no name', state='travel-1')
Rp.put(dict(id='s:fx', kind='character', level=3, status='designed', basis='a fixture for the test', fixture=True)); Rp.add_asset('s:fx', dict(asset_id='model-sheet', files=[dict(role='front', path='x.png', sha256=H)])); gx, cx = Rp.approve('s:fx', 'model-sheet', 'someone', 'x')
nf = [dict(role=f['role'], path=f['path'], sha256=('b' * 64 if f['role'] == 'front' else f['sha256'])) for f in kA['asset']['files']]; Rp.add_asset(MIRA, dict(asset_id='model-sheet', state='travel-1', status='approved', files=nf)); kN = Rp.design_asset('mira', 'travel-1')
report('M12-15', 'approval covers exactly the files it was given for', ca and kA['verdict'] == 'PASS' and kA['asset_status'] == 'approved' and kA['cache_key'] == k0['cache_key'] and not cf and not cx and v(gx, 'SER-07') == 'FAIL' and kN['asset_status'] == 'draft' and kN['asset']['version'] == 2 and kN['cache_key'] != kA['cache_key'] and kN['asset']['history'][0]['status'] == 'approved',
       f"approved: {kA['verdict']}; no approver refused; a fixture refused; new files: version {kN['asset']['version']}, back to {kN['asset_status']} with a new cache key (an 'approved' claim without an approval is stored as draft)")

# ---------------- reuse across two chapters
M2 = intake.manifest(D2, records=D2 / 'records'); Ra.register_chapter(M2)
facts = [dict(id='2.mira.cloak', chapter=2, entity_id=MIRA, domain='visual', field='costume', evidence=[dict(panel_id='page001_panel_001')]), dict(id='2.market', chapter=2, entity_id=f'{SID}:salt-market', domain='environment', field='architecture', evidence=[dict(panel_id='page001_panel_001')])]
Ra.put(dict(id=f'{MIRA}#2.mira.cloak', kind='costume', owner=MIRA, state='2.mira.cloak', status='source-confirmed', evidence=[ev(M2, 'page001_panel_001')]))
N = reuse.needs(Ra, M2, facts, declared=[dict(name='Ilsen Dray', type='character')]); r = reuse.resolve(Ra, 2, N); O = {(x['entity'] or x['ref']): x['outcome'] for x in r['rows']}
want = {MIRA: 'new-state', TOB: 'reuse', f'{SID}:brass-lantern': 'known-no-asset', f'{SID}:salt-market': 'new', 'Ilsen Dray': 'new'}
kt2 = Ra.design_asset('tobren', chapter=2)
report('M12-16', 'a second chapter: what is reused and what is new work', O == want and r['total'] == {'new-state': 1, 'reuse': 1, 'known-no-asset': 1, 'new': 2} and kt2['cache_key'] == kt['cache_key'] and next(x for x in r['rows'] if x['entity'] == TOB)['cache_key'] == kt['cache_key'] and next(x for x in r['rows'] if x['entity'] == MIRA)['state'] == '2.mira.cloak',
       f"{r['total']} of {r['needs']} needs; the unchanged character keeps cache key {kt['cache_key'][:12]} in chapter 2; the lead needs only the new costume state")
Ra.put(dict(id=f'{SID}:ilsen-dray', kind='character', name='Ilsen Dray', level=2, status='source-confirmed', evidence=[ev(M2, 'page001_panel_002')])); early = Ra.design_asset('Ilsen Dray', chapter=1); late = Ra.design_asset('Ilsen Dray', chapter=2)
report('M12-17', 'nothing from a later chapter is given to an earlier one', early['verdict'] == 'FAIL' and early['rule'] == 'SER-11' and early['entity'] is None and early['asset'] is None and late['rule'] != 'SER-11' and late['entity'] == f'{SID}:ilsen-dray', f"asked at chapter 1: {early['rule']} {early['verdict']}, nothing returned; asked at chapter 2: {late['action']}")

# ---------------- changed evidence
Rc, _ = build(T_ / 'rc', M1); kM = Rc.design_asset('mira', 'travel-1'); kT = Rc.design_asset('tobren'); Rc.sighting(TOB, 2, ['page002_panel_001']); Rc.put(dict(id=TOB, kind='character', evidence=[ev(M1, 'page003_panel_001', 'record')]))
kT1 = Rc.design_asset('tobren'); added_ok = kT1['cache_key'] == kT['cache_key'] and kT1['action'] == 'reuse' and Rc.get(TOB)['last_seen'] == 2
Dc = chapter(1, CH1, salt='c'); (Dc / 'crops' / 'page002_panel_001.png').write_bytes(png(60, 90, 'the redrawn panel')); Mc = intake.manifest(Dc, records=Dc / 'records'); hit = Rc.register_chapter(Mc)
sM = Rc.design_asset('mira', 'travel-1'); sT = Rc.design_asset('tobren'); Gc = Rc.check(); st = sorted({g['subject'] for g in Gc if g['rule'] == 'SER-10' and g['verdict'] == 'FAIL'})
report('M12-18', 'new evidence and new sightings make nothing stale', added_ok, f"a sighting in chapter 2 and one more evidence item: same cache key {kT1['cache_key'][:12]}, still {kT1['action']}; last seen {Rc.get(TOB)['last_seen']}")
report('M12-19', 'changed evidence invalidates only the asset that rests on it', Mc['manifest_sha256'] != M1['manifest_sha256'] and sorted(hit) == sorted([MIRA, f'{SID}:brass-lantern']) and sM['verdict'] == 'FAIL' and sM['action'] == 'redesign' and sM['rule'] == 'SER-10' and sM['stale'] and sM['cache_key'] == kM['cache_key']
       and sT['action'] == 'reuse' and sT['cache_key'] == kT['cache_key'] and st == [f'{MIRA} / model-sheet'] and v(Gc, 'SER-09') in ('absent', 'PASS'),
       f"one crop redrawn: evidence moved in {len(hit)} entries; {sM['subject']} {sM['action']} ({sM['observed'][:60]}...); the other character still {sT['action']} with the same key; check() SER-10 fails for {st}")
Rc.add_asset(MIRA, dict(asset_id='model-sheet', state='travel-1', files=[dict(role=f['role'], path=f['path'], sha256='c' * 64) for f in sM['asset']['files']])); rM = Rc.design_asset('mira', 'travel-1')
report('M12-20', 'a redesign on the new evidence is current again', rM['action'] == 'reuse' and rM['asset']['version'] == 2 and rM['cache_key'] != kM['cache_key'], f"version {rM['asset']['version']}, {rM['action']}, new cache key")

# ---------------- files and tampering
Rf, _ = build(T_ / 'rf', M1); G0 = Rf.check(); (SH / 'tobren' / 'side.png').write_bytes(b'changed'); G1 = Rf.check(); bad8 = [g['subject'] for g in G1 if g['rule'] == 'SER-08' and g['verdict'] == 'FAIL']; (SH / 'tobren' / 'side.png').write_bytes(png(48, 96, 'tobrenside'))
d = json.loads(Rf.path.read_text()); d['entries'][MIRA]['status'] = 'designed'; (T_ / 'rf2' / SID).mkdir(parents=True); (T_ / 'rf2' / SID / 'registry.json').write_text(json.dumps(d))
try: Registry(T_ / 'rf2', SID); tam = False
except SystemExit: tam = True
unreg = Registry(T_ / 'ru', SID); unreg.put(dict(id='s:z', kind='prop', status='source-confirmed', evidence=[dict(chapter=5, panel='page001_panel_001', sha256=H)])); Gu = unreg.check()
Rw = Registry(T_ / 'rf', SID); Rw.put(dict(id=TOB, kind='character', evidence=[dict(chapter=1, panel='page009_panel_009', sha256=H)])); Gw = Rw.check()
report('M12-21', 'files, tampering and evidence that points nowhere are caught', v(G0, 'SER-08') == 'PASS' and bad8 == [f'{TOB} / model-sheet'] and tam and v(Gu, 'SER-09') == 'NEEDS REVIEW' and v(Gw, 'SER-09') == 'FAIL',
       f"a sheet file changed on disk: SER-08 FAIL for {bad8}; a hand-edited registry.json is refused on load; evidence from an unregistered chapter SER-09 {v(Gu, 'SER-09')}; from a panel the chapter does not have SER-09 {v(Gw, 'SER-09')}")

# ---------------- shot seed
C = adapters.from_cast(T_ / 'cast.json'); S = shotseed.seed(M1, C, Ra); S2 = shotseed.seed(intake.manifest(D1, records=D1 / 'records'), C, Ra); s = {x['id']: x for x in S['shots']}
ok = (S['counts']['shots'] == 3 and [x['source_panels'] for x in S['shots']] == [['002_001'], ['002_003', '002_004'], ['003_001']] and [a['actor'] for a in s['S001']['actors']] == ['mira'] and s['S001']['actors'][0]['entity'] == MIRA and s['S001']['carried'][0]['panel'] == '002_002'
      and [a['actor'] for a in s['S003']['actors']] == ['mira', 'tobren'] and len(s['S003']['unresolved']) == 2 and s['S003']['unresolved'][0]['group'] == 'guards' and s['S003']['unresolved'][1]['group'] is None and not s['S002']['people'] and s['S002']['effects'] == dict(fire=2, smoke_dust=1)
      and {'run', 'hold'} <= set(s['S001']['action_tags']['value']) and {'catch', 'fall'} <= set(s['S003']['action_tags']['value']) and s['S001']['props'] == ['Brass lantern'] and s['S001']['lines'] == dict(speech=1)
      and all(x['camera'] is None and x['duration'] is None and x['move'] is None and x['location']['entity'] is None and 'duration' in x['unknowns'] for x in S['shots']) and s['S001']['recap_ref']['seconds'] == 4.0
      and sorted(x['panel'] for x in S['excluded']) == ['001_001', '003_002'] and S['seed_sha256'] == S2['seed_sha256'] and S['gaps'] and S['gaps'][-1]['enter'] == ['mira', 'tobren'])
report('M12-22', 'shot seed: shots, actors, carried panels, explicit unknowns', ok, f"{S['counts']}; two panels with no people are one shot; the bubble rides on its panel; background and unnamed figures are listed unresolved, not guessed; camera, move, duration None; recap seconds kept only as a reference")
(T_ / 'plan.py').write_text("SHOTS=[dict(id='A',panel='new',focus='mira'),dict(id='B',panel='002_001',focus='mira'),dict(id='C',panel='002_003, 002_004',focus=None),dict(id='D',panel='new',focus='tobren'),dict(id='E',panel='003_001',focus='mira',extra=['tobren'],meet=[('mira','Rhand'),('tobren','neck')],enter=[dict(who='ilsen')])]\n")
rr = shotseed.recovery(S, T_ / 'plan.py')
report('M12-23', 'recovery against a hand-written plan is counted honestly', rr['plan_shots'] == 5 and rr['staged_from_panels'] == 3 and rr['new_drawings'] == 2 and rr['shots_exact'] == 3 and rr['new_shots_recovered'] == 0 and rr['shot_recovery_of_all'] == 0.6 and rr['actors'] == dict(rr['actors'], right=3, missing=1, extra=0, recall=0.75, precision=1.0) and rr['order_kept'] and rr['source_panels_in_plan'] == 4 and rr['source_panels_seeded'] == 4,
       f"3 of 3 panel-staged shots, 0 of 2 new drawings, {rr['shot_recovery_of_all']:.0%} of the whole plan; actors recall {rr['actors']['recall']} precision {rr['actors']['precision']}")

# ---------------- the command line, and no way out to a network
env = dict(os.environ, SERIES_ROOT=str(T_ / 'cliroot'), PYTHONDONTWRITEBYTECODE='1'); run = lambda *a: subprocess.run([sys.executable, str(R_ / 'series/cli.py'), *map(str, a)], capture_output=True, text=True, env=env)
c1 = run('intake', D1, '--records', D1 / 'records'); mp = T_ / 'cliroot' / SID / 'ch001' / 'manifest.json'; c2 = run('load', '--series', SID, '--recap-bible', D1 / 'series_bible.json', '--cast', T_ / 'cast.json', '--bindings', T_ / 'bindings.json', '--sheets', SH / 'view-manifest.json', '--manifest', mp)
c3 = run('asset', '--series', SID, 'mira', '--state', 'travel-1'); c4 = run('asset', '--series', SID, 'tobren'); c5 = run('seed', mp, '--cast', T_ / 'cast.json', '--series', SID, '--plan', T_ / 'plan.py'); c6 = run('load', '--series', SID, '--recap-bible', D1 / 'series_bible.json', '--cast', T_ / 'cast.json', '--bindings', T_ / 'bindings.json', '--sheets', SH / 'view-manifest.json', '--manifest', mp)
report('M12-24', 'the commands run end to end with honest exit codes', c1.returncode == 3 and mp.exists() and c2.returncode in (0, 3) and 'written' in c2.stdout and c3.returncode == 1 and c4.returncode == 3 and json.loads(c4.stdout)['action'] == 'reuse' and c5.returncode == 0 and (mp.parent / 'shot-seed.json').exists() and 'unchanged' in c6.stdout,
       f"intake exit {c1.returncode} (NEEDS REVIEW: an art panel has no record); load wrote, then 'unchanged' on repeat; asset for a state never registered exit {c3.returncode}; draft asset exit {c4.returncode}; seed exit {c5.returncode}" + ('' if c2.returncode in (0, 3) else ' | ' + c2.stderr[-300:]))
src = {f.name: f.read_text() for f in (R_ / 'series').glob('*.py')}; banned = re.compile(r'^\s*(?:import|from)\s+(urllib|requests|http|socket|subprocess|google|openai|anthropic|PIL|cv2|numpy)\b', re.M); hits = {n: banned.findall(t) for n, t in src.items() if banned.findall(t)}
words = [n for n, t in src.items() if re.search(r'asurascans|regressor|eunhyun|younghoon', t, re.I)]
report('M12-25', 'series/ cannot call out, and holds no real series data', not hits and not words and len(src) >= 7, f"{len(src)} files import no network, process, image or model library; no real series name in the code" if not hits and not words else f'imports {hits}; names in {words}')

bad = [o for o in OUT if o['state'] == 'FAIL']; sk = [o for o in OUT if o['state'] == 'SKIP']
print(f"\nM12 series: {len(OUT) - len(bad) - len(sk)} ok, {len(bad)} FAIL, {len(sk)} SKIP of {len(OUT)}")
if len(sys.argv) > 1: Path(sys.argv[1]).write_text(json.dumps(dict(suite='m12_series', ok=len(OUT) - len(bad) - len(sk), failed=len(bad), skipped=len(sk), tests=OUT), indent=1))
shutil.rmtree(T_, ignore_errors=True); sys.exit(1 if bad else 0)
