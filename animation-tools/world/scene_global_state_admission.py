"""Exact whole-source ordinary local-state admission, not global physics.

Use only independently accepted current ordinary local state joins and
physical gate witnesses, never diagnostic global/local work. Native times
are editorial offsets. No unshown travel, elapsed diegetic time, shared
coordinates, weather persistence or cross-scene physical transfer is inferred.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W,scene_runtime as RT,scene_ordinary_geometry as OG
from plan import story_scene_assembly as SA,story_scene_jobs as SJ,scene_metric_work as MW,schema as X
from world import approved_native_state_join as J,actor_state as ACT,motion3_air as AIR,native_continuity_proof as NC,prop_production as PP,precipitation_coordinator as TREE
from studio import media_authority as MA,role_output as RO,scene_ordinary_plan as OP
from grey3d.motion3_clock import MotionClock
from world import source_recurrence_review as RR
KIND=MODE='approved-scene-global-state-admission';RULES=KIND+'-2';WORKER='world/scene_global_state_admission.py'
LOCAL_JOIN_RULE='approved-native-state-join-3'
need=PC.need
PHYSICAL_GATES=('bound','temporal','support','grasp','swept-body','swept-world-support','swept-world-solids')
def digest(d):return W.sha(W.canon(d))
def declaration(i):
    need(PC.AD.ident(i),'invalid exact global state admission ID');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    q=Counter(kinds);n=q.pop(J.KIND,0);return n>=1 and q==Counter({MW.KIND:1})
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact current source global state role')
def docpin(p,kind,d):
    need(p['kind']==kind and p['sha256'] in (W.sha(W.canon(d)),W.sha(W.canon(d)+b'\n')),'stale or foreign current local '+kind+' bytes')
def index(rows,key,label):
    need(type(rows) is list and all(type(v) is dict and key in v for v in rows),'malformed '+label)
    out={r[key]:r for r in rows};need(len(out)==len(rows),'duplicate '+label);return out
def selected(rec,i):return [j for j in PC.selected(rec[i][1]) if rec[j][1]['kind']!='code']
def one(rec,ids,kind):
    x=[i for i in ids if rec[i][1]['kind']==kind];need(len(x)==1,'missing/duplicate exact selected '+kind);return x[0]

def endpoint(P,S,M,T,A,tick):
    """Exact local meaning + observed native endpoint state. Do NOT copy
    local metric coordinates, directions, velocity or elapsed time globally."""
    clock=MotionClock.from_motion(M);need(tick in (0,clock.terminal_i),'not an exact local boundary')
    assert_fields=(T['format']==ACT.OUTPUT and T['hz']==M['hz'] and T['samples_n']==M['samples_n'] and T['inputs']['motion_sha256']==ACT.digest(M))
    need(assert_fields,'stale local actor state native proof')
    need(A['format']==AIR.OUTPUT and A['hz']==M['hz'] and A['samples_n']==M['samples_n'] and A['inputs']['motion_sha256']==AIR.digest(M),'stale local AIR native proof')
    sem=SA.semantics(P,tick==0);people=index(T['tracks'],'id','local actor tracks');props=index(T['props'],'id','local prop tracks')
    need(set(people)==set(sem['people'])==set(P['presence'])=={r['id'] for r in S['people']}==set(M['skeletons']),'missing local actor endpoint identity')
    need(set(props)==set(sem['props'])=={r['id'] for r in S['things']}==set(M['things']),'missing local prop endpoint identity')
    clock.require_ticks(M['samples']);native=M['samples'][tick]['actors'];out={}
    for who,r in people.items():
        rows=r['samples'];clock.require_ticks(rows);a=rows[tick];present=a['present']
        need(type(present) is bool and present==(who in native) and (a['state'] is not None)==present,'actual local actor presence contradiction at boundary')
        state=a['state'] or {};ss=sem['people'][who]
        out[who]=dict(role='people',present=present,condition=state.get('condition'),conscious=state.get('conscious'),posture=state.get('posture'),breathing=state.get('breathing'),semantic=ss,source_state_digest=digest(a))
    for who,r in props.items():
        rows=r['samples'];clock.require_ticks(rows);a=rows[tick];q=a['state'];owner=q.get('owner');attachment=q.get('attachment')
        need(q['mode'] in ('rest','attached','free') and (owner in people and type(attachment) is dict and attachment.get('actor')==owner if q['mode']=='attached' else owner is None and attachment is None),'invalid local prop endpoint owner/attachment')
        if owner is not None:need(out[owner]['present'],'prop owner absent at local boundary')
        ss=sem['props'][who];need(ss['held_by']==owner,'actual local prop boundary owner differs from canonical source state')
        out[who]=dict(role='props',present=True,owner=owner,mode=q['mode'],attachment=dict(actor=owner,joint=attachment.get('joint')) if attachment is not None else None,semantic=ss,source_state_digest=digest(a))
    world=index(T['world_objects'],'id','local finite world object tracks');air=index(A['tracks'],'id','local AIR tracks')
    need(set(world)=={r['id'] for r in M['objects'] if r['id'] not in props},'missing actual local world object lifetime track')
    def boundaries(rs):
        rows=[]
        for i,v in sorted(rs.items()):
            clock.require_ticks(v['samples']);rows.append(dict(id=i,local_boundary_digest=digest(v['samples'][tick])))
        return rows
    return dict(local_i=tick,entities=out,world_object_state=boundaries(world),air_state=boundaries(air),physical_coordinates_exported=False,wind_field_carried=False)

def local(metric,mwp,scene,job,payload):
    # Pure exact data scope; producer and fresh machine gate standing are
    # required separately in derive(). Tests cannot confer live authority.
    need(set(payload)=={'join','join_pin','runtime','runtime_pin','plan','plan_pin','stage','stage_pin','motion','motion_pin','camera','camera_pin','tracks','tracks_pin','air','air_pin','prop_proof','prop_pin','physical_witnesses'},'missing exact local state admission roles')
    j,jp,r,rp,P,pp,S,sp,M,mp,C,cp,T,tp,A,ap,F,fp=[payload[k] for k in ('join','join_pin','runtime','runtime_pin','plan','plan_pin','stage','stage_pin','motion','motion_pin','camera','camera_pin','tracks','tracks_pin','air','air_pin','prop_proof','prop_pin')]
    for d,q,k in ((j,jp,J.KIND),(r,rp,RT.PLAN),(P,pp,'plan-2'),(S,sp,'stage'),(M,mp,'motion'),(C,cp,'camera'),(T,tp,'actor-state-tracks'),(A,ap,'air-tracks'),(F,fp,PP.KIND)):docpin(q,k,d)
    sid=scene['id'];span=job['window']['native_range'];a,b=span;N=b-a;scope=r['scope'];projection=j['source_projection']
    need(j['format']==LOCAL_JOIN_RULE and j['authority']=='CURRENT_SOURCE_NATIVE_NUMERICAL_JOIN_ONLY' and r['format']==RT.rules(RT.PLAN) and r['authority']=='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY','foreign current local source state or runtime authority')
    need(scope['work']==mwp and scope['scene']==sid and scope['source']==metric['source'] and scope['reading']==metric['reading'] and scope['source_event']==metric['source_event'] and j['current_source_event']==metric['source_event'],'foreign exact scene or current original source event')
    expected=dict(runtime=rp,source=metric['source'],reading=metric['reading'],source_event=metric['source_event'],scene=sid,global_frames=scene['global_frames'],global_native_range=span,source_units=job['source_units'])
    need(projection==expected and scope['global_frames']==scene['global_frames'] and scope['local_native_range']==span and scope['source_units']==job['source_units'] and scope['source_events']==job['source_events'] and scope['projection_source']==scene['source'] and scope['projected_reader']==scene['reading'] and scope['source_projection_sha256']==scene['scene_sha256'] and scope['plan']==P==scene['plan'],'foreign canonical scene plan/readback or source projection')
    want={'plan':pp,'stage':sp,'motion':mp,'camera':cp,'actor-tracks':tp,'air-tracks':ap,'prop-proof':fp,'source':metric['source'],'reading':metric['reading']}
    need(all(j['roles'][k]==v for k,v in want.items()),'foreign exact selected local source state join role')
    need(F['format']==PP.FORMAT and all(F['roles'][k]==v for k,v in dict(plan=pp,stage=sp,motion=mp,camera=cp,actor_tracks=tp,air_tracks=ap).items()),'foreign exact independent local prop proof')
    need(S['source']['plan_sha256']==P['plan_sha256'] and M['parents']['stage']==digest(S) and C['parents']==dict(stage_sha256=digest(S),motion_sha256=digest(M)) and M['samples_n']==C['samples_n']==T['samples_n']==A['samples_n']==N+1 and MotionClock.from_motion(M).hz==240 and M['hz']==C['hz']==T['hz']==A['hz'],'native current local source/camera/state clock drift')
    need([q['id'] for q in S['shots']]==[q['id'] for q in P['shots']]==[q['id'] for q in C['shots']] and all(s['i']==c['i']==[10*x for x in p['f']] for s,c,p in zip(S['shots'],C['shots'],P['shots'])),'native scene shot clock differs from canonical source')
    met=next(z for z in metric['scenes'] if z['scene']==sid);rigs={v['source_entity']:v['rig'] for v in met['actor_intrinsics']}
    need(set(rigs)==set(M['skeletons'])==set(job['actor_ids']) and {v['id']:v for v in rigs.values()}=={v['id']:v for v in j['rigs']} and len(j['rigs'])==len(rigs) and all(M['skeletons'][who]['sha256']==v['sha256'] for who,v in rigs.items()),'foreign or missing exact source local actor rig identities')
    props={v['source_entity']:{k:v[k] for k in ('canonical_entity','intrinsic_sha256','source_work_job')} for v in met['prop_intrinsics']}
    need(len(props)==len(met['prop_intrinsics']) and set(props)==set(M['things'])==set(job['prop_ids']) and all(PC.hx(v['intrinsic_sha256']) for v in props.values()),'foreign or missing exact source local prop intrinsic identities')
    n=j['native'];need(all(x.get('production_release') is False for x in (r,j,n)) and j['physical_verified'] is False and j['visual_verified'] is False and n['physical_verified'] is False and n['visual_verified'] is False,'forged global/physical/visual authority in local state input')
    need(not any(q['status']=='FAIL' for q in n['source_obligation_findings']),'local state join source event contradiction')
    opening=endpoint(P,S,M,T,A,0);closing=endpoint(P,S,M,T,A,N)
    # Exact local numeric source/world join still declares separate
    # physical/perception/visual review debt. Never hide those holds.
    debts=[dict(lane='local-source-numeric',scope=q) for q in n['numeric_holds']]+[dict(lane='local-source-physical-visual',scope=q) for q in n['separate_source_physical_visual_review']]+[dict(lane='local-actor-separate-review',scope=q) for q in n['actor_separate_review']]
    w=payload['physical_witnesses']
    if w is None:debts.append(dict(lane='independent-local-motion-physical-gates',reason='No current real independent registered machine gate witness supplied by live admission'))
    else:need(type(w) is dict and set(w)==set(PHYSICAL_GATES) and all(v['artifact']==mp and v['verdict'] in ('PASS','NOT APPLICABLE') and PC.hx(v['rows_sha256']) and isinstance(v['rule_version'],str) for v in w.values()),'malformed local physical gate evidence')
    return dict(scene=sid,location=scene['location'],source_units=job['source_units'],source_events=job['source_events'],global_editorial_i=span,local_native_i=[0,N],join=jp,roles=want,rigs=rigs,prop_intrinsics=props,physical_gate_witnesses=w,opening=opening,closing=closing,local_review_debts=debts,global_physical_world=None,global_transport_verified=False,production_release=False)

def scope(source,reading,metric,mwp,inputs):
    docpin(mwp,MW.KIND,metric);need(metric['source']['sha256']==W.sha(W.canon(source,ascii=False)+b'\n') and metric['reading']['sha256']==W.sha(W.canon(reading,ascii=False)+b'\n'),'foreign exact original normalized source/reader bytes')
    asm=SA.compile(source,reading);jobs=SJ.compile(source,reading,asm)
    need(metric['format']==MW.RULES and metric['clock']==asm['clock'] and metric['assembly_sha256']==asm['assembly_sha256'] and metric['work_sha256']==X.sha({k:v for k,v in metric.items() if k!='work_sha256'}) and metric['physical_state_verified'] is False and metric['production_release'] is False,'foreign current canonical source metric work')
    need([v['scene'] for v in metric['scenes']]==[v['id'] for v in asm['scenes']]==[r['runtime']['scope']['scene'] for r in inputs],'omitted, duplicated or reordered current actual source scene state proof')
    for a,b in zip(metric['scenes'],jobs['scenes']):need(a['scene_job_sha256']==b['job_sha256'] and a['source_plan_sha256']==b['plan_sha256'] and a['native_range']==b['window']['native_range'] and a['source_events']==b['source_events'] and a['source_units']==b['source_units'],'foreign exact local source metric scene job')
    rows=[local(metric,mwp,scene,j,p) for scene,j,p in zip(asm['scenes'],jobs['scenes'],inputs)]
    need([u for r in rows for u in r['source_units']]==[u['id'] for u in source['units']] and Counter(v for r in rows for v in r['source_events'])==Counter(v['id'] for v in reading['events']),'missing complete exact original source event coverage')
    by={v['scene']:v for v in rows};transitions=[]
    for t in asm['transitions']:
        prev=by[t['from_scene']];cur=by[t['to_scene']];who=t['entity']
        x=prev['closing']['entities'][who];y=cur['opening']['entities'][who]
        need(x['role']==y['role']==t['role'] and prev['location']==t['from_location'] and cur['location']==t['to_location'],'foreign recurring source entity boundary identity')
        # Intrinsic canonical source identity stays exact, regardless of
        # independent local poses. Actual transit cannot be deduced from
        # equal states or a named destination.
        if t['role']=='people':need(prev['rigs'][who]==cur['rigs'][who],'recurring source actor rig identity changed across independent scenes')
        else:need(prev['prop_intrinsics'][who]==cur['prop_intrinsics'][who],'recurring source prop intrinsic identity changed across independent scenes')
        src={k:dict(previous=x['semantic'][k],current=v) for k,v in y['semantic'].items() if x['semantic'][k]!=v};need(src==t['state_changes'],'canonical source boundary state delta differs')
        actual={k:dict(previous=x.get(k),current=y.get(k)) for k in set(x)|set(y) if k not in ('role','semantic','source_state_digest') and x.get(k)!=y.get(k)}
        transitions.append(dict(entity=who,role=t['role'],from_scene=prev['scene'],to_scene=cur['scene'],from_location=prev['location'],to_location=cur['location'],source_state_changes=src,observed_local_boundary_changes=actual,before=x,after=y,physical_elapsed=None,physical_transfer=None,status='HOLD_INDEPENDENT_SOURCE_TRANSITION_CAUSAL_STATE_AND_ELAPSED_EVIDENCE'))
    locations=[];seen={}
    for q in rows:
        loc=q['location']
        if loc in seen:
            a=seen[loc];locations.append(dict(location=loc,from_scene=a['scene'],to_scene=q['scene'],previous_world_state=a['closing']['world_object_state'],current_world_state=q['opening']['world_object_state'],previous_air=a['closing']['air_state'],current_air=q['opening']['air_state'],physical_elapsed=None,actual_environment_transfer=None,status='HOLD_INDEPENDENT_RECURRING_LOCATION_STATE_LIGHT_WEATHER_CAUSALITY'))
        seen[loc]=q
    cut=[]
    for l,r in zip(rows,rows[1:]):
        need(l['global_editorial_i'][1]==r['global_editorial_i'][0],'editorial source scene gap or overlap')
        cut.append(dict(from_scene=l['scene'],to_scene=r['scene'],global_editorial_tick=l['global_editorial_i'][1],physical_elapsed=None,physical_transport=None,shared_metric_world=None,authority='EXACT_EDITORIAL_ORDER_ONLY'))
    event_pos={v['event']:v['global_frames'] for v in asm['global_actions'] if v['role']=='told'}
    for q in asm['cross_scene_source_relations']:
        need(((q['kind'] in ('event-order','explicit-source-order') and q['authority']=='editorial order only') or (q['kind']=='explicit-source-causal-order' and q['relation']=='cause' and q['authority']=='explicit source causal statement only')) and event_pos[q['from_event']][0]<event_pos[q['to_event']][0],'invalid source global event ordering')
    need(rows[0]['global_editorial_i'][0]==0 and rows[-1]['global_editorial_i'][1]==asm['clock']['native_samples']-1,'wrong global exact editorial terminal')
    holds=[dict(scene=r['scene'],debt=x) for r in rows for x in r['local_review_debts']]
    holds.extend(dict(transition=x) for x in transitions+locations)
    d=dict(format=RULES,metric_work=mwp,source=metric['source'],reading=metric['reading'],source_event=metric['source_event'],assembly_sha256=asm['assembly_sha256'],jobs_sha256=jobs['roster_sha256'],global_native_range=[0,asm['clock']['native_samples']-1],scenes=rows,editorial_cuts=cut,source_cross_scene_event_order=asm['cross_scene_source_relations'],source_identity_transitions=transitions,recurring_location_transitions=locations,holds=holds,status='HOLD_EXACT_LOCAL_PHYSICAL_OR_SOURCE_TRANSITION_PROOF' if holds else 'CURRENT_LOCAL_PHYSICAL_AND_GLOBAL_EDITORIAL_SCOPE_ONLY',global_physical_world=None,actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,production_release=False)

    d['transition_work']=RR.source_work(d,source,reading)
    for q in d['transition_work']['rows']:
        if q['role']=='causal-event':d['holds'].append(dict(causal_event=q))
    if d['holds']:d['status']='HOLD_EXACT_LOCAL_PHYSICAL_OR_SOURCE_TRANSITION_PROOF'
    return d

def physical_witnesses(m,i,rec):
    """Require current in-process actual independent machine evidence.
    A copied PASS/fixture/diagnostic result or human waiver is insufficient."""
    import gateset as GS
    from policy import POLICY
    a=rec[i][1];out={};rules=POLICY['gates']['motion']
    need(set(PHYSICAL_GATES)<=set(rules),'required actual local motion physical checker route missing')
    for g in PHYSICAL_GATES:
        rv=rules[g];v=m.verdict(i,g,rv);rows=GS.witness_rows(m,i,a['version'],a['fp'],g,rv)
        PC.wait(v is not None and rows and v['verdict'] in ('PASS','NOT APPLICABLE') and all(q['verdict'] in ('PASS','NOT APPLICABLE') for q in rows),'independent current local motion physical gate not clear '+g)
        if v['verdict']=='NOT APPLICABLE':PC.wait(callable(getattr(m,'confirms',None)) and m.confirms(i,g),'unproved local physical gate applicability '+g)
        out[g]=dict(artifact=pin(rec,i),rule_version=rv,verdict=v['verdict'],rows_sha256=digest(rows))
    return out

def derive(m,c,rec,s,g):
    MA.active(MODE)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a['draft'] is False for _,a in rec.values()),'only exact current non-draft original metric work and all independently approved local state joins')
    PC.wait(m.source_ok(),'exact current original source permission required');PC.approved(c,m,[*s,*g])
    from gateset import Ctx
    mi=one(rec,ids,MW.KIND);d=MW.declaration(mi);st=[q for q in c.project['stages'] if q.get('run')==['{py}',MW.WORKER,MW.MODE] and q.get('makes')==[d] and not q.get('diagnostic')];need(len(st)==1,'exact current metric work producer required')
    with MA.stage_scope(m,c.project,MW.MODE,d):f=MW.gate(Ctx(c.root,c.project,rec[mi][0],m=m,id=mi))
    PC.wait([q['verdict'] for q in f]==['PASS'],'current independent original metric work held');MA.active(MODE)
    metric=read(rec,mi);need(metric['source_event']==m.d['source']['event'],'foreign original current source grant')
    si=metric['source']['id'];ri=metric['reading']['id'];need(pin(rec,si)==metric['source'] and pin(rec,ri)==metric['reading'],'foreign current normalized source/reader')
    order={}
    from motion import scene_ordinary_motion as SOM
    for ji in ids:
        if rec[ji][1]['kind']!=J.KIND:continue
        hits=[q for q in c.project['stages'] if q.get('run')==['{py}',J.WORKER,J.KIND] and not q.get('diagnostic') and q.get('makes') in ([J.declaration(ji)],[J.declaration(ji,scoped=True)])];need(len(hits)==1,'exact registered local approved native state join producer required')
        f=J.gate(Ctx(c.root,c.project,rec[ji][0],m=m,id=ji));PC.wait(f and all(q['verdict']=='PASS' for q in f),'independent current local native state join held');MA.active(MODE)
        q=read(rec,ji);p=q['roles']['plan']['id'];s0=q['roles']['stage']['id'];mo=q['roles']['motion']['id'];ca=q['roles']['camera']['id'];at=q['roles']['actor-tracks']['id'];ar=q['roles']['air-tracks']['id'];pr=q['roles']['prop-proof']['id']
        need(q['format']==LOCAL_JOIN_RULE and 'source_projection' in q,'ordinary legacy/unprojected world state cannot replace local source join')
        need(all(pin(rec,v['id'])==v and v['id'] in selected(rec,ji) for v in q['roles'].values()),'foreign or guard-only actual local state join role')
        runtime=one(rec,selected(rec,p),RT.PLAN);need(q['source_projection']['runtime']==pin(rec,runtime),'foreign local runtime projection')
        OG.producer(c,p,OP.MODE);OG.producer(c,s0,OG.STAGE)
        for i,mode in ((mo,SOM.MOTION),(ca,SOM.CAMERA)):
            dec=SOM.declaration(mode,i);wins=[st for st in c.project['stages'] if st.get('run')==['{py}',SOM.WORKER,mode] and st.get('makes')==[dec] and not st.get('diagnostic')];need(len(wins)==1,'foreign local ordinary native motion/camera producer')
        need(p in selected(rec,mo) and s0 in selected(rec,mo) and {p,s0,mo}<=set(selected(rec,ca)),'foreign actual ordinary local motion/camera parents')
        loc=q['source_projection']['scene'];need(loc not in order,'duplicate current exact local source state join')
        order[loc]=dict(join=q,join_pin=pin(rec,ji),runtime=read(rec,runtime),runtime_pin=pin(rec,runtime),plan=read(rec,p),plan_pin=pin(rec,p),stage=read(rec,s0),stage_pin=pin(rec,s0),motion=read(rec,mo),motion_pin=pin(rec,mo),camera=read(rec,ca),camera_pin=pin(rec,ca),tracks=read(rec,at),tracks_pin=pin(rec,at),air=read(rec,ar),air_pin=pin(rec,ar),prop_proof=read(rec,pr),prop_pin=pin(rec,pr),physical_witnesses=physical_witnesses(m,mo,rec))
    roster=[v['scene'] for v in metric['scenes']];need(len(roster)==len(order) and set(roster)==set(order),'incomplete exact approved local source scene state roster')
    return scope(read(rec,si),read(rec,ri),metric,pin(rec,mi),[order[i] for i in roster])
def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact whole-source state admission declaration')
    q=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(len(q)==1 and not q[0].get('diagnostic') and set(q[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not q[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft global source state declaration required');return q[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit current private global source state scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);raw=W.canon(d)+b'\n'
    def fresh():
        x,ct,r=TREE.selected_tree(live,root,project,selected,guards);need(r==rec and x.d['source']==live.d['source'] and derive(x,ct,r,selected,guards)==d,'current source state admission or independent physical/source review changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==raw,'global current source state admission bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,False,declared,raw,rec,selected,guards)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current source-local independent physical/world state admission, no unmeasured transfer or elapsed time',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact canonical source/approved local native state and independent physical gate readback',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is False,'actual current non-draft source-global admission required');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale global source state admission record')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);ok=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and ok and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign global source state output path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'global state proof differs from independent current replay')
        result=row('SGSA-01','PASS','exact source-local ordinary state and editorial coverage; no global physical world')
        work=d['transition_work'];owed=work['local_debts'] or any(r['hold_reasons'] for r in work['rows'])
        if owed:return [result,row('SGSA-02','NEEDS REVIEW',work['local_debts'][:2] or [r['hold_reasons'] for r in work['rows'] if r['hold_reasons']])]
        if work['rows']:
            try:
                src=read(rec,d['source']['id']);rd=read(rec,d['reading']['id']);w=RR.independent(m,c.id,d,pin(rec,c.id),src,rd)
            except PC.Hold as e:return [result,row('SGSA-02','NEEDS REVIEW',e)]
            except (ValueError,KeyError,TypeError) as e:return [result,row('SGSA-02','FAIL',e)]
            q=row('SGSA-02','PASS','exact independently reviewed source-event elapsed and stable recurring identity hard cuts; no global physical transfer');q['evidence']['source_review']=w;return [result,q]
        return [result,row('SGSA-02','PASS','exact independent local physical/world evidence and source editorial scope; no recurring transition obligation, global transfer or release')]
    except (PC.Hold,MA.Refused) as e:return [row('SGSA-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('SGSA-01','FAIL',e)]
REGISTRY=[dict(id=i,family=KIND,department='world',purpose=p,applies_to=['studio'],inputs=[MW.KIND,J.KIND],unit='artifact',tolerance='exact canonical all-source scene state, actual current local independent physical gate standing and source identity; no elapsed/transfer inference',tolerance_source='current original source/local world and physical proof',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent source-approved local state/motion and recurring transition measurement unavailable; actual numeric fixture scope is not approval',faults=['scene_global_state_admission:test_complete_source_local_state_and_cross_cut_hold','scene_global_state_admission:test_no_private_scope','source_recurrence_review:test_two_actual_source_native_recurrence_work','source_recurrence_review:test_exact_reader_order_refusal','source_causal_order:test_two_actual_native_source_causal_holds','source_causal_order:test_wrong_source_causes_do_not_compile']) for i,p in [('SGSA-01','exact complete source-local current ordinary native state scope'),('SGSA-02','independent local physical/world and recurring state/transition obligations held until real evidence')]]
