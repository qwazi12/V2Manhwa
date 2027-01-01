"""Closed source-reviewed native stage, movement and camera metadata path.

Numerical candidate only. Every source-reviewed geometry declaration is
preserved, not excused by a boolean. Unknown physiology, action, physical
load or an unreviewed solver assumption blocks the next non-draft stage.
"""
import tempfile
from pathlib import Path
from motion import layout_approved as AAG,worker as W,stage as ST,actions as AC
from world import precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from grey3d.motion3_clock import MotionClock
from studio import role_output as RO
from manifest import Manifest
WORKER='motion/approved_native.py';STAGE='approved-native-stage';MOTION='approved-native-motion';CAMERA='approved-native-camera';MODES=(STAGE,MOTION,CAMERA);RULES='approved-native-geometry-4'
need=PC.need
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'exact native metadata stage')
    return dict(id=i,kind={STAGE:'stage',MOTION:'motion',CAMERA:'camera'}[mode],path=RO.scoped(i,{STAGE:'stage.json',MOTION:'motion.json',CAMERA:'camera.json'}[mode]))
def data(rec,i):return CEL.read(rec[i][0])
def roles(rec,selected,kinds):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];r={k:AAG.one(rec,ids,k) for k in kinds};return ids,r
def selected_layout(m,c,rec,p,l):
    a=rec[l][1];need(a['kind']=='metric-layout' and not a['draft'],'approved typed metric-layout required')
    from motion import scene_ordinary_motion as SOM
    if SOM.local_plan(rec,p):return SOM.local_layout(m,c,rec,p,l)[0]
    exact=[q['id'] for q in a['parents'] if rec[q['id']][1]['kind']==AAG.CONSTRAINT]
    need(len(exact)==1 and p in PC.selected(a),'actual exact approved adaptive constraints and current plan required')
    L=AAG.layout(m,c,rec,PC.selected(a),PC.guarded(a))
    need(W.canon(L)==W.canon(data(rec,l)),'current approved layout differs from exact source geometry')
    return L

def supported_action_map(w):
    """Exact existing bounded straight transport action names, not any prop verb."""
    if not w:return {}
    exact_support={w['reach']:'reach',w['grip']:'grab',w['lift']:'prop_lift',w['put_down']:'prop_place',w['release']:'release',w['placement_action']:'idle'} if w else {}
    if w and w.get('carry'):exact_support[w['carry']]='prop_carry'
    return exact_support

def ordinary_action_family(r,exact_support,jumps):
    """Shared admission predicate used by the actual approved stage and
    static capability report. Handler existence alone is not admission."""
    v=r['verb'];i=r['id']
    if exact_support.get(i)==v:return 'supported-straight-transport'
    if v in ('walk','idle'):return 'walk-idle'
    if v=='grounded_jump' and i in jumps:return 'grounded-jump-source-bound'
    return None

def validate_action_request(P,S,a,r,w=None,jump_authority=None):
    """Exact original per-action stage restrictions. Does not replace
    stage_scope's full source/layout/authority and declaration replay."""
    from grey3d.motion3_clock import rational,exact_index
    clock=ST.clock(S);per=exact_index(clock.hz/rational(P['timing']['hz']),'native ticks per source frame')
    exact_support=supported_action_map(w)
    jumps=jump_authority['scope']['jumps'] if jump_authority else {}
    need(r['id']==a['id'] and a['role']=='told','unreviewed inferred native action')
    v=r['verb'];family=ordinary_action_family(r,exact_support,jumps);need(family is not None,'source action outside exact reviewed walk/idle, supported straight contact route or calibrated grounded jump')
    need(r.get('phases'),'native explicit phase roster is missing')
    phases=AC.phases(r);i,j=r['i'];h=float(clock.hz)
    if v=='grounded_jump':
        need(phases==jump_authority['scope']['jumps'][r['id']]['native_phases'],'exact reviewed grounded jump native phases differ')
        return family
    if w and r['id'] in exact_support:
        need(v==exact_support[r['id']],'wrong exact supported-source native action')
        if v!='idle':need(r.get('part')==w['hand'][0],'source supported action changes exact physical hand')
        T=P['timing']['actions'][r['id']]
        if v in ('grab','prop_lift','prop_place','release'):
            want=ST.straight_prop_phases(v,T,lambda f:f*per,r['phases'])
            need(phases==want,'actual exact source transport phase/effect differs')
        elif v=='reach':
            e=T['effect']*per;need(phases=={'extend':[i,e],'hover':[e,j]},'source reach phase differs')
        elif v=='prop_carry':
            ta=min(1.,.35*(j-i)/h)*h;need(abs(ta-round(ta))<1e-8,'loaded acceleration off native clock');ta=round(ta)
            need(phases=={'start':[i,i+ta],'cycle':[i+ta,j-ta],'settle':[j-ta,j]},'loaded explicit phases differ from actual gait profile')
        else:need(phases=={'breathe':[i,j]},'source supported wait phase differs')
        return family
    if v=='walk':
        from motion import moving_respiration as MR
        params=r.get('params') or {}
        need(r.get('part') in ('L','R') and set(params) in (set(),{MR.PARAM}) and not a.get('arrives'),'walk requires explicit reviewed leading foot, no unknown arrival/params')
        if params:MR.model(S,r['actor'],plan=P)
        ta=min(1.,.35*(j-i)/h)*h
        need(abs(ta-round(ta))<1e-8,'walk acceleration boundaries off native clock')
        ta=round(ta)
        need(phases=={'start':[i,i+ta],'cycle':[i+ta,j-ta],'settle':[j-ta,j]},'explicit native walk phases differ from real acceleration/settle profile')
    else:need(phases=={'breathe':[i,j]},'idle phase differs from exact source interval')
    return family

def stage_scope(P,L,jump_authority=None,*,environment_surface_materials=None):
    # Only a separate exact private chapter-origin coordinator supplies a
    # live reviewed material map. Generic ordinary worker never reads a raw
    # layout override or adds material by source label.
    S=ST.from_plan(P,L['layout'],environment_surface_materials=environment_surface_materials);bad=ST.problems(S,AC.VERBS)
    need(not bad and not S.get('unresolved'),'actual native stage unresolved: '+str(bad[:4]))
    # Only exact reviewed geometry and independently rederived source
    # support/effect declarations may be retained. No generic phase, gait,
    # hidden support volume, gaze, weather or physiology waiver.
    from motion import adaptive_support as AS
    from world import source_fixed_support as FS
    supported=L['layout'].get('supported_surfaces',{});w=AS.scope(P,supported) if supported else None
    layout_rows=L['layout'].get('declared',[]);actual=S.get('declared',[])
    expected=list(layout_rows)
    clock=ST.clock(S)
    if w:
        proof=FS.derive(P,S);need(set(proof['fixed'])==set(supported),'actual fixed source support role differs')
        source=supported[w['source_support']]
        expected.insert(0,dict(field='requests.'+w['grip']+'.supported_contact',value=dict(witness=w,metric_source=source['source'],surface=source['id']),reason='exact source placement relation plus authored finite support; mechanical feasibility remains independent'))
        from grey3d.motion3_clock import rational,exact_index
        per=exact_index(clock.hz/rational(P['timing']['hz']),'native ticks per source frame')
        for aid in (w['grip'],w['lift'],w['put_down'],w['release']):
            expected.append(dict(field='requests.'+aid+'.source_transport_effect',value=P['timing']['actions'][aid]['effect']*per,reason='exact sealed source effect; no material or source approval'))
    jumps={r['id']:r for r in S['requests'] if r['verb']=='grounded_jump'}
    need(bool(jumps)==(jump_authority is not None),'source grounded jump requires exact selected reviewed pre-motion geometry authority (no foreign extra authority)')
    if jumps:
        from motion import grounded_jump_authority as GJA
        js=jump_authority['scope'];need(jump_authority['format']==GJA.KIND+'-1' and jump_authority['physical_force_approved'] is False and js['stage_sha256']==W.sha(W.canon(S)) and set(js['jumps'])==set(jumps),'grounded jump source calibration does not match exact native stage')
        from grey3d.motion3_clock import rational,exact_index
        per=exact_index(clock.hz/rational(P['timing']['hz']),'native ticks per source frame')
        for aid,r in jumps.items():
            need(js['jumps'][aid]['native_phases']==r['phases'] and js['jumps'][aid]['actor']==r['actor'],'grounded jump source phases/actor differ')
            authored={k:[v[0]*per,v[1]*per] for k,v in P['timing']['actions'][aid]['phases'].items()}
            if authored:expected.append(dict(field='requests.'+aid+'.phases',value=authored,reason='generic plan phases are retained; solver chooses its own action phases within the exact authored action window; requires phase review'))
    def by_field(rows):
        out={q['field']:q for q in rows};need(len(out)==len(rows),'duplicate native stage declaration');return out
    need(W.canon(by_field(actual))==W.canon(by_field(expected)),'stage has new source action/default/physical declaration beyond reviewed geometry')
    A={a['id']:a for a in P['actions']}
    for r in S['requests']:
        need(r['id'] in A,'unreviewed inferred native action')
        validate_action_request(P,S,A[r['id']],r,w,jump_authority)
    return S

def stage(m,c,rec,selected,guards):
    AAG.approved_inputs(m,c,rec,selected,guards)
    from motion import grounded_jump_authority as GJA
    ids,r=roles(rec,selected,('plan-2','metric-layout'));p,l=r['plan-2'],r['metric-layout']
    auth=[i for i in ids if rec[i][1]['kind']==GJA.KIND]
    need(len(auth)<=1 and set(ids)=={p,l,*auth},'exact stage plan/layout and optional selected grounded jump authority only')
    need(not [i for i in guards if rec[i][1]['kind']!='code'],'stage cannot use guard-only source roles')
    q=GJA.current(m,c,rec,auth[0],p,l) if auth else None
    return stage_scope(data(rec,p),selected_layout(m,c,rec,p,l),q)

def stage_context(m,c,rec,p,l,s):
    from motion import grounded_jump_authority as GJA
    a=rec[s][1];need(a['kind']=='stage' and not a['draft'],'non-draft exact native stage required')
    from motion import scene_ordinary_motion as SOM
    if SOM.local_plan(rec,p):return SOM.local_stage(m,c,rec,p,l,s)
    selected={i for i in PC.selected(a) if rec[i][1]['kind']!='code'}
    auth={i for i in selected if rec[i][1]['kind']==GJA.KIND}
    need(len(auth)<=1 and {p,l,*auth}==selected,'stage source differs from exact selected plan/layout and jump authority')
    S=stage(m,c,rec,PC.selected(a),PC.guarded(a));need(W.canon(S)==W.canon(data(rec,s)),'registered stage differs from exact approved source replay');return S

def worker_entries(rec,ids):
    return {i:dict(path=str(rec[i][0]),kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],parents=a['parents'],draft=bool(a['draft']),draws=a.get('draws')) for i in ids for a in [rec[i][1]]}

def motion(m,c,rec,selected,guards):
    AAG.approved_inputs(m,c,rec,selected,guards)
    ids,r=roles(rec,selected,('plan-2','metric-layout','stage'));p,l,s=(r[k] for k in ('plan-2','metric-layout','stage'))
    rig=[i for i in ids if rec[i][1]['kind']=='skeleton'];sheets=[i for i in ids if rec[i][1]['kind']=='character-sheet'];arts=[i for i in ids if rec[i][1]['kind']=='articulation']
    model=[i for i in ids if rec[i][1]['kind']=='data' and rec[i][0].resolve()==W.MODEL.resolve()]
    from motion import scene_ordinary_motion as SOM
    local=SOM.local_plan(rec,p);kind=SOM.actor_kind(rec,p);actor=[i for i in ids if rec[i][1]['kind']==kind] if local else []
    need(len(actor)==int(local),'exact source-local actor binding required only for local ordinary motion')
    need(rig and len(sheets)==len(arts)==len(rig) and len(model)==1 and set(ids)=={p,l,s,*rig,*sheets,*arts,*model,*actor},'exact current plan/layout/stage and direct character sheet/rig/articulation/model only')
    if local:
        SOM.MA.active(SOM.MOTION)
        _,local_mapping=SOM.actor_scope(m,c,rec,p,l,s,ids,rig,sheets,arts)
    from world import prop_calibration as PCAL,swept_body_authority as SBA,swept_world_authority as SWA,swept_contact_authority as SCA
    swept_roster=SBA.guard_roster(rec,guards);world_roster=SWA.guard_roster(rec,guards);contact_roster=SCA.guard_roster(rec,guards)
    need(not (swept_roster&world_roster or swept_roster&contact_roster or world_roster&contact_roster),'body, world and contact swept calibration must have distinct exact source documents')
    source_sweep=SBA.review_scope(m,c,rec,selected,guards,result_id=c.id)
    world_sweep=SWA.review_scope(m,c,rec,selected,guards,result_id=c.id)
    contact_sweep=SCA.review_scope(m,c,rec,selected,guards,world_sweep,body=source_sweep,result_id=c.id,check_body=True)
    # Optional exact source-only calibration, never selected art/rig or
    # a producer assertion. If absent, normal physical holds remain.
    PCAL.review_scope(m,rec,selected,[i for i in guards if i not in swept_roster|world_roster|contact_roster],result_id=c.id,strict=True)
    S=stage_context(m,c,rec,p,l,s);L=data(rec,l)['layout'];by={rec[i][1]['sha256']:i for i in rig}
    from motion import grounded_jump_motion as GJP
    jump=GJP.source_context(m,c,rec,p,l,s,S)
    need(len(by)==len(rig),'ambiguous motion rig identities')
    if local:mapping=local_mapping
    else:
        ci=next(i for i in PC.selected(rec[l][1]) if rec[i][1]['kind']==AAG.CONSTRAINT)
        mapping={v['skeleton']:by[v['skeleton_sha256']] for v in data(rec,ci)['actors'].values()}
    need(set(mapping.values())==set(rig),'foreign selected skeleton')
    E=worker_entries(rec,[*selected,*guards]);sk=W.skeleton_inputs(E,mapping,L,False)
    from motion import solve as SOLVE
    need(W.MODEL.resolve()==rec[model[0]][0].resolve(),'exact shipped anatomical segment model required')
    with tempfile.TemporaryDirectory(prefix='approved-native-pinned-rig-') as t:
        base=Path(t);paths={}
        for k,(_,_,raw) in sk.items():
            f=base/(k+'.json');f.write_bytes(raw);paths[k]=str(f)
        M,errors=SOLVE.solve(S,paths);need(M is not None and not errors,'actual native solve refused: '+str(errors)[:200])
        need((MotionClock.from_motion(M).hz,MotionClock.from_motion(M).samples_n)==(ST.clock(S).hz,ST.clock(S).samples_n),'native motion clock differs')
        for actor,z in L['people'].items():
            ai=sk[z['skeleton']][0];ref=M['skeletons'][actor];need(ref['sha256']==rec[ai][1]['sha256'],'actual native rig bytes differ')
            ref['character']=sk[z['skeleton']][1]['character']
        for actor,z in L['people'].items():M['skeletons'][actor]['path']=Path(paths[z['skeleton']]).name
        if jump is None:
            need(not M.get('unknown') and W.canon(M.get('declared',[]))==W.canon(S.get('declared',[])),'solver has unknown/default/independently unreviewed performance declaration: '+str((M.get('unknown'),[x for x in M.get('declared',[]) if x not in S.get('declared',[])]))[:400])
        from motion import moving_respiration as MR
        if any(MR.PARAM in (r.get('params') or {}) for r in S['requests']):
            independent=MR.measure(S,M,{a:sk[z['skeleton']][2] for a,z in L['people'].items()})
            need(independent==M['solver'].get('moving_respiration_witness'),'actual moving torso/COM independently reconstructed witness differs')
        # Actual F3 verification on original pinned rig bytes. Gate layer
        # independently repeats current registered temporal/support/grasp.
        checks=GJP.f3(M,base)
        for actor,z in L['people'].items():
            key=z['skeleton'];ai=sk[key][0];name=Path(rec[ai][0]).name
            M['skeletons'][actor]['path']=name
            if jump is not None:
                raw=sk[key][2];dest=base/name;need(not dest.exists() or dest.read_bytes()==raw,'native jump registered rig basename alias');dest.write_bytes(raw)
        if jump is not None:
            refs={actor:PC.pin(rec[sk[z['skeleton']][0]][1]) for actor,z in L['people'].items()}
            M['solver'][GJP.RECEIPT]=GJP.receipt(S,M,jump,base,refs,PC.pin(rec[model[0]][1]),checks)
    if jump is None:need(not M.get('unknown') and W.canon(M.get('declared',[]))==W.canon(S.get('declared',[])),'solver has unknown/default/independently unreviewed performance declaration: '+str((M.get('unknown'),[x for x in M.get('declared',[]) if x not in S.get('declared',[])]))[:400])
    if source_sweep is not None:need(SBA.commitment(M)==source_sweep['expected_motion'],'actual native movement differs from exact independently reviewed continuous source path')
    if world_sweep is not None:need(SBA.commitment(M)==world_sweep['expected_motion'],'actual native movement differs from independently reviewed exact world path')
    # Solver diagnostic_only flags intentionally remain intact: only real
    # current independent machine/reviewer gates can authorize use.
    return M

def camera(m,c,rec,selected,guards):
    AAG.approved_inputs(m,c,rec,selected,guards)
    ids,r=roles(rec,selected,('plan-2','stage','motion'));p,s,mid=(r[k] for k in ('plan-2','stage','motion'))
    from motion import scene_ordinary_motion as SOM
    local=SOM.local_plan(rec,p);kind=SOM.actor_kind(rec,p);actor=[i for i in ids if rec[i][1]['kind']==kind] if local else []
    need(len(actor)==int(local),'exact source-local actor binding required only for local ordinary camera')
    if local:SOM.MA.active(SOM.CAMERA)
    rig=[i for i in ids if rec[i][1]['kind']=='skeleton'];need(rig and set(ids)=={p,s,mid,*rig,*actor},'exact camera plan/stage/motion/selected rig only')
    from motion import grounded_turn_force_authority as GTRF
    qualified=GTRF.frontier_qualification_guards(m,selected,guards)
    # Full guards were approved above; only exact separately verified
    # qualification is removed from the articulation-specific role roster.
    AAG.rig_guard(m,c,rec,rig,[i for i in guards if i not in qualified])
    ma=rec[mid][1];need({p,s,*rig}<=set(PC.selected(ma)) and not ma['draft'],'camera lacks exact current selected native motion lineage')
    L=[i for i in PC.selected(ma) if rec[i][1]['kind']=='metric-layout'];need(len(L)==1,'camera requires source-reviewed adaptive native motion')
    if local:
        from gateset import Ctx
        need(actor[0] in PC.selected(ma),'camera must select exact same actor binding as current local motion')
        _,aid=SOM.actor_scope(m,c,rec,p,L[0],s,ids,rig,arts=[i for i in guards if rec[i][1]['kind']=='articulation'])
        # Current exact ordinary local motion producer and independent prior
        # numerical replay, not a self-reported pose or draft qualification.
        out=SOM.declaration(SOM.MOTION,mid)
        with SOM.MA.stage_scope(m,c.project,SOM.MOTION,out):
            SOM.rederive(Ctx(c.root,c.project,rec[mid][0],m=m,id=mid),SOM.MOTION)
        SOM.MA.active(SOM.CAMERA)
    S=stage_context(m,c,rec,p,L[0],s);M=data(rec,mid)
    from motion import grounded_jump_motion as GJP
    need(GJP.RECEIPT not in M.get('solver',{}),'grounded jump actual numeric motion remains held until independent physical force/pressure/angular and performance proof; cannot authorize production camera')
    need(not M.get('unknown') and W.canon(M.get('declared',[]))==W.canon(S.get('declared',[])),'unreviewed motion declarations cannot reach native camera')
    by={rec[i][1]['sha256']:rec[i][0].read_bytes() for i in rig};need(len(by)==len(rig) and set(by)=={x['sha256'] for x in M['skeletons'].values()},'camera exact current selected rig identities')
    from motion import camera as CAM
    # Fixed canonical size, no arbitrary per-call camera dimensions.
    size=c.project.get('size',[1280,720]);need(type(size) is list and len(size)==2 and all(type(x) is int and 1<=x<=16384 for x in size),'invalid current project camera size')
    return CAM.solve_camera(S,M,width=size[0],height=size[1],sensor_width_mm=36.,rig_bytes={a:by[x['sha256']] for a,x in M['skeletons'].items()})

def derive(m,c,rec,selected,guards,mode):
    return {STAGE:stage,MOTION:motion,CAMERA:camera}[mode](m,c,rec,selected,guards)

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'invalid approved native mode')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    # Older ordinary modes cannot hash/read local approved source-private
    # ancestry; separately scoped local native coordinator only.
    A=m.d['artifacts']
    need(not any(A[i]['kind']=='plan-2' and any(A[q['id']]['kind'] in ('approved-typed-scene-runtime-plan','approved-chapter-scene-runtime-plan') for q in A[i]['parents']) for i in selected),'source-local approved plan requires separately authorized ordinary local native mode')

    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong exact native output')
    hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])==set(selected),'wrong exact non-diagnostic native stage')
    p=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards)
    if mode==MOTION:c.id=declared['id'] # reject calibration ancestry on an earlier version of this same result
    d=derive(live,c,rec,selected,guards,mode);raw=W.canon(d)+b'\n'
    def fresh():
        _,_,now=TREE.selected_tree(live,root,project,selected,guards);need(now==rec,'native source changed');AAG.approved_inputs(live,c,rec,selected,guards)
        if mode==MOTION:
            from world import prop_calibration as PCAL,swept_body_authority as SBA,swept_world_authority as SWA,swept_contact_authority as SCA
            body_roster=SBA.guard_roster(rec,guards);world_roster=SWA.guard_roster(rec,guards);contact_roster=SCA.guard_roster(rec,guards);need(not (body_roster&world_roster or body_roster&contact_roster or world_roster&contact_roster),'body/world/contact source calibration alias');roster=body_roster|world_roster|contact_roster
            authority=PCAL.review_scope(live,rec,selected,[i for i in guards if i not in roster],result_id=declared['id'],strict=True)
            source_sweep=SBA.review_scope(live,c,rec,selected,guards,result_id=declared['id'])
            if source_sweep is not None:need(SBA.commitment(d)==source_sweep['expected_motion'],'exact reviewed movement changed during production')
            world_sweep=SWA.review_scope(live,c,rec,selected,guards,result_id=declared['id'])
            contact_sweep=SCA.review_scope(live,c,rec,selected,guards,world_sweep,body=source_sweep,result_id=declared['id'],check_body=True)
            if world_sweep is not None:need(SBA.commitment(d)==world_sweep['expected_motion'],'exact reviewed world movement changed during production')
            if authority is not None or source_sweep is not None or world_sweep is not None or contact_sweep is not None:live.keep_events() # exact verified detached signature event ledger, no approval creation
    fresh();W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:fresh();need(f.read_bytes()==raw,'staged native output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=mode,output={**declared,'sha256':W.sha(raw)},production_release=False)

def is_adaptive(c):
    m=c.m;A=m.d['artifacts'];a=A[c.id]
    return not a.get('draft') and any(
        (A[q['id']]['kind']=='metric-layout' and any(A[x['id']]['kind'] in (AAG.CONSTRAINT,'approved-typed-scene-local-metric-return','approved-chapter-scene-local-metric-return') for x in A[q['id']]['parents'])) or
        (A[q['id']]['kind']=='plan-2' and any(A[x['id']]['kind'] in ('approved-typed-scene-runtime-plan','approved-chapter-scene-runtime-plan') for x in A[q['id']]['parents']))
        for q in a['parents'])
def rederive(c,mode):
    from motion import scene_ordinary_motion as SOM
    if mode in (MOTION,CAMERA) and (SOM.local_context(c) or SOM.applies(c,SOM.MOTION if mode==MOTION else SOM.CAMERA)):
        return SOM.rederive(c,SOM.MOTION if mode==MOTION else SOM.CAMERA)
    a=c.m.d['artifacts'][c.id];m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id)
    need(a==rec[c.id][1] and not a['draft'],'wrong current native record')
    d=derive(m,c,rec,PC.selected(a),PC.guarded(a),mode);need(W.canon(d)==W.canon(CEL.read(c.file)),'actual approved native output differs from independent replay')
    need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'current native source changed')
    return d

def motion_bound(c):
    from gates import rendered as RD
    try:
        d=rederive(c,MOTION);v='PASS'
        from motion import grounded_jump_motion as GJP
        why='exact source-approved layout/stage and actual numerical native jump reconstructed; mandatory GJP physical scope hold separate' if GJP.RECEIPT in d['solver'] else 'exact approved layout/stage, solver and source-reviewed geometry rederived; no added unknown/default'
    except (Exception,SystemExit) as e:v='FAIL';why=str(e)
    return RD.finding('ANM-01',v,why,'exact approved source movement and only exact measured or explicitly held native declarations',entity=c.id,units=[c.id] if v=='PASS' else [],required=[c.id],unit='artifact',kind='measured',source='actual independent closed native movement replay',checker=(WORKER,RULES),artifact=RD.on_record(c.m,c.id,c.file))
def moving_respiration_bound(c):
    from gates import rendered as RD
    from motion import moving_respiration as MR
    def row(v,why,actor,scope=(),proof=None):
        z=RD.finding('MR-01',v,why,'exact source-calibrated moving torso proxy, actual FK and geometric COM scope',entity=actor,unit='sample',units=list(scope) if v=='PASS' else [],required=list(scope) or [actor],kind='measured',source='current registered native motion, source-reviewed stage and exact rig bytes; no true human respiration or force approval',checker=('motion/approved_native.py',MR.RULES),artifact=RD.on_record(c.m,c.id,c.file))
        if proof is not None:z['moving_respiration_geometry']=proof
        return z
    try:
        a=c.m.d['artifacts'][c.id];m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(a==rec[c.id][1] and not a['draft'],'wrong current approved moving physiology artifact')
        ids,r=roles(rec,PC.selected(a),('plan-2','metric-layout','stage'));p,l,st=(r[k] for k in ('plan-2','metric-layout','stage'))
        S=stage_context(m,c,rec,p,l,st)
        if not any(MR.PARAM in (q.get('params') or {}) for q in S['requests']):return []
        AAG.approved_inputs(m,c,rec,PC.selected(a),PC.guarded(a))
        M=CEL.read(c.file);by={rec[i][1]['sha256']:rec[i][0].read_bytes() for i in ids if rec[i][1]['kind']=='skeleton'}
        need(set(by)=={q['sha256'] for q in M['skeletons'].values()},'moving respiration exact current selected rig roster differs')
        report=MR.measure(S,M,{w:by[q['sha256']] for w,q in M['skeletons'].items()})
        need(report==M['solver'].get('moving_respiration_witness') and report['actors'],'actual native moving physiology witness differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'moving physiology source changed')
        return [row('PASS','actual calibrated torso waveform, FK and segment-model COM reconstructed independently; physical tissue/perception/force proof separate',w,range(v['scope'][0],v['scope'][1]+1),v) for w,v in sorted(report['actors'].items())]
    except (Exception,SystemExit) as e:return [row('FAIL',str(e),c.id)]
REGISTRY=[dict(id='ANM-01',family='approved-native',purpose='exact source-reviewed native solver and declaration replay',applies_to=['studio'],inputs=['plan-2','metric-layout','stage','motion','skeleton'],unit='artifact',tolerance='exact independent native source; no unrecognized unknown/declaration, explicit grounded-jump residual physical evidence remains held',tolerance_source='actual current approved adaptive geometry and native numerical solver',department='motion',severity='blocking',checker=WORKER+':motion_bound',controls=['moving_respiration:test_two_actual_calibrated_walks','grounded_jump_native_motion:test_two_source_native_numeric_receipts_and_mandatory_holds'],faults=['approved_native:test_actual_walk_stage_motion_hold','approved_native:test_unreviewed_phase_and_idle_hold','grounded_jump_native_motion:test_foreign_lifecycle_and_generic_review_refused']),dict(id='MR-01',family='approved-native',purpose='actual source-calibrated moving torso geometry and whole-body COM native sample replay; not true human breathing, force or source visual approval',applies_to=['studio'],inputs=['motion','stage','skeleton','plan-2','moving-respiration-1'],unit='sample',tolerance='exact source-calibrated waveform; actual FK and rotation serialization error only; actual independently authored torso excursion range',tolerance_source='actual current source-reviewed calibrated geometry, rig morphology and native anatomical segment model',department='motion',severity='blocking',checker=WORKER+':moving_respiration_bound',controls=['moving_respiration:test_two_actual_calibrated_walks'],faults=['moving_respiration:test_exact_scope_forgery_and_frozen_native'])]
