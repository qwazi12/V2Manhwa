"""Independent articulation observation metadata, no observer launch here.
An actual enrolled current in-process observation witness and separately signed
independent amodal alpha evidence are mandatory. No renderer mask, synthetic
mask, or receipt-only trust. Future independent acquisition remains held.
"""
import copy
from pathlib import Path
from assets import articulation_pipeline as AP,design_adoption as DA
from assets.design_paths import resolve,root_path
from character import assembly as AS,skeleton as SK
from finish import production_cels as PC,production_cel_worker as CW
from studio.art_terminal_verifier import signed
from motion import worker as W
from manifest import Manifest
import observer as OB
JOB='articulation-observer-job';JOB_RULE='articulation-observer-job-2';RETURN='articulation-observer-return';RETURN_RULE='articulation-observer-return-1';RETURN_SOURCE='articulation-observer-response-source';VISIBLE='articulation-pose-visible-mask';AMODAL='articulation-pose-amodal-mask';AMODAL_SOURCE='articulation-independent-amodal-source';AMODAL_PROOF='articulation-amodal-proof';AMODAL_RULE='articulation-amodal-proof-2';AMODAL_REVIEW='independent-amodal-review';AMODAL_REVIEW_RULE='independent-amodal-review-1';OBS_RULE='articulation-pose-observation-1'
MODES=(JOB,RETURN,AMODAL_PROOF,AP.OBS)
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def hold(ok,msg):
    if not ok:raise Hold(msg)

def observer_identity():
    """Only shipped immutable actual enrollment, never temporary TEST LIST."""
    ready=[]
    for name in sorted(OB.ENROLLED):
        x=OB.enrollment(name);e=x['entry']
        if e is not None and x['origin']=='real':
            ready.append(dict(name=name,version=str(e['version']),code=e['code'],command=list(e['command'])))
    return ready[0] if len(ready)==1 else None

def picture_job(m,c,rec,selected,guards,job):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,AP.JOBS);pi=DA._role(rec,ids,AP.PICTURE);layers=[i for i in ids if rec[i][1]['kind']==AP.LAYER];need(set(ids)=={ji,pi,*layers} and len(ids)==len(set(ids)) and DA.approved_live(m,ji,'assembly-jobs') and DA.approved_live(m,pi,'pose-picture'),'exact current posed picture/jobs/layers required');PC.approved(c,m,[*selected,*guards]);J=DA._read(rec,ji);q=AP.item(J,job);bound=dict(q['pose_binding'],layers=AP.layer_roster(q,[rec[i][1] for i in layers]));need(ji in m._upstream(pi) and set(layers)<=m._upstream(pi),'assembled picture missing selected source layer/job ancestry')
    for i in layers:need(DA.approved_live(m,i,'pose-layer'),'current exact posed layer technical witness missing')
    S=DA._read(rec,J['roles']['sheet']['id']);K=DA._read(rec,J['roles']['skeleton']['id']);units=AS.observation_units(SK.Skeleton(K),S,J['actor'],bound);identity=observer_identity()
    return dict(format=JOB_RULE,job=job,job_set=PC.pin(rec[ji][1]),picture=PC.pin(rec[pi][1]),picture_path=root_path(m.root,rec[pi][0]),layers=[PC.pin(rec[i][1]) for i in sorted(layers)],bound=AS.observation_artifact(bound),clock=q['clock'],units=units,observer=identity,status='CURRENT_ENROLLED_OBSERVER_JOB' if identity is not None else 'HELD_NO_UNIQUE_REAL_ENROLLED_OBSERVER',provider_authorized=False,production_release=False)

def receipt_scope(job,observed):
    """Check exact raw receipt metadata, then require actual in-process witness.
    No `_runs` mutation, no look/settle or reader/provider invocation.
    """
    hold(job['observer'] is not None and job['status']=='CURRENT_ENROLLED_OBSERVER_JOB' and observer_identity()==job['observer'],'no exact currently enrolled observer or ambiguous enrollment')
    need(type(observed) is dict and observed.get('source')=='observer' and observed.get('observer')=={'name':job['observer']['name'],'version':job['observer']['version']},'wrong exact independent observer identity')
    r=observed.get('receipt');need(type(r) is dict and r.get('observer')==job['observer']['name'] and r.get('code')==job['observer']['code'] and r.get('version')==job['observer']['version'],'foreign independent observer receipt')
    ok,why=OB.trusted(observed,job['picture']['sha256'],job['clock'],job['bound'],job['units']);hold(ok,'actual enrolled current-process witness missing: '+why)
    for x in observed['parts']:need(x.get('amodal') is None,'raw image-only observer receipt cannot carry invented amodal evidence')
    return True

def return_scope(m,c,rec,selected,guards,raw,*,resolved=None):
    from assets import articulation_acquisition as ACQ
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,JOB);src=DA._role(rec,ids,RETURN_SOURCE);masks=[i for i in ids if rec[i][1]['kind']==VISIBLE];need(set(ids)=={ji,src,*masks} and len(ids)==len(set(ids)) and DA.approved_live(m,ji,'observer-job'),'exact current observer job and actual response source required');PC.approved(c,m,[*selected,*guards]);J=DA._read(rec,ji)
    need(raw==DA._read(rec,src) and set(raw)=={'format','job','observed'} and raw['format']=='articulation-observer-response-source-1' and raw['job']==PC.pin(rec[ji][1]) and ji in m._upstream(src),'raw independent source reply does not name exact job');receipt_scope(J,raw['observed']);observed=raw['observed'];used=set();partids=set()
    refs={}
    for x in observed['parts']:
        id=x['id'];need(id in J['units'] and id not in partids,'foreign/duplicate observed part identity');partids.add(id)
        ref=x.get('visible')
        if ref is None:continue
        refs[id]=ref
    ai=DA._role(rec,PC.selected(rec[src][1]),ACQ.ACQUIRE)
    paths=ACQ.visible_paths(m,c,rec,ji,ai,J,refs,masks,response=src)
    for ref in paths.values():
        p=resolve(m.root,ref['path']);hits=[i for i in masks if rec[i][0]==p and rec[i][1]['sha256']==ref['sha256']];need(len(hits)==1 and hits[0] not in used and ji in m._upstream(hits[0]) and J['picture']['id'] in m._upstream(hits[0]) and hits[0] in m._upstream(src),'visible mask not exact independently acquired selected observer source');used.add(hits[0])
    need(used==set(masks),'unused/extra actual typed visible mask bytes')
    if resolved is not None:resolved.update(paths)
    return dict(format=RETURN_RULE,job=PC.pin(rec[ji][1]),response_source=PC.pin(rec[src][1]),picture=J['picture'],visible_masks=[PC.pin(rec[i][1]) for i in sorted(masks)],observed=observed,authority='ACTUAL_IN_PROCESS_INDEPENDENT_VISIBLE_OBSERVATION_ONLY',production_release=False)

def evidence_paths(m,c,rec,oi,observation,assembly,picture,masks):
    """Replay the exact witnessed return without putting physical paths in it."""
    parents=PC.selected(rec[oi][1])
    ji=DA._role(rec,parents,JOB);ri=DA._role(rec,parents,RETURN)
    job=DA._read(rec,ji);a=rec[ri][1];selected=PC.selected(a)
    src=DA._role(rec,selected,RETURN_SOURCE)
    need(PC.same(observation['observer_job'],PC.pin(rec[ji][1]))
         and PC.same(observation['observer_return'],PC.pin(a))
         and job['job']==observation['job'] and PC.same(job['job_set'],assembly)
         and PC.same(job['picture'],picture) and PC.noncode(a,rec)==[ji,src,*masks]
         and DA.approved_live(m,ri,'observer-return'),'wrong visible observation ancestry')
    paths={}
    expected=return_scope(m,c,rec,selected,PC.guarded(a),DA._read(rec,src),resolved=paths)
    need(PC.same(DA._read(rec,ri),expected)
         and PC.same(expected['observed'],observation['evidence']['observed']),
         'changed visible return or independent observation')
    return paths

# Conservative engineering thresholds, not independently calibrated anime quality.
SHAPE_LIMITS=dict(min_iou=.90,max_missing=.05,max_excess=.05)
def measure_shape(expected,actual):
    import numpy as np
    need(type(expected) is np.ndarray and type(actual) is np.ndarray and expected.dtype==actual.dtype==np.bool_ and expected.ndim==2 and expected.shape==actual.shape,'invalid silhouette shape data')
    e=int(expected.sum());a=int(actual.sum());hold(e>0 and a>0,'empty expected/actual shape cannot prove hidden anatomy')
    # Exact equality alone cannot distinguish independent observation from
    # copied renderer mask. Refuse to promote this ambiguous result.
    hold(not np.array_equal(expected,actual),'pixel-identical expected silhouette may be copied renderer alpha; independent shape evidence unresolved')
    i=int((expected&actual).sum());u=int((expected|actual).sum());m=dict(iou=i/u,missing=(e-i)/e,excess=(a-i)/e)
    need(m['iou']>=SHAPE_LIMITS['min_iou'] and m['missing']<=SHAPE_LIMITS['max_missing'] and m['excess']<=SHAPE_LIMITS['max_excess'],'independent expected silhouette disagrees with rendered alpha: '+str(m))
    return m

def amodal_scope(m,c,rec,selected,guards,*,pixels=False,measurements=None):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,JOB);li=DA._role(rec,ids,AP.LAYER);mi=DA._role(rec,ids,AMODAL);src=DA._role(rec,ids,AMODAL_SOURCE);need(set(ids)=={ji,li,mi,src} and len(ids)==4 and DA.approved_live(m,ji,'observer-job') and DA.approved_live(m,li,'pose-layer'),'exact independently reviewed amodal mask source and corresponding layer required');PC.approved(c,m,[*selected,*guards]);J=DA._read(rec,ji);la=rec[li][1];ma=rec[mi][1];q=la.get('draws') or {};unit='.'.join(q.get(k,'') for k in ('actor','side','part'));need(unit in J['units'] and PC.pin(la) in J['layers'] and J['picture']['id'] in m._upstream(mi) and {ji,li,src}<=m._upstream(mi),'amodal mask wrong exact pose group/layer/source ancestry')
    need(not any(rec[i][1]['kind']=='articulation-renderer-mask' for i in m._all_upstream(mi) if i in rec),'renderer mask cannot substitute for independent amodal evidence')
    from assets import articulation_amodal_intake as AMI
    d,sv=AMI.verify_source(m,c,rec,src);p=rec[mi][0]
    need(d['job']==PC.pin(rec[ji][1]) and d['layer']==PC.pin(la) and d['picture']==J['picture'] and d['unit']==unit and d['mask_sha256']==ma['sha256'] and {ji,li,src}<=m._upstream(mi) and DA.approved_live(m,mi,'amodal-intake-mask'),'independent expected shape source not exact')
    if pixels:
        # The independently supplied expected shape is NOT the actual alpha.
        # Compare current actual layer after source/pixel identities checked.
        import cv2,numpy as np
        b=p.read_bytes();a=rec[li][0].read_bytes();need(W.sha(b)==ma['sha256'] and W.sha(a)==la['sha256'],'registered amodal/layer bytes changed')
        mask=cv2.imdecode(np.frombuffer(b,np.uint8),cv2.IMREAD_UNCHANGED);layer=cv2.imdecode(np.frombuffer(a,np.uint8),cv2.IMREAD_UNCHANGED);need(mask is not None and layer is not None and mask.ndim==2 and mask.dtype==np.uint8 and layer.ndim==3 and layer.shape[2]==4 and layer.dtype==np.uint8 and mask.shape==layer.shape[:2] and np.all(np.isin(mask,[0,255])),'invalid expected silhouette or actual alpha')
        measurement=measure_shape(mask>127,layer[:,:,3]>=128)
        if measurements is not None:measurements.update(measurement)

    return dict(format=AMODAL_RULE,job=PC.pin(rec[ji][1]),layer=PC.pin(la),mask=PC.pin(ma),mask_ref=dict(path=root_path(m.root,p),sha256=ma['sha256']),unit=unit,source=PC.pin(rec[src][1]),review_sha256=W.sha(W.canon(sv)),authority='INDEPENDENT_EXPECTED_SILHOUETTE_COMPARED_TO_ACTUAL_ALPHA_NOT_VISIBLE_OBSERVATION',production_release=False)

def derive_observation(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ji=DA._role(rec,ids,JOB);ri=DA._role(rec,ids,RETURN);proofs=[i for i in ids if rec[i][1]['kind']==AMODAL_PROOF];need(set(ids)=={ji,ri,*proofs} and len(ids)==len(set(ids)) and DA.approved_live(m,ji,'observer-job') and DA.approved_live(m,ri,'observer-return'),'exact current independent observer job/return required');PC.approved(c,m,[*selected,*guards]);J=DA._read(rec,ji);R=DA._read(rec,ri);need(R['job']==PC.pin(rec[ji][1]) and R['picture']==J['picture'],'wrong actual independent return identity');receipt_scope(J,R['observed']);masks={}
    for i in proofs:
        Q=DA._read(rec,i);unit=Q['unit'];need(DA.approved_live(m,i,'amodal-proof') and Q['job']==PC.pin(rec[ji][1]) and unit in J['units'] and unit not in masks and Q['layer'] in J['layers'] and Q['mask']['kind']==AMODAL,'wrong or duplicate independently reviewed amodal proof');masks[unit]=Q['mask_ref']
    hold(set(masks)==set(J['units']),'independent amodal proof missing for one or more exact posed groups')
    A=DA._read(rec,J['job_set']['id']);p=AP.item(A,J['job']);S=DA._read(rec,A['roles']['sheet']['id']);K=DA._read(rec,A['roles']['skeleton']['id']);expected=AS.derive_expected(SK.Skeleton(K),p['joints'],p['camera'],S,S['character'])
    ev=dict(format='parts-2',image=dict(path=J['picture_path'],sha256=J['picture']['sha256']),**J['clock'],projection=p['camera'],bound_to=J['bound'],expected=dict(source='plan+projection',parts=expected),observed=R['observed'],amodal_witnesses=masks)
    return dict(format=OBS_RULE,job=J['job'],observer_job=PC.pin(rec[ji][1]),observer_return=PC.pin(rec[ri][1]),amodal_proofs=[PC.pin(rec[i][1]) for i in sorted(proofs)],evidence=ev)

def declaration(mode,id,job):
    need(mode in MODES and DA.plain(id) and W.ishex(job),'exact pose observer metadata declaration');tag={JOB:'observer-job-',RETURN:'observer-return-',AMODAL_PROOF:'amodal-proof-',AP.OBS:'pose-observation-'}[mode];return dict(id=id,kind=mode,path=tag+job+'.json')

def derive(m,c,rec,selected,guards,mode,job):
    if mode==JOB:return picture_job(m,c,rec,selected,guards,job)
    if mode==RETURN:
        ids=[i for i in selected if rec[i][1]['kind']!='code'];sr=DA._role(rec,ids,RETURN_SOURCE);d=return_scope(m,c,rec,selected,guards,DA._read(rec,sr));need(DA._read(rec,d['job']['id'])['job']==job,'wrong exact pose observer return filename/job');return d
    if mode==AMODAL_PROOF:
        d=amodal_scope(m,c,rec,selected,guards);need((rec[d['layer']['id']][1].get('draws') or {}).get('item')==job,'wrong exact amodal group proof filename/job');return d
    d=derive_observation(m,c,rec,selected,guards);need(d['job']==job,'wrong pose observation filename/job');return d

def job_from_path(mode,path):
    import re
    tag={JOB:'observer-job-',RETURN:'observer-return-',AMODAL_PROOF:'amodal-proof-',AP.OBS:'pose-observation-'}[mode];r=re.fullmatch(re.escape(tag)+r'([a-f0-9]{64})\.json',path);need(r is not None,'wrong exact pose observer job filename');return r.group(1)

def stage(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    if code_only:
        need(output is None,'code-only preview cannot stage');return dict(authority='CODE_ONLY_NO_OBSERVER_ACQUISITION',production_release=False)
    job=job_from_path(mode,declared.get('path',''));need(declared==declaration(mode,declared.get('id'),job),'wrong exact observer metadata declaration');p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards,mode,job);CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'observer metadata bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output=dict(declared,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule,rv={JOB:('AOJ-01',JOB_RULE),RETURN:('AOR-01',RETURN_RULE),AMODAL_PROOF:('AAP-01',AMODAL_RULE),AP.OBS:('AOB-01',OBS_RULE)}[mode]
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact current enrolled independent pose observation and separately independently reviewed amodal layer alpha',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact registered typed independent observer and amodal evidence',checker='assets/articulation_observer.py',checker_version=rv,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:x for i,x in full.items() if i!=c.id};s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])];job=job_from_path(mode,c.file.name);doc=W.exact_json(c.file.read_bytes(),'independent pose metadata');need(not a['draft'] and derive(m,c,rec,s,g,mode,job)==doc,'wrong exact independent observer metadata derivation')
        if mode==JOB:hold(doc['status']=='CURRENT_ENROLLED_OBSERVER_JOB','no unique real enrolled observer: acquisition not available')
        measurements={}
        if mode==AMODAL_PROOF:need(amodal_scope(m,c,rec,s,g,pixels=True,measurements=measurements)==doc,'independent expected shape differs')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'independent observer scope changed');return row('PASS','exact current independently verified observer/amodal evidence metadata; no release or synthetic mask'+('; expected vs actual alpha '+str(measurements) if measurements else ''))
    except Hold as e:return row('NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit):return row('FAIL','invalid current independent pose observer/amodal evidence')
REGISTRY=[dict(id=id,family='independent-pose-observation',purpose=why,applies_to=['studio'],inputs=[JOB,RETURN,RETURN_SOURCE,VISIBLE,AMODAL,AMODAL_SOURCE,AMODAL_PROOF,AP.OBS],unit='item',tolerance='exact actual independent current process witness and reviewed layer alpha/bytes',tolerance_source='existing enrolled image-only observer and separate independently reviewed amodal mask source',department='character',severity='blocking',checker='assets/articulation_observer.py:gate',controls=[],faults=['f_articulation_observer:test_receipt_requires_current_witness','f_articulation_observer:test_renderer_mask_not_amodal'],note='No enrolled actual observer or acquired independent amodal media; live positive deferred') for id,why in [('AOJ-01','current actual enrolled observer job'),('AOR-01','actual independent visible return and exact source masks'),('AAP-01','actual separately reviewed layer alpha'),('AOB-01','exact independent pose observation with immutable raw receipt and amodal map')]]
