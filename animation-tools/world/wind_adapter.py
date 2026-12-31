"""Fail-closed wind-1 -> motion3_air field adapter (diagnostic, no rendering).

fr-finish ea47eda soundplan.py:105-110 reads `wind-1 {format,spans:[{id,i,
speed,direction}]}`: native [a,b] endpoints are inclusive for actor presence,
while audio bed duration is time(b)-time(a). Its fixture contains a sparse
gust-only span; this is NOT proof of calm outside that span. Require a complete
ordered inclusive partition 0..terminal including explicitly authored zero wind.
Sound must omit speed-zero cues; sound timing is a separate department.

Input raw UTF-8 wind JSON bytes and a *separately validated caller-supplied pin*::
    pin={source:{id,version,commit,sha256},contract_sha256}
    contract={format:'wind-adapter-contract-1',source:{same as pin.source},
       motion_sha256,units:'m/s',basis:'rh-yup-m',hz,samples_n,
       span_convention:'inclusive-native-partition',
       between_samples:'linear-native-explicit',
       events:[{id,kind:'gust'|'wind'|'settle',i:[a,b],source,reason}],
       gusts:[{at_i,event_id,source}],
       ramps:[{id,i:[a,b],event_id,source,start_velocity_mps,end_velocity_mps}]}
The source sha256 pins exact received bytes; contract_sha256 pins its canonical
JSON (sorted compact UTF-8); metadata source ID/version/commit MUST agree with
pin and motion SHA and clock MUST agree with actual motion-3. This helper checks
bindings, not signatures or authenticity; caller must verify the external
artifact/version and metadata independently before invoking it.

All spans are constant as written; every velocity sample is taken from an
explicit span (zero is never assumed). A declared ramp only validates already
supplied native samples against the endpoints; it MUST NOT generate missing
samples. An abrupt change declared as a gust authorizes the existing B4
one-native-interval linear transition from tick k-1 to tick k, linked to a
pinned event covering BOTH adjacent native samples (no pre-event interval). A true instantaneous mathematical step or unsupported smooth
ramp schema requires REVIEW: motion3_air integrates linearly between samples.
No new physics, material, exposure or gravity is supplied by this adapter.
"""
from hashlib import sha256
import json
import math
from pathlib import Path
import re
import sys
from typing import Mapping

ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
from grey3d.motion3_clock import MotionClock, ClockError
from world import motion3_air as AIR

VERSION='wind-adapter-1.0'; CONTRACT='wind-adapter-contract-1'
HEX64=re.compile(r'^[0-9a-f]{64}$'); HEX40=re.compile(r'^[0-9a-f]{40}$')
DIR_TOL=1e-6; RAMP_TOL=1e-9
ZERO=(0.,0.,0.)

class WindError(ValueError):pass
class ReviewRequired(WindError):pass

def need(ok,msg):
    if not ok:raise WindError(msg)
def obj(x,label):need(isinstance(x,Mapping),label+' must be object');return x
def arr(x,label):need(isinstance(x,list),label+' must be list');return x
def text(x,label):need(isinstance(x,str) and bool(x.strip()),label+' must be nonempty text');return x
def number(x,label):need(type(x) in (int,float) and math.isfinite(x),label+' must be finite number');return float(x)
def vec(x,label):need(isinstance(x,list) and len(x)==3,label+' must be xyz');return tuple(number(v,label) for v in x)
def norm(x):return math.hypot(*x)
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,s):return tuple(x*s for x in a)
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def digest(value):
    try:return sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    except (ValueError,TypeError) as e:raise WindError('cannot bind nonfinite JSON: '+str(e)) from e

def keys(value,expected,label,*,unsupported=False):
    value=obj(value,label);actual=set(value);want=set(expected)
    if actual-want and unsupported:raise ReviewRequired(label+' contains unsupported fields '+str(sorted(actual-want)))
    need(actual==want,label+' fields mismatch: missing '+str(sorted(want-actual))+', extra '+str(sorted(actual-want)))
    return value

def raw_json(raw):
    need(type(raw) is bytes,'wind source must be raw pinned UTF-8 bytes')
    def pair(items):
        out={}
        for k,v in items:
            need(k not in out,'duplicate JSON key '+k);out[k]=v
        return out
    def constant(v):raise WindError('nonfinite JSON constant '+v)
    try:return json.loads(raw.decode('utf-8'),object_pairs_hook=pair,parse_constant=constant)
    except (UnicodeError,ValueError) as e:raise WindError('invalid source JSON: '+str(e)) from e

def source_record(x,label):
    x=keys(x,('id','version','commit','sha256'),label)
    text(x['id'],label+' id');text(x['version'],label+' version')
    need(isinstance(x['commit'],str) and HEX40.fullmatch(x['commit']) is not None,label+' requires full lowercase commit SHA')
    need(isinstance(x['sha256'],str) and HEX64.fullmatch(x['sha256']) is not None,label+' requires lowercase byte SHA256')
    return x

def span(clock,value,label):
    need(isinstance(value,list) and len(value)==2,label+' must be inclusive [a,b]')
    a,b=(clock.sample_i(i) for i in value);need(a<=b,label+' reversed');return a,b

def binding(motion,raw,pin,contract):
    clock=MotionClock.from_motion(motion);need(motion.get('basis')=='rh-yup-m','motion basis must be rh-yup-m')
    if pin is None or contract is None:raise ReviewRequired('independently verified wind pin or metadata contract missing')
    p=keys(pin,('source','contract_sha256'),'expected pin');sr=source_record(p['source'],'expected source')
    need(type(raw) is bytes,'wind source must be raw pinned bytes')
    need(sha256(raw).hexdigest()==sr['sha256'],'wind source byte hash mismatch')
    need(isinstance(p['contract_sha256'],str) and HEX64.fullmatch(p['contract_sha256']) is not None,'contract pin must be SHA256')
    need(digest(contract)==p['contract_sha256'],'wind metadata contract hash mismatch')
    c=obj(contract,'wind metadata contract')
    if c.get('format')!=CONTRACT:raise ReviewRequired('unsupported wind metadata contract')
    keys(c,('format','source','motion_sha256','units','basis','hz','samples_n','span_convention','between_samples','events','gusts','ramps'),'wind metadata contract',unsupported=True)
    need(source_record(c['source'],'contract source')==sr,'wind source identity/version/commit mismatch')
    need(c['motion_sha256']==digest(motion),'wind contract bound to different motion artifact')
    need(MotionClock(c['hz'],c['samples_n'])==clock,'wind contract native clock differs from exact motion clock')
    if c['units']!='m/s' or c['basis']!='rh-yup-m':raise ReviewRequired('wind source requires explicit SI velocity and RH Y-up basis; no unapproved conversion')
    if c['span_convention']!='inclusive-native-partition':raise ReviewRequired('unsupported span convention: native inclusive partition required')
    if c['between_samples']!='linear-native-explicit':raise ReviewRequired('unsupported between-sample semantics: B4 requires explicitly authorized native-linear transition')
    return clock,sr,c

def native_samples(clock,wind):
    wind=obj(wind,'wind source')
    if wind.get('format')!='wind-1':raise ReviewRequired('unsupported wind source format')
    keys(wind,('format','spans'),'wind-1',unsupported=True)
    rows=[];seen=set();span_ids=[];next_i=0
    for s in arr(wind['spans'],'wind spans'):
        s=keys(s,('id','i','speed','direction'),'wind span',unsupported=True)
        sid=text(s['id'],'wind span id');need(sid not in seen,'duplicate wind span ID '+sid);seen.add(sid)
        a,b=span(clock,s['i'],sid);need(a==next_i,f'{sid}: expected next native sample {next_i}, got {a}; gap/overlap/order, no implied calm')
        speed=number(s['speed'],sid+' speed');need(speed>=0,sid+' negative wind speed')
        d=vec(s['direction'],sid+' direction');length=norm(d);need(abs(length-1)<=DIR_TOL,sid+' direction not normalized')
        # Unit-normalize only the accepted floating-point residual; zero speed
        # produces exact calm regardless of the declared unit direction.
        u=ZERO if speed==0 else mul(d,speed/length);need(all(math.isfinite(x) for x in u),sid+' velocity overflow')
        rows.extend(dict(i=k,velocity_mps=list(u),source_span=sid) for k in range(a,b+1));span_ids.append(sid);next_i=b+1
    need(next_i==clock.samples_n,'wind spans do not cover the inclusive terminal; no implied calm')
    clock.require_ticks(rows)
    return rows,span_ids

def transition_records(clock,c,rows):
    events={}
    for e in arr(c['events'],'wind events'):
        e=keys(e,('id','kind','i','source','reason'),'wind event',unsupported=True);eid=text(e['id'],'wind event id');need(eid not in events,'duplicate wind event '+eid)
        if e['kind'] not in ('gust','wind','settle'):raise ReviewRequired('unsupported wind event kind '+str(e['kind']))
        span(clock,e['i'],eid);text(e['source'],eid+' source');text(e['reason'],eid+' reason');events[eid]=e
    def event(eid,a,b):
        need(isinstance(eid,str) and eid in events,'transition missing registered wind event');e=events[eid];need(e['i'][0]<=a<=b<=e['i'][1],eid+' event range does not cover transition');return e
    gusts={};ramps={};ownership={};used=set()
    V=[tuple(r['velocity_mps']) for r in rows]
    changed={k for k in range(1,len(V)) if V[k]!=V[k-1]}
    for g in arr(c['gusts'],'gusts'):
        g=keys(g,('at_i','event_id','source'),'gust transition',unsupported=True);k=clock.sample_i(g['at_i']);need(k>0,'gust cannot change velocity before native origin');text(g['source'],'gust source')
        e=event(g['event_id'],k-1,k);need(e['kind'] in ('gust','wind','settle'),'invalid gust event');need(k not in ownership,'duplicate transition at '+str(k));need(k in changed,'gust declared but source velocity unchanged')
        ownership[k]=('gust',g['event_id']);gusts[k]=g;used.add(g['event_id'])
    for r in arr(c['ramps'],'ramps'):
        r=keys(r,('id','i','event_id','source','start_velocity_mps','end_velocity_mps'),'wind ramp',unsupported=True);rid=text(r['id'],'ramp id');need(rid not in ramps,'duplicate ramp '+rid);a,b=span(clock,r['i'],rid);need(a<b,rid+' ramp needs positive time')
        event(r['event_id'],a,b);text(r['source'],rid+' source');u,v=vec(r['start_velocity_mps'],rid+' start velocity'),vec(r['end_velocity_mps'],rid+' end velocity');need(u!=v,rid+' has no velocity change')
        # Validate existing samples only; no resampling or interpolation here.
        for k in range(a,b+1):
            fraction=(k-a)/(b-a); expected=add(mul(u,1-fraction),mul(v,fraction))
            need(all(math.isfinite(x) for x in expected),rid+' unrepresentable ramp velocity');tol=RAMP_TOL*max(1.,norm(expected))
            residual=norm(sub(V[k],expected));need(math.isfinite(residual) and math.isfinite(tol) and residual<=tol,rid+f' declared smooth ramp contradicts explicit source tick {k}')
            if k>a:
                need(k not in ownership,'overlapping transition at '+str(k));ownership[k]=('ramp',rid)
        need(any(k in changed for k in range(a+1,b+1)),rid+' ramp source has no actual change');ramps[rid]=r;used.add(r['event_id'])
    missing=changed-set(ownership)
    need(not missing,'undeclared native velocity change at samples '+str(sorted(missing)[:8]))
    # A pre-existing steady wind may have provenance without a start/end
    # transition in this scene. Do not accept a purported steady event over
    # entirely calm or changing native values.
    for eid,e in events.items():
        if eid in used:continue
        a,b=e['i'];need(e['kind']=='wind' and V[a]!=ZERO and all(V[k]==V[a] for k in range(a,b+1)),'unused wind event without transition or steady nonzero source: '+eid)
    # No reset or dropped state at camera cuts; output preserves every sample.
    return dict(events=[events[k] for k in sorted(events)],gusts=[gusts[k] for k in sorted(gusts)],ramps=[ramps[k] for k in sorted(ramps)],changes=[dict(i=k,kind=ownership[k][0],id=ownership[k][1]) for k in sorted(changed)])

def adapt(motion,wind_bytes,pin,contract):
    """Return the *only* field shape consumed by motion3_air; or FAIL/REVIEW."""
    clock,sr,c=binding(motion,wind_bytes,pin,contract);rows,span_ids=native_samples(clock,raw_json(wind_bytes));tr=transition_records(clock,c,rows)
    return dict(source='wind-1:'+sr['id']+'@'+sr['version']+'#'+sr['sha256'],samples=rows,
        provenance=dict(adapter=VERSION,source=dict(sr),contract_sha256=pin['contract_sha256'],motion_sha256=c['motion_sha256'],units=c['units'],basis=c['basis'],hz=[clock.hz.numerator,clock.hz.denominator],samples_n=clock.samples_n,span_convention=c['span_convention'],between_samples=c['between_samples'],span_ids=span_ids,transitions=tr),diagnostic_only=True)

def attach_to_spec(spec,field):
    """Preserve independent material/gravity/exposure; refuse replacing a different field."""
    spec=obj(spec,'air spec');need(spec.get('format')==AIR.INPUT,'unsupported air spec format');need(isinstance(field,Mapping) and field.get('diagnostic_only') is True and field.get('provenance',{}).get('adapter')==VERSION,'missing adapter field provenance')
    if 'field' in spec and digest(spec['field'])!=digest(field):raise WindError('air spec already contains different field; no silent overwrite')
    if 'gravity_mps2' not in spec or 'entities' not in spec:raise ReviewRequired('independently supplied gravity/material/exposure spec missing')
    return {**spec,'field':field}

def check(motion,wind_bytes,pin,contract,field=None):
    try:
        expected=adapt(motion,wind_bytes,pin,contract)
        if field is None:return [dict(rule='WIND-00',verdict='NEEDS REVIEW',observed='no adapter output to inspect',diagnostic_only=True)]
        need(digest(field)==digest(expected),'adapter output differs from exact pinned source/contract/ticks')
        return [dict(rule='WIND-01',verdict='PASS',observed='source bytes and metadata pinned, complete native partition and declared transition evidence verified; not physical wind/production approval',diagnostic_only=True)]
    except ReviewRequired as e:return [dict(rule='WIND-00',verdict='NEEDS REVIEW',observed=str(e),diagnostic_only=True)]
    except (WindError,ClockError,TypeError,ValueError,KeyError,AttributeError,ArithmeticError) as e:return [dict(rule='WIND-00',verdict='FAIL',observed=str(e),diagnostic_only=True)]
