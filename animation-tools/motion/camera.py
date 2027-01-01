"""Generic native camera solver for stage-1 + solved motion-3. No rendering.
Output camera-1 samples are native half-open shot ranges; every 24/48/60 export
selects exact sample indexes. Lens is mm on an explicit sensor width; frame
size is an engineering policy (default 1280x720). Subject bounding geometry
comes only from solved joints and registered rigid object transforms. Cameras
are draft staging, not an artistic approval. No inferred hidden viewpoint.
"""
import hashlib,json,math,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
for d in (HERE,HERE.parent/'grey3d',HERE.parent/'gates'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
import stage as ST
from actions import Refused,ease,heading
from motion3_clock import MotionClock,ClockError
from motion3_coordinates import _projection_from_rh

VERSION='camera-motion-4'
# Requested size interpreted as engineering target fraction of the frame height.
SIZE=dict(**{'extreme close-up':.80,'close-up':.78,'medium':.78,'over-shoulder':.78,'full':.76,'wide':.5,'extreme wide':.3,'insert':.75})
ROI={'extreme close-up':('head','head_top'),'close-up':('neck','head','head_top','Lshoulder','Rshoulder'),'medium':('pelvis','spine1','spine2','chest','neck','head','head_top','Lshoulder','Rshoulder','Lelbow','Relbow','Lwrist','Rwrist'),'over-shoulder':('pelvis','chest','neck','head','head_top','Lshoulder','Rshoulder')}
UP=np.array([0.,1.,0.])

def sha(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def unit(x):
    n=float(np.linalg.norm(x))
    if n<=1e-9 or not math.isfinite(n):raise ValueError('camera direction has no length')
    return x/n

def quat(q):
    w,x,y,z=q
    if abs(sum(t*t for t in q)-1)>1e-6:raise ValueError('camera subject object has nonunit rotation')
    return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])

def geometry(motion,subject,k,size,insert=None):
    row=motion['samples'][k]['actors'].get(subject)
    if row:
        J=row['joints'];names=ROI.get(size,tuple(J))
        if size=='insert':
            if not isinstance(insert,dict) or insert.get('format')!='hand-insert-1' or insert.get('actor')!=subject or not insert.get('sides') or any(v not in ('L','R') for v in insert['sides']):raise Refused(None,'actor insert lacks exact source hand part contract',actor=subject,sample=k)
            names=tuple(x for side in insert['sides'] for x in (side+'wrist',side+'hand',*(side+f+str(n) for f in ('thumb','index','middle','ring','little') for n in (1,2,3,4))))
        if any(j not in J for j in names):raise Refused(None,'camera subject lacks required native joint positions',actor=subject,sample=k)
        return np.array([J[j] for j in names],float)
    obj=next((o for o in motion['objects'] if o['id']==subject),None)
    if obj is None:raise Refused(None,'camera subject absent at native sample',actor=subject,sample=k)
    r=obj['transforms'][0 if obj['static'] else k];p=np.array(r['p'],float);R=quat(r['q']);points=[np.array(q,float) for s in motion['surfaces'] if s['object']==subject for q in s['local']]
    if not points:raise Refused(None,'camera subject has no registered geometry',actor=subject,sample=k)
    return np.array(points)@R.T+p

def camera_capsules(motion,subject,k,size,insert,rigs):
    """Producer uses exact observed rig dimensions to plan generous framing.
    Independent MCAM still rebuilds every capsule from registered parents.
    """
    if not rigs or subject not in rigs or subject not in motion['samples'][k]['actors']:return None
    sk=rigs[subject];row=motion['samples'][k]['actors'][subject];J=row['joints']
    if sk.get('format')!='skeleton-1' or not sk.get('parts'):raise ValueError('invalid camera rig geometry')
    allowed={'head'} if size=='extreme close-up' else {'head','neck'} if size=='close-up' else {'head','neck','torso','pelvis','Lupperarm','Rupperarm','Lforearm','Rforearm'} if size=='medium' else {'head','neck','torso','pelvis'} if size=='over-shoulder' else set(sk['parts'])
    if size=='insert':
        if not insert or insert.get('actor')!=subject:raise ValueError('exact hand insert required for capsule bounds')
        allowed={x for side in insert['sides'] for x in (side+'hand',*(side+f+str(n) for f in ('thumb','index','middle','ring','little') for n in (1,2,3)))}
    if not allowed<=set(sk['parts']):raise ValueError('camera rig lacks required capsule parts')
    orientations={'pelvis':quat(row['root']['q'])}
    for j in sk['joints'][1:]:
        n,par=j['name'],j['parent'];q=row.get('local',{}).get(n)
        orientations[n]=orientations[par]@quat(q) if q is not None else orientations[par]
    pts=[];r=[]
    for name in sorted(allowed):
        x=sk['parts'][name];frame=x['frame'];radius=x['radius']
        if frame not in J or frame not in orientations or not ST.number(radius) or radius<=0:raise ValueError('invalid camera rig capsule')
        for end in ('a','b'):pts.append(np.asarray(J[frame],float)+orientations[frame]@np.asarray(x[end],float));r.append(radius)
    return np.asarray(pts,float),np.asarray(r,float)

def capsule_fits(M,pts,rad,w,h):
    # Independent solver-side conservative containment of each actual sphere
    # endpoint. The gate separately rebuilds all registered body geometry.
    X=np.column_stack([pts,np.ones(len(pts))])
    planes=np.array([M[0],w*M[2]-M[0],M[1],h*M[2]-M[1],M[2]])
    margin=X@planes.T/np.linalg.norm(planes[:,:3],axis=1)
    return bool((margin>rad[:,None]+.001).all())

def verified_rigs(motion,rig_bytes):
    out={}
    for who,raw in (rig_bytes or {}).items():
        ref=motion['skeletons'].get(who)
        if not ref or not isinstance(raw,bytes) or hashlib.sha256(raw).hexdigest()!=ref['sha256']:raise ValueError('camera skeleton bytes differ from native motion pin')
        out[who]=json.loads(raw)
    return out

def axis_center(stage,motion,w,k,size):
    # Axis anchors are persistent actors, not necessarily framed subjects.
    roster={r['id'] for r in stage['people']}
    life=[r for r in motion.get('presence',{}).get(w,[]) if r['i'][0]<=k<=r['i'][1]]
    if w not in roster or w not in motion['skeletons'] or len(life)!=1 or life[0]['state']!='present' or w not in motion['samples'][k]['actors']:
        raise Refused(None,'axis actor identity/presence missing at native sample',actor=w,sample=k)
    p=geometry(motion,w,k,'full' if size=='insert' else size).mean(0)
    if not np.isfinite(p).all():raise Refused(None,'axis actor geometry nonfinite',actor=w,sample=k)
    return p

def projection(eye,target,fov,width,height):
    out=_projection_from_rh(dict(eye=eye.tolist(),look=target.tolist(),fov=fov,roll=0.,width=width,height=height))
    return np.array(out['matrix'],float)

def pixels(M,P):
    q=np.column_stack([P,np.ones(len(P))])@M.T
    if (q[:,2]<=1e-6).any():return None
    return q[:,:2]/q[:,2,None]

def shot_partition(clock,shots):
    want=0
    if not shots:raise ValueError('no explicit shot plan')
    ids=set()
    for shot in shots:
        sid=shot.get('id')
        if not isinstance(sid,str) or not sid or sid in ids:raise ValueError('missing or duplicate shot ID')
        ids.add(sid)
        if not ST.span(shot.get('i'),clock.terminal_i):raise ValueError('invalid shot sample range')
        if shot['i'][0]!=want or shot['i'][1]<=want:raise ValueError(f'shot {shot["id"]} gap/overlap or empty at native sample {want}')
        want=shot['i'][1]
        for rate in ST.EXPORTS:
            step=clock.export_step(rate)
            if shot['i'][0]%step or shot['i'][1]%step:raise ValueError(f'shot {shot["id"]} does not align to requested {rate} FPS')
    if want!=clock.terminal_i:raise ValueError('shots do not end at native terminal')

def solve_camera(stage,motion,*,width=1280,height=720,sensor_width_mm=36.,rig_bytes=None):
    """-> camera-1, raises Refused/ValueError on unsupported/impossible staging."""
    clock=MotionClock.from_motion(motion)
    if clock!=ST.clock(stage) or motion.get('basis')!='rh-yup-m':raise ValueError('camera motion and stage clocks/basis disagree')
    if motion.get('parents',{}).get('stage')!=sha(stage):raise ValueError('camera must use the exact solved stage binding')
    if type(width) is not int or type(height) is not int or min(width,height)<=0 or not ST.number(sensor_width_mm) or sensor_width_mm<=0:raise ValueError('camera output policy invalid')
    rigs=verified_rigs(motion,rig_bytes)
    shots=stage['shots'];shot_partition(clock,shots);out={};reports=[];axis_history={}
    for shot in shots:
        sid=shot['id'];a,b=shot['i'];size=shot['size'];move=shot['move'];lens=float(shot['lens'])
        if not 1<=lens<=300:raise Refused(sid,'lens must be finite positive mm in supported 1..300 range')
        if size=='over-shoulder':raise Refused(sid,'over-shoulder camera needs explicit occluder/subject depth staging (not built)')
        pts=[np.concatenate([geometry(motion,w,k,size,shot.get('insert')) for w in shot['subject']]) for k in range(a,b)]
        if not all(np.isfinite(P).all() for P in pts):raise Refused(sid,'camera subject geometry has nonfinite values')
        envelopes=[]
        for k in range(a,b):
            e=[v for w in shot['subject'] if (v:=camera_capsules(motion,w,k,size,shot.get('insert'),rigs)) is not None]
            envelopes.append((np.concatenate([v[0] for v in e]),np.concatenate([v[1] for v in e])) if e else None)
        whole=np.concatenate(pts);lo,hi=whole.min(0),whole.max(0);mid=(lo+hi)/2;extent=max(.05,float(np.linalg.norm(hi-lo)))
        first=shot['subject'][0];row=motion['samples'][a]['actors'].get(first)
        front=quat(row['root']['q'])@np.array([0.,0.,1.]) if row else np.array([0.,0.,1.]);front=unit(front*[1,0,1]);axis=shot.get('axis')
        if axis:
            left,right=axis.get('left'),axis.get('right');need={left,right}
            if left==right or not need.intersection(shot['subject']):raise Refused(sid,'screen axis needs distinct world actors and at least one framed subject')
            pair=(left,right);key=frozenset(pair)
            if key in axis_history and axis_history[key]!=pair:raise Refused(sid,'declared axis reverses across cuts')
            axis_history[key]=pair
            diff=axis_center(stage,motion,right,a,size)-axis_center(stage,motion,left,a,size);flat=diff*[1,0,1]
            if np.linalg.norm(flat)<1e-6:raise Refused(sid,'screen axis subjects have no horizontal separation')
            # Eye side chosen to give left/right order on the picture.
            front=unit(np.cross(flat,UP))
        angle_deg={'eye':0.,'high':25.,'low':-15.}[shot['angle']]
        fov=2*math.degrees(math.atan(sensor_width_mm/(2*lens)));k=width/2/math.tan(math.radians(fov/2));target_span=max(.03,max(float(np.ptp(P[:,1])) for P in pts) if move=='tracking' else float(hi[1]-lo[1]));distance=max(.1,k*target_span/(height*SIZE[size]))
        # Track only when requested; other camera movements use explicit,
        # reported bounded engineering amplitudes from actual geometry.
        centres=[(P.min(0)+P.max(0))/2 for P in pts];amplitude=min(.2*extent,.5)
        def camera_at(j,D):
            u=0. if b-a<=1 else float(ease(j/(b-a-1)));target=centres[j].copy() if move=='tracking' else mid.copy();eye_dir=front.copy();elev=angle_deg;d=D;fv=fov
            if move=='dolly in':d*=1.10-.10*u
            elif move=='dolly out':d*=1.+.10*u
            elif move in ('boom','truck'):
                delta=(UP if move=='boom' else unit(np.cross(-front,UP)))*amplitude*(u-.5);target+=delta
            elif move in ('pan','tilt'):pass  # fixed eye, rotate optical axis below
            elif move=='zoom':fv=2*math.degrees(math.atan(sensor_width_mm/(2*lens*(1+.1*u))))
            elif move not in ('static','tracking'):raise Refused(sid,'unsupported camera motion '+str(move))
            elev=math.radians(elev);eye=target+d*(eye_dir*math.cos(elev)+UP*math.sin(elev))
            if move=='pan':
                theta=math.radians(10*(u-.5)); ray=target-eye; x,z=ray[0],ray[2]; target=eye+np.array([math.cos(theta)*x+math.sin(theta)*z,ray[1],-math.sin(theta)*x+math.cos(theta)*z])
            elif move=='tilt':
                theta=math.radians(5*(u-.5)); ray=target-eye; axis=unit(np.cross(ray,UP)); target=eye+ray*math.cos(theta)+np.cross(axis,ray)*math.sin(theta)+axis*(axis@ray)*(1-math.cos(theta))
            return projection(eye,target,fv,width,height),eye,target,fv
        ok=False
        for _ in range(24):
            records=[];maximum=0.;axis_bad=False;ok=True
            for j,P in enumerate(pts):
                M,eye,target,fv=camera_at(j,distance);px=pixels(M,P)
                if px is None or np.max(np.abs((px-[width/2,height/2])/[width/2,height/2]))>(.80 if size=='insert' and shot.get('insert') else .94):ok=False;break
                env=envelopes[j]
                if env is not None and not capsule_fits(M,*env,width,height):ok=False;break
                maximum=max(maximum,float(np.ptp(px[:,1])/height))
                if axis:
                    aa=axis_center(stage,motion,axis['left'],a+j,size);bb=axis_center(stage,motion,axis['right'],a+j,size)
                    pxaxis=pixels(M,np.array([aa,bb]))
                    if pxaxis is None or np.linalg.norm((bb-aa)*[1,0,1])<1e-6 or pxaxis[0,0]>=pxaxis[1,0]:axis_bad=True;break
                records.append(dict(i=a+j,matrix=M.tolist(),eye_m=eye.tolist(),target_m=target.tolist(),horizontal_fov_deg=fv))
            if axis_bad:raise Refused(sid,'declared screen direction flips within shot')
            if ok:break
            distance*=1.15
        if not ok:raise Refused(sid,'cannot contain actual shot subject geometry with supported camera')
        # If an extreme union makes the shot too wide, don't relabel it close-up.
        if maximum<SIZE[size]*.35:raise Refused(sid,f'actual framing would be too small for requested {size} ({maximum:.2f} frame height)')
        out[sid]=records;reports.append(dict(id=sid,i=[a,b],size=size,angle=shot['angle'],move=move,lens_mm=lens,distance_m=distance,max_height_fraction=maximum,policy='engineering draft geometry-derived target and camera amplitudes; artistic review required'))
    if sum(map(len,out.values()))!=clock.terminal_i:raise ValueError('camera native coverage incomplete')
    return dict(format='camera-1',version=VERSION,hz=[clock.hz.numerator,clock.hz.denominator],samples_n=clock.samples_n,width=width,height=height,basis='rh-yup-m',sensor_width_mm=sensor_width_mm,samples=out,parents=dict(stage_sha256=sha(stage),motion_sha256=sha(motion)),diagnostic_only=True,shots=reports)
