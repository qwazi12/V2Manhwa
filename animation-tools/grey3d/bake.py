"""Positions of everything for every frame, for Blender. Loose stones come from the world engine's physics.
bake.py [OUT.json]   (default bake.json here)"""
import json; from scene34 import *; from engine import World
W=World('../world/ch34-courtyard.json'); N=int(round((T1-T0)*FPS)); O=dict(fps=FPS,places=W.d['places'],h={i:F[i].h for i in F},hair={i:F[i].hair for i in F},frames=[],stones={i:e['size'] for i,e in W.ent.items() if e['kind']=='debris'})
def pull(t): return max(0,min(1,(23.0-t)/.1)) if t<23.1 else 0
S={}
for n in range(N):
    t=T0+n/FPS; J=frame(t); c,e,l=cam(t); fr_={}; dg={}
    for i,j in J.items():
        q={k:[round(float(x),4) for x in v] for k,v in j.items() if getattr(v,'ndim',0)==1}
        if F[i].hair:                                                   # hair feels gravity, the pull, the blast and the air it moves through
            m=9 if F[i].hair>.3 else 4; L=F[i].hair/m; a0=j['head']-j['nose']*.085+UP*(.05 if i=='ponytail' else -.02); st=S.get(i)
            if st is None or np.linalg.norm(st[0][0]-a0)>1: st=[np.array([a0-UP*L*k for k in range(m+1)])]*2
            p,o=st; sub=3
            for _ in range(sub):
                d=V(9,.9,5)-a0; d/=np.linalg.norm(d); w=d*(17*pull(t))*(1+.35*math.sin(t*9+n*.1+len(i)))+(-d*70*max(0,1-(t-23)/.9) if 23<=t<23.9 else 0)+V(math.sin(t*2.3),0,math.cos(t*1.7))*.8
                v=(p-o)*.93; o=p.copy(); p=p+v+(w-UP*9.8)*(1/72)**2*2.0; p[0]=a0
                for _ in range(8):
                    for k in range(m): g=p[k+1]-p[k]; x=np.linalg.norm(g); p[k+1]-=g/max(x,1e-9)*(x-L)*(1 if k==0 else .5); p[k]+=(g/max(x,1e-9)*(x-L)*.5 if k else 0)
                p[:,1]=np.maximum(p[:,1],.02)
            S[i]=[p,o]; q['hair']=[[round(float(x),4) for x in v] for v in p]
        fr_[i]=q; nx=[x for x in F[i].poses if x[0]>t]                 # diag: what only the rig knows (reach of the solver, neck turn, the path point, whether a pose change is under way)
        dg[i]=dict(over=round(float(j['over']),4),arm=round(float(j.get('overarm',0)),4),neck=round(float(j['neckyaw']),2),moving=bool(nx and t>=nx[0][0]-(nx[0][3] if len(nx[0])>3 else .3)),root=[round(float(x),4) for x in F[i].root(t)])
    O['frames'].append(dict(t=round(t,4),n=c[2],what=c[3],eye=e.tolist(),look=l.tolist(),fov=c[6],roll=c[7],J=fr_,diag=dg,st={i:[*map(float,W.at(i,t)['p']),float(W.at(i,t)['yaw'])] for i in O['stones']}))
import sys; json.dump(O,open(sys.argv[1] if len(sys.argv)>1 else 'bake.json','w')); print(N,'frames baked')
