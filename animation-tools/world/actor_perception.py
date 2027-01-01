"""Actor-relative source perception prerequisites, never subjective sensation.

Exact world/native head-centre ray and finite registered geometry. Head pose
is not eye gaze, a centre ray is not full silhouette visibility, and speech
source meaning or camera framing cannot certify hearing or actual reaction.
"""
import hashlib,math,copy
from fractions import Fraction
import numpy as np
from motion import source_performance as SP,worker as W
from world import actor_state as ACT,visibility_worker as VIS,precipitation_coordinator as CW
from plan import schema as X
from grey3d.motion3_clock import MotionClock
from finish import production_cels as PC,production_cel_worker as CP
from studio import role_output as RO
WORKER='world/actor_perception.py'
RULES='actor-perception-envelope-2'
KIND=MODE='actor-perception-envelope'
need=SP.need
EPS=VIS.EPS

def declaration(i):
    need(PC.AD.ident(i),'actor perception output identity')
    return dict(id=i,kind=MODE,path=RO.scoped(i,MODE+'.json'))

def finite_segment_polygon(a,b,Q):
    """Only exact strict interior crossing of a planar convex polygon can
    prove a blocked centre ray. An edge, coplanarity, unsupported concavity,
    or tangent intersection is explicitly ambiguous; no bounding-box
    overlap is accepted as actual obstruction."""
    a,b=np.asarray(a,float),np.asarray(b,float);Q=np.asarray(Q,float)
    need(a.shape==b.shape==(3,) and Q.ndim==2 and Q.shape[1]==3 and len(Q)>=3 and all(np.isfinite(p).all() for p in (a,b,Q)),'invalid finite perception geometry')
    n=np.cross(Q[1]-Q[0],Q[2]-Q[0]);mag=np.linalg.norm(n)
    if mag<=EPS:return 'AMBIGUOUS'
    n=n/mag
    if np.max(np.abs((Q-Q[0])@n))>EPS:return 'AMBIGUOUS'
    d0,d1=(a-Q[0])@n,(b-Q[0])@n
    if d0>EPS and d1>EPS or d0< -EPS and d1< -EPS:return 'DISJOINT'
    if abs(d0-d1)<=EPS:return 'AMBIGUOUS'
    t=float(d0/(d0-d1))
    if t< -EPS or t>1+EPS:return 'DISJOINT'
    P=a+t*(b-a);e=np.roll(Q,-1,axis=0)-Q
    # All vertices must lie in a common strict convex/wound orientation;
    # excludes stars and any degenerate or unsupported concave polygon.
    h=np.cross(e[:,None,:],Q[None,:,:]-Q[:,None,:])@n
    if not (np.all(h>=-EPS) or np.all(h<=EPS)):return 'AMBIGUOUS'
    if np.any(np.abs(np.cross(e,np.roll(e,-1,axis=0))@n)<=EPS):return 'AMBIGUOUS'
    sides=np.cross(e,P-Q)@n
    if np.all(sides>EPS) or np.all(sides< -EPS):
        return 'CROSS' if EPS<t<1-EPS else 'AMBIGUOUS'
    if np.all(sides>=-EPS) or np.all(sides<=EPS):return 'AMBIGUOUS'
    return 'DISJOINT'

def capsule_intersection_possible(a,b,c,d,r):
    """Exact minimum squared finite segment distance via interior stationary
    point and four constrained edge minimizers. Proxy only."""
    u=b-a;v=d-c;w=a-c;uu=u@u;vv=v@v;uv=u@v
    def f(s,t):
        z=w+s*u-t*v;return z@z
    def clip(x):return max(0.,min(1.,float(x)))
    candidates=[f(s,clip((w+s*u)@v/vv) if vv>EPS else 0.) for s in (0.,1.)]
    candidates += [f(clip((t*v-w)@u/uu) if uu>EPS else 0.,t) for t in (0.,1.)]
    den=uu*vv-uv*uv
    if den>EPS*max(uu*vv,1e-12):
        s=(uv*(w@v)-vv*(w@u))/den;t=(uu*(w@v)-uv*(w@u))/den
        if 0<=s<=1 and 0<=t<=1:candidates.append(f(s,t))
    elif uu>EPS and vv>EPS:
        # Numerical parallel degeneracy: no false clearance if endpoint
        # distances miss an almost-interior grazing association.
        return True
    return min(candidates)<=(r+EPS)**2

def validate_motion(plan,stage,motion,rig_bytes):
    need(stage['source']['plan_sha256']==plan['plan_sha256'] and motion['format']=='motion-3' and motion['parents']['stage']==SP.sha(stage),'exact native source stage/motion')
    cl=MotionClock.from_motion(motion);cl.require_ticks(motion['samples'])
    scale=cl.hz/Fraction(*plan['fps']);need(scale.denominator==1 and scale.numerator*plan['timing']['frames']==cl.terminal_i,'exact native source clock')
    cast=motion['skeletons'];need(set(cast)==set(plan['presence'])==set(motion['presence']),'motion cast differs from source')
    wanted={x['sha256'] for x in cast.values()};need(wanted==set(rig_bytes),'missing or foreign exact rig scope')
    rigs={}
    for i,raw in rig_bytes.items():need(W.sha(raw)==i,'rig bytes differ');rigs[i]=VIS.skeleton(raw)
    O={x['id']:x for x in motion['objects']};need(len(O)==len(motion['objects']),'duplicate native object')
    for o in O.values():
        need(type(o['static']) is bool and len(o['transforms'])==(1 if o['static'] else cl.samples_n),'object missing native transforms')
        if not o['static'] and any('i' in r for r in o['transforms']):cl.require_ticks(o['transforms'])
    S={}
    for s in motion['surfaces']:
        need(s['id'] not in S and s['object'] in O,'invalid registered surface identity');S[s['id']]=s
    return cl,scale.numerator,cast,rigs,O,S

def runs(rows):
    out=[]
    for q in rows:
        i=q['i'];v={k:x for k,x in q.items() if k not in ('i','distance_m','forward_dot')}
        if out and out[-1]['i'][1]==i and out[-1]['state']==v:
            r=out[-1];r['i'][1]=i+1
        else:
            r=dict(i=[i,i+1],state=v,distance_m=None,forward_dot=None);out.append(r)
        for k in ('distance_m','forward_dot'):
            if q[k] is not None:
                x=q[k];r[k]=[x,x] if r[k] is None else [min(x,r[k][0]),max(x,r[k][1])]
    return out

def source_roster(plan,req):
    V=X.View(plan)
    events=copy.deepcopy(req['events']);known={e['action'] for e in events}
    # Independent full source reaction roster outside speech/expressions:
    # a stumble, a handoff, a gust etc. owe the same exact audience state
    # and timed response even when no source camera points at that actor.
    # Do not infer a location for a world-origin event.
    extra={}
    for a,who,role,verbs,can in SP.PP.owes(V):
        if a['id'] in known:continue
        matches=[q for q in plan['reactions'] if q['to']==a['id'] and q['actor']==who and q['role']==role]
        need(len(matches)==1,'missing or duplicate general source response obligation')
        q=matches[0];response=V.A.get(q['by'])
        need(response is None or response['actor']==who and response['verb'] in verbs,'general source response identity mismatch')
        if response is not None:
            lo,hi=V.T[a['id']]['f'];r=V.T[response['id']]['f']
            need(lo+X.REACTION<=r[0]<=hi+X.ANSWER,'generic response outside exact source causal window')
            if response['role']=='told':need(q['prov']==response['prov'],'generic response source provenance differs')
        else:need(isinstance(q.get('none_because'),str) and q['none_because'].strip(),'explicit unresolved generic response reason required')
        r=extra.setdefault(a['id'],dict(event=a.get('event') or 'action/'+a['id'],action=a['id'],actor=a['actor'],verb=a['verb'],actor_role='general_source_event',source_action_authority='EXACT_TOLD' if a['role']=='told' else 'INFERRED_CAUSAL_OBLIGATION_REVIEW_REQUIRED',frame_window=V.T[a['id']]['f'],source_addressees=[],source=a['prov'],reactions=[]))
        r['reactions'].append(dict(id=q['id'],actor=who,role=role,source_symbolic_eligible=can,response_f=V.T[response['id']]['f'] if response is not None else None))
    events.extend(extra.values())
    return events

def derive(plan,req,stage,motion,rig_bytes):
    need(req['format']==SP.RULES and req['plan_semantic_sha256']==plan['plan_sha256'],'source requirement not current exact plan')
    # Requirement bytes rederived from actual selected source in registered
    # path. Pure numeric caller not granted authority by this function.
    cl,scale,cast,rigs,O,S=validate_motion(plan,stage,motion,rig_bytes)
    V=X.View(plan);source_actions=V.A;unknown_world=sorted(set(O)-{s['object'] for s in S.values()})
    rows=[];seen=set();frames={};shot_at={}
    events=source_roster(plan,req)
    for event in events:
        a=source_actions[event['action']];need(a['actor']==event['actor'] and a['verb']==event['verb'] and V.T[a['id']]['f']==event['frame_window'],'foreign source event obligation')
        begin,end=[v*scale for v in event['frame_window']]
        # Listener's source target is actor uttering/performing; all other
        # participants receive event from performer, including source witnesses.
        if event['verb'] in ('listen','look','notice'):
            pairs={(event['actor'],x):'SOURCE_'+event['verb'].upper() for x in event['source_addressees']}
        else:
            pairs={(x,event['actor']):'SOURCE_ADDRESSEE' for x in event['source_addressees']}
        for r in event['reactions']:pairs.setdefault((r['actor'],event['actor']),r['role'])
        if not pairs:
            rows.append(dict(event=event['event'],action=event['action'],i=[begin,end],observer=None,target=event['actor'],status='UNSPECIFIED_SOURCE_RECIPIENT',perception_approved=False));continue
        for (observer,target),role in sorted(pairs.items()):
            need(observer!=target and observer in cast and (target in cast or event['actor_role']=='general_source_event') and (event['action'],observer,target) not in seen,'invalid source perception pair');seen.add((event['action'],observer,target));ticks=[]
            auditory=event['actor_role']=='speaker' or event['verb']=='listen'
            for i in range(begin,end):
                f=i//scale
                if f not in frames:
                    frames[f]=V.state_at(f)['people'];shot=next(sh for sh in plan['shots'] if sh['f'][0]<=f<sh['f'][1]);shot_at[f]={shot['focus'],*shot['extra']}
                states=frames[f];A=motion['samples'][i]['actors'];need(set(A)<=set(cast),'foreign native actor')
                for who in cast:
                    life=[p for p in motion['presence'][who] if p['i'][0]<=i<=p['i'][1]]
                    need(len(life)==1 and (life[0]['state']=='present')==states[who]['present']==(who in A),'native source perception actor omitted even off-camera')
                q=dict(i=i,observer_present=states[observer]['present'],target_present=states.get(target,{}).get('present'),observer_conscious=states[observer]['conscious'],target_conscious=states.get(target,{}).get('conscious'),observer_in_shot_intent=observer in shot_at[f],target_in_shot_intent=target in shot_at[f],distance_m=None,forward_dot=None,head_hemisphere='UNMEASURED',centre_ray='UNMEASURED',opaque_crossings=[],possible_obstructions=[],auditory='UNMEASURED_SOURCE_ACOUSTICS' if auditory else 'SOURCE_EVENT_MODALITY_UNMEASURED' if event['actor_role']=='general_source_event' else 'NO_AUDIO_MODALITY_ESTABLISHED',perception_approved=False)
                if observer not in A:q['centre_ray']='OBSERVER_ABSENT';ticks.append(q);continue
                if target not in cast:q['centre_ray']='NONACTOR_EVENT_NO_INDEPENDENT_EXPOSURE_GEOMETRY';ticks.append(q);continue
                if target not in A:q['centre_ray']='NOT_CO_PRESENT';ticks.append(q);continue
                if not q['observer_conscious']:q['centre_ray']='OBSERVER_NOT_SOURCE_CONSCIOUS';ticks.append(q);continue
                J={who:{j:VIS.finite(x,(3,),'native joint') for j,x in p['joints'].items()} for who,p in A.items()}
                for who in A:need(set(J[who])==rigs[cast[who]['sha256']][0],'actual actor rig joint roster differs')
                h0,h1=J[observer]['head'],J[target]['head'];d=h1-h0;distance=float(np.linalg.norm(d));q['distance_m']=round(distance,9)
                head=ACT.head_dir(motion,i,observer)
                if distance<=EPS or head is None:q['centre_ray']='HEAD_CENTRE_OR_ORIENTATION_UNRESOLVED';ticks.append(q);continue
                dot=float(np.dot(np.asarray(head),d/distance));q['forward_dot']=round(dot,9)
                q['head_hemisphere']='FRONT' if dot>EPS else 'REAR' if dot< -EPS else 'BOUNDARY'
                maybe=list(unknown_world);blocked=[]
                for name,s in S.items():
                    o=O[s['object']];t=o['transforms'][0 if o['static'] else i]
                    Q=VIS.finite(s['local'],(len(s['local']),3),'world finite polygon')@VIS.rotation(t['q']).T+VIS.finite(t['p'],(3,),'world translation')
                    cross=finite_segment_polygon(h0,h1,Q)
                    if cross=='CROSS' and s.get('opaque') is True:blocked.append(name)
                    elif cross!='DISJOINT':maybe.append(name)
                for who,joints in J.items():
                    if who in (observer,target):continue
                    for l,r,radius,name in rigs[cast[who]['sha256']][1]:
                        if capsule_intersection_possible(h0,h1,joints[l],joints[r],radius):maybe.append(who+'/'+name)
                q['opaque_crossings']=sorted(blocked);q['possible_obstructions']=sorted(set(maybe));q['centre_ray']='HEAD_CENTRE_RAY_BLOCKED_BY_OPAQUE_REGISTERED_POLYGON' if blocked else 'AMBIGUOUS_PROXY_OBSTRUCTION' if maybe else 'NO_INTERSECTION_IN_REGISTERED_GEOMETRY_ONLY';ticks.append(q)
            reaction=[r for r in event['reactions'] if r['actor']==observer]
            before={}
            for r in reaction:
                if r['response_f'] is None:
                    before[r['id']]=dict(response_i=None,pre_response_event_i=None,pre_response_runs=[],causality_proved=False,source_response_unresolved=True);continue
                n=r['response_f'][0]*scale;prior=[q for q in ticks if q['i']<n]
                before[r['id']]=dict(response_i=[v*scale for v in r['response_f']],pre_response_event_i=[begin,min(end,n)] if prior else None,pre_response_runs=runs(prior),causality_proved=False)
            rows.append(dict(event=event['event'],action=event['action'],observer=observer,target=target,source_role=role,source_event_role=event['actor_role'],source_action_authority=event.get('source_action_authority','EXACT_TOLD'),source=event['source'],i=[begin,end],runs=runs(ticks),pre_response=before,sample_sha256=SP.sha(ticks),status='MEASURED_GEOMETRIC_PREREQUISITES_ONLY',perception_approved=False))
    return dict(format=RULES,plan_sha256=plan['plan_sha256'],requirements_sha256=SP.sha(req),motion_sha256=SP.sha(motion),stage_sha256=SP.sha(stage),rigs=sorted(rig_bytes),rows=rows,perception_approved=False,physical_response_approved=False,production_release=False,holds=['head centre and forward orientation are not measured eye gaze or field of view','unknown source-world opacity, self-occlusion, hair/cloth/effects and peripheral perception remain unresolved','source speech/listening never establishes audibility or comprehension','camera visibility cannot establish actor-relative perception','world-origin source event response does not establish actual environmental exposure or force'])

def selected(m,c,rec,ids,guards):
    roles=SP.roles(rec,[i for i in ids if rec[i][1]['kind']!='skeleton'],SP.BASE|{SP.KIND,'stage','motion'})
    need(set(roles)==SP.BASE|{SP.KIND,'stage','motion'} and not [i for i in guards if rec[i][1]['kind']!='code'],'exact source/native perception selected scope')
    base=[roles[k] for k in SP.BASE];want=SP.selected_requirements(m,c,rec,base,[])
    i=roles[SP.KIND];r=rec[i][1]
    need(not r['draft'] and set(PC.noncode(r,rec))==set(base) and SP.data(rec,i)==want,'source performance requirements detached or changed')
    import gateset as GS
    witnesses=GS.witness_rows(m,i,r['version'],r['fp'],'source-performance',SP.RULES)
    PC.wait(witnesses and any(q['rule']=='SPREQ-01' and q['verdict']=='PASS' for q in witnesses) and all(q['verdict']=='PASS' for q in witnesses),'current source performance requirement witness missing')
    s,mo=roles['stage'],roles['motion'];need(roles['plan-2'] in PC.selected(rec[s][1]) and s in PC.selected(rec[mo][1]),'exact selected stage and motion source roles absent')
    # Existing motion and stage verdicts must be freshly independently
    # checked (diagnostic REVIEW may persist, FAIL never supplies evidence).
    from policy import POLICY
    for k in ('stage','motion'):
        a=rec[roles[k]][1];gates=POLICY['gates'][k]
        for gate,version in gates.items():
            wit=GS.witness_rows(m,a['id'],a['version'],a['fp'],gate,version)
            PC.wait(wit and not any(q['verdict']=='FAIL' for q in wit),'current '+k+' '+gate+' witness absent or failed')
    rigs=[i for i in ids if rec[i][1]['kind']=='skeleton'];need(set(rigs)=={i for i in PC.selected(rec[mo][1]) if rec[i][1]['kind']=='skeleton'},'perception skeletons not exact selected motion rigs')
    raw={rec[i][1]['sha256']:rec[i][0].read_bytes() for i in rigs};need(len(raw)==len(rigs),'duplicated exact motion rigs')
    d=derive(SP.data(rec,roles['plan-2']),want['obligations'],SP.data(rec,s),SP.data(rec,mo),raw)
    d['inputs']={i:PC.pin(rec[i][1]) for i in ids if rec[i][1]['kind']!='code'}
    return d

def stage_metadata(m,root,project,ids,guards,output,declared,*,code_only=True):
    need(type(code_only) is bool,'exact code-only mode')
    if code_only:
        need(output is None,'code-only no output');return dict(authority='CODE_ONLY_NO_OUTPUT',production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'invalid actor perception declaration')
    hit=[s for s in project['stages'] if s.get('run')==['{py}',WORKER,MODE] and s.get('makes')==[declared]]
    need(len(hit)==1 and hit[0].get('diagnostic') is True and set(hit[0]['inputs'])==set(ids),'closed diagnostic actor perception stage scope')
    p=CP.attempt_folder(m,output);live,c,rec=CP.selected_tree(m,root,project,ids,guards)
    result=selected(live,c,rec,ids,guards);raw=W.canon(result)+b'\n'
    def fresh():
        fm,fc,new=CP.selected_tree(live,root,project,ids,guards)
        need(rec==new and fm.source_ok() and selected(fm,fc,new,ids,guards)==result,'actor-perception exact current scope changed')
    fresh();W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:fresh();need(f.read_bytes()==raw,'staged perception output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(output={**declared,'sha256':W.sha(raw)},production_release=False)

def gate(c):
    from manifest import Manifest
    from gates import rendered as RD
    def row(r,v,why,units,required,kind='measured'):
        return RD.finding(r,v,why,'exact independent actor-relative source and registered geometry; not eye gaze, hearing, comprehension or actual perception',entity=c.id,unit='item',units=units,required=required,kind=kind,source='actual native head centre, orientation and finite source world geometry; independently sourced nonactor origins unresolved',checker=(WORKER,RULES),artifact=RD.on_record(c.m,c.id,c.file))
    try:
        a=c.m.d['artifacts'][c.id];need(a['kind']==KIND and a['draft'] is True,'actor perception must remain diagnostic')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(a==rec[c.id][1],'stale perception record')
        d=selected(m,c,{i:v for i,v in rec.items() if i!=c.id},PC.selected(a),PC.guarded(a))
        need(c.file.read_bytes()==W.canon(d)+b'\n','exact actor perception replay differs')
        fm=Manifest(m.path,project=m.project,trust=m.trust);now=PC.exact(fm,c,c.id);need(rec==now and fm.source_ok() and selected(fm,c,{i:v for i,v in now.items() if i!=c.id},PC.selected(a),PC.guarded(a))==d,'actor perception source changed before gate evidence')
        units=[q['action']+'/'+str(q['observer'])+'/'+q['target'] for q in d['rows']] or [c.id]
        return [row('APE-SRC-01','PASS','exact native geometric prerequisite classification and source recipients independently replayed',units,units),row('APE-SRC-02','NEEDS REVIEW','actual gaze, hearing, subjective perception, physical response and independent visual evidence unproved',[],['perception','response','visual-and-acoustic'],kind='declared')]
    except PC.Hold as exc:return [row('APE-SRC-01','NEEDS REVIEW',str(exc),[],[c.id],kind='declared')]
    except (Exception,SystemExit) as exc:return [row('APE-SRC-01','FAIL',str(exc),[],[c.id])]
REGISTRY=[dict(id=i,family='actor-perception-envelope',purpose=p,applies_to=['studio'],inputs=['source-performance-requirements','plan-2','story-source','story-reading','audio-intent','stage','motion','skeleton'],unit='item',tolerance='exact native actor head-centre segment and finite strict convex polygon geometry, 1e-7 numerical margin; no subjective inference',tolerance_source='current source and actual native metric geometry',department='world',severity='blocking',checker=WORKER+':gate',controls=['actor_perception:test_two_actual_native_source_relative_geometry','actor_perception:test_finite_obstruction_geometry','actor_perception:test_general_world_source_response_roster'],faults=['actor_perception:test_motion_source_and_rig_faults','actor_perception:test_finite_obstruction_geometry']) for i,p in [('APE-SRC-01','independent measured native geometry prerequisite'),('APE-SRC-02','actual sensory and visual evidence remains unwaivable')]]
