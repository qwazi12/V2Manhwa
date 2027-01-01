"""Canonical chapter-origin bridge to local metric procurement.

The same natural local plan and native solver are used, but original-series
identity and panel authority never become original typed-story authority.
A source work order is not an intrinsic asset, metric calibration or approval.
"""
from plan import chapter_scene_assembly as CS, chapter_scene_native as CN, planner as PP, schema as X
from series import chapter_scene_asset_source as C, chapter_coverage_record as COV
from motion import worker as W
from studio import media_authority as MA
from finish import production_cel_worker as CW
from world import precipitation_coordinator as TREE
from grey3d.motion3_clock import MotionClock
from fractions import Fraction

FORMAT='chapter-local-metric-scope-1'
class Refused(ValueError):pass
def need(ok,why):
    if not ok:raise Refused(why)

def compile_scope(request,source,reading,scene_scope,design_jobs,schedule,*,narration_record=None):
    """Exact deterministic source-to-local scope; no independent authority claim."""
    need(scene_scope==C.source_scope(request,source,reading) and design_jobs==C.jobs(scene_scope),'foreign or stale chapter source/design work')
    P=PP.make(source,reading=reading,delivery_rates=(24,48,60));assembly=CS.compile(P,request)
    need(scene_scope['scene_assembly_sha256']==assembly['assembly_sha256'],'chapter source asset assembly differs')
    from narration import chapter_scene_timing as NT
    expected=CN.propose_schedule(P,reading,request) if narration_record is None else NT.schedule_from_reviewed(request,source,reading,narration_record)
    need(schedule==expected and schedule['status']=='NEEDS REVIEW' and not schedule['unresolved'] and schedule['production_blocking'] is True,'current exact local natural schedule required')
    need(len(assembly['scenes'])==len(schedule['scenes'])==len(scene_scope['scenes']),'missing chapter scene occurrence')
    by={x['subject']['canonical_entity']:x for x in design_jobs}
    need(len(by)==len(design_jobs),'duplicate chapter entity work')
    A={x['id']:x for x in P['actions']};M={x['unit']:x['panel'] for x in request['chapter_context']['reader_unit_map']};seen=[];acts=[];rows=[];cursor=0
    for old,local,sc in zip(assembly['scenes'],schedule['scenes'],scene_scope['scenes']):
        sid=old['id'];need(sid==local['scene']==sc['scene'] and old['location']==local['location']==sc['source_location'],'foreign chapter scene/location')
        need(old['panel_ids']==local['panels']==sc['panel_ids'] and old['source_units']==sc['source_units']==[u['id'] for u in local['source']['units']],'panel or independent source unit lost/reordered')
        need(old['window']['plan_frames']==local['prior_global_frames']==sc['global_frames'],'original canonical panel clock drift')
        ids=[z['global_action'] for z in local['action_map']];need(ids==sc['source_action_ids'] and ids==[x['source_action']['id'] for x in old['actions']],'local action coverage differs')
        events=[A[i]['event'] for i in ids if A[i]['role']=='told'];need(events==sc['source_events'],'source events missing')
        identities={x['entity']:x['canonical_id'] for x in local['identity']};need(len(identities)==len(local['identity']),'duplicate local identity')
        kinds={k:{identities[x['id']] for x in local['plan'][v]} for k,v in [('character','characters'),('prop','props'),('location','places')]}
        need(kinds['character']==set(sc['actor_entities']) and kinds['prop']==set(sc['prop_entities']) and kinds['location']=={sc['source_location']},'local actor/prop/place identity differs from actual canonical panel source')
        refs=[]
        for ident,cid in sorted(identities.items()):
            need(cid in by and by[cid]['subject']['source_entity']==ident,'chapter intrinsic design work identity mismatch')
            job=by[cid];uses=[x for x in job['scene_uses'] if x['scene']==sid]
            need(len(uses)==1 and uses[0]['global_frames']==sc['global_frames'] and uses[0]['location']==sc['source_location'],'chapter entity work lacks exact source occurrence')
            need(all(x['panel'] in sc['panel_ids'] and x['entity']==cid for x in uses[0]['panels']),'foreign entity panel evidence')
            kind=job['subject']['kind'];required={'character':['CURRENT_APPROVED_PER_PANEL_APPEARANCE_AND_C2_C3_RIG','EXACT_ACTOR_SCALE_METRIC_PLACEMENT_SUPPORT_AND_CALIBRATION'],'prop':['CURRENT_APPROVED_SOURCE_PROP_DESIGN_AND_INTRINSIC_GEOMETRY_MATERIAL_MASS','EXACT_LOCAL_FLOOR_OR_SUPPORT_PLACEMENT_CONTACT_CALIBRATION'],'location':['CURRENT_APPROVED_FINITE_LOCAL_SET_GEOMETRY_SCALE_MATERIAL_LIGHT','EXACT_LOCAL_CAMERA_SUPPORT_OBSTACLE_AND_ENVIRONMENT_CONTACT_SCOPE']}[kind]
            refs.append(dict(source_entity=ident,canonical_entity=cid,kind=kind,asset_actor=job['subject']['asset_actor'],design_job=job['job_id'],registry=job['registry'],panel_uses=uses[0]['panels'],source_actions=uses[0]['source_actions'],source_state_candidate=uses[0]['current_state_candidate'],required=required,intrinsic=None,metric_placement=None,verified=False))
        a,b=local['new_global_frames'];need(a==cursor and b>a and (b-a)==local['plan']['timing']['frames'],'local natural editorial time mismatch');cursor=b
        C0=MotionClock(Fraction(240),(b-a)*10+1)
        shots=[]
        for sh,s in zip(local['shots'],local['plan']['shots']):
            need(sh['local_shot']==s['id'] and sh['local_frames']==s['f'] and sh['units']==s['units'],'foreign local shot')
            need(sh['panels'] and all(p in sc['panel_ids'] for p in sh['panels']) and {M[u] for u in sh['units']}==set(sh['panels']),'local shot omits source panel context')
            lo,hi=s['f'];need(all(lo*10%C0.export_step(r)==hi*10%C0.export_step(r)==0 for r in CS.RATES),'local shot clock not common')
            shots.append(dict(local_shot=s['id'],local_frames=[lo,hi],new_global_frames=[a+lo,a+hi],source_units=sh['units'],panels=sh['panels'],focus=s['focus'],body=s['part'],camera_approved=False))
        need(len(shots)==len(local['plan']['shots']) and {p for sh in shots for p in sh['panels']}==set(sc['panel_ids']),'missing chapter local shot/panel inventory')
        seen+=sc['panel_ids'];acts+=ids
        rows.append(CN.sealed(dict(scene=sid,canonical_location=sc['source_location'],source_units=sc['source_units'],panels=sc['panel_ids'],source_events=events,source_action_map=local['action_map'],source_plan_sha256=P['plan_sha256'],local_plan_sha256=local['plan']['plan_sha256'],local_record_sha256=local['local_sha256'],original_global_frames=sc['global_frames'],new_global_frames=[a,b],local_native_range=[0,(b-a)*10],native_samples=C0.samples_n,shots=shots,entities=refs,source_panel_roles=sc['panel_roles'],physical_transfer=None,required=['CURRENT_CHAPTER_ORIGIN_INTRINSIC_REVIEW','EXACT_LOCAL_METRIC_LAYOUT_AUTHORING_AND_REVIEW','INDEPENDENT_NARRATION_CLOCK_AND_CROSS_SCENE_STATE','NATIVE_MOTION_CAMERA_WORLD_AND_PHYSICAL_GATES'],metric_approved=False,production_ready=False),'scene_scope_sha256'))
    need(seen==[p for p in request['chapter_context']['ordered_panels'] if p not in scene_scope['excluded_panels']] and acts==[x['id'] for x in P['actions']] and cursor==schedule['new_frames'],'missing source panel/action/editorial terminal')
    return CN.sealed(dict(format=FORMAT,origin='canonical-chapter-panels',series_id=scene_scope['series_id'],chapter=scene_scope['chapter'],request_sha256=request['request_sha256'],context_sha256=scene_scope['context_sha256'],assembly_sha256=assembly['assembly_sha256'],schedule_sha256=schedule['schedule_sha256'],design_scope_sha256=X.sha(scene_scope),design_jobs_sha256=X.sha(design_jobs),source_plan_sha256=P['plan_sha256'],reading_sha256=X.sha(reading),original_plan_frames=P['timing']['frames'],new_plan_frames=cursor,clock_authority='EXPLICIT_NEW_NATURAL_LOCAL_PROPOSAL_NOT_MEASURED_NARRATION' if narration_record is None else NT.MEASURED,scenes=rows,excluded_credits=scene_scope['excluded_panels'],edits=schedule['edits'],exports=schedule['exports'],provider_authorized=False,intrinsic_approved=False,metric_approved=False,physical_verified=False,production_blocking=True,production_release=False),'scope_sha256')

def registered(m,root,project,ids):
    """Replay actual selected source work + schedule + chapter coverage.
    Source design work must be independently live and authorized. Schedule and
    coverage remain draft and can never enter original typed-story runtime.
    """
    from plan import chapter_native_record as NR,chapter_scene_record as SR
    from studio import media_authority as MA
    from finish import production_cels as PC
    from gateset import Ctx
    from series import source_text
    from manifest import Manifest
    need(len(ids)==len(set(ids)),'duplicate chapter local scope role')
    A=m.d['artifacts'];roles={}
    for i in ids:
        need(i in A,'unknown chapter local scope role')
        k=A[i]['kind']
        if k=='code':continue
        need(k not in roles,'ambiguous chapter local scope role');roles[k]=i
    need(set(roles)=={C.WORK,NR.SCHEDULE,COV.KIND},'exact selected chapter design work, natural schedule and source panel coverage required')
    wi,ni,ci=(roles[k] for k in (C.WORK,NR.SCHEDULE,COV.KIND))
    need(A[wi]['draft'] is False and A[ni]['draft'] is True and A[ci]['draft'] is True and m.source_ok(),'current source work and explicit draft chapter schedule/coverage only')
    stages=[o for st in project['stages'] if st.get('run')==['{py}',C.WORKER,C.WORK] for o in st.get('makes',[]) if o['id']==wi]
    need(stages==[C.declaration(C.WORK,wi)],'actual exact chapter source design work producer required')
    with MA.stage_scope(m,project,C.WORK,stages[0]):
        findings=C.gate(Ctx(root,project,m.file(wi),m=m,id=wi))
        need([x['verdict'] for x in findings]==['PASS'],'current exact independently reviewed chapter design work refused')
    work=NR.read(m,wi);need(work['format']==C.WORK_RULE and work['source_event']==m.d['source']['event'],'wrong current canonical chapter work source grant')
    pins={k:work[k] for k in ('source','normalized','reading','chapter_record','research')}
    for k,p in pins.items():need(p['id'] in A and PC.pin(A[p['id']])==p,'stale exact chapter work '+k)
    direct=set(NR.direct(m,ni));need(direct=={ci,*[p['id'] for p in pins.values()],*([i for i in direct if A[i]['kind']==SR.SOURCE])} and len(direct)==7,'natural schedule not exact canonical source/work/coverage parent scope')
    source_plan=[i for i in direct if A[i]['kind']==SR.SOURCE];need(len(source_plan)==1,'exact compiled canonical chapter source plan required')
    cov= COV.selected(m,root,project,NR.direct(m,ci));NR.exact(m,ci,cov)
    schedule=NR.schedule_record(m,root,project,ni)
    need(cov['source_plan_sha256']==schedule['source_plan_sha256'] and cov['request_sha256']==schedule['request_sha256'] and not any(r['verdict']=='FAIL' for r in cov['coverage']['findings']+cov['semantic_findings']),'actual current source panel coverage failed')
    raw=m.file(pins['source']['id']).read_bytes();_,q=source_text.source_text(raw,'chapter-package')
    scope=compile_scope(q,NR.read(m,pins['normalized']['id']),NR.read(m,pins['reading']['id']),work['scene_scope'],work['jobs'],schedule)
    need(cov['assembly_sha256']==scope['assembly_sha256'],'canonical chapter panel coverage not from exact chapter edit assembly')
    # No late source permission or parent change allowed.
    fresh=Manifest(m.path,project=m.project,trust=m.trust)
    need(fresh.d==m.d and fresh.source_ok(),'chapter origin scope changed during verification')
    return CN.sealed(dict(format='registered-chapter-local-metric-scope-1',source_event=work['source_event'],inputs={k:PC.pin(A[i]) for k,i in roles.items()},chapter_source=pins,scope=scope,authority='SOURCE_PANEL_AND_LOCAL_METRIC_PROCUREMENT_ONLY',production_blocking=True,production_release=False),'registered_scope_sha256')

KIND=MODE='chapter-local-metric-scope';RULES='registered-'+FORMAT;WORKER='plan/chapter_scene_metric_scope.py'
def declaration(i):
    from studio import role_output as RO
    from finish import production_cels as PC
    need(PC.AD.ident(i),'invalid current chapter local metric scope ID')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))

def roles(kinds):
    from collections import Counter
    from plan import chapter_native_record as NR
    return Counter(kinds)==Counter((C.WORK,NR.SCHEDULE,COV.KIND))

def declared_scope(project,o,s,g,rec):
    ids=[i for i in s if rec[i][1]['kind']!='code']
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(o==declaration(o['id']) and len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])==set(ids) and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact current chapter draft scope declaration/roles')
    return hits[0],ids

def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    from studio import media_authority as MA,scene_runtime_receipts as REC
    from finish import production_cel_worker as CW
    from world import precipitation_coordinator as TREE
    need(approved_media is True,'exact independently signed private chapter scope required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g)
    _,ids=declared_scope(project,declared,s,g,rec)
    d=registered(live,root,project,ids);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.source_ok() and n.d==live.d,'source/coverage/current scene work changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'chapter local source metric scope bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return REC.build(MODE,True,declared,b,rec,s,g)

def gate(c):
    from studio import media_authority as MA
    from finish import production_cels as PC
    from manifest import Manifest
    from pathlib import Path
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current independently approved chapter source identity, draft actual local source plan and coverage only; no art or physical approval',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='exact current registered canonical chapter panel and local source scope replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is True,'chapter local metric procurement is draft only')
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a)
        st,ids=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign exact chapter metric work output')
        d=registered(m,c.root,c.project,ids);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'stale canonical chapter scope or altered output')
        return [row('CLMS-01','PASS','exact current source/panel/identity/local timing procurement scope'),row('CLMS-02','NEEDS REVIEW','current per-panel source-design/intrinsic review, exact local metric geometry, independent measured narration and native physical/visual gates separately required')]
    except (PC.Hold,MA.Refused) as e:return [row('CLMS-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('CLMS-01','FAIL',e)]

REGISTRY=[dict(id=i,family='chapter-local-metric-scope',department='planning',purpose=p,applies_to=['studio'],inputs=[C.WORK,'chapter-native-schedule',COV.KIND,KIND],unit='artifact',tolerance='exact registered chapter source and independently current scene/metric procurement scope',tolerance_source='canonical panel/cast/source design work and exact independent natural schedule, never approved metric/physical authority',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independently reviewed live chapter design source and private source permission not available; pure source fixtures are not gate evidence',faults=['chapter_scene_metric_scope:test_one_and_many_scene_source_bound_metric_scope','chapter_scene_metric_scope:test_registered_private_boundary']) for i,p in [('CLMS-01','exact chapter-origin local metric work source scope'),('CLMS-02','local intrinsic, calibration, physical and measured narration authority remains owed')]]
