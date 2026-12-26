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
g3=T/'g3'; shutil.copytree(T/'g',g3); (g3/'movement.json').write_text(B2.read_text()); D3=AS.build(PLAN,B2,'test-1',g3,T/'d',ds,T/'o4b',['S2']); gj=json.loads((g3/'guides.json').read_text())
for s_ in gj['shots']: s_['movement_record'].pop('frames_sha256',None)
(g3/'guides.json').write_text(json.dumps(gj)); (g3/'movement.json').write_text(BAKE.read_text()); D4=AS.build(PLAN,B2,'test-1',g3,T/'d',ds,T/'o4c',['S2']); (g3/'movement.json').write_text(B2.read_text()); D5=AS.build(PLAN,B2,'test-1',g3,T/'d',ds,T/'o4d',['S2'])
report('ASM-N3b','the claim that a shot is unchanged cannot be faked: a pack that does not state its shot frames is believed only through its own copy of the movement file, and only when that copy has the sha256 the pack states; a swapped copy is refused',v(D4['findings'],'ASM-01')=='PASS' and v(D5['findings'],'ASM-01')=='FAIL',f"older pack with its true movement copy: ASM-01 {v(D4['findings'],'ASM-01')}; with a swapped copy: ASM-01 {v(D5['findings'],'ASM-01')} | {said(D5['findings'],'ASM-01')[:110]}")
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
PIL=WALL+[dict(id='pillar',kind='building',foot=[1.2,-1.2,1.5,-.9],h=3)]; B4=scene('bake4',PIL); plate_pack('6',B4,[]); Kp=AS.build(PLAN,B4,'test-1',T/'g6',T/'d6',ds,T/'bk-o11',['S1']); FKp=Kp['findings']
report('BKD-P2','paint the plate cannot have is measured, not hidden: with a pillar near the camera, the trucking camera sees wall and ground the guide camera could not, and ASM-07 reports that share of the frame for a person',v(FKp,'ASM-07')=='NEEDS REVIEW' and 'hidden' in said(FKp,'ASM-07') and v(FKp,'ASM-06')=='PASS',f"ASM-07 {v(FKp,'ASM-07')} | {said(FKp,'ASM-07')}")
Kx=AS.build(PLAN,B4,'test-1',T/'g5',T/'d5',ds,T/'bk-o12',['S1']); FKx=Kx['findings']
report('BKD-N3','a pack made for one set is not used with another: the guide pack of the scene without the pillar is refused against the movement file that has it, although every frame of the shot is the same',v(FKx,'ASM-01')=='FAIL' and Kx['verdict']=='FAIL',f"ASM-01 {v(FKx,'ASM-01')} | {said(FKx,'ASM-01')}")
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
