"""M5 ASSEMBLY SUITE: guide pack -> drawings -> sheet, stack, frames, video, on a made-up scene that needs no Blender and no settings.
  python3 regress/m5_assemble.py [OUT.json]
Every test builds its own files in a temporary folder. The guide pictures are painted by a stand-in painter in code (the real one is Blender);
everything after the pictures is the real code path. Exit 0 only when every test passes."""
import sys,json,copy,shutil,tempfile,hashlib,subprocess
from pathlib import Path
import numpy as np, cv2
R=Path(__file__).resolve().parent.parent; sys.path[:0]=[str(R/'finish'),str(R/'gates'),str(R/'grey3d')]
import guides as GD, assemble as AS, fixture_art as FA, exposure as EX
T=Path(tempfile.mkdtemp(prefix='m5-')); OUT=[]
def report(i,name,ok,detail): OUT.append(dict(id=i,name=name,state='ok' if ok else 'FAIL',detail=detail)); print(('ok   ' if ok else 'FAIL ')+f'{i:10}{name}  |  {detail}',flush=True)
def v(F,rule): return EX.verdict([f for f in F if f['rule']==rule]) if any(f['rule']==rule for f in F) else 'absent'
def said(F,rule): return next((f['observed'] for f in F if f['rule']==rule and f['verdict']!='PASS'),'')[:170]
if not shutil.which('ffmpeg'): print('ffmpeg is not installed: the suite cannot run (not run, not a pass)'); sys.exit(1)
# a made-up scene: two people, 16 frames, two shots of 8; the camera trucks in the first shot; "b" walks in from outside the frame in the first
def person(x,z,lift=0.0,arm=0.0):
    J=dict(hip=[x,1.0,z],neck=[x,1.5,z],head=[x,1.7,z],Lsh=[x-.2,1.45,z],Rsh=[x+.2,1.45,z],Lelbow=[x-.3,1.2+arm,z],Relbow=[x+.3,1.2,z],Lhand=[x-.35,.95+2*arm,z-.05],Rhand=[x+.35,.95,z],Lhip=[x-.1,1.0,z],Rhip=[x+.1,1.0,z],Lknee=[x-.1,.5+lift,z-.1*bool(lift)],Rknee=[x+.1,.5,z],Lankle=[x-.1,.05+lift,z],Rankle=[x+.1,.05,z])
    return {k:[round(c,4) for c in p] for k,p in J.items()}
FR=[]
for n in range(16):
    J={'a':person(-.6+.02*n,0,lift=.12*(n%2),arm=.03*n),'b':person(3.4-.3*n if n<8 else 1.0+.01*n,.6,lift=.1*((n+1)%2))}
    if n>=12: J['a']=person(-.6+.02*12,0,lift=0,arm=.36)                                     # a stands still for the last four frames
    FR.append(dict(t=n/24,n=n,what='',eye=[.05*min(n,7),1.2,-5.0],look=[.05*min(n,7),1.1,0],fov=50,roll=0,J=J,st={}))
BAKE=T/'bake.json'; BAKE.write_text(json.dumps(dict(fps=24,frames=FR,h=dict(a=1.75,b=1.75),hair=dict(a=0,b=0),places=[],stones={})))
PLAN=T/'plan.py'; PLAN.write_text("SHOTS=[dict(id='S1',t=(0.0,8/24),panel='new',beat='walk in',meet=[]),dict(id='S2',t=(8/24,16/24),panel='new',beat='stand')]\n")
class Painter:                                                    # stands in for Blender: each actor as thick grey strokes over their joints
    def jobs(s,J,name):
        for j in J:
            im=np.full((GD.H,GD.W,3),255,np.uint8) if not j.get('plate') else np.dstack([np.tile(np.linspace(60,220,GD.W,dtype=np.uint8),(GD.H,1))]*3)
            for w in j['who']:
                P=GD.actor2d(j['frame'],w)
                for p,q,wd in FA.BONES:
                    if p in P and q in P: cv2.line(im,(int(P[p][0]),int(P[p][1])),(int(P[q][0]),int(P[q][1])),(110,110,110),wd+8)
            Path(j['out']).parent.mkdir(parents=True,exist_ok=True); cv2.imwrite(j['out'],im,[cv2.IMWRITE_JPEG_QUALITY,95])
    def views(s,folder,a,b,name):
        for n in range(a,b+1): cv2.imwrite(str(Path(folder)/f'{n:04d}.jpg'),np.full((GD.H,GD.W,3),128,np.uint8))
def pack(name,shots=('S1','S2')): return GD.build(PLAN,BAKE,'test-1',T/name,list(shots),painter=Painter())
def designs(name,who=('a','b'),swap=None):
    Rr=[]
    for w in who:
        p=T/name/f'{w}.json'; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(dict(format='design-fixture-1',actor=w))); Rr.append(dict(type='design',id=f'design-fixture:{w}',sha256=hashlib.sha256(p.read_bytes()).hexdigest(),actor=(swap or {}).get(w,w),version='fixture',draft=True,status='FIXTURE'))
    q=T/name/'designs.json'; q.write_text(json.dumps(dict(format='parents-1',records=Rr))); return q
def run(name,g,d,ds,bake=BAKE): return AS.build(PLAN,bake,'test-1',T/g,T/d,ds,T/name,['S1','S2'])
M=pack('g'); C=M['check']; s1=M['shots'][0]; inb=[r['n'] for r in s1['frame_list'] if 'b' in r['in_picture']]
report('GDE-P1','the guide pack of the made-up scene: two shots of 8 film frames with the plan\'s frame numbers, the movement record of each, the camera and every joint per frame; b is outside the picture at the start of the first shot and is listed only once inside; pictures and numbers agree',[s['timeline'] for s in M['shots']]==[[0,7],[8,15]] and C['verdict']=='PASS' and inb and inb[0]>0 and s1['movement_record']['shot']=='S1' and M['movement']['sha256']==AS.sha(BAKE),f"timelines {[s['timeline'] for s in M['shots']]}; b in the picture from film frame {inb[0] if inb else None}; GDE-01 {C['verdict']}, worst miss {C['worst']['px']} px over {C['joints']} joints")
g2=T/'g2'; shutil.copytree(T/'g',g2); f=g2/s1['frame_list'][5]['files']['actors']['a']; im=cv2.imread(str(f)); cv2.imwrite(str(f),np.roll(im,90,axis=1)); bad=GD.agree(g2,json.loads((g2/'guides.json').read_text()))
report('GDE-N1','a guide picture that does not show the baked pose is caught: one actor picture moved 90 pixels sideways fails the agreement check',bad['verdict']=='FAIL' and bad['worst']['px']>14,f"GDE-01 {bad['verdict']}, worst miss {bad['worst']}")
FA.build(T/'g',T/'d'); ds=designs('ds'); A=run('o1','g','d',ds); F=A['findings']; film=A['film']; lay={l['name']:l for l in json.loads((T/'o1'/'S1'/'sheet.json').read_text())['layers']}; st=json.loads((T/'o1'/'S1'/'stack.json').read_text()); placed=any('place' in l for l in st['layers']); offb=[m for m in lay['b']['motion'] if m['motion']=='off']; hold=[m for l in json.loads((T/'o1'/'S2'/'sheet.json').read_text())['layers'] if l['name']=='a' for m in l['motion'] if m['motion']=='hold']
report('ASM-P1','the whole chain on fixture drawings: both shots assemble, nothing fails, and the verdict is NEEDS REVIEW (never PASS) because the designs are drafts; the video has all 16 frames and each decoded frame is the exported frame; b is declared out of the picture before they walk in; a held drawing is moved by the trucking camera; the four frames a stands still are a hold with the measured reason; the time and memory are reported',A['verdict']=='NEEDS REVIEW' and not any(f['verdict']=='FAIL' for f in F) and v(F,'VID-01')=='PASS' and film['frames']==16 and v(F,'EXP-06')=='NEEDS REVIEW' and bool(offb) and placed and bool(hold) and A['seconds']>0 and A['peak_memory_mb']>0 and A['draft'] and (T/'o1'/'film'/'contact-sheet.jpg').is_file(),f"verdict {A['verdict']}, {sum(f['verdict']=='FAIL' for f in F)} fail; video {film.get('frames')} frames, worst frame error {film.get('worst_frame_error')}; b off on frames {[(m['first'],m['last']) for m in offb]}; placement used: {placed}; hold: {[(m['first'],m['last']) for m in hold]}; {A['seconds']} s, {A['peak_memory_mb']} MB")
d2=T/'d2'; shutil.copytree(T/'d',d2); first=sorted((d2/'S1'/'a').iterdir())[0]; first.unlink(); B=run('o2','g','d2',ds); FB=B['findings']
report('ASM-N1','a missing drawing stops the film: with the first drawing of an actor gone, ASM-02 and the sheet fail, the shot is not exported and no video is made',v(FB,'ASM-02')=='FAIL' and v(FB,'EXP-02')=='FAIL' and v(FB,'VID-01')=='FAIL' and not (T/'o2'/'film').exists() and B['verdict']=='FAIL',f"ASM-02 {v(FB,'ASM-02')} | {said(FB,'ASM-02')[:80]}; EXP-02 {v(FB,'EXP-02')}; VID-01 {v(FB,'VID-01')} | {said(FB,'VID-01')[:60]}")
Cc=run('o3','g2','d',ds); FC=Cc['findings']
report('ASM-N2','a guide pack changed after it was made is stale: the shot whose guide picture changed fails ASM-01 and nothing of it is assembled',v([f for f in FC if f['shot']=='S1'],'ASM-01')=='FAIL' and not (T/'o3'/'S1'/'sheet.json').exists() and Cc['verdict']=='FAIL',f"S1 ASM-01 {v([f for f in FC if f['shot']=='S1'],'ASM-01')} | {said(FC,'ASM-01')[:110]}")
B2=T/'bake2.json'; fr2=copy.deepcopy(FR); fr2[3]['J']['a']['Lhand'][1]+=.2; B2.write_text(json.dumps(dict(fps=24,frames=fr2,h=dict(a=1.75,b=1.75),hair=dict(a=0,b=0),places=[],stones={}))); D_=run('o4','g','d',ds,bake=B2); FD=D_['findings']; s1=[f for f in FD if f['shot']=='S1']; s2=[f for f in FD if f['shot']=='S2']; note=next((f['observed'] for f in s2 if f['rule']=='ASM-01'),'')
report('ASM-N3','drawings made over one version of the movement cannot be assembled against another: with one hand moved in one frame of the first shot, that shot fails ASM-01; the second shot, whose frames are the same ones, still stands, and the report says the file changed elsewhere',v(s1,'ASM-01')=='FAIL' and v(s2,'ASM-01')=='PASS' and 'not in this shot' in note and D_['verdict']=='FAIL',f"S1 ASM-01 {v(s1,'ASM-01')} | {said(s1,'ASM-01')[:90]}; S2 ASM-01 {v(s2,'ASM-01')} | {note[:120]}")
g3=T/'g3'; shutil.copytree(T/'g',g3); (g3/'movement.json').write_text(B2.read_text()); D3=AS.build(PLAN,B2,'test-1',g3,T/'d',ds,T/'o4b',['S2'])       # the pack still states the shot's frames; its copy of the movement is a different file
g4=T/'g4'; shutil.copytree(T/'g',g4); (g4/'movement.json').unlink(); D6=AS.build(PLAN,B2,'test-1',g4,T/'d',ds,T/'o4e',['S2'])                               # the pack still states the shot's frames; it has no copy of the movement at all
gj=json.loads((g3/'guides.json').read_text())
for s_ in gj['shots']: s_['movement_record'].pop('frames_sha256',None)
(g3/'guides.json').write_text(json.dumps(gj)); (g3/'movement.json').write_text(BAKE.read_text()); D4=AS.build(PLAN,B2,'test-1',g3,T/'d',ds,T/'o4c',['S2']); (g3/'movement.json').write_text(B2.read_text()); D5=AS.build(PLAN,B2,'test-1',g3,T/'d',ds,T/'o4d',['S2'])
report('ASM-N3b','the claim that a shot is unchanged cannot be faked, and is not taken on the pack\'s word: against a changed movement file a pack stands for an untouched shot only through its own copy of the old movement, and only when that copy has the sha256 the pack states. With the true copy it passes; with the copy missing, or swapped, it fails, whether or not the pack still states the frames of the shot',v(s2,'ASM-01')=='PASS' and v(D4['findings'],'ASM-01')=='PASS' and v(D5['findings'],'ASM-01')=='FAIL' and v(D3['findings'],'ASM-01')=='FAIL' and v(D6['findings'],'ASM-01')=='FAIL' and 'missing' in said(D6['findings'],'ASM-01'),f"true copy: ASM-01 {v(s2,'ASM-01')}; true copy, frames not stated: {v(D4['findings'],'ASM-01')}; swapped copy, frames stated: {v(D3['findings'],'ASM-01')}; no copy, frames stated: {v(D6['findings'],'ASM-01')} | {said(D6['findings'],'ASM-01')[-95:]}; swapped copy, frames not stated: {v(D5['findings'],'ASM-01')}")
# the painted background: a set with a wall, a plate with one mark on the ground and one on the wall, and a trucking camera
import backdrop as BK, cam as CAM
WALL=[dict(id='wall',kind='wall',foot=[-10,8,10,8.5],h=4),dict(id='paving',kind='floor',foot=[-20,-20,20,8],h=.0001)]
def scene(name,places): p=T/f'{name}.json'; p.write_text(json.dumps(dict(fps=24,frames=FR,h=dict(a=1.75,b=1.75),hair=dict(a=0,b=0),places=places,stones={}))); return p
def plate_pack(name,bake,marks):
    GD.build(PLAN,bake,'test-1',T/f'g{name}',['S1','S2'],painter=Painter()); d=T/f'd{name}'; shutil.copytree(T/'d',d); gj=json.loads((T/f'g{name}'/'guides.json').read_text()); Cg=gj['shots'][0]['bg']['guide_camera']
    pl=np.dstack([np.tile(np.linspace(70,150,2560,dtype=np.uint8),(1440,1))]*3); pl[::40]=(60,60,60); pl[:,::40]=(60,60,60)
    for p,col in marks: gx,gy,_=BK.to_guide(Cg,(GD.W,GD.H),np.array(p,float)); cv2.circle(pl,(int(round(gx*2-.5)),int(round(gy*2-.5))),10,col,-1,cv2.LINE_AA)
    cv2.imwrite(str(d/'S1'/'bg'/'bg.png'),pl); return gj
def mark(im,col):
    m=(np.abs(im.astype(int)-np.array(col)).sum(axis=2)<90); ys,xs=np.nonzero(m); return np.array([xs.mean()+.5,ys.mean()+.5]) if len(xs)>20 else None
GP,WP=(0.5,0,1.5),(0.5,1.6,8.0); RED,BLUE=(0,0,255),(255,0,0); B3=scene('bake3',WALL); plate_pack('5',B3,[(GP,RED),(WP,BLUE)])
def true_px(n,p): c=FR[n]; return CAM.project(np.array(c['eye'],float),np.array(c['look'],float),c['fov'],0,np.array(p,float),GD.W,GD.H)[0][:2]
K=AS.build(PLAN,B3,'test-1',T/'g5',T/'d5',ds,T/'bk-o8',['S1']); FK=K['findings']; bgs=sorted((T/'bk-o8'/'S1'/'drawings'/'bg').glob('*.png')); first,last=cv2.imread(str(bgs[0])),cv2.imread(str(bgs[-1])); nl=int(bgs[-1].stem.split('-')[1])
err=[float(np.linalg.norm(mark(im,col)-true_px(n,p))) for im,n in ((first,0),(last,nl)) for p,col in ((GP,RED),(WP,BLUE))]; mvg=float(np.linalg.norm(mark(last,RED)-mark(first,RED))); mvw=float(np.linalg.norm(mark(last,BLUE)-mark(first,BLUE)))
report('BKD-P1','the painted plate is laid on the set and seen from each frame\'s camera: a mark painted on the ground and a mark painted on the wall both appear where the camera of the frame sees those spots, at the first and the last background picture of a trucking shot, and the ground mark travels further across the picture than the wall mark',max(err)<=1.5 and mvg>mvw+20 and v(FK,'ASM-06')=='PASS' and v(FK,'ASM-07')=='PASS' and v(FK,'ASM-05')=='PASS',f"marks found {', '.join(f'{e:.2f}' for e in err)} px from the camera's own projection (found in the exported pictures, not in the map); the ground mark moved {mvg:.1f} px, the wall mark {mvw:.1f} px; ASM-06 {v(FK,'ASM-06')} | {next(f['observed'] for f in FK if f['rule']=='ASM-06')[:230]}")
Kf=AS.build(PLAN,B3,'test-1',T/'g5',T/'d5',ds,T/'bk-o9',['S1'],flat_bg=True); FKf=Kf['findings']
report('BKD-N1','one flat crop is refused where it would be seen: on the same trucking shot, asking for the flat fallback fails ASM-06 with the measured slide, the shot is not exported and no video is made',v(FKf,'ASM-06')=='FAIL' and not (T/'bk-o9'/'S1'/'frames').exists() and not (T/'bk-o9'/'film').exists() and Kf['verdict']=='FAIL',f"ASM-06 {v(FKf,'ASM-06')} | {said(FKf,'ASM-06')}")
orig=BK.rays; BK.rays=lambda C,W,H:(lambda e,R:(e,np.roll(R,3*max(1,W//GD.W),axis=1)))(*orig(C,W,H)); Kb=AS.build(PLAN,B3,'test-1',T/'g5',T/'d5',ds,T/'bk-o10',['S1']); BK.rays=orig; FKb=Kb['findings']
report('BKD-N2','the anchor check is not the projection checking itself: with the background built 3 pixels off, the anchors are found 3 pixels from where the camera\'s own projection (the rule the joints use) puts them, and ASM-06 fails',v(FKb,'ASM-06')=='FAIL' and Kb['verdict']=='FAIL',f"ASM-06 {v(FKb,'ASM-06')} | {said(FKb,'ASM-06')}")
PIL=WALL+[dict(id='pillar',kind='building',foot=[1.4,2.6,3.4,3.6],h=4)]; B4=scene('bake4',PIL); plate_pack('6',B4,[]); Kp=AS.build(PLAN,B4,'test-1',T/'g6',T/'d6',ds,T/'bk-o11',['S1']); FKp=Kp['findings']
report('BKD-P2','paint the plate cannot have is measured, not hidden: with a pillar near the camera, the trucking camera sees wall and ground the guide camera could not, and ASM-07 reports that share of the frame for a person',v(FKp,'ASM-07')=='NEEDS REVIEW' and 'hidden' in said(FKp,'ASM-07') and v(FKp,'ASM-06')=='PASS',f"ASM-07 {v(FKp,'ASM-07')} | {said(FKp,'ASM-07')}")
Kx=AS.build(PLAN,B4,'test-1',T/'g5',T/'d5',ds,T/'bk-o12',['S1']); FKx=Kx['findings']
report('BKD-N3','a pack made for one set is not used with another: the guide pack of the scene without the pillar is refused against the movement file that has it, although every frame of the shot is the same',v(FKx,'ASM-01')=='FAIL' and Kx['verdict']=='FAIL',f"ASM-01 {v(FKx,'ASM-01')} | {said(FKx,'ASM-01')}")
Cr=dict(eye=[0,2,-5],look=[0,1,0],fov=50,roll=15); gxr,gyr,_,_,_=BK.look(Cr,(160,90),Cr,(160,90),[]); px_,py_=np.meshgrid(np.arange(160)+.5,np.arange(90)+.5); ident=float(np.max(np.hypot(gxr-px_,gyr-py_)))
pts=[(0.5,0,1.5),(-2,0,3),(1,1.6,8),(3,.4,0)]; indep=max(float(np.linalg.norm(np.array(BK.to_guide(Cr,(160,90),np.array(p_,float))[:2])-CAM.project(np.array(Cr['eye'],float),np.array(Cr['look'],float),50,15,np.array(p_,float),160,90)[0][:2])) for p_ in pts)
report('BKD-P4','a guide camera that is rolled is read as rolled: a camera looking at its own picture (15 degrees of roll) maps every pixel to itself, and where the background code puts four world points in that picture is where the camera rule the joints use puts them (two separate pieces of code)',ident<.01 and indep<.01,f"identity error {ident:.4f} px (23.8 px before the fix); against cam.project {indep:.4f} px")
e0=np.array(json.loads((T/'g5'/'guides.json').read_text())['shots'][0]['bg']['guide_camera']['eye'],float); an=np.array(FR[0]['J']['a']['Lankle'],float); mid=an+(e0-an)*.4
SH=WALL+[dict(id='crate',kind='building',foot=[float(mid[0])-.2,float(mid[2])-.2,float(mid[0])+.2,float(mid[2])+.2],h=3)]; B5=scene('bake5',SH); plate_pack('U',B5,[]); Ks=AS.build(PLAN,B5,'test-1',T/'gU',T/'dU',ds,T/'bk-o13',['S1']); FKs=Ks['findings']
report('BKD-N4','what an actor stands on is not made up: with a crate between the guide camera and the ground under a\'s feet, that ground has no paint of its own, and ASM-07 FAILS and names the actor and frame (the same amount of missing paint away from any foot is only for a person: BKD-P2)',v(FKs,'ASM-07')=='FAIL' and "foot has no paint" in said(FKs,'ASM-07') and Ks['verdict']=='FAIL',f"ASM-07 {v(FKs,'ASM-07')} | {said(FKs,'ASM-07')}")
# a drawing of two actors together, lineage of each layer, world props, a far and a ground plate, every decoded frame on a sheet
def gsha(g): return hashlib.sha256((T/g/'guides.json').read_bytes()).hexdigest()
def over_(d,sid,layer,g): (T/d/sid/layer/'drawn-over.json').write_text(json.dumps(dict(guides_sha256=gsha(g))))
def together(d):
    D_=T/d/'S2'; (D_/'a+b').mkdir()
    last={}                                                       # one drawing of both on every frame either was drawn on; the one not redrawn there is as last drawn
    for n in sorted({f.stem.split('-')[1] for w in 'ab' for f in (D_/w).glob(f'{w}-*.png')}):
        for w in 'ab':
            if (D_/w/f'{w}-{n}.png').is_file(): last[w]=cv2.imread(str(D_/w/f'{w}-{n}.png'),cv2.IMREAD_UNCHANGED).astype(np.float32)
        A_=last.get('a'); B_=last.get('b'); O_=A_ if B_ is None else B_ if A_ is None else None
        if O_ is None: al=A_[...,3:]/255; O_=np.dstack([A_[...,:3]*al+B_[...,:3]*(1-al),np.maximum(A_[...,3],B_[...,3])])
        cv2.imwrite(str(D_/'a+b'/f'a+b-{n}.png'),O_.astype(np.uint8))
shutil.copytree(T/'d',T/'d7'); together('d7'); shutil.rmtree(T/'d7'/'S2'/'a'); shutil.rmtree(T/'d7'/'S2'/'b'); Gp=AS.build(PLAN,BAKE,'test-1',T/'g',T/'d7',ds,T/'grp1',['S2']); FG=Gp['findings']; shg=json.loads((T/'grp1'/'S2'/'sheet.json').read_text()); lg=next(l for l in shg['layers'] if l['name']=='a+b'); dg=next(d_ for d_ in shg['drawings'] if d_['id'].startswith('a+b-'))
report('GRP-P1','two actors who hold each other may be one drawing: the layer a+b names both actors, each of its drawings names the design of each of them and the movement of the shot, the shot assembles with nothing failed and the verdict stays NEEDS REVIEW (drafts)',sorted(lg.get('actors') or [])==['a','b'] and len(dg['parents']['designs'])==2 and v(FG,'EXP-06')=='NEEDS REVIEW' and v(FG,'ASM-02')=='PASS' and Gp['verdict']=='NEEDS REVIEW' and (T/'grp1'/'film'/'draft.mp4').is_file(),f"layer a+b actors {lg.get('actors')}, {len(dg['parents']['designs'])} design parents a drawing; EXP-06 {v(FG,'EXP-06')}, ASM-02 {v(FG,'ASM-02')}, verdict {Gp['verdict']}")
Gn=AS.build(PLAN,BAKE,'test-1',T/'g',T/'d7',designs('ds3',who=('a',)),T/'grp2',['S2']); FGn=Gn['findings']
report('GRP-N1','a drawing of two actors needs the design of each: with only one design on record, EXP-06 fails and names what is missing',v(FGn,'EXP-06')=='FAIL' and Gn['verdict']=='FAIL',f"EXP-06 {v(FGn,'EXP-06')} | {said(FGn,'EXP-06')}")
shutil.copytree(T/'d',T/'d8'); together('d8'); Gc=AS.build(PLAN,BAKE,'test-1',T/'g',T/'d8',ds,T/'grp3',['S2']); FGc=Gc['findings']
report('GRP-N2','an actor is not drawn twice: a alone and a inside a+b on the same shot fails ASM-02',v(FGc,'ASM-02')=='FAIL' and 'alone and also inside' in said(FGc,'ASM-02'),f"ASM-02 {v(FGc,'ASM-02')} | {said(FGc,'ASM-02')}")
GD.build(PLAN,B2,'test-1',T/'gN',['S1','S2'],painter=Painter()); shutil.copytree(T/'d',T/'d9'); over_('d9','S1','a','g'); over_('d9','S1','b','g'); Ls=AS.build(PLAN,B2,'test-1',T/'gN',T/'d9',ds,T/'lin1',['S1'],earlier=[T/'g']); FLs=Ls['findings']
report('LIN-N1','when one actor is changed, that actor\'s layer falls and nothing else: a\'s hand was moved after the drawings were made over the earlier pack; a\'s layer is STALE and the shot fails, and b is not named',v(FLs,'ASM-08')=='FAIL' and 'a: STALE' in said(FLs,'ASM-08') and 'b: STALE' not in said(FLs,'ASM-08') and Ls['verdict']=='FAIL' and not (T/'lin1'/'film').exists(),f"ASM-08 {v(FLs,'ASM-08')} | {said(FLs,'ASM-08')}")
FA.build(T/'gN',T/'dN'); shutil.copytree(T/'d9',T/'d10'); shutil.rmtree(T/'d10'/'S1'/'a'); shutil.copytree(T/'dN'/'S1'/'a',T/'d10'/'S1'/'a'); over_('d10','S1','a','gN'); Lk=AS.build(PLAN,B2,'test-1',T/'gN',T/'d10',ds,T/'lin2',['S1'],earlier=[T/'g']); FLk=Lk['findings']; kept=next((f['observed'] for f in FLk if f['rule']=='ASM-08'),'')
report('LIN-P1','the unchanged actor\'s drawings are not made again: with a redrawn over the new pack and b still on the drawings made over the earlier one, ASM-08 passes and says b stands because b\'s own joints and the camera are unchanged; the shot assembles',v(FLk,'ASM-08')=='PASS' and 'b (pack' in kept and Lk['verdict']=='NEEDS REVIEW' and (T/'lin2'/'film'/'draft.mp4').is_file(),f"ASM-08 {v(FLk,'ASM-08')} | {kept[:150]}; verdict {Lk['verdict']}")
def haired(B_,dx):
    B_=copy.deepcopy(B_)
    for f_ in B_['frames']:
        if 'b' in f_['J']: h_=f_['J']['b']['head']; f_['J']['b']['hair']=[[h_[0]+dx*k,h_[1]-.08*k,h_[2]] for k in (1,2,3)]
    return B_
H0,H1,H2=T/'h0.json',T/'h1.json',T/'h2.json'; H0.write_text(json.dumps(haired(json.loads(Path(B2).read_text()),.02))); H1.write_text(json.dumps(haired(json.loads(Path(B2).read_text()),.05)))
GD.build(PLAN,H0,'test-1',T/'gH0',['S1','S2'],painter=Painter()); GD.build(PLAN,H1,'test-1',T/'gH1',['S1','S2'],painter=Painter()); FA.build(T/'gH0',T/'dH'); over_('dH','S1','a','gH0'); over_('dH','S1','b','gH0'); Lh=AS.build(PLAN,H1,'test-1',T/'gH1',T/'dH',ds,T/'lin4',['S1'],earlier=[T/'gH0']); FLh=Lh['findings']; oh=next((f['observed'] for f in FLh if f['rule']=='ASM-08'),'')
report('LIN-R1','only the hair guide of an actor moved (their body and the camera are the same joints on every frame, because something they did BEFORE the shot changed): the layer is not thrown away and not waved through; ASM-08 sends it to a person with the distance in pixels, and the shot still assembles',v(FLh,'ASM-08')=='NEEDS REVIEW' and 'only the hair guide differs' in oh and ' px ' in oh and 'a (pack' in oh and (T/'lin4'/'film'/'draft.mp4').is_file(),f"ASM-08 {v(FLh,'ASM-08')} | {oh[:330]}")
def retopo(src,keep):
    B_=json.loads(Path(src).read_text())
    for f_ in B_['frames']:
        if 'b' in f_['J']: h_=f_['J']['b']['hair']; f_['J']['b']['hair']=(h_+[[h_[-1][0],h_[-1][1]-.08,h_[-1][2]]])[:keep] if keep else []
    return B_
TP={}
for nm,keep in (('missing',0),('truncated',2),('extra',4)):
    Hx=T/f'h-{nm}.json'; Hx.write_text(json.dumps(retopo(H0,keep))); GD.build(PLAN,Hx,'test-1',T/f'gH-{nm}',['S1'],painter=Painter()); Lx=AS.build(PLAN,Hx,'test-1',T/f'gH-{nm}',T/'dH',ds,T/f'lin5-{nm}',['S1'],earlier=[T/'gH0']); TP[nm]=(v(Lx['findings'],'ASM-08'),said(Lx['findings'],'ASM-08'),(T/f'lin5-{nm}'/'film').exists())
H3=T/'h3.json'; H3.write_text(json.dumps(haired(json.loads(Path(B2).read_text()),.0201))); GD.build(PLAN,H3,'test-1',T/'gH3',['S1'],painter=Painter()); Lt=AS.build(PLAN,H3,'test-1',T/'gH3',T/'dH',ds,T/'lin6',['S1'],earlier=[T/'gH0']); FLt=Lt['findings']
report('LIN-N3','FOUND BY DOT in 5125767: a hair guide whose points were missing, cut short or added to passed, because only points that had a partner were measured. Now each of the three is STALE and the shot fails with no video; the same three points moved by less than half a pixel still pass',all(x[0]=='FAIL' and 'not the same guide' in x[1] and not x[2] for x in TP.values()) and v(FLt,'ASM-08')=='PASS',' ; '.join(f"{k}: {x[0]}" for k,x in TP.items())+f" | {TP['truncated'][1][:230]} | same three points, a hair's breadth moved: {v(FLt,'ASM-08')}")
shutil.copytree(T/'d10',T/'d11'); (T/'d11'/'S1'/'b'/'drawn-over.json').unlink(); Lu=AS.build(PLAN,B2,'test-1',T/'gN',T/'d11',ds,T/'lin3',['S1'],earlier=[T/'g']); FLu=Lu['findings']
report('LIN-N2','with several packs given, a layer that does not say which one it was drawn over is not guessed at: ASM-08 fails',v(FLu,'ASM-08')=='FAIL' and 'does not say which' in said(FLu,'ASM-08'),f"ASM-08 {v(FLu,'ASM-08')} | {said(FLu,'ASM-08')}")
STN={'stone 0':[.3,.2,.3],'stone 1':[.2,.12,.2]}; SP={'stone 0':[1.4,.1,1.0,0],'stone 1':[-1.2,.06,2.2,30]}; frp=copy.deepcopy(FR)
for f_ in frp: f_['st']=SP
B5=T/'bake5.json'; B5.write_text(json.dumps(dict(fps=24,frames=frp,h=dict(a=1.75,b=1.75),hair=dict(a=0,b=0),places=WALL,stones=STN)))
def props_pack(name,extra=None,drop=None,ids=('stone 0','stone 1')):
    g=f'g{name}'; d=T/f'd{name}'
    if not (T/g).exists(): GD.build(PLAN,B5,'test-1',T/g,['S1','S2'],painter=Painter())
    shutil.copytree(T/'d',d); (d/'S1'/'props').mkdir()
    for n in range(8):
        if n==drop: continue
        im=np.zeros((GD.H,GD.W,4),np.uint8); c=frp[n]
        for i,p in SP.items(): xy=CAM.project(np.array(c['eye'],float),np.array(c['look'],float),c['fov'],0,np.array(p[:3],float),GD.W,GD.H)[0]; cv2.circle(im,(int(xy[0]),int(xy[1])),9,(90,90,100,255),-1)
        if extra: cv2.circle(im,extra,9,(90,90,100,255),-1)
        cv2.imwrite(str(d/'S1'/'props'/f'props-{n:04d}.png'),im)
    (d/'S1'/'props'/'props.json').write_text(json.dumps(dict(entities=list(ids)))); return g,f'd{name}'
g_,d_=props_pack('p1'); Pp=AS.build(PLAN,B5,'test-1',T/g_,T/d_,ds,T/'prp1',['S1']); FPp=Pp['findings']; stp=json.loads((T/'prp1'/'S1'/'stack.json').read_text())['layers']
report('PRP-P1','loose things of the world are their own typed layer: the prop pictures name the things they draw, each thing has paint where the camera of the frame sees it, the layer lies straight over the background and under every actor, and a picture repeated while nothing moves is held, not counted again',v(FPp,'ASM-09')=='PASS' and [l['name'] for l in stp[:2]]==['bg','props'] and stp[1]['kind']=='background-overlay' and v(FPp,'EXP-04')!='FAIL' and Pp['verdict']=='NEEDS REVIEW',f"ASM-09 {v(FPp,'ASM-09')} | {next(f['observed'] for f in FPp if f['rule']=='ASM-09')[:170]}; bottom of the stack: {[l['name'] for l in stp[:2]]}")
g_,d_=props_pack('p2',extra=(200,150)); Ps=AS.build(PLAN,B5,'test-1',T/g_.replace('p2','p1'),T/d_,ds,T/'prp2',['S1']); FPs=Ps['findings']
report('PRP-N1','rocks scattered where the scene has none are seen: a patch of paint far from every loose thing of the movement file makes ASM-09 NEEDS REVIEW',v(FPs,'ASM-09')=='NEEDS REVIEW' and '8 patch(es) of paint lie where the scene has no loose thing' in next(f['observed'] for f in FPs if f['rule']=='ASM-09'),f"ASM-09 {v(FPs,'ASM-09')} | {said(FPs,'ASM-09')}")
g_,d_=props_pack('p3',ids=('stone 0','stone 9')); Pg=AS.build(PLAN,B5,'test-1',T/'gp1',T/d_,ds,T/'prp3',['S1']); FPg=Pg['findings']; g_,d_=props_pack('p4',drop=3); Pm=AS.build(PLAN,B5,'test-1',T/'gp1',T/d_,ds,T/'prp4',['S1']); FPm=Pm['findings']
report('PRP-N2','a prop layer cannot name a thing the scene does not hold, and cannot skip a frame while the camera moves: each fails ASM-09',v(FPg,'ASM-09')=='FAIL' and v(FPm,'ASM-09')=='FAIL',f"unknown thing: ASM-09 {v(FPg,'ASM-09')} | {said(FPg,'ASM-09')[:90]}; missing frame: ASM-09 {v(FPm,'ASM-09')} | {said(FPm,'ASM-09')[:110]}")
gj5=json.loads((T/'g5'/'guides.json').read_text()); Cg5=gj5['shots'][0]['bg']['guide_camera']; shutil.copytree(T/'d',T/'d12'); far=np.dstack([np.tile(np.linspace(70,150,2560,dtype=np.uint8),(1440,1))]*3); far[::40]=(60,60,60); gnd=np.zeros((1440,2560,4),np.uint8); eg,Rg=BK.rays(Cg5,2560,1440); _,wg=BK.hit(eg,Rg,WALL); gnd[wg==1]=(120,140,120,255)
for p,col,img in ((GP,RED,gnd),(WP,BLUE,far)): gx,gy,_=BK.to_guide(Cg5,(GD.W,GD.H),np.array(p,float)); cv2.circle(img,(int(round(gx*2-.5)),int(round(gy*2-.5))),10,col+((255,) if img.shape[2]==4 else ()),-1,cv2.LINE_AA)
cv2.imwrite(str(T/'d12'/'S1'/'bg'/'far.png'),far); cv2.imwrite(str(T/'d12'/'S1'/'bg'/'ground.png'),gnd); K2=AS.build(PLAN,B3,'test-1',T/'g5',T/'d12',ds,T/'bg2',['S1']); FK2=K2['findings']; b2=sorted((T/'bg2'/'S1'/'drawings'/'bg').glob('*.png')); f2,l2=cv2.imread(str(b2[0])),cv2.imread(str(b2[-1])); n2=int(b2[-1].stem.split('-')[1]); e2=[float(np.linalg.norm(mark(im,col)-true_px(n,p))) for im,n in ((f2,0),(l2,n2)) for p,col in ((GP,RED),(WP,BLUE))]
report('BKD-P3','a far plate and a ground plate are used together: the ground plate on the ground where it has paint, the far plate everywhere else; the mark on each is found where the camera of the frame sees that spot',max(e2)<=1.5 and v(FK2,'ASM-06')=='PASS' and 'far.png and ground.png' in next(f['observed'] for f in FK2 if f['rule']=='ASM-05'),f"marks found {', '.join(f'{e:.2f}' for e in e2)} px from the camera's own projection; ASM-05 | {next(f['observed'] for f in FK2 if f['rule']=='ASM-05')[:110]}")
pages=sorted((T/'o1'/'film'/'every-frame').glob('*.jpg')); pim=cv2.imread(str(pages[0])) if pages else None
report('SHT-P1','every decoded frame is put on a sheet with its shot, film frame and time, not a pick of them: the 16 frames of the two shots are on the sheet the report names',len(pages)==1 and pages[0].name=='frames-00000-00015.jpg' and pim.shape[:2]==(2*GD.H//4,8*GD.W//4) and A['film'].get('every_frame_sheets')==['film/every-frame/frames-00000-00015.jpg'],f"{[p.name for p in pages]}, {pim.shape[1]} by {pim.shape[0]} (8 across, 2 rows of {GD.W//4} by {GD.H//4})")
ds2=designs('ds2',swap={'a':'b'}); E_=run('o5','g','d',ds2); FE=E_['findings']
report('ASM-N4','a layer cannot borrow another actor\'s design: with no design record for a on file, a\'s drawings name no design and EXP-06 fails',v(FE,'EXP-06')=='FAIL' and E_['verdict']=='FAIL',f"EXP-06 {v(FE,'EXP-06')} | {said(FE,'EXP-06')[:110]}")
d3=T/'d3'; shutil.copytree(T/'d',d3); (d3/'S1'/'dragon').mkdir(); shutil.copyfile(sorted((d3/'S1'/'a').iterdir())[0],d3/'S1'/'dragon'/'dragon-0000.png'); G_=run('o6','g','d3',ds); FG=G_['findings']
report('ASM-N5','a folder of drawings that is not a layer of the shot is not silently dropped: ASM-02 fails and names it',v(FG,'ASM-02')=='FAIL' and 'dragon' in said(FG,'ASM-02'),f"ASM-02 {v(FG,'ASM-02')} | {said(FG,'ASM-02')[:110]}")
d4=T/'d4'; shutil.copytree(T/'d',d4); fs=sorted((d4/'S1'/'a').iterdir()); shutil.copyfile(fs[0],d4/'S1'/'a'/'a-0001.png'); K=run('o8','g','d4',ds); FK=K['findings']
K2=AS.build(PLAN,BAKE,'test-1',T/'g',d4,ds,T/'o9',['S1','S2'],diagnostic=True); m9=cv2.imread(str(T/'o9'/'S1'/'frames'/'frame_00000.png')); red=m9 is not None and bool((m9[-12,:,2]>150).mean()>.6 and (m9[-12,:,1]<60).mean()>.6)
report('ASM-N6','a shot that fails any check is not exported, and no video is made: with one drawing delivered twice under two names EXP-04 fails and nothing is exported; asked for a diagnostic, the frames are exported with a red BLOCKED bar, the video is named blocked-diagnostic, and the verdict stays FAIL',v(FK,'EXP-04')=='FAIL' and v(FK,'EXPORT-01')=='FAIL' and not (T/'o8'/'film').exists() and not (T/'o8'/'S1'/'frames').exists() and K2['verdict']=='FAIL' and (T/'o9'/'film'/'blocked-diagnostic.mp4').is_file() and not (T/'o9'/'film'/'draft.mp4').exists() and red,f"plain: EXP-04 {v(FK,'EXP-04')}, EXPORT-01 {v(FK,'EXPORT-01')}, video made: {(T/'o8'/'film').exists()}; diagnostic: verdict {K2['verdict']}, video {K2['film'].get('video')}, red bar on frame: {red}")
vid=T/'o1'/'film'/'draft.mp4'; order=[(n,'S1' if n<8 else 'S2',T/'o1'/('S1' if n<8 else 'S2')/'frames'/f'frame_{n%8:05d}.png') for n in range(16)]; ok0,got0,w0=AS.video_check(vid,order,GD.W,GD.H)
sw=list(order); sw[5],sw[6]=(5,'S1',order[6][2]),(6,'S1',order[5][2]); ok1,_,w1=AS.video_check(vid,sw,GD.W,GD.H); ok2,got2,_=AS.video_check(vid,order[:-1],GD.W,GD.H)
tp=T/'tamper.png'; im=cv2.imread(str(order[3][2])); cv2.rectangle(im,(300,200),(800,560),(255,255,255),-1); cv2.imwrite(str(tp),im); tm=list(order); tm[3]=(3,'S1',tp); ok3,_,w3=AS.video_check(vid,tm,GD.W,GD.H)
report('VID-N1','the video check has teeth: the real video passes against its own exported frames; it fails when two frames are in the wrong order, when the video has a frame more than was exported, and when one exported frame is not the picture in the video',ok0 and got0==16 and not ok1 and not ok2 and not ok3,f"own frames: {ok0} (worst {w0[0]:.2f}); two frames swapped: {ok1} (worst {w1[0]:.2f} at {w1[1]}); one frame too many: {ok2} ({got2} decoded, 15 expected); one frame painted over: {ok3} (worst {w3[0]:.2f} at {w3[1]})")
ok=sum(o['state']=='ok' for o in OUT); bad=[o['id'] for o in OUT if o['state']!='ok']; print(f"M5 assembly suite: {ok} of {len(OUT)} passed"+(f"; FAILED: {', '.join(bad)}" if bad else ''))
if len(sys.argv)>1: Path(sys.argv[1]).parent.mkdir(parents=True,exist_ok=True); Path(sys.argv[1]).write_text(json.dumps(dict(suite='m5-assemble',rules=dict(assemble=AS.RULES,guides=GD.FORMAT),passed=ok,of=len(OUT),tests=OUT),indent=1))
shutil.rmtree(T,ignore_errors=True); sys.exit(0 if not bad else 1)
