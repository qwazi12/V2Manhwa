"""GUIDE PACK (guides-1): what an artist needs to draw a shot over the baked movement, and nothing they have to guess.
  python3 finish/guides.py PLAN.py BAKE.json VERSION OUT_DIR SHOT[,SHOT...] [--blender PATH]
For every film frame of each shot named, OUT_DIR gets, at 1280 x 720, through the shot's own camera:
  SHOT/view/NNNN.jpg            the whole frame in grey: set, people, effects (what the grey film shows)
  SHOT/plate/NNNN.jpg           the set alone
  SHOT/people/NNNN.jpg          everyone in the frame on white
  SHOT/ACTOR/NNNN.jpg           one actor alone on white (one folder per actor seen in the shot)
  SHOT/bg-guide.jpg             the set from one fixed wide camera that holds every frame's view of the backdrop
and guides.json: the sha256 and stated version of the movement file, its parent records (finish/parents.py), the plan's exact film
frames, and for every frame the camera, who is in the picture, each joint of each actor in pixels with its depth, the order of the
actors from the back, where one actor's limb is in front of an actor who is otherwise in front of them, and the window of the
backdrop guide that frame sees. NNNN is the film frame number: the same number the plan, the movement record and the exposure sheet use.
The pictures are made by Blender from the movement file (grey3d/render.py); the numbers are made here from the same file. `check` in
the manifest says how far the two agree. A guide is a diagnostic: it is never a drawing and never the film."""
if __name__=='__main__':
    raise SystemExit('RETIRED LEGACY MEDIA CLI: use the signed current studio route')
import sys,json,math,hashlib,subprocess,shutil,tempfile
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent; R=HERE.parent
for d in ('gates','grey3d','finish'):
    if str(R/d) not in sys.path: sys.path.insert(0,str(R/d))
import cam as CAM, planfile, timeline, parents
FORMAT='guides-1'; W,H=1280,720
POINTS=('head','neck','hip','Lsh','Rsh','Lelbow','Relbow','Lhand','Rhand','Lhip','Rhip','Lknee','Rknee','Lankle','Rankle')
LIMBS=(('Lsh','Lelbow','Lhand'),('Rsh','Relbow','Rhand'),('Lhip','Lknee','Lankle'),('Rhip','Rknee','Rankle'))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def proj(F,p):
    """a world point through the camera of a baked frame -> (x, y) in pixels and its depth in metres along the lens (None behind it)"""
    e,l=np.array(F['eye'],float),np.array(F['look'],float); xy,k=CAM.project(e,l,F['fov'],F.get('roll',0),np.array(p,float),W,H); d=l-e; z=float((np.array(p,float)-e)@(d/np.linalg.norm(d)))
    return (None if k<0 else [round(float(xy[0]),1),round(float(xy[1]),1)]),round(z,3)
def actor2d(F,a):
    J=F['J'][a]; out={}
    for k in POINTS:
        if k in J:
            xy,z=proj(F,J[k])
            if xy: out[k]=xy+[z]
    return out
def inside(P,pad=40): return any(-pad<=x<=W+pad and -pad<=y<=H+pad for x,y,_ in P.values())
def backdrop(F,places,default=12.0):
    """depth in metres, along the lens, of the first wall or building straight ahead of the camera (the plane the backdrop guide is fitted to)"""
    e,l=np.array(F['eye'],float),np.array(F['look'],float); d=(l-e)*[1,0,1]; n=np.linalg.norm(d)
    if n<1e-6: return default
    d=d/n; best=None
    for p in places:
        if p['kind']=='floor': continue
        x0,z0,x1,z1=p['foot']; ts=[]
        for ax,lo,hi in((0,x0,x1),(2,z0,z1)):
            if abs(d[ax])<1e-9:
                if not lo<=e[ax]<=hi: ts=None; break
                ts.append((-1e9,1e9))
            else: a,b=(lo-e[ax])/d[ax],(hi-e[ax])/d[ax]; ts.append((min(a,b),max(a,b)))
        if ts is None: continue
        t0,t1=max(t[0] for t in ts),min(t[1] for t in ts)
        if t1>=max(t0,.5): best=min(best,max(t0,.5)) if best else max(t0,.5)
    return round(float(best),3) if best else default
def window(Fg,F,Z):
    """the window of the wide guide picture that frame F sees, for a flat backdrop Z metres ahead of the guide camera: [x0, y0, x1, y1] in guide pixels"""
    e,l=np.array(Fg['eye'],float),np.array(Fg['look'],float); d=l-e; d/=np.linalg.norm(d); x=np.cross([0,1,0],d); x/=np.linalg.norm(x); y=np.cross(d,x); c=e+d*Z; A=[]; B=[]
    for u,v in((-3,-1.5),(3,-1.5),(3,2),(-3,2),(0,0)):
        p=c+x*u+y*v; g,_=proj(Fg,p); f,_=proj(F,p)
        if g and f: A.append(f); B.append(g)
    A,B=np.array(A),np.array(B); s=float(np.sum((A-A.mean(0))*(B-B.mean(0)))/np.sum((A-A.mean(0))**2)); t=B.mean(0)-s*A.mean(0)      # guide = s * frame + t
    return [round(float(t[0]),2),round(float(t[1]),2),round(float(t[0]+s*W),2),round(float(t[1]+s*H),2)]
def blender(exe,bake,args,log):
    raise RuntimeError('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
    with tempfile.TemporaryDirectory() as td:
        shutil.copyfile(bake,Path(td)/'bake.json'); p=subprocess.run([exe,'-b','--factory-startup','-P',str(R/'grey3d'/'render.py'),'--',*map(str,args)],cwd=td,capture_output=True,text=True)
    Path(log).write_text(p.stdout[-4000:]+p.stderr[-4000:])
    if p.returncode: raise SystemExit(f'Blender failed (exit {p.returncode}); see {log}')
class Blender:
    """the painter of the guide pictures. jobs: [{frame, who, out, plate}] one picture each (people on white, or the set alone); views: the whole grey frames a..b into a folder"""
    def __init__(s,exe,bake,logs): s.exe,s.bake,s.logs=exe,bake,Path(logs)
    def jobs(s,J,name):
        jp=s.logs/f'{name}.jobs.json'; jp.write_text(json.dumps(J)); blender(s.exe,s.bake,[s.logs/'_x',jp],s.logs/f'{name}.log'); jp.unlink()
    def views(s,folder,a,b,name): blender(s.exe,s.bake,[folder,a,b,1,'steady'],s.logs/f'{name}.log')
def build(plan_path,bake_path,version,out,shots,exe='blender',painter=None):
    raise RuntimeError('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
    out=Path(out)
    if out.exists() and any(out.iterdir()): raise SystemExit(f'{out} is not empty: a guide pack is never written over')
    out.mkdir(parents=True,exist_ok=True); P=planfile.load(str(plan_path)); G=timeline.ranges(P.SHOTS); B=json.loads(Path(bake_path).read_text()); FR=B['frames']; MR={r['shot']:r for r in parents.movement(plan_path,bake_path,version)}
    M=dict(format=FORMAT,canvas=[W,H],fps=24,movement=dict(sha256=sha(bake_path),version=version,frames=len(FR)),plan=dict(file=Path(plan_path).name,sha256=sha(plan_path)),heights_m=B.get('h',{}),shots=[],files={})
    people=[]; plates=[]
    for sid in shots:
        s=next((x for x in P.SHOTS if x['id']==sid),None)
        if s is None or sid not in MR: raise SystemExit(f'shot {sid}: not in the plan, or the movement file does not hold every frame of it')
        a,b=G[sid]; ns=list(range(a,b)); D=out/sid; seen=[]; rows=[]
        P2={n:{w:actor2d(FR[n],w) for w in FR[n]['J']} for n in ns}
        for n in ns:
            for w,p in P2[n].items():
                if p and inside(p) and w not in seen: seen.append(w)
        Fg=dict(FR[ns[0]]); e0,e1=np.array(FR[ns[0]]['eye'],float),np.array(FR[ns[-1]]['eye'],float); l0,l1=np.array(FR[ns[0]]['look'],float),np.array(FR[ns[-1]]['look'],float)
        Fg['eye']=list((e0+e1)/2); Fg['look']=list((l0+l1)/2); Fg['fov']=min(110,max(FR[n]['fov'] for n in ns)*1.45+8); Fg['roll']=0; Z=backdrop(Fg,B.get('places',[]))
        plates.append(dict(frame=Fg,who=[],out=str(D/'bg-guide.jpg'),plate=True))
        for n in ns:
            F=FR[n]; vis=[w for w in seen if P2[n].get(w) and inside(P2[n][w])]; order=sorted(vis,key=lambda w:-P2[n][w]['hip'][2] if 'hip' in P2[n][w] else 0); over=[]
            for w in vis:
                for o in vis:
                    if o==w or 'hip' not in P2[n][w] or 'hip' not in P2[n][o] or P2[n][w]['hip'][2]<=P2[n][o]['hip'][2]: continue      # w is behind o
                    ox=[q[0] for q in P2[n][o].values()]; oy=[q[1] for q in P2[n][o].values()]
                    for limb in LIMBS:
                        q=P2[n][w].get(limb[2]); m=P2[n][w].get(limb[1])
                        if q and q[2]<P2[n][o]['hip'][2]-.05 and min(ox)-20<=q[0]<=max(ox)+20 and min(oy)-20<=q[1]<=max(oy)+20: over.append(dict(actor=w,limb=limb[2][0]+(' arm' if 'hand' in limb[2] else ' leg'),in_front_of=o,by_m=round(P2[n][o]['hip'][2]-q[2],3)))
            files=dict(view=f'{sid}/view/{n:04d}.jpg',plate=f'{sid}/plate/{n:04d}.jpg',people=f'{sid}/people/{n:04d}.jpg',actors={w:f'{sid}/{w}/{n:04d}.jpg' for w in vis})
            people.append(dict(frame=F,who=vis,out=str(out/files['people']))); people+= [dict(frame=F,who=[w],out=str(out/f)) for w,f in files['actors'].items()]; plates.append(dict(frame=F,who=[],out=str(out/files['plate']),plate=True))
            rows.append(dict(n=n,k=n-a,t=round(F['t'],5),camera=dict(eye=F['eye'],look=F['look'],fov=F['fov'],roll=F.get('roll',0)),in_picture=vis,back_to_front=order,limb_in_front=over,joints_px={w:P2[n][w] for w in vis},bg_window=window(Fg,F,Z),files=files))
        ones=set(range(max(a,b-12),b)) if s.get('meet') else set(); draw=[n for n in ns if n in ones or (n-a)%2==0]
        M['shots'].append(dict(id=sid,timeline=[a,b-1],frames=b-a,t=list(s['t']),panel=s.get('panel'),beat=s.get('beat'),feel=s.get('feel'),size=s.get('size'),move=s.get('move'),compose=s.get('compose'),light=s.get('light'),focus=s.get('focus'),meet=s.get('meet'),contact=s.get('contact'),movement_record=MR[sid],actors=seen,
            bg=dict(guide=f'{sid}/bg-guide.jpg',guide_camera=dict(eye=Fg['eye'],look=Fg['look'],fov=round(Fg['fov'],3),roll=0),backdrop_depth_m=Z,note='each frame sees the window bg_window of this guide, fitted for a flat backdrop at backdrop_depth_m; nearer ground and objects slide more than that (parallax) and are not right in a single flat plate'),
            proposed_drawings=dict(note='a proposal, not a rule: on twos from the first frame of the shot, on ones through the last half second of a shot that ends in a catch. Every frame has a guide, so any frame can be drawn',frames=draw),frame_list=rows))
    (out/'logs').mkdir(); shutil.copyfile(bake_path,out/'movement.json'); painter=painter or Blender(exe,bake_path,out/'logs'); painter.jobs(people,'people'); painter.jobs(plates,'plates')
    for S_ in M['shots']:
        a,b=S_['timeline']; tmp=out/S_['id']/'view'; tmp.mkdir(parents=True,exist_ok=True); painter.views(tmp,a,b,f"view-{S_['id']}")
    miss=[]
    for S_ in M['shots']:
        for r in S_['frame_list']:
            for f in [r['files']['view'],r['files']['plate'],r['files']['people'],*r['files']['actors'].values()]:
                if (out/f).is_file(): M['files'][f]=sha(out/f)
                else: miss.append(f)
        M['files'][S_['bg']['guide']]=sha(out/S_['bg']['guide']) if (out/S_['bg']['guide']).is_file() else miss.append(S_['bg']['guide'])
    if miss: raise SystemExit(f'{len(miss)} guide picture(s) were not made, first: {miss[0]}')
    M['check']=agree(out,M); (out/'guides.json').write_text(json.dumps(M,indent=1)); return M
def agree(out,M,pad=14):
    """do the pictures and the numbers show the same thing? Every joint of every actor that falls inside the canvas must lie on, or within
    `pad` pixels of, that actor's own figure in the picture of that actor alone. -> verdict, pictures compared, joints compared, the worst miss"""
    import cv2
    worst=dict(px=0.0); nj=0; npic=0; bad=[]
    for S_ in M['shots']:
        for r in S_['frame_list']:
            for w,f in r['files']['actors'].items():
                a=cv2.imread(str(out/f))
                if a is None: bad.append(f); continue
                m=(a.min(axis=2)<235).astype('uint8'); npic+=1
                if not m.any():      # nothing of this actor is in the canvas: right only if none of their joints is in it either (they were listed because they are within a few pixels of the edge)
                    if any(0<=x<W and 0<=y<H for x,y,z in r['joints_px'][w].values()): bad.append(f)
                    continue
                d=cv2.distanceTransform(1-m,cv2.DIST_L2,3)
                for k,(x,y,z) in r['joints_px'][w].items():
                    if 0<=x<W and 0<=y<H:
                        nj+=1; v=float(d[int(y),int(x)])
                        if v>worst['px']: worst=dict(px=round(v,1),frame=r['n'],actor=w,joint=k)
    return dict(rule='GDE-01',verdict='FAIL' if bad or worst['px']>pad or not nj else 'PASS',expected=f'every joint in the canvas lies within {pad} pixels of its actor in that actor\'s own picture',pictures=npic,joints=nj,worst=worst,unreadable_or_empty=bad[:10])
if __name__=='__main__':
    A=sys.argv[1:]; exe='blender'
    if '--blender' in A: i=A.index('--blender'); exe=A[i+1]; del A[i:i+2]
    if len(A)!=5: print(__doc__.split('\n')[1]); sys.exit(2)
    if not shutil.which(exe): print(f'{exe} was not found: the guide pictures are made by Blender'); sys.exit(2)
    M=build(A[0],A[1],A[2],A[3],A[4].split(',')); print(f"GDE-01 {M['check']['verdict']}: {M['check']['joints']} joints in {M['check']['pictures']} pictures, worst miss {M['check']['worst']}"); print(f"guide pack: {len(M['files'])} pictures for shots {', '.join(s['id'] for s in M['shots'])} ({sum(s['frames'] for s in M['shots'])} film frames), movement {M['movement']['sha256'][:12]} version {M['movement']['version']}")
    sys.exit(0 if M['check']['verdict']=='PASS' else 1)
