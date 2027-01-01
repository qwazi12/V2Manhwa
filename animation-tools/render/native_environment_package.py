"""Derive a native environment surface package from current independently
observed and owner-approved exact returned artwork; no detached signature
translation, no media production, and no arbitrary private artwork inputs."""
from pathlib import Path
from world import environment_art_returns as A,background_plan as B,background_contracts as BC
from render import environment_recipe as E,environment_raster as ER,raster_provenance as RPV
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from assets import historical_character_archive as HA
from motion import worker as W
from studio import media_authority as MA,role_output as RO
from manifest import Manifest
MODE='native-environment-surface-package';WORKER='render/native_environment_package.py'
FORMAT='environment-surface-package-2';AUTH='CURRENT_MANIFEST_OWNER_AND_INDEPENDENT_ART_OBSERVATION_ONLY'
SOURCE_KINDS=('panel','data','character-sheet','asset-catalog','story-source')
need=PC.need
def declaration(id):return dict(id=id,kind=E.KIND,path=RO.scoped(id,'environment-surface-package.json'))
def source_scope(m,c,asset):
    a=m.d['artifacts'][asset]
    return any(m.d['artifacts'][p['id']]['kind']=='background-plate-catalog' and any(m.d['artifacts'][v['id']]['kind']=='plate' and any(m.d['artifacts'][k['id']]['kind'] in (A.OBS,'supplied-background-adoption','supplied-background-projection-observation') for k in m.d['artifacts'][v['id']]['parents']) for v in m.d['artifacts'][p['id']]['parents']) for p in a['parents'])
def require(c,m,asset):
    return HA.require_read_scope(m,c.project,asset,WORKER,MODE)
def row(c,m,rec,i,catalog,L,rate):
    a=rec[i][1];kind=a['kind'];s=PC.selected(a)
    # Require exact signed current owner and independent review from original
    # materialization; no raw old approval metadata becomes a new signature.
    if kind=='plate':
        approval=A.native_plate_row(rec,i,c,m);need(catalog[i]==approval,'plate catalog independent owner row changed')
        _,_,D,u=A.plate_evidence(rec,i,c,m)
    else:
        need(kind==A.PROP_KIND,'wrong native source art role');oi=A.one(rec,s,A.OBS);D=A.data(rec,oi)
        approval=A.native_prop_row(rec,i,c,m)
        o=HA.require_read_scope(m,c.project,i,A.WORKER,A.PROP);u=o['use']
    need(u['rate']==rate and u in D['uses'],'source exact native use changed')
    f=E.frame_record(L,u['shot'],u['i']);g,scope=ER.scope(L,f)
    obs=D['observation'];ids=D['surface_ids']
    # Observed source RLE uses string surface IDs. Geometry replay confirms
    # actual pixels later; no data-only call can establish visual truth.
    need(set(ids)<=set(g['ids']),'observed source surface differs from native world geometry')
    sky=ER.sky_binding(L,f)
    if kind=='plate':
        need(D['guide'].get('sky')==sky,'foreign independently reviewed sky guide/material/source')
    materials=ER.observation_materials(L,f,ids)
    return dict(asset=PC.pin(a),rate=rate,shot=u['shot'],i=u['i'],location=f['location'],state=f['state'],surface_ids=ids,runs=obs['surface_runs'],rgba_sha256=obs['rgba_sha256'],scope=scope,material_refs=materials,source_refs=D['guide']['source_refs'],review={'source_design':obs['review']['source_design'],'lighting_state':obs['review']['palette_and_light'],'actor_free':obs['review']['actor_prop_free'],'visible_surface_ownership':obs['review']['visible_surface_ownership']},reviewer=D['review'],owner=approval['approval'])
def derive(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];common={k:A.one(rec,ids,k) for k in ('renderrequest','background-layout','background-plate-catalog')}
    PC.approved(c,m,[*selected,*guards]);qid,lid,cid=(common[k] for k in ('renderrequest','background-layout','background-plate-catalog'))
    from policy import POLICY
    q=RPV.jd(rec,qid);cat,geo=RPV.plate_catalog(m,rec,cid,RPV.Context(c,POLICY))
    from world import supplied_background_adoption as SBA,supplied_background_projection as SBP
    need(set(cat) and all(v['approval']['format'] in (A.NATIVE_OWNER,SBA.PLATE_OWNER,SBP.PLATE_OWNER) for v in cat.values()),'native package cannot promote legacy plate row')
    need(lid in PC.selected(rec[cid][1]) and all(geo[k]==q['inputs'][v]['id'] for k,v in [('motion','movement'),('camera','camera'),('plan','layerplan')]),'foreign native request/catalog')
    data={k:RPV.jd(rec,i) for k,i in geo.items()};layout=RPV.jd(rec,lid);M,C,P=(data[k] for k in ('motion','camera','plan'))
    inputs={k:PC.pin(rec[i][1]) for k,i in common.items()};props=[i for i in ids if rec[i][1]['kind']==A.PROP_KIND]
    rows=[];sources={}
    for i in sorted([*cat,*props]):
        if i in cat:_,_,_,u=A.plate_evidence(rec,i,c,m)
        else:u=HA.require_read_scope(m,c.project,i,A.WORKER,A.PROP)['use']
        rate=u['rate'];need(rate in q['rates'],'foreign source art rate')
        L=B.Layout(M,layout,P,C,B.MotionClock.from_motion(M),B.export_rate(int(rate)),*P['size'])
        r=row(c,m,rec,i,cat,L,rate)
        for ref in r['source_refs']:
            j=ref['id'];need(j in rec and ref==PC.pin(rec[j][1]) and j in m._upstream(lid) and j in m._upstream(i) and rec[j][1]['kind'] in SOURCE_KINDS,'foreign/stale/guard-only source art lineage')
            sources[j]=ref
        rows.append(r)
    need(set(ids)=={*common.values(),*props,*sources} and sources,'missing/extra exact independent source material refs')
    need(len(rows)<=10000,'source package resource cap')
    return dict(format=FORMAT,inputs=inputs,observations=rows,authority=AUTH)
def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'signed native surface package source scope required');MA.active(MODE)
    need(RO.matches(declared,declaration(declared['id'])),'wrong native package declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards)
    CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(derive(live,c,rec,selected,guards)==d and W.sha(f.read_bytes())==W.sha(raw),'current native package changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=MODE,output={**declared,'sha256':W.sha(raw)},provider_authorized=False,production_release=False)
def replay(c,m,rec,a):
    require(c,m,a['id'])
    want=derive(m,c,rec,PC.selected(a),PC.guarded(a));need(CEL.read(rec[a['id']][0])==want,'current independently reviewed native surface package differs')
    return want['observations']
