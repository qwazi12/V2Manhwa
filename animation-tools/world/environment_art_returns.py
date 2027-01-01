"""Independent exact returned environment art observation and materialization.
No live provider call; actual decode/copy only future signed media scope.
Reviewer packet belongs to existing returned candidate pack (not late source
root); owner separately approves exact derived plate/prop bytes.
"""
from pathlib import Path
from types import SimpleNamespace
import re
from world import environment_art_jobs as EJ,background_plan as B,background_contracts as BC
from assets import design_dispatch as DD,design_returns as DR,historical_character_archive as HA
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL,background_observation as V
from motion import worker as W
from studio import media_authority as MA,role_output as RO
from studio.art_terminal_verifier import signed
from manifest import Manifest
WORKER='world/environment_art_returns.py'
OBS='environment-art-observation';PLATE='environment-plate-materialize';PROP='environment-prop-materialize';PROP_KIND='environment-prop-rgba'
MODES=(OBS,PLATE,PROP);RULES='environment-art-return-2'
PACKET='environment-art-observation-input-2';REVIEW='design-measurement-intake';REVIEW_RULE='design-measurement-intake-1';OWNER='environment-art-owner';OWNER_RULE=OWNER+'-1'
class Hold(ValueError):pass
def need(v,msg):
    if not v:raise ValueError(msg)
def wait(v,msg):
    if not v:raise Hold(msg)
def one(rec,s,k):return EJ.one(rec,s,k)
def data(rec,i):return CEL.read(rec[i][0])
def observation_path(id,job):return 'environment-observation-'+job+'.json'
def declaration(mode,id,job,use=None):
    need(mode in MODES and PC.AD.ident(id) and W.ishex(job),'exact environment returned role declaration')
    if mode==OBS:return dict(id=id,kind=OBS,path=observation_path(id,job))
    need(type(use) is dict and set(use)=={'rate','frame','i','shot','source_claims_sha256'} and use['rate'] in ('24','48','60') and type(use['i']) is int and use['i']>=0 and type(use['frame']) is int and use['frame']>=0 and W.ishex(use['source_claims_sha256']),'exact current environment native use')
    return dict(id=id,kind='plate' if mode==PLATE else PROP_KIND,path=('plate-' if mode==PLATE else 'prop-')+job+'-'+W.sha(W.canon(use))+'.png',shot=use['shot'],frames=[use['i'],use['i']],fps=int(use['rate']),frame=use['frame'],job=job,use=use)
def declaration_shape(mode,o):
    if mode==OBS:
        q=re.fullmatch(r'environment-observation-([a-f0-9]{64})\.json',o.get('path',''));need(q is not None and o==declaration(mode,o['id'],q.group(1)),'exact observation declaration')
    else:need(o==declaration(mode,o['id'],o['job'],o['use']),'wrong exact environment materialization declaration')
    return o
def evidence(packet):
    need(len(W.canon(packet))<=32*1024*1024,'bounded independent environment annotation')
    return [dict(rule=REVIEW,verdict='PASS',observed='Independent reviewer submitted source/geometry/actual environment artwork measurements; owner approval separate',packet=packet)]
def packet_scope(p,jobpin,packpin,jobs):
    need(type(p) is dict and set(p)=={'format','job_set','candidate_pack','observations'} and p['format']==PACKET and p['job_set']==jobpin and p['candidate_pack']==packpin,'foreign exact returned environment pack scope')
    rows=p['observations'];need(type(rows) is list and len(rows)==len(jobs),'incomplete per-environment-job independent observation roster')
    by={r['job']:r for r in rows};need(set(by)==set(jobs) and len(by)==len(rows),'duplicate/foreign observed environment job')
    for i,x in by.items():
        j=jobs[i];need(type(x) is dict and set(x)=={'job','raw','use','surface_runs','rgba_sha256','surface_rgba','source_refs','review','landmarks'} and x['source_refs']==j['guide']['source_refs'] and x['use'] in j['uses'] and W.ishex(x['rgba_sha256']),'exact environment source/native artwork observation differs')
        q=x['review'];need(type(q) is dict and set(q)=={'source_design','palette_and_light','actor_prop_free','visible_surface_ownership'} and all(v in ('OBSERVED_MATCH','UNKNOWN','MISMATCH') for v in q.values()),'wrong independent environment observation status')
        need('MISMATCH' not in q.values(),'independent source/art/material mismatch');wait('UNKNOWN' not in q.values(),'independent environment visual source review unresolved')
        from world import set_landmark_continuity as SLC
        SLC.check(j['guide'],x['landmarks'])
    return by
def signed_packet(m,rec,pack,jid,jobs):
    a=rec[pack][1];v=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');e=v['evidence']
    need(type(e) is list and len(e)==1 and 'packet' in e[0] and e==evidence(e[0]['packet']),'exact environment reviewer packet required')
    packet=e[0]['packet'];rows=packet_scope(packet,PC.pin(rec[jid][1]),PC.pin(a),jobs)
    return rows,dict(pack=PC.pin(a),event=v['event'],packet_sha256=W.sha(W.canon(packet)),reviewer_key_id=v['key_id'])
def isolated_rays(L,shot,i,prop=None):
    loc=L.shotloc[shot]['location'];g=L.geometry(loc,i)
    if prop is None:
        # Background art has no actor/prop silhouettes; front ties between
        # moving props cannot contaminate independent static-source proof.
        proxy=SimpleNamespace(shotloc=L.shotloc,cams=L.cams,w=L.w,h=L.h,locations=L.locations,geometry=lambda *_:{k:v for k,v in g.items() if v['role']!='prop'})
        return V.rays(proxy,shot,i)
    # Independent finite prop self-visibility only; no compositing against
    # other world/actor masks or inferred hidden surfaces.
    proxy=SimpleNamespace(shotloc=L.shotloc,cams=L.cams,w=L.w,h=L.h,locations={loc:{**L.locations[loc],'sky':None}},geometry=lambda *_:{k:v for k,v in g.items() if v['object']==prop})
    return V.rays(proxy,shot,i)
def visual_readback(j,o,rgba,L):
    import numpy as np
    guide=j['guide'];use=o['use'];w,h=guide['canvas'];need(rgba.dtype==np.uint8 and rgba.shape==(h,w,4) and W.sha(rgba.tobytes())==o['rgba_sha256'],'actual returned environment RGBA identity differs')
    prop=guide['prop']['id'] if guide['role']=='prop' else None;g=isolated_rays(L,use['shot'],use['i'],prop);labels=g['front'] if prop else g['labels']
    observed=V.unpack(o['surface_runs'],w*h,g['ids']).reshape(h,w);need(np.array_equal(labels,observed),'independent observed surface ownership differs from finite native source geometry')
    known=observed>=0;wait(not np.any(g['tie'] & known),'unresolved source depth tie')
    if prop:
        wait(np.any(known),'prop entirely offscreen/hidden; explicit no-paint contract required, no fake prop art')
        need(np.all(rgba[known,3]==255) and not np.any(rgba[~known]),'prop alpha/color outside exact isolated visible geometry')
    else:wait(np.all(known),'unknown background pixels; no guessed sky or coverage');need(np.all(rgba[:,:,3]==255),'background is not opaque actor/prop-free plate')
    ids={g['ids'][int(k)] for k in np.unique(observed[known])};v={}
    for sid in ids:
        mask=observed==g['ids'].index(sid);v[sid]=dict(pixels=int(mask.sum()),rgba_sha256=W.sha(np.ascontiguousarray(rgba[mask]).tobytes()))
    need(o['surface_rgba']==v,'actual independently observed per-surface pixel evidence differs')
    from world import set_landmark_continuity as SLC
    SLC.verify_pixels(guide,o.get('landmarks'),rgba,ids,observed,g['ids'])
    return sorted(ids)
def observation(m,c,rec,selected,guards,job):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];kinds=(DD.JOB_KIND,DR.PACK_KIND,DD.RAW_KIND,EJ.KIND)
    d={k:one(rec,ids,k) for k in kinds};need(set(ids)==set(d.values()),'exact environment returned candidate/work roles')
    PC.approved(c,m,[*selected,*guards]);ji=d[DD.JOB_KIND];pi=d[DR.PACK_KIND];ri=d[DD.RAW_KIND];wi=d[EJ.KIND]
    jobs=data(rec,ji);pack=data(rec,pi);work=data(rec,wi);by={j['id']:j for j in jobs['jobs']}
    need(jobs['authority']=='ENVIRONMENT_CANDIDATE_WORK_ORDER_ONLY' and jobs['work_order']==PC.pin(rec[wi][1]) and pack['job_set']==PC.pin(rec[ji][1]) and job in by,'cross-kind/noncurrent environment candidate pack')
    j=by[job];need(j['environment_art'] is True,'foreign environment candidate role')
    rows=[r for r in pack['items'] if r['job']==job];need(len(rows)==1 and rows[0]['raw']==PC.pin(rec[ri][1]),'returned raw not exact candidate pack role')
    obs,review=signed_packet(m,rec,pi,ji,by);o=obs[job];need(o['raw']==rows[0]['raw'],'review names another raw source')
    measured,raw=DR.measure_png(rec[ri][0],j);need(measured==rows[0]['measurement'],'actual independently registered candidate pixel measurement changed')
    import cv2,numpy as np
    rgba=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    if rgba.shape[2]==3:need(j['guide']['role']=='background','prop source lacks exact alpha');rgba=cv2.cvtColor(rgba,cv2.COLOR_BGR2RGBA)
    else:rgba=cv2.cvtColor(rgba,cv2.COLOR_BGRA2RGBA)
    inputs=work['inputs'];L,M,C,P=(data(rec,inputs[k]['id']) for k in ('background-layout','motion','camera','picture-plan'))
    R=B.Layout(M,L,P,C,B.MotionClock.from_motion(M),B.export_rate(int(o['use']['rate'])),*P['size'])
    surfaces=visual_readback(j,o,rgba,R)
    return dict(format=RULES,job_set=PC.pin(rec[ji][1]),candidate_pack=PC.pin(rec[pi][1]),raw=PC.pin(rec[ri][1]),work_orders=PC.pin(rec[wi][1]),job=job,guide=j['guide'],uses=j['uses'],observed_use=o['use'],observation=o,surface_ids=surfaces,review=review,authority='INDEPENDENT_REVIEWED_ENVIRONMENT_CANDIDATE_NOT_OWNER_APPROVED',production_release=False)
def current_review(m,rec,D):
    a=rec[D['candidate_pack']['id']][1];v=signed(m,a,REVIEW,REVIEW_RULE,'reviewer');e=v['evidence']
    need(PC.pin(a)==D['candidate_pack'] and len(e)==1 and 'packet' in e[0] and e==evidence(e[0]['packet']) and D['review']==dict(pack=PC.pin(a),event=v['event'],packet_sha256=W.sha(W.canon(e[0]['packet'])),reviewer_key_id=v['key_id']),'independent reviewer packet changed since environment observation')
    need(D.get('format')==RULES and e[0]['packet'].get('format')==PACKET,'legacy review cannot supply landmark-continuous source art')
    rows=[x for x in e[0]['packet']['observations'] if x.get('job')==D['job']]
    need(len(rows)==1 and rows[0]==D['observation'],'registered landmark observation differs from exact independently signed source row')
    from world import set_landmark_continuity as SLC
    SLC.check(D['guide'],D['observation'].get('landmarks'))
    return True
def materialized(m,c,rec,selected,guards,o,mode):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];oi=one(rec,ids,OBS);ri=one(rec,ids,DD.RAW_KIND)
    roles={k:one(rec,ids,k) for k in ('background-layout','motion','camera','picture-plan')}
    PC.approved(c,m,[*selected,*guards]);D=data(rec,oi);current_review(m,rec,D);need(D['raw']==PC.pin(rec[ri][1]) and D['job']==o['job'] and o['use'] in D['uses'],'foreign native materialization exact observed source/use')
    j='background' if mode==PLATE else 'prop';need(D['guide']['role']==j,'background/prop source role cannot be exchanged')
    work=data(rec,D['work_orders']['id']);need(all(work['inputs'][k]==PC.pin(rec[i][1]) for k,i in roles.items()),'changed independent materialization geometry')
    src={r['id'] for r in D['guide']['source_refs']};need(set(ids)=={oi,ri,*roles.values(),*src},'exact independent source evidence roles required')
    # Replayed current signed observation role + current source scope before
    # exact unchanged bytes are reused at another *identical guide* use.
    raw=CEL.RD.steady(rec[ri][0]);need(W.sha(raw)==D['raw']['sha256'],'actual independently observed candidate bytes changed')
    return raw,D
def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(approved_media is True and mode in MODES,'current signed actual source access/materialization required')
    MA.active(mode);declaration_shape(mode,declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    if mode==OBS:
        job=re.fullmatch(r'environment-observation-([a-f0-9]{64})\.json',declared['path']).group(1);raw=W.canon(observation(live,c,rec,selected,guards,job))+b'\n'
    else:raw,_=materialized(live,c,rec,selected,guards,declared,mode)
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'staged exact environment source changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output={**declared,'sha256':W.sha(raw)},provider_authorized=False,art_approved=False,production_release=False)
def producer(c,mode):
    try:return HA.require_read_scope(c.m,c.project,c.id,WORKER,mode)
    except HA.Hold as e:raise Hold('current exact signed environment source scope unavailable') from e
def native_asset(c):
    a=c.m.d['artifacts'][c.id];return any(c.m.d['artifacts'][p['id']]['kind']==OBS for p in a['parents'])
def gate(c):
    from world import supplied_background_adoption as SBA,supplied_background_projection as SBP
    a=c.m.d['artifacts'][c.id]
    if SBP.projected_plate(a,c.m.d['artifacts']):return SBP.plate_gate(c)
    if SBA.supplied_plate(a,c.m.d['artifacts']):return SBA.plate_gate(c)
    kind=a['kind'];mode={OBS:OBS,'plate':PLATE,PROP_KIND:PROP}[kind];rule='EAR-01' if mode==OBS else 'EAR-02'
    def row(v,why):return [dict(rule=rule,verdict=v,entity=c.id,shot=a.get('shot') or 'all',frames=a.get('frames'),unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=why,expected='actual source-bound independently reviewed environment raster, separate exact owner approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current actual returned bytes and independent visual/source geometry observation',checker=WORKER,checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
    try:
        if kind!=OBS and not native_asset(c):raise Hold('legacy environment asset has no current typed independent returned-art observation')
        o=producer(c,mode);declaration_shape(mode,o);MA.active(mode);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:r for i,r in full.items() if i!=c.id};s=PC.selected(a);g=PC.guarded(a)
        if mode==OBS:d=data(full,c.id);need(d==observation(m,c,rec,s,g,d['job']),'actual independently observed environment record differs')
        else:raw,D=materialized(m,c,rec,s,g,o,mode);need(a['shot']==o['shot'] and a['frames']==o['frames'] and c.file.read_bytes()==raw,'actual typed environment bytes/native scope differ')
        need(full==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'current environment source changed during replay')
        return row('PASS','actual independent current artifact scope; separate owner artwork approval required')
    except (Hold,PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit) as e:return row('FAIL',str(e)[:250])
def plate_gate(c):
    from world import supplied_background_adoption as SBA,supplied_background_projection as SBP
    if SBP.projected_plate(c.m.d['artifacts'][c.id],c.m.d['artifacts']):return SBP.plate_gate(c)
    if SBA.supplied_plate(c.m.d['artifacts'][c.id],c.m.d['artifacts']):return SBA.plate_gate(c)
    if native_asset(c):return gate(c)
    from studio import legacy_on_record as LEG
    return LEG.artifact(c)

CATALOG='environment-plate-catalog';CATALOG_RULE='environment-native-plate-catalog-1';NATIVE_OWNER='environment-native-owner-plate-1'
def catalog_declaration(id):
    need(PC.AD.ident(id),'exact native plate catalog ID')
    return dict(id=id,kind='background-plate-catalog',path=RO.scoped(id,'background-plate-catalog.json'))
def owner_evidence(unsigned,obs):
    """Unsigned exact owner approval request for current derived environment art."""
    return [dict(rule=OWNER,verdict='PASS',observed='Owner approved this exact independently reviewed environment artwork and guide scope',scope=dict(asset=unsigned['asset'],guide=unsigned,observation=obs))]
def plate_unsigned(rec,i,c,m):
    a=rec[i][1];need(a['kind']=='plate','wrong typed background artwork')
    try:o=HA.require_read_scope(m,c.project,i,WORKER,PLATE)
    except HA.Hold as e:raise Hold('current actual signed plate materialization source scope absent') from e
    declaration_shape(PLATE,o);s=PC.selected(a);oi=one(rec,s,OBS);D=data(rec,oi);current_review(m,rec,D);need(D['job']==o['job'] and o['use'] in D['uses'] and D['guide']['role']=='background' and a['sha256']==D['raw']['sha256'],'wrong independently reviewed plate source identity')
    ids={k:one(rec,s,t) for k,t in (('motion','motion'),('camera','camera'),('plan','picture-plan'),('layout','background-layout'))}
    parents={k:BC.G.pin(rec[j][1]) for k,j in ids.items()};g=D['guide'];u=o['use']
    row=dict(id=i,version=a['version'],asset=BC.G.pin(a),parents=parents,scene=g['scene'],location=g['location'],state=g['state']['id'],guide_shot=u['shot'],guide_i=u['i'],size=g['canvas'],surfaces=D['surface_ids'],role='background-only',actor_placeholders=False)
    return row,PC.pin(rec[oi][1]),D
def native_plate_row(rec,i,c,m):
    """Current exact signed owner manifest record, not invented detached B signatures."""
    from world import supplied_background_adoption as SBA,supplied_background_projection as SBP
    if SBP.projected_plate(rec[i][1],m.d['artifacts']):return SBP.plate_row(rec,i,c,m)
    if SBA.supplied_plate(rec[i][1],m.d['artifacts']):return SBA.plate_row(rec,i,c,m)
    row,op,D=plate_unsigned(rec,i,c,m);a=rec[i][1];v=signed(m,a,OWNER,OWNER_RULE,'owner');need(v['evidence']==owner_evidence(row,op) and v['key_id']!=D['review']['reviewer_key_id'],'current exact owner scope or reviewer independence differs')
    return {**row,'approval':dict(format=NATIVE_OWNER,artifact=PC.pin(a),owner_event=v['event'],reviewer_observation=op,evidence_sha256=W.sha(W.canon(v['evidence'])))}
def plate_evidence(rec,i,c,m):
    """Distinct supplied vs provider-return source evidence, unchanged use."""
    from world import supplied_background_adoption as SBA,supplied_background_projection as SBP
    if SBP.projected_plate(rec[i][1],m.d['artifacts']):return SBP.plate_unsigned(rec,i,c,m)
    if SBA.supplied_plate(rec[i][1],m.d['artifacts']):return SBA.plate_unsigned(rec,i,c,m)
    base,op,D=plate_unsigned(rec,i,c,m);o=HA.require_read_scope(m,c.project,i,WORKER,PLATE)
    return base,op,D,o['use']
def prop_unsigned(rec,i,c,m):
    a=rec[i][1];need(a['kind']==PROP_KIND,'wrong typed prop artwork')
    try:o=HA.require_read_scope(m,c.project,i,WORKER,PROP)
    except HA.Hold as e:raise Hold('current signed native prop source scope absent') from e
    declaration_shape(PROP,o);s=PC.selected(a);oi=one(rec,s,OBS);D=data(rec,oi);current_review(m,rec,D)
    need(D['job']==o['job'] and o['use'] in D['uses'] and D['guide']['role']=='prop' and a['sha256']==D['raw']['sha256'],'wrong independently reviewed prop source identity')
    ids={k:one(rec,s,t) for k,t in (('motion','motion'),('camera','camera'),('plan','picture-plan'),('layout','background-layout'))}
    row=dict(id=i,version=a['version'],asset=BC.G.pin(a),parents={k:BC.G.pin(rec[j][1]) for k,j in ids.items()},use=o['use'],scene=D['guide']['scene'],location=D['guide']['location'],state=D['guide']['state'],prop=D['guide']['prop'],surface_ids=D['surface_ids'],source_refs=D['guide']['source_refs'],role='independent-prop')
    return row,PC.pin(rec[oi][1]),D

def native_prop_row(rec,i,c,m):
    row,op,D=prop_unsigned(rec,i,c,m);a=rec[i][1]
    v=signed(m,a,OWNER,OWNER_RULE,'owner')
    need(v['evidence']==owner_evidence(row,op) and v['key_id']!=D['review']['reviewer_key_id'],'current exact prop owner scope or reviewer independence differs')
    return {**row,'approval':dict(format=NATIVE_OWNER,artifact=PC.pin(a),owner_event=v['event'],reviewer_observation=op,evidence_sha256=W.sha(W.canon(v['evidence'])))}

def catalog(m,c,rec,selected,guards):
    s=[i for i in selected if rec[i][1]['kind']!='code'];common={k:one(rec,s,t) for k,t in (('motion','motion'),('camera','camera'),('plan','picture-plan'),('layout','background-layout'))}
    plates=[i for i in s if rec[i][1]['kind']=='plate'];need(plates and set(s)=={*common.values(),*plates},'exact current native plate catalog selected role roster')
    PC.approved(c,m,[*selected,*guards]);rows=[]
    for i in plates:
        r=native_plate_row(rec,i,c,m)
        need(r['parents']=={k:BC.G.pin(rec[x][1]) for k,x in common.items()},'catalog mixes another exact camera/scene/layout')
        rows.append(r)
    need(len({(r['guide_shot'],r['guide_i'],r['location'],r['state']) for r in rows})==len(rows),'ambiguous duplicate exact background guide view')
    return dict(format=B.PLATES,plates=sorted(rows,key=lambda r:r['id']))
def catalog_stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'current signed native plate catalog read required');MA.active(CATALOG)
    need(RO.matches(declared,catalog_declaration(declared['id'])),'wrong exact native plate catalog declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=catalog(live,c,rec,selected,guards)
    CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);again=Manifest(live.path,project=live.project,trust=live.trust);need(catalog(again,c,rec,selected,guards)==d and W.sha(f.read_bytes())==W.sha(raw),'staged current owner plate catalog changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=CATALOG,output={**declared,'sha256':W.sha(raw)},provider_authorized=False,production_release=False)
def catalog_native(c,m,rec,a):
    """Only current native catalog exact producer; no generic legacy promotion."""
    try:HA.require_read_scope(m,c.project,a['id'],WORKER,CATALOG)
    except HA.Hold as e:raise Hold('current exact signed native plate catalog scope missing') from e
    want=catalog(m,c,rec,PC.selected(a),PC.guarded(a));need(data(rec,a['id'])==want,'native catalog differs from exact owner-approved rows')
    return {r['id']:r for r in want['plates']}
def catalog_visual_gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='EAR-03',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='complete independently reviewed exact same-view environment art, separate signed current owner approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='registered exact current independent visual/owner plate roster',checker=WORKER,checker_version=CATALOG_RULE,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        # Legacy catalog is not silently promoted by this route.
        from world import supplied_background_adoption as SBA,supplied_background_projection as SBP
        if not any(c.m.d['artifacts'][p['id']]['kind']=='plate' and any(c.m.d['artifacts'][r['id']]['kind'] in (OBS,SBA.ADOPT,SBP.OBS) for r in c.m.d['artifacts'][p['id']]['parents']) for p in a['parents']):raise Hold('legacy catalog has no current typed independent source artwork')
        HA.require_read_scope(c.m,c.project,c.id,WORKER,CATALOG);MA.active(CATALOG)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);catalog_native(c,m,rec,rec[c.id][1])
        return row('PASS','current exact independent source/visual reviews and distinct owner-approved same-view plate roster; no final shot quality claim')
    except (Hold,HA.Hold,PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',str(e)[:250])
    except (Exception,SystemExit) as e:return row('FAIL',str(e)[:250])

# Only actual data-level controls named here. No actual live/visual positive receipt exists yet.
REGISTRY=[{'id': 'EAR-01', 'family': 'world', 'department': 'background', 'purpose': 'independent signed returned-art scope and actual pixel proof', 'applies_to': ['studio'], 'checker': 'world/environment_art_returns.py:gate', 'inputs': ['background-layout', 'environment-art-work-orders', 'environment-art-observation', 'plate'], 'unit': 'artifact', 'tolerance': 'exact current registered source/geometry and independent scope; unresolved evidence blocks', 'tolerance_source': 'native background source contract', 'severity': 'blocking', 'controls': [], 'faults': ['f_environment_art_jobs:test_packet_scope','set_landmark_continuity:test_within_surface_painted_feature_slips','set_landmark_continuity:test_featureless_visible_object_hold','set_landmark_continuity:test_source_motion_offscreen_not_removed','set_landmark_continuity:test_patch_hash_exact_byte_contract']}, {'id': 'EAR-02', 'family': 'world', 'department': 'background', 'purpose': 'exact owner-scoped typed background/prop raster materialization', 'applies_to': ['studio'], 'checker': 'world/environment_art_returns.py:gate', 'inputs': ['background-layout', 'environment-art-work-orders', 'environment-art-observation', 'plate'], 'unit': 'artifact', 'tolerance': 'exact current registered source/geometry and independent scope; unresolved evidence blocks', 'tolerance_source': 'native background source contract', 'severity': 'blocking', 'controls': [], 'faults': ['f_environment_art_jobs:test_no_media_scope']}, {'id': 'EAR-03', 'family': 'world', 'department': 'background', 'purpose': 'current approved catalog art, independent review and exact current owner signatures', 'applies_to': ['studio'], 'checker': 'world/environment_art_returns.py:catalog_visual_gate', 'inputs': ['background-layout', 'environment-art-work-orders', 'environment-art-observation', 'plate'], 'unit': 'artifact', 'tolerance': 'exact current registered source/geometry and independent scope; unresolved evidence blocks', 'tolerance_source': 'native background source contract', 'severity': 'blocking', 'controls': [], 'faults': []}]
