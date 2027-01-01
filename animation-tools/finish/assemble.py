"""ASSEMBLE shots from drawings: guide pack + drawings + records -> exposure sheet, layer stack, exported frames, video, contact sheet.
  python3 finish/assemble.py PLAN.py BAKE.json VERSION GUIDES_DIR DRAWINGS_DIR DESIGNS.json OUT_DIR SHOT[,SHOT...] [--diagnostic]
A shot with any FAIL is not exported and no video is made. --diagnostic exports it all the same so the fault can be seen: every frame of a failed
shot then carries a red BLOCKED bar, the video is named blocked-diagnostic.mp4, and the verdict stays FAIL.
DRAWINGS_DIR follows the layer contract of the guide pack: SHOT/LAYER/LAYER-NNNN.png (NNNN the film frame the drawing is first shown on),
LAYER an actor, ACTOR-injury, ACTOR-over or fx; and SHOT/bg/bg.png, one plate painted over the pack's bg-guide. DESIGNS.json is a parents-1
file of design records (finish/parents.py). The movement records are made here from PLAN and BAKE, never taken from the pack or a sheet.
Nothing is decided by hand: which frames a layer is on comes from the guides, its motion class from the speed of the baked joints, where a
held drawing sits on a frame the camera has moved from the two cameras. Every gate runs and is reported; a missing drawing is a FAIL.
  ASM-01 pinned     the guide pack was made from this movement file (or from one whose frames of this shot are the same) and this plan,
                    for these film frames, and its pictures are unchanged
  ASM-02 presence   every layer has a drawing from the first frame the guides show it; no file is left unused or unrecognised
  ASM-03 order      two actors whose pictures overlap keep the same order from the back through the shot (one layer order per shot)
  ASM-05 background a painted plate was given (without one the grey set of the guides stands in, for a person to see)
  ASM-06 depth      the plate is laid on the set and seen from each frame's camera (backdrop.py): a ground anchor and a wall anchor sit where the
                    camera sees them, early and late. One flat crop (--flat-bg, a draft fallback) is refused where the ground would visibly slide
  ASM-07 paint      how much of a frame the plate has no paint for (hidden from the guide camera, or outside the plate)
  ASM-08 lineage    every layer was drawn over this guide pack, or over an earlier one (--earlier) in which its own actors and the camera of the shot
                    are unchanged; a layer whose actor has changed is STALE and fails, and nobody else's layer falls with it
  ASM-09 props      the world-prop layer (SHOT/props/) names the loose things it draws and has paint where the camera sees each of them
  ASM-10 alive      a conscious actor in the picture (plan STATES) is not one held drawing for more than ALIVE_HOLD frames
  VID-01 video      the video has exactly the exported frames, each decoded frame is its exported frame within MAX_VIDEO_ERR, and is nearer
                    to it than to the frame before or after (so the frames are in order)
Exit 0 PASS, 3 a person must look, 1 FAIL, 2 wrong use."""
if __name__=='__main__':
    raise SystemExit('RETIRED LEGACY MEDIA CLI: use the signed current studio route')
import sys,json,math,hashlib,shutil,subprocess,time,resource,re
from pathlib import Path
import numpy as np, cv2
HERE=Path(__file__).resolve().parent; R=HERE.parent
for d in ('gates','grey3d','finish'):
    if str(R/d) not in sys.path: sys.path.insert(0,str(R/d))
import planfile,timeline,parents,exposure as EX,layers as LY,guides as GD,backdrop as BK,cam as CAM,world_actors as WA
RULES='asm-5'
STILL=0.05                                  # metres a second: below this for every joint, on a frame, the actor is not moving (a hold, with the measured reason)
HIP_RUN,HIP_WALK,JOINT_WALK=2.2,0.4,1.0     # metres a second, diagnostic defaults: the hips travel at a run / a walk; below a walk, the fastest joint still acts (walk) or barely moves (dialogue)
MAX_VIDEO_ERR=2.5                          # mean difference a channel (of 255) allowed between an exported frame and the same frame decoded from the video
ORDER_MIN=1.0                              # two neighbouring exported frames that differ by less than this (mean of 255) are too alike for the order check
CRF=12
BG_SS=2                                     # the background is projected at this many times the canvas and reduced, so far ground does not shimmer
ANCHOR_MAX=1.5                              # pixels: the built background must show a ground anchor and a wall anchor this near to where the frame's camera sees them
SLIDE_MAX=1.5                               # pixels: one flat crop is refused when it would let the ground slide this far under the actors over the shot
HAIR_SEEN=0.5                               # pixels: a hair guide that moved less than this is not a change anyone can see or draw
HAIR_ONLY='only the hair guide differs'       # a layer drawn over an earlier pack whose actor's body and camera are the same and whose hair guide has moved: for a person, with the distance
ALIVE_HOLD=24                               # frames: a conscious actor in the picture is not one held drawing for longer than this (plan STATES; gates/world_actors.py)
PROP_NEAR=10                                # pixels, added to a loose thing's own size on screen: paint this near to where the camera sees it counts as that thing
PROP_FOUND=0.8                              # share of the loose things in view that must have paint where the camera sees them
SHEET_COLS,SHEET_ROWS=8,6                   # the sheet of every decoded frame: frames a page
SUPPORT_R=14                                # pixels round an ankle: the plate must have paint of its own there (what an actor stands on is not guessed from the nearest paint)
NO_PAINT_MAX=0.005                          # share of a frame the plate may have no paint for (hidden in the guide, or outside it) before a person must look
def rec(rule,verdict,shot,frames,expected,observed): return dict(rule=rule,verdict=verdict,shot=shot,frames=frames,expected=expected,observed=observed)
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def runs(flags):
    out=[]
    for n,f in enumerate(flags):
        if f and out and out[-1][1]==n-1: out[-1][1]=n
        elif f: out.append([n,n])
    return out
def speed_class(FR,actor,a,k0,k1):
    """the motion class of an actor over shot frames k0..k1, from the baked joints: -> (class, hip metres a second, fastest joint metres a second), 90th centile"""
    hip=[]; top=[]
    for n in range(max(1,a+k0),a+k1+1):                             # the move into each frame of the span, the first included
        J0,J1=FR[n-1]['J'].get(actor),FR[n]['J'].get(actor)
        if not J0 or not J1: continue
        d=[float(np.linalg.norm(np.array(J1[j],float)-np.array(J0[j],float)))*24 for j in GD.POINTS if j in J0 and j in J1]; hip.append(float(np.linalg.norm(np.array(J1['hip'],float)-np.array(J0['hip'],float)))*24); top.append(max(d))
    if not hip: return 'dialogue',0.0,0.0
    h,t=float(np.percentile(hip,90)),float(np.percentile(top,90)); return ('run' if h>=HIP_RUN else 'walk' if h>=HIP_WALK or t>=JOINT_WALK else 'dialogue'),round(h,2),round(t,2)
def still_frames(FR,actor,a,N):
    """per shot frame: is every joint of the actor slower than STILL, from the frame before and to the frame after (the first frame looks ahead only)"""
    def top(n0,n1):
        J0,J1=FR[n0]['J'].get(actor),FR[n1]['J'].get(actor)
        return max(float(np.linalg.norm(np.array(J1[j],float)-np.array(J0[j],float)))*24 for j in GD.POINTS if j in J0 and j in J1) if J0 and J1 else 99.0
    v=[top(a+k-1,a+k) if k else top(a,a+1) if N>1 else 0.0 for k in range(N)]; return [x<STILL for x in v],v
def shot(P,G,gdir,bake_path,FR,ddir,records,out,sid,draft,diagnostic=False,places=(),flat_bg=False,B=None,packs=None):
    raise RuntimeError('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
    F=[]; s=next(x for x in G['shots'] if x['id']==sid); a,b=s['timeline']; N=b-a+1; rows=s['frame_list']; W,H=G['canvas']; O=Path(out)/sid; O.mkdir(parents=True); D=Path(ddir)/sid; gdir=Path(gdir)
    MR=next((r for r in records['records'] if r['type']=='movement' and r['shot']==sid),None); DR={r['actor']:r for r in records['records'] if r['type']=='design'}
    # ASM-01
    bad=[]; TR=timeline.ranges(P.SHOTS)
    same=G['movement']['sha256']==sha(bake_path); mine=MR and MR.get('frames_sha256'); theirs=s.get('movement_record',{}).get('frames_sha256'); pm=gdir/'movement.json'
    proof=pm.is_file() and sha(pm)==G['movement']['sha256']          # the pack's own copy of the movement file, and it is the file the pack states: the only thing that can say what this shot's frames and set were
    if not same: theirs=parents.frames_sha(json.loads(pm.read_text()),a,b) if proof else None      # a hash written in the pack is a claim, not the movement; with no verified copy nothing is reused
    if not same and not (mine and theirs and mine==theirs): bad.append('the guide pack was made from another movement file'+(', and the frames of this shot are not the same in it' if theirs else ', and its own copy of that file is '+('missing' if not pm.is_file() else 'not the file the pack states')+', so nothing proves this shot is unchanged'))
    if MR is None: bad.append('the movement file does not hold this shot whole')
    if list(TR[sid])!=[a,b+1]: bad.append(f'the plan gives the shot film frames {TR[sid][0]} to {TR[sid][1]-1}; the pack says {a} to {b}')
    used=[f for r in rows for f in r['files']['actors'].values()]+[s['bg']['guide']]; stale=[f for f in used if not (gdir/f).is_file() or sha(gdir/f)!=G['files'].get(f)]
    if stale: bad.append(f'{len(stale)} guide picture(s) are missing or changed since the pack was made, first {stale[0]}')
    E1='the guide pack was made from this movement file and plan, for these film frames, and its pictures are unchanged'
    if bad: return dict(shot=sid,findings=[rec('ASM-01','FAIL',sid,[a,b],E1,'; '.join(bad))],export=None)
    F.append(rec('ASM-01','PASS',sid,[a,b],E1,(f"movement {G['movement']['sha256'][:12]} version {MR['version']}" if same else f"the movement file has changed since the pack was made ({G['movement']['sha256'][:12]} then, {sha(bake_path)[:12]} version {MR['version']} now) but not in this shot: its frames are the same ones ({mine[:12]})")+f"; film frames {a} to {b}; {len(used)} guide pictures unchanged"))
    # what the guides show
    def fig(f): im=cv2.imread(str(gdir/f)); return im is not None and bool((im.min(axis=2)<235).any())
    need={}; allow={}; over={}
    for k,r in enumerate(rows):
        for w,f in r['files']['actors'].items(): allow.setdefault(w,[False]*N)[k]=True; need.setdefault(w,[False]*N)[k]=fig(f)
    # the drawings given
    given={}; odd=[]
    if D.is_dir():
        for sub in sorted(p for p in D.iterdir() if p.is_dir() and p.name!='bg'):
            for f in sorted(sub.iterdir()):
                if f.name in SIDE: continue
                m=re.fullmatch(re.escape(sub.name)+r'-(\d{4})\.png',f.name)
                if m and a<=int(m.group(1))<=b: given.setdefault(sub.name,{})[int(m.group(1))-a]=f
                else: odd.append(f'{sub.name}/{f.name}')
    def role(name):
        if name=='fx': return None,'fx'
        if name=='props': return None,'props'
        if '+' in name and len(set(name.split('+')))==len(name.split('+'))>1 and all(w in allow for w in name.split('+')): return name,'group'
        for suf in ('-injury','-over'):
            if name.endswith(suf) and name[:-len(suf)] in allow: return name[:-len(suf)],suf[1:]
        return (name,'base') if name in allow else (None,None)
    drawings=[]; sheet_layers=[]; stack_layers=[]; miss=[]; info=[]; (O/'drawings').mkdir()
    groups={n:n.split('+') for n in given if role(n)[1]=='group'}; member={w:g for g,ws in groups.items() for w in ws}
    miss+=[f'{w} is drawn alone and also inside {g}: one of the two' for w,g in member.items() if w in given]
    over={}
    for k,r in enumerate(rows):
        for o in r['limb_in_front']:
            if member.get(o['actor']) and member.get(o['actor'])==member.get(o.get('in_front_of')): continue      # inside one drawing of both, the drawing itself puts the limb in front
            over.setdefault(o['actor'],[False]*N)[k]=True
    needs={}                                             # a limb-in-front layer is cut to the body it lies on: it stands on both actors
    for r in rows:
        for o in r['limb_in_front']: needs.setdefault(o['actor']+'-over',set()).add(o.get('in_front_of'))
    F+=lineage(sid,a,b,D,given,role,gdir,B,packs,needs)
    def add_layer(name,kind,actor,on,why_off,place_actor=None):
        g=given.get(name,{}); X=[]; cur=None; held=[None]*N
        for k in range(N):
            if not on[k]: cur=None; continue
            if k in g: cur=k
            held[k]=cur
        gaps=runs([on[k] and held[k] is None for k in range(N)])
        if gaps: miss.append(f'{name}: no drawing on film frames '+', '.join(f'{a+x} to {a+y}' for x,y in gaps[:4]))
        for k in sorted(set(h for h in held if h is not None)):
            src=g[k]; i=f'{name}-{a+k:04d}'; rel=f'drawings/{name}/{i}.png'; (O/rel).parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(src,O/rel); d=dict(id=i,file=rel,sha256=sha(O/rel),size=[W,H])
            if kind=='character':
                pr={}
                if isinstance(actor,list): pr['designs']=[dict(id=DR[w]['id'],sha256=DR[w]['sha256']) for w in actor if w in DR]
                elif actor in DR: pr['design']=dict(id=DR[actor]['id'],sha256=DR[actor]['sha256'])
                if MR: pr['movement']=dict(id=MR['id'],sha256=MR['sha256'])
                d['parents']=pr
            drawings.append(d)
        for x,y in runs([h is not None for h in held]):
            k=x
            while k<=y:
                j=k
                while j<y and held[j+1]==held[k]: j+=1
                X.append(dict(drawing=f'{name}-{a+held[k]:04d}',first=k,last=j)); k=j+1
        for x,y in runs([h is None and not on[k] for k,h in enumerate(held)]): X.append(dict(drawing=None,first=x,last=y))
        M=[]; cls=[]
        who=actor if isinstance(actor,list) else [actor]; label=' and '.join(who) if kind=='character' else ''
        if kind=='character': SS_=[still_frames(FR,w,a,N) for w in who]; st=[all(x[0][k] for x in SS_) for k in range(N)]; sv=[max(x[1][k] for x in SS_) for k in range(N)]
        else: st,sv=[False]*N,[0]*N
        def sclass(k0,k1): return max((speed_class(FR,w,a,k0,k1) for w in who),key=lambda c:(('dialogue','walk','run').index(c[0]),c[1],c[2]))
        for x,y in runs(on):
            if kind!='character': M.append(dict(first=x,last=y,motion='effects')); continue
            quiet=[r_ for r_ in ([max(x,q0-1),q1] for q0,q1 in runs([x<=k<=y and st[k] for k in range(N)])) if r_[1]-r_[0]+1>=4]      # at least 4 frames with one unchanged pose: the frame the pose is reached on, and every frame after it on which no joint has moved
            k=x
            for q0,q1 in quiet+[[y+1,y+1]]:
                if k<q0: c,hs,ts=sclass(k,q0-1); cls.append(f'{c} on film frames {a+k} to {a+q0-1} (hips {hs} m/s, fastest joint {ts} m/s)'); M.append(dict(first=k,last=q0-1,motion=c))
                if q0<=y: M.append(dict(first=q0,last=q1,motion='hold',reason=f'the baked movement is still here: no joint of {label} moves faster than {max(sv[q0:q1+1]):.3f} metres a second on film frames {a+q0} to {a+q1}')); cls.append(f'still on film frames {a+q0} to {a+q1}')
                k=q1+1
        for x,y in runs([not v for v in on]): M.append(dict(first=x,last=y,motion='off',reason=why_off))
        X.sort(key=lambda e:e['first']); M.sort(key=lambda e:e['first']); place=None; far=0.0
        if place_actor:
            place=[None]*N
            for k in range(N):
                d=held[k]
                if d is None or d==k or place_actor not in FR[a+d]['J']: continue
                Pw=FR[a+d]['J'][place_actor]['hip']; c0,z0=GD.proj(FR[a+d],Pw); c1,z1=GD.proj(FR[a+k],Pw)
                if not c0 or not c1: continue
                sc=z0/z1; q=[round(sc,5),round(c1[0]-sc*c0[0],3),round(c1[1]-sc*c0[1],3)]
                if abs(q[0]-1)>1e-5 or abs(q[1])>.004 or abs(q[2])>.004: place[k]=q; far=max(far,abs(c1[0]-c0[0]),abs(c1[1]-c0[1]))
            if not any(place): place=None
        L=dict(name=name,kind=kind,motion=M,exposures=X)
        if kind=='character' and isinstance(actor,list): L['actors']=actor
        elif kind=='character': L['actor']=actor
        sheet_layers.append(L); SL=dict(name=name,kind=kind,exposure=dict(sheet='sheet.json',sha256='',layer=name))
        if place: SL['place']=place
        stack_layers.append(SL); n_on=sum(on); nd=len(set(h for h in held if h is not None)); info.append(f"{name}: {nd} drawing(s) over {n_on} frame(s)"+(f", {round(nd*24/n_on,1)} a second" if n_on else '')+(f"; {'; '.join(cls)}" if cls else '')+(f"; the camera moves a held drawing up to {far:.1f} px" if place else ''))
    # order of the actors from the back: by median place in the guides' order; a swap between actors whose pictures overlap is reported
    rank={}
    for r in rows:
        for i,w in enumerate(r['back_to_front']): rank.setdefault(w,[]).append(i/max(1,len(r['back_to_front'])-1) if len(r['back_to_front'])>1 else .5)
    order=sorted(rank,key=lambda w:float(np.median(rank[w]))); swaps=[]
    for i,u in enumerate(order):
        for v_ in order[i+1:]:
            fl=[r['n'] for r in rows if u in r['back_to_front'] and v_ in r['back_to_front'] and r['back_to_front'].index(u)>r['back_to_front'].index(v_) and box_overlap(r['joints_px'][u],r['joints_px'][v_])]
            if fl: swaps.append(f'{v_} is behind {u} on film frames {fl[0]} to {fl[-1]} ({len(fl)} frame(s)), in front of them elsewhere')
    E3='two actors whose pictures overlap keep one order from the back through the shot'
    F.append(rec('ASM-03','NEEDS REVIEW' if swaps else 'PASS',sid,[a,b],E3,'; '.join(swaps) if swaps else 'order from the back: '+', '.join(order)))
    unknown=[n for n in given if role(n)==(None,None)]
    base=[w for w in order if w in given or member.get(w) in given or any(need.get(w,[]))]
    def seen_on(w,name):
        on=[bool(need[w][k] or (allow[w][k] and k in given.get(name,{}))) for k in range(N)]; rr=runs(need[w]); return [on[k] or (bool(rr) and rr[0][0]<=k<=rr[-1][1] and allow[w][k]) for k in range(N)]
    for w in base:
        g=member.get(w)
        if g:
            ws=[u for u in order if u in groups[g]]; on=seen_on(w,g)
            if w!=ws[-1]: continue                                  # the drawing of several actors together is laid where the one nearest the camera stands
            gon=[any(seen_on(u,g)[k] for u in ws) for k in range(N)]; add_layer(g,'character',ws,gon,'none of them is in the picture in the guides',place_actor=ws[-1])
            for u in ws:
                if u+'-injury' in given: f0=min(given[u+'-injury']); uo=seen_on(u,g); add_layer(u+'-injury','character',u,[uo[k] and k>=f0 for k in range(N)],'no injury layer was given for these frames, or the actor is not in the picture',place_actor=u)
            continue
        on=seen_on(w,w)
        add_layer(w,'character',w,on,'not in the picture in the guides',place_actor=w)
        if w+'-injury' in given:
            f0=min(given[w+'-injury']); add_layer(w+'-injury','character',w,[on[k] and k>=f0 for k in range(N)],'no injury layer was given for these frames, or the actor is not in the picture',place_actor=w)
    for w in order:
        if w+'-over' in given or any(over.get(w,[])):
            on=[bool(over.get(w,[False]*N)[k] or k in given.get(w+'-over',{})) for k in range(N)]; rr=runs(on)
            if rr: on=[rr[0][0]<=k<=rr[-1][1] and allow[w][k] for k in range(N)]
            add_layer(w+'-over','character',w,on,'no limb of this actor is in front of another actor on these frames',place_actor=w)
    if 'fx' in given: f0=min(given['fx']); add_layer('fx','effects',None,[k>=f0 for k in range(N)],'the effect has not started')
    E2='every layer has a drawing from the first frame the guides show it, and every file given is used'
    if miss or unknown: F.append(rec('ASM-02','FAIL',sid,[a,b],E2,'; '.join(miss+[f'the folder {n} is not an actor of this shot, ACTOR+ACTOR, ACTOR-injury, ACTOR-over, props or fx' for n in unknown])))
    elif odd: F.append(rec('ASM-02','NEEDS REVIEW',sid,[a,b],E2,f'{len(odd)} file(s) do not follow LAYER-NNNN.png inside the shot and were not used: '+', '.join(odd[:5])))
    else: F.append(rec('ASM-02','PASS',sid,[a,b],E2,'; '.join(info)))
    # background: the window of the painted plate each frame sees, one picture a frame while the camera moves
    plate=D/'bg'/'bg.png'; gimg=cv2.imread(str(gdir/s['bg']['guide'])); wins=[tuple(r['bg_window']) for r in rows]; bgx=[]; E5='a painted background plate was given for the shot'; gl=None
    farp,gndp=D/'bg'/'far.png',D/'bg'/'ground.png'; two=farp.is_file() and gndp.is_file() and not flat_bg
    if two: gl=cv2.imread(str(gndp),cv2.IMREAD_UNCHANGED); two=gl is not None and gl.ndim==3 and gl.shape[2]==4 and cv2.imread(str(farp)).shape[:2]==gl.shape[:2]
    if two or plate.is_file():
        pl=cv2.imread(str(farp if two else plate)); f=pl.shape[1]/gimg.shape[1]; F.append(rec('ASM-05','PASS' if abs(pl.shape[0]/gimg.shape[0]-f)<.01 and f>=1 else 'NEEDS REVIEW',sid,[a,b],E5,(f'far.png and ground.png are {pl.shape[1]} by {pl.shape[0]}, {f:g} times the guide; the ground plate is used on the ground where it has paint, the far plate everywhere else; ' if two else f'bg.png is {pl.shape[1]} by {pl.shape[0]}, {f:g} times the guide; ')+('each frame shows one flat crop of it (asked for with --flat-bg: a draft fallback, no depth)' if flat_bg else 'each frame shows it laid on the set (ground, walls, sky) and seen from its own camera')))
    else: pl=None; F.append(rec('ASM-05','NEEDS REVIEW',sid,[a,b],E5,'no bg.png was given: the grey set of the guides stands in as the background'))
    last=None; prev_bg=None; Cg=s['bg']['guide_camera']; gs=(gimg.shape[1],gimg.shape[0]); cams=[json.dumps(r['camera'],sort_keys=True) for r in rows]; nopaint=[]; nomask=None; unsup=[]
    if pl is not None: F+=depth_check(sid,a,b,rows,FR,Cg,gs,places,wins,W,H,flat_bg)
    def stands(k,r):
        if nomask is None: return
        for w_ in r['in_picture']:
            for j_ in ('Lankle','Rankle'):
                q=r['joints_px'][w_].get(j_)
                if q and 0<=q[0]<W and 0<=q[1]<H and nomask[max(0,int(q[1])-SUPPORT_R):int(q[1])+SUPPORT_R+1,max(0,int(q[0])-SUPPORT_R):int(q[0])+SUPPORT_R+1].any(): unsup.append((a+k,w_)); return
    for k,r in enumerate(rows):
        key=(wins[k] if flat_bg else cams[k]) if pl is not None else k
        if key!=last:
            i=f'bg-{a+k:04d}'; rel=f'drawings/bg/{i}.png'; (O/rel).parent.mkdir(parents=True,exist_ok=True)
            if pl is not None and not flat_bg:
                gx,gy,what,hid,outp=BK.look(Cg,gs,r['camera'],(W*BG_SS,H*BG_SS),places); im=BK.paint(pl,gx,gy,f)
                if two: g4=BK.paint(gl,gx,gy,f); al=(g4[...,3:].astype(np.float32)/255)*(what==1)[...,None]; im=(im*(1-al)+g4[...,:3]*al+.5).astype(np.uint8)
                nomask=cv2.resize((hid|outp).astype(np.uint8),(W,H),interpolation=cv2.INTER_AREA)>0
                im=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA); nopaint.append((float((hid|outp).mean()),a+k,float(hid.mean()),float(outp.mean())))
            elif pl is not None: x0,y0,x1,y1=wins[k]; Mx=np.array([[(x1-x0)/W*f,0,x0*f],[0,(y1-y0)/H*f,y0*f]],np.float64); im=cv2.warpAffine(pl,Mx,(W,H),flags=cv2.INTER_LINEAR|cv2.WARP_INVERSE_MAP,borderMode=cv2.BORDER_REPLICATE)
            else: im=cv2.imread(str(gdir/r['files']['plate']))
            if bgx and prev_bg is not None and np.array_equal(prev_bg,im): bgx[-1]['last']=k; last=key; stands(k,r); continue      # the camera moved and the picture did not change (a flat part of the plate): the same picture is held, not counted again
            prev_bg=im; cv2.imwrite(str(O/rel),im,[cv2.IMWRITE_PNG_COMPRESSION,3]); drawings.append(dict(id=i,file=rel,sha256=sha(O/rel),size=[W,H])); bgx.append(dict(drawing=i,first=k,last=k)); last=key
        else: bgx[-1]['last']=k
        stands(k,r)
    if nopaint:
        w=max(nopaint); F.append(rec('ASM-07','FAIL' if unsup else 'NEEDS REVIEW' if w[0]>NO_PAINT_MAX else 'PASS',sid,[a,b],f'the plate has paint for all but {NO_PAINT_MAX:.1%} of every frame, and paint of its own under every foot in the picture',(f"on {len(unsup)} frame(s), first film frame {unsup[0][0]}, the ground within {SUPPORT_R} px of {unsup[0][1]}'s foot has no paint of its own (the guide camera could not see it, or it is off the plate): what an actor stands on is not made up from the nearest paint. " if unsup else '')+f'worst frame {w[1]}: {w[0]:.2%} of the picture has no paint of its own ({w[2]:.2%} was hidden behind something from the guide camera, {w[3]:.2%} lies outside the plate); the nearest paint is used there'))
    bgm=[]
    for e in bgx:
        c='camera' if e['first']==e['last'] else 'still'
        if bgm and bgm[-1]['motion']==c: bgm[-1]['last']=e['last']
        else: bgm.append(dict(first=e['first'],last=e['last'],motion=c))
    if 'props' in given:
        g=given['props']; held=[None]*N; cur=None; hs={k:sha(f) for k,f in g.items()}
        for k in range(N):
            if k in g and cur is not None and hs[k]==hs[cur]: pass      # the same picture again (nothing in it moved and neither did the camera): it is held, not counted as another
            elif k in g: cur=k
            elif cur is not None and cams[k]!=cams[cur]: cur=None      # a prop picture is one camera's view of the things: it cannot be held while the camera moves
            held[k]=cur
        gaps=runs([h is None for h in held]); PX=[]
        for k in sorted(set(h for h in held if h is not None)): i=f'props-{a+k:04d}'; rel=f'drawings/props/{i}.png'; (O/rel).parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(g[k],O/rel); drawings.append(dict(id=i,file=rel,sha256=sha(O/rel),size=[W,H]))
        for x,y in runs([h is not None for h in held]):
            k=x
            while k<=y:
                j=k
                while j<y and held[j+1]==held[k]: j+=1
                PX.append(dict(drawing=f'props-{a+held[k]:04d}',first=k,last=j)); k=j+1
        F+=props_check(sid,a,b,D/'props',g,gaps,rows,FR,B,places,W,H)
        if not gaps:
            pm_=[]
            for e in PX:
                c='camera' if e['first']==e['last'] else 'still'
                if pm_ and pm_[-1]['motion']==c: pm_[-1]['last']=e['last']
                else: pm_.append(dict(first=e['first'],last=e['last'],motion=c))
            sheet_layers.insert(0,dict(name='props',kind='camera',motion=pm_,exposures=PX)); stack_layers.insert(0,dict(name='props',kind='background-overlay',exposure=dict(sheet='sheet.json',sha256='',layer='props')))
    sheet_layers.insert(0,dict(name='bg',kind='camera',motion=bgm,exposures=bgx)); stack_layers.insert(0,dict(name='bg',kind='background',exposure=dict(sheet='sheet.json',sha256='',layer='bg')))
    files={}
    if draft:
        (O/'plates').mkdir(); marks=[]
        for k in range(N):
            m=np.zeros((H,W,4),np.uint8); cv2.rectangle(m,(W-330,0),(W,26),(0,0,0,255),-1); cv2.putText(m,f'DRAFT  not approved  {sid} {a+k:04d}',(W-322,18),cv2.FONT_HERSHEY_SIMPLEX,.55,(255,255,255,255),1,cv2.LINE_8); rel=f'plates/mark-{a+k:04d}.png'; cv2.imwrite(str(O/rel),m,[cv2.IMWRITE_PNG_COMPRESSION,3]); files[rel]=sha(O/rel); marks.append(rel)
        stack_layers.append(dict(name='draft-mark',kind='foreground',images=marks))
    sheet=dict(format='exposure-1',shot=sid,fps=24,frames=N,timeline=[a,b],drawings=drawings,layers=sheet_layers); (O/'sheet.json').write_text(json.dumps(sheet,indent=1)); h=sha(O/'sheet.json')
    for l in stack_layers:
        if 'exposure' in l: l['exposure']['sha256']=h
    (O/'stack.json').write_text(json.dumps(dict(format='layers-1',shot=sid,canvas=[W,H],colour='sRGB8',fps=24,frames=N,files=files,layers=stack_layers),indent=1))
    F+=alive(P,FR,sid,a,b,sheet_layers)
    ps=next(x for x in P.SHOTS if x['id']==sid); F+=EX.check(O/'sheet.json',dict(ps,f=(a,b+1)),records); L=LY.check(O/'stack.json'); F+=L; man=None; failed=EX.verdict(F)=='FAIL'
    if failed and diagnostic and EX.verdict(L)!='FAIL':            # a failed shot is exported only when asked for, and every frame says it is blocked
        st=json.loads((O/'stack.json').read_text()); (O/'plates').mkdir(exist_ok=True); marks=[]
        for k in range(N):
            m=np.zeros((H,W,4),np.uint8); cv2.rectangle(m,(0,H-30),(W,H),(0,0,170,255),-1); cv2.putText(m,f'BLOCKED: fails its checks. Diagnostic only, not a result.  {sid} {a+k:04d}',(10,H-9),cv2.FONT_HERSHEY_SIMPLEX,.6,(255,255,255,255),1,cv2.LINE_8); rel=f'plates/blocked-{a+k:04d}.png'; cv2.imwrite(str(O/rel),m,[cv2.IMWRITE_PNG_COMPRESSION,3]); st['files'][rel]=sha(O/rel); marks.append(rel)
        st['layers'].append(dict(name='blocked-mark',kind='foreground',images=marks)); (O/'stack.json').write_text(json.dumps(st,indent=1)); L2=LY.check(O/'stack.json')
        if EX.verdict(L2)=='FAIL': F+=[f for f in L2 if f['verdict']=='FAIL']
    if (not failed or diagnostic) and EX.verdict(L)!='FAIL':
        try: man=LY.export(O/'stack.json',O/'frames'); F+=LY.verify(O/'frames'/'export.json')
        except LY.StackError as x: F.append(rec('EXPORT-01','FAIL',sid,[a,b],'the shot exports',str(x)))
    else: F.append(rec('EXPORT-01','FAIL',sid,[a,b],'the shot exports','not exported: the shot fails its checks'))
    return dict(shot=sid,blocked=failed,timeline=[a,b],findings=F,export=(O/'frames') if man else None,export_sha=sha(O/'frames'/'export.json') if man else None,layers=info,cadence=EX.cadence(sheet))
SIDE=('drawn-over.json','props.json')
def alive(P,FR,sid,a,b,sheet_layers):
    """ASM-10: the drawing schedule is held to the world state of the plan. A conscious actor who is in the picture is not one drawing held for more than
    ALIVE_HOLD frames, however still the movement file has them: someone alive breathes, shifts their weight and looks. An unconscious one may be held."""
    if not getattr(P,'STATES',None): return []
    E10=f'a conscious actor in the picture (plan STATES) is not one held drawing for more than {ALIVE_HOLD} frames; an unconscious one may be held'; bad=[]; ok=[]; unk=[]
    for L in sheet_layers:
        who=L.get('actors') or ([L['actor']] if L.get('actor') else [])
        if L['kind']!='character' or not who or L['name'].endswith(('-injury','-over')): continue
        worst=0
        for x in L['exposures']:
            if x['drawing'] is None: continue
            n=x['last']-x['first']+1; worst=max(worst,n)
            if n<=ALIVE_HOLD: continue
            C={w:[WA.conscious_at(P,w,FR[a+k]['t']) for k in range(x['first'],x['last']+1)] for w in who}; aw=[w for w in who if max((y_-x_+1 for x_,y_ in runs([c is True for c in C[w]])),default=0)>ALIVE_HOLD]
            if aw: st=WA.state_at(P.STATES.get(aw[0]),FR[a+x['first']]['t']) or {}; bad.append(f"{L['name']}: one drawing ({x['drawing']}) is held for {n} frames (film frames {a+x['first']} to {a+x['last']}) while {' and '.join(aw)} is conscious ({st.get('state','')})")
            elif any(c is None for w in who for c in C[w]): unk.append(f"{L['name']}: held {n} frames and the plan gives no state there")
        if not any(q.startswith(L['name']+':') for q in bad+unk): ok.append(f"{L['name']} (longest hold {worst})")
    if bad: return [rec('ASM-10','FAIL',sid,[a,b],E10,'; '.join(bad))]
    if unk: return [rec('ASM-10','NEEDS REVIEW',sid,[a,b],E10,'; '.join(unk))]
    return [rec('ASM-10','PASS',sid,[a,b],E10,'; '.join(ok) or 'no character layer')]
def lineage(sid,a,b,D,given,role,gdir,B,packs,needs=None):
    """ASM-08: which guide pack each layer was drawn over. A layer drawn over an earlier pack stands only while what it was drawn from is the same now:
    its own actors' joints and the camera of this shot (parents.actor_sha), or for props every loose thing and the camera (parents.props_sha)."""
    E8="every layer was drawn over this guide pack, or over an earlier one in which that layer's own actors and the camera of this shot have not changed since"
    cur=sha(Path(gdir)/'guides.json'); packs=dict(packs or {}); packs.setdefault(cur,str(gdir)); bad=[]; kept=[]; said=0; old={}; soft=[]
    for name in sorted(given):
        who,kind=role(name); actors=name.split('+') if kind=='group' else [who] if who else []
        if kind is None: continue                          # not a layer of this shot at all: ASM-02 says so
        if kind=='over': actors=actors+sorted(w for w in (needs or {}).get(name,()) if w and w not in actors)
        f=D/name/'drawn-over.json'; gsha=None
        if f.is_file():
            try: gsha=json.loads(f.read_text()).get('guides_sha256') or 'nothing'
            except Exception: gsha='unreadable'
        if gsha is None:
            if len(packs)>1 and (actors or kind=='props'): bad.append(f'{name}: several guide packs were given and the layer does not say which one it was drawn over (drawn-over.json)')
            continue
        said+=1
        if gsha==cur: continue
        if gsha not in packs: bad.append(f'{name}: it says it was drawn over the guide pack {str(gsha)[:12]}, which was not given'); continue
        if gsha not in old:
            od=Path(packs[gsha]); OG=json.loads((od/'guides.json').read_text()); pm=od/'movement.json'; os_=next((x for x in OG['shots'] if x['id']==sid),None)
            old[gsha]=json.loads(pm.read_text()) if os_ is not None and list(os_['timeline'])==[a,b] and pm.is_file() and sha(pm)==OG['movement']['sha256'] else None
        OB=old[gsha]
        if OB is None: bad.append(f'{name}: the earlier guide pack {gsha[:12]} does not hold this shot on these film frames with its own copy of the movement file'); continue
        if kind=='props': ch=['the loose things or the camera'] if parents.props_sha(OB,a,b)!=parents.props_sha(B,a,b) else []
        else:
            dif=[w for w in actors if parents.actor_sha(OB,a,b,w)!=parents.actor_sha(B,a,b,w)]; ch=[w for w in dif if parents.actor_sha(OB,a,b,w,'body')!=parents.actor_sha(B,a,b,w,'body')]
            for w in dif:
                if w in ch: continue
                far=(0.,a); topo=None                          # the body and the camera are the same, frame for frame: how far has the hair guide moved in the picture
                for n in range(a,b+1):
                    f=B['frames'][n]; h0,h1=OB['frames'][n]['J'][w].get('hair') or [],f['J'][w].get('hair') or []
                    if len(h0)!=len(h1):                       # a hair guide with other points is another guide: nothing is measured between points that have no partner (asm-5)
                        topo=topo or (n,len(h0),len(h1)); continue
                    for u,v_ in zip(h0,h1):
                        d=float(np.linalg.norm(np.array(CAM.project(np.array(f['eye'],float),np.array(f['look'],float),f['fov'],f.get('roll',0) or 0,np.array(u,float),GD.W,GD.H)[0])-np.array(CAM.project(np.array(f['eye'],float),np.array(f['look'],float),f['fov'],f.get('roll',0) or 0,np.array(v_,float),GD.W,GD.H)[0])))
                        if d>far[0]: far=(d,n)
                if topo: ch.append(f"{w} (the hair guide has {topo[2]} point(s) where the pack it was drawn over has {topo[1]}, from film frame {topo[0]}: not the same guide, so nothing can be measured between them)"); continue
                if far[0]>=HAIR_SEEN: soft.append(f"{name}: {w}'s body and the camera are the same on every frame; {HAIR_ONLY}, by up to {far[0]:.1f} px (film frame {far[1]}), because what {w} did before this shot has changed")
        if ch: bad.append(f"{name}: STALE. {', '.join(ch)} in this shot has changed since the guide pack {gsha[:12]} it was drawn over; it must be drawn again over the present guide")
        else: kept.append(f'{name} (pack {gsha[:12]})')
    if bad: return [rec('ASM-08','FAIL',sid,[a,b],E8,'; '.join(bad)+(f". Not stale, and not to be drawn again for this: {', '.join(kept)}" if kept else '')+(f". For a person: {'; '.join(soft)}" if soft else ''))]
    if soft: return [rec('ASM-08','NEEDS REVIEW',sid,[a,b],E8,'; '.join(soft)+'. A person decides whether that hair is drawn again'+(f". Standing unchanged: {', '.join(k for k in kept if not any(s_.startswith(k.split(' (')[0]+':') for s_ in soft))}" if kept else ''))]
    if not said and len(packs)==1: return []
    return [rec('ASM-08','PASS',sid,[a,b],E8,(f"drawn over an earlier pack and still standing, their own actors and the camera unchanged: {', '.join(kept)}" if kept else 'every layer says it was drawn over this pack'))]
def props_check(sid,a,b,folder,g,gaps,rows,FR,B,places,W,H):
    """ASM-09: the world-prop layer draws the loose things of the scene, where the camera sees them. Each picture is held against the movement file:
    a thing in view must have paint where the camera sees it, and paint must lie on a thing."""
    E9=f'the prop layer has a picture for every frame, names the things it draws, at least {PROP_FOUND:.0%} of the loose things in view have paint where the camera sees them, and no paint lies where the scene has no such thing'
    if gaps: return [rec('ASM-09','FAIL',sid,[a,b],E9,'no prop picture for film frames '+', '.join(f'{a+x} to {a+y}' for x,y in gaps[:4])+' (a prop picture is one camera view: it cannot be held while the camera moves)')]
    ids=None; pj=folder/'props.json'
    if pj.is_file():
        try: ids=json.loads(pj.read_text()).get('entities')
        except Exception: ids=None
    S=(B or {}).get('stones') or {}
    if not isinstance(ids,list) or not ids: return [rec('ASM-09','NEEDS REVIEW',sid,[a,b],E9,'props.json does not name the things this layer draws (entities: [ids])')]
    ghost=[i for i in ids if i not in S]
    if ghost: return [rec('ASM-09','FAIL',sid,[a,b],E9,f'{len(ghost)} thing(s) named are not in the movement file: '+', '.join(map(str,ghost[:5])))]
    tot=hit_=0; stray=0; worst=None
    for k,f in sorted(g.items()):
        im=cv2.imread(str(f),cv2.IMREAD_UNCHANGED)
        if im is None or im.ndim!=3 or im.shape[2]!=4: return [rec('ASM-09','FAIL',sid,[a+k,a+k],E9,f'{f.name} is not an RGBA picture')]
        al=im[...,3]>40; C=rows[k]['camera']; e=np.array(C['eye'],float); cover=np.zeros((H,W),np.uint8); miss_=[]
        for i,pz in FR[a+k].get('st',{}).items():
            p=np.array(pz[:3],float); xy,kz=CAM.project(e,np.array(C['look'],float),C['fov'],C.get('roll',0) or 0,p,W,H)
            if kz<0: continue
            r_=int(PROP_NEAR+kz*max(S.get(i,[.2,.1,.2]))/2); x,y=int(round(xy[0])),int(round(xy[1]))
            if not (0<=x<W and 0<=y<H): continue
            t,_=BK.hit(e,(p+np.array([0,.02,0])-e)[None,None,:],places)
            if t[0,0]<.999: continue                               # behind a wall from this camera
            cv2.circle(cover,(x,y),r_,1,-1)
            if i not in ids: continue
            tot+=1; y0,y1,x0,x1=max(0,y-r_),min(H,y+r_+1),max(0,x-r_),min(W,x+r_+1)
            if al[y0:y1,x0:x1].any(): hit_+=1
            else: miss_.append(i)
        n,lab,stats,_c=cv2.connectedComponentsWithStats(al.astype(np.uint8)); st_=sum(1 for j in range(1,n) if stats[j,cv2.CC_STAT_AREA]>=12 and not cover[lab==j].any()); stray+=st_
        if (miss_ or st_) and worst is None: worst=f"film frame {a+k}: "+(f"no paint at {', '.join(miss_[:4])}" if miss_ else '')+(f"{'; ' if miss_ else ''}{st_} patch(es) of paint where no loose thing is" if st_ else '')
    share=hit_/tot if tot else 1.0; ob=f'{len(g)} prop picture(s), {len(ids)} thing(s) named; {hit_} of {tot} sightings of a named thing have paint where the camera sees it ({share:.0%}); {stray} patch(es) of paint lie where the scene has no loose thing'+(f'; first: {worst}' if worst else '')
    return [rec('ASM-09','PASS' if share>=PROP_FOUND and not stray else 'NEEDS REVIEW',sid,[a,b],E9,ob)]
def depth_check(sid,a,b,rows,FR,Cg,gs,places,wins,W,H,flat_bg):
    """ASM-06: a ground anchor under the actors and an anchor on the first wall or building the guide camera looks at, early and late in the shot: where the built
    background shows each, against where the frame's own camera sees that spot (cam.project, the rule the joints use); and how far one flat crop would let the ground slide"""
    E6=f'the background shows a ground anchor and a wall anchor within {ANCHOR_MAX} pixels of where the camera of the frame sees them, early and late in the shot'; N=len(rows); mid=FR[a+N//2]['J']
    hips=[mid[w]['hip'] for w in rows[N//2]['in_picture'] if w in mid]; A={}
    cand=[np.array([np.mean([h[0] for h in hips]),0.0,np.mean([h[2] for h in hips])])] if hips else []
    em,Rm=BK.rays(rows[N//2]['camera'],W,H); tm,wm=BK.hit(em,Rm,places); cand+=[em+Rm[j,i]*tm[j,i] for j,i in ((int(H*.9),W//2),(int(H*.9),W//4),(int(H*.9),3*W//4),(int(H*.75),W//2)) if wm[j,i]==1]      # ground the middle frame shows, when the actors' feet are out of the picture
    def inpic(p,k): C=rows[k]['camera']; xy,kz=CAM.project(np.array(C['eye'],float),np.array(C['look'],float),C['fov'],C.get('roll',0) or 0,p,W,H); return kz>0 and 0<=xy[0]<W and 0<=xy[1]<H
    best=next((p for p in cand if inpic(p,0) and inpic(p,N-1)),cand[0] if cand else None)
    if best is not None: A['ground']=(best,1)
    eg,Rg=BK.rays(Cg,*gs); tg,wg=BK.hit(eg,Rg,places)
    for fy in (.3,.4,.2):
        for fx in (.5,.35,.65):
            j,i=int(gs[1]*fy),int(gs[0]*fx)
            if wg[j,i]>=2 and 'wall' not in A: A['wall']=(eg+Rg[j,i]*tg[j,i],int(wg[j,i]))
    if not A: return [rec('ASM-06','NEEDS REVIEW',sid,[a,b],E6,'no anchor could be set: no actor is in the middle frame and the guide camera looks at no wall or building')]
    obs=[]; worst=0; pos={}
    for nm,(p,kind) in A.items():
        g=BK.to_guide(Cg,gs,p)[:2]
        for tag,k in (('early',0),('late',N-1)):
            C=rows[k]['camera']; xy,kz=CAM.project(np.array(C['eye'],float),np.array(C['look'],float),C['fov'],C.get('roll',0) or 0,p,W,H)
            if kz<0 or not (0<=xy[0]<W and 0<=xy[1]<H): continue
            x0,y0,x1,y1=wins[k]; flat=np.array([(g[0]-x0)/(x1-x0)*W,(g[1]-y0)/(y1-y0)*H])
            if flat_bg: got=flat
            else:
                gx,gy,what,hid,outp=BK.look(Cg,gs,C,(W,H),places); got,_=BK.seen(gx,gy,(what==kind)&~hid&~outp,g)
                if got is None: continue
            pos[nm,tag]=(np.array(xy[:2],float),np.array(got,float),flat)
    for nm in A:
        e_=[float(np.linalg.norm(pos[nm,t][1]-pos[nm,t][0])) for t in ('early','late') if (nm,t) in pos]
        if not e_: obs.append(f'the {nm} anchor is not in the picture early or late'); continue
        if not flat_bg: worst=max(worst,*e_)
        mv=f", and it moves {np.linalg.norm(pos[nm,'late'][0]-pos[nm,'early'][0]):.1f} px across the picture between them" if (nm,'early') in pos and (nm,'late') in pos else ''
        obs.append(f"the {nm} anchor is shown {max(e_):.1f} px from where the camera sees it at worst"+mv)
    slide=None
    if ('ground','early') in pos and ('ground','late') in pos: slide=float(np.linalg.norm((pos['ground','late'][2]-pos['ground','late'][0])-(pos['ground','early'][2]-pos['ground','early'][0]))); obs.append(f'one flat crop would let the ground slide {slide:.1f} px under the actors over the shot')
    if flat_bg:
        if slide is None: return [rec('ASM-06','NEEDS REVIEW',sid,[a,b],E6,'one flat crop was asked for and the ground anchor cannot be followed through the shot: '+'; '.join(obs))]
        return [rec('ASM-06','FAIL' if slide>=SLIDE_MAX else 'PASS',sid,[a,b],f'one flat crop is used only where the ground would slide less than {SLIDE_MAX} pixels under the actors',('refused: ' if slide>=SLIDE_MAX else '')+'; '.join(obs))]
    if len(pos)<2: return [rec('ASM-06','NEEDS REVIEW',sid,[a,b],E6,'; '.join(obs))]
    return [rec('ASM-06','PASS' if worst<=ANCHOR_MAX else 'FAIL',sid,[a,b],E6,'; '.join(obs)+('' if 'wall' in A else '; the guide camera looks at no wall or building, so only the ground was anchored'))]
def box_overlap(A,B):
    ax=[p[0] for p in A.values()]; ay=[p[1] for p in A.values()]; bx=[p[0] for p in B.values()]; by=[p[1] for p in B.values()]
    return bool(ax and bx and min(ax)<max(bx) and min(bx)<max(ax) and min(ay)<max(by) and min(by)<max(ay))
def film(out,shots,W,H,name='draft'):
    """join the exported shots into one video, then decode it and hold every frame to what was exported -> (findings, facts)"""
    raise RuntimeError('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
    out=Path(out); FD=out/'film'; (FD/'frames').mkdir(parents=True); order=[]; a0=shots[0]['timeline'][0]
    for S_ in shots:
        a,b=S_['timeline']; man=json.loads((S_['export']/'export.json').read_text())
        for r in man['frame_files']: n=a+r['n']; shutil.copyfile(S_['export']/r['file'],FD/'frames'/f'film_{n:05d}.png'); order.append((n,S_['shot'],S_['export']/r['file']))
    ns=[n for n,_,_ in order]; E='the video has exactly the exported frames, in order, and each decoded frame is the exported frame'
    if ns!=list(range(ns[0],ns[0]+len(ns))): return [rec('VID-01','FAIL','film',[ns[0],ns[-1]],E,'the shots do not follow each other frame for frame, so no video was made')],{}
    v=FD/f'{name}.mp4'; p=subprocess.run(['ffmpeg','-v','error','-y','-framerate','24','-start_number',str(ns[0]),'-i',str(FD/'frames'/'film_%05d.png'),'-c:v','libx264','-crf',str(CRF),'-preset','medium','-pix_fmt','yuv420p','-fflags','+bitexact','-map_metadata','-1',str(v)],capture_output=True,text=True)
    if p.returncode: return [rec('VID-01','FAIL','film',[ns[0],ns[-1]],E,'ffmpeg could not make the video: '+p.stderr.strip()[-200:])],{}
    pick=[]
    for S_ in shots:
        a,b=S_['timeline']; pick+=sorted({int(round(x)) for x in np.linspace(a,b,min(8,b-a+1))})
    ok,got,worst=video_check(v,order,W,H,pick,FD/'contact-sheet.jpg',FD/'every-frame')
    pages=sorted(p.name for p in (FD/'every-frame').glob('*.jpg')) if (FD/'every-frame').is_dir() else []
    facts=dict(video=f'film/{name}.mp4',sha256=sha(v),frames=got,seconds=round(got/24,3),first=ns[0],last=ns[-1],canvas=[W,H],worst_frame_error=round(worst[0],3),worst_frame=worst[1],contact_sheet='film/contact-sheet.jpg',contact_frames=pick,every_frame_sheets=[f'film/every-frame/{p}' for p in pages],shots=[dict(id=S_['shot'],timeline=S_['timeline'],export=S_['export_sha']) for S_ in shots])
    return [rec('VID-01','PASS' if ok else 'FAIL','film',[ns[0],ns[-1]],E+f' within {MAX_VIDEO_ERR} of 255 a channel on average',f'{got} frame(s) decoded from the video, {len(order)} exported; the worst frame ({worst[1]}) differs by {worst[0]:.2f} of 255 on average; the contact sheet is cut from the decoded video and shows the first and last frame of every shot')],facts
def video_check(v,order,W,H,pick=(),sheet=None,every=None):
    """decode the video and hold every frame to the exported picture it should be. order: [(film frame, shot, exported PNG)] -> (ok, frames decoded, (worst mean difference, its film frame))"""
    raw=subprocess.run(['ffmpeg','-v','error','-i',str(v),'-f','rawvideo','-pix_fmt','bgr24','-'],capture_output=True).stdout; got=len(raw)//(W*H*3); worst=(0.0,None); cells=[]; allc=[]
    E=[cv2.imread(str(f)) for _,_,f in order]; diff=lambda d,e: float(np.abs(d.astype(np.int16)-e.astype(np.int16)).mean()); wrong=[]
    for i,(n,sid,f) in enumerate(order[:got]):
        d=np.frombuffer(raw,np.uint8,W*H*3,i*W*H*3).reshape(H,W,3); err=diff(d,E[i])
        if err>worst[0]: worst=(err,n)
        for j in (i-1,i+1):                                      # a decoded frame is nearer to its own exported picture than to its neighbours': the frames are in order
            if 0<=j<len(E) and diff(E[j],E[i])>=ORDER_MIN and diff(d,E[j])<err: wrong.append(n); break      # two exported frames that are almost one picture cannot be told apart after compression, and are not judged
        if every is not None: c=cv2.resize(d,(W//4,H//4),interpolation=cv2.INTER_AREA); cv2.rectangle(c,(0,0),(150,18),(0,0,0),-1); cv2.putText(c,f'{sid} {n}  {i/24:.2f}s',(4,13),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,255,255),1); allc.append(c)
        if n in pick: c=cv2.resize(d,(W//4,H//4),interpolation=cv2.INTER_AREA); cv2.rectangle(c,(0,0),(92,18),(0,0,0),-1); cv2.putText(c,f'{sid} {n}',(4,13),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,255,255),1); cells.append(c)
    if wrong and worst[0]<=MAX_VIDEO_ERR: worst=(99.0,wrong[0])      # out of order counts as the worst there is
    if every is not None and allc:                                # every decoded frame, in order, with its shot, film frame and time in the video: nothing is picked
        Path(every).mkdir(parents=True,exist_ok=True); per=SHEET_COLS*SHEET_ROWS
        for pg in range(0,len(allc),per):
            cs=allc[pg:pg+per]+[np.zeros_like(allc[0])]*((-len(allc[pg:pg+per]))%SHEET_COLS); cv2.imwrite(str(Path(every)/f'frames-{order[pg][0]:05d}-{order[min(pg+per,len(allc))-1][0]:05d}.jpg'),np.vstack([np.hstack(cs[i:i+SHEET_COLS]) for i in range(0,len(cs),SHEET_COLS)]),[cv2.IMWRITE_JPEG_QUALITY,88])
    while cells and len(cells)%8: cells.append(np.zeros_like(cells[0]))
    if sheet and cells: cv2.imwrite(str(sheet),np.vstack([np.hstack(cells[i:i+8]) for i in range(0,len(cells),8)]),[cv2.IMWRITE_JPEG_QUALITY,90])
    return got==len(order) and len(raw)==got*W*H*3 and worst[0]<=MAX_VIDEO_ERR,got,worst
def build(plan,bake,version,gdir,ddir,designs,out,ids,diagnostic=False,flat_bg=False,earlier=()):
    raise RuntimeError('RETIRED LEGACY MEDIA ENTRY: no current signed studio media route')
    t0=time.time(); out=Path(out)
    if out.exists() and any(out.iterdir()): raise SystemExit(f'{out} is not empty: an assembly is never written over')
    out.mkdir(parents=True,exist_ok=True); P=planfile.load(str(plan)); G=json.loads((Path(gdir)/'guides.json').read_text()); BKE=json.loads(Path(bake).read_text()); FR=BKE['frames']; DJ=json.loads(Path(designs).read_text())
    records=dict(format='parents-1',records=parents.movement(plan,bake,version)+[r for r in DJ.get('records',[]) if r.get('type')=='design']); (out/'records.json').write_text(json.dumps(records,indent=1))
    draft=any(r.get('draft') for r in records['records'] if r['type']=='design') or (Path(ddir)/'FIXTURE.txt').is_file(); S=[]; F=[]
    packs={sha(Path(d)/'guides.json'):str(d) for d in [gdir,*earlier]}
    for sid in ids:
        if not any(x['id']==sid for x in G['shots']): F.append(rec('ASM-01','FAIL',sid,[0,0],'the guide pack holds the shot',f'the guide pack has no shot {sid}')); continue
        r=shot(P,G,gdir,bake,FR,ddir,records,out,sid,draft,diagnostic,BKE.get('places') or [],flat_bg,BKE,packs); S.append(r); F+=r['findings']
    facts={}
    blocked=any(r.get('blocked') for r in S)
    if S and all(r['export'] for r in S): W,H=G['canvas']; vf,facts=film(out,S,W,H,'blocked-diagnostic' if blocked else 'draft'); F+=vf
    else: F.append(rec('VID-01','FAIL','film',[0,0],'a video of the shots','no video was made: not every shot exported'))
    v=EX.verdict(F); rep=dict(format='assembly-1',rules=dict(assemble=RULES,exposure=EX.RULES,layers=LY.RULES),verdict=v,draft=draft,fixture=(Path(ddir)/'FIXTURE.txt').is_file(),movement=dict(sha256=sha(bake),version=version),plan=sha(plan),guides=sha(Path(gdir)/'guides.json'),records=sha(out/'records.json'),
        shots=[dict(id=r['shot'],timeline=r.get('timeline'),layers=r.get('layers'),cadence=r.get('cadence')) for r in S],film=facts,seconds=round(time.time()-t0,1),peak_memory_mb=round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024)),findings=F)
    (out/'report.json').write_text(json.dumps(rep,indent=1)); L=[f"# Assembly report: shots {', '.join(ids)}",'',f"Verdict: **{v}**"+('  (DRAFT: nothing here is approved or may be released)' if draft else ''),'',f"- movement {rep['movement']['sha256'][:12]} version {version}",f"- {rep['seconds']} s, peak memory {rep['peak_memory_mb']} MB"]
    if facts: L+=[f"- video {facts['video']}: {facts['frames']} frames, {facts['seconds']} s, {facts['canvas'][0]} x {facts['canvas'][1]}, film frames {facts['first']} to {facts['last']}",f"- contact sheet {facts['contact_sheet']} (from the decoded video)"]
    for r in S: L+=['',f"## Shot {r['shot']}, film frames {r['timeline'][0]} to {r['timeline'][1]}" if r.get('timeline') else f"## Shot {r['shot']}"]+[f'- {x}' for x in (r.get('layers') or [])]
    L+=['','## Findings that are not a pass','']+([f"- {f['rule']} {f['verdict']} | {f['shot']} | frames {f['frames']} | {f['observed']}" for f in F if f['verdict']!='PASS'] or ['- none'])+['','## Passed','']+[f"- {f['rule']} | {f['shot']} | {f['observed'][:260]}" for f in F if f['verdict']=='PASS']
    (out/'report.md').write_text('\n'.join(L)+'\n'); return rep
if __name__=='__main__':
    A=sys.argv[1:]
    diag='--diagnostic' in A; flat='--flat-bg' in A; early=[]
    if '--earlier' in A: i=A.index('--earlier'); early=A[i+1].split(','); del A[i:i+2]
    A=[x for x in A if x not in ('--diagnostic','--flat-bg')]
    if len(A)!=8: print(__doc__.split('\n')[1]); sys.exit(2)
    rep=build(*A[:7],A[7].split(','),diagnostic=diag,flat_bg=flat,earlier=early)
    for f in rep['findings']:
        if f['verdict']!='PASS': print(f"{f['rule']} {f['verdict']} | {f['shot']} | {f['observed'][:300]}")
    print(f"verdict: {rep['verdict']} ({sum(f['verdict']=='FAIL' for f in rep['findings'])} fail, {sum(f['verdict']=='NEEDS REVIEW' for f in rep['findings'])} for a person, {sum(f['verdict']=='PASS' for f in rep['findings'])} pass); {rep['seconds']} s, peak memory {rep['peak_memory_mb']} MB"); sys.exit({'PASS':0,'FAIL':1}.get(rep['verdict'],3))
