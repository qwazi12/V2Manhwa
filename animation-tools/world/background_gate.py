"""Manifest-bound E3 sampled background planning. Never final plate approval.

The registry supplied to background_plan is built only from the current
registered parent closure, not from a caller-provided registry or labels.
This adapter compares the exact derived output; it never renders art.
"""
import os
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(R/'studio'))
from manifest import Manifest, fingerprint, sha
from world import background_plan as B

RULES = 'background-record-1'
KIND = 'background-requests'
KINDS = {'motion': ('motion', 'motion-3'), 'camera': ('camera', 'camera-1'),
         'plan': ('picture-plan', 'picture-plan-2'),
         'layout': ('background-layout', B.LAYOUT),
         'plates': ('background-plate-catalog', B.PLATES)}
REGISTRY = [
    dict(id=f'BGR-0{i}',family='world',department='background',
         purpose=purpose,applies_to=applies_to,checker='world/background_gate.py:gate',
         inputs=['motion','camera','picture-plan','background-layout','background-plate-catalog','plate','background-requests'],
         unit='background-frame',tolerance='exact registration/replay; no visual inference',
         tolerance_source='immutable studio record and finite ray planner',severity='blocking',
         controls=[control],faults=[fault])
    for i,purpose,applies_to,control,fault in (
        (1,'exact registered evidence and full scoped deterministic replay',['studio'],'e3_background_gate:test_control','e3_background_gate:test_wrong_coverage'),
        (2,'sampled missing surfaces and depth ambiguity explicitly withheld',['environment','frame'],'e3_background_gate:test_signed_control','e3_background_gate:test_control'),
        (3,'separate exact plate owner approval not inferred',['studio'],'e3_background_gate:test_signed_control','e3_background_gate:test_control'),
        (4,'full pixel identity and visual source/world accuracy not proved by sampling',['environment','frame','material'],'e3_background_gate:test_signed_control','e3_background_gate:test_signed_control'))]
class Invalid(ValueError): pass

def need(ok, message):
    if not ok: raise Invalid(message)

def declared_paths(c):
    return {(Path(c.root)/f).resolve() for st in c.project.get('stages', [])
            if isinstance(st, dict) for f in st.get('files', []) if isinstance(f, str)}

def closure(m, i, declared):
    records = {}
    active = set()
    def walk(j):
        need(j not in active, 'cycle in manifest ancestors')
        if j in records: return
        active.add(j)
        a = m.d['artifacts'].get(j)
        need(isinstance(a, dict) and a.get('id') == j and type(a.get('version')) is int and a['version'] > 0,
             'missing/invalid registered record '+j)
        p = Path(os.path.abspath(m.root.resolve()/a['path']))
        need(p == p.resolve() and p.is_file(), 'missing/symlink registered artifact '+j)
        need(p.is_relative_to(m.root.resolve()) or p in declared or (a['kind']=='code' and p.is_relative_to(R.resolve())), 'outside declared input/root '+j)
        need(sha(p) == a['sha256'], 'changed registered bytes '+j)
        need(fingerprint(a['kind'],a['sha256'],a['parents'],a.get('shot'),a.get('frames'),a.get('draft'),a.get('draws')) == a['fp'],
             'changed manifest fingerprint '+j)
        need(len({v['id'] for v in a['parents']}) == len(a['parents']), 'duplicate parents '+j)
        records[j] = (p, a)
        for ref in a['parents']:
            walk(ref['id'])
            q = records[ref['id']][1]
            need(all(ref.get(k) == q[k] for k in ('id','version','fp','sha256')), 'stale ancestor '+ref['id'])
        active.remove(j)
    walk(i)
    return records

def direct(a, records, kind):
    return [x['id'] for x in a['parents'] if records[x['id']][1]['kind'] == kind]

def pin(a):
    return dict(id=a['id'],version=a['version'],sha256=a['sha256'])

def exact(c):
    need(c.m is not None and isinstance(c.id, str), 'ordinary manifest context required')
    m = Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    need(m.d.get('project') == c.m.d.get('project'), 'project changed')
    declared = declared_paths(c)
    records = closure(m,c.id,declared)
    need(all(c.m.d['artifacts'].get(i) == a for i,(p,a) in records.items()), 'manifest snapshot changed')
    path, a = records[c.id]
    need(a['kind'] == KIND and path == Path(c.file).resolve(), 'wrong live artifact/kind')
    reqs = []
    for j in direct(a,records,'data'):
        p = records[j][0]
        if p.suffix.lower() != '.json': continue
        try: d = B.read(p)
        except (ValueError,OSError,UnicodeError): continue
        if isinstance(d,dict) and d.get('format') == B.FORMAT: reqs.append((j,d))
    need(len(reqs) == 1, 'exact one registered request input required')
    req_id, request = reqs[0]
    ids = {}
    for name,(kind,fmt) in KINDS.items():
        js = direct(a,records,kind)
        need(len(js) == 1, 'exact one direct '+kind+' required')
        ids[name] = js[0]
        need(request['parents'].get(name) == pin(records[js[0]][1]), 'request parent differs from live '+kind)
    # Layout and catalog must themselves descend from the exact native
    # geometry/camera/plan; a sibling artifact cannot supply their lineage.
    upstream = {ids[n] for n in ('motion','camera','plan')}
    la = records[ids['layout']][1]
    ca = records[ids['plates']][1]
    need(upstream <= {v['id'] for v in la['parents']}, 'layout lacks exact movement/camera/plan parents')
    need(upstream|{ids['layout']} <= {v['id'] for v in ca['parents']}, 'catalog lacks exact layout/world/camera/plan parents')
    catalog = B.read(records[ids['plates']][0])
    plate_ids = []
    for p in catalog['plates']:
        j = p['asset']['id']
        need(j in direct(ca,records,'plate'), 'plate is not an exact direct catalog parent')
        b = records[j][1]
        need(p['asset']==pin(b), 'catalog plate differs from registered version')
        need(upstream|{ids['layout']} <= {v['id'] for v in b['parents']}, 'plate lacks exact guide/world/layout ancestry')
        need(not (b.get('draft') and p.get('approval') is not None), 'draft plate cannot carry approval')
        plate_ids.append(j)
    need(len(set(plate_ids)) == len(plate_ids) and set(plate_ids) == set(direct(ca,records,'plate')),
         'extra/duplicate/omitted catalog plates')
    # Only exact already checked files may be read. Use a shared physical
    # root (normally project root), never arbitrary directory lookup.
    ref_ids = list(ids.values()) + plate_ids
    base = Path(os.path.commonpath([str(records[j][0].parent) for j in ref_ids]))
    reg = {}
    for name,(_,fmt) in KINDS.items():
        j=ids[name]; p,b=records[j]
        reg[j]=dict(kind=fmt,version=b['version'],sha256=b['sha256'],path=str(p.relative_to(base)))
    for j in plate_ids:
        p,b=records[j]
        reg[j]=dict(kind='background-plate',version=b['version'],sha256=b['sha256'],path=str(p.relative_to(base)))
    registry=dict(format=B.REGISTRY_FORMAT,artifacts=reg)
    result = B.verify(B.read(path),request,registry,base,m.trust)
    frames = [f['frame'] for f in result['frames']]
    need(frames==list(range(len(frames))) and bool(frames), 'noncontiguous derived frame scope')
    need(a.get('shot') in (None,'all') and a.get('frames') in (None,[0,len(frames)-1]), 'registered scope differs from full derived frame coverage')
    again=Manifest(m.path,project=m.project,trust=m.trust)
    need(closure(again,c.id,declared)==records,'registered bytes/versions changed during verification')
    return result

def row(c, rule, verdict, message, units, kind='measured'):
    a=c.m.d['artifacts'][c.id] if c.m and c.id in c.m.d['artifacts'] else {}
    return dict(rule=rule,verdict=verdict,entity=c.id,unit='background-frame',
                shot=a.get('shot') or 'all',frames=a.get('frames'),
                units=units if verdict=='PASS' else [],missing=[] if verdict=='PASS' else units,
                observed=message,expected='exact registered sampled E3 plan, independent visual proof required',
                evidence=dict(kind=kind,source='current registered ancestry and exact E3 replay',
                              artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),
                              sha256=a.get('sha256'),checker='world/background_gate.py',checker_version=RULES))

def gate(c):
    try: result=exact(c)
    except (Exception,SystemExit) as e:
        return [row(c,'BGR-01','FAIL',str(e)[:240],[c.id])]
    frames=[f['frame'] for f in result['frames']]
    out=[row(c,'BGR-01','PASS',f'{len(frames)} frames exact sampled source/geometry/placement replay',frames)]
    missing=[f['frame'] for f in result['frames'] if f['issues']]
    if missing:
        out.append(row(c,'BGR-02','NEEDS REVIEW', f'{len(missing)} frames have sampled missing coverage, ambiguous depth or incomplete geometry',missing))
    if result['plate_approval_issues']:
        out.append(row(c,'BGR-03','NEEDS REVIEW','plate owner approval missing or invalid',[x['plate'] for x in result['plate_approval_issues']]))
    out.append(row(c,'BGR-04','NEEDS REVIEW','sampled planning is not final art, source material completeness, actor-free pixels, verified lighting or full-resolution depth',frames,'declared'))
    return out
