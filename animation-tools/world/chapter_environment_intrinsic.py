"""Independent chapter environment documentary source review and binding.

No diagnostic parent is promoted. Canonical chapter source authority and
independently supplied current source-root geometry/appearance documents are
required. Finite support geometry is checked by the existing metric solver;
this is not hidden set, actor/prop placement, weather physics or art approval.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from series import chapter_scene_asset_source as C,source_text
from plan import planner as PP,chapter_scene_native as CN,schema as X
from motion import layout as ML,layout_author as LA,layout_requirements as Q,worker as W
from world import chapter_environment_work as E,background_plan as BG,precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO
from studio.art_terminal_verifier import signed
from studio.reader_attestation import principal_identity
WORKER='world/chapter_environment_intrinsic.py'
REVIEW='chapter-environment-documentary-review';BIND='approved-chapter-environment-documentary-binding';MODES=(REVIEW,BIND)
OWNER='chapter-environment-documentary-owner';REVIEWER='chapter-environment-documentary-reviewer'
GEOMETRY='chapter-environment-finite-geometry-1';APPEARANCE='chapter-environment-appearance-reference-1'
need=PC.need

def rules(mode):return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'exact chapter environment documentary identity');return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def roles(mode,kinds):
    c=Counter(kinds)
    if mode==BIND:return c==Counter({REVIEW:1})
    n=c.pop('data',0);base=Counter({C.WORK:1});return mode==REVIEW and n>=2 and n%2==0 and c in (base,base+Counter({'approved-chapter-scene-narration-timing':1}))
def sha(x):return W.sha(W.canon(x))
def source_roster(q,S,R,scope,jobs,*,narration_record=None):
    need(scope==C.source_scope(q,S,R) and jobs==C.jobs(scope),'foreign or stale exact chapter source design work')
    env=E.scope(q,q['request_sha256'],S,R,scope);P=PP.make(S,reading=R,delivery_rates=(24,48,60));schedule=CN.propose_schedule(P,R,q)
    if narration_record is not None:
        from narration import chapter_scene_timing as NT
        schedule=NT.schedule_from_reviewed(q,S,R,narration_record)
    need(schedule['status']=='NEEDS REVIEW' and not schedule['unresolved'] and len(schedule['scenes'])==len(env['scenes']),'current exact source-local plan needed for finite surface identities')
    out={}
    for s,l in zip(env['scenes'],schedule['scenes']):
        need(s['scene']==l['scene'] and s['canonical_location']==l['location'] and [p['panel'] for p in s['panels']]==l['panels'] and s['source_units']==[u['id'] for u in l['source']['units']],'foreign local source environment scene or panel scope')
        job=[j for j in jobs if j['subject']['kind']=='location' and j['subject']['canonical_entity']==s['canonical_location']];need(len(job)==1 and any(x['scene']==s['scene'] for x in job[0]['scene_uses']),'foreign canonical source location design work')
        plan=l['plan'];need(len(plan['places'])==1 and next(x['entity'] for x in l['identity'] if x['canonical_id']==s['canonical_location'])==plan['places'][0]['id'],'wrong local source location entity')
        anchor=dict(series=scope['series_id'],chapter=scope['chapter'],edition=scope['edition'],variant=scope['variant'],request_sha256=scope['request_sha256'],context_sha256=scope['context_sha256'],as_of_sha256=scope['as_of_sha256'],reading_sha256=scope['reading_sha256'],scene=s['scene'],canonical_location=s['canonical_location'],location_source_entity=plan['places'][0]['id'],location_design_job=job[0]['job_id'],location_registry_sha256=s['location_registry_sha256'],canonical_scene_sha256=s['canonical_scene_sha256'],local_plan_sha256=plan['plan_sha256'],source_panels=[{k:p[k] for k in ('panel','crop_sha256','analysis_sha256','description_record_sha256','panel_sha256','units')} for p in s['panels']])
        if narration_record is not None:anchor['narration_timing_sha256']=narration_record['timing']['timing_sha256']
        doc=Q.request(W.canon(l['source']),W.canon(plan));out[s['scene']]=dict(anchor=anchor,environment=s,plan=plan,metric_requirements=doc)
    return out

def geometry(d,P):
    PC.keys(d,'objects surfaces anchors','finite chapter set geometry')
    need(d['objects'] and d['surfaces'] and d['anchors'],'missing finite chapter environment geometry')
    # Existing solver independently verifies finite planar supports, winding,
    # transforms, friction and in-bounds finite authoring regions.
    faces,anchors=ML.world(d,P)
    need(set(faces)==set(d['surfaces']) and set(anchors)==set(d['anchors']) and {f['object'] for f in d['surfaces'].values()}=={o['id'] for o in d['objects']},'unused or invented fixed environment object/face')
    need(not {o['id'] for o in d['objects']}&{p['id'] for p in P['characters']+P['props']},'character or movable prop cannot substitute for fixed environment geometry')
    return d

def appearance(d,env,P,G):
    PC.keys(d,'surface_materials palette panel_states','chapter environment appearance reference')
    mats=d['surface_materials'];pal=d['palette'];need(type(mats) is dict and set(mats)==set(G['surfaces']) and type(pal) is dict and pal and set(mats.values())==set(pal),'missing/foreign finite face material or palette')
    declared={x['id']:x['material'] for p in P['places'] for x in p['surfaces']}
    unknown=(None,'','unknown','not stated','unresolved')
    for mat,col in pal.items():BG.ident(mat,'documentary surface material');BG.rgb(col,'documentary source reference RGB');need(mat.casefold() not in ('unknown','not stated','not-stated','unresolved'),'unknown material cannot be calibrated')
    for i,v in mats.items():need(declared[i] in unknown or declared[i]==v,'documentary material contradicts exact independently read source face')
    rows=d['panel_states'];need(type(rows) is list and [r['panel'] for r in rows]==[p['panel'] for p in env['panels']],'missing/reordered exact panel appearance state references')
    result=[]
    for r,p in zip(rows,env['panels']):
        PC.keys(r,'panel analysis_sha256 crop_sha256 weather lighting sky source_claims_sha256','documentary panel environment state')
        claims=dict(environment=p['environment_claims'],facts=p['source_environment_facts'],events=p['source_environment_events'],elements=p['elements'])
        need(r['crop_sha256']==p['crop_sha256'] and r['analysis_sha256']==p['analysis_sha256'] and r['source_claims_sha256']==sha(claims),'stale or foreign exact panel environment claims')
        holds=[]
        for k,aliases in (('weather',('weather',)),('lighting',('lighting','light')),('sky',('sky',))):
            v=r[k];need(v is None or (type(v) is str and v.strip() and v.lower() not in ('unknown','not stated','unresolved')),'invalid documentary environment state')
            claims0=[a['value'] for a in claims['environment'] if a['field'] in aliases]
            if k=='weather':claims0 += [f['value'] for f in claims['facts'] if f['what']=='weather']
            need(not claims0 or (v is not None and all(x==v for x in claims0)),'missing/contradictory explicitly stated panel '+k+' reference')
            if v is None:holds.append(k+'-unknown')
        # Source effect observations/events remain separate actual native
        # obligations; a color or weather label cannot act as a field.
        result.append(dict(**r,unknown_fields=holds,actual_state_verified=False,physical_field_verified=False))
    return dict(surface_materials=mats,palette=pal,panel_states=result)

def scope(q,S,R,source_scope,jobs,documents,*,narration_record=None):
    roster=source_roster(q,S,R,source_scope,jobs,narration_record=narration_record);need(type(documents) is dict and len(documents)==2*len(roster) and len({W.sha(b) for b in documents.values()})==len(documents),'exact distinct geometry and appearance source document per chapter scene occurrence')
    found={}
    for i,raw in documents.items():
        d=W.exact_json(raw,'exact independent chapter environment document');PC.keys(d,'format anchor basis units method origin measurements','chapter environment calibration document')
        a=d['anchor'];scene=a['scene'];k=d['format'];need(scene in roster and k in (GEOMETRY,APPEARANCE) and (scene,k) not in found and a==roster[scene]['anchor'],'foreign or duplicate canonical chapter environment geometry/appearance document')
        need(d['basis']=='rh-yup-m' and d['units']==W.UNITS and d['method'] in ('surveyed-metric','calibrated-reference') and type(d['origin']) is str and d['origin'].strip(),'independent metric/reference documentary evidence only')
        found[(scene,k)]=(d['measurements'],dict(id=i,sha256=W.sha(raw),method=d['method'],anchor_sha256=sha(a)))
    need(set(found)=={(i,k) for i in roster for k in (GEOMETRY,APPEARANCE)},'incomplete canonical environment document scope')
    rows=[]
    for scene,z in roster.items():
        g,gpin=found[(scene,GEOMETRY)];a,apin=found[(scene,APPEARANCE)];G=geometry(g,z['plan']);A=appearance(a,z['environment'],z['plan'],G)
        # Existing source metric procurement checks remain authoritative. A
        # finite set does not settle explicit source dimensions with unbound axes.
        req=z['metric_requirements'];environment_ids={x['id'] for x in req['roles'] if x['role'] in ('place','surface')}
        references=[x for x in req['roles'] if x['id'] in environment_ids]
        pending=[x for x in req['holds'] if x.get('entity') in environment_ids or 'entity' not in x]
        need(not any(x['field']!='material' for row in references for x in row['source_facts']),'exact source place/surface dimensions need separately bound measured axes before documentary approval')
        for row in references:
            for f in row['source_facts']:
                need(row['role']=='surface' and A['surface_materials'].get(row['id'])==f['value'],'unbound or contradictory explicit source environment material')
        rows.append(dict(anchor=z['anchor'],metric_requirements_sha256=req['work_order_sha256'],environment_source_requirements=references,unresolved_metric_scope=pending,geometry_document=gpin,appearance_document=apin,set_geometry=G,surface_materials=A['surface_materials'],palette=A['palette'],panel_states=A['panel_states'],geometry_sha256=sha(G),appearance_sha256=sha(A),source_environment_sha256=sha(z['environment']),complete_hidden_set=False,actual_visibility_verified=False,physical_state_verified=False,production_release=False))
    return rows

def check_kit(binding,scene,local_plan,kit):
    """Future metric consumer: no copied draft, exact same reviewed finite
    geometry/anchors and current local source plan. Additional prop support,
    placement and action parameters need separate existing evidence."""
    need(binding['format']==rules(BIND) and binding['documentary_approved'] is True and binding['production_release'] is False,'exact approved chapter environment documentary binding required')
    hits=[x for x in binding['scenes'] if x['anchor']['scene']==scene];need(len(hits)==1,'missing exact current chapter environment scene');r=hits[0]
    need(local_plan['plan_sha256']==r['anchor']['local_plan_sha256']==X.sha({k:v for k,v in local_plan.items() if k!='plan_sha256'}),'stale or foreign chapter source-local plan')
    need(kit['format']==LA.FORMAT and {k:kit[k] for k in ('objects','surfaces','anchors')}==r['set_geometry'] and sha(r['set_geometry'])==r['geometry_sha256'],'metric set kit differs from exact approved documentary environment geometry')
    need(geometry(r['set_geometry'],local_plan)==r['set_geometry'] and set(r['surface_materials'])==set(kit['surfaces']),'metric finite surface identity differs from exact environment material binding')
    PC.wait(not r['unresolved_metric_scope'],'unresolved independent source metric/environment geometry obligations remain')
    return dict(scene=scene,canonical_location=r['anchor']['canonical_location'],location_source_entity=r['anchor']['location_source_entity'],anchor_sha256=sha(r['anchor']),local_plan_sha256=r['anchor']['local_plan_sha256'],geometry_sha256=r['geometry_sha256'],appearance_sha256=r['appearance_sha256'],geometry_document=r['geometry_document'],appearance_document=r['appearance_document'],surface_materials=r['surface_materials'],palette=r['palette'],panel_states=r['panel_states'],source_environment_sha256=r['source_environment_sha256'],actual_background_layout_approved=False,physical_verified=False)

def producer(c,rec,i,mode,module):
    ds=[o for st in c.project['stages'] if st.get('run')==['{py}',module.WORKER,mode] for o in st.get('makes',[]) if o['id']==i]
    need(ds==[module.declaration(mode,i)] and rec[i][1]['kind']==mode,'exact current chapter private producer required '+i)
    return ds[0]

def live_check_kit(m,c,rec,i,workpin,scene,local_plan,kit):
    """Ordinary future local metric consumer requires actual current signed
    binding replay, not pure helper or raw candidate boolean."""
    from gateset import Ctx
    import sys
    need(i in rec and rec[i][1]['kind']==BIND and rec[i][1]['draft'] is False,'current exact non-draft chapter environment source required')
    with MA.stage_scope(m,c.project,BIND,producer(c,rec,i,BIND,sys.modules[__name__])):
        MA.active(BIND);need(m.source_ok(),'current exact source grant required');PC.approved(c,m,[i])
        PC.wait([x['verdict'] for x in gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i))]==['PASS'],'current exact chapter environment documentary gate refused')
        d=W.exact_json(rec[i][0].read_bytes(),'exact current environment documentary binding')
        need(d['source_work']==workpin and d['source_event']==m.d['source']['event'],'foreign exact current chapter source work or permission')
        return dict(check_kit(d,scene,local_plan,kit),binding=PC.pin(rec[i][1]),source_work=workpin,source_event=d['source_event'])

def review(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(REVIEW);need(m.source_ok(),'current exact authorized canonical chapter source required')
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(REVIEW,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a['draft'] is False for _,a in rec.values()),'exact current non-draft chapter source work and independent environment documents only')
    PC.approved(c,m,ids);wi=next(i for i in ids if rec[i][1]['kind']==C.WORK)
    with MA.stage_scope(m,c.project,C.WORK,producer(c,rec,wi,C.WORK,C)):
        PC.wait([x['verdict'] for x in C.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi))]==['PASS'],'current exact independently reviewed chapter source work refused')
    MA.active(REVIEW)
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'exact canonical chapter environment source')
    def pin(i):return PC.pin(rec[i][1])
    work=read(wi);need(work['format']==C.WORK_RULE and work['source_event']==m.d['source']['event'],'foreign current exact canonical chapter work grant')
    pins={k:work[k] for k in ('source','normalized','reading','chapter_record','research')}
    for k,p in pins.items():need(p['id'] in rec and p['id'] in m._upstream(wi) and pin(p['id'])==p,'foreign chapter source role '+k)
    _,q=source_text.source_text(rec[pins['source']['id']][0].read_bytes(),'chapter-package');roots={}
    from narration import chapter_scene_narration_record as NT
    ti=next((i for i in ids if rec[i][1]['kind']==NT.NARRATOR),None);timing=None
    if ti:
        timing,_=NT.live_schedule(m,c,rec,ti,pin(wi),q,read(pins['normalized']['id']),read(pins['reading']['id']))
        MA.active(REVIEW)
    grants={v['id']:v for v in m.source_scope()['inputs']}
    for i in ids:
        if i in (wi,ti):continue
        a=rec[i][1];need(not a['parents'] and not PC.guarded(a) and i in grants and all(pin(i)[k]==grants[i][k] for k in ('id','kind','version','fp','sha256')),'environment calibration must be exact current authorized independent source-root bytes');roots[i]=rec[i][0].read_bytes();need(W.sha(roots[i])==a['sha256'],'environment document bytes changed')
    rows=scope(q,read(pins['normalized']['id']),read(pins['reading']['id']),work['scene_scope'],work['jobs'],roots,narration_record=timing)
    out=dict(format=rules(REVIEW),source_work=pin(wi),source_authority=work['source_authority'],source=work['source'],chapter_record=work['chapter_record'],source_event=work['source_event'],series=work['scene_scope']['series_id'],chapter=work['scene_scope']['chapter'],calibration_documents=[pin(i) for i in sorted(roots)],scenes=rows,authority='CURRENT_CANONICAL_CHAPTER_ENVIRONMENT_DOCUMENTARY_REVIEW_REQUEST_ONLY',documentary_approved=False,art_approved=False,physical_support_verified=False,metric_placement=False,actual_visibility_verified=False,production_release=False)
    if ti:out['narration_timing']=pin(ti)
    return out

def decision(role,d):
    need(role in (OWNER,REVIEWER) and d['format']==rules(REVIEW),'wrong chapter environment documentary reviewer role')
    return [dict(rule=role,verdict='PASS',observed='Exact independently documented current canonical chapter environment finite geometry, face material, palette and panel state references reviewed for each source scene occurrence; no art, placement, physical support or release approval',scope_sha256=sha(d),scenes_sha256=sha(d['scenes']),source_event=d['source_event'])]
def verify_reviews(m,a,d):
    o=signed(m,a,OWNER,OWNER+'-1','owner');r=signed(m,a,REVIEWER,REVIEWER+'-1','reviewer');grant=m.d['source']
    need(principal_identity(o['by'])==principal_identity(grant['by']) and o['key_id']==grant['key_id'],'chapter environment reviewer owner differs from current source grant')
    need(principal_identity(o['by'])!=principal_identity(r['by']) and o['key_id']!=r['key_id'] and o['evidence']==decision(OWNER,d) and r['evidence']==decision(REVIEWER,d),'distinct exact current chapter environment source documentary approval required')
    return dict(owner_event=o['event'],review_event=r['event'])

def binding(m,c,rec,s,g):
    from gateset import Ctx
    import sys
    MA.active(BIND);need(m.source_ok(),'current exact chapter source grant required')
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(BIND,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a['draft'] is False for _,a in rec.values()),'exact current approved chapter environment documentary review required')
    i=ids[0];a=rec[i][1];PC.approved(c,m,[i])
    with MA.stage_scope(m,c.project,REVIEW,producer(c,rec,i,REVIEW,sys.modules[__name__])):
        PC.wait([x['verdict'] for x in gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i))]==['PASS'],'current chapter environment documentary review replay refused')
        d=review(m,c,rec,PC.selected(a),PC.guarded(a));need(rec[i][0].read_bytes()==W.canon(d)+b'\n','current environment review differs from exact source replay')
    MA.active(BIND);reviews=verify_reviews(m,a,d)
    out=dict(format=rules(BIND),review=PC.pin(a),source_work=d['source_work'],source_authority=d['source_authority'],source=d['source'],chapter_record=d['chapter_record'],source_event=d['source_event'],series=d['series'],chapter=d['chapter'],calibration_documents=d['calibration_documents'],scenes=d['scenes'],reviews=reviews,authority='CURRENT_SIGNED_CANONICAL_CHAPTER_ENVIRONMENT_DOCUMENTARY_SCOPE_ONLY',documentary_approved=True,art_approved=False,physical_support_verified=False,metric_placement=False,actual_visibility_verified=False,production_release=False)
    if 'narration_timing' in d:out['narration_timing']=d['narration_timing']
    return out

def declared_scope(project,o,s,g,rec,mode):
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,mode] and st.get('makes')==[o]]
    need(o==declaration(mode,o['id']) and len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft chapter environment documentary declaration')
    return hits[0]

def stage_metadata(m,root,project,s,g,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'exact private approved canonical chapter environment source scope required')
    MA.active(mode);MA.require(m,project,mode,declared);folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g)
    declared_scope(project,declared,s,g,rec,mode);d=(review if mode==REVIEW else binding)(live,c,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        MA.active(mode);MA.require(live,project,mode,declared)
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.source_ok() and n.d==live.d,'current source, calibration or review changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'chapter intrinsic bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as REC
    return REC.build(mode,False,declared,b,rec,s,g)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='CEI-01' if mode==REVIEW else 'CEI-02'
    def row(v,why):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:300],expected='current independent canonical chapter documentary finite environment geometry/material/appearance only; no placement, physical or art approval',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='exact current authorized source, panel identity, independent calibration docs and owner/reviewer scope',checker=WORKER,checker_version=rules(mode),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in MODES and a['draft'] is False,'exact non-draft documentary environment record')
        MA.active(mode);o=declaration(mode,c.id);MA.require(c.m,c.project,mode,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec,mode)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign exact chapter intrinsic output')
        d=(review if mode==REVIEW else binding)(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g)
        need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'stale current chapter source/environment calibration')
        return row('PASS','exact current chapter documentary scope only, no art or physical/placement authority')
    except (PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)

REGISTRY=[dict(id=i,family='chapter-environment-documentary',department='background',purpose=p,applies_to=['studio'],inputs=[C.WORK,'data',REVIEW,BIND],unit='artifact',tolerance='complete current canonical scene/panel/finite geometry/material/appearance and independent documentary source review scope, no placement/physics',tolerance_source='exact current independently reviewed source work and separate source calibration',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independently reviewed current enrolled source and independent documentary calibration not yet available; fixtures are not production evidence',faults=['chapter_environment_intrinsic:test_two_canonical_environment_document_scopes','chapter_environment_intrinsic:test_registered_private_boundary']) for i,p in [('CEI-01','exact current canonical chapter environment documentary request'),('CEI-02','distinct current independent documentary environment documentary binding')]]
