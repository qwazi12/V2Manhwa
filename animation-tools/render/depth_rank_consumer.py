"""Backend-independent registered depth-rank pass ledger and hybrid2 mapping.

The current Bloodshot scene adapter accepts only native fixed-role layers;
these rank passes are a distinct diagnostic input type. They preserve every
native source parent, frame, ownership map and independently composed RGB.
No old ledger relabel, renderer/vendor invocation, media writer or approval.
"""
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from finish import production_cels as PC,background_observation as V,layers as L
from world import background_gate as G,background_plan as B
from render import native_occlusion_record as N,native_raster_worker as W,raster_provenance as RPV,request as RQ,proof_on_record as P,bloodshot_scene as BS,bloodshot_layers as BL
RULES='depth-ranked-consumer-1'
KIND='depth-ranked-layer-ledger'
RASTER='depth-ranked-raster'
FORMAT='depth-ranked-layer-ledger-1'
RULE='DRC-01';HOLD='DRC-02';RASTER_RULE='DRC-RASTER-01';RASTER_HOLD='DRC-RASTER-02'
need=PC.need
keys=PC.keys
pin=PC.pin
MAX_PIXELS=100_000_000

def verified_request(m,c,rec,qid):
    """Use the actual NRW production request standing/role check, not merely
    a semantic request ID. This does not invoke a renderer or imply approved
    rank materialization. RPV/BSR keep their existing fixed-role source pair."""
    need(rec[qid][1]['kind']=='renderrequest' and rec[qid][1].get('draft') is False,'rank input requires non-draft renderrequest')
    PC.approved(c,m,[qid])
    current,q,F=W.request_scope(m,c,rec,[qid])
    need(current==qid,'verified request scope changed')
    return q,F

def rank_source_lineage(m,rec,qref,oref,expected):
    """Independent typed rank proof joins exact NOC source roles to current
    registered actor BSR/RPV source pairs. No alias to bloodshot-raster."""
    line=expected['lineage'];keys(line,'request package environment_observation actor_sources scope observation','rank source lineage')
    need(line['request']==qref and line['observation']==oref,'foreign source lineage')
    oa=rec[oref['id']][1];selected=set(PC.selected(oa))
    def exact(r,kind):
        j=r['id'];need(j in selected and j in rec and r==pin(rec[j][1]) and rec[j][1]['kind']==kind,'rank source not exact selected current observation role')
        return j
    exact(qref,'renderrequest');exact(line['package'],N.ER.KIND);exact(line['environment_observation'],N.EV.KIND)
    used=set()
    for layer,row in line['actor_sources'].items():
        keys(row,'raster coverage depth recipe','rank actor source')
        ri=exact(row['raster'],'bloodshot-raster');ci=exact(row['coverage'],N.COVER);di=exact(row['depth'],N.DEPTH)
        need(not ({ri,ci,di}&used) and PC.hx(row['recipe']),'duplicate or missing native actor source recipe');used.update((ri,ci,di))
        # Actual actor source remains exact production cel + return-set, not a
        # newly labelled rank artifact. N.recipe already replayed NRW/RPV pair.
        roles=BL.raster_roles(m,rec[ri][1],qref['id'])
        need(set(roles)=={'renderrequest',PC.CEL_KIND,PC.RETURN_KIND},'rank actor source lacks production BSR/RPV pair')
    noncode={j for j in selected if rec[j][1]['kind']!='code'}
    need(noncode==used|{qref['id'],line['package']['id'],line['environment_observation']['id']},'rank source observation has unused/omitted selected role')
    return B.digest(line)

def decoded_rank(rec,rid,q):
    """Use the existing actual BSR technical PNG/dimension/alpha measurement
    and RPV decoded array; rank provenance is a different registered kind."""
    raw=RPV.stable(rec,rid,P.MAX_PNG)
    measure=BL.raster_pixels(raw,q)
    bgra=RPV.decode_image(raw,q['size'],'raster')
    need(measure['decoded_bgra_sha256']==P.sha(bgra.tobytes()),'BSR/RPV decoded rank measurement differs')
    return bgra[:,:,[2,1,0,3]].copy(),measure

def rank_spec(qref,oref,rate,frame,i,shot,row):
    """Stable exact registered rank ID. No raster path in a caller document."""
    keys(row,'rank rgba_sha256 ownership_sha256','expected rank source')
    need(type(row['rank']) is int and row['rank']>=0 and PC.hx(row['rgba_sha256']) and PC.hx(row['ownership_sha256']),'invalid rank evidence')
    body=dict(request=qref,observation=oref,rate=rate,n=frame,i=i,shot=shot,**row)
    return dict(id='depth-rank-'+B.digest(body),kind=RASTER,**body)

def validate_raster(a,spec):
    need(a['id']==spec['id'] and a['kind']==RASTER and a.get('draft') is True and a.get('shot')==spec['shot'] and
         a.get('frames')==[spec['i'],spec['i']] and a.get('draws')=={k:spec[k] for k in ('rate','n','i','rank')},'rank raster wrong identity/native scope/draft role')
    need(PC.selected(a)==[spec['request']['id'],spec['observation']['id']],'rank raster lacks exact selected request/observation')
    return a

def compose_passes(passes,owners,expected):
    """Independent integer reconstruction from actual decoded rank rasters.
    Unknown bottom is transparent diagnostic display, never opaque padding.
    Owner arrays come from independently recomputed NOC recipe, NOT pixels."""
    need(len(passes)==len(owners)==len(expected['passes']),'missing/extra rank pass')
    if not passes:
        PC.wait(False,'no independent known opaque bottom; frame unavailable')
    h,w=passes[0].shape[:2];shape=(h,w,4)
    need(h*w*len(passes)<=MAX_PIXELS,'rank pixel resource cap')
    known=passes[0][:,:,3]==255
    need(np.all((passes[0][:,:,3]==0)|known),'rank bottom partially opaque')
    for j,(a,o,r) in enumerate(zip(passes,owners,expected['passes'])):
        need(a.shape==shape and a.dtype==np.uint8 and o.shape==(h,w) and o.dtype==np.int32,'rank RGBA/ownership canvas differs')
        need(r['rank']==j and V.digest(a)==r['rgba_sha256'] and V.digest(o.astype('<i4'))==r['ownership_sha256'],'rank source pixels or independent ownership changed')
        alpha=a[:,:,3];need(np.array_equal(o>=0,alpha>0) and np.all((o>=-1)&(o<len(expected['layers']))) and not np.any(a[alpha==0]),'rank ownership/alpha discontinuity')
        need(not np.any((alpha>0)&~known),'higher rank paints over unknown bottom')
    # No sparse depth rank omission at a pixel. Higher passes may be empty
    # only if every higher rank is empty for that pixel.
    for a,b in zip(passes,passes[1:]):need(not np.any((b[:,:,3]>0)&(a[:,:,3]==0)),'rank coverage has an unexplained gap')
    out=np.zeros(shape,np.uint8);out[known,3]=255;rgb=passes[0][:,:,:3].copy()
    for a in passes[1:]:rgb=L.over(rgb,a)
    out[known,:3]=rgb[known]
    need(V.digest(known)==expected['display_known_sha256'] and int((~known).sum())==expected['unresolved_pixels'] and V.digest(out)==expected['rgba_sha256'],'actual rank compositing differs from independent occlusion output')
    return out,known

def frame_recipe(qref,oref,key,expected,rows,records,actual,owners):
    """Pure exact native frame and registered rank roster validation."""
    keys(key,'rate n i shot','native frame')
    need(expected['lineage']['request']==qref and expected['lineage']['observation']==oref,'foreign occlusion frame recipe source')
    scope=expected['lineage']['scope']
    need((scope['frame'],scope['i'],scope['shot'])==(key['n'],key['i'],key['shot']),'occlusion recipe from another frame')
    need(isinstance(rows,list) and len(rows)==len(expected['passes']),'rank row coverage differs')
    seen=set();refs=[];pixels=[]
    for j,(r,z) in enumerate(zip(rows,expected['passes'])):
        keys(r,'rank raster','rank raster use')
        need(r['rank']==j,'rank order changed')
        spec=rank_spec(qref,oref,key['rate'],key['n'],key['i'],key['shot'],z)
        a=r['raster'];rid=a['id']
        need(rid in records and rid not in seen and a==pin(records[rid]),'stale/foreign/duplicate rank raster')
        validate_raster(records[rid],spec);need(rid in actual,'decoded rank source missing')
        seen.add(rid);refs.append(a);pixels.append(actual[rid])
    out,known=compose_passes(pixels,owners,expected)
    return dict(**key,observation=oref,passes=[dict(rank=i,raster=r) for i,r in enumerate(refs)],
        expected_recipe_sha256=B.digest(expected),rgba_sha256=V.digest(out),known_sha256=V.digest(known),
        unresolved_pixels=int((~known).sum()),holds=list(expected['holds']))

def expected_frames(q,F):
    entries=W.native(q,F);by={}
    for e in entries.values():
        v=e['entry'];key=(v['rate'],v['n']);r=dict(rate=v['rate'],n=v['n'],i=v['i'],shot=v['shot'])
        need(key not in by or by[key]==r,'inconsistent native layer frame scope');by[key]=r
    need(by,'no exact native frame roster')
    return by

def hybrid2_mapping(q,F,rows):
    """Actual Bloodshot hybrid2 draw-row syntax, but not scene execution.
    Source order is depth rank, not the old fixed-role ledger. Exact
    frame/slot ordering is reusable with a future independent backend gate."""
    w,h=q['size'];need(type(w) is int and type(h) is int and w*9==h*16 and 16<=w<=3840,'unsupported hybrid2 aspect/canvas')
    want=expected_frames(q,F)
    need(set(rows)==set(want),'missing/extra native rate/frame coverage')
    by_rate={};holds=[];raster_refs={}
    unsupported=[x['id'] for x in F['layerplan']['layers'] if x['kind'] not in ('background','part')]
    if unsupported:holds.append('unrepresented native shadow/set/effect roles: '+str(unsupported))
    for rate in sorted(q['rates'],key=int):
        slots=[];slot_by_id={};commands=[];chunks=[]
        def flush():
            if commands:
                chunks.append(dict(first_native_frame=commands[0]['n'],last_native_frame=commands[-1]['n'],
                    slots=list(slots),commands=list(commands),logical_canvas=[960,540]))
            slots.clear();slot_by_id.clear();commands.clear()
        for f in q['rates'][rate]['frames']:
            key=(rate,f['n']);r=rows[key]
            need(all(r[k]==v for k,v in want[key].items()),'wrong exact native frame/shot/time')
            need(len(r['passes'])<=256 and [p['rank'] for p in r['passes']]==list(range(len(r['passes']))),'invalid rank draw roster')
            new={p['raster']['id'] for p in r['passes']}-set(slot_by_id)
            if commands and (len(slots)+len(new)>BS.MAX_IMAGES or len(commands)>=BS.MAX_FRAMES):flush()
            need(len(r['passes'])<=BS.MAX_IMAGES,'single native frame exceeds slot limit')
            draw=[]
            for p in r['passes']:
                ref=p['raster'];rid=ref['id']
                need(rid not in raster_refs or raster_refs[rid]==ref,'rank artifact identity reused with another version')
                raster_refs[rid]=ref
                if rid not in slot_by_id:
                    slot_by_id[rid]=len(slots)+1;slots.append(ref)
                # Matches current BS.plan hybrid2 full-canvas logical draw;
                # emitted only as data, not a path/command or render request.
                draw.extend([1,slot_by_id[rid],960,540,0,0,1,0,1,0])
            commands.append(dict(n=f['n'],i=f['i'],shot=f['shot'],draw=draw,expected_rgba_sha256=r['rgba_sha256']))
            if r['holds'] or r['unresolved_pixels']:holds.append(f"{rate}:{f['n']} unresolved rank/source observation")
        flush()
        need([c['n'] for chunk in chunks for c in chunk['commands']]==list(range(q['rates'][rate]['frames_n'])),'hybrid2 chunk native coverage changed')
        by_rate[rate]=dict(chunks=chunks,frames_n=q['rates'][rate]['frames_n'],logical_canvas=[960,540])
    holds.append('hybrid2 rank compositing/color/alpha equivalence and isolated execution not independently verified')
    holds.append('production rank raster/ledger consumer and owner review not admitted')
    return dict(format=RULES,request=q['id'],inputs=q['inputs'],size=q['size'],rates=by_rate,
        native_unrepresented_layers=unsupported,holds=holds,production_eligible=False,authority='DEPTH_RANK_HYBRID2_MAPPING_ONLY')

def inspect(c):
    """Actual registered draft rank ledger; per-rate/tick exact independent
    occlusion source replay and decoded rank source verification. Never stage,
    relabel a non-draft output or use an arbitrary source path."""
    from gateset import Ctx
    m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
    need(a['kind']==KIND and a.get('draft') is True and a.get('shot') in (None,'all') and a.get('frames') is None and p==Path(c.file).resolve() and
         all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()),'exact current whole-scope draft rank ledger required')
    selected=PC.noncode(a,rec);need(len(selected)==len(PC.selected(a)),'code must be guard-only')
    by={k:[i for i in selected if rec[i][1]['kind']==k] for k in ('renderrequest',N.KIND,RASTER)}
    need(len(by['renderrequest'])==1 and by[N.KIND] and by[RASTER] and len(selected)==sum(map(len,by.values())),'exact selected native request/occlusion/rank source roster required')
    qid=by['renderrequest'][0];qref=pin(rec[qid][1]);q,F=verified_request(m,c,rec,qid);want=expected_frames(q,F)
    doc=RPV.jd(rec,c.id);keys(doc,'format request rates authority','depth rank ledger')
    need(doc['format']==FORMAT and doc['request']==qref and doc['authority']=='INDEPENDENT_RANK_COMPARISON_ONLY' and set(doc['rates'])==set(q['rates']),'foreign rank ledger request/rate/authority')
    seen_ob=set();seen_raster=set();rows={}
    for rate,rf in sorted(doc['rates'].items(),key=lambda t:int(t[0])):
        need(isinstance(rf,list) and len(rf)==len(q['rates'][rate]['frames']),'noncomplete rank rate')
        for n,row in enumerate(rf):
            keys(row,'n i shot observation passes','rank native frame')
            key=(rate,n);f=dict(rate=rate,n=row['n'],i=row['i'],shot=row['shot'])
            need(f==want[key],'rank frame reordered or wrong native tick')
            ref=row['observation'];oid=ref['id'];need(oid in by[N.KIND] and oid not in seen_ob and ref==pin(rec[oid][1]),'foreign/stale/reused occlusion observation');seen_ob.add(oid)
            obs=RPV.jd(rec,oid);need((obs['rate'],obs['shot'],obs['i'])==(rate,row['shot'],row['i']),'occlusion observation from other native rate/tick')
            child=Ctx(c.root,c.project,rec[oid][0],m=m,id=oid);expected,expected_pixels,owners=N.recipe(child)
            lineage_hash=rank_source_lineage(m,rec,qref,ref,expected)
            need(len(expected_pixels)==len(row['passes']),'missing/extra rank raster')
            need(q['size'][0]*q['size'][1]*len(owners)<=MAX_PIXELS,'rank frame pixel resource cap; no sampled fallback')
            records={};actual={};technical={}
            for j,pp in enumerate(row['passes']):
                rr=pp['raster'];rid=rr['id']
                need(rid in by[RASTER] and rid not in seen_raster,'omitted/foreign/duplicated rank source');seen_raster.add(rid)
                records[rid]=rec[rid][1]
                need(pp['rank']==j and rr==pin(records[rid]),'rank reference/order changed')
                validate_raster(records[rid],rank_spec(qref,ref,rate,n,row['i'],row['shot'],expected['passes'][j]))
                actual[rid],technical[rid]=decoded_rank(rec,rid,q)
            result=frame_recipe(qref,ref,f,expected,row['passes'],records,actual,owners)
            # Actual decoded rank pixels equal independently derived buffers,
            # not merely a caller-provided hash.
            need(all(np.array_equal(actual[p['raster']['id']],v) for p,v in zip(row['passes'],expected_pixels)),'actual rank raster differs from independent source pass')
            result['rank_source_lineage_sha256']=lineage_hash
            result['bsr_measurements_sha256']=B.digest(technical)
            rows[key]=result
    need(seen_ob==set(by[N.KIND]) and seen_raster==set(by[RASTER]),'unused selected rank/observation source')
    mapping=hybrid2_mapping(q,F,rows)
    mapping['verified_request']=qref
    mapping['rank_provenance_sha256']=B.digest([rows[k] for k in sorted(rows,key=lambda x:(int(x[0]),x[1]))])
    now=G.Manifest(m.path,project=m.project,trust=m.trust)
    need(G.closure(now,c.id,G.declared_paths(c))==rec,'rank source changed during replay');verified_request(now,c,rec,qid)
    return mapping,rows

def export_mapping(c):
    """Future backend handoff only; deliberately unavailable under current
    source/observer/consumer and backend holds. No files or processes."""
    d,_=inspect(c);PC.wait(not d['holds'],'rank source/observer/backend/consumer proof unresolved; no rendering export')
    return d

def gate(c):
    def f(rule,v,msg):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,unit='native-rank-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),
            units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,
            expected='exact native frame/registered rank source and independently composed pixel identity; no fixed painter fallback',
            evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='registered rank source and independent native occlusion recipe',
                artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/depth_rank_consumer.py',checker_version=RULES))
    try:
        d,_=inspect(c)
        return [f(RULE,'PASS','exact registered rank source and independent integer reconstruction'),
                f(HOLD,'NEEDS REVIEW','; '.join(d['holds'])[:500])]
    except PC.Hold as e:return [f(HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [f(RULE,'FAIL',str(e)[:300])]


def rank_gate(c):
    """Independently verify one registered diagnostic rank RGBA against the
    exact current occlusion recipe. No actual production raster role."""
    def f(rule,v,msg):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,unit='native-rank-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),
            units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,
            expected='exact independent source rank and native observation; production proof not admitted',
            evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='registered native occlusion rank recipe',
                artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/depth_rank_consumer.py',checker_version=RULES))
    try:
        from gateset import Ctx
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
        need(a['kind']==RASTER and a.get('draft') is True and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()),'wrong/stale draft rank raster')
        selected=PC.noncode(a,rec);need(len(selected)==len(PC.selected(a))==2,'exact selected rank source pair required')
        by={rec[i][1]['kind']:i for i in selected};need(set(by)=={'renderrequest',N.KIND},'foreign rank source role')
        qid,oid=by['renderrequest'],by[N.KIND];qref,oref=pin(rec[qid][1]),pin(rec[oid][1]);q,F=verified_request(m,c,rec,qid)
        obs=RPV.jd(rec,oid)
        child=Ctx(c.root,c.project,rec[oid][0],m=m,id=oid);expected,passes,owners=N.recipe(child)
        rank_source_lineage(m,rec,qref,oref,expected)
        d=a.get('draws') or {};need(set(d)=={'rate','n','i','rank'} and type(d['rank']) is int and 0<=d['rank']<len(passes),'rank scope missing or invalid')
        scope=expected['lineage']['scope'];need(expected['lineage']['request']==qref and expected['lineage']['observation']==oref and (d['rate'],d['n'],d['i'],a['shot'])==(obs['rate'],scope['frame'],scope['i'],scope['shot']),'rank native observation scope differs')
        r=rank_spec(qref,oref,d['rate'],d['n'],d['i'],a['shot'],expected['passes'][d['rank']]);validate_raster(a,r)
        actual,measure=decoded_rank(rec,c.id,q)
        need(np.array_equal(actual,passes[d['rank']]) and V.digest(actual)==r['rgba_sha256'] and V.digest(owners[d['rank']].astype('<i4'))==r['ownership_sha256'],'actual source rank pixels/ownership differ')
        now=G.Manifest(m.path,project=m.project,trust=m.trust);need(G.closure(now,c.id,G.declared_paths(c))==rec,'rank source changed');verified_request(now,c,rec,qid)
        return [f(RASTER_RULE,'PASS','exact current draft rank source pixels and independently derived ownership'),f(RASTER_HOLD,'NEEDS REVIEW','production independent source/observer/backend proof and native rank consumer not admitted')]
    except PC.Hold as e:return [f(RASTER_HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [f(RASTER_RULE,'FAIL',str(e)[:300])]

REGISTRY=[
 dict(id=RULE,token='RULE',family='render',department='compositing',purpose='exact registered rank source and independent integer pixel reconstruction',
      applies_to=['character','environment','frame'],checker='render/depth_rank_consumer.py:gate',inputs=[KIND,RASTER,N.KIND,'renderrequest'],unit='native-rank-frame',
      tolerance='exact native frame/ownership/decoded pixel digest',tolerance_source='registered native occlusion recipe and existing integer alpha composition',
      severity='blocking',controls=['depth_rank_consumer:test_independent_rank_replay','depth_rank_consumer:test_native_multirate_mapping'],
      faults=['depth_rank_consumer:test_rank_pixels_changed','depth_rank_consumer:test_wrong_owner_map','depth_rank_consumer:test_wrong_clock']),
 dict(id=HOLD,token='HOLD',family='render',department='compositing',purpose='rank source/observer/backend unverified and legacy fixed-order not admitted',
      applies_to=['frame'],checker='render/depth_rank_consumer.py:gate',inputs=[KIND,RASTER,N.KIND],unit='native-rank-frame',
      tolerance='no unresolved independent source/depth/visual/runtime proof',tolerance_source='current observer and renderer capability',
      severity='blocking',controls=['depth_rank_consumer:test_native_multirate_mapping'],faults=['depth_rank_consumer:test_export_held','depth_rank_consumer:test_registered_missing']),
 dict(id=RASTER_RULE,token='RASTER_RULE',family='render',department='compositing',purpose='one exact current rank raster technical BSR pixel measurement and distinct native RPV source proof',
      applies_to=['frame'],checker='render/depth_rank_consumer.py:rank_gate',inputs=[RASTER,N.KIND,'renderrequest'],unit='native-rank-frame',
      tolerance='exact decoded rank source and registered native lineage',tolerance_source='BSR technical pixels and independent NOC source recipe',severity='blocking',
      controls=['depth_rank_consumer:test_independent_rank_replay'],faults=['depth_rank_consumer:test_rank_gate_missing','depth_rank_consumer:test_rank_pixels_changed','depth_rank_consumer:test_rank_raster_swap']),
 dict(id=RASTER_HOLD,token='RASTER_HOLD',family='render',department='compositing',purpose='individual rank remains diagnostic with independent source/depth/backend proof held',
      applies_to=['frame'],checker='render/depth_rank_consumer.py:rank_gate',inputs=[RASTER,N.KIND],unit='native-rank-frame',
      tolerance='no independent source/depth/backend proof omitted',tolerance_source='registered source and renderer capability',severity='blocking',
      controls=['depth_rank_consumer:test_independent_rank_replay'],faults=['depth_rank_consumer:test_wrong_production_kind','depth_rank_consumer:test_rank_gate_missing'])]

