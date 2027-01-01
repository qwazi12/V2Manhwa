"""Immutable selected pre-motion narration timing records. Reads existing PCM only."""
import argparse,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as W
from narration import plan_timing as N,align as AL
from plan import schema as X,story
from world import state_gate as WG,record_worker as REC
RULES='narration-timing-record-1'
KIND='narration-plan-timing'
AUDIO='narration-source-audio'
ROLES=('text','audio','words','scope','plan')
def need(x,msg):
    if not x:raise ValueError(msg)
def read(E,i):
    need(i in E,'missing exact selected role '+i);r=E[i];h,b=W.regular(r['path'],i,capture=True);need(h==r['sha256'] and r.get('draws') is None,'changed or raster source '+i);return b
def rederive(plan,source,nset,inputs):
    P=W.exact_json(plan,'original plan');d=W.exact_json(nset,'narration set')
    need(set(d)=={'format',*ROLES} and d['format']=='narration-set-1' and set(inputs)==set(ROLES),'wrong exact narration source set')
    try:
        v=W.exact_json(source,'source')
        if v.get('format')=='story-source-1':
            need(v==P['source'],'canonical independent story source differs')
            s=v
        elif v.get('format')=='chapter-reader-package-1':
            from plan import readings as RD
            RD.chapter_contract(v['request'],v['request']['text'])
            need(v.get('request_sha256')==v['request']['request_sha256'] and v.get('source_sha256')==v['request']['source_sha256'],'chapter request seal differs')
            # The existing factory validates the source/run request, and this
            # exact independent package must reproduce the sealed story units.
            s=story.text_source(v['request']['text'],'typed story')
        else:raise ValueError('source must be typed story or sealed chapter')
    except (ValueError,UnicodeDecodeError,AttributeError):
        s=story.text_source(source.decode('utf-8'),'typed story')
    need(all(s[k]==P['source'][k] for k in ('kind','units','sha256')),'foreign independent source units')
    need(all(W.sha(inputs[k])==d[k] for k in ROLES),'narration selected bytes differ from exact set hash')
    aligned=AL.align(*(inputs[k] for k in ROLES),{k:d[k] for k in ROLES},hz=240)
    ar=AL.canonical(aligned);pins=dict(plan=W.sha(plan),alignment=W.sha(ar),source=s['sha256'])
    q,receipt=N.compile_plan(plan,ar,pins)
    return q,dict(format=KIND+'-record-1',status='NEEDS REVIEW',production_blocking=True,receipt=receipt,plan=q,alignment_sha256=W.sha(ar),narration_set_sha256=W.sha(nset))
def derive(E,*,plan_id,source_id,nset_id):
    need(E[plan_id]['kind']=='plan-2' and E[nset_id]['kind']=='narration','exact typed plan and narration set required')
    need(E[source_id]['kind'] in ('data','story-source'),'wrong direct source type')
    need(any(r['id']==source_id for r in E[plan_id]['parents']),'original plan lacks independently selected source role')
    raw=read(E,nset_id);d=W.exact_json(raw,'narration set')
    need(set(d)=={'format',*ROLES} and d['format']=='narration-set-1','wrong narration set')
    ids={};parents={r['id'] for r in E[nset_id]['parents']}
    for k in ROLES:
        m=[i for i in parents if i in E and E[i]['sha256']==d[k] and E[i]['kind']==(AUDIO if k=='audio' else 'data')]
        need(len(m)==1,'exact directly selected original '+k+' source missing or ambiguous')
        ids[k]=m[0]
    need(len(set(ids.values()))==5,'one artifact cannot supply multiple narration roles')
    used={plan_id,source_id,nset_id,*ids.values()}
    need(len(used)==8 and all(i in used or r['kind'] in ('code','report') for i,r in E.items()),'foreign or ambiguous directly selected timing role')
    q,v=rederive(read(E,plan_id),read(E,source_id),raw,{k:read(E,i) for k,i in ids.items()})
    v['selected']={k:REC.pin(i,E) for k,i in {'original_plan':plan_id,'source':source_id,'narration_set':nset_id,**ids}.items()}
    return q,v
def scope(c):
    m,S=WG.snapshot(c);a=S[c.id][0]
    E={i:dict(path=p,kind=b['kind'],version=b['version'],fingerprint=b['fp'],sha256=b['sha256'],parents=b['parents'],draft=bool(b.get('draft')),draws=b.get('draws')) for r in a['parents'] for i in [r['id']] for b,p in [S[i]]}
    return m,S,a,E
def line(c,rule,v,msg,kind='measured'):
    a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact existing original narration/source plan replay, independent word/meaning witness separate',evidence=dict(kind=kind,source='current exact selected original bytes and native timing decisions',checker='narration/timing_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def audio_gate(c):
    try:
        m,S,a,E=scope(c);need(a['kind']==AUDIO and not a.get('draft'),'wrong supplied narration source type')
        h,b=W.regular(Path(c.file).resolve(),c.id,capture=True);need(h==a['sha256'],'source audio changed');d=AL.wav_duration(b)
        need(WG.snapshot(c)[1]==S,'source changed during readback')
        return [line(c,'NTR-01','PASS','actual supplied PCM duration conforms: '+str(d)+'; no testimony to speech/permission')]
    except (Exception,SystemExit) as e:return [line(c,'NTR-01','FAIL',e)]
def timing_gate(c):
    try:
        m,S,a,E=scope(c);need(a['kind']==KIND and a.get('draft') is True,'timing descriptor must stay draft')
        d=W.exact_json(c.file.read_bytes(),'retiming descriptor');sel=d['selected'];args={k:sel[v]['id'] for k,v in [('plan_id','original_plan'),('source_id','source'),('nset_id','narration_set')]}
        need(set(E)>={*args.values()} and set(sel)=={'original_plan','source','narration_set',*ROLES},'wrong directly selected roles')
        _,v=derive(E,**args);need(c.file.read_bytes()==W.canon(v)+b'\n','timing descriptor differs from independent source/audio numerical replay')
        need(WG.snapshot(c)[1]==S,'timing source changed during replay')
        return [line(c,'NTR-02','PASS','exact registered PCM timing, new common cuts and causal action schedule reproduced'),line(c,'NTR-03','NEEDS REVIEW','actual spoken words, source-to-narration meaning and timestamps require independent witness','declared')]
    except (Exception,SystemExit) as e:return [line(c,'NTR-02','FAIL',e)]
def adopt_gate(c):
    """Called by ordinary plan gate where a producer declares a retiming."""
    try:
        m,S,a,E=scope(c)
        from narration import source_review as SR
        reviewed=[i for i,b in E.items() if b['kind']==SR.KIND]
        hits=[i for i,b in E.items() if b['kind']==KIND]
        if reviewed:
            need(len(reviewed)==1 and not hits and not a.get('draft'),'exact nondraft reviewed timing successor required')
            from gateset import Ctx
            i=reviewed[0];nested=Ctx(c.root,c.project,m.file(i),m=m,id=i)
            need(all(r['verdict']=='PASS' for r in SR.gate(nested)),'reviewed timing successor failed live replay')
            d=W.exact_json(read(E,i),'reviewed timing')
            need(W.exact_json(c.file.read_bytes(),'retimed plan')==d['plan'],'retimed plan differs from reviewed timing')
            return [line(c,'NTR-04','PASS','exact reviewed source narration timing; visual source obligations remain')]
        if not hits:
            p=W.exact_json(c.file.read_bytes(),'plan')
            need('exact pinned measured narration windows' not in str(p.get('seconds_prov','')),'narration-retimed plan has no selected timing descriptor')
            return []
        need(len(hits)==1 and a['draft'] is True,'retimed plan must have one exact draft timing descriptor')
        d=W.exact_json(read(E,hits[0]),'retiming descriptor')
        from gateset import Ctx
        nested=Ctx(c.root,c.project,m.file(hits[0]),m=m,id=hits[0]);F=timing_gate(nested)
        need(any(r['rule']=='NTR-02' and r['verdict']=='PASS' for r in F) and not any(r['verdict']=='FAIL' for r in F),'selected timing descriptor does not independently rederive')
        need(d.get('format')==KIND+'-record-1' and W.exact_json(c.file.read_bytes(),'retimed plan')==d['plan'],'retimed plan not exact selected descriptor')
        return [line(c,'NTR-04','PASS','retimed plan matches exact selected draft timing descriptor; inherited gates remain')]
    except (Exception,SystemExit) as e:return [line(c,'NTR-04','FAIL',e)]
def plan_gate(c):
    from studio import native_gates as NG
    return NG.plan(c)+adopt_gate(c)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--plan');p.add_argument('--source');p.add_argument('--narration');p.add_argument('--adopt');p.add_argument('--diagnostic',action='store_true');a=p.parse_args()
    try:
        need(a.diagnostic,'draft-only pre-motion timing');path,h,E=W.snapshot(a.inputs)
        if a.adopt:
            need(E[a.adopt]['kind']==KIND and E[a.adopt]['draft'],'exact typed draft timing record required');d=W.exact_json(read(E,a.adopt),'timing record');need(d.get('format')==KIND+'-record-1','wrong timing record')
            out={'plan.json':X.canon(d['plan']).encode()}
        else:
            q,v=derive(E,plan_id=a.plan,source_id=a.source,nset_id=a.narration);out={'timing.json':W.canon(v)+b'\n'}
        W.fresh(path,h,E);W.atomic_output(Path(a.output),out)
    except (Exception,SystemExit) as e:print('REFUSED:',str(e)[:300]);return 2
    return 0
REGISTRY=[dict(id=i,family='narration-timing-record',purpose=p,applies_to=['studio'],inputs=['narration-source-audio','narration-set-1','plan-2','narration-plan-timing-1'],unit='item',tolerance='exact existing PCM/selected scopes and native retiming replay',tolerance_source='exact source and independently measured duration; actual words/timestamps independent',department='planning',severity='blocking',checker='narration/timing_record.py:'+fn,controls=controls,faults=['narration_timing_record:'+fault]) for i,p,fn,controls,fault in [
('NTR-01','read-only supplied PCM structure and exact duration','audio_gate',[],'test_invalid_audio_source'),
('NTR-02','exact original source + audio timing + native retimed plan','timing_gate',['f5_narration_plan_timing:test_controls'],'test_guard_only_or_missing_audio'),
('NTR-03','actual independent word/time/source semantic witness still owed','timing_gate',[],'test_guard_only_or_missing_audio'),
('NTR-04','retimed plan equals independently replayed timing descriptor','adopt_gate',['f5_narration_plan_timing:test_actual_cli_and_replay'],'test_guard_only_or_missing_audio')]]
for r in REGISTRY:
    if not r['controls']:r['no_control_reason']='no authorized matching PCM/independent semantic witness; code-only, no generated fixture'
if __name__=='__main__':raise SystemExit(main())
