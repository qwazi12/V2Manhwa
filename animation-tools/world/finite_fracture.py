"""Source-timed passive finite material breakup, numerical author candidate only.

No fracture mechanics, force, debris generation, arbitrary shard count or
native adoption. Explicit original convex material partitions and bounded
support-plane translations; exact material volume conservation and persistent
parent/fragment lifetime. Restricted to stationary supported non-weapon set
material; any additional physical interaction remains held.
"""
import math,itertools,copy
from pathlib import Path
import numpy as np
from world import aperture_work as A,source_state_effects as SSE,source_proof as SP,background_plan as B
from gates import articulated_collision as AC
from motion import stage as ST,worker as W,rectangular_props as RP
from finish import production_cels as PC,production_cel_worker as CW
from grey3d.motion3_clock import MotionClock,rational,exact_index
from plan import schema as PS
from studio import role_output as RO
KIND='finite-fracture-candidate';RULES=KIND+'-1';WORKER='world/finite_fracture.py';AUTHOR='finite-fracture-authoring-1'
ROLES=('story-source','story-reading','plan-2','metric-layout','data')
need=PC.need;wait=PC.wait;EPS=1e-8;MAX_PIECES=32;MAX_VERTS=128;MAX_TICKS=30000;MAX_BYTES=48*1024*1024

def poly_mesh(rows):
    v=[];by={};faces=[]
    for row in rows:
        B.polygon(row,'exact convex material face');f=[]
        for p in row:
            k=tuple(p)
            if k not in by:by[k]=len(v);v.append(list(p))
            f.append(by[k])
        faces.append(f)
    need(len(v)<=MAX_VERTS,'finite fracture vertex budget');m=AC.mesh(v,faces)
    return v,faces,m

def parent_mesh(t):
    # Exact existing native stationary supported box/prism geometry convention.
    sh=t['shape'];kind=sh['kind']
    if RP.rectangular(sh):rows=[p for _,p in RP.faces(t['id'],sh)]
    else:
        need(kind in ('box','prism'),'unsupported finite rigid parent metric shape')
        m=4 if kind=='box' else sh['sides'];h=sh['size'][1] if kind=='box' else sh['height'];r=math.hypot(sh['size'][0],sh['size'][2])/2 if kind=='box' else sh['radius']
        need(type(m) is int and 4<=m<=12 and all(A.finite(x) and x>0 for x in (r,h)),'invalid finite parent prism')
        def v(j,y):
            a=2*math.pi*(j+.5)/m;return [r*math.cos(a),y,r*math.sin(a)]
        rows=[[v(j-1,0),v(j-1,h),v(j,h),v(j,0)] for j in range(m)]+[[v(j,h) for j in range(m)][::-1],[v(j,0) for j in range(m)]]
    # Same exact native local serialization precision (not a hull proxy).
    return poly_mesh([np.round(p,6).tolist() for p in rows])

def axes(a,b):
    x=np.concatenate([a['n'],b['n'],np.cross(a['e'][:,None,:],b['e'][None,:,:]).reshape(-1,3)])
    n=np.linalg.norm(x,axis=1);return x[n>1e-10]/n[n>1e-10,None]

def continuous_separation(a,b,da,db):
    """Constant rigid orientations, common scalar eased translation. A fixed
    separating axis with nonnegative signed gaps at both endpoints proves
    the complete interval including contact at the split, not sample-only."""
    X=axes(a,b);A0=a['v']@X.T;B0=b['v']@X.T
    lo=B0.min(0)-A0.max(0);hi=A0.min(0)-B0.max(0);d=(db-da)@X.T
    lower=np.minimum(lo,lo+d);upper=np.minimum(hi,hi-d)
    g=max(float(lower.max()),float(upper.max()))
    need(g>=-EPS,'fragment interiors overlap or continuous separation unproved')
    return g

def partition(parent,rows,*,root,floor,duration,limits):
    need(type(rows) is list and 2<=len(rows)<=MAX_PIECES,'explicit bounded original material piece roster required')
    seen=set();out=[];shapes=[]
    for p in rows:
        need(type(p) is dict and set(p)=={'id','vertices_local_m','faces','translation_local_m'} and PC.AD.ident(p['id']) and p['id'] not in seen,'duplicate/invalid persistent fragment id');seen.add(p['id'])
        v=p['vertices_local_m'];f=p['faces'];need(len(v)<=MAX_VERTS and len(f)<=MAX_VERTS,'fragment geometry budget')
        m=AC.mesh(v,f);vertices=m['v']
        # Every piece inside parent outward half spaces, no exterior fill.
        d=np.array([np.max(parent['v']@n) for n in parent['n']]);need(np.max(vertices@parent['n'].T-d)<=EPS,'fragment outside intact material envelope')
        # No unsupported floating or rolling pieces in this narrow support model.
        wait(abs(vertices[:,1].min())<=EPS and any(all(abs(vertices[j][1])<=EPS for j in face) for face in f),'fragment lacks actual finite bottom face; airborne/rolling model unsupported')
        move=A.vec(p['translation_local_m']);need(abs(move[1])<=EPS,'vertical fragment flight not supported')
        if duration<=0:need(np.linalg.norm(move)<=EPS,'motion after zero-duration source window')
        else:
            need(1.875*np.linalg.norm(move)/duration<=limits[0]+EPS and 6*np.linalg.norm(move)/duration**2<=limits[1]+EPS,'explicit fragment speed/acceleration envelope exceeded')
        for v0 in vertices:
            for end in (root+v0,root+v0+move):
                need(end[1]>=floor[0]-EPS and A.AIR.boundary_distance(np.array([end[0],floor[0],end[2]]),floor)>=-EPS,'fragment contour exceeds finite support; edge fall not built')
        shapes.append((m,move));out.append(dict(id=p['id'],vertices_local_m=v,faces=f,translation_local_m=move.tolist(),material_volume_m3=m['volume']))
    volume=sum(x['material_volume_m3'] for x in out)
    need(abs(volume-parent['volume'])<=max(1e-10,1e-8*parent['volume']),'fragment volume does not exactly partition intact material; gap/duplicate/unseen volume')
    gaps=[]
    for i,j in itertools.combinations(range(len(out)),2):
        a,da=shapes[i];b,db=shapes[j];gap=continuous_separation(a,b,da,db)
        gaps.append(dict(a=out[i]['id'],b=out[j]['id'],continuous_separation_lower_bound_m=gap))
    return out,gaps,volume

def work(src,reading,plan,layout,author):
    need(type(author) is dict and set(author)=={'format','authority','plan_semantic_sha256','targets'} and author['format']==AUTHOR and author['authority']=='AUTHOR_PASSIVE_MATERIAL_PARTITION_CANDIDATE' and author['plan_semantic_sha256']==plan['plan_sha256'],'foreign exact fracture author source')
    compiled=SSE.compile_obligations(src,plan,reading);need(compiled['source_reading_bound'] is True,'independent source reading missing')
    ops=[q for q in compiled['obligations'] if q['field']=='condition' and q['value']=='broken'];wait(ops,'no exact source break obligation')
    need(all(q['phase']=='transition' and q['event'] and not q['source']['ambiguous'] for q in ops),'initial/repeated or ambiguous broken state cannot invent onset')
    stage=ST.from_plan(plan,layout);C=MotionClock(stage['hz'],stage['samples_n']);per=exact_index(C.hz/rational(plan['timing']['hz'],positive=True),'source breakup native clock')
    need(C.terminal_i==plan['timing']['frames']*per and C.samples_n<=MAX_TICKS,'native breakup clock/scope mismatch')
    shots=stage['shots'];need([(s['id'],s['i']) for s in shots]==[(s['id'],[x*per for x in s['f']]) for s in plan['shots']],'exact source shot clock mismatch')
    things=A.idx(stage['things']);events=A.idx(plan['reader']['events']);docs={d['target']:d for d in author['targets']}
    need(len(docs)==len(author['targets'])==len(ops) and set(docs)=={q['entity'] for q in ops},'missing/duplicate/repeated exact fracture target')
    # No other geometry/prop contact model or force source is inferred.
    wait(len(things)==len(docs)==len(stage['objects'])==len(stage['surfaces'])==1,'additional set/prop collision families not built')
    view=PS.View(plan);results=[];ids=set(things)|{x['id'] for x in stage['objects']}|{x['id'] for x in stage['people']}|{x['id'] for x in stage['surfaces']}
    for q in ops:
        target=q['entity'];d=docs[target];t=things[target]
        need(set(d)=={'target','obligation','geometry_source','material','mass_model','separation_end_i','max_speed_mps','max_accel_mps2','pieces'} and d['obligation']==q['id'] and isinstance(d['geometry_source'],str) and len(d['geometry_source'].strip())>=12,'foreign exact fracture source geometry')
        need(t.get('material')==d['material'] and t.get('material_source') is not None,'explicit current parent material provenance required')
        # This is passive scenery/material, not a physical fracture weapon
        # model. Exact source prop identity, source condition and no other
        # motion or ownership transfer.
        e=events[q['event']];need(e['actor']==target and e['verb']=='break','foreign break actor/verb')
        wait(not any(x['id']!=q['action'] and (x['actor']==target or x.get('target')==target) and x['verb'] not in ('show','wait','look') for x in plan['actions']),'source has other prop action/contact; passive breakup unsupported')
        opening=plan['opening']['things'][target]
        need(opening['condition']=='whole' and opening.get('held_by') is None and opening.get('motion')=='still','intact stationary source parent required')
        for z in view.after.values():
            state=z['things'][target];wait(all(state.get(k)==opening.get(k) for k in ('held_by','motion','at')),'source parent moves/changes support or owner')
        need(view.after[q['action']]['things'][target]['condition']=='broken','source plan condition did not become broken')
        i=q['effect_frame']*per;end=d['separation_end_i']
        need(type(end) is int and 0<=i<=end<=q['plan_window'][1]*per<=C.terminal_i,'source break/effect and authored separation clock differs')
        limits=(d['max_speed_mps'],d['max_accel_mps2']);need(all(A.finite(x) and x>0 for x in limits),'explicit finite motion bounds required')
        world,f,support=A.root(stage,t);vertices,faces,parent=parent_mesh(t)
        pieces,gaps,volume=partition(parent,d['pieces'],root=world,floor=f,duration=float((end-i)/C.hz),limits=limits)
        need(not ids.intersection(x['id'] for x in pieces),'fragment ID aliases actual source entity');ids.update(x['id'] for x in pieces)
        need(d['mass_model'] in ('UNIFORM_AUTHOR_CANDIDATE','UNKNOWN'),'unsupported material mass model')
        total=t['mass']['value']
        for r in pieces:
            r['mass_kg']=None if d['mass_model']=='UNKNOWN' or total is None else total*r['material_volume_m3']/volume
            r['material']=d['material']
        rows=[]
        for tick in range(C.samples_n):
            if tick<i:rows.append(dict(i=tick,condition='whole',parent_present=True,fragments=[]));continue
            u=1. if end==i else min(1.,(tick-i)/(end-i));weight=10*u**3-15*u**4+6*u**5
            rows.append(dict(i=tick,condition='broken',parent_present=False,fragments=[dict(id=p['id'],p_m=(world+np.asarray(p['translation_local_m'])*weight).tolist(),q=[1,0,0,0]) for p in pieces]))
        need(all(rows[i]['fragments'][j]['p_m']==world.tolist() for j in range(len(pieces))),'parent/fragment birth pose mismatch')
        cuts=[dict(shot=s['id'],i=s['i'],entry_sha256=B.digest(rows[s['i'][0]]),exit_sha256=B.digest(rows[s['i'][1]])) for s in shots]
        action=next(x for x in plan['actions'] if x['id']==q['action'])
        results.append(dict(parent=target,source_obligation=q,event=e['id'],source_cause_action=action.get('because_of'),source_causal_relations=copy.deepcopy([x for x in plan['reader'].get('relations',[]) if q['event'] in (x.get('cause'),x.get('effect'))]),cause_physically_verified=False,effect_i=i,separation_end_i=end,root_world_m=world.tolist(),support=support,intact_geometry=dict(vertices_local_m=vertices,faces=faces,volume_m3=parent['volume']),pieces=pieces,fragment_volume_m3=volume,continuous_pair_bounds=gaps,samples=rows,cuts=cuts,replace_parent_at_effect_required=True))
    out=dict(format=RULES,source_sha256=src['sha256'],plan_sha256=plan['plan_sha256'],stage_candidate_sha256=B.digest(stage),clock=dict(hz=stage['hz'],samples_n=C.samples_n),breakups=results,source_obligations=compiled['obligations'],stage_unresolved=stage['unresolved'],authority='AUTHOR_PASSIVE_SUPPORTED_MATERIAL_PARTITION_KINEMATIC_DIAGNOSTIC_ONLY',native_adopted=False,physical_force_verified=False,visual_verified=False,production_release=False,holds=['no material fracture law, actual forces, fragment count, density or causation measured','actor collision/contact and external environmental interaction not proved','hidden interior art, lighting, native rigid parent replacement and independent visual proof held'])
    need(len(W.canon(out))<=MAX_BYTES,'finite fracture metadata resource budget');return out

def declaration(id):
    need(PC.AD.ident(id),'exact finite breakup output id');return dict(id=id,kind=KIND,path=RO.scoped(id,KIND+'.json'))

def derive(m,root,project,s,g):
    from gateset import Ctx
    from studio import native_gates as NG,source_normalization as SN
    live,c,rec=CW.selected_tree(m,root,project,s,g)
    need([rec[i][1]['kind'] for i in s]==list(ROLES) and all(rec[i][1]['kind']=='code' for i in g),'exact ordered source/reading/plan/layout/original author')
    si,ri,pi,li,ai=s;child=lambda i:Ctx(root,project,rec[i][0],m=live,id=i)
    wait(live.source_ok(),'current exact source grant required')
    PC.approved(c,live,[si,ri,*g])
    need({si,ri}<=set(PC.selected(rec[pi][1])) and pi in PC.selected(rec[li][1]),'foreign or guard-only source reading/layout')
    # Actual source plan can have an explicit unbuilt fracture action; do not
    # promote it or waive compiler findings. Existing numerical source and
    # metric layout gates still must accept their exact input contracts.
    for i,fn,rule in ((si,SN.source_gate,'SN-01'),(ri,SN.reading_gate,'SN-02'),(pi,NG.plan,'NAT-PLAN'),(li,NG.layout,'NAT-LAYOUT')):
        rows=fn(child(i));wait(any(r['rule']==rule and r['verdict']=='PASS' for r in rows) and not any(r['verdict']=='FAIL' for r in rows),'actual independent source/plan/layout replay unavailable '+rule)
    z=rec[ai][1];roots={x['id']:x for x in live.d['source']['scope']['inputs']}
    need(ai in roots and not PC.selected(z) and not PC.guarded(z) and all(roots[ai][k]==z[k] for k in ('sha256','fp','version')),'explicit author partition must be original owner source-grant root')
    src,r,p,l,a=[SP.CEL.read(rec[i][0]) for i in s];L=NG.layout_data(c,l,p,rec[pi][0]);d=work(src,r,p,L,a)
    now,_,fresh=CW.selected_tree(live,root,project,s,g);need(fresh==rec and now.source_ok() and now.d['source']==live.d['source'],'fracture input/source changed')
    return dict(d,selected=[PC.pin(rec[i][1]) for i in s])

def stage_declared(c,a):
    st=[s for s in c.project.get('stages',[]) if a['id'] in {o['id'] for o in s.get('makes',[])}]
    need(len(st)==1 and st[0].get('diagnostic') is True and st[0].get('run')==['{py}',WORKER,KIND] and st[0].get('makes')==[declaration(a['id'])],'exact diagnostic finite breakup stage');return st[0]

def stage_metadata(m,root,project,s,g,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'wrong exact fracture metadata mode')
    if code_only:
        need(output is None,'code-only cannot write breakup candidate')
        return dict(format=RULES,mode=mode,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact fracture output')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g);st=stage_declared(c,declared);need(st['inputs']==s,'foreign ordered breakup role scope')
    d=derive(live,root,project,s,g);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now,_,fresh=CW.selected_tree(live,root,project,s,g);need(fresh==rec and now.source_ok() and now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'fracture source/candidate changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_release=False)

def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently replayed source break, finite material partition and persistent lifecycle; actual physics/visual proof separate',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='exact source break event and independently authored finite material geometry; numeric partition and native clock replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,rec,a,p=SP.assert_live(c,KIND);need(a.get('draft') is True,'fracture candidate only diagnostic')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong exact fracture selected scope')
        d=derive(m,c.root,c.project,s,g);need(PC.same(d,SP.CEL.read(p)),'fracture candidate differs from current independent source replay');SP.unchanged(c,m,rec)
        return [line('FINITE-FRACTURE-01','PASS','exact source-time passive material breakup, finite convex volume conservation and supported persistent fragment paths'),line('FINITE-FRACTURE-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,SP.Hold) as e:return [line('FINITE-FRACTURE-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('FINITE-FRACTURE-01','FAIL',e)]

REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[KIND,*ROLES],unit='artifact',tolerance='exact source break effect, original closed convex explicit piece partition, finite support and continuous separating axis',tolerance_source='independent source story and explicit author geometry/translation numerical envelope',department='world',severity='blocking',checker=WORKER+':gate',controls=['finite_fracture:test_two_source_breakups','finite_fracture:test_registered_breakups'],faults=['finite_fracture:test_partition_and_source_faults','finite_fracture:test_registered_breakups']) for i,p in [('FINITE-FRACTURE-01','exact source timed finite passive material breakup candidate'),('FINITE-FRACTURE-02','actual fracture law, forces, interaction and visual evidence remain held')]]
