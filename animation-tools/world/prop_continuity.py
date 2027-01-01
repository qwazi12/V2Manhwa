"""Independent cross-contract prop/world identity, support and native grip binding.
No camera visibility exemptions. Existing ACT/AIR kernels retain their own
responsibilities. No rigid-body force, swept collision or source truth inferred.
"""
import math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from world import actor_state as ACT, motion3_air as AIR, background_plan as B, background_gate as G,finite_prop_contact as FPC
from motion import stage as ST, rectangular_props as RP
from manifest import Manifest
from character import skeleton as SK
from plan import schema as PS
RULES='prop-continuity-6'; KIND='prop-continuity'; FORMAT=KIND+'-1'
# Numerical stage vertex rounding only, no universal physical tolerance.
EPS=2e-6
REGISTRY=[dict(id='PCW-0'+str(i),family='world',department='world',purpose=p,applies_to=a,
    checker='world/prop_continuity.py:gate',inputs=['motion','stage','plan-2','actor-state-tracks','air-tracks'],
    unit='sample',tolerance='exact roster/bindings; 2e-6 m native serialization rounding',tolerance_source='motion-3 stage/transform serialization',
    severity='blocking',controls=[c],faults=[f]) for i,p,a,c,f in [
        (1,'cross-contract persistent identities and finite stage geometry',['studio','environment','prop'],'prop_continuity:test_two_stories','prop_continuity:test_world_jump'),
        (2,'native grips link independent semantic ownership and rigid attachment',['prop','attachment'],'prop_continuity:test_grip','prop_continuity:test_false_grip'),
        (3,'rest contact and rigid nonintersection at native ticks; unknown swept and dynamic response withheld',['prop','support'],'prop_continuity:test_two_stories','prop_continuity:test_rest_float'),
        (4,'one physical identity across independent air and world namespaces',['prop','particles'],'prop_continuity:test_two_stories','prop_continuity:test_air_alias'),
        (5,'remaining physical/source uncertainty is explicit',['prop','material'],'prop_continuity:test_two_stories','prop_continuity:test_two_stories'),
        (6,'exact per-prop state and native cut/transition observation',['prop','attachment'],'prop_continuity:test_two_source_prop_cut_actual','prop_continuity:test_scoped_camera_cut'),
        (7,'source asset, physical and visible contact evidence unwaivable',['prop','material'],'prop_continuity:test_scoped_camera_cut','prop_continuity:test_scoped_camera_cut')]]
need=G.need

def same(a,b):return ACT.digest(a)==ACT.digest(b)
def ref(a):return {k:a[k] for k in ('id','kind','version','fp','sha256')}
def xyz(x):return np.array(ACT.vec(x,'world point'))
def transform(o,k):
    t=o['transforms'][0 if o['static'] else k]
    return B.rot(t['q']),xyz(t['p'])

def hull_shape(t,faces):
    """Validate actual local closed prism geometry against stage shape, not ID suffix."""
    sh=t['shape'];m=4 if sh['kind']=='box' else sh['sides']
    rect=RP.rectangular(sh)
    if rect:
        # Reconstruct from authored width/depth, independently of renderer /
        # solver surface generation. No circular radius or scalar apothem.
        w,h,d=sh['size'];corners=((w/2,d/2),(-w/2,d/2),(-w/2,-d/2),(w/2,-d/2))
        verts=np.array([[x,y,z] for y in (0,h) for x,z in corners])
    else:
        if sh['kind']=='box':
            w,h,d=sh['size'];r=math.hypot(w,d)/2
        else:r,h=sh['radius'],sh['height']
        verts=np.array([[r*math.cos(2*math.pi*(j+.5)/m),y,r*math.sin(2*math.pi*(j+.5)/m)] for y in (0,h) for j in range(m)])
    expected={frozenset(range(m)),frozenset(range(m,2*m))}
    expected|={frozenset((j,(j+1)%m,j+m,(j+1)%m+m)) for j in range(m)}
    got=set();polys=[]
    for f in faces:
        v,n=B.polygon(f['local'],f['id']);inds=[]
        for q in v:
            matches=np.flatnonzero(np.linalg.norm(verts-q,axis=1)<=EPS)
            need(len(matches)==1,'prop vertex differs from metric stage shape '+t['id']);inds.append(int(matches[0]))
        face=frozenset(inds);need(len(face)==len(inds) and face not in got,'duplicate/degenerate prop face')
        if rect:need(np.dot(v.mean(axis=0)-verts.mean(axis=0),n)>EPS,'rectangle face normal must point outward '+t['id'])
        got.add(face);polys.append((v,n))
    need(got==expected,'prop shell has missing/invented faces '+t['id'])
    return verts,polys

def wrist_frame(row,j):
    # The existing native skeleton topology and explicit local unit quaternions;
    # missing rotations are not replaced with identity.
    chain=[];need(j in SK.PARENT,'unsupported attachment joint')
    while j!='pelvis':
        chain.append(j);j=SK.PARENT[j]
    F=B.rot(row['root']['q'])
    for j in reversed(chain):
        need(j in row['local'],'missing native hand rotation')
        F=F@B.rot(row['local'][j])
    return F

def rigid_attachment_unchanged(old,new):
    return np.linalg.norm(new[0]-old[0])<=2e-5 and np.max(abs(new[1]-old[1]))<=2e-5

def contact_roster(M,objects,surfaces,props,clock):
    C=ACT.ids(M.get('contacts'),'motion contacts')
    owners={p:[[] for _ in range(clock.samples_n)] for p in props}
    for cid,c in C.items():
        ends=[c.get('a'),c.get('b')];need(all(isinstance(x,dict) and ('actor' in x)!=('object' in x) for x in ends),'malformed contact endpoints')
        for o in ends:
            if 'object' in o:
                need(o['object'] in objects and o.get('surface') in surfaces and surfaces[o['surface']]['object']==o['object'],'contact names foreign object/surface')
        if c.get('mode')!='grip':continue
        for e,o in ((ends[0],ends[1]),(ends[1],ends[0])):
            if o.get('object') not in props or 'actor' not in e:continue
            part=e.get('part');need(part in ('Lhand','Rhand') and e.get('patch')==part[0]+'palm','prop grip must name exact hand/palm')
            tim=c.get('i',{});hold=tim.get('hold');a,b=ACT.span(clock,hold,'native grip hold')
            acq=tim.get('acquire');release=tim.get('release');approach=tim.get('approach')
            need({'acquire','release'}<=set(tim),'native grip lacks explicit acquisition/release bounds')
            need((acq is None and a==0) or (type(acq) is int and 0<=acq<=a),'native grip acquire contradicts hold')
            need((release is None and b==clock.terminal_i) or (type(release) is int and b<=release<=clock.terminal_i),'native grip release contradicts hold')
            need(approach is None or (acq is not None and type(approach) is int and 0<=approach<=acq),'native grip approach contradicts acquisition')
            for k in range(a,b+1):
                need(e['actor'] in M['samples'][k]['actors'],'grip owner absent')
                owners[o['object']][k].append((e['actor'],part[0],cid))
    return owners

def support(vertices,static_surfaces):
    """Conservative full base containment: unknown edge/partial support remains review."""
    supporting=[];penetrates=[]
    for sid,(poly,n) in static_surfaces.items():
        if n[1]<.999999:continue
        heights=(vertices-poly[0])@n
        inside=np.array([B.inside(poly,n,v-z*n) for v,z in zip(vertices,heights)])
        if FPC.crosses(vertices,poly,n,EPS):penetrates.append(sid)
        bottom=abs(heights)<=EPS
        if bottom.sum()>=3 and np.all(heights>=-EPS) and np.all(inside[bottom]):
            supporting.append(sid)
    return supporting,penetrates

def overlap(A,Af,Bv,Bf):
    # SAT for two closed convex native prisms; exact sample interior only.
    if np.any(A.max(axis=0)<=Bv.min(axis=0)+EPS) or np.any(Bv.max(axis=0)<=A.min(axis=0)+EPS):return False
    an=[n for _,n in Af];bn=[n for _,n in Bf]
    ae=[e for v,_ in Af for e in np.roll(v,-1,axis=0)-v]
    be=[e for v,_ in Bf for e in np.roll(v,-1,axis=0)-v]
    for a in an+bn+[np.cross(a,b) for a in ae for b in be]:
        l=np.linalg.norm(a)
        if l<=EPS:continue
        q=A@(a/l);r=Bv@(a/l)
        if min(q.max(),r.max())-max(q.min(),r.min())<=EPS:return False
    return True

def analyze(P,S,M,AP,AT,AR,AS,AA,V=None,CAM=None):
    clock=ACT.MotionClock.from_motion(M);n=clock.samples_n
    need((ST.clock(S).hz,ST.clock(S).samples_n)==(clock.hz,clock.samples_n) and not ST.problems(S),'invalid stage/native clock')
    need(P.get('plan_sha256')==PS.sha({k:v for k,v in P.items() if k!='plan_sha256'}),'plan semantic seal changed')
    need(S.get('source',{}).get('plan_sha256')==P.get('plan_sha256') and M.get('parents',{}).get('stage')==ACT.digest(S),'stale semantic story/stage/motion lineage')
    props=ACT.ids(S['things'],'stage props');world=ACT.ids(S['objects'],'stage world')
    cast=ACT.ids(S['people'],'stage actors');objs=ACT.ids(M['objects'],'motion objects');surfs=ACT.ids(M['surfaces'],'motion surfaces')
    from world import source_fixed_support as SFS
    support_roles=SFS.derive(P,S)
    need(set(props)==set(support_roles['movable'])==set(ACT.ids(AP['props'],'actor-plan props')),'story/stage/actor moving prop roster differs')
    need(set(cast)==set(ACT.ids(P['characters'],'story cast'))==set(ACT.ids(AP['cast'],'actor-plan cast')),'story/stage/actor identity differs')
    need(set(world)==set(AP['world_object_ids']) and set(objs)==set(world)|set(props) and not (set(objs)&set(cast)),'world object roster/identity collision')
    cuts=[x['i'][0] for x in S['shots']];need(AP['cuts']==cuts,'stage cut roster differs')
    from grey3d.motion3_clock import rational,exact_index
    per=exact_index(clock.hz/rational(P['timing']['hz'],positive=True),'native ticks per plan frame')
    need(P['timing']['frames']*per==clock.terminal_i and [(q['id'],q['i']) for q in S['shots']]==[(q['id'],[x*per for x in q['f']]) for q in P['shots']],'semantic shot clock differs')
    view=PS.View(P);semantic=[];at=0;current=P['opening']
    for k in range(n):
        while at<len(view.order) and P['timing']['actions'][view.order[at]]['effect']*per<=k:
            current=view.after[view.order[at]];at+=1
        semantic.append(current)
    conflicts=SFS.owner_conflicts(P,M,support_roles,semantic,clock)
    need(not conflicts,'native exact source grip/support lifecycle differs; no invisible source support or transfer substitution '+str(conflicts[:2]))
    af=ACT.check(M,AP,AT,V);need(not any(x['verdict']=='FAIL' for x in af),'actor-state kernel failure: '+str(next((x['observed'] for x in af if x['verdict']=='FAIL'),'')))
    need(any(x['rule']=='ACT-00' and x['verdict']=='PASS' for x in af),'actor state replay unavailable')
    airm=ACT.ids(AS['entities'],'air spec');airr=ACT.ids(AR['entities'],'air roster');airtracks=ACT.ids(AA['tracks'],'air tracks')
    need(set(airm)==set(airr)==set(airtracks),'air entity omitted/duplicated')
    for eid,r in airr.items():
        need(all(r.get(k)==airm[eid].get(k) for k in ('kind','mode','anchor')),'air identity or anchor mismatch')
        need(eid not in cast,'air entity aliases actor identity')
        if eid in objs:
            # A secondary track cannot become another independent trajectory for
            # the same physical object. Exact rigid static alias only.
            need(airm[eid]['mode']=='rigid' and objs[eid]['static'] and np.linalg.norm(xyz(airm[eid]['position_m'])-transform(objs[eid],0)[1])<=EPS,'air/world competing trajectory '+eid)
    aq=AIR.check(M,AS,AA);need(not any(x['verdict']=='FAIL' for x in aq),'air kernel failure')
    need({x['entity'] for x in aq if x['rule']=='AIR3-03' and x['verdict']=='PASS'}==set(airm),'air replay incomplete')
    state=ACT.ids(AT['props'],'state props')
    fixed={}
    for oid,o in world.items():
        m=objs[oid]
        need(m['static'] and len(m['transforms'])==1 and same(m['transforms'][0],{'p':o['p'],'q':o['q']}),'fixed world transform changed '+oid)
    # Exact source passive closed supports carry separately registered full
    # cuboid geometry. Do not treat their extra faces as foreign, or infer
    # closed material volume for a source counter represented only by its top.
    from motion import passive_support as PP
    SFS.verify_native_supports(S,M,support_roles)
    passive=PP.stage_record(S);extra=PP.extra_faces(S) if passive else []
    closed_fixed={}
    for f in [*S['surfaces'],*extra]:
        need(f['id'] in surfs and same(f,surfs[f['id']]),'stage surface/material changed '+f['id'])
        poly,norm=B.polygon(f['local'],f['id']);R,p=transform(objs[f['object']],0)
        fixed[f['id']]=(poly@R.T+p,R@norm)
        if f['object'] in passive:closed_fixed.setdefault(f['object'],[]).append(fixed[f['id']])
    closed_fixed={pid:(np.concatenate([v for v,_ in faces]),faces) for pid,faces in closed_fixed.items()}
    need(set(surfs)==set(fixed)|{k for k,v in surfs.items() if v['object'] in props},'extra world surface')
    need(set(M.get('things',{}))==set(props),'motion things mass roster mismatch')
    shapes={};rectangles=set()
    for pid,t in props.items():
        mass=t['mass']['value'];need(M['things'][pid]['mass_kg']==mass,'prop mass differs from stage')
        faces=[v for v in surfs.values() if v['object']==pid]
        need(all(x.get('material')==t.get('material','not stated') for x in faces),'prop material changed')
        shapes[pid]=hull_shape(t,faces)
        if RP.rectangular(t['shape']):
            RP.plan_passive(P,pid,t['shape'],held=tuple(x for x,q in P['opening']['things'].items() if q.get('held_by')),visual_only=ST.visual_only)
            RP.passive(S,t)
            obj=objs[pid];R,p=transform(obj,0)
            need(obj['static'] is True and len(obj['transforms'])==1 and np.max(abs(R-np.eye(3)))<=EPS,'passive rectangle changed static orientation/track '+pid)
            need(not M['things'][pid].get('events'),'passive rectangle has native handling events '+pid)
            for c in M.get('contacts',[]):
                need(not any(e.get('object')==pid for e in (c.get('a',{}),c.get('b',{}))),'passive rectangle has native contact '+pid)
            rectangles.add(pid)
    cr=contact_roster(M,objs,surfs,props,clock)
    # Opening inventory must agree with stage pose before any camera/cut.
    for pid,t in props.items():
        st=state[pid]['samples'][0]['state'];at=t['at']
        if 'surface' in at:
            need(st['mode']=='rest' and st['owner'] is None,'opening resting prop has wrong owner/mode')
            need(at['surface'] in fixed,'opening support missing')
            p=transform(objs[pid],0)[1];need(np.linalg.norm(p[[0,2]]-at['p'])<=EPS,'opening prop moved from stage position')
        else:
            need(st['mode']=='attached' and st['owner']==at['held_by'] and st['attachment']['joint'][0]==at['hand'],'opening grip differs from stage')
    summaries={pid:dict(ticks=n,attached=0,rest=0,free=0,unknown_support=0,shared_grip=0,rotation_review=0,
                        mass_known=props[pid]['mass']['value'] is not None,material_known=props[pid].get('material') not in (None,'not stated')) for pid in props}
    # Exact source anchors are observations of the plan, not approval of
    # metric mass, materials, an unseen attachment or physical contact.
    from world import prop_continuity_scope as PCS
    scope=PCS.Scope(P,S,M,AP,AT,props,objs,shapes,cr,clock,per,CAM,support_roles['fixed'])
    stable={};rest_anchors={}
    for k in range(n):
        boxes={}
        for pid,t in props.items():
            s=state[pid]['samples'][k]['state'];mode=s['mode'];owner=s['owner'];out=summaries[pid];out[mode]+=1
            want=semantic[k]['things'][pid];wowner=want.get('held_by')
            if isinstance(wowner,(list,tuple)):wowner=wowner[0]
            wmode='attached' if wowner else 'rest' if want.get('motion')=='still' else 'free'
            need(owner==wowner and mode==wmode,'semantic plan vs actor prop state differs '+pid+' tick '+str(k))
            R,p=transform(objs[pid],k);v,F=shapes[pid]
            vertices=v@R.T+p;boxes[pid]=(vertices,[(q@R.T+p,R@normal) for q,normal in F])
            for oid,(wv,wf) in closed_fixed.items():
                need(not overlap(vertices,boxes[pid][1],wv,wf),'native closed fixed source support penetration '+pid+'/'+oid+' tick '+str(k))
            grips=cr[pid][k];sides=[(x,y) for x,y,_ in grips]
            need(len(sides)==len(set(sides)),'duplicate active hand grip '+pid)
            measured_support,penetrates=support(vertices,fixed)
            if pid in rectangles:
                need(mode=='rest' and owner is None and not grips,'passive rectangle has semantic/native handling '+pid)
                need(t['at']['surface'] in measured_support and not penetrates,'passive rectangle lacks complete finite named support '+pid)
            scope.observe(pid,k,s,grips,measured_support,penetrates)
            if mode!='rest':rest_anchors.pop(pid,None)
            if mode=='attached':
                j=s['attachment']['joint'];need(j in ('Lwrist','Rwrist','Lhand','Rhand'),'unsupported semantic grip joint')
                need((owner,j[0]) in sides,'semantic owner/side lacks actual native grip '+pid+' tick '+str(k))
                need(semantic[k]['people'][owner]['hands'].get(j[0]+'hand')==pid,'semantic hand side differs '+pid)
                if len(sides)>1:
                    for other,side in sides:
                        if semantic[k]['people'][other]['hands'].get(side+'hand')==pid:continue
                        # Transfer overlap needs an exact existing authored give/take action.
                        possible=any(a.get('target')==pid and a.get('verb') in ('give','take') and other in (a.get('actor'),a.get('recipient')) and
                            P['timing']['actions'][a['id']]['f'][0]*per<=k<=P['timing']['actions'][a['id']]['f'][1]*per for a in P['actions'])
                        need(possible,'unexplained competing grip '+pid)
                    out['shared_grip']+=1
                row=M['samples'][k]['actors'][owner];WF=wrist_frame(row,j[0]+'wrist')
                local=(WF.T@(p-xyz(row['joints'][j[0]+'wrist'])), WF.T@R)
                key=(owner,j[0])
                if stable.get(pid) and stable[pid][0]==key:
                    old=stable[pid][1];need(rigid_attachment_unchanged(old,local),'prop slips/rotates relative to native wrist '+pid+' tick '+str(k))
                else:stable[pid]=(key,local)
            else:
                need(not grips,'attached native grip while semantic prop is '+mode+' '+pid+' tick '+str(k));stable.pop(pid,None)
                if mode=='rest':
                    need(owner is None,'rest prop has contradictory owner')
                    # Exact metric support is static in this scoped model.
                    # One source-consecutive rest anchor survives cuts and
                    # state/provenance partition changes; no drift budget per tick.
                    if pid not in rest_anchors:rest_anchors[pid]=(R.copy(),p.copy(),k)
                    R0,p0,k0=rest_anchors[pid]
                    need(np.linalg.norm(p-p0)<=EPS and np.max(abs(R-R0))<=EPS,'resting prop cumulative pose drift across continuous rest '+pid+' ticks '+str(k0)+'..'+str(k))
                    if k and state[pid]['samples'][k-1]['state']['mode']=='rest':
                        R0,p0=transform(objs[pid],k-1)
                        need(np.linalg.norm(p-p0)<=EPS and np.max(abs(R-R0))<=EPS,'resting prop jumps/rotates '+pid+' tick '+str(k))
                    supporting=measured_support
                    location=want.get('at');named=support_roles['fixed'].get(location,{}).get('surface',location if location in fixed else None)
                    if named is not None and named not in measured_support:scope.hold(pid,k,k,'exact source named rest support lacks complete finite base containment; other support cannot substitute '+named)
                    if k==0:
                        sid=t['at']['surface'];poly,normal=fixed[sid]
                        heights=(vertices-poly[0])@normal
                        need(np.min(abs(heights))<=EPS,'opening prop floats above named finite support '+pid)
                    need(not penetrates,'prop penetrates finite support '+pid+' tick '+str(k))
                    if not supporting:out['unknown_support']+=1
                else:
                    out['rotation_review']+=1 # free angular inertia/impact/swept dynamics not supplied
        for i,(pid,(v,F)) in enumerate(boxes.items()):
            for qid,(q,Q) in list(boxes.items())[i+1:]:
                need(not overlap(v,F,q,Q),'native convex prop penetration '+pid+'/'+qid+' tick '+str(k))
    return dict(format=FORMAT,version=RULES,samples_n=n,cuts=cuts,objects=sorted(world),props=summaries,
        scope=scope.finalize(),fixed_source_supports=support_roles['fixed'],air_entities=sorted(airm),unknown_world_geometry=sorted(oid for oid in world if not any(x['object']==oid for x in surfs.values())),source_truth=False,production_eligible=False,
        limitations='native sample convex prop/support geometry and exact ownership only; no swept collision, force, hidden shape, shared grip load or free-motion physics proof')

def derive(c):
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);records=G.closure(m,c.id,G.declared_paths(c));a=records[c.id][1]
    need(a['kind']==KIND and a.get('draft') is True and records[c.id][0]==Path(c.file).resolve(),'wrong native continuity record')
    need(all(c.m.d['artifacts'].get(j)==b for j,(_,b) in records.items()),'stale manifest snapshot')
    def one(kinds,fmt,optional=False):
        ll=[j for kk in kinds for j in G.direct(a,records,kk)]
        if optional and not ll:return None,None
        need(len(ll)==1,'exact one '+str(kinds));j=ll[0];x=B.read(records[j][0]);need(x['format']==fmt,'wrong '+fmt);return j,x
    PI,P=one(('plan-2','story-plan','plan'),'plan-2')
    SI,S=one(('stage','motion-stage'),'stage-1');MI,M=one(('motion',),'motion-3')
    AI,AP=one(('actor-state-plan',),ACT.INPUT);TI,AT=one(('actor-state-tracks',),ACT.OUTPUT)
    RI,AR=one(('air-roster',),'air-roster-1');EI,AS=one(('air-spec',),AIR.INPUT);WI,AA=one(('air-tracks',),AIR.OUTPUT)
    VI,V=one(('actor-visibility',),ACT.VIS,True)
    CI,CAM=one(('camera',),'camera-1',True)
    for j,parents in [(SI,[PI]),(MI,[SI]),(AI,[PI,SI]),(TI,[PI,SI,MI,AI]+([VI] if VI else [])),(RI,[SI]),(EI,[RI]),(WI,[MI,SI,RI,EI])]:
        need(set(parents)<=set(m._upstream(j)),'wrong registered ancestry '+j)
    if CI:need({PI,SI,MI}<=set(m._upstream(CI)),'wrong registered camera/plan/native ancestry')
    out=analyze(P,S,M,AP,AT,AR,AS,AA,V,CAM)
    need(a.get('shot') in (None,'all') and a.get('frames') in (None,[0,out['samples_n']-1]),'wrong native scope')
    out['parents']={j:ref(records[j][1]) for j in (PI,SI,MI,AI,TI,RI,EI,WI,VI,CI) if j}
    need(G.closure(Manifest(m.path,project=m.project,trust=m.trust),c.id,G.declared_paths(c))==records,'current lineage changed')
    return out

def line(c,rule,verdict,why,units):
    a=c.m.d['artifacts'].get(c.id,{})
    return dict(rule=rule,verdict=verdict,entity=c.id,unit='sample',shot=a.get('shot') or 'all',frames=a.get('frames'),
        observed=why,expected='exact independent stage/actor/air world through full native clock',units=units if verdict=='PASS' else [],missing=units if verdict!='PASS' else [],
        evidence=dict(kind='declared' if verdict=='NEEDS REVIEW' else 'measured',source='native stage geometry and replayed cross-contract state',checker='world/prop_continuity.py',checker_version=RULES,artifact=c.id,version=a.get('version'),fingerprint=a.get('fp'),sha256=a.get('sha256')))
def gate(c):
    try:
        o=derive(c);need(same(o,B.read(c.file)),'continuity receipt differs from exact replay')
    except (Exception,SystemExit) as e:return [line(c,'PCW-01','FAIL',str(e)[:250],[c.id])]
    span=[[0,o['samples_n']]]
    result=[line(c,'PCW-01','PASS','exact fixed stage geometry, world/prop identities and all native ticks through cuts',span),
            line(c,'PCW-02','PASS' if o['props'] else 'NEEDS REVIEW','semantic owner/side agrees with native grip and persistent relative attachment, or no prop scope to credit',span),
            line(c,'PCW-03','NEEDS REVIEW' if o['unknown_world_geometry'] or any(x['unknown_support'] or x['free'] for x in o['props'].values()) else 'PASS','native finite support and sampled convex prop nonpenetration; unresolved support/free motion withheld',span),
            line(c,'PCW-04','PASS' if o['air_entities'] else 'NEEDS REVIEW','independent secondary identity and air replay, no competing physical object paths',span),
            line(c,'PCW-05','NEEDS REVIEW','unwaivable source/material/force/swept collision and actual visual/contact truth remain unproved',span)]
    for pid,q in sorted(o['scope']['props'].items()):
        r=line(c,'PCW-06','PASS','exact per-prop native state/support/attachment roster and transition/cut scope',span);r['entity']=pid;result.append(r)
        for h in q['holds']:
            r=line(c,'PCW-07','NEEDS REVIEW',h['reason'],[[h['i'][0],h['i'][1]+1]]);r['entity']=pid;r['native_scope']=h['i'];result.append(r)
    if not o['scope']['camera_measured']:
        result.append(line(c,'PCW-07','NEEDS REVIEW','missing exact camera parent; native continuity is not visible continuity',span))
    return result

for _r in REGISTRY:
    if _r['id']=='PCW-03':
        _r['controls'].append('prop_rest_anchor:test_actual_two_source_cut_rest_pose');_r['faults'].append('prop_rest_anchor:test_actual_two_source_cut_rest_pose')

for _r in REGISTRY:
    if _r['id']=='PCW-03':
        _r['controls']+=['finite_prop_contact:test_two_actual_source_native_geometry','finite_prop_contact:test_two_actual_declared_carry_shape_crossings','finite_prop_contact:test_tilted_corner_projection_is_not_plane_contact'];_r['faults']+=['finite_prop_contact:test_two_actual_source_native_geometry','finite_prop_contact:test_two_actual_declared_carry_shape_crossings','finite_prop_contact:test_tilted_corner_projection_is_not_plane_contact']

for _r in REGISTRY:
    if _r['id']=='PCW-06':
        _r['controls'].append('source_held_support:test_actual_two_native_carry_source_support');_r['faults']+=['source_held_support:test_actual_two_native_carry_source_support','source_held_support:test_stationary_and_ordered_turn_role']
