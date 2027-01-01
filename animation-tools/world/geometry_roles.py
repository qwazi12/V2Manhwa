"""Explicit source documentary occupancy/support/optical roles for finite world geometry.

A material name or palette color is never opacity, volume, load or force.
Use exact existing stage/motion/layout; independent authored role assertions
are required for every face and object. Convex solid topology is verified by
the existing independent closed-mesh kernel; no new collision implementation.
Actual materials, forces, hidden geometry/paint and visual approval remain held.
"""
import numpy as np
from world import background_plan as B, source_proof as SP
from finish import native_guides as NG, production_cels as PC, production_cel_worker as CW
from gates import articulated_collision as AC
from motion import worker as W
from studio import role_output as RO

KIND='world-geometry-role-candidate';FORMAT=KIND+'-1';RULES=FORMAT;WORKER='world/geometry_roles.py'
AUTHOR='world-geometry-role-authoring-1'
ROLES=('stage','motion','background-layout','data')
TOPOLOGY={'CLOSED_CONVEX_VOLUME','FINITE_SURFACES_ONLY','UNKNOWN'}
BOUNDARY={'SUPPORT_CANDIDATE','CONTACT_BOUNDARY','VISUAL_ONLY','UNKNOWN'}
OPTICAL={'OPAQUE_MODEL','TRANSMISSIVE_MODEL','UNKNOWN'}
need=PC.need;wait=PC.wait

def index(rows,keys,label):
    need(type(rows) is list and all(type(r) is dict and set(r)==keys and isinstance(r['id'],str) and r['id'] for r in rows),'invalid '+label+' roster')
    by={r['id']:r for r in rows};need(len(by)==len(rows),'duplicate '+label+' identity');return by

def source_text(s):return isinstance(s,str) and len(s.strip())>=12

def geometry_digest(faces):
    return B.digest({s['id']:dict(local=s['local'],material=s['material'],friction=s['friction']) for s in faces})

def closed_volume(faces):
    # Exact coordinates, no approximate vertex welding, hull substitution
    # or inferred invisible closure. Reuse independent outward-mesh kernel.
    vertices=[];lookup={};polys=[]
    for f in faces:
        B.polygon(f['local'],f['id']);q=[]
        for p in f['local']:
            k=tuple(p)
            if k not in lookup:lookup[k]=len(vertices);vertices.append(list(p))
            q.append(lookup[k])
        polys.append(q)
    g=AC.mesh(vertices,polys)
    return dict(vertex_count=len(vertices),face_count=len(polys),volume_m3=g['volume'],bounds_local_m=[g['lo'].tolist(),g['hi'].tolist()])

def exact_layout(L,objects,surfaces,pins):
    need(L.get('format')==B.LAYOUT and L['parents']['motion']=={k:pins['motion'][k] for k in ('id','version','sha256')},'foreign exact background-layout native motion parent')
    # Caller selects actual already approved layout, not a role-only alias.
    r=B.index(L['objects'],'id','layout objects');need(set(r)==set(objects),'layout object roster differs')
    need(L['surface_materials']=={i:s['material'] for i,s in surfaces.items()},'layout palette/material differs from exact motion surface')
    loc=B.index(L['locations'],'id','layout locations')
    for s in surfaces.values():
        o=r[s['object']];need(o['location'] in loc and s['material'] in loc[o['location']]['palette'],'missing exact material identity in current location')
    return r

def build(S,M,L,author,pins):
    clock,people,objects,surfaces,props=NG.exact_stage(S,M)
    roles=exact_layout(L,objects,surfaces,pins)
    need(type(author) is dict and set(author)=={'format','authority','inputs','objects','materials'} and author['format']==AUTHOR and author['authority']=='AUTHOR_DOCUMENTARY_GEOMETRY_ROLE_CANDIDATE' and author['inputs']=={k:pins[k] for k in ROLES[:3]},'foreign source geometry role authoring')
    ar=index(author['objects'],{'id','topology','geometry_sha256','source_ref','faces'},'authored object')
    mr=index(author['materials'],{'id','optical_model','source_ref'},'authored material')
    need(set(ar)==set(objects) and set(mr)=={v['material'] for v in surfaces.values()},'missing or foreign source object/material')
    need(all(r['optical_model'] in OPTICAL and source_text(r['source_ref']) for r in mr.values()),'unknown/missing exact documentary optical material model')
    out=[];face_roles={};holds=[]
    for oid,o in sorted(objects.items()):
        a=ar[oid];info=roles[oid];faces=[s for s in surfaces.values() if s['object']==oid]
        need(faces and a['topology'] in TOPOLOGY and source_text(a['source_ref']) and a['geometry_sha256']==geometry_digest(faces),'missing/stale exact object geometry role '+oid)
        f=index(a['faces'],{'id','role','material','source_ref'},'authored face');need(set(f)=={s['id'] for s in faces},'missing or foreign exact object face')
        solid=None
        if a['topology']=='CLOSED_CONVEX_VOLUME':
            solid=closed_volume(faces)
            need(all(row['role'] in ('CONTACT_BOUNDARY','SUPPORT_CANDIDATE') for row in f.values()),'closed volume cannot conceal visual-only/unknown boundary')
        if a['topology']=='UNKNOWN':holds.append(dict(object=oid,reason='unknown volume/surface occupancy'))
        rows=[]
        for s in sorted(faces,key=lambda r:r['id']):
            sid=s['id'];r=f[sid];need(r['role'] in BOUNDARY and r['material']==s['material'] and source_text(r['source_ref']),'foreign/missing exact material face role')
            if a['topology']=='UNKNOWN':need(r['role'] in ('UNKNOWN','VISUAL_ONLY'),'unknown occupancy cannot assert contact/support')
            poly,n=B.polygon(s['local'],sid);up=[float((B.rot(t['q'])@n)[1]) for t in o['transforms']]
            if r['role']=='SUPPORT_CANDIDATE':
                # A consistently positive upward reaction normal is a necessary
                # geometric condition, not proof of bearing/load/friction.
                need(min(up)>B.EPS,'support role is not consistently upward '+sid)
                if s['friction']['value'] is None:holds.append(dict(surface=sid,reason='support friction unmeasured'))
            if r['role']=='UNKNOWN':holds.append(dict(surface=sid,reason='unknown physical surface role'))
            mat=mr[s['material']]
            if mat['optical_model']!='OPAQUE_MODEL':holds.append(dict(surface=sid,reason='cannot use opaque-only visibility for '+mat['optical_model']))
            row=dict(id=sid,object=oid,material=s['material'],source_geometry_sha256=B.digest(s),author_role=r['role'],source_ref=r['source_ref'],optical_model=mat['optical_model'],normal_local=n.tolist(),normal_y_range=[min(up),max(up)],friction_document=s['friction'],
                support_geometry_candidate=r['role']=='SUPPORT_CANDIDATE',
                contact_geometry_candidate=r['role'] in ('CONTACT_BOUNDARY','SUPPORT_CANDIDATE'),
                opaque_visibility_candidate=mat['optical_model']=='OPAQUE_MODEL')
            rows.append(row);face_roles[sid]=row
        out.append(dict(id=oid,location=info['location'],role=info['role'],topology=a['topology'],source_ref=a['source_ref'],geometry_sha256=a['geometry_sha256'],
            static=o['static'],native_transforms_sha256=B.digest(o['transforms']),native_transforms_n=len(o['transforms']),closed_convex_geometry=solid,faces=rows))
    # Exact native stage opening and every recorded surface contact must
    # not point to a visual decoration/unknown or unapproved volume.
    uses=[]
    def claim(sid,oid,mode,actor,scope):
        need(sid in face_roles and face_roles[sid]['object']==oid,'native contact refers to foreign object/surface')
        q=face_roles[sid];wait(q['contact_geometry_candidate'],'native contact has no physical surface candidate '+sid)
        if mode in ('plant','slide','rest','initial_support'):
            wait(q['support_geometry_candidate'],'native bearing points to non-support geometry '+sid)
        uses.append(dict(surface=sid,object=oid,mode=mode,participant=actor,i=scope))
    def initial_anchor(sid,xz):
        s=surfaces[sid];v,n=B.polygon(s['local'],sid);R,p=B.xform(objects[s['object']],0);w=v@R.T+p;N=R@n
        need(type(xz) is list and len(xz)==2 and np.isfinite(xz).all() and N[1]>B.EPS,'invalid initial finite support anchor')
        x,z=xz;y=float(w[0,1]-(N[0]*(x-w[0,0])+N[2]*(z-w[0,2]))/N[1])
        need(B.inside(w,N,np.array([x,y,z])),'initial authored support point outside actual finite face')
        return [float(x),y,float(z)]
    for id,p in sorted(people.items()):
        sid=p['surface'];claim(sid,surfaces[sid]['object'],'initial_support',id,[0,0]);uses[-1]['opening_anchor_m']=initial_anchor(sid,p['at'])
    for id,p in sorted(props.items()):
        sid=p['at'].get('surface')
        if sid is not None:claim(sid,surfaces[sid]['object'],'initial_support',id,[0,0]);uses[-1]['opening_anchor_m']=initial_anchor(sid,p['at']['p'])
    seen=set()
    for c in M.get('contacts',[]):
        need(c['id'] not in seen,'duplicate native contact identity');seen.add(c['id'])
        for a,b in ((c['a'],c['b']),(c['b'],c['a'])):
            sid=b.get('surface')
            if sid is None:continue
            span=c['i']['hold'];need(type(span) is list and len(span)==2 and all(type(i) is int for i in span) and 0<=span[0]<=span[1]<clock.samples_n,'wrong native contact interval')
            mode=c['mode'];need(mode in ('plant','slide','rest','touch','grip'),'unsupported native surface contact role')
            claim(sid,b.get('object'),mode,a.get('actor') or a.get('object'),span)
    return dict(format=FORMAT,inputs=pins,objects=out,contact_roles=uses,native_clock=dict(hz=M['hz'],samples_n=clock.samples_n),
        all_faces_opaque_model=all(q['opaque_visibility_candidate'] for q in face_roles.values()),unresolved=holds,
        actual_opaque_visibility_verified=False,actual_load_approved=False,actual_collision_approved=False,production_release=False,
        authority='DOCUMENTARY_FINITE_GEOMETRY_ROLES_NUMERICAL_CANDIDATE_ONLY',
        holds=['actual material opacity, stiffness, friction/load, collision, hidden art and visual evidence require independent proof','finite-surface-only geometry has no positive volume; never infer infinite ground or hidden closure'])

def declaration(id):
    need(PC.AD.ident(id),'exact world geometry role output id');return dict(id=id,kind=KIND,path=RO.scoped(id,KIND+'.json'))
def derive(m,c,rec,selected,guards):
    need(len(selected)==4 and [rec[i][1]['kind'] for i in selected]==list(ROLES) and all(rec[i][1]['kind']=='code' for i in guards),'exact ordered geometry-role parents and code-only guards')
    PC.approved(c,m,[*selected,*guards]);wait(m.source_ok(),'current authorized source scope required')
    si,mi,li,ai=selected;need(si in m._upstream(mi) and mi in PC.selected(rec[li][1]),'foreign current stage/motion/layout registration')
    a=rec[ai][1];roots={r['id']:r for r in m.d['source']['scope']['inputs']}
    need(ai in roots and not PC.selected(a) and not PC.guarded(a) and all(roots[ai][k]==a[k] for k in ('sha256','fp','version')),'author document must be exact original authorized source root')
    pins={k:PC.pin(rec[i][1]) for k,i in zip(ROLES,selected)}
    return build(*(NG.CEL.read(rec[i][0]) for i in selected),pins)

def opaque_candidate_scope(doc,scope_ids,*,location=None):
    """Future finite visibility consumer. Nothing here grants pixel/physical
    opacity approval. Unknown/transparent faces cannot be dropped to get a
    misleading opaque-only visibility result; exact requested scope held."""
    need(doc['format']==FORMAT and doc['production_release'] is False,'not documentary world geometry role candidate')
    objects=[o for o in doc['objects'] if location is None or o['location']==location]
    by={f['id']:f for o in objects for f in o['faces']}
    need(len(by)==sum(len(o['faces']) for o in objects) and scope_ids and len(scope_ids)==len(set(scope_ids)) and set(scope_ids)==set(by),'incomplete, foreign or duplicate full location face scope')
    wait(all(by[i]['opaque_visibility_candidate'] and by[i]['optical_model']=='OPAQUE_MODEL' for i in scope_ids),'opaque-only visibility unsupported by exact source material role')
    return dict(surfaces=sorted(scope_ids),authority='CONDITIONAL_OPAQUE_DOCUMENTARY_GEOMETRY_ONLY',actual_opaque_visibility_verified=False,production_release=False)

def opaque_on_record(c,scope_ids,*,location=None):
    # Require actual independently rederived current diagnostic lineage;
    # caller cannot supply a rehashed or arbitrarily subsetted role document.
    m,rec,a,p=SP.assert_live(c,KIND);need(a.get('draft') is True,'geometry roles not diagnostic')
    st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong exact geometry role scope')
    d=derive(m,c,rec,s,g);need(PC.same(d,NG.CEL.read(p)),'foreign/rehashed geometry role document')
    SP.unchanged(c,m,rec)
    return opaque_candidate_scope(d,scope_ids,location=location)

def stage_declared(c,a):
    stages=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(stages)==1 and stages[0].get('diagnostic') is True and stages[0].get('run')==['{py}',WORKER,KIND] and stages[0].get('makes')==[declaration(a['id'])],'exact diagnostic geometry-role stage declaration')
    return stages[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'exact geometry-role metadata mode')
    if code_only:
        need(output is None,'code-only cannot write geometry role candidate')
        return dict(format=FORMAT,mode=mode,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact geometry role output')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    st=stage_declared(c,declared);need(st['inputs']==selected,'wrong exact ordered source roles')
    raw=W.canon(derive(live,c,rec,selected,guards))+b'\n'
    CW.snapshot_same(live,c,rec,selected,guards);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'geometry role candidate changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=FORMAT,mode=mode,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_release=False)

def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current documentary occupancy/material role geometry, actual physical/light/visual proof separate',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='independent exact native/world source role topology and native contact replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,rec,a,p=SP.assert_live(c,KIND);need(a.get('draft') is True,'world geometry roles must remain diagnostic')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong ordered geometry role source')
        d=derive(m,c,rec,s,g);need(PC.same(d,NG.CEL.read(p)),'geometry role candidate differs from exact current replay');SP.unchanged(c,m,rec)
        return [line('WORLD-GEOMETRY-ROLE-01','PASS','exact finite topology and native support/contact role candidates'),line('WORLD-GEOMETRY-ROLE-02','NEEDS REVIEW',d['holds']+d['unresolved'])]
    except (PC.Hold,SP.Hold) as e:return [line('WORLD-GEOMETRY-ROLE-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('WORLD-GEOMETRY-ROLE-01','FAIL',e)]

REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[KIND,*ROLES],unit='artifact',tolerance='exact source material and finite geometry roster; no inferred closed volume or physical support/opacity',tolerance_source='actual native stage/motion/layout and original documentary geometry role declaration',department='background',severity='blocking',checker=WORKER+':gate',controls=['world_geometry_roles:test_two_native_numeric_material_roles','world_geometry_roles:test_registered_roles'],faults=['world_geometry_roles:test_open_sheet_cannot_be_closed_volume','world_geometry_roles:test_wrong_material_scope_support_and_unknown','world_geometry_roles:test_unknown_model_does_not_infer_opacity','world_geometry_roles:test_registered_roles']) for i,p in [('WORLD-GEOMETRY-ROLE-01','exact native finite geometry roles and documentary material scope'),('WORLD-GEOMETRY-ROLE-02','actual opacity/contact/load and visual evidence remain held')]]
