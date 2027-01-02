"""Native actor and air data worker over immutable runner inputs. No media.
Uses existing kernels, never creates world state from missing declarations.
"""
import argparse,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as W
from world import actor_state as ACT,motion3_air as AIR
from grey3d.motion3_clock import MotionClock

# The declaration and the CLI share one lane and output name per kind.
WORKER='world/track_worker.py'
TRACK_MODES={'actor-state-tracks':('actors','actor-state-tracks.json'),
             'air-tracks':('air','air-tracks.json')}

def need(ok,msg):
    if not ok:raise ValueError(msg)
def pick(entries,kind,fmt,optional=False):
    ids=[i for i,q in entries.items() if q['kind']==kind]
    if not ids and optional:return None,None
    need(len(ids)==1,'exactly one direct '+kind+' required');i=ids[0];d,_=W.read_json(entries,i,{kind});need(d.get('format')==fmt,'wrong '+kind+' format');return i,d
def parent(E,child,source):
    need(any(r['id']==source and W.ref_matches(r,source,E) for r in E[child]['parents']),'missing exact direct registered parent '+source+' of '+child)
def build(entries,mode):
    mi,M=pick(entries,'motion','motion-3');si,S=pick(entries,'stage','stage-1');parent(entries,mi,si);need(M.get('parents',{}).get('stage')==W.sha(W.canon(S)),'movement names different metric stage')
    MotionClock.from_motion(M)
    if mode==TRACK_MODES['actor-state-tracks'][0]:
        pi,P=pick(entries,'actor-state-plan',ACT.INPUT);ti,T=pick(entries,'plan-2','plan-2');parent(entries,pi,ti);parent(entries,pi,si)
        vid,V=pick(entries,'actor-visibility',ACT.VIS,True)
        if vid:parent(entries,vid,mi)
        need({x['id'] for x in P['cast']}=={x['id'] for x in T['characters']}=={x['id'] for x in S['people']},'actor cast not independently complete')
        d=ACT.compile_state(M,P,V);checks=ACT.check(M,P,d,V);name=TRACK_MODES['actor-state-tracks'][1]
    elif mode==TRACK_MODES['air-tracks'][0]:
        pi,P=pick(entries,'air-spec',AIR.INPUT);ri,R=pick(entries,'air-roster','air-roster-1');parent(entries,pi,ri);parent(entries,ri,si)
        need({x['id'] for x in P['entities']}=={x['id'] for x in R['entities']},'air effect roster differs')
        for e in P['entities']:
            r=next(x for x in R['entities'] if x['id']==e['id']);need(all(r.get(k)==e.get(k) for k in ('kind','mode','anchor')),'air role/anchor differs')
        d=AIR.simulate(M,P);checks=AIR.check(M,P,d);name=TRACK_MODES['air-tracks'][1]
    else:raise ValueError('unknown native track lane')
    need(not any(x['verdict']=='FAIL' for x in checks),'existing native kernel rejected track: '+str([x for x in checks if x['verdict']=='FAIL'][:3]))
    return {name:W.canon(d)+b'\n'}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--mode',choices=tuple(lane for lane,_ in TRACK_MODES.values()),required=True);p.add_argument('--output',required=True);p.add_argument('--output-id');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);d=build(E,a.mode);W.fresh(path,h,E)
        if a.output_id is not None:
            from studio import role_output as RO
            d={RO.scoped(a.output_id,k):v for k,v in d.items()}
        W.atomic_output(Path(a.output),d)
    except (ValueError,TypeError,KeyError,OSError) as e:print('REFUSED:',e);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
