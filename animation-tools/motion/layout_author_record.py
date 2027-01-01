"""Independent on-record replay of adaptive source role placement."""
from motion import layout_author as LA,worker as W
from world import record_worker as REC,state_gate as WG
from gates import rendered as RD
from pathlib import Path
RULES='adaptive-layout-record-1'
FORMAT='adaptive-rig-bindings-1'
KIND='adaptive-constraints'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def bindings(raw,rigs):
    b=W.exact_json(raw,'adaptive rig bindings')
    need(type(b) is dict and set(b)=={'format','bindings','rig_sha256'} and b['format']==FORMAT and type(b['bindings']) is dict and type(b['rig_sha256']) is dict,'invalid source role binding roster')
    need(set(b['rig_sha256'])==set(rigs)==set(b['bindings'].values()) and all(W.sha(rigs[k])==v for k,v in b['rig_sha256'].items()),'source role rig binding differs from independently registered exact rig bytes')
    return b['bindings']
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id]
        return dict(rule='ALA-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:300],expected='exact source plan + reusable kit + independently registered rig/prop geometry and role roster; draft only',evidence=dict(kind='measured',source='current selected independent numeric region author replay',checker='motion/layout_author_record.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'adaptive layout must be a draft')
        E={i:dict(path=f,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws')) for p in a['parents'] for i in [p['id']] for b,f in [S[i]]}
        pi,_=REC.pick(E,('plan-2',),('plan-2',));ki,_=REC.pick(E,('data',),(LA.FORMAT,));bi,B=REC.pick(E,('data',),(FORMAT,));pri,P=REC.pick(E,('data',),('metric-prop-geometry-1',))
        need(set(P)=={'format','props'} and type(P['props']) is dict,'invalid prop geometry roster')
        by={}
        for i,b in E.items():
            if b['kind']=='skeleton':
                data=W.read_json(E,i,{'skeleton'})[1]
                need(b['sha256'] not in by,'duplicate skeleton digest');by[b['sha256']]=data
        need(type(B.get('rig_sha256')) is dict and set(by)==set(B['rig_sha256'].values()),'missing/extra registered skeleton source')
        rigs={k:by[h] for k,h in B['rig_sha256'].items()};mapping=bindings(W.read_json(E,bi,{'data'})[1],rigs)
        pr=W.read_json(E,pi,{'plan-2'})[1];kr=W.read_json(E,ki,{'data'})[1]
        want,l,receipt=LA.compile(pr,kr,pins=dict(plan=E[pi]['sha256'],kit=E[ki]['sha256']),skeletons=rigs,rig_bindings=mapping,prop_assets=P['props'])
        need(c.file.read_bytes()==W.canon(want)+b'\n','adaptive output differs from independent source region replay')
        need(WG.snapshot(c)[1]==S,'selected inputs changed')
        return [row('PASS','exact draft source role/rig/prop/kit geometry region constraints reproduced; no source geometry approval')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id='ALA-01',family='adaptive-layout-record',purpose='adaptive finite region author replay on independently bound source roles',applies_to=['studio'],inputs=['plan-2','set-layout-kit-1','adaptive-rig-bindings-1','metric-prop-geometry-1','skeleton-1'],unit='item',tolerance='exact registered bytes/replay',tolerance_source='source plan and finite set geometry',department='layout',severity='blocking',checker='motion/layout_author_record.py:gate',controls=['adaptive_factory:test_actual_generic_author_stage','adaptive_supported_surfaces:test_two_actual_source_supported_stages'],faults=['adaptive_factory:test_guard_or_foreign_rig_refused','adaptive_supported_surfaces:test_foreign_support_wrong_destination_and_manual_coordinates_refused'])]
