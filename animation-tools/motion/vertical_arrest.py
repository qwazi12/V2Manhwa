"""Bounded, *diagnostic* one-axis arrest kernel for a single suspended grip.

This is an isolated force/impulse model, not a certifier of a complete 3-D
catch. The caller supplies exact contact interval, incoming state, supported
holder envelope, measured/synthetic capacities and clearance. An arrest
starts at contact with zero reaction and ends at suspended equilibrium with
body weight on the grip. No floor, invisible tether, extra grip, horizontal
force, invented strength, or mid-air release is supplied. A real studio
worker must additionally solve and independently verify actual grip, contact
compliance, both articulated bodies, torque and world/support geometry at
every native tick before integrating this trace.
"""
import hashlib,json,math,os,sys,tempfile
from pathlib import Path

import numpy as np
from numpy.polynomial import Polynomial as Poly

if str(Path(__file__).resolve().parents[1]/'grey3d') not in sys.path:sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'grey3d'))
from motion3_clock import MotionClock,rational,integer

FORMAT='vertical-arrest-1'
TRACE='vertical-arrest-trace-1'
VERSION=1
RATES=(120,240,480)
G=9.81
class Refused(ValueError):pass

def require(ok,why):
    if not ok:raise Refused(why)

def box(d,keys,label):
    require(isinstance(d,dict) and set(d)==set(keys),f'{label}: exact typed fields required')
    return d

def num(v,label,lo=-math.inf,hi=math.inf):
    require(type(v) in (int,float) and math.isfinite(v) and lo<=v<=hi,f'{label}: finite numeric value in declared range required')
    return float(v)

def id_(v,label):
    require(isinstance(v,str) and len(v.strip())>0 and v==v.strip(),f'{label}: explicit identity required')
    return v

def evidence(v):
    box(v,('kind','source','sha256'),'evidence')
    require(v['kind'] in ('synthetic','calibration'),'source must be explicit synthetic fixture or calibration record')
    id_(v['source'],'evidence source')
    require(isinstance(v['sha256'],str) and len(v['sha256'])==64 and all(c in '0123456789abcdef' for c in v['sha256']),'exact source SHA256 required')
    return v

def scalar(v,label,positive=True):
    box(v,('value','evidence'),label);evidence(v['evidence'])
    result=num(v['value'],label,0,1e8)
    require(not positive or result>0,label+' must be positive')
    return result

def digest(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()).hexdigest()

def read(spec):
    box(spec,('format','version','basis','hz','samples_n','contact','held','holder','capacity','gravity','initial','clearance','holder_accel','terminal'),'vertical arrest')
    require(spec['format']==FORMAT and type(spec['version']) is int and spec['version']==VERSION and spec['basis']=='rh-yup-m','unsupported vertical arrest contract')
    c=MotionClock(spec['hz'],spec['samples_n']);require(c.hz in RATES,'bounded diagnostic solver supports native 120/240/480 Hz')
    require(c.duration<=30,'diagnostic kernel bounded to 30 s')
    g=scalar(spec['gravity'],'gravity');require(.1<=g<=100,'explicit gravity beyond supported bounded field')
    ct=box(spec['contact'],('id','held','holder','holder_hand','part','patch','acquire_i','arrest_end_i','hold_end_i','mode','evidence'),'contact')
    for k in ('id','held','holder','part','patch'):id_(ct[k],k)
    require(ct['held']!=ct['holder'] and ct['holder_hand'] in ('Lhand','Rhand') and ct['mode']=='single-suspended-grip','only one distinct holder/held grip is supported')
    evidence(ct['evidence'])
    a,b,z=(c.sample_i(ct[k]) for k in ('acquire_i','arrest_end_i','hold_end_i'))
    require(a<b<=z==c.terminal_i and b-a>=4,'exact contact acquisition, nonempty arrest, and suspended hold through terminal required')
    for role in ('held','holder'):
        d=box(spec[role],('id','mass_kg','skeleton_sha256','support') if role=='holder' else ('id','mass_kg','skeleton_sha256'),role)
        require(d['id']==ct[role],role+' identity not bound to contact')
        require(isinstance(d['skeleton_sha256'],str) and len(d['skeleton_sha256'])==64 and all(x in '0123456789abcdef' for x in d['skeleton_sha256']),role+' skeleton SHA required')
    sup=box(spec['holder']['support'],('mode','surface_id','world_sha256','evidence'),'holder support')
    require(sup['mode']=='declared-fixed-ground','holder must have a separately declared fixed support; no assumed floor')
    id_(sup['surface_id'],'support surface');evidence(sup['evidence'])
    require(isinstance(sup['world_sha256'],str) and len(sup['world_sha256'])==64 and all(x in '0123456789abcdef' for x in sup['world_sha256']),'holder world SHA required')
    mass=scalar(spec['held']['mass_kg'],'held mass');helper=scalar(spec['holder']['mass_kg'],'holder mass')
    cap=box(spec['capacity'],('grip_force_N','grip_force_rate_N_per_s','holder_ground_force_N'),'capacity')
    grip=scalar(cap['grip_force_N'],'grip limit');rate=scalar(cap['grip_force_rate_N_per_s'],'grip rise rate');ground=scalar(cap['holder_ground_force_N'],'holder ground reaction limit')
    require(grip>=mass*g and ground>=(mass+helper)*g,'capacity cannot sustain terminal suspended body')
    ini=box(spec['initial'],('com_y_m','velocity_y_mps','velocity_xz_mps','evidence'),'incoming freefall state');evidence(ini['evidence'])
    y0=num(ini['com_y_m'],'initial COM height',-1e5,1e5);v0=num(ini['velocity_y_mps'],'incoming vertical velocity',-100,-1e-6)
    require(isinstance(ini['velocity_xz_mps'],list) and len(ini['velocity_xz_mps'])==2 and all(num(x,'incoming horizontal velocity')==0 for x in ini['velocity_xz_mps']),'horizontal arrest requires coupled 3-D dynamics; no invented horizontal impulse')
    clear=scalar(spec['clearance'],'clearance to first obstruction',False)
    h=box(spec['holder_accel'],('evidence','samples'),'holder supported acceleration');evidence(h['evidence'])
    rows=h['samples'];require(isinstance(rows,list) and len(rows)==z-a+1,'holder actual/fixture acceleration track must cover every contact tick')
    ha=[]
    for i,q in zip(range(a,z+1),rows):
        box(q,('i','a_y_mps2'),'holder acceleration row');require(type(q['i']) is int and q['i']==i,'missing, duplicate or out-of-order native holder tick')
        ha.append(num(q['a_y_mps2'],'holder acceleration',-100,100))
    term=box(spec['terminal'],('state','release'),'terminal');require(term['state']=='suspended' and term['release'] is False,'no landing or release during suspension is implemented')
    return c,a,b,z,g,mass,helper,grip,rate,ground,y0,v0,clear,np.asarray(ha)

def extrema(p):
    roots=p.deriv().roots();return [0.,1.]+[float(q.real) for q in roots if abs(q.imag)<1e-8 and 0<q.real<1]

def solve(spec):
    """Returns continuous impulse-derived numeric trace, diagnostic only."""
    c,a,b,z,g,m,mh,grip,rate,ground,y0,v0,clear,ha=read(spec)
    T=float((b-a)/c.hz)
    u=Poly([0.,1.]);smooth=10*u**3-15*u**4+6*u**5
    bump=64*u**3*(1-u)**3;B=float(bump.integ()(1.))
    extra=m*(-v0/T+g/2)/B
    F=m*g*smooth+extra*bump
    A=F/m-g;V=Poly([v0])+T*A.integ();Y=Poly([y0])+T*V.integ()
    pts=np.array(extrema(F));force_peak=float(np.max(F(pts)));force_low=float(np.min(F(pts)))
    speed_peak=float(np.max(np.abs(F.deriv()(np.array(extrema(F.deriv()))))))/T
    require(force_low>=-1e-7 and force_peak<=grip,'continuous contact force exceeds calibrated grip capacity or becomes tensile')
    require(speed_peak<=rate,'continuous contact force-rise rate exceeds calibrated capacity')
    require(float(np.max(V(np.array(extrema(V)))))<=1e-7,'arrest would reverse vertical motion before terminal; revise duration or incoming state')
    require(mh*(g+float(np.max(ha)))+force_peak<=ground,'conservative between-tick holder normal-force envelope exceeds capacity')
    require(mh*(g+float(np.min(ha)))+force_low>=-1e-7,'holder support envelope would require tensile ground')
    y1=float(Y(1.));require(y0-y1<=clear,'arrest travel exceeds independently supplied clearance')
    rows=[]
    for i in range(a,z+1):
        if i<=b:
            q=(i-a)/(b-a);f=float(F(q));v=float(V(q));y=float(Y(q));acc=f/m-g
        else:f=m*g;v=0.;y=y1;acc=0.
        ground_N=mh*(g+ha[i-a])+f
        require(0<=ground_N<=ground,f'holder vertical reaction not feasible at native tick {i}')
        rows.append(dict(i=i,y_m=y,v_y_mps=v,a_y_mps2=acc,on_held_N=[0.,f,0.],on_holder_N=[0.,-f,0.],holder_ground_N=float(ground_N)))
    return dict(format=TRACE,version=VERSION,input_sha256=digest(spec),hz=[c.hz.numerator,c.hz.denominator],samples_n=c.samples_n,
                contact_id=spec['contact']['id'],native_interval=[a,z],arrest_end_i=b,samples=rows,continuous=dict(coordinate='arrest-normalized-u',force_N_coefficients=F.coef.tolist()),metrics=dict(peak_force_N=force_peak,peak_force_rate_N_per_s=speed_peak,arrest_travel_m=y0-y1),
                diagnostic_only=True,requires_coupled_3d=True,unresolved=['actual grip material compliance and hand posture','3-D rigid/articulated geometry and finite support wrench','holder acceleration and ground force calibration truth','horizontal/rotational impulse','landing or release from suspension'])

def validate_trace(spec,out):
    """Independent sampled impulse/displacement and capacity witnesses.
    Checks serialized output, not the solver's polynomial or summary.
    No proof of external evidence truth or actual 3-D geometry."""
    c,a,b,z,g,m,mh,grip,rate,ground,y0,v0,clear,ha=read(spec);dt=1/float(c.hz)
    box(out,('format','version','input_sha256','hz','samples_n','contact_id','native_interval','arrest_end_i','samples','continuous','metrics','diagnostic_only','requires_coupled_3d','unresolved'),'vertical trace')
    require(out.get('format')==TRACE and type(out.get('version')) is int and out['version']==VERSION and out.get('input_sha256')==digest(spec),'trace source/version binding mismatch')
    require(out.get('diagnostic_only') is True and out.get('requires_coupled_3d') is True,'trace may not claim physical production approval')
    require(out.get('contact_id')==spec['contact']['id'] and out.get('native_interval')==[a,z] and out.get('arrest_end_i')==b and out.get('samples_n')==c.samples_n and rational(out.get('hz'))==c.hz,'trace identity/clock mismatch')
    rows=out.get('samples');require(isinstance(rows,list) and len(rows)==z-a+1,'missing or extra native trace ticks')
    y=[];v=[];f=[]
    for i,q in zip(range(a,z+1),rows):
        box(q,('i','y_m','v_y_mps','a_y_mps2','on_held_N','on_holder_N','holder_ground_N'),'trace row')
        require(type(q['i']) is int and q['i']==i,'trace tick missing, repeated, offset or reordered')
        y.append(num(q['y_m'],'COM y',-1e5,1e5));v.append(num(q['v_y_mps'],'velocity',-100,1e-7))
        for key in ('on_held_N','on_holder_N'):
            require(isinstance(q[key],list) and len(q[key])==3 and all(math.isfinite(num(w,key)) for w in q[key]),'force vector required')
        f.append(num(q['on_held_N'][1],'upward grip force',-1e-7,grip+1e-7))
        require(q['on_held_N'][0]==q['on_held_N'][2]==q['on_holder_N'][0]==q['on_holder_N'][2]==0 and abs(q['on_holder_N'][1]+f[-1])<1e-7,'equal/opposite vertical reaction violated')
        require(abs(num(q['a_y_mps2'],'acceleration')-(f[-1]/m-g))<1e-7,'held acceleration/force mismatch')
        rg=num(q['holder_ground_N'],'holder normal reaction',0,ground)
        require(abs(rg-(mh*(g+ha[i-a])+f[-1]))<1e-7,'holder normal reaction does not account for load')
    y,v,f=map(np.asarray,(y,v,f))
    require(abs(y[0]-y0)<1e-7 and abs(v[0]-v0)<1e-7 and abs(f[0])<1e-7,'incoming freefall boundary not preserved')
    require(np.max(abs(v[b-a:]))<1e-7 and np.max(abs(f[b-a:]-m*g))<1e-7 and np.max(abs(y[b-a:]-y[b-a]))<1e-7,'terminal suspended hold not preserved')
    require(np.all(np.diff(y)<=1e-7) and y0-float(y.min())<=clear+1e-7,'travel reversal or obstruction clearance exceeded')
    require(np.all(abs(np.diff(f))<=rate*dt+1e-7),'native force-rise cap exceeded')
    # Conservative quadrature residual bounds from supplied force slope and
    # acceleration maxima (Lipschitz, not a loose number of render frames).
    require(np.all(abs(np.diff(v)-((f[1:]+f[:-1])/(2*m)-g)*dt)<=rate/m*dt*dt/4+1e-7),'sampled impulse not consistent with force')
    max_acc=max(g,abs(grip/m-g))
    require(np.all(abs(np.diff(y)-(v[:-1]+v[1:])*dt/2)<=max_acc*dt*dt/4+1e-7),'sampled displacement not consistent with velocity')
    # Reconstruct the declared continuous force record independently.
    # Integration uses Newton's equation from the authored incoming state,
    # not the generating solver's chosen smoothstep/bump force formula.
    model=box(out['continuous'],('coordinate','force_N_coefficients'),'continuous force')
    require(model['coordinate']=='arrest-normalized-u','continuous force coordinates unknown')
    coef=model['force_N_coefficients'];require(isinstance(coef,list) and 2<=len(coef)<=9,'bounded polynomial force representation required')
    F=Poly([num(q,'force coefficient',-1e12,1e12) for q in coef]);T=(b-a)*dt;A=F/m-g
    Vel=Poly([v0])+T*A.integ();Pos=Poly([y0])+T*Vel.integ()
    fpts=np.array(extrema(F));dpts=np.array(extrema(F.deriv()));peak_exact=float(np.max(F(fpts)));rate_exact=float(np.max(abs(F.deriv()(dpts))))/T
    require(float(np.min(F(fpts)))>=-1e-7 and peak_exact<=grip+1e-7 and rate_exact<=rate+1e-7,'continuous reconstructed force exceeds physical envelope')
    require(abs(F(0))<1e-7 and abs(F(1)-m*g)<1e-7 and abs(F.deriv()(0))<1e-7 and abs(F.deriv()(1))<1e-7,'continuous contact force boundary jumps')
    require(abs(Vel(1))<1e-7 and float(np.max(Vel(np.array(extrema(Vel)))))<=1e-7,'continuous velocity reversion or nonrest terminal')
    require(y0-Pos(1)<=clear+1e-7,'continuous obstruction clearance exceeded')
    u=np.arange(b-a+1)/(b-a)
    require(np.max(abs(f[:b-a+1]-F(u)))<1e-7 and np.max(abs(v[:b-a+1]-Vel(u)))<1e-7 and np.max(abs(y[:b-a+1]-Pos(u)))<1e-7,'sampled trace does not agree with independently integrated force curve')
    require(mh*(g+float(np.max(ha)))+peak_exact<=ground+1e-7 and mh*(g+float(np.min(ha)))+float(np.min(F(fpts)))>=-1e-7,'continuous holder reaction envelope violated')
    metrics=box(out['metrics'],('peak_force_N','peak_force_rate_N_per_s','arrest_travel_m'),'trace summary')
    peak=num(metrics['peak_force_N'],'continuous peak',0,grip);slope=num(metrics['peak_force_rate_N_per_s'],'continuous peak slope',0,rate)
    require(abs(peak_exact-peak)<1e-7 and abs(rate_exact-slope)<1e-7,'continuous capacity summary disagrees with actual force curve')
    require(float(f.max())<=peak+1e-7 and peak<=float(f.max())+rate*dt/2+1e-7,'continuous peak summary inconsistent with sampled force')
    require(float(np.max(abs(np.diff(f))))/dt<=slope+1e-7,'peak-rate summary below measured native slope')
    require(abs(num(metrics['arrest_travel_m'],'travel summary')-(y0-y[b-a]))<1e-7,'arrest travel summary mismatch')
    require(isinstance(out['unresolved'],list) and bool(out['unresolved']),'coupled physics limitations must remain explicit')
    return dict(status='NEEDS REVIEW',native_ticks=len(rows),checked='clock, source hash, signed force, reaction, impulse, displacement, capacity, clearance, suspended terminal',requires_coupled_3d=True)


def strict_load(path):
    def pairs(rows):
        o={}
        for k,v in rows:
            if k in o:raise Refused('duplicate JSON key '+k)
            o[k]=v
        return o
    def bad(v):raise Refused('nonfinite JSON value '+v)
    return json.loads(Path(path).read_text(encoding='utf-8'),object_pairs_hook=pairs,parse_constant=bad)

def write_new(path,obj):
    target=Path(path);data=json.dumps(obj,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n'
    # Write an exact new artifact, never overwrite a prior diagnostic.
    temp=None
    try:
        with tempfile.NamedTemporaryFile(mode='w',encoding='utf-8',dir=target.parent,prefix='.vertical-',delete=False) as f:
            temp=Path(f.name);f.write(data);f.flush();os.fsync(f.fileno())
        os.link(temp,target)
    finally:
        if temp is not None:temp.unlink(missing_ok=True)

def main(argv):
    try:
        if len(argv)==3 and argv[0]=='--validate':
            print(json.dumps(validate_trace(strict_load(argv[1]),strict_load(argv[2])),sort_keys=True));return 0
        if len(argv)!=2:raise Refused('usage: vertical_arrest.py SPEC.json NEW_TRACE.json | --validate SPEC.json TRACE.json')
        spec=strict_load(argv[0]);out=solve(spec);validate_trace(spec,out);write_new(argv[1],out)
        print('diagnostic trace written; requires coupled 3-D REVIEW');return 0
    except (ValueError,TypeError,KeyError,ArithmeticError,OSError) as e:
        print(f'REFUSED: {e}',file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main(sys.argv[1:]))
