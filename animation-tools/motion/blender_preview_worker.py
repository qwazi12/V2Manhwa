"""Generic native grey Blender preview builder, not a production art renderer.

Preparing the JSON scene/arguments writes no media.  The future Blender
entrypoint is deliberately separate and requires a fresh exact owner-signed
diagnostic permission, current registered ancestry and matching backend bytes.
It never publishes, interpolates, changes motion/camera, or adopts art.
"""
import hashlib,json,math,os,sys,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RULES='blender-preview-1'
REQUEST='native-preview-request-1'
FORMAT='native-preview-scene-1'
KIND='native-preview-plan'
OWNER_GATE='preview-render'
OWNER_RULE='preview-owner-1'
ENGINES={'WORKBENCH','CYCLES_CPU'}
POSES={'physical','drawing'}
MAX_BYTES=48*1024*1024
MAX_FRAMES=240
B2Z=((1,0,0),(0,0,-1),(0,1,0))

def need(ok,msg):
    if not ok:raise ValueError(msg)
def canon(d):return json.dumps(d,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def digest(d):return hashlib.sha256(canon(d)).hexdigest()
def sha(p):
    h=hashlib.sha256()
    p=Path(p);before=p.stat()
    need(p.is_file() and not p.is_symlink() and not getattr(before,'st_flags',0)&0x40000000,'missing/symlink/unavailable file')
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    after=p.stat();need((before.st_size,before.st_mtime_ns,before.st_ino)==(after.st_size,after.st_mtime_ns,after.st_ino),'file changed while hashing')
    return h.hexdigest()
def read(p):
    p=Path(p);need(p.stat().st_size<=64*1024*1024,'JSON exceeds bound')
    def pairs(rows):
        d={}
        for k,v in rows:need(k not in d,'duplicate JSON name');d[k]=v
        return d
    def bad(v):raise ValueError('nonfinite JSON number')
    return json.loads(p.read_text(),object_pairs_hook=pairs,parse_constant=bad)
def pin(a):return {k:a[k] for k in ('id','kind','version','fp','sha256')}
def lineage_pin(a):return dict(pin(a),path=a['path'])
def vec(v,n):
    need(isinstance(v,(list,tuple)) and len(v)==n and all(type(x) in (int,float) and math.isfinite(x) for x in v),'invalid finite vector')
    return tuple(float(x) for x in v)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def scale(a,k):return tuple(k*x for x in a)
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return math.sqrt(dot(a,a))
def unit(a):n=norm(a);need(n>1e-9,'degenerate vector');return scale(a,1/n)
def zup(p):return (p[0],-p[2],p[1])
def equal_vec(a,b,tol=1e-6):return len(a)==len(b) and all(abs(x-y)<=tol for x,y in zip(a,b))

def camera_check(c,canvas,joints):
    W,H=canvas;T=c['matrix_world'];P=c['projection_matrix']
    need(len(T)==4 and len(P)==3 and vec(T[3],4)==(0.,0.,0.,1.),'invalid camera matrix')
    T=[vec(row,4) for row in T];P=[vec(row,4) for row in P]
    R=[tuple(T[k][j] for k in range(3)) for j in range(3)];e=tuple(T[k][3] for k in range(3))
    need(all(abs(dot(a,b)-(i==j))<1e-6 for i,a in enumerate(R) for j,b in enumerate(R)) and abs(dot(cross(R[0],R[1]),R[2])-1)<1e-6,'mirrored or nonmetric Blender camera')
    need(c['resolution']==canvas and c['basis']=='blender-rh-zup-m' and c['sensor_fit']=='HORIZONTAL' and c['pixel_aspect']==[1,1],
         'camera resolution/basis differs')
    k=c['lens_mm']*W/c['sensor_width_mm']
    need(math.isfinite(k) and k>0 and 0<c['clip_start_m']<c['clip_end_m'],'invalid focal/clip')
    # Reconstruct all 12 matrix entries from Blender world extrinsics, not
    # just the producer's claimed image landmarks.
    native=lambda p:(p[0],p[2],-p[1])
    right=native(R[0]);down=scale(native(R[1]),-1);forward=scale(native(R[2]),-1);eye=native(e)
    rows=[add(scale(right,k),scale(forward,W/2)),add(scale(down,k),scale(forward,H/2)),forward]
    want=[(*r,-dot(r,eye)) for r in rows]
    need(all(equal_vec(a,b,1e-5) for a,b in zip(P,want)),'Blender camera does not reproject exact native matrix')
    for j in joints:
        X=vec(j['world_m'],3);q=sub(zup(X),e);local=tuple(dot(q,r) for r in R);d=-local[2]
        need(abs(d-j['depth_m'])<=1e-6,'joint depth disagrees with camera')
        uv=None if d<=c['clip_start_m'] else (W/2+k*local[0]/d,H/2-k*local[1]/d)
        need((uv is None and j['pixel'] is None) or (uv is not None and j['pixel'] is not None and equal_vec(uv,j['pixel'])),'joint projection disagrees with camera')

def capsule_mesh(a,b,r,segments=16,hemi=6):
    """Explicit finite capsule mesh; metric axis endpoints and radius kept.
    Tessellation is a diagnostic raster approximation, not new anatomy.
    """
    a,b=vec(a,3),vec(b,3);need(type(r) in (int,float) and math.isfinite(r) and r>0,'invalid capsule radius')
    axis=sub(b,a);length=norm(axis);z=unit(axis) if length>1e-9 else (0.,0.,1.)
    aux=(0.,1.,0.) if abs(z[1])<.9 else (1.,0.,0.);x=unit(cross(aux,z));y=cross(z,x)
    vertices=[sub(a,scale(z,r))];rings=[]
    def ring(c,phi):
        base=add(c,scale(z,r*math.sin(phi)));rad=r*math.cos(phi);inds=[]
        for j in range(segments):
            t=2*math.pi*j/segments
            inds.append(len(vertices));vertices.append(add(base,scale(add(scale(x,math.cos(t)),scale(y,math.sin(t))),rad)))
        rings.append(inds)
    for j in range(1,hemi+1):ring(a,-math.pi/2+j*math.pi/(2*hemi))
    if length>1e-9:ring(b,0.)
    for j in range(1,hemi):ring(b,j*math.pi/(2*hemi))
    top=len(vertices);vertices.append(add(b,scale(z,r)))
    faces=[]
    for j in range(segments):faces.append((0,rings[0][(j+1)%segments],rings[0][j]))
    for lo,hi in zip(rings,rings[1:]):
        for j in range(segments):k=(j+1)%segments;faces.append((lo[j],lo[k],hi[k],hi[j]))
    for j in range(segments):faces.append((rings[-1][j],rings[-1][(j+1)%segments],top))
    return vertices,faces

def grey(index,n):return .20+.62*(index+1)/(n+1)
def palette(guide):
    actors=sorted(guide['skeletons'])
    mats=sorted({s['material'] for f in guide['frames'] for o in f['objects'].values() for s in o['surfaces']})
    return dict(actor={w:[grey(i,len(actors))]*3+[1.] for i,w in enumerate(actors)},
                material={s:[.52+.29*(i+1)/(len(mats)+1)]*3+[1.] for i,s in enumerate(mats)})

def build_scene(guide,request,gpin,rpin,ancestors):
    need(guide.get('format')=='native-guide-scene-1' and guide.get('authority')=='NUMERICAL_GUIDE_ONLY' and guide.get('production_eligible') is False,'not exact numeric native scene')
    need(set(request)=={'format','rate','pose','engine'} and request['format']==REQUEST and type(request['rate']) is int and request['rate'] in (24,48,60)
         and request['pose'] in POSES and request['engine'] in ENGINES,'unsupported preview request')
    W,H=guide['canvas'];need(type(W) is int and type(H) is int and 16<=W<=3840 and 16<=H<=2160,'invalid preview canvas')
    cols=palette(guide);frames=[];roster=set(guide['skeletons'])
    for f in guide['frames']:
        uses=[u for u in f['uses'] if u['rate']==str(request['rate'])]
        if not uses:continue
        need(len(uses)==1 and type(uses[0]['frame']) is int and type(f['i']) is int,'ambiguous native preview frame')
        actual=f['physical_actors'];drawn=f['drawing_actors'];need(set(actual)==set(drawn)==roster,'missing/foreign actors')
        chosen=actual if request['pose']=='physical' else drawn
        joints=[j for a in chosen.values() for j in (a.get('joints') or {}).values()]
        camera_check(f['camera'],[W,H],joints)
        # Geometry is exactly the guide's finite world faces and chosen pose.
        world=[v for v in f['blender_objects'] if v['primitive']=='finite_polygon']
        caps=[v for v in f['blender_objects'] if v['primitive']=='capsule'] if request['pose']=='physical' else f['blender_drawing_actor_objects']
        expected={p['id']:(who,p) for who,r in chosen.items() for p in r['parts']}
        need(set(expected)=={v['id'] for v in caps} and len(expected)==len(caps),'missing/extra rig part')
        for v in caps:
            who,p=expected[v['id']]
            need(v['actor']==who and equal_vec(v['a_blender_m'],zup(vec(p['a_m'],3))) and equal_vec(v['b_blender_m'],zup(vec(p['b_m'],3))) and v['radius_m']==p['radius_m'],'rig geometry/identity changed')
        surf={s['id']:(oid,s) for oid,o in f['objects'].items() for s in o['surfaces']}
        need(len(surf)==len(world) and set(surf)=={v['id'] for v in world},'missing/foreign prop or set face')
        for v in world:
            oid,s=surf[v['id']]
            need(v['object']==oid and v['material']==s['material'] and len(v['vertices_blender_m'])==len(s['world_m'])
                and all(equal_vec(a,zup(vec(b,3))) for a,b in zip(v['vertices_blender_m'],s['world_m']))
                and v['face']==list(range(len(s['world_m']))) and len(v['face'])>=3,'finite surface geometry/material changed')
        need(not (set(expected)&set(surf)),'colliding scene object IDs')
        n=uses[0]['frame'];step=guide['clock']['hz'][0]/guide['clock']['hz'][1]/request['rate']
        need(step.is_integer() and f['i']==n*int(step),'wrong native frame clock')
        primitives=[dict(v,color_rgba=cols['material'][v['material']]) for v in world]+[dict(v,color_rgba=cols['actor'][v['actor']]) for v in caps]
        frames.append(dict(n=n,i=f['i'],shot=f['shot'],camera=f['camera'],primitives=primitives,objects=list(f['objects']),clip_uncertain=f.get('clip_uncertain',[]),
                           output=f"frame-{n:06d}.png"))
    need(0<len(frames)<=MAX_FRAMES and [f['n'] for f in frames]==sorted(set(f['n'] for f in frames)),'empty/oversized/duplicate preview frame scope')
    d=dict(format=FORMAT,version=RULES,guide=gpin,request=rpin,ancestors=ancestors,canvas=[W,H],rate=request['rate'],pose=request['pose'],engine=request['engine'],
           scope=guide['scope'],palette=cols,frames=frames,worker_sha256=sha(Path(__file__)),
           authority='PRIVATE_GREY_DIAGNOSTIC_ONLY',production_eligible=False,provider_authorized=False,
           limitations=['diagnostic grey identity colors, not source albedo or lighting','finite capsule tessellation and polygon proxy, no verified final art','never a release artifact'])
    need(len(canon(d))<=MAX_BYTES,'preview scene exceeds bounded size; reduce native guide scope')
    return d

def deps():
    sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'finish')]
    from manifest import Manifest
    from finish import cel_on_record as CEL,native_guides as NG
    from assets import pack_gate as PG
    return Manifest,CEL,NG,PG

def derive(c,m,rec,a):
    _,CEL,NG,_=deps()
    gid=CEL.one(a,rec,'native-guides');rid,R=CEL.data_format(a,rec,REQUEST)
    need({gid,rid}=={p['id'] for p in a['parents']},'unused/foreign preview input')
    from gateset import Ctx
    path,b=rec[gid];guide=read(path);expected=NG.make(Ctx(c.root,c.project,path,m=m,id=gid))
    need(canon(guide)==canon(expected),'registered native guide differs from live geometry')
    ancestors=[lineage_pin(v) for k,(p,v) in sorted(rec.items()) if k!=c.id]
    return build_scene(guide,R,pin(b),pin(rec[rid][1]),ancestors)

def prepare(m,parent_ids,root,project,*,guard_ids=()):
    """Pure data worker: selected roles stay direct; guard-only siblings belong
    to the exact immutable ancestor roster, never to guide/request roles."""
    Manifest,CEL,NG,PG=deps()
    from gateset import Ctx
    live=Manifest(m.path,project=m.project,trust=m.trust);ids=list(parent_ids);guards=list(guard_ids)
    need(len(ids+guards)==len(set(ids+guards)) and ids,'missing/duplicate preview inputs or guards')
    c=Ctx(root,project,live.path,m=live,id=None);rec={}
    for i in ids+guards:rec.update(PG._closure(live,i,PG._declared(c)))
    need(all(m.d['artifacts'].get(i)==a for i,(p,a) in rec.items()),'stale manifest context')
    d=derive(c,live,rec,dict(parents=[dict(id=i) for i in ids]))
    again=Manifest(m.path,project=m.project,trust=m.trust);replay={}
    for i in ids+guards:replay.update(PG._closure(again,i,PG._declared(c)))
    need(replay==rec,'preview inputs changed during preparation');return d

def replay(c):
    _,CEL,_,_=deps();m,rec,a=CEL.parent_scope(c,KIND)
    need(a.get('draft') is True,'preview plan is always a draft')
    d=derive(c,m,rec,a);need(canon(read(c.file))==canon(d),'preview scene differs from exact current guide')
    CEL.unchanged(c,m,rec);return d

def write_atomic(path,data):
    """Write only JSON scene data; exclusive final name, no overwriting."""
    path=Path(path);need(not path.exists() and path.parent.is_dir(),'scene output exists or parent missing')
    fd,tmp=tempfile.mkstemp(prefix='.preview-data-',suffix='.tmp',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:f.write(canon(data));f.flush();os.fsync(f.fileno())
        os.link(tmp,path) # fails if destination exists; no overwrite
    finally:
        Path(tmp).unlink(missing_ok=True)
    return path

def _row(c,r,v,msg,units,kind='measured'):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=r,verdict=v,entity=c.id,unit='preview-frame',units=units if v=='PASS' else [],missing=[] if v=='PASS' else units,shot='all',frames=None,
        expected='exact native scene description, private diagnostic only',observed=msg,evidence=dict(kind=kind,source='native guide and scene replay',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='motion/blender_preview_worker.py',checker_version=RULES))
def gate(c):
    try:d=replay(c)
    except (Exception,SystemExit) as e:return [_row(c,'BPV-01','FAIL',str(e)[:300],[c.id])]
    return [_row(c,'BPV-01','PASS',f"{len(d['frames'])} exact native preview scene descriptions",[f['n'] for f in d['frames']]),
            _row(c,'BPV-02','NEEDS REVIEW','backend not invoked; pixels, rendering host and visual assessment absent',[c.id],'declared')]

def executable(p):
    p=Path(p).resolve();need(p.is_file() and os.access(p,os.X_OK),'renderer executable unavailable')
    return dict(path=str(p),sha256=sha(p))
def destination(m,id):
    a=m.d['artifacts'][id]
    # Output cannot overwrite any prior preview or leave the project.
    return m.root.resolve()/('private-grey-preview-'+a['fp'][:20])
def permission_evidence(m,id,exe):
    """Exact evidence to present to the owner; never signs or executes."""
    a=m.d['artifacts'][id];d=read(m.file(id));need(a['kind']==KIND and d['format']==FORMAT,'wrong preview kind')
    technical=m.verdict(id,'preview-plan',RULES)
    need(technical is not None and technical['verdict']=='NEEDS REVIEW' and
         {e['rule']:e['verdict'] for e in technical['evidence']}=={'BPV-01':'PASS','BPV-02':'NEEDS REVIEW'},
         'current exact technical preview gate record required')
    return [dict(rule='BPV-OWNER',verdict='PASS',observed='private diagnostic only; exact bounded preview approved for execution',
                 technical_record_sha256=digest(technical),
                 plan=pin(a),engine=d['engine'],rate=d['rate'],pose=d['pose'],frames=[f['n'] for f in d['frames']],
                 backend=executable(exe),worker_sha256=sha(Path(__file__)),output=str(destination(m,id)),production_eligible=False)]
def runtime_manifest(manifest,id,exe,expected_sha,trust=None):
    """Runtime recheck uses the studio's real signer and immutable records.
    In Blender always use pinned trust, never a caller-chosen trust registry.
    """
    sys.path.insert(0,str(ROOT/'studio'))
    from manifest import Manifest,record_fingerprint,dependency_refs
    m=Manifest(manifest,trust=trust);a=m.d['artifacts'].get(id)
    need(a and a['kind']==KIND and a.get('draft') is True,'not an exact draft preview plan')
    path=m.file(id).resolve();need(path.is_relative_to(m.root.resolve()) and sha(path)==a['sha256']==expected_sha,'preview scene hash/path differs')
    v=m.verdict(id,OWNER_GATE,OWNER_RULE)
    need(v is not None and v['verdict']=='PASS' and
         not m._signed(v,'owner',action='verdict',i=id,gate=OWNER_GATE,rule_version=OWNER_RULE,finding='',decision=v['verdict'],evidence=v['evidence']),
         'missing/invalid exact owner diagnostic permission')
    need(canon(v['evidence'])==canon(permission_evidence(m,id,exe)),'owner permission scope/backend/output differs')
    d=read(path);need(d['worker_sha256']==sha(Path(__file__)) and d['production_eligible'] is False and d['provider_authorized'] is False,'worker/authority changed')
    # The signed plan enumerates all current exact ancestors. Resolve their
    # paths from the manifest, never arbitrary paths in unapproved input.
    pins={r['id']:r for r in d['ancestors']};need(len(pins)==len(d['ancestors']),'duplicate ancestry')
    visited=set();active=set()
    def walk(j):
        need(j not in active,'cyclic registered preview input')
        if j in visited:return
        active.add(j);b=m.d['artifacts'].get(j);need(b is not None,'missing registered preview ancestor')
        if j!=id:need(pins.get(j)==lineage_pin(b),'stale/foreign signed ancestry')
        raw=Path(os.path.abspath(m.root.resolve()/b['path']));need(raw==raw.resolve() and sha(raw)==b['sha256'],'registered preview input missing/changed/symlink')
        need(record_fingerprint(b)==b['fp'],'changed record fingerprint')
        for ref in dependency_refs(b):
            p=m.d['artifacts'].get(ref['id']);need(p and all(ref.get(k)==p[k] for k in ('id','version','fp','sha256')),'stale parent snapshot')
            walk(ref['id'])
        # Never render a current artifact with an unresolved measured FAIL.
        for g in {v['gate'] for v in m.d['verdicts'] if v['artifact']==j}:
            vv=m.verdict(j,g)
            need(vv is None or vv['verdict']!='FAIL','current failed registered preview input '+j+'/'+g)
        active.remove(j);visited.add(j)
    walk(id);need(visited==set(pins)|{id},'unused/omitted signed ancestors')
    gid=d['guide']['id'];rid=d['request']['id']
    need(set(r['id'] for r in a['parents'])=={gid,rid} and pin(m.d['artifacts'][gid])==d['guide'] and pin(m.d['artifacts'][rid])==d['request'],'preview guide/request changed')
    # Independent pure conversion replay inside Blender, no heavy OpenCV import.
    expected=build_scene(read(m.file(gid)),read(m.file(rid)),d['guide'],d['request'],d['ancestors'])
    need(canon(expected)==canon(d),'preview scene failed runtime conversion replay')
    need(not destination(m,id).exists(),'preview destination already exists')
    return m,d

def command(c,exe):
    """Return argv only, after full live native replay and exact signed guard.
    External test trust exercises guards but is not runnable on the host.
    """
    replay(c);m,d=runtime_manifest(c.m.path,c.id,exe,c.m.d['artifacts'][c.id]['sha256'],trust=c.m.trust)
    from signer import PINNED
    runnable=m.trust==PINNED.resolve()
    argv=[executable(exe)['path'],'--background','--factory-startup','--disable-autoexec','--python',str(Path(__file__).resolve()),'--',
          '--approved-grey-preview',str(m.path.resolve()),c.id,m.d['artifacts'][c.id]['sha256']]
    return dict(argv=argv,runnable=runnable,diagnostic_only=True,output=str(destination(m,c.id)),scene_sha256=m.d['artifacts'][c.id]['sha256'],
                note='external fixture trust is never runnable' if not runnable else 'private preview only; command not invoked')

def blender_entry(args):
    """Future explicit execution entry. Never invoked by build or tests."""
    raise ValueError('private preview has no current signed media-run route')
    need(len(args)==4 and args[0]=='--approved-grey-preview','no approved diagnostic command')
    import bpy
    from mathutils import Matrix
    _,manifest,id,h=args
    m,d=runtime_manifest(manifest,id,bpy.app.binary_path,h) # pinned studio trust
    out=destination(m,id);tmp=Path(tempfile.mkdtemp(prefix='.private-grey-preview-',dir=out.parent))
    try:
        receipts=[]
        for f in d['frames']:
            # Recheck owner decision and all current data before each sample.
            runtime_manifest(manifest,id,bpy.app.binary_path,h)
            bpy.ops.wm.read_factory_settings(use_empty=True)
            scene=bpy.context.scene;scene.unit_settings.system='METRIC';scene.unit_settings.scale_length=1.0
            data=bpy.data.cameras.new('native-camera');cam=bpy.data.objects.new('native-camera',data);scene.collection.objects.link(cam)
            c=f['camera'];cam.matrix_world=Matrix(c['matrix_world']);data.type='PERSP';data.sensor_fit='HORIZONTAL';data.sensor_width=c['sensor_width_mm'];data.lens=c['lens_mm'];data.clip_start=c['clip_start_m'];data.clip_end=c['clip_end_m'];scene.camera=cam
            scene.render.resolution_x,scene.render.resolution_y=d['canvas'];scene.render.resolution_percentage=100
            scene.render.pixel_aspect_x=scene.render.pixel_aspect_y=1;scene.render.fps=d['rate']
            scene.view_settings.view_transform='Standard'
            if d['engine']=='WORKBENCH':
                scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.color_type='OBJECT';scene.display.shading.light='STUDIO';scene.display.shading.show_shadows=True
            else:
                scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8
            scene.world=bpy.data.worlds.new('diagnostic-grey-world');scene.world.color=(.12,.12,.12)
            for p in f['primitives']:
                V,F=(capsule_mesh(p['a_blender_m'],p['b_blender_m'],p['radius_m']) if p['primitive']=='capsule' else (p['vertices_blender_m'],[p['face']]))
                mesh=bpy.data.meshes.new(p['id']);mesh.from_pydata(V,[],F);mesh.update();o=bpy.data.objects.new(p['id'],mesh);scene.collection.objects.link(o);o.color=p['color_rgba']
                if d['engine']=='CYCLES_CPU':
                    mat=bpy.data.materials.new(p['id']);mat.use_nodes=True;nodes=mat.node_tree.nodes;nodes.clear();em=nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=p['color_rgba'];em.inputs['Strength'].default_value=1.;result=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(em.outputs['Emission'],result.inputs['Surface']);mesh.materials.append(mat)
            target=tmp/f['output'];scene.render.image_settings.file_format='PNG';scene.render.filepath=str(target)
            bpy.ops.render.render(write_still=True)
            need(target.is_file(),'renderer returned no image')
            receipts.append(dict(n=f['n'],i=f['i'],shot=f['shot'],file=f['output'],sha256=sha(target)))
        runtime_manifest(manifest,id,bpy.app.binary_path,h)
        write_atomic(tmp/'receipt.json',dict(format='private-grey-preview-receipt-1',scene_sha256=h,frames=receipts,authority='DRAFT_DIAGNOSTIC_NOT_OBSERVED',production_eligible=False))
        # Reserve the final output exclusively, then install the fully
        # staged frames as a single directory. Never replace an existing
        # result even if another process raced the last guard.
        out.mkdir(exist_ok=False)
        os.rename(tmp,out/'frames')
    finally:
        if tmp.exists():shutil.rmtree(tmp) # exclusively created staging folder

REGISTRY=[
 dict(id='BPV-01',family='preview',purpose='exact live numeric scene, fixed camera and finite geometry',applies_to=['studio'],inputs=['native-guides','native-preview-plan'],unit='preview-frame',tolerance='exact',tolerance_source='registered scene replay and independent projection',department='layout',severity='blocking',controls=['blender_preview_worker:test_registered_scene'],faults=['blender_preview_worker:test_tampered_scene'],checker='motion/blender_preview_worker.py:gate'),
 dict(id='BPV-02',family='preview',purpose='no renderer execution or artistic approval inferred',applies_to=['studio'],inputs=['native-preview-plan'],unit='preview-frame',tolerance='not measured',tolerance_source='independent future render/inspection required',department='layout',severity='blocking',controls=['blender_preview_worker:test_registered_scene'],faults=['blender_preview_worker:test_unsigned_and_reviewer_refused'],checker='motion/blender_preview_worker.py:gate')]
if __name__=='__main__':
    need('--' in sys.argv,'build-only library: use prepare; direct invocation requires explicit approved Blender command')
    blender_entry(sys.argv[sys.argv.index('--')+1:])
