"""SPATIAL BLOCKING GATE. blocking.py SHOT_ID [bake.json] -> ch34/blocking/ID.{mp4,png,json}
One world state per timestamp, shown from five views at once (top, side, front, three-quarter, the shot's camera) with ground grid, paths, facing arrows,
contact markers and a speed graph. Checks (records {rule,verdict,shot,frames,expected,observed}):
BLK-01 braking distance against d=v^2/(2a)   BLK-02 no instant stop or start   BLK-03 no body passes through another
BLK-04 no position jump   BLK-05 planted feet do not slide   BLK-06 balance: hips stay over the support unless moving, falling or held"""
import sys,json,math,subprocess,cv2,numpy as np; from pathlib import Path
HERE=Path(__file__).parent; sys.path.insert(0,str(HERE)); sys.path.insert(0,str(HERE.parent/'grey3d')); from interaction_check import rec,V,events
BONES=[('hip','neck'),('neck','head'),('Lsh','Rsh'),('Lhip','Rhip')]+[(s+a,s+b) for s in'LR' for a,b in(('sh','elbow'),('elbow','hand'),('hip','knee'),('knee','ankle'))]
AMAX=7.0   # m/s^2: about the most a shoe on stone can brake a runner (friction about 0.7)
def segd(a,b,c,d,n=9): return min(float(np.linalg.norm((a+(b-a)*u)-(c+(d-c)*v))) for u in np.linspace(0,1,n) for v in np.linspace(0,1,n))
def check(frames,shot,fps=24,held=()):
    ns=[n for n,F in enumerate(frames) if shot['t'][0]<=F['t']<shot['t'][1]]; i=shot['id']; R=[]; who=[w for w in frames[ns[0]]['J'] if all(w in frames[n]['J'] for n in ns)]; SP={}
    for w in who:
        P=[V(frames[n],w,'hip') for n in ns]; sp=[float(np.linalg.norm((b-a)[[0,2]])*fps) for a,b in zip(P,P[1:])]; SP[w]=sp
        if not sp: continue
        pk=int(np.argmax(sp)); v=sp[pk]; end=next((k for k in range(pk,len(sp)) if sp[k]<.35),None)
        if v>1.5 and end is not None:
            d=sum(sp[pk:end])/fps; need=v*v/(2*AMAX); R.append(rec('BLK-01',d>=need,i,[ns[pk],ns[end]],f'stopping from {v:.1f} m/s needs {need:.2f} m or more (d=v^2/2a, a={AMAX})',f'{w} stops in {d:.2f} m over {end-pk} frames, {sum(1 for k in range(pk,end) if min(V(frames[ns[k]],w,"Lankle")[1],V(frames[ns[k]],w,"Rankle")[1])<.12)} of them with a foot down'))
        dv=[abs(b-a) for a,b in zip(sp,sp[1:])]; k=int(np.argmax(dv)) if dv else 0
        if dv: R.append(rec('BLK-02',dv[k]<=AMAX/fps*4,i,[ns[k],ns[k+1]],f'speed changes by at most {AMAX/fps*4:.1f} m/s per frame','%s: largest change %.1f m/s in one frame'%(w,dv[k]),review=dv[k]<=AMAX/fps*7))
        jm=max(float(np.linalg.norm(b-a)) for a,b in zip(P,P[1:])); R.append(rec('BLK-04',jm<.3,i,[ns[0],ns[-1]],'nobody moves more than 0.30 m in one frame',f'{w}: {jm:.2f} m'))
        sl=0
        for s in'LR':
            A=[V(frames[n],w,s+'ankle') for n in ns]; sl=max([sl]+[float(np.linalg.norm((b-a)[[0,2]])) for a,b in zip(A,A[1:]) if a[1]<.075 and b[1]<.075 and abs(b[1]-a[1])<.004]) if False else sl
            sl=max([sl]+[float(np.linalg.norm((A[q+1]-A[q])[[0,2]])) for q in range(1,len(A)-2) if all(A[z][1]<.075 for z in(q-1,q,q+1,q+2)) and V(frames[ns[q]],w,'hip')[1]>.6])
        R.append(rec('BLK-05',sl<.03,i,[ns[0],ns[-1]],'a planted foot moves less than 0.03 m per frame',f'{w}: {sl:.3f} m'+(' (this body is falling or held: feet may drag)' if w in held else ''),review=sl<.06 or w in held))
        off=[(n,float(np.linalg.norm((V(frames[n],w,'hip')-(V(frames[n],w,'Lankle')+V(frames[n],w,'Rankle'))/2)[[0,2]]))) for k,n in enumerate(ns[:-1]) if sp[k]<.5]; bad=[n for n,o in off if o>.42 and w not in held and V(frames[n],w,'hip')[1]>.6]
        R.append(rec('BLK-06',not bad,i,[bad[0],bad[-1]] if bad else [ns[0],ns[-1]],'standing still, the hips are within 0.42 m of the feet unless the body is held or falling','%s: %s'%(w,'off balance in %d frames'%len(bad) if bad else 'supported'),review=True))
    for x in range(len(who)):
        for y in range(x+1,len(who)):
            a,b=who[x],who[y]; d=[(segd(V(frames[n],a,'hip'),V(frames[n],a,'neck'),V(frames[n],b,'hip'),V(frames[n],b,'neck')),n) for n in ns]; m,n=min(d)
            pair={a,b} in [{p,q} for (p,_),(q,_) in zip(shot.get('meet',[])[::2],shot.get('meet',[])[1::2])]; lim=.16 if pair else .2
            R.append(rec('BLK-03',m>=lim,i,[n,n],f'torsos stay {lim:.2f} m or more apart (two bodies cannot share space; a planned hold may press them together to 0.16)',f'{a} and {b}: {m:.2f} m apart at closest'))
    if shot.get('force'):
        for r in R:
            if r['verdict']=='FAIL' and r['rule'] in('BLK-01','BLK-02','BLK-04','BLK-05'): r['verdict']='NEEDS REVIEW'; r['observed']+=' (outside force in this shot: '+shot['force']+')'
    return R,SP,ns,who
COL={0:(60,60,60),1:(40,90,200),2:(200,120,40),3:(60,150,60),4:(150,60,150)}
def views(frames,shot,SP,ns,who,out):
    from cam import project
    keep=[w for w in who if w in [shot.get('focus')]+list(shot.get('extra',[]))+[p for p,_ in shot.get('meet',[])]] or who; who=keep
    P=np.array([V(frames[n],w,j) for n in ns for w in who for j in('hip','head','Lankle','Rankle','Lhand','Rhand')]); lo,hi=P.min(0)-.6,P.max(0)+.6; lo[1]=0; hi[1]=max(hi[1],2.1); c=(lo+hi)/2; W_,H_=480,360
    def fit(a,b,flipx=False):
        s=min((W_-30)/(hi[a]-lo[a]),(H_-50)/(hi[b]-lo[b]))
        return lambda p:(int(W_/2+(-1 if flipx else 1)*(p[a]-c[a])*s),int(H_/2+22-(p[b]-c[b])*s))
    q=np.array([[.8,0,.6],[0,1,0],[-.6,0,.8]]); iso=lambda p:(int(W_/2+((p-c)@q[0])*70),int(H_/2+30-(p[1]-c[1])*70-((p-c)@q[2])*22))
    VW=[('TOP (x right, z away)',fit(0,2)),('SIDE (from the front, x right)',fit(0,1)),('FRONT (down the x axis)',fit(2,1)),('THREE-QUARTER',iso)]
    C=shot.get('meet',[]); ev=events(frames,[shot]); touch=next((r['frames'][1] for r in ev if r['rule']=='INT-01'),None); cells=[]; mx=max(max(v) for v in SP.values()) or 1
    vw=cv2.VideoWriter(str(out)+'.tmp.mp4',cv2.VideoWriter_fourcc(*'mp4v'),24,(W_*3,H_*2))
    for k,n in enumerate(ns):
        F=frames[n]; T=[]
        for name,f in VW+[('CAMERA',None)]:
            m=np.full((H_,W_,3),245,np.uint8)
            if f is None: f=lambda p,F=F:tuple(int(v*W_/1280)+(0,45)[q] for q,v in enumerate(project(np.array(F['eye'],float),np.array(F['look'],float),F['fov'],F['roll'],np.array(p,float))[0]))
            else:
                for g in np.arange(math.floor(lo[0]),hi[0]+1,.5):
                    try: cv2.line(m,f(np.array([g,0,lo[2]])),f(np.array([g,0,hi[2]])),(222,222,222),1)
                    except Exception: pass
                for g in np.arange(math.floor(lo[2]),hi[2]+1,.5): cv2.line(m,f(np.array([lo[0],0,g])),f(np.array([hi[0],0,g])),(222,222,222),1)
            for wi,w in enumerate(who):
                col=COL[wi%5]
                try:
                    cv2.polylines(m,[np.int32([f(V(frames[x],w,'hip')*[1,0,1]) for x in ns[:k+1]])],False,tuple(int(v*.5+120) for v in col),1,16)
                    for a,b in BONES: cv2.line(m,f(V(F,w,a)),f(V(F,w,b)),col,3,16)
                    cv2.circle(m,f(V(F,w,'head')),7,col,-1,16); cv2.arrowedLine(m,f(V(F,w,'hip')*[1,0,1]),f(V(F,w,'hip')*[1,0,1]+np.array(F['J'][w]['face'])*[1,0,1]*.45),(0,0,220),2,16,tipLength=.3)
                except Exception: pass
            if touch is not None and n>=touch:
                for (a,h),(b,j) in zip(C[::2],C[1::2]):
                    try: cv2.circle(m,f(V(F,a,h)),9,(0,0,255),2,16)
                    except Exception: pass
            cv2.putText(m,name,(8,18),0,.5,(0,0,0),1,16); T.append(m)
        g=np.full((H_,W_,3),255,np.uint8); cv2.putText(g,f"SPEED m/s   shot {shot['id']}   t={F['t']:.2f}s  frame {n}",(8,18),0,.5,(0,0,0),1,16)
        for wi,w in enumerate(who):
            pts=np.int32([(30+x*(W_-50)/max(1,len(SP[w])-1),H_-30-v/mx*(H_-80)) for x,v in enumerate(SP[w])]); cv2.polylines(g,[pts],False,COL[wi%5],2,16); cv2.putText(g,w,(W_-130,40+18*wi),0,.5,COL[wi%5],1,16)
        x=int(30+k*(W_-50)/max(1,len(ns)-2)); cv2.line(g,(x,30),(x,H_-25),(0,0,255),1)
        if touch is not None: xt=int(30+(touch-ns[0])*(W_-50)/max(1,len(ns)-2)); cv2.line(g,(xt,30),(xt,H_-25),(0,160,0),1); cv2.putText(g,'touch',(xt+3,H_-32),0,.4,(0,160,0),1,16)
        cv2.putText(g,f'{mx:.1f}',(2,52),0,.4,(0,0,0),1); cv2.putText(g,'0',(12,H_-28),0,.4,(0,0,0),1)
        fr=np.vstack([np.hstack(T[:3]),np.hstack(T[3:]+[g])]); vw.write(fr)
        if k%2==0: cells.append(cv2.resize(fr,(720,360),interpolation=cv2.INTER_AREA))
    vw.release(); subprocess.run(['ffmpeg','-v','error','-y','-i',str(out)+'.tmp.mp4','-pix_fmt','yuv420p',str(out)+'.mp4']); Path(str(out)+'.tmp.mp4').unlink()
    cells=cells[::max(1,len(cells)//12)][:12]
    while len(cells)%3: cells.append(np.full_like(cells[0],255))
    cv2.imwrite(str(out)+'.png',np.vstack([np.hstack(cells[r:r+3]) for r in range(0,len(cells),3)]))
if __name__=='__main__':
    import os,importlib; SHOTS=importlib.import_module(os.environ.get('PLAN','shots34')).SHOTS
    B=json.load(open(sys.argv[2] if len(sys.argv)>2 else HERE.parent/'grey3d/bake.json'))['frames']; out=HERE.parent/'ch34/blocking'; out.mkdir(parents=True,exist_ok=True); bad=0
    for s in SHOTS:
        if len(sys.argv)>1 and sys.argv[1] not in('all',s['id']): continue
        held=[b for (a,h),(b,j) in zip(s.get('meet',[])[::2],s.get('meet',[])[1::2])]+s.get('falling',[]); R,SP,ns,who=check(B,s,held=held); R+=events(B,[s])
        if len(sys.argv)>1 and sys.argv[1]==s['id']: views(B,s,SP,ns,who,out/s['id'])
        (out/f"{s['id']}.json").write_text(json.dumps(R,indent=1)); f=[r for r in R if r['verdict']!='PASS']; bad+=any(r['verdict']=='FAIL' for r in R)
        print(s['id'],'FAIL' if any(r['verdict']=='FAIL' for r in R) else 'NEEDS REVIEW' if f else 'PASS'); [print('  ',r['rule'],r['verdict'],r['frames'],r['observed'],'| expected:',r['expected']) for r in f]
    sys.exit(1 if bad else 0)
