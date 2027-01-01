"""Future signed native cel return capture and exact materialization.

The common isolated provider transport must already have a durable completed
terminal/charge witness and independently enrolled read-only return capability.
No provider generation request is performed here. A missing worker, proof or
scope holds execution; raw bytes are not given source inputs or art approval.
"""
from pathlib import Path
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL,cel_visual_review as CVR
from motion import worker as W
from studio import media_authority as MA,role_output as RO
from manifest import Manifest
WORKER='finish/production_cel_delivery.py';RAW='production-cel-raw';DELIVERY='production-cel-delivery';PAINT='production-cel-painted';TRANSPARENT='production-cel-transparent';MODES=(RAW,DELIVERY,PAINT,TRANSPARENT)
RULES='production-cel-delivery-worker-1'
EVIDENCE=dict(job_set=PC.JOB_KIND,authorization='art-execution-authorization',terminal_evidence='provider-terminal-delivery-evidence',terminal_attestation='provider-terminal-attestation',charge_evidence='provider-charge-attestation',settlement_attestation='provider-settlement-attestation')
def need(v,msg):
    if not v:raise ValueError(msg)
def declaration(mode,id,job=None):
    need(mode in MODES and PC.AD.ident(id),'exact current cel output declaration')
    if mode==DELIVERY:return dict(id=id,kind=PC.DELIVERY_KIND,path=RO.scoped(id,'production-cel-delivery.json'))
    need(type(job) is dict and W.ishex(job.get('id')) and all(type(job.get(k)) is str and job[k] for k in ('actor','side','part','shot')) and type(job.get('i')) is int and job['i']>=0,'exact native job declaration')
    kind=PC.RAW_KIND if mode==RAW else PC.CEL_KIND
    return dict(id=id,kind=kind,path=('raw-' if mode==RAW else 'cel-')+job['id']+'.png',draws={**{k:job[k] for k in ('actor','side','part')},'item':job['id']},shot=job['shot'],frames=[job['i'],job['i']+1])
def declared_job(o):
    d=o.get('draws') or {};f=o.get('frames')
    need(set(d)=={'actor','side','part','item'} and type(f) is list and len(f)==2 and type(f[0]) is int and f[1]==f[0]+1,'exact native job role required')
    return dict(id=d['item'],actor=d['actor'],side=d['side'],part=d['part'],shot=o['shot'],i=f[0])
def scope(m,rec,selected,*,raws=False):
    s=[i for i in selected if rec[i][1]['kind']!='code'];ids={}
    for name,kind in EVIDENCE.items():
        h=[i for i in s if rec[i][1]['kind']==kind];need(len(h)==1,'exact one selected '+kind);ids[name]=h[0]
    remaining=set(s)-set(ids.values())
    need(len(s)==len(set(s)) and (bool(remaining) and all(rec[i][1]['kind']==PC.RAW_KIND for i in remaining) if raws else not remaining),'extra, missing or guard-only return evidence')
    return ids,sorted(remaining)
def load(rec,i):return W.exact_json(rec[i][0].read_bytes(),'current production art return')
def exact_job(d,jobset):
    j=CVR.job_for(d,PC.numeric_view(jobset));need(d['draws']['item']==j['id'],'wrong independently derived cel job')
    return j
def context(m,c,rec,selected,guards,declared=None,*,raws=False):
    ids,raw_ids=scope(m,rec,selected,raws=raws)
    PC.approved(c,m,[*selected,*guards])
    x,t,h,jset,sw=(load(rec,ids[k]) for k in ('authorization','terminal_evidence','charge_evidence','job_set','settlement_attestation'))
    PC.auth_shape(x);need(x['project']==m.project and x['job_set']==PC.pin(rec[ids['job_set']][1]) and x['closure_sha256']==PC.closure_digest(m,ids['job_set']) and h['terminal_evidence_sha256']==rec[ids['terminal_attestation']][1]['sha256'],'foreign exact job/owner/terminal scope')
    PC.settlement_shape(sw,dict(attempt_id=x['reservation']['attempt_id'],reservation_event_sha256=sw['reservation_event_sha256'],terminal_event_sha256=sw['terminal_event_sha256'],terminal_attestation=PC.pin(rec[ids['terminal_attestation']][1]),charge_evidence=PC.pin(rec[ids['charge_evidence']][1]),terminal_evidence=PC.pin(rec[ids['terminal_evidence']][1])),x)
    reasons,F=PC.standing(m,ids['job_set'],c.root,c.project,x['jobs']);PC.wait(not reasons,'current production art scope blocked')
    need(x['owner_art_event']==F['auth']['event'] and x['source_event']==F['source']['event'] and PC.same(x['inputs'],F['inputs']),'changed exact owner/source work order')
    return ids,raw_ids,x,t,h,jset,sw
def raw_want(declared,jset,x,t,h):
    j=exact_job(declared,jset);need(j['disposition']=='PAINT_CANDIDATE','no provider raw for blank sentinel')
    rows=[r for r in t['files'] if r['job']==j['id']];need(len(rows)==1,'actual terminal role omitted/duplicate');want=rows[0]
    a={**declared,'kind':PC.RAW_KIND,'draft':False,'sha256':want['sha256']}
    need(PC.raw_binding(a,jset,x,t,h,want['bytes'])==j,'actual raw binding mismatch')
    return j,want
def delivery_document(rec,ids,x,t,h,jset,sw,raw_ids):
    by={r['job']:r for r in t['files']};need(len(by)==len(t['files'])==len(raw_ids),'missing/extra raw roster')
    rows=[]
    for i in raw_ids:
        p,a=rec[i];job=(a.get('draws') or {}).get('item');need(job in by and a['sha256']==by[job]['sha256'] and p.stat().st_size==by[job]['bytes'],'raw file identity/terminal job differs')
        need({v['id'] for v in a['parents'] if rec[v['id']][1]['kind']!='code'}==set(ids.values()),'raw exact six selected parent scope differs')
        rows.append(dict(**by[job],raw=PC.pin(a)))
    d=dict(format=PC.DELIVERY_FORMAT,version=PC.RULES,job_set=x['job_set'],authorization=PC.pin(rec[ids['authorization']][1]),authorization_sha256=x['authorization_sha256'],attempt_id=x['reservation']['attempt_id'],scope_sha256=x['scope_sha256'],reservation_event_sha256=sw['reservation_event_sha256'],terminal_event_sha256=sw['terminal_event_sha256'],store_head_sha256=sw['terminal_event_sha256'],terminal_evidence=PC.pin(rec[ids['terminal_evidence']][1]),terminal_attestation=PC.pin(rec[ids['terminal_attestation']][1]),settlement_attestation=PC.pin(rec[ids['settlement_attestation']][1]),charge_evidence=PC.pin(rec[ids['charge_evidence']][1]),charged_micro=h['charged_micro'],files=sorted(rows,key=lambda r:r['job']),fixture=False,art_approved=False)
    PC.delivery_shape(d,x,jset);PC.terminal_claim(d,x,t,h);PC.settlement_shape(sw,d,x)
    return d
def transparent_identity(j):
    need(j['disposition']=='TRANSPARENT_ONLY' and j['state'] in ('absent','out'),'explicit independently planned absent/out blank only')
    size=j['canvas'];need(type(size) is list and len(size)==2 and all(type(n) is int and 1<=n<=4096 for n in size),'exact bounded transparent PNG canvas')
    return size
def blank(j):
    # Only called under signed TRANSPARENT scope; no provider or implied art.
    MA.active(TRANSPARENT)
    import cv2,numpy as np
    w,h=transparent_identity(j);ok,b=cv2.imencode('.png',np.zeros((h,w,4),dtype=np.uint8),[cv2.IMWRITE_PNG_COMPRESSION,9]);need(ok,'transparent encoding refused');return b.tobytes()
def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True and mode in MODES,'explicit signed cel materialization required')
    MA.active(mode)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    from studio.art_terminal_verifier import read_cel_return_source,cel_delivery_context
    from gateset import Ctx
    if mode in (RAW,DELIVERY):
        ids,raw_ids,x,t,h,jset,sw=context(live,c,rec,selected,guards,declared,raws=mode==DELIVERY)
        if mode==RAW:
            j,want=raw_want(declared,jset,x,t,h);need(declared==declaration(mode,declared['id'],j),'wrong exact raw declaration')
            raw=read_cel_return_source(live,x,ids,want)
        else:
            need(RO.matches(declared,declaration(mode,declared['id'])),'wrong delivery declaration')
            for i in raw_ids:PC.inspect_raw(Ctx(root,project,rec[i][0],m=live,id=i))
            d=delivery_document(rec,ids,x,t,h,jset,sw,raw_ids)
            _,_,_,settled=cel_delivery_context(live,x,ids)
            PC.settlement_binding(d,x,settled);need(PC.verify_live_receipt(c,live,d,x,rec),'actual complete terminal receipt unavailable')
            raw=W.canon(d)+b'\n';j=None
    else:
        s=[i for i in selected if rec[i][1]['kind']!='code'];js=[i for i in s if rec[i][1]['kind']==PC.JOB_KIND];need(len(js)==1,'exact selected production jobs')
        jid=js[0];jset=load(rec,jid);j=exact_job(declared,jset);need(declared==declaration(mode,declared['id'],j),'wrong exact native cel declaration')
        PC.approved(c,live,[*selected,*guards]);need(PC.same(jset,PC.make_jobs(Ctx(root,project,rec[jid][0],m=live,id=jid))),'stale native job data')
        if mode==PAINT:
            from finish import cel_independent_observer as IO
            di=[i for i in s if rec[i][1]['kind']==PC.DELIVERY_KIND];oi=[i for i in s if rec[i][1]['kind']==IO.OBS];need(len(di)==len(oi)==1 and set(s)=={jid,di[0],oi[0]} and j['disposition']=='PAINT_CANDIDATE','exact delivery and independent actual colored observation required')
            receipt=PC.inspect_delivery(Ctx(root,project,rec[di[0]][0],m=live,id=di[0]));need(receipt['job_set']==PC.pin(rec[jid][1]),'foreign delivery')
            rows=[r for r in receipt['files'] if r['job']==j['id']];need(len(rows)==1,'exact returned paint role absent')
            r=rows[0];i=r['raw']['id'];need(i in rec and PC.pin(rec[i][1])==r['raw'] and i in live._upstream(di[0]),'foreign selected raw receipt')
            observed=CEL.read(rec[oi[0]][0]);need(observed['bound']['job']==j['id'] and observed['bound']['inputs'][PC.RAW_KIND]==r['raw'] and observed['bound']['inputs'][PC.DELIVERY_KIND]==PC.pin(rec[di[0]][1]) and observed['bound']['inputs'][PC.JOB_KIND]==PC.pin(rec[jid][1]),'wrong observed exact colored returned bytes')
            raw=CEL.RD.steady(rec[i][0]);need(W.sha(raw)==r['sha256'] and len(raw)==r['bytes'],'actual raw bytes changed')
        else:need(s==[jid],'transparent cannot consume a provider receipt');raw=blank(j)
    CW.snapshot_same(live,c,rec,selected,guards);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'staged cel bytes changed')
        if j is not None:CEL.measure_cel(f,j)
        if mode==TRANSPARENT:need(transparent_identity(j),'intentional absent/out only')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},provider_invoked=False,art_approved=False,production_release=False)

def read_scope(c,mode):
    """Exact registered producer, current signed private stage before any
    artifact pathname resolution/hash/decode. No generic given media lane."""
    from assets import historical_character_archive as HA
    worker='finish/production_cel_worker.py' if mode=='returns' else WORKER
    try:
        need(not c.id.startswith('src:'),'production media cannot be a source root')
        return HA.require_read_scope(c.m,c.project,c.id,worker,mode)
    except (HA.Hold,ValueError) as e:raise PC.Hold('current exact signed private cel evidence scope unavailable') from e
def cel_mode(c):
    a=c.m.d['artifacts'].get(c.id);need(a and a.get('kind')==PC.CEL_KIND,'current typed cel required')
    return PAINT if any(c.m.d['artifacts'][p['id']]['kind']==PC.DELIVERY_KIND for p in a['parents']) else TRANSPARENT
