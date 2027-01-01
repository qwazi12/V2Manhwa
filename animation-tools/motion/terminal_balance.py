"""Sparse native-clock bounded horizontal COM terminal feasibility.

Reduced-order, one common calibrated horizontal support plane, a declared
positive normal reaction and external acceleration per native tick, and ZERO
angular-momentum-rate assumption. Supports are exact finite convex polygons,
not planned labels. No articulated pose, force/pressure distribution, source
approval, or production acceptance follows from this numerical candidate.
A missing/airborne/sloped support or infeasible stop is refused, never retimed.
"""
from __future__ import annotations
import hashlib,json,math
import numpy as np
from scipy import sparse
from scipy.optimize import linprog
FORMAT='terminal-com-bound-1';OUTPUT='terminal-com-candidate-1';HZ=240;G=9.81
DIRECTIONS=16;EPS=1e-7;VERIFY_EPS=1e-5
class Refused(ValueError):pass
class NumericalUnresolved(Refused):pass
def need(x,msg):
    if not x:raise Refused(msg)
def finite(x):return type(x) in (int,float) and math.isfinite(x)
def vector(x):return type(x) is list and len(x)==2 and all(finite(v) for v in x)
def seal(x):return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
def sha(x):return hashlib.sha256(canon(x)).hexdigest()

def polygon(p):
    need(type(p) is list and 3<=len(p)<=20 and all(vector(v) for v in p),'finite support polygon missing or unsupported')
    P=np.asarray(p,float);need(len({tuple(v) for v in P})==len(P),'duplicate support polygon corner');edges=np.roll(P,-1,axis=0)-P;length=np.linalg.norm(edges,axis=1);need(np.isfinite(length).all() and np.all(length>EPS),'degenerate support edge')
    n=np.column_stack((edges[:,1],-edges[:,0]))/length[:,None]
    # All other vertices lie strictly on the inside of every CCW edge. This
    # rejects self-crossings, concavity and collinear or reversed vertex order.
    delta=P[None,:,:]-P[:,None,:];d=np.einsum('ij,ikj->ik',n,delta)
    mask=np.ones(d.shape,bool);ii=np.arange(len(P));mask[ii,ii]=False;mask[ii,(ii+1)%len(P)]=False
    need(np.all(d[mask]<-EPS),'support must be strictly convex CCW material polygon')
    return P,n,np.sum(n*P,axis=1)

def spec(s):
    fields={'format','hz','ticks','support_plane_y_m','start','terminal_position_m','limits','samples','reference_position_m','evidence','assumptions'}
    need(type(s) is dict and set(s)==fields and s['format']==FORMAT and type(s['hz']) is int and s['hz']==HZ,'exact native terminal solver contract required')
    ticks=s['ticks'];need(type(ticks) is list and 8<=len(ticks)<=1441 and all(type(x) is int for x in ticks) and ticks[0]>=0 and ticks==list(range(ticks[0],ticks[0]+len(ticks))),'missing/duplicate/out-of-order native ticks or unbounded terminal interval')
    model=s['assumptions'];need(finite(s['support_plane_y_m']) and type(model) is dict and set(model)=={'horizontal_common_plane','angular_momentum_rate_Nm_per_kg'} and model['horizontal_common_plane'] is True and type(model['angular_momentum_rate_Nm_per_kg']) is list and len(model['angular_momentum_rate_Nm_per_kg'])==3 and all(finite(x) and x==0 for x in model['angular_momentum_rate_Nm_per_kg']),'unsupported noncoplanar/unknown angular momentum model')
    st=s['start'];need(type(st) is dict and set(st)=={'position_m','velocity_mps','acceleration_mps2'} and all(vector(x) for x in st.values()) and vector(s['terminal_position_m']),'exact incoming C1/C2 and terminal position required')
    lim=s['limits'];need(type(lim) is dict and set(lim)=={'speed_mps','accel_mps2','jerk_mps3','support_margin_m'} and all(finite(v) and v>0 for v in lim.values()) and lim['accel_mps2']<=7.0,'missing calibrated bounds or more than existing ground acceleration cap')
    need(type(s['reference_position_m']) is list and len(s['reference_position_m'])==len(ticks) and all(vector(v) for v in s['reference_position_m']),'exact nominal reference trajectory required')
    rows=s['samples'];need(type(rows) is list and len(rows)==len(ticks),'missing actual material support samples')
    geometry=[]
    for t,r in zip(ticks,rows):
        need(type(r) is dict and set(r)=={'i','height_m','normal_accel_mps2','friction','external_accel_xz_mps2','support_polygon_xz_m'} and type(r['i']) is int and r['i']==t,'foreign/duplicate native support sample')
        need(finite(r['height_m']) and r['height_m']>0 and finite(r['normal_accel_mps2']) and 0<r['normal_accel_mps2']<=3.5*G and finite(r['friction']) and r['friction']>0 and vector(r['external_accel_xz_mps2']) and math.isfinite(r['height_m']/r['normal_accel_mps2']) and math.isfinite(r['friction']*r['normal_accel_mps2']),'unknown or airborne/tensile/excessive normal force, height, material friction or external force')
        geometry.append(polygon(r['support_polygon_xz_m']))
    e=s['evidence'];need(type(e) is dict and set(e)=={'kind','sha256','description'} and e['kind'] in ('synthetic-fixture','metric-draft') and seal(e['sha256']) and isinstance(e['description'],str) and e['description'].strip(),'independent draft geometry/dynamics calibration provenance missing')
    maxdv=sum(min(lim['accel_mps2'],r['friction']*r['normal_accel_mps2']+float(np.linalg.norm(r['external_accel_xz_mps2']))) for r in rows)/HZ
    need(float(np.linalg.norm(st['velocity_mps']))<=maxdv+EPS,'insufficient calibrated acceleration/time to stop incoming velocity')
    return geometry

def _metrics(s,X,V,A,geometry,*,validate=True):
    sp=np.linalg.norm(V,axis=1);ac=np.linalg.norm(A,axis=1);jk=np.linalg.norm(np.diff(A,axis=0)*HZ,axis=1);lim=s['limits'];margin=[];ground=[]
    if validate:need(sp.max()<=lim['speed_mps']+VERIFY_EPS and ac.max()<=lim['accel_mps2']+VERIFY_EPS and jk.max()<=lim['jerk_mps3']+VERIFY_EPS,'actual native velocity/acceleration/jerk exceeds calibrated limit')
    for k,(r,(_,n,b)) in enumerate(zip(s['samples'],geometry)):
        ext=np.asarray(r['external_accel_xz_mps2']);rel=A[k]-ext;force=float(np.linalg.norm(rel));ground.append(force);cop=X[k]-r['height_m']/r['normal_accel_mps2']*rel;d=float(np.min(b-n@cop));margin.append(d)
        if validate:need(force<=r['friction']*r['normal_accel_mps2']+VERIFY_EPS and d>=lim['support_margin_m']-VERIFY_EPS,f'actual ground force/CoP exceeds calibrated finite support tick {r["i"]}')
    return dict(max_speed_mps=float(sp.max()),max_accel_mps2=float(ac.max()),max_jerk_mps3=float(jk.max()),max_ground_accel_mps2=float(max(ground)),minimum_support_margin_m=float(min(margin)))

def verify(s,out):
    P=spec(s);fields={'format','spec_sha256','ticks','position_m','velocity_mps','acceleration_mps2','status','production_eligible','metrics'}
    need(type(out) is dict and set(out)==fields and out['format']==OUTPUT and out['spec_sha256']==sha(s) and out['ticks']==s['ticks'] and all(type(t) is int for t in out['ticks']) and out['status']=='REDUCED_ORDER_FEASIBLE_DIAGNOSTIC' and out['production_eligible'] is False,'stale/foreign or unqualified terminal candidate')
    arr=[]
    for k in ('position_m','velocity_mps','acceleration_mps2'):
        need(type(out[k]) is list and len(out[k])==len(s['ticks']) and all(vector(v) for v in out[k]),'incomplete native COM candidate '+k);arr.append(np.asarray(out[k],float))
    X,V,A=arr;dt=1/HZ
    # Actual trajectory is piecewise cubic position with linearly varying
    # acceleration. Published velocity and acceleration must independently
    # reproduce every native position/velocity transition from true incoming
    # data; merely declaring terminal zero cannot pass.
    need(np.max(np.abs(V[1:]-V[:-1]-.5*dt*(A[:-1]+A[1:])))<=EPS and np.max(np.abs(X[1:]-X[:-1]-dt*V[:-1]-dt*dt*(A[:-1]/3.+A[1:]/6.)))<=EPS,'actual candidate violates exact native position/velocity integration')
    for measured,want in ((X[0],s['start']['position_m']),(V[0],s['start']['velocity_mps']),(A[0],s['start']['acceleration_mps2']),(X[-1],s['terminal_position_m']),(V[-1],[0.,0.]),(A[-1],[0.,0.])):
        need(np.linalg.norm(measured-want)<=EPS,'incoming or source terminal C1/C2 boundary differs')
    metrics=_metrics(s,X,V,A,P);need(type(out['metrics']) is dict and set(out['metrics'])==set(metrics) and all(finite(out['metrics'][k]) and abs(out['metrics'][k]-v)<=VERIFY_EPS for k,v in metrics.items()),'reported terminal metrics differ from actual remeasurement')
    return metrics

def solve(s):
    geometry=spec(s);N=len(s['ticks']);lim=s['limits'];origin=np.asarray(s['start']['position_m']);ref=np.asarray(s['reference_position_m'])-origin;dt=1/HZ
    # Position, velocity, acceleration and absolute position-deviation slack.
    # Separate integrated variables avoid ill-conditioned dt^-3 position
    # differences in the LP. Validation checks the resulting exact integration.
    def index(kind,i,j):return 2*N*kind+2*i+j
    V=8*N;rows=[];cols=[];data=[];rhs=[];er=[];ec=[];ed=[];eb=[]
    def add(d,b):
        k=len(rhs);rhs.append(float(b));rows.extend([k]*len(d));cols.extend(d);data.extend(d.values())
    def eq(d,b):
        k=len(eb);eb.append(float(b));er.extend([k]*len(d));ec.extend(d);ed.extend(d.values())
    def addv(terms,normal,b):add({index(kind,i,j):float(c*n) for (kind,i),c in terms.items() for j,n in enumerate(normal) if abs(c*n)>1e-15},b)
    D=np.column_stack((np.cos(np.arange(DIRECTIONS)*2*np.pi/DIRECTIONS),np.sin(np.arange(DIRECTIONS)*2*np.pi/DIRECTIONS)));inscribed=math.cos(math.pi/DIRECTIONS)
    for kind,i,value in ((0,0,[0.,0.]),(1,0,s['start']['velocity_mps']),(2,0,s['start']['acceleration_mps2']),(0,N-1,np.asarray(s['terminal_position_m'])-origin),(1,N-1,[0.,0.]),(2,N-1,[0.,0.])):
        for j in range(2):eq({index(kind,i,j):1.},value[j])
    for k in range(N):
        for j in range(2):
            x=index(0,k,j);z=index(3,k,j);add({x:1.,z:-1.},ref[k,j]);add({x:-1.,z:-1.},-ref[k,j])
            if k<N-1:
                eq({index(1,k+1,j):1.,index(1,k,j):-1.,index(2,k,j):-dt/2,index(2,k+1,j):-dt/2},0.)
                eq({index(0,k+1,j):1.,index(0,k,j):-1.,index(1,k,j):-dt,index(2,k,j):-dt*dt/3,index(2,k+1,j):-dt*dt/6},0.)
        r=s['samples'][k];_,n,b=geometry[k];ext=np.asarray(r['external_accel_xz_mps2']);hF=r['height_m']/r['normal_accel_mps2'];force=r['friction']*r['normal_accel_mps2']
        for u in D:
            addv({(1,k):1.},u,lim['speed_mps']*inscribed);addv({(2,k):1.},u,lim['accel_mps2']*inscribed);addv({(2,k):1.},u,force*inscribed+float(u@ext))
            if k<N-1:addv({(2,k):-1.,(2,k+1):1.},u,lim['jerk_mps3']*dt*inscribed)
        for u,g in zip(n,b):addv({(0,k):1.,(2,k):-hF},u,g-float(u@(origin+hF*ext))-lim['support_margin_m'])
    A=sparse.coo_matrix((data,(rows,cols)),shape=(len(rhs),V)).tocsr();E=sparse.coo_matrix((ed,(er,ec)),shape=(len(eb),V)).tocsr();objective=np.r_[np.zeros(6*N),np.ones(2*N)/(2*N)];bounds=[(None,None)]*(6*N)+[(0.,None)]*(2*N)
    ans=linprog(objective,A_ub=A,b_ub=rhs,A_eq=E,b_eq=eb,bounds=bounds,method='highs',options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9,'time_limit':30.})
    if not ans.success or ans.x is None:
        msg=str(ans.message)[:300]
        if getattr(ans,'status',None)==2 and 'unknown' not in msg.lower() and 'infeasible' in msg.lower():raise Refused('no bounded terminal trajectory over actual support/time/force: '+msg)
        raise NumericalUnresolved('terminal solver unresolved, not mathematical infeasibility: '+msg)
    X=ans.x[:2*N].reshape(N,2)+origin;v=ans.x[2*N:4*N].reshape(N,2);a=ans.x[4*N:6*N].reshape(N,2)
    out=dict(format=OUTPUT,spec_sha256=sha(s),ticks=s['ticks'],position_m=X.tolist(),velocity_mps=v.tolist(),acceleration_mps2=a.tolist(),status='REDUCED_ORDER_FEASIBLE_DIAGNOSTIC',production_eligible=False,metrics=_metrics(s,X,v,a,geometry))
    try:verify(s,out)
    except Refused as e:raise NumericalUnresolved('independent numerical terminal verification did not certify solver result: '+str(e)) from e
    return out
