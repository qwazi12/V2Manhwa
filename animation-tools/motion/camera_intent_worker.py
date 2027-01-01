"""Immutable selected source-aware camera intent record; no render or recut."""
import argparse,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import camera_intent as I,worker as W
from world import record_worker as REC,state_gate as WG
RULES='camera-intent-record-1'
KIND='camera-intent'
FORMATS=dict(source='story-source-1',plan='plan-2',layout='metric-layout-1',stage='stage-1',motion='motion-3',camera='camera-1')
def need(ok,msg):
    if not ok:raise ValueError(msg)
def selected(entries):
    ids={r:REC.pick(entries,(k,),(FORMATS[r],))[0] for r,k in I.KINDS.items()}
    used=set(ids.values())
    need(len(used)==len(ids) and all(i in used or a['kind'] in ('code','report') for i,a in entries.items()),'foreign or duplicate selected camera-intent role')
    for role,deps in [('plan',['source']),('layout',['plan']),('stage',['plan','layout']),('motion',['stage']),('camera',['plan','stage','motion'])]:
        REC.require_ancestors(entries,ids[role],[ids[d] for d in deps])
    raw={}
    for r,i in ids.items():
        _,raw[r]=W.read_json(entries,i,{I.KINDS[r]})
    pins={r:REC.pin(i,entries) for r,i in ids.items()}
    return raw,pins,ids
def build(entries,*,diagnostic=False):
    need(diagnostic is True,'camera intent record is diagnostic numeric source/geometry, not adopted camera or approval')
    raw,pins,_=selected(entries)
    return {'camera-intent.json':W.canon(I.build(raw,pins))+b'\n'}
def finding(c,rule,v,why,units,*,kind='measured',shot='all',unit='native-sample',**extra):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,shot=shot,frames=None,unit=unit,
        units=units if v=='PASS' else [],missing_units=[] if v=='PASS' else units,
        observed=str(why)[:300],expected='exact independently rederived source action and current native camera coverage; no final image approval',
        evidence=dict(kind=kind,source='current registered selected source/plan/layout/stage/motion/camera bytes',checker='motion/camera_intent_worker.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),**extra)
def gate(c):
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a.get('draft') is True,'camera intent must be a distinct draft diagnostic record')
        # Fresh full security closure already checked by WG, but only selected
        # direct refs provide worker roles. Guard refs never count as source.
        E={p['id']:dict(path=path,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],draws=b.get('draws'),draft=bool(b.get('draft')),parents=b['parents']) for p in a['parents'] for b,path in [S[p['id']]]}
        raw,pins,ids=selected(E);data=I.build(raw,pins)
        need(I.equal(data,WG.read(c.file)),'camera intent worker output differs from independent live replay')
        need(a.get('shot') in (None,'all') and a.get('frames') in (None,[0,data['scope'][1]-1]),'registered camera intent scope differs')
        # Clear numeric inputs only. Parent camera and source authority are
        # separate current gates, not implied by measuring this projection.
        F=[finding(c,'CAMI-01','PASS','exact current selected source/geometry parents and source action ledger',[data['scope']],unit='native-range')]
        work=[(row['shot'],a) for row in data['rows'] for a in row['actions']]
        for shot,row in work:
            if row['clipped_ticks']:
                F.append(finding(c,'CAMI-02','FAIL','critical source action points/vertices clipped or behind near plane',row['clipped_ticks'],shot=shot,event=row['event']))
            elif row['missing_landmarks'] or row['measured_min_canvas_margin_px'] is None:
                F.append(finding(c,'CAMI-02','NEEDS REVIEW','critical source action point/vertex coverage missing',[row['native_interval']],shot=shot,event=row['event'],unit='native-range',kind='declared'))
            else:
                F.append(finding(c,'CAMI-02','PASS',f"all measured source action points/vertices inside current camera; min margin {row['measured_min_canvas_margin_px']:.3f}px",[row['native_interval']],shot=shot,event=row['event'],unit='native-range'))
        if not work:F.append(finding(c,'CAMI-02','NEEDS REVIEW','no measured source action geometry rows',[data['scope']],kind='declared',unit='native-range'))
        from gateset import witness_rows
        from policy import POLICY
        cam=S[ids['camera']][0];live=witness_rows(m,ids['camera'],cam['version'],cam['fp'],'camera',POLICY['gates']['camera']['camera'])
        need(not live or not any(r['verdict']=='FAIL' for r in live),'independent current camera checker failed')
        missing=list(data['holds'])
        if not live or not any(r['rule']=='MCAM-01' and r['verdict']=='PASS' and r.get('evidence',{}).get('kind')=='measured' for r in live):missing.append('fresh independent camera checker witness missing')
        F.append(finding(c,'CAMI-03','NEEDS REVIEW','; '.join(missing),[data['scope']],kind='declared',unit='native-range'))
        need(WG.snapshot(c)[1]==S,'camera intent parent changed during gate')
        return F
    except (Exception,SystemExit) as e:return [finding(c,'CAMI-01','FAIL',str(e),[c.id],unit='item')]
REGISTRY=[dict(id=id,family='camera-intent',purpose=purpose,applies_to=['studio'],inputs=['story-source-1','plan-2','metric-layout-1','stage-1','motion-3','camera-1'],unit='native-sample',tolerance='exact source/geometry identities and projection coverage',tolerance_source='independent source action and metric camera rederive',department='camera',severity='blocking',checker='motion/camera_intent_worker.py:gate',controls=['camera_intent_record:test_actual_worker_gate'],faults=['camera_intent_record:test_selected_guard_only_refused','camera_intent_record:test_actual_worker_gate']) for id,purpose in [('CAMI-01','current exact selected native action geometry ledger'),('CAMI-02','critical source action geometry stays in native frustum'),('CAMI-03','actual source intent and art visibility unwaivable until measured')]]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);d=build(E,diagnostic=a.diagnostic);W.fresh(path,h,E);W.atomic_output(Path(a.output),d)
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())
