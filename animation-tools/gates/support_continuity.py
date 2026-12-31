"""Declarative native support and contact continuity gate.
Checks proposed support edges on an existing exact bake. Never infers hidden
contacts, applies a force, solves IK, or certifies loads/friction. Half-open
frame intervals, world metres and explicit release/acquisition events.
"""
import argparse,hashlib,json,math,sys
from pathlib import Path
from collections import defaultdict
from world.engine import World,key
import numpy as np
RULES='support-continuity-1'
FEATURES={'Lankle','Rankle','Lhand','Rhand','Lknee','Rknee','hip','neck','Lsh','Rsh','Lelbow','Relbow'}
SUPPORT_FEATURES={'Lankle','Rankle','Lhand','Rhand','Lknee','Rknee','hip','Lelbow','Relbow'}
SURFACE_TOL=.035; ATTACH_TOL=.04; DRIFT_TOL=.03; ACCEL_TOL=3.5
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def need(x,m):
 if not x:raise ValueError(m)
def num(x):return type(x) in (int,float) and math.isfinite(x)
def vec(x):return isinstance(x,list) and len(x)==3 and all(num(v) for v in x)
def shape(x,k):return isinstance(x,dict) and set(x)==set(k.split())
def validid(x):return isinstance(x,str) and bool(x.strip())
def interval(r,a,b):return isinstance(r,list) and len(r)==2 and all(type(i)==int for i in r) and a<=r[0]<r[1]<=b
def indexes(rows,k):
 need(isinstance(rows,list) and all(isinstance(x,dict) and validid(x.get(k)) for x in rows),'invalid row ID')
 d={x[k]:x for x in rows};need(len(d)==len(rows),'duplicated IDs');return d
def ranges(ns):
 ns=sorted(set(ns)); out=[]
 for n in ns:
  if not out or n!=out[-1][1]:out.append([n,n+1])
  else:out[-1][1]+=1
 return out
def validate(B,P,bake_sha,world=None,world_sha=None):
 hits=defaultdict(set); metrics=defaultdict(lambda:{'surface_max_error_m':0.,'attachment_max_error_m':0.,'max_planted_drift_m':0.})
 def add(rule,v,actor,subject,n,why):hits[(rule,v,actor,subject,why)].add(n)
 def fail(actor,subject,n,why):add('SUP-02','FAIL',actor,subject,n,why)
 def review(actor,subject,n,why):add('SUP-03','NEEDS REVIEW',actor,subject,n,why)
 def passed(actor,subject,n,why):add('SUP-01','PASS',actor,subject,n,why)
 scope=[0,0]
 try:
  need(shape(P,'format bake_sha256 world_sha256 fps scope shots states contacts force_bindings transitions draft_only') and P['format']==RULES and P['draft_only'] is True,'support plan schema/authority invalid')
  need(P['bake_sha256']==bake_sha and P['world_sha256']==world_sha,'changed bake/world version')
  need(B['unit']=='m' and type(B['fps'])==int and B['fps']==P['fps']==24,'world metre/24fps required')
  F=B['frames'];scope=P['scope'];need(interval(scope,0,len(F)),'scope outside bake');a,b=scope;ns=range(a,b);fps=B['fps']
  need(all(num(F[n]['t']) and (n==a or abs((F[n]['t']-F[n-1]['t'])-1/fps)<.0002) for n in ns),'noncontiguous sampled time')
  # Exact bake shot labels, including proposed names, no fabricated cuts.
  actual=[]
  for n in ns:
   name=F[n]['n']
   if not actual or name!=actual[-1]['id']:actual.append(dict(id=name,frames=[n,n+1]))
   else:actual[-1]['frames'][1]=n+1
  need(P['shots']==actual,'scope shot boundaries differ from actual bake labels')
  cuts={s['frames'][0] for s in actual[1:]}
  actors={k for n in ns for k in F[n]['J']};need(bool(actors),'no native actor in scoped bake')
  for n in ns:
   if set(F[n]['J'])!=actors:fail('world','actor visibility/state',n,'baked actor disappeared; visibility cannot erase state')
  H=B['h'];need(all(k in H and num(H[k]) and H[k]>0 for k in actors),'missing native rig height')
  surfaces={p['id']:p for p in B['places'] if p.get('kind') in ('floor','terrain','steps','platform')}
  if world is not None:
   need(world_sha and world.get('places')==B['places'],'world places differ from exact bake')
  elif world_sha is not None:raise ValueError('world digest without actual file')
  contacts=indexes(P['contacts'],'id');fb=indexes(P['force_bindings'],'id')
  for c in contacts.values():
   need(shape(c,'id actor feature offset_m target_kind target_id target_feature target_offset_m frames mode reason') and c['actor'] in actors and c['feature'] in SUPPORT_FEATURES and vec(c['offset_m']) and interval(c['frames'],a,b) and validid(c['reason']),'invalid support contact')
   need(c['mode'] in ('planted','sliding','attachment') and c['target_kind'] in ('surface','actor','unresolved-surface'),'unsupported contact kind/mode')
   if c['feature'].endswith('ankle'):
    # native Figure.ANK = .04 of approved height, use exact foot-sole proxy
    need(abs(c['offset_m'][0])<.005 and abs(c['offset_m'][2])<.005 and abs(c['offset_m'][1]+.04*H[c['actor']])<=.005,'ankle proxy offset does not match native foot height')
   else:need(math.dist(c['offset_m'],[0,0,0])<=.12*H[c['actor']],'unsupported contact offset exceeds native anatomical envelope')
   if c['target_kind']=='actor':
    need(c['mode']=='attachment' and c['target_id'] in actors and c['target_id']!=c['actor'] and c['target_feature'] in FEATURES and vec(c['target_offset_m']) and math.dist(c['target_offset_m'],[0,0,0])<=.12*H[c['target_id']],'invalid actor attachment endpoint')
   else:
    need(c['mode'] in ('planted','sliding') and validid(c['target_id']) and c['target_feature'] is None and c['target_offset_m'] is None,'invalid surface contact endpoint')
    if c['target_kind']=='surface':need(c['target_id'] in surfaces,'declared support surface missing from exact baked world')
  for f in fb.values():
   need(shape(f,'id actor frames world_force_id response_gain reason') and f['actor'] in actors and interval(f['frames'],a,b) and validid(f['world_force_id']) and num(f['response_gain']) and 0<f['response_gain']<=3 and validid(f['reason']),'invalid explicit force binding')
  # exact coverage: each actor each frame has a typed support or unknown state.
  states={}
  for s in P['states']:
   need(shape(s,'actor frames mode contacts force_binding reason') and s['actor'] in actors and interval(s['frames'],a,b) and s['mode'] in ('supported','ballistic','force-driven','unknown') and isinstance(s['contacts'],list) and len(s['contacts'])==len(set(s['contacts'])) and validid(s['reason']),'invalid state row')
   need(all(k in contacts and contacts[k]['actor']==s['actor'] and contacts[k]['frames'][0]<=s['frames'][0] and contacts[k]['frames'][1]>=s['frames'][1] for k in s['contacts']),'state references missing/out-of-range contact')
   if s['mode']=='supported':need(bool(s['contacts']) and s['force_binding'] is None,'supported state has no declared contact')
   elif s['mode']=='force-driven':need(not s['contacts'] and s['force_binding'] in fb and fb[s['force_binding']]['actor']==s['actor'] and fb[s['force_binding']]['frames'][0]<=s['frames'][0] and fb[s['force_binding']]['frames'][1]>=s['frames'][1],'force-driven state lacks exact force binding')
   else:need(not s['contacts'] and s['force_binding'] is None,'airborne/unknown cannot claim hidden contacts/force')
   for n in range(*s['frames']):
    k=(s['actor'],n);need(k not in states,'overlapping actor support states');states[k]=s
  need(set(states)=={(w,n) for w in actors for n in ns},'missing actor/frame support state')
  for c in contacts.values():
   need(all(c['id'] in states[c['actor'],n]['contacts'] for n in range(*c['frames'])),'support contact not consumed by its actor state')
  need(set(fb)=={s['force_binding'] for s in states.values() if s['mode']=='force-driven'},'unconsumed force binding')
  transition={}
  for t in P['transitions']:
   need(shape(t,'frame actor released acquired reason') and t['actor'] in actors and t['frame'] in cuts and isinstance(t['released'],list) and isinstance(t['acquired'],list) and len(t['released'])==len(set(t['released'])) and len(t['acquired'])==len(set(t['acquired'])) and validid(t['reason']),'invalid contact transition event')
   k=(t['frame'],t['actor']);need(k not in transition,'duplicate cut contact transition');transition[k]=t
  for n in cuts:
   for w in actors:
    prev=set(states[w,n-1]['contacts']);next_=set(states[w,n]['contacts']);drop=prev-next_;gain=next_-prev;t=transition.get((n,w))
    if drop or gain:
     if t is None or set(t['released'])!=drop or set(t['acquired'])!=gain:fail(w,'cut transition',n,'undeclared or mismatched support contact acquisition/release across cut')
     else:passed(w,'cut transition',n,'exact declared contact change')
    elif t is not None:fail(w,'cut transition',n,'cut transition declares a change not present in actual support states')
  # Nonzero source/world force binding is checked against actual World.field,
  # not a free-text excuse. Field evaluation only; no World.run/simulation.
  def body_root(w,n):
   q=F[n].get('diag',{}).get(w,{}).get('root')
   if vec(q):return np.array(q)
   return None
  def acceleration(w,n,s):
   if not (s['frames'][0]<n<s['frames'][1]-1):return None
   q=[body_root(w,i) for i in (n-1,n,n+1)]
   if any(x is None for x in q):return None
   return (q[2]-2*q[1]+q[0])*fps*fps
  forces={x['id']:x for x in world.get('forces',[])} if world else {}
  gravity=world.get('laws',{}).get('gravity',9.81) if world else 9.81
  need(num(gravity) and gravity>0,'invalid gravity')
  def field(f,p,t,gain):
   need(abs(float(key(f['strength'],t)))>1e-6,'known force strength is zero')
   W=object.__new__(World);W.d={'forces':[f]};W.law=world.get('laws',{});W.places={z['id']:z for z in world['places']};return W.field(p,t,{f['id']:gain})
  # Anchor air intervals only if at least one measured internal sample and all
  # measured samples match. Unknown short phases remain review, not guessed.
  air_ok={}
  for s in P['states']:
   w=s['actor'];mode=s['mode'];rr=range(*s['frames'])
   if mode not in ('ballistic','force-driven'):continue
   evidence=0;bad=False;force=fb.get(s['force_binding']);real=forces.get(force['world_force_id']) if force else None
   for n in rr:
    root=body_root(w,n);acc=acceleration(w,n,s)
    if mode=='force-driven':
     if real is None or world is None or root is None:fail(w,'airborne',n,'force not present in exact world or sampled native root missing');bad=True;continue
     try:v=field(real,root,F[n]['t'],force['response_gain'])
     except (ValueError,KeyError,TypeError,ZeroDivisionError) as e:fail(w,'airborne',n,str(e));bad=True;continue
     if not np.all(np.isfinite(v)) or np.linalg.norm(v)<1e-6:fail(w,'airborne',n,'known force has zero/nonfinite acceleration');bad=True;continue
     expected=v+np.array([0.,-gravity,0.])
    else:expected=np.array([0.,-gravity,0.])
    if acc is None:continue
    # Airborne is a declared phase, not inferred from lack of contact.
    # Its measurable native foot proxy must clear every relevant known support
    # surface at internal samples; proximity alone never certifies a contact.
    for foot in ('Lankle','Rankle'):
     z=F[n]['J'].get(w,{}).get(foot)
     if not vec(z):fail(w,'airborne',n,'native foot proxy missing for airborne check');bad=True;continue
     py=z[1]-.04*H[w]
     for surf in surfaces.values():
      box=surf['foot'];plane=surf.get('base',0)+surf['h']
      if box[0]<=z[0]<=box[2] and box[1]<=z[2]<=box[3] and -0.08<=py-plane<=SURFACE_TOL:
       fail(w,'airborne',n,'declared airborne phase has native foot proxy on known support plane');bad=True
    evidence+=1
    if np.linalg.norm(acc-expected)>ACCEL_TOL:fail(w,'airborne',n,'native root acceleration inconsistent with gravity/declared nonzero field');bad=True
   if not evidence:
    for n in rr:review(w,'airborne',n,'insufficient native trajectory samples to verify physical airborne phase')
   elif not bad:
    for n in rr:
     passed(w,'airborne',n,'native root acceleration compatible with declared gravity/field phase')
     if mode=='force-driven':review(w,'airborne',n,'actor response gain hypothesis; actual force/load unverified')
   for n in rr:air_ok[w,n]=not bad and bool(evidence)
  # Evaluate declared ground/attachment geometry; no discovery of hidden support.
  prevpoints={}
  for n in ns:
   g={w:set() for w in actors};anchored={w for w in actors if air_ok.get((w,n),False)};unresolved=set()
   for w in actors:
    st=states[w,n]
    if st['mode']=='unknown':review(w,'support',n,'support state/hidden contacts unbound; no support inferred');unresolved.add(w)
    if st['mode'] in ('ballistic','force-driven') and not air_ok.get((w,n),False):unresolved.add(w)
   for c in contacts.values():
    if not c['frames'][0]<=n<c['frames'][1]:continue
    w=c['actor'];i=c['id'];J=F[n]['J'];p=J.get(w,{}).get(c['feature'])
    if not vec(p):fail(w,i,n,'declared contact joint missing from native bake');continue
    p=np.array(p)+np.array(c['offset_m'])
    if c['target_kind']=='unresolved-surface':review(w,i,n,'proposed support surface not bound to actual world; no load/contact proof');unresolved.add(w);continue
    if c['target_kind']=='actor':
     z=J.get(c['target_id'],{}).get(c['target_feature'])
     if not vec(z):fail(w,i,n,'attachment target joint missing');continue
     dist=float(np.linalg.norm(p-(np.array(z)+np.array(c['target_offset_m']))));metrics[i]['attachment_max_error_m']=max(metrics[i]['attachment_max_error_m'],dist)
     if dist>ATTACH_TOL:fail(w,i,n,'declared attachment endpoints separated beyond tolerance');continue
     g[w].add(c['target_id']);passed(w,i,n,'attachment proxy endpoints coincide; no load proof')
     continue
    s=surfaces[c['target_id']];plane=s.get('base',0)+s['h'];box=s['foot']
    dist=abs(float(p[1])-plane);metrics[i]['surface_max_error_m']=max(metrics[i]['surface_max_error_m'],dist)
    if dist>SURFACE_TOL or not(box[0]-.02<=p[0]<=box[2]+.02 and box[1]-.02<=p[2]<=box[3]+.02):fail(w,i,n,'declared support proxy off-plane or outside surface footprint');continue
    if c['mode']=='planted' and i in prevpoints:
     oldn,old=prevpoints[i]
     if oldn==n-1:
      drift=float(np.linalg.norm((p-old)[[0,2]]));metrics[i]['max_planted_drift_m']=max(metrics[i]['max_planted_drift_m'],drift)
      if drift>DRIFT_TOL:fail(w,i,n,'planted proxy slides beyond tolerance');continue
    prevpoints[i]=(n,p)
    anchored.add(w);passed(w,i,n,'declared ground proxy on known support surface')
    if c['mode']=='sliding':review(w,i,n,'declared slide still needs friction/force verification')
   # Propagate contact chains only to known ground / verified external force.
   reachable=set(anchored);maybe=set(unresolved)
   for _ in actors:
    reachable|={w for w,targets in g.items() if targets&reachable}
    maybe|={w for w,targets in g.items() if targets&maybe}
   def has_cycle(start):
    active=set();seen=set()
    def visit(i):
     if i in active:return True
     if i in seen:return False
     seen.add(i);active.add(i);v=any(visit(j) for j in g[i]);active.remove(i);return v
    return visit(start)
   for w in actors:
    mode=states[w,n]['mode']
    if mode=='supported':
     if w in reachable:passed(w,'support chain',n,'declared support chain reaches known surface or verified air phase')
     elif has_cycle(w):fail(w,'support chain',n,'cyclic attachment without verified ground or nonzero force anchor')
     elif w in maybe:review(w,'support chain',n,'support chain terminates at unresolved actor/surface or unverifiable air phase')
     else:fail(w,'support chain',n,'unsupported actor or ungrounded cyclic attachment chain')
    if mode=='unknown' and n>a:
     p=body_root(w,n);q=body_root(w,n-1)
     if p is not None and q is not None and np.linalg.norm(p-q)<.001:review(w,'static hold',n,'static native root with no declared known support; blocked for review')
 except (ValueError,KeyError,TypeError,IndexError,AttributeError) as e:fail('contract','scope/schema',scope[0],str(e)[:240])
 F=[]
 for (rule,v,w,k,why),frames in sorted(hits.items()):
  F.append(dict(rule=rule,verdict=v,actor=w,subject=k,frame_ranges=ranges(frames),expected='declared native support and cut continuity; no hidden contact inferred',observed=why))
 v='FAIL' if any(x['verdict']=='FAIL' for x in F) else 'NEEDS REVIEW' if any(x['verdict']=='NEEDS REVIEW' for x in F) else 'PASS'
 return dict(format=RULES,bake_sha256=bake_sha,world_sha256=world_sha,plan_sha256=digest(P),scope=scope,verdict=v,findings=F,metrics=dict(metrics),physical_load_certified=False,production_ready=False)
def main(argv=None):
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('bake');p.add_argument('plan');p.add_argument('--world');p.add_argument('--out',required=True);a=p.parse_args(argv)
 load=lambda f:json.loads(Path(f).read_text())
 try:r=validate(load(a.bake),load(a.plan),sha(a.bake),load(a.world) if a.world else None,sha(a.world) if a.world else None)
 except (ValueError,OSError) as e:r=dict(format=RULES,verdict='FAIL',finding=str(e),production_ready=False)
 o=Path(a.out);o.write_text(json.dumps(r,indent=2)+'\n');print(r['verdict'],len(r.get('findings',[])));return {'PASS':0,'NEEDS REVIEW':3,'FAIL':1}[r['verdict']]
if __name__=='__main__':sys.exit(main())
