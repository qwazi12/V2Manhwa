"""Exact selected immutable native exposure and picture-plan CLI.

Use the existing numerical XS/LP kernels and independent gates, not a new
renderer or animation policy. No pixel/audio generation or I/O.
"""
import argparse,sys
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from motion import worker as W
from studio import role_output as RO
MODES=('native-exposure-record','native-picture-record')
WORKER='finish/native_picture_record.py'
PATHS={MODES[0]:'xsheet.json',MODES[1]:'layerplan.json'}
KINDS={MODES[0]:'xsheet',MODES[1]:'picture-plan'}
def declaration(mode,i,scoped=False):
    W.require(mode in MODES and type(scoped) is bool and isinstance(i,str) and W.TOKEN.fullmatch(i),'invalid native picture metadata mode or output identity')
    p=RO.scoped(i,PATHS[mode]) if scoped else PATHS[mode]
    return dict(id=i,kind=KINDS[mode],path=p)
def roles(mode,kinds):
    q=Counter(k for k in kinds if k!='code')
    if mode==MODES[0]:return q==Counter({'plan-2':1,'motion':1,'shot-plan':1})
    n=q.pop('skeleton',0);return mode==MODES[1] and n>0 and q==Counter({'motion':1,'camera':1,'xsheet':1})
def derive(mode,E):
    selected={i:a for i,a in E.items() if a['kind']!='code'}
    W.require(roles(mode,[a['kind'] for a in selected.values()]) and all(a['draft'] is False for a in selected.values()),'exact current selected native source picture scope')
    one=lambda k:next(i for i,a in selected.items() if a['kind']==k)
    read=lambda i:W.read_json(E,i,{E[i]['kind']})[0]
    mi=one('motion');M=read(mi)
    if mode==MODES[0]:
        from finish import xsheet as XS
        pi,si=one('plan-2'),one('shot-plan');W.parent(E,mi,pi);W.parent(E,si,pi);W.parent(E,si,mi)
        return XS.build(M,read(si),motion_sha=E[mi]['sha256'],source_plan=read(pi))
    from finish import layerplan as LP
    ci,xi=one('camera'),one('xsheet');W.parent(E,ci,mi);W.parent(E,xi,mi)
    C,X=read(ci),read(xi);rigs={i:a for i,a in selected.items() if a['kind']=='skeleton'}
    W.require({q['id'] for q in E[mi]['parents'] if q['id'] in rigs}==set(rigs) and all(W.ref_matches(q,q['id'],E) for q in E[mi]['parents'] if q['id'] in rigs),'foreign exact selected motion skeleton')
    by={a['sha256']:i for i,a in rigs.items()};W.require(len(by)==len(rigs) and set(by)=={s['sha256'] for s in M['skeletons'].values()},'missing/aliased exact native skeleton roster')
    sh={a:s['sha256'] for a,s in M['skeletons'].items()};sk={a:read(by[h]) for a,h in sh.items()}
    return LP.build(M,C,X,sk,(C['width'],C['height']),hashes=dict(motion=E[mi]['sha256'],camera=E[ci]['sha256'],xsheet=E[xi]['sha256'],skeletons=sh))
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--mode',required=True,choices=MODES);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--output-id');a=p.parse_args(argv)
    try:
        name=declaration(a.mode,a.output_id,True)['path'] if a.output_id is not None else PATHS[a.mode]
        path,h,E=W.snapshot(a.inputs);d=derive(a.mode,E);W.fresh(path,h,E)
        W.atomic_output(Path(a.output),{name:W.canon(d)+b'\n'});return 0
    except (ValueError,KeyError,TypeError,OSError) as e:print('REFUSED:',e);return 2
if __name__=='__main__':raise SystemExit(main())
