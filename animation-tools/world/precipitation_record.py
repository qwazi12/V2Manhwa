"""Selected immutable diagnostic precipitation transport records, no media."""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from world import precipitation as P,record_worker as REC,state_gate as WG
from motion import worker as W
RULES='precipitation-record-4'
SPEC='precipitation-spec'
TRACK='precipitation-tracks'
FORMATS={'source':'story-source-1','reading':'reading-1','plan':'plan-2','motion':'motion-3','wind-source':'wind-1','wind-contract':'wind-adapter-contract-1','wind-pin':'wind-adapter-pin-1','wind-field':None,'spec':SPEC+'-1'}
def need(ok,msg):
    if not ok:raise ValueError(msg)
def selected(E,*,author=False):
    ids={r:REC.pick(E,tuple(P.KIND_OPTIONS[r]),(FORMATS[r],))[0] for r in P.KINDS if r!='wind-field' and (not author or r!='spec')}
    fields=[i for i,a in E.items() if a['kind']=='wind-field'];need(len(fields)==1,'exact one selected canonical wind field')
    ids['wind-field']=fields[0]
    used=set(ids.values())
    # One separately authored immutable raw input, never inferred flux or
    # fabricated source material. Legacy diagnostic registered specs retain
    # their exact selected-parent validation without a new production path.
    intents=[i for i,x in E.items() if i not in used and x['kind'] in ('data','precipitation-authoring') and W.read_json(E,i,{'data','precipitation-authoring'})[0].get('format')=='precipitation-authoring-1']
    need(len(intents)<=1 and (not author or len(intents)==1),'exact one explicit authored weather intent required')
    need(len(used)==len(ids) and all(i in used or i in intents or v['kind'] in ('code','report') for i,v in E.items()),'foreign or duplicate selected precipitation role')
    for r,parents in [('plan',['source','reading']),('motion',['plan']),('wind-source',['motion']),('wind-contract',['motion','wind-source']),('wind-pin',['wind-source','wind-contract']),('wind-field',['motion','wind-source','wind-contract','wind-pin'])]:
        REC.require_ancestors(E,ids[r],[ids[k] for k in parents])
    if not author:
        REC.require_ancestors(E,ids['spec'],[ids[k] for k in ids if k!='spec'])
        need({r['id'] for r in E[ids['spec']]['parents'] if r['id'] in used}==used-{ids['spec']},'spec lacks exact direct selected source ancestry')
        if intents:need(intents[0] in {r['id'] for r in E[ids['spec']]['parents']},'foreign authored spec intent')
    raw={r:W.read_json(E,i,P.KIND_OPTIONS[r])[1] for r,i in ids.items()}
    pins={r:REC.pin(i,E) for r,i in ids.items()}
    return raw,pins,ids
def authored(E):
    raw,pins,ids=selected(E,author=True);i=next(i for i,x in E.items() if i not in ids.values() and x['kind'] in ('data','precipitation-authoring'))
    q=W.read_json(E,i,{'data','precipitation-authoring'})[0];need(q.get('format')=='precipitation-authoring-1' and set(q)=={'format','spec'},'exact authored precipitation source wrapper')
    spec=q['spec'];need(isinstance(spec,dict) and 'parents' not in spec and spec.get('format')=='precipitation-spec-1','intent cannot preselect or override parent pins')
    spec=dict(spec,parents=pins);out=W.canon(spec)+b'\n'
    # Validate full numerical input with local derived bytes, not fake manifest authority.
    provisional=dict(id='unregistered-authored-precip-spec',kind=SPEC,version=1,fp='0'*64,sha256=W.sha(out))
    P.prepare(dict(raw,spec=out),dict(pins,spec=provisional))
    return out
def build(E,*,diagnostic=False,emit='tracks'):
    need(diagnostic is True,'only explicitly authored diagnostic precipitation; no physical or art approval')
    if emit=='spec':return {'precipitation-spec.json':authored(E)}
    need(emit=='tracks','unknown precipitation record output')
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
    if include_own:
        source={i:x for i,x in E.items() if i!=c.id}
        if any(x['kind'] in ('data','precipitation-authoring') and i not in {p['id'] for p in pins.values()} for i,x in source.items()):need(authored(source)==Path(c.file).read_bytes(),'typed spec differs from exact selected raw author intent replay')
        for i,x in source.items():
            if x['kind']=='precipitation-authoring':
                from world import precipitation_coordinator as PC
                from gateset import Ctx
                g=PC.author_gate(Ctx(c.root,c.project,m.file(i),m=m,id=i))
                need(any(y['rule']=='PPA-01' and y['verdict']=='PASS' for y in g) and not any(y['verdict']=='FAIL' for y in g),'typed precipitation author source replay failed')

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
REGISTRY=[dict(id=i,family='precipitation-record',purpose=p,applies_to=['studio'],inputs=['precipitation-spec-1','precipitation-transport-1','story-source-1','reading-1','motion-3','wind-1'],unit='native-range',tolerance='exact selected data/clock, bounded mass transport replay',tolerance_source='source action and finite collector author candidate',department='world',severity='blocking',checker='world/precipitation_record.py:'+fn,controls=['precipitation_record:test_actual_registered_worker'],faults=['precipitation_record:test_selected_guard_and_changed_record','precipitation:test_exact_source_effect_clock_and_scene_local_collector','precipitation_record:test_current_source_clock_and_place_gate']) for i,p,fn in [('PPT-01','exact prospective selected numeric precipitation specification','spec_gate'),('PPT-02','exact current numeric transport candidate replay','tracks_gate'),('PPT-03','source, physical and actual rain art spec remains unproved','spec_gate'),('PPT-04','source, physical and actual rain art candidate remains unproved','tracks_gate')]]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');p.add_argument('--emit',choices=('spec','tracks'),default='tracks');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);out=build(E,diagnostic=a.diagnostic,emit=a.emit);W.fresh(path,h,E);W.atomic_output(Path(a.output),out)
    except (ValueError,KeyError,TypeError,AttributeError,OSError,ArithmeticError) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
