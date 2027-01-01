"""Independently observed current C2/C3 geometry from transferred historical
candidates. No provider provenance or previous approval is manufactured.

Actual per-role source annotations and decoded existing pixels are checked,
then existing C2/C3 pure geometry constructors run on a temporary shape adapter
only. Their persistent input pins name the actual historical source/work order,
not fictitious provider jobs or returns. Existing reviewer and owner gates
remain mandatory. Future signed media read stages only.
"""
import copy,re
from pathlib import Path
from assets import historical_character_archive as HCA,historical_character_readoption as HCR,design_adoption as DA,design_returns as DR,design_dispatch as DD,component_catalog as CC,component_jobs as CJ
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import media_authority as MA,role_output as RO
from studio.art_terminal_verifier import signed
from manifest import Manifest
GEOM='historical-current-component-geometry';GEOM_RULE=CJ.HISTORICAL_FORMAT
IND='historical-character-asset-observation';IND_RULE='historical-character-asset-observation-1'
C2_MODE='historical-character-c2-observation';C3_MODE='historical-character-c3-observation'
C2_RECIPE_MODE='historical-character-c2-recipe';C3_RECIPE_MODE='historical-character-c3-recipe'
MODES=(GEOM,IND,C2_MODE,C3_MODE,C2_RECIPE_MODE,C3_RECIPE_MODE)
INPUT='historical-character-role-observation-input-1';GLOBAL='historical-character-global-observation-input-1'
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)

def declaration(mode,id,item=None):
    need(mode in MODES and DA.plain(id),'exact historical observation output')
    if mode==GEOM:return dict(id=id,kind=GEOM,path=RO.scoped(id,'historical-current-component-geometry.json'))
    if mode==IND:
        need(W.ishex(item),'exact observed role job');return dict(id=id,kind=IND,path='historical-observation-'+item+'.json')
    k,n={C2_MODE:(DA.OBS_KIND,'character-design-observation.json'),C3_MODE:(CC.OBS_KIND,'component-art-observation.json'),C2_RECIPE_MODE:(DA.RECIPE_KIND,'character-sheet-recipe.json'),C3_RECIPE_MODE:(CC.RECIPE_KIND,'component-catalog-recipe.json')}[mode]
    return dict(id=id,kind=k,path=RO.scoped(id,n))

def job(WO,candidate):
    hits=[x for x in WO['jobs'] if x['candidate']==candidate];need(len(hits)==1 and WO['format']==HCR.RULES and not WO['art_approved'] and not WO['production_release'] and not WO['missing_current_roles'],'exact current complete historical re-adoption work order required')
    x=hits[0];need(x['job']==W.sha(W.canon({k:v for k,v in x.items() if k!='job'})) and x['independent_review_required'] is True and x['prior_measurements_accepted'] is False,'wrong current individual observation obligation')
    return x

def input_shape(WO,wp,x,raw,component=None):
    need(type(raw) is dict and set(raw)=={'format','work_orders','job','candidate','canvas','role_observation','extra_landmarks','component_job_set'} and raw['format']==INPUT and raw['work_orders']==wp and raw['job']==x['job'] and raw['candidate']==x['candidate'],'different current observation job/candidate bytes')
    canvas=raw['canvas'];need(type(canvas) is list and len(canvas)==2 and all(type(n) is int and 1<=n<=4096 for n in canvas),'explicit exact canvas required')
    o=raw['role_observation'];role=x['role'];need(type(o) is dict and o.get('role')==role['role'] and o.get('raw')==x['candidate'],'foreign observed role or bytes')
    extra=raw['extra_landmarks'];need(type(extra) is dict,'exact independent supplemental landmarks required')
    if role['kind']=='design-view-materialized':
        need(component is None and raw['component_job_set'] is None and o.get('job')==x['job'],'C2 observation must not borrow component job geometry')
        # Source region citations belong to current source design job.
        DA.regions(o,dict(source_spans=x['current_source_spans']))
        base={'role','job','raw','sources','inferred','reason'}
        fields={'design_landmarks','view_landmarks','yaw'} if role['role'].startswith('turnaround:') else {'landmarks','pose'} if role['role'].startswith('hand:') else set()
        need(set(o)==base|fields and type(o['inferred']) is bool and type(o['reason']) is str and o['reason'].strip(),'malformed current role observation')
        if role['role'].startswith('turnaround:'):
            v=role['role'].split(':')[1];need(v in DA.SH.VIEWS and set(o['view_landmarks'])==set(DA.SH.VIEW_JOINTS) and type(o['yaw']) in (int,float) and DA.SH.YAW[v](o['yaw']) and not DA.PV.landmark_problems(o['design_landmarks'],canvas,v=='front'),'missing/wrong actual directional landmarks')
        elif role['role'].startswith('hand:'):need(set(o['landmarks'])==set(DA.SH.HAND_MARKS) and type(o['pose']) is str and o['pose'].strip(),'missing explicit current all-digit hand landmarks')
        if role['role'].startswith('foot:'):need(set(extra)=={'ankle','heel','toe'},'independent foot landmark set absent')
        elif role['role'].startswith('expression:'):need(set(extra)=={'left_eye','right_eye','mouth_center'},'independent expression facial landmarks absent')
        else:need(not extra,'unexpected supplemental view role')
    else:
        need(role['kind']=='component-materialized' and component is not None and raw['component_job_set']==component[0] and not extra,'C3 actual current component work order required')
        need(set(o)=={'job','raw','role','side','view','decoded_pixel_sha256','anchor_xy','reason','source_roles'} and W.ishex(o['decoded_pixel_sha256']) and type(o['reason']) is str and len(o['reason'].strip())>=8,'wrong exact current component observation fields')
        j=component[1];need(j['role']==role['role'] and j['side']==role['side'] and j['view']==role['view'] and j['canvas']==canvas and o.get('job')==j['id'] and o.get('side')==j['side'] and o.get('view')==j['view'] and o.get('source_roles')==j['component']['source_roles'],'historical component not exact current geometry/side/view/source role')
    need(len({tuple(p) for p in extra.values() if type(p) is list})==len(extra),'duplicate supplemental landmark points')
    pts=[*o.get('view_landmarks',{}).values(),*o.get('landmarks',{}).values(),*extra.values()]
    if role['kind']=='component-materialized':pts+=[o.get('anchor_xy')]
    need(all(DA.point(p,*canvas) for p in pts),'measured landmark outside exact candidate canvas')
    return o,pts

def actual_pixels(p,canvas,pts,kind,o):
    """Actual existing image readback only. Called after signed stage scopes;
    never use a caller-supplied decoder or claimed candidate measurement."""
    import cv2,numpy as np
    measure,raw=DR.measure_png(p,dict(canvas=canvas));a=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
    mask=a[:,:,3]>=128 if a.shape[2]==4 else DA.PV.measure(a)[0]['mask']
    for point in pts:
        x,y=map(lambda v:int(round(v)),point)
        need(0<=x<a.shape[1] and 0<=y<a.shape[0] and np.any(mask[max(y-3,0):y+4,max(x-3,0):x+4]),'fresh observed landmark not on actual candidate paint')
    if kind=='component-materialized':
        x,y=map(round,o['anchor_xy']);need(measure['channels']==4 and int(a[y,x,3])>=128 and o['decoded_pixel_sha256']==measure['decoded_pixel_sha256'],'actual component alpha/decoded identity/anchor mismatch')
    return measure

def individual(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];wi=DA._role(rec,ids,HCR.KIND);ci=DA._role(rec,ids,HCA.CANDIDATE);si=DA._role(rec,ids,'chapter-source-record');ii=DA._role(rec,ids,'data')
    need(all(DA.approved_live(m,i,g) for i,g in ((wi,'historical-readoption-jobs'),(ci,'historical-candidate'),(si,'source-context'))),'current historical/source candidate witnesses missing')
    PC.approved(c,m,[*selected,*guards]);WO=DA._read(rec,wi);wp=PC.pin(rec[wi][1]);cp=PC.pin(rec[ci][1]);x=job(WO,cp)
    need(WO['current_source']==PC.pin(rec[si][1]) and ci in m._upstream(wi) and si in m._upstream(wi),'foreign current source/candidate work order')
    raw=DA._read(rec,ii);need(not rec[ii][1]['draft'] and not rec[ii][1]['parents'] and not rec[ii][1].get('guard_parents'),'independent submitted observation input must be exact owner-authorized data root')
    component=None
    if x['role']['kind']=='component-materialized':
        ji=DA._role(rec,ids,GEOM);sh=DA._role(rec,ids,'character-sheet');sk=DA._role(rec,ids,'skeleton')
        need(set(ids)=={wi,ci,si,ii,ji,sh,sk} and all(DA.approved_live(m,i,g) for i,g in ((ji,'historical-component-geometry'),(sh,'character-sheet'),(sk,'skeleton'))),'actual current C2/rig/component obligations missing')
        J=DA._read(rec,ji);b=J['component_basis'];need(b['sheet']==PC.pin(rec[sh][1]) and b['skeleton']==PC.pin(rec[sk][1]) and b['source_record']==PC.pin(rec[si][1]) and b['state']==WO['state'],'component work order current C2/state/source mismatch')
        role=x['role'];hits=[j for j in J['jobs'] if (j['role'],j['side'],j['view'])==(role['role'],role['side'],role['view']) and j['subject']['canonical_entity']==WO['entity']]
        need(len(hits)==1,'no unique exact current component obligation');component=(PC.pin(rec[ji][1]),hits[0])
    else:need(set(ids)=={wi,ci,si,ii},'extra C2 individual observation role')
    o,pts=input_shape(WO,wp,x,raw,component)
    measure=actual_pixels(rec[ci][0],raw['canvas'],pts,x['role']['kind'],o);need(measure['sha256']==cp['sha256'],'observed candidate bytes changed')
    if component is None:DA.actual_sources(m,rec,si,dict(roles=[o],palette_samples=[]))
    return dict(format=IND_RULE,work_orders=wp,source=PC.pin(rec[si][1]),job=x['job'],candidate=cp,submission=PC.pin(rec[ii][1]),role=x['role'],observation=o,extra_landmarks=raw['extra_landmarks'],measurement=measure,component_job_set=raw['component_job_set'],authority='CURRENT_ACTUAL_PIXEL_SOURCE_MEASUREMENT_ONLY_REVIEW_SEPARATE',art_approved=False,production_release=False)

def individual_rows(m,rec,ids,WO,wp,kind):
    expected={x['job']:x for x in WO['jobs'] if x['role']['kind']==kind};got={}
    for i in ids:
        d=DA._read(rec,i);x=expected.get(d.get('job'));need(x is not None and d['job'] not in got and d['format']==IND_RULE and d['work_orders']==wp and d['candidate']==x['candidate'] and d['role']==x['role'] and d['source']==WO['current_source'] and DA.approved_live(m,i,'historical-observation-data'),'foreign, missing or stale current per-role observation')
        need(x['candidate']['id'] in m._upstream(i) and wp['id'] in m._upstream(i) and d['measurement']['sha256']==x['candidate']['sha256'],'per-role actual candidate measurement not current selected lineage')
        got[d['job']]=(d,x)
    need(set(got)==set(expected),'complete exact individually observed historical role roster required')
    return [got[k] for k in sorted(got)]

def c2_shape(WO,wp,global_observed,rows,asof):
    need(type(global_observed) is dict and set(global_observed)=={'format','work_orders','version','level','calibration','geometry','palette_samples'} and global_observed['format']==GLOBAL and global_observed['work_orders']==wp,'exact current independently submitted global C2 measurement required')
    pack_pin=WO['archive'];obs=dict(format=DA.OBS,pack=pack_pin,job_set=wp,canonical_entity=WO['entity'],state=WO['state'],actor=WO['actor'],roles=[d['observation'] for d,_ in rows],**{k:global_observed[k] for k in ('version','level','calibration','geometry','palette_samples')})
    # Ephemeral shape adapter only: no persisted provider records or claimed
    # terminal/charge authority. Raw pins remain actual historical candidate.
    jobs={'jobs':[]};pack={'format':DR.PACK_FORMAT,'art_approved':False,'production_release':False,'items':[]}
    for d,x in rows:
        subj={'kind':'character','canonical_entity':WO['entity'],'actor':WO['actor']};j=dict(id=x['job'],subject=subj,role=x['role']['role'],state=WO['state'],source_spans=x['current_source_spans']);jobs['jobs'].append(j)
        pack['items'].append(dict(job=j['id'],subject=subj,role=j['role'],state=j['state'],raw=x['candidate'],measurement=d['measurement']))
    recipe=DA.recipe(obs,pack,jobs,asof);return obs,recipe

def c2_aggregate(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];wi=DA._role(rec,ids,HCR.KIND);si=DA._role(rec,ids,'chapter-source-record');gi=DA._role(rec,ids,'data');obsids=[i for i in ids if rec[i][1]['kind']==IND]
    need(set(ids)=={wi,si,gi,*obsids} and obsids and DA.approved_live(m,wi,'historical-readoption-jobs') and DA.approved_live(m,si,'source-context'),'current exact C2 observation inputs missing')
    PC.approved(c,m,[*selected,*guards]);need(not rec[gi][1]['parents'] and not rec[gi][1].get('guard_parents') and not rec[gi][1]['draft'],'global current observation must be independent owner-authorized source data root');WO=DA._read(rec,wi);wp=PC.pin(rec[wi][1]);source=DA._read(rec,si);need(WO['current_source']==PC.pin(rec[si][1]),'foreign C2 source')
    pi=source['package']['id'];need(pi in m._upstream(si) and pi in rec and rec[pi][1]['sha256']==source['package']['sha256'],'exact current authorized catalogue package missing')
    asof=DA._read(rec,pi)['request']['chapter_context']['world_reference']['catalog_as_of'];need(source['as_of_sha256']==asof['answer_sha256'],'current source catalogue changed')
    rows=individual_rows(m,rec,obsids,WO,wp,'design-view-materialized')
    obs,recipe=c2_shape(WO,wp,DA._read(rec,gi),rows,asof);DA.actual_sources(m,rec,si,obs)
    return obs,recipe

def c3_aggregate(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];wi=DA._role(rec,ids,HCR.KIND);ji=DA._role(rec,ids,GEOM);si=DA._role(rec,ids,'character-sheet');ki=DA._role(rec,ids,'skeleton');obsids=[i for i in ids if rec[i][1]['kind']==IND]
    need(set(ids)=={wi,ji,si,ki,*obsids} and obsids and all(DA.approved_live(m,i,g) for i,g in ((wi,'historical-readoption-jobs'),(ji,'historical-component-geometry'),(si,'character-sheet'),(ki,'skeleton'))),'actual current C2/rig/current component work or individuals missing')
    PC.approved(c,m,[*selected,*guards]);WO=DA._read(rec,wi);wp=PC.pin(rec[wi][1]);jp=PC.pin(rec[ji][1]);J=DA._read(rec,ji);S=DA._read(rec,si);K=DA._read(rec,ki)
    basis=J['component_basis'];need(basis['sheet']==PC.pin(rec[si][1]) and basis['skeleton']==PC.pin(rec[ki][1]) and basis['source_record']==WO['current_source'] and basis['state']==WO['state'],'current C3 geometry source mismatch')
    from assets.design_paths import resolve
    p=resolve(m.root,S['design_set']['file']);hits=[i for i in m._upstream(si) if i in rec and rec[i][0]==p and rec[i][1]['sha256']==S['design_set']['sha256']]
    need(len(hits)==1,'current owner-approved C2 design data lineage missing');D=DA._read(rec,hits[0]);need(DA.SH.approval_state(S,D,m.trust)[0]=='approved','current owner C2 approval required')
    rows=individual_rows(m,rec,obsids,WO,wp,'component-materialized')
    return c3_shape(WO,wp,jp,J,S,K,D,rows,PC.pin(rec[si][1]),PC.pin(rec[ki][1]))

def c3_shape(WO,wp,jp,J,S,K,D,rows,sheet_pin,skeleton_pin):
    jobs={j['id']:j for j in J['jobs']};items=[];observed=[]
    for d,x in rows:
        o=d['observation'];j=jobs.get(o['job']);need(j is not None and d['component_job_set']==jp and j['role']==x['role']['role'] and j['side']==x['role']['side'] and j['view']==x['role']['view'],'foreign current measured component job')
        items.append(dict(job=j['id'],role=j['role'],state=j['state'],subject=j['subject'],raw=x['candidate'],measurement=d['measurement']));observed.append(o)
    need({x['job'] for x in items}==set(jobs) and len(items)==len(jobs),'current component geometry requires missing/different historical role assets')
    pack=dict(format=DR.PACK_FORMAT,job_set=jp,art_approved=False,items=items)
    # Persistent references name actual historical workorder and current geometry
    # job set; temporary shape is used only by the pure metadata constructor.
    obs=dict(format=CC.OBS,pack=wp,job_set=jp,items=observed);pins=dict(pack=wp,jobs=jp,sheet=sheet_pin,skeleton=skeleton_pin)
    need(J['format']==GEOM_RULE and J['model'] is None and J['provider_authorized'] is False,'unexpected provider component work')
    temporary=dict(J,format=DD.FORMAT,authority='C3_COMPONENT_CANDIDATE_WORK_ORDER_ONLY_NO_PACK_APPROVAL')
    return obs,CC.recipe(temporary,pack,obs,S,K,D,pins)

def require_read(c,m,mode,artifact):
    try:return HCA.require_read_scope(m,c.project,artifact,'assets/historical_character_observation.py',mode)
    except HCA.Hold as e:raise Hold(str(e)) from e

def prehash(c,m,mode,*,recipe=False):
    """For existing DA/CC route: inspect only current registered metadata
    before deciding whether the alternate history route needs a signed read."""
    if not HCA.historical_ancestry(m,c.id):return False
    require_read(c,m,mode,c.id)
    if recipe:
        kind=DA.OBS_KIND if mode==C2_RECIPE_MODE else CC.OBS_KIND
        ids=[r['id'] for r in m.d['artifacts'][c.id]['parents'] if m.d['artifacts'].get(r['id'],{}).get('kind')==kind]
        if len(ids)!=1:raise Hold('exact current reviewed historical aggregate missing')
        require_read(c,m,C2_MODE if mode==C2_RECIPE_MODE else C3_MODE,ids[0])
    return True

def aggregate_from_record(m,c,rec,oi,*,review_required=False):
    a=rec[oi][1];s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])]
    need(any(rec[i][1]['kind']==HCR.KIND for i in s),'not current historical observation')
    if a['kind']==DA.OBS_KIND:
        fn=c2_aggregate;gate='design-observation-data';review='design-observation-review'
    else:
        need(a['kind']==CC.OBS_KIND,'wrong current historical observation kind');fn=c3_aggregate;gate='component-observation-data';review='component-observation-review'
    require_read(c,m,C2_MODE if a['kind']==DA.OBS_KIND else C3_MODE,oi)
    obs,recipe=fn(m,c,rec,s,g);need(DA._read(rec,oi)==obs,'historical aggregate observed role data differs')
    if review_required:
        need(DA.approved_live(m,oi,gate),'actual current observation data gate absent');signed(m,a,review,review+'-1','reviewer')
    return recipe

def historical_recipe_from_selected(m,c,rec,selected,guards,kind):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];oi=DA._role(rec,ids,kind)
    need(set(ids)=={oi},'historical recipe must select exact current reviewed aggregate only')
    PC.approved(c,m,[*selected,*guards]);return aggregate_from_record(m,c,rec,oi,review_required=True)

def geometry(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];wi=DA._role(rec,ids,HCR.KIND);WO=DA._read(rec,wi)
    need(DA.approved_live(m,wi,'historical-readoption-jobs') and WO['format']==HCR.RULES and not WO['missing_current_roles'],'exact current historical role work orders required')
    PC.approved(c,m,[*selected,*guards]);ri=DA._role(rec,ids,DA.RECIPE_KIND);R=DA._read(rec,ri)
    need(R['job_set']==PC.pin(rec[wi][1]),'current C2 recipe is not independently observed historical work order')
    intents=[]
    for i in ids:
        if rec[i][1]['kind']=='data' and rec[i][0].suffix.lower()=='.json':
            z=DA._read(rec,i)
            if z.get('format')==CJ.HISTORICAL_INTENT:intents.append((i,z))
    need(len(intents)==1,'exact no-provider historical component geometry intent required')
    i,I=intents[0];d=CJ.derive_selected(m,c,rec,[x for x in selected if x!=wi],guards,i,I,historical=True)
    need(d['format']==GEOM_RULE and d['model'] is None and d['provider_authorized'] is False and d['component_basis']['source_record']==WO['current_source'] and d['component_basis']['state']==WO['state'],'wrong authorized current component geometry scope')
    roles={(x['role']['role'],x['role']['side'],x['role']['view']) for x in WO['jobs'] if x['role']['kind']=='component-materialized'}
    actual={(x['role'],x['side'],x['view']) for x in d['jobs']}
    if roles!=actual:raise Hold('historical current component roles differ: missing '+str(sorted(actual-roles)[:8])+' extra '+str(sorted(roles-actual)[:8]))
    return d

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'current historical observations read actual source/candidate pixels; signed media scope required');MA.active(mode)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    if mode==GEOM:d=geometry(live,c,rec,selected,guards)
    elif mode==IND:
        d=individual(live,c,rec,selected,guards);need(declared==declaration(mode,declared['id'],d['job']),'wrong exact individual observation output')
    elif mode==C2_MODE:d=c2_aggregate(live,c,rec,selected,guards)[0]
    elif mode==C3_MODE:d=c3_aggregate(live,c,rec,selected,guards)[0]
    else:d=historical_recipe_from_selected(live,c,rec,selected,guards,DA.OBS_KIND if mode==C2_RECIPE_MODE else CC.OBS_KIND)
    if mode!=IND:need(RO.matches(declared,dict(declaration(mode,declared['id']),path=Path(declaration(mode,declared['id'])['path']).name)),'wrong exact historical observation/recipe declaration')
    CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode);need(W.sha(f.read_bytes())==W.sha(raw),'staged historical observation changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(output=dict(declared,sha256=W.sha(raw)),art_approved=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];geom=a['kind']==GEOM;rv=GEOM_RULE if geom else IND_RULE
    def row(v,msg):return [dict(rule='HCO-02' if geom else 'HCO-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='current exact transferred candidate independently observed role, current pixels/source and geometry; no owner approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='actual current source and independently submitted observed candidate',checker='assets/historical_character_observation.py',checker_version=rv,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);require_read(c,m,GEOM if geom else IND,c.id);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:r for i,r in full.items() if i!=c.id};s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])];d=geometry(m,c,rec,s,g) if geom else individual(m,c,rec,s,g)
        need(a['kind'] in (GEOM,IND) and not a['draft'] and c.file.name==(Path(declaration(GEOM,c.id)['path']).name if geom else declaration(IND,c.id,d['job'])['path']) and d==W.exact_json(c.file.read_bytes(),'current historical individual observation') and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'wrong independently observed current individual')
        return row('PASS','actual current approved C2/rig geometry work only; no provider dispatch' if geom else 'actual exact current individual candidate/source measurement; independent aggregate review required')
    except (Hold,PC.Hold) as e:return row('NEEDS REVIEW',str(e)[:240])
    except Exception:return row('FAIL','invalid current independent historical candidate observation')
REGISTRY=[dict(id='HCO-01',family='historical-character-transfer',purpose='actual independently submitted current role measurement on historical candidate art',applies_to=['studio'],inputs=[HCR.KIND,HCA.CANDIDATE,'chapter-source-record','data',DD.JOB_KIND,'character-sheet','skeleton'],unit='item',tolerance='exact current role, actual candidate/source pixels and current geometry',tolerance_source='existing independent C2/C3 measurement rules',department='character-design',severity='blocking',checker='assets/historical_character_observation.py:gate',controls=[],faults=['f_historical_character_observation:test_individual'],note='Actual future existing media read only, aggregate reviewer and owner gates remain mandatory')]

REGISTRY.append(dict(REGISTRY[0],id='HCO-02',purpose='actual current approved C2/rig component geometry without provider model or dispatch approval'))
