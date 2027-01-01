"""Independent registered source/seat-cycle native contact and wrench proof.

No new actor pose solving, no source approval. The exact published native
motion's FK, finite ground geometry, contacts and force capacity are remeasured from
live direct data parents; the stored producer witness is only compared last.
"""
import argparse,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import supported_posture as SP,posture_stage as PS,worker as W,stage as ST,solve as SOL
from world import state_gate as WG
from gates import temporal as T,support as S,grasp as G
KIND='seat-cycle-proof';FORMAT='seat-cycle-proof-1';RULES='seat-cycle-record-1'
def need(x,msg):
    if not x:raise ValueError(msg)
def pin(i,E):
    a=E[i];return dict(id=i,kind=a['kind'],version=a['version'],fp=a['fingerprint'],sha256=a['sha256'])
def one(E,kind,fmt=None):
    I=[i for i,r in E.items() if r['kind']==kind];need(len(I)==1,'exact one selected '+kind+' required');i=I[0];d,b=W.read_json(E,i,{kind});need(fmt is None or d.get('format')==fmt,'wrong format '+kind);return i,d,b
def parents(E,child,ids):
    for i in ids:need(any(W.ref_matches(q,i,E) for q in E[child]['parents']),'missing exact direct data parent '+i+' of '+child)
def build(E,*,diagnostic=False):
    need(diagnostic is True,'native seat cycle proof is diagnostic only')
    W.registered_code(E,ROOT/'motion/seat_cycle_record.py',ROOT/'motion/supported_posture.py',ROOT/'motion/posture_stage.py',ROOT/'motion/stage.py',ROOT/'motion/solve.py',ROOT/'world/contact_wrench.py',ROOT/'gates/support.py',ROOT/'gates/temporal.py')
    pi,p,praw=one(E,'plan-2','plan-2');li,L,lraw=one(E,'metric-layout',W.LAYOUT);si,stage,sraw=one(E,'stage','stage-1');mi,m,mraw=one(E,'motion','motion-3')
    _,_,layout=W.plan_and_layout(E,pi,li,True);need(E[si]['draft'] is True and E[mi]['draft'] is True,'seat cycle source stage/motion remain draft')
    exact_stage=ST.from_plan(p,layout);need(not ST.problems(exact_stage) and W.canon(stage)==W.canon(exact_stage),'published native stage differs from exact source/metric stage')
    spec=PS.validate(stage);need(spec['mode']=='stand_sit_stand','no exact complete source seat cycle')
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
    need(m['objects']==spec['objects'] and m['surfaces']==spec['surfaces'],'actual native chair/floor geometry differs from calibrated source stage')
    with tempfile.TemporaryDirectory(prefix='native-seat-cycle-record-') as td:
        root=Path(td)
        for key,(rid,d,b) in sk.items():
            dst=root/Path(E[rid]['path']).name;need(not dst.exists() or dst.read_bytes()==b,'rig basename collision');dst.write_bytes(b)
        report=measure(m,spec,root)
    return dict(format=FORMAT,status='REPRODUCED_NATIVE_DIAGNOSTIC',source_authority='UNVERIFIED',production_eligible=False,motion_sha256=W.sha(mraw),stage_sha256=W.sha(sraw),cycle=report,parents={i:pin(i,E) for i in sorted(used)})
def measure(m,spec,root):
    from numpy import asarray,mean,linalg,max as npmax,abs as npabs
    obs=T.Motion(m,root);K=S.Contacts(obs);who=spec['actor'];p=spec['phases'];touch,le,re=p['seat_touch_i'],p['lean_end_i'],p['rise_end_i']
    need(m['skeletons'][who]['sha256']==spec['skeleton_sha256'],'actual cycle rig differs')
    roster,first,last=SP.contact_roster(m,root,who,spec['floor_surface'],spec['seat_surface'],spec['mode'])
    need(roster==m['contacts'] and p['stand_end_i']<first<=touch and le<=last<re,'actual measured material contact lifecycle differs')
    z=K.rows[who,'seat_bottom',spec['seat_surface']]
    need(npmax(npabs(z['height'][touch:le+1]))<=max(1e-5,3*obs.q),'strict material bearing absent in complete source seat cycle')
    patch=obs.patch(who,'seat_bottom');pts=obs.place(who,patch,[mean(patch['points'],axis=0)])
    need(float(npmax(linalg.norm(pts[touch:le+1,0]-asarray(spec['seat_anchor_m']),axis=1)))<=.001,'seat material anchor differs')
    pelvis=obs.joint(who,'pelvis');need(linalg.norm(pelvis[0]-asarray(spec['stand_root_m']))<=.001 and linalg.norm(pelvis[re]-asarray(spec['stand_root_m']))<=.001,'actual standing source root not attained')
    for side in 'LR':
        patch=obs.patch(who,side+'sole');q=obs.place(who,patch,patch['points'])
        need(float(npmax(linalg.norm(q-q[0],axis=2)))<=S.DRIFT[0],'actual planted sole drifts')
    findings=[]
    for check in (T.check,S.check,G.check):findings.extend(check(m,base=root))
    need(not [v for v in findings if v['verdict']=='FAIL'],'actual registered seat cycle fails original strict native physics')
    loads=SP.wrench(m,root,spec,le-1,touch)
    need(all(v['seat_N']==0 for v in loads[:touch]) and loads[p['settle_end_i']]['seat_N']>0 and all(v['seat_N']==0 for v in loads[le:]),'actual seat load outside physical bearing or no supported hold')
    old=m.get('solver',{}).get('supported_posture_report',{})
    need(old.get('seat_bearing_start_i')==touch and old.get('seat_load_end_i')==le and old.get('stand_effect_i')==re and old.get('seat_first_touch_i')==first and old.get('seat_last_touch_i')==last and W.canon(old.get('provisional_loads'))==W.canon(loads),'actual independently remeasured native seat lifecycle/load differs from producer receipt')
    return dict(status='PROVISIONAL_NUMERIC_SEAT_CYCLE',production_eligible=False,seat_bearing_start_i=touch,seat_load_end_i=le,stand_effect_i=re,seat_first_touch_i=first,seat_last_touch_i=last,provisional_loads=loads,original_failures=0,original_reviews=sum(v['verdict']=='NEEDS REVIEW' for v in findings),holds=['full chair volume and owner-calibrated angular/contact-pressure proof absent'])
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule='SEATCYCLE-01',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:600],expected='actual registered seat bearing, source rise, motion FK, capacity and wrench remeasured, diagnostic only',evidence=dict(kind='measured',source='live direct data parents independent numerical remeasurement',checker='motion/seat_cycle_record.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        _,S0=WG.snapshot(c);a=S0[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'seat cycle proof must be typed and draft')
        E={p['id']:dict(kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],path=f,parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws'),**({'guard_parents':b['guard_parents']} if b.get('guard_parents') else {})) for p in a['parents'] for b,f in [S0[p['id']]]}
        out=build(E,diagnostic=True);need(c.file.read_bytes()==W.canon(out)+b'\n','published seat cycle proof differs from independent remeasurement')
        need(WG.snapshot(c)[1]==S0,'registered parent changed during proof')
        return [row('PASS','exact source seat cycle and native wrench remeasured; no owner calibration authority')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
def production_hold(m,selected,makes):
    """No production consumption if exact seat cycle authority absent.
    Legacy other posture graphs are unaffected. Diagnostic stages can still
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
                if d.get('supported_posture',{}).get('spec',{}).get('mode')=='stand_sit_stand':found.append(sid)
            except (ValueError,OSError,KeyError,TypeError):continue
        if not found:continue
        proof=[j for j in selected if A[j]['kind']==KIND and any(p['id']==i and p['sha256']==A[i]['sha256'] and p['fp']==A[i]['fp'] and p['version']==A[i]['version'] for p in A[j]['parents'])]
        exact=len(proof)==1 and m.verdict(proof[0],'seat-cycle',RULES) and m.verdict(proof[0],'seat-cycle',RULES)['verdict']=='PASS'
        out.append(dict(code='SEAT CYCLE HOLD',artifact=i,gate='seat-cycle',detail='current independently replayed diagnostic proof exists, actual owner material/rig calibration and production source authorization still missing' if exact else 'source seat cycle has no current exact selected independent calibrated support proof'))
    return out
REGISTRY=[dict(id='SEATCYCLE-01',family='seat-cycle-record',purpose='exact registered source and actual native seat cycle and force remeasurement',applies_to=['studio'],inputs=['plan-2','metric-layout-1','stage-1','motion-3','skeleton-1'],unit='item',tolerance='exact published geometry, source timing and existing F3 plus calibrated support wrench',tolerance_source='independently declared source geometry and numeric capacity; diagnostic only',department='movement',severity='blocking',checker='motion/seat_cycle_record.py:gate',controls=['f6_seat_cycle_record:test_actual_registered_cycle_proof'],faults=['f6_seat_cycle_record:test_missing_current_proof_and_guard_only_refuse'])]
def main():
    p=argparse.ArgumentParser();p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);d=build(E,diagnostic=a.diagnostic);W.fresh(path,h,E);W.atomic_output(Path(a.output),{'proof.json':W.canon(d)+b'\n'})
    except Exception as e:print('REFUSED:',str(e)[:1000]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
