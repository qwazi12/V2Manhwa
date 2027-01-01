"""Exact source-to-render-raster proof, not an art approval mechanism.

Supported derivations only:
  PART: exact decoded BGRA equality to the independently approved returned
  full-canvas cel for the native job; no resizing, warping, recolouring or
  newly painted matte is allowed.
  BACKGROUND: exact approved actor-free opaque plate at its own registered
  guide tick/shot. BGR->BGRA alpha 255 is the only permitted conversion.
AUXILIARY: exact separately approved ordinary finite same-view auxiliary
recipe and actual reviewed paint, independently replayed and copied unchanged.
Unsupported rank-crossing, moving/unknown surfaces, unknown source art and
legacy sole-request rasters remain HOLD; no implicit transparent placeholder.

The legacy native cel-return contract is diagnostic only. Production part
raster proof requires the distinct independently accepted production return
set and exact live terminal/cel/join authority. It never promotes a draft. The callback boundary is for tests only; production rechecks
live exact Manifest, its selected AND guard dependency closure, native
geometry, exact signed source approval and actual bytes. No drawing/render.
"""
import sys
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(R),str(R/'render'),str(R/'studio'),str(R/'finish')]
import proof_on_record as P
import request as RQ
from manifest import Manifest,dependency_refs
from finish import cel_on_record as CEL,cel_visual_review as CVR,production_cels as PC
from world import background_contracts as BGC,background_plan as BP

RULES='raster-provenance-4'
MAX_USES=150000
class Hold(ValueError):pass
def need(ok,msg):P.need(ok,'RPV-01',msg)
def exact(a,b):return P.exact(a,b)
def ids(a):return {x['id'] for x in a['parents']}
def pin(a):return {k:a[k] for k in ('id','kind','version','fp','sha256')}
def approved(m,policy,i):
    need(not RQ._approved(m,policy,'raster source',i),'source is not currently approved (draft/stale/missing/unsigned/failed source)')
def require_sources(a,expected):
    need(ids(a)==set(expected),'raster needs exact direct selected source parents; guard refs cannot supply art')
def canvas(arr,size,plate=False):
    W,H=size
    need(isinstance(arr,np.ndarray) and arr.dtype==np.uint8 and arr.ndim==3 and arr.shape[:2]==(H,W),'source raster has wrong dimensions/depth')
    if plate and arr.shape[2]==3:
        arr=np.concatenate((arr,np.full((H,W,1),255,np.uint8)),2)
    need(arr.shape==(H,W,4),'source needs full-canvas BGRA')
    return arr
def compare_pixels(actual,source,size,plate=False):
    actual=canvas(actual,size);source=canvas(source,size,plate)
    if plate:need(bool((source[:,:,3]==255).all()),'source plate is not opaque')
    # Both actual alpha and every visible colour must coincide. Hidden RGB
    # may legitimately be normalized while decoding an alpha-zero source.
    need(np.array_equal(actual[:,:,3],source[:,:,3]),'source/raster alpha mismatch; unapproved matte/empty paint')
    visible=source[:,:,3]>0
    need(np.array_equal(actual[:,:,:3][visible],source[:,:,:3][visible]),'raster visible pixels are not from the identified approved artwork')
    return P.sha(source.tobytes())

def part_use(layer,entry,ref,job,source,actual,size):
    """Pure exact source binding; no approval inferred from dictionaries."""
    a=entry['a'];p=entry['e'];s=entry['s'];i=entry['i'];rate=entry['rate'];n=entry['n'];shot=entry['shot']
    parts=[x for x in p['parts'] if x['layer']==layer['id']]
    need(len(parts)<=1,'duplicated expected part')
    e=parts[0] if parts else None
    expected=dict(actor=layer['actor'],side=layer['side'],part=layer['part'],layer=layer['id'],shot=shot,i=i,drawn_i=e['drawn_i'] if e else None,drawing=s['show'][layer['actor']],state=e['state'] if e else 'absent',expected=e,canvas=size)
    need(all(k in job and exact(job[k],v) for k,v in expected.items()),'returned cel job does not match native actor/side/part/shot/tick/held drawing/projection')
    need(dict(rate=rate,frame=n,i=i,shot=shot) in job['uses'],'returned cel not authored for this exact native export use')
    need(exact(ref.get('drawn_i'),expected['drawn_i']),'ledger drawn sample differs from job')
    need(job['disposition']==('TRANSPARENT_ONLY' if expected['state'] in ('out','absent') else 'PAINT_CANDIDATE'),'job disposition conflicts with actual visibility')
    visible=bool(np.any(canvas(source,size)[:,:,3]))
    if expected['state'] in ('out','absent'):need(not visible,'absent/out source has paint')
    if expected['state'] in ('visible','partial'):need(visible,'visible source is empty')
    return compare_pixels(actual,source,size)

def production_rows(rows,findings,jobset):
    """Normalize independently inspected PC returns, not renderer claims."""
    need(jobset.get('format')==PC.JOB_FORMAT and jobset.get('version')==PC.RULES,'wrong production job recipe')
    jobs={j['id']:j for j in jobset['jobs']}
    need(isinstance(rows,dict) and set(rows)==set(jobs),'incomplete production return roster')
    need(isinstance(findings,list) and findings and all(f.get('verdict')=='PASS' for f in findings),'production joins not independently clear')
    result=[]
    for jid,(j,a,measure,p) in rows.items():
        need(exact(j,jobs[jid]) and a['kind']==PC.CEL_KIND and a.get('draft') is False,'foreign or diagnostic returned cel')
        need(P.validhex(measure.get('decoded_bgra_sha256')),'missing independent decoded cel measurement')
        result.append(dict(job=jid,cel=pin(a),measurements=measure))
    return result

def plate_use(layer,entry,source,actual,plate,size):
    need(layer['kind']=='background','plate cannot substitute a prop/part/effect')
    if plate.get('guide_shot')!=entry['shot'] or type(plate.get('guide_i')) is not int or plate['guide_i']!=entry['i']:
        raise Hold('different guide tick or view needs independently approved plate reprojection, not a copied plate')
    need(plate.get('role')=='background-only' and plate.get('actor_placeholders') is False and exact(plate.get('size'),size),'plate is not exact actor-free scene canvas')
    return compare_pixels(actual,source,size,plate=True)
def one(a,records,kind):return P.one(kind,a,records)

def closure(m,start,project,repo):
    """Walk and confine all selected and guard ancestors before any verifier
    reads referenced files; role bindings themselves use selected only."""
    scope=P.source_paths(project,repo,m);seen={};active=set();root=Path(m.root).resolve()
    def visit(i):
        need(i not in active,'cycle in registered source lineage')
        if i in seen:return
        need(len(seen)<100000,'lineage budget exceeded')
        active.add(i);a=m.d['artifacts'][i];P.parents_current(m,i)
        path=P.confined(m.file(i),root,scope);seen[i]=(path,a)
        for p in dependency_refs(a):visit(p['id'])
        active.remove(i)
    visit(start);return seen
def stable(rec,i,cap=P.MAX_JSON):
    p,a=rec[i];raw=P.safe_bytes(p,cap);need(P.sha(raw)==a['sha256'],'registered source bytes stale: '+i);return raw
def jd(rec,i):return P.json_bytes(stable(rec,i))
def split_sources(q,rec,ledger):
    """Direct exact q and roster refs only, no path from content."""
    a=rec[ledger][1]
    qids=[p['id'] for p in a['parents'] if rec[p['id']][1]['kind']=='renderrequest']
    need(len(qids)==1,'ledger must have one exact selected renderrequest');qid=qids[0]
    need(q is None or exact(q,jd(rec,qid)),'foreign renderrequest')
    return qid,jd(rec,qid)

def plate_catalog(m,rec,cid,context):
    from gateset import Ctx
    c=Ctx(context.root,context.project,rec[cid][0],m=m,id=cid)
    # Verify complete live layout/catalog and exact signed owner approvals.
    F=BGC.catalog(c);need(F and all(f['verdict']!='FAIL' for f in F),'background catalog independent geometry/source gate failed')
    a=rec[cid][1];ids_,data=BGC.geometry(rec,a);lay=[p['id'] for p in a['parents'] if rec[p['id']][1]['kind']=='background-layout'];need(len(lay)==1,'exact layout source missing')
    lp,la=rec[lay[0]];L,parents=BGC.layout_data(rec,la,lp,ids_,data);parents['layout']=BGC.G.pin(la)
    approved(m,context.policy,cid)
    out={}
    for row in jd(rec,cid)['plates']:
        pid=row['asset']['id'];need(pid in ids(a) and row['asset']==BGC.G.pin(rec[pid][1]),'foreign or stale registered plate')
        sig=row['approval'];facts=BP.plate_facts(row)
        if isinstance(sig,dict) and sig.get('format') in ('environment-native-owner-plate-1','environment-supplied-owner-plate-1','environment-projected-owner-plate-1'):
            from world import environment_art_returns as ER
            need(row==ER.native_plate_row(rec,pid,context,m),'native plate owner Manifest observation changed')
        else:
            need(isinstance(sig,dict) and set(sig)==set(BP.CM.SG.FORM)|{'sig'} and all(BP.same(sig.get(k),v) for k,v in facts.items() if k not in ('signer','key_id','time','event')) and not BP.CM.signature_problem(sig,'owner',m.trust),'plate does not have current exact signed owner approval')
        out[pid]=row
    return out,ids_

class Context:
    def __init__(self,c,policy):self.root=c.root;self.project=c.project;self.policy=policy

def inspect(c,policy,*,reload=True,decoder=None,return_verifier=None,catalog_verifier=None):
    """Actual ledger gate. Tests use explicit callbacks and never return
    production authority; gate() itself has no testing knobs."""
    from gateset import Ctx
    current=lambda:Manifest(c.m.path,project=c.m.project,trust=c.m.trust) if reload else c.m
    m=current();A=m.d['artifacts'];a=A[c.id]
    if reload and decoder is None and return_verifier is None and catalog_verifier is None:
        from render import raster_source_evidence as NRS
        NRS.ledger_scope(m,c.project,c.id)
        rasters=[p['id'] for p in a['parents'] if A[p['id']]['kind']=='bloodshot-raster']
        PC.approved(c,m,rasters)
    if any(A.get(p['id'],{}).get('kind')=='bloodshot-raster' and any(A.get(q['id'],{}).get('kind')=='ordinary-auxiliary-paint' for q in A[p['id']]['parents']) for p in a['parents']):
        from studio import media_authority as MA
        from render import ordinary_auxiliary as OA
        MA.active(*OA.READ_MODES)
    rec=closure(m,c.id,c.project,c.root);a=rec[c.id][1]
    need(a['kind']=='bloodshotlayers','wrong artifact kind')
    L=jd(rec,c.id);qid,q=split_sources(None,rec,c.id)
    qrefs={q['inputs'][k]['id'] for k in RQ.ROLES}|{x['id'] for x in q['inputs']['designs']}
    need(qrefs<=ids(A[qid]),'request role not exact selected parent')
    need(not RQ.permitted(m,policy,qid),'source/request approval no longer stands')
    F={k:jd(rec,q['inputs'][k]['id']) for k in RQ.ROLES}
    from finish.semantic_raster_binding import Exposure
    semantic=Exposure(F['xsheet'])
    groups=P.native(q,F['movement'],F['xsheet'],F['layerplan'],L)
    parts=F['layerplan']['layers'];need([v['id'] for v in parts]==q['layers'],'foreign layer roster')
    used=set();approved_ids=set();read_ids=set();out=[];holds=[];returned={};cats={};context=Context(c,policy)
    decode=decoder or (lambda b,size,role:decode_image(b,size,role))
    for tick,entries in sorted(groups.items()):
        for e in entries:
            P.expected_order(q,F['xsheet'],F['layerplan'],e)
            by={v['id']:v for v in e['a']['layers']}
            for layer in parts:
                need(len(out)+len(holds)<MAX_USES,'layer proof budget exceeded')
                ref=by[layer['id']];rr=ref['raster'];rid=rr['id'];key=f"{e['rate']}:{e['n']}:{layer['id']}"
                need(rid in ids(a) and A[rid]['kind']=='bloodshot-raster' and A[rid]['sha256']==rr['sha256'],'foreign/stale ledger raster')
                used.add(rid);ra=A[rid]
                # Preserve truthful diagnosis, not a fake PASS on old rasters.
                if ids(ra)=={qid}:holds.append((key,'legacy sole-request raster has no approved source'));continue
                if layer['kind'] not in ('part','background') and {A[i]['kind'] for i in ids(ra)}!={'renderrequest','ordinary-auxiliary-recipe','ordinary-auxiliary-paint'}:
                    holds.append((key,'no approved exact typed ordinary auxiliary source proof'));continue
                try:
                    read_ids.add(rid);actual=decode(stable(rec,rid,P.MAX_PNG),q['size'],'raster')
                    if layer['kind']=='part':
                        rolek={A[i]['kind'] for i in ids(ra)}
                        prod=rolek=={'renderrequest',PC.CEL_KIND,PC.RETURN_KIND}
                        legacy=rolek=={'renderrequest','cel-candidate','cel-return-set'}
                        need(prod or legacy,'exact returned cel/return-set source pair required')
                        if legacy and return_verifier is None:raise Hold('legacy diagnostic cel cannot supply production raster')
                        cid=one(ra,m,PC.CEL_KIND if prod else 'cel-candidate');ret=one(ra,m,PC.RETURN_KIND if prod else 'cel-return-set');require_sources(ra,[qid,cid,ret])
                        approved(m,policy,cid);approved(m,policy,ret);approved_ids.update((cid,ret));read_ids.add(cid)
                        if ret not in returned:
                            rc=Ctx(c.root,c.project,rec[ret][0],m=m,id=ret)
                            jid=one(A[ret],m,PC.JOB_KIND if prod else 'cel-job-set');jobset=jd(rec,jid)
                            if prod:
                                if return_verifier is None:PC.approved(rc,m,[ret])
                                r,join=(return_verifier or PC.inspect_returns)(rc);rows=production_rows(r,join,jobset)
                            else:
                                rows,miss=return_verifier(rc);need(not miss,'returned job set incomplete')
                            for role,qr in [('motion','movement'),('camera','camera'),('xsheet','xsheet'),('plan','layerplan')]:
                                need(jobset['inputs'][role]==pin(A[q['inputs'][qr]['id']]),'returned job set from other native request inputs')
                            semantic.workorder(q,jobset)
                            returned[ret]=(rows,{j['id']:j for j in jobset['jobs']})
                        rows,jobs=returned[ret];matches=[x for x in rows if x['cel']==pin(A[cid])]
                        need(len(matches)==1,'current approved return set does not contain the exact unique raster')
                        j=jobs[matches[0]['job']];need(CVR.job_for(A[cid],dict(format=CEL.JOBS,jobs=list(jobs.values())))==j,'candidate native scope differs')
                        semantic.bind(j)
                        src=decode(stable(rec,cid,P.MAX_PNG),q['size'],'raster')
                        need(P.sha(src.tobytes())==matches[0]['measurements']['decoded_bgra_sha256'],'actual source differs from independent cel return measurement')
                        h=part_use(layer,e,ref,j,src,actual,q['size'])
                    elif layer['kind']=='background':
                        pid=one(ra,m,'plate');cat=one(ra,m,'background-plate-catalog');require_sources(ra,[qid,pid,cat]);approved(m,policy,pid);approved_ids.update((pid,cat));read_ids.add(pid)
                        if cat not in cats:cats[cat]=(catalog_verifier or plate_catalog)(m,rec,cat,context)
                        rows,inputs=cats[cat]
                        need(all(inputs[k]==q['inputs'][r]['id'] for k,r in [('motion','movement'),('camera','camera'),('plan','layerplan')]),'plate catalog from another native request')
                        need(pid in rows,'unapproved or foreign plate')
                        src=decode(stable(rec,pid,P.MAX_PNG),q['size'],'plate');h=plate_use(layer,e,src,actual,rows[pid],q['size'])
                    else:
                        from render import ordinary_auxiliary as OA
                        ri=one(ra,m,OA.RECIPE);pi=one(ra,m,OA.PAINT);require_sources(ra,[qid,ri,pi]);approved(m,policy,ri);approved(m,policy,pi);approved_ids.update((ri,pi));read_ids.add(pi)
                        need(set(PC.selected(A[pi]))=={qid,ri},'foreign actual auxiliary paint ancestry')
                        doc,measure,src=OA.paint_proof(c,m,rec,pi)
                        use=dict(rate=e['rate'],n=e['n'],i=e['i'],shot=e['shot'],layer=layer['id'],drawn_i=None)
                        need(doc['request']==pin(A[qid]) and doc['layer']==layer and use in doc['uses'],'actual typed auxiliary source belongs to another request/layer/tick')
                        OA.ledger_scope(doc,e,by,rec,parts)
                        need(np.array_equal(src,actual),'actual auxiliary raster differs from independently approved source paint')
                        h=measure['decoded_bgra_sha256']
                    out.append((key,h))
                except (Hold,PC.Hold) as x:holds.append((key,str(x)))
    need(ids(a)==used|{qid},'unused/foreign ledger selected parent')
    fresh=current();need(closure(fresh,c.id,c.project,c.root)==rec,'live provenance changed during proof')
    need(not RQ.permitted(fresh,policy,qid),'request permission changed')
    for i in approved_ids:approved(fresh,policy,i)
    for i in read_ids:stable(rec,i,P.MAX_PNG)
    for i in [c.id,qid,*qrefs]:stable(rec,i)
    # This is an inspection only; no production release with a test callback.
    return out,holds,(reload and decoder is None and return_verifier is None and catalog_verifier is None and isinstance(m,Manifest))

def decode_image(raw,size,role):
    if role=='raster':return P.decode_png(raw,size,'raster')
    # A plate may be RGB; the conversion adds exactly opaque alpha.
    import cv2
    W,H=size;need(len(raw)>=33 and raw[:8]==b'\x89PNG\r\n\x1a\n' and raw[12:16]==b'IHDR' and (int.from_bytes(raw[16:20],'big'),int.from_bytes(raw[20:24],'big'))==(W,H),'source plate is not exact PNG')
    return canvas(cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED),size,True)

def gate(c):
    import policy as PL
    a=c.m.d['artifacts'].get(c.id,{})
    def f(v,msg,units,missing):
        return dict(rule='RPV-01',verdict=v,shot='all',frames=None,entity=c.id,unit='native-layer-use',units=units,missing_units=missing,observed=msg,expected='exact live approved returned-art/plate provenance and deterministic visible pixel derivation; unsupported roles block',
                    evidence=dict(kind='measured' if v in ('PASS','FAIL') else 'declared',source='registered native source and independent actual pixel comparison',artifact=c.id,sha256=a.get('sha256'),version=a.get('version'),fingerprint=a.get('fp'),checker='render/raster_provenance.py',checker_version=RULES))
    try:
        out,holds,live=inspect(c,PL.POLICY)
        if holds or not live:return [f('NEEDS REVIEW',f'{len(out)} exact source uses, {len(holds)} unsupported/unproven: {holds[:4]}',[k for k,_ in out],[k for k,_ in holds] or ['live authority'])]
        return [f('PASS',f'{len(out)} exact registered approved source uses with matching decoded pixels',[k for k,_ in out],[])]
    except (Exception,SystemExit) as e:
        from studio import media_authority as MA
        from assets import historical_character_archive as HA
        return [f('NEEDS REVIEW' if isinstance(e,(MA.Refused,HA.Hold,PC.Hold)) else 'FAIL',str(e)[:500],[],[c.id])]

def candidate_gate(c):
    """Candidate route independently recomputes actual ledger source proof.
    Does not accept a renderer- or manifest-supplied aggregate PASS."""
    from gateset import Ctx
    import policy as PL
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        rec=closure(m,c.id,c.project,c.root);a=rec[c.id][1]
        need(a['kind']=='bloodshot-render-candidate','wrong candidate kind')
        lid=one(a,m,'bloodshotlayers');qid=one(a,m,'renderrequest')
        need(qid in ids(rec[lid][1]),'candidate ledger other request')
        f=gate(Ctx(c.root,c.project,rec[lid][0],m=m,id=lid))
        need(closure(Manifest(m.path,project=m.project,trust=m.trust),c.id,c.project,c.root)==rec,'candidate provenance changed during verification')
        for row in f:
            row['entity']=c.id
            row['evidence'].update(artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp'])
        return f
    except (Exception,SystemExit) as e:
        a=c.m.d['artifacts'].get(c.id,{})
        return [dict(rule='RPV-01',verdict='FAIL',entity=c.id,shot='all',frames=None,unit='native-layer-use',units=[],missing_units=[c.id],observed=str(e)[:500],expected='exact current candidate ledger provenance',evidence=dict(kind='measured',artifact=c.id,sha256=a.get('sha256'),fingerprint=a.get('fp'),version=a.get('version'),checker='render/raster_provenance.py',checker_version=RULES))]

REGISTRY=[dict(id='RPV-01',family='raster-source-provenance',purpose='exact approved source layer native use and actual visible RGBA equality',applies_to=['frame','layer','artifact'],inputs=['render-1','bloodshot-layer-assets-1','production-cel-returns-1','production-cel-jobs-1','background-plate-catalog'],unit='native-layer-use',tolerance='exact native scope, alpha, visible RGB',tolerance_source='native work order and approved same-view plate identity',department='render',severity='blocking',checker='render/raster_provenance.py',controls=['e5_raster_provenance:'+x for x in ('test_exact_part','test_exact_plate','test_hidden_colour','test_live_mock_bound_part','test_production_mock_exact_source_pair')],faults=['e5_raster_provenance:'+x for x in ('test_wrong_actor_side_part','test_wrong_pose_tick_rate','test_wrong_source_pixels','test_transparent_source','test_unapproved_matte','test_wrong_plate','test_guard_not_source','test_draft_rejected','test_stale_source_bytes','test_live_mock_bound_part_substitution','test_live_mock_sole_request_holds','test_production_mock_missing_join_acceptance_refuses','test_production_mock_foreign_source_refuses')])]
