"""Independent registered source/grounded-jump native contact and wrench proof.

No new actor pose solving, no source approval. The exact published native
motion's FK, finite ground geometry, contacts and force capacity are remeasured from
live direct data parents; the stored producer witness is only compared last.
"""
import argparse,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import grounded_jump as J,worker as W,stage as ST,solve as SOL
from world import state_gate as WG
from gates import temporal as T,support as S,grasp as G
KIND='grounded-jump-proof';FORMAT='grounded-jump-proof-1';RULES='grounded-jump-record-1'
def need(x,msg):
    if not x:raise ValueError(msg)
def pin(i,E):
    a=E[i];return dict(id=i,kind=a['kind'],version=a['version'],fp=a['fingerprint'],sha256=a['sha256'])
def one(E,kind,fmt=None):
    I=[i for i,r in E.items() if r['kind']==kind];need(len(I)==1,'exact one selected '+kind+' required');i=I[0];d,b=W.read_json(E,i,{kind});need(fmt is None or d.get('format')==fmt,'wrong format '+kind);return i,d,b
def parents(E,child,ids):
    for i in ids:need(any(W.ref_matches(q,i,E) for q in E[child]['parents']),'missing exact direct data parent '+i+' of '+child)
def build(E,*,diagnostic=False):
    need(diagnostic is True,'native grounded jump proof is diagnostic only')
    W.registered_code(E,ROOT/'motion/grounded_jump_record.py',ROOT/'motion/grounded_jump.py',ROOT/'motion/stage.py',ROOT/'motion/solve.py',ROOT/'world/contact_wrench.py',ROOT/'gates/support.py',ROOT/'gates/temporal.py')
    pi,p,praw=one(E,'plan-2','plan-2');li,L,lraw=one(E,'metric-layout',W.LAYOUT);si,stage,sraw=one(E,'stage','stage-1');mi,m,mraw=one(E,'motion','motion-3')
    _,_,layout=W.plan_and_layout(E,pi,li,True);need(E[si]['draft'] is True and E[mi]['draft'] is True,'grounded jump source stage/motion remain draft')
    exact_stage=ST.from_plan(p,layout);need(not ST.problems(exact_stage) and W.canon(stage)==W.canon(exact_stage),'published native stage differs from exact source/metric stage')
    requests=[r for r in stage['requests'] if r['verb']=='grounded_jump'];need(requests,'no source grounded jump obligation')
    parents(E,si,[pi,li]);need(m['parents']['stage']==SOL.stage_sha(stage),'published movement stage fingerprint differs')
    model=[i for i,a in E.items() if a['kind']=='data' and Path(a['path'])==W.MODEL.resolve()];need(len(model)==1,'exact shipped anatomical model direct input required');model=model[0]
    keys={}
    roster={x['id']:x for x in stage['people']};need(set(roster)==set(m['skeletons']),'actual motion cast differs')
    for who,r in roster.items():
        key=r['skeleton'];s=m['skeletons'][who];hits=[i for i,v in E.items() if v['kind']=='skeleton' and v['sha256']==s['sha256']]
        need(len(hits)==1 and s['path']==Path(E[hits[0]]['path']).name,'missing exact selected rig for '+who)
        if key in keys:need(keys[key]==hits[0],'aliased source rig')
        keys[key]=hits[0]
    sk=W.skeleton_inputs(E,keys,layout,True);parents(E,mi,[pi,li,si,model,*keys.values()])
    used={pi,li,si,mi,model,*keys.values()};need(all(i in used or e['kind'] in ('code','report') for i,e in E.items()),'foreign selected data role in proof')
    surfaces={s['id']:s for s in m['surfaces']};objects={o['id']:o for o in m['objects']};expected={s['id']:s for s in stage['surfaces']};static={o['id']:o for o in stage['objects']}
    for r in requests:
        q=expected[r['params']['grounded_jump']['surface']]
        need(surfaces.get(q['id'])==q,'actual finite jump support differs')
        o=static[q['object']];need(objects.get(o['id'])==dict(id=o['id'],static=True,transforms=[dict(p=o['p'],q=o['q'])]),'published jump support transform differs')
    with tempfile.TemporaryDirectory(prefix='native-grounded-jump-record-') as td:
        root=Path(td)
        for key,(rid,d,b) in sk.items():
            dst=root/Path(E[rid]['path']).name;need(not dst.exists() or dst.read_bytes()==b,'rig basename collision');dst.write_bytes(b)
        findings=[]
        for check in (T.check,S.check,G.check):findings.extend(check(m,base=root))
        need(not [v for v in findings if v['verdict']=='FAIL'],'actual published motion fails original strict native physics')
        wrench=J.measure(m,stage,root)
    need(W.canon(wrench)==W.canon(m.get('solver',{}).get('grounded_jump_witness')),'actual native jump wrench differs from stored producer receipt')
    return dict(format=FORMAT,status='REPRODUCED_NATIVE_DIAGNOSTIC',source_authority='UNVERIFIED',production_eligible=False,motion_sha256=W.sha(mraw),stage_sha256=W.sha(sraw),jump=wrench,original_failures=0,original_reviews=sum(v['verdict']=='NEEDS REVIEW' for v in findings),parents={i:pin(i,E) for i in sorted(used)})
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule='GJUMP-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:600],expected='actual registered finite ground, source land, motion FK, capacity and wrench remeasured, diagnostic only',evidence=dict(kind='measured',source='live direct data parents independent numerical remeasurement',checker='motion/grounded_jump_record.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        _,S0=WG.snapshot(c);a=S0[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'grounded jump proof must be typed and draft')
        E={p['id']:dict(kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],path=f,parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws'),**({'guard_parents':b['guard_parents']} if b.get('guard_parents') else {})) for p in a['parents'] for b,f in [S0[p['id']]]}
        out=build(E,diagnostic=True);need(c.file.read_bytes()==W.canon(out)+b'\n','published grounded jump proof differs from independent remeasurement')
        need(WG.snapshot(c)[1]==S0,'registered parent changed during proof')
        return [row('PASS','exact source grounded jump and native wrench remeasured; no owner calibration authority')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def production_hold(m,selected,makes):
    """No production consumption if exact grounded jump authority absent.
    Legacy non-jump graphs are unaffected. Diagnostic stages can still
    expose failures but the hold never waives source calibration."""
    import json
    out=[];A=m.d['artifacts']
    for i in selected:
        if A[i]['kind']!='motion':continue
        stages=[p['id'] for p in A[i]['parents'] if A[p['id']]['kind']=='stage']
        found=[]
        for sid in stages:
            try:
                d=json.loads(m.file(sid).read_bytes())
                if any(r.get('verb')=='grounded_jump' for r in d.get('requests',[])):found.append(sid)
            except (ValueError,OSError,KeyError,TypeError):continue
        if not found:continue
        proof=[j for j in selected if A[j]['kind']==KIND and any(p['id']==i and p['sha256']==A[i]['sha256'] and p['fp']==A[i]['fp'] and p['version']==A[i]['version'] for p in A[j]['parents'])]
        exact=len(proof)==1 and m.verdict(proof[0],'grounded-jump',RULES) and m.verdict(proof[0],'grounded-jump',RULES)['verdict']=='PASS'
        # Exact independently signed pre-motion source geometry can now
        # exist without any diagnostic ancestor. It is never force/physical
        # certification. Report the remaining actual movement hold rather
        # than imply the original source review is still unbuilt.
        from motion import grounded_jump_authority as GJA
        import gateset as GS
        reviewed=[]
        for si in found:
            st=json.loads(m.file(si).read_bytes())
            for p in A[si]['parents']:
                j=p['id'];a=A[j]
                if a['kind']!=GJA.KIND or a['draft'] or (p['fp'],p['sha256'],p['version'])!=(a['fp'],a['sha256'],a['version']):continue
                rr=GS.witness_rows(m,j,a['version'],a['fp'],GJA.SG,GJA.RULES)
                if rr and all(x['verdict']=='PASS' for x in rr):
                    q=json.loads(m.file(j).read_bytes())
                    if q.get('scope',{}).get('stage_sha256')==W.sha(W.canon(st)) and q.get('physical_force_approved') is False:reviewed.append(j)
        if len(reviewed)==len(found):
            note='current exact reviewed pre-motion source geometry exists; '
            from gates import bodies
            a=A[i];bound=GS.witness_rows(m,i,a['version'],a['fp'],'bound',bodies.RULES)
            measured=bool(bound) and any(v['rule']=='GJP-01' and v['verdict']=='PASS' for v in bound) and any(v['rule']=='GJP-02' and v['verdict']=='NEEDS REVIEW' and v.get('missing_units') for v in bound)
            note+=('current independently remeasured native numeric receipt exists; ' if measured else 'independent diagnostic native proof exists; ' if exact else 'no exact selected independent native support proof; ')
            note+='actual production force, contact pressure/angular calibration and visual approval remain required'
        else:note='current independently replayed diagnostic proof exists, actual owner material/rig calibration and production source authorization still missing' if exact else 'source grounded jump has no current exact selected independent calibrated support proof'
        out.append(dict(code='GROUNDED JUMP HOLD',artifact=i,gate='grounded-jump',detail=note))
    return out
REGISTRY=[dict(id='GJUMP-01',family='grounded-jump-record',purpose='exact registered source and actual native grounded jump and force remeasurement',applies_to=['studio'],inputs=['plan-2','metric-layout-1','stage-1','motion-3','skeleton-1'],unit='item',tolerance='exact published geometry, source timing and existing F3 plus calibrated support wrench',tolerance_source='independently declared source geometry and numeric capacity; diagnostic only',department='movement',severity='blocking',checker='motion/grounded_jump_record.py:gate',controls=['f6_grounded_jump_record:test_actual_registered_jump_proof'],faults=['f6_grounded_jump_record:test_missing_current_proof_and_guard_only_refuse'])]
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);d=build(E,diagnostic=a.diagnostic);W.fresh(path,h,E);W.atomic_output(Path(a.output),{'proof.json':W.canon(d)+b'\n'})
    except Exception as e:print('REFUSED:',str(e)[:1000]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
