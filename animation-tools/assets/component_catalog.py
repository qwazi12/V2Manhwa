"""Approved multi-view component catalogue bridge, not image generation.
C3 base catalog preserves the canonical front component slot; alternate
independently authored views remain explicit, signed role-specific assets.
No automatic renderer compatibility or owner approval is asserted.
"""
import sys,copy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character')]
from assets import pack as P,design_dispatch as DD,design_returns as DR,design_adoption as DA
from finish import production_cels as PC
from motion import worker as W
from studio import role_output as RO
from manifest import Manifest
OBS_KIND='component-art-observation';OBS='component-art-observation-1';OBS_RULE='component-art-observation-2'
RECIPE_KIND='component-catalog-recipe';RECIPE='component-catalog-recipe-1'
MULTI_KIND='multiview-component-catalog';MULTI='multiview-component-catalog-1'
LINK_KIND='approved-multiview-asset-pack';LINK='approved-multiview-asset-pack-1'
class Invalid(ValueError):pass
def need(ok,msg):
    if not ok:raise Invalid(msg)
def filename(j):return 'component-'+j['id']+'.png'
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'component catalog input')
def selected_kind(rec,selected,kind):
    ids=[i for i in selected if rec[i][1]['kind']==kind];need(len(ids)==1,'exact selected '+kind+' needed');return ids[0]
def recipe(jobs,pack,obs,S,K,D,pins):
    need(jobs.get('authority')=='C3_COMPONENT_CANDIDATE_WORK_ORDER_ONLY_NO_PACK_APPROVAL' and jobs['format']==DD.FORMAT and pack['format']==DR.PACK_FORMAT and pack['job_set']==pins['jobs'] and not pack['art_approved'],'not component candidate work/return pack')
    basis=jobs['component_basis'];need(basis['sheet']==pins['sheet'] and basis['skeleton']==pins['skeleton'] and S['character']==K['character']==D['subject'],'wrong C2 component scope')
    need(obs['format']==OBS and set(obs)=={'format','pack','job_set','items'} and obs['pack']==pins['pack'] and obs['job_set']==pins['jobs'],'wrong independent component observation scope')
    J={j['id']:j for j in jobs['jobs']};R={x['job']:x for x in pack['items']};O={x['job']:x for x in obs['items']}
    need(set(J)==set(R)==set(O) and len(J)==len(jobs['jobs'])==len(pack['items'])==len(obs['items']),'incomplete duplicate/foreign observed component roster')
    have=P.source_index(S,D);entries=[];seen=set();body=[];feet=[];costume=[];hair=None;props=[]
    actor=S['character'];state=basis['state'];mat={k:P.material(k,S) for k in S['palette']['neutral']}
    for i,j in sorted(J.items()):
        r=R[i];o=O[i];c=j['component'];need(j.get('independent_component_art') is True and r['role']==j['role'] and r['state']==state and r['subject']==j['subject'] and r['raw']['sha256']==r['measurement']['sha256'],'component return role not exact')
        need(type(o) is dict and set(o)=={'job','raw','role','side','view','decoded_pixel_sha256','anchor_xy','reason','source_roles'} and o['raw']==r['raw'] and o['role']==j['role'] and o['side']==j['side'] and o['view']==j['view'] and o['decoded_pixel_sha256']==r['measurement']['decoded_pixel_sha256'] and o['source_roles']==c['source_roles'] and type(o['reason']) is str and len(o['reason'].strip())>=8,'independent component observation wrong role/bytes/view/source')
        need(r['measurement']['channels']==4 and r['measurement']['visible_pixels']>0 and DA.point(o['anchor_xy'],*j['canvas']),'transparent component RGBA and observed painted anchor required')
        need(o['decoded_pixel_sha256'] not in seen,'duplicate visible component across distinct roles');seen.add(o['decoded_pixel_sha256'])
        P.source_refs(c['source_roles'],have,'component candidate source')
        art=dict(file=filename(j),sha256=r['raw']['sha256'],size=j['canvas'],sources=c['source_roles'],reason=o['reason'])
        entries.append(dict(job=i,role=j['role'],state=state,side=j['side'],view=j['view'],raw=r['raw'],art=art,anchor_xy=o['anchor_xy'],decoded_pixel_sha256=o['decoded_pixel_sha256'],component=c))
        kind=j['role'].split(':')[0];v=j['view'];side=j['side'];g=c['geometry'];m=c['material']['palette_key'];need(m in mat and mat[m]==c['material'],'approved component palette changed')
        if kind=='component-body' and v=='front':
            part=c['part'];need(part in K['parts'] and g==K['parts'][part] and c['socket']==g['frame'],'base canonical body geometry mismatch')
            body.append(dict(actor=actor,part=part,side=side,socket=c['socket'],geometry=g,material=m,art=art))
        elif kind=='mouth':
            mm=c.get('mouth');need(type(mm) is dict and j['role']=='mouth:'+v+':'+mm['expression']+':'+mm['viseme'] and side=='C' and c['part']=='head' and c['socket']=='head' and g==K['parts']['head'] and m=='head' and mm['view']==v,'mouth returned role not exact approved head source requirement')
            need(basis.get('mouth_source') and j['role'] in basis['mouth_source']['roles'],'unrequested returned mouth role')
            # Remains a distinct directional catalogue entry, not base torso,
            # head replacement or proof of independently calibrated lip geometry.
        elif kind=='component-foot':
            need(v in ('sole','profile') and 'observed_foot' in c,'missing exact observed foot role')
            feet.append(dict(side=side,view=v,part=c['part'],socket=c['socket'],art=art))
        elif kind=='component-costume' and v=='front':
            name=j['role'].split(':')[1];costume.append(dict(name=name,side=side,anchor=g['anchor'],joins=g['joins'],material=m,art=art))
        elif kind=='component-hair' and v=='front':
            need(hair is None,'duplicate base hair');hair=dict(status='present',anchor='head',material=m,art=art,sources=c['source_roles'],reason=o['reason'])
        elif kind=='component-prop' and v=='front':
            need(len(c['source_roles'])==1,'prop needs distinct source role')
            props.append(dict(id=c['prop'],owner=actor,side=side,socket=g['socket'],grip_patch=g['grip_patch'],hand_grip_point=g['hand_grip_point'],prop_grip_point=g['prop_grip_point'],source=c['source_roles'][0],art=art))
    need(sorted(x['role'] for x in entries if x['role'].startswith('mouth:'))==(basis.get('mouth_source') or {}).get('roles',[]),'missing or extra exact observed mouth roles')
    need({x['part'] for x in body}==set(K['parts']) and len(body)==len(K['parts']),'base C3 body part inventory incomplete')
    need({(x['side'],x['view']) for x in feet}=={(s,v) for s in 'LR' for v in ('sole','profile')} and len(feet)==4,'exact observed foot roles incomplete')
    need({(x['name'],x['side']) for x in costume}=={(x['name'],x['side']) for x in S['costume']} and len(costume)==len(S['costume']),'base costume attachment roster incomplete')
    if basis['hair_status']=='absent':
        need(hair is None and basis['hair_material'] is None,'absent hair cannot have artwork')
        sources=[dict(id=i,sha256=z['sha256']) for i,z in have.items() if z.get('role') in ('turnaround-front','turnaround-back')]
        need(len(sources)==2,'observed hair absence source views missing')
        hair=dict(status='absent',anchor='head',material=None,art=None,sources=sources,reason='explicit authorized observed hair absence, source fact '+basis['hair_source'])
    else:need(hair is not None and hair['material']==basis['hair_material'],'present hair requires approved independent component')
    need({x['id'] for x in props}=={z['role'].split(':',1)[1] for z in have.values() if z.get('role','').startswith('prop:')},'base approved prop roster incomplete')
    cat=dict(format=P.CATALOG,id=actor+'-components',version=S['version'],actor=actor,sheet_sha256=pins['sheet']['sha256'],skeleton_sha256=pins['skeleton']['sha256'],materials=mat,body=sorted(body,key=lambda x:x['part']),feet=sorted(feet,key=lambda x:(x['side'],x['view'])),states=[dict(id=state,costume=sorted(costume,key=lambda x:(x['name'],x['side'])),hair=hair)],active_state=state,props=sorted(props,key=lambda x:x['id']))
    multi=dict(format=MULTI,authority='ALL_DIRECTIONAL_COMPONENT_CANDIDATES_OWNER_APPROVAL_SEPARATE',actor=actor,state=state,sheet=pins['sheet'],skeleton=pins['skeleton'],job_set=pins['jobs'],candidate_pack=pins['pack'],base_catalog_digest=P.digest(cat),entries=entries,art_approved=False,production_release=False)
    return dict(format=RECIPE,authority='UNSIGNED_COMPONENT_CATALOG_AND_MULTIVIEW_METADATA_ONLY',base_catalog=cat,multiview=multi,art_approved=False,production_release=False)

def current_recipe(m,c,rec,selected,obs,*,review_required=False):
    ji=selected_kind(rec,selected,DD.JOB_KIND);ci=selected_kind(rec,selected,DR.PACK_KIND);si=selected_kind(rec,selected,'character-sheet');ki=selected_kind(rec,selected,'skeleton')
    need(set(selected)=={ji,ci,si,ki}|({selected_kind(rec,selected,OBS_KIND)} if review_required else set()),'wrong selected component observation roles')
    need(all(not a['draft'] for _,a in rec.values()) and DA.approved_live(m,ji,'design-art-jobs') and DA.approved_live(m,ci,'design-candidate-pack') and DA.approved_live(m,si,'character-sheet') and DA.approved_live(m,ki,'skeleton'),'current independent C2 and candidate package proofs required')
    S=read(rec,si);K=read(rec,ki);jobs=read(rec,ji);pack=read(rec,ci)
    if review_required:
        from studio.art_terminal_verifier import signed
        oi=selected_kind(rec,selected,OBS_KIND);need(read(rec,oi)==obs and DA.approved_live(m,oi,'component-observation-data'),'observed component record mismatch')
        v=signed(m,rec[oi][1],'component-observation-review','component-observation-review-1','reviewer')
        from assets.design_review_identity import independent_generated
        independent_generated(m,v,rec,selected,ji,sheet_id=si)
        if 'measurement_intake' in obs:
            from assets import generated_design_observation as GO
            params = dict(units=GO.calibration_units(jobs,pack)) if any(
                'pose_calibrations' in e for e in v['evidence']) else {}
            GO.reviewed_observation(obs,v,**params)
    from assets.design_paths import scoped_base
    dp=(scoped_base(S,rec[si][0].parent,m.root)/S['design_set']['file']).resolve();match=[i for i,(p,a) in rec.items() if p==dp and a['sha256']==S['design_set']['sha256']]
    need(len(match)==1,'approved C2 directional design set not exact registered ancestor')
    D=read(rec,match[0]);need(DA.SH.approval_state(S,D,m.trust)[0]=='approved','actual owner-approved C2 source sheet required')
    pins={k:PC.pin(rec[i][1]) for k,i in dict(jobs=ji,pack=ci,sheet=si,skeleton=ki).items()}
    if 'measurement_intake' in obs:
        from assets import generated_design_observation as GO
        need(review_required,'typed generated observation only after independent current intake')
        bare,packet,bind,_=GO.signed_packet(m,rec,[i for i in selected if i!=oi],GO.C3)
        need(obs=={**bare,'measurement_intake':bind},'generated reviewer packet changed since observation');obs=bare
    d=recipe(jobs,pack,obs,S,K,D,pins)
    # Independently decode existing raw candidate and prove observed anchor on
    # strong visible artwork. No fixture, image generation or provider.
    import cv2,numpy as np
    J={j['id']:j for j in jobs['jobs']}
    for e in d['multiview']['entries']:
        i=e['raw']['id'];need(i in rec and PC.pin(rec[i][1])==e['raw'] and i in m._all_upstream(ci) and DA.approved_live(m,i,'raw-provenance'),'candidate raster not current exact returned ancestor')
        measured,raw=DR.measure_png(rec[i][0],J[e['job']]);need(measured['decoded_pixel_sha256']==e['decoded_pixel_sha256'] and measured['channels']==4,'component actual pixel identity/alpha differs')
        a=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED);x,y=map(round,e['anchor_xy']);need(0<=x<a.shape[1] and 0<=y<a.shape[0] and a[y,x,3]>=128,'observed attachment anchor not on actual strong visible component paint')
    return d

def current_multi(m,c,rec,selected):
    ri=selected_kind(rec,selected,RECIPE_KIND);r=read(rec,ri);need(DA.approved_live(m,ri,'component-catalog-recipe'),'current independently observed recipe required')
    entries=r['multiview']['entries'];others=set(selected)-{ri};need(len(others)==len(entries),'every directional materialized component must be independently registered')
    # Existing C3 decoder resolves relative files beneath its signed catalog
    # root. Use actual manifest project output root (not guessed paths or
    # broad common ancestors), and bind the exact relocated paths before owner
    # signing. C2 references outside this asset root are an explicit hold.
    root=m.root.resolve();sheet=r['multiview']['sheet']['id'];skel=r['multiview']['skeleton']['id']
    need(all(i in rec and rec[i][0].is_relative_to(root) for i in (sheet,skel)),'approved C2 records must be materialized within exact catalog asset root')
    moved={}
    for x in entries:
        hit=[i for i in others if rec[i][1]['sha256']==x['art']['sha256'] and x['raw']['id'] in m._upstream(i)]
        need(len(hit)==1 and DA.approved_live(m,hit[0],'component-materialized'),'directional materialized component not exact candidate-derived bytes')
        i=hit[0];p=rec[i][0];need(p.is_relative_to(root),'component path outside approved catalog root')
        moved[x['art']['file']]=p.relative_to(root).as_posix();others.remove(i)
    need(not others,'unused directional materialized component files')
    cat=copy.deepcopy(r['base_catalog']);multi=copy.deepcopy(r['multiview'])
    def artref(z):z['file']=moved[z['file']]
    for x in cat['body']+cat['feet']+cat['props']:artref(x['art'])
    for st in cat['states']:
        for x in st['costume']:artref(x['art'])
        if st['hair']['art'] is not None:artref(st['hair']['art'])
    for x in multi['entries']:artref(x['art'])
    multi['base_catalog_digest']=P.digest(cat)
    multi['materialized_base_catalog']=cat
    multi['catalog_root_policy']='exact registered project-root component paths; actual signed base catalog derives from current owner-approved directional record'
    return multi

def approved_link(m,c,rec,selected,guards):
    from studio.art_terminal_verifier import signed
    ri=selected_kind(rec,selected,RECIPE_KIND);mi=selected_kind(rec,selected,MULTI_KIND);ci=selected_kind(rec,selected,'asset-catalog');pi=selected_kind(rec,selected,'asset-pack')
    need(set(selected)=={ri,mi,ci,pi},'wrong approved component link selected roles')
    need(all(DA.approved_live(m,i,g) for i,g in ((ri,'component-catalog-recipe'),(mi,'multiview-component-data'),(ci,'catalog'),(pi,'pack'),(pi,'visual-art'))),'actual independent C3 and all directional approval evidence required')
    from assets.design_review_identity import source_owner
    source_owner(m,rec[mi][1],'multiview-component-owner','owner-multiview-component-1')
    PC.approved(c,m,[*selected,*guards]);r=read(rec,ri);multi=read(rec,mi);cat=read(rec,ci);pack=read(rec,pi)
    need(multi['actor']==r['multiview']['actor'] and multi['job_set']==r['multiview']['job_set'] and {k:v for k,v in cat.items() if k!='approval'}==multi['materialized_base_catalog'] and P.digest({k:v for k,v in cat.items() if k!='approval'})==multi['base_catalog_digest'] and pack['actor']==cat['actor']==multi['actor'] and pack['active_state']==cat['active_state']==multi['state'] and pack['catalog']['sha256']==rec[ci][1]['sha256'],'actual owner-approved C3 base or directional metadata differs')
    # Root-scoped C2 actual catalog is generated from exact signed directional
    # metadata, not copied into a new generic source root. Legacy path retained.
    si=multi['sheet']['id'];S=read(rec,si)
    if S.get('path_scope')=='registered-project-root':
        from assets.rig_successors import catalog_from_current
        a=rec[ci][1];s=[p['id'] for p in a['parents']];g=[p['id'] for p in a.get('guard_parents',[])];need(mi in s and catalog_from_current(m,c,rec,s,g)==cat,'actual C3 catalog not exact owner-authorized directional derivation')
    else:
        originals=[i for i in m._upstream(ci) if i in rec and rec[i][1]['kind']=='data' and rec[i][1]['sha256']==rec[ci][1]['sha256']]
        need(len(originals)==1 and rec[originals[0]][0].parent==m.root.resolve(),'signed original catalog must be rooted at exact materialized project asset root')
    need(P.decision_matches(cat['approval'],P.approval_facts(cat)) and not P.CM.signature_problem(cat['approval'],'owner',m.trust),'actual owner C3 catalog signature invalid')
    # Preserve real independently generated foot components and their exact
    # original observed foot reference, never require turnaround pixel reuse.
    feet=[]
    for f in pack['feet']:
        role='component-foot:'+f['side']+':'+f['view'];h=[e for e in multi['entries'] if e['role']==role and e['art']==f['art']]
        need(len(h)==1 and 'observed_foot' in h[0]['component'],'approved C3 foot not tied to independent returned role and original observation')
        feet.append(dict(role=role,raw=h[0]['raw'],observed_foot=h[0]['component']['observed_foot']))
    return dict(format=LINK,authority='CURRENT_APPROVED_BASE_C3_AND_OWNER_APPROVED_DIRECTIONAL_CATALOG_ONLY',actor=multi['actor'],state=multi['state'],recipe=PC.pin(rec[ri][1]),multiview=PC.pin(rec[mi][1]),base_catalog=PC.pin(rec[ci][1]),asset_pack=PC.pin(rec[pi][1]),feet=feet,renderer_multiview_verified=False,production_release=False)

def _ctx(c):
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={k:v for k,v in full.items() if k!=c.id};selected=[p['id'] for p in a['parents'] if rec[p['id']][1]['kind']!='code']
    return m,rec,selected,[p['id'] for p in a.get('guard_parents',[])],a
def row(c,id,v,msg,rule):
    a=c.m.d['artifacts'][c.id]
    return [dict(rule=id,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='exact source-bound current component roles, independent observation and distinct owner approval',evidence=dict(kind='measured',source='current component candidate, approved C2 and immutable registered component lineage',checker='assets/component_catalog.py',checker_version=rule,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))]
def observation_gate(c):
    try:
        from assets import historical_character_observation as HCO
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        try:historical=HCO.prehash(c,m,HCO.C3_MODE)
        except HCO.Hold as e:
            rows=row(c,'CCO-01','NEEDS REVIEW',str(e)[:200],OBS_RULE);rows[0]['evidence']['kind']='declared';return rows
        from assets import generated_design_observation as GO
        if not historical:
            try:generated=GO.prehash(c,m,GO.C3)
            except GO.Hold as e:
                rows=row(c,'CCO-01','NEEDS REVIEW',str(e)[:200],OBS_RULE);rows[0]['evidence']['kind']='declared';return rows
            if generated:
                GO.replay(c,m,GO.C3)
                return row(c,'CCO-01','PASS','exact current independently submitted component measurements; separate reviewer sign-off required',OBS_RULE)
        m,rec,s,g,a=_ctx(c);need(a['kind']==OBS_KIND and not a['draft'],'wrong component observation kind')
        obs=W.exact_json(c.file.read_bytes(),'component observation')
        if obs.get('pack',{}).get('kind')=='historical-character-readoption-jobs':
            need(historical,'historical component observation lacks exact signed producer')
            full=PC.exact(m,c,c.id)
            try:HCO.aggregate_from_record(m,c,full,c.id)
            except (HCO.Hold,PC.Hold) as e:
                rows=row(c,'CCO-01','NEEDS REVIEW',str(e)[:200],OBS_RULE);rows[0]['evidence']['kind']='declared';return rows
        else:current_recipe(m,c,rec,s,obs)
        return row(c,'CCO-01','PASS','actual returned component alpha/anchor/source roles measured; reviewer signature separate',OBS_RULE)
    except (Exception,SystemExit):return row(c,'CCO-01','FAIL','component role/actual source/alpha observation refused',OBS_RULE)
def recipe_gate(c):
    try:
        from assets import historical_character_observation as HCO
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        try:historical=HCO.prehash(c,m,HCO.C3_RECIPE_MODE,recipe=True)
        except HCO.Hold as e:
            rows=row(c,'CCR-01','NEEDS REVIEW',str(e)[:200],RECIPE);rows[0]['evidence']['kind']='declared';return rows
        from assets import generated_design_observation as GO
        if not historical:
            try:GO.prehash(c,m,GO.C3,recipe=True)
            except GO.Hold as e:
                rows=row(c,'CCR-01','NEEDS REVIEW',str(e)[:200],RECIPE);rows[0]['evidence']['kind']='declared';return rows
        m,rec,s,g,a=_ctx(c);need(a['kind']==RECIPE_KIND,'wrong component recipe kind');oi=selected_kind(rec,s,OBS_KIND)
        obs=read(rec,oi)
        if obs.get('pack',{}).get('kind')=='historical-character-readoption-jobs':
            need(historical,'historical component recipe lacks exact signed producer')
            try:d=HCO.historical_recipe_from_selected(m,c,rec,s,g,OBS_KIND)
            except (HCO.Hold,PC.Hold) as e:
                rows=row(c,'CCR-01','NEEDS REVIEW',str(e)[:200],RECIPE);rows[0]['evidence']['kind']='declared';return rows
        else:d=current_recipe(m,c,rec,s,obs,review_required=True)
        need(d==W.exact_json(c.file.read_bytes(),'component catalog recipe'),'recipe differs')
        return row(c,'CCR-01','PASS','complete observed unsigned C3 base and directional metadata; no owner approval',RECIPE)
    except (Exception,SystemExit):return row(c,'CCR-01','FAIL','component recipe incomplete or not independently observed',RECIPE)
def multiview_gate(c):
    try:
        m,rec,s,g,a=_ctx(c);need(a['kind']==MULTI_KIND and not a['draft'],'wrong multiview artifact')
        need(current_multi(m,c,rec,s)==W.exact_json(c.file.read_bytes(),'directional component catalog'),'directional catalogue differs')
        return row(c,'CCM-01','PASS','exact complete actual materialized directional component roster; owner signature separately required',MULTI)
    except (Exception,SystemExit):return row(c,'CCM-01','FAIL','directional catalogue not exact materialized candidate roles',MULTI)
def link_gate(c):
    try:
        m,rec,s,g,a=_ctx(c);need(a['kind']==LINK_KIND and not a['draft'],'wrong directional pack link')
        need(approved_link(m,c,rec,s,g)==W.exact_json(c.file.read_bytes(),'approved component link'),'approved link differs')
        return row(c,'CCL-01','PASS','approved current C3 base and independent directional catalogue linked; renderer multiview not established',LINK)
    except (Exception,SystemExit):return row(c,'CCL-01','FAIL','approved component link current owner/visual proof refused',LINK)
REGISTRY=[dict(id=id,family='component-catalog',purpose=purpose,applies_to=['studio'],inputs=inputs,unit='item',tolerance='exact role/bytes/approval',tolerance_source='independent component source observation and current C2 C3 proofs',department='assets',severity='blocking',checker='assets/component_catalog.py:'+fn,controls=['f_component_catalog:test_complete_recipe'],faults=['f_component_catalog:test_wrong_role_or_pixels']) for id,purpose,inputs,fn in (
    ('CCO-01','actual observed component alpha and source scope',[DR.PACK_KIND,OBS_KIND],'observation_gate'),
    ('CCR-01','unsigned exact base and directional component catalog',[OBS_KIND,RECIPE_KIND],'recipe_gate'),
    ('CCM-01','actual directional materialized component metadata',[RECIPE_KIND,MULTI_KIND],'multiview_gate'),
    ('CCL-01','link existing owner-approved C3 and directional metadata',[MULTI_KIND,'asset-pack',LINK_KIND],'link_gate'))]

MATERIALIZED_KIND='component-materialized';MAT_RULE='component-materialized-2'
def materialized_inputs(m,c,rec,selected,item):
    ri=selected_kind(rec,selected,RECIPE_KIND);r=read(rec,ri);historical=r['multiview']['candidate_pack']['kind']=='historical-character-readoption-jobs';raw=selected_kind(rec,selected,'historical-character-asset-candidate' if historical else DD.RAW_KIND)
    need(set(selected)=={ri,raw} and DA.approved_live(m,ri,'component-catalog-recipe') and DA.approved_live(m,raw,'historical-candidate' if historical else 'raw-provenance'),'exact observed component recipe and raw current proof required')
    hits=[x for x in r['multiview']['entries'] if x['job']==item];need(len(hits)==1 and hits[0]['raw']==PC.pin(rec[raw][1]) and (not historical or raw in m._upstream(ri)),'component candidate role not exact observed original')
    return hits[0],raw
def materialized_declaration(entry,id):
    need(DA.plain(id),'materialized component artifact ID required')
    d=entry['component'];return dict(id=id,kind=MATERIALIZED_KIND,path=entry['art']['file'])
def stage_materialized(m,root,project,selected,guards,output,declared,*,approved_media=False):
    from finish import production_cel_worker as CW
    need(approved_media is True,'existing component media copy not authorized')
    from studio import media_authority as MA
    MA.active('component-materialized')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);data=[i for i in selected if rec[i][1]['kind']!='code']
    ri=selected_kind(rec,data,RECIPE_KIND);d=read(rec,ri);hits=[x for x in d['multiview']['entries'] if x['art']['file']==declared.get('path')]
    need(len(hits)==1,'wrong exact component materialization path');item=hits[0]['job'];entry,i=materialized_inputs(live,c,rec,data,item)
    need(declared==materialized_declaration(entry,declared['id']),'wrong exact component materialization declaration')
    PC.approved(c,live,[*selected,*guards]);h,raw=W.regular(str(rec[i][0].resolve()),'exact previously returned component bytes',capture=True);need(h==entry['art']['sha256'],'materialized component source bytes differ')
    CW.snapshot_same(live,c,rec,selected,guards);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==h,'materialized component differs')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==h:f.unlink()
        raise
    return dict(format=MAT_RULE,mode='component-materialized',output=dict(declared,sha256=h),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,art_approved=False,production_release=False)
def materialized_gate(c):
    try:
        m,rec,s,g,a=_ctx(c);need(a['kind']==MATERIALIZED_KIND and not a['draft'],'wrong component materialization kind')
        ri=selected_kind(rec,s,RECIPE_KIND);hits=[x for x in read(rec,ri)['multiview']['entries'] if x['art']['file']==c.file.name]
        need(len(hits)==1,'wrong materialized component filename');e,i=materialized_inputs(m,c,rec,s,hits[0]['job'])
        need(a['sha256']==e['art']['sha256']==rec[i][1]['sha256'] and W.regular(str(c.file.resolve()),'materialized component')[0]==a['sha256'],'component materialization changed source bytes')
        return row(c,'CCM-RAW','PASS','exact original independently observed candidate component bytes materialized; not artistic approval',MAT_RULE)
    except (Exception,SystemExit):return row(c,'CCM-RAW','FAIL','materialized candidate source/role bytes refused',MAT_RULE)

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    from finish import production_cel_worker as CW
    map_={'component-catalog-recipe':(RECIPE_KIND,'component-catalog-recipe.json'),'multiview-component-catalog':(MULTI_KIND,'multiview-component-catalog.json'),'approved-multiview-asset-pack':(LINK_KIND,'approved-multiview-asset-pack.json')}
    need(type(code_only) is bool and mode in map_,'invalid component metadata mode')
    if code_only:
        need(output is None,'code-only cannot stage')
        return dict(format=RECIPE,authority='CODE_ONLY_NO_CATALOG_ARTIFACT',art_approved=False,production_release=False)
    kind,name=map_[mode];need(type(declared) is dict and set(declared)=={'id','kind','path'} and declared['kind']==kind and RO.matches(declared,dict(id=declared['id'],kind=kind,path=name)) and DA.plain(declared['id']),'wrong exact component metadata declaration')
    if mode=='component-catalog-recipe':
        from assets import generated_design_observation as GO
        from studio import media_authority as MA
        if any(GO.generated_ancestry(m,i) for i in selected):MA.active(mode)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);s=[i for i in selected if rec[i][1]['kind']!='code'];PC.approved(c,live,[*selected,*guards])
    if mode=='component-catalog-recipe':
        oi=selected_kind(rec,s,OBS_KIND);d=current_recipe(live,c,rec,s,read(rec,oi),review_required=True)
    elif mode=='multiview-component-catalog':d=current_multi(live,c,rec,s)
    else:d=approved_link(live,c,rec,s,guards)
    CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';name=declared['path'];W.atomic_output(p,{name:raw});f=p/name
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'staged component metadata changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RECIPE,mode=mode,output=dict(id=declared['id'],kind=kind,path=name,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,art_approved=False,production_release=False)
REGISTRY.append(dict(id='CCM-RAW',family='component-catalog',purpose='materialize exact independently observed component bytes',applies_to=['studio'],inputs=[RECIPE_KIND,DD.RAW_KIND],unit='item',tolerance='exact SHA and role',tolerance_source='component candidate lineage',department='assets',severity='blocking',checker='assets/component_catalog.py:materialized_gate',controls=['f_component_catalog:test_complete_recipe'],faults=['f_component_catalog:test_wrong_role_or_pixels']))
