"""Exact registered actor/environment occlusion measurement and depth-pass recipe.
No execution, writer, fixed painter fallback, or candidate self-certification.
Missing enrolled independent actor/metric-depth observation is an unwaivable
hold even if declared numeric intervals and candidate pixels agree.
"""
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import signer as SG
import observer as OB
from finish import production_cels as PC,background_observation as V,layers as L
from world import background_gate as G,background_plan as B
from render import native_occlusion as O,environment_recipe as ER,environment_visual as EV,native_raster_worker as W,native_raster_materialize as M,raster_provenance as RPV,proof_on_record as P,request as RQ
RULES='native-occlusion-record-2'
KIND='native-occlusion-observation'
COVER='native-actor-coverage-observation'
DEPTH='native-actor-depth-observation'
FORMAT='native-occlusion-observation-1'
RULE='NOC-01';HOLD='NOC-02';COVER_RULE='NOC-COVER-01';DEPTH_RULE='NOC-DEPTH-01'
need=PC.need
keys=PC.keys
pin=PC.pin

def binary(runs,shape):
    n=int(np.prod(shape));a=np.empty(n,bool);i=0
    need(isinstance(runs,list),'missing exact observed mask')
    for r in runs:
        need(isinstance(r,list) and len(r)==2 and type(r[0]) is int and r[0]>0 and i+r[0]<=n and type(r[1]) is bool,'invalid binary observation run')
        a[i:i+r[0]]=r[1];i+=r[0]
    need(i==n,'incomplete binary observation')
    return a.reshape(shape)

def depth(runs,shape):
    z=EV.unpack_depth(runs,int(np.prod(shape))).reshape(shape)
    return np.where(np.isfinite(z),z,np.nan).astype(np.float64)

def cover_facts(project,d,a):
    return SG.facts(action='observe-native-actor-coverage',project=project,artifact=a['id'],version=a['version'],
        fingerprint=a['fp'],sha256=a['sha256'],shot=d['shot'],gate='native-actor-coverage',rule=RULE,
        rule_version=RULES,entity=d['layer'],unit='native-tick',units=[d['layer'],str(d['i'])],
        decision='PASS',evidence=B.digest({k:v for k,v in d.items() if k!='reviewer'}))

def checked_review(m,d,a):
    sig=d['reviewer'];PC.wait(sig is not None,'independent actor coverage reviewer missing')
    want=cover_facts(m.project,d,a)
    need(isinstance(sig,dict) and set(sig)==set(SG.FORM)|{'sig'} and all(sig.get(k)==v for k,v in want.items() if k not in ('signer','key_id','event','time')),'independent actor coverage signature scope differs')
    need(not SG.counts({k:sig[k] for k in SG.FORM},sig['sig'],m.trust,'reviewer',m.ledger()),'coverage reviewer not current trusted')

def witness_shape(w):
    if w is None:return
    need(isinstance(w,dict) and set(w)=={'reference','observation'} and isinstance(w['reference'],dict) and w['reference'].get('kind')=='optical-actor-metric-surface-reference' and isinstance(w['observation'],dict),'metric depth capability not enrolled; cannot self-certify arbitrary witness')

def coverage(d,expected,shape):
    keys(d,'format request plan raster cel rate shot i layer expected_part_sha256 scope_sha256 support_runs source_basis reviewer'+(' independent_coverage_witness' if 'independent_coverage_witness' in d else ''),'actor coverage')
    witness_shape(d.get('independent_coverage_witness'))
    need(d['format']==COVER+'-1' and all(PC.same(d[k],v) for k,v in expected.items()),'coverage source/role/camera/frame scope differs')
    need(d['source_basis']=='INDEPENDENT_EXPECTED_SUPPORT','candidate alpha cannot establish expected support')
    return binary(d['support_runs'],shape)

def actor_measure(d,expected,support,actual,source,scope):
    keys(d,'format request raster cel coverage rate shot i layer scope_sha256 observed_alpha_known_runs near_runs far_runs observer metric_depth_witness','actor metric observation')
    need(d['format']==DEPTH+'-1' and all(PC.same(d[k],v) for k,v in expected.items()),'actor measurement source/role/camera/frame scope differs')
    known=binary(d['observed_alpha_known_runs'],support.shape);near=depth(d['near_runs'],support.shape);far=depth(d['far_runs'],support.shape)
    PC.wait(not np.any(actual[~known]),'candidate contains paint in actor region without an alpha observation')
    layer=dict(rgba=actual,support=support,alpha_known=known,near=near,far=far)
    # Strict shape, mask support, source and finite-depth contract. No source
    # pixels modifying the independently supplied expected support.
    receipt=O.actor_pin(d['layer'],source,scope,layer)
    witness_shape(d['metric_depth_witness'])
    return dict(layer=layer,receipt=receipt)

def require_source_scope(c,kind):
    """Validate typed parent metadata before any private source hash/read."""
    A=c.m.d['artifacts'];a=A[c.id];ids=[r['id'] for r in a['parents']]
    kinds=[A[i]['kind'] for i in ids]
    need(a['kind']==kind and len(ids)==len(set(ids)),'wrong/duplicate selected actor or occlusion evidence')
    if kind==KIND:
        core=('renderrequest',ER.KIND,EV.KIND);parts=('bloodshot-raster',COVER,DEPTH)
        need(all(kinds.count(k)==1 for k in core) and len({kinds.count(k) for k in parts})==1 and kinds.count('prop-layer-scope')<=1 and set(kinds)<=set(core+parts+('prop-layer-scope',)),'exact selected request/environment evidence/actor observations required')
    else:
        core=('renderrequest','bloodshot-raster','picture-plan' if kind==COVER else COVER)
        optional=('optical-metric-observation-intent','optical-metric-observation-request',ER.KIND,'optical-actor-metric-surface-reference')
        need(kind in (COVER,DEPTH) and all(kinds.count(k)==1 for k in core) and all(kinds.count(k)<=1 for k in optional) and kinds.count(optional[0])+kinds.count(optional[1])<=1 and set(kinds)<=set(core+optional),'exact selected actor measurement parents required')
    from studio import media_authority as MA
    from assets import historical_character_archive as HA
    from render import optical_metric_worker as OMW
    try:
        MA.active(kind,KIND,'production-optical-source-proof','supplied-background-frame-proof')
        HA.require_read_scope(c.m,c.project,c.id,OMW.WORKER,kind)
    except (MA.Refused,HA.Hold) as e:raise PC.Hold('independently signed current native optical actor/occlusion source read scope required') from e

def metric_input_kind(m,c,rec,pkg,intent):
    """Native exact derived request vs legacy supplied intent, no role mix."""
    from render import native_environment_package as NEP,optical_metric_worker as OMW
    if pkg and NEP.source_scope(m,c,next(iter(pkg))):
        need(len(intent)==1 and rec[next(iter(intent))][1]['kind']==OMW.REQUEST,'current native actor metric requires exact derived request')
    else:need(all(rec[j][1]['kind']==OMW.INTENT for j in intent),'foreign native metric request on legacy actor source')

def inputs(c):
    """Real current manifest input closure; role scopes use selected parents,
    never a caller-provided source file or guard-only data."""
    require_source_scope(c,KIND)
    from gateset import Ctx
    m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
    need(all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()) and a['kind']==KIND and p==Path(c.file).resolve(),'wrong/stale occlusion observation')
    selected=PC.noncode(a,rec);need(len(selected)==len(PC.selected(a)),'code must be guard-only')
    by={k:[i for i in selected if rec[i][1]['kind']==k] for k in ('renderrequest',ER.KIND,EV.KIND,'bloodshot-raster',COVER,DEPTH,'prop-layer-scope')}
    need(all(len(by[k])==1 for k in ('renderrequest',ER.KIND,EV.KIND)) and len(selected)==sum(map(len,by.values())),'exact selected request/environment evidence/actor observations required')
    need(len(by['bloodshot-raster'])==len(by[COVER])==len(by[DEPTH]),'one exact native actor raster/coverage/depth record per part')
    d=RPV.jd(rec,c.id);keys(d,'format request package environment_observation rate shot i actors authority'+(' prop_layers' if by['prop-layer-scope'] else ''),'occlusion observation')
    qid,pid,eid=(by[k][0] for k in ('renderrequest',ER.KIND,EV.KIND))
    need(d['format']==FORMAT and d['authority']=='INDEPENDENT_OCCLUSION_MEASUREMENT_ONLY' and
        d['request']==pin(rec[qid][1]) and d['package']==pin(rec[pid][1]) and d['environment_observation']==pin(rec[eid][1]),'foreign source/authority')
    need(d['rate'] in ('24','48','60') and type(d['i']) is int and d['i']>=0 and a.get('shot')==d['shot'] and a.get('frames')==[d['i'],d['i']],'wrong exact native observation clock')
    ev=RPV.jd(rec,eid)
    need(ev['package']==d['package'] and ev['request']==d['request'] and (ev['rate'],ev['shot'],ev['i'])==(d['rate'],d['shot'],d['i']),'environment observation from different native moment')
    ec=Ctx(c.root,c.project,rec[eid][0],m=m,id=eid)
    _,environment_holds=EV.inspect(ec)
    package_ctx=Ctx(c.root,c.project,rec[pid][0],m=m,id=pid)
    loaded=ER.load(package_ctx);q=loaded[3];need(q==RPV.jd(rec,qid),'foreign request in source package')
    environment,_=ER.expected_memory(package_ctx,loaded,d['rate'],d['shot'],d['i']);layout=loaded[4](d['rate'])
    F={k:RPV.jd(rec,q['inputs'][k]['id']) for k in RQ.ROLES};entries=W.native(q,F)
    expected={k[2]:v for k,v in entries.items() if k[0]==d['rate'] and (v['entry']['shot'],v['entry']['i'])==(d['shot'],d['i']) and v['layer']['kind']=='part'}
    rows=d['actors'];need(isinstance(rows,list) and {r.get('layer') for r in rows}==set(expected) and len(rows)==len(expected),'missing/foreign/duplicate native actor part')
    # Candidate raw source must independently be a current approved exact
    # production cel/return set, not a self-authored candidate raster.
    PC.approved(c,m,[qid,*by['bloodshot-raster']])
    seen={k:set() for k in ('bloodshot-raster',COVER,DEPTH)};specs=[];supports={};observations={};source_refs={}
    holds=list(environment_holds);scope=environment['target'];shape=(q['size'][1],q['size'][0]);within_stage={}
    for row in rows:
        keys(row,'layer raster coverage depth','actor layer observation');k=row['layer'];e=expected[k]
        for name,kind in [('raster','bloodshot-raster'),('coverage',COVER),('depth',DEPTH)]:
            j=row[name]['id'];need(j in by[kind] and j not in seen[kind] and row[name]==pin(rec[j][1]),'stale/foreign/duplicate actor evidence')
            seen[kind].add(j)
        ri,ci,di=(row[x]['id'] for x in ('raster','coverage','depth'));ra,ca,da=(rec[j][1] for j in (ri,ci,di))
        need(ra.get('draft') is False and set(rec[j][1]['kind'] for j in PC.noncode(ra,rec))=={'renderrequest',PC.CEL_KIND,PC.RETURN_KIND},'actor raster lacks exact production source pair')
        ss=W.derive_recipe(m,c,rec,PC.selected(ra),qid,q,F,within_stage);z=ss['recipe']['source'];source=z['cel']
        need(ss['id']==ri and ss['parents']==[pin(rec[j][1]) for j in PC.selected(ra)],'stale native actor raster recipe')
        matching=[u for u in ss['uses'] if (u['rate'],u['shot'],u['i'],u['layer'])==(d['rate'],d['shot'],d['i'],k)]
        need(len(matching)==1,'source raster from different native part or held exposure')
        src=RPV.decode_image(RPV.stable(rec,source['id'],P.MAX_PNG),q['size'],'raster')
        actual=RPV.decode_image(RPV.stable(rec,ri,P.MAX_PNG),q['size'],'raster')
        need(np.array_equal(actual,M.pixels(ss['recipe'],src,q['size'])),'actor raster differs from exact approved returned cel')
        actual=actual[:,:,[2,1,0,3]].copy()
        plan_id=q['inputs']['layerplan']['id']
        def base(a):
            p=set(PC.noncode(a,rec));intent={j for j in p if rec[j][1]['kind'] in ('optical-metric-observation-intent','optical-metric-observation-request')};pkg={j for j in p if rec[j][1]['kind']==ER.KIND};physical={j for j in p if rec[j][1]['kind']=='optical-actor-metric-surface-reference'};need(len(intent)<=1 and len(physical)<=1 and (not intent and not pkg and not physical or len(intent)==1 and pkg=={pid}),'duplicate/foreign metric intent receiver');metric_input_kind(m,c,rec,pkg,intent);return p-intent-pkg-physical
        need(base(ca)=={qid,ri,plan_id} and base(da)=={qid,ri,ci},'actor observation lacks exact selected native scope and separate coverage')
        need(all(b.get('shot')==d['shot'] and b.get('frames')==a['frames'] for b in (ca,da)),'actor evidence artifact scope differs')
        common=dict(request=d['request'],raster=row['raster'],cel=source,rate=d['rate'],shot=d['shot'],i=d['i'],layer=k,scope_sha256=B.digest(scope))
        cd=RPV.jd(rec,ci)
        cover_expected=dict(common,plan=pin(rec[plan_id][1]),expected_part_sha256=B.digest(e['part']))
        supports[k]=coverage(cd,cover_expected,shape);checked_review(m,cd,ra)
        dd=RPV.jd(rec,di)
        observations[k]=actor_measure(dd,dict(common,coverage=row['coverage']),supports[k],actual,source,scope)
        ob_clock=dict(shot=d['shot'],frame=e['entry']['n'],i=d['i'],fps=int(d['rate']))
        from render import optical_metric_proof as MP
        from studio import media_authority as MA
        try:
            from render import absent_actor_metric as AAM
            if AAM.absent_scope(e,F['movement']):
                refs=[j for z in (ca,da) for j in PC.selected(z) if rec[j][1]['kind']==MP.REFERENCE]
                AAM.source(m,c,rec,common,e,F['movement'])
                AAM.measurements(cd,dd,shape,refs)
                need(not np.any(actual),'approved source-absent raster contains nonzero RGBA')
            else:
                # Exact selected calibrated physical reference for both
                # independent expected support and observed metrics.
                for z,w in ((ca,cd.get('independent_coverage_witness')),(da,dd.get('metric_depth_witness'))):
                    PC.wait(w is not None,'independent calibrated actor observation unavailable')
                    need(w['reference']['id'] in PC.selected(z),'calibrated physical reference not exact selected input')
                need(cd['independent_coverage_witness']['reference']==dd['metric_depth_witness']['reference'],'coverage and depth refer to different calibrated posed surfaces')
                cm=dict(common,package=d['package'],plan=pin(rec[plan_id][1]),camera=pin(rec[q['inputs']['camera']['id']][1]))
                proof_camera=[x['matrix'] for x in F['camera']['samples'][d['shot']] if x['i']==d['i']];need(len(proof_camera)==1,'exact native camera missing')
                MP.actor_observation(m,c,rec,cd,dd,cm,scope,actual,shape,proof_camera[0],ob_clock,coverage_only=True)
                MP.actor_observation(m,c,rec,cd,dd,cm,scope,actual,shape,proof_camera[0],ob_clock)
        except (PC.Hold,MA.Refused) as ex:holds.append(k+': '+str(ex))
        specs.append(ss);source_refs[k]=dict(raster=row['raster'],coverage=row['coverage'],depth=row['depth'],recipe=ss['recipe_id'])
    need(all(seen[k]==set(by[k]) for k in seen),'unused selected actor evidence')
    required=O.native_required(d['request'],q,F,d['rate'],d['shot'],d['i'],specs,supports)
    result=O.frame(layout,d['shot'],d['i'],environment,scope,required,observations)
    geometry,expected_env=EV.expected(layout,d['shot'],d['i'],environment)
    from render import prop_layer_scope as PLS
    live_props=[r for r in layout.roles.values() if r['role']=='prop' and r['location']==layout.shotloc[d['shot']]['location']]
    if live_props or by['prop-layer-scope']:
        PC.wait(len(by['prop-layer-scope'])==1,'current exact native prop-layer scope and independent region/contact evidence required')
        psi=by['prop-layer-scope'][0];PC.approved(c,m,[psi])
        pd=RPV.jd(rec,psi);need(d['prop_layers']==pin(rec[psi][1]) and pd['request']==pin(rec[qid][1]),'foreign exact current prop layer work')
        fs=PLS.frame(pd,d['rate'],d['i']//layout.clock.export_step(int(d['rate'])),d['shot'],d['i'])
        need({u['object'] for u in fs['units']}=={r['id'] for r in live_props},'missing or foreign optical current prop roster')
        expected_faces=set(expected_env)-{EV.BACKGROUND}
        holds.extend(PLS.optical(fs,loaded[5],expected_faces,environment['prop_source_lineage']))
        # Actual rendered actor/prop contact still needs independent proof.
        if any(u['owner_state']['mode']=='attached' for u in fs['units']):
            holds.append('actual independently observed held prop contact/amodal region evidence still required')

    all_layers={**O.env_layers(geometry,expected_env),**{k:v['layer'] for k,v in observations.items()}}
    again=G.Manifest(m.path,project=m.project,trust=m.trust)
    need(G.closure(again,c.id,G.declared_paths(c))==rec,'occlusion ancestry changed')
    PC.approved(c,again,[qid,*by['bloodshot-raster']])
    ER.fresh(package_ctx,loaded[0],loaded[1])
    return result,all_layers,holds,dict(request=d['request'],package=d['package'],environment_observation=d['environment_observation'],actor_sources=source_refs,scope=scope,observation=pin(a))

def depth_passes(layers,result):
    """Exact rank-passes for the legacy integer alpha kernel, not a native
    fixed-role layer ledger. Per-pixel rank ownership is disjoint; opaque
    bottom required on every known display pixel. Unknown stays transparent."""
    ids=result['layer_ids'];known=result['display_known'];h,w=known.shape
    visible=np.stack([result['visible'][sid] for sid in ids]);n=visible.sum(axis=0)
    N=int(n.max());passes=[];owners=[]
    # All contributing depths are strictly ordered by the core. Rank 0 is
    # furthest contributing piece, then nearer layers. One pixel per rank.
    depth=np.stack([layers[sid]['near'] for sid in ids])
    for rank in range(N):
        rgba=np.zeros((h,w,4),np.uint8);owner=np.full((h,w),-1,np.int32)
        for j,sid in enumerate(ids):
            with np.errstate(invalid='ignore'):
                further=np.sum(visible&(depth>depth[j]),axis=0)
            sel=known&visible[j]&(further==rank)
            need(not np.any(sel&(owner>=0)),'ambiguous rank ownership')
            rgba[sel]=layers[sid]['rgba'][sel];owner[sel]=j
        passes.append(rgba);owners.append(owner)
    if N:
        need(np.all(passes[0][known,3]==255),'rank bottom not opaque')
        view=passes[0][:,:,:3].copy()
        for p in passes[1:]:view=L.over(view,p)
        need(np.array_equal(view[known],result['rgba'][known,:3]),'rank passes fail independent integer replay')
    else:need(not known.any(),'missing every known display pixel')
    return passes,owners

def recipe(c):
    """No staging or production authorization. A separate consumer gate must
    admit rank-pass lineage and verify actual independently measured masks
    and depths before the existing renderer may accept it."""
    result,layers,holds,source=inputs(c);passes,owners=depth_passes(layers,result)
    missing=[k for k,v in result['underlying_unknown'].items() if v.any()]
    overlap=[k for k,v in result['underlying_depth_overlap'].items() if v.any()]
    if missing:holds.append('individual source/alpha/depth unresolved '+str(missing[:4]))
    if overlap:holds.append('overlapping native depth intervals '+str(overlap[:4]))
    if result['ambiguous_or_unknown'].any():holds.append('visible display unresolved')
    if result['geometry_unknown'] or result['underlying_environment_unknown'].any():holds.append('underlying environment coverage unresolved')
    # Existing NRW/RPV ledger has fixed native part/background/set order. Do
    # not conceal project obligations by flattening into an opaque plate.
    holds.append('depth-rank source type not admitted by existing native raster/ledger provenance')
    return dict(format=RULES,lineage=source,layers=result['layer_ids'],display_known_sha256=V.digest(result['display_known']),
      rgba_sha256=V.digest(result['rgba']),passes=[dict(rank=i,rgba_sha256=V.digest(p),ownership_sha256=V.digest(o.astype('<i4'))) for i,(p,o) in enumerate(zip(passes,owners))],
      unresolved_pixels=int(result['ambiguous_or_unknown'].sum()),holds=holds,production_eligible=False,authority='MEMORY_DEPTH_PASSES_ONLY'),passes,owners

def export_passes(c):
    """Future stack handoff only after independent approved depth/alpha and
    source consumer proof. Current recipe's explicit holds make publication
    impossible. No old fixed-role/native raster ledger is fabricated."""
    d,passes,owners=recipe(c)
    PC.wait(not d['holds'] and d['unresolved_pixels']==0,'native depth/alpha/source or consumer proof unresolved; no stack export')
    return d,passes,owners

def gate(c):
    def f(rule,v,msg):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,unit='native-occlusion-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),
            units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,
            expected='exact native layer/registered source and independent coverage/depth observations; no inferred anatomy',
            evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='actual approved source raster and independent finite geometry',
                artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/native_occlusion_record.py',checker_version=RULES))
    try:
        r,ls,holds,_=inputs(c);depth_passes(ls,r)
        out=[f(RULE,'PASS','exact native source and depth-rank numeric replay; production depth separate')]
        if holds:out.append(f(HOLD,'NEEDS REVIEW','; '.join(holds)[:500]))
        return out
    except PC.Hold as e:return [f(HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [f(RULE,'FAIL',str(e)[:300])]

def support_gate(c,rule,expected_kind):
    """Individual typed measurement admission, never independent visual proof.
    Scope ties to exact raster/request/layer; aggregate derives actual world
    camera/expectation. Missing metric observer stays REVIEW."""
    def f(v,msg):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,unit='native-occlusion-frame',shot=a.get('shot') or 'all',frames=a.get('frames'),
            units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,
            expected='exact native measurement input plus independent enrolled observer',
            evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='actual selected native actor measurement inputs',
                artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/native_occlusion_record.py',checker_version=RULES))
    try:
        require_source_scope(c,expected_kind)
        m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id];kind=a['kind']
        need(kind==expected_kind and kind in (COVER,DEPTH) and p==Path(c.file).resolve() and all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()),'wrong/stale actor observation')
        selected=PC.noncode(a,rec);intent=[i for i in selected if rec[i][1]['kind'] in ('optical-metric-observation-intent','optical-metric-observation-request')];pkg=[i for i in selected if rec[i][1]['kind']==ER.KIND];physical=[i for i in selected if rec[i][1]['kind']=='optical-actor-metric-surface-reference'];need(len(selected)==len(PC.selected(a)) and len(intent)==len(pkg)<=1 and len(physical)<=len(intent) and len(selected)-len(intent)-len(pkg)-len(physical)==3,'exact selected actor measurement parents required')
        metric_input_kind(m,c,rec,pkg,intent)
        by={rec[i][1]['kind']:i for i in selected if i not in intent+pkg+physical}
        need(set(by)=={'renderrequest','bloodshot-raster','picture-plan' if kind==COVER else COVER},'foreign selected actor measurement role')
        qid,ri=by['renderrequest'],by['bloodshot-raster'];ra=rec[ri][1]
        PC.approved(c,m,[qid,ri]);q=RPV.jd(rec,qid);F={k:RPV.jd(rec,q['inputs'][k]['id']) for k in RQ.ROLES}
        d=RPV.jd(rec,c.id);need(d['format']==kind+'-1' and d['request']==pin(rec[qid][1]) and d['raster']==pin(ra) and d['rate'] in ('24','48','60') and a.get('shot')==d['shot'] and a.get('frames')==[d['i'],d['i']],'actor observation source clock differs')
        spec=W.derive_recipe(m,c,rec,PC.selected(ra),qid,q,F);need(spec['id']==ri and spec['recipe']['source']['kind']=='part' and d['cel']==spec['recipe']['source']['cel'],'foreign/stale actual actor raster')
        matched=[u for u in spec['uses'] if (u['rate'],u['shot'],u['i'],u['layer'])==(d['rate'],d['shot'],d['i'],d['layer'])]
        need(len(matched)==1,'wrong native actor layer use')
        common={k:d[k] for k in ('request','raster','cel','rate','shot','i','layer','scope_sha256')}
        need(PC.hx(d['scope_sha256']),'missing scope sha')
        shape=(q['size'][1],q['size'][0]);e=W.native(q,F)[d['rate'],matched[0]['n'],d['layer']]
        if kind==COVER:
            plan=by['picture-plan'];need(plan==q['inputs']['layerplan']['id'],'foreign actor picture plan')
            coverage(d,dict(common,plan=pin(rec[plan][1]),expected_part_sha256=B.digest(e['part'])),shape)
            checked_review(m,d,ra)
        else:
            ci=by[COVER];cd=RPV.jd(rec,ci);plan=q['inputs']['layerplan']['id']
            need(d['coverage']==pin(rec[ci][1]),'foreign actor coverage observation')
            support=coverage(cd,dict(common,plan=pin(rec[plan][1]),expected_part_sha256=B.digest(e['part'])),shape);checked_review(m,cd,ra)
            keys(d,'format request raster cel coverage rate shot i layer scope_sha256 observed_alpha_known_runs near_runs far_runs observer metric_depth_witness','actor metric observation')
            actual=RPV.decode_image(RPV.stable(rec,ri,P.MAX_PNG),q['size'],'raster')
            src=RPV.decode_image(RPV.stable(rec,d['cel']['id'],P.MAX_PNG),q['size'],'raster')
            need(np.array_equal(actual,M.pixels(spec['recipe'],src,q['size'])),'actual actor raster source changed')
            k=binary(d['observed_alpha_known_runs'],shape)
            PC.wait(not np.any(actual[~k]),'unobserved painted actor alpha')
            O.arrays(dict(rgba=actual[:,:,[2,1,0,3]],support=support,alpha_known=k,near=depth(d['near_runs'],shape),far=depth(d['far_runs'],shape)),shape)
            witness_shape(d['metric_depth_witness'])
        now=G.Manifest(m.path,project=m.project,trust=m.trust);need(G.closure(now,c.id,G.declared_paths(c))==rec,'actor observation changed')
        PC.approved(c,now,[qid,ri])
        # This is numeric input identity only. Separate independent-observer
        # gate and aggregate physical source gate are mandatory.
        return [f('PASS','exact actor numeric input scope; independent physical proof is separate')]
    except PC.Hold as e:return [f('NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [f('FAIL',str(e)[:300])]

def coverage_gate(c):
    return support_gate(c,COVER_RULE,COVER)

def depth_gate(c):
    return support_gate(c,DEPTH_RULE,DEPTH)

REGISTRY=[
 dict(id=RULE,token='RULE',family='render',department='compositing',purpose='exact native source and independently constrained actor/environment per-pixel depth ordering',
      applies_to=['character','environment','frame'],checker='render/native_occlusion_record.py:gate',
      inputs=[KIND,COVER,DEPTH,'bloodshot-raster','renderrequest',ER.KIND,EV.KIND],unit='native-occlusion-frame',
      tolerance='exact source, support and rank recipe pixel replay',tolerance_source='registered native actor recipe and finite environment depth intervals',
      severity='blocking',controls=['native_occlusion_record:test_declared_numeric','native_occlusion_record:test_distinct_rank_passes'],
      faults=['native_occlusion_record:test_candidate_self_support','native_occlusion_record:test_source_swap','native_occlusion_record:test_stale_scope']),
 dict(id=HOLD,token='HOLD',family='render',department='compositing',purpose='unknown individual source/alpha/metric depth and missing independent runtime observer never credited',
      applies_to=['character','environment','frame'],checker='render/native_occlusion_record.py:gate',
      inputs=[KIND,COVER,DEPTH],unit='native-occlusion-frame',tolerance='independent observer and complete source evidence mandatory',
      tolerance_source='approved current source and observer runtime capability',severity='blocking',
      controls=['native_occlusion_record:test_declared_numeric'],faults=['native_occlusion_record:test_alpha_unknown','native_occlusion_record:test_fake_depth_witness','native_occlusion_record:test_registered_missing','f_optical_native_environment_profile:test_actor_occlusion_source_fenced_before_hash_decode']),
 dict(id=COVER_RULE,token='COVER_RULE',family='render',department='compositing',purpose='separate exact native actor support input and current independent reviewer',
      applies_to=['character','frame'],checker='render/native_occlusion_record.py:coverage_gate',inputs=[COVER,'bloodshot-raster','picture-plan','renderrequest'],unit='native-occlusion-frame',
      tolerance='independent expected coverage exact native input scope; no self-certification',tolerance_source='registered source and independent reviewed geometry',
      severity='blocking',controls=['native_occlusion_record:test_declared_numeric'],faults=['native_occlusion_record:test_coverage_gate_missing','native_occlusion_record:test_candidate_self_support']),
 dict(id=DEPTH_RULE,token='DEPTH_RULE',family='render',department='compositing',purpose='separate exact native actor alpha and metric depth input, independent capability unresolved',
      applies_to=['character','frame'],checker='render/native_occlusion_record.py:depth_gate',inputs=[DEPTH,COVER,'bloodshot-raster','renderrequest'],unit='native-occlusion-frame',
      tolerance='current independent metric-depth and alpha evidence mandatory',tolerance_source='exact source raster and independent observer enrollment',
      severity='blocking',controls=['native_occlusion_record:test_declared_numeric'],faults=['native_occlusion_record:test_depth_gate_missing','native_occlusion_record:test_fake_depth_witness'])]
