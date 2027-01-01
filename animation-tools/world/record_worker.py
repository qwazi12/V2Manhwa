"""Diagnostic world record worker over immutable selected runner input bytes.

Source-state obligations and prop continuity already have independent on-record
gates. This producer calls their existing pure kernels, not their gate wrappers;
the runner then registers one draft output and gates re-read the actual full
manifest. No provider, media, signature, production promotion or hidden default.
"""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as W
from world import actor_state as ACT,motion3_air as AIR,prop_continuity as PCW,source_state_effects as SSE

def need(ok,msg):
    if not ok:raise ValueError(msg)
def pin(i,entries):
    r=entries[i]
    return dict(id=i,kind=r['kind'],version=r['version'],fp=r['fingerprint'],sha256=r['sha256'])
def pick(entries,kinds,formats,optional=False):
    matches=[]
    for i,r in entries.items():
        if r['kind'] not in kinds or Path(r['path']).suffix.lower()!='.json':continue
        d,_=W.read_json(entries,i,set(kinds))
        if d.get('format') in formats:matches.append((i,d))
    if optional and not matches:return None,None
    need(len(matches)==1,'exact one selected '+str(formats)+' expected; got '+str(len(matches)))
    return matches[0]
def ancestry(entries,child):
    active=set();seen=set()
    def visit(i):
        need(i not in active,'cycle in selected dependency scope')
        if i in seen:return
        active.add(i)
        for ref in entries[i]['parents']:
            j=ref['id']
            if j not in entries:continue # unselected/guard-only can never supply a required DATA role
            need(W.ref_matches(ref,j,entries),'stale selected parent '+j)
            visit(j)
        active.remove(i);seen.add(i)
    visit(child);seen.discard(child);return seen
def require_ancestors(entries,child,required):
    need(set(required)<=ancestry(entries,child),f'{child} lacks exact selected source ancestry {required}')
NATIVE=(
    (('stage','motion-stage'),('stage-1',)),(('motion',),('motion-3',)),
    (('actor-state-plan',),(ACT.INPUT,)),(('actor-state-tracks',),(ACT.OUTPUT,)),
    (('air-roster',),('air-roster-1',)),(('air-spec',),(AIR.INPUT,)),(('air-tracks',),(AIR.OUTPUT,)))
def native(entries,plan,optional=False):
    pairs=[pick(entries,kinds,formats,optional) for kinds,formats in NATIVE]
    ids=[i for i,_ in pairs];vi,V=pick(entries,('actor-visibility',),(ACT.VIS,),True)
    need(not any(ids) or all(ids),'partial selected native contract')
    need(not vi or all(ids),'visibility without full selected native contract')
    if all(ids):
        stage,motion,ap,at,ar,asp,aa=ids
        for child,parents in [(stage,[plan]),(motion,[stage]),(ap,[plan,stage]),(at,[plan,stage,motion,ap]+([vi] if vi else [])),(ar,[stage]),(asp,[ar]),(aa,[motion,stage,ar,asp])]:
            require_ancestors(entries,child,parents)
    return pairs,(vi,V)
def build(entries,mode,*,diagnostic=False):
    need(diagnostic is True,'world continuity/source-state records remain explicitly diagnostic until physical and source authority exists')
    pi,P=pick(entries,('plan-2','story-plan','plan'),('plan-2',))
    pairs,(vi,V)=native(entries,pi,optional=mode=='source-state')
    ids=[i for i,_ in pairs];data=[d for _,d in pairs]
    used={pi}|{j for j in ids+[vi] if j}
    if mode=='props':
        need(all(ids),'prop continuity needs complete selected native clock and world tracks')
        ci,C=pick(entries,('camera',),('camera-1',),True)
        if ci:require_ancestors(entries,ci,[pi,ids[0],ids[1]]);used.add(ci)
        out=PCW.analyze(P,*data,V,C);name='prop-continuity.json'
        out['parents']={j:pin(j,entries) for j in used}
    elif mode=='source-state':
        si,src=pick(entries,('data','story-source'),('story-source-1',))
        ri,r=pick(entries,('data','story-reading','reading'),('reading-1','readings-compared-1'),True)
        require_ancestors(entries,pi,[si]+([ri] if ri else []))
        used.add(si)
        if ri:used.add(ri)
        compiled=SSE.compile_obligations(src,P,r);f=SSE.native_check(src,P,compiled,*data,V=V)
        from world import precipitation_record as PR,precipitation_exposure as PPE,source_weather_evidence as WEV
        ti,T=pick(entries,(PR.TRACK,),('precipitation-transport-1',),True);ei,E=pick(entries,(PPE.KIND,),(PPE.FORMAT,),True)
        need(bool(ti)==bool(ei),'partial selected weather transport/exposure proof')
        extra={}
        if ti:
            need(ri is not None and all(i in {q['id'] for q in entries[ei]['parents']} for i in (si,ri,pi,ti)),'foreign actual selected weather source/transport evidence')
            require_ancestors(entries,ei,[si,ri,pi,ti]);used|={ti,ei}
            extra['weather_evidence']=WEV.derive(P,compiled,T,E,source_pin=pin(si,entries),reading_pin=pin(ri,entries),plan_pin=pin(pi,entries),track_pin=pin(ti,entries),exposure_pin=pin(ei,entries))
        out=dict(format=SSE.FORMAT,version=SSE.RULES,compiled=compiled,findings=f,
                 parents={j:pin(j,entries) for j in used},production_eligible=False,status='NEEDS REVIEW',**extra)
        name='source-state-effects.json'
    else:raise ValueError('unknown diagnostic record lane')
    # The stage may receive a registered motion/layout receipt sibling and
    # exact code closure, but no extra semantic/asset input is silently
    # treated as evidence or mistaken for the same named source.
    need(all(i in used or x['kind'] in ('code','report') for i,x in entries.items()),'extra selected non-code/non-receipt semantic input')
    return {name:W.canon(out)+b'\n'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--mode',choices=('props','source-state'),required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);out=build(E,a.mode,diagnostic=a.diagnostic);W.fresh(path,h,E);W.atomic_output(Path(a.output),out)
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
