"""Bounded upright rigid-prop transport, source-calibrated numeric physics.

No force assumptions: measured object mass/COM, friction and per-digit
capacity plus holder mass/ground capacities must be explicit. A conservative
polyhedral friction cone gives a numerical wrench witness; a synthetic or
asserted calibration is never production approval. No rotation, impact,
locomotion, transfer, cloth or arbitrary object collision model.
"""
import hashlib,json,math,sys
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'grey3d'))
from motion3_clock import MotionClock
G=9.81;FORMAT='supported-prop-transport-1';CAL='prop-load-calibration-1'
DIGITS=('palm','thumb','index','middle','ring','little')

def num(v,positive=False):
    return type(v) in (int,float) and math.isfinite(v) and (v>0 if positive else v>=0)
def hexsha(v):return isinstance(v,str) and len(v)==64 and all(c in '0123456789abcdef' for c in v)
def need(v,text):
    if not v:raise ValueError(text)
def vector(v,n=3):
    need(isinstance(v,(list,tuple)) and len(v)==n and all(type(x) in (int,float) and math.isfinite(x) for x in v),'finite explicit metric vector required');return np.asarray(v,float)
def geom_sha(faces):
    data=sorted((name,np.round(np.asarray(p,float),6).tolist()) for name,p in faces)
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def calibration(c,mass,holder_mass,rig_sha,geometry_sha):
    keys={'format','evidence','object_mass_kg','object_com_m','geometry_sha256','holder_mass_kg','skeleton_sha256','material_mu','digit_normal_capacity_N','ground_normal_capacity_N','source_support_capacity_N','destination_support_capacity_N'}
    need(isinstance(c,dict) and set(c)==keys and c['format']==CAL,'missing exact prop load calibration')
    e=c['evidence'];need(isinstance(e,dict) and set(e)=={'kind','source','sha256'} and e['kind'] in ('synthetic','calibration') and isinstance(e['source'],str) and e['source'].strip() and hexsha(e['sha256']),'calibration source evidence missing')
    need(num(mass,True) and num(holder_mass,True) and num(c['object_mass_kg'],True) and num(c['holder_mass_kg'],True) and c['object_mass_kg']==mass and c['holder_mass_kg']==holder_mass,'object/holder calibrated mass differs or missing')
    need(hexsha(rig_sha) and rig_sha==c['skeleton_sha256'] and geometry_sha==c['geometry_sha256'],'calibration wrong rig or material geometry')
    vector(c['object_com_m'])
    need(num(c['material_mu'],True) and c['material_mu']<=2,'calibrated friction missing/outside supported range')
    for k,ids in [('digit_normal_capacity_N',set(DIGITS)),('ground_normal_capacity_N',{'L','R'})]:
        d=c[k];need(isinstance(d,dict) and set(d)==ids and all(num(v,True) for v in d.values()),k+' missing calibrated loads')
    need(num(c['source_support_capacity_N'],True) and num(c['destination_support_capacity_N'],True),'base normal capacity missing')
    return c

def interval(v,last,name):
    need(isinstance(v,list) and len(v)==2 and all(type(x)is int for x in v) and 0<=v[0]<v[1]<=last,'bad '+name+' native interval')
    return v
def trajectory(clock,source,destination,lift_height,ph,mass,*,route=None):
    """C2 uptake, raise, lower and unload. Exact ticks and force balance.
    Optional exact authored walking route moves the upright load; no inferred
    route or rotation. Object remains upright and no impact/velocity discontinuity."""
    p0,p1=vector(source),vector(destination);need(num(lift_height,True) and lift_height<=1 and num(mass,True),'unsupported lift height or missing mass')
    names=('take_load','raise','lower','unload');need(set(ph)==set(names)|({'carry'} if route is not None else set()),'complete native transport phases required')
    a,b,c,d=[interval(ph[k],clock.terminal_i,k) for k in names]
    need(a[1]==b[0] and b[1]<=c[0] and c[1]==d[0],'overlapping/gapped load phases')
    hz=float(clock.hz);need(all((v[1]-v[0])/hz>=.1 for v in (a,b,c,d)),'transport phase too short')
    peak=np.array([p0[0],max(p0[1],p1[1])+lift_height,p0[2]])
    n=clock.samples_n;pos=np.tile(p0,(n,1));vel=np.zeros((n,3));acc=np.zeros((n,3));hand=np.zeros((n,3));base=np.full(n,mass*G)
    def ramp(i):
        t=np.linspace(0,1,i[1]-i[0]+1);return t**3*(10-15*t+6*t*t)
    hand[a[0]:a[1]+1,1]=mass*G*ramp(a);base[a[0]:a[1]+1]=mass*G-hand[a[0]:a[1]+1,1]
    def move(seg,x,y):
        j,k=seg;t=np.linspace(0,1,k-j+1);dt=(k-j)/hz;D=y-x
        pos[j:k+1]=x+np.outer(t**3*(10-15*t+6*t*t),D)
        vel[j:k+1]=np.outer(30*t*t*(1-t)**2,D)/dt
        acc[j:k+1]=np.outer(60*t*(1-t)*(1-2*t),D)/dt**2
    move(b,p0,peak)
    if route is None:
        pos[b[1]:c[0]+1]=peak;move(c,peak,p1)
    else:
        # Exact independently authored actor route. Same C2 speed profile
        # as the native ground walking planner, integrated analytically.
        need(isinstance(route,dict) and set(route)=={'origin_xz','goal_xz','ground_surface','first_foot','source','request'},'invalid authored carry route')
        origin,goal=vector(route['origin_xz'],2),vector(route['goal_xz'],2)
        delta=goal-origin;D=float(np.linalg.norm(delta));need(D>=.02,'carry route has no meaningful travel')
        need(route['first_foot'] in ('L','R') and isinstance(route['source'],str) and route['source'].strip(),'exact authored carry route/foot absent')
        e=interval(ph['carry'],clock.terminal_i,'carry');need(b[1]<=e[0]<e[1]<=c[0],'carry overlaps lift or placement')
        duration=(e[1]-e[0])/hz;Ta=min(1.,.35*duration);Td=Ta;vc=D/(duration-Ta/2-Td/2)
        tt=np.arange(e[1]-e[0]+1)/hz
        def smooth(x):x=np.clip(x,0,1);return x**3*(10-15*x+6*x*x)
        def area(x):x=np.clip(x,0,1);return x**4*(2.5-3*x+x*x)
        def deriv(x):x=np.clip(x,0,1);return 30*x*x*(1-x)**2
        dist=vc*(Ta*area(tt/Ta)+np.clip(tt-Ta,0,duration-Ta-Td)+np.clip(tt-(duration-Td),0,Td)-Td*area((tt-(duration-Td))/Td))
        sp=vc*smooth(tt/Ta)*(1-smooth((tt-(duration-Td))/Td))
        ac=vc*(deriv(tt/Ta)/Ta*(1-smooth((tt-(duration-Td))/Td))-smooth(tt/Ta)*deriv((tt-(duration-Td))/Td)/Td)
        axis=np.array([delta[0]/D,0.,delta[1]/D]);end=peak+axis*D
        pos[b[1]:e[0]+1]=peak;pos[e[0]:e[1]+1]=peak+np.outer(dist,axis);vel[e[0]:e[1]+1]=np.outer(sp,axis);acc[e[0]:e[1]+1]=np.outer(ac,axis)
        need(np.linalg.norm(pos[e[1]]-end)<1e-8,'carry analytic path endpoint differs')
        pos[e[1]:c[0]+1]=end;move(c,end,p1)
    pos[c[1]:]=p1
    hand[b[0]:c[1]+1]=mass*(acc[b[0]:c[1]+1]+[0,G,0]);base[b[0]:c[1]+1]=0.
    hand[d[0]:d[1]+1,1]=mass*G*(1-ramp(d));base[d[0]:d[1]+1]=mass*G-hand[d[0]:d[1]+1,1]
    need(np.min(hand[:,1])>=0,'lift profile demands a downward grip force not supported')
    need(np.max(np.abs(hand+base[:,None]*[0,1,0]-mass*(acc+[0,G,0])))<1e-8,'force transfer does not balance')
    return dict(pos=pos,vel=vel,acc=acc,hand=hand,base=base,peak=peak)

def wrench(points,force,torque,com,*,facets=8):
    """Conservative inscribed friction-cone LP with shared normal capacity.
    points: list of {group, vertices, normal inward, mu, capacity_N}.
    Return exact feasible numerical witness; missing contact never passes.
    """
    F=np.asarray(force,float);Q=np.asarray(torque,float);C=np.asarray(com,float)
    groups={};columns=[];owns=[]
    for c in points:
        key=c['group'];cap=c['capacity_N'];mu=c['mu'];n=np.asarray(c['normal'],float);V=np.asarray(c['vertices'],float)
        need(num(cap,True) and num(mu) and n.shape==(3,) and abs(np.linalg.norm(n)-1)<1e-5 and V.ndim==2 and V.shape[1]==3 and len(V)>0 and np.isfinite(V).all(),'bad calibrated contact cone')
        if key in groups:need(groups[key]==cap,'contradictory shared contact capacity')
        groups[key]=cap
        ref=np.eye(3)[np.argmin(np.abs(n))];u=np.cross(n,ref);u/=np.linalg.norm(u);v=np.cross(n,u)
        for p in V:
            for j in range(facets):
                t=2*np.pi*j/facets;f=n+mu*(u*np.cos(t)+v*np.sin(t))
                columns.append(np.r_[f,np.cross(p-C,f)]);owns.append(key)
    if not columns:return None
    A=np.asarray(columns).T;B=np.array([[int(k==a) for a in owns] for k in groups],float);limit=np.array(list(groups.values()))
    sol=linprog(np.ones(A.shape[1]),A_ub=B,b_ub=limit,A_eq=A,b_eq=np.r_[F,Q],bounds=(0,None),method='highs')
    if not sol.success or np.max(np.abs(A@sol.x-np.r_[F,Q]))>1e-5 or np.max(B@sol.x-limit)>1e-6:return None
    return {k:float(v) for k,v in zip(groups,B@sol.x)}
