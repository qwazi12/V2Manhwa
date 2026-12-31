"""Native AIR -> authored optical proxy geometry. No media writer or approval.

Caller must supply independently verified selected Manifest role pins AND raw
bytes. Guard-only refs cannot substitute a selected role. This library proves
data equality and exact numeric replay, not signatures, artistic truth, native
material shape, or occlusion. It never creates a renderer-ready raster receipt.
In particular the AIR point/segment model does not solve rain, volumetric
dust, leaf orientation, hair strands, cloth meshes, or shadows.
"""
import hashlib
import math
import numpy as np
from world import motion3_air as AIR
from motion import camera as CAM
from grey3d.motion3_clock import MotionClock
from world.wind_adapter import raw_json

VERSION='effect-projection-1'
ROLES=('motion','stage','camera','air-spec','air-tracks','appearance')
NATIVE=dict(dust=('free','point'),leaf=('free','point'),hair=('tether','segment'),cloth=('tether','segment'))
MAX_ROWS=150000
MAX_PIXELS=3840*2160
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def exact(a,b):return AIR.digest(a)==AIR.digest(b)
def finite(v):return type(v) in (int,float) and math.isfinite(v)
def read_roles(raw,pins):
    need(set(raw)==set(pins)==set(ROLES),'exact selected roles required')
    ids=set();docs={}
    for role in ROLES:
        p=pins[role];need(p.get('kind')==('effect-appearance' if role=='appearance' else role),'wrong selected artifact kind for '+role);need(set(p)=={'id','kind','version','fp','sha256'} and type(p['id']) is str and bool(p['id']) and p['id'] not in ids and type(p['version']) is int and p['version']>0,'invalid/duplicate selected source identity')
        need(all(type(p[k]) is str and len(p[k])==64 and all(c in '0123456789abcdef' for c in p[k]) for k in ('fp','sha256')),'invalid source hash')
        need(type(raw[role]) is bytes and sha(raw[role])==p['sha256'],'stale selected '+role+' bytes')
        ids.add(p['id']);docs[role]=raw_json(raw[role])
    return docs

def build(raw,pins):
    D=read_roles(raw,pins)
    m,s,c,a,t,p=(D[k] for k in ROLES)
    clock=MotionClock.from_motion(m)
    need(clock.samples_n<=MAX_ROWS and len(a.get('entities',[]))*clock.samples_n<=MAX_ROWS,'native effect budget exceeded')
    need(c.get('format')=='camera-1' and type(c.get('width')) is int and type(c.get('height')) is int and 0<c['width']*c['height']<=MAX_PIXELS and min(c['width'],c['height'])>0,'invalid camera canvas')
    need(exact(c,CAM.solve_camera(s,m,width=c['width'],height=c['height'],sensor_width_mm=c['sensor_width_mm'])),'camera differs from exact stage/native camera replay')
    Fs=AIR.check(m,a,t)
    need(Fs and all(x['verdict']=='PASS' for x in Fs),'AIR physics missing/failed: '+str(Fs)[:400])
    need(exact(t,AIR.simulate(m,a)),'AIR track differs from exact replay (even sub-tolerance edits)')
    need(set(p)=={'format','authority','parents','styles','unresolved'} and p['format']=='effect-appearance-1' and p['authority']=='AUTHOR_INFERRED_PROXY_ONLY','unknown appearance schema/authority')
    need(exact(p['parents'],{k:pins[k] for k in ROLES if k!='appearance'}),'appearance has stale or foreign source roles')
    need(isinstance(p['unresolved'],list) and all(type(x) is str and x.strip() for x in p['unresolved']),'unknown effects must be explicit')
    styles={}
    for r in p['styles']:
        need(set(r)=={'id','kind','mode','material_source','visual_source','role','shape','diameter_m','bgra'} and r['id'] not in styles,'invalid/duplicate authored style')
        need(r['role']=='effects' and r['shape'] in ('point','segment') and isinstance(r['visual_source'],str) and r['visual_source'].strip(),'missing explicit optical appearance/role')
        need(finite(r['diameter_m']) and 0<r['diameter_m']<=1 and isinstance(r['bgra'],list) and len(r['bgra'])==4 and all(type(v) is int and 0<=v<=255 for v in r['bgra']) and r['bgra'][3]>0,'invalid explicit proxy brush diameter/palette')
        styles[r['id']]=r
    tracks={x['id']:x for x in t['tracks']}
    need(set(styles)<=set(tracks),'invented particle/style')
    holds=list(p['unresolved']);unsupported=[]
    for eid,tr in tracks.items():
        if tr['mode']=='rigid':
            need(eid not in styles,'rigid architecture cannot become air effect')
            continue
        r=styles.get(eid)
        if r is None:unsupported.append(eid);continue
        expected=NATIVE.get(tr['kind'])
        # A tethered leaf is a root-tip segment, not a solved leaf surface.
        if tr['kind']=='leaf' and tr['mode']=='tether':expected=('tether','segment')
        need(expected==(tr['mode'],r['shape']) and r['kind']==tr['kind'] and r['mode']==tr['mode'] and r['material_source']==tr['provenance']['material_source'],'style contradicts exact AIR entity/material')
    rows=[];W,H=c['width'],c['height']
    for sh in c['shots']:
        sid=sh['id']
        for cam in c['samples'][sid]:
            i=cam['i'];M=np.asarray(cam['matrix'],dtype=float);focal=W/2/math.tan(math.radians(cam['horizontal_fov_deg']/2))
            per=[]
            for eid,tr in sorted(tracks.items()):
                z=tr['samples'][i];r=styles.get(eid)
                d=dict(id=eid,kind=tr['kind'],mode=tr['mode'],state=z['state'],points_m=z['points_m'],velocities_mps=z['velocities_mps'])
                if r is None:
                    per.append(dict(**d,status='NON_EFFECT_RIGID' if tr['mode']=='rigid' else 'HOLD_NO_AUTHORED_STYLE'));continue
                P=np.asarray(z['points_m'],float);q=np.column_stack([P,np.ones(len(P))])@M.T
                rad=r['diameter_m']/2
                near=float(q[:,2].min()-rad);far=float(q[:,2].max()+rad)
                if far<=0:per.append(dict(**d,status='BEHIND_CAMERA'));continue
                if near<=1e-6:per.append(dict(**d,status='HOLD_NEAR_PLANE'));continue
                xy=q[:,:2]/q[:,2,None];width_px=focal*rad/near
                lo=xy.min(0)-width_px;hi=xy.max(0)+width_px
                # Optical billboard/segment bounding, not physical silhouette.
                off=hi[0]<0 or hi[1]<0 or lo[0]>=W or lo[1]>=H
                per.append(dict(**d,status='OUTSIDE_PROXY' if off else 'PROJECTED_PROXY',xy=xy.tolist(),depth_m=[near,far],radius_px=width_px,style_sha256=AIR.digest(r)))
            rows.append(dict(i=i,shot=sid,entities=per))
    need([r['i'] for r in rows]==list(range(clock.terminal_i)),'missing/duplicated renderable native tick')
    return dict(format=VERSION,diagnostic_only=True,release=False,authority='NUMERIC_PROXY_ONLY_NEEDS_REVIEW',parents=pins,size=[W,H],hz=[clock.hz.numerator,clock.hz.denominator],scope=[0,clock.terminal_i],rows=rows,terminal_state_sha256=AIR.digest([z['samples'][-1] for z in t['tracks']]),styles=styles,holds=holds+['missing authored style: '+x for x in unsupported]+['actual scene occlusion and final art require separate approval; no rain/volumetric/leaf-surface/hair/cloth/shadow synthesis'])

def verify(raw,pins,receipt):
    """Independent exact replay; technical equality is not visual approval."""
    need(exact(build(raw,pins),receipt),'projection receipt stale, changed or incomplete')
    return {'technical_replay':'MATCH','verdict':'NEEDS REVIEW','release':False}

def _proxy_array(size,row,style,*,depth_m,unknown):
    """In-memory BGRA *guide* for ONE entity. Caller depth data is unapproved.
    No pixels at unknown/occluded depth, and no interpretation of suppressed
    pixels as empty scene. Never stack overlapping effects here.
    """
    W,H=size;need(type(W) is int and type(H) is int and min(W,H)>0 and W*H<=MAX_PIXELS,'canvas budget')
    need(row['status']=='PROJECTED_PROXY' and row['style_sha256']==AIR.digest(style) and style['id']==row['id'],'no current matching projected optical style')
    need(isinstance(depth_m,np.ndarray) and depth_m.shape==(H,W) and depth_m.dtype.kind=='f' and isinstance(unknown,np.ndarray) and unknown.dtype==np.bool_ and unknown.shape==(H,W),'explicit matching receiver/depth uncertainty required')
    need(np.all(np.isfinite(depth_m[~unknown])) and np.all(depth_m[~unknown]>0),'known conservative receiver depth invalid')
    # Caller provides nearest possible surface-depth bound, not center depth.
    xy=np.asarray(row['xy'],float);r=row['radius_px'];need(np.isfinite(xy).all() and finite(r) and r>0 and len(xy) in (1,2),'invalid brush projection')
    y,x=np.ogrid[:H,:W];dx=x+.5-xy[0,0];dy=y+.5-xy[0,1]
    if len(xy)==2:
        vx,vy=xy[1]-xy[0];v2=vx*vx+vy*vy
        if v2>1e-12:
            u=np.clip((dx*vx+dy*vy)/v2,0,1);dx=dx-u*vx;dy=dy-u*vy
    brush=(dx*dx+dy*dy)<=r*r
    visible=brush & ~unknown & (depth_m>row['depth_m'][1])
    blocked=brush & ~visible
    out=np.zeros((H,W,4),dtype=np.uint8);out[visible]=style['bgra']
    return out,dict(status='GUIDE_ONLY_NEEDS_REVIEW',opaque_proxy_pixels=int(visible.sum()),unknown_or_depth_blocked_pixels=int(blocked.sum()),alpha_sha256=sha(out[:,:,3].tobytes()),release=False)


def derive_array(raw,pins,receipt,i,entity,*,depth_m,unknown):
    """Replay exact selected sources, then form one unapproved proxy guide.
    The receiver arrays are caller supplied, NOT independently authenticated;
    therefore even a complete guide cannot be used as raster provenance.
    """
    verify(raw,pins,receipt)
    need(type(i) is int and 0<=i<receipt['scope'][1],'nonrenderable native index')
    rows=[r for r in receipt['rows'][i]['entities'] if r['id']==entity]
    need(len(rows)==1 and entity in receipt['styles'],'unknown optical entity')
    return _proxy_array(receipt['size'],rows[0],receipt['styles'][entity],depth_m=depth_m,unknown=unknown)
