"""In-memory precipitation optical guide, not a final approved raster.

Exact current source transport and camera binding, actual sampled trajectories
only, pixel-center plane depth. Unknown surfaces/actors block rather than
pretend transparent. Authored streak diameter/palette is not droplet physics
or source truth. No splash, runoff art, compositing authority, image writer.
"""
import hashlib,math
import numpy as np
from world import precipitation as R,wind_adapter as WA,motion3_air as AIR
from gates import motion_camera as G
from grey3d.motion3_clock import MotionClock
VERSION='precipitation-optical-guide-1'
KINDS={'transport':'precipitation-tracks','stage':'stage','camera':'camera','appearance':'precipitation-appearance'}
MAX_PIXELS=65536
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def digest(b):return hashlib.sha256(b).hexdigest()
def pinread(raw,pins):
    need(set(raw)==set(pins)==set(KINDS),'exact selected optical roles required')
    out={};ids=set()
    for k,kind in KINDS.items():
        p=pins[k];need(set(p)=={'id','kind','version','fp','sha256'} and p['kind']==kind and isinstance(p['id'],str) and p['id'] and p['id'] not in ids and type(p['version']) is int and p['version']>0 and G.exactsha(p['fp']) and G.exactsha(p['sha256']),'invalid selected '+k+' role')
        need(type(raw[k]) is bytes and digest(raw[k])==p['sha256'],'stale '+k+' exact bytes');ids.add(p['id']);out[k]=WA.raw_json(raw[k])
    return out

def prepare(weather_raw,weather_pins,raw,pins):
    d=pinread(raw,pins);t,s,c,a=(d[k] for k in KINDS)
    R.verify(weather_raw,weather_pins,t)
    m=WA.raw_json(weather_raw['motion']);clock=MotionClock.from_motion(m)
    need(set(p['id'] for p in pins.values()).isdisjoint(p['id'] for p in weather_pins.values()),'duplicate direct role identity')
    need(s.get('format')=='stage-1' and m['parents']['stage']==G.digest(s) and c['parents']==dict(stage_sha256=G.digest(s),motion_sha256=G.digest(m)),'camera/stage not exact current native world')
    need(c.get('format')=='camera-1' and c.get('basis')=='rh-yup-m' and clock==MotionClock(c['hz'],c['samples_n'])==MotionClock(s['hz'],s['samples_n']),'camera or stage clock differs')
    W,H=c['width'],c['height'];need(type(W) is int and type(H) is int and min(W,H)>0 and W*H<=MAX_PIXELS,'numeric guide canvas budget exceeded')
    need([(x['id'],x['i']) for x in s['shots']]==[(x['id'],x['i']) for x in c['shots']],'camera cut scope differs from authored stage')
    rows={};start=0
    for x in c['shots']:
        sid=x['id'];lo,hi=x['i'];need(lo==start<hi and len(c['samples'][sid])==hi-lo,'camera native partition')
        for r in G.ticks(c['samples'][sid],lo,hi):
            # Same independent matrix decomposition used by camera gate.
            rows[r['i']]=(sid,G.read_projection(r,W,H))
        start=hi
    need(start==clock.terminal_i and len(rows)==clock.terminal_i and set(c['samples'])=={x['id'] for x in c['shots']},'missing/foreign native camera rows')
    need(set(a)=={'format','authority','parents','source','bgra','diameter_m','history_ticks'} and a['format']=='precipitation-appearance-1' and a['authority']=='AUTHOR_INFERRED_OPTICAL_PROXY' and AIR.digest(a['parents'])==AIR.digest({k:pins[k] for k in KINDS if k!='appearance'}) and isinstance(a['source'],str) and a['source'].strip(),'missing or stale explicit optical authoring')
    need(isinstance(a['bgra'],list) and len(a['bgra'])==4 and all(type(x) is int and 0<=x<=255 for x in a['bgra']) and a['bgra'][3]>0 and AIR.number(a['diameter_m'],'optical brush diameter',minimum=0,strict=True)<=.1 and type(a['history_ticks']) is int and 0<=a['history_ticks']<=60,'unsupported explicit optical profile')
    return t,m,c,a,rows

def polygons(m,i):
    objects={x['id']:x for x in m['objects']};need(len(objects)==len(m['objects']),'duplicate world objects');seen=set();surfaces=[]
    for x in m['surfaces']:
        need(x['id'] not in seen and x['object'] in objects,'foreign/duplicate receiver surface');seen.add(x['id']);o=objects[x['object']]
        need(type(o['static']) is bool and len(o['transforms'])==(1 if o['static'] else m['samples_n']),'missing world transform coverage')
        r=o['transforms'][0 if o['static'] else i];P=np.asarray(x['local'],float)@G.rot(r['q']).T+G.arr(r['p'],(3,),'world translation')
        surfaces.append((x,P))
    unknown=bool(set(objects)-{x['object'] for x,_ in surfaces}) or bool(m['samples'][i].get('actors'))
    return surfaces,unknown

def depth_bounds(m,i,cam,W,H):
    """Exact finite planar convex polygon intersection on center rays.
    Unknown geometry is a separate bound, not an opaque art assertion.
    """
    y,x=np.mgrid[:H,:W];rays=cam['d']+(x[...,None]+.5-W/2)/cam['k']*cam['r']+(y[...,None]+.5-H/2)/cam['k']*cam['down']
    opaque=np.full((H,W),np.inf);unknown=np.full((H,W),np.inf)
    surfaces,all_unknown=polygons(m,i)
    if all_unknown:unknown[:]=0.
    for s,P in surfaces:
        if P.ndim!=2 or P.shape[1]!=3 or len(P)<3 or not np.isfinite(P).all():unknown[:]=0.;continue
        edge=np.roll(P,-1,axis=0)-P;n=np.cross(edge[0],edge[1]);L=np.linalg.norm(n)
        if L<=1e-10:unknown[:]=0.;continue
        n=n/L;turn=np.cross(edge,np.roll(edge,-1,axis=0))@n
        cross=np.cross(edge[None,:,:],P[:,None,:]-P[None,:,:])@n
        if np.max(np.abs((P-P[0])@n))>1e-7 or np.min(turn)<=1e-10 or np.min(cross)<-1e-7:unknown[:]=0.;continue
        numerator=(P[0]-cam['eye'])@n;den=rays@n
        # Eye in plane => uncertifiable near-plane overlap.
        if abs(numerator)<=1e-9:unknown[:]=0.;continue
        with np.errstate(divide='ignore',invalid='ignore'):
            t=np.divide(numerator,den,out=np.full((H,W),np.inf),where=np.abs(den)>1e-12)
        valid=np.isfinite(t)&(t>0)
        hit=cam['eye']+rays*np.where(valid,t,0.)[...,None]
        for p,e in zip(P,edge):valid&=(np.cross(e,hit-p)@n)>=-1e-8
        target=opaque if s.get('opaque') is True else unknown
        target[valid]=np.minimum(target[valid],t[valid])
    return opaque,unknown

def segment_mask(A,B,cam,W,H,rad):
    M=cam['M'];q=np.column_stack([np.array([A,B]),np.ones(2)])@M.T
    near=G.NEAR+rad
    if max(q[:,2])<=near:return None
    # Clip to current metric near plane; never extrapolate beyond samples.
    if q[0,2]<near:q[0]=q[0]+(q[1]-q[0])*((near-q[0,2])/(q[1,2]-q[0,2]))
    if q[1,2]<near:q[1]=q[1]+(q[0]-q[1])*((near-q[1,2])/(q[0,2]-q[1,2]))
    xy=q[:,:2]/q[:,2,None];r=cam['k']*rad/min(q[:,2]);far=float(max(q[:,2])+rad)
    x0=max(0,math.floor(min(xy[:,0])-r));x1=min(W,math.ceil(max(xy[:,0])+r));y0=max(0,math.floor(min(xy[:,1])-r));y1=min(H,math.ceil(max(xy[:,1])+r))
    if x0>=x1 or y0>=y1:return None
    y,x=np.ogrid[y0:y1,x0:x1];dx=x+.5-xy[0,0];dy=y+.5-xy[0,1];vx,vy=xy[1]-xy[0];v2=vx*vx+vy*vy
    if v2>1e-12:u=np.clip((dx*vx+dy*vy)/v2,0,1);dx=dx-u*vx;dy=dy-u*vy
    return (slice(y0,y1),slice(x0,x1)),(dx*dx+dy*dy<=r*r),far

def frame(weather_raw,weather_pins,raw,pins,i):
    t,m,c,a,cameras=prepare(weather_raw,weather_pins,raw,pins)
    need(type(i) is int and i in cameras,'nonrenderable native tick')
    sid,cam=cameras[i];W,H=c['width'],c['height'];o,u=depth_bounds(m,i,cam,W,H)
    bgra=np.zeros((H,W,4),np.uint8);visible=[];blocked=[];out=[]
    now={r['id']:r for r in t['rows'][i]['particles']}
    history=[{r['id']:r['position_m'] for r in t['rows'][j]['particles']} for j in range(max(0,i-a['history_ticks']),i+1)]
    for eid,row in sorted(now.items()):
        # Only recorded active points; no synthetic path before birth.
        trail=[q[eid] for q in history if eid in q];need(trail and trail[-1]==row['position_m'],'parcel history missing')
        mask=np.zeros((H,W),bool);deny=np.zeros_like(mask)
        for A,B in zip(trail,trail[1:] or trail):
            z=segment_mask(A,B,cam,W,H,a['diameter_m']/2)
            if z is None:continue
            region,brush,far=z
            good=brush&(o[region]>far+1e-8)&(u[region]>far+1e-8)
            mask[region]|=good;deny[region]|=brush&~good
        if mask.any():visible.append(dict(id=eid,pixels=int(mask.sum())));bgra[mask]=a['bgra']
        if deny.any():blocked.append(dict(id=eid,pixels=int(deny.sum())))
        if not(mask.any() or deny.any()):out.append(eid)
    # Equal authored colour/alpha uses deterministic max coverage rather than
    # brightness inflation on identical overlapping weighted parcel guides.
    receipt=dict(format=VERSION,authority='NUMERIC_PROXY_ONLY',release=False,verdict='NEEDS REVIEW',parents=pins,weather_parents=weather_pins,i=i,shot=sid,size=[W,H],active_ids=sorted(now),visible=visible,depth_or_unknown_blocked=blocked,out_or_subpixel=out,alpha_sha256=digest(bgra[:,:,3].tobytes()),bgra_sha256=digest(bgra.tobytes()),receiver_depth_sha256=digest(o.astype('<f8').tobytes()),unknown_depth_sha256=digest(u.astype('<f8').tobytes()),holds=['pixel-center proxy depth, not observed artwork or full-pixel coverage','unmodelled actor/geometry, actual optical appearance and camera/source authority','no splash, wetness, runoff path or audio'])
    return bgra,receipt
