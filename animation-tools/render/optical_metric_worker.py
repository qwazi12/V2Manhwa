"""Explicit future approved source/metric writer path, not a depth observer.

Environment projections come from current approved finite surfaces only.
Independent actor support/depth and environment observations are imported
from separately approved exact signed packets, never constructed from alpha
or proxy anatomy. Current visual/metric gates retain their unwaivable holds.
No authority is conferred by a numerical match or this metadata writer.
"""
from pathlib import Path
from collections import Counter
from finish import production_cels as PC,production_cel_worker as CW
from render import environment_recipe as ER,environment_visual as EV,native_occlusion_record as N,raster_provenance as RPV,proof_on_record as P,native_raster_worker as W,optical_qualification as Q,optical_production as OP
from world import background_plan as B
from motion import worker as MW
from studio import media_authority as MA,signer as SG

INTENT='optical-metric-observation-intent';REQUEST='optical-metric-observation-request';RULES='optical-metric-writer-1';WORKER='render/optical_metric_worker.py'
MODES=(ER.KIND,EV.RAW_KIND,EV.OBS_KIND,EV.KIND,N.COVER,N.DEPTH,N.KIND)
IMPORTS=(ER.KIND,EV.OBS_KIND,N.COVER,N.DEPTH)
need=PC.need

def declaration(mode,o):
    need(mode in MODES and o.get('kind')==mode and PC.AD.ident(o.get('id')),'exact optical metric writer output')
    if mode==ER.KIND:PC.keys(o,'id kind path','environment source package')
    else:
        PC.keys(o,'id kind path fps shot frames logical','native optical measurement')
        f=o['frames'];need(type(o['fps']) is int and o['fps'] in (24,48,60) and isinstance(f,list) and len(f)==2 and type(f[0]) is int and f[0]>=0 and f[1]==f[0] and isinstance(o['shot'],str) and o['shot'] and isinstance(o['logical'],str) and bool(o['logical']),'exact native optical scoped output')
        if mode in (EV.KIND,N.KIND):need(o['logical']=='all','aggregate frame measurement must be whole frame')
    need(o['path']==f'optical-metric/{o["id"]}'+('.png' if mode==EV.RAW_KIND else '.json'),'exact optical metric output path')
    return o

def roles(mode,kinds):
    if REQUEST in kinds:
        need(mode in (EV.OBS_KIND,N.COVER,N.DEPTH) and kinds.count(REQUEST)==1 and INTENT not in kinds and kinds[-1]==REQUEST,'exact derived native metric request last, no legacy intent mixing')
        kinds=[INTENT if x==REQUEST else x for x in kinds]
    c=Counter(kinds)
    if mode==ER.KIND:
        need(kinds[:3]==['renderrequest','background-layout','background-plate-catalog'] and kinds[-1:]==[INTENT] and set(kinds[3:-1])<={'panel','data',ER.PROP_KIND} and c['panel']+c['data']>0,'exact selected environment package source and independent intent')
    elif mode==EV.RAW_KIND:need(kinds in (['renderrequest',ER.KIND],['renderrequest',ER.KIND,'prop-raster-request-set']),'exact finite environment projection inputs')
    elif mode==EV.OBS_KIND:need(kinds in (['renderrequest',ER.KIND,EV.RAW_KIND,INTENT],['renderrequest',ER.KIND,EV.RAW_KIND,'prop-raster-request-set',INTENT]),'exact environment observation inputs')
    elif mode==N.COVER:need(kinds in (['renderrequest','bloodshot-raster','picture-plan',ER.KIND,INTENT],['renderrequest','bloodshot-raster','picture-plan',ER.KIND,'optical-actor-metric-surface-reference',INTENT]),'exact independent actor support inputs')
    elif mode==N.DEPTH:need(kinds in (['renderrequest','bloodshot-raster',N.COVER,ER.KIND,INTENT],['renderrequest','bloodshot-raster',N.COVER,ER.KIND,'optical-actor-metric-surface-reference',INTENT]),'exact independent actor metric inputs')
    elif mode==EV.KIND:need(c['renderrequest']==c[ER.KIND]==1 and c[EV.RAW_KIND]==c[EV.OBS_KIND]>0 and set(c)=={'renderrequest',ER.KIND,EV.RAW_KIND,EV.OBS_KIND},'exact environment layer/measurement pairs')
    elif mode==N.KIND:need(c['renderrequest']==c[ER.KIND]==c[EV.KIND]==1 and c['bloodshot-raster']==c[N.COVER]==c[N.DEPTH] and c['prop-layer-scope']<=1 and set(c)<={'renderrequest',ER.KIND,EV.KIND,'bloodshot-raster',N.COVER,N.DEPTH,'prop-layer-scope'},'exact actor raster/coverage/depth and environment observation pairs')
    else:raise ValueError('unsupported optical metric route')

def intent_shape(d,mode,o,pins):
    PC.keys(d,'format mode output inputs document owner reviewer','independent metric observation intent')
    need(d['format']==INTENT+'-1' and d['mode']==mode and d['output']==o and PC.same(d['inputs'],pins) and isinstance(d['document'],dict),'foreign exact optical metric source/intent')
    need(mode in IMPORTS and isinstance(pins,list) and pins and all(isinstance(x,dict) and set(x)=={'id','kind','version','fp','sha256'} and isinstance(x['id'],str) and x['id'] and isinstance(x['kind'],str) and type(x['version']) is int and x['version']>0 and PC.hx(x['fp']) and PC.hx(x['sha256']) for x in pins) and len({x['id'] for x in pins})==len(pins),'only exact pinned independent source/measurement import')
    return d['document']

def facts(m,d,role):
    p=d['inputs'][0]
    return SG.facts(action='import-optical-metric-observation',project=m.project,artifact=p['id'],version=p['version'],fingerprint=p['fp'],sha256=p['sha256'],gate='optical-metric-import-'+role,rule='OMW-INPUT',rule_version=RULES,entity=d['output']['id'],unit='declared-measurement',units=[d['output']['id']],decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k not in ('owner','reviewer')}))

def clock(o):return (str(o['fps']),o['shot'],o['frames'][0])
def check_scope(d,o):
    need((d['rate'],d['shot'],d['i'])==clock(o),'foreign exact native source rate/shot/tick')
def refs(rec,ids,kind):return [i for i in ids if rec[i][1]['kind']==kind]
def one(rec,ids,kind):
    x=refs(rec,ids,kind);need(len(x)==1,'exact selected '+kind);return x[0]
def pin(rec,i):return PC.pin(rec[i][1])
def json(rec,i):return RPV.jd(rec,i)

def frame_entries(q,F,o):
    k=clock(o);entries=W.native(q,F);rows={layer:e for (r,n,layer),e in entries.items() if (r,e['entry']['shot'],e['entry']['i'])==k}
    need(rows and len({e['entry']['n'] for e in rows.values()})==1,'missing exact independently requested frame')
    return rows

def actor_scope(m,c,rec,ids,q,F,o):
    qi=one(rec,ids,'renderrequest');ri=one(rec,ids,'bloodshot-raster');spec=W.derive_recipe(m,c,rec,PC.selected(rec[ri][1]),qi,q,F)
    need(spec['id']==ri and spec['recipe']['source']['kind']=='part','foreign actor source raster')
    r,shot,i=clock(o);matches=[u for u in spec['uses'] if (u['rate'],u['shot'],u['i'],u['layer'])==(r,shot,i,o['logical'])]
    need(len(matches)==1,'actor source belongs to another exact part/native moment')
    e=frame_entries(q,F,o)[o['logical']]
    return dict(request=pin(rec,qi),raster=pin(rec,ri),cel=spec['recipe']['source']['cel'],rate=r,shot=shot,i=i,layer=o['logical']),e

def actor_import(m,c,rec,ids,q,F,o,d):
    common,e=actor_scope(m,c,rec,ids,q,F,o);mode=o['kind'];shape=(q['size'][1],q['size'][0]);need(PC.hx(d.get('scope_sha256')),'missing independently observed environment projection scope')
    qi=one(rec,ids,'renderrequest');pi=one(rec,ids,ER.KIND);_,_,_,target=expected_environment(m,c,rec,qi,pi,o)
    need(d['scope_sha256']==B.digest(target),'actor measurement from foreign exact native receiver')
    common['scope_sha256']=B.digest(target);ri=one(rec,ids,'bloodshot-raster');pi=q['inputs']['layerplan']['id']
    if mode==N.COVER:
        need(pi==one(rec,ids,'picture-plan'),'foreign selected exact support plan')
        N.coverage(d,dict(common,plan=pin(rec,pi),expected_part_sha256=B.digest(e['part'])),shape);N.checked_review(m,d,rec[ri][1])
    else:
        ci=one(rec,ids,N.COVER);cd=json(rec,ci);support=N.coverage(cd,dict(common,plan=pin(rec,pi),expected_part_sha256=B.digest(e['part'])),shape);N.checked_review(m,cd,rec[ri][1])
        PC.keys(d,'format request raster cel coverage rate shot i layer scope_sha256 observed_alpha_known_runs near_runs far_runs observer metric_depth_witness','actor metric observation')
        need(d['format']==N.DEPTH+'-1' and all(PC.same(d[k],v) for k,v in dict(common,coverage=pin(rec,ci)).items()),'foreign exact actor observation')
        known=N.binary(d['observed_alpha_known_runs'],shape);near=N.depth(d['near_runs'],shape);far=N.depth(d['far_runs'],shape)
        import numpy as np
        finite=np.isfinite(near)&np.isfinite(far);unknown=np.isnan(near)&np.isnan(far)
        need(np.all(finite|unknown) and np.all(near[finite]<=far[finite]) and not np.any(finite&~support) and np.all(known|support),'invalid actor metric support/interval')
        N.witness_shape(d['metric_depth_witness'])
    witness=d.get('independent_coverage_witness') if mode==N.COVER else d.get('metric_depth_witness')
    N.witness_shape(witness)
    refs_=[i for i in ids if rec[i][1]['kind']=='optical-actor-metric-surface-reference']
    from render import absent_actor_metric as AAM
    if e['part'] is None and AAM.absent_scope(e,F['movement']):
        AAM.measurements(d if mode==N.COVER else cd,None if mode==N.COVER else d,shape,refs_)
    need((witness is None and not refs_) or (witness is not None and len(refs_)==1 and witness['reference']==pin(rec,refs_[0])),'foreign or missing calibrated reference selected parent')
    return d

def aggregates(mode,qref,pref,o,expected,rows):
    """Pure exact finite roster join: caller provides independently derived
    expected layer IDs from immutable native geometry, never observed paint."""
    r,shot,i=clock(o)
    need(set(rows)==set(expected) and len(rows)==len(expected),'missing/foreign/duplicate complete native measurement roster')
    if mode==EV.KIND:
        return dict(format=EV.FORMAT,package=pref,request=qref,rate=r,shot=shot,i=i,layers=[dict(surface=k,**rows[k]) for k in sorted(rows)],authority='INDEPENDENT_MEASUREMENT_ONLY')
    return dict(format=N.FORMAT,request=qref,package=pref,rate=r,shot=shot,i=i,actors=[dict(layer=k,**rows[k]) for k in sorted(rows)],authority='INDEPENDENT_OCCLUSION_MEASUREMENT_ONLY')

def expected_environment(m,c,rec,qi,pi,o):
    from gateset import Ctx
    ctx=Ctx(c.root,c.project,rec[pi][0],m=m,id=pi);loaded=ER.load(ctx);q=loaded[3];need(q==json(rec,qi),'foreign source package request')
    r,shot,i=clock(o);projected,receipt=ER.expected_memory(ctx,loaded,r,shot,i);L=loaded[4](r)
    g,layers=EV.expected(L,shot,i,projected);g['prop_source_lineage']=projected.get('prop_source_lineage',{})
    return g,layers,receipt,projected['target']

def require_complete_surface(layer,g):
    """Geometry-only completeness check, no image alpha inference."""
    PC.wait(not (layer['geometric']&~layer['known']).any() and not g['tie'].any(),'unknown source/receiver coverage or tied geometry')

def env_aggregate(rec,ids,o,qref,pref,expected):
    rows={};raw=set(refs(rec,ids,EV.RAW_KIND));seen=set()
    for j in refs(rec,ids,EV.OBS_KIND):
        d=json(rec,j);check_scope(d,o);rid=d['raster']['id'];s=d['surface']
        need(s not in rows and rid in raw and rid not in seen and d['raster']==pin(rec,rid) and d['request']==qref and d['package']==pref,'foreign/duplicate environment measurement')
        seen.add(rid);rows[s]=dict(raster=pin(rec,rid),measurement=pin(rec,j))
    need(seen==raw,'unused environment layer source')
    return aggregates(EV.KIND,qref,pref,o,expected,rows)

def noc_aggregate(rec,ids,o,qref,pref,expected):
    ei=one(rec,ids,EV.KIND);ev=json(rec,ei);check_scope(ev,o);need(ev['request']==qref and ev['package']==pref,'foreign exact environment receiver')
    rows={};raw=set(refs(rec,ids,'bloodshot-raster'));coverage=set(refs(rec,ids,N.COVER));seen=set();sc=set()
    for j in refs(rec,ids,N.DEPTH):
        d=json(rec,j);check_scope(d,o);ri=d['raster']['id'];ci=d['coverage']['id'];k=d['layer']
        need(k not in rows and ri in raw-seen and ci in coverage-sc and d['raster']==pin(rec,ri) and d['coverage']==pin(rec,ci) and d['request']==qref,'foreign/duplicate actor depth/coverage pair')
        cover=json(rec,ci);check_scope(cover,o);need(cover['raster']==d['raster'] and cover['request']==qref and cover['cel']==d['cel'] and cover['layer']==k and cover['scope_sha256']==d['scope_sha256'],'foreign independent actor support')
        seen.add(ri);sc.add(ci);rows[k]=dict(raster=pin(rec,ri),coverage=pin(rec,ci),depth=pin(rec,j))
    need(seen==raw and sc==coverage,'unused actor source pair')
    out=aggregates(N.KIND,qref,pref,o,expected,rows)|{'environment_observation':pin(rec,ei)}
    ps=refs(rec,ids,'prop-layer-scope')
    if ps:out['prop_layers']=pin(rec,ps[0])
    return out

def derive(m,c,rec,ids,guards,o):
    mode=o['kind'];MA.active(mode);roles(mode,[rec[i][1]['kind'] for i in ids]);need(all(rec[i][1]['kind']=='code' for i in guards),'only code guards')
    PC.approved(c,m,[*ids,*guards]);qi=one(rec,ids,'renderrequest');q,F=Q.D.verified_request(m,c,rec,qi);qref=pin(rec,qi)
    if mode in IMPORTS:
        from render import native_environment_package as NEP
        pi0=None if mode==ER.KIND else one(rec,ids,ER.KIND)
        native=pi0 is not None and NEP.source_scope(m,c,pi0)
        if native:
            from render import optical_metric_request as MR
            need(ids[-1]==one(rec,ids,REQUEST),'native metric import requires late derived exact request, not new raw source root')
            doc=MR.response(m,c,rec,ids,o)
        else:
            ii=one(rec,ids,INTENT);payload=json(rec,ii);doc=intent_shape(payload,mode,o,[pin(rec,i) for i in ids if i!=ii]);OP.signatures(m,payload,facts)
        if mode==ER.KIND:
            expected={k:pin(rec,one(rec,ids,k)) for k in ('renderrequest','background-layout','background-plate-catalog')}
            PC.keys(doc,'format inputs observations authority','environment source package')
            need(doc['format']==ER.FORMAT and doc['inputs']==expected and doc['authority']=='INDEPENDENT_SOURCE_OBSERVATIONS_ONLY','foreign environment independent source package')
            # Existing ER.load independently checks actual per-material
            # source signatures, owner independence, exact catalog/geometry.
            ri={k:refs(rec,ids,k) for k in ('renderrequest','background-layout','background-plate-catalog',ER.PROP_KIND,'panel','data')}
            from policy import POLICY
            cat,_=RPV.plate_catalog(m,rec,ri['background-plate-catalog'][0],RPV.Context(c,POLICY));allowed=set(m._all_upstream(ri['background-layout'][0]))|set(m._all_upstream(qi))
            ER.typed_rows(doc,ri,rec,cat,allowed)
            return MW.canon(doc)+b'\n'
        if mode in (N.COVER,N.DEPTH):return MW.canon(actor_import(m,c,rec,ids,q,F,o,doc))+b'\n'
    pi=one(rec,ids,ER.KIND);pref=pin(rec,pi)
    prop=None
    if mode in (EV.RAW_KIND,EV.OBS_KIND):
        from render import native_environment_package as NEP,prop_raster_requests as PR
        rr=refs(rec,ids,PR.KIND)
        native=NEP.source_scope(m,c,pi)
        if native and o['logical']!=EV.BACKGROUND:
            PC.wait(len(rr)==1,'exact current approved prop raster request declaration required before native face source read')
            prop=PR.match_optical(json(rec,rr[0]),o,qref)
        else:need(not rr,'foreign prop raster request on background/legacy scope')
    g,layers,receipt,target=expected_environment(m,c,rec,qi,pi,o)
    if prop is not None:
        need(o['logical'] in g['geometry'] and g['geometry'][o['logical']]['role']=='prop' and g['geometry'][o['logical']]['object']==prop['scope']['prop'] and g['prop_source_lineage'].get(o['logical'])==prop['scope']['source'],'current independently approved optical source face differs from exact prop raster request')

    if mode==EV.RAW_KIND:
        name=o['logical'];need(name in layers,'foreign/no native owed environment layer')
        # Exact source-derived finite projection only. Unknown underpaint,
        # geometry or material is not filled by rasterization.
        e=layers[name];require_complete_surface(e,g)
        import cv2
        ok,raw=cv2.imencode('.png',e['rgba'][:,:,[2,1,0,3]],[cv2.IMWRITE_PNG_COMPRESSION,9]);need(ok,'finite exact environment projection encode refused')
        return raw.tobytes()
    if mode==EV.OBS_KIND:
        check_scope(doc,o);name=o['logical'];ri=one(rec,ids,EV.RAW_KIND)
        PC.keys(doc,'format raster package request surface rate shot i expected_scope geometry observer depth_observation','environment layer measurement')
        need(doc['format']==EV.MEAS and doc['raster']==pin(rec,ri) and doc['package']==pref and doc['request']==qref and doc['surface']==name and name in layers and doc['expected_scope']==B.digest(receipt),'foreign exact independently supplied layer observation')
        # Current optical geometry is not independently measured physical
        # depth; the existing EV gate still holds even exact numeric rows.
        if doc['depth_observation'] is not None:
            PC.keys(doc['depth_observation'],'format method capability scope clock observer','independent finite environment depth observation')
            need(doc['depth_observation']['method']=='finite-source-camera-rays' and doc['observer']==doc['depth_observation']['observer'],'conflicting independent environment depth/observer evidence')
        import numpy as np
        e=layers[name];w,h=q['size'];labels=EV.V.unpack(doc['geometry']['surface_runs'],w*h,g['ids']).reshape(h,w);z=EV.unpack_depth(doc['geometry']['depth_runs'],w*h).reshape(h,w);known=e['known'];valid=known&np.isfinite(e['depth'])
        need(np.array_equal(labels>=0,known) and np.array_equal(labels[known],e['labels'][known]) and np.array_equal(np.isfinite(z),valid) and np.allclose(z[valid],e['depth'][valid],atol=EV.EPS,rtol=0),'provided geometry differs from independent finite rays')
        return MW.canon(doc)+b'\n'
    if mode==EV.KIND:return MW.canon(env_aggregate(rec,ids,o,qref,pref,layers))+b'\n'
    expect={k:e for k,e in frame_entries(q,F,o).items() if e['layer']['kind']=='part'}
    d=noc_aggregate(rec,ids,o,qref,pref,expect)
    for a in d['actors']:
        r=json(rec,a['depth']['id']);need(r['scope_sha256']==B.digest(target),'actor observation bound to foreign actual environment receiver scope')
    return MW.canon(d)+b'\n'

def prepare(m,root,project,ids,guards,o):
    mode=o['kind'];MA.active(mode);MA.require(m,project,mode,o);declaration(mode,o)
    st=[s for s in project['stages'] if s.get('makes')==[o] and s.get('run')==['{py}',WORKER,mode] and not s.get('diagnostic')];need(len(st)==1 and st[0]['inputs']==list(ids),'exact scoped metric writer stage declaration')
    live,c,rec=CW.selected_tree(m,root,project,ids,guards);Q.no_drafts(rec)
    raw=derive(live,c,rec,ids,guards,o);CW.snapshot_same(live,c,rec,ids,guards);MA.active(mode)
    return live,c,rec,raw

def stage(m,root,project,ids,guards,output,o,*,mode,approved_media=False):
    need(approved_media is True and mode==o.get('kind'),'explicit future signed optical metric media read authority required');MA.active(mode)
    live,c,rec,raw=prepare(m,root,project,ids,guards,o)
    f=W.atomic_stage(live,output,o['path'],raw);CW.snapshot_same(live,c,rec,ids,guards);MA.active(mode);need(P.sha(f.read_bytes())==P.sha(raw),'staged metric writer output changed')
    return dict(format=RULES,mode=mode,output=o|{'sha256':P.sha(raw)},selected=[pin(rec,i) for i in ids],guards=[pin(rec,i) for i in guards],production_eligible=False,authority='EXACT_NUMERIC_OR_INDEPENDENT_INPUT_WRITER_ONLY')

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind']
    def f(v,msg):return [dict(rule='OMW-WRITER',verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='exact current approved input/finite numeric measurement writer only',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        if mode==ER.KIND:
            from render import native_environment_package as NEP
            native=[s for s in c.project['stages'] if s.get('run')==['{py}',NEP.WORKER,NEP.MODE] and not s.get('diagnostic') and any(o['id']==c.id for o in s.get('makes',[]))]
            if native:
                need(len(native)==1,'ambiguous native source package producer');MA.active(NEP.MODE)
                need(NEP.source_scope(c.m,c,c.id),'native package producer requires actual independently reviewed native plate source lineage')
                # Actual native environment writer's own exact signed source
                # replay; no imported optical intent or detached approval.
                ER.load(c)
                return f('PASS','exact current native independently reviewed source package writer replay; visual source proof separate')
        MA.active(mode);oo=[o for s in c.project['stages'] for o in s.get('makes',[]) if o['id']==c.id];need(len(oo)==1 and not a['draft'],'wrong native metric writer output')
        live,ctx,rec,raw=prepare(c.m,c.root,c.project,PC.selected(a),PC.guarded(a),oo[0]);p=Path(c.file).resolve();need(p==live.file(c.id).resolve() and P.sha(raw)==a['sha256'] and P.safe_bytes(p,P.MAX_PNG if mode==EV.RAW_KIND else P.MAX_JSON)==raw,'actual metric output differs from exact writer replay')
        return f('PASS','exact source/finite recipe bytes only; existing independent physical/visual observer gates remain mandatory')
    except (PC.Hold,MA.Refused,RPV.Hold) as e:return f('NEEDS REVIEW',str(e))
    except (Exception,SystemExit) as e:return f('FAIL',str(e)[:300])

def input_gate(c):
    a=c.m.d['artifacts'][c.id];v='PASS';msg='typed independently supplied metric intent only'
    try:
        from world import background_gate as G
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c))
        need(rec[c.id][0]==Path(c.file).resolve() and not a['draft'] and a['kind']==INTENT,'foreign metric observation source')
        d=json(rec,c.id);declaration(d['mode'],d['output']);intent_shape(d,d['mode'],d['output'],d['inputs'])
    except (Exception,SystemExit) as e:v='FAIL';msg=str(e)[:300]
    return [dict(rule='OMW-INPUT',verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,expected='typed supplied metric evidence only; actual independent signature and depth gates outstanding',evidence=dict(kind='measured',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
REGISTRY=[dict(id=r,family='render',department='quality',purpose='exact source-bound optical metric materialization, never independent measurement approval',applies_to=['studio'],checker=WORKER+':'+f,inputs=[INTENT,*MODES],unit='item',tolerance='exact approved selected geometry and independent source record',tolerance_source='native camera/finite surfaces/current independent author intent',severity='blocking',controls=['optical_metric_worker:test_two_sources'],faults=['optical_metric_worker:test_wrong_sources','optical_metric_worker:test_no_scope']) for r,f in [('OMW-WRITER','gate'),('OMW-INPUT','input_gate')]]
