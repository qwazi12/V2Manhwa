"""Canonical wind source stages from explicit complete native AIR field.

No implied calm or generated transition. Authored events, gusts and ramps must
cover the actual sampled changes; this stage never invents a material, gust,
velocity or source approval. Registered raw source, contract and pin are split.
"""
import argparse,json,math,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as MW
from world import wind_adapter as W,motion3_air as AIR
from grey3d.motion3_clock import MotionClock
from gates.rendered import finding,on_record
RULES='wind-source-4';AUTHOR='wind-authoring-1'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def field_rows(M,S,A):
    C=MotionClock.from_motion(M);need(S.get('format')==AIR.INPUT,'typed air spec required')
    need(set(A)=={'format','source','commit','motion_sha256','field_sha256','events','gusts','ramps'} and A.get('format')==AUTHOR,'explicit authored wind source and complete transition ledger required')
    need(isinstance(A['source'],str) and A['source'].strip() and re.fullmatch(r'[0-9a-f]{40}',A['commit']),'missing declared wind source/commit')
    need(A['motion_sha256']==W.digest(M) and A['field_sha256']==W.digest(S['field']),'wind authority belongs to another movement/field')
    F=S['field'];need(isinstance(F.get('source'),str) and F['source'].strip(),'explicit field provenance required')
    rows=F.get('samples');C.require_ticks(rows);V=[]
    for r in rows:
        x=r.get('velocity_mps');need(type(x) is list and len(x)==3 and all(type(y) in (int,float) and math.isfinite(y) for y in x),'missing/invalid native field vector')
        V.append(tuple(float(y) for y in x))
    return C,V
def same_field(V,rows):
    need(len(V)==len(rows),'native wind sample count differs')
    for i,(v,r) in enumerate(zip(V,rows)):
        residual=math.hypot(*(x-y for x,y in zip(v,r['velocity_mps'])))
        need(r['i']==i and residual<=W.RAMP_TOL*max(1.,math.hypot(*v)),f'wind span rounding exceeds explicit engineering tolerance at {i}')
def raw_wind(M,S,A):
    C,V=field_rows(M,S,A);spans=[];lo=0
    def emit(lo,hi,v):
        speed=math.hypot(*v);need(math.isfinite(speed),'wind speed overflow')
        d=[1.,0.,0.] if speed==0 else [x/speed for x in v]
        spans.append(dict(id=f'wind-{lo}-{hi}',i=[lo,hi],speed=speed,direction=d))
    for k in range(1,len(V)):
        if V[k]!=V[k-1]:emit(lo,k-1,V[lo]);lo=k
    emit(lo,len(V)-1,V[lo]);r=dict(format='wind-1',spans=spans)
    rows,_=W.native_samples(C,r);same_field(V,rows)
    # Existing kernel independently enforces complete authored transition
    # ownership, including explicitly calm beginning/end. No guessed events.
    W.transition_records(C,{k:A[k] for k in ('events','gusts','ramps')},rows)
    return r
def contract(M,S,A,R,source):
    X=raw_wind(M,S,A);need(W.digest(R)==W.digest(X),'raw wind source differs from exact explicit field')
    C,_=field_rows(M,S,A)
    need(source['commit']==A['commit'],'wind source commit differs from authored provenance')
    return dict(format=W.CONTRACT,source=source,motion_sha256=W.digest(M),units='m/s',basis='rh-yup-m',hz=M['hz'],samples_n=C.samples_n,span_convention='inclusive-native-partition',between_samples='linear-native-explicit',**{k:A[k] for k in ('events','gusts','ramps')})
def entries_pick(E,kind,fmt):
    if kind=='wind-authoring':
        hits=[]
        for i,x in E.items():
            if x['kind'] not in ('data',kind) or Path(x['path']).suffix!='.json':continue
            d,_=MW.read_json(E,i,{'data',kind})
            if d.get('format')==fmt:hits.append(i)
    else:hits=[i for i,x in E.items() if x['kind']==kind]
    need(len(hits)==1,'exactly one direct '+kind+' input required');i=hits[0];d,b=MW.read_json(E,i,{E[i]['kind']});need(d.get('format')==fmt,'wrong '+kind+' format');return i,d,b
def build(E,emit):
    _,M,_=entries_pick(E,'motion','motion-3');_,S,_=entries_pick(E,'air-spec',AIR.INPUT);_,A,_=entries_pick(E,'wind-authoring',AUTHOR)
    if emit=='wind-source':return 'wind.json',raw_wind(M,S,A)
    ri,R,rb=entries_pick(E,'wind-source','wind-1');r=E[ri];source=dict(id=ri,version=str(r['version']),sha256=r['sha256'],commit=A['commit'])
    C=contract(M,S,A,R,source)
    if emit=='wind-contract':return 'wind-contract.json',C
    _,given,_=entries_pick(E,'wind-contract',W.CONTRACT);need(W.digest(C)==W.digest(given),'registered contract differs from exact derivation')
    pin=dict(source=source,contract_sha256=W.digest(C));P=dict(format='wind-adapter-pin-1',pin=pin)
    if emit=='wind-pin':return 'wind-pin.json',P
    _,supplied,_=entries_pick(E,'wind-pin','wind-adapter-pin-1');need(supplied==P,'registered pin differs from exact derived raw source/contract')
    F=W.adapt(M,rb,pin,C);same_field(field_rows(M,S,A)[1],F['samples'])
    return 'wind-field.json',F
def gate(c):
    def row(v,msg,kind='measured'):
        return finding('WIND-SOURCE',v,msg,'exact registered complete field and authored wind transition/source provenance',entity=c.id,units=[c.id] if v=='PASS' else [],required=[c.id],unit='artifact',kind=kind,source='independent wind source replay',checker=('world/wind_worker.py',RULES),artifact=on_record(c.m,c.id,c.file),fault='input' if v=='FAIL' else '')
    try:
        a=c.m.d['artifacts'][c.id]
        from world import approved_wind as AP,source_proof as SP
        if AP.source_stage_present(c,a,a['kind']):
            need(a.get('draft') is False,'approved wind source stage cannot emit draft')
            from finish import production_cels as PC
            try:
                SP.require_local_scope(c.m,c.project,[c.id]);m,rec,a,p=SP.assert_live(c);proof=AP.approved_replay(c,m,rec,a,p);SP.unchanged(c,m,rec)
                f=row('PASS','exact current independently source-approved wind documentary model, all native transition values and told-event scope; no physical, visual or acoustic authority');f['evidence']['source_wind_transition_scope']=proof['source_wind_transition_scope'];return [f]
            except (PC.Hold,SP.Hold) as e:return [row('NEEDS REVIEW',str(e),'declared')]
        E={}
        for r in a['parents']:
            q=c.m.d['artifacts'][r['id']];need((q['version'],q['fp'],q['sha256'])==(r['version'],r['fp'],r['sha256']),'stale direct source parent');p=c.m.file(r['id']).resolve();h,_=MW.regular(str(p),r['id']);need(h==q['sha256'],'changed source bytes')
            E[r['id']]=dict(kind=q['kind'],path=str(p),version=q['version'],fingerprint=q['fp'],sha256=q['sha256'],draws=q.get('draws'),draft=bool(q.get('draft')),parents=q['parents'])
        _,x=build(E,a['kind']);need(c.file.read_bytes()==MW.canon(x)+b'\n','registered wind source differs from exact derivation')
        return [row('PASS','complete explicit native field/transition provenance rederived; no implicit calm or guessed gust'),row('NEEDS REVIEW','independent authored source authority not established by numeric replay','declared')]
    except (ValueError,KeyError,TypeError,AttributeError,OSError) as e:return [row('FAIL',str(e))]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--emit',choices=('wind-source','wind-contract','wind-pin','wind-field'),required=True);a=p.parse_args()
    try:path,h,E=MW.snapshot(a.inputs);name,d=build(E,a.emit);MW.fresh(path,h,E);MW.atomic_output(Path(a.output),{name:MW.canon(d)+b'\n'})
    except (ValueError,TypeError,KeyError,AttributeError,OSError) as e:print('REFUSED:',e);return 2
    return 0
REGISTRY=[dict(id='WIND-SOURCE',family='world',purpose='canonical full explicit wind field and authored changes',applies_to=['studio'],inputs=['motion-3','motion3-air-1','wind-authoring-1','wind-1','wind-adapter-contract-1'],unit='artifact',tolerance='exact sample coverage and engineering vector tolerance 1e-9',tolerance_source='wind adapter exact transition validator',department='world',severity='blocking',checker='world/wind_worker.py',controls=['wind_worker:test_registered_split','approved_wind:test_two_actual_numeric_fields'],faults=['wind_worker:test_registered_split','wind_worker:test_missing_transition_refused','approved_wind:test_missing_or_foreign_transition_evidence','approved_wind:test_exact_gust_scope_not_whole_scene','source_wind_transition:test_two_source_fields_and_prior_false_acceptance'])]
if __name__=='__main__':raise SystemExit(main())
