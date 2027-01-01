"""Registered deterministic story normalization and independent reader comparison.
Exactly preserves original source and reader bytes, no model/provider.
"""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as W
from plan import story,readings as RD
from world import state_gate as WG
RULES='source-normalization-1'
SOURCE='story-source';READING='story-reading'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def read(E,i):
    need(i in E,'missing selected source role');a=E[i];h,b=W.regular(a['path'],i,capture=True);need(h==a['sha256'],'selected bytes changed');return b
def source_text(raw,mode):
    from series.source_text import source_text as exact
    return exact(raw,mode)
def source_mode(raw):
    try:d=W.exact_json(raw,'source')
    except (ValueError,TypeError,UnicodeError):return 'typed-text'
    return 'chapter-package' if isinstance(d,dict) and d.get('format')=='chapter-reader-package-1' else 'typed-text'
def derive_source(E,source):
    need(E[source]['kind']=='data','exact raw story data source required')
    raw=read(E,source);mode=source_mode(raw);text,chapter=source_text(raw,mode)
    need(bool(text.strip()),'empty source');return story.text_source(text,'typed story')
def derive_reading(E,source,norm,readers,register,review=None):
    need(len(readers)==2 and len(set(readers))==2 and all(E[i]['kind']=='data' for i in [*readers,register]+([review] if review else [])) and E[norm]['kind']==SOURCE,'exact two raw readers, register and normalized source required')
    raw=read(E,source);mode=source_mode(raw);text,chapter=source_text(raw,mode)
    d=W.exact_json(read(E,norm),'normalized source');need(d==derive_source(E,source),'normalized source differs from independently selected raw bytes')
    need(source in {x['id'] for x in E[norm]['parents']},'normalized source was not directly derived from this exact raw source')
    reg=W.exact_json(read(E,register),'reader register');r=W.exact_json(read(E,review),'review') if review else None
    comp=RD.compare(text,[read(E,i) for i in readers],reg,review=r,chapter_request=chapter);return comp['reading']
def entries(c):
    m,S=WG.snapshot(c);a=S[c.id][0]
    E={i:dict(path=p,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws')) for q in a['parents'] for i in [q['id']] for b,p in [S[i]]}
    return m,S,a,E
def row(c,rule,v,msg,kind='measured'):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact selected source/independent raw reading normalization, no permission or semantic approval',evidence=dict(kind=kind,source='actual immutable selected story, independent reader pair and register replay',checker='studio/source_normalization.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def source_gate(c):
    try:
        m,S,a,E=entries(c);need(a['kind']==SOURCE,'wrong source record')
        raw=[i for i,x in E.items() if x['kind']=='data'];need(len(raw)==1 and all(x['kind'] in ('data','code','chapter-source-record') for x in E.values()),'one exact raw source selected')
        d=W.exact_json(c.file.read_bytes(),'source record');need(d==derive_source(E,raw[0]),'normalized source differs from raw input')
        need(WG.snapshot(c)[1]==S,'scope changed during replay')
        return [row(c,'SN-01','PASS','exact normalized source units and original selected raw bytes match; source authority separate')]
    except (Exception,SystemExit) as e:return [row(c,'SN-01','FAIL',e)]
def reading_gate(c):
    try:
        m,S,a,E=entries(c);need(a['kind']==READING,'wrong independent reading record')
        n=[i for i,x in E.items() if x['kind']==SOURCE];need(len(n)==1,'exact one normalized source')
        source=[];readers=[];reg=[];review=[]
        for i,x in E.items():
            if x['kind'] in ('code','report',SOURCE):continue
            need(x['kind']=='data','foreign reader role')
            raw=read(E,i)
            try:v=W.exact_json(raw,'raw reading parent');fmt=v.get('format') if isinstance(v,dict) else None
            except (ValueError,TypeError,UnicodeError):fmt=None
            if fmt==RD.FORMAT:readers.append(i)
            elif fmt==RD.REGISTER:reg.append(i)
            elif fmt=='reading-review-1':review.append(i)
            else:source.append(i)
        need(len(source)==len(reg)==1 and len(readers)==2 and len(review)<=1,'missing/ambiguous exact reader/source/review roles')
        want=derive_reading(E,source[0],n[0],readers,reg[0],review[0] if review else None)
        need(W.exact_json(c.file.read_bytes(),'reading record')==want,'normalized reading differs from independent raw comparison')
        need(WG.snapshot(c)[1]==S,'scope changed during comparison')
        F=[row(c,'SN-02','PASS','actual exact independently registered reader comparison and source provenance rederive')]
        if want.get('unresolved') or want.get('recorded_as')!='live':F.append(row(c,'SN-03','NEEDS REVIEW','reader fixture or unresolved agreement is not production interpretation','declared'))
        return F
    except (Exception,SystemExit) as e:return [row(c,'SN-02','FAIL',e)]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--source',required=True);p.add_argument('--normalize');p.add_argument('--reader',action='append',default=[]);p.add_argument('--register');p.add_argument('--review');p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        need(a.diagnostic,'source normalization factory draft scope required');path,h,E=W.snapshot(a.inputs)
        if a.normalize:
            d=derive_reading(E,a.source,a.normalize,a.reader,a.register,a.review);name='reading.json'
        else:d=derive_source(E,a.source);name='source.json'
        W.fresh(path,h,E);W.atomic_output(Path(a.output),{name:W.canon(d,ascii=False)+b'\n'})
    except (Exception,SystemExit) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
REGISTRY=[dict(id=i,family='source-normalization',purpose=p,applies_to=['studio'],inputs=['story-source-1','reading-1','chapter-reader-package-1','story-reading-1'],unit='item',tolerance='exact registered raw bytes and normalization replay',tolerance_source='source and actual independent reader comparison',department='planning',severity='blocking',checker='studio/source_normalization.py:'+fn,controls=['source_normalization:test_actual_normalized_factory'],faults=['source_normalization:test_stale_or_guard_only_source']) for i,p,fn in [('SN-01','exact independently selected raw source normalization','source_gate'),('SN-02','exact independent raw reader comparison','reading_gate'),('SN-03','fixture/unresolved reading cannot become production agreement','reading_gate')]]
if __name__=='__main__':raise SystemExit(main())
