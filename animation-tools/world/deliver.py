"""deliver.py WORLD.json OUT : refuses a world that fails its gate. Makes map, scale chart, timeline, cause-and-effect diagram, grey blocking film, every-shot contact sheet and continuity report."""
import sys,json,math,subprocess,cv2,numpy as np; from pathlib import Path
from engine import *; from qa import check
F=cv2.FONT_HERSHEY_SIMPLEX; tx=lambda m,s,p,z=.45,c=(40,40,40),w=1: cv2.putText(m,str(s),(int(p[0]),int(p[1])),F,z,c,w,cv2.LINE_AA)
TONE=dict(building=165,wall=175,pillar=150,furniture=140,tree=120,floor=200,terrain=195,steps=185,platform=185,door=95)
def boxf(lo,hi):
    x0,y0,z0=lo; x1,y1,z1=hi; c=[V(x,y,z) for y in(y0,y1) for x,z in((x0,z0),(x1,z0),(x1,z1),(x0,z1))]; return [([c[i] for i in q],V(*n)) for q,n in(((0,1,5,4),(0,0,-1)),((1,2,6,5),(1,0,0)),((2,3,7,6),(0,0,1)),((3,0,4,7),(-1,0,0)),((4,5,6,7),(0,1,0)))]
def clip(P,cam):
    Q=[]; D=[(p-cam.eye)@cam.f-.12 for p in P]
    for i in range(len(P)):
        a,b,da,db=P[i],P[(i+1)%len(P)],D[i],D[(i+1)%len(P)]
        if da>0: Q.append(a)
        if (da>0)!=(db>0): Q.append(a+(b-a)*da/(da-db))
    return Q
def grey(W,t,w=960,h=540,label=True):
    q=W.shot(t); cam=Camera(q,t,w,h); im=np.full((h,w,3),(205,196,186),np.uint8); wet=W.wet_ground(t); faces=[]
    def poly(P,col,m=im):
        Q=clip(P,cam)
        if len(Q)>2: cv2.fillPoly(m,[np.array([np.clip(cam.pt(p)[:2],-9e3,9e3) for p in Q],np.int32)],col,cv2.LINE_AA)
    g=int(178-55*wet); L=W.light_at(V(*q['look']),t); ld=L[0][2] if L else V(0,1,0); lc=np.array(L[0][0].get('colour',[255,255,255])[::-1],float)/255 if L else np.ones(3); gc=tuple(int(v) for v in np.array((g+6,g,g-4))*(.6+.4*lc)); jc=tuple(int(v*.88) for v in gc)
    for a_ in range(-8,8):
        for b_ in range(-5,8): poly([V(a_*10,0,b_*10),V(a_*10+10,0,b_*10),V(a_*10+10,0,b_*10+10),V(a_*10,0,b_*10+10)],gc)
    for i in range(-20,21): poly([V(i*3,.003,-30),V(i*3+.05,.003,-30),V(i*3+.05,.003,60),V(i*3,.003,60)],jc); poly([V(-60,.003,i*3),V(60,.003,i*3),V(60,.003,i*3+.05),V(-60,.003,i*3+.05)],jc)
    sh=im.copy()
    for i,e in W.ent.items():
        a=W.at(i,t)
        if a['state'].get('present')=='no': continue
        H=e['size'][1]; b=a['p'].copy(); b[1]=W.floor(b)+.006; s=W.shadow(b,H if e['kind']!='debris' else .1,t); r=e['size'][0]*.45; 
        if s: d=s[0]-b; d*=min(1,5/max(np.linalg.norm(d),1e-6)); n=V(-d[2],0,d[0]); n=n/max(np.linalg.norm(n),1e-6)*r; poly([b-n,b+n,b+d+n*.8,b+d-n*.8],(95,90,88),sh)
    im[:]=cv2.addWeighted(im,.45,sh,.55,0)
    def add(P,n,tone,tag=0): m=sum(P)/len(P); faces.append((np.linalg.norm(m-cam.eye),P,np.clip(tone*(.62+.38*max(0,n@ld))*(.55+.45*lc),0,255) if n is not None else np.array(tone,float)*np.ones(3)))
    for p in W.places.values():
        if p['kind'] in('floor','terrain') and p['h']<.02: continue
        y=p.get('base',0)
        for P,n in boxf((p['foot'][0],y,p['foot'][1]),(p['foot'][2],y+p['h'],p['foot'][3])):
            if (cam.eye-sum(P)/4)@n>0 or p['kind']=='door': add(P,n,TONE.get(p['kind'],160))
    def bone(a,b,r,tone):
        d=b-a; s=np.cross(d,(a+b)/2-cam.eye); s=s/max(np.linalg.norm(s),1e-9)*r; add([a-s,a+s,b+s,b-s],None,tone)
    for i,e in W.ent.items():
        a=W.at(i,t); H=e['size'][1]; p=a['p']; v=W.vel(i,t); sp=np.linalg.norm(v[[0,2]])
        if a['state'].get('present')=='no': continue
        if e['kind'] in('character','crowd'):
            to=(W.at(e['faces'],t)['p']-p)*V(1,0,1) if e.get('faces') else V(0,0,0); f=v*V(1,0,1)/sp if sp>.6 else to/np.linalg.norm(to) if np.linalg.norm(to)>.1 else V(math.sin(math.radians(e.get('yaw',180))),0,math.cos(math.radians(e.get('yaw',180)))); s=V(-f[2],0,f[0]); k=dict(kneeling=.55,crouched=.62,sitting=.5,lying=.2).get(a['state'].get('pose'),1); hip=p+V(0,H*.5*k,0); lean=min(.35,sp*.05)+.9*(1-k)*(a['state'].get('pose')!='sitting'); neck=hip+V(0,H*.33*max(.45,k),0)+f*lean*H*.33; tone=e.get('tone',120); ph=sum(1 for q_ in W.steps_cache.get(i,[]) if q_['t']<=t)
            fr=0; S=W.steps_cache.get(i,[])
            if S and sp>.2: n_=[q_['t'] for q_ in S]; j=np.searchsorted(n_,t); a0=n_[j-1] if j else n_[0]-.4; a1=n_[j] if j<len(n_) else a0+.4; fr=(t-a0)/max(a1-a0,.05)
            for g_ in(1,-1):
                sw=(math.cos(math.pi*fr)*(1 if (ph%2)*2-1==g_ else -1)*min(.5,sp*.13)*H*.5) if sp>.2 else .04*g_*H; ft=p+f*sw+s*g_*.09+V(0,.04+(max(0,math.sin(math.pi*fr))*.12*min(1,sp/3) if (ph%2)*2-1==g_ and sp>.2 else 0),0); kn=(hip+ft)/2+f*(.06+.3*(1-k))*H*.5; bone(hip+s*g_*.08,kn,.075,tone-10); bone(kn,ft,.06,tone-10); el=neck-V(0,H*.16*max(.5,k),0)+s*g_*.2-f*sw*.35; bone(neck+s*g_*.17,el,.05,tone+8); bone(el,el+f*.14*(1 if sp>1 else .4)-V(0,H*.13*max(.4,k),0),.045,tone+8)
            bone(hip,neck,.17,tone); hd=neck+V(0,H*.09,0)+f*lean*.1; bone(hd-V(0,.1,0),hd+V(0,.12,0),.09,tone+25)
            if e.get('hair'):
                A=lambda u,i=i: W.at(i,u)['p']+(hd-p)-f*.09
                Z=W.strand(A,e['hair'],t); [bone(x,y,.035,45) for x,y in zip(Z,Z[1:])]
        else:
            hs=V(*e['size'])/2; r=math.radians(a['yaw']); q0=p if 'path' not in e else p+V(0,hs[1],0); base=boxf(-hs,hs); R=np.array([[math.cos(r),0,math.sin(r)],[0,1,0],[-math.sin(r),0,math.cos(r)]]) if e['kind']!='debris' or a['rest'] else np.array([[math.cos(r),-math.sin(r),0],[math.sin(r),math.cos(r),0],[0,0,1]])
            for P,n in base: add([R@c+q0 for c in P],R@n,e.get('tone',130))
    for p in W.places.values():
        if p['kind']=='tree':
            c=V((p['foot'][0]+p['foot'][2])/2,p.get('base',0)+p['h'],(p['foot'][1]+p['foot'][3])/2)
            for j in range(9): an=j*2.4; o=V(math.cos(an)*.9,.25*(j%3),math.sin(an)*.9); f=W.field(c,t-.05*j)*.055; bone(c-V(0,.6,0),c+o+f,.32,110)
    for _,P,c in sorted(faces,key=lambda x:-x[0]): poly(P,tuple(int(x) for x in c)); 
    R_=W.rain(t)
    if R_>0:
        rn=np.random.default_rng(1).random((int(420*R_),4)); f=W.field(cam.eye+cam.f*5,t); fall=V(f[0]*.55,-9,f[2]*.55)
        for a_,b_,c_,d_ in rn: z=2+14*c_; base=cam.eye+cam.f*z+cam.r*(a_-.5)*z*2.2; base[1]=0; T=((t*1.1+d_)%1)*7; p=base+V(0,6.5,0)+fall*T/9; x,y=cam.pt(p),cam.pt(p+fall*.03); x and y and cv2.line(im,(int(x[0]),int(x[1])),(int(y[0]),int(y[1])),(235,230,225),1,cv2.LINE_AA)
    for st in W.allsteps+W.hits:
        u=t-st['t']
        if 0<=u<.4:
            o=V(*st['pos']); o[1]=W.floor(o); splash=st.get('ground')=='splash' or (wet>.3); n=8 if splash else 5; k=st.get('size',min(1,st.get('mass',5)*st.get('speed',1)/60)); 
            for j in range(n): an=j*6.28/n; fl=W.field(o+V(0,.2,0),t); p=o+V(math.cos(an),0,math.sin(an))*.9*k*u*2+V(0,(2.6*k*u-4.9*u*u) if splash else .25*u*(1+k),0)+fl*u*u*.5*(.3 if splash else 1); p[1]=max(p[1],0); z=cam.pt(p); z and cv2.circle(im,(int(np.clip(z[0],-99,w+99)),int(np.clip(z[1],-99,h+99))),max(1,int((.02 if splash else .05+.2*u)*cam.k/z[2])),(240,236,230) if splash else (190,186,180),-1,cv2.LINE_AA)
    if label: cv2.rectangle(im,(0,h-26),(w,h),(255,255,255),-1); tx(im,f"{q['id']}  {t:05.2f}s  {q.get('what','')}",(10,h-8),.5)
    return im
def prep(W): W.steps_cache={i:W.steps(i) for i in W.ent}; W.allsteps=[x for v in W.steps_cache.values() for x in v]; return W
def tmap(W):
    B=np.array([p['foot'] for p in W.places.values() if p['kind'] not in('floor','terrain')] or [[-10,-10,10,10]]+[]); P=np.array([q[:3] for v in W.track.values() for q in v]); x0,x1=min(B[:,0].min(),P[:,0].min(),-6)-3,max(B[:,2].max(),P[:,0].max(),6)+3; z0,z1=min(B[:,1].min(),P[:,2].min())-6,max(B[:,3].max(),P[:,2].max())+2; k=min(1500/(x1-x0),900/(z1-z0)); xy=lambda p:(int((p[0]-x0)*k),int((z1-p[2])*k)+40); m=np.full((int((z1-z0)*k)+90,int((x1-x0)*k),3),244,np.uint8)
    for i in range(math.ceil(x0/5)*5,int(x1)+1,5): cv2.line(m,xy(V(i,0,z0)),xy(V(i,0,z1)),(222,)*3,1); tx(m,f'{i} m',(xy(V(i,0,z0))[0]+2,m.shape[0]-54),.38,(130,)*3)
    for i in range(math.ceil(z0/5)*5,int(z1)+1,5): cv2.line(m,xy(V(x0,0,i)),xy(V(x1,0,i)),(222,)*3,1)
    for p in W.places.values():
        if p['kind'] in('floor','terrain') and p['h']<.02: continue
        a,b=xy(V(p['foot'][0],0,p['foot'][3])),xy(V(p['foot'][2],0,p['foot'][1])); cv2.rectangle(m,a,b,(TONE.get(p['kind'],160),)*3,-1); cv2.rectangle(m,a,b,(70,)*3,1); tx(m,f"{p['id']} {p['h']:.1f} m high",(a[0]+3,a[1]+14),.4)
    for f in W.d['forces']:
        if 'pos' in f: cv2.circle(m,xy(V(*f['pos'])),int(f.get('radius',5)*k),(90,90,225),1,cv2.LINE_AA); tx(m,f['id'],(xy(V(*f['pos']))[0]-30,xy(V(*f['pos']))[1]-int(f.get('radius',5)*k)-4),.42,(60,60,200))
        else: d=V(*f['dir'])/np.linalg.norm(f['dir']); c=V(x0+3,0,z1-3); cv2.arrowedLine(m,xy(c),xy(c+d*3),(200,120,40),2,cv2.LINE_AA); tx(m,f['id'],(xy(c)[0],xy(c)[1]-8),.42,(170,90,20))
    col=[(200,90,30),(40,40,210),(40,150,40),(170,40,170),(20,140,200),(120,120,20)]; n=0
    for i,e in W.ent.items():
        T=np.array([q[:3] for q in W.track[i]]); 
        if e['kind']=='debris': cv2.line(m,xy(T[0]),xy(T[-1]),(190,)*3,1); cv2.circle(m,xy(T[-1]),2,(110,)*3,-1); continue
        c=col[n%6]; n+=1; cv2.polylines(m,[np.array([xy(p) for p in T])],False,c,2,cv2.LINE_AA); cv2.circle(m,xy(T[-1]),5,c,-1); cv2.circle(m,xy(T[0]),5,c,1); tx(m,i,(xy(T[-1])[0]+7,xy(T[-1])[1]+4+(n%3)*11),.42,c)
    for q in W.d['shots']: a=xy(V(*q['eye'])); b=xy(V(*q['eye'])+(V(*q['look'])-V(*q['eye']))/np.linalg.norm(V(*q['look'])-V(*q['eye']))*2.5); cv2.arrowedLine(m,a,b,(30,30,30),2,cv2.LINE_AA,tipLength=.35); tx(m,q['id'],(a[0]+6,a[1]+12),.42)
    tx(m,f"{W.d['laws'].get('world','World')}: map. Lines are paths, open dot = start, full dot = end, arrows = cameras, grid 5 m",(10,26),.6); return m
def scale(W):
    E=[e for e in W.ent.values() if e['kind']!='debris']; D=[p for p in W.places.values() if p['kind'] in('door','building','wall','pillar','tree','furniture','platform')]; top=max([e['size'][1] for e in E]+[min(p['h'],9) for p in D]); k=560/top; X=60; it=[(e['id'],e['size'][1],max(e['size'][0],.5),e.get('tone',120)) for e in E]+[(p['id'],p['h'],min(max(p['foot'][2]-p['foot'][0],.4),4),TONE.get(p['kind'],160)) for p in D]; m=np.full((700,int(60+sum(max(w*k,95)+22 for _,_,w,_ in it)),3),244,np.uint8)
    for j in range(int(top)+1): cv2.line(m,(40,630-int(j*k)),(m.shape[1],630-int(j*k)),(215,)*3,1); tx(m,f'{j} m',(4,634-int(j*k)),.4)
    for n,(i,h,w,c) in enumerate(it): a=max(w*k,95); cv2.rectangle(m,(int(X+a/2-w*k/2),max(40,630-int(h*k))),(int(X+a/2+w*k/2),630),(c,)*3,-1); tx(m,i[:16],(X,650+(n%2)*16),.4); tx(m,f'{h:.2f} m',(X,682),.38,(90,)*3); X+=int(a+22)
    tx(m,'Scale chart',(60,26),.7); return m
def timeline(W):
    k=1500/W.end; rows=[('shots',[(q['t0'],q['t1'],q['id'],(200,215,235)) for q in W.d['shots']])]
    for f in W.d['forces']+W.d['lights']:
        K=f['strength']; K=K if isinstance(K,list) else [[0,K],[W.end,K]]; rows.append((f['id'],K,max(abs(a[1]) for a in K)))
    ch={}; [ch.setdefault(l['id'],[]).append(l) for l in W.log if W.ent[l['id']]['kind']!='debris']; m=np.full((60+46*len(rows)+34*len(ch)+30*0+70,1720,3),246,np.uint8); y=50; X=lambda t:int(200+t*k)
    for r in rows:
        tx(m,r[0][:22],(8,y+20),.45)
        if len(r)==2: [ (cv2.rectangle(m,(X(a),y),(X(b)-1,y+30),c,-1),cv2.rectangle(m,(X(a),y),(X(b)-1,y+30),(120,)*3,1),tx(m,n[:int((b-a)*k/8)],(X(a)+3,y+19),.4)) for a,b,n,c in r[1]]
        else: P=[(X(t),int(y+34-30*key(r[1],t)/max(r[2],1e-9))) for t in np.linspace(0,W.end,500)]; cv2.polylines(m,[np.array(P)],False,(60,60,200),2,cv2.LINE_AA); cv2.line(m,(200,y+35),(1700,y+35),(200,)*3,1)
        y+=46
    for i,l in ch.items():
        tx(m,i[:22],(8,y+18),.45); cv2.line(m,(200,y+14),(1700,y+14),(205,)*3,1); last=0
        for q in l: x=X(q['t']); cv2.circle(m,(x,y+14),4,(40,120,40),-1); x>=last and tx(m,f"{q['key']}: {q['new']}"[:26],(x+6,y+10),.37); last=x+170 if x>=last else last
        y+=34
    for t in range(0,int(W.end)+1,5): cv2.line(m,(X(t),40),(X(t),y),(225,)*3,1); tx(m,f'{t}s',(X(t)-6,y+18),.4)
    tx(m,'World state timeline',(8,26),.7); return m
def causes(W):
    E=W.d['events']; m=np.full((70+64*len(E),1720,3),248,np.uint8); tx(m,'What causes what',(10,30),.7); y=60
    for ev in E:
        by={}; [by.setdefault('loose things' if W.ent[x['id']]['kind']=='debris' else x['id'],[]).append(x) for x in ev['effects']]; cv2.rectangle(m,(10,y),(520,y+44),(205,222,245),-1); tx(m,f"{ev['t']:.2f}s  {ev['cause'][:56]}",(18,y+27),.45); X=600
        for i,l in list(by.items())[:6]: s=', '.join(f'{k} {v}' for k,v in l[0].get('set',{}).items()) or ('thrown' if 'impulse' in l[0] else 'comes loose'); cv2.arrowedLine(m,(X-70 if X==600 else X-14,y+22),(X-4,y+22),(90,)*3,1,cv2.LINE_AA); cv2.rectangle(m,(X,y),(X+175,y+44),(214,240,214),-1); tx(m,(f'{len(l)} ' if i=='loose things' else '')+i,(X+6,y+17),.42); tx(m,s[:26],(X+6,y+35),.38,(70,)*3); X+=189
        y+=64
    return m
if __name__=='__main__':
    d=json.loads(Path(sys.argv[1]).read_text()); O=Path(sys.argv[2]); O.mkdir(parents=True,exist_ok=True); b,W=check(d)
    if b: [print('BLOCKED',x) for x in b]; sys.exit('World fails its gate: nothing made')
    prep(W); cv2.imwrite(str(O/'1-map.png'),tmap(W)); cv2.imwrite(str(O/'2-scale.png'),scale(W)); cv2.imwrite(str(O/'3-timeline.png'),timeline(W)); cv2.imwrite(str(O/'4-causes.png'),causes(W))
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s','960x540','-r','24','-i','-','-c:v','libx264','-crf','20','-pix_fmt','yuv420p',str(O/'5-blocking.mp4')],stdin=subprocess.PIPE); I=[]
    pick={round((q['t0']+(q['t1']-q['t0'])*u)*24) for q in d['shots'] for u in(.05,.35,.65,.95)}
    for n in range(int(W.end*24)):
        im=grey(W,n/24); p.stdin.write(im.tobytes()); n in pick and I.append(cv2.resize(im,(480,270),interpolation=3))
    p.stdin.close(); p.wait()
    while len(I)%4: I.append(I[0]*0+255)
    cv2.imwrite(str(O/'6-contact-sheet.png'),np.vstack([np.hstack(I[k:k+4]) for k in range(0,len(I),4)]))
    away=[i for i,e in W.ent.items() if e['kind']!='debris' and any((z:=Camera(q,q['t0']).pt(W.at(i,q['t0'])['p'])) is None or not 0<z[0]<1280 for q in d['shots'])]
    end=[f"- {i}: at ({W.at(i,W.end)['p'][0]:.1f}, {W.at(i,W.end)['p'][2]:.1f}) m, "+(', '.join(f'{k} {v}' for k,v in W.at(i,W.end)['state'].items()) or 'unchanged')+(', wet' if W.at(i,W.end)['wet']>.3 else '') for i,e in W.ent.items() if e['kind']!='debris']
    (O/'7-continuity-report.md').write_text(f"# Continuity report: {d['laws'].get('world','')}\n\nGate: passed, 0 faults over {W.end:.2f} s, {len(d['shots'])} shots.\n\nTracked: {len(W.ent)} things, {len(W.log)} changes, {len(W.hits)} landings, {len(W.allsteps)} footfalls. Kept alive while off camera: {', '.join(away) or 'none'}.\n\n## Laws that differ from ours\n"+('\n'.join(f"- {x['id']}: {x['rule']} ({x['source']})" for x in d['laws'].get('exceptions',[])) or 'None')+"\n\n## Everything's condition at the end (the next scene must start here)\n"+'\n'.join(end)+"\n\n## Every change and its cause\n"+'\n'.join(f"- {l['t']:.2f}s {l['id']}: {l['key']} {l['old'] or '-'} -> {l['new']} ({l['cause']})" for l in W.log if W.ent[l['id']]['kind']!='debris')+'\n'); print('made',len(list(O.iterdir())),'files;',len(W.log),'changes,',len(W.hits),'landings,',len(W.allsteps),'footfalls')
