"""Gate for the grey movement: reach, ground, planted feet, sudden jumps, necks, contacts, people standing inside each other, and who is really in frame."""
from scene34 import *
def side(e,l,fov,p,asp=16/9):
    f=l-e; f/=np.linalg.norm(f); r=np.cross(UP,f); r/=np.linalg.norm(r); u=np.cross(f,r); d=p-e; z=d@f
    if z<.1: return None
    k=1/math.tan(math.radians(fov/2)); return (d@r)/z*k,(d@u)/z*k*asp
def run():
    bad={}; add=lambda k,t,m: bad.setdefault(k,[]).append((round(t,2),m)); prev=None; pv={}; N=int(round((T1-T0)*FPS)); seen={}
    for n in range(N):
        t=T0+n/FPS; J=frame(t); c,e,l=cam(t)
        for i,j in J.items():
            h=F[i].h
            if j['over']>.02: add(f'{i}: leg target out of reach',t,round(j['over'],3))
            Z=[x for x in F[i].poses if x[0]>t]; moving=Z and t>=Z[0][0]-(Z[0][3] if len(Z[0])>3 else .3)      # between poses the hand is in the air, so reach is judged in the held pose
            if not moving and j.get('overarm',0)>.03: add(f'{i}: hand target out of reach',t,round(j['overarm'],3))
            low=min(j[k][1] for k in('hip','neck','head','Lknee','Rknee','Lankle','Rankle','Lhand','Rhand'))
            if low<-.001: add(f'{i}: through the floor',t,round(low,3))
            if abs(j['neckyaw'])>80: add(f'{i}: neck',t,j['neckyaw'])
            if prev and i in prev:
                for k in('hip','head','Lhand','Rhand','Lankle','Rankle'):
                    v=(j[k]-prev[i][k])*FPS; s=np.linalg.norm(v); lim=dict(hip=9.5,head=11).get(k,17)*(1.2 if 23<=t<24 else 1)      # the blast throws them, so faster is right there
                    if s>lim: add(f'{i}: {k} jumps',t,f'{s:.1f} m/s')
                q=F[i].poses; g=[x for x in q if x[0]<=t]; nxt=[x for x in q if x[0]>t]; still=not nxt or t<nxt[0][0]-(nxt[0][3] if len(nxt[0])>3 else .3)
                if g and still and g[-1][1] in('run','sprint','walk'):
                    for k in('Lankle','Rankle'):
                        if j[k][1]<ANK*h+.002 and prev[i][k][1]<ANK*h+.002:
                            s=np.linalg.norm((j[k]-prev[i][k])[[0,2]])*FPS
                            if s>.25: add(f'{i}: planted foot skates',t,f'{s:.2f} m/s')
            z=side(e,l,c[6],j['head']); seen.setdefault(c[2],{}).setdefault(i,[]).append(bool(z and abs(z[0])<1 and abs(z[1])<1))
        I=list(J)
        for a in range(len(I)):
            for b in range(a+1,len(I)):
                q=np.linalg.norm(J[I[a]]['head']-J[I[b]]['head'])
                if q<.235: add(f'{I[a]} and {I[b]}: heads collide',t,round(q,2))
                d=np.linalg.norm(((J[I[a]]['hip']+J[I[a]]['neck'])-(J[I[b]]['hip']+J[I[b]]['neck']))/2)
                if d<.27: add(f'{I[a]} and {I[b]}: bodies overlap',t,round(d,2))
        for a,b,k,who,jt in F['hero'].hands:
            if a+.3<=t<=b-.25 and who in J:
                d=np.linalg.norm(J['hero'][k[0]+'hand']-jt(J[who]))
                if d>.06: add(f'hero {k} not touching {who}',t,round(d,2))
        prev=J
    return bad,seen
if __name__=='__main__':
    b,s=run()
    for k,v in sorted(b.items()): print('FAIL',k,f'x{len(v)}',v[0],'to',v[-1][0],'worst',max(v,key=lambda q:float(str(q[1]).split()[0]) if 'floor' not in k else -q[1]))
    print('PASS: no faults' if not b else f'{len(b)} kinds of fault')
    for k,v in s.items(): print(k,{i:f'{sum(x)}/{len(x)}' for i,x in v.items() if any(x)})
