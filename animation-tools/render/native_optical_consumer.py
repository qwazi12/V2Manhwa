"""Future private optical raster consumer. No CLI, no current renderer authority.

Finite author proxy and straight sRGB cel optical color only. Actual independent
source-style and receiver proof roles are NOT yet admitted or enrolled. A draft
style, numeric recipe or owner media permission alone cannot fill their place.
"""
import sys,re,hashlib
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from finish import production_cels as PC,production_cel_worker as CW,background_observation as V,layers as LL
from render import native_optical_recipe as R,native_occlusion_record as N,environment_rank_layers as ERL,depth_rank_consumer as D,raster_provenance as RPV,native_raster_worker as W,proof_on_record as P,bloodshot_layers as BL
from world import background_plan as B
from gates import motion_camera as CAM
from studio import media_authority as MA
RULES='native-optical-consumer-1';MODE='native-optical-raster';KIND=MODE
STYLE_PROOF='native-optical-style-proof';RECEIVER_PROOF='native-optical-receiver-proof'
need=PC.need
MAX_RUNS=1_000_000
MAX_CELLS=2_100_000

def declaration(o):
    need(isinstance(o,dict) and set(o)=={'id','kind','path','shot','frames','fps'} and o['kind']==KIND and isinstance(o['id'],str) and re.fullmatch('[A-Za-z0-9][A-Za-z0-9._-]{0,63}',o['id']) and type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(o['frames'],list) and len(o['frames'])==2 and type(o['frames'][0]) is int and o['frames'][0]>=0 and o['frames'][0]==o['frames'][1] and isinstance(o['shot'],str) and o['shot'] and o['shot']!='all','exact future optical raster native scope required')
    need(o['path']==f"native-optical-rasters/{o['id']}-{o['fps']}-{o['frames'][0]}.png",'wrong optical raster path');return o

def auth(m,project,o):
    MA.active(MODE);MA.require(m,project,MODE,o);declaration(o)

def rgba(v):
    need(isinstance(v,list) and len(v)==4 and all(type(x) is int and 0<=x<=255 for x in v) and v[3]>0,'noncanonical optical color/alpha');return v

def scalar_over(dst,src):
    """Same integer straight-alpha sRGB8 over as DRC. No physical light or
    additive emission is inferred from an author optical style."""
    need(isinstance(dst,(list,tuple)) and len(dst)==3 and all(type(x) is int and 0<=x<=255 for x in dst),'invalid opaque scalar receiver color')
    src=rgba(src);a=src[3]
    return tuple((s*a+d*(255-a)+127)//255 for d,s in zip(dst,src[:3]))

def canon_runs(r,n):
    need(isinstance(r,list) and len(r)<=MAX_RUNS,'invalid/over-budget sparse support')
    end=-1;out=[]
    for x in r:
        need(isinstance(x,list) and len(x)==2 and all(type(v) is int for v in x) and x[0]>=0 and x[1]>0 and x[0]+x[1]<=n and x[0]>end,'invalid, noncanonical or overlapping sparse run')
        a,b=x[0],x[0]+x[1];out.append((a,b));end=b
    return out

def mask_sha(runs,n):
    """Streaming hash of canonical logical booleans; no raster array."""
    h=hashlib.sha256();pos=0;zero=b'\0'*8192;one=b'\1'*8192
    def feed(buf,count):
        while count:
            v=min(count,len(buf));h.update(buf[:v]);count-=v
    for a,b in runs:feed(zero,a-pos);feed(one,b-a);pos=b
    feed(zero,n-pos);return h.hexdigest()

def checked_support(row,n):
    PC.keys(row,'pixels runs mask_sha256','numeric sparse support')
    r=canon_runs(row['runs'],n);need(type(row['pixels']) is int and row['pixels']==sum(b-a for a,b in r) and row['mask_sha256']==mask_sha(r,n),'stale sparse support digest/count')
    return r

def merge(r):
    result=[]
    for a,b in sorted(r):
        if result and a==result[-1][1]:result[-1]=(result[-1][0],b)
        else:
            need(not result or a>result[-1][1],'overlapping support runs');result.append((a,b))
    return result

def schedule(recipe):
    """Exact sparse per-rank support partition. No RGBA arrays, no guesses
    about withheld, hidden or offview optical contributions."""
    need(recipe['format']==R.RULES and recipe['authority']=='FINITE_OPTICAL_RAY_RECIPE_METADATA_ONLY' and recipe['production_eligible'] is False and recipe['raster_authorized'] is False,'wrong optical recipe authority')
    w,h=recipe['size'];need(type(w) is int and type(h) is int and 0<w*h<=MAX_CELLS,'native optical canvas cap');n=w*h
    PC.wait(not recipe['actor_coverage_unknown'],'actor depth/coverage not independently established')
    PC.wait(recipe['hidden_clean_underpaint_unknown_pixels']==0,'clean receiver underpaint unresolved')
    need(recipe['hidden_clean_underpaint_unknown_sha256']==mask_sha([],n),'zero hidden paint digest differs')
    PC.wait(recipe['effect_overlap_unknown_pixels']==0,'inter-effect depth order unresolved')
    need(recipe['effect_overlap_unknown_sha256']==mask_sha([],n),'zero overlap digest differs')
    fronts={};colors={};seen=set();run_n=0
    for row in recipe['rows']:
        id=row['id'];need(isinstance(id,str) and id and id not in seen,'missing or duplicate optical entity');seen.add(id)
        if row['support'] is None:
            PC.wait(row['status'] in ('RIGID_NOT_EFFECT','OUT_BEHIND_COMPLETE_BOUND','OUTSIDE_CONSERVATIVE_BOUND'),'unresolved finite optical shape/style: '+id)
            continue
        need(row['status']=='FINITE_PROXY_RAY_RECIPE_ONLY' and PC.hx(row['style_sha256']) and PC.hx(row['geometry_sha256']) and PC.hx(row['near_sha256']) and PC.hx(row['far_sha256']),'invalid finite optical source receipt')
        support=row['support'];PC.keys(support,'proxy_hit withheld hidden front_candidate','optical support partition')
        s={k:checked_support(v,n) for k,v in support.items()};run_n+=sum(map(len,s.values()))
        need(merge(s['withheld']+s['hidden']+s['front_candidate'])==s['proxy_hit'],'finite support partition incomplete or overlaps')
        PC.wait(not s['withheld'],'receiver/shape optical uncertainty: '+id)
        fronts[id]=s['front_candidate'];colors[id]=rgba(row['optical_rgba_u8'])
    ranks={};used=defaultdict(list);events=defaultdict(list)
    for r in recipe['rank_recipe']:
        PC.keys(r,'id rank_from_far support_runs support_sha256','optical rank row')
        id,j=r['id'],r['rank_from_far'];need(id in fronts and type(j) is int and 0<=j<len(fronts) and (id,j) not in ranks,'foreign, duplicated or invalid optical rank')
        runs=canon_runs(r['support_runs'],n);need(runs and mask_sha(runs,n)==r['support_sha256'],'wrong optical rank support hash')
        ranks[id,j]=runs;used[id]+=runs;run_n+=len(runs)
        for a,b in runs:events[a].append((j,id,1));events[b].append((j,id,-1))
    need(run_n<=MAX_RUNS,'optical run resource cap')
    for id,r in fronts.items():need(merge(used[id])==r,'rank support omitted or added optical entity')
    # Every active coordinate has unique, contiguous far-to-near ranks.
    # Sweep interval boundaries, rather than materializing image-sized masks.
    active={};ordered=[]
    for x in sorted(events):
        if ordered and ordered[-1][0]==x:raise AssertionError('duplicate sweep coordinate')
        for j,id,v in sorted(events[x],key=lambda z:z[2]):
            if v<0:need(active.get(j)==id,'optical rank boundary mismatch');del active[j]
            else:need(j not in active,'same rank overlaps at receiver point');active[j]=id
        need(set(active)==set(range(len(active))),'missing nearer/farther optical rank')
        ordered.append((x,tuple(active[j] for j in sorted(active))))
    need(not active,'optical rank support not terminated')
    return dict(size=[w,h],runs=[dict(id=id,rank=j,rgba_u8=colors[id],runs=[[a,b-a] for a,b in r]) for (id,j),r in sorted(ranks.items(),key=lambda t:(t[0][1],t[0][0]))],boundary_order=[dict(start=x,far_to_near=list(ids)) for x,ids in ordered],authority='STRAIGHT_SRGB8_CEL_OVER_ONLY')

def proof_scope(style_proof,receiver_proof,recipe_ref,recipe,style_ref,base_ref):
    """Exact candidate/source commitment only. Actual machine witness and
    enrolled reviewers are independently checked by approved_input_proofs."""
    PC.keys(style_proof,'format recipe geometry style source_recipe_sha256 blend_mode authority','optical source style proof')
    PC.keys(receiver_proof,'format recipe receiver environment_rank source_sha256 receiver_commitment_sha256 hidden_clean_underpaint_unknown_sha256 actor_coverage_unknown base_rgba_sha256 authority','optical receiver proof')
    need(style_proof==dict(format=STYLE_PROOF+'-1',recipe=recipe_ref,geometry=recipe['geometry'],style=style_ref,source_recipe_sha256=B.digest(recipe),blend_mode='STRAIGHT_SRGB8_CEL_OVER_ONLY',authority='INDEPENDENT_OPTICAL_SOURCE_STYLE_APPROVAL'),'foreign source material/style or recipe proof')
    need(receiver_proof==dict(format=RECEIVER_PROOF+'-1',recipe=recipe_ref,receiver=recipe['receiver'],environment_rank=recipe['environment_rank'],source_sha256=B.digest(recipe['source']),receiver_commitment_sha256=recipe['receiver_commitment_sha256'],hidden_clean_underpaint_unknown_sha256=recipe['hidden_clean_underpaint_unknown_sha256'],actor_coverage_unknown=False,base_rgba_sha256=base_ref,authority='INDEPENDENT_RECEIVER_AND_ACTOR_DEPTH_APPROVAL'),'foreign receiver/actor or base paint proof')

def approved_input_proofs(m,c,rec,style_id,receiver_id):
    """Current independent source-witness only, not production approval.
    Proofs necessarily remain diagnostic because their recipe is draft.
    A recorded/self-supplied PASS, missing witness, stale source or held
    observer evidence cannot authorize actual raster bytes."""
    from studio import policy as POL,gateset as GS
    for i,k,gate in ((style_id,STYLE_PROOF,'independent-optical-style'),(receiver_id,RECEIVER_PROOF,'independent-optical-receiver')):
        a=rec[i][1];need(a['kind']==k and a.get('draft') is True,'proof must be distinct draft independent source evidence')
        PC.wait(POL.POLICY['gates'].get(k,{}).get(gate) not in (None,'not-built') and GS.routed(k,gate) is not None,'independent optical input proof unavailable: '+gate)
        PC.wait(c is not None and c.found(i,gate)=='PASS','current independent optical source observation witness missing or held: '+gate)
        d=RPV.jd(rec,i);need(d['status']=='INDEPENDENT_SOURCE_PROOF_ONLY' and d['claim'] is not None and not d['holds'] and d['production_eligible'] is False,'independent optical proof falsely claims readiness')

def replay(m,root,project,selected,guards,declared):
    """Exact future owner-scoped source replay. No decoder before MA scope.
    Independent proof standing is checked before source decode; current
    unknown source/art policies hold here."""
    auth(m,project,declared)
    hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}','render/native_optical_consumer.py',MODE] and s.get('diagnostic') is True]
    need(len(hits)==1 and hits[0]['inputs']==list(selected),'wrong owner authorized selected roles')
    from gateset import Ctx
    live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    need(all(rec[i][1]['kind']=='code' for i in guards) and [rec[i][1]['kind'] for i in selected]==['renderrequest',R.KIND,STYLE_PROOF,RECEIVER_PROOF],'exact request, recipe and two independent source proof roles required')
    qi,ri,si,vi=selected;approved_input_proofs(live,c,rec,si,vi)
    q,F=D.verified_request(live,c,rec,qi);ra=rec[ri][1];r=RPV.jd(rec,ri);need(ra.get('draft') is True and r['request']==PC.pin(rec[qi][1]),'foreign diagnostic optical recipe')
    gi,ni,ei=(r[x]['id'] for x in ('geometry','receiver','environment_rank'));need(PC.selected(ra)==[qi,gi,ni,ei] and all(r[x]==PC.pin(rec[j][1]) for x,j in [('geometry',gi),('receiver',ni),('environment_rank',ei)]),'stale source geometry/receiver lineage')
    gd=RPV.jd(rec,gi);need((gd['rate'],gd['shot'],gd['i'])==(str(declared['fps']),declared['shot'],declared['frames'][0]) and gd['native_camera']==PC.pin(rec[q['inputs']['camera']['id']][1]),'foreign native camera/scope')
    need(PC.same(gd,R.NEG.derive(live,root,project,PC.selected(rec[gi][1]),PC.guarded(rec[gi][1]))),'geometry differs from exact signed style replay')
    recipe_schedule=schedule(r) # unconditional holds before media decode
    ed=RPV.jd(rec,ei);base_ref=ed['environment']['depth_rank_candidate']['rgba_sha256']
    proof_scope(RPV.jd(rec,si)['claim'],RPV.jd(rec,vi)['claim'],PC.pin(ra),r,gd['style'],base_ref)
    auth(live,project,declared)
    result,layers,holds,source=N.inputs(Ctx(root,project,rec[ni][0],m=live,id=ni))
    auth(live,project,declared)
    er,passes,owners=ERL.derive(live,root,project,PC.selected(rec[ei][1]),PC.guarded(rec[ei][1]),rec[ei][1].get('shot'),rec[ei][1].get('frames'))
    need(PC.same(er,ed),'receiver environment rank proof changed')
    camera=F['camera'];rows=[z for z in camera['samples'][gd['shot']] if z['i']==gd['i']];need(len(rows)==1,'missing native camera')
    cam=CAM.read_projection(rows[0],*q['size'])
    fresh=R.make(gd,cam,q['size'],R.commit_receiver(layers),result['display_known'],unknown_actor_coverage=bool(source['actor_sources']))
    fresh=dict(fresh,request=PC.pin(rec[qi][1]),geometry=PC.pin(rec[gi][1]),receiver=PC.pin(rec[ni][1]),environment_rank=PC.pin(rec[ei][1]),source=source,receiver_holds=holds,hidden_clean_underpaint_unknown_sha256=ed['environment']['hidden_clean_underpaint_unknown_sha256'],hidden_clean_underpaint_unknown_pixels=ed['environment']['hidden_clean_underpaint_unknown_pixels'])
    need(PC.same(fresh,r),'independent optical recipe replay differs')
    base,known=D.compose_passes(passes,owners,ed['environment']['depth_rank_candidate'])
    PC.wait(bool(known.all()),'receiver display remains unknown')
    need(V.digest(base)==base_ref,'actual receiver composition differs')
    _,_,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec,'optical source ancestry changed')
    auth(live,project,declared)
    return live,c,rec,q,r,recipe_schedule,base

def _compose_sparse(m,project,declared,base,plan,expected_base_sha,expected_plan_sha):
    """Only actual future signed stage: copy exact independently composed
    receiver, overlay sparse proven far-to-near spans. No inferred emission,
    no source pixel write outside exact candidate support."""
    auth(m,project,declared)
    import numpy as np
    w,h=plan['size'];need(base.shape==(h,w,4) and base.dtype==np.uint8 and np.all(base[:,:,3]==255) and plan['authority']=='STRAIGHT_SRGB8_CEL_OVER_ONLY' and V.digest(base)==expected_base_sha and B.digest(plan)==expected_plan_sha,'wrong opaque receiver/optical blend authority')
    out=base.copy();flat=out.reshape(-1,4)
    for r in plan['runs']:
        color=np.asarray(r['rgba_u8'],dtype=np.uint32);a=color[3]
        for start,count in r['runs']:
            target=flat[start:start+count,:3]
            target[:]=((color[:3]*a+target.astype(np.uint32)*(255-a)+127)//255).astype(np.uint8)
    return out

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    """Future candidate only. Actual pixels not exercised here. Existing
    independent source proof enrollments absent, so current stage holds."""
    need(approved_media is True,'code-only: optical raster disabled')
    auth(m,project,declared);folder=CW.attempt_folder(m,output)
    live,c,rec,q,r,plan,base=replay(m,root,project,selected,guards,declared)
    out=_compose_sparse(live,project,declared,base,plan,RPV.jd(rec,selected[-1])['claim']['base_rgba_sha256'],B.digest(schedule(r)));auth(live,project,declared)
    import numpy as np,cv2
    bgra=out[:,:,[2,1,0,3]].copy();ok,enc=cv2.imencode('.png',bgra,[cv2.IMWRITE_PNG_COMPRESSION,3]);need(ok,'future optical lossless encoding refused')
    raw=enc.tobytes();need(len(raw)<=P.MAX_PNG,'optical frame PNG resource cap')
    measure=BL.raster_pixels(raw,q);need(np.array_equal(RPV.decode_image(raw,q['size'],'raster'),bgra) and measure['decoded_bgra_sha256']==P.sha(bgra.tobytes()),'optical raster decoded output differs')
    auth(live,project,declared);latest,ctx,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec,'optical sources changed before stage');approved_input_proofs(latest,ctx,now,selected[2],selected[3]);auth(latest,project,declared)
    f=W.atomic_stage(latest,folder,declared['path'],raw);auth(latest,project,declared)
    last,ctx,now=CW.selected_tree(latest,root,project,selected,guards);need(now==rec,'optical sources changed after stage');approved_input_proofs(last,ctx,now,selected[2],selected[3]);auth(last,project,declared)
    need(f.resolve()==f and f.is_file() and not f.is_symlink() and P.sha(f.read_bytes())==P.sha(raw),'optical staged bytes changed')
    return dict(format=RULES,mode=MODE,output=dict(id=declared['id'],kind=KIND,path=declared['path'],sha256=P.sha(raw)),scope=dict(rate=str(declared['fps']),shot=declared['shot'],frames=declared['frames']),source_recipe_sha256=B.digest(r),schedule_sha256=B.digest(plan),decoded_rgba_sha256=V.digest(out),
        selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],must_register_draft=True,production_eligible=False,authority='PRIVATE_OPTICAL_RASTER_CANDIDATE_ONLY',holds=['independent actual pixel observer and final semantic review required; no production consumption'])

RULE='NOC-RSTR-01';HOLD='NOC-RSTR-02'
def verify_decoded(m,project,o,base,actual,plan):
    """Future independent boundary-sweep comparison, not the writer's
    per-rank mutation function. Every decoded point must equal exact base or
    independently replayed ordered alpha. No actual image in tests."""
    auth(m,project,o)
    import numpy as np
    w,h=plan['size'];need(base.shape==actual.shape==(h,w,4) and base.dtype==actual.dtype==np.uint8 and np.all(base[:,:,3]==255) and np.all(actual[:,:,3]==255),'decoded optical frame receiver/alpha differs')
    need(plan['authority']=='STRAIGHT_SRGB8_CEL_OVER_ONLY','wrong independent blend mode')
    colors={}
    for r in plan['runs']:
        color=rgba(r['rgba_u8']);need(r['id'] not in colors or colors[r['id']]==color,'one effect has multiple optical styles');colors[r['id']]=color
    a=actual.reshape(-1,4);b=base.reshape(-1,4)
    # Independent boundary list yields complete partition, including preserved
    # outside support. Compare directly without creating a second RGBA image.
    boundaries=[dict(start=0,far_to_near=[])]+plan['boundary_order']+[dict(start=w*h,far_to_near=[])]
    for x,y in zip(boundaries,boundaries[1:]):
        lo,hi=x['start'],y['start'];need(type(lo) is int and type(hi) is int and 0<=lo<=hi<=w*h,'invalid independent rank sweep range')
        if lo==hi:continue
        if not x['far_to_near']:
            need(np.array_equal(a[lo:hi],b[lo:hi]),'optical raster changed untouched receiver')
            continue
        expected=b[lo:hi,:3].astype(np.uint32)
        for id in x['far_to_near']:
            s=colors[id];alpha=s[3];expected=(np.array(s[:3],np.uint32)*alpha+expected*(255-alpha)+127)//255
        need(np.array_equal(a[lo:hi,:3],expected),'optical raster differs from independent ordered receiver replay')
    return V.digest(actual)

def finding(c,rule,v,msg):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,unit='environment-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact future optical source-composite decoded comparison and separate independent actual art review',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='current signed independent optical source, depth and scalar alpha replay',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/native_optical_consumer.py',checker_version=RULES))

def gate(c):
    try:
        # The exact owner token must be checked before any raster or ancestry
        # byte access, including the already registered candidate.
        MA.active(MODE)
        hits=[o for s in c.project['stages'] if s.get('diagnostic') is True for o in s.get('makes',[]) if o['id']==c.id]
        need(len(hits)==1,'missing original private optical raster stage');o=hits[0];auth(c.m,c.project,o)
        from world import background_gate as G
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=G.closure(m,c.id,G.declared_paths(c));p,a=full[c.id]
        need(a['kind']==KIND and a.get('draft') is True and a.get('shot')==o['shot'] and a.get('frames')==o['frames'] and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==z for i,(_,z) in full.items()),'wrong/stale optical raster diagnostic record')
        live,ctx,rec,q,r,plan,base=replay(m,c.root,c.project,PC.selected(a),PC.guarded(a),o);auth(live,c.project,o)
        raw=RPV.stable(full,c.id,P.MAX_PNG);actual=RPV.decode_image(raw,q['size'],'raster')[:,:,[2,1,0,3]].copy()
        measure=BL.raster_pixels(raw,q);need(measure['decoded_bgra_sha256']==P.sha(actual[:,:,[2,1,0,3]].copy().tobytes()),'optical raster BSR/RPV readback mismatch')
        verify_decoded(live,c.project,o,base,actual,plan);auth(live,c.project,o)
        need(G.closure(G.Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==full,'optical raster source changed')
        approved_input_proofs(live,ctx,rec,PC.selected(a)[2],PC.selected(a)[3])
        return [finding(c,RULE,'PASS','exact decoded optical candidate equals independent ordered source and preserves every untouched receiver sample'),finding(c,HOLD,'NEEDS REVIEW','independent actual optical pixel/shape/material visual review and rank/production consumer remain unavailable')]
    except (PC.Hold,MA.Refused) as e:return [finding(c,HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [finding(c,RULE,'FAIL',str(e)[:300])]
REGISTRY=[
 dict(id=RULE,token='RULE',family='world',department='effects',purpose='independent decoded future optical source composite and exact receiver preservation',applies_to=['environment','frame'],checker='render/native_optical_consumer.py:gate',inputs=[KIND,R.KIND,STYLE_PROOF,RECEIVER_PROOF],unit='environment-frame',tolerance='exact straight-alpha ordered source and untouched receiver',tolerance_source='signed independently observed effect source and exact receiver numerical recipe',severity='blocking',controls=['native_optical_consumer:test_scalar_color','native_optical_consumer:test_exact_sparse_order'],faults=['native_optical_consumer:test_rank_and_support_faults','native_optical_consumer:test_registered_no_scope']),
 dict(id=HOLD,token='HOLD',family='world',department='effects',purpose='unknown actor/receiver/source or actual visual evidence not waived',applies_to=['environment','frame'],checker='render/native_optical_consumer.py:gate',inputs=[KIND],unit='environment-frame',tolerance='no media access without exact owner scope and independent source witnesses',tolerance_source='current registered independent source proof and actual optical observer obligation',severity='blocking',controls=['native_optical_consumer:test_exact_sparse_order'],faults=['native_optical_consumer:test_actual_proof_enrollment_missing','native_optical_consumer:test_registered_no_scope'])]
