"""World engine. One world file in, the true state of everything at any moment out, whether or not a camera sees it.
Metres, seconds, kilograms. x = screen right of the main view, y = up, z = away from the main view."""
import json, math, numpy as np
from pathlib import Path
V=lambda *a: np.array(a,float)
MAT={ # density kg/m3, friction, bounce, how strongly moving air carries it (1 = like dust), soaks up water
 'stone':dict(rho=2600,mu=.7,e=.25,catch=.05,soak=.3),'wood':dict(rho=600,mu=.5,e=.3,catch=.12,soak=.6),'tile':dict(rho=1900,mu=.5,e=.15,catch=.06,soak=.2),
 'metal':dict(rho=7800,mu=.4,e=.3,catch=.03,soak=0),'cloth':dict(rho=300,mu=.8,e=0,catch=.8,soak=1),'hair':dict(rho=1300,mu=.5,e=0,catch=.7,soak=.8),'leaf':dict(rho=200,mu=.6,e=.05,catch=.95,soak=.5),
 'dust':dict(rho=1200,mu=1,e=0,catch=1,soak=1),'water':dict(rho=1000,mu=.05,e=0,catch=.3,soak=0),'glass':dict(rho=2500,mu=.4,e=.1,catch=.04,soak=0),'flesh':dict(rho=1000,mu=.8,e=.05,catch=.1,soak=.4),'earth':dict(rho=1600,mu=.9,e=.05,catch=.05,soak=1),'plant':dict(rho=700,mu=.8,e=.05,catch=.5,soak=.7)}
def key(K,t):
    if not isinstance(K,(list,tuple)): return float(K)
    if t<=K[0][0]: return float(K[0][1])
    for (a,p),(b,q) in zip(K,K[1:]):
        if t<=b: return p+(q-p)*(t-a)/max(b-a,1e-9)
    return float(K[-1][1])
class World:
    def __init__(s,d,step=1/48):
        s.d=json.loads(Path(d).read_text()) if not isinstance(d,dict) else d; d=s.d; s.dt=step; s.law=d['laws']; s.g=s.law.get('gravity',9.81); s.places={p['id']:p for p in d['places']}; s.ent={e['id']:e for e in d['entities']}
        s.end=max(q['t1'] for q in d['shots']); s.log=[]; s.hits=[]; s.track={}; s.run()
    # ---- shared forces: hair, cloth, smoke, rain, trees and loose things all ask this one function
    def field(s,p,t,gain=None):
        """Acceleration (m/s2) a perfectly light thing would feel at p. gain: {force id or kind: how strongly the asker answers that force}; a force not named counts in full."""
        a=np.zeros(3)
        for f in s.d['forces']:
            k=key(f['strength'],t)*(1 if gain is None else gain.get(f['id'],gain.get(f['kind'],1)))
            if abs(k)<1e-6: continue
            if f['kind']=='wind': q=V(*f['dir']); q=q/np.linalg.norm(q); a+=q*k*(1+f.get('gust',0)*math.sin(t*2.1+p[0]*.35)*math.cos(t*1.3+p[2]*.2))*(s.lee(p,q) if s.law.get('shelter') else 1)
            else:
                r=V(*f['pos'])-p; r[1]*=.3; n=np.linalg.norm(r); 
                if n<.05: continue
                R=f.get('radius',10); q=r/n*(1 if f['kind']=='pull' else -1)*k*(R/(R+n)); q[1]+=f.get('lift',0)*k*(R/(R+n)); a+=q
        return a
    def lee(s,p,q,reach=6.,share=.15):
        """How much of a wind blowing along q reaches p: `share` of it in the lee of a solid (within `reach` times the height the solid stands above p, straight upwind), all of it elsewhere.
        Only worlds whose laws say shelter: true use it, so a world baked before this existed does not change."""
        for b in s.solids():
            top=b.get('base',0)+b['h']
            if p[1]>=top: continue
            lo=V(b['foot'][0],b.get('base',0),b['foot'][1]); hi=V(b['foot'][2],top,b['foot'][3]); d=-q; tn,tf=0.,np.inf
            for i in (0,2):
                if abs(d[i])<1e-9:
                    if not lo[i]<=p[i]<=hi[i]: tn=np.inf
                    continue
                a_,b_=(lo[i]-p[i])/d[i],(hi[i]-p[i])/d[i]; tn=max(tn,min(a_,b_)); tf=min(tf,max(a_,b_))
            if tn<=tf and tn<reach*(top-p[1]): return share
        return 1.
    def rain(s,t): return key(s.d.get('weather',{}).get('rain',0),t)
    def covered(s,p): return any(q.get('roof') and q['foot'][0]<=p[0]<=q['foot'][2] and q['foot'][1]<=p[2]<=q['foot'][3] and p[1]<q.get('base',0)+q['h'] for q in s.places.values())
    def floor(s,p):
        y=0.
        for q in s.places.values():
            if q['kind'] in('floor','terrain','steps','platform') and q['foot'][0]<=p[0]<=q['foot'][2] and q['foot'][1]<=p[2]<=q['foot'][3] and q.get('base',0)+q['h']<=p[1]+.35: y=max(y,q.get('base',0)+q['h'])
        return y
    def solids(s): return [q for q in s.places.values() if q['kind'] in('building','wall','pillar','furniture','tree')]
    def openings(s): return [q for q in s.places.values() if q['kind']=='door']
    # ---- people and vehicles follow paths; loose things follow physics
    def on_path(s,e,t):
        K=e['path']; 
        if t<=K[0][0]: return V(K[0][1],0,K[0][2]),K[0][3] if len(K[0])>3 else ''
        for a,b in zip(K,K[1:]):
            if t<=b[0]: u=(t-a[0])/(b[0]-a[0]); return V(a[1]+(b[1]-a[1])*u,0,a[2]+(b[2]-a[2])*u),b[3] if len(b)>3 else ''
        return V(K[-1][1],0,K[-1][2]),K[-1][3] if len(K[-1])>3 else ''
    def run(s):
        n=int(round(s.end/s.dt)); S={}
        for i,e in s.ent.items():
            p=s.on_path(e,0)[0] if 'path' in e else V(*e['pos'])
            if 'path' in e: p[1]=s.floor(p+V(0,.3,0))
            S[i]=dict(p=p,v=np.zeros(3),r=float(e.get('yaw',0)),w=0.,state=dict(e.get('state',{})),wet=float(e.get('wet',0)),loose=e.get('loose',False),rest=False,on='')
        s.S=S; ev=sorted(s.d['events'],key=lambda q:q['t']); k=0; sol=s.solids(); s.wetground=[]; wg=float(s.d.get('weather',{}).get('wet_at_start',0)); every=max(1,int(round(1/24/s.dt)))
        for j in range(n+1):
            t=j*s.dt
            while k<len(ev) and ev[k]['t']<=t+1e-9: s.apply(ev[k]); k+=1
            R=s.rain(t); wg=min(1,wg+R*s.dt*.12) if R>0 else max(0,wg-s.dt*.004)
            for i,e in s.ent.items():
                q=S[i]; m=MAT[e['material']]
                if R>0 and not s.covered(q['p']):
                    was=q['wet']; q['wet']=min(1,was+R*s.dt*.25*m['soak'])
                    if was<.3<=q['wet']: s.log.append(dict(t=round(t,3),id=i,key='wet',old='dry',new='wet',cause='rain'))
                if 'path' in e:
                    o=q['p']; p,_=s.on_path(e,t); p[1]=s.floor(V(p[0],o[1]+.3,p[2])); q['v']=(p-o)/s.dt if j else np.zeros(3); q['p']=p; continue
                if not q['loose']: continue
                size=V(*e['size']); half=size/2; a=s.field(q['p'],t)*e.get('catch',m['catch']); a[1]-=0 if s.weightless(i) else s.g
                fy=s.floor(q['p']); grounded=q['p'][1]-half[1]<=fy+.004 and q['v'][1]<=.05
                if not grounded: a-=q['v']*np.linalg.norm(q['v'])*.02*m['catch']/.05*.2
                q['v']=q['v']+a*s.dt
                if grounded:
                    q['v'][1]=max(0,q['v'][1]); h=q['v'][[0,2]]; sp=np.linalg.norm(h); drop=m['mu']*s.g*s.dt; h=h*max(0,1-drop/sp) if sp>1e-9 else h; q['v'][[0,2]]=h
                p=q['p']+q['v']*s.dt
                if p[1]-half[1]<fy:
                    hit=-q['v'][1]; p[1]=fy+half[1]
                    if hit>.6: s.hits.append(dict(t=round(t,3),id=i,speed=round(hit,2),pos=[round(float(x),2) for x in p],mass=round(s.mass(e),2))); q['v'][1]=hit*m['e']; q['v'][[0,2]]*=.7; q['w']*=.5
                    else: q['v'][1]=0
                for b in sol:
                    lo=V(b['foot'][0]-half[0],b.get('base',0),b['foot'][1]-half[2]); hi=V(b['foot'][2]+half[0],b.get('base',0)+b['h'],b['foot'][3]+half[2])
                    if np.all(p>lo) and np.all(p<hi):
                        c=[(p[0]-lo[0],0,-1),(hi[0]-p[0],0,1),(p[2]-lo[2],2,-1),(hi[2]-p[2],2,1),(hi[1]-p[1],1,1)]; o,ax,sg=min(c); p[ax]+=sg*(o+1e-4); q['v'][ax]*=-m['e']
                q['p']=p; sp=np.linalg.norm(q['v']); q['r']+=q['w']*s.dt; q['w']*=.995 if not grounded else .85; q['rest']=bool(grounded and sp<.03)
            if j%every==0:
                f=j//every; s.wetground.append(wg)
                for i,q in S.items(): s.track.setdefault(i,[]).append((*[round(float(x),4) for x in q['p']],round(q['r'],1),q['loose'],q['rest'],round(q['wet'],3),dict(q['state'])))
    def weightless(s,i): return i in s.law.get('weightless',[])
    def mass(s,e): return e.get('mass') or float(np.prod(e['size']))*MAT[e['material']]['rho']*.6
    def apply(s,ev):
        for x in ev['effects']:
            if x['id'] not in s.S: raise KeyError(f"event at {ev['t']} touches unknown '{x['id']}'")
            q=s.S[x['id']]; c=ev['cause']
            for k,v in x.get('set',{}).items(): s.log.append(dict(t=ev['t'],id=x['id'],key=k,old=q['state'].get(k,''),new=v,cause=c)); q['state'][k]=v
            if 'impulse' in x: q['v']=q['v']+V(*x['impulse']); q['w']+=x.get('spin',0); q['loose']=True; q['rest']=False; s.log.append(dict(t=ev['t'],id=x['id'],key='motion',old='still',new='thrown',cause=c))
            if x.get('release'): q['loose']=True; s.log.append(dict(t=ev['t'],id=x['id'],key='support',old='held',new='loose',cause=c))
    # ---- asking the world
    def at(s,i,t): T=s.track[i]; a=T[min(len(T)-1,max(0,int(round(t*24))))]; return dict(p=V(*a[:3]),yaw=a[3],loose=a[4],rest=a[5],wet=a[6],state=a[7])
    def vel(s,i,t): return (s.at(i,t+1/24)['p']-s.at(i,t-1/24)['p'])*12
    def steps(s,i):
        """Footfalls of anything walking or running: time, place, side, speed, and what the ground does."""
        e=s.ent[i]; o=[]; T=s.track[i]; acc=0; side=1
        if 'path' not in e or e.get('wheels'): return o
        for n in range(1,len(T)):
            a,b=V(*T[n-1][:3]),V(*T[n][:3]); d=np.linalg.norm((b-a)[[0,2]]); v=d*24; acc+=d; L=e['size'][1]*(.42 if v<2.2 else .42+.13*min(v-2.2,5))
            if d>1e-6 and acc>=L:
                acc=0; side=-side; w=s.wet_ground(n/24); f=(b-a)/d; o.append(dict(t=round(n/24,3),id=i,pos=b+V(-f[2],0,f[0])*.09*side,side='left' if side>0 else 'right',speed=round(v,2),ground='splash' if w>.3 else 'dust',size=round(min(1,v/6)*(.3+.7*w if w>.3 else .4),2)))
        return o
    def wet_ground(s,t): return s.wetground[min(len(s.wetground)-1,max(0,int(round(t*24))))]
    def shot(s,t): return next((q for q in s.d['shots'] if q['t0']<=t<q['t1']),s.d['shots'][-1])
    def lights(s,t): return [(l,key(l['strength'],t)) for l in s.d['lights'] if key(l['strength'],t)>1e-3]
    def light_at(s,p,t):
        """(light, power, direction toward it) at p, strongest first."""
        o=[]
        for l,k in s.lights(t):
            if l['kind']=='sun': d=V(*l['dir']); o.append((l,k,d/np.linalg.norm(d)))
            else: r=V(*l['pos'])-p; n=np.linalg.norm(r); o.append((l,k*l.get('reach',8)**2/(l.get('reach',8)**2+n*n),r/max(n,1e-6)))
        return sorted(o,key=lambda q:-q[1])
    def shadow(s,p,h,t):
        """Where the top of something h tall at p throws its shadow on the ground, by the strongest light that casts."""
        for l,k,d in s.light_at(p+V(0,h*.6,0),t):
            if l.get('casts',True) and d[1]>.03: return V(p[0]-d[0]/d[1]*h,p[1],p[2]-d[2]/d[1]*h),k,l['id']
        return None
    def strand(s,anchor,length,t,n=7,stiff=.0,material='hair',back=1.2):
        """A hanging strand (hair, sash, robe hem, branch) as a chain. anchor(t)->point. Feels the same field as everything else."""
        m=MAT[material]; L=length/n; dt=1/96; t0=max(0,t-back); A=anchor(t0); P=np.array([A+V(0,-L*i,0) for i in range(n+1)]); O=P.copy()
        for j in range(int((t-t0)/dt)+1):
            u=t0+j*dt; v=(P-O)*.985; O=P.copy(); f=s.field(P[-1],u)*m['catch']; P=P+v+(f+V(0,-s.g*(1-stiff),0))*dt*dt; P[0]=anchor(u)
            for _ in range(6):
                for i in range(n):
                    d=P[i+1]-P[i]; q=np.linalg.norm(d); c=d/max(q,1e-9)*(q-L)
                    if i: P[i]+=c*.5; P[i+1]-=c*.5
                    else: P[i+1]-=c
            if stiff>0:                                       # once a step a stiff strand is drawn back toward hanging straight from the node above (0 limp, 1 rigid); before, stiff was accepted and ignored
                for i in range(n): P[i+1]+=(P[i]+V(0,-L,0)-P[i+1])*stiff
        return P
class Camera:
    def __init__(s,q,t,w=1280,h=720):
        u=(t-q['t0'])/max(q['t1']-q['t0'],1e-6); u=min(1,max(0,u)); mix=lambda a,b:V(*a)+(V(*b)-V(*a))*u; s.eye=mix(q['eye'],q.get('eye2',q['eye'])); l=mix(q['look'],q.get('look2',q['look'])); s.f=(l-s.eye)/np.linalg.norm(l-s.eye); r=np.cross(V(0,1,0),s.f); s.r=r/np.linalg.norm(r); s.u=np.cross(s.f,s.r); s.w,s.h=w,h; s.k=w/2/math.tan(math.radians(q['fov']/2))
    def pt(s,p):
        d=p-s.eye; z=d@s.f; return None if z<.1 else (s.w/2+s.k*(d@s.r)/z,s.h/2-s.k*(d@s.u)/z,z)
    def side(s,a):
        """Which way a world direction reads on screen."""
        x,y=a@s.r,a@s.u; n=np.linalg.norm(a)
        if n<.25: return 'none'
        return ('right' if x>0 else 'left') if abs(x)>=abs(y)*.8 and abs(x)>.25*n else ('up' if y>0 else 'down') if abs(y)>.25*n else 'depth'
