"""Complete original-source local environment evidence work roster.

Only source/metric/camera diagnostic references. Each independently checked
scene retains its local world, source event clocks and delivery uses. Geometry
references can share within an exact local role/state scope; unknown material,
lighting or weather cannot establish cross-scene appearance equivalence.
No actual plates, rendered visibility, FX, provider or release.
"""
from collections import Counter,defaultdict
from pathlib import Path
from manifest import Manifest
from motion import scene_runtime as RT,worker as W
from plan import scene_metric_work as M,story_scene_assembly as SA
from world import scene_environment_input as E,scene_environment_views as V,scene_environment_requirements as Q,precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO
from grey3d.motion3_clock import MotionClock,exact_index,rational
KIND=MODE='typed-scene-local-environment-roster';RULES=KIND+'-2';WORKER='world/scene_environment_roster.py'
need=PC.need;wait=PC.wait

def declaration(i):
    need(PC.AD.ident(i),'invalid complete source-local environment roster id');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    c=Counter(kinds);n=c.pop(E.KIND,0);return n>=1 and c==Counter({M.KIND:1,V.KIND:n})
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact source environment roster record')
def digest(d):return W.sha(W.canon(d))
def scope(work,wp,source,reading,envs,views):
    """Pure whole-source scope from independently verified current parents.
    Exact original reader/source scene assembly is rederived, not a guessed
    count, scene label or time. Source-approved appearance is not present."""
    need(work['format']==M.RULES and work==SA.seal({k:v for k,v in work.items() if k!='work_sha256'},'work_sha256') and wp['kind']==M.KIND and work['production_release'] is False and work['physical_state_verified'] is False,'foreign/stale whole-source metric work')
    assembly=SA.compile(source,reading);need(assembly['assembly_sha256']==work['assembly_sha256'] and assembly['clock']==work['clock'],'current independently compared source assembly differs')
    scenes=work['scenes'];clock=work['clock'];want=assembly['scenes'];need(len(want)==len(scenes)>=1,'complete source scene metric roster required')
    def index(records,kind):
        need(type(records) is list and len(records)==len(scenes) and len({p['id'] for p,d in records})==len(records) and all(p['kind']==kind for p,d in records),'missing or duplicate actual local environment record')
        by={d['scene']:(p,d) for p,d in records};need(len(by)==len(records) and set(by)=={j['scene'] for j in scenes},'missing, foreign or duplicate source-local scene')
        return by
    es=index(envs,E.KIND);vs=index(views,V.KIND);need(not {p['id'] for p,d in envs}&{p['id'] for p,d in views},'aliased environment and view identities')
    native=MotionClock(clock['native_hz'],clock['native_samples']);step=exact_index(native.hz/rational(clock['plan_fps'],positive=True),'global source/native frame ratio');need(clock['plan_frames']*step==native.terminal_i,'foreign whole-source native duration')
    rates=sorted(int(r) for r in clock['exports']);need(rates and set(rates)<={24,48,60},'foreign delivery rates')
    steps={r:native.export_step(r) for r in rates};need(all(clock['exports'][str(r)]*steps[r]==native.terminal_i for r in rates),'foreign whole-source delivery counts')
    out=[];requests=[];reference_groups=[];uses=[];cuts=[];units=[];events=[];cursor=0;ids=set();seen={r:set() for r in rates}
    for j,s in zip(scenes,want):
        sid=j['scene'];need(sid==s['id'] and j['source_location']==s['location'] and j['source_units']==s['source_units'] and j['source_events']==[e['id'] for e in s['reading']['events']] and j['source_plan_sha256']==s['plan']['plan_sha256'] and j['global_frames']==s['global_frames'] and j['native_range']==s['window']['native_range'],'metric work lacks independently compiled exact current source scene')
        ep,e=es[sid];vp,v=vs[sid];lo,hi=j['native_range'];need(lo==cursor and lo<hi<=native.terminal_i,'global source scene clock interrupted');cursor=hi
        need(e['work']==wp and e['source']==v['source']==work['source'] and e['reading']==v['reading']==work['reading'] and e['source_event']==v['source_event']==work['source_event'] and e['location']==v['location']==j['source_location'] and e['source_plan_sha256']==j['source_plan_sha256'] and e['source_projection_sha256']==s['scene_sha256'] and e['source_units']==j['source_units'] and e['source_events']==j['source_events'] and e['global_frames']==j['global_frames'] and e['global_native_range']==v['global_native_range']==[lo,hi] and e['local_native_interval']==v['local_native_interval']==[0,hi-lo],'foreign local source/world/time binding')
        need(v['environment_input']==ep and v['delivery_rates']==rates,'foreign local camera environment or rate scope')
        w=Q.requirements(v,vp,e,ep);need(w['all_dependencies_held'] is True and w['production_release'] is False,'unexpected production authority in local environment work')
        own={x['id']:x for x in w['work']};need(len(own)==len(w['work']) and not ids&set(own),'duplicate independent source-local evidence work identity');ids.update(own)
        for x in w['work']:
            need(set(x['prerequisites'])<=set(own),'cross-scene material/appearance evidence dependency not authorized')
            requests.append(dict(scene=sid,location=j['source_location'],canonical_location=j['canonical_location'],**x))
        # Repeated references to one exact scene material/prop in MANY view
        # jobs share that requirement, not physical state or source art. Work
        # IDs include current source/location/geometry/clock scope. A material
        # name or same exact metric coordinates cannot merge different worlds.
        dependents=defaultdict(list)
        for x in own.values():
            for dep in x['prerequisites']:dependents[dep].append(x['id'])
        for x in own.values():
            if x['role'] not in ('finite-source-face-material','distinct-source-prop-material','distinct-source-prop-art-and-material','source-palette','source-sky-or-explicit-absence','source-environment-state-timeline'):continue
            ref=dict(scene=sid,location=j['source_location'],canonical_location=j['canonical_location'],source_event=work['source_event'],role=x['role'],target=x['target'],scope_sha256=digest(x['scope']),requirement=x['id'],dependent_work_ids=sorted(dependents[x['id']]),current_appearance_state_verified=False,cross_scene_reuse_authorized=False,art_reuse_authorized=False,authority='EXACT_SCENE_LOCAL_EVIDENCE_REFERENCE_ONLY')
            reference_groups.append(dict(id=digest(ref),**ref))
        # Keep all actual guide uses at the source-local AND global clock;
        # references to full guide geometry remain exact local view artifact.
        sj={q['id']:q for q in e['shots']};global_shots={q['local_shot']:q for q in assembly['global_shots'] if q['scene']==sid};need(set(sj)==set(global_shots),'missing source-local view shot')
        for q in v['views']:
            g=global_shots[q['shot']];need(q['source_units']==g['source_units'] and q['global_native_half_open']==g['window']['native_range'],'foreign global source shot horizon')
        for u in v['uses']:
            r=u['rate'];i=u['global_frame'];t=u['global_native_i'];need(r in steps and lo<=t<hi and t==i*steps[r] and u['local_native_i']==t-lo and u['local_frame']*steps[r]==t-lo and i not in seen[r] and u['scene']==sid,'missing, duplicate or foreign global delivery use')
            seen[r].add(i);uses.append(dict(scene=sid,location=j['source_location'],shot=u['shot'],rate=r,global_frame=i,global_native_i=t,local_frame=u['local_frame'],local_native_i=u['local_native_i'],view_work=vp,geometry_job=u['job']))
        units+=j['source_units'];events+=j['source_events'];out.append(dict(scene=sid,location=j['source_location'],canonical_location=j['canonical_location'],source_units=j['source_units'],source_events=j['source_events'],source_environment_events=e['environment_source_events'],global_frames=j['global_frames'],global_native_range=[lo,hi],local_native_interval=[0,hi-lo],environment_input=ep,view_work=vp,requirement_roster_sha256=digest(w),requirements=list(own),appearance_state=None,actual_weather=None,actual_lighting=None,previous_world_reused=False,production_ready=False))
    need(cursor==native.terminal_i and units==[u['id'] for u in source['units']] and len(events)==len(set(events)) and set(events)=={q['id'] for q in reading['events']} and all(seen[r]==set(range(clock['exports'][str(r)])) for r in rates),'incomplete global source unit/event/delivery roster')
    for left,right in zip(out,out[1:]):
        need(left['global_native_range'][1]==right['global_native_range'][0],'foreign source scene edit');cuts.append(dict(from_scene=left['scene'],to_scene=right['scene'],from_location=left['location'],to_location=right['location'],global_native_i=left['global_native_range'][1],actual_elapsed_time=None,material_state_carry_authorized=False,lighting_weather_carry_authorized=False,prior_plate_reuse_authorized=False,source_continuity_status='HOLD_INDEPENDENT_SCENE_TRANSITION_SOURCE_STATE_AND_CAMERA_AUTHORITY_REQUIRED'))
    return dict(format=RULES,metric_work=wp,source=work['source'],reading=work['reading'],source_event=work['source_event'],source_assembly_sha256=work['assembly_sha256'],clock=clock,scenes=out,cuts=cuts,requirements=requests,reference_groups=reference_groups,delivery_uses=uses,counts=dict(sorted(Counter(x['role'] for x in requests).items())),source_references_only=True,cross_scene_material_or_geometry_reuse_verified=False,actual_plate_verified=False,actual_visibility_verified=False,physical_verified=False,visual_verified=False,provider_authorized=False,production_release=False,holds=['ACTUAL_INDEPENDENT_LOCAL_NATIVE_CAMERA_AND_WORLD','SOURCE_MATERIAL_PALETTE_SKY_STATE_LIGHT_WEATHER_AND_EFFECT_EVIDENCE','INDEPENDENT_CLEAN_BG_PROP_ACTOR_DEPTH_OCCLUSION_ART_AND_FRAME_QA','NO_UNKNOWN_STATE_OR_SAME_LABEL_CROSS_SCENE_REUSE'])

def derive(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and m.source_ok(),'exact selected complete current source metric, local environment and view roster required')
    wi=next(i for i in ids if rec[i][1]['kind']==M.KIND);need(not rec[wi][1]['draft'],'same original whole-source metric work must remain non-draft');PC.approved(c,m,[wi]);ds=[o for st in c.project['stages'] if st.get('run')==['{py}',M.WORKER,M.MODE] for o in st.get('makes',[]) if o['id']==wi];need(ds==[M.declaration(wi)],'exact trusted source metric work producer required')
    with MA.stage_scope(m,c.project,M.MODE,ds[0]):
        F=M.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi));wait([(q['rule'],q['verdict']) for q in F]==[('TSLM-01','PASS')],'whole source metric approval unavailable')
    MA.active(MODE);w=read(rec,wi);wp=pin(rec,wi);need(w['source_event']==m.d['source']['event'],'foreign current original source grant')
    sp,rp=w['source'],w['reading'];need(sp==pin(rec,sp['id']) and rp==pin(rec,rp['id']) and {sp['id'],rp['id']}<=set(PC.selected(rec[wi][1])),'foreign or guard-only original source and reading')
    envs=[];views=[];ei={i for i in ids if rec[i][1]['kind']==E.KIND};vi={i for i in ids if rec[i][1]['kind']==V.KIND};used=set()
    for i in sorted(ei):
        V.prior_candidate(m,c,rec,i,E,[('TSLE-01','PASS'),('TSLE-02','NEEDS REVIEW')]);MA.active(MODE);d=read(rec,i);need(d['work']==wp,'foreign local env metric source');envs.append((pin(rec,i),d))
    for i in sorted(vi):
        V.prior_candidate(m,c,rec,i,V,[('TSVE-01','PASS'),('TSVE-02','NEEDS REVIEW')]);MA.active(MODE);d=read(rec,i);j=d['environment_input']['id'];need(j in ei and j not in used and d['environment_input']==pin(rec,j) and j in PC.selected(rec[i][1]),'foreign or duplicate direct exact local environment input in view work');used.add(j);views.append((pin(rec,i),d))
    need(used==ei,'missing direct environment/view pair')
    return scope(w,wp,read(rec,sp['id']),read(rec,rp['id']),envs,views)
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong global environment roster declaration');hits=[x for x in project['stages'] if x.get('makes')==[o] and x.get('run')==['{py}',WORKER,MODE]];ids=[i for i in s if rec[i][1]['kind']!='code']
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])==set(ids) and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact diagnostic whole-source environment roster declaration required')
    return hits[0]
def receipt(o,sha,selected,guards):
    need(o==declaration(o['id']) and W.ishex(sha) and roles(x['kind'] for x in selected if x['kind']!='code') and all(x['kind']=='code' for x in guards) and len({x['id'] for x in selected+guards})==len(selected+guards),'wrong whole-source environment roster receipt')
    return dict(format=RULES,mode=MODE,diagnostic=True,output={**o,'sha256':sha},selected=selected,guards=guards,production_release=False)
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private source environment roster required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);raw=W.canon(d)+b'\n'
    def fresh():
        MA.active(MODE);MA.require(live,project,MODE,declared);n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.d==live.d,'current whole-source environment evidence changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'global environment roster changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RTREC
    return RTREC.build(MODE,True,declared,raw,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact complete independently scoped source-local environment work and delivery roster; actual source art/physical/visibility authority separate',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current original source and independently replayed local metric/environment/camera work',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'global environment roster must remain draft');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale environment roster record')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign roster path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','whole-source environment roster differs from exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'whole-source environment ancestry changed')
        return [row('TSER-01','PASS','exact full source environment per-scene evidence requirement and delivery roster'),row('TSER-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSER-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSER-01','FAIL',e)]
REGISTRY=[dict(id=i,family='typed-scene-environment-roster',department='background',purpose=p,applies_to=['studio'],inputs=[M.KIND,E.KIND,V.KIND,KIND],unit='artifact',tolerance='exact independent original source scene roster, source-local material/appearance work and all delivery clocks; no cross-scene state or art approval',tolerance_source='current exact local source and independently replayed view work plus whole-source metric assembly',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved private original source/art/material/receiver authority unavailable; numerical fixtures are not live approval',faults=['scene_environment_roster:test_two_complete_source_environments','scene_environment_roster:test_single_canonical_source_environment','scene_environment_roster:test_declared_route_and_no_scope']) for i,p in [('TSER-01','complete original source environment work roster'),('TSER-02','approved material, state, source art and actual physical/visual work held')]]
