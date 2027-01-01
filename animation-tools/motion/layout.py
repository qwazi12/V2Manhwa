"""Generic metric scene placement from explicit validated role/region constraints.

No story-name geometry tables, no guessed metres. Input exact plan-2 bytes,
metric-scene-constraints-1 and pinned skeleton bytes. Actual world geometry,
region roles, materials and constraints come from an independently reviewed scene
contract (user/source design), not the text reader. The solver places centres
within authored convex regions on finite named surfaces, using conservative
skeleton/prop footprints and explicit separation relations. Overlapping or
ambiguous placement without a declared spatial relation REFUSES; action targets
come from plan actor/prop IDs or declared route/goal/attention regions.

Contract fields:
 {format,basis:'rh-yup-m',unit:'m',units,plan_sha256,plan_semantic_sha256,source,
  placement_policy:'nearest-region-centroid',clearance_m,
  objects:[{id,static,p,q}], surfaces:{id:{object,local,friction,source}},
  anchors:{id:{surface,polygon_xz,role,source,height_m?}},
  actors:{actor:{skeleton,skeleton_sha256,character_id,anchor,
                 facing:{bearing_deg} | {toward:anchor},source}},
  props:{prop:{shape,mass,anchor:ID|null,source,material?:{id,source,sha256}}},
  relations:[{a,b,axis_xz,min_gap_m,max_gap_m?,source}],
  routes:{place:{goal_anchor,source}},
  action_constraints:{action:{goal_anchor?,look_anchor?,bearing_deg?,part?,
                              target_part?,target_patch?,params?,motion_phases?,source}}}
Regions define admissible centre locations in world x,z; finite surface polygon
also constrains the full conservative footprint. `relations` impose b ahead of
a along an explicit horizontal axis (not guessing screen left as world left).
Separation is validated afterward for all interacting vertical occupancy bands.
Placement LP minimizes L1 distance from region area centroids subject to those
constraints. Source geometry is never edited. Derived coordinates are declared
engineering staging/provenance, not source-confirmed anatomy or approval.
Unsupported scene geometry, ambiguous placements or missing targets REVIEW/REFUSE.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
from typing import Mapping
import numpy as np
from scipy.optimize import linprog
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
for d in (ROOT,HERE,ROOT/'character',ROOT/'grey3d'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from motion import worker as W,rectangular_props as RP
import stage as ST
import skeleton as SK
VERSION='metric-layout-generator-1';CONTRACT='metric-scene-constraints-1';EPS=1e-8
class Refused(ValueError):pass
class ReviewRequired(Refused):pass

def require(ok,msg):
    if not ok:raise Refused(msg)
def obj(x,label):require(isinstance(x,Mapping),label+' must be object');return x
def text(x,label):require(isinstance(x,str) and x.strip(),label+' missing provenance/name');return x
def num(x,label):require(type(x) in (int,float) and math.isfinite(x),label+' not finite number');return float(x)
def vector(x,n,label):require(isinstance(x,(list,tuple)) and len(x)==n,label+' wrong vector length');return np.array([num(v,label) for v in x],float)
def keys(x,required,optional,label):
    x=obj(x,label);require(set(required)<=set(x)<=set(required)|set(optional),label+' missing/unsupported fields');return x
def xy(v):return np.array(v,float)[[0,2]]
def cross2(a,b):return float(a[0]*b[1]-a[1]*b[0])

def polygon(raw,label):
    require(isinstance(raw,list) and len(raw)>=3,label+' needs >=3 vertices');P=np.array([vector(v,2,label) for v in raw]);n=len(P)
    require(all(np.linalg.norm(a-b)>EPS for k,a in enumerate(P) for b in P[k+1:]),label+' repeated vertex')
    edge=np.roll(P,-1,axis=0)-P;signed=sum(cross2(P[k],P[(k+1)%n]) for k in range(n));require(abs(signed)>EPS,label+' zero area')
    sign=1 if signed>0 else -1
    require(all(sign*cross2(e,edge[(k+1)%n])>EPS for k,e in enumerate(edge)),label+' not strictly convex')
    require(all(sign*cross2(e,q-P[k])>=-EPS for k,e in enumerate(edge) for q in P),label+' non-simple/nonconvex polygon')
    # Every directed edge's inward halfplane contains all vertices: this
    # excludes self-crossing polygons as well as concave footprints.
    N=np.stack([-edge[:,1],edge[:,0]],1)*sign;N/=np.linalg.norm(N,axis=1)[:,None];D=np.sum(N*P,1)
    centroid=sum((P[k]+P[(k+1)%n])*cross2(P[k],P[(k+1)%n]) for k in range(n))/(3*signed)
    require(np.isfinite(centroid).all(),label+' centroid nonfinite')
    return dict(P=P,N=N,D=D,center=centroid)

def quat(x,label):
    q=vector(x,4,label);require(abs(float(q@q)-1)<=1e-6,label+' not unit');w,x,y,z=q;return np.array([[1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y)],[2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x)],[2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)]])

def world(contract,plan):
    surfaces=obj(contract['surfaces'],'metric surfaces');want={s['id'] for p in plan['places'] for s in p['surfaces']};require(set(surfaces)==want,'metric surfaces do not match frozen plan surface inventory')
    require(isinstance(contract['objects'],list),'world object list missing');objects={}
    for o in contract['objects']:
        o=keys(o,('id','static','p','q'),(),'world object');oid=text(o['id'],'object id');require(oid not in objects,'duplicate world object '+oid)
        if o['static'] is not True:raise ReviewRequired('moving support geometry not solved by initial placement: '+oid)
        objects[oid]=(vector(o['p'],3,oid+' position'),quat(o['q'],oid+' rotation'))
    combined=dict(surfaces)
    for pid,z in obj(contract.get('supported_surfaces',{}),'fixed source supports').items():
        z=keys(z,('id','object','local','friction','source'),(),'supported plane '+pid)
        require(z['object']==pid and z['id'] not in combined,'fixed support alias or duplicate surface')
        combined[z['id']]={k:v for k,v in z.items() if k!='id'}
    from motion import passive_support as PP
    for pid,q in obj(contract.get(PP.PARAM,{}),'passive fixed source supports').items():
        q=PP.record(q);z=q['top']
        require(z['object']==pid and z['id'] not in combined,'passive source support alias or duplicate surface')
        combined[z['id']]={k:v for k,v in z.items() if k!='id'}
    out={}
    for sid,s in combined.items():
        s=keys(s,('object','local','friction','source'),(),'surface '+sid);text(s['source'],sid+' surface source');require(s['object'] in objects,sid+' unknown world object')
        f=keys(s['friction'],('value','source'),(),sid+' friction');text(f['source'],sid+' friction source');require(num(f['value'],sid+' friction')>=0,sid+' negative friction')
        p,R=objects[s['object']];V=np.array([R@vector(v,3,sid+' vertex')+p for v in s['local']]);require(len(V)>=3,sid+' surface missing geometry')
        if np.ptp(V[:,1])>EPS:raise ReviewRequired(sid+' sloped/nonplanar surface needs other solver')
        # Y-up winding, consistent with motion solver (world x,z clockwise).
        require(sum(cross2(xy(V[k]),xy(V[(k+1)%len(V)])) for k in range(len(V)))<0,sid+' surface winding must face up')
        out[sid]=dict(polygon([[float(v[0]),float(v[2])] for v in V],sid),y=float(V[0,1]))
    anchors={}
    for aid,a in obj(contract['anchors'],'anchors').items():
        a=keys(a,('surface','polygon_xz','role','source'),('height_m',),'anchor '+aid);require(a['surface'] in out,aid+' unknown surface');text(a['role'],aid+' role');text(a['source'],aid+' source')
        region=polygon(a['polygon_xz'],aid);floor=out[a['surface']]
        require(all(np.all(floor['N']@v>=floor['D']-EPS) for v in region['P']),aid+' region extends outside named finite support')
        anchors[aid]=dict(region,surface=a['surface'],source=a['source'],role=a['role'],height_m=num(a['height_m'],aid+' attention height') if 'height_m' in a else None)
    return out,anchors

def radius(skeleton_bytes,want_sha,key):
    require(type(skeleton_bytes) is bytes and W.sha(skeleton_bytes)==want_sha,key+' skeleton byte hash mismatch');d=W.exact_json(skeleton_bytes,key+' skeleton')
    s=SK.Skeleton(d);J=s.fk();P=[]
    for p in J.values():P.append(float(np.linalg.norm(xy(p))))
    radii=[num(p['radius'],key+' part radius') for p in s.parts.values()]
    require(radii and min(radii)>0,key+' physical part radius missing')
    return max(P)+max(radii),float(s.height),d['character']

def prop_size(shape,id):
    shape=obj(shape,id+' shape')
    if shape.get('kind')=='prism':
        require(set(shape)=={'kind','radius','height','sides'},id+' invalid prism');r=num(shape['radius'],id+' radius');h=num(shape['height'],id+' height');require(type(shape['sides']) is int and 4<=shape['sides']<=12,id+' unsupported prism sides')
    elif shape.get('kind')=='box':
        require(set(shape)=={'kind','size'},id+' invalid box');s=vector(shape['size'],3,id+' box size');require(np.min(s)>0,id+' nonpositive box');r=float(np.linalg.norm(s[[0,2]])/2);h=float(s[1])
    else:raise ReviewRequired(id+' unsupported prop shape')
    require(r>0 and h>0,id+' missing positive prop dimensions');return r,h

def placement(items,relations,surfaces,anchors,gap,*,close_support=None):
    """Nearest authored centroid convex LP, then exact conservative clearance."""
    names=sorted(items);index={w:k for k,w in enumerate(names)};n=len(names);N=4*n;A=[];B=[]
    if not n:return {}
    def row(coeff,rhs):
        q=np.zeros(N)
        for j,v in coeff.items():q[j]=v
        A.append(q);B.append(rhs)
    for w in names:
        k=index[w]*4;e=items[w];region=anchors[e['anchor']];floor=surfaces[region['surface']]
        # Region constrains centre, floor constrains footprint+margin.
        for target,margin in ((region,0.),(floor,e['radius']+gap)):
            for normal,d in zip(target['N'],target['D']):row({k:-normal[0],k+1:-normal[1]},-(d+margin))
        for j,c in enumerate(region['center']):
            row({k+j:1.,k+2+j:-1.},c);row({k+j:-1.,k+2+j:-1.},-c)
    pair_seen=set()
    for rel in relations:
        a,b=rel['a'],rel['b'];require(a in items and b in items and a!=b,'placement relation names absent/same occupant');axis=vector(rel['axis_xz'],2,'placement axis');require(abs(np.linalg.norm(axis)-1)<=1e-6,'placement relation axis must be normalized')
        pair=tuple(sorted((a,b)));require(pair not in pair_seen,'duplicate/ambiguous spatial relation');pair_seen.add(pair)
        low=num(rel['min_gap_m'],'relation minimum gap');require(low>=gap,'relation gap below declared scene clearance');r=items[a]['radius']+items[b]['radius'];k,j=index[a]*4,index[b]*4;coeff={k:axis[0],k+1:axis[1],j:-axis[0],j+1:-axis[1]};row(coeff,-(r+low))
        if 'max_gap_m' in rel:
            high=num(rel['max_gap_m'],'relation maximum gap');require(high>=low,'inconsistent relation gap range');row({x:-v for x,v in coeff.items()},r+high)
    objective=np.tile([0.,0.,1.,1.],n);bounds=[(None,None),(None,None),(0,None),(0,None)]*n
    result=linprog(objective,A_ub=np.array(A),b_ub=np.array(B),bounds=bounds,method='highs')
    if not result.success:raise ReviewRequired('metric placement constraints have no established feasible solution: '+result.message)
    require(np.isfinite(result.x).all() and np.max(np.array(A)@result.x-np.array(B))<=1e-7,'placement optimizer returned invalid constrained position')
    pos={w:result.x[index[w]*4:index[w]*4+2] for w in names}
    for i,a in enumerate(names):
        ea=items[a];ya=surfaces[anchors[ea['anchor']]['surface']]['y']
        for b in names[i+1:]:
            eb=items[b];yb=surfaces[anchors[eb['anchor']]['surface']]['y']
            if ya+ea['height']<=yb or yb+eb['height']<=ya:continue
            d=float(np.linalg.norm(pos[a]-pos[b]));minimum=ea['radius']+eb['radius']+gap
            if d<minimum-EPS and not (close_support and close_support(a,b,pos)):raise ReviewRequired(f'ambiguous/overlapping {a} and {b}: add explicit non-overlap spatial relation or distinct regions (centres {d:.3f} m apart; need {minimum:.3f})')
    return pos

def anchor_target(anchor,surface,radius,gap):
    # Same placement policy, with one actor footprint at goal. No made-up x,z.
    named={'goal':dict(anchor=anchor['id'],radius=radius,height=0.)};return placement(named,[],surface,{anchor['id']:anchor},gap)['goal']

def generate(plan_raw,contract,skeletons,*,narrator_disposition=None):
    """-> metric-layout-1 JSON, or structured refusal/review. No actual motion."""
    require(type(plan_raw) is bytes,'layout generator requires exact plan bytes');plan=W.exact_json(plan_raw,'plan');require(isinstance(plan,dict) and plan.get('format')=='plan-2','layout requires plan-2')
    seal=W.sha(W.canon({k:v for k,v in plan.items() if k!='plan_sha256'},ascii=False));require(plan.get('plan_sha256')==seal,'plan semantic seal stale')
    c=keys(contract,('format','basis','unit','units','plan_sha256','plan_semantic_sha256','source','placement_policy','clearance_m','objects','surfaces','anchors','actors','props','relations','routes','action_constraints'),('supported_surfaces','passive_supports'), 'metric scene contract')
    if c['format']!=CONTRACT or c['basis']!='rh-yup-m' or c['unit']!='m' or c['units']!=W.UNITS:raise ReviewRequired('unknown metric scene schema/units/basis')
    require(c['plan_sha256']==W.sha(plan_raw) and c['plan_semantic_sha256']==seal,'metric scene belongs to another plan artifact');text(c['source'],'metric scene source')
    if c['placement_policy']!='nearest-region-centroid':raise ReviewRequired('unsupported metric placement policy')
    gap=num(c['clearance_m'],'scene clearance');require(gap>=0,'negative scene clearance')
    if plan.get('unresolved'):raise ReviewRequired('frozen plan unresolved; no layout from incomplete story')
    from motion import population_preflight as POP
    try:POP.verify(plan)
    except ValueError as e:raise ReviewRequired(str(e)) from e
    from motion import passive_support as PP
    try:passive=PP.scope(plan,c.get(PP.PARAM,{}))
    except ValueError as e:raise ReviewRequired(str(e)) from e
    from motion import adaptive_support as AS
    supported=c.get('supported_surfaces',{});require(not passive or not supported,'mixed passive and dynamic support geometry needs separate coupled proof')
    witness=AS.scope(plan,supported);fixed=set(supported)|set(passive)
    passive_targets={q['claim']['target']:q['top']['id'] for q in passive.values()}
    surfaces,anchors=world(c,plan)
    for aid,a in anchors.items():a['id']=aid
    cast={a['id']:a for a in plan['characters']};props={p['id']:p for p in plan['props']};require(not set(cast)&set(props),'character/prop ID collision')
    actors=obj(c['actors'],'metric actors');things=obj(c['props'],'metric props');require(set(actors)==set(cast) and set(things)==set(props),'metric cast/prop inventory differs from frozen plan')
    held={v:(w,h) for w,p in plan['opening']['people'].items() for h,v in p.get('hands',{}).items() if v};items={};people={};layout_things={};declared=[]
    require(set(skeletons)=={a['skeleton'] for a in actors.values()},'exact skeleton inventory differs from metric cast')
    for w,a in actors.items():
        a=keys(a,('skeleton','skeleton_sha256','character_id','anchor','facing','source'),(),'metric actor '+w);text(a['source'],w+' source');require(a['anchor'] in anchors,w+' unknown spawn region')
        r,h,character=radius(skeletons[a['skeleton']],a['skeleton_sha256'],a['skeleton']);require(character==a['character_id'],w+' skeleton identity mismatch')
        state=plan['opening']['people'][w];require(state.get('present') is True,w+' initial absence unsupported by this layout solver');require(state.get('posture') in ST.POSTURES,w+' no supported initial posture')
        require(state.get('support')==anchors[a['anchor']]['surface'],w+' spawn region surface contradicts plan support')
        items[w]=dict(anchor=a['anchor'],radius=r,height=h);people[w]=dict(skeleton=a['skeleton'],character_id=character,surface=anchors[a['anchor']]['surface'],posture=state['posture'])
    for pid,t in things.items():
        if pid in fixed:
            t=keys(t,('fixed_support','source'),(),'fixed source support '+pid);text(t['source'],pid+' fixed support source')
            require(t['fixed_support']==(passive[pid]['top']['id'] if pid in passive else supported[pid]['id']) and any(q['id']==pid and q['static'] is True for q in c['objects']),'exact source support role lacks finite static object')
            continue
        t=keys(t,('shape','mass','anchor','source'),('material',),'metric prop '+pid);text(t['source'],pid+' source');r,h=prop_size(t['shape'],pid);mass=keys(t['mass'],('value','source'),(),pid+' mass');text(mass['source'],pid+' mass source');require(num(mass['value'],pid+' mass')>0,pid+' missing positive mass')
        try:
            RP.plan_passive(plan,pid,t['shape'],held=held,visual_only=ST.visual_only)
            if RP.rectangular(t['shape']):RP.faces(pid,t['shape'])
        except RP.Refused as e:raise ReviewRequired(str(e))
        layout_things[pid]=dict(shape=t['shape'],mass=mass)
        if 'material' in t:layout_things[pid]['material']=ST.prop_material(t['material'])
        if pid in held:require(t['anchor'] is None,pid+' initially held prop must not also occupy a floor region')
        else:
            require(t['anchor'] in anchors,pid+' no explicit prop placement region')
            if pid in passive_targets:require(anchors[t['anchor']]['surface']==passive_targets[pid],'exact passive source target placement must be on the named top, not a floor')
            elif witness is not None and pid==witness['target']:require(anchors[t['anchor']]['surface']==supported[witness['source_support']]['id'],'source movable prop not placed on exact original fixed support')
            else:require(anchors[t['anchor']]['surface'] not in {q['id'] for q in supported.values()}|set(passive_targets.values()),'unrelated prop on independently scoped source support')
            items[pid]=dict(anchor=t['anchor'],radius=r,height=h)
    relations=c['relations'];require(isinstance(relations,list),'metric relations must be list')
    for rel in relations:
        keys(rel,('a','b','axis_xz','min_gap_m','source'),('max_gap_m',),'placement relation');text(rel['source'],'relation source')
    contact_proof={}
    def holder_clearance(coords,*,destination=False):
        who,obj=witness['actor'],witness['target'];ar=actors[who];face=ar['facing']
        require(set(face)=={'bearing_deg'},'source supported-hand holder requires exact authored bearing')
        sk=SK.Skeleton(W.exact_json(skeletons[ar['skeleton']],ar['skeleton']))
        top=supported[witness['destination_support'] if destination else witness['source_support']]['id'];d=items[obj]
        return AS.standing_clearance(sk,surfaces[people[who]['surface']]['y'],coords[who],face['bearing_deg'],surfaces[top]['y'],coords[obj],d['radius'],d['height'],gap)
    def close(a,b,coords):
        if not witness or {a,b}!={witness['actor'],witness['target']}:return False
        contact_proof['source']=holder_clearance(coords)
        return True
    pos=placement(items,relations,surfaces,anchors,gap,close_support=close if witness else None)
    if witness:
        contact_proof['source']=holder_clearance(pos)
        declared.append(dict(field='things.'+witness['target']+'.source_neutral_holder_clearance',value=contact_proof['source'],reason='exact source-supported pair; independently derived neutral 3D capsule-to-prop clearance only'))
    for w,a in actors.items():
        f=obj(a['facing'],w+' facing');p=pos[w]
        if set(f)=={'bearing_deg'}:yaw=num(f['bearing_deg'],w+' facing bearing')
        elif set(f)=={'toward'}:
            require(f['toward'] in anchors,w+' unknown facing region');d=anchors[f['toward']]['center']-p;require(np.linalg.norm(d)>EPS,w+' ambiguous coincident facing target');yaw=math.degrees(math.atan2(d[0],d[1]))
        else:raise ReviewRequired(w+' facing not explicitly defined')
        people[w].update(at=p.tolist(),facing=yaw);declared.append(dict(field='people.'+w+'.at',value=p.tolist(),reason='derived nearest centroid under explicit metric region '+a['anchor']+' and pinned rig footprint; '+a['source']))
        if 'toward' in f:declared.append(dict(field='people.'+w+'.facing',value=yaw,reason='derived bearing towards explicitly named metric anchor '+f['toward']))
    for pid,t in things.items():
        if pid in held or pid in fixed:continue
        p=pos[pid];layout_things[pid]['at']=dict(surface=anchors[t['anchor']]['surface'],p=p.tolist());declared.append(dict(field='things.'+pid+'.at',value=p.tolist(),reason='derived nearest centroid from explicit prop region '+t['anchor']+' and dimensions; '+t['source']))
    speech={}
    if narrator_disposition is not None:
        from motion import narrator_disposition as ND
        speech=ND.validate(plan,narrator_disposition,plan_raw=plan_raw)
    routes=obj(c['routes'],'metric routes');actions=obj(c['action_constraints'],'action constraints');require(set(actions)<={a['id'] for a in plan['actions']},'unknown action geometry constraint');req={}
    for place,route in routes.items():
        keys(route,('goal_anchor','source'),(),'route '+place);require(place in {p['id'] for p in plan['places']} and route['goal_anchor'] in anchors,'unknown route place/goal');text(route['source'],place+' route source')
    for act in plan['actions']:
        aid,w,verb=act['id'],act['actor'],act['verb'];extra=actions.get(aid,{})
        if ST.visual_only(plan,act):
            require(not extra,aid+' no geometry may be attached to visual-only connecting time')
            continue
        if ST.weather_obligation(plan,act) is not None:
            require(not extra,aid+' world weather cannot carry body metric override')
            continue
        if aid in speech and verb in ('speak','shout'):
            require(not extra,aid+' source narrator performance metadata cannot override actual metric body actions')
            continue
        transport_v=({witness['lift']:'prop_lift',witness['put_down']:'prop_place',witness.get('carry'):'prop_carry'}.get(aid) if witness else None)
        if (verb not in ST.VERB and transport_v is None) or w not in cast:raise ReviewRequired('unsupported action/body in metric layout: '+aid+' '+str(verb))
        if extra:keys(extra,('source',),('goal_anchor','look_anchor','bearing_deg','part','target_part','target_patch','params','motion_phases','carry_goal_anchor','destination_anchor','first_foot'),'action constraint '+aid);text(extra['source'],aid+' action source')
        reserved=set(extra)&{'carry_goal_anchor','destination_anchor','first_foot'}
        if reserved:
            require(witness is not None and aid in (witness.get('carry'),witness['put_down']),'foreign source support geometry binding')
            require((aid==witness.get('carry') and reserved=={'carry_goal_anchor','first_foot'}) or (aid==witness['put_down'] and reserved=={'destination_anchor'}),'wrong source-supported route/destination geometry')
        if witness and aid in (witness.get('carry'),witness['put_down']):require('params' not in extra,'manual source transport coordinates forbidden; exact calibrated regions required')
        q={};target=act.get('target');v=transport_v or ST.VERB[verb]
        if v in ('walk','run','plant'):
            goal=extra.get('goal_anchor') or (routes.get(target) or {}).get('goal_anchor')
            require(goal in anchors,aid+' movement target missing registered goal region')
            if anchors[goal]['surface']!=people[w]['surface']:raise ReviewRequired(aid+' cross-surface route needs path/navigation solver')
            dest=anchor_target(anchors[goal],surfaces,items[w]['radius'],gap)
            require(np.linalg.norm(dest-pos[w])>.02,aid+' goal region does not supply distinct destination');q['target']=dict(place=dest.tolist())
            # Reject a destination inside another initially occupied footprint.
            for other,p in pos.items():
                if other!=w and anchors[items[other]['anchor']]['surface']==anchors[goal]['surface'] and np.linalg.norm(dest-p)<items[w]['radius']+items[other]['radius']+gap-EPS:raise ReviewRequired(aid+' goal overlaps occupied metric footprint '+other)
            declared.append(dict(field='requests.'+aid+'.target',value=q['target'],reason='derived from registered goal region '+goal))
        elif v=='turn' and 'bearing_deg' in extra:q['target']=dict(facing=num(extra['bearing_deg'],aid+' bearing'))
        elif v=='idle' and target in {p['id'] for p in plan['places']}:
            from motion import place_scope as PS
            require(PS.idle_in_place(plan,act,people[w]['surface']),aid+' exact source named-place idle scope required')
            require(not ({'look_anchor','goal_anchor','bearing_deg'}&set(extra)),aid+' locative wait cannot add a gaze/movement override')
        elif target in cast:
            q['target']=dict(person=target)
            if v in ('reach','grab'):
                q['target']['part']=text(extra.get('target_part'),aid+' target part');q['target']['patch']=text(extra.get('target_patch'),aid+' target material patch')
                target_rig=W.exact_json(skeletons[actors[target]['skeleton']],target+' target rig');part=q['target']['part'];patch=q['target']['patch']
                require(part in target_rig['parts'] and patch in target_rig['patches'] and target_rig['patches'][patch].get('part')==part,aid+' target patch not established by actual skeleton')
        elif target in props:q['target']=dict(thing=target)
        elif 'look_anchor' in extra:
            require(extra['look_anchor'] in anchors,aid+' unknown attention region');a=anchors[extra['look_anchor']];require(a['height_m'] is not None,aid+' exact attention height missing');x,z=a['center'];q['target']=dict(point=[float(x),a['height_m'],float(z)])
        elif target is not None:raise ReviewRequired(aid+' target has no metric scene anchor/actor/prop binding')
        elif v in ('look','reach','grab','turn','support','pull'):raise ReviewRequired(aid+' needs explicit target geometry')
        for key in ('part','params','motion_phases'):
            if key in extra:q[key]=extra[key]
        # A told head action already has an exact source effect boundary.
        # Preserve that boundary in the ordinary draft native request rather
        # than choosing a generic phase share. Nod amplitude is independent
        # choreography and is NEVER invented here. Unsupported/ambiguous
        # target roles or a competing explicit authored phase stay held by
        # the separate head proof; older diagnostic paths remain unchanged.
        if verb in ('look','notice','nod') and act.get('role')=='told' and act.get('prov',{}).get('kind')=='source' and 'motion_phases' not in q:
            matches=[e for e in plan['reader']['events'] if e['id']==act.get('event') and e['actor']==w and e['verb']==verb and e.get('target')==target]
            desired={'person':target} if target in cast and target!=w else {'thing':target} if target in props else None if target is None else {}
            params=q.get('params') or {}
            head_scope=(v=='look' and desired not in (None,{}) and not params) or (v=='nod' and (desired is None or isinstance(desired,dict) and 'person' in desired) and set(params)=={'nod_deg','nod_source'} and type(params['nod_deg']) in (int,float) and math.isfinite(params['nod_deg']) and 5<=params['nod_deg']<=25 and isinstance(params['nod_source'],str) and params['nod_source'].strip())
            if len(matches)==1 and head_scope and q.get('target')==desired and act.get('target_part') in (None,'head','face'):
                from grey3d.motion3_clock import rational,exact_index
                rate=rational(ST.HZ);per=exact_index(rate/rational(plan['timing']['hz']),'head native source clock')
                t=plan['timing']['actions'][aid];a,b=[i*per for i in t['f']];e=t['effect']*per
                if a<e<b and e-a>=.15*float(rate) and (v=='look' or b-e>=.15*float(rate)):
                    q['motion_phases']=dict(turn_to=[a,e],hold=[e,b]) if v=='look' else dict(down=[a,e],up=[e,b])
                    declared.append(dict(field='requests.'+aid+'.derived_source_head_phases',value=q['motion_phases'],reason='exact told source action/effect bound to native head proxy; eyes, calibrated performance and visual source review remain held'))
        if witness:
            WID=witness;holder=WID['actor'];prop_id=WID['target']
            from grey3d.motion3_clock import rational,exact_index
            per=exact_index(rational(ST.HZ)/rational(plan['timing']['hz']),'native ticks per plan frame')
            T=plan['timing']['actions'][aid];a,b=[x*per for x in T['f']];e=T['effect']*per
            if aid==WID.get('carry'):
                g=extra.get('carry_goal_anchor');foot=extra.get('first_foot');require(g in anchors and anchors[g]['surface']==people[holder]['surface'] and anchors[g]['role']=='carry goal' and foot in ('L','R'),'exact independently authored carry goal ground region and first foot required')
                goal=anchor_target(anchors[g],surfaces,items[holder]['radius'],gap);require(np.linalg.norm(goal-pos[holder])>.02,'carry goal is not distinct')
                q['params']=dict(carry_route=dict(origin_xz=pos[holder].tolist(),goal_xz=goal.tolist(),ground_surface=people[holder]['surface'],first_foot=foot,source=extra['source']))
                declared.append(dict(field='requests.'+aid+'.derived_carry_route',value=q['params']['carry_route'],reason='actual adaptive initial holder placement and approved finite ground destination region'))
                hz=float(rational(ST.HZ));ta=min(1.,.35*(b-a)/hz)*hz;require(abs(ta-round(ta))<=EPS,'actual straight carry acceleration boundary is not a native tick');ta=round(ta)
                phases=dict(start=[a,a+ta],cycle=[a+ta,b-ta],settle=[b-ta,b]);require(a<a+ta<b-ta<b,'carry phases not finite contiguous')
            elif aid==WID['put_down']:
                g=extra.get('destination_anchor');top=supported[WID['destination_support']]['id']
                require(g in anchors and anchors[g]['surface']==top and anchors[g]['role']=='prop destination','exact independently authored destination top region required')
                dest=anchor_target(anchors[g],surfaces,items[prop_id]['radius'],gap)
                q['params']=dict(destination_surface=top,destination_xz=dest.tolist())
                holder_goal=np.asarray(req[WID['carry']]['params']['carry_route']['goal_xz']) if WID.get('carry') else pos[holder]
                contact_proof['destination']=holder_clearance({holder:holder_goal,prop_id:dest},destination=True)
                declared.append(dict(field='requests.'+aid+'.derived_support_destination',value=dict(params=q['params'],neutral_clearance=contact_proof['destination']),reason='approved finite destination top region and independently reconstructed neutral holder/prop clearance only'))
                phases=None
            elif aid==WID['reach']:
                require(a<e<b,'source reach effect has no distinct hover phase');phases=dict(extend=[a,e],hover=[e,b])
            elif aid==WID['placement_action'] and verb=='wait':phases=dict(breathe=[a,b])
            else:phases=None
            if phases is not None:
                require('motion_phases' not in q or q['motion_phases']==phases,'authored phase conflicts with exact source/native timing')
                q['motion_phases']=phases
                declared.append(dict(field='requests.'+aid+'.derived_native_phases',value=phases,reason='exact sealed source action window and deterministic native geometry timing'))
        req[aid]=q
    layout=dict(people=people,surfaces={sid:{k:v for k,v in s.items() if k!='source'} for sid,s in c['surfaces'].items()},objects=c['objects'],things=layout_things,requests=req,declared=declared)
    if supported:layout['supported_surfaces']=supported
    if passive:layout[PP.PARAM]=passive
    # Independent stage shape check before returning. No production approval.
    if narrator_disposition is not None:layout['narrator_disposition_sha256']=W.sha(narrator_disposition)
    stage=ST.from_plan(plan,layout,narrator_disposition=narrator_disposition);bad=ST.problems(stage)
    if (witness or passive) and not bad:
        from world import source_fixed_support as FS
        result=FS.derive(plan,stage);require(set(result['fixed'])==fixed,'actual source fixed role independently rederived differs')
    require(not bad,'generated metric layout refuses stage validation: '+'; '.join(bad[:12]))
    return dict(format=W.LAYOUT,basis='rh-yup-m',unit='m',units=W.UNITS,source=c['source']+'; '+VERSION+'; derived engineering placement, not source-confirmed metric geometry; contract_sha256='+W.sha(W.canon(c)),plan_sha256=W.sha(plan_raw),plan_semantic_sha256=seal,layout=layout)


def run(inputs,plan_id,constraints_id,mapping,output,*,diagnostic,narrator_disposition_id=None):
    require(diagnostic,'generated metric placement is diagnostic until independent metric/source/design approval')
    snap,snap_sha,entries=W.snapshot(inputs)
    W.registered_code(entries,HERE/'layout.py',HERE/'worker.py',HERE/'stage.py',ROOT/'character'/'skeleton.py')
    plan,raw=W.read_json(entries,plan_id,{'data','plan','plan-2'});contract,_=W.read_json(entries,constraints_id,{'data','metric-scene','world','adaptive-constraints'})
    skeletons={}
    for k,aid in mapping.items():
        d,b=W.read_json(entries,aid,{'data','skeleton'});require(entries[aid]['kind']=='skeleton' or d.get('fixture') is True,'raw skeleton input only for explicit numeric diagnostic fixture');skeletons[k]=b
    d_ids=[i for i,x in entries.items() if x['kind']=='narrator-disposition']
    require(d_ids==([narrator_disposition_id] if narrator_disposition_id else []),'exact selected narrator-disposition input required')
    disposition=None
    if narrator_disposition_id:
        W.registered_code(entries,HERE/'narrator_disposition.py')
        _,disposition=W.read_json(entries,narrator_disposition_id,{'narrator-disposition'})
        require(entries[narrator_disposition_id]['draft'] is True,'narrator disposition must remain diagnostic metadata')
    out=generate(raw,contract,skeletons,narrator_disposition=disposition);W.fresh(snap,snap_sha,entries);lraw=W.canon(out)+b'\n'
    receipt=dict(format='metric-layout-generator-receipt-1',version=VERSION,diagnostic_only=True,production_approval=False,source=dict(plan_id=plan_id,plan_sha256=entries[plan_id]['sha256'],constraints_id=constraints_id,constraints_sha256=entries[constraints_id]['sha256'],skeletons={k:dict(id=i,sha256=entries[i]['sha256']) for k,i in mapping.items()}),inputs=W.refs(entries),snapshot_sha256=snap_sha,outputs={'layout.json':W.sha(lraw)},derived=out['layout']['declared'])
    if narrator_disposition_id:receipt['source']['narrator_disposition']=dict(id=narrator_disposition_id,sha256=entries[narrator_disposition_id]['sha256'])
    W.atomic_output(Path(output),{'layout.json':lraw,'receipt.json':W.canon(receipt)+b'\n'});return receipt

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--inputs',required=True);p.add_argument('--plan',required=True);p.add_argument('--constraints',required=True);p.add_argument('--skeleton',action='append',required=True);p.add_argument('--output',required=True);p.add_argument('--diagnostic',action='store_true');p.add_argument('--narrator-disposition');a=p.parse_args()
    try:
        mapping={}
        for v in a.skeleton:
            require('=' in v,'skeleton expects KEY=ARTIFACT_ID');k,i=v.split('=',1);require(k not in mapping,'duplicate rig key');mapping[k]=i
        receipt=run(a.inputs,a.plan,a.constraints,mapping,a.output,diagnostic=a.diagnostic,narrator_disposition_id=a.narrator_disposition);print(json.dumps(dict(status='WRITTEN-DIAGNOSTIC-LAYOUT',outputs=receipt['outputs'],production_approval=False)));return 0
    except (Refused,W.Refused,ValueError,KeyError,TypeError,AttributeError,ArithmeticError,OSError) as e:
        print(json.dumps(dict(format='metric-layout-refused-1',verdict='NEEDS REVIEW' if isinstance(e,ReviewRequired) else 'FAIL',why=str(e),production_approval=False)),file=sys.stderr);return 2

if __name__=='__main__':sys.exit(main())
