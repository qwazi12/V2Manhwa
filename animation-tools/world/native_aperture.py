"""Fresh independently reviewed, finite articulated world geometry.
No promotion of diagnostic aperture work or actual force/hand/art claims.
The supported family is a fixed housing and a single principal-axis rectangular
leaf, conservative analytic swept clearance from all authored housing pieces.
"""
import math,itertools,re
from pathlib import Path
import numpy as np
from world import aperture_work as A,source_proof as SP,motion3_air as AIR
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W,stage as ST
from studio import role_output as RO,source_review_identity as SRI
from studio.art_terminal_verifier import signed
from manifest import Manifest
WORKER='world/native_aperture.py';RULES='native-aperture-1'
REVIEW='aperture-kinematic-review';AUTH='aperture-source-authority';KIND='native-aperture-state';MODES=(REVIEW,AUTH,KIND)
EVIDENCE='aperture-kinematic-evidence-1';MATERIAL='aperture-material-reference-1'
OG='aperture-kinematic-owner';RG='aperture-kinematic-reviewer';OR=OG+'-1';RR=RG+'-1'
ROLE_REVIEW=[*A.ROLES,'data','data'];need=PC.need;wait=PC.wait;EPS=1e-7
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'exact native aperture output')
    return dict(id=i,kind=mode,path=mode+'.json')
def digest(d):return A.SSE.ACT.digest(d)
def doc(rec,i):return SP.CEL.read(rec[i][0])
def box(lo,hi):
    l,h=A.vec(lo),A.vec(hi);need(np.all(h-l>EPS),'invalid finite housing box')
    return l,h
def swept_bounds(verts,p,u,deg):
    """Analytic coordinate extrema for all rotating vertices over full angle.
    A fixed separating axis proves no housing-interior intersection at any
    intermediate continuous angle; failure to prove is HOLD, not collision."""
    a,b=sorted([0.,math.radians(deg)]);low=np.full(3,np.inf);high=np.full(3,-np.inf)
    for v in verts:
        q=v-p;parallel=u*float(u@q);x=q-parallel;y=np.cross(u,q);base=p+parallel
        for j in range(3):
            ts=[a,b];phase=math.atan2(y[j],x[j])
            ts.extend(phase+k*math.pi for k in range(-4,5) if a<=phase+k*math.pi<=b)
            values=[base[j]+x[j]*math.cos(t)+y[j]*math.sin(t) for t in ts]
            low[j]=min(low[j],*values);high[j]=max(high[j],*values)
    need(np.isfinite(low).all() and np.isfinite(high).all(),'nonfinite analytic swept bound')
    return low,high
def separates(a,b,c,d):
    return [i for i in range(3) if b[i]<=c[i]+EPS or d[i]<=a[i]+EPS]
def housing_scope(src,reading,plan,layout,author,evidence,material,*,pins):
    work=A.work(src,reading,plan,layout,author);stage=ST.from_plan(plan,layout);things=A.idx(stage['things'])
    need(type(evidence) is dict and set(evidence)=={'format','source_class','plan','layout','author','mechanisms'} and evidence['format']==EVIDENCE and evidence['source_class']=='DOCUMENTED_AUTHORED_KINEMATIC_MODEL' and all(evidence[k]==pins[k] for k in ('plan','layout','author')),'foreign or undocumented kinematic evidence')
    need(type(material) is dict and set(material)=={'format','materials'} and material['format']==MATERIAL,'exact independent source material document')
    mats=A.idx(material['materials']);ed={x['target']:x for x in evidence['mechanisms']};ad={x['target']:x for x in author['mechanisms']}
    need(len(ed)==len(evidence['mechanisms']) and set(ed)==set(ad)=={q['target'] for q in work['mechanisms']},'missing/foreign exact housing target')
    used=set();out=[];ids=set(things)|{q['id'] for q in stage['objects']}
    for r in work['mechanisms']:
        target=r['target'];a=ad[target];e=ed[target];t=things[target]
        need(set(e)=={'target','material','source_ref','housing_boxes_local_m'} and isinstance(e['source_ref'],str) and len(e['source_ref'].strip())>=12,'missing independent documentary housing model')
        mid=e['material'];need(mid in mats and t.get('material')==mid and t.get('material_source',{}).get('sha256')==pins['material']['sha256'],'foreign exact authored material/source pin')
        mm=mats[mid];need(set(mm)=={'id','source','model'} and mm['model']=='FINITE_RIGID_HOUSING_LEAF_GEOMETRY_ONLY' and mm['source']==t['material_source']['source'],'unresolved material document');used.add(mid)
        world,f,support,p,u,V,angle=A.mechanism(stage,t,a);dims=A.vec(t['shape']['size']);lo=np.array([-dims[0]/2,0,-dims[2]/2]);hi=np.array([dims[0]/2,dims[1],dims[2]/2])
        low,high=swept_bounds(V,p,u,angle);need(low[1]+world[1]>=f[0]-EPS,'continuous leaf sweep crosses support plane')
        hs=e['housing_boxes_local_m'];wait(type(hs) is list and 1<=len(hs)<=64,'finite explicit housing piece geometry required')
        axis=int(np.argmax(abs(u)));boxes=[];hinge_ok=False
        for j,z in enumerate(hs):
            need(type(z) is dict and set(z)=={'min_m','max_m'},'malformed housing box');l,h=box(z['min_m'],z['max_m'])
            need(np.all(l>=lo-EPS) and np.all(h<=hi+EPS),'housing outside exact closed envelope')
            for bl,bh in boxes:need(separates(l,h,bl,bh),'authored housing pieces internally overlap')
            boxes.append((l,h))
            clear=separates(low,high,l,h);wait(clear,'continuous leaf vs housing separation unproved; no native geometry admission')
            # At least one stationary piece supports the whole leaf hinge
            # line at a boundary; no floating or disconnected invented axis.
            if l[axis]<=min(V[:,axis])+EPS and h[axis]>=max(V[:,axis])-EPS and all(l[k]-EPS<=p[k]<=h[k]+EPS for k in range(3) if k!=axis) and any(min(abs(p[k]-l[k]),abs(p[k]-h[k]))<=EPS for k in range(3) if k!=axis):
                hinge_ok=True
        wait(hinge_ok,'housing does not contain complete authored hinge edge boundary')
        wait(any(abs(l[1])<=EPS for l,h in boxes),'housing has no stationary finite ground-supported piece')
        # Require the housing pieces form one face-connected whole, not
        # disconnected floating blocks. Face contact with positive overlap
        # area only, edge/point contact cannot establish attached housing.
        links={j:set() for j in range(len(boxes))}
        for j,(l,h) in enumerate(boxes):
            for k,(c,d) in enumerate(boxes[:j]):
                for v in range(3):
                    if min(abs(h[v]-c[v]),abs(d[v]-l[v]))<=EPS and all(min(h[x],d[x])-max(l[x],c[x])>EPS for x in range(3) if x!=v):
                        links[j].add(k);links[k].add(j)
        connected={next(j for j,(l,h) in enumerate(boxes) if abs(l[1])<=EPS)};cursor=list(connected)
        while cursor:
            for j in links[cursor.pop()]-connected:connected.add(j);cursor.append(j)
        wait(len(connected)==len(boxes),'unsupported disconnected/floating housing component')
        # Other set volumes are not inferred. Explicit finite planar surfaces
        # and stationary other prop boxes may not intersect the swept AABB.
        sweeplo=low+world;sweephi=high+world
        for sf in stage['surfaces']:
            if sf['id']==support['surface']:continue
            ob=A.idx(stage['objects'])[sf['object']];wait(ob['static'] is True,'other moving support/occluder clearance unsupported')
            pts=np.asarray(sf['local'],float)@A.CAM.rot(ob['q']).T+np.asarray(ob['p'])
            wait(separates(sweeplo,sweephi,pts.min(axis=0),pts.max(axis=0)),'other finite set surface overlaps conservative hinge swept envelope')
        for oid,other in things.items():
            if oid==target:continue
            wait(other['shape']['kind']=='box','other prop volume unknown for conservative hinge clearance')
            ow,_,_=A.root(stage,other);sz=A.vec(other['shape']['size']);bl=ow+np.array([-sz[0]/2,0,-sz[2]/2]);bh=ow+np.array([sz[0]/2,sz[1],sz[2]/2])
            wait(separates(sweeplo,sweephi,bl,bh),'other source prop overlaps conservative hinge swept envelope')
        leaf_id=target+'__aperture_leaf';need(leaf_id not in ids,'native articulated leaf physical identity collides');ids.add(leaf_id)
        out.append(dict(target=target,housing_id=target,leaf_id=leaf_id,material=mid,material_document=pins['material'],world_root_m=world.tolist(),support=support,hinge_pivot_local_m=p.tolist(),hinge_axis_local=u.tolist(),leaf_min_local_m=a['leaf_min_local_m'],leaf_max_local_m=a['leaf_max_local_m'],housing_boxes_local_m=hs,open_angle_deg=angle,swept_leaf_local_bounds_m=[low.tolist(),high.tolist()],housing_clearance_axes=[separates(low,high,l,h) for l,h in boxes],events=r['events'],samples=r['samples'],cuts=r['cuts'],source_ref=e['source_ref']))
    need(used==set(mats),'foreign unused material document')
    return dict(source_sha256=src['sha256'],plan_sha256=plan['plan_sha256'],stage_candidate_sha256=work['stage_candidate_sha256'],clock=work['clock'],mechanisms=out,source_obligations=work['source_obligations'],stage_unresolved=work['stage_unresolved'],authority='FINITE_AUTHORED_NUMERICAL_HINGE_GEOMETRY_ONLY',physical_force_approved=False,visual_verified=False,production_release=False)
def box_faces(l,h):
    x,y,z=l;X,Y,Z=h
    # outward-facing winding on all six faces.
    return [[[x,y,z],[x,Y,z],[X,Y,z],[X,y,z]],[[x,y,Z],[X,y,Z],[X,Y,Z],[x,Y,Z]],[[x,y,z],[x,y,Z],[x,Y,Z],[x,Y,z]],[[X,y,z],[X,Y,z],[X,Y,Z],[X,y,Z]],[[x,y,z],[X,y,z],[X,y,Z],[x,y,Z]],[[x,Y,z],[x,Y,Z],[X,Y,Z],[X,Y,z]]]
def native_state(scope):
    """Actual native-format finite geometry objects/surfaces, not an edited
    motion or an assertion that actor/housing force or optical checks pass."""
    objs=[];faces=[];states=[];n=scope['clock']['samples_n']
    for r in scope['mechanisms']:
        target=r['target'];leaf=r['leaf_id'];world=np.asarray(r['world_root_m']);p=np.asarray(r['hinge_pivot_local_m']);u=np.asarray(r['hinge_axis_local'])
        objs.append(dict(id=target,static=True,transforms=[dict(p=world.tolist(),q=[1.,0.,0.,0.])]))
        trans=[];need(len(r['samples'])==n,'incomplete exact native hinge tick roster')
        v=np.array(list(itertools.product(*zip(r['leaf_min_local_m'],r['leaf_max_local_m']))))
        for i,z in enumerate(r['samples']):
            need(z['i']==i,'foreign native hinge tick');angle=float(z['angle_deg']);a=math.radians(angle);q=[math.cos(a/2),*(u*math.sin(a/2)).tolist()];R=A.CAM.rot(q);origin=world+p-R@p
            actual=v@R.T+origin;need(np.max(abs(actual-np.asarray(z['leaf_vertices_world_m'])))<=EPS,'native quaternion/translation differs from independent authored hinge projection')
            trans.append(dict(p=origin.tolist(),q=q))
        objs.append(dict(id=leaf,static=False,transforms=trans))
        for oid,boxes in [(target,r['housing_boxes_local_m']),(leaf,[dict(min_m=r['leaf_min_local_m'],max_m=r['leaf_max_local_m'])])]:
            for j,b in enumerate(boxes):
                for k,poly in enumerate(box_faces(b['min_m'],b['max_m'])):
                    faces.append(dict(id=f'{oid}__aperture_{j}_{k}',object=oid,local=poly,material=r['material'],friction=dict(value=None,source='actual contact/friction not established')))
        states.append(dict(source_target=target,housing_id=target,leaf_id=leaf,events=r['events'],samples=r['samples'],cuts=r['cuts'],support=r['support']))
    need(len({q['id'] for q in objs})==len(objs) and len({q['id'] for q in faces})==len(faces),'native geometry identity collision')
    return dict(format=KIND+'-1',basis='rh-yup-m',hz=scope['clock']['hz'],samples_n=n,objects=objs,surfaces=faces,logical_states=states,replaces_rigid_prop_ids=[r['target'] for r in scope['mechanisms']],stage_candidate_sha256=scope['stage_candidate_sha256'],source_obligations=scope['source_obligations'],native_articulation_solver_adopted=False,physical_force_approved=False,visual_verified=False,production_release=False)
def verify_world(motion,state,stage,state_pin,selected_pins):
    """Future motion/native-world consumer guard: exact articulated geometry
    replaces original rigid envelope; no double draw or stale transforms.
    Caller still owes independent actor action/physics and visual checks."""
    need(type(state_pin) is dict and set(state_pin)=={'id','kind','version','fp','sha256'} and state_pin.get('kind')==KIND and type(state_pin['version']) is int and state_pin['version']>0 and W.ishex(state_pin['fp']) and state_pin in selected_pins and state_pin.get('sha256')==W.sha(W.canon(state)+b'\n'),'actual selected current native aperture-state pin required')
    # Future native stage adapter must explicitly name the exact admitted
    # geometry request and candidate source stage; never infer identity from
    # identical-looking vertices in an unrelated scene.
    marker=stage.get('aperture_state');need(type(marker) is dict and marker==dict(state=state_pin,source_stage_sha256=state['stage_candidate_sha256']) and motion.get('parents',{}).get('stage')==digest(stage),'missing exact native stage/state source binding')
    need(motion.get('format')=='motion-3' and motion.get('basis')==state['basis'] and motion['samples_n']==state['samples_n'] and A.rational(motion['hz'])==A.rational(state['hz']),'foreign native articulated clock')
    objs=A.idx(motion['objects']);surfaces=A.idx(motion['surfaces']);want=A.idx(state['objects']);ws=A.idx(state['surfaces'])
    need(all(objs.get(i)==r for i,r in want.items()) and all(surfaces.get(i)==r for i,r in ws.items()) and {i for i,r in surfaces.items() if r['object'] in want}==set(ws),'missing, changed or duplicate original rigid enclosure geometry')
    need(not set(state['replaces_rigid_prop_ids'])&set(motion.get('things',{})),'legacy rigid prop physics co-consumed with articulated housing')
    return True
def stage_declared(c,a,mode):
    h=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(h)==1 and h[0].get('diagnostic',False) is False and h[0].get('run')==['{py}',WORKER,mode] and h[0].get('makes')==[declaration(mode,a['id'])],'exact trusted non-draft native aperture declaration')
    return h[0]
def scope(m,c,rec,s,g):
    from gateset import Ctx
    from studio import native_gates as NG,source_normalization as SN
    need([rec[i][1]['kind'] for i in s]==ROLE_REVIEW and all(rec[i][1].get('draft') is False for i in s) and all(rec[i][1]['kind']=='code' for i in g),'exact non-draft source/layout/independent authored geometry and material role')
    wait(m.source_ok(),'current source grant required');PC.approved(c,m,[*s,*g])
    si,ri,pi,li,ai,ei,mi=s;need({si,ri}<=set(PC.selected(rec[pi][1])) and pi in PC.selected(rec[li][1]),'wrong selected source lineage')
    # The reference and author documents are original permission roots; not
    # generated from this target model, no detached model self-certification.
    orig={r['id']:r for r in m.d['source']['scope']['inputs']}
    for i in (ai,ei,mi):
        p=PC.pin(rec[i][1]);need(i in orig and not PC.selected(rec[i][1]) and not PC.guarded(rec[i][1]) and all(orig[i][k]==p[k] for k in ('sha256','fp','version')),'author/evidence/material must be exact original source grant roots')
    for i,fn,rule in ((si,SN.source_gate,'SN-01'),(ri,SN.reading_gate,'SN-02'),(pi,NG.plan,'NAT-PLAN'),(li,NG.layout,'NAT-LAYOUT')):
        f=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i));wait(any(x['rule']==rule and x['verdict']=='PASS' for x in f) and not any(x['verdict']=='FAIL' for x in f),'current exact independent source/geometry gate unavailable '+rule+' '+str([(x.get('rule'),x.get('observed')) for x in f if x.get('verdict')=='FAIL'])[:240])
    src,r,p,l,a,e,m0=[doc(rec,i) for i in s];L=NG.layout_data(c,l,p,rec[pi][0]);pins={k:PC.pin(rec[i][1]) for k,i in zip(('source','reading','plan','layout','author','evidence','material'),s)}
    q=housing_scope(src,r,p,L,a,e,m0,pins=pins)
    return dict(format=REVIEW+'-1',roles=pins,project_identity=m.source_scope()['identity'],scope=q,reader_names=[x['name'] for x in p['reader'].get('readers',[])],physical_force_approved=False,visual_verified=False,production_release=False)
def decision(role,d):
    need(role in (OG,RG),'wrong exact independent aperture signoff scope')
    return [dict(rule=role,verdict='PASS',observed='Exact authored finite hinge kinematics and documentary housing geometry reviewed; no actual force, contact, physics or visual approval',scope_sha256=digest(d))]
def verify_reviews(m,a,d):
    o=signed(m,a,OG,OR,'owner');r=signed(m,a,RG,RR,'reviewer');SRI.apart(r['key_id'],o['key_id'],m.d['source'].get('key_id'))
    norm=lambda s:re.sub(r'\W+','',str(s).casefold())
    need(o['by']!=r['by'] and norm(r['by']) not in {norm(x) for x in d['reader_names']} and o['evidence']==decision(OG,d) and r['evidence']==decision(RG,d),'foreign/generic or nonindependent geometry signoff')
    return dict(owner=digest(o),reviewer=digest(r))
def rederive(m,c,rec,a,mode):
    need(a['kind']==mode and a.get('draft') is False,'foreign/draft native aperture metadata')
    st=stage_declared(c,a,mode);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong exact aperture selected inputs')
    d=derive(m,c,rec,s,g,mode);need(doc(rec,a['id'])==d,'native aperture output differs from exact replay');return d
def derive(m,c,rec,s,g,mode):
    from gateset import Ctx
    need(mode in MODES and all(rec[i][1].get('draft') is False for i in s) and all(rec[i][1]['kind']=='code' for i in g),'draft or guard-only aperture input refused')
    if mode==REVIEW:return scope(m,c,rec,s,g)
    wait(m.source_ok(),'current source grant required');PC.approved(c,m,[*s,*g])
    expected=REVIEW if mode==AUTH else AUTH
    need(len(s)==1 and rec[s[0]][1]['kind']==expected,'exact selected aperture precursor only')
    i=s[0];cc=Ctx(c.root,c.project,rec[i][0],m=m,id=i);q=rederive(m,cc,PC.exact(m,cc,i),rec[i][1],expected)
    if mode==AUTH:
        reviews=verify_reviews(m,rec[i][1],q)
        return dict(format=AUTH+'-1',review=PC.pin(rec[i][1]),roles=q['roles'],scope=q['scope'],signatures=reviews,authority='CURRENT_REVIEWED_NUMERIC_APERTURE_GEOMETRY_ONLY',physical_force_approved=False,visual_verified=False,production_release=False)
    return dict(native_state(q['scope']),authority=PC.pin(rec[i][1]),roles=q['roles'])
def stage_metadata(m,root,project,s,g,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'wrong native aperture mode')
    if code_only:
        need(output is None,'code-only cannot write aperture state');return dict(format=RULES,mode=mode,production_release=False)
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong native aperture output declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g);st=stage_declared(c,declared,mode);need(st['inputs']==s,'wrong exact aperture source selected inputs')
    d=derive(live,c,rec,s,g,mode);raw=W.canon(d)+b'\n';CW.snapshot_same(live,c,rec,s,g);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now=CW.snapshot_same(live,c,rec,s,g);need(now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'native aperture source changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},physical_force_approved=False,visual_verified=False,production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id];rule={REVIEW:'NAP-01',AUTH:'NAP-02',KIND:'NAP-03'}.get(a['kind'],'NAP-01')
    def line(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independent pre-motion aperture source and numerical geometry only; native actor force/visual separate',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='current source-reviewed authored housing/hinge and independent analytic swept clearance',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m,rec,a,p=SP.assert_live(c);rederive(m,c,rec,a,a['kind']);SP.unchanged(c,m,rec)
        return line('PASS','exact source-reviewed numerical aperture scope only')
    except (PC.Hold,SP.Hold) as e:return line('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return line('FAIL',e)
REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[REVIEW,AUTH,KIND,'plan-2','metric-layout'],unit='artifact',tolerance='exact source/reviewer identity, analytic swept geometry, persistent native clock',tolerance_source='independent source and documented finite housing/hinge geometry',department='world',severity='blocking',checker=WORKER+':gate',controls=['native_aperture:test_two_native_states','native_aperture:test_disposable_signed_scope','native_aperture:test_registered_numeric_successors'],faults=['native_aperture:test_geometry_and_consumption_faults','native_aperture:test_disposable_signed_scope']) for i,p in [('NAP-01','exact pre-motion numerical review request'),('NAP-02','independent scoped owner/reviewer authority'),('NAP-03','native finite articulated object geometry')]]
