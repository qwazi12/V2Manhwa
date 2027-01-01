"""Trusted future diagnostic depth-rank raster/ledger coordinators.
The ordinary runner must declare exact diagnostic=True modes and always
register output as draft. Raster execution additionally needs the owner's
narrow exact MA media stage, independently rechecked before any encoding.
No production promotion, renderer invocation, provider or CLI entry.
"""
import sys,re
from pathlib import Path
import cv2,numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from finish import production_cels as PC,production_cel_worker as CW,background_observation as V
from world import background_plan as B
from render import depth_rank_consumer as D,native_occlusion_record as N,native_raster_worker as W,raster_provenance as RPV,proof_on_record as P,bloodshot_layers as BL
from studio import media_authority as MA
from motion import worker as MW
RULES='depth-rank-stage-worker-1'
RASTER_MODE='depth-rank-raster'
LEDGER_MODE='depth-rank-ledger'
LEDGER_PATH='depth-ranked-layer-ledger.json'
MODES=(RASTER_MODE,LEDGER_MODE)
need=PC.need
pin=PC.pin

def declaration(mode,o):
    """Strict output validation for ordinary runner coordinator_mode; the
    stage itself must separately be diagnostic=True. No arbitrary path."""
    need(mode in MODES and isinstance(o,dict),'invalid rank worker mode/declaration')
    if mode==LEDGER_MODE:
        need(set(o)=={'id','kind','path'} and isinstance(o['id'],str) and o['id'] and o['kind']==D.KIND and o['path']==LEDGER_PATH,'wrong exact rank ledger declaration')
    else:
        need(set(o)=={'id','kind','path','shot','frames','draws'} and o['kind']==D.RASTER and isinstance(o['id'],str) and re.fullmatch(r'depth-rank-[a-f0-9]{64}',o['id']) is not None and o['path']=='rank-rasters/'+o['id']+'.png','wrong exact rank raster declaration')
        d=o['draws'];need(isinstance(d,dict) and set(d)=={'rate','n','i','rank'} and d['rate'] in ('24','48','60') and all(type(d[k]) is int and d[k]>=0 for k in ('n','i','rank')) and isinstance(o['shot'],str) and o['shot'] and o['frames']==[d['i'],d['i']],'wrong exact native rank output scope')
    return o

def select(m,root,project,selected,guards,mode):
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards),'rank coordinator guards must be exact declared implementation code; source roles selected')
    kinds={k:[i for i in selected if rec[i][1]['kind']==k] for k in ('renderrequest',N.KIND,D.RASTER)}
    need(len(kinds['renderrequest'])==1 and len(selected)==sum(map(len,kinds.values())),'exact selected native request/occlusion/rank roles required')
    qid=kinds['renderrequest'][0]
    if mode==RASTER_MODE:need(len(kinds[N.KIND])==1 and not kinds[D.RASTER] and list(selected)==[qid,kinds[N.KIND][0]],'rank raster requires exact request then one occlusion observation')
    else:need(kinds[N.KIND] and kinds[D.RASTER] and list(selected)[0]==qid,'rank ledger requires exact request then all observations and individual ranks')
    q,F=D.verified_request(live,c,rec,qid)
    return live,c,rec,q,F,kinds

def current(m,c,rec,selected,guards,qid):
    """Exact snapshot recheck, not CW.snapshot_same release guard: rank
    observation is explicitly held and draft source is never production."""
    live,ctx,again=CW.selected_tree(m,c.root,c.project,selected,guards)
    need(again==rec,'rank selected/guard ancestry changed')
    D.verified_request(live,ctx,again,qid)
    return live

def source(m,c,rec,qid,oid):
    from gateset import Ctx
    qref,oref=pin(rec[qid][1]),pin(rec[oid][1]);child=Ctx(c.root,c.project,rec[oid][0],m=m,id=oid)
    v=m.verdict(oid,'native-occlusion',N.RULES)
    need(v is None or v['verdict']!='FAIL','current independent occlusion FAIL cannot materialize even diagnostic rank')
    obs=RPV.jd(rec,oid);expected,pixels,owners=N.recipe(child)
    lineage=D.rank_source_lineage(m,rec,qref,oref,expected)
    scope=expected['lineage']['scope']
    need((obs['shot'],obs['i'])==(scope['shot'],scope['i']) and obs['rate'] in ('24','48','60'),'occlusion native scope differs')
    need(len(pixels)==len(owners)==len(expected['passes']) and pixels,'no independently replayed numeric rank pass')
    return qref,oref,obs,scope,expected,pixels,owners,lineage

def raster_recipe(qref,oref,obs,scope,expected,pixels,owners,declared):
    declaration(RASTER_MODE,declared);d=declared['draws'];rank=d['rank']
    need((d['rate'],d['n'],d['i'],declared['shot'])==(obs['rate'],scope['frame'],scope['i'],scope['shot']) and rank<len(pixels),'rank output from different native frame')
    spec=D.rank_spec(qref,oref,d['rate'],d['n'],d['i'],declared['shot'],expected['passes'][rank])
    need(declared['id']==spec['id'],'rank output identity differs from independently replayed numeric recipe')
    a,o=pixels[rank],owners[rank]
    need(V.digest(a)==spec['rgba_sha256'] and V.digest(o.astype('<i4'))==spec['ownership_sha256'] and np.array_equal(a[:,:,3]>0,o>=0),'rank pixel or ownership digest changed')
    return spec,a

def encode_rank(q,spec,rgba):
    """Actual future bounded lossless encoding; cannot be called without
    live narrow MA stage. No arbitrary codec or media process."""
    MA.active(RASTER_MODE)
    Wd,H=q['size'];need(rgba.shape==(H,Wd,4) and rgba.dtype==np.uint8 and V.digest(rgba)==spec['rgba_sha256'],'rank source RGBA shape/hash changed')
    a=rgba[:,:,[2,1,0,3]].copy();ok,enc=cv2.imencode('.png',a,[cv2.IMWRITE_PNG_COMPRESSION,3]);need(ok,'rank PNG encode refused')
    raw=enc.tobytes();need(len(raw)<=P.MAX_PNG,'rank PNG resource cap')
    decoded=RPV.decode_image(raw,q['size'],'raster');measure=BL.raster_pixels(raw,q)
    need(np.array_equal(decoded,a) and measure['decoded_bgra_sha256']==P.sha(a.tobytes()),'rank lossless pixel/BSR readback differs')
    return raw,measure

def stage_raster(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'code-only: rank raster not authorized')
    MA.active(RASTER_MODE);MA.require(m,project,RASTER_MODE,declared)
    declaration(RASTER_MODE,declared);p=CW.attempt_folder(m,output)
    live,c,rec,q,F,k=select(m,root,project,selected,guards,RASTER_MODE);qid,oid=k['renderrequest'][0],k[N.KIND][0]
    sr=source(live,c,rec,qid,oid);qref,oref,obs,scope,expected,pixels,owners,lineage=sr
    spec,rgba=raster_recipe(qref,oref,obs,scope,expected,pixels,owners,declared)
    # Only numeric draft materialization. No view can become an approved
    # source while independent metric/visual evidence is missing.
    before=B.digest(expected)
    live=current(live,c,rec,selected,guards,qid);MA.active(RASTER_MODE);MA.require(live,project,RASTER_MODE,declared)
    raw,measure=encode_rank(q,spec,rgba)
    live=current(live,c,rec,selected,guards,qid);MA.active(RASTER_MODE);MA.require(live,project,RASTER_MODE,declared)
    # Recompute source and exact expected recipe immediately before bytes are
    # placed in staging. No caller-owned or stale cached rank buffer.
    sr2=source(live,c,rec,qid,oid);need(B.digest(sr2[4])==before and sr2[7]==lineage,'rank source proof changed before write')
    MA.active(RASTER_MODE);MA.require(live,project,RASTER_MODE,declared);f=W.atomic_stage(live,p,declared['path'],raw)
    try:
        current(live,c,rec,selected,guards,qid);MA.active(RASTER_MODE);MA.require(live,project,RASTER_MODE,declared)
        need(f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'staged rank bytes changed')
    except Exception:
        if f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=RASTER_MODE,output=dict(id=spec['id'],kind=D.RASTER,path=declared['path'],sha256=P.sha(raw)),spec=spec,
        recipe_sha256=before,rank_source_lineage_sha256=lineage,bsr_measurement=measure,
        selected=[pin(rec[i][1]) for i in selected],guards=[pin(rec[i][1]) for i in guards],
        holds=expected['holds'],must_register_draft=True,production_eligible=False,authority='PRIVATE_DIAGNOSTIC_RANK_BYTES_ONLY')

def ledger_document(qref,q,F,rows):
    """Exact canonical all-frame metadata; every rate and native tick needs
    its independently derived observation and all separate registered ranks."""
    want=D.expected_frames(q,F);need(set(rows)==set(want),'rank ledger missing/foreign native rate/frame')
    rates={}
    for rate,Q in sorted(q['rates'].items(),key=lambda t:int(t[0])):
        out=[]
        for k in range(Q['frames_n']):
            r=rows[rate,k]
            need(all(r[x]==v for x,v in want[rate,k].items()) and r['passes'] and [p['rank'] for p in r['passes']]==list(range(len(r['passes']))),'rank ledger frame/coverage/order differs')
            out.append(dict(n=r['n'],i=r['i'],shot=r['shot'],observation=r['observation'],passes=r['passes']))
        rates[rate]=out
    return dict(format=D.FORMAT,request=qref,rates=rates,authority='INDEPENDENT_RANK_COMPARISON_ONLY')

def prepare_ledger(m,root,project,selected,guards):
    live,c,rec,q,F,k=select(m,root,project,selected,guards,LEDGER_MODE);qid=k['renderrequest'][0];qref=pin(rec[qid][1]);want=D.expected_frames(q,F)
    ranks=set(k[D.RASTER]);used=set();rows={};proofs=[]
    # Stream per frame: retain only small source metadata/measurement digests.
    for oid in k[N.KIND]:
        qr,oref,obs,scope,expected,pixels,owners,lineage=source(live,c,rec,qid,oid)
        key=(obs['rate'],scope['frame']);need(key in want and key not in rows and (scope['shot'],scope['i'])==(want[key]['shot'],want[key]['i']),'missing/foreign/repeated native occlusion frame')
        rr=[];records={};actual={};measurements={}
        for rank,z in enumerate(expected['passes']):
            spec=D.rank_spec(qref,oref,key[0],key[1],scope['i'],scope['shot'],z);rid=spec['id']
            need(rid in ranks and rid not in used,'required individual rank source absent or duplicated')
            a=rec[rid][1];D.validate_raster(a,spec);v,measure=D.decoded_rank(rec,rid,q)
            need(np.array_equal(v,pixels[rank]),'registered rank raster differs from independent source replay')
            used.add(rid);records[rid]=a;actual[rid]=v;measurements[rid]=measure
            rr.append(dict(rank=rank,raster=pin(a)))
        row=D.frame_recipe(qref,oref,want[key],expected,rr,records,actual,owners);rows[key]=row
        proofs.append(dict(rate=key[0],n=key[1],i=scope['i'],observation=oref,recipe_sha256=B.digest(expected),rank_source_lineage_sha256=lineage,bsr_measurements_sha256=B.digest(measurements)))
    need(used==ranks,'unused/foreign selected rank source')
    doc=ledger_document(qref,q,F,rows);mapping=D.hybrid2_mapping(q,F,rows)
    current(live,c,rec,selected,guards,qid)
    return live,c,rec,qid,doc,sorted(proofs,key=lambda p:(int(p['rate']),p['n'])),mapping

def stage_ledger(m,root,project,selected,guards,output,declared,*,code_only=True):
    """Diagnostic metadata-only stage; no codec or media token needed.
    The actual runner must run independent DRC.gate after registration."""
    need(code_only is False,'code-only preview cannot write rank ledger metadata')
    declaration(LEDGER_MODE,declared);p=CW.attempt_folder(m,output)
    live,c,rec,qid,doc,proofs,mapping=prepare_ledger(m,root,project,selected,guards)
    raw=MW.canon(doc)+b'\n';current(live,c,rec,selected,guards,qid)
    f=W.atomic_stage(live,p,LEDGER_PATH,raw)
    try:
        current(live,c,rec,selected,guards,qid)
        need(f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'staged rank ledger changed')
    except Exception:
        if f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=LEDGER_MODE,output=dict(id=declared['id'],kind=D.KIND,path=LEDGER_PATH,sha256=P.sha(raw)),proofs_sha256=B.digest(proofs),
        mapping_sha256=B.digest(mapping),frames=len(proofs),selected=[pin(rec[i][1]) for i in selected],
        guards=[pin(rec[i][1]) for i in guards],holds=mapping['holds'],must_register_draft=True,production_eligible=False,authority='PRIVATE_DIAGNOSTIC_RANK_LEDGER_METADATA')
