"""Diagnostic-only source-bound placement/navigation proposal, no motion publication.

Two independently registered typed records are required: the exact geometry
source of draft constraints, and the request selecting it with raw source-plan,
metric-layout and rig pins. Free-text authority never grants a candidate access
to a world, approval, or production. Only the report is emitted; actual numeric
attempts and physical refusals are reproduced by the on-record gate.
"""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as W, route_layout as Q, loaded_navigation as N
from world import record_worker as REC
KIND='navigation-proposal';FORMAT='navigation-proposal-1'
GEOMETRY='navigation-geometry-source-1';CONSTRAINT='navigation-constraint-selection-1'

def need(ok,why):
    if not ok:raise ValueError(why)
def exact(d,keys,why):
    need(type(d) is dict and set(d)==set(keys.split()),why)
def find(entries,kinds,fmt):
    return REC.pick(entries,tuple(kinds),(fmt,))

def build(E,*,diagnostic=False):
    need(diagnostic is True,'navigation proposal only in explicit diagnostic mode')
    W.registered_code(E,ROOT/'motion/navigation_worker.py',ROOT/'motion/route_layout.py',ROOT/'motion/loaded_navigation.py',ROOT/'motion/solve.py',ROOT/'motion/stage.py',ROOT/'motion/worker.py',ROOT/'world/prop_transport.py',ROOT/'plan/approach.py')
    pi,P=find(E,('plan-2','data'),'plan-2');li,LE=find(E,('metric-layout','data','world'),W.LAYOUT)
    ci,C=find(E,('data',),CONSTRAINT);gi,G=find(E,('data',),GEOMETRY)
    p,le,l=W.plan_and_layout(E,pi,li,True)
    need(p==P and le==LE,'selected source changed')
    exact(C,'format mode plan_sha256 layout_sha256 geometry_sha256 rig_sha256 actor carry','invalid typed constraint selection')
    exact(G,'format mode plan_sha256 layout_sha256 rig_sha256 actor carry authority geometry','invalid typed geometry source')
    exact(G['authority'],'source_class author_claim review','invalid typed author/source status')
    a=G['authority'];need(a['source_class'] in ('synthetic-fixture','unverified-metric-author') and type(a['author_claim']) is str and a['author_claim'].strip() and a['review']=='OWNER_NOT_VERIFIED','geometry authority is not independently reviewed; approval cannot be asserted by this worker')
    mode=C['mode'];need(mode in ('placement','navigation') and G['mode']==mode,'different or unknown proposal mode')
    need(all(C[k]==G[k] for k in ('mode','plan_sha256','layout_sha256','rig_sha256','actor','carry')),'constraint selection and geometry scope differ')
    need(C['plan_sha256']==E[pi]['sha256'] and C['layout_sha256']==E[li]['sha256'] and C['geometry_sha256']==E[gi]['sha256'],'selected exact plan/layout/geometry hash mismatch')
    # Exact roster by independent digests, no unknown semantic input.
    need(type(C['rig_sha256']) is dict and C['rig_sha256'],'missing typed rig scope')
    by={}
    for i,r in E.items():
        if r['kind'] not in ('data','skeleton') or Path(r['path']).suffix.lower()!='.json':continue
        v,_=W.read_json(E,i,{r['kind']})
        if v.get('format')=='skeleton-1':
            need(r['sha256'] not in by,'duplicate exact skeleton selection')
            by[r['sha256']]=i
    need(set(by)==set(C['rig_sha256'].values()),'missing/foreign exact rig bytes')
    mapping={k:by[v] for k,v in C['rig_sha256'].items()};W.skeleton_inputs(E,mapping,l,True)
    rigs={k:Path(E[i]['path']) for k,i in mapping.items()}
    model=[i for i,r in E.items() if r['kind']=='data' and Path(r['path'])==W.MODEL.resolve()]
    need(len(model)==1,'exact shipped segment model not selected')
    used={pi,li,ci,gi,*mapping.values(),*model}
    need(all(i in used or r['kind'] in ('code','report') for i,r in E.items()),'foreign selected semantic input')
    # The source string used by preexisting numeric kernels is generated from
    # actual registered typed geometry, never a caller authority assertion.
    src=f'registered draft geometry {gi} SHA256 {E[gi]["sha256"]}'
    pins=dict(plan_sha256=Q.digest(p),layout_sha256=Q.digest(l),skeleton_sha256=C['rig_sha256'],actor=C['actor'],carry=C['carry'],source=src)
    g=G['geometry']
    if mode=='placement':
        exact(g,'origin_region_xz origin_points_xz destination_region_xz max_trials','invalid placement geometry fields')
        spec=dict(format=Q.FORMAT,**pins,**g)
        # Separately validate source/geometry schema. A malformed selection
        # fails the gate, rather than being mistaken for a valid no-route.
        Q.candidates(p,l,spec,rigs)
        L,M,receipt=Q.propose(p,l,spec,rigs)
    else:
        exact(g,'ground_surface ground_clearance_m corridors excluded_regions waypoints','invalid navigation geometry fields')
        def regs(d,kind,field):
            need(type(d) is dict,'invalid registered region collection')
            out={}
            for k,v in d.items():
                exact(v,field,'arbitrary source strings not permitted in typed geometry rows')
                out[k]=dict(v,source=src+' '+kind+' '+k)
            return out
        spec=dict(format=N.FORMAT,**pins,ground_surface=g['ground_surface'],ground_clearance_m=g['ground_clearance_m'],corridors=regs(g['corridors'],'corridor','polygon_xz'),excluded_regions=regs(g['excluded_regions'],'exclusion','polygon_xz'),waypoints=regs(g['waypoints'],'waypoint','xz'))
        N.prepare(p,l,spec,rigs)
        M,receipt=N.propose(p,l,spec,rigs);L=None
    status=receipt['status'];need(status in ('NATIVE_DRAFT','HOLD','HOLD_TURN_REQUIRED'),'invalid proposal status')
    need((M is not None)==(status=='NATIVE_DRAFT'),'native proof/hold inconsistency')
    need(mode=='placement' or L is None,'navigation must not replace layout')
    need(mode!='placement' or (L is not None)==(M is not None),'placement candidate layout/native proof inconsistency')
    return dict(format=FORMAT,mode=mode,status=status,authority=dict(source_class=a['source_class'],review='OWNER_NOT_VERIFIED',selected_geometry=REC.pin(gi,E)),production_eligible=False,simulation_adopted=False,original_layout_changed=False,proposed_layout=L,native_motion_sha256=W.sha(W.canon(M)) if M is not None else None,proposal=receipt,parents={i:REC.pin(i,E) for i in sorted(used)})

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        snap,h,E=W.snapshot(a.inputs);out=build(E,diagnostic=a.diagnostic);W.fresh(snap,h,E);W.atomic_output(Path(a.output),{'proposal.json':W.canon(out)+b'\n'})
    except Exception as e:
        print('REFUSED:',str(e)[:500]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
