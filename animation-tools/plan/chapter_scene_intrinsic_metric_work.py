"""Chapter-origin current intrinsic assets to source-local metric procurement.

Only the exact current independently approved canonical chapter work and
actor/prop/environment intrinsic records are accepted in the registered
worker. No draft schedule/CLMS ancestor promotes into this role. Replays the
same canonical source-local plan and uses the existing numeric Q.request.
No placement, motion, physical, narration or render authority.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from assets import chapter_scene_actor_intrinsic as A
from world import chapter_scene_prop_intrinsic as P,chapter_environment_intrinsic as E,precipitation_coordinator as TREE
from series import chapter_scene_asset_source as C,chapter_coverage_record as CV,catalog as CAT
from plan import chapter_scene_native as CN,chapter_scene_assembly as CS,chapter_scene_metric_scope as CLMS,planner as PP
from motion import worker as W,layout_requirements as Q
from finish import production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO
KIND=MODE='chapter-scene-local-metric-work-orders';RULES=KIND+'-1';WORKER='plan/chapter_scene_intrinsic_metric_work.py'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid chapter local metric work identity');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    c=Counter(kinds);base=Counter((C.WORK,A.BIND,E.BIND));return c in (base,base+Counter((P.BIND,)),base+Counter(('approved-chapter-scene-narration-timing',)),base+Counter((P.BIND,'approved-chapter-scene-narration-timing')))
def sha(d):return W.sha(W.canon(d))
def bind_scope(work,workpin,d,kind):
    need(d['format']==kind+'-1' and d['source_work']==workpin and d['source_authority']==work['source_authority'] and d['source']==work['source'] and d['chapter_record']==work['chapter_record'] and d['source_event']==work['source_event'] and d['series']==work['scene_scope']['series_id'] and d['chapter']==work['scene_scope']['chapter'],'foreign exact current canonical chapter intrinsic/source work scope')
    need(d['metric_placement'] is False and d['production_release'] is False,'intrinsic record cannot approve metric placement or release')

def actor_occurrences(j):
    return [dict(scene=u['scene'],panel=p['panel'],crop_sha256=p['crop_sha256'],entity=p['entity'],index=p['index'],global_frames=u['global_frames']) for u in j['scene_uses'] for p in u['panels']]

def compile_scope(q,S,R,work,workpin,actors,actorpin,props,proppin,propgeometry,env,envpin,*,narration_record=None,narrationpin=None):
    """Pure source/role mapping, not signature or approval verification."""
    scope=C.source_scope(q,S,R);jobs=C.jobs(scope);need(work['scene_scope']==scope and work['jobs']==jobs and work['format']==C.WORK_RULE and work['production_release'] is False,'foreign current independently reviewed canonical chapter work')
    for d,pin,k in ((actors,actorpin,A.BIND),(env,envpin,E.BIND)):
        need(pin['kind']==k,'wrong exact current chapter intrinsic role');bind_scope(work,workpin,d,k)
    need(actors['authority']=='APPROVED_CURRENT_CHAPTER_ACTOR_INTRINSIC_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE' and actors['physical_state_verified'] is False and actors['provider_authorized'] is False,'wrong chapter actor intrinsic authority')
    need(env['authority']=='CURRENT_SIGNED_CANONICAL_CHAPTER_ENVIRONMENT_DOCUMENTARY_SCOPE_ONLY' and env['documentary_approved'] is True and not env['art_approved'] and not env['physical_support_verified'],'wrong chapter environment documentary authority')
    by={j['subject']['source_entity']:j for j in jobs};want_actor={i for i,j in by.items() if j['subject']['kind']=='character'};want_props={i for i,j in by.items() if j['subject']['kind']=='prop'}
    aa={r['source_entity']:r for r in actors['actors']};need(len(aa)==len(actors['actors']) and set(aa)==want_actor,'missing/duplicate/foreign actual approved canonical chapter actor roster')
    for i,r in aa.items():
        j=by[i];known=j['source_state_candidate'];need(isinstance(known,dict) and bool(known.get('state')) and r['state_evidence']==known and r['state']==known['state'],'unknown or stale current canonical chapter actor state')
        need(r['source_work_job']==j['job_id'] and r['canonical_entity']==j['subject']['canonical_entity'] and r['asset_actor']==j['subject']['asset_actor'] and r['source_panel_occurrences']==actor_occurrences(j),'foreign actor identity or missing current source panel occurrence')
        asof=(q['chapter_context'].get('world_reference') or {}).get('catalog_as_of') or {}
        heights=[f for f in asof.get('facts',[]) if f.get('kind')=='fact' and f.get('subject')==r['canonical_entity'] and f.get('field') in ('height-m','height_m') and f.get('spans')]
        need(len(heights)==1 and heights[0]['id']==r['height_fact'] and heights[0]['value']==r['height_m'] and not any(f.get('subject')==r['canonical_entity'] and f.get('field') in ('height-m','height_m') for f in asof.get('conflicts',[])),'foreign or missing current actor source height fact')
        need(r['rig']['kind']=='skeleton' and r['articulation']['kind']=='articulation' and r['sheet']['kind']=='character-sheet' and r['pack']['kind']=='asset-pack' and W.ishex(r['source_geometry_sha256']) and type(r['height_m']) in (float,int) and r['height_m']>0,'current approved actor exact rig and articulation required')
    if want_props:
        need(props is not None and proppin is not None and propgeometry is not None and proppin['kind']==P.BIND,'source chapter owes exact approved complete prop intrinsic binding')
        bind_scope(work,workpin,props,P.BIND);need(props['authority']=='CURRENT_SIGNED_CANONICAL_CHAPTER_PROP_INTRINSIC_DOCUMENTARY_SCOPE_ONLY' and props['documentary_metric_approved'] is True and not props['art_approved'] and not props['physical_support_verified'],'wrong canonical prop documentary authority')
        pp={r['source_entity']:r for r in props['fields']};need(len(pp)==len(props['fields']) and set(pp)==want_props and set(propgeometry['props'])==want_props,'missing/duplicate/foreign current approved prop geometry')
        for i,r in pp.items():
            j=by[i];need(r['source_work_job']==j['job_id'] and r['canonical_entity']==j['subject']['canonical_entity'] and r['source_anchor_sha256']==P.sha(P.source_anchor(scope,j)) and r['source_panels']==j['source_panels'] and r['scene_occurrences']==[u['scene'] for u in j['scene_uses']] and r['intrinsic_sha256']==sha(propgeometry['props'][i]),'foreign current approved prop identity/calibration or source panel occurrences')
    else:
        need(props is None and proppin is None and propgeometry is None,'foreign prop binding on chapter with no prop roster');pp={}
    original=PP.make(S,reading=R,delivery_rates=(24,48,60));schedule=CN.propose_schedule(original,R,q)
    from narration import chapter_scene_timing as NT
    if narration_record is not None:
        need(narrationpin is not None and narrationpin['kind']=='approved-chapter-scene-narration-timing' and narrationpin['sha256']==W.sha(W.canon(narration_record)+b'\n') and env.get('narration_timing')==narrationpin and narration_record['work']==workpin and narration_record['source_event']==work['source_event'],'current approved narrator clock and newly reviewed exact timed environment documents required')
        schedule=NT.schedule_from_reviewed(q,S,R,narration_record)
    else:need(narrationpin is None and 'narration_timing' not in env,'timed environment cannot enter natural source plan')
    local=CLMS.compile_scope(q,S,R,scope,jobs,schedule,narration_record=narration_record)
    environmental=E.source_roster(q,S,R,scope,jobs,narration_record=narration_record)
    ev={r['anchor']['scene']:r for r in env['scenes']};need(len(ev)==len(env['scenes']) and set(ev)==set(environmental)=={s['scene'] for s in local['scenes']},'missing/duplicate/foreign exact scene environment documentary binding')
    rows=[]
    for s,l in zip(local['scenes'],schedule['scenes']):
        scene=s['scene'];need(l['scene']==scene and l['plan']['plan_sha256']==s['local_plan_sha256'],'foreign local plan')
        er=ev[scene];er0=environmental[scene];need(er['anchor']==er0['anchor'] and er['metric_requirements_sha256']==er0['metric_requirements']['work_order_sha256'],'same canonical source location occurrence and independently derived local metric scope required')
        kit=dict(format=E.LA.FORMAT,**er['set_geometry']);ex=E.check_kit(env,scene,l['plan'],kit)
        qreq=Q.request(W.canon(l['source']),W.canon(l['plan']));need(qreq==er0['metric_requirements'],'chapter metric procurement request differs from current local plan')
        arows=[];prows=[]
        for e in s['entities']:
            i=e['source_entity']
            if e['kind']=='character':
                a=aa[i];arows.append({k:a[k] for k in ('source_entity','canonical_entity','asset_actor','source_work_job','source_geometry_sha256','height_m','rig','articulation','sheet','pack','adoption','source_panel_occurrences')})
            elif e['kind']=='prop':
                p=pp[i];prows.append({k:p[k] for k in ('source_entity','canonical_entity','source_work_job','source_anchor_sha256','source_panels','scene_occurrences','intrinsic_sha256','geometry','material')})
        need({x['source_entity'] for x in arows}=={x['id'] for x in l['plan']['characters']} and {x['source_entity'] for x in prows}=={x['id'] for x in l['plan']['props']},'local character/prop intrinsic roster differs')
        rows.append(CN.sealed(dict(scene=scene,source_location=s['canonical_location'],canonical_location=s['canonical_location'],location_source_entity=ex['location_source_entity'],source_units=s['source_units'],source_panels=s['panels'],source_events=s['source_events'],source_action_map=s['source_action_map'],local_source_scope_sha256=s['scene_scope_sha256'],local_record_sha256=l['local_sha256'],local_plan_sha256=l['plan']['plan_sha256'],original_global_frames=s['original_global_frames'],global_frames=s['new_global_frames'],local_native_range=s['local_native_range'],source_panel_roles=s['source_panel_roles'],shots=s['shots'],actor_intrinsics=arows,prop_intrinsics=prows,environment_intrinsic=dict(ex,binding=envpin),metric_request=qreq,opening_coordinates=None,metric_placement=False,physical_transfer=None,physical_verified=False,production_ready=False),'scene_work_sha256'))
    d=dict(format=RULES,origin='canonical-chapter-panels',source_work=workpin,actor_binding=actorpin,prop_binding=proppin,environment_binding=envpin,source=work['source'],normalized=work['normalized'],reading=work['reading'],chapter_record=work['chapter_record'],source_event=work['source_event'],series=scope['series_id'],chapter=scope['chapter'],request_sha256=q['request_sha256'],source_plan_sha256=original['plan_sha256'],source_scene_scope_sha256=local['scope_sha256'],schedule_sha256=schedule['schedule_sha256'],clock=dict(plan_fps=24,native_hz=[240,1],new_plan_frames=schedule['new_frames'],exports=schedule['exports'],authority='NEW_NATURAL_LOCAL_PROPOSAL_NOT_MEASURED_NARRATION' if narration_record is None else NT.MEASURED),scenes=rows,edits=schedule['edits'],authority='CURRENT_CHAPTER_INTRINSIC_TO_LOCAL_METRIC_PROCUREMENT_ONLY',actual_source_coverage_verified=False,metric_placement=False,physical_verified=False,provider_authorized=False,production_release=False)
    if narration_record is not None:d.update(narration_timing=narrationpin,narration_record=narration_record)
    return CN.sealed(d,'scope_sha256')

def coverage(q,ctx,S,R):
    """Actual independent authorized chapter panel mapping, no visual witness."""
    p=PP.make(S,reading=R,delivery_rates=(24,48,60));a=CS.compile(p,q);d=CV.downstream(p,q,a)
    kw={k:ctx[k] for k in ('resolver','verify','manifests')};report=CAT.coverage(ctx['catalog'],ctx['n'],d,ctx['at'],**kw);panels=q['chapter_context']['panels']
    need([r['unit'] for r in report['rows']]==[p['panel'] for p in panels],'canonical source coverage lost/reordered panels')
    for r,panel in zip(report['rows'],panels):
        need(r['authorization']=='authorized' and r['status']==('omitted' if panel['credit_only'] else 'covered') and r['detail'],'missing/unauthorized source panel or omitted art panel')
        if not panel['credit_only']:need(all(x.startswith('shot:') for x in r['detail']),'source art panel not mapped through actual canonical source shots')
    need(not any(r['verdict']=='FAIL' for r in report['findings']),'current independently replayed canonical source panel coverage failed')
    h=ctx['asof'];events=[e for e in h['facts']+h['superseded'] if e['kind']=='event' and any(s['chapter']==ctx['n'] for s in e['spans'])]
    semantic=CAT.semantics(ctx['catalog'],ctx['n'],CAT.plan_events(p,q['chapter_context']['reader_unit_map']),ctx['at'],**kw) if events else []
    need(not any(r['verdict'] not in ('PASS','NOT APPLICABLE') for r in semantic),'current independently recorded canonical story events unresolved')
    return dict(source_plan_sha256=p['plan_sha256'],assembly_sha256=a['assembly_sha256'],downstream=d,source_coverage=report,semantic_findings=semantic,authority='CURRENT_CANONICAL_SOURCE_PANEL_READER_BEAT_SHOT_MAPPING_ONLY_NO_VISUAL_OR_NARRATION_APPROVAL')

def producer(c,rec,i,mode,module):
    d=[o for st in c.project['stages'] if st.get('run')==['{py}',module.WORKER,mode] for o in st.get('makes',[]) if o['id']==i]
    need(d==[module.declaration(mode,i)] and rec[i][1]['kind']==mode and rec[i][1]['draft'] is False,'foreign exact current chapter intrinsic predecessor '+i)
    return d[0]
def derive(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a['draft'] is False for _,a in rec.values()) and m.source_ok(),'exact approved chapter intrinsic source roles, no draft ancestor or foreign guard')
    PC.approved(c,m,ids);by={rec[i][1]['kind']:i for i in ids}
    wi,ai,ei=(by[k] for k in (C.WORK,A.BIND,E.BIND));pi=by.get(P.BIND);from narration import chapter_scene_narration_record as NT
    ti=by.get(NT.NARRATOR)
    def pin(i):return PC.pin(rec[i][1])
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'exact current registered chapter intrinsic source')
    modules=[(wi,C.WORK,C),(ai,A.BIND,A),(ei,E.BIND,E)]+([(pi,P.BIND,P)] if pi else [])
    for i,mode,module in modules:
        with MA.stage_scope(m,c.project,mode,producer(c,rec,i,mode,module)):
            PC.wait([r['verdict'] for r in module.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i))]==['PASS'],'current independent canonical chapter intrinsic/source gate held '+i)
    MA.active(MODE);work=read(wi);actor=read(ai);env=read(ei);prop=read(pi) if pi else None
    need(work['source_event']==m.d['source']['event'],'foreign current source grant')
    for k in ('source','normalized','reading','chapter_record','research'):
        q=work[k];need(q['id'] in m._upstream(wi) and q['id'] in rec and pin(q['id'])==q,'foreign exact current source cohort '+k)
    q,ctx=CV.registered_context(m,c.root,c.project,work['chapter_record']['id'],work['source']['id']);S=read(work['normalized']['id']);R=read(work['reading']['id']);timing=None
    if ti:
        timing,_=NT.live_schedule(m,c,rec,ti,pin(wi),q,S,R)
        MA.active(MODE)
    # Actual independent rig and prop geometry bytes are the provenance of
    # each intrinsic pin, not a shape copied or resized into a local scene.
    for a in actor['actors']:
        for k in ('rig','sheet','articulation','pack','adoption'):
            p=a[k];need(p['id'] in m._upstream(ai) and p['id'] in rec and pin(p['id'])==p,'wrong current actor intrinsic ancestor '+k)
        rig=read(a['rig']['id']);need(rig['character']==a['asset_actor'] and rig['fixture'] is False and C.sha(rig)==a['source_geometry_sha256'],'wrong or diagnostic exact chapter rig geometry')
    geometry=None
    if prop:
        p=prop['geometry'];need(p['id'] in m._upstream(pi) and p['id'] in rec and pin(p['id'])==p and rec[p['id']][1]['kind']=='data','foreign exact prop geometry root')
        geometry=read(p['id'])
    docpins={p['id']:p for p in env['calibration_documents']};need(len(docpins)==len(env['calibration_documents']),'duplicate current chapter environment document pin')
    for e in env['scenes']:
        for k in ('geometry_document','appearance_document'):
            p=e[k];need(p['id'] in m._upstream(ei) and p['id'] in rec and p['id'] in docpins and pin(p['id'])==docpins[p['id']] and p['sha256']==docpins[p['id']]['sha256'] and rec[p['id']][1]['kind']=='data','wrong current source environment documentary ancestor')
    d=compile_scope(q,S,R,work,pin(wi),actor,pin(ai),prop,pin(pi) if pi else None,geometry,env,pin(ei),narration_record=timing,narrationpin=pin(ti) if ti else None)
    proof=coverage(q,ctx,S,R);need(proof['source_plan_sha256']==d['source_plan_sha256'],'foreign canonical chapter panel coverage plan')
    o={k:v for k,v in d.items() if k!='scope_sha256'};o.update(source_panel_crosswalk=proof,actual_source_coverage_verified=True,source_coverage_authority='CURRENT_CANONICAL_PANEL_MAPPING_ONLY_NO_VISUAL_AUDIO_OR_FILM_AUTHORITY')
    return CN.sealed(o,'scope_sha256')

def declared_scope(project,o,s,g,rec):
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(o==declaration(o['id']) and len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact current non-draft chapter intrinsic metric procurement declaration')
    return hits[0]

def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'exact independently signed private current chapter intrinsic metric scope required')
    MA.active(MODE);MA.require(m,project,MODE,declared);folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g)
    declared_scope(project,declared,s,g,rec);d=derive(live,c,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.source_ok() and n.d==live.d,'current chapter intrinsic/semantic source scope changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'current chapter local metric procurement bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as REC
    return REC.build(MODE,False,declared,b,rec,s,g)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,why):return [dict(rule='CILM-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:300],expected='current exact canonical chapter intrinsic and source-local metric procurement only; no numeric placement, physical/narration/visual approval',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='current canonical chapter source and actual signed independent actor/prop/environment intrinsic identity gates and source panel mapping',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(a['kind']==KIND and a['draft'] is False,'exact non-draft source metric procurement record');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign chapter local metric procurement output')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g)
        need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'stale current chapter intrinsic/semantic work')
        return row('PASS','exact current chapter intrinsic source and local metric work only; independent metric/physical/narration/visual approval separately owed')
    except (PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='CILM-01',family='chapter-local-metric-procurement',department='planning',purpose='actual current canonical source and approved actor/prop/environment intrinsic procurement without metric placement',applies_to=['studio'],inputs=[C.WORK,A.BIND,P.BIND,E.BIND,KIND],unit='artifact',tolerance='exact current source panel/actor/prop/environment and independent local metric work roster',tolerance_source='current authorized canonical reader/source/independent intrinsic gates and exact common local plan',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independently approved current source actor artwork, prop/set calibration and live reviewer enrollment not available; pure fixtures are not actual gate authority',faults=['chapter_scene_intrinsic_metric_work:test_exact_current_source_local_metric_roster','chapter_scene_intrinsic_metric_work:test_no_private_scope'])]
