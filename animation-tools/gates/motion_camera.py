"""Independent RH camera-1 gate for registered plan-2, stage-1, motion-3.

No solver imports, no use of camera's self-reported framing/distance/quality.
Actual matrices are decomposed and projected against actual native joints,
registered capsule geometry and finite object surfaces. Native ticks are
verified before any measurement. Limits are engineering camera/shot policy,
not physical absolutes or artistic approval. Unobservable/unsupported
composition, occlusion and visual quality remain NEEDS REVIEW.
"""
import hashlib,json,math,sys
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT/'gates',ROOT):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from grey3d.motion3_clock import MotionClock, ClockError, integer, rational, exact_index
import rendered as R

RULES=VERSION='mcam-6'
CHECKER=('gates/motion_camera.py',RULES)
RATES=(24,48,60)
NEAR=.05                     # m engineering clipping policy, independent of solver
PTOL=1e-6                    # metric projection / axes tolerances
EYE_TOL=1e-5                 # m
DEG_TOL=.02                  # degrees, matrix/declared view agreement
FOV_TOL=1e-5                 # degrees, matrix/declared FOV
STATIC_M=1e-5;STATIC_DEG=.02  # declared static movement tolerance
MIN_MOVE_M=.001;MIN_MOVE_DEG=.1
# Engineering composition envelope for projected required joints. Full artwork
# visibility, crossed gaze and cinematic framing cannot be certified here.
SIZE={'extreme close-up':(.35,.98),'close-up':(.30,.98),'medium':(.30,.98),
      'over-shoulder':(.30,.98),'full':(.40,.98),'wide':(.15,.80),'extreme wide':(.03,.65),'insert':(.15,.98)}
ROI={'extreme close-up':('head','head_top'),'close-up':('neck','head','head_top','Lshoulder','Rshoulder'),
     'medium':('pelvis','spine1','spine2','chest','neck','head','head_top','Lshoulder','Rshoulder','Lelbow','Relbow','Lwrist','Rwrist'),
     'over-shoulder':('pelvis','chest','neck','head','head_top','Lshoulder','Rshoulder')}
PARTS={'extreme close-up':{'head'},'close-up':{'head','neck'},'medium':{'head','neck','torso','pelvis','Lupperarm','Rupperarm','Lforearm','Rforearm'},
       'over-shoulder':{'head','neck','torso','pelvis'}}
ANGLE={'eye':(-12.,12.),'high':(8.,85.),'low':(-85.,-6.)}
MOVES={'static','dolly in','dolly out','boom','truck','pan','tilt','zoom','tracking'}
DEFAULT_SIZE=(1280,720);DEFAULT_SENSOR=36.
# Loose engineering hard limits catch gross snaps. Review bands flag possible
# artistic/physical problems without claiming universal real-camera limits.
SPEED=(100.,20.);ACCEL=(1000.,80.);TURN=(1800.,360.);TURN_ACCEL=(100000.,10000.)
JITTER_M=.001;JITTER_DEG=.3
UP=np.array([0.,1.,0.])
HEX=set('0123456789abcdef')
# Canonical human-1 vocabulary, no arbitrary extra/missing capsule treated as
# a complete silhouette. New topology needs an explicit adapter review.
HUMAN_PARENT={'pelvis':None,'spine1':'pelvis','spine2':'spine1','chest':'spine2','neck':'chest','head':'neck','head_top':'head'}
HUMAN_PARTS={'head','neck','torso','pelvis'}
for _s in 'LR':
    HUMAN_PARENT.update({_s+'clavicle':'chest',_s+'hip':'pelvis'})
    HUMAN_PARENT.update({_s+a:_s+b for a,b in (('shoulder','clavicle'),('elbow','shoulder'),('wrist','elbow'),('hand','wrist'),('knee','hip'),('ankle','knee'),('heel','ankle'),('ball','ankle'),('toe','ball'))})
    HUMAN_PARTS.update(_s+k for k in ('upperarm','forearm','hand','thigh','shin','foot','toes'))
    for _f in ('thumb','index','middle','ring','little'):
        HUMAN_PARENT.update({f'{_s}{_f}{n}':f'{_s}{_f}{n-1}' if n>1 else _s+'wrist' for n in (1,2,3,4)})
        HUMAN_PARTS.update(f'{_s}{_f}{n}' for n in (1,2,3))


class Bad(ValueError):pass
def need(ok,msg):
    if not ok:raise Bad(msg)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(o,ascii_=True):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=ascii_,allow_nan=False).encode()
def digest(o,ascii_=True):return sha(canon(o,ascii_))
def parse(raw):
    def pairs(items):
        d={}
        for k,v in items:
            need(k not in d,'duplicate JSON key '+k);d[k]=v
        return d
    def invalid(v):raise Bad('nonfinite JSON number '+v)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=invalid)
def load(obj):
    if isinstance(obj,dict):return obj,sha(canon(obj)),None
    p=Path(obj);raw=R.steady(p);d=parse(raw);need(isinstance(d,dict),'expected JSON object');return d,sha(raw),p
def exactsha(x):return isinstance(x,str) and len(x)==64 and all(c in HEX for c in x)
def num(x):return type(x) in (int,float) and math.isfinite(x)
def arr(x,shape,label):
    a=np.asarray(x,dtype=object);need(a.shape==shape and all(num(v) for v in a.flat),label+' nonfinite, wrong shape or type');return a.astype(float)
def unit(x):
    n=float(np.linalg.norm(x));need(math.isfinite(n) and n>1e-9,'degenerate camera or geometry direction');return x/n
def angle(a,b):return float(np.degrees(np.arctan2(np.linalg.norm(np.cross(a,b)),np.dot(a,b))))
def rot(q):
    w,x,y,z=arr(q,(4,),'rotation');need(abs(w*w+x*x+y*y+z*z-1)<=1e-6,'nonunit quaternion')
    return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def index(rows,what):
    need(isinstance(rows,list),what+' must be a list');out={}
    for r in rows:
        k=r.get('id') if isinstance(r,dict) else None
        need(isinstance(k,str) and bool(k) and k not in out,what+' has missing or duplicate id');out[k]=r
    return out
def ticks(rows,a,b):
    need(isinstance(rows,list),'camera shot rows missing')
    need(len(rows)==b-a,'camera shot has wrong sample count')
    for n,row in enumerate(rows,a):
        need(isinstance(row,dict) and integer(row.get('i'),'camera i')==n,f'extra/missing/duplicate camera tick at {n}')
    return rows

def read_projection(row,w,h):
    """Measured metric pinhole matrix -> eye, axes, focal, angle. Cross-check
    redundant camera metadata; its reported eye/target/FOV are not authority."""
    m=arr(row.get('matrix'),(3,4),'projection matrix')
    A=m[:,:3];d=A[2];need(abs(np.linalg.norm(d)-1)<PTOL,'depth axis is not metric/unit')
    rr=A[0]-w/2*d;dd=A[1]-h/2*d;k=float(np.linalg.norm(rr));need(k>1e-8,'nonpositive focal')
    r=rr/k;down=dd/k
    basis=np.stack([r,down,d]);need(np.max(np.abs(basis@basis.T-np.eye(3)))<PTOL and abs(np.linalg.det(basis)-1)<PTOL,'invalid RH orthogonal camera matrix/sensor dimensions')
    need(np.linalg.cond(A)<1e10,'unstable pinhole projection')
    eye=np.linalg.solve(A,-m[:,3]);decl_eye=arr(row.get('eye_m'),(3,),'camera eye')
    need(np.linalg.norm(eye-decl_eye)<EYE_TOL,'matrix eye disagrees with eye_m')
    target=arr(row.get('target_m'),(3,),'camera target');need(angle(d,unit(target-eye))<=DEG_TOL,'matrix optical axis looks away from target_m')
    fov=2*math.degrees(math.atan(w/(2*k)))
    need(num(row.get('horizontal_fov_deg')) and 0<row['horizontal_fov_deg']<179 and abs(row['horizontal_fov_deg']-fov)<FOV_TOL,'matrix focal/FOV differs from declared lens geometry')
    right=unit(np.cross(d,UP));roll=angle(right,r)
    need(roll<=DEG_TOL,'unrequested camera roll or inverted camera')
    return dict(M=m,eye=eye,d=d,r=r,down=down,k=k,fov=fov,elevation=math.degrees(math.asin(np.clip(-d[1],-1,1))))

FIXED_AXIS_RULE='the camera stays on one side of the line from left to right'
AXIS_SIDE_TOL=1e-6 # metric numerical degeneracy, not a cinematic margin

def physical_axis_side(eye,left,right):
    # Actual horizontal world line through persistent actor root anchors.
    # Using projected ROI centres would allow height/perspective to hide
    # a physical line crossing, and changing shot size would move the line.
    flat=(right-left)*[1,0,1]
    need(np.linalg.norm(flat)>AXIS_SIDE_TOL,'physical actor roots have no horizontal line')
    n=unit(np.cross(flat,UP))
    return float((eye-left)@n)

def projected(cam,points):
    q=np.column_stack([points,np.ones(len(points))])@cam['M'].T
    return q[:,:2]/np.maximum(q[:,2,None],1e-12),q[:,2]

def capsule_clearance(cam,points,radii,w,h):
    """Conservative capsule endpoint sphere clearance against all frustum planes.
    Capsule (swept sphere along a line) lies in convex frustum iff both endpoint
    spheres do. No claim about final alpha silhouette or occlusion."""
    M=cam['M'];P=np.column_stack([points,np.ones(len(points))])
    normals=np.stack([M[0],w*M[2]-M[0],M[1],h*M[2]-M[1]])
    clear=P@normals.T/np.linalg.norm(normals[:,:3],axis=1)-radii[:,None]
    z=P@M[2]-radii-NEAR
    return min(float(clear.min()),float(z.min()))

class Geometry:
    def __init__(self,m,base,rig_bytes=None):
        self.m=m;self.base=Path(base).resolve() if base else None;self.rig_bytes=rig_bytes;self.cache={};self.skeletons={};self.reviews={}
        self.obj=index(m.get('objects',[]),'world objects');self.surfaces=index(m.get('surfaces',[]),'world surfaces')
        for sid,s in self.surfaces.items():need(s.get('object') in self.obj,'surface references unknown object')
    def sk(self,w):
        if w in self.skeletons:return self.skeletons[w]
        ref=(self.m.get('skeletons') or {}).get(w);s=None
        raw=None
        if self.rig_bytes is not None:
            raw=self.rig_bytes.get(w)
            if raw is None:self.reviews[w]='no exact selected registered skeleton for actual camera actor'
        elif self.base is not None and isinstance(ref,dict) and isinstance(ref.get('path'),str) and exactsha(ref.get('sha256')):
            rel=Path(ref['path']);need(not rel.is_absolute() and '..' not in rel.parts,'unsafe skeleton source path')
            p=self.base
            for n in rel.parts:p=p/n;need(not p.is_symlink(),'symlink skeleton source path')
            try:raw=R.steady(p)
            except (OSError,R.Bad):self.reviews[w]='actual skeleton file missing';raw=None
        if raw is not None:
            need(isinstance(ref,dict) and exactsha(ref.get('sha256')) and sha(raw)==ref['sha256'],'actual skeleton source hash changed')
            s=parse(raw)
            need(isinstance(s,dict) and s.get('format')=='skeleton-1' and s.get('basis')=='rh-yup-m' and s.get('quaternion')=='wxyz' and s.get('species')=='human','unsupported skeleton geometry')
            if s.get('fixture') is not True:need(s.get('character')==ref.get('character',w),'real skeleton belongs to wrong actor')
            joints=index([dict(j,id=j['name']) for j in s['joints']],'skeleton joints')
            need({n:j.get('parent') for n,j in joints.items()}==HUMAN_PARENT and s.get('topology')=='human-1','wrong/incomplete canonical skeleton topology')
        if s is None:self.reviews.setdefault(w,'no actual hash-bound skeleton file to measure silhouette clearance')
        self.skeletons[w]=s;return s
    def get(self,w,i,size_name,insert=None):
        key=(w,i,size_name,tuple(insert.get('sides',[])) if insert else ())
        if key in self.cache:return self.cache[key]
        actor=self.m['samples'][i]['actors'].get(w)
        if actor is None:
            o=self.obj.get(w);need(o is not None,f'planned subject {w} absent at sample {i}')
            need(type(o.get('static')) is bool and len(o.get('transforms',[]))==(1 if o['static'] else len(self.m['samples'])),'object transform track incomplete')
            pose=o['transforms'][0 if o['static'] else i];P=arr(pose.get('p'),(3,),'object position');Q=rot(pose.get('q'))
            allp=[]
            for s in self.surfaces.values():
                if s['object']==w:
                    v=s.get('local');need(isinstance(v,list) and len(v)>=3,'object surface lacks finite vertices')
                    allp.extend(arr(v,(len(v),3),'object vertices')@Q.T+P)
            need(bool(allp),'planned object subject has no registered geometry')
            pts=np.array(allp);out=(pts,pts,np.zeros(len(pts)),True)
        else:
            need(isinstance(actor.get('joints'),dict) and actor['joints'],'subject joint observations missing')
            J=actor['joints'];sk=self.sk(w)
            names=ROI.get(size_name,tuple(j['name'] for j in sk['joints']) if sk else tuple(J))
            hand_parts=None
            if size_name=='insert':
                need(isinstance(insert,dict) and insert.get('format')=='hand-insert-1' and insert.get('actor')==w and insert.get('sides') and set(insert['sides'])<={'L','R'},'actor insert exact part roster missing')
                names=tuple(x for side in insert['sides'] for x in (side+'wrist',side+'hand',*(side+f+str(n) for f in ('thumb','index','middle','ring','little') for n in (1,2,3,4))))
                hand_parts={x for side in insert['sides'] for x in (side+'hand',*(side+f+str(n) for f in ('thumb','index','middle','ring','little') for n in (1,2,3)))}
            need(bool(names),'empty required subject joints')
            pts=np.array([arr(J.get(j),(3,),f'{w} {j}') for j in names])
            p=list(pts);r=[0.]*len(pts);known=sk is not None
            if known:
                W={'pelvis':rot(actor.get('root',{}).get('q'))}
                for j in sk['joints'][1:]:
                    name,parent=j['name'],j['parent'];need(parent in W,'skeleton topology not in parent order')
                    # Terminal joints do not require orientation to prove their
                    # position; require local q only where a capsule/child uses it.
                    q=(actor.get('local') or {}).get(name)
                    if q is not None:W[name]=W[parent]@rot(q)
                    else:W[name]=W[parent] if not any(x['parent']==name for x in sk['joints']) else None
                    if W[name] is None:known=False;break
                parts=sk.get('parts') or {};allowed=hand_parts if hand_parts is not None else PARTS.get(size_name,HUMAN_PARTS)
                if not allowed or not allowed<=set(parts):known=False
                if known:
                    for part in sorted(allowed):
                        s=parts[part];f=s.get('frame');rr=s.get('radius')
                        need(f in W and f in J and num(rr) and rr>0,'invalid registered capsule body part')
                        for z in ('a','b'):p.append(arr(J[f],(3,),f)+W[f]@arr(s.get(z),(3,),part));r.append(rr)
                if not known:self.reviews[w]='required capsule geometry/rotations not fully measured'
            out=(pts,np.array(p),np.array(r),known)
        self.cache[key]=out;return out

def initial_parents(camera,stage,motion,plan):
    need(camera.get('format')=='camera-1' and camera.get('basis')=='rh-yup-m','not RH camera-1')
    need(motion.get('basis')=='rh-yup-m' and stage.get('format')=='stage-1','not canonical RH motion/stage')
    clock=MotionClock.from_motion(motion);need(clock==MotionClock(stage.get('hz'),stage.get('samples_n'))==MotionClock(camera.get('hz'),camera.get('samples_n')),'native clock mismatch')
    need(motion.get('parents',{}).get('stage')==digest(stage),'motion does not bind exact stage')
    need(camera.get('parents')==dict(stage_sha256=digest(stage),motion_sha256=digest(motion)),'camera does not bind exact stage/motion')
    need(isinstance(plan,dict) and plan.get('format')=='plan-2','canonical plan-2 parent missing')
    plan_hash=digest({k:v for k,v in plan.items() if k!='plan_sha256'},False)
    need(plan.get('plan_sha256')==plan_hash and stage.get('source',{}).get('format')=='plan-2' and stage.get('source',{}).get('plan_sha256')==plan_hash,'plan seal or stage parent does not bind exact current plan')
    timing=plan.get('timing') or {};phz=rational(timing.get('hz'),'plan hz',positive=True)
    per=exact_index(clock.hz/phz,'native samples per plan frame')
    need(integer(timing.get('frames'),'plan total frames')*per==clock.terminal_i,'plan duration differs from canonical native clock')
    shots=index(stage.get('shots'),'stage shots');p=index(plan.get('shots'),'plan shots')
    need(list(shots)==list(p) and bool(shots),'stage and plan shot identity/order mismatch')
    next_=0
    for sid,s in shots.items():
        q=p[sid];f=q.get('f');need(isinstance(f,list) and len(f)==2,'plan frame range invalid')
        want=[integer(x,'plan frame')*per for x in f]
        need(s.get('i')==want and want[0]==next_ and want[0]<want[1]<=clock.terminal_i,'shot partition/plan differs')
        next_=want[1]
        for fps in RATES:
            step=clock.export_step(fps);need(not want[0]%step and not want[1]%step,f'shot {sid} not aligned to export {fps}')
        subjects=[q.get('focus')]+[x for x in q.get('extra',[]) if x!=q.get('focus')]
        need(s.get('subject')==subjects and all(isinstance(x,str) and x for x in subjects) and len(set(subjects))==len(subjects),'stage shot subjects differ from plan')
        need(all(s.get(k)==q.get(k) for k in ('size','angle','move','lens')),'camera stage request differs from plan')
        ax=q.get('axis');expected={'left':ax.get('left'),'right':ax.get('right')} if isinstance(ax,dict) and ax.get('left') and ax.get('left')!=ax.get('right') else None
        need(s.get('axis')==expected,'stage axis differs from plan')
        from motion import stage as ST
        expected_insert=ST.hand_insert_contract(plan,q) if s.get('size')=='insert' and q.get('focus') in motion.get('skeletons',{}) else None
        need(s.get('insert')==expected_insert,'stage hand insert part differs from source plan')
        need(s.get('size') in SIZE and s.get('angle') in ANGLE and s.get('move') in MOVES and num(s.get('lens')) and 1<=s['lens']<=300,'unsupported camera composition request')
    need(next_==clock.terminal_i,'shot partition does not cover whole native clock')
    w=integer(camera.get('width'),'width',1);h=integer(camera.get('height'),'height',1)
    need(max(w,h)<=8192 and num(camera.get('sensor_width_mm')) and camera['sensor_width_mm']>0,'invalid camera projection settings')
    return clock,shots,p,w,h

def motion_semantics(move,C,centres):
    eye=np.array([x['eye'] for x in C]);direc=np.array([x['d'] for x in C]);focal=np.array([x['k'] for x in C])
    de=eye[-1]-eye[0];travel=float(np.linalg.norm(de));max_pos=float(np.linalg.norm(eye-eye[0],axis=1).max());dev=max(angle(direc[0],v) for v in direc);df=float(np.max(np.abs(focal-focal[0]))/focal[0])
    optical=direc[0];offset=eye-eye[0];projection=offset@optical;along=float(projection[-1])
    side=float(np.linalg.norm(offset-projection[:,None]*optical,axis=1).max())
    horizontal=float(np.linalg.norm(offset[:,[0,2]],axis=1).max())
    vertical=float(np.max(np.abs(offset[:,1])))
    axial=float(np.max(np.abs(projection)))
    fail=[];review=[]
    def no_move():
        if max_pos>STATIC_M:fail.append('eye translates')
    def no_turn():
        if dev>STATIC_DEG:fail.append('optical axis turns')
    def no_zoom():
        if df>PTOL:fail.append('focal length changes')
    if move=='static':no_move();no_turn();no_zoom()
    elif move in ('dolly in','dolly out'):
        # Direction-defined modes constrain the whole path, not only its
        # endpoint. A returning lateral/vertical arc is a mixed move.
        # Tracking remains separately defined and may deliberately curve.
        no_turn();no_zoom();sign=1 if move=='dolly in' else -1
        if sign*along<MIN_MOVE_M or side>max(.01,abs(along)*.05):fail.append(f'translation not in requested optical direction (max cross-axis excursion {side:.4f} m)')
        progression=projection*sign
        if (np.diff(progression)<-STATIC_M).any():fail.append('dolly reverses direction')
    elif move in ('boom','truck'):
        no_turn();no_zoom()
        if travel<MIN_MOVE_M:fail.append('no camera translation')
        elif move=='boom' and horizontal>max(.01,abs(de[1])*.05):fail.append(f'boom not vertical (max horizontal excursion {horizontal:.4f} m)')
        elif move=='truck' and (vertical>max(.01,travel*.05) or axial>max(.01,travel*.05)):fail.append(f'truck not horizontal/perpendicular to lens (max vertical/axial excursions {vertical:.4f}/{axial:.4f} m)')
    elif move in ('pan','tilt'):
        no_move();no_zoom()
        if dev<MIN_MOVE_DEG:fail.append('no optical-axis rotation')
        elif move=='pan' and np.ptp([c['elevation'] for c in C])>max(.5,dev*.2):fail.append('pan changes pitch instead of yaw')
        elif move=='tilt':
            front=np.array([d*[1,0,1] for d in direc]);a=[angle(unit(front[0]),unit(v)) for v in front]
            if max(a)>max(.5,dev*.2):fail.append('tilt changes yaw instead of pitch')
    elif move=='zoom':
        no_move();no_turn()
        if df<.001:fail.append('zoom did not change focal length')
        elif not (np.all(np.diff(focal)>=-PTOL) or np.all(np.diff(focal)<=PTOL)):fail.append('zoom reverses focal direction')
    elif move=='tracking':
        no_zoom()
        subject=np.asarray(centres);subject_travel=float(np.linalg.norm(subject[-1]-subject[0]))
        if subject_travel<MIN_MOVE_M:review.append('tracking intent not measurable on stationary/returning subject')
        elif travel<MIN_MOVE_M:fail.append('moving subject requested tracking but eye never follows')
        elif angle(de,subject[-1]-subject[0])>80:review.append('eye motion not clearly following subject displacement')
    text=f'eye max {max_pos:.4f} m, optical turn {dev:.3f}°, focal change {df:.3%}'
    return ('FAIL' if fail else 'NEEDS REVIEW' if review else 'PASS'),'; '.join(fail+review+[text])

def smooth(C,hz,a):
    if len(C)<3:return 'NEEDS REVIEW','shot too short to measure acceleration',[],[]
    E=np.array([x['eye'] for x in C]);D=np.array([x['d'] for x in C]);v=np.diff(E,axis=0)*hz
    # Angular increments as 3D axis-angle vectors rather than wrapped Euler
    # angles; 180-degree turns retain magnitude. Acceleration uses vector change.
    W=[]
    for u,w in zip(D[:-1],D[1:]):
        cross=np.cross(u,w);s=np.linalg.norm(cross);c=float(np.dot(u,w));theta=math.degrees(math.atan2(s,c))
        W.append(cross/s*theta*hz if s>1e-10 else np.array([0.,theta*hz,0.]))
    W=np.array(W)
    metrics=[('speed m/s',np.linalg.norm(v,axis=1),SPEED,1),('accel m/s²',np.linalg.norm(np.diff(v,axis=0)*hz,axis=1),ACCEL,1),
             ('optical deg/s',np.linalg.norm(W,axis=1),TURN,1),('optical accel deg/s²',np.linalg.norm(np.diff(W,axis=0)*hz,axis=1),TURN_ACCEL,1)]
    hard=[];doubt=[];summary=[]
    for label,x,(hi,lo),offset in metrics:
        peak=float(np.max(x,initial=0));summary.append(f'{label} {peak:.2g}')
        hard += [int(k)+a+offset for k in np.flatnonzero(x>hi)]
        doubt += [int(k)+a+offset for k in np.flatnonzero(x>lo)]
    for V,threshold,label in ((v/hz,JITTER_M,'eye'),(W/hz,JITTER_DEG,'optical')):
        q=np.linalg.norm(V,axis=1);opp=np.sum(V[:-1]*V[1:],axis=1)<-.5*q[:-1]*q[1:]
        hits=np.flatnonzero(opp & (q[:-1]>threshold) & (q[1:]>threshold))
        if hits.size:hard.extend(int(k)+a+1 for k in hits);summary.append(label+' native reversal')
    return ('FAIL' if hard else 'NEEDS REVIEW' if doubt else 'PASS'),'; '.join(summary),sorted(set(hard)),sorted(set(doubt))

RULES_INFO={
 'MCAM-01':'canonical parents, actual registration and exact shot plan',
 'MCAM-02':'all native camera samples and 24/48/60 export ticks',
 'MCAM-03':'finite RH metric projection agrees with eye, look, FOV and roll',
 'MCAM-04':'required subject geometry inside frame and metric near plane',
 'MCAM-05':'measured shot size, lens and angle match declared policy',
 'MCAM-06':'actual camera movement type matches requested mode',
 'MCAM-07':'within-shot optical and positional smoothness and acceleration',
 'MCAM-08':'declared cuts and measured screen-axis continuity',
 'MCAM-09':'unobservable artistic composition, occlusion and final picture quality'}
def result(rule,verdict,text,artifact,*,shot='all',entity='camera',units=(),required=None,frames=None,clock=None,at='',kind='measured',**more):
    return R.finding(rule,verdict,text,RULES_INFO[rule],entity=entity,units=units,required=required,unit='sample' if frames is not None else 'item',kind=kind,
        source='actual native camera matrix and registered plan/stage/motion geometry; not solver report',artifact=artifact,checker=CHECKER,
        shot=shot,frames=frames,at=at or shot,frame_base='native samples',native_hz=[clock.hz.numerator,clock.hz.denominator] if clock else None,export_fps=list(RATES),**more)

def blocked(text,artifact,rule='MCAM-01'):
    return R.stamp_all([result(k,'FAIL' if k==rule else 'NEEDS REVIEW',text if k==rule else 'not judged: '+text,artifact) for k in RULES_INFO],artifact)

def check(camera,stage,motion,plan=None,*,base=None,artifact=None,registered=None,rig_bytes=None):
    """Files or in-memory synthetic fixtures. Real runner supplies exact registered
    camera and direct plan/stage/motion artifact tuples. No raw standalone check
    grants production lineage; MCAM-09 always REVIEW."""
    me=artifact or ('camera','','','')
    try:
        C,ch,cp=load(camera);S,sh,sp=load(stage);M,mh,mp=load(motion);P,ph,pp=load(plan)
        me=artifact or ('camera',ch,C.get('version',''),digest([sh,mh,ph]))
        clock,shots,p,w,h=initial_parents(C,S,M,P)
        direct={'camera':(ch,cp),'stage':(sh,sp),'motion':(mh,mp),'plan':(ph,pp)}
        trusted=registered is not None
        if registered is not None:
            need(set(registered)==set(direct),'registered direct parent bindings incomplete')
            for k,(got,path) in direct.items():
                ref=registered[k];need(isinstance(ref,(tuple,list)) and len(ref)==4 and path is not None and exactsha(ref[1]) and ref[1]==got and type(ref[2]) is int and ref[2]>=1 and exactsha(ref[3]),f'{k} actual file differs from registered id/version/fingerprint/hash')
            need(tuple(registered['camera'])==tuple(me),'camera evidence tuple differs from registered camera')
        G=Geometry(M,base or (mp.parent if mp else None),rig_bytes if registered is None or rig_bytes is not None else {})
    except Exception as ex:return blocked(str(ex),me)
    F=[result('MCAM-01','PASS' if trusted else 'NEEDS REVIEW','canonical plan seal, native stage/motion parents and shot identity verified'+(' against registered direct file bytes' if trusted else '; independent manifest registration not supplied'),me,
              units=['lineage'] if trusted else [],required=['lineage'],kind='measured' if trusted else 'declared')]
    try:
        need(isinstance(C.get('samples'),dict) and set(C['samples'])==set(shots),'camera has extra/missing shot')
        for sid,s in shots.items():ticks(C['samples'][sid],*s['i'])
    except Exception as ex:return R.stamp_all(F+[result(k,'FAIL' if k=='MCAM-02' else 'NEEDS REVIEW',str(ex) if k=='MCAM-02' else 'not judged: native grid unusable',me) for k in list(RULES_INFO)[1:]],me)
    axis_history={};axis_side_history={}
    for sid,s in shots.items():
        a,b=s['i'];need_ids=list(range(a,b));span=[a,b-1];rows=C['samples'][sid];q=p[sid]
        def emit(rule,v,text,done=need_ids,**more):F.append(result(rule,v,text,me,shot=sid,entity='camera|'+sid,units=done,required=need_ids,frames=span,clock=clock,**more))
        emit('MCAM-02','PASS',f'{len(rows)} exact native rows, all 24/48/60 export grids present; terminal excluded')
        cams=[];bad_m=[]
        for row in rows:
            try:cams.append(read_projection(row,w,h))
            except Exception as ex:bad_m.append((row['i'],str(ex)));cams.append(None)
        if bad_m:
            emit('MCAM-03','FAIL',f'{len(bad_m)} bad matrices; first sample {bad_m[0][0]}: {bad_m[0][1]}',[i for i,v in zip(need_ids,cams) if v is not None])
            for k in list(RULES_INFO)[3:]:emit(k,'NEEDS REVIEW','not judged: invalid projection rows',[])
            continue
        emit('MCAM-03','PASS','every matrix independently decomposes to metric RH camera and agrees with reported eye/optical axis/FOV')
        actor_insert=s['size']=='insert' and any(sub in (M.get('skeletons') or {}) for sub in s['subject'])
        if actor_insert and not s.get('insert'):
            emit('MCAM-04','NEEDS REVIEW','actor insert lacks explicit approved part-framing contract',[])
            emit('MCAM-05','NEEDS REVIEW','actor insert lens/size composition unsupported',[])
            emit('MCAM-06','NEEDS REVIEW','actor insert subject tracking geometry unsupported',[])
            v,why,hard,doubt=smooth(cams,float(clock.hz),a)
            emit('MCAM-07',v,why,need_ids if len(cams)>=3 else [],fault_samples=hard if hard else doubt)
            emit('MCAM-08','NEEDS REVIEW','actor insert axis/cut interpretation unsupported',[])
            emit('MCAM-09','NEEDS REVIEW','camera-stage composition unsupported; no proxy review on missing geometry',[],kind='declared')
            continue
        clipped=[];size_bad=[];angle_bad=[];axis_bad=[];unknown=[];measure=[];axis_done=[];centres=[];geom_ok=True
        fixed_side=bool(s['axis'] and (q.get('axis') or {}).get('rule')==FIXED_AXIS_RULE)
        side_samples={};side_uncertain=[]
        low,high=SIZE[s['size']];lens_bad=[]
        sensor=float(C['sensor_width_mm']);settings_known=(w,h)==DEFAULT_SIZE and abs(sensor-DEFAULT_SENSOR)<1e-6
        expected_k=w*float(s['lens'])/sensor
        for i,cam in zip(need_ids,cams):
            try:
                points=[];bounds=[];radii=[];known=True;subject_centres={}
                for sub in s['subject']:
                    pts,pfull,rs,k=G.get(sub,i,s['size'],s.get('insert'));points.append(pts);bounds.append(pfull);radii.append(rs);known &= k
                    subject_centres[sub]=pts.mean(axis=0)
                P=np.concatenate(points);Q=np.concatenate(bounds);rad=np.concatenate(radii)
                centres.append((P.min(0)+P.max(0))/2)
                px,z=projected(cam,P);minimum=capsule_clearance(cam,Q,rad,w,h)
                if z.min()<=NEAR or minimum < -1e-6 or (px<0).any() or (px>np.array([w,h])).any():clipped.append(i)
                if not known:unknown.append(i)
                f=float(np.ptp(px[:,1])/h);measure.append(f)
                if not low<=f<=high:size_bad.append(i)
                if not ANGLE[s['angle']][0]<=cam['elevation']<=ANGLE[s['angle']][1]:angle_bad.append(i)
                if s['move']!='zoom' and abs(cam['k']/expected_k-1)>PTOL or s['move']=='zoom' and i==a and abs(cam['k']/expected_k-1)>PTOL:lens_bad.append(i)
                ax=s['axis']
                if ax:
                    # Independently measure the persistent physical line.
                    # Off-camera actors don't contribute to framing bounds.
                    # Missing/offscene anchor is an axis failure, not a
                    # fabricated subject clipping failure.
                    try:
                        L,Rp=ax['left'],ax['right'];pair={L,Rp};world={r['id'] for r in S['people']}
                        need(L!=Rp and bool(pair&set(s['subject'])) and pair<=world and pair<=set(M['skeletons']),'invalid distinct world axis roster')
                        axis_pts=[];root_pts=[]
                        for v in (L,Rp):
                            life=[r for r in M.get('presence',{}).get(v,[]) if r['i'][0]<=i<=r['i'][1]]
                            need(len(life)==1 and life[0]['state']=='present' and v in M['samples'][i]['actors'],'axis actor absent or unverified at sample')
                            actor=M['samples'][i]['actors'][v]
                            J=actor['joints'];names=ROI.get(s['size'],tuple(J))
                            if fixed_side:root_pts.append(arr(actor.get('root',{}).get('p'),(3,),f'{v} axis root'))
                            axis_pts.append(np.array([arr(J.get(j),(3,),f'{v} axis {j}') for j in names]).mean(0))
                        need(np.linalg.norm((axis_pts[1]-axis_pts[0])*[1,0,1])>1e-6,'axis actors coincident')
                        ac,z_=projected(cam,np.array(axis_pts))
                        need(z_.min()>NEAR and abs(ac[0,0]-ac[1,0])>1e-6,'axis projection unresolved')
                        axis_done.append(i)
                        if ac[0,0]>=ac[1,0]:axis_bad.append(i)
                        if fixed_side:
                            try:side=physical_axis_side(cam['eye'],*root_pts)
                            except (ValueError,TypeError,ArithmeticError):side_uncertain.append(i)
                            else:
                                if abs(side)<=AXIS_SIDE_TOL:side_uncertain.append(i)
                                else:side_samples[i]=side
                    except (ValueError,TypeError,KeyError,IndexError,ArithmeticError):axis_bad.append(i)

            except Exception as ex:
                geom_ok=False;unknown.append(i);clipped.append(i);centres.append(np.zeros(3))
                if len(clipped)==1:geom_error=str(ex)
        text=f'{len(clipped)} sample(s) clipped, behind near plane or missing planned subject; {len(set(unknown))} capsule geometry uncertainty'
        if not geom_ok:text+='; missing/invalid subject geometry'
        emit('MCAM-04','FAIL' if clipped else 'NEEDS REVIEW' if unknown else 'PASS',text,[i for i in need_ids if i not in set(unknown)],fault='subject-framing' if clipped else 'framing')
        v='FAIL' if size_bad or angle_bad or lens_bad else 'NEEDS REVIEW' if not settings_known or unknown else 'PASS'
        emit('MCAM-05',v,f'{len(size_bad)} size/height, {len(angle_bad)} angle, {len(lens_bad)} focal mismatches; measured required-joint height fraction {min(measure,default=0):.3f}–{max(measure,default=0):.3f}; camera settings '+('bounded default' if settings_known else 'not independently specified by plan'),[i for i in need_ids if i not in set(unknown)] if settings_known else [],kind='measured' if settings_known else 'declared')
        v,why=motion_semantics(s['move'],cams,centres) if geom_ok else ('NEEDS REVIEW','actual subject geometry incomplete')
        emit('MCAM-06',v,why,need_ids if geom_ok else [])
        v,why,hard,doubt=smooth(cams,float(clock.hz),a)
        emit('MCAM-07',v,why,need_ids if len(cams)>=3 else [],fault_samples=hard if hard else doubt)
        cut=q.get('transition');cut_ok=(a==0 and cut in ('opening image','start')) or (a>0 and cut=='cut')
        ax=s['axis'];axis_flip=False;plan_axis=q.get('axis') or {}
        # The first, explicitly single-subject opening with a self-pair and no
        # second subject has no inter-subject axis or previous cut to check.
        # A later cut without a real line of action remains unknown.
        no_pair_open=(a==0 and cut_ok and ax is None and len(s['subject'])==1 and not q.get('extra')
                      and plan_axis.get('left')==plan_axis.get('right')==s['subject'][0])
        side_bad=[];axis_scope_incomplete=False
        if ax:
            pair=(ax['left'],ax['right']);key=frozenset(pair)
            axis_flip=key in axis_history and axis_history[key]!=pair
            # Source-specific fixed-side requirement. Intentional crossing is
            # not a supported typed rule in this schema; unknown axis rules
            # retain their projected order checks but need independent review.
            if fixed_side:
                prior=axis_side_history.get(key)
                sign=prior if prior is not None else next((1 if v>0 else -1 for v in side_samples.values()),None)
                side_bad=[i for i,v in side_samples.items() if (1 if v>0 else -1)!=sign]
                axis_scope_incomplete=bool(side_uncertain or len(side_samples)!=len(need_ids))
                if not axis_bad and not axis_flip and not side_bad and not axis_scope_incomplete:axis_side_history[key]=sign
            else:axis_scope_incomplete=True
            if len(axis_done)==len(need_ids) and not axis_bad and not axis_flip:axis_history[key]=pair
        axis_v='FAIL' if axis_bad or axis_flip or side_bad else 'NEEDS REVIEW' if not cut_ok or (not no_pair_open and (ax is None or len(axis_done)!=len(need_ids) or axis_scope_incomplete)) else 'PASS'
        description=('pair reversed after a cut or intervening shot' if axis_flip else 'exact planned single-subject opening; no inter-subject axis or prior cut applies' if no_pair_open else 'required axis not established' if ax is None else 'axis order checked from exact persistent actor anchors, framed or off-camera')
        if fixed_side:
            description+=f'; {len(side_bad)} sample(s) cross required physical root line; {len(side_uncertain)} unresolved physical side sample(s)'
            if side_samples:description+=f'; signed camera side range {min(side_samples.values()):.4f}–{max(side_samples.values()):.4f} m'
        elif ax:description+='; fixed-side semantics not explicitly supported by source rule'
        covered=need_ids if no_pair_open else [i for i in axis_done if not fixed_side or i in side_samples] if ax else []
        emit('MCAM-08',axis_v,f'transition {cut!r}; {len(axis_bad)} sample(s) violate measured left/right order; '+description,covered,axis_not_applicable=no_pair_open,fault_samples=sorted(set(axis_bad+side_bad)),kind='declared' if axis_v=='NEEDS REVIEW' else 'measured')
        intent=all(isinstance(q.get(k),str) and q[k].strip() for k in ('compose','why','purpose')) and isinstance(q.get('eyelines'),list)
        # Cinematic choice is reviewable only after complete numerical evidence.
        # This is a shot-scoped proxy judgment; no signature is made here and
        # accepting camera framing does NOT certify delivered pixels/occlusion.
        artistic_ready=bool(intent and geom_ok and not unknown and not clipped and not size_bad and not angle_bad and not lens_bad and settings_known
                            and all(f['verdict']=='PASS' for f in F if f['shot']==sid and f['rule'] in ('MCAM-02','MCAM-03','MCAM-04','MCAM-05','MCAM-06','MCAM-07','MCAM-08')))
        emit('MCAM-09','NEEDS REVIEW',
             'complete measured camera geometry and declared composition/eyeline intent; independent camera-stage artistic review required, not final picture or occlusion approval' if artistic_ready else 'camera-stage composition or geometric evidence incomplete; no proxy review can replace missing evidence',
             need_ids if artistic_ready else [],kind='proxy' if artistic_ready else 'declared')
    return R.stamp_all(F,me)

def gate(c):
    """ROUTES['camera']['camera'] = (gate, code-dependency list).
    Direct plan-2, stage-1, motion-3 immutable manifest parents, not siblings."""
    me=(getattr(c,'id','camera'),'','','')
    try:
        need(c.m is not None and c.id in c.m.d['artifacts'],'camera has no registered artifact')
        from motion import scene_ordinary_motion as SOM
        local=[]
        if SOM.local_context(c) or SOM.applies(c,SOM.CAMERA):
            local=SOM.camera_gate(c)
            if not all(x['verdict']=='PASS' for x in local):return local

        me=R.on_record(c.m,c.id,c.file);A=c.m.d['artifacts'];record=A[c.id]
        from studio.manifest import record_fingerprint
        from assets import pack_gate as PG
        live=PG.Manifest(c.m.path,project=c.m.project,trust=c.m.trust)
        declared=PG._declared(c) if hasattr(c,'project') and hasattr(c,'root') else PG.Declared()
        closure=PG._closure(live,c.id,declared)
        need(all(A.get(i)==a for i,(_,a) in closure.items()),'stale camera context or guard ancestry')
        def current(a):
            return record_fingerprint(a)==a['fp']
        need(current(record),'camera manifest fingerprint differs from registered facts')
        need(me[1]==record['sha256'],'camera actual bytes differ from registered artifact')
        bindings={'camera':me};paths={}
        for name,fmt in [('plan','plan-2'),('stage','stage-1'),('motion','motion-3')]:
            f,_=R.parent(c,fmt)
            matches=[p for p in record['parents'] if Path(c.m.file(p['id'])).resolve()==Path(f).resolve()]
            need(len(matches)==1,f'{fmt} is not one exact registered direct parent')
            p=matches[0];a=A[p['id']]
            need(current(a),f'{fmt} manifest fingerprint differs from registered facts')
            need(p['version']==a['version'] and p['fp']==a['fp'] and p['sha256']==a['sha256'],f'{fmt} registered parent version/fingerprint stale')
            ref=R.on_record(c.m,p['id'],f);need(ref[1]==a['sha256'],f'{fmt} actual bytes stale')
            bindings[name]=ref;paths[name]=f
        # Native rig files must be the actual selected camera AND motion
        # ancestry. Never let a producer-provided colocated skeleton path or
        # a guard-only alias establish measured capsule clearance.
        M=parse(R.steady(paths['motion']));motion_id=bindings['motion'][0];selected_motion=live._upstream(motion_id)
        rigs={p['id']:A[p['id']] for p in record['parents'] if A[p['id']]['kind']=='skeleton'}
        used=set();rig_bytes={}
        for who,ref in M['skeletons'].items():
            hs=[i for i,a in rigs.items() if a['sha256']==ref['sha256']]
            need(len(hs)<=1,'ambiguous selected skeleton for '+who)
            if not hs:
                need(record.get('draft') is True,'non-draft camera lacks exact selected skeleton '+who)
                continue
            i=hs[0];need(i in selected_motion,'camera skeleton is not exact selected motion ancestry '+who)
            raw=R.steady(live.file(i));need(sha(raw)==rigs[i]['sha256'],'camera skeleton bytes changed')
            sk=parse(raw)
            if sk.get('fixture') is not True:need(sk.get('character')==ref.get('character',who),'foreign selected rig actor '+who)
            used.add(i);rig_bytes[who]=raw
        need(set(rigs)==used,'foreign or unused exact selected camera skeleton')
        result=check(c.file,paths['stage'],paths['motion'],paths['plan'],artifact=me,registered=bindings,rig_bytes=rig_bytes)
        need(PG._closure(PG.Manifest(c.m.path,project=c.m.project,trust=c.m.trust),c.id,declared)==closure,'camera ancestry changed during replay')
        return local+result
    except Exception as ex:return blocked(str(ex),me)

def _reg(k,purpose):
    return dict(id=k,family='motion-camera',purpose=purpose,applies_to='camera',inputs=['camera-1','motion-3','stage-1','plan-2'],unit='sample',
                tolerance='exact provenance / engineering projection, framing and movement bounds',tolerance_source='current project engineering policy, not artistic approval',
                department='camera',severity='blocking',controls=['f6_camera_gate:test_two_unrelated_story_controls','f6_camera_gate:test_reviewability_complete_vs_missing'],faults=['f6_camera_gate:'+f for f in FAULTS[k]],checker=CHECKER[0])
FAULTS={
    'MCAM-01':['test_wrong_camera_motion_binding','test_wrong_plan_seal_and_stage_shot_binding','test_actual_manifest_registered_direct_parents_and_stale','test_selected_rig_ancestry_and_guard_only'],
    'MCAM-02':['test_extra_missing_reordered_native_frame'],
    'MCAM-03':['test_wrong_look_metadata_and_bad_matrix','test_wrong_lens_metadata'],
    'MCAM-04':['test_subject_clipped_behind_near_plane','test_capsule_clips_when_joint_centres_still_inside','test_missing_skeleton_pixels_and_unsupported_insert_review'],
    'MCAM-05':['test_wrong_requested_angle_or_motion_type'],
    'MCAM-06':['test_static_pose_manipulated_coherently_but_jitter','test_wrong_requested_angle_or_motion_type','test_full_native_path_rejects_returning_orthogonal_excursion','test_truck_full_path_and_curved_tracking_distinct'],
    'MCAM-07':['test_static_pose_manipulated_coherently_but_jitter'],
    'MCAM-08':['test_axis_declared_pair_order','test_reviewability_complete_vs_missing','test_fixed_axis_perspective_two_source_plans','test_physical_axis_rederived_from_moving_roots_and_degenerate'],
    'MCAM-09':['test_reviewability_complete_vs_missing']}
REGISTRY=[_reg(k,v) for k,v in RULES_INFO.items()]
