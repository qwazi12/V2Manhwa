"""LAYER PLAN: what must be seen on every output frame, part by part (picture-plan-2). The expected side of the picture gate.

  python3 finish/layerplan.py build MOTION.json CAMERA.json XSHEET.json OUT.json WIDTH HEIGHT SKELETON.json [SKELETON.json ...]
  python3 finish/layerplan.py check PLAN.json MOTION.json CAMERA.json XSHEET.json SKELETON.json [...]     exit 0 PASS, 1 FAIL, 3 NEEDS REVIEW, 2 refused

Everything here is derived from files on record and from nothing else: the movement (motion-3), the camera (camera-1), the skeleton files the
movement names (skeleton-1: their part lists) and the exposure sheet (xsheet-2: which drawing is on screen). No visibility is typed in.
For every output frame of every rate, every part of every person present gets: actor, side, part, layer id, depth, place in the depth
order, and its expected state worked out by drawing every part and every static surface into a depth picture at that frame's camera:
  visible     at most VISIBLE of it is covered or outside the picture
  partial     more than that, and still seen
  occluded    at least HIDDEN of what is in the picture lies behind nearer parts, each NAMED with the share it covers
  out         at most OUT of it is inside the picture
A person on a held drawing is placed where the drawing was drawn (the sheet says for which sample), seen by the camera of the frame.

OUTPUT   picture-plan-2 as gates/rendered.py reads it (motion, camera, fps, size, shots, actors, set, effects, drawings, holds), and besides:
           skeletons:{actor:{sha256}}, xsheet:{sha256},
           layers:[{id, kind:"background|shadow|part|set|effects", actor?, part?, side?}]      bottom to top by kind; one layer per part
           surfaces:[ids]      static surfaces drawn as occluders; one that hides somebody on some frame is also listed in `set`
           expected:{"24":[{n, i, shot, parts:[{id, actor, name, side, layer, state, depth:[near,far], order, drawn_i, inside, covered, occluded_by:[{id, share}]}]}]}
         order: 0 is the farthest. Colours are not known here (they come from the approved design pack); a part has `colours` only when given.
NOT DERIVED HERE: effects (none are on record in motion-3), moving objects' surfaces, hair and cloth. They are listed in `not_planned`.

RULES (check)
  LP-01 the plan is readable and bound to this movement, camera, sheet and these skeletons
  LP-02 every part of every person present is in every frame of every rate, and nobody else
  LP-03 state, order and occluders are what the geometry gives: nothing is declared"""
import sys,json,math
from fractions import Fraction
from pathlib import Path
import numpy as np, cv2
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
for _d in('gates','grey3d','finish'):
    if str(ROOT/_d) not in sys.path: sys.path.insert(0,str(ROOT/_d))
from rendered import finding as _finding,sha,Bad,stamp_all,parent,on_record,digest
from motion3_clock import ClockError
import xsheet as XS

VERSION=RULES='lp-2.2'; FORMAT='picture-plan-2'
TOL=dict(visible=.25,hidden=.90,out=.10,     # shares of a part, as in gates/rendered.py TOL (visible_claim, hidden, out)
         names=.02,                          # an occluder is named when it covers at least this share
         side=480,                           # the depth picture is worked out at most this many pixels wide or high
         rest=1e-4)                          # metres: a part end is a joint when it lies this near to it at rest
KINDS=('background','shadow','set','part','effects')

# ================================================================ parts from the skeleton
def parts_of(actor,skel):
    """the skeleton's part list as picture-plan-2 parts: each a bone between two joints, found from the rest pose"""
    if not isinstance(skel,dict) or skel.get('format')!='skeleton-1' or not skel.get('parts'): raise Bad(f'the skeleton of {actor} is not a skeleton-1 file with a part list')
    J={j['name']:j for j in skel['joints']}; rest={}
    def at(j):
        if j not in rest: rest[j]=np.array(J[j]['offset'],float)+(at(J[j]['parent']) if J[j].get('parent') else 0)
        return rest[j]
    out=[]
    for name,p in sorted(skel['parts'].items()):
        ends=[]
        for e in ('a','b'):
            w=at(p['frame'])+np.array(p[e],float); j=min(J,key=lambda j:np.linalg.norm(at(j)-w))
            if np.linalg.norm(at(j)-w)>TOL['rest']: raise Bad(f'part {name} of {actor} does not end on a joint (end {e}); picture-plan-2 places a part by two joints')
            ends.append(j)
        out.append(dict(id=f'{actor}.{name}',name=name,side=name[0] if name[0] in 'LR' and name[1:2].islower() else 'C',bone=ends,width=round(2*float(p['radius']),6)))
    return out
def quat(q): w,x,y,z=q; return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
def surfaces_of(motion):
    """static surfaces in the world: [(id, points)]. A surface on a moving object is not planned here."""
    O={o['id']:o for o in motion.get('objects',[])}; out=[]; moving=[]
    for s in motion.get('surfaces',[]):
        o=O.get(s.get('object')); T=(o or {}).get('transforms'); T=[T] if isinstance(T,dict) else T or []
        if o is None or not o.get('static') or len(T)!=1: moving.append(s['id']); continue
        R=quat(T[0].get('q',[1,0,0,0])); out.append((s['id'],[(R@np.array(p,float)+np.array(T[0].get('p',[0,0,0]),float)).tolist() for p in s['local']]))
    return out,moving

# ================================================================ the depth picture of one frame
def _see(M,p): q=M@np.append(np.array(p,float),1); return q[0]/q[2],q[1]/q[2],q[2]
def _capsule(M,a,b,width,w,h,k):
    """(mask, depth of every pixel, full area in pixels) of a bone seen by camera M, on a picture k times smaller"""
    (ax,ay,az),(bx,by,bz)=_see(M,a),_see(M,b)
    if az<=.05 or bz<=.05: return None
    f=float(np.sqrt(np.linalg.norm(np.cross(M[0,:3],M[2,:3]))*np.linalg.norm(np.cross(M[1,:3],M[2,:3]))))*k; A=np.array([ax,ay])*k; B=np.array([bx,by])*k; r=max(width*f*(1/az+1/bz)/4,.5)
    full=np.linalg.norm(B-A)*2*r+math.pi*r*r; x0,x1=int(max(0,min(A[0],B[0])-r-1)),int(min(w,max(A[0],B[0])+r+2)); y0,y1=int(max(0,min(A[1],B[1])-r-1)),int(min(h,max(A[1],B[1])+r+2))
    m=np.zeros((h,w),bool); z=np.full((h,w),np.inf)
    if x1>x0 and y1>y0:
        yy,xx=np.mgrid[y0:y1,x0:x1]+.5; d=B-A; u=np.clip(((xx-A[0])*d[0]+(yy-A[1])*d[1])/max(d@d,1e-9),0,1); near=np.hypot(xx-A[0]-u*d[0],yy-A[1]-u*d[1])<=r
        m[y0:y1,x0:x1]=near; z[y0:y1,x0:x1]=np.where(near,az+(bz-az)*u,np.inf)
    return m,z,full,(min(az,bz),max(az,bz))
def _polygon(M,points,w,h,k):
    Q=[_see(M,p) for p in points]
    if any(q[2]<=.05 for q in Q): return None                    # it passes behind the camera: not drawn as an occluder (clipping is not built)
    P=np.array([[q[0]*k,q[1]*k] for q in Q]); m=np.zeros((h,w),np.uint8); cv2.fillPoly(m,[np.round(P*16).astype(np.int32)],1,cv2.LINE_8,4); m=m>0
    c,*_=np.linalg.lstsq(np.column_stack([P,np.ones(len(P))]),np.array([1/q[2] for q in Q]),rcond=None); yy,xx=np.mgrid[0:h,0:w]+.5      # 1 / depth is a plane on the picture
    z=np.where(m,1/np.maximum(c[0]*xx+c[1]*yy+c[2],1e-6),np.inf); return m,z,float(cv2.contourArea(np.float32(P))),(min(q[2] for q in Q),max(q[2] for q in Q))
def proven_camera_outside(M,a,b,width,W,H):
    """Conservative continuous projected capsule bound, not a rounded share.
    Bound every point in the finite segment swept by its metric radius via
    independent numerator/depth intervals. If even this superset intersects
    the canvas/near plane, a transparent cel cannot be inferred.
    """
    M=np.asarray(M,float);A=np.asarray(a,float);B=np.asarray(b,float);r=float(width)/2
    if M.shape!=(3,4) or A.shape!=(3,) or B.shape!=(3,) or not np.isfinite(M).all() or not np.isfinite([*A,*B,r]).all() or r<=0:return None
    q=np.stack([M@np.r_[A,1.],M@np.r_[B,1.]]);delta=r*np.linalg.norm(M[:,:3],axis=1)
    lo=q.min(0)-delta;hi=q.max(0)+delta
    if hi[2]<.05:return dict(method='finite-capsule-behind-near-plane-1',depth_m=[float(lo[2]),float(hi[2])],near_m=.05)
    if lo[2]<=.05:return None
    box=[]
    for n in (0,1):
        v=[float(x/z) for x in (lo[n],hi[n]) for z in (lo[2],hi[2])];box.append([min(v),max(v)])
    if box[0][1]<0 or box[0][0]>W or box[1][1]<0 or box[1][0]>H:
        return dict(method='finite-capsule-projection-bound-1',depth_m=[float(lo[2]),float(hi[2])],bounds_px=box,canvas=[W,H])
    return None

def frame_parts(P,M,cam,J,drawn,surf):
    """the expected parts of one frame. J: {actor: {joint: xyz}} of the people present, each at the sample their drawing was drawn for"""
    W,H=P['size']; k=min(1.,TOL['side']/max(W,H)); w,h=max(1,round(W*k)),max(1,round(H*k)); G={}; rows=[]
    for a,A in P['actors'].items():
        if a not in J: continue
        for p in A['parts']:
            lost=[j for j in p['bone'] if j not in J[a]]
            if lost: raise Bad(f"the movement has no position for {', '.join(lost)} of {a}, which part {p['id']} needs")
            G[p['id']]=(a,p,_capsule(cam,J[a][p['bone'][0]],J[a][p['bone'][1]],p['width'],w,h,k))
    for i,pts in surf: G[i]=('set',dict(id=i,name=i,side='C'),_polygon(cam,pts,w,h,k))
    live={i:g for i,(_,_,g) in G.items() if g is not None}; ids=list(live); Z=np.stack([live[i][1] for i in ids]) if ids else np.zeros((0,h,w)); top=Z.argmin(0) if ids else None
    order={i:n for n,i in enumerate(sorted(live,key=lambda i:-sum(live[i][3])/2))}
    for i,(a,p,g) in G.items():
        if a=='set': continue
        row=dict(id=i,actor=a,name=p['name'],side=p['side'],layer=i,drawn_i=drawn[a])
        outside=proven_camera_outside(cam,J[a][p['bone'][0]],J[a][p['bone'][1]],p['width'],W,H)
        if g is None:
            if outside is None:raise Bad('part intersects or approaches the unimplemented near-plane clipping scope: '+i)
            rows.append(dict(row,state='out',depth=None,order=None,inside=0.,covered=0.,occluded_by=[],out_geometry=outside)); continue
        m,z,full,depth=g; n=int(m.sum()); inside=min(1.,n/max(full,1e-9)); seen=m&(top==ids.index(i)); cov=1-seen.sum()/n if n else 0.
        by=sorted(((ids[j],float(c)/n) for j,c in zip(*np.unique(top[m&~seen],return_counts=True))),key=lambda x:-x[1]) if n else []
        state='out' if outside is not None and n==0 else 'occluded' if cov>=TOL['hidden'] else 'partial' if cov>TOL['visible'] or 1-inside>TOL['visible'] else 'visible'
        # Even a subpixel/rounded-zero sliver is a conservative paint scope
        # unless its entire continuous finite capsule was proved outside.
        rows.append(dict(row,state=state,depth=[round(depth[0],4),round(depth[1],4)],order=order[i],inside=round(inside,3),covered=round(float(cov),3),occluded_by=[dict(id=o,share=round(s,3)) for o,s in by if s>=TOL['names']],**({'out_geometry':outside} if state=='out' else {})))
    return rows

# ================================================================ build
def build(motion,camera,sheet,skeletons,size,*,hashes=None,palette=None):
    """-> picture-plan-2. skeletons: {actor: skeleton-1}. hashes: sha256 of the motion, camera, xsheet files and {actor: sha256} of the skeletons."""
    try: return _build(motion,camera,sheet,skeletons,size,hashes or {},palette or {})
    except ClockError as x: raise Bad(f'the clock refuses: {x}')
def _build(motion,camera,sheet,skeletons,size,h,palette):
    M=XS.Motion(motion)
    if not isinstance(camera,dict) or camera.get('format')!='camera-1': raise Bad('the camera is not in the format camera-1')
    if not isinstance(sheet,dict) or sheet.get('format')!=XS.FORMAT: raise Bad('the exposure sheet is not in the format xsheet-2')
    if h.get('motion') and sheet['motion'].get('sha256')!=h['motion']: raise Bad('the exposure sheet was made for another movement file')
    if sorted(skeletons)!=M.actors: raise Bad(f'skeletons were given for {sorted(skeletons)}; the movement has {M.actors}')
    for a in M.actors:
        want=motion['skeletons'][a].get('sha256')
        if h.get('skeletons') and h['skeletons'].get(a)!=want: raise Bad(f'the skeleton file given for {a} is not the one the movement names')
    W,H=size
    if not all(type(v) is int and 16<=v<=16384 for v in (W,H)): raise Bad('the picture size is two whole numbers of pixels')
    actors={a:dict(parts=[dict(p,**({'colours':palette[p['id']]} if p['id'] in palette else {})) for p in parts_of(a,skeletons[a])]) for a in M.actors}; surf,moving=surfaces_of(motion)
    cam={(q,c['i']):np.array(c['matrix'],float) for q,C in camera['samples'].items() for c in C}
    if len(cam)!=sum(len(C) for C in camera['samples'].values()):raise Bad('duplicate camera native tick')
    for m in cam.values():
        if m.shape!=(3,4) or not np.isfinite(m).all() or np.linalg.det(m[:,:3])<=0: raise Bad('a camera matrix is not a finite, right-handed 3 x 4 matrix')
    P=dict(format=FORMAT,version=VERSION,motion=dict(sha256=h.get('motion')),camera=dict(sha256=h.get('camera')),xsheet=dict(sha256=h.get('xsheet')),skeletons={a:dict(sha256=motion['skeletons'][a].get('sha256')) for a in M.actors},
           fps=[R['fps'] for R in sheet['rates'].values()],size=[W,H],shots=sheet['shots'],actors=actors,set=[],effects=[],
           drawings={a:[d['i'] for d in D] for a,D in sheet['drawings'].items()},holds=[dict(actor=x['actor'],i=x['i'],reason=x['reason']) for x in sheet['holds'] if x['kind']=='still'],
           surfaces=[i for i,_ in surf],not_planned=dict(effects='no effect is on record in motion-3',moving_surfaces=moving,hair_and_cloth='not built'),expected={})
    by={d['id']:d['i'] for D in sheet['drawings'].values() for d in D}; hides=set(); S=motion['samples']; cache={}
    for r,R in sheet['rates'].items():
        rows=[]
        for f in R['frames']:
            if (f['shot'],f['i']) not in cam: raise Bad(f"the camera of shot {f['shot']} is not given at sample {f['i']} (frame {f['n']} at {r} a second)")
            drawn={a:by[d] for a,d in f['show'].items() if d is not None}; key=(f['shot'],f['i'],tuple(sorted(drawn.items())))
            if key not in cache: cache[key]=frame_parts(P,M,cam[f['shot'],f['i']],{a:S[i]['actors'][a]['joints'] for a,i in drawn.items()},drawn,surf)
            rows.append(dict(n=f['n'],i=f['i'],shot=f['shot'],parts=cache[key])); hides|={o['id'] for p in cache[key] for o in p['occluded_by'] if o['id'] in P['surfaces']}
        P['expected'][r]=rows
    P['set']=[dict(id=i,points=pts,**({'colours':palette[i]} if i in palette else {})) for i,pts in surf if i in hides]
    P['layers']=[dict(id='background',kind='background')]+[dict(id=f'shadow.{a}',kind='shadow',actor=a) for a in M.actors]+[dict(id=s['id'],kind='set') for s in P['set']]+[dict(id=p['id'],kind='part',actor=a,part=p['name'],side=p['side']) for a,A in actors.items() for p in A['parts']]+[dict(id='effects',kind='effects')]
    return P

# ================================================================ check
WHAT={'LP-01':'a readable plan, bound to this movement, camera, sheet and these skeletons','LP-02':'every part of every person present, in every frame of every rate','LP-03':'state, order and occluders as the geometry gives them'}
def check(plan,motion,camera,sheet,skeletons,hashes=None,artifact=None):
    """findings. The plan is worked out again from the files given and every line of it is compared; a state that was typed in does not survive."""
    art=artifact or ('pictureplan',''); h=hashes or {}
    def f(rule,v,o,ent='film',units=(),unit='plan',fault='',at='',**k): return _finding(rule,v,o,WHAT[rule],entity=ent,units=units or ['plan'],unit=unit,source='the layer plan against movement, camera, skeletons and exposure sheet',checker=('finish/layerplan.py',VERSION),artifact=art,fault=fault,at=at or fault,**k)
    try:
        if not isinstance(plan,dict) or plan.get('format')!=FORMAT: return [f('LP-01','FAIL','the plan is not in the format picture-plan-2',fault='format')]
        F=[]
        for k in('motion','camera','xsheet'):
            if not h.get(k) or not (plan.get(k) or {}).get('sha256'): F.append(f('LP-01','NEEDS REVIEW',f'the plan is not tied to a {k} file by its hash',kind='declared',fault='unbound',at=k))
            elif plan[k]['sha256']!=h[k]: F.append(f('LP-01','FAIL',f'the plan was made for another {k} file',fault='stale-'+k,at=k))
        W=build(motion,camera,sheet,skeletons,tuple(plan['size']),hashes=h,palette={p['id']:p['colours'] for A in plan['actors'].values() for p in A['parts'] if 'colours' in p})
        for k in('version','skeletons','fps','shots','actors','drawings','holds','layers','surfaces','effects','not_planned'):
            if plan.get(k)!=W[k]: F.append(f('LP-01','FAIL',f'the {k} of the plan are not what the files on record give',fault='not-derived',at=k))
        if [{k:v for k,v in r.items() if k!='colours'} for r in plan.get('set',[])]!=[{k:v for k,v in r.items() if k!='colours'} for r in W['set']]: F.append(f('LP-01','FAIL','the set pieces of the plan are not the surfaces that hide somebody',fault='not-derived',at='set'))
        if any(x['verdict']=='FAIL' for x in F): return stamp_all(F,art)
        if not F: F.append(f('LP-01','PASS',f"{sum(len(A['parts']) for A in W['actors'].values())} parts of {len(W['actors'])} actors, {len(W['layers'])} layers",units=[l['id'] for l in W['layers']],unit='layers'))
        if set(plan.get('expected',{}))!=set(W['expected']):F.append(f('LP-02','FAIL','missing or foreign expected export rates',fault='rates'))
        for r,rows in W['expected'].items():
            got=plan.get('expected',{}).get(r); bad2=bad3=0
            if not isinstance(got,list) or [(x.get('n'),x.get('i'),x.get('shot')) for x in got]!=[(x['n'],x['i'],x['shot']) for x in rows]: F.append(f('LP-02','FAIL',f'the frames listed at {r} a second are not the frames of the exposure sheet','film',[r],'rates','frames',r)); continue
            for x,y in zip(got,rows):
                A={p.get('id'):p for p in x.get('parts',[])}; B={p['id']:p for p in y['parts']}
                if len(A)!=len(x.get('parts',[])):bad2+=1;F.append(f('LP-02','FAIL','duplicate part IDs in frame','film',[x['n']],'frames','duplicate-parts',f"{r}:{x['n']}"))
                for i in sorted(set(A)^set(B)): bad2+=1; F.append(f('LP-02','FAIL',f"frame {x['n']} at {r}: {i} is {'listed and not expected' if i in A else 'expected and not listed'}",i,[x['n']],'frames','parts',f"{r}:{x['n']}:{i}"))
                for i in sorted(set(A)&set(B)):
                    d=[k for k in sorted(set(A[i])|set(B[i])) if k not in A[i] or k not in B[i] or A[i][k]!=B[i][k]]
                    if d: bad3+=1; F.append(f('LP-03','FAIL',f"frame {x['n']} at {r}: the plan says {', '.join(f'{k} {A[i].get(k)!r}' for k in d)}; the geometry gives {', '.join(f'{k} {B[i][k]!r}' for k in d)}",i,[x['n']],'frames','declared',f"{r}:{x['n']}:{i}"))
            n=[x['n'] for x in rows]
            if not bad2: F.append(f('LP-02','PASS',f'{len(n)} frames at {r}: every part of everybody present',units=n,unit='frames',at=r))
            if not bad3: F.append(f('LP-03','PASS',f'{len(n)} frames at {r}: every state, order and occluder is the geometry\'s',units=n,unit='frames',at=r))
        return stamp_all(F,art)
    except (Bad,ClockError,KeyError,TypeError,IndexError,AttributeError,ValueError) as x: return [f('LP-01','FAIL',f'the check could not be carried out: {type(x).__name__}: {x}',fault='input')]
def gate(c):
    """for studio/gateset.py: the picture-plan-2 file c.file against the movement, camera, sheet and skeletons ON RECORD as its inputs"""
    me=on_record(c.m,c.id,c.file)
    try:
        (mp,M),(cp,C),(xp,X)=(parent(c,k) for k in('motion-3','camera-1','xsheet-2')); A=c.m.d['artifacts']; SK={}; sh={}
        for p in A[c.id]['parents']:
            q=c.m.file(p['id'])
            try: d=json.loads(q.read_text()) if q.suffix=='.json' else None
            except ValueError: d=None
            if isinstance(d,dict) and d.get('format')=='skeleton-1':
                for a,s in M.get('skeletons',{}).items():
                    if s.get('sha256')==sha(q): SK[a]=d; sh[a]=sha(q)
    except Bad as x: return [_finding('LP-01','FAIL',str(x),WHAT['LP-01'],entity='film',units=['plan'],unit='plan',artifact=me,checker=('finish/layerplan.py',VERSION),fault='input',at='input')]
    return check(json.loads(Path(c.file).read_text()),M,C,X,SK,dict(motion=sha(mp),camera=sha(cp),xsheet=sha(xp),skeletons=sh),me)

def _r(id,unit,controls,faults): return dict(id=id,family='picture',purpose=WHAT[id],applies_to=['body-part','frame','layer'],inputs=['picture-plan-2','motion-3','camera-1','xsheet-2','skeleton-1'],unit=unit,tolerance=TOL,tolerance_source='finish/layerplan.py TOL, the shares of gates/rendered.py',department='layout',severity='blocking',controls=['f8:'+x for x in controls],faults=['f8:'+x for x in faults],checker='finish/layerplan.py')
REGISTRY=[_r('LP-01','plan',['LP-OK'],['LP-STALE-CAMERA','LP-EXTRA-LAYER']),_r('LP-02','frames',['LP-OK'],['LP-MISSING-PART']),_r('LP-03','frames',['LP-OK','LP-GEOMETRY'],['LP-DECLARED','LP-SIDE'])]

if __name__=='__main__':
    a=sys.argv[1:]; rd=lambda p:json.loads(Path(p).read_text())
    def files(mo,sk):
        M=rd(mo); by={sha(p):p for p in sk}; S={x:rd(by[s['sha256']]) for x,s in M.get('skeletons',{}).items() if s.get('sha256') in by}; return M,S,{x:M['skeletons'][x]['sha256'] for x in S}
    try:
        if a[:1]==['build'] and len(a)>=8:
            M,S,sh=files(a[1],a[7:]); P=build(M,rd(a[2]),rd(a[3]),S,(int(a[5]),int(a[6])),hashes=dict(motion=sha(a[1]),camera=sha(a[2]),xsheet=sha(a[3]),skeletons=sh)); Path(a[4]).write_text(json.dumps(P)); print(f"{len(P['layers'])} layers, {sum(len(v) for v in P['expected'].values())} frames")
        elif a[:1]==['check'] and len(a)>=6:
            M,S,sh=files(a[2],a[5:]); F=check(rd(a[1]),M,rd(a[3]),rd(a[4]),S,dict(motion=sha(a[2]),camera=sha(a[3]),xsheet=sha(a[4]),skeletons=sh)); [print(x['verdict'],x['rule'],x['observed']) for x in F if x['verdict']!='PASS']; v=XS.verdict(F); print(v); sys.exit(dict(PASS=0,FAIL=1).get(v,3))
        else: print(__doc__.split('\n\n')[0]); sys.exit(2)
    except (Bad,ClockError) as x: print('REFUSED:',x); sys.exit(2)
