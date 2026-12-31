"""Motion-3 air adapter, draft physics only; no renderer or production approval.

The older world/air.py defaults missing material properties, uses rounded frame
counts and static anchors. This adapter keeps its shared-air / persistent-grain /
linear-drag model but uses exact MotionClock indexes, measured motion-3 anchors,
explicit SI parameters and stable, deterministic time integration. No material
catalogue guesses. The field is a spatially uniform, sampled velocity (m/s),
with explicit per-entity exposure (0..1); not the old acceleration field.

Input `motion3-air-1`:
  gravity_mps2: [x,y,z], field: {source, samples:[{i,velocity_mps}]},
  entities: [{id,kind,mode,material_source,mass_kg,drag_kg_s,
              exposure:{source,samples:[{i,factor}]}, ...}]
  mode=tether, kind=hair|cloth|leaf: anchor:{actor,joint}, length_m,
      rest_world (unit vector), stiffness_N_m, damping_kg_s,
      initial_tip_offset_m (length m), initial_tip_velocity_mps (world).
  mode=free, kind=dust|leaf: initial_position_m, initial_velocity_mps,
      settle_surface (existing static horizontal convex motion-3 surface id,
      or explicit null + nonempty no_surface_reason). A named surface also
      requires settle_contact:{model:"inelastic_stop",source}, an explicit
      authored collision/sticking assumption (not measured friction).
  mode=rigid, kind=rigid: position_m (wind-independent static object).
All entity IDs exist from native tick 0 through terminal; free particles never
spawn/reset. A moving actor's actual recorded joint fixes every tether root.
Tethers are single constrained segments; a coat/hair can use multiple named
segments but this is NOT mesh self-collision, cloth topology, turbulent flow,
or aerodynamic lift. Dust only relifts when actual upward drag wins gravity;
settled grains do not roll in tangential wind (no ground rolling law supplied).
Field samples interpolate linearly between ticks, integrating in seconds.

Output `motion3-air-tracks-1`: exact inclusive clock, input SHA256 bindings,
wind events, stable tracks {id,kind,mode,provenance,samples:[{i,points_m,velocities_mps,state}]};
tether points [root,tip], others [point]. Renderer can read by `i` without time
conversion. `check()` checks schema, coverage and deterministic replay; this
is numerical model verification, NOT independent proof of delivered pixels.
"""
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from typing import Mapping

# Direct CLI and package use share the exact project clock implementation.
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0, str(ROOT))
from grey3d.motion3_clock import MotionClock, ClockError

VERSION = 'motion3-air-1.0'
INPUT = 'motion3-air-1'
OUTPUT = 'motion3-air-tracks-1'
EPS = 1e-9
MAX_SUBSTEPS = 4096   # bounded solver resource limit, not a physical assumption


class AirError(ValueError): pass
class ReviewRequired(AirError): pass


def require(condition, msg):
    if not condition: raise AirError(msg)


def text(value, label, *, missing_review=False):
    if value is None and missing_review: raise ReviewRequired(f'{label} missing')
    require(isinstance(value, str) and bool(value.strip()), f'{label} must be nonempty text')
    return value


def number(value, label, *, minimum=None, strict=False, missing_review=False):
    if value is None and missing_review: raise ReviewRequired(f'{label} missing')
    require(type(value) in (int, float) and math.isfinite(value), f'{label} must be finite number')
    if minimum is not None: require(value > minimum if strict else value >= minimum, f'{label} outside physical range')
    return float(value)


def vector(value, label, *, missing_review=False):
    if value is None and missing_review: raise ReviewRequired(f'{label} missing')
    require(isinstance(value,(list,tuple)) and len(value)==3, f'{label} must be a 3-vector')
    return tuple(number(x, label) for x in value)


def add(a,b): return tuple(x+y for x,y in zip(a,b))
def sub(a,b): return tuple(x-y for x,y in zip(a,b))
def mul(a,s): return tuple(x*s for x in a)
def dot(a,b): return sum(x*y for x,y in zip(a,b))
def cross(a,b): return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a): return math.sqrt(dot(a,a))
def blend(a,b,u): return add(a,mul(sub(b,a),u))
def tangent(a,n): return sub(a,mul(n,dot(a,n)))
def unit(a,label):
    n=norm(a); require(n>EPS,f'{label} has no direction'); return mul(a,1/n)
ZERO=(0.,0.,0.)


def digest(value):
    try: return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    except (ValueError,TypeError) as e: raise AirError(f'inputs are not finite JSON: {e}') from e


def timed(clock, records, label):
    try: clock.require_ticks(records)
    except ClockError as e: raise AirError(f'{label}: {e}') from e
    return records


def mapping(value,label):
    require(isinstance(value,Mapping),f'{label} must be an object'); return value


def field(clock, d):
    if d is None: raise ReviewRequired('wind field missing')
    d=mapping(d,'wind field'); text(d.get('source'),'wind field source',missing_review=True)
    rows=timed(clock,d.get('samples'),'wind field')
    return [vector(r.get('velocity_mps'),f'wind field {r["i"]}') for r in rows]


def exposure(clock,d,label):
    if d is None: raise ReviewRequired(f'{label} exposure missing')
    d=mapping(d,label+' exposure'); text(d.get('source'),label+' exposure source',missing_review=True)
    a=[number(r.get('factor'),label+' exposure factor',minimum=0,missing_review=True) for r in timed(clock,d.get('samples'),label+' exposure')]
    require(all(x<=1 for x in a),label+' exposure must be <=1'); return a


def events(wind):
    out=[]; start=None
    for i,u in enumerate(wind+[ZERO]):
        if norm(u)>EPS and start is None: start=i
        if norm(u)<=EPS and start is not None:
            out.append(dict(i=[start,i-1],kind='wind')); start=None
    return out


def quaternion_rotate(q,p):
    require(isinstance(q,(tuple,list)) and len(q)==4,'object transform quaternion must be wxyz')
    w,x,y,z=[number(v,'object transform quaternion') for v in q]
    require(abs(w*w+x*x+y*y+z*z-1)<=1e-6,'object transform quaternion not unit')
    t=mul(cross((x,y,z),p),2); return add(p,add(mul(t,w),cross((x,y,z),t)))


def finite_floor(motion,sid):
    """Actual finite static polygon from motion-3, not an assumed infinite floor."""
    matches=[s for s in motion.get('surfaces',[]) if s.get('id')==sid]
    require(len(matches)==1,f'settle_surface {sid!r} must identify exactly one surface')
    s=matches[0]; matches=[o for o in motion.get('objects',[]) if o.get('id')==s.get('object')]
    require(len(matches)==1,f'settle_surface {sid!r} must identify exactly one object')
    o=matches[0]
    if o.get('static') is not True: raise ReviewRequired(f'settle_surface {sid!r}: moving floor not supported by this particle solver')
    rows=o.get('transforms'); require(isinstance(rows,list) and len(rows)==1,'static surface needs one transform')
    r=mapping(rows[0],'surface transform'); t=vector(r.get('p'),'surface transform p')
    P=[add(t,quaternion_rotate(r.get('q'),vector(p,'surface vertex'))) for p in s.get('local',[])]
    require(len(P)>=3,'settle surface needs >=3 vertices')
    if any(abs(p[1]-P[0][1])>1e-6 for p in P): raise ReviewRequired('sloped particle settling not supported')
    # The surface's upward normal requires winding matching actual Y-up.
    edge=[sub(P[(k+1)%len(P)],p) for k,p in enumerate(P)]
    turns=[cross(edge[k],edge[(k+1)%len(P)])[1] for k in range(len(P))]
    require(all(v>EPS for v in turns),'settle surface must be nondegenerate convex and up-facing')
    return (P[0][1],P)


def inside(p, floor):
    _,P=floor
    return all(cross(sub(P[(k+1)%len(P)],a),sub(p,a))[1]>=-EPS for k,a in enumerate(P))


def anchor_rows(clock,motion,anchor):
    anchor=mapping(anchor,'anchor'); actor=text(anchor.get('actor'),'anchor actor'); joint=text(anchor.get('joint'),'anchor joint')
    out=[]
    for r in motion['samples']:
        a=(r.get('actors') or {}).get(actor)
        require(isinstance(a,Mapping),f'anchor actor {actor!r} absent at tick {r["i"]}')
        j=(a.get('joints') or {}).get(joint)
        require(j is not None,f'anchor joint {actor}/{joint} absent at tick {r["i"]}')
        out.append(vector(j,f'anchor {actor}/{joint} at {r["i"]}'))
    return out


def canonical(motion, spec):
    try: clock=MotionClock.from_motion(motion)
    except ClockError as e: raise AirError(f'motion clock: {e}') from e
    require(motion.get('basis')=='rh-yup-m','motion basis must explicitly be rh-yup-m')
    require(isinstance(spec,Mapping) and spec.get('format')==INPUT,f'expected {INPUT}')
    g=vector(spec.get('gravity_mps2'),'gravity_mps2',missing_review=True)
    wind=field(clock,spec.get('field')); rows=spec.get('entities')
    require(isinstance(rows,list) and bool(rows),'entities list missing/empty')
    seen=set(); out=[]
    for e in rows:
        e=mapping(e,'entity'); eid=text(e.get('id'),'entity id'); require(eid not in seen,f'duplicate entity id {eid}'); seen.add(eid)
        kind=e.get('kind'); mode=e.get('mode'); require(mode in ('tether','free','rigid'),f'{eid}: unknown mode')
        require(kind in dict(tether=('hair','cloth','leaf'),free=('dust','leaf'),rigid=('rigid',))[mode],f'{eid}: invalid kind/mode')
        material_source=text(e.get('material_source'),eid+' material source',missing_review=True)
        item=dict(id=eid,kind=kind,mode=mode,provenance=dict(material_source=material_source))
        if mode=='rigid': item['p']=vector(e.get('position_m'),eid+' position',missing_review=True)
        else:
            item.update(m=number(e.get('mass_kg'),eid+' mass',minimum=0,strict=True,missing_review=True),drag=number(e.get('drag_kg_s'),eid+' drag',minimum=0,missing_review=True),exposure=exposure(clock,e.get('exposure'),eid))
            item['provenance']['exposure_source']=e['exposure']['source']
            item['v']=vector(e.get('initial_tip_velocity_mps' if mode=='tether' else 'initial_velocity_mps'),eid+' initial velocity',missing_review=True)
            if mode=='tether':
                if e.get('anchor') is None: raise ReviewRequired(eid+' anchor missing')
                L=number(e.get('length_m'),eid+' length',minimum=0,strict=True,missing_review=True)
                rest=vector(e.get('rest_world'),eid+' rest_world',missing_review=True)
                require(abs(norm(rest)-1)<1e-6,eid+' rest_world must be unit length')
                initial=vector(e.get('initial_tip_offset_m'),eid+' initial tip offset',missing_review=True)
                require(abs(norm(initial)-L)<1e-6,eid+' initial offset does not equal declared length')
                item['provenance']['anchor']={k:e['anchor'][k] for k in ('actor','joint')}
                item.update(L=L,rest=mul(rest,L),anchor=anchor_rows(clock,motion,e['anchor']),offset=initial,k=number(e.get('stiffness_N_m'),eid+' stiffness',minimum=0,missing_review=True),damp=number(e.get('damping_kg_s'),eid+' damping',minimum=0,missing_review=True))
            else:
                item['p']=vector(e.get('initial_position_m'),eid+' initial position',missing_review=True)
                if 'settle_surface' not in e: raise ReviewRequired(eid+' settle_surface missing')
                if e['settle_surface'] is None:
                    text(e.get('no_surface_reason'),eid+' no surface reason',missing_review=True); item['floor']=None; item['provenance']['settle_surface']=None; item['provenance']['no_surface_reason']=e['no_surface_reason']
                else:
                    if e.get('settle_contact') is None: raise ReviewRequired(eid+' settle contact model missing')
                    model=mapping(e['settle_contact'],eid+' settle contact'); text(model.get('source'),eid+' settle contact source',missing_review=True)
                    if model.get('model')!='inelastic_stop': raise ReviewRequired(eid+' unsupported settle contact model')
                    item['floor']=finite_floor(motion,text(e['settle_surface'],eid+' settle surface')); item['provenance']['settle_surface']=e['settle_surface']; item['provenance']['settle_contact']={k:model[k] for k in ('model','source')}
                f=item['floor']; p=item['p']
                require(f is None or not inside(p,f) or p[1]>=f[0]-EPS,eid+' initial particle penetrates floor')
        out.append(item)
    return clock,g,wind,out


def substeps(dt,e):
    # Standard explicit integration safety bound in seconds, not sample count.
    rate=(e.get('drag',0)+e.get('damp',0))/e['m']; spring=math.sqrt(e.get('k',0)/e['m'])
    n=max(1,math.ceil(dt*480),math.ceil(dt*max(rate,spring)*10))
    require(n<=MAX_SUBSTEPS,f'{e["id"]}: parameters exceed integration resource bound')
    return n


def record(i,p,v,state):
    require(all(math.isfinite(x) for q in p+v for x in q),'nonfinite integrated track')
    return dict(i=i,points_m=[list(q) for q in p],velocities_mps=[list(q) for q in v],state=state)


def tether(clock,e,wind,g):
    a=e['anchor']; p=add(a[0],e['offset']); v=e['v']; L=e['L']; rest=e['rest']; m=e['m']; dt=float(1/clock.hz)
    av0=mul(sub(a[1],a[0]),1/dt)
    # Initial relative radial velocity would violate a fixed-length joint.
    require(abs(dot(sub(v,av0),unit(e['offset'],'tether initial')))<1e-5,e['id']+' initial velocity violates constraint')
    rows=[record(0,[a[0],p],[av0,v],'attached')]
    n=substeps(dt,e); h=dt/n
    for i in range(1,clock.samples_n):
        av=mul(sub(a[i],a[i-1]),1/dt)
        for j in range(n):
            u0=j/n; u1=(j+1)/n; u=(j+.5)/n
            root=blend(a[i-1],a[i],u0); end=blend(a[i-1],a[i],u1)
            air=mul(blend(wind[i-1],wind[i],u),e['exposure'][i-1]*(1-u)+e['exposure'][i]*u)
            # Exposure scales the incident wind, not drag against own motion.
            radial=unit(sub(p,root),'tether radial'); rel=sub(v,av)
            force=add(mul(g,m),add(mul(sub(air,v),e['drag']),add(mul(sub(add(root,rest),p),e['k']),mul(rel,-e['damp']))))
            v=add(v,mul(tangent(force,radial),h/m)); candidate=add(p,mul(v,h)); direction=unit(sub(candidate,end),'tether projection')
            p=add(end,mul(direction,L)); v=add(av,tangent(sub(v,av),direction))
        rows.append(record(i,[a[i],p],[av,v],'attached'))
    return rows


def free_step(p,v,g,u,m,c,dt):
    # Exact constant-field solution of linear drag + gravity over the substep.
    if c==0: return add(p,add(mul(v,dt),mul(g,.5*dt*dt))),add(v,mul(g,dt))
    tau=m/c; x=dt/tau
    if x<1e-4:
        # Stable weak-drag limit avoids subtracting huge terminal velocities.
        b=add(g,mul(sub(u,v),c/m)); phi1=1-x/2+x*x/6-x**3/24; phi2=.5-x/6+x*x/24-x**3/120
        return add(p,add(mul(v,dt),mul(b,dt*dt*phi2))),add(v,mul(b,dt*phi1))
    equilibrium=add(u,mul(g,tau)); w=sub(v,equilibrium); f=-math.expm1(-x)
    return add(p,add(mul(equilibrium,dt),mul(w,tau*f))),add(v,mul(sub(equilibrium,v),f))


def grain(clock,e,wind,g):
    p,v=e['p'],e['v']; f=e['floor']; dt=float(1/clock.hz); m,c=e['m'],e['drag']
    landed=bool(f and inside(p,f) and abs(p[1]-f[0])<=EPS and v==ZERO)
    rows=[record(0,[p],[v],'settled' if landed else 'airborne')]
    # A constant field step can be integrated analytically; substeps resolve
    # interpolation of wind and do finite-surface crossing in native time.
    n=max(1,math.ceil(dt*480)); h=dt/n; require(n<=MAX_SUBSTEPS,'particle native sampling too sparse')
    for i in range(1,clock.samples_n):
        for j in range(n):
            u=(j+.5)/n; air=mul(blend(wind[i-1],wind[i],u),e['exposure'][i-1]*(1-u)+e['exposure'][i]*u)
            if landed:
                # No tangential lift invented. Upward force must exceed weight.
                if c*air[1]+m*g[1]<=0: continue
                landed=False
            new,vnew=free_step(p,v,g,air,m,c,h)
            if f and p[1]>=f[0]-EPS and new[1]<=f[0] and new[1]<p[1]:
                alpha=(p[1]-f[0])/(p[1]-new[1]); hit=blend(p,new,min(1,max(0,alpha)))
                if inside(hit,f): p=(hit[0],f[0],hit[2]); v=ZERO; landed=True; continue
            p,v=new,vnew
        rows.append(record(i,[p],[v],'settled' if landed else 'airborne'))
    return rows


def simulate(motion,spec):
    """Return deterministic diagnostic artifact, or raise AirError/ReviewRequired."""
    return _simulate(motion,spec,*canonical(motion,spec))


def _simulate(motion,spec,clock,g,wind,ents):
    tracks=[]
    for e in ents:
        rows=tether(clock,e,wind,g) if e['mode']=='tether' else grain(clock,e,wind,g) if e['mode']=='free' else [record(i,[e['p']],[ZERO],'rigid') for i in range(clock.samples_n)]
        tracks.append(dict(id=e['id'],kind=e['kind'],mode=e['mode'],provenance=e['provenance'],samples=rows))
    return dict(format=OUTPUT,version=VERSION,hz=[clock.hz.numerator,clock.hz.denominator],samples_n=clock.samples_n,
                basis='rh-yup-m',clock='native-inclusive',diagnostic_only=True,
                inputs=dict(motion_sha256=digest(motion),spec_sha256=digest(spec)),wind_events=events(wind),tracks=tracks)


def finding(rule,verdict,entity,observed,i=None):
    return dict(rule=rule,verdict=verdict,entity=entity,observed=observed,i=i,diagnostic_only=True)


def check(motion,spec,artifact=None):
    """Structured fail/review; evidence absent is never PASS. No output generated on review."""
    try:
        clock,g,wind,ents=canonical(motion,spec); expected=_simulate(motion,spec,clock,g,wind,ents)
    except ReviewRequired as e: return [finding('AIR3-01','NEEDS REVIEW','all',str(e))]
    except (AirError,TypeError,ValueError,KeyError,AttributeError,OverflowError) as e: return [finding('AIR3-01','FAIL','all',str(e))]
    if artifact is None: return [finding('AIR3-00','NEEDS REVIEW','all','no artifact to inspect')]
    try:
        require(isinstance(artifact,Mapping),'artifact is not an object')
        require(set(artifact)==set(expected),'unexpected/missing artifact fields')
        for key in ('format','version','hz','samples_n','basis','clock','diagnostic_only','inputs','wind_events'):
            require(digest(artifact.get(key))==digest(expected[key]),f'artifact {key} missing, changed or stale')
        tracks=artifact.get('tracks'); require(isinstance(tracks,list),'tracks missing')
        actual={}
        for tr in tracks:
            tr=mapping(tr,'track'); eid=text(tr.get('id'),'track id'); require(eid not in actual,f'duplicate track/grain {eid}'); actual[eid]=tr
        wanted={t['id']:t for t in expected['tracks']}; require(set(actual)==set(wanted),'missing or extra track id')
        clock=MotionClock(expected['hz'],expected['samples_n']); by_id={e['id']:e for e in ents}
        findings=[]
        for eid,w in wanted.items():
            tr=actual[eid]; require(set(tr)==set(w) and tr.get('kind')==w['kind'] and tr.get('mode')==w['mode'],eid+' missing/unexpected field or changed kind/mode'); require(digest(tr.get('provenance'))==digest(w['provenance']),eid+' missing or changed track provenance'); e=by_id[eid]
            rows=timed(clock,tr.get('samples'),eid+' track')
            bad=False
            for r,q in zip(rows,w['samples']):
                i=q['i']; require(set(r)==set(q),eid+' unexpected/missing sample fields'); points=r.get('points_m'); vel=r.get('velocities_mps'); n=len(q['points_m'])
                require(isinstance(points,list) and isinstance(vel,list) and len(points)==len(vel)==n,eid+' wrong point count')
                got=[vector(p,eid+' track point') for p in points]; v=[vector(x,eid+' track velocity') for x in vel]
                # Geometric invariants use actual source anchor/floor and declared length,
                # independently of the integration result.
                if e['mode']=='tether' and (norm(sub(got[0],e['anchor'][i]))>EPS or abs(norm(sub(got[1],got[0]))-e['L'])>EPS):
                    findings.append(finding('AIR3-05','FAIL',eid,'root detached or tether length changed',i)); bad=True; break
                if e['mode']=='rigid' and (norm(sub(got[0],e['p']))>EPS or norm(v[0])>EPS):
                    findings.append(finding('AIR3-04','FAIL',eid,'rigid object moved',i)); bad=True; break
                if e['mode']=='free' and r.get('state')=='settled':
                    floor=e['floor']; p=got[0]
                    if not floor or not inside(p,floor) or abs(p[1]-floor[0])>EPS or norm(v[0])>EPS:
                        findings.append(finding('AIR3-06','FAIL',eid,'settled particle lacks actual finite support or is moving',i)); bad=True; break
                if r.get('state')!=q['state'] or any(norm(sub(x,y))>EPS for x,y in zip(got,q['points_m'])) or any(norm(sub(x,y))>EPS for x,y in zip(v,q['velocities_mps'])):
                    rule='AIR3-05' if w['mode']=='tether' and norm(sub(got[0],q['points_m'][0]))>EPS else 'AIR3-04' if w['mode']=='rigid' else 'AIR3-06' if r.get('state')!=q['state'] else 'AIR3-03'
                    findings.append(finding(rule,'FAIL',eid,'track differs from exact anchored/rigid/air-material replay',i)); bad=True; break
            if not bad: findings.append(finding('AIR3-03','PASS',eid,'native coverage and deterministic model replay',[0,clock.terminal_i]))
        return findings
    except (AirError,TypeError,ValueError,KeyError,AttributeError,OverflowError) as e: return [finding('AIR3-00','FAIL','all',str(e))]
