"""Private whole-frame optical successor candidate backend boundary.

No legacy painter stack or draft promotion. Exact hybrid2 input/clock and
future candidate receipt contract are executable metadata. An actual isolated
rank backend must be independently enrolled before any process; the existing
fixed-layer supervisor cannot authenticate this diagnostic provider.
"""
from pathlib import Path
from types import MappingProxyType
from render import optical_successor as O, ranked_candidate as RC, worker as RW
from finish import production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA
from world import background_plan as B
RULES='optical-candidate-1'
MODE='optical-candidate'
KIND='optical-render-candidate'
PATH='optical-candidate/render-candidate.json'
RULE='OCAN-01'
HOLD='OCAN-02'
CAPABILITIES=MappingProxyType({})
need=PC.need

def declaration(o):
    need(isinstance(o,dict) and set(o)=={'id','kind','path'} and isinstance(o['id'],str) and o['id'] and o['kind']==KIND and o['path']==PATH,'exact optical candidate declaration required')

def auth(m,project,o):
    MA.active(MODE);MA.require(m,project,MODE,o);declaration(o)

def commands(plan,exe,job,output):
    """Same sealed hybrid2 CLI flags as RW; every chunk independently starts
    local time zero. No writes/process. Output folders supplied by coordinator."""
    exe,job,output=map(O.IB.safe_path,(exe,job,output))
    common=['--json','--size',f"{plan['size'][0]}x{plan['size'][1]}",'--shutter-samples','1']
    result=[]
    for rate,chunks in sorted(plan['rates'].items(),key=lambda x:int(x[0])):
        for ch in chunks:
            scene=O.scene_bytes(ch,job);frames=ch['frames']
            env={'HYBRID_SCENE':str(job/ch['scene_name'])}
            batches=[]
            for start in range(0,len(frames),RW.MAX_BATCH):
                rows=frames[start:start+RW.MAX_BATCH];folder=output/(rate+'-'+str(ch['chunk'])+'-'+str(start))
                argv=[str(exe),'--stills',str(folder),'--at',','.join('f'+str(x['local_n']) for x in rows),*common,'--shutter-deg','0','--no-dither','--no-audio']
                batches.append(dict(argv=argv,scope=[dict(n=x['n'],i=x['i'],shot=x['shot'],t_ns=x['t_ns'],local_n=x['local_n'],local_t_ns=x['local_t_ns'],source=x['optical_candidate'],expected_rgba_sha256=x['expected_rgba_sha256']) for x in rows]))
            result.append(dict(rate=rate,chunk=ch['chunk'],scene_descriptor_sha256=ch['digest'],scene_sha256=RW.sha(scene),env=env,lint=[str(exe),'--lint',*common],batches=batches))
    return result

def expected(plan,provider,request,base,executable):
    need(plan['request_pin']==request and plan['base_ledger']==base and plan['executable']==executable and provider['kind']==O.KIND,'foreign exact optical provider request/base/executable')
    need(plan['authority']=='OPTICAL_SUCCESSOR_HYBRID2_METADATA_ONLY' and plan['execution_ready'] is False and plan['production_eligible'] is False,'invalid provider authority')
    rows={}
    for rate,chunks in sorted(plan['rates'].items(),key=lambda x:int(x[0])):
        n=0
        for j,ch in enumerate(chunks):
            need(ch['rate']==rate and ch['chunk']==j and ch['first_native_frame']==n,'optical chunk coverage differs')
            O.scene_bytes(ch,Path('/tmp').resolve()/'future-optical-job')
            for local,f in enumerate(ch['frames']):
                need(f['n']==n and f['local_n']==local and f['local_t_ns']==local*1000000000//int(rate) and f['t_ns']==n*1000000000//int(rate),'foreign native optical time')
                need(f['optical_candidate']==ch['slots'][local] and f['pixel_review']['kind']==O.REVIEW and PC.hx(f['expected_rgba_sha256']),'missing independent optical frame witness')
                rows[rate,n]=dict(rate=rate,n=n,i=f['i'],shot=f['shot'],time=f['time'],t_ns=f['t_ns'],chunk=j,local_n=local,source=f['optical_candidate'],review=f['pixel_review'],expected_rgba_sha256=f['expected_rgba_sha256'])
                n+=1
            need(ch['last_native_frame']==n-1,'optical chunk last frame differs')
    need(rows,'empty optical candidate roster')
    return rows

def receipt_scope(doc,plan,provider,request,base,exe):
    """Future candidate receipt: same output clock and exact independently
    decoded RGBA hash as approved optical source; no self-certification."""
    PC.keys(doc,'format provider request base_ledger executable frames authority execution','optical candidate receipt')
    need(doc['format']==RULES and doc['provider']==provider and doc['request']==request and doc['base_ledger']==base and doc['executable']==exe and doc['authority']=='PRIVATE_OPTICAL_CANDIDATE_ONLY','wrong candidate lineage')
    # Receipt structure alone cannot assert runtime. Actual gate below holds.
    need(doc['execution'] is None,'detached execution declaration forbidden')
    wants=expected(plan,provider,request,base,exe);rows=doc['frames']
    need(isinstance(rows,list) and len(rows)==len(wants),'missing optical output frames')
    for key,a in zip(wants,rows):
        w=wants[key];PC.keys(a,' '.join(w)+' path image_sha256 decoded_bgr_sha256 decoded_rgba_sha256 width height bytes','candidate frame')
        need(all(a[k]==v for k,v in w.items()) and a['path']==f'{key[0]}/f{key[1]}.png' and a['decoded_rgba_sha256']==w['expected_rgba_sha256'],'foreign frame or decoded source mismatch')
        need(all(PC.hx(a[k]) for k in ('image_sha256','decoded_bgr_sha256')) and type(a['bytes']) is int and a['bytes']>0 and [a['width'],a['height']]==plan['size'],'invalid actual frame receipt')
    return rows

def prepare(m,root,project,selected,guards,o):
    auth(m,project,o)
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need([rec[i][1]['kind'] for i in selected]==['renderrequest',O.ERC.LEDGER,O.IB.EXE_KIND,O.KIND] and all(rec[i][1]['kind']=='code' for i in guards),'exact optical request/base/executable/provider roles required')
    qi,li,ei,pi=selected
    from render import raster_provenance as RPV
    O.technical_witness(live,rec,pi,O.KIND,O.MODE,O.RULE,O.RULES);O.receipt(live,pi,project)
    plan=RPV.jd(rec,pi);refs=[PC.pin(rec[i][1]) for i in (pi,qi,li,ei)]
    rows=expected(plan,*refs)
    q,F=O.D.verified_request(live,c,rec,qi)
    roster=RW.roster(q,F['movement']);need(set(rows)=={(r,x['n']) for r,rr in roster.items() for x in rr} and all(all(rows[r,x['n']][k]==x[k] for k in ('n','i','shot','time','t_ns')) for r,rr in roster.items() for x in rr),'optical candidate native request clock differs')
    PC.approved(c,live,[ei])
    for x in rows.values():
        for k in ('source','review'):
            p=x[k];need(p['id'] in rec and PC.pin(rec[p['id']][1])==p,'stale optical candidate input source')
        witness=O.technical_witness(live,rec,x['source']['id'],O.C.KIND,'native-optical-raster',O.C.RULE,O.C.RULES)
        need(witness['observed'].endswith('decoded_rgba_sha256='+x['expected_rgba_sha256']),'decoded source witness differs')
        PC.wait(c.found(x['review']['id'],'independent-optical-pixel-review')=='PASS','current independent optical frame review missing')
    auth(live,project,o);CW.snapshot_same(live,c,rec,selected,guards)
    return live,rec,plan,refs,rows

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'no explicit approved optical media invocation')
    auth(m,project,declared)
    prepare(m,root,project,selected,guards,declared)
    raise PC.Hold('actual isolated optical successor backend is not enrolled; legacy fixed-layer supervisor and master cannot consume diagnostic provider')

def gate(c):
    a=c.m.d['artifacts'][c.id]
    try:
        MA.active(MODE)
        raise PC.Hold('actual isolated optical backend/decoded output and final sequence observer not enrolled; no detached receipt accepted')
    except (PC.Hold,MA.Refused) as e:
        return [dict(rule=HOLD,verdict='NEEDS REVIEW',entity=c.id,shot='all',frames=None,unit='candidate-execution',units=[],missing=[c.id],observed=str(e),expected='actual isolated optical renderer and independent per-frame/final sequence proof',evidence=dict(kind='declared',checker='render/optical_candidate.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]

REGISTRY=[dict(id=HOLD,token='HOLD',family='render',department='render',purpose='independent optical candidate runtime, exact output readback and final sequence approval remain held',applies_to=['studio','frame'],checker='render/optical_candidate.py:gate',inputs=[KIND,O.KIND],unit='candidate-execution',tolerance='no detached receipts, no fixed painter replay or production promotion',tolerance_source='current independent optical source, isolated backend and final observer',severity='blocking',controls=['optical_candidate:test_complete_receipt'],faults=['optical_candidate:test_bad_receipt','optical_candidate:test_no_scope'])]
