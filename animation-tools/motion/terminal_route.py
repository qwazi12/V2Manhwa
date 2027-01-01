"""Registered terminal phase/anchor proposal and independent native replay.

This path never creates a deliverable motion. Both candidate and proof are
diagnostic-only records bound to exact selected raw source, metric layout,
ordinary stage, model, rig, and independent phase/anchor authors. No source
or pressure/force approval is granted by a technically reproduced record.
"""
from __future__ import annotations
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as W,terminal_proposal as P,terminal_phase as PH
from world import state_gate as WG
SELECT='terminal-route-selection-1'
PROPOSAL='terminal-route-proposal';PROPOSAL_FORMAT='terminal-route-proposal-1'
PROOF='terminal-route-proof';PROOF_FORMAT='terminal-route-proof-1'
RULES='terminal-route-proposal-replay-1';PROOF_RULES='terminal-route-native-replay-1'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def exact(d,fields,msg):need(type(d) is dict and set(d)==set(fields.split()),msg)
def pin(E,i):
    r=E[i];return dict(id=i,kind=r['kind'],version=r['version'],fp=r['fingerprint'],sha256=r['sha256'])
def parent(E,i,j):
    need(any(W.ref_matches(r,j,E) for r in E[i]['parents']),i+' missing exact direct data parent '+j)
def select(E,r,kind,fmt=None):
    exact(r,'id sha256','invalid exact selected role pointer')
    i=r['id'];need(type(i) is str and i in E and E[i]['sha256']==r['sha256'],'missing/stale exact selected role '+str(i))
    d,b=W.read_json(E,i,{kind});need(fmt is None or d.get('format')==fmt,'foreign selected role '+i);return i,d,b
def one(E,kind,fmt):
    ids=[i for i,r in E.items() if r['kind']==kind and Path(r['path']).suffix.lower()=='.json']
    hits=[]
    for i in ids:
        d,b=W.read_json(E,i,{kind})
        if d.get('format')==fmt:hits.append((i,d,b))
    need(len(hits)==1,'exact one selected '+fmt+' required');return hits[0]
def inputs(E,mode):
    need(mode in ('proposal','proof'),'invalid terminal route mode')
    W.registered_code(E,ROOT/'motion/terminal_route.py',ROOT/'motion/terminal_proposal.py',ROOT/'motion/terminal_phase.py',ROOT/'motion/terminal_footfall.py',ROOT/'motion/terminal_balance.py',ROOT/'motion/worker.py',ROOT/'motion/solve.py',ROOT/'motion/stage.py',ROOT/'gates/support.py',ROOT/'gates/foot_clearance.py',ROOT/'gates/temporal.py',ROOT/'gates/grasp.py')
    xi,selection,_=one(E,'data',SELECT);exact(selection,'format authority roles rigs','invalid terminal route role selection')
    need(selection['authority']=='INDEPENDENT_METRIC_DRAFT_UNVERIFIED','source/rig/author approval cannot be inferred')
    roles=selection['roles'];exact(roles,'plan layout stage model phase anchors','wrong terminal route role roster')
    pi,p,pr=select(E,roles['plan'],'plan-2','plan-2');li,L,lr=select(E,roles['layout'],'metric-layout',W.LAYOUT);si,st,sr=select(E,roles['stage'],'stage','stage-1')
    mi,_,_=select(E,roles['model'],'data');fi,ph,_=select(E,roles['phase'],'data',PH.FORMAT);ai,au,_=select(E,roles['anchors'],'data',P.AUTHOR)
    need(Path(E[mi]['path'])==W.MODEL.resolve(),'exact installed body model must be selected')
    _,_,layout=W.plan_and_layout(E,pi,li,True)
    need(not p.get('unresolved'),'source plan has unresolved obligations')
    parent(E,li,pi);parent(E,si,pi);parent(E,si,li)
    need(E[si]['draft'] is True,'terminal route is draft diagnostic only')
    used={xi,pi,li,si,mi,fi,ai};need(len(used)==7,'aliased selected terminal author/source roles')
    need(type(selection['rigs']) is dict and selection['rigs'],'missing exact rig role mapping')
    mapping={}
    for key,r in selection['rigs'].items():
        rid,_,_=select(E,r,'skeleton','skeleton-1');need(rid not in used,'aliased selected rig');used.add(rid);mapping[key]=rid
    sk=W.skeleton_inputs(E,mapping,layout,True);rigs={k:Path(E[rid]['path']) for k,(rid,d,b) in sk.items()}
    # Every semantic dependency is independently selected as a direct data
    # parent. Proof's proposal is not a proxy for direct source or authors.
    proposal=None
    if mode=='proof':
        ri,proposal,_=one(E,PROPOSAL,PROPOSAL_FORMAT);need(ri not in used and E[ri]['draft'] is True,'native proof proposal is not exact draft record')
        for j in used:parent(E,ri,j)
        used.add(ri)
    need(all(i in used or r['kind']=='code' for i,r in E.items()),'foreign/extra selected semantic role')
    pins={i:pin(E,i) for i in sorted(used)}
    raw=(pr,lr,sr,rigs)
    prior=P.inspect(*raw)
    PH.validate(prior,ph)
    inspected=P.inspect(*raw,ph)
    need(au.get('inspection_sha256')==P.TB.sha(inspected),'independent anchor author is not tied to exact revised phase/source')
    return raw,ph,au,pins,proposal,prior,inspected
def proposal_record(E,*,diagnostic=False):
    need(diagnostic is True,'terminal route proposal must be diagnostic only')
    raw,ph,au,pins,_,prior,inspected=inputs(E,'proposal')
    q=P.propose(*raw,au,ph)
    status='DRAFT_TERMINAL_CANDIDATE' if q['status']=='REDUCED_ORDER_FOOTFALL_CANDIDATE' else q['status']
    need(status=='DRAFT_TERMINAL_CANDIDATE' or status.startswith('HOLD_'),'unknown terminal proposal outcome')
    rb=P.rebuild(*raw,au,q,ph) if status=='DRAFT_TERMINAL_CANDIDATE' else None
    return dict(format=PROPOSAL_FORMAT,status=status,production_eligible=False,source_authority='UNVERIFIED',force_authority='HOLD_ACTUAL_CALIBRATED_WRENCH_AND_PRESSURE',source_stop_effect_i=prior['stop_effect_i'],source_held_through_i=prior['held_through_i'],inspection_sha256=P.TB.sha(inspected),phase_author_sha256=P.TB.sha(ph),anchor_author_sha256=P.TB.sha(au),proposal=q,rebuild=rb,parents=pins)
def proof_record(E,*,diagnostic=False):
    need(diagnostic is True,'terminal route native replay must be diagnostic only')
    raw,ph,au,pins,previous,prior,inspected=inputs(E,'proof')
    rid=next(i for i,r in E.items() if r['kind']==PROPOSAL)
    independent=proposal_record({i:r for i,r in E.items() if i!=rid},diagnostic=True)
    need(previous==independent,'stored terminal proposal differs from exact independently reconstructed author/source result')
    if independent['status']!='DRAFT_TERMINAL_CANDIDATE':
        status=independent['status'];native=None
    else:
        native=P.native_proof(*raw,au,independent['proposal'],independent['rebuild'],ph)
        status=native['status']
        need(status.startswith('HOLD_') and native['production_eligible'] is False,'unknown native terminal proof outcome')
    return dict(format=PROOF_FORMAT,status=status,production_eligible=False,source_authority='UNVERIFIED',force_authority='HOLD_ACTUAL_CALIBRATED_WRENCH_AND_PRESSURE',source_stop_effect_i=prior['stop_effect_i'],source_held_through_i=prior['held_through_i'],proposal=pin(E,rid),native=native,parents=pins)
def gate(c,mode):
    kind,rule,ver,fn=(PROPOSAL,'TERM-ROUTE-01',RULES,proposal_record) if mode=='proposal' else (PROOF,'TERM-ROUTE-02',PROOF_RULES,proof_record)
    def row(v,why):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:600],expected='exact registered independent source phase and anchors, ordinary stage and native replay; diagnostic only',evidence=dict(kind='measured',source='live exact direct source data parents and independent replay',checker='motion/terminal_route.py',checker_version=ver,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        _,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==kind and a.get('draft') is True,'terminal route record must be exact typed draft')
        E={p['id']:dict(kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],path=f,parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws'),**({'guard_parents':b['guard_parents']} if b.get('guard_parents') else {})) for p in a['parents'] for b,f in [S[p['id']]]}
        d=fn(E,diagnostic=True);need(c.file.read_bytes()==W.canon(d)+b'\n','published terminal route record differs from exact independent replay')
        need(WG.snapshot(c)[1]==S,'live selected terminal route parents changed during replay')
        # PASS verifies a reproduced feasible diagnostic only. A faithfully
        # reproduced search/solver refusal is NOT a successful proof;
        # actual F3 faults remain FAIL and uncertainty remains NEEDS REVIEW.
        if mode=='proposal' and d['status']=='DRAFT_TERMINAL_CANDIDATE' or mode=='proof' and d['status']=='HOLD_ACTUAL_CALIBRATED_WRENCH_SOURCE_AUTHORITY':
            verdict='PASS'
        elif mode=='proof' and (d.get('native') or {}).get('original_f3_failures'):
            verdict='FAIL'
        else:verdict='NEEDS REVIEW'
        return [row(verdict,'exact diagnostic '+mode+' reproduced; outcome '+d['status']+'; source and force authority held')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def proposal_gate(c):return gate(c,'proposal')
def proof_gate(c):return gate(c,'proof')
REGISTRY=[
 dict(id='TERM-ROUTE-01',family='terminal-route-proposal',purpose='registered exact source phase + anchor draft proposal independently replayed',applies_to=['studio'],inputs=['plan-2','metric-layout-1','stage-1','skeleton-1',SELECT,PH.FORMAT,P.AUTHOR],unit='item',tolerance='exact selected source/author/native clock and deterministic proposal',tolerance_source='registered metric source and independent phase/anchor intent; not approval',department='movement',severity='blocking',checker='motion/terminal_route.py:proposal_gate',controls=['f6_terminal_route:test_two_actual_registered_distinct_source_routes'],faults=['f6_terminal_route:test_forged_stale_foreign_missing_author_and_guard_refuse']),
 dict(id='TERM-ROUTE-02',family='terminal-route-proof',purpose='native terminal candidate proof independently replayed from exact direct source/author/rig records',applies_to=['studio'],inputs=[PROPOSAL_FORMAT,'plan-2','metric-layout-1','stage-1','skeleton-1',SELECT,PH.FORMAT,P.AUTHOR],unit='item',tolerance='exact original F3 and source stop witness, no production clearance',tolerance_source='actual source and verified numeric draft; calibrated forces held',department='movement',severity='blocking',checker='motion/terminal_route.py:proof_gate',controls=['f6_terminal_route:test_two_actual_registered_distinct_source_routes'],faults=['f6_terminal_route:test_forged_stale_foreign_missing_author_and_guard_refuse'])]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--mode',choices=('proposal','proof'),required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        s,h,E=W.snapshot(a.inputs);d=(proposal_record if a.mode=='proposal' else proof_record)(E,diagnostic=a.diagnostic);W.fresh(s,h,E);W.atomic_output(Path(a.output),{a.mode+'.json':W.canon(d)+b'\n'})
    except Exception as e:print('REFUSED:',str(e)[:600]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
