"""Typed ranked candidate provider and independent actual-frame proof.

Current Bloodshot Supervisor authorizes only approved fixed-role
bloodshotlayers. A depth-ranked diagnostic ledger cannot substitute for it.
This adapter compiles exact chunk-local hybrid2 commands and maps each local
CLI frame/time to the independent global native frame. Actual invocation is
held until a separately scoped ranked isolation/blend/observer capability
exists. No renderer, codec, media writer, provider or arbitrary callback.
"""
import sys
from pathlib import Path
from fractions import Fraction
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'render')]
from finish import production_cels as PC,background_observation as V,production_cel_worker as CW
from world import background_plan as B,background_gate as G
from render import depth_rank_consumer as D,isolated_backend as IB,worker as RW,proof_on_record as P,raster_provenance as RPV,bloodshot_scene as BS,request as RQ
RULES='ranked-candidate-provider-1'
PROVIDER='depth-ranked-candidate-provider'
CANDIDATE='depth-ranked-render-candidate'
PROVIDER_FORMAT='depth-ranked-candidate-provider-1'
CANDIDATE_FORMAT='depth-ranked-render-candidate-1'
PROVIDER_PATH='ranked-provider.json'
CANDIDATE_PATH='ranked-candidate/render-candidate.json'
MODE='rank-candidate'
PLAN_RULE='RCP-01';PLAN_HOLD='RCP-02';PIXEL_RULE='RCC-01';PIXEL_HOLD='RCC-02'
need=PC.need
keys=PC.keys
pin=PC.pin

def chunks(q,F,mapping,rows):
    """Exact scene draw rows with chunk-local and global clock. Chunk local
    t_ns is what hybrid2 emits, NOT a global timestamp after a split."""
    need(mapping['request']==q['id'] and mapping['inputs']==q['inputs'] and mapping['size']==q['size'],'rank mapping from foreign native request')
    roster=RW.roster(q,F['movement']);need(set(mapping['rates'])==set(roster),'rank provider rate coverage differs')
    output={}
    for rate,rr in sorted(mapping['rates'].items(),key=lambda x:int(x[0])):
        fps=int(rate);global_rows=roster[rate];frames=[];out=[]
        for ci,ch in enumerate(rr['chunks']):
            keys(ch,'first_native_frame last_native_frame slots commands logical_canvas','rank scene chunk')
            slots=ch['slots'];cmd=ch['commands'];need(cmd and len(cmd)<=BS.MAX_FRAMES and len(slots)<=BS.MAX_IMAGES and ch['logical_canvas']==[960,540],'invalid rank hybrid2 limits')
            need(ch['first_native_frame']==len(frames) and ch['last_native_frame']==len(frames)+len(cmd)-1,'rank chunk gap/overlap')
            need(len({p['id'] for p in slots})==len(slots) and all(p['kind']==D.RASTER for p in slots),'wrong ranked scene slot roster')
            local=[];used=set();cmd_rows=[]
            for n,raw in enumerate(cmd):
                k=len(frames);r=global_rows[k];proof=rows[rate,k]
                keys(raw,'n i shot draw expected_rgba_sha256','rank draw row')
                need((raw['n'],raw['i'],raw['shot'])==(r['n'],r['i'],r['shot']) and raw['expected_rgba_sha256']==proof['rgba_sha256'],'rank draw wrong global frame or expected pixels')
                draw=raw['draw'];need(isinstance(draw,list) and len(draw)%10==0,'invalid hybrid2 draw command width')
                ids=[]
                for j in range(0,len(draw),10):
                    d=draw[j:j+10];slot=d[1]
                    need(type(slot) is int and 1<=slot<=len(slots) and d==[1,slot,960,540,0,0,1,0,1,0],'foreign rank transform, shader, or slot')
                    ids.append(slots[slot-1]);used.add(slot)
                need(ids==[x['raster'] for x in proof['passes']],'rank draw sequence differs from independently verified order')
                t=Fraction(n,fps);a=dict(**r,local_n=n,local_time=[t.numerator,t.denominator],local_t_ns=n*1_000_000_000//fps,expected_rgba_sha256=proof['rgba_sha256'],
                    expected_known_sha256=proof['known_sha256'],unresolved_pixels=proof['unresolved_pixels'],source_observation=proof['observation'],recipe_sha256=proof['expected_recipe_sha256'])
                frames.append(a);local.append(a);cmd_rows.append(' '.join(map(str,draw)))
            need(used==set(range(1,len(slots)+1)),'unused rank scene slot')
            descriptor=dict(rate=rate,chunk=ci,first_native_frame=ch['first_native_frame'],last_native_frame=ch['last_native_frame'],
                slots=slots,draw_rows=cmd_rows,frames=local,logical_canvas=[960,540],scene_name='scene-'+rate+'.txt',
                lint_flags=['--lint','--json','--size',f"{q['size'][0]}x{q['size'][1]}",'--shutter-samples','1'],
                still_flags=['--json','--size',f"{q['size'][0]}x{q['size'][1]}",'--shutter-samples','1','--shutter-deg','0','--no-dither','--no-audio'])
            out.append(dict(descriptor,digest=B.digest(descriptor)))
        need(len(frames)==len(global_rows) and rr['frames_n']==len(global_rows),'rank chunks missing native frames')
        output[rate]=out
    return output

def provider(qref,lref,exe,q,F,mapping,rows):
    need(qref['kind']=='renderrequest' and lref['kind']==D.KIND and exe['kind']==IB.EXE_KIND,'foreign ranked provider source types')
    need(mapping.get('verified_request')==qref and PC.hx(mapping.get('rank_provenance_sha256')),'rank backend request/provenance pin changed')
    data=chunks(q,F,mapping,rows)
    return dict(format=PROVIDER_FORMAT,version=RULES,request=qref,ledger=lref,executable=exe,size=q['size'],
        rank_mapping_sha256=B.digest(mapping),rates=data,holds=list(mapping['holds'])+[
            'ranked isolation supervisor is not enrolled or supported by legacy IB backend',
            'actual hybrid2 color/straight-alpha equivalence for depth-rank passes not verified',
            'independent metric-depth/visual proof and production consumer absent'],
        execution_ready=False,production_eligible=False,authority='RANKED_PROVIDER_PLAN_ONLY_NO_EXECUTION')

def scene_bytes(chunk,job):
    """Build actual hybrid2 ASCII bytes for a future sealed isolated job with
    fixed copied content-addressed PNG paths. No path supplied by ledger,
    no file writes, no invocation. Runtime isolation remains unproven."""
    need(chunk['digest']==B.digest({k:v for k,v in chunk.items() if k!='digest'}),'rank scene descriptor digest differs')
    job=IB.safe_path(job);slots=chunk['slots'];by={p['id']:p for p in slots}
    need(len(by)==len(slots) and all(PC.hx(p['sha256']) for p in slots),'rank copied source identities invalid')
    return BS.scene_text(chunk['rate'],[p['id'] for p in slots],chunk['draw_rows'],lambda rid:job/(by[rid]['sha256']+'.png'))

def planned(m,root,project,selected,guards):
    """Trusted current provider metadata plan, exact selected request,
    ranked draft ledger, actual executable. Only metadata verification."""
    from gateset import Ctx
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards),'provider guards must be implementation code only')
    by={rec[i][1]['kind']:i for i in selected}
    need(len(by)==len(selected) and set(by)=={'renderrequest',D.KIND,IB.EXE_KIND},'exact ranked provider request/ledger/executable roles required')
    qid,lid,eid=by['renderrequest'],by[D.KIND],by[IB.EXE_KIND]
    need(list(selected)==[qid,lid,eid],'ranked provider selected role order differs')
    need(rec[lid][1].get('draft') is True and qid in PC.selected(rec[lid][1]),'rank ledger must be diagnostic and exact request')
    q,F=D.verified_request(live,c,rec,qid);PC.approved(c,live,[eid])
    ec=Ctx(root,project,rec[eid][0],m=live,id=eid)
    ev=IB.executable_gate(ec);need(ev and all(x['verdict']=='PASS' for x in ev),'actual executable byte gate failed')
    lc=Ctx(root,project,rec[lid][0],m=live,id=lid);mapping,rows=D.inspect(lc)
    result=provider(pin(rec[qid][1]),pin(rec[lid][1]),pin(rec[eid][1]),q,F,mapping,rows)
    again,_,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec,'rank provider source changed')
    D.verified_request(again,c,rec,qid);PC.approved(c,again,[eid])
    return live,c,rec,qid,lid,eid,result

def provider_inspect(c):
    m0=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
    lineage=G.closure(m0,c.id,G.declared_paths(c));p0,a=lineage[c.id]
    need(a['kind']==PROVIDER and a.get('draft') is True and p0==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==b for i,(_,b) in lineage.items()),'ranked provider must be current typed draft')
    result=planned(c.m,c.root,c.project,PC.selected(a),PC.guarded(a));m,_,_,_,_,_,expected=result
    p=Path(c.file).resolve();need(m.d['artifacts'].get(c.id)==a and p==m.file(c.id).resolve() and P.sha(P.safe_bytes(p,P.MAX_JSON))==a['sha256'] and PC.same(P.json_bytes(P.safe_bytes(p,P.MAX_JSON)),expected),'rank provider record differs from current deterministic plan')
    return result

def candidate_scope(doc,plan,pin_provider):
    """Independent exact CLI batch/local/global mapping, no detached runtime
    receipt earns execution witness. Every full-frame expected hash retained."""
    keys(doc,'format provider request ledger executable rates chunks execution authority','rank candidate')
    need(doc['format']==CANDIDATE_FORMAT and doc['provider']==pin_provider and doc['request']==plan['request'] and doc['ledger']==plan['ledger'] and doc['executable']==plan['executable'] and doc['authority']=='RANKED_DIAGNOSTIC_CANDIDATE_ONLY','rank candidate source or authority differs')
    need(doc['execution'] is None,'ranked supervisor execution witness not enrolled; detached declaration refused')
    need(set(doc['rates'])==set(plan['rates']) and set(doc['chunks'])==set(plan['rates']),'rank candidate rate roster differs')
    result=[]
    for rate,cs in sorted(plan['rates'].items(),key=lambda x:int(x[0])):
        receipts=doc['chunks'][rate];actual=doc['rates'][rate]
        need(len(receipts)==len(cs) and len(actual)==sum(len(ch['frames']) for ch in cs),'rank candidate chunk/frame coverage differs')
        at=0
        for ch,rec in zip(cs,receipts):
            keys(rec,'chunk scene_descriptor_sha256 lint batches','rank chunk receipt')
            need(rec['chunk']==ch['chunk'] and rec['scene_descriptor_sha256']==ch['digest'] and rec['lint'].get('clean') is True and rec['lint'].get('frames')==len(ch['frames']),'rank candidate lint/chunk scope differs')
            local=[]
            for b in rec['batches']:
                keys(b,'cli_receipt cli_sha256','rank candidate batch')
                cli=b['cli_receipt'];need(b['cli_sha256']==RW.sha(RW.enc(cli)) and isinstance(cli.get('pictures'),list),'rank CLI receipt hash mismatch')
                need(0<len(cli['pictures'])<=RW.MAX_BATCH,'rank CLI batch bound')
                for pic in cli['pictures']:
                    need(type(pic.get('frame')) is int and type(pic.get('t_ns')) is int,'invalid CLI timestamp')
                    local.append((pic['frame'],pic['t_ns']))
            need(local==[(x['local_n'],x['local_t_ns']) for x in ch['frames']],'rank CLI local frame/time shifted')
            for e,a in zip(ch['frames'],actual[at:at+len(ch['frames'])]):
                keys(a,'n i shot time t_ns chunk local_n path image_sha256 decoded_bgr_sha256 bytes width height','rank candidate actual frame')
                need(all(a[k]==e[k] for k in ('n','i','shot','time','t_ns','local_n')) and a['chunk']==ch['chunk'] and a['path']==f"{rate}/f{e['n']}.png",'rank global frame/time/path mismatch')
                need(PC.hx(a['image_sha256']) and PC.hx(a['decoded_bgr_sha256']) and type(a['bytes']) is int and a['bytes']>0 and [a['width'],a['height']]==plan['size'],'missing actual decoded frame evidence')
                result.append((rate,e,a));at+=1
    return result

def compare_frame(expected,actual_bgr):
    """Actual candidate RGB may not conceal unresolved alpha/source holes.
    Independently expected rank pixels are exact integer composite."""
    PC.wait(expected['unresolved_pixels']==0,'rank source display contains unresolved pixels; no opaque candidate comparison')
    need(isinstance(actual_bgr,np.ndarray) and actual_bgr.ndim==3 and actual_bgr.dtype==np.uint8 and actual_bgr.shape[2]==3,'wrong actual candidate BGR')
    rgba=np.dstack((actual_bgr[:,:,::-1],np.full(actual_bgr.shape[:2],255,np.uint8)))
    need(V.digest(rgba)==expected['expected_rgba_sha256'],'candidate output differs from independent rank integer composite')
    return V.digest(actual_bgr)

def candidate_inspect(c):
    from gateset import Ctx
    m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
    need(a['kind']==CANDIDATE and a.get('draft') is True and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()),'wrong/stale diagnostic ranked candidate')
    selected=PC.noncode(a,rec);by={rec[i][1]['kind']:i for i in selected}
    need(len(by)==len(selected)==3 and set(by)=={'renderrequest',D.KIND,PROVIDER},'exact ranked candidate request/ledger/provider selected sources required')
    qid,lid,pid=(by[k] for k in ('renderrequest',D.KIND,PROVIDER))
    pc=Ctx(c.root,c.project,rec[pid][0],m=m,id=pid);_,_,_,pq,pl,_,plan=provider_inspect(pc)
    need((qid,lid)==(pq,pl),'rank candidate provider from another request/ledger')
    doc=RPV.jd(rec,c.id);roster=candidate_scope(doc,plan,pin(rec[pid][1]));base=p.parent
    need({x.name for x in base.iterdir()}=={p.name,*plan['rates']},'extra/missing ranked candidate output files')
    total=0
    for rate in plan['rates']:
        folder=base/rate;want={f'f{a["n"]}.png' for r,_,a in roster if r==rate}
        need(folder.resolve()==folder and folder.is_dir() and not folder.is_symlink() and {f.name for f in folder.iterdir()}==want,'extra/missing ranked candidate frames')
    for rate,e,a in roster:
        path=base/a['path'];need(path.resolve()==path and path.is_file() and not path.is_symlink() and path.stat().st_nlink==1,'rank candidate frame unsafe or aliased')
        b,pic=RW.read_png(path,*plan['size']);total+=len(b);need(total<=RW.MAX_OUTPUT,'rank candidate output cap')
        need(P.sha(b)==a['image_sha256'] and len(b)==a['bytes'] and compare_frame(e,pic)==a['decoded_bgr_sha256'],'rank candidate actual bytes/decoded digest differs')
    now=G.Manifest(m.path,project=m.project,trust=m.trust);need(G.closure(now,c.id,G.declared_paths(c))==rec,'rank candidate source changed')
    provider_inspect(Ctx(c.root,c.project,rec[pid][0],m=now,id=pid))
    return len(roster),plan['holds']

def result(c,mode,rule,hold):
    def f(rule,v,msg):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,unit='rank-candidate',shot=a.get('shot') or 'all',frames=a.get('frames'),
            units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,
            expected='exact rank provider/scene clock and actual independent candidate pixel comparison; execution and approval held',
            evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='current native rank source/independent composition',
                artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/ranked_candidate.py',checker_version=RULES))
    try:
        if mode=='provider':
            *_,plan=provider_inspect(c);msg='exact ranked hybrid2 provider scene and chunk-local/global clock compiled';holds=plan['holds']
        else:
            n,holds=candidate_inspect(c);msg=f'{n} actual frame pixels independently match rank composite and exact native clock'
        return [f(rule,'PASS',msg),f(hold,'NEEDS REVIEW','; '.join(holds)[:500])]
    except PC.Hold as e:return [f(hold,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [f(rule,'FAIL',str(e)[:300])]

def provider_gate(c):
    return result(c,'provider',PLAN_RULE,PLAN_HOLD)
def candidate_gate(c):
    return result(c,'candidate',PIXEL_RULE,PIXEL_HOLD)


REGISTRY=[
 dict(id=PLAN_RULE,token='PLAN_RULE',family='render',department='render',purpose='exact ranked provider and chunk-local/global native scene clock',
      applies_to=['studio','frame'],checker='render/ranked_candidate.py:provider_gate',inputs=[PROVIDER,D.KIND,'renderrequest',IB.EXE_KIND],
      unit='rank-candidate',tolerance='exact current input/scene/clock',tolerance_source='independent ranked ledger and native motion clock',severity='blocking',
      controls=['ranked_candidate:test_multichunk_scene'],faults=['ranked_candidate:test_wrong_rank_draw','ranked_candidate:test_foreign_mapping','ranked_candidate:test_registered_provider_missing']),
 dict(id=PLAN_HOLD,token='PLAN_HOLD',family='render',department='render',purpose='ranked backend isolation and blend equivalence not enrolled',
      applies_to=['studio'],checker='render/ranked_candidate.py:provider_gate',inputs=[PROVIDER],unit='rank-candidate',
      tolerance='actual independent capability and source/owner review required',tolerance_source='current typed backend scope',severity='blocking',
      controls=['ranked_candidate:test_multichunk_scene'],faults=['ranked_candidate:test_candidate_no_media']),
 dict(id=PIXEL_RULE,token='PIXEL_RULE',family='render',department='render',purpose='actual ranked candidate pixels, local/global clock and independent expected integer composite',
      applies_to=['frame'],checker='render/ranked_candidate.py:candidate_gate',inputs=[CANDIDATE,PROVIDER,D.KIND],unit='rank-candidate',
      tolerance='exact frame/time/decoded RGB and independent rank output',tolerance_source='native motion clock and independent rank source pixel digest',severity='blocking',
      controls=['ranked_candidate:test_candidate_scope','ranked_candidate:test_pixel_comparison'],faults=['ranked_candidate:test_wrong_chunk_time','ranked_candidate:test_changed_pixels','ranked_candidate:test_registered_candidate_missing']),
 dict(id=PIXEL_HOLD,token='PIXEL_HOLD',family='render',department='render',purpose='unresolved alpha/depth/visual and independent ranked runtime must remain held',
      applies_to=['frame'],checker='render/ranked_candidate.py:candidate_gate',inputs=[CANDIDATE,PROVIDER],unit='rank-candidate',
      tolerance='independent runtime and complete source evidence required',tolerance_source='current observer/isolated provider capability',severity='blocking',
      controls=['ranked_candidate:test_candidate_scope'],faults=['ranked_candidate:test_fake_execution','ranked_candidate:test_unresolved_pixels'])]
