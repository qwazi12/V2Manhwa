"""Whole canonical chapter exact current local physical/world state admission.

Not the typed-original story path. Panel/action/occurrence evidence and the
chapter's natural editorial clock remain distinct from local native tick
zero and from any unmeasured elapsed diegetic time or transport.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from finish import production_cels as PC,production_cel_worker as CW
from motion import chapter_scene_runtime as RT,scene_ordinary_motion as SOM,worker as W
from studio import chapter_global_source_scope as CG,chapter_scene_ordinary as CO,media_authority as MA,role_output as RO
from plan import chapter_scene_intrinsic_metric_work as CILM,schema as X
from world import approved_native_state_join as J,scene_global_state_admission as G,prop_production as PP,precipitation_coordinator as TREE,chapter_recurrence_review as REVIEW
from grey3d.motion3_clock import MotionClock
MODE=KIND='approved-chapter-global-state-admission';RULES=KIND+'-2';WORKER='world/chapter_global_state_admission.py'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid whole canonical chapter state identity');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    q=Counter(kinds);n=q.pop(J.KIND,0);return n>=1 and q==Counter({CG.KIND:1})
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact canonical chapter state role')
def selected(rec,i):return [j for j in PC.selected(rec[i][1]) if rec[j][1]['kind']!='code']
def docpin(p,k,d,*,plan=False):
    need(p['kind']==k and p['sha256']==W.sha(W.canon(d)+(b'' if plan else b'\n')),'foreign/stale exact chapter '+k+' bytes')
def local_projection(global_scope,scene,runtime,rtpin):
    r=runtime['scope']
    return dict(origin='canonical-chapter-panels',runtime=rtpin,source=global_scope['normalized'],reading=global_scope['reading'],chapter_source=global_scope['source'],chapter_record=global_scope['chapter_record'],work=global_scope['source_work'],metric_return=scene['metric_return'],source_event=global_scope['source_event'],scene=scene['scene'],global_frames=scene['global_frames'],global_native_range=scene['local_native_range'],source_units=scene['source_units'],source_panels=scene['source_panels'],source_panel_roles=scene['source_panel_roles'],source_action_map=scene['source_action_map'],environment_binding=r['environment_binding'],environment_material_scope_sha256=r['environment_material_scope_sha256'])
def exact_identity(workscene,scene,M):
    a={v['source_entity']:v for v in workscene['actor_intrinsics']};p={v['source_entity']:v for v in workscene['prop_intrinsics']}
    o={v['entity']:v for v in scene['source_occurrences']};need(len(o)==len(scene['source_occurrences']) and len({q['canonical_id'] for q in o.values()})==len(o),'duplicate source-local canonical occurrence')
    loc=scene['location_source_entity'];need(loc in o and o[loc]['canonical_id']==scene['canonical_location'] and set(o)==set(a)|set(p)|{loc} and set(a)==set(M['skeletons']) and set(p)==set(M['things']),'missing/foreign exact canonical chapter local actor/prop/location identity')
    out={}
    for who,x in a.items():
        need(o[who]['canonical_id']==x['canonical_entity'] and M['skeletons'][who]['sha256']==x['rig']['sha256'],'foreign chapter actor canonical identity or actual native skeleton')
        out[who]=dict(role='actor',canonical=x['canonical_entity'],asset_actor=x['asset_actor'],source_geometry_sha256=x['source_geometry_sha256'],rig=x['rig'],articulation=x['articulation'],sheet=x['sheet'],pack=x['pack'],adoption=x['adoption'],source_work_job=x['source_work_job'])
    for who,x in p.items():
        need(o[who]['canonical_id']==x['canonical_entity'] and PC.hx(x['intrinsic_sha256']),'foreign canonical chapter prop')
        out[who]=dict(role='prop',canonical=x['canonical_entity'],intrinsic_sha256=x['intrinsic_sha256'],source_anchor_sha256=x['source_anchor_sha256'],source_work_job=x['source_work_job'],geometry=x['geometry'],material=x['material'])
    return out

def local(global_scope,scene,workscene,payload):
    keys=('join','join_pin','runtime','runtime_pin','plan','plan_pin','stage','stage_pin','motion','motion_pin','camera','camera_pin','tracks','tracks_pin','air','air_pin','prop_proof','prop_pin','physical_witnesses')
    need(set(payload)==set(keys),'exact registered chapter local state roles required')
    j,jp,r,rp,P,pp,S,sp,M,mp,C,cp,T,tp,A,ap,F,fp,w=[payload[k] for k in keys]
    for d,p,k in ((j,jp,J.KIND),(r,rp,RT.PLAN),(S,sp,'stage'),(M,mp,'motion'),(C,cp,'camera'),(T,tp,'actor-state-tracks'),(A,ap,'air-tracks'),(F,fp,PP.KIND)):docpin(p,k,d)
    docpin(pp,'plan-2',P,plan=True)
    need(j['format']==J.RULES and j['authority']=='CURRENT_SOURCE_NATIVE_NUMERICAL_JOIN_ONLY' and r['format']==RT.rules(RT.PLAN) and r['authority']=='CURRENT_SIGNED_CHAPTER_LOCAL_RUNTIME_PLAN_ONLY' and r['scope']['origin']=='canonical-chapter-panels','typed original or foreign chapter local state/plan authority')
    need(rp==scene['runtime'] and pp==scene['plan'] and P==r['scope']['plan'] and P['plan_sha256']==scene['local_plan_sha256'],'foreign exact current chapter local runtime/ordinary plan')
    q=r['scope'];need(q['work']==global_scope['source_work'] and q['source']==global_scope['source'] and q['normalized']==global_scope['normalized'] and q['reading']==global_scope['reading'] and q['chapter_record']==global_scope['chapter_record'] and q['source_event']==global_scope['source_event'] and q['series']==global_scope['series'] and q['chapter']==global_scope['chapter'] and q['request_sha256']==global_scope['request_sha256'],'foreign exact chapter origin/source cohort')
    for k in ('scene','source_units','source_panels','source_events','source_panel_roles','source_action_map','source_shots','source_occurrences','original_global_frames','global_frames','local_native_range','metric_return'):
        need(q[k]==scene[k],'chapter local source scope differs '+k)
    need(q['source_projection_sha256']==workscene['local_record_sha256'] and q['source_scene_scope_sha256']==workscene['local_source_scope_sha256'],'foreign exact chapter projected plan evidence')
    need(j['source_projection']==local_projection(global_scope,scene,r,rp) and j['current_source_event']==global_scope['source_event'],'foreign/unprojected or typed-original state role')
    want={'source':global_scope['normalized'],'reading':global_scope['reading'],'plan':pp,'stage':sp,'motion':mp,'camera':cp,'actor-tracks':tp,'air-tracks':ap,'prop-proof':fp}
    need(all(j['roles'][k]==v for k,v in want.items()),'foreign exact current chapter local state role')
    need(F['format']==PP.FORMAT and all(F['roles'][k]==v for k,v in dict(plan=pp,stage=sp,motion=mp,camera=cp,actor_tracks=tp,air_tracks=ap).items()),'foreign exact chapter local prop proof')
    clock=MotionClock.from_motion(M);N=scene['local_terminal_i']
    need(scene['local_native_range']==[0,N] and scene['global_native_range']==[10*x for x in scene['global_frames']] and scene['global_native_range'][1]-scene['global_native_range'][0]==N and scene['local_native_samples']==N+1 and M['samples_n']==C['samples_n']==T['samples_n']==A['samples_n']==N+1 and clock.hz==240 and M['hz']==C['hz']==T['hz']==A['hz'],'chapter local native tick/global editorial offset mismatch')
    need(S['source']['plan_sha256']==P['plan_sha256'] and M['parents']['stage']==G.digest(S) and C['parents']==dict(stage_sha256=G.digest(S),motion_sha256=G.digest(M)),'stale local chapter native motion/camera stage')
    need([q['id'] for q in S['shots']]==[q['id'] for q in P['shots']]==[q['id'] for q in C['shots']] and all(s['i']==c['i']==[10*x for x in p['f']] for s,c,p in zip(S['shots'],C['shots'],P['shots'])),'foreign exact chapter shot/native clock')
    identities=exact_identity(workscene,scene,M);rigs={v['rig']['id']:v['rig'] for v in identities.values() if v['role']=='actor'}
    need(rigs=={v['id']:v for v in j['rigs']} and len(j['rigs'])==len(rigs),'foreign exact independently approved chapter rig identity')
    z=j['native'];need(all(v.get('production_release') is False for v in (r,j,z)) and j['physical_verified'] is False and j['visual_verified'] is False and z['physical_verified'] is False and z['visual_verified'] is False,'local chapter state cannot imply whole-source approval')
    need(not any(x['status']=='FAIL' for x in z['source_obligation_findings']),'local canonical chapter source state contradiction')
    opening=G.endpoint(P,S,M,T,A,0);closing=G.endpoint(P,S,M,T,A,N)
    for ep in (opening,closing):
        need(set(ep['entities'])==set(identities),'actual local chapter endpoint identity incomplete')
        ep['canonical_identities']={v['canonical']:dict(local_entity=i,role=v['role'],identity=v,state=ep['entities'][i]) for i,v in identities.items()}
    debts=[dict(lane='local-source-numeric',scope=x) for x in z['numeric_holds']]+[dict(lane='local-source-physical-visual',scope=x) for x in z['separate_source_physical_visual_review']]+[dict(lane='local-actor-separate-review',scope=x) for x in z['actor_separate_review']]
    if w is None:debts.append(dict(lane='independent-local-motion-physical-gates',reason='actual current independent physical witness unavailable'))
    else:need(type(w) is dict and set(w)==set(G.PHYSICAL_GATES) and all(x['artifact']==mp and x['verdict'] in ('PASS','NOT APPLICABLE') and PC.hx(x['rows_sha256']) and type(x['rule_version']) is str for x in w.values()),'malformed exact chapter local physical gate witness')
    return dict(scene=scene['scene'],canonical_location=scene['canonical_location'],source_units=scene['source_units'],source_panels=scene['source_panels'],source_events=scene['source_events'],source_panel_roles=scene['source_panel_roles'],source_occurrences=scene['source_occurrences'],source_action_map=scene['source_action_map'],global_editorial_i=scene['global_native_range'],local_native_i=scene['local_native_range'],join=jp,runtime=rp,roles=want,identities=identities,physical_gate_witnesses=w,opening=opening,closing=closing,local_review_debts=debts,actual_physical_transfer_verified=False,production_release=False)

def scope(cg,cgp,work,wp,inputs):
    docpin(cgp,CG.KIND,cg);docpin(wp,CILM.KIND,work)
    need(cg['format']==CG.RULES and cg['origin']==work['origin']=='canonical-chapter-panels' and cg['authority']=='EXACT_CANONICAL_CHAPTER_EDITORIAL_SOURCE_ONLY_NOT_NARRATOR_OR_AV_APPROVAL' and cg['source_work']==wp and work['format']==CILM.RULES and work['scope_sha256']==X.sha({k:v for k,v in work.items() if k!='scope_sha256'}),'foreign exact original chapter global source scope')
    need(cg['scope_sha256']==X.sha({k:v for k,v in cg.items() if k!='scope_sha256'}),'foreign exact sealed chapter global source digest')
    need(type(cg['current_source_scope_verified']) is bool and cg['current_source_scope_verified']==cg['source_panel_coverage_verified']==work['actual_source_coverage_verified'] and cg['upstream_panel_coverage_claim']==work['actual_source_coverage_verified'],'forged/current chapter independent panel scope standing')
    need(all(cg[k] is False for k in ('narration_timing_verified','physical_verified','visual_verified','production_release')) and work['production_release'] is False and work['physical_verified'] is False,'chapter source scope cannot imply physical or release approval')
    for k in ('source','normalized','reading','chapter_record','source_event','series','chapter','request_sha256','source_scene_scope_sha256','schedule_sha256','clock'):
        need(cg[k]==work[k],'foreign exact whole chapter source cohort '+k)
    need([r['scene'] for r in cg['scenes']]==[r['scene'] for r in work['scenes']]==[p['runtime']['scope']['scene'] for p in inputs],'missing, duplicate, reversed or foreign canonical chapter state scene')
    rows=[];cursor=0
    for s,v,p in zip(cg['scenes'],work['scenes'],inputs):
        for k in ('canonical_location','source_units','source_panels','source_events','source_panel_roles','source_action_map','global_frames','original_global_frames','local_native_range'):
            need(s[k]==v[k],'foreign exact canonical chapter panel/schedule scope '+k)
        need(s['source_shots']==v['shots'] and s['global_frames'][0]*10==cursor,'chapter scene shot or global interval discontinuity')
        row=local(cg,s,v,p);rows.append(row);cursor=s['global_native_range'][1]
    need([u for r in rows for u in r['source_units']]==cg['source_units'] and [p for r in rows for p in r['source_panels']]==cg['canonical_panels'] and [e for r in rows for e in r['source_events']]==cg['source_events'] and len(set(cg['canonical_panels']))==len(cg['canonical_panels']) and set(cg['canonical_panels']).isdisjoint(cg['credit_only_panels']),'missing exact canonical chapter panel/unit/event roster')
    need(cg['global_native_range']==[0,cursor] and cg['global_frames']==[0,cursor//10] and cg['global_samples']==[0,cursor*200] and cursor%10==0,'foreign exact chapter global editorial terminal')
    cuts=[];need(len(cg['cuts'])==len(rows)-1==len(work['edits']),'missing chapter canonical cut')
    for a,b,c,e in zip(rows,rows[1:],cg['cuts'],work['edits']):
        need(c==dict(e,global_native_i=e['at_frame']*10,global_sample=e['at_frame']*2000,actual_transition_verified=False) and e['from_scene']==a['scene'] and e['to_scene']==b['scene'] and c['global_native_i']==a['global_editorial_i'][1]==b['global_editorial_i'][0] and e['diegetic_elapsed'] is None and e['transport'] is None,'foreign or invented chapter cut physical duration/transfer')
        common=sorted({x['canonical_id'] for x in a['source_occurrences']}&{x['canonical_id'] for x in b['source_occurrences']});need(common==e['shared_identity'],'chapter cut shared canonical identity scope differs')
        cuts.append(dict(source_cut=c,global_editorial_i=c['global_native_i'],physical_elapsed=None,physical_transport=None,shared_metric_world=None,actual_transition_verified=False))
    recurrence=[];last={};locations=[];lastloc={}
    for n,r in enumerate(rows):
        for cid,y in r['opening']['canonical_identities'].items():
            if cid in last:
                a,x=last[cid];need(x['identity']==y['identity'] and x['role']==y['role'],'recurring canonical chapter actor/prop intrinsic changed across cuts')
                recurrence.append(dict(canonical_entity=cid,role=y['role'],from_scene=rows[a]['scene'],to_scene=r['scene'],from_location=rows[a]['canonical_location'],to_location=r['canonical_location'],before=x,after=y,intervening_source_scenes=[s['scene'] for s in rows[a+1:n]],local_join_pins=[rows[a]['join'],r['join']],physical_elapsed=None,physical_transfer=None,source_causal_state_change=None,status='HOLD_CURRENT_INDEPENDENT_CHAPTER_SOURCE_CAUSAL_ELAPSED_AND_STATE_EVIDENCE'))
        for cid,x in r['closing']['canonical_identities'].items():last[cid]=(n,x)
        loc=r['canonical_location']
        if loc in lastloc:
            a=lastloc[loc];locations.append(dict(canonical_location=loc,from_scene=a['scene'],to_scene=r['scene'],world_before=a['closing']['world_object_state'],world_after=r['opening']['world_object_state'],air_before=a['closing']['air_state'],air_after=r['opening']['air_state'],physical_elapsed=None,environment_transfer=None,status='HOLD_CURRENT_INDEPENDENT_CHAPTER_RECURRING_ENVIRONMENT_STATE_TIME_CAUSALITY'))
        lastloc[loc]=r
    debts=[dict(scene=r['scene'],debt=x) for r in rows for x in r['local_review_debts']]+[dict(recurrence=x) for x in recurrence+locations]
    if not cg['current_source_scope_verified']:debts.append(dict(lane='canonical-chapter-source-panels',reason='pure source scope is not actual current independently registered chapter panel authority'))
    d=dict(format=RULES,origin='canonical-chapter-panels',authority='EXACT_CURRENT_CHAPTER_LOCAL_NUMERICAL_AND_EDITORIAL_SOURCE_STATE_ONLY',source_work=cgp,chapter_metric_work=wp,join_sha256=cg['scope_sha256'],source=cg['source'],normalized=cg['normalized'],reading=cg['reading'],chapter_record=cg['chapter_record'],source_event=cg['source_event'],series=cg['series'],chapter=cg['chapter'],request_sha256=cg['request_sha256'],schedule_sha256=cg['schedule_sha256'],canonical_panels=cg['canonical_panels'],source_units=cg['source_units'],source_events=cg['source_events'],global_native_range=cg['global_native_range'],global_frames=cg['global_frames'],scenes=rows,editorial_cuts=cuts,source_identity_transitions=recurrence,recurring_location_transitions=locations,holds=debts,status='HOLD_EXACT_CHAPTER_PHYSICAL_OR_CROSS_CUT_PROOF' if debts else 'CURRENT_LOCAL_PHYSICAL_AND_CHAPTER_EDITORIAL_SCOPE_ONLY',source_panel_coverage_verified=cg['source_panel_coverage_verified'],global_physical_world=None,actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,physical_verified=False,visual_verified=False,production_release=False)

    d['chapter_recurrence_work']=REVIEW.work(d,cg,work);return d

def derive(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()),'exact current non-draft chapter global canonical scope and all actual local state joins')
    PC.wait(m.source_ok(),'exact current enrolled chapter source grant required');PC.approved(c,m,ids)
    ci=G.one(rec,ids,CG.KIND);o=CG.declaration(ci);CG.producer(c,ci,CG.WORKER,CG.MODE,o)
    with MA.stage_scope(m,c.project,CG.MODE,o):PC.wait([v['verdict'] for v in CG.gate(Ctx(c.root,c.project,rec[ci][0],m=m,id=ci))]==['PASS'],'current independently verified chapter global source panel scope held')
    MA.active(MODE);cg=read(rec,ci);need(cg['current_source_scope_verified'] is True and cg['source_panel_coverage_verified'] is True and cg['source_event']==m.d['source']['event'],'current actual chapter source panel authority missing')
    wi=cg['source_work']['id'];need(wi in selected(rec,ci) and pin(rec,wi)==cg['source_work'],'foreign current chapter metric work');work=read(rec,wi);order={}
    for ji in [i for i in ids if rec[i][1]['kind']==J.KIND]:
        J.declared_scope(c.project,ji,PC.selected(rec[ji][1]),{i:a for i,(_,a) in rec.items()})
        f=J.gate(Ctx(c.root,c.project,rec[ji][0],m=m,id=ji));PC.wait(f and all(v['verdict']=='PASS' for v in f),'current independently verified chapter local state join held');MA.active(MODE)
        j=read(rec,ji);r=j['roles'];need(all(pin(rec,v['id'])==v and v['id'] in selected(rec,ji) for v in r.values()),'foreign or guard-only chapter local state role')
        p=r['plan']['id'];s0=r['stage']['id'];mo=r['motion']['id'];ca=r['camera']['id'];at=r['actor-tracks']['id'];ar=r['air-tracks']['id'];pr=r['prop-proof']['id']
        need(SOM.origin(rec,p)=='chapter','ordinary typed-original plan cannot replace chapter local state')
        rt=G.one(rec,selected(rec,p),RT.PLAN);need(p in selected(rec,ci) and rt in selected(rec,ci),'foreign local source plan/runtime outside canonical whole chapter')
        CO.producer(c,p,CO.PLAN);CO.producer(c,s0,CO.STAGE)
        bound=[]
        for i,mode in ((mo,SOM.MOTION),(ca,SOM.CAMERA)):
            dec=SOM.declaration(mode,i);CG.producer(c,i,SOM.WORKER,mode,dec)
            rs=selected(rec,i);need(sum(rec[x][1]['kind']==SOM.CHAPTER_ACTOR for x in rs)==1 and not any(rec[x][1]['kind']==SOM.ACTOR for x in rs),'actual chapter-origin actor binding missing in native predecessor');bound.append(next(x for x in rs if rec[x][1]['kind']==SOM.CHAPTER_ACTOR))
        need(len(set(bound))==1,'chapter-local motion and camera actor binding differs')
        need({p,s0}<=set(selected(rec,mo)) and {p,s0,mo}<=set(selected(rec,ca)),'foreign exact chapter ordinary native stage/motion/camera parents')
        sid=j['source_projection']['scene'];need(sid not in order,'duplicate actual chapter local state join')
        order[sid]=dict(join=j,join_pin=pin(rec,ji),runtime=read(rec,rt),runtime_pin=pin(rec,rt),plan=read(rec,p),plan_pin=pin(rec,p),stage=read(rec,s0),stage_pin=pin(rec,s0),motion=read(rec,mo),motion_pin=pin(rec,mo),camera=read(rec,ca),camera_pin=pin(rec,ca),tracks=read(rec,at),tracks_pin=pin(rec,at),air=read(rec,ar),air_pin=pin(rec,ar),prop_proof=read(rec,pr),prop_pin=pin(rec,pr),physical_witnesses=G.physical_witnesses(m,mo,rec))
    want=[r['scene'] for r in cg['scenes']];need(set(order)==set(want),'missing/extra exact current chapter local world state admission')
    return scope(cg,pin(rec,ci),work,pin(rec,wi),[order[i] for i in want])
def declared_scope(project,o,s,g,rec):
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o] and not st.get('diagnostic')]
    need(o==declaration(o['id']) and len(hits)==1 and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact private chapter whole-source state admission declaration');return hits[0]
def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit separately authorized private chapter global state source scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec)
    d=derive(live,c,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and derive(n,ct,re,s,g)==d and n.d==live.d,'canonical chapter local state/source evidence changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'global chapter state bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as RR
    return RR.build(MODE,False,declared,b,rec,s,g)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='current independent exact chapter source panels/local actual state/physical scope; no unmeasured elapsed or physical transfer',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact canonical chapter source and independently approved local native state/physical witness',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is False,'non-draft exact chapter whole state required');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale actual chapter global state record');s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);need(rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==Path(o['path']).parts and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel==Path(c.file).resolve(),'foreign exact chapter global state output path')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g)
        need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'current canonical chapter state/source scope changed')
        a0=row('CGSA-01','PASS','exact current complete chapter local native state/actor/prop/world and editorial panel scope')
        w=d['chapter_recurrence_work'];a1=row('CGSA-02','NEEDS REVIEW' if d['holds'] else 'PASS',d['holds'][:2] if d['holds'] else 'exact independent local physical/world state scope, no recurrence debt or global physical transfer')
        if w['rows'] and not w['local_review_debts'] and w['source_panel_coverage_verified']:
            try:
                cg=read(rec,d['source_work']['id']);work=read(rec,d['chapter_metric_work']['id']);v=REVIEW.independent(m,c.id,d,pin(rec,c.id),cg,work)
            except PC.Hold:return [a0,a1]
            except (ValueError,KeyError,TypeError) as e:return [a0,row('CGSA-02','FAIL',e)]
            # An actual signed documentary review identifies the original
            # panel/identity scope only. It never resolves chapter temporal,
            # causal, force, state, or unmeasured environment transitions.
            a1['evidence']['documentary_review']=v
        return [a0,a1]
    except (PC.Hold,MA.Refused) as e:return [row('CGSA-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('CGSA-01','FAIL',e)]
REGISTRY=[dict(id=i,family=KIND,department='world',purpose=p,applies_to=['studio'],inputs=[CG.KIND,J.KIND],unit='artifact',tolerance='exact whole canonical chapter panel/event/occurrence/local native and global editorial clock with current independent local physical/world witness',tolerance_source='approved canonical chapter local source and existing independent native physical/actor/world gates',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='real separately enrolled chapter/source-local physical/visual/transition authorities not available; pure numerical chapter fixtures do not grant approval',faults=['chapter_global_state_admission:test_two_chapter_state_scopes','chapter_global_state_admission:test_no_scope','chapter_global_state_admission:test_exact_private_role_and_receipt_routes','chapter_recurrence_review:test_actual_chapter_recurrence_work','chapter_recurrence_review:test_no_recurrence_does_not_require_documentary_identity_review']) for i,p in [('CGSA-01','exact complete current canonical chapter local world/native state scope'),('CGSA-02','separate current local physical and cross-cut chapter identity/environment state and elapsed causal evidence')]]
