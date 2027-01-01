"""Selected immutable diagnostic precipitation transport records, no media."""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from world import precipitation as P,record_worker as REC,state_gate as WG
from motion import worker as W
RULES='precipitation-record-1'
SPEC='precipitation-spec'
TRACK='precipitation-tracks'
FORMATS={'source':'story-source-1','reading':'reading-1','plan':'plan-2','motion':'motion-3','wind-source':'wind-1','wind-contract':'wind-adapter-contract-1','wind-pin':'wind-adapter-pin-1','wind-field':None,'spec':SPEC+'-1'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def selected(E):
    ids={r:REC.pick(E,(k,),(FORMATS[r],))[0] for r,k in P.KINDS.items() if r!='wind-field'}
    fields=[i for i,a in E.items() if a['kind']=='wind-field'];need(len(fields)==1,'exact one selected canonical wind field')
    ids['wind-field']=fields[0]
    used=set(ids.values());need(len(used)==len(ids) and all(i in used or v['kind'] in ('code','report') for i,v in E.items()),'foreign or duplicate selected precipitation role')
    for r,parents in [('plan',['source','reading']),('motion',['plan']),('wind-source',['motion']),('wind-contract',['motion','wind-source']),('wind-pin',['wind-source','wind-contract']),('wind-field',['motion','wind-source','wind-contract','wind-pin']),('spec',[k for k in ids if k!='spec'])]:
        REC.require_ancestors(E,ids[r],[ids[k] for k in parents])
    need({r['id'] for r in E[ids['spec']]['parents'] if r['id'] in used}==used-{ids['spec']},'spec lacks exact direct selected source ancestry')
    raw={r:W.read_json(E,i,{P.KINDS[r]})[1] for r,i in ids.items()}
    pins={r:REC.pin(i,E) for r,i in ids.items()}
    return raw,pins,ids
def build(E,*,diagnostic=False):
    need(diagnostic is True,'only explicitly authored diagnostic precipitation; no physical or art approval')
    raw,pins,_=selected(E)
    return {'precipitation-tracks.json':W.canon(P.simulate(raw,pins))+b'\n'}
def line(c,rule,v,why,units,kind='measured',unit='native-range',**extra):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit=unit,units=units if v=='PASS' else [],
                missing_units=[] if v=='PASS' else units,observed=str(why)[:300],expected='exact selected numeric collector candidate; actual native world/source, material and visual proof separate',
                evidence=dict(kind=kind,source='current registered source/weather/wind/native scope independent numerical replay',checker='world/precipitation_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),**extra)
def context(c,kind,include_own=False):
    m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==kind and a.get('draft') is True,'precipitation record must stay distinct draft')
    ids=[p['id'] for p in a['parents']]+([c.id] if include_own else [])
    E={i:dict(path=path,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],draws=b.get('draws'),draft=bool(b.get('draft')),parents=b['parents']) for i in ids for b,path in [S[i]]}
    raw,pins,_=selected(E)
    return m,S,raw,pins
def spec_gate(c):
    try:
        m,S,raw,pins=context(c,SPEC,include_own=True);P.prepare(raw,pins)
        need(WG.snapshot(c)[1]==S,'selected specification changed during replay')
        return [line(c,'PPT-01','PASS','exact selected source weather schedule, canonical wind and finite authored collector/material inputs checked',[c.id],unit='item'),
                line(c,'PPT-03','NEEDS REVIEW','explicit author inferred precipitation spec; actual source authority/physical material or rain art not proved',[c.id],'declared',unit='item')]
    except (Exception,SystemExit) as e:return [line(c,'PPT-01','FAIL',e,[c.id])]
def tracks_gate(c):
    try:
        m,S,raw,pins=context(c,TRACK);d=WG.read(c.file);need(P.verify(raw,pins,d)=='NEEDS REVIEW','wrong diagnostic weather candidate scope')
        need(WG.snapshot(c)[1]==S,'selected weather candidate changed during replay')
        a=S[c.id][0];need(a.get('shot') in (None,'all') and a.get('frames') in (None,[0,d['scope'][1]]),'weather record native scope differs')
        scope=[[0,d['scope'][1]+1]]
        return [line(c,'PPT-02','PASS','exact current independent numeric transport, finite collector crossing, source cessation, residual discharge and weighted mass replay',scope,emission_scope=d['scope']),
                line(c,'PPT-04','NEEDS REVIEW','; '.join(d['holds']),scope,'declared')]
    except (Exception,SystemExit) as e:return [line(c,'PPT-02','FAIL',e,[c.id])]
REGISTRY=[dict(id=i,family='precipitation-record',purpose=p,applies_to=['studio'],inputs=['precipitation-spec-1','precipitation-transport-1','story-source-1','reading-1','motion-3','wind-1'],unit='native-range',tolerance='exact selected data/clock, bounded mass transport replay',tolerance_source='source action and finite collector author candidate',department='world',severity='blocking',checker='world/precipitation_record.py:'+fn,controls=['precipitation_record:test_actual_registered_worker'],faults=['precipitation_record:test_selected_guard_and_changed_record']) for i,p,fn in [('PPT-01','exact prospective selected numeric precipitation specification','spec_gate'),('PPT-02','exact current numeric transport candidate replay','tracks_gate'),('PPT-03','source, physical and actual rain art spec remains unproved','spec_gate'),('PPT-04','source, physical and actual rain art candidate remains unproved','tracks_gate')]]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);out=build(E,diagnostic=a.diagnostic);W.fresh(path,h,E);W.atomic_output(Path(a.output),out)
    except (ValueError,KeyError,TypeError,AttributeError,OSError,ArithmeticError) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
