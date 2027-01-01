"""Source-bound finite reversible hinge work order, not native articulation.

Existing native stage treats a source prop as a single rigid mass; this
separate candidate replaces nothing. Explicitly authored leaf envelope and
hinge geometry, finite stationary support, exact source event clock and
persistent world-coordinate transforms. Housing, collision sweep, actor
grip/force and visible artwork remain unimplemented.
"""
from pathlib import Path
import math,itertools
import numpy as np
from world import source_state_effects as SSE,source_proof as SP,motion3_air as AIR
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W,stage as ST
from grey3d.motion3_clock import MotionClock,rational,exact_index
from studio import role_output as RO
from gates import motion_camera as CAM
KIND='aperture-work';RULES=KIND+'-1';WORKER='world/aperture_work.py';PATH=KIND+'.json'
AUTHOR='aperture-authoring-1';ROLES=['story-source','story-reading','plan-2','metric-layout','data']
need=PC.need;wait=PC.wait;EPS=1e-7;MAX_ROWS=30000;MAX_BYTES=48*1024*1024
def declaration(i):
    need(PC.AD.ident(i),'exact aperture work identity')
    return dict(id=i,kind=KIND,path=PATH)
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def vec(x):need(isinstance(x,list) and len(x)==3 and all(finite(q) for q in x),'finite three-axis author geometry required');return np.array(x,float)
def idx(rows):
    d={r['id']:r for r in rows};need(len(d)==len(rows),'duplicate world identity');return d
def root(stage,t):
    at=t['at'];wait(type(at) is dict and set(at)=={'surface','p'} and type(at['p']) is list and len(at['p'])==2 and all(finite(x) for x in at['p']),'stationary finite support required; held/moving aperture unsupported')
    s=idx(stage['surfaces']);o=idx(stage['objects']);need(at['surface'] in s and s[at['surface']]['object'] in o,'foreign aperture support')
    sf=s[at['surface']];obj=o[sf['object']];wait(obj['static'] is True,'moving support articulation unsupported')
    # Reuse finite native polygon validator on exact authored stage geometry,
    # not a fake verified motion artifact.
    f=AIR.finite_floor(dict(surfaces=[sf],objects=[dict(id=obj['id'],static=True,transforms=[dict(p=obj['p'],q=obj['q'])])]),sf['id'])
    p=np.array([at['p'][0],f[0],at['p'][1]])
    return p,f,dict(surface=sf['id'],object=obj['id'],geometry_sha256=SSE.ACT.digest([sf,obj]))
def mechanism(stage,thing,doc):
    keys={'target','geometry_source','initial_state','initial_state_authority','hinge_pivot_local_m','hinge_axis_local','leaf_min_local_m','leaf_max_local_m','open_angle_deg','max_speed_deg_s','max_accel_deg_s2','transitions'}
    need(type(doc) is dict and set(doc)==keys and doc['target']==thing['id'],'exact separate authored mechanism identity')
    wait(isinstance(doc['geometry_source'],str) and len(doc['geometry_source'].strip())>=12,'explicit authored leaf/hinge geometry provenance required')
    wait(doc['initial_state'] in ('closed','open') and doc['initial_state_authority'] in ('AUTHOR_INFERRED_CANDIDATE','SOURCE_EXPLICIT'),'initial aperture state/authority missing')
    shape=thing['shape'];wait(isinstance(shape,dict) and shape.get('kind')=='box','only exact authored closed rectangular envelope supported')
    dims=vec(shape['size']);need(np.all(dims>0),'invalid source layout envelope')
    l,h=vec(doc['leaf_min_local_m']),vec(doc['leaf_max_local_m']);p=vec(doc['hinge_pivot_local_m']);u=vec(doc['hinge_axis_local'])
    low=np.array([-dims[0]/2,0,-dims[2]/2]);high=np.array([dims[0]/2,dims[1],dims[2]/2])
    need(np.all(h-l>EPS) and np.all(l>=low-EPS) and np.all(h<=high+EPS),'leaf lies outside exact closed author envelope')
    # One explicitly authored straight edge of a finite rectangular leaf.
    axis=int(np.argmax(abs(u)));need(abs(np.linalg.norm(u)-1)<=EPS and np.max(abs(np.delete(u,axis)))<=EPS,'only principal-axis unit hinge supported')
    need(l[axis]-EPS<=p[axis]<=h[axis]+EPS and all(min(abs(p[j]-l[j]),abs(p[j]-h[j]))<=EPS for j in range(3) if j!=axis),'hinge not on exact leaf edge')
    angle=doc['open_angle_deg'];need(finite(angle) and EPS<abs(angle)<=180,'invalid explicitly authored open angle')
    need(all(finite(doc[k]) and 0<doc[k]<=10000 for k in ('max_speed_deg_s','max_accel_deg_s2')),'missing finite angular kinematic bounds')
    world,f,support=root(stage,thing)
    # Closed envelope must be fully supported by the finite author surface;
    # after rotation only reject below-plane penetration, not infer contacts.
    for x,z in itertools.product((low[0],high[0]),(low[2],high[2])):
        need(AIR.boundary_distance(world+np.array([x,0,z]),f)>=-EPS,'closed aperture envelope exceeds finite support')
    verts=np.array(list(itertools.product(*zip(l,h))),float)
    return world,f,support,p,u,verts,angle
def rotated(v,p,u,deg):
    a=math.radians(deg);q=v-p
    return p+q*math.cos(a)+np.cross(u,q)*math.sin(a)+np.outer(q@u,u)*(1-math.cos(a))
def work(src,reading,plan,layout,author):
    need(type(author) is dict and set(author)=={'format','authority','plan_semantic_sha256','mechanisms'} and author['format']==AUTHOR and author['authority']=='AUTHOR_GEOMETRY_CANDIDATE' and author['plan_semantic_sha256']==plan['plan_sha256'],'foreign authored aperture contract')
    compiled=SSE.compile_obligations(src,plan,reading);need(compiled['source_reading_bound'] is True,'independent source reading missing')
    # Same existing stage compiler. Its unresolved entries, notably aperture,
    # are retained rather than suppressing them or calling the motion solver.
    stage=ST.from_plan(plan,layout);C=MotionClock(stage['hz'],stage['samples_n']);per=exact_index(C.hz/rational(plan['timing']['hz'],positive=True),'source aperture native clock')
    need(C.terminal_i==plan['timing']['frames']*per and C.samples_n<=MAX_ROWS,'native scope budget differs')
    shots=stage['shots'];need([(s['id'],s['i']) for s in shots]==[(s['id'],[j*per for j in s['f']]) for s in plan['shots']],'source/camera shot partition differs')
    ops=[q for q in compiled['obligations'] if q['field']=='aperture'];wait(ops,'no exact source aperture obligation')
    need(all(q['entity']==q['target'] and q['entity']!='world' and q['value'] in ('open','closed') and not q['source']['ambiguous'] for q in ops),'untyped/ambiguous source aperture target or state')
    docs={q['target']:q for q in author['mechanisms']};need(len(docs)==len(author['mechanisms']) and set(docs)=={q['entity'] for q in ops},'missing/duplicate/foreign exact aperture source target')
    things=idx(stage['things']);events=idx(plan['reader']['events']);results=[];dt=float(1/C.hz)
    for target,d in sorted(docs.items()):
        wait(target in things,'exact aperture source prop has no stage geometry')
        # Until native articulated support/transport exists, source actions
        # that move/hold/damage the housing cannot be ignored.
        conflicting=[a for a in plan['actions'] if a.get('target')==target and a['verb'] in ('grip','hold','carry','take','give','drop','release','put_down','throw','lift','break','forced_release')]
        wait(not conflicting,'source moves or holds housing; fixed hinge world root unsupported')
        from plan import schema as PS
        v=PS.View(plan);opening=plan['opening']['things'][target]
        wait(opening.get('held_by') is None and opening.get('motion')=='still' and all(all(z['things'][target].get(k)==opening.get(k) for k in ('held_by','motion','at','condition')) for z in v.after.values()),'source housing state/location changes; fixed hinge model unsupported')
        world,f,support,p,u,verts,angle=mechanism(stage,things[target],d)
        relevant=[q for q in ops if q['entity']==target];relevant.sort(key=lambda q:(q['effect_frame'],q['id']))
        states=[q for q in compiled['obligations'] if q['entity']==target and q['value'] in ('open','closed') and (q['phase']=='initial' or q['field']=='aperture' and q['phase']=='continuing' and q['starts_at']==0)]
        if states:need(all(q['value']==d['initial_state'] for q in states) and d['initial_state_authority']=='SOURCE_EXPLICIT','author initial state contradicts explicit source')
        else:need(d['initial_state_authority']=='AUTHOR_INFERRED_CANDIDATE','source initial aperture state unsupported')
        transitions=d['transitions'];need(type(transitions) is list and len(transitions)==len(relevant),'incomplete exact reversible source event schedule')
        before=d['initial_state'];cursor=0;spec=[]
        for q,tr in zip(relevant,transitions):
            need(type(tr) is dict and set(tr)=={'obligation','start_i','end_i'} and tr['obligation']==q['id'],'foreign or reordered source aperture transition')
            a,z=tr['start_i'],tr['end_i'];need(type(a) is int and type(z) is int and 0<=a<=z<=C.terminal_i and cursor<=a,'overlap/reversed transition scope')
            if q['phase']=='continuing':
                need(a==z==0 and before==q['value'],'ongoing aperture cannot invent a new open/close motion')
            else:
                lo,hi=[x*per for x in q['plan_window']]
                need(lo<=a<z<=hi and z==q['effect_frame']*per and z-a>=24,'transition outside exact source action/effect or too short')
                need(before!=q['value'],'source repeated state cannot silently create reset movement')
                dur=(z-a)*dt;need(1.5*abs(angle)/dur<=d['max_speed_deg_s']+EPS and 6*abs(angle)/dur**2<=d['max_accel_deg_s2']+EPS,'authored angular motion exceeds declared kinematic limits')
            spec.append(dict(obligation=q['id'],event=q['event'],actor=events[q['event']]['actor'],source=q['source'],i=[a,z],from_state=before,to_state=q['value'],mode='CONTINUING_STATE' if a==z else 'AUTHOR_SMOOTHSTEP_HINGE'))
            before=q['value'];cursor=z
        rows=[];state=d['initial_state'];j=0
        for i in range(C.samples_n):
            while j<len(spec) and spec[j]['i'][1]<=i:state=spec[j]['to_state'];j+=1
            value=angle if state=='open' else 0.;status=state
            if j<len(spec):
                r=spec[j];a,z=r['i']
                if a<=i<z:
                    t=(i-a)/(z-a);v=t*t*(3-2*t);x=angle if r['from_state']=='open' else 0.;y=angle if r['to_state']=='open' else 0.
                    value=x+(y-x)*v;status=state if i==a else 'transition'
            pts=rotated(verts,p,u,value)+world
            need(np.min(pts[:,1])>=f[0]-EPS,'candidate leaf penetrates finite support plane')
            # Rigid leaf edge lengths and invariant hinge axis position.
            need(np.max(abs(np.linalg.norm(pts[:,None]-pts[None,:],axis=2)-np.linalg.norm(verts[:,None]-verts[None,:],axis=2)))<=EPS,'candidate leaf shape changes')
            row=dict(i=i,angle_deg=value,state=status,leaf_vertices_world_m=pts.tolist())
            rows.append(row)
        # Camera cuts are references to identical persistent world samples,
        # never new local resets. Terminal state is independent of export.
        cuts=[dict(shot=s['id'],i=s['i'],entry_angle_deg=rows[s['i'][0]]['angle_deg'],exit_angle_deg=rows[s['i'][1]]['angle_deg']) for s in shots]
        for r in spec:
            k=r['i'][1];need(rows[k]['state']==r['to_state'] and abs(rows[k]['angle_deg']-(angle if r['to_state']=='open' else 0.))<=EPS,'source state not reached at exact effect tick')
        results.append(dict(target=target,root_world_m=world.tolist(),support=support,hinge_pivot_world_m=(p+world).tolist(),hinge_axis_world=u.tolist(),leaf_vertices_closed_local_m=verts.tolist(),initial_state=d['initial_state'],initial_state_authority=d['initial_state_authority'],events=spec,samples=rows,cuts=cuts,requires_native_rigid_prop_replacement=True))
    out=dict(format=RULES,source_sha256=src['sha256'],plan_sha256=plan['plan_sha256'],stage_candidate_sha256=SSE.ACT.digest(stage),clock=dict(hz=stage['hz'],samples_n=C.samples_n),mechanisms=results,source_obligations=compiled['obligations'],stage_unresolved=stage['unresolved'],authority='AUTHORED_NUMERIC_APERTURE_WORK_ORDER_ONLY',holds=['native articulation and housing geometry not built; original rigid prop cannot be simultaneously drawn with candidate leaf','finite authored leaf/pivot/angle and fixed base are not source metric truth','continuous collision against housing/actors, grip/torque, occluded surfaces, material/lighting and visual review unproved','no implicit source obligation fulfillment or native/production adoption'],physical_verified=False,visual_verified=False,production_eligible=False,production_release=False)
    need(len(W.canon(out))<=MAX_BYTES,'aperture work-order resource budget')
    return out
def project_sample(row,camera_row,canvas):
    """Separate candidate numerical projection in any exact same-tick camera.
    This is neither observed visibility nor camera authority nor a renderer.
    """
    need(type(row['i']) is int and camera_row['i']==row['i'] and type(canvas) is list and len(canvas)==2 and all(type(x) is int and x>0 for x in canvas),'foreign aperture camera tick/canvas')
    cam=CAM.read_projection(camera_row,*canvas);V=np.asarray(row['leaf_vertices_world_m'],float)
    need(V.shape==(8,3) and np.isfinite(V).all(),'invalid finite candidate leaf vertices')
    q=np.column_stack([V,np.ones(len(V))])@cam['M'].T;out=[]
    for p in q:
        z=float(p[2]);xy=(p[:2]/z).tolist() if z>CAM.NEAR else None
        out.append(dict(depth_m=z,pixel=xy,status='PROJECTED_CENTER_VISIBILITY_UNKNOWN' if xy is not None and 0<=xy[0]<canvas[0] and 0<=xy[1]<canvas[1] else 'OUTSIDE_OR_NEAR_PLANE'))
    return dict(i=row['i'],world_sample_sha256=SSE.ACT.digest(row),vertices=out,actual_visibility_verified=False)
def derive(m,root,project,s,g):
    from gateset import Ctx
    from studio import native_gates as NG,source_normalization as SN
    live,c,rec=CW.selected_tree(m,root,project,s,g);need([rec[i][1]['kind'] for i in s]==ROLES and all(rec[i][1]['kind']=='code' for i in g),'exact source, reading, plan, layout, author roles')
    si,ri,pi,li,ai=s;child=lambda i:Ctx(root,project,rec[i][0],m=live,id=i)
    wait(live.source_ok(),'current source grant required');PC.approved(c,live,[si,ri,*g])
    need({si,ri}<=set(PC.selected(rec[pi][1])) and pi in PC.selected(rec[li][1]),'foreign or guard-only source/reader/layout')
    for i,fn,rule in ((si,SN.source_gate,'SN-01'),(ri,SN.reading_gate,'SN-02'),(pi,NG.plan,'NAT-PLAN'),(li,NG.layout,'NAT-LAYOUT')):
        rows=fn(child(i));wait(any(r['rule']==rule and r['verdict']=='PASS' for r in rows) and not any(r['verdict']=='FAIL' for r in rows),'actual independent source/plan/layout replay unavailable '+rule)
    src,r,p,l,a=[SP.CEL.read(rec[i][0]) for i in s];L=NG.layout_data(c,l,p,rec[pi][0]);d=work(src,r,p,L,a)
    now,_,fresh=CW.selected_tree(live,root,project,s,g);need(fresh==rec and now.source_ok() and now.d['source']==live.d['source'],'aperture input or source permission changed')
    return dict(d,selected=[PC.pin(rec[i][1]) for i in s])
def stage_declared(c,a):
    hits=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0].get('run')==['{py}',WORKER,KIND] and hits[0].get('makes')==[declaration(a['id'])],'exact diagnostic aperture work declaration')
    return hits[0]
def stage_metadata(m,root,project,s,g,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'wrong aperture work mode')
    if code_only:
        need(output is None,'code-only cannot stage aperture work');return dict(format=RULES,mode=KIND,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact aperture declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g);st=stage_declared(c,declared);need(st['inputs']==s,'wrong exact selected aperture scope')
    d=derive(live,root,project,s,g);raw=W.canon(d)+b'\n';W.atomic_output(p,{PATH:raw});f=p/PATH
    try:
        now,_,fresh=CW.selected_tree(live,root,project,s,g);need(fresh==rec and now.source_ok() and now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'aperture source scope changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_eligible=False,production_release=False)
def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='source exact finite reversible candidate, no native/physical/visual approval',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='independent source/plan/layout and explicit leaf work order',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,rec,a,p=SP.assert_live(c);need(a['kind']==KIND and a.get('draft') is True,'only diagnostic aperture work')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong selected aperture scope')
        d=derive(m,c.root,c.project,s,g);need(PC.same(d,SP.CEL.read(p)),'aperture candidate differs from independent replay');SP.unchanged(c,m,rec)
        return [line('APW-01','PASS','exact reversible source-timed authored hinge and persistent finite world state'),line('APW-02','NEEDS REVIEW','housing, native articulation, force, actual contact, occlusion and source artwork remain unproved')]
    except (PC.Hold,SP.Hold) as e:return [line('APW-02','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('APW-01','FAIL',e)]
REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[KIND,*ROLES],unit='artifact',tolerance='exact source effect time and authored rigid hinge/finite support candidate',tolerance_source='independent source event ledger and authored metric geometry',department='world',severity='blocking',checker=WORKER+':gate',controls=['aperture_work:test_two_reversible_sources'],faults=['aperture_work:test_wrong_geometry_and_clock','aperture_work:test_wrong_identity_state_and_mode']) for i,p in [('APW-01','numeric source-linked finite reversible aperture work order'),('APW-02','native articulation and independent physical/visual proof held')]]
