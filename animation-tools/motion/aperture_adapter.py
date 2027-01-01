"""Disjoint diagnostic bridge into actual generic native body solver.

Preserves the full source stage and unfinished actor aperture obligations.
Runs the native body solver only for the already-supported requests, never
labels omitted reaching/opening/closing as idle or fulfilled. The closed
rigid aperture placeholder is replaced once by reviewed native housing and
leaf geometry only after conservative actor/set/prop clearance. No canonical
motion output, physical contact or force approval, or visual claim.
"""
import copy,math
from pathlib import Path
import numpy as np
from world import native_aperture as N,source_proof as SP
from finish import production_cels as PC,production_cel_worker as CW,layerplan as LP
from motion import stage as ST,worker as W,solve as SOLVE
from studio import role_output as RO
from gates import motion_camera as CAM
KIND='aperture-motion-candidate';RULES=KIND+'-1';WORKER='motion/aperture_adapter.py';PATH=KIND+'.json'
need=PC.need;wait=PC.wait;EPS=1e-7;MAX_BYTES=64*1024*1024
def declaration(i):
    need(PC.AD.ident(i),'exact aperture motion candidate declaration')
    return dict(id=i,kind=KIND,path=PATH)
def verify_state_geometry(state):
    """Independent per-tick native transform versus authored leaf vertices
    and persistent cut references. Registered authority replay still mandatory."""
    O=N.A.idx(state['objects']);S=N.A.idx(state['surfaces']);seen=set()
    for r in state['logical_states']:
        h,l=r['housing_id'],r['leaf_id'];need(h in O and l in O and h!=l and not ({h,l}&seen),'duplicate or missing articulated object');seen|={h,l}
        need(O[h]['static'] is True and len(O[h]['transforms'])==1 and O[l]['static'] is False and len(O[l]['transforms'])==state['samples_n'],'native housing/leaf transform clock')
        V=np.unique(np.asarray([x for q in S.values() if q['object']==l for x in q['local']],float),axis=0)
        need(V.shape==(8,3) and len(r['samples'])==state['samples_n'],'exact finite leaf vertex/native sample roster')
        for i,(row,t) in enumerate(zip(r['samples'],O[l]['transforms'])):
            v=V@CAM.rot(t['q']).T+np.asarray(t['p'])
            need(row['i']==i and np.max(abs(v-np.asarray(row['leaf_vertices_world_m'])))<=EPS,'leaf native transform reset or differs from independent vertex samples')
        for cut in r['cuts']:
            a,b=cut['i'];need(0<=a<b<state['samples_n'] and cut['entry_angle_deg']==r['samples'][a]['angle_deg'] and cut['exit_angle_deg']==r['samples'][b]['angle_deg'],'state reset or stale camera cut scope')
    need(seen==set(O) and all(r['object'] in O for r in S.values()),'foreign articulated object/surface role')
def body_stage(plan,layout,state,statepin):
    """Full stage immutable. Partial solver view explicitly excludes only
    source aperture actions and their exact inferred connecting reaches."""
    full=ST.from_plan(plan,layout)
    need(N.digest(full)==state['stage_candidate_sha256'] and full['source']['plan_sha256']==plan['plan_sha256'],'foreign or stale exact source stage')
    need(statepin['kind']==N.KIND and statepin['sha256']==W.sha(W.canon(state)+b'\n'),'wrong exact native aperture state pin')
    verify_state_geometry(state)
    C=ST.clock(full);need(C.samples_n==state['samples_n'] and N.A.rational(full['hz'])==N.A.rational(state['hz']),'foreign native state clock')
    targets=set(state['replaces_rigid_prop_ids']);need(targets and targets=={q['source_target'] for q in state['logical_states']},'foreign native aperture target roster')
    A=N.A.idx(plan['actions']);byevent={a['event']:a for a in A.values() if a['role']=='told'}
    source={}
    for r in state['logical_states']:
        for e in r['events']:
            q=byevent.get(e['event']);need(q is not None and q['target']==r['source_target'] and q['actor']==e['actor'] and q['verb'] in ('open','close') and q['id'] not in source,'foreign actual source aperture action')
            source[q['id']]=q
    need(set(source)=={q['id'] for q in A.values() if q['verb'] in ('open','close')},'missed source aperture action')
    connecting={}
    for q in source.values():
        for r in q['relations']:
            a=A.get(r['to'])
            if a and a['verb']=='reach' and a['role']=='connecting' and a['target']==q['target'] and a['actor']==q['actor'] and r['type']=='after':
                need(a['id'] not in connecting,'reused/ambiguous inferred aperture reach')
                connecting[a['id']]=a
    omitted={**source,**connecting}
    for a in A.values():
        if a['id'] in omitted:continue
        if a.get('target') in targets:
            wait(a['verb'] in ('wait','breathe','look','notice','nod'),'unsupported independent source action/grip on articulated aperture')
        wait(a['actor'] not in targets,'source housing has additional movement action')
    exact_fields={f'requests.{i}.verb' for i in source}
    got={r['field']:r for r in full['unresolved']};need(len(got)==len(full['unresolved']),'duplicate unresolved source stage field')
    wait(set(got)==exact_fields and all(got[f'requests.{i}.verb']['why']==f"no movement is built for the plan verb {a['verb']!r}" for i,a in source.items()),'additional unsupported stage or changed aperture action; partial body solve refused')
    # No old source prop gets held or used as support/hand target.
    things=N.A.idx(full['things']);need(targets<=set(things),'source rigid aperture placeholder absent')
    wait(all('held_by' not in things[t]['at'] for t in targets),'held housing unsupported')
    partial=copy.deepcopy(full);partial['unresolved']=[]
    partial['requests']=[q for q in partial['requests'] if q['id'] not in omitted]
    need({q['id'] for q in full['requests'] if q['id'] in omitted}==set(connecting),'unexpected actor execution of unsupported aperture source action')
    for q in partial['requests']:
        t=q.get('target') or {}
        wait(t.get('thing') not in targets or q['verb'] in ('idle','look','notice','nod'),'actual actor grip/reach to aperture unsupported')
    wait(not ST.problems(partial),'remaining partial body stage is unsupported: '+str(ST.problems(partial))[:300])
    # The nested diagnostic stage binds reviewed state but retains all source
    # declarations and unresolved actions. Never registered as canonical stage.
    original=copy.deepcopy(full);original['aperture_state']=dict(state=statepin,source_stage_sha256=state['stage_candidate_sha256'])
    holds=[dict(id=i,action=a,source_window=plan['timing']['actions'][i]['f'],status='HOLD_ACTOR_APERTURE_CONTACT_AND_EXECUTION',original_stage_unresolved=got.get(f'requests.{i}.verb')) for i,a in omitted.items()]
    return original,partial,holds
def world_boxes(state):
    O=N.A.idx(state['objects']);out={}
    for o in O.values():
        polys=[q for q in state['surfaces'] if q['object']==o['id']]
        need(polys,'missing actual finite aperture geometry')
        v=np.asarray([x for p in polys for x in p['local']],float)
        if o['static']:
            t=o['transforms'][0];points=v@CAM.rot(t['q']).T+np.asarray(t['p']);lo,hi=points.min(axis=0),points.max(axis=0)
        else:
            # A verified source state already supplies exact continuous swept
            # clearance. Reconstruct independently across leaf angle range
            # from actual logical-state vertices and hinge transform at rest.
            r=next(z for z in state['logical_states'] if z['leaf_id']==o['id']);samples=r['samples'];need(len(samples)==state['samples_n'],'missing articulated source ticks')
            # Conservative full rotation sphere bound around all vertex
            # trajectories would overblock legitimate lid scenes. Instead
            # reconstruct COM path by native source analytical geometry from
            # closed and maximum-angle samples using exact finite axis/pivot:
            # native state stores sampled vertices; per-segment Lipschitz
            # expansion covers intermediate continuous angle extrema.
            pts=np.asarray([z['leaf_vertices_world_m'] for z in samples]);need(pts.shape==(state['samples_n'],8,3) and np.isfinite(pts).all(),'invalid leaf geometry sample rows')
            # A chord sag bound for rotating vertices <= chord length/2;
            # monotonic native increments (<=180 deg total) and current
            # smoothstep interpolation. This is conservative about every
            # point on the minor circular arc, not a physical force proof.
            angles=np.asarray([z['angle_deg'] for z in samples],float);need(np.max(np.abs(np.diff(angles)))<=90,'angular interval too large for conservative chord sweep')
            pad=float(np.max(np.linalg.norm(np.diff(pts,axis=0),axis=2)))/2+EPS if len(pts)>1 else EPS
            lo,hi=pts.min(axis=(0,1))-pad,pts.max(axis=(0,1))+pad
        out[o['id']]=(lo,hi)
    return out
def box_overlap(a,b):
    return not N.separates(a[0],a[1],b[0],b[1])
def clearance(motion,state,rigs):
    """Actual native sample body capsule envelope + conservative adjacent
    endpoint sweep. Unknown actual costume/continuous collision still HOLD."""
    boxes=world_boxes(state);targets=set(state['replaces_rigid_prop_ids']);leaves={r['leaf_id'] for r in state['logical_states']}
    grouped={r['source_target']:{r['housing_id'],r['leaf_id']} for r in state['logical_states']}
    for i,a in enumerate(sorted(grouped)):
        for b in sorted(grouped)[:i]:
            wait(not any(box_overlap(boxes[x],boxes[y]) for x in grouped[a] for y in grouped[b]),'multiple aperture swept volumes overlap; coupled collision unsupported')
    need(len(motion['samples'])==state['samples_n'],'incomplete actual native body clock')
    for who,ref in motion['skeletons'].items():
        need(who in rigs and ref['sha256']==W.sha(rigs[who]),'foreign actual actor capsule rig bytes')
        sk=W.exact_json(rigs[who],who);parts=LP.parts_of(who,sk);need(parts and len(parts)==len(sk['parts']),'incomplete actual native body part geometry')
        rows=[z['actors'].get(who) for z in motion['samples']];wait(all(r is not None for r in rows),'actor presence/collision geometry unsupported')
        for p in parts:
            radius=float(sk['parts'][p['name']]['radius'])+0.001 # endpoints from exact joints within LP rest tolerance
            need(math.isfinite(radius) and radius>0,'unknown numeric actor capsule radius')
            J=np.asarray([[r['joints'][j] for j in p['bone']] for r in rows],float);need(J.shape==(state['samples_n'],2,3) and np.isfinite(J).all(),'invalid native actor capsule endpoints')
            a=np.minimum(J[:-1].min(axis=1),J[1:].min(axis=1))-radius;b=np.maximum(J[:-1].max(axis=1),J[1:].max(axis=1))+radius
            for oid,(l,h) in boxes.items():
                overlap=np.all((b>l+EPS)&(h>a+EPS),axis=1)
                wait(not overlap.any(),'possible actual native actor/aperture geometry overlap; actor contact/collision unsupported '+who+'/'+p['name']+'/'+oid)
    need(set(rigs)==set(motion['skeletons']),'unused/foreign actor rig')
    # Other solved moving props/static world faces: check against swept
    # candidate geometry; outer support contact is separately already proven.
    support_ids={r['support']['surface'] for r in state['logical_states']}
    for o in motion['objects']:
        if o['id'] in targets:continue
        need(o['id'] not in leaves,'preexisting articulated leaf duplicates native state')
        faces=[s for s in motion['surfaces'] if s['object']==o['id'] and s['id'] not in support_ids]
        if not faces:
            wait(any(s['object']==o['id'] and s['id'] in support_ids for s in motion['surfaces']),'unknown other object geometry')
            continue
        v=np.asarray([x for s in faces for x in s['local']],float);need(v.ndim==2 and v.shape[1]==3 and np.isfinite(v).all(),'unknown other finite geometry')
        T=o['transforms'];need(len(T)==(1 if o['static'] else state['samples_n']),'other object transform clock mismatch')
        # For translating+rotating props conservative union of a sphere at
        # each actual transform center, not a guessed collision response.
        if o['static']:
            p=v@CAM.rot(T[0]['q']).T+np.asarray(T[0]['p']);bound=(p.min(axis=0),p.max(axis=0))
        else:
            p=np.asarray([x['p'] for x in T]);radius=float(np.max(np.linalg.norm(v,axis=1)));bound=(p.min(axis=0)-radius,p.max(axis=0)+radius)
        wait(not any(box_overlap(bound,b) for b in boxes.values()),'other actual set/prop swept geometry overlaps aperture')
    return dict(actual_capsule_endpoint_and_intertick_envelope_checked=True,continuous_actual_body_collision_verified=False,actor_art_geometry_verified=False,unsupported_contact_held=True)
def compose(original,partial,holds,body,state,statepin,rigs):
    need(body['parents']['stage']==SOLVE.stage_sha(partial) and body['samples_n']==state['samples_n'],'foreign actual partial body solver state')
    targets=set(state['replaces_rigid_prop_ids']);objs=N.A.idx(body['objects']);need(targets<=set(objs) and targets<=set(body['things']),'missing exact old rigid prop geometry')
    for t in targets:
        from world import prop_continuity as PROP
        original_thing=next(x for x in partial['things'] if x['id']==t)
        PROP.hull_shape(original_thing,[x for x in body['surfaces'] if x['object']==t])
        o=objs[t];wait(o['static'] is True and len(o['transforms'])==1 and not body['things'][t].get('events') and not body['things'][t].get('grip_state'),'old aperture placeholder actually moved/gripped; no safe replacement')
        q=next(r for r in state['objects'] if r['id']==t);need(np.max(abs(np.asarray(o['transforms'][0]['p'])-np.asarray(q['transforms'][0]['p'])))<=1e-6 and np.max(abs(np.asarray(o['transforms'][0]['q'])-np.asarray(q['transforms'][0]['q'])))<=EPS,'old rigid placeholder initial root differs from reviewed housing')
    for c in body['contacts']:
        wait(all(x.get('object') not in targets for x in (c['a'],c['b'])),'actual actor grip or support contact with old aperture unsupported')
    metrics=clearance(body,state,rigs)
    M=copy.deepcopy(body);M['objects']=[o for o in M['objects'] if o['id'] not in targets]+copy.deepcopy(state['objects'])
    M['surfaces']=[s for s in M['surfaces'] if s['object'] not in targets]+copy.deepcopy(state['surfaces'])
    M['things']={i:z for i,z in M['things'].items() if i not in targets};M['parents']['stage']=N.digest(original)
    M['aperture_partial_body_scope']=dict(partial_stage_sha256=N.digest(partial),held_actor_actions=[h['id'] for h in holds],source_action_execution_approved=False)
    M['unknown'].append(dict(field='aperture_actor_contact_and_dynamics',why='source opening/closing and inferred reaches are NOT executed; geometry-only candidate, no actual grip/force/continuous collision/visual proof'))
    M['solver']['diagnostic_only']=True
    N.verify_world(M,state,original,statepin,[statepin])
    return dict(format=RULES,full_source_stage=original,partial_body_solver_stage=partial,held_actor_actions=holds,source_obligations=state['source_obligations'],native_aperture_state=statepin,motion=M,clearance=metrics,actor_execution_verified=False,physical_force_approved=False,visual_verified=False,production_release=False,holds=['exact source aperture actor action and inferred connecting reach omitted ONLY from explicitly partial body solver; no idle substitution or motion coverage credit','actual coupled handle/hand material surface and grasp side, approach/acquisition, leaf-relative wrist/digit contact through hinge rotation, release and torque/force/continuous collision needed','diagnostic geometry only; never adopt this nested motion as canonical production motion'])
def run(plan,layout,state,statepin,skeleton_paths):
    original,partial,holds=body_stage(plan,layout,state,statepin)
    paths={p['skeleton']:skeleton_paths[p['skeleton']] for p in partial['people']};need(set(paths)==set(skeleton_paths),'extra/foreign body rig')
    rigs={p['id']:Path(paths[p['skeleton']]).read_bytes() for p in partial['people']}
    body,why=SOLVE.solve(partial,paths);wait(body is not None and not why,'actual partial native body solver refused: '+str(why)[:300])
    result=compose(original,partial,holds,body,state,statepin,rigs)
    need(len(W.canon(result))<=MAX_BYTES,'bounded nested aperture motion metadata limit')
    return result
def derive(m,root,project,s,g):
    from gateset import Ctx
    from studio import native_gates as NG
    live,c,rec=CW.selected_tree(m,root,project,s,g)
    need(len(s)>3 and [rec[i][1]['kind'] for i in s[:3]]==[N.KIND,'plan-2','metric-layout'] and all(rec[i][1]['kind']=='skeleton' for i in s[3:]) and all(rec[i][1].get('draft') is False for i in s) and all(rec[i][1]['kind']=='code' for i in g),'exact reviewed native aperture state/current source layout/rigs')
    wait(live.source_ok(),'current source grant required');PC.approved(c,live,[*s,*g])
    ni,pi,li=s[:3];cc=Ctx(root,project,rec[ni][0],m=live,id=ni);state=N.rederive(live,cc,PC.exact(live,cc,ni),rec[ni][1],N.KIND)
    need(state['roles']['plan']==PC.pin(rec[pi][1]) and state['roles']['layout']==PC.pin(rec[li][1]),'foreign exact native aperture source/layout')
    p,l=N.doc(rec,pi),N.doc(rec,li);L=NG.layout_data(c,l,p,rec[pi][0])
    # Canonical adopted layout contains exact actor mapping and selected rigs.
    from motion import layout_approved as AAG
    ci=[i for i in PC.selected(rec[li][1]) if rec[i][1]['kind']==AAG.CONSTRAINT]
    wait(len(ci)==1,'actual approved adaptive layout rig binding required');mapping=N.doc(rec,ci[0])['actors']
    by={rec[i][1]['sha256']:i for i in s[3:]};need(len(by)==len(s)-3 and set(by)=={x['skeleton_sha256'] for x in mapping.values()} and set(mapping)==set(L['people']),'foreign/missing approved actor rig mapping')
    need(set(s[3:])=={i for i in PC.selected(rec[li][1]) if rec[i][1]['kind']=='skeleton'},'foreign exact registered layout rig role')
    paths={x['skeleton']:str(rec[by[x['skeleton_sha256']]][0]) for x in mapping.values()}
    d=run(p,L,state,PC.pin(rec[ni][1]),paths);CW.snapshot_same(live,c,rec,s,g)
    return dict(d,selected=[PC.pin(rec[i][1]) for i in s])
def stage_declared(c,a):
    h=[s for s in c.project.get('stages',[]) if a['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(h)==1 and h[0].get('diagnostic') is True and h[0].get('run')==['{py}',WORKER,KIND] and h[0].get('makes')==[declaration(a['id'])],'exact diagnostic aperture motion declaration')
    return h[0]
def stage_metadata(m,root,project,s,g,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'wrong aperture motion mode')
    if code_only:
        need(output is None,'code-only cannot stage motion candidate');return dict(format=RULES,mode=KIND,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong aperture candidate declaration')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g);st=stage_declared(c,declared);need(st['inputs']==s,'wrong selected aperture motion source')
    d=derive(live,root,project,s,g);raw=W.canon(d)+b'\n';CW.snapshot_same(live,c,rec,s,g);W.atomic_output(p,{PATH:raw});f=p/PATH
    try:
        now=CW.snapshot_same(live,c,rec,s,g);need(now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'current aperture motion candidate changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=KIND,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,production_release=False)
def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='diagnostic partial body and exact articulated world geometry only; actual source action and force remain held',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='actual native body solve and exact reviewed aperture state replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,rec,a,p=SP.assert_live(c);need(a['kind']==KIND and a.get('draft') is True,'diagnostic nested motion only')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong selected source')
        d=derive(m,c.root,c.project,s,g);need(PC.same(d,N.doc(rec,c.id)),'nested motion differs from independent replay');SP.unchanged(c,m,rec)
        return [line('APM-01','PASS','actual partial body solve and exact articulated geometry with conservative numeric clearance'),line('APM-02','NEEDS REVIEW','source opening/closing actor reach/grip, force, continuous physical collision and actual visual proof not executed')]
    except (PC.Hold,SP.Hold) as e:return [line('APM-02','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('APM-01','FAIL',e)]
REGISTRY=[dict(id=i,family='world',purpose=p,applies_to=['studio'],inputs=[KIND,N.KIND,'plan-2','metric-layout','skeleton'],unit='artifact',tolerance='exact source partial-body scope, independent solver geometry, reviewed articulation and conservative clearance',tolerance_source='current selected native state and actual body/prop numeric geometry',department='world',severity='blocking',checker=WORKER+':gate',controls=['aperture_adapter:test_two_actual_native_controls'],faults=['aperture_adapter:test_collision_and_duplicate_geometry','aperture_adapter:test_source_clock_and_mode_faults']) for i,p in [('APM-01','actual diagnostic partial body solve and finite articulated world geometry'),('APM-02','source aperture actor contact/dynamics and visual approval explicitly held')]]
