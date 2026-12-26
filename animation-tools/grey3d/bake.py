"""Positions of everything for every frame, for Blender. Loose stones come from the world engine's physics.
bake.py SCENE.py OUT.json    The scene file gives the figures F, frame(t), cam(t), T0, T1, FPS, the world file WORLD (path, relative to the scene file),
and, optionally: seen(figure, t) -> 0 to 1, how much of a figure shows (someone forming out of haze); and, if hair moves: HAIR_LIFT {figure: where the hair is tied} and wind(t, frame number, figure, hair root) -> the air's push on it.
HAIR_AIR=dict(gain={force id or kind: number}) in the scene file replaces wind(): every node of the hair is then moved by the world's own field at that node
(World.field, the one the loose stones answer), times the gain the scene declares for hair for each force. One air, one direction, one clock."""
import sys,json; from pathlib import Path
if len(sys.argv)<3: sys.exit('usage: python3 bake.py SCENE.py OUT.json')
sys.path.insert(0,str(Path(__file__).resolve().parent)); sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'gates')); import planfile
SC=planfile.load(sys.argv[1]); globals().update({k:v for k,v in vars(SC).items() if not k.startswith('__')}); from engine import World
LIFT=getattr(SC,'HAIR_LIFT',{}); wind=getattr(SC,'wind',lambda t,n,i,a0:0); AIRH=getattr(SC,'HAIR_AIR',None); seen=getattr(SC,'seen',lambda i,t:1.)      # seen(figure, t): how much of the figure shows, 0 to 1 (haze, a fade); written to diag for the gates and every later stage
W=World(str(Path(sys.argv[1]).resolve().parent/WORLD)); N=int(round((T1-T0)*FPS)); O=dict(fps=FPS,unit='m',places=W.d['places'],h={i:F[i].h for i in F},hair={i:F[i].hair for i in F},frames=[],stones={i:e['size'] for i,e in W.ent.items() if e['kind']=='debris'})
S={}
for n in range(N):
    t=T0+n/FPS; J=frame(t); c,e,l=cam(t); fr_={}; dg={}
    for i,j in J.items():
        q={k:[round(float(x),4) for x in v] for k,v in j.items() if getattr(v,'ndim',0)==1}
        if F[i].hair:                                                   # hair feels gravity, the pull, the blast and the air it moves through
            m=9 if F[i].hair>.3 else 4; L=F[i].hair/m; a0=j['head']-j['nose']*.085+UP*LIFT.get(i,-.02); st=S.get(i)
            if st is None or np.linalg.norm(st[0][0]-a0)>1: st=[np.array([a0-UP*L*k for k in range(m+1)])]*2
            p,o=st; sub=3
            for _ in range(sub):
                w=wind(t,n,i,a0) if AIRH is None else np.array([W.field(x_,t,AIRH.get('gain')) for x_ in p])
                v=(p-o)*.93; o=p.copy(); p=p+v+(w-UP*9.8)*(1/72)**2*2.0; p[0]=a0
                for _ in range(8):
                    for k in range(m): g=p[k+1]-p[k]; x=np.linalg.norm(g); p[k+1]-=g/max(x,1e-9)*(x-L)*(1 if k==0 else .5); p[k]+=(g/max(x,1e-9)*(x-L)*.5 if k else 0)
                p[:,1]=np.maximum(p[:,1],.02)
            S[i]=[p,o]; q['hair']=[[round(float(x),4) for x in v] for v in p]
        fr_[i]=q; nx=[x for x in F[i].poses if x[0]>t]                 # diag: what only the rig knows (reach of the solver, neck turn, the path point, whether a pose change is under way)
        dg[i]=dict(over=round(float(j['over']),4),arm=round(float(j.get('overarm',0)),4),turn=round(float(j.get('turn',0)),2),lift=round(float(j.get('lift',0)),4),pole=int(j.get('pole',0)),motion=str(j.get('motion','')),seen=round(float(seen(i,t)),3),neck=round(float(j['neckyaw']),2),moving=bool(nx and t>=nx[0][0]-(nx[0][3] if len(nx[0])>3 else .3)),root=[round(float(x),4) for x in F[i].root(t)])
    O['frames'].append(dict(t=round(t,4),n=c[2],what=c[3],eye=e.tolist(),look=l.tolist(),fov=c[6],roll=c[7],J=fr_,diag=dg,st={i:[*map(float,W.at(i,t)['p']),float(W.at(i,t)['yaw'])] for i in O['stones']}))
O['paths']={i:F[i].pathreport() for i in F if hasattr(F[i],'pathreport')}      # every key of every ground path: the acceleration it really uses, exactly, for the blocking gate (BLK-07)
json.dump(O,open(sys.argv[2],'w')); print(N,'frames baked')
