"""Shot test 1: Younghoon's strength gives out. Grey movement in our own rig, no Blender. Private test.
grey.py -> grey.mp4, keys.png, guide-A.png, guide-B.png, rig-check.json"""
import sys,os,json,math,subprocess,cv2,numpy as np
from pathlib import Path
R=Path(os.environ['PIXEL_STUDIO']); sys.path.insert(0,str(R/'pillar-10-vortex')); O=Path(__file__).parent
import scene as S; from space import V; import proxy
H=1.80; S.PEOPLE['yh']=dict(h=H,tone=120,z=0,go=0,x=0,rest=0); K=270.
P=S.P; X=.25; Y=232     # faces screen left, turned a little to us
#      t     x yaw   hip f,r,up       spine          left foot             right foot           left hand(belly)  right hand       look
KEYS=[P(0,   X,Y,(-.04,0,.87),(.42,0,1),(.14,-.15,0,0),(-.14,.15,0,0),(.24,-.02,1.00),(.30,.26,.66),(0,-14)),
 P(.40,X,Y,(-.09,.02,.86),(.34,.05,1),(.14,-.15,0,0),(-.14,.15,0,0),(.19,-.02,1.02),(.20,.30,.66),(0,-20)),
 P(.62,X,Y,(.02,.03,.76),(.55,.08,1),(.14,-.15,0,0),(-.14,.15,0,14),(.32,.00,.92),(.42,.34,.66),(0,-22)),
 P(.80,X,Y,(.12,.03,.60),(.55,.10,1),(.14,-.15,0,0),(-.16,.15,.0,34),(.42,.02,.76),(.62,.42,.62),(0,-10),ease='in'),
 P(.95,X,Y,(.02,.04,.50),(.70,.08,1),(.14,-.15,0,0),(-.36,.15,.03,55),(.34,.02,.62),(.66,.36,.28),(0,-6),ease='in'),
 P(1.10,X,Y,(.00,.04,.475),(1.15,.06,1),(.14,-.15,0,0),(-.38,.15,.035,58),(.36,.02,.52),(.70,.30,.03),(0,-30),ease='in'),
 P(1.35,X,Y,(-.02,.04,.49),(.98,.05,1),(.14,-.15,0,0),(-.38,.15,.035,58),(.34,.02,.55),(.70,.30,.03),(0,-16)),
 P(2.20,X,Y,(-.02,.04,.49),(1.04,.05,1),(.14,-.15,0,0),(-.38,.15,.035,58),(.34,.02,.54),(.70,.30,.03),(0,-22))]
S.KEYS['yh']=KEYS; END=2.4
DRAW=[0,.25,.42,.58,.67,.75,.83,.92,1.0,1.083,1.25,1.5]      # moments that get a drawing
def pose(t): return S.pose('yh',KEYS,t)
def pic(t,w=1280,h=720,bg=235):
    v=proxy.View(V(0,1.0,-30),V(0,1.0,0),40,w,h); v.k=K*30; v.tone[:]=bg; J=pose(t)
    class A:pass
    a=A(); a.on=[0,99]; a.h=H; a.d=dict(tone=120); a.body=lambda _:J; a.sit=lambda _:0; s=A(); s.actors={'yh':a}; proxy.actor(v,s,'yh',t); im=v.image().copy()
    y=int(360-K*(0-1.0)); cv2.line(im,(0,y),(w,y),(150,150,150),1); return im
ang=lambda a,b,c:180-math.degrees(math.acos(np.clip(np.dot(a-b,c-b)/np.linalg.norm(a-b)/np.linalg.norm(c-b),-1,1)))
def check():
    B=[]; prev=None; T=[i/24 for i in range(int(END*24))]
    for t in T:
        J=pose(t); add=lambda part,d:B.append(dict(time=round(t,2),body_part=part,defect=d))
        if J['miss']>.01: add('limb reach',f"misses its mark by {J['miss']*100:.1f} cm")
        for s in 'LR':
            k,e=ang(J['hip'+s],J['knee'+s],J['ank'+s]),ang(J['sh'+s],J['el'+s],J['hand'+s])
            if k>150: add('knee '+s,f'bends {k:.0f}')
            if e>150: add('elbow '+s,f'bends {e:.0f}')
            if np.dot(J['knee'+s]-(J['hip'+s]+J['ank'+s])/2,J['f'])<-.03: add('knee '+s,'bends backwards')
            for q in('toe','knee','hand','heel'):
                if J[q+s][1]<-.03: add(q+' '+s,f"{-J[q+s][1]*100:.0f} cm under the floor")
        c=J['hip']*.45+J['neck']*.40+J['head']*.08+(J['kneeL']+J['kneeR'])*.035
        sup=[J['toeL'],J['heelL'],J['toeR'],J['heelR']]+[J[q] for q in('kneeL','kneeR','handL','handR') if J[q][1]<.12]; f=J['f']; x=[np.dot(p,f) for p in sup]; m=np.dot(c,f); out=max(min(x)-m,m-max(x),0)
        if out>.05 and not .5<t<1.12: add('balance',f'{out*100:.0f} cm outside support while meant to be steady')
        if prev is not None:
            d=np.linalg.norm(J['ballL']-prev['ballL'])*100
            if d>.6: add('left foot',f'slides {d:.1f} cm')
            for q in('hip','head','handL','handR'):
                v=np.linalg.norm(J[q]-prev[q])*24
                if v>6: add(q,f'moves {v:.1f} m/s')
        prev=J
    json.dump(B,open(O/'rig-check.json','w'),indent=1); return B
if __name__=='__main__':
    b=check(); print(len(b),'faults'); [print(x) for x in b[:25]]
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','1280x720','-r','24','-i','-','-c:v','libx264','-crf','18','-pix_fmt','yuv420p',str(O/'grey.mp4')],stdin=subprocess.PIPE)
    for i in range(int(END*24)): p.stdin.write(pic(i/24).tobytes())
    p.stdin.close(); p.wait(); I=[]
    for n,t in enumerate(DRAW,1): m=pic(t)[80:680,330:1050]; I.append(m)
    for name,q in(('A',I[:6]),('B',I[6:])): cv2.imwrite(str(O/f'guide-{name}.png'),np.vstack([np.hstack(q[:3]),np.hstack(q[3:])]))
    cv2.imwrite(str(O/'keys.png'),cv2.resize(np.vstack([np.hstack(I[k:k+6]) for k in(0,6)]),None,fx=.42,fy=.42,interpolation=3))
