"""Source-complete global physical work roster, not a global physical world.

Require one exact independently reviewed local motion/physical work per
canonical source scene. Offset editorial native ticks only. Two different
scene-local terminal/opening states at one editorial cut are not a shared
physical position or approved transport. Optional numerical calibration does
not supply missing real source measurements or owner/reviewer authority.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from motion import scene_runtime as RT,scene_runtime_motion as N,scene_runtime_physical_work as Q,scene_runtime_physical_intake as C,worker as W
from plan import story_scene_assembly as SA,story_scene_jobs as SJ,scene_metric_work as MW,schema as X
from world import precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO
from grey3d.motion3_clock import MotionClock,exact_index,rational
WORKER='motion/scene_global_physical_work.py';KIND=MODE='typed-story-global-physical-work-roster';RULES=KIND+'-1'
need=PC.need
def digest(x):return W.sha(W.canon(x))
def declaration(i):need(PC.AD.ident(i),'invalid global physical roster id');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    c=Counter(kinds);n=c.pop(Q.KIND,0);v=c.pop(C.KIND,0)
    return n>=1 and 0<=v<=n and c==Counter({MW.KIND:1})
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact source global physical work')
def docpin(p,k,d):need(p.get('kind')==k and p.get('sha256')==W.sha(W.canon(d)+b'\n'),'stale exact source global physical '+k+' bytes')
def exact_ids(rows,key,label):
    d={q[key]:q for q in rows};need(len(d)==len(rows),'duplicate '+label);return d

def local(source,scene,job,metric,mwp,payload):
    need(set(payload) in ({'plan','plan_pin','stage','stage_pin','candidate','candidate_pin','work','work_pin'},{'plan','plan_pin','stage','stage_pin','candidate','candidate_pin','work','work_pin','calibration','calibration_pin'}),'wrong exact local physical source roles')
    p,pp,z,sp,n,cp,q,qp=[payload[x] for x in ('plan','plan_pin','stage','stage_pin','candidate','candidate_pin','work','work_pin')]
    for d,i,k in ((p,pp,RT.PLAN),(z,sp,RT.STAGE),(n,cp,N.KIND),(q,qp,Q.KIND)):docpin(i,k,d)
    sid=scene['id'];a,b=job['window']['native_range'];s=p['scope'];P=scene['plan'];S=z['stage'];M=n['motion'];clock=MotionClock.from_motion(M);per=exact_index(clock.hz/rational(P['timing']['hz']),'local physical action native ratio')
    need(p['format']==RT.rules(RT.PLAN) and p['authority']=='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY' and z['format']==RT.rules(RT.STAGE) and z['plan']==pp and all(x['scene']==sid and x['source_event']==metric['source_event'] for x in (s,z,n,q)),'foreign current source-local physical plan/scene/event')
    need(s['work']==mwp and z['work']==mwp and s['source']==metric['source'] and s['reading']==metric['reading'] and s['source_projection_sha256']==scene['scene_sha256'] and s['plan']==P and s['projection_source']==scene['source'] and s['projected_reader']==scene['reading'],'foreign local original source projection or metric work')
    need(s['source_units']==job['source_units'] and s['source_events']==job['source_events'] and z['source_plan_sha256']==P['plan_sha256'],'local source unit/event coverage differs')
    need(n['format']==N.RULES and n['status']=='NUMERIC_CANDIDATE' and n['plan']==pp and n['stage']==sp and not n['refusals'] and not any(x['verdict']=='FAIL' for x in n['checks']) and q['format']==Q.RULES and q['status']=='HOLD_INDEPENDENT_LOCAL_PHYSICAL_CALIBRATION' and q['authority']=='EXACT_NUMERICAL_SOURCE_LOCAL_WORK_ORDER_ONLY' and q['candidate']==cp and q['plan']==pp and q['stage']==sp and q['motion_sha256']==digest(M),'foreign/failed current native/physical work')
    need(n['metric_return']==z['metric_return']==s['metric_return']==q['metric_return'] and s['global_frames']==scene['global_frames']==z['global_frames']==n['global_frames']==q['global_frames'] and s['local_native_range']==z['local_native_range']==n['native_range']==[a,b] and clock.samples_n==job['local_native_samples']==b-a+1 and q['native_i']==[0,b-a],'foreign local/global editorial clock')
    need(all(x.get('production_release') is False for x in (p,z,n,q)) and n['production_ready'] is False and n['physical_support_verified'] is False and q['production_ready'] is False and q['physical_support_verified'] is False and q['source_authority']=='UNVERIFIED_PHYSICAL_CALIBRATION','forged local production/physical authority')
    need(q['actual_numeric_evidence']['original_F3_failures']==0 and q['actual_numeric_evidence']['check_sha256']==digest(n['checks']),'foreign numerical F3 receipt')
    stage_people=exact_ids(S['people'],'id','local actors');need(set(stage_people)==set(q['actor_scope'])==set(M['skeletons'])==set(job['actor_ids']),'missing local physical actor')
    met=next(v for v in metric['scenes'] if v['scene']==sid);intr={r['source_entity']:r for r in met['actor_intrinsics']}
    need(set(intr)==set(stage_people) and all(intr[w]['rig']['sha256']==M['skeletons'][w]['sha256'] for w in stage_people),'foreign exact shared source intrinsic rig in local work')
    contacts=exact_ids(M['contacts'],'id','local contacts');need(set(contacts)==set(q['contact_scope']),'missing local actual native contact scope')
    rows=[]
    for i,v in sorted(contacts.items()):
        c=q['contact_scope'][i];h=v['i']['hold'];aa,bb=[clock.sample_i(x) for x in h];who=sorted({x['actor'] for x in (v['a'],v['b']) if 'actor' in x})
        need(c['id']==i and c['contact_sha256']==digest(v) and c['mode']==v['mode'] and c['native_i']==h and c['actors']==who and set(who)<=set(stage_people) and c['clock_record']==v['i'] and c['physical_status']=='UNMEASURED_SOURCE_CALIBRATION_REQUIRED' and c['contact_measurement_requirements'],'foreign/omitted actual contact measurement obligation')
        rows.append(dict(id=sid+':contact:'+i,scene=sid,contact=i,local_native_i=h,global_editorial_i=[a+aa,a+bb],actors=who,actual_contact_sha256=c['contact_sha256'],physical_work=qp,required=c['contact_measurement_requirements'],local_actor_parts=c['actor_parts'],local_objects=c['objects'],actual_force_verified=False))
    for who,r in q['actor_scope'].items():need(r['rig_sha256']==M['skeletons'][who]['sha256'] and r['native_i']==[0,b-a] and r['required'] and set(r['contacts'])=={v['contact'] for v in rows if who in v['actors']},'missing full actor physical/contact scope')
    acts=exact_ids(P['actions'],'id','local source actions');req=exact_ids(S['requests'],'id','local native requests');need(set(req)==set(q['source_actions']) and set(acts)==set(job['action_ids']),'missing local authored action work')
    action_rows=[]
    for i,x in sorted(acts.items()):
        t=P['timing']['actions'][i];span=[v*per for v in t['f']];effect=t['effect']*per
        if i in req:
            r=q['source_actions'][i];rr=req[i]
            need(r['action']==i and r['source_actor']==x['actor']==rr['actor'] and r['source_verb']==x['verb'] and r['native_verb']==rr['verb'] and r['source_anchor']==x.get('prov') and r['source_effect_i']==effect and r['native_i']==span==rr['i'] and r['source_phases']==rr['source_phases'] and r['required'] and r['physical_status']=='SOURCE_CALIBRATION_AND_CONTINUOUS_EVIDENCE_OWED','foreign actual local source action physical scope')
            want={v['contact'] for v in rows if rr['actor'] in v['actors'] and Q.overlap(span,v['local_native_i'])};need(set(r['contact_ids'])==want and len(r['contact_ids'])==len(want),'local source action physical contact scope incomplete')
            status='HOLD_CURRENT_NATIVE_ACTION_PHYSICAL_CALIBRATION';needed=r['required'];contacts_ids=[sid+':contact:'+j for j in r['contact_ids']]
        else:
            # World/environment source action cannot be disguised as a
            # character motion or dropped. Local candidate covers only
            # actor requests; independent world physical material still owed.
            need(x['actor']=='world','missing exact local native actor action')
            status='HOLD_INDEPENDENT_SOURCE_WORLD_ACTION_PHYSICS';needed=['EXACT_SOURCE_WORLD_EVENT_MATERIAL_FORCE_CONTINUOUS_STATE'];contacts_ids=[]
        action_rows.append(dict(id=sid+':action:'+i,scene=sid,local_action=i,source_event=x.get('event'),source_actor=x['actor'],source_verb=x['verb'],source_role=x['role'],source_anchor=x.get('prov'),local_native_i=span,global_editorial_i=[a+span[0],a+span[1]],global_editorial_effect_i=a+effect,contact_ids=contacts_ids,required=needed,status=status,physical_verified=False))
    need(Counter(v['source_event'] for v in action_rows if v['source_role']=='told')==Counter(job['source_events']),'source local event omitted or duplicated in physical action roster')
    # Actual source fixed props and movable props remain distinct local roles.
    need(set(q['props'])|set(q['source_fixed_supports'])==set(job['prop_ids']) and not set(q['props'])&set(q['source_fixed_supports']),'missing local source prop physical role')
    cal=None
    if 'calibration' in payload:
        d=payload['calibration'];i=payload['calibration_pin'];docpin(i,C.KIND,d);r=d['recipe'];num=d['numeric'];packet=d['decision_packet'];need(d['format']==C.RULES and d['status']=='HOLD_ACTUAL_PHYSICAL_CALIBRATION_AND_REVIEW' and d['work']==qp and d['candidate']==cp and r['scene']==sid and r['global_frames']==scene['global_frames'] and r['motion_semantic_sha256']==digest(M) and r['plan_semantic_sha256']==P['plan_sha256'] and r['stage_semantic_sha256']==digest(S) and num['recipe_sha256']==digest(r) and packet['work']==qp and packet['candidate']==cp and packet['numeric_result_sha256']==digest(num) and d['production_release'] is False and d['production_ready'] is False and d['physical_support_verified'] is False and num['actual_observed_force_trace_verified'] is False and num['measurements_verified'] is False and packet['reviewer_decision'] is None and packet['owner_decision'] is None,'foreign/forged local numerical calibration or review packet')
        need(set(r['eligible'])|set(r['held'])==set(stage_people) and not set(r['eligible'])&set(r['held']) and set(num['actors'])==set(r['eligible']) and num['unmodeled_actors']==r['held'] and packet['production_release'] is False and packet['calibration']==d['calibration'],'incomplete or unauthorized local numeric calibration actor/review scope')
        cal=dict(pin=i,recipe_sha256=digest(r),numeric_result_sha256=digest(num),model_feasible=num['model_feasible'],actual_measurements_verified=False,actual_review_approved=False)
    return dict(scene=sid,location=scene['location'],source_units=job['source_units'],source_events=job['source_events'],global_native_range=[a,b],local_native_range=[0,b-a],plan=pp,stage=sp,candidate=cp,physical_work=qp,optional_numeric_calibration=cal,actor_scope=q['actor_scope'],props=q['props'],fixed_source_supports=q['source_fixed_supports'],actions=action_rows,contacts=rows,source_identity_occurrences=job['identity'],unknown_solver_claims=q['actual_numeric_evidence']['unknowns'],global_physical_coordinates=None,physical_transfer_verified=False,source_physical_calibration_verified=False,production_release=False)

def scope(source,reading,metric,mwp,local_inputs):
    docpin(mwp,MW.KIND,metric);need(metric['source']['sha256']==W.sha(W.canon(source,ascii=False)+b'\n') and metric['reading']['sha256']==W.sha(W.canon(reading,ascii=False)+b'\n'),'foreign exact normalized source/reading bytes');assembly=SA.compile(source,reading);jobs=SJ.compile(source,reading,assembly)
    need(metric['format']==MW.RULES and metric['assembly_sha256']==assembly['assembly_sha256'] and metric['clock']==assembly['clock'] and metric['work_sha256']==X.sha({k:v for k,v in metric.items() if k!='work_sha256'}) and metric['physical_state_verified'] is False and metric['production_release'] is False,'foreign current metric work/source scene roster')
    need([q['scene'] for q in metric['scenes']]==[s['id'] for s in assembly['scenes']]==[q['plan']['scope']['scene'] for q in local_inputs],'missing, duplicated or reordered canonical physical source scene work')
    for a,j,m in zip(assembly['scenes'],jobs['scenes'],metric['scenes']):need(m['scene_job_sha256']==j['job_sha256'] and m['source_plan_sha256']==j['plan_sha256'] and m['native_range']==j['window']['native_range'] and m['source_units']==j['source_units'] and m['source_events']==j['source_events'],'foreign canonical metric scene work scope')
    out=[local(source,s,j,metric,mwp,p) for s,j,p in zip(assembly['scenes'],jobs['scenes'],local_inputs)]
    need([u for s in out for u in s['source_units']]==[u['id'] for u in source['units']] and Counter(v for s in out for v in s['source_events'])==Counter(x['id'] for x in reading['events']),'incomplete original source physical unit/event universe')
    actions=[q for s in out for q in s['actions']];contacts=[q for s in out for q in s['contacts']];need(len({q['id'] for q in actions})==len(actions) and len({q['id'] for q in contacts})==len(contacts),'duplicate source scoped action/contact identity')
    # Preserve every editorial cut even where no recurring physical actor/prop.
    cuts=[dict(from_scene=l['scene'],to_scene=r['scene'],editorial_native_tick=l['global_native_range'][1],physical_elapsed=None,actual_actor_prop_transport=None,global_position=None,status='HOLD_INDEPENDENT_SOURCE_CROSS_SCENE_PHYSICAL_TRANSITION') for l,r in zip(out,out[1:])]
    need(out[0]['global_native_range'][0]==0 and out[-1]['global_native_range'][1]==assembly['clock']['native_samples']-1 and all(l['global_native_range'][1]==r['global_native_range'][0] for l,r in zip(out,out[1:])),'wrong global editorial physical roster terminal')
    return dict(format=RULES,status='HOLD_ALL_REAL_SOURCE_PHYSICAL_CALIBRATION',authority='EXACT_COMPLETE_SOURCE_LOCAL_PHYSICAL_WORK_ROSTER_EDITORIAL_OFFSETS_ONLY',metric_work=mwp,source=metric['source'],reading=metric['reading'],source_event=metric['source_event'],source_sha256=source['sha256'],reading_sha256=X.sha(reading),assembly_sha256=assembly['assembly_sha256'],jobs_sha256=jobs['roster_sha256'],global_native_range=[0,assembly['clock']['native_samples']-1],scenes=out,actions=actions,contacts=contacts,editorial_cuts=cuts,exact_source_cross_cut_transitions=assembly['transitions'],exact_source_identity_roster=jobs['source_assets'],global_physical_world=None,actual_global_transport_verified=False,physical_measurements_verified=False,production_ready=False,production_release=False)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'],'exact current global metric work and all local draft physical roles only')
    mi=next(i for i in ids if rec[i][1]['kind']==MW.KIND);need(rec[mi][1]['draft'] is False and m.source_ok(),'current global source and independent metric work required')
    from gateset import Ctx
    def prior(i,module,wanted):
        o=module.declaration(i);hits=[st for st in c.project['stages'] if st.get('run')==['{py}',module.WORKER,module.MODE] and st.get('makes')==[o]];need(len(hits)==1,'exact current local/global predecessor producer required')
        with MA.stage_scope(m,c.project,module.MODE,o):f=module.gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
        PC.wait([(x['rule'],x['verdict']) for x in f]==wanted,'exact current source physical diagnostic predecessor and HOLD required')
    prior(mi,MW,[('TSLM-01','PASS')]);MA.active(MODE);metric=read(rec,mi);need(metric['source_event']==m.d['source']['event'],'foreign exact source event')
    si=metric['source']['id'];ri=metric['reading']['id'];need(pin(rec,si)==metric['source'] and pin(rec,ri)==metric['reading'],'foreign exact normalized source/reading')
    local_inputs={}
    for i in ids:
        if rec[i][1]['kind']!=Q.KIND:continue
        need(rec[i][1]['draft'] is True,'local physical work must remain draft');prior(i,Q,[('TSRP-01','PASS'),('TSRP-02','NEEDS REVIEW')]);MA.active(MODE);d=read(rec,i);ni=d['candidate']['id'];pi=d['plan']['id'];sti=d['stage']['id'];sid=d['scene']
        need(sid not in local_inputs and all(pin(rec,j)==d[k] for j,k in [(ni,'candidate'),(pi,'plan'),(sti,'stage')]) and {j for j in PC.selected(rec[i][1]) if rec[j][1]['kind']!='code'}=={ni},'duplicate scene or foreign exact local physical work ancestry')
        local_inputs[sid]=dict(plan=read(rec,pi),plan_pin=pin(rec,pi),stage=read(rec,sti),stage_pin=pin(rec,sti),candidate=read(rec,ni),candidate_pin=pin(rec,ni),work=d,work_pin=pin(rec,i))
    for i in ids:
        if rec[i][1]['kind']!=C.KIND:continue
        need(rec[i][1]['draft'] is True,'local numerical calibration must remain draft');prior(i,C,[('TSRC-01','PASS'),('TSRC-02','NEEDS REVIEW')]);MA.active(MODE);d=read(rec,i);sid=d['recipe']['scene'];need(sid in local_inputs and 'calibration' not in local_inputs[sid] and d['work']==local_inputs[sid]['work_pin'],'foreign or duplicate calibration candidate scene/work')
        local_inputs[sid].update(calibration=d,calibration_pin=pin(rec,i))
    order=[q['scene'] for q in metric['scenes']];need(set(order)==set(local_inputs) and len(order)==len(local_inputs),'incomplete global physical source scene roster')
    return scope(read(rec,si),read(rec,ri),metric,pin(rec,mi),[local_inputs[i] for i in order])
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact global physical work declaration');hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact diagnostic source global physical work declaration required');return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private global physical source read required');MA.active(MODE);MA.require(m,project,MODE,declared);folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec,'current global physical source changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'global physical work changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,True,declared,b,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact all-source local physical work roster only, no global physical state or force approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact independent local source/physical work and editorial scope replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'global physical work always draft');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale global physical work')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong global physical work output path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','global physical work differs from actual independent all-scene source replay');need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current global physical work ancestry changed')
        return [row('TSGP-01','PASS','exact complete original source units/events/scenes and local action/contact work'),row('TSGP-02','NEEDS REVIEW','actual source physical measurement/calibration, cross-scene transport and independent owner/reviewer approval remain held')]
    except (PC.Hold,MA.Refused) as e:return [row('TSGP-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSGP-01','FAIL',e)]
REGISTRY=[dict(id=i,family=KIND,department='movement',purpose=p,applies_to=['studio'],inputs=[MW.KIND,Q.KIND,C.KIND],unit='artifact',tolerance='exact original source scene/action/contact coverage, editorial offsets only',tolerance_source='current exact source projected local physical work and optional held numerical calibration',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='no actual authorized private source-calibrated production graph; numerical complete work coverage not physical authority',faults=['scene_global_physical_work:test_two_complete_source_rosters','scene_global_physical_work:test_private_scope_refused']) for i,p in [('TSGP-01','exact original source global physical work and local contact scopes'),('TSGP-02','mandatory actual source-local physical calibration and cross-scene state/owner review held')]]
