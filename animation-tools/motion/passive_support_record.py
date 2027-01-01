"""Registered independent passive source/closed support geometry diagnostic.

Only exact current source, independently authored metric layout, native
motion, original F3 and static complete named material geometry are proved.
No source structural load, material or visual occlusion authority.
"""
import argparse,tempfile,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as W,stage as ST,passive_support as PP
from world import state_gate as WG,source_fixed_support as FS
from gates import temporal as T,support as SUP,grasp as G
KIND='passive-support-proof';FORMAT=KIND+'-1';RULES='source-passive-support-record-1'
CODE=('motion/passive_support_record.py','motion/passive_support.py','plan/passive_placement.py','motion/grounded_turn_record.py','motion/stage.py','motion/solve.py','motion/layout.py','motion/worker.py','character/skeleton.py','world/source_fixed_support.py','world/state_gate.py','gates/temporal.py','gates/support.py','gates/grasp.py')
need=PP.need
def pin(E,i):
    q=E[i];return dict(id=i,kind=q['kind'],version=q['version'],fp=q['fingerprint'],sha256=q['sha256'])
def build(E,*,diagnostic=False):
    from motion import grounded_turn_record as GR,solve as SOL
    need(diagnostic is True,'passive support proof always draft diagnostic')
    W.registered_code(E,*(ROOT/f for f in CODE))
    pi,P,_=GR.one(E,'plan-2','plan-2');li,L,_=GR.one(E,'metric-layout',W.LAYOUT);si,S,sraw=GR.one(E,'stage','stage-1');mi,M,mraw=GR.one(E,'motion','motion-3')
    _,_,layout=W.plan_and_layout(E,pi,li,True);need(E[si]['draft'] is True and E[mi]['draft'] is True,'exact drafted native source geometry required')
    exact=ST.from_plan(P,layout);need(not ST.problems(exact) and not exact['unresolved'] and W.canon(exact)==W.canon(S),'published passive stage differs from exact source/metric rederive')
    need(PP.scope(P,S.get(PP.PARAM,{})) and M['parents']['stage']==SOL.stage_sha(S),'exact source passive support/native motion required')
    GR.direct(E,si,[pi,li]);GR.direct(E,li,[pi]);model=[i for i,q in E.items() if q['kind']=='data' and Path(q['path'])==W.MODEL.resolve()];need(len(model)==1,'exact native anatomical model role')
    keys={};need(set(M['skeletons'])=={p['id'] for p in S['people']},'wrong native scene actor roster')
    for q in S['people']:
        r=M['skeletons'][q['id']];hits=[i for i,v in E.items() if v['kind']=='skeleton' and v['sha256']==r['sha256'] and Path(v['path']).name==r['path']]
        need(len(hits)==1 and (q['skeleton'] not in keys or keys[q['skeleton']]==hits[0]),'missing/aliased exact source scene rig');keys[q['skeleton']]=hits[0]
    sk=W.skeleton_inputs(E,keys,layout,True);used={pi,li,si,mi,*model,*keys.values()};GR.direct(E,mi,used-{mi});need(all(i in used or e['kind']=='code' for i,e in E.items()),'foreign selected passive support proof role')
    with tempfile.TemporaryDirectory(prefix='native-passive-proof-') as td:
        base=Path(td)
        for key,(rid,d,b) in sk.items():
            dst=base/Path(E[rid]['path']).name;need(not dst.exists() or dst.read_bytes()==b,'rig basename collision');dst.write_bytes(b)
        roles=FS.derive(P,S);need(FS.verify_native_supports(S,M,roles),'native exact source fixed support role differs')
        findings=[v for g in (T.check,SUP.check,G.check) for v in g(M,base=base)];need(not any(v['verdict']=='FAIL' for v in findings),'actual native passive support fails original physical gates')
        actual=PP.measure(S,M,base);need(actual==M.get('solver',{}).get('passive_support_witness'),'published passive witness differs from independently actual native geometry')
    return dict(format=FORMAT,status='REPRODUCED_SOURCE_PASSIVE_SUPPORT_DIAGNOSTIC',production_eligible=False,source_authority='UNVERIFIED',motion_sha256=W.sha(mraw),stage_sha256=W.sha(sraw),measurements=actual,original_F3_failures=0,original_F3_reviews=sum(v['verdict']=='NEEDS REVIEW' for v in findings),parents={i:pin(E,i) for i in sorted(used)},holds=['real independently measured support structure/capacity/material and object contact pressure','source permission and actual visual occlusion/art review'])
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule='PAS-SUP-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:600],expected='exact passive source clause, finite static complete support/target solid and actual native F3; production held',evidence=dict(kind='measured',source='live independently measured exact native static passive support',checker=CODE[0],checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        _,R=WG.snapshot(c);a=R[c.id][0];need(a['kind']==KIND and a['draft'] is True,'passive source support proof always draft')
        E={p['id']:dict(kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],path=f,parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws'),**({'guard_parents':b['guard_parents']} if b.get('guard_parents') else {})) for p in a['parents'] for b,f in [R[p['id']]]}
        d=build(E,diagnostic=True);need(c.file.read_bytes()==W.canon(d)+b'\n' and WG.snapshot(c)[1]==R,'stale or forged actual source passive support proof')
        return [row('PASS','exact native passive placement and finite material solid reproduced; actual structural capacity/source/visual occlusion remains held')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def production_hold(m,selected,makes):
    A=m.d['artifacts'];out=[]
    for i in selected:
        if A[i]['kind']=='plan-2' and 'stage' in makes:
            try:P=W.exact_json(m.file(i).read_bytes(),'passive source plan');claims=PP.claims(P)
            except (ValueError,OSError,KeyError,TypeError):continue
            if claims:out.append(dict(code='PASSIVE SUPPORT SOURCE HOLD',artifact=i,gate='passive-support',detail='actual finite passive structure/material source authority not independently measured; draft-only support geometry'))
            continue
        if A[i]['kind']=='stage' and 'motion' in makes:stages=[i]
        elif A[i]['kind']=='motion':stages=[p['id'] for p in A[i]['parents'] if A[p['id']]['kind']=='stage']
        else:continue
        for j in stages:
            try:S=W.exact_json(m.file(j).read_bytes(),'native passive source stage')
            except (ValueError,OSError,KeyError,TypeError):continue
            if not S.get(PP.PARAM):continue
            out.append(dict(code='PASSIVE SUPPORT SOURCE HOLD',artifact=i,gate='passive-support',detail='actual independent structural capacity/material contact pressure, source authority and visual occlusion proof remain unverified; numerical proof cannot clear production'));break
    return out
REGISTRY=[dict(id='PAS-SUP-01',family=KIND,purpose='exact opening passive source support finite static closed geometry',applies_to=['studio'],inputs=['plan-2','metric-layout-1','stage-1','motion-3','skeleton-1'],unit='item',tolerance='exact source named support geometry/static poses/base contact and original F3',tolerance_source='independent draft source geometry and actual native closed support/target remeasurement; actual material structure/capacity remains held',department='movement',severity='blocking',checker=CODE[0]+':gate',controls=['f6_passive_support_native:test_registered_independent_two_source_proofs'],faults=['f6_passive_support_native:test_registered_independent_two_source_proofs','f6_passive_support_native:test_two_actual_passive_native_source_geometry'])]
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        s,h,E=W.snapshot(a.inputs);d=build(E,diagnostic=a.diagnostic);W.fresh(s,h,E);W.atomic_output(Path(a.output),{'proof.json':W.canon(d)+b'\n'})
    except Exception as e:print('REFUSED:',str(e)[:600]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
