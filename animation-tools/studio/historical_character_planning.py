"""Closed department requests and canonical role binding for historical art.
Only actual archive/workorder role inventories expand dynamic stages. No
provider calls, approval, image access, assumed missing roles or old geometry.
"""
from assets import historical_character_archive as HCA,historical_character_readoption as HCR,historical_character_observation as HCO,historical_character_roles as HR,design_adoption as DA,component_catalog as CC
from motion import worker as W
from studio import department_graph as DG

def need(ok,msg):
    if not ok:raise ValueError(msg)
def identity(prefix,actor,value):
    return prefix+'-'+W.sha(W.canon([actor,value]))[:40]
def request(mode,actor,identity_value,refs,stage_of,params=None):
    ids=[p['id'] for p in refs];need(len(ids)==len(set(ids)) and all(i in stage_of for i in ids),'unknown or duplicate exact current department input')
    stages=list(dict.fromkeys(stage_of[i] for i in ids));out=identity('h',actor,[mode,identity_value]);sid=identity('stage',actor,[mode,identity_value])
    q=dict(id=sid,mode=mode,needs=stages,inputs=ids,params=dict(output_id=out,**(params or {})))
    _,_,made=DG.declaration(mode,sid,q['params']);need(len(made)==1,'historical stages must declare one exact output')
    return q,made[0]

def transfer_requests(archive,ap,actor,stage_of):
    need(archive['format']==HCA.RULES and archive['approval_transferred'] is False and archive['production_release'] is False and ap['kind']==HCA.ARCHIVE and DA.stable_actor(archive['entity'])==actor,'foreign archive actor/authority')
    req=[];bindings={};seen=set();items=set()
    for r in archive['transfer']:
        item=r['item'];need(item not in items and HCA.candidate_item(archive,item)==r,'duplicate/invalid exact transfer item');items.add(item);k=HR.key(r['role']);need(k not in seen,'duplicate logical transfer role');seen.add(k)
        q,_=request(HCA.CANDIDATE,actor,item,[ap],stage_of,dict(item=item));req.append(q);role=('historical-design-candidate' if k[0]=='design-view-materialized' else 'historical-component-candidate')+'@'+actor;bindings.setdefault(role,[]).append(q['id'])
    need(req,'no actual historical candidate roster')
    return dict(requests=req,bindings=bindings,media_authorized=False,release_authorized=False)

def observation_requests(archive,ap,work,wp,actor,source,submissions,stage_of,*,phase,global_measurement=None,geometry=None,geometry_pin=None,sheet=None,skeleton=None):
    need(phase in ('C2','C3') and source==work['current_source'] and source['kind']=='chapter-source-record','wrong exact current historical source/phase')
    roles=HR.mapping(archive,ap,work,wp,actor);group='design-view-materialized' if phase=='C2' else 'component-materialized';rows=[x for k,x in sorted(roles.items()) if k[0]==group]
    need(rows and set(submissions)=={x['job'] for x in rows} and all(p['kind']=='data' and HCA.pvalid(p) for p in submissions.values()) and len({p['id'] for p in submissions.values()})==len(rows),'complete distinct exact current individual observation submissions required')
    if phase=='C2':
        need(global_measurement and global_measurement['kind']=='data' and HCA.pvalid(global_measurement) and all(x is None for x in (geometry,geometry_pin,sheet,skeleton)),'C2 requires exact global current measurement separate from component geometry')
        need(global_measurement['id'] not in {x['id'] for x in submissions.values()},'global measurement cannot alias individual role')
        base=[wp,source];role='historical-view-observation';mode=HCO.C2_MODE;recipe_mode=HCO.C2_RECIPE_MODE;aggregate_role='design-observation';recipe_role='design-recipe'
    else:
        need(global_measurement is None and geometry and geometry_pin and sheet and skeleton and geometry_pin['kind']==HCO.GEOM and sheet['kind']=='character-sheet' and skeleton['kind']=='skeleton' and geometry['format']==HCO.GEOM_RULE and geometry['model'] is None and geometry['provider_authorized'] is False and geometry['component_basis']['sheet']==sheet and geometry['component_basis']['skeleton']==skeleton and geometry['component_basis']['source_record']==source,'actual current approved C2/rig geometry obligation, not prior geometry')
        K={(j['role'],j['side'],j['view']):j for j in geometry['jobs']};need(len(K)==len(geometry['jobs']) and set(K)=={(x['role']['role'],x['role']['side'],x['role']['view']) for x in rows} and all(j['subject']['actor']==actor for j in K.values()),'current historical component geometry missing/foreign roles')
        base=[wp,source,geometry_pin,sheet,skeleton];role='historical-component-observation';mode=HCO.C3_MODE;recipe_mode=HCO.C3_RECIPE_MODE;aggregate_role='component-observation';recipe_role='component-recipe'
    req=[];ind=[];bind={role+'@'+actor:[]};stages=dict(stage_of)
    for x in rows:
        q,o=request(HCO.IND,actor,x['job'],[*base,x['candidate'],submissions[x['job']]],stages,dict(job=x['job']));req.append(q);ind.append(o);stages[o['id']]=q['id'];bind[role+'@'+actor].append(q['id'])
    refs=([wp,source,global_measurement] if phase=='C2' else [wp,geometry_pin,sheet,skeleton])+ind
    q,o=request(mode,actor,wp,refs,stages);req.append(q);stages[o['id']]=q['id'];bind[aggregate_role+'@'+actor]=[q['id']]
    # Declaring the recipe stage does not approve it; the ordinary runner
    # requires fresh aggregate reviewer signature before recipe can execute.
    q,o=request(recipe_mode,actor,wp,[o],stages);req.append(q);bind[recipe_role+'@'+actor]=[q['id']]
    return dict(requests=req,bindings=bind,media_authorized=False,release_authorized=False,current_independent_review_required=True)

def materialization_requests(archive,ap,work,wp,actor,recipe,rp,stage_of,*,phase,geometry=None,geometry_pin=None):
    roles=HR.mapping(archive,ap,work,wp,actor)
    if phase=='C2':
        need(rp['kind']==DA.RECIPE_KIND and recipe['format']==DA.RECIPE and recipe['actor']==actor and recipe['job_set']==wp and recipe['pack']==ap and recipe['holds']==[] and recipe['art_approved'] is False,'wrong current independently observed C2 recipe')
        need(not recipe['design_set'].get('approval') and not recipe['character_sheet'].get('approval'),'old approval metadata cannot be materialized')
        rows=recipe['bindings'];mode='design-view-materialized';role='design-view';group='design-view-materialized'
    elif phase=='C3':
        need(rp['kind']==CC.RECIPE_KIND and recipe['format']==CC.RECIPE and recipe['art_approved'] is False and not recipe['base_catalog'].get('approval') and geometry and geometry_pin and geometry_pin['kind']==HCO.GEOM and geometry['format']==HCO.GEOM_RULE and geometry['model'] is None,'actual current C3 geometry/review recipe required')
        multi=recipe['multiview'];need(multi['actor']==actor and multi['candidate_pack']==wp and multi['job_set']==geometry_pin,'wrong historical recipe role source');rows=multi['entries'];mode='component-materialized';role='component-materialized';group='component-materialized'
        geom={(j['role'],j['side'],j['view']):j for j in geometry['jobs']};need(len(geom)==len(geometry['jobs']),'duplicate current geometry role')
    else:raise ValueError('unknown materialization phase')
    req=[];seen=set();binding={}
    for x in rows:
        k=(group,x['role'],'','') if phase=='C2' else (group,x['role'],x['side'],x['view']);r=roles.get(k)
        need(r and k not in seen and x['raw']==r['candidate'],'current historical material role/candidate differs or duplicate');seen.add(k)
        if phase=='C2':need(x['job']==r['job'],'current historical C2 observation job differs');params={'role':x['role'],'scoped':True}
        else:
            j=geom.get(k[1:]);need(j and x['job']==j['id'] and x['component']==j['component'],'component uses prior/foreign geometry');params={'job':x['job']}
        q,_=request(mode,actor,k,[rp,r['candidate']],stage_of,params);req.append(q)
    need(seen=={k for k in roles if k[0]==group},'missing current materialized role; cannot fill with old assets')
    binding[role+'@'+actor]=[q['id'] for q in req]
    return dict(requests=req,bindings=binding,media_authorized=False,release_authorized=False,current_recipe_review_required=True)

def verified_requests(m,project,root,home,*,phase,archive,archive_pin,actor,work=None,work_pin=None,source=None,submissions=None,global_measurement=None,geometry=None,geometry_pin=None,sheet=None,skeleton=None,recipe=None,recipe_pin=None):
    """Actual ordinary department planning from current verified registered
    manifests. No file/media writes; private archive read scope first. All
    current relevant machine witnesses and owner/reviewer signatures are
    required before using current geometry/recipes. Pure request helpers above
    remain unexecuted shape tools, not production authority.
    """
    from manifest import Manifest
    from gateset import Ctx
    from finish import production_cels as PC
    from studio import production_contract as Contract,policy
    live=Manifest(m.path,project=m.project,trust=m.trust)
    HCA.require_read_scope(live,project,archive_pin['id'],'assets/historical_character_archive.py',HCA.ARCHIVE)
    pairs=[(archive,archive_pin)]+[(d,p) for d,p in ((work,work_pin),(geometry,geometry_pin),(recipe,recipe_pin)) if d is not None and p is not None]
    for d,p in pairs:
        need(HCA.pvalid(p) and W.sha(W.canon(d)+b'\n')==p['sha256'],'supplied current metadata differs from exact registered artifact bytes')
    pins={p['id']:p for _,p in pairs}
    for p in [source,global_measurement,sheet,skeleton,*(submissions or {}).values()]:
        if p is not None:need(p['id'] not in pins or pins[p['id']]==p,'conflicting selected current pin');pins[p['id']]=p
    if work is not None:
        for x in work['jobs']:
            p=x['candidate'];need(p['id'] not in pins or pins[p['id']]==p,'conflicting current historical candidate pin');pins[p['id']]=p
    for i,p in pins.items():
        need(i in live.d['artifacts'] and PC.pin(live.d['artifacts'][i])==p and not live.d['artifacts'][i]['draft'],'stale/foreign or draft current artifact pin')
    ctx=Ctx(root,project,live.path,m=live,id=None);PC.approved(ctx,live,list(pins))
    need(DA.approved_live(live,archive_pin['id'],'historical-archive'),'current actual historical archive gate witness missing')
    if work_pin is not None:need(DA.approved_live(live,work_pin['id'],'historical-readoption-jobs'),'current actual historical work orders missing')
    if geometry_pin is not None:
        need(DA.approved_live(live,geometry_pin['id'],'historical-component-geometry') and sheet and skeleton and DA.approved_live(live,sheet['id'],'character-sheet') and DA.approved_live(live,skeleton['id'],'skeleton'),'current approved C2 sheet/rig/geometry witness absent')
    if recipe_pin is not None:need(DA.approved_live(live,recipe_pin['id'],'design-recipe' if recipe_pin['kind']==DA.RECIPE_KIND else 'component-catalog-recipe'),'actual independently reviewed current recipe witness missing')
    _,outs,_,_,_,_=Contract.project_structure(project,policy.POLICY,root,home);stage_of={o['id']:s for s,rows in outs.items() for o in rows}
    if phase=='transfer':result=transfer_requests(archive,archive_pin,actor,stage_of)
    elif phase in ('observe-C2','observe-C3'):result=observation_requests(archive,archive_pin,work,work_pin,actor,source,submissions,stage_of,phase=phase[-2:],global_measurement=global_measurement,geometry=geometry,geometry_pin=geometry_pin,sheet=sheet,skeleton=skeleton)
    elif phase in ('materialize-C2','materialize-C3'):result=materialization_requests(archive,archive_pin,work,work_pin,actor,recipe,recipe_pin,stage_of,phase=phase[-2:],geometry=geometry,geometry_pin=geometry_pin)
    else:raise ValueError('unsupported historical current planning phase')
    need(Manifest(live.path,project=live.project,trust=live.trust).d==live.d,'manifest changed during historical department planning')
    return result
