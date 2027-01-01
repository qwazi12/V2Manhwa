"""Exact diagnostic on-record replay; never approve geometry, motion or turns."""
from motion import navigation_worker as NW,worker as W
from world import state_gate as WG
RULES='navigation-proposal-record-1';KIND=NW.KIND

def need(ok,msg):
    if not ok:raise ValueError(msg)

def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id]
        return dict(rule='NAV-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:500],expected='exact registered draft geometry and source selected; reproduce actual numeric candidate/refusal, no motion adoption or owner approval',evidence=dict(kind='measured',source='live direct parent independent numeric replay',checker='motion/navigation_record.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'proposal must be diagnostic draft only')
        E={i:dict(path=f,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws'),**({'guard_parents':b['guard_parents']} if b.get('guard_parents') else {})) for p in a['parents'] for i in [p['id']] for b,f in [S[i]]}
        out=NW.build(E,diagnostic=True)
        need(c.file.read_bytes()==W.canon(out)+b'\n','stored proposal differs from exact native/geometry replay')
        need(WG.snapshot(c)[1]==S,'live selected source changed during replay')
        return [row('PASS','exact diagnostic proposal replay only: '+out['status']+'; source owner unverified, no layout or motion adopted')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id='NAV-01',family='navigation-proposal-record',purpose='exact source geometry selected and native diagnostic proposal/refusal reproduced',applies_to=['studio'],inputs=['plan-2','metric-layout-1','skeleton-1','navigation-geometry-source-1','navigation-constraint-selection-1'],unit='item',tolerance='exact registered bytes and native replay',tolerance_source='source plan/layout/rig and independently selected draft geometry; physical rules unchanged',department='layout',severity='blocking',checker='motion/navigation_record.py:gate',controls=['f6_navigation_runner:test_actual_runner_replays_native_and_hold'],faults=['f6_navigation_runner:test_wrong_source_and_guard_refused'])]
