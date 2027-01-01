"""Exact registered environment-recipe source adapter, memory only.
No promotion of draft BVO/BPP, no native raster publication or new media.
The renderer's current selected-pair provenance still excludes this type.
"""
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
import signer as SG
from finish import background_observation as V,production_cels as PC,background_projection_preflight as BP,background_raster as BR
from world import background_plan as B,background_gate as G,background_contracts as BC
from render import environment_raster as E,native_raster_worker as W,raster_provenance as RPV,proof_on_record as P,request as RQ
RULES='environment-surface-recipe-4'
KIND='environment-surface-package'
PROP_KIND='environment-prop-rgba'
FORMAT='environment-surface-package-1'
RULE='ENV-RECIPE-01';HOLD='ENV-RECIPE-02'
need=PC.need
keys=PC.keys
pin=PC.pin

def frame_record(L,shot,i):
    loc=L.shotloc[shot]['location'];g=L.geometry(loc,i);step=L.clock.export_step(L.fps)
    need(i%step==0 and i in L.cams[shot],'off-clock environment frame')
    return dict(frame=i//step,i=i,shot=shot,location=loc,state=L.state(loc,i),
        scheduled_pts=B.ratio(L.clock.time(i)),size=[L.w,L.h],camera_matrix=L.cams[shot][i][0].tolist(),
        surface_materials={sid:L.mat[sid] for sid in g},palette=L.locations[loc]['palette'],object_ledger=L.ledger(i),
        no_surface_objects=[o for o,r in L.roles.items() if r['location']==loc and not any(s['object']==o for s in L.surfaces.values())])

def roles(rec,a,*,native=False):
    direct=PC.noncode(a,rec)
    need(len(direct)==len(PC.selected(a)),'implementation code must be guard-only')
    result={k:[i for i in direct if rec[i][1]['kind']==k] for k in ('renderrequest','background-layout','background-plate-catalog',PROP_KIND,'panel','data','optical-metric-observation-intent',*(('character-sheet','asset-catalog','story-source') if native else ())) }
    need(all(len(result[k])==1 for k in ('renderrequest','background-layout','background-plate-catalog')),'exact selected request/layout/catalog required')
    need(len(direct)==sum(map(len,result.values())) and len(result['optical-metric-observation-intent'])<=1,'foreign selected package kind')
    need(result['panel'] or result['data'] or (native and (result['character-sheet'] or result['asset-catalog'] or result['story-source'])),'missing selected source evidence')
    need(all(rec[i][1].get('draft') is False for i in direct),'draft source cannot supply environment recipe')
    return result

def facts(project,row,asset,role):
    return SG.facts(action='observe-environment-surface',project=project,artifact=asset['id'],
        version=asset['version'],fingerprint=asset['fp'],sha256=asset['sha256'],shot=row['shot'],
        gate='environment-source-'+role,rule=RULE,rule_version=RULES,entity=asset['id'],
        unit='surface-observation',units=[row['shot'],str(row['i']),*row['surface_ids']],
        decision='PASS',evidence=B.digest({k:v for k,v in row.items() if k not in ('reviewer','owner')}))

def verify_signature(m,row,a,role):
    sig=row[role];PC.wait(sig is not None,'missing independent '+role+' surface evidence')
    expected=facts(m.project,row,a,role)
    need(isinstance(sig,dict) and set(sig)==set(SG.FORM)|{'sig'} and
         all(sig.get(k)==v for k,v in expected.items() if k not in ('signer','key_id','time','event')),
         'surface signature wrong exact source/geometry/content scope')
    from studio import source_review_identity as SRI
    return SRI.role(m,sig,role)

def typed_rows(doc,r,rec,catalog,source_allowed):
    keys(doc,'format inputs observations authority','surface package')
    need(doc['format']==FORMAT and doc['authority']=='INDEPENDENT_SOURCE_OBSERVATIONS_ONLY','invalid package authority; no self certification')
    want={k:pin(rec[r[k][0]][1]) for k in ('renderrequest','background-layout','background-plate-catalog')}
    need(PC.same(doc['inputs'],want),'package request/layout/catalog version mismatch')
    rows=doc['observations'];need(isinstance(rows,list) and 0<len(rows)<=10000,'missing/oversized observation roster')
    seen=set();src=set();source_roles=set(r['panel']+r['data'])
    for row in rows:
        keys(row,'asset rate shot i location state surface_ids runs rgba_sha256 scope material_refs source_refs review reviewer owner','surface observation')
        asset=row['asset'];need(isinstance(asset,dict) and asset.get('id') in rec,'unregistered observation art')
        j=asset['id'];a=rec[j][1]
        need(j not in seen and asset==pin(a),'duplicate or stale observed asset');seen.add(j)
        need(a.get('draft') is False and (j in catalog and a['kind']=='plate' or j in r[PROP_KIND] and a['kind']==PROP_KIND),'draft/foreign art role')
        need(row['rate'] in ('24','48','60') and isinstance(row['shot'],str) and type(row['i']) is int and row['i']>=0,'wrong source camera tick')
        ids=row['surface_ids'];need(isinstance(ids,list) and ids and all(isinstance(x,str) for x in ids) and ids==sorted(set(ids)),'missing/duplicate surface ids')
        need(PC.hx(row['rgba_sha256']) and isinstance(row['scope'],dict) and isinstance(row['material_refs'],dict) and set(row['material_refs'])==set(ids) and all(isinstance(v,str) and v for v in row['material_refs'].values()),'missing source material/pixel scope')
        review=row['review'];need(isinstance(review,dict) and set(review)=={'source_design','lighting_state','actor_free','visible_surface_ownership'} and
             all(v in ('OBSERVED_MATCH','UNKNOWN','MISMATCH') for v in review.values()),'unrecognized source review')
        need('MISMATCH' not in review.values(),'independent source/art mismatch')
        PC.wait('UNKNOWN' not in review.values(),'unknown observed source art')
        refs=row['source_refs'];need(isinstance(refs,list) and refs,'missing independent source refs')
        ids2=set()
        for ref in refs:
            k=ref.get('id');need(k in source_roles and k in source_allowed and ref==pin(rec[k][1]) and k not in ids2,'foreign/future/stale source reference')
            ids2.add(k);src.add(k)
        if a['kind']==PROP_KIND:
            need(a.get('shot')==row['shot'] and a.get('frames')==[row['i'],row['i']],'raw prop art native scope mismatch')
            need(({r['background-layout'][0]}|ids2)<=set(PC.selected(a)),'prop art lacks selected exact layout/source provenance')
    need(seen==set(catalog)|set(r[PROP_KIND]),'omitted/extra observed source art')
    need(src==source_roles,'unused/foreign selected source evidence')
    return rows

def observation_scope(L,f,row):
    # Compare exact finite and explicit infinite receiver identity before
    # reading/decoding any source art. No unknown sky material is credited.
    g,scope=E.scope(L,f)
    need(PC.same(scope,row['scope']) and row['location']==f['location'] and row['state']==f['state'],'source geometry/camera/state/sky changed')
    ids=row['surface_ids'];need(set(ids)<=set(g['ids']),'source claims foreign face')
    need(row['material_refs']==E.observation_materials(L,f,ids),'changed source material')
    return g

def decode_observation(L,f,row,rgba,kind):
    g=observation_scope(L,f,row);w,h=L.w,L.h;ids=row['surface_ids']
    need(rgba.shape==(h,w,4) and rgba.dtype==np.uint8 and V.digest(rgba)==row['rgba_sha256'],'source exact RGBA shape/hash mismatch')
    m=V.unpack(row['runs'],w*h,g['ids']).reshape(h,w);known=m>=0
    need(set(ids)=={g['ids'][j] for j in np.unique(m[known])},'observation run/surface roster differs')
    if kind=='plate':
        need(np.all(rgba[:,:,3]==255) and np.all(~known|((m==g['labels'])&~g['tie'])),'opaque background ownership differs')
        need(all(g['geometry'].get(sid,{}).get('role')!='prop' for sid in ids),'background observation embeds props')
        return (g,m,True),[]
    need(kind==PROP_KIND and np.all(rgba[known,3]==255) and not np.any(rgba[~known]),'prop source alpha/ownership differs')
    faces=[]
    for sid in ids:
        mask=m==g['ids'].index(sid);a=np.where(mask[:,:,None],rgba,0).astype(np.uint8)
        faces.append(dict(source_frame=f,surface=sid,rgba=a,mask=mask,receipt=E.observe(L,f,sid,a,mask)))
    return None,faces

def fresh(c,m,rec,include_package=False):
    again=G.Manifest(m.path,project=m.project,trust=m.trust)
    need(G.closure(again,c.id,G.declared_paths(c))==rec,'environment ancestry changed')
    a=rec[c.id][1];PC.approved(c,again,PC.selected(a)+PC.guarded(a)+([c.id] if include_package else []))

def load(c):
    """Read and independently verify current package; approve upstream before
    any source decode. No detached source maps or caller codec override."""
    from policy import POLICY
    from render import native_environment_package as NEP
    native=NEP.source_scope(c.m,c,c.id)
    if native:NEP.require(c,c.m,c.id)
    m=G.Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=G.closure(m,c.id,G.declared_paths(c));p,a=rec[c.id]
    need(all(c.m.d['artifacts'].get(i)==b for i,(_,b) in rec.items()),'stale manifest snapshot')
    need(a['kind']==KIND and a.get('draft') is False and Path(c.file).resolve()==p and a.get('frames') is None and a.get('shot') in (None,'all'),'exact non-draft whole-source package required')
    r=roles(rec,a,native=native);qid=r['renderrequest'][0];lid=r['background-layout'][0];cid=r['background-plate-catalog'][0]
    q=RPV.jd(rec,qid);PC.wait(not RQ.verify(m,POLICY,q),'native request not current approved')
    PC.approved(c,m,PC.selected(a)+PC.guarded(a))
    catalog,ids=RPV.plate_catalog(m,rec,cid,RPV.Context(c,POLICY))
    need(lid in PC.selected(rec[cid][1]) and all(ids[k]==q['inputs'][v]['id'] for k,v in [('motion','movement'),('camera','camera'),('plan','layerplan')]),'foreign request/layout/catalog')
    data={k:RPV.jd(rec,i) for k,i in ids.items()};lam=rec[lid][1]
    need(set(ids.values())<=set(PC.selected(lam)),'missing layout native selected ancestry')
    L0,_=BC.layout_data(rec,lam,rec[lid][0],ids,data);layout=RPV.jd(rec,lid)
    def layout_at(rate):
        need(rate in q['rates'],'foreign output/source rate')
        return B.Layout(data['motion'],layout,data['plan'],data['camera'],L0.clock,B.export_rate(int(rate)),L0.w,L0.h)
    allowed=set(G.closure(m,lid,G.declared_paths(c)))|set(G.closure(m,qid,G.declared_paths(c)))
    rows=NEP.replay(c,m,rec,a) if native else typed_rows(RPV.jd(rec,c.id),r,rec,catalog,allowed)
    background_obs={};back={};digests={};faces=[]
    need(L0.w*L0.h*len(rows)<=100_000_000,'source package pixel resource cap')
    for row in rows:
        j=row['asset']['id'];b=rec[j][1];kind=b['kind']
        if not native:
            reviewer=verify_signature(m,row,b,'reviewer');owner=verify_signature(m,row,b,'owner')
            from studio import source_review_identity as SRI
            SRI.apart(reviewer,owner)
        if kind=='plate':
            z=catalog[j]
            need((row['shot'],row['i'],row['location'],row['state']['id'])==(z['guide_shot'],z['guide_i'],z['location'],z['state']) and set(row['surface_ids'])<=set(z['surfaces']),'foreign source plate camera/surface')
            if not native:
                SRI.apart(reviewer,SRI.plate_owner(m,b,z))
        L=layout_at(row['rate']);sf=frame_record(L,row['shot'],row['i'])
        observation_scope(L,sf,row)
        raw=RPV.stable(rec,j,P.MAX_PNG);rgba=RPV.decode_image(raw,[L.w,L.h],'plate' if kind=='plate' else 'raster')[:,:,[2,1,0,3]].copy()
        ob,ff=decode_observation(L,sf,row,rgba,kind)
        if kind=='plate':background_obs[j]=ob;back[j]=rgba;digests[j]=V.digest(rgba[:,:,:3])
        else:faces.extend([dict(v,source_asset=pin(b),source_rate=row['rate']) for v in ff] if native else ff)
    fresh(c,m,rec)
    return m,rec,a,q,layout_at,rows,catalog,background_obs,back,digests,faces

def receipt(a,q,uses,out,rows):
    """Exact upstream proof/recipe shape; no existing production RPV consumer
    may treat this as a same-view copied plate or actor-independent prop order."""
    known=out['background_known'];missing=out['unknown_foreground'];tie=out['ambiguous']
    return dict(format=RULES,package=pin(a),request=q['id'],target=out['target'],uses=uses,
        source_observations=[x['asset'] for x in rows],background_known_sha256=V.digest(known),
        foreground_missing_sha256=V.digest(missing),ambiguity_sha256=V.digest(tie),
        prop_rgba_sha256={k:V.digest(v) for k,v in out['prop_rgba'].items()},background_rgba_sha256=V.digest(out['background_rgba']),projected_rgba_sha256=V.digest(out['rgba']),
        unknown_background=int((~known).sum()),unknown_foreground=int(missing.sum()),ambiguous=int(tie.sum()),no_surface_objects=out['no_surface_objects'],
        holds=['projection source pair not admitted by NRW/RPV','actor/prop depth overlap and native set layer proof unresolved']+[x['surface']+': '+x['reason'] for x in out.get('prop_source_holds',[]) if x['surface'] in out['prop_rgba'] and np.any(missing & (out['front_labels']==out['surface_ids'].index(x['surface']))) ],
        production_eligible=False,provider_authorized=False,authority='MEMORY_RECIPE_HANDOFF_ONLY')

def materialize(c,rate,shot,i):
    """Real data path, registered exact sources to numeric raster memory.
    Package itself must be approved. Existing production gates deliberately
    prevent this until the independent source/visual consumers are built."""
    loaded=load(c);m=loaded[0];PC.approved(c,m,[c.id])
    result=expected_memory(c,loaded,rate,shot,i)
    fresh(c,m,loaded[1],True)
    return result

def expected_memory(c,loaded,rate,shot,i):
    """Internal independent observation preparation only. Upstream verified
    by load(); no production standing, no output registration. Allows visual
    evidence to inspect the exact expected layer before package approval."""
    m,rec,a,q,layout_at,rows,cat,ob,back,digests,faces=loaded
    rate=str(rate);L=layout_at(rate);F={k:RPV.jd(rec,q['inputs'][k]['id']) for k in RQ.ROLES}
    entries=W.native(q,F)
    uses=[dict(rate=e['entry']['rate'],n=e['entry']['n'],i=i,shot=shot,layer=e['layer']['id'],drawn_i=None)
          for e in entries.values() if e['entry']['rate']==rate and (e['entry']['shot'],e['entry']['i'])==(shot,i) and e['layer']['kind']=='background']
    need(len(uses)==1,'exact requested native background layer use missing or repeated')
    f=frame_record(L,shot,i);mp=BP.registration(L,f,cat,ob)
    used={j for k,j in enumerate(mp['plate_ids']) if np.any(mp['which']==k)}
    # Source row may belong to another export rate. A source camera tick
    # can be reused only when the same native tick exists in this layout;
    # all geometric/observed content must be invariant except frame ordinal.
    applicable=[];prop_lineage={}
    for d in faces:
        sf=d['source_frame'];ss,si=sf['shot'],sf['i']
        native_asset=d.get('source_asset')
        if native_asset is not None:
            # Native approved moving prop art explicitly per-rate/view.
            if d['source_rate']!=rate or (ss,si)!=(shot,i):continue
            need(d['surface'] not in prop_lineage,'ambiguous exact same-view native prop face source')
            prop_lineage[d['surface']]=native_asset
            d={k:v for k,v in d.items() if k not in ('source_asset','source_rate')}
        if si%L.clock.export_step(L.fps) or si not in L.cams.get(ss,{}):continue
        current=frame_record(L,ss,si)
        need(PC.same({k:v for k,v in current.items() if k!='frame'},
                     {k:v for k,v in sf.items() if k!='frame'}),'source native frame differs between export rates')
        applicable.append(dict(d,source_frame=current,receipt=E.observe(L,current,d['surface'],d['rgba'],d['mask'])))
    out=E.frame(L,f,cat,ob,{j:back[j] for j in used},{j:digests[j] for j in used},applicable)
    bg=BR.compose_pixels(mp,BP.summary(L,f,cat,ob),{j:back[j] for j in used},{j:digests[j] for j in used})
    out['prop_source_lineage']={k:v for k,v in prop_lineage.items() if k in out['prop_rgba']}
    out['background_rgba']=bg['rgba']
    out['background_labels']=mp['geometry']['labels']
    out['background_depth']=mp['geometry']['depth']
    fresh(c,m,rec)
    return out,receipt(a,q,uses,out,rows)

def gate(c):
    def f(rule,v,msg):
        a=c.m.d['artifacts'][c.id]
        return dict(rule=rule,verdict=v,entity=c.id,unit='artifact',shot=a.get('shot') or 'all',frames=a.get('frames'),
            units=[c.id] if v=='PASS' else [],missing=[] if v=='PASS' else [c.id],observed=msg,
            expected='exact current native source package and independent owner/reviewer',
            evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='selected native ancestry and independently signed observed source',
            artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='render/environment_recipe.py',checker_version=RULES))
    try:
        load(c)
        return [f(RULE,'PASS','exact signed source and decoded surface package; separate visual source gate mandatory')]
    except PC.Hold as e:return [f(HOLD,'NEEDS REVIEW',str(e))]
    except (Exception,SystemExit) as e:return [f(RULE,'FAIL',str(e)[:300])]

REGISTRY=[dict(id=RULE,token='RULE',family='world',department='background',purpose='exact selected environment source art and native projection handoff',
 applies_to=['studio','environment'],checker='render/environment_recipe.py:gate',inputs=[KIND,PROP_KIND,'renderrequest','background-layout','background-plate-catalog','plate'],
 unit='artifact',tolerance='exact current source pins and independently signed decoded ownership',
 tolerance_source='registered native geometry/source roster and exact source RGB/alpha observation',
 severity='blocking',controls=['environment_recipe:test_control'],faults=['environment_recipe:test_foreign_source','environment_recipe:test_manifest_refusal','environment_recipe:test_alpha_contamination','environment_recipe:test_two_native_sky_material_scopes']),
 dict(id=HOLD,token='HOLD',family='world',department='background',purpose='unobserved source art and independent production visual/depth remain held',
 applies_to=['studio','environment'],checker='render/environment_recipe.py:gate',inputs=[KIND,PROP_KIND],unit='artifact',tolerance='independent source/visual evidence mandatory',
 tolerance_source='current registered source and independent capability',severity='blocking',controls=['environment_recipe:test_unknown_review'],faults=['environment_recipe:test_signature_required','source_review_identity:test_second_owner_not_reviewer','source_review_identity:test_alias_same_key','source_review_identity:test_wrong_source_scope'])]
