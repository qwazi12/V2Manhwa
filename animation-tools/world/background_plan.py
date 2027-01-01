"""E3: world-bound background plate requests, no image generation or approval.

Consumes explicit registered motion-3 RH metre geometry and camera-1 matrices.
Unlike legacy backdrop hit(), never creates an infinite floor; finite surfaces
come from motion-3 only. Uses per-ray polygon intersections and guide
reprojection, akin to backdrop.look(), without importing its legacy basis or
assuming every object is a box. Unknown/unsampled content remains REVIEW.
Registry and signer trust are independently provided by the caller; no enrollment.
"""
import argparse, hashlib, json, math, re, sys
from pathlib import Path
import numpy as np
import cv2
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from grey3d.motion3_clock import MotionClock, export_rate, exact_index, integer, ClockError
sys.path.insert(0,str(ROOT/'character'))
import common as CM
VERSION='e3-background-2'
FORMAT='background-request-set-1'
LAYOUT='background-layout-1'
REGISTRY_FORMAT='background-registry-1'
PLATES='background-plate-catalog-1'
OUT='background-requests-1'
HASH=re.compile(r'[a-f0-9]{64}\Z')
IDENT=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z')
EPS=1e-7   # arithmetic only, metres
MAX_GRID=64 # sampled coverage for planning; never certify pixels not sampled
ROLES={'set-static','set-dynamic','prop'}
class BackgroundError(ValueError):pass
def need(x,why):
    if not x:raise BackgroundError(why)
def canon(x):return (json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(x):return sha(canon(x))
def same(a,b):return canon(a)==canon(b)
def keys(x,required,label,optional=()):
    need(isinstance(x,dict) and set(required)<=set(x)<=set(required)|set(optional),f'{label}: missing/unknown fields')
def ident(x,label):
    need(isinstance(x,str) and IDENT.fullmatch(x) is not None,f'{label}: invalid id');return x
def hx(x):
    need(isinstance(x,str) and HASH.fullmatch(x) is not None,'invalid SHA256');return x
def uint(x,label,minv=0):
    try:return integer(x,label,minv)
    except ClockError as e:raise BackgroundError(str(e)) from e
def array(x,shape,label):
    z=np.asarray(x,dtype=object)
    need(z.shape==shape and all(type(v) in (int,float) and math.isfinite(v) for v in z.flat),f'{label}: invalid numerical field')
    return z.astype(float)
def read(path):
    def unique(rows):
        d={}
        for k,v in rows:
            need(k not in d,'duplicate JSON key');d[k]=v
        return d
    def bad(v):raise BackgroundError('nonfinite JSON')
    return json.loads(Path(path).read_text(),object_pairs_hook=unique,parse_constant=bad)
def safe(root,p):
    need(isinstance(p,str) and p and not Path(p).is_absolute() and '..' not in Path(p).parts and '\\' not in p,'unsafe artifact path')
    q=Path(root)
    for k in Path(p).parts:q=q/k;need(not q.is_symlink(),'symlink artifact path')
    need(q.is_file() and q.resolve().is_relative_to(Path(root).resolve()),'artifact missing/outside root')
    return q
def size(x,label,maxv=8192):
    need(isinstance(x,list) and len(x)==2,f'{label}: invalid dimensions')
    w,h=[uint(v,label,1) for v in x];need(max(w,h)<=maxv,f'{label}: exceeds bound');return w,h
def ref(x,label):
    keys(x,{'id','version','sha256'},label);ident(x['id'],label);uint(x['version'],label,1);hx(x['sha256']);return x
def registered(reg,x,kind,root):
    ref(x,kind);d=reg.get(x['id'])
    need(isinstance(d,dict),f'{kind}: unregistered artifact')
    keys(d,{'kind','version','sha256','path'},kind+' registry')
    need(d['kind']==kind and type(d['version']) is int and d['version']==x['version'] and d['sha256']==x['sha256'],f'{kind}: wrong/stale registered identity/version')
    p=safe(root,d['path']);need(sha(p.read_bytes())==x['sha256'],f'{kind}: actual bytes changed')
    return p
def index(rows,key,label):
    need(isinstance(rows,list),f'{label}: expected rows');out={}
    for r in rows:
        need(isinstance(r,dict),f'{label}: invalid row')
        n=ident(r.get(key),label);need(n not in out,f'{label}: duplicate {n}');out[n]=r
    return out
def rgb(v,label):need(isinstance(v,list) and len(v)==3 and all(type(x) is int and 0<=x<=255 for x in v),f'{label}: invalid material RGB')
def rot(q):
    w,x,y,z=array(q,(4,),'quaternion');need(abs(w*w+x*x+y*y+z*z-1)<1e-6,'nonunit object quaternion')
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def polygon(local,label):
    need(isinstance(local,list) and len(local)>=3 and len(local)<=64,label+': need explicit convex polygon')
    v=array(local,(len(local),3),label);n=np.cross(v[1]-v[0],v[2]-v[1]);l=np.linalg.norm(n)
    need(l>EPS,label+': degenerate polygon');n/=l
    need(np.max(abs((v-v[0])@n))<EPS,label+': nonplanar polygon')
    edges=np.roll(v,-1,axis=0)-v
    turns=np.cross(edges,np.roll(edges,-1,axis=0))@n
    need(np.all(turns>EPS),label+': not strictly convex or unordered')
    return v,n
def inside(poly,n,p):
    edges=np.roll(poly,-1,axis=0)-poly
    return bool(np.all(np.cross(edges,p-poly)@n>=-EPS))
def xform(obj,i):
    t=obj['transforms'][0 if obj['static'] else i]
    return rot(t['q']),array(t['p'],(3,),'object position')
def projection(v,w,h):
    m=array(v,(3,4),'camera projection');a=m[:,:3];d=a[2]
    need(abs(np.linalg.norm(d)-1)<1e-6,'camera depth axis not metric')
    x=a[0]-w/2*d;y=a[1]-h/2*d;k=np.linalg.norm(x)
    need(k>EPS and abs(np.linalg.norm(y)-k)<1e-6*max(1,k) and abs(x@y)<1e-6*k*k and abs(x@d)<1e-6*k and abs(y@d)<1e-6*k and np.linalg.det(a)>0,'camera basis/focal/dimensions invalid')
    need(np.linalg.cond(a)<1e10,'unstable camera projection')
    return m,np.linalg.solve(a,-m[:,3]),np.linalg.inv(a)
def project(cam,p,direction=False):
    m=cam[0];z=m[:,:3]@p if direction else m@np.r_[p,1.]
    return None if z[2]<=EPS else [float(z[0]/z[2]),float(z[1]/z[2]),float(z[2])]
def ray(cam,u,v):return cam[2]@np.array([u,v,1.])
def hits(cam,u,v,surfaces,*,background_only=False):
    e=cam[1];d=ray(cam,u,v);out=[]
    for sid,s in surfaces.items():
        if background_only and s['role']=='prop':continue
        p,n=s['world'],s['normal'];den=n@d
        if abs(den)<=EPS:continue
        t=float(n@(p[0]-e)/den)
        if t>EPS:
            q=e+t*d
            if inside(p,n,q):out.append((t,sid,q))
    return sorted(out,key=lambda r:(r[0],r[1]))
def depth_tie(h):return len(h)>1 and abs(h[0][0]-h[1][0])<=EPS
def ratio(q):return [q.numerator,q.denominator]
def pointlist(p):return [round(float(x),9) for x in p]

def plate_facts(p):
    # Canonical typed owner decision, not arbitrary extra signature keys.
    # Every guide/world/asset/surface/state fact remains in the digest. This
    # is a standalone plate recipe, not a studio project/fingerprint claim.
    return CM.SG.facts(action='approve-background-plate',artifact=p['id'],
                       version=p['version'],sha256=p['asset']['sha256'],
                       shot=p['guide_shot'],gate='background-plate',
                       rule_version=VERSION,entity=p['id'],unit='plate',units=[p['id']],
                       decision='PASS',evidence=digest({k:v for k,v in p.items() if k!='approval'}))

class Layout:
    def __init__(self,m,l,plan,camera,clock,fps,w,h):
        self.clock=clock;self.fps=fps;self.w=w;self.h=h
        need(m.get('format')=='motion-3' and m.get('basis')=='rh-yup-m','unsupported motion geometry/basis')
        keys(l,{'format','scene','parents','locations','objects','surface_materials','anchors','shots'},'layout')
        need(l['format']==LAYOUT,'unsupported background layout')
        self.scene=ident(l['scene'],'scene')
        self.objects=index(m.get('objects'),'id','motion objects')
        self.surfaces=index(m.get('surfaces'),'id','motion surfaces')
        self.roles=index(l['objects'],'id','world object bindings')
        need(set(self.roles)==set(self.objects),'missing or invented world object bindings')
        actors=set(m.get('skeletons',{}))
        for r in m['samples']:
            need(isinstance(r.get('actors'),dict),'missing motion actor ledger')
            actors.update(r['actors'])
        self.locations=index(l['locations'],'id','location')
        for loc,D in self.locations.items():
            keys(D,{'id','palette','sky','states'},'location')
            need(isinstance(D['palette'],dict) and D['palette'],'missing material palette')
            for mat,col in D['palette'].items():ident(mat,'material');rgb(col,mat)
            if D['sky'] is not None:
                keys(D['sky'],{'id','material','source'},'explicit sky')
                ident(D['sky']['id'],'sky id');need(D['sky']['material'] in D['palette'] and isinstance(D['sky']['source'],str) and len(D['sky']['source'].strip())>=8,'unregistered sky material/source')
                need(D['sky']['id'] not in self.surfaces and D['sky']['id'] not in actors,'sky ID collides')
            need(isinstance(D['states'],list) and len(D['states'])==clock.samples_n,'incomplete native environment state track')
            for i,r in enumerate(D['states']):
                keys(r,{'i','id','weather','lighting'},'environment state')
                need(uint(r['i'],'state tick')==i,'environment state missing/duplicate tick')
                ident(r['id'],'state id');ident(r['weather'],'weather state');ident(r['lighting'],'lighting state')
        # State IDs are immutable descriptions within a location, not camera-local.
        for D in self.locations.values():
            st={}
            for r in D['states']:
                payload=(r['weather'],r['lighting'])
                need(r['id'] not in st or st[r['id']]==payload,'environment state reused with changed weather/light');st[r['id']]=payload
        for oid,o in self.objects.items():
            r=self.roles[oid];keys(r,{'id','location','role'},'object role')
            need(r['role'] in ROLES and r['location'] in self.locations and oid not in actors,'invalid object role/location or actor placeholder')
            need(type(o.get('static')) is bool and isinstance(o.get('transforms'),list),'invalid object transform schema')
            need(len(o['transforms'])==(1 if o['static'] else clock.samples_n),'incomplete object transforms; offscreen continuity is not optional')
            need(r['role']!='set-static' or o['static'],'moving object labelled static set')
            for t in o['transforms']:
                keys(t,{'p','q'},'object transform');rot(t['q']);array(t['p'],(3,),'object position')
        mats=l['surface_materials'];need(isinstance(mats,dict) and set(mats)==set(self.surfaces),'missing or invented surface material bindings')
        self.mat=mats;self.polys={}
        for sid,s in self.surfaces.items():
            need(s.get('object') in self.objects,'surface object missing')
            o=self.roles[s['object']];need(mats[sid] in self.locations[o['location']]['palette'],'unknown material in location')
            need(s.get('material')==mats[sid],'material differs from registered world surface')
            self.polys[sid]=polygon(s.get('local'),sid)
        self.anchors=index(l['anchors'],'id','set anchors')
        for n,a in self.anchors.items():
            keys(a,{'id','surface','local'},'anchor')
            need(a['surface'] in self.surfaces,'anchor surface missing')
            p,norm=self.polys[a['surface']];at=array(a['local'],(3,),'anchor point')
            need(abs((at-p[0])@norm)<EPS and inside(p,norm,at),'anchor not on registered surface')
        # Binding of shot ranges and camera sample identity is exact.
        need(plan.get('format')=='picture-plan-2' and plan.get('size')==[w,h] and isinstance(plan.get('fps'),list) and fps in [export_rate(x) for x in plan['fps']],'picture plan dimensions/fps mismatch')
        self.shots=index(plan.get('shots'),'id','plan shots')
        self.shotloc=index(l['shots'],'id','layout shots')
        need(set(self.shots)==set(self.shotloc),'layout missing/extra shot')
        need(camera.get('format')=='camera-1' and isinstance(camera.get('samples'),dict) and set(camera['samples'])==set(self.shots),'camera missing/extra shot')
        next_i=0;step=clock.export_step(fps);self.cams={}
        for sid,r in self.shots.items():
            q=self.shotloc[sid];keys(q,{'id','location'},'shot location')
            need(q['location'] in self.locations,'shot location unknown')
            bounds=r.get('i');need(isinstance(bounds,list) and len(bounds)==2,'invalid shot range');a,b=[uint(n,'shot native boundary') for n in bounds]
            need(a==next_i and a<b<=clock.terminal_i and a%step==b%step==0,'shot range gap/overlap or between export ticks');next_i=b
            rows=camera['samples'][sid];need(isinstance(rows,list),'camera rows missing')
            c={}
            for row in rows:
                need(set(row) in ({'i','matrix'},{'i','matrix','eye_m','target_m','horizontal_fov_deg'}),'camera row has unknown/missing native fields');i=uint(row['i'],'camera sample')
                if 'eye_m' in row:
                    array(row['eye_m'],(3,),'camera eye');array(row['target_m'],(3,),'camera target')
                    fov=row['horizontal_fov_deg'];need(type(fov) in (float,int) and math.isfinite(fov) and 0<fov<180,'invalid native camera field of view')
                need(a<=i<b and i not in c,'wrong/duplicate camera tick')
                c[i]=projection(row['matrix'],w,h)
            need(set(range(a,b,step))<=set(c),'missing requested frame camera sample')
            self.cams[sid]=c
        need(next_i==clock.terminal_i,'shot partition incomplete')
    def state(self,loc,i):return self.locations[loc]['states'][i]
    def geometry(self,loc,i):
        out={}
        for sid,s in self.surfaces.items():
            row=self.roles[s['object']]
            if row['location']!=loc:continue
            R,p=xform(self.objects[s['object']],i);v,n=self.polys[sid]
            out[sid]={'world':v@R.T+p,'normal':R@n,'role':row['role'],'object':s['object'],'R':R,'p':p}
        return out
    def ledger(self,i):
        # All objects retained irrespective of camera, location, visibility.
        return {o:{'location':r['location'],'role':r['role'],
                   'transform':self.objects[o]['transforms'][0 if self.objects[o]['static'] else i],
                   'transform_sha256':digest(self.objects[o]['transforms'][0 if self.objects[o]['static'] else i])} for o,r in self.roles.items()}

def approved_plates(c,parents,L,registry,root,trust,*,verified_native=None):
    keys(c,{'format','plates'},'plate catalog');need(c['format']==PLATES,'unknown plate catalog format')
    plates=index(c['plates'],'id','plates');out={};issues=[]
    for pid,p in plates.items():
        keys(p,{'id','version','asset','parents','scene','location','state','guide_shot','guide_i','size','surfaces','role','actor_placeholders','approval'},'plate')
        uint(p['version'],'plate version',1);need(p['id']==p['asset']['id'] and p['version']==p['asset']['version'],'plate/asset identity/version mismatch')
        asset=registered(registry,p['asset'],'background-plate',root)
        need(same(p['parents'],parents),'plate made for stale world/layout/camera/plan')
        need(p['scene']==L.scene and p['location'] in L.locations,'plate scene/location mismatch')
        need(p['role']=='background-only' and p['actor_placeholders'] is False,'actor/prop placeholder is not background')
        gs=p['guide_shot'];i=uint(p['guide_i'],'guide native tick')
        need(gs in L.shots and i in L.cams[gs] and L.shotloc[gs]['location']==p['location'],'plate guide camera wrong shot/tick/location')
        need(p['state']==L.state(p['location'],i)['id'],'plate environment state mismatch')
        w,h=size(p['size'],'plate dimensions');need([w,h]==[L.w,L.h],'plate guide dimensions mismatch')
        # Validate exact PNG header dimensions without rendering or claiming empty pixels.
        raw=asset.read_bytes()
        need(len(raw)<=64*1024*1024 and raw.startswith(b'\x89PNG\r\n\x1a\n') and len(raw)>=24 and raw[12:16]==b'IHDR' and int.from_bytes(raw[16:20],'big')==w and int.from_bytes(raw[20:24],'big')==h,'plate actual dimensions/header differ')
        decoded=cv2.imdecode(np.frombuffer(raw,np.uint8),cv2.IMREAD_UNCHANGED)
        need(decoded is not None and decoded.dtype==np.uint8 and decoded.ndim==3 and decoded.shape[:2]==(h,w) and decoded.shape[2] in (3,4),'plate cannot decode as actual 8-bit image')
        if decoded.shape[2]==4: need(bool(np.all(decoded[:,:,3]==255)),'plate has nonopaque pixels; no proven full background')
        sky=L.locations[p['location']]['sky'];ids=set(L.geometry(p['location'],i))
        allowed={s for s in ids if L.roles[L.surfaces[s]['object']]['role']!='prop'}|({sky['id']} if sky else set())
        need(isinstance(p['surfaces'],list) and len(set(p['surfaces']))==len(p['surfaces']) and set(p['surfaces'])<=allowed,'plate claims invented surface or separate prop')
        a=p['approval'];facts=plate_facts(p)
        if isinstance(a,dict) and a.get('format') in ('environment-native-owner-plate-1','environment-supplied-owner-plate-1','environment-projected-owner-plate-1'):
            # Standalone planning cannot verify Manifest owner decisions.
            # Only actual current studio catalog adapter supplies exact rows;
            # no caller-supplied approval count or fabricated detached signature.
            if not isinstance(verified_native,dict) or verified_native.get(pid)!=p:
                issues.append({'plate':pid,'reason':'native current Manifest owner approval not independently replayed'});continue
            out[pid]=p;continue
        if (not isinstance(a,dict) or set(a)!=set(CM.SG.FORM)|{'sig'}
            or not all(same(a.get(k),v) for k,v in facts.items()
                       if k not in ('signer','key_id','time','event'))
            or CM.signature_problem(a,'owner',trust)):
            issues.append({'plate':pid,'reason':'missing, stale or untrusted owner plate approval'});continue
        out[pid]=p
    return out,issues

def same_dynamic_set(cur,old):
    """Source art may be reprojected from a different camera, but not
    from a changed set pose. A moving set piece changes receiver exposure,
    including on unchanged surrounding surfaces. No new lighting model or
    texture is inferred here. Independently tracked actor/prop art separate.
    """
    a={k:v for k,v in cur.items() if v['role']=='set-dynamic'}
    b={k:v for k,v in old.items() if v['role']=='set-dynamic'}
    if set(a)!=set(b):return False
    return all(x['object']==b[k]['object'] and all(np.array_equal(x[f],b[k][f]) for f in ('R','p','world','normal')) for k,x in a.items())

def guide_pixel(p,L,sid,q,cur,curdir,cache):
    cam,geo=cache[p['id']]
    if not same_dynamic_set(cur,geo):return None
    return _guide_pixel(L,sid,q,cur,curdir,cam,geo)

def _guide_pixel(L,sid,q,cur,curdir,cam,geo):
    # Caller has already established exact source eligibility for this
    # target set configuration. Keep finite-ray math separate from policy.
    if sid in geo:
        a=cur[sid];b=geo[sid];local=a['R'].T@(q-a['p']);point=b['R']@local+b['p'];proj=project(cam,point)
        # A plane's opposite face is not the same painted surface. No invention
        # of back-side texture merely because the polygon ID still matches.
        current_side=float(a['normal']@curdir);guide_side=float(b['normal']@(point-cam[1]))
        if abs(current_side)<=EPS or abs(guide_side)<=EPS or current_side*guide_side<=0:return None
    else:
        # Only explicit sky id; no fake geometry at infinity.
        point=None;proj=project(cam,curdir,direction=True)
    if proj is None:return None
    u,v,t=proj
    if not (0<=u<L.w and 0<=v<L.h):return None
    h=hits(cam,u,v,geo,background_only=True)
    if point is not None:
        if not h or h[0][1]!=sid or depth_tie(h) or abs(h[0][0]-t)>1e-6:return None
    elif h:return None
    return [round(u,6),round(v,6)]

def run(request,registry,root,trust):
    keys(request,{'format','scene','fps','grid','parents'},'request')
    need(request['format']==FORMAT,'unknown background request format')
    keys(registry,{'format','artifacts'},'registry')
    need(registry['format']==REGISTRY_FORMAT and isinstance(registry['artifacts'],dict),'unsupported independent registry')
    need(trust is not None and Path(trust).is_dir() and not Path(trust).resolve().is_relative_to(Path(root).resolve()),'trusted external signer registry required')
    keys(request['parents'],{'motion','camera','plan','layout','plates'},'parent bindings')
    parent=request['parents'];reg=registry['artifacts']
    kinds={'motion':'motion-3','camera':'camera-1','plan':'picture-plan-2','layout':LAYOUT,'plates':PLATES}
    data={k:read(registered(reg,parent[k],kind,root)) for k,kind in kinds.items()}
    m,c,p,l,pc=(data[k] for k in ('motion','camera','plan','layout','plates'))
    # Layout approval/registration is supplied independently; no self-approved
    # world geometry or invented set assignment. Its parent links must also match.
    need(same(l.get('parents'),{k:parent[k] for k in ('motion','camera','plan')}),'layout binds stale world/camera/plan')
    try:clock=MotionClock.from_motion(m);fps=export_rate(request['fps']);step=clock.export_step(fps)
    except ClockError as e:raise BackgroundError(str(e)) from e
    w,h=size(p.get('size'),'picture plan size');gx,gy=size(request['grid'],'coverage grid',MAX_GRID)
    need(gx<=w and gy<=h,'coverage grid exceeds frame')
    L=Layout(m,l,p,c,clock,fps,w,h);need(request['scene']==L.scene,'wrong registered scene')
    # Exclude catalog itself from signed guide recipe, to avoid circular hash.
    approved,plate_issues=approved_plates(pc,{k:parent[k] for k in ('motion','camera','plan','layout')},L,reg,root,trust)
    cache={pid:(L.cams[q['guide_shot']][q['guide_i']],L.geometry(q['location'],q['guide_i'])) for pid,q in approved.items()}
    frames=[]
    for shot,r in L.shots.items():
        loc=L.shotloc[shot]['location'];sky=L.locations[loc]['sky']
        for i in range(r['i'][0],r['i'][1],step):
            cam=L.cams[shot][i];cur=L.geometry(loc,i);state=L.state(loc,i)
            plates=[p for p in approved.values() if p['location']==loc and p['state']==state['id'] and same_dynamic_set(cur,cache[p['id']][1])]
            rows=[];counts={};missing={};depth_ties=0
            for y in range(gy):
                for x in range(gx):
                    u=(x+.5)*w/gx;v=(y+.5)*h/gy
                    allhits=hits(cam,u,v,cur);bg=[z for z in allhits if cur[z[1]]['role']!='prop']
                    tie=depth_tie(bg) or depth_tie(allhits);depth_ties+=int(tie)
                    hit=bg[0] if bg else None;sid=hit[1] if hit else sky['id'] if sky else None
                    plate=None;source=None
                    if sid is not None and not tie:
                        for a in plates:
                            if sid not in a['surfaces']:continue
                            uv=_guide_pixel(L,sid,hit[2] if hit else None,cur,ray(cam,u,v),*cache[a['id']])
                            if uv is not None:plate=a['id'];source=uv;break
                    name=sid if sid is not None else 'unregistered-space'
                    counts[name]=counts.get(name,0)+1
                    if plate is None:missing[name]=missing.get(name,0)+1
                    rows.append({'grid':[x,y],'surface':sid,'depth':round(hit[0],9) if hit else None,
                                 'front_to_back':[[k,round(t,9),cur[k]['role']] for t,k,_ in allhits],
                                 'depth_ambiguous':bool(tie),'plate':plate,'guide_pixel':source})
            anchors={}
            for aid,a in L.anchors.items():
                if a['surface'] not in cur:continue
                s=cur[a['surface']];pt=s['R']@np.array(a['local'],float)+s['p'];proj=project(cam,pt)
                anchors[aid]={'surface':a['surface'],'world':pointlist(pt),'pixel':pointlist(proj) if proj else None,
                              'in_frame':bool(proj and 0<=proj[0]<w and 0<=proj[1]<h)}
            no_surfaces=[o for o,row in L.roles.items() if row['location']==loc and not any(s['object']==o for s in L.surfaces.values())]
            issues=[]
            if missing:issues.append('sampled background view lacks approved plate coverage')
            if depth_ties:issues.append('coplanar/ambiguous sampled depth ordering')
            if no_surfaces:issues.append('registered object has no explicit surface geometry')
            # Never certify full scene or final pixels, even full target pixel-center sample.
            frames.append({'shot':shot,'frame':i//step,'i':i,'scheduled_pts':ratio(clock.time(i)),
                           'location':loc,'state':state,'size':[w,h],'camera_matrix':cam[0].tolist(),
                           'surface_materials':{s:L.mat[s] for s in cur},'palette':L.locations[loc]['palette'],
                           'anchors':anchors,'surface_geometry':{k:{'object':v['object'],'role':v['role'],'world_vertices':[pointlist(p) for p in v['world']],'world_normal':pointlist(v['normal'])} for k,v in cur.items()},'object_ledger':L.ledger(i),'no_surface_objects':no_surfaces,
                           'required_background_surfaces':sorted(k for k in counts if k!='unregistered-space'),
                           'plate_candidates':[z['id'] for z in plates],
                           'coverage':{'grid':[gx,gy],'sampled_rays':gx*gy,'required_counts':counts,'missing_counts':missing,'covered':gx*gy-sum(missing.values()),'full_target_pixel_grid':gx==w and gy==h,'depth_ties':depth_ties},
                           'ray_requests':rows,'status':'NEEDS REVIEW','issues':issues})
    return {'format':OUT,'version':VERSION,'scene':L.scene,'parents':parent,'registry_sha256':digest(registry),'request_sha256':digest(request),
            'fps':ratio(fps),'clock':{'hz':ratio(clock.hz),'samples_n':clock.samples_n},
            'approved_plate_sources':{k:{'asset':v['asset'],'guide_shot':v['guide_shot'],'guide_i':v['guide_i'],'location':v['location'],'state':v['state']} for k,v in approved.items()},
            'plate_approval_issues':plate_issues,'frames':frames,'status':'NEEDS REVIEW','production_eligible':False,
            'limitations':'sampled geometric coverage only; not source/world completeness, final pixels, actor-free image proof, artistic or current studio manifest approval; no renderer or production enrollment'}

def verify(output,request,registry,root,trust):
    expected=run(request,registry,root,trust)
    need(same(output,expected),'background request output differs from exact re-derivation')
    return expected

def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('request');ap.add_argument('registry');ap.add_argument('root');ap.add_argument('trust');ap.add_argument('--verify')
    a=ap.parse_args(argv)
    try:
        q=read(a.request);r=read(a.registry)
        result=verify(read(a.verify),q,r,a.root,a.trust) if a.verify else run(q,r,a.root,a.trust)
        print(canon(result).decode(),end='');return 0
    except Exception as e:
        print('E3 BLOCKED: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
