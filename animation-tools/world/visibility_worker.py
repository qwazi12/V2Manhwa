"""Conservative native geometric visibility witness, never observed art/pixels.

Every native actor and tick retained, including camera-1's unsampled terminal.
Finite joint/capsule envelopes and exact transformed registered world polygons
are used; ambiguous overlap, near-plane clipping, unspecified opacity and
unmodelled art (hair/garment/FX) remain uncertainty, never inferred visibility.
"""
import argparse,json,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from motion import worker as W
from world import actor_state as ACT
from grey3d.motion3_clock import MotionClock
from grey3d.motion3_coordinates import _projection_from_rh
VERSION=RULES='actor-visibility-geometry-2'
FORMAT=ACT.VIS
EPS=1e-7

def need(ok,msg):
    if not ok:raise ValueError(msg)
def finite(x,shape,label):
    a=np.asarray(x,dtype=float);need(a.shape==shape and np.isfinite(a).all() and np.max(np.abs(a))<1e8,label+' invalid numeric geometry');return a
def box(lo,hi):
    return np.array([[x,y,z] for x in (lo[0],hi[0]) for y in (lo[1],hi[1]) for z in (lo[2],hi[2])])
def project(M,P):
    q=np.column_stack([P,np.ones(len(P))])@M.T
    if (q[:,2]<=EPS).any():return None
    return q[:,:2]/q[:,2,None],float(q[:,2].min()),float(q[:,2].max())
def bounds(p):return np.stack([p.min(0),p.max(0)])
def intersect(a,b):return bool(np.all(a[0]<=b[1]+EPS) and np.all(b[0]<=a[1]+EPS))
def envelope(M,P,w,h):
    q=np.column_stack([P,np.ones(len(P))])@M.T
    x,y,z=q.T
    outside=any(np.all(t<-EPS) for t in (z,x,w*z-x,y,h*z-y))
    return outside,project(M,P)
def rotation(q):
    w,x,y,z=finite(q,(4,),'quaternion');need(abs(w*w+x*x+y*y+z*z-1)<1e-6,'nonunit object rotation')
    return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])
def polygon_contains(p,b):
    # Only a strictly convex, consistently wound projected polygon can prove
    # full box coverage. No triangulation of an unknown/concave polygon.
    e=np.roll(p,-1,axis=0)-p; n=np.roll(e,-1,axis=0)
    turns=e[:,0]*n[:,1]-e[:,1]*n[:,0]
    if not (np.all(turns>EPS) or np.all(turns<-EPS)):return False
    # Same-turn star polygons are not convex. Every vertex must lie in
    # every oriented edge halfspace, including a margin for roundoff.
    v=p[:,None,:]-p[None,:,:]
    cross=e[None,:,0]*v[:,:,1]-e[None,:,1]*v[:,:,0]
    if not (np.all(cross>=-EPS) or np.all(cross<=EPS)):return False
    corners=np.array([[x,y] for x in b[:,0] for y in b[:,1]])
    d=corners[:,None,:]-p[None,:,:]
    c=e[None,:,0]*d[:,:,1]-e[None,:,1]*d[:,:,0]
    return bool(np.all(c>EPS) or np.all(c<-EPS))
def skeleton(raw):
    k=W.exact_json(raw,'skeleton');need(k.get('format')=='skeleton-1' and k.get('basis')=='rh-yup-m','unsupported skeleton')
    rows=k['joints'];J={x['name']:x for x in rows};need(J and len(J)==len(rows),'invalid joint roster')
    rest={}
    def at(j,active=()):
        need(j in J and j not in active,'invalid skeleton hierarchy')
        if j not in rest:
            p=J[j];rest[j]=finite(p['offset'],(3,),'joint offset')+(at(p['parent'],active+(j,)) if p.get('parent') else 0)
        return rest[j]
    for j in J:at(j)
    # Bounds include every joint and each rigid capsule endpoint in its rest
    # frame. Only exact joint-ending capsules supported; no guessed FK.
    segments=[]
    for name,p in sorted(k['parts'].items()):
        ends=[]
        for q in ('a','b'):
            v=at(p['frame'])+finite(p[q],(3,),'part end');j=min(rest,key=lambda n:np.linalg.norm(rest[n]-v))
            need(np.linalg.norm(rest[j]-v)<=1e-4,'part endpoint not bound to native joint')
            ends.append(j)
        r=p['radius'];need(type(r) in (float,int) and 0<r<100,'invalid capsule radius')
        segments.append((*ends,float(r)+1e-4,name))
    need(segments,'missing actor capsule bounds');return set(J),segments
def actor_box(a,rig):
    names,seg=rig;J=a['joints'];need(set(J)==names,'native joint roster differs from registered skeleton')
    D={j:finite(v,(3,),'joint') for j,v in J.items()};P=np.array(list(D.values()))
    lo=P.min(0);hi=P.max(0)
    for a,b,r,_ in seg:
        lo=np.minimum(lo,np.minimum(D[a],D[b])-r);hi=np.maximum(hi,np.maximum(D[a],D[b])+r)
    return box(lo,hi),P
def plane_clear(Q,eye,P):
    """Every point of convex target box and eye strictly same side of
    infinite plane => no camera-to-target segment can cross finite polygon.
    This is a disjointness proof, not an opacity assumption or floor snap.
    """
    normal=np.cross(Q[1]-Q[0],Q[2]-Q[0]);n=float(np.linalg.norm(normal))
    if n<=EPS:return False
    normal/=n
    eye_d=float((eye-Q[0])@normal)
    d=(P-Q[0])@normal
    return (eye_d>EPS and np.min(d)>EPS) or (eye_d<-EPS and np.max(d)<-EPS)

def proof(M,P,w,h,eye,world,others,unmodelled):
    outside,q=envelope(M,P,w,h)
    if outside:return 'out',[]
    if q is None:return 'unknown',['camera-plane']
    xy,near,far=q;b=bounds(xy);blocked=[];maybe=list(unmodelled)
    for sa,planar,Q,out,t in world:
        if out or (planar and plane_clear(Q,eye,P)):continue
        if t is None:maybe.append(sa['id']);continue
        poly,zn,zf=t
        if zn>=far+EPS or not intersect(b,bounds(poly)):continue
        if planar and sa.get('opaque') is True and zf<near-EPS and polygon_contains(poly,b):blocked.append(sa['id'])
        else:maybe.append(sa['id'])
    for other,(out,t) in others.items():
        if out:continue
        if t is None or (t[1]<far+EPS and intersect(b,bounds(t[0]))):maybe.append(other)
    if blocked:return 'occluded',sorted(blocked)
    if maybe:return 'unknown',sorted(set(maybe))
    if np.all(b[0]>=0) and np.all(b[1]<=[w,h]):return 'visible',[]
    return 'unknown',['frustum-edge']

def derive(m,c,rig_bytes):
    clock=MotionClock.from_motion(m);need(m['basis']=='rh-yup-m' and c['basis']=='rh-yup-m' and c['format']=='camera-1','camera/motion format or basis')
    need(c['parents']['motion_sha256']==ACT.digest(m) and c['parents']['stage_sha256']==m['parents']['stage'],'camera not exact movement/stage')
    need(c['hz']==m['hz'] and c['samples_n']==clock.samples_n,'camera clock mismatch')
    w,h=c['width'],c['height'];need(type(w) is int and type(h) is int and 0<w<=16384 and 0<h<=16384,'camera size')
    mats={};start=0;ids=set()
    for s in c['shots']:
        sid=s['id'];a,b=s['i'];need(sid not in ids and type(a) is int and type(b) is int and a==start<b<=clock.terminal_i,'camera shot partition');ids.add(sid);rows=c['samples'][sid]
        need(len(rows)==b-a,'camera shot samples missing')
        for i,r in zip(range(a,b),rows):
            need(type(r['i']) is int and r['i']==i,'camera tick missing')
            M=finite(r['matrix'],(3,4),'camera projection');eye=finite(r['eye_m'],(3,),'camera eye');target=finite(r['target_m'],(3,),'camera target')
            f=r['horizontal_fov_deg'];need(type(f) in (float,int) and 1e-3<f<179,'invalid FOV')
            exact=np.asarray(_projection_from_rh(dict(eye=eye,look=target,fov=f,roll=0.,width=w,height=h))['matrix'])
            need(np.allclose(M,exact,rtol=0,atol=1e-7),'camera matrix contradicts projection inputs');mats[i]=(M,eye)
        start=b
    need(start==clock.terminal_i and set(c['samples'])==ids,'camera native coverage')
    cast=m['skeletons'];need(bool(cast) and set(cast)==set(m['presence']),'motion actor roster mismatch')
    wanted={r['sha256'] for r in cast.values()};need(set(rig_bytes)==wanted,'missing/unrelated skeleton bytes')
    rigs={}
    for hsh,raw in rig_bytes.items():
        need(W.sha(raw)==hsh,'wrong skeleton bytes');rigs[hsh]=skeleton(raw)
    objects={o['id']:o for o in m['objects']};need(len(objects)==len(m['objects']),'duplicate world object')
    for o in objects.values():
        need(type(o['static']) is bool and len(o['transforms'])==(1 if o['static'] else clock.samples_n),'object transform coverage')
        if not o['static'] and any('i' in r for r in o['transforms']):clock.require_ticks(o['transforms'])
    surface_ids=set();surfaces=[]
    for s in m['surfaces']:
        need(s['id'] not in surface_ids and s['object'] in objects,'surface identity');surface_ids.add(s['id'])
        P=finite(s['local'],(len(s['local']),3),'surface points');need(len(P)>=3,'surface needs polygon')
        # A polygon can only prove complete blocking if locally planar.
        n=np.cross(P[1]-P[0],P[2]-P[0]);mag=np.linalg.norm(n)
        planar=mag>EPS and np.max(np.abs((P-P[0])@n/mag))<EPS
        surfaces.append((s,P,planar))
    no_geometry=sorted(set(objects)-{s['object'] for s,_,_ in surfaces})
    tracks={a:[] for a in sorted(cast)}
    for i,row in enumerate(m['samples']):
        A=row['actors'];need(set(A)<=set(cast),'unregistered native actor')
        for a,r in m['presence'].items():
            expected=[x for x in r if x['i'][0]<=i<=x['i'][1]]
            need(len(expected)==1 and expected[0]['state'] in ('present','absent') and (expected[0]['state']=='present')==(a in A),'actor presence contradicts native motion')
        if i not in mats:
            for a in tracks:tracks[a].append(dict(i=i,state='unknown' if a in A else 'not_present',reason='terminal has no camera sample'))
            continue
        M,eye=mats[i];env={};parts={};jointpx={}
        for a,v in A.items():
            P,J=actor_box(v,rigs[cast[a]['sha256']]);env[a]=envelope(M,P,w,h);jointpx[a]=project(M,J);parts[a]=P
        world=[]
        for s,P,planar in surfaces:
            o=objects[s['object']];r=o['transforms'][0 if o['static'] else i]
            Q=P@rotation(r['q']).T+finite(r['p'],(3,),'object translation')
            world.append((s,planar,Q,*envelope(M,Q,w,h)))
        for a in tracks:
            evidence={}
            if a not in A:state,why='not_present','native lifecycle absent'
            else:
                others={k:v for k,v in env.items() if k!=a}
                state,causes=proof(M,parts[a],w,h,eye,world,others,no_geometry)
                evidence['envelope_state']=state;evidence['possible_or_blocking_ids']=causes
                if state=='out':why='entire registered capsule envelope outside native frustum'
                elif state=='occluded':why='registered opaque planar surface covers complete capsule proxy'
                elif state=='visible':why='complete envelope inside and no registered proxy occluder'
                else:
                    # Tight per-capsule boxes: a floor can cross a foot proxy
                    # while all torso/arm/head rays are provably above it.
                    # Never classify whole body visible from a subset. Partial
                    # denotes a proven visible subset with unresolved remainder.
                    J=A[a]['joints'];rig=rigs[cast[a]['sha256']]
                    counts={k:0 for k in ('out','occluded','visible','unknown')}
                    clear=[];unresolved=[]
                    for u,v,r,name in rig[1]:
                        lo=np.minimum(J[u],J[v])-r;hi=np.maximum(J[u],J[v])+r
                        status,_=proof(M,box(lo,hi),w,h,eye,world,others,no_geometry)
                        counts[status]+=1
                        if status=='visible':clear.append(name)
                        elif status=='unknown':unresolved.append(name)
                    evidence.update(capsule_counts=counts,clear_capsule_names=clear,unknown_capsule_names=unresolved)
                    if clear:
                        state='partial';why='proven in-frame unobstructed capsule subset; full body not established'
                    else:why='no clear capsule subset established; possible occlusion or frustum ambiguity'
            tracks[a].append(dict(i=i,state=state,reason=why,geometry=evidence))
    return dict(format=FORMAT,version=VERSION,source='native camera and registered capsule/world geometry only; no observed pixels, hair/cloth/FX or art visibility; partial means a proven visible capsule subset, remainder not established',motion_sha256=ACT.digest(m),camera_sha256=ACT.digest(c),skeleton_sha256=sorted(wanted),actors=tracks,diagnostic_only=True)

def build(E):
    def one(kind):
        ids=[i for i,v in E.items() if v['kind']==kind];need(len(ids)==1,'exact direct '+kind+' required');i=ids[0];return i,W.read_json(E,i,{kind})[0]
    mi,m=one('motion');ci,c=one('camera')
    need(any(W.ref_matches(r,mi,E) for r in E[ci]['parents'] if r['id']==mi),'camera missing exact direct movement parent')
    rigs={}
    for i,v in E.items():
        if v['kind']=='skeleton':
            _,raw=W.read_json(E,i,{'skeleton'});need(v['sha256'] not in rigs,'ambiguous skeleton ref');rigs[v['sha256']]=raw
    d=derive(m,c,rigs)
    return {'actor-visibility.json':W.canon(d)+b'\n'}

def gate(c):
    from world import state_gate as S
    from rendered import finding,on_record
    def f(rule,v,why,units,kind):
        return finding(rule,v,why,'exact native geometry replay, no observed pixels',entity='all',unit='sample',units=units,required=units,kind=kind,source='current direct native motion, camera and skeleton input bytes',checker=('world/visibility_worker.py',VERSION),artifact=on_record(c.m,c.id,c.file))
    try:
        m,snap=S.snapshot(c);r=snap[c.id][0];need(r['kind']=='actor-visibility','wrong witness kind')
        E={p['id']:dict(path=path,kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],draws=a.get('draws'),draft=bool(a.get('draft')),parents=a['parents']) for p in r['parents'] for a,path in [snap[p['id']]]}
        d=W.exact_json(build(E)['actor-visibility.json'],'replayed witness');need(W.canon(d)==W.canon(S.read(c.file)),'visibility witness differs from independent native replay')
        N=len(next(iter(d['actors'].values())));need(r.get('frames') in (None,[0,N-1]) and r.get('shot') in (None,'all'),'witness scope mismatch')
        need(S.snapshot(c)[1]==snap,'geometry provenance changed during replay')
        return [f('VIS-01','PASS','exact all native actor ticks and conservative geometry rederived',range(N),'measured'),f('VIS-02','NEEDS REVIEW','geometry is not observed pixels; ambiguity and unsampled terminal explicitly retained',range(N),'proxy')]
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError) as e:
        return [f('VIS-01','FAIL',str(e),[],'measured')]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--output',required=True);p.add_argument('--output-id');a=p.parse_args()
    try:
        path,h,E=W.snapshot(a.inputs);d=build(E);W.fresh(path,h,E)
        if a.output_id is not None:
            from studio import role_output as RO
            d={RO.scoped(a.output_id,k):v for k,v in d.items()}
        W.atomic_output(Path(a.output),d)
    except (ValueError,TypeError,KeyError,AttributeError,OSError,ArithmeticError) as e:print('REFUSED:',e);return 2
    return 0
if __name__=='__main__':raise SystemExit(main())

REGISTRY=[
    dict(id='VIS-01',family='world',purpose='exact conservative native frustum and registered world geometry replay, no fabricated actor visibility',applies_to=['character','frame'],inputs=['motion-3','camera-1','skeleton-1','actor-visibility-1'],unit='sample',tolerance='exact witness replay; 1e-7 numeric projection/geometry margin, 1e-4m capsule endpoint allowance',tolerance_source='world/visibility_worker.py',department='world',severity='blocking',controls=['visibility_worker:test_frustum','visibility_worker:test_registered_replay_forgery','visibility_worker:test_two_actual_generic_native_fixtures'],faults=['visibility_worker:test_stale_camera_or_roster','visibility_worker:test_registered_replay_forgery','visibility_worker:test_plane_disjoint_proof_and_star_rejection'],checker='world/visibility_worker.py'),
    dict(id='VIS-02',family='world',purpose='retain unknown or unverified geometric visibility and distinguish proxy from observed art',applies_to=['character','frame'],inputs=['motion-3','camera-1','skeleton-1','actor-visibility-1'],unit='sample',tolerance='no substituted pixel or artistic approval',tolerance_source='world/visibility_worker.py',department='world',severity='blocking',controls=['visibility_worker:test_opaque_moving_surface'],faults=['visibility_worker:test_registered_replay_forgery'],checker='world/visibility_worker.py'),
]
