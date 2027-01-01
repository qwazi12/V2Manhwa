"""Private isolated Blender child. No unsigned entry or direct CLI fallback.

Every process independently verifies the already signed owner MA and exact
preview owner/reviewer decisions using the shipped OpenSSH verifier and pinned
trust. All files are private staging outputs; parent separately checks and seals.
"""
import base64,datetime,hashlib,json,math,os,sys,platform
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
# Pure Python imports only before authorization. Never import bpy or numpy
# (and never touch renderer/output files) until exact signatures verified.
from studio import signer as SG,media_authority as MA
from motion import blender_preview_worker as BP
MODE='native-preview-render-execution'
OWNER='preview-technical-owner';OWNER_RULE='preview-technical-owner-1'
ISOLATION='preview-backend-isolation';ISOLATION_RULE='preview-backend-isolation-2'
CHILD_FORMAT='native-preview-isolated-child-1'
KINDS=('native-preview-rgba','native-preview-label-map','native-preview-depth-map','native-preview-joint-readback')
SUFFIX={KINDS[0]:'rgba.png',KINDS[1]:'labels.npy',KINDS[2]:'depth.npy',KINDS[3]:'joints.json'}
MAX_JOB=64*1024*1024

def need(ok,msg):
    if not ok:raise ValueError(msg)
def read(path):
    p=Path(path);need(p.is_file() and not p.is_symlink() and p.stat().st_size<=MAX_JOB,'invalid exact private job file');
    def pairs(rows):
        d={}
        for k,v in rows:need(k not in d,'duplicate private packet JSON key');d[k]=v
        return d
    def invalid(x):raise ValueError('nonfinite private packet JSON')
    return json.loads(p.read_bytes(),object_pairs_hook=pairs,parse_constant=invalid)
def hx(x):return isinstance(x,str) and len(x)==64 and all(y in '0123456789abcdef' for y in x)
def signature_facts(project,pin,gate,rule,record):
    return SG.facts('verdict',project=project,artifact=pin['id'],shot=None,version=pin['version'],fingerprint=pin['fp'],sha256=pin['sha256'],gate=gate,rule_version=rule,finding='',decision='PASS',evidence=SG.digest(record['evidence']),signer=record['by'],key_id=record['key_id'],event=record['event'],time=record['time'])
def check_decision(project,pin,gate,rule,record,role,scope,observed,rule_id):
    need(record.get('artifact')==pin['id'] and record.get('sha256')==pin['sha256'] and record.get('fp')==pin['fp'] and record.get('version')==pin['version'] and record.get('gate')==gate and record.get('rule_version')==rule and record.get('verdict')=='PASS','signed decision stale/foreign scope')
    need(record.get('evidence')==[dict(rule=rule_id,verdict='PASS',observed=observed,scope=scope)],'signed decision not exact independent private scope')
    got=SG.verify(signature_facts(project,pin,gate,rule,record),record['sig'],SG.PINNED,role)
    need(got==role,'wrong independent signer role')

def owner_scope(plan,plan_pin):
    return dict(plan=plan_pin,backend=plan['backend'],backend_descriptor=plan['backend_descriptor'],scene_sha256=BP.digest(plan['scene']),scope_sha256=BP.digest(plan['alignment_scope']),output_contract=plan['output_contract'],execution='AWAIT_EXACT_SIGNED_MEDIA_STAGE_AND_INDEPENDENT_BACKEND_ISOLATION',production_release=False)
def file_name(n,kind):
    need(type(n)is int and 0<=n<10_000_000 and kind in KINDS,'invalid exact frame readback role')
    return f'frame-{n:07d}-{SUFFIX[kind]}'

def validate_packet(packet,*,verify=True,binary=None,clock=None,check_parent=True):
    # Shape validation and cryptographic scope are separate: verify=False is
    # only a pure metadata helper, never used by the actual child entry.
    need(type(packet)is dict and set(packet)=={'format','authorization','plan','plan_pin','owner_decision','backend_review','isolation_scope','readbacks','output','parent_pid'},'unexpected private job fields')
    need(packet['format']==CHILD_FORMAT,'wrong child contract')
    a=packet['authorization'];need(type(a)is dict and set(a)=={'document','project_raw_base64','stage_id','stage_sha256','tools','source_scope_sha256','source_scope'},'wrong signed MA child envelope')
    doc=a['document'];need(type(doc)is dict and set(doc)=={'payload','by','key_id','event','time','sig'},'explicit owner MA signature absent');p=doc['payload']
    need(p['format']==MA.RULES and p['issued_at']==doc['time'],'wrong MA scope/time')
    raw=base64.b64decode(a['project_raw_base64'],validate=True);need(len(raw)<=MAX_JOB and MA.sha(raw)==p['project_sha256'],'signed project bytes changed')
    project=json.loads(raw);need(SG.digest(project)==p['graph_sha256'] and project['name']==p['project'],'signed graph changed')
    stage=[s for s in project['stages'] if s['id']==a['stage_id']];need(len(stage)==1 and SG.digest(stage[0])==a['stage_sha256'],'signed preview stage changed')
    st=stage[0];need(st.get('run')==['{py}','motion/preview_execution.py',MODE] and not st.get('diagnostic') and len(st.get('makes',[]))==1 and st['makes'][0]['kind']==MODE,'wrong trusted media stage')
    need(any(x==dict(id=st['id'],mode=MODE,declaration_sha256=a['stage_sha256']) for x in p['stages']),'stage not included in exact owner MA')
    need(p['tools_sha256']==(SG.digest(a['tools']) if a['tools'] is not None else None) and SG.digest(a['source_scope'])==a['source_scope_sha256']==p['source_scope_sha256'],'signed tools/source scope changed')
    now=datetime.datetime.now(datetime.timezone.utc) if clock is None else clock
    need(MA.timevalue(p['issued_at'])<=now<MA.timevalue(p['expires_at']) and datetime.timedelta(0)<MA.timevalue(p['expires_at'])-MA.timevalue(p['issued_at'])<=datetime.timedelta(hours=24),'owner media scope expired/not current')
    plan=packet['plan'];pin=packet['plan_pin'];need(pin['kind']=='native-preview-technical-plan' and plan['format']=='native-preview-technical-plan-1' and plan['authority']=='NONRELEASE_TECHNICAL_PREVIEW_PLAN_ONLY' and plan['production_release'] is False,'not exact nonrelease technical plan')
    # Metadata serialization from ordinary worker is canonical with newline.
    need(MA.sha(BP.canon(plan)+b'\n')==pin['sha256'],'signed technical plan bytes changed')
    need(set(st.get('inputs',[]))=={pin['id'],plan['backend']['id']},'execution selected roles differ from exact plan/backend')
    scene=plan['scene'];need(scene['engine']=='CYCLES_CPU' and scene['production_eligible'] is False and st['makes'][0]['fps']==scene['rate'],'only exact private Cycles CPU audited path supported')
    B=plan['backend_descriptor'];scope=packet['isolation_scope'];need(scope['backend']==plan['backend'] and scope['descriptor']==B and scope['child_sha256']==BP.sha(Path(__file__)) and scope['worker_sha256']==BP.sha(Path(BP.__file__)) and scope['signer_sha256']==BP.sha(Path(SG.__file__)) and scope['media_scope_sha256']==BP.sha(Path(MA.__file__)) and scope['motion_package_sha256']==BP.sha(ROOT/'motion/__init__.py'),'isolated child or approved backend changed')
    if binary is not None:need(B['executable']==BP.executable(binary),'actual Blender executable changed')
    need(scope['host']==dict(system=platform.system(),release=platform.release(),machine=platform.machine()) and scope['host']['system']=='Darwin' and scope['checks']=={k:True for k in ('exact_binary','exact_readonly_application_tree','readonly_job','signed_scope_verified','network_denied','outside_write_denied','only_blender_and_openssh_exec','bounded_process_group','actual_renderer_geometry_readback')},'actual independent isolation obligations incomplete')
    R=packet['readbacks'];want={(f['n'],k) for f in scene['frames'] for k in KINDS};need(type(R)is list and len(R)==len(want) and {(x['n'],x['kind']) for x in R}==want and len({x['id'] for x in R})==len(R),'wrong exact readback roster')
    stages=project['stages'];by={f['n']:f for f in scene['frames']}
    for x in R:
        f=by[x['n']];need(set(x)=={'id','kind','n','i','shot','file'} and (x['i'],x['shot'],x['file'])==(f['i'],f['shot'],file_name(f['n'],x['kind'])),'wrong readback native clock/path')
        matches=[s for s in stages if s.get('run')==['{py}','motion/preview_execution.py',x['kind']] and set(s.get('inputs',[]))=={pin['id'],st['makes'][0]['id']} and len(s.get('makes',[]))==1 and s['makes'][0]['id']==x['id']]
        need(len(matches)==1 and matches[0]['makes'][0].get('kind')==x['kind'] and matches[0]['makes'][0].get('fps')==scene['rate'] and matches[0]['makes'][0].get('shot')==f['shot'] and matches[0]['makes'][0].get('frames')==[f['n'],f['n']],'readback not in exact signed ordinary graph')
    root=Path(a['source_scope']['identity']['root']);out=Path(packet['output']);need(out.is_absolute() and out.resolve()==out and out.name=='readback','unsafe private preview output')
    staging=root/'.staging';need(out.is_relative_to(staging) and len(out.relative_to(staging).parts)>=3 and out.relative_to(staging).parts[0].endswith('-'+str(packet['parent_pid'])),'output outside exact current runner attempt')
    if verify:
        need((not check_parent) or os.getppid()==packet['parent_pid'],'not current isolated parent supervisor')
        need(SG.verify(MA.facts(p,doc),doc['sig'],SG.PINNED,'owner')=='owner','owner MA signature invalid')
        check_decision(project['name'],pin,OWNER,OWNER_RULE,packet['owner_decision'],'owner',owner_scope(plan,pin),'exact private technical preview work order only','PVT-OWNER')
        check_decision(project['name'],plan['backend'],ISOLATION,ISOLATION_RULE,packet['backend_review'],'reviewer',scope,'independent exact Blender isolation and readback scope','PVT-ISOLATION')
    return st,scene

# Actual backend entry is private and cryptographically checked. This code
# is intentionally not invoked by regression or code-only commands.
def write_new(path,doc):
    # Private staging publication is sealed by the parent; no sidecar tmp
    # path is permitted by the exact child sandbox.
    with Path(path).open('xb') as f:f.write(BP.canon(doc));f.flush();os.fsync(f.fileno())

def sandbox_probe():
    """Actual private child must observe the outside-read denial. The public
    world-readable system file is opened but never read. Missing files/errors
    do not count; an unsandboxed signed caller also refuses before rendering.
    """
    need(platform.system()=='Darwin','unsupported isolated backend host')
    try:fd=os.open('/private/etc/passwd',os.O_RDONLY)
    except PermissionError:return 'OUTSIDE_READ_DENIED'
    except OSError as e:raise ValueError('cannot establish actual sandbox denial') from e
    else:os.close(fd);raise ValueError('child not in reviewed outside-read-denying sandbox')

def render(packet_path):
    packet=read(packet_path);_,d=validate_packet(packet);probe=sandbox_probe()
    import bpy,numpy as np
    from mathutils import Matrix,Vector
    from bpy_extras.object_utils import world_to_camera_view
    validate_packet(packet,binary=bpy.app.binary_path)
    out=Path(packet['output']);need(out.is_dir() and not out.is_symlink() and not any(out.iterdir()),'private output attempt not empty')
    W,H=d['canvas'];need(W*H<=1920*1080,'bounded readback pixel budget');scope={q['n']:q for q in packet['plan']['alignment_scope']};rows=[]
    for f in d['frames']:
        validate_packet(packet,binary=bpy.app.binary_path)
        bpy.ops.wm.read_factory_settings(use_empty=True)
        sc=bpy.context.scene;sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.;sc.render.resolution_x=W;sc.render.resolution_y=H;sc.render.resolution_percentage=100;sc.render.pixel_aspect_x=sc.render.pixel_aspect_y=1
        sc.render.fps=d['rate'];sc.render.engine='CYCLES';sc.cycles.device='CPU';sc.cycles.samples=8;sc.render.threads_mode='FIXED';sc.render.threads=2;sc.render.film_transparent=False
        sc.view_settings.view_transform='Standard';cam_data=bpy.data.cameras.new('native-camera');cam=bpy.data.objects.new('native-camera',cam_data);sc.collection.objects.link(cam)
        c=f['camera'];cam.matrix_world=Matrix(c['matrix_world']);cam_data.type='PERSP';cam_data.sensor_fit='HORIZONTAL';cam_data.sensor_width=c['sensor_width_mm'];cam_data.lens=c['lens_mm'];cam_data.clip_start=c['clip_start_m'];cam_data.clip_end=c['clip_end_m'];sc.camera=cam
        world=bpy.data.worlds.new('private-preview-world');world.use_nodes=True;world.node_tree.nodes['Background'].inputs['Color'].default_value=(.12,.12,.12,1.);world.node_tree.nodes['Background'].inputs['Strength'].default_value=1.;sc.world=world
        roster={i:j+1 for j,i in enumerate(sorted(p['id'] for p in f['primitives']))};need(len(roster)==len(f['primitives']),'ambiguous actual geometry identity')
        for p in f['primitives']:
            V,F=BP.capsule_mesh(p['a_blender_m'],p['b_blender_m'],p['radius_m']) if p['primitive']=='capsule' else (p['vertices_blender_m'],[p['face']]);mesh=bpy.data.meshes.new(p['id']);mesh.from_pydata(V,[],F);mesh.update();o=bpy.data.objects.new(p['id'],mesh);sc.collection.objects.link(o);o['studio_label']=roster[p['id']]
            mat=bpy.data.materials.new('private-emission-'+str(roster[p['id']]));mat.use_nodes=True;nodes=mat.node_tree.nodes;nodes.clear();em=nodes.new('ShaderNodeEmission');em.inputs['Color'].default_value=p['color_rgba'];em.inputs['Strength'].default_value=1.;target=nodes.new('ShaderNodeOutputMaterial');mat.node_tree.links.new(em.outputs['Emission'],target.inputs['Surface']);mesh.materials.append(mat)
        # Actual evaluated scene geometry readback; independent comparison
        # uses native triangle projection, not these Blender ray results.
        bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();T=cam.matrix_world.copy();eye=T.translation.copy();forward=(T.to_3x3()@Vector((0.,0.,-1.))).normalized();k=cam_data.lens*W/cam_data.sensor_width
        labels=np.zeros((H,W),dtype=np.int32);depth=np.full((H,W),np.inf,dtype=np.float64)
        for y in range(H):
            for x in range(W):
                direction=(T.to_3x3()@Vector(((x+.5-W/2)/k,(H/2-y-.5)/k,-1.))).normalized();cos=direction.dot(forward)
                need(cos>0,'actual camera ray invalid');origin=eye+direction*(cam_data.clip_start/cos);limit=(cam_data.clip_end-cam_data.clip_start)/cos
                hit,loc,normal,index,obj,matrix=sc.ray_cast(deps,origin,direction,distance=limit)
                if hit:
                    lab=obj.get('studio_label');need(type(lab)is int and lab in roster.values(),'actual Blender hit has no exact identity');labels[y,x]=lab;depth[y,x]=(loc-eye).dot(forward)
        J={}
        for name,src in scope[f['n']]['joint_roster'].items():
            point=Vector(BP.zup(src['world_m']));uv=world_to_camera_view(sc,cam,point);z=(point-eye).dot(forward);px=None if z<=cam_data.clip_start else [float(uv.x*W),float((1.-uv.y)*H)]
            state='behind_or_near_clip' if px is None else 'inside' if 0<=px[0]<W and 0<=px[1]<H else 'outside'
            J[name]=dict(world_m=[float(point.x),float(point.z),float(-point.y)],pixel=px,depth_m=float(z),state=state)
        sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGBA';sc.render.filepath=str(out/file_name(f['n'],KINDS[0]));bpy.ops.render.render(write_still=True)
        np.save(out/file_name(f['n'],KINDS[1]),labels,allow_pickle=False);np.save(out/file_name(f['n'],KINDS[2]),depth,allow_pickle=False)
        data=dict(format='native-preview-joint-readback-1',plan=packet['plan_pin'],n=f['n'],i=f['i'],shot=f['shot'],joints=J,depth_convention='camera-forward-metres',roster=roster)
        write_new(out/file_name(f['n'],KINDS[3]),data)
        rows.append(dict(n=f['n'],i=f['i'],shot=f['shot'],files={k:BP.sha(out/file_name(f['n'],k)) for k in KINDS}))
    validate_packet(packet,binary=bpy.app.binary_path)
    write_new(out/'child-receipt.json',dict(format='native-preview-child-receipt-1',plan=packet['plan_pin'],rows=rows,method='ACTUAL_BLENDER_EVALUATED_RAYCAST_AND_CYCLES_RGBA',sandbox_probe=probe,production_release=False))

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    need(len(args)==2 and args[0]=='--studio-isolated-preview-child','no direct unsigned preview command')
    render(args[1])
