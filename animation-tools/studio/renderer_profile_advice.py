"""Source-first renderer profile recommendation; no graph edits or media.

Current independent story/plan inventory chooses a *candidate* supported
canonical finishing profile. Exact later native prop work may refine, but
unknown source roles or incomplete native geometry are never 'no props'.
Optical needs explicit exact source evidence and signed owner opt-in; even
that is not permission to execute art, render, pay, or release.
"""
from dataclasses import asdict
from collections import defaultdict
import re
from studio import production_contract as R, optical_profile as OPT, role_output as RO
from world import source_state_effects as SSE,source_proof as SP,source_fixed_support as FS
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from grey3d.motion3_clock import MotionClock,exact_index,rational
PROP_WORK_KIND='prop-render-work'
KIND='renderer-profile-recommendation';RULES=KIND+'-1';WORKER='studio/renderer_profile_advice.py';INTENT='renderer-profile-source-intent-1'
OWNER='renderer-profile-optical-owner';OWNER_RULE=OWNER+'-1'
ROLES=('story-source','story-reading','plan-2','data')
need=PC.need;wait=PC.wait

def index(rows,label):
    r={x['id']:x for x in rows};need(len(r)==len(rows),'duplicate exact '+label);return r

def source_scope(src,reading,plan):
    units,events,actions,independent=SSE.event_map(src,plan,reading)
    need(independent,'exact independently replayed source reading required')
    props=index(plan['props'],'source prop');places=index(plan['places'],'source place');cast=index(plan['characters'],'source cast')
    need(not (set(props)&set(places) or set(cast)&set(props)),'ambiguous source entity identity')
    out=[];light_depth=[]
    for id,p in sorted(props.items()):
        prov=p['prov'];anchor=SSE.source_anchor(units,prov['unit'],prov['quote'],prov['span'])
        e=[dict(event=i,action=actions[i]['id'],verb=a['verb'],source=SSE.source_anchor(units,actions[i]['prov']['unit'],actions[i]['prov']['quote'],actions[i]['prov']['span'])) for i,a in events.items() if id in (a['actor'],a.get('target'),a.get('recipient')) or id in a.get('affects',[])]
        kind=p.get('kind')
        role='INDEPENDENT_PHYSICAL_PROP_CANDIDATE' if kind=='held' else 'LOOSE_MATERIAL_OR_PROP_UNRESOLVED' if kind=='loose' else 'FIXED_SET_OR_PROP_UNRESOLVED' if kind=='fixed' else 'WORN_ART_OR_PROP_UNRESOLVED' if kind=='worn' else 'UNCLASSIFIED_SOURCE_PROP'
        out.append(dict(id=id,kind=kind,source=anchor,actions=e,tracked_physical_role=role,native_id=None))
    for i,e in sorted(events.items()):
        a=actions[i];p=a['prov'];anchor=SSE.source_anchor(units,p['unit'],p['quote'],p['span'])
        if e['actor']=='world' and e['verb']=='darken':
            light_depth.append(dict(kind='SOURCE_LIGHT_TRANSITION',event=i,action=a['id'],source=anchor))
        # Exact independent spatial event manner (not planner framing,
        # camera keyword, unreviewed OCR or ordinary generic 3D depth).
        for m in e.get('manner',[]):
            if not isinstance(m,str):continue
            match=re.fullmatch(r'(behind|in front of) ([A-Za-z][A-Za-z0-9_]*)',m)
            if not match:continue
            rel,target=match.groups()
            if target not in set(cast)|set(props)|set(places):continue
            phrase=list(re.finditer(r'\b'+re.escape(rel)+r'\b',units[p['unit']]['text'],flags=re.I))
            if len(phrase)!=1:continue
            s=phrase[0].span();light_depth.append(dict(kind='SOURCE_DEPTH_OCCLUSION_RELATION',event=i,action=a['id'],relation=rel,target=target,source=SSE.source_anchor(units,p['unit'],units[p['unit']]['text'][slice(*s)],list(s))))
    locations=[]
    for id,p in sorted(places.items()):
        q=p['prov'];locations.append(dict(id=id,source=SSE.source_anchor(units,q['unit'],q['quote'],q['span']),surfaces=[s['id'] for s in p['surfaces']],metric_geometry_known=False))
    shots=[];cursor=0;all_acts=index(plan['actions'],'plan action')
    for shot in plan['shots']:
        a,b=shot['f'];need(a==cursor and a<b and all(i in all_acts for i in shot['actions']),'source shot partition or action roster differs');cursor=b
        mentions={id for id in places for e in shot['actions'] if id in (all_acts[e]['actor'],all_acts[e].get('target')) or any(isinstance(m,str) and m.split()[-1]==id for m in all_acts[e].get('manner',[]) if m)}
        shots.append(dict(id=shot['id'],f=[a,b],units=shot['units'],source_actions=shot['actions'],source_place_mentions=sorted(mentions),focus=shot['focus'],metric_scene_assignment=None))
    need(cursor==plan['timing']['frames'],'incomplete exact source shot coverage')
    rr=reading.get('reading',reading)
    unresolved=plan.get('unresolved',[])+rr.get('unresolved',[])
    return dict(cast=sorted(cast),props=out,locations=locations,shots=shots,source_light_depth_needs=light_depth,source_unresolved=unresolved,source_plan_holds=plan.get('holds',[]))

def intent_shape(d,pin,scope,source_mode,rates):
    need(type(d) is dict and set(d)=={'format','source_plan','source_mode','audio_mode','sound_mode','character_mode','rates','requested_render_mode','optical_needs'} and d['format']==INTENT and d['source_plan']==pin,'foreign exact profile intent/source plan')
    need(d['source_mode']==source_mode and d['rates']==rates and d['audio_mode'] in ('spoken','wordless') and d['sound_mode'] in ('procedural','local-sfx') and d['character_mode'] in ('native-generated','native-reuse','supplied'),'foreign source/audio/character/rate profile configuration')
    need(d['requested_render_mode'] in ('automatic',*OPT.MODES) and type(d['optical_needs']) is list,'unsupported explicit renderer choice')
    need(len({W.sha(W.canon(x)) for x in d['optical_needs']})==len(d['optical_needs']) and all(x in scope['source_light_depth_needs'] for x in d['optical_needs']),'foreign or fabricated source optical need')
    need(d['requested_render_mode']=='optical' or not d['optical_needs'],'optical needs supplied without explicit optical intent')

def optical_decision(d,plan_pin):
    return [dict(rule=OWNER,verdict='PASS',observed='Explicit optical profile recommendation for exact reviewed source needs only; no render, provider, spending or release permission',intent_sha256=PC.digest(d),source_plan=plan_pin)]

def inventory(d,cast,mode):
    roles=R.requirements(d['source_mode'],d['audio_mode'],cast,d['rates'],d['sound_mode'],d['character_mode'],mode)
    grouped=defaultdict(list);required=[];optional=[]
    for id,r in sorted(roles.items()):
        grouped[r.department].append(id)
        (optional if r.optional else required).append(id)
    return dict(canonical_contract_rules=R.RULES,mode=mode,role_contract_sha256=R.digest({i:asdict(r) for i,r in roles.items()}),role_count=len(roles),required_roles=required,optional_roles=optional,roles_by_department=dict(grouped))

def later_scope(plan,S,M,T,L,P,work,refs):
    """Independent exact metadata checks for actual current prop-render work.
    No source art bytes, alpha, renderer or perception read by this function.
    Existing independent PRW gate witness is checked by registered adapter.
    """
    from render import prop_render_work as PRW
    clock=MotionClock.from_motion(M);clock.require_ticks(M['samples'])
    need(M['parents']['stage']==W.sha(W.canon(S)) and S['source']['plan_sha256']==plan['plan_sha256'] and T['inputs']['motion_sha256']==W.sha(W.canon(M)) and T['samples_n']==clock.samples_n and T['hz']==M['hz'],'foreign later native stage/clock/prop tracks')
    per=exact_index(clock.hz/rational(plan['timing']['hz'],positive=True),'source profile native ticks')
    need(clock.terminal_i==plan['timing']['frames']*per and [(x['id'],x['i']) for x in P['shots']]==[(x['id'],[q*per for q in x['f']]) for x in plan['shots']],'foreign exact source shot/native clock')
    source=index(plan['props'],'source prop');props=index(S['things'],'native tracked prop');native=index(M['objects'],'native motion objects');tracks=index(T['props'],'independent native ownership tracks');roles=index(L['objects'],'native location roles')
    need(set(props)==set(tracks) and set(props)<=set(source)&set(native) and set(native)==set(roles),'foreign or incomplete exact native tracked prop/scene roster')
    fixed=FS.derive(plan,S)['fixed']
    need(set(source)==set(props)|set(fixed),'source prop disappeared from exact native track or independently fixed support scope')
    for oid in props:
        need(roles[oid]['role']=='prop' and len(tracks[oid]['samples'])==clock.samples_n and all(q['i']==i for i,q in enumerate(tracks[oid]['samples'])),'incomplete independently tracked physical prop '+oid)
    need(work['format']==PRW.RULES and work['production_release'] is False and all(work['inputs'][k]==refs[k] for k in ('stage','motion','layout','tracks','picture')),'foreign exact prop-render-work geometry scope')
    locations=index(L['shots'],'location-shots')
    expected=set()
    for f in P['fps']:
        step=clock.export_step(int(f))
        for shot in P['shots']:
            need(shot['id'] in locations,'native source shot/location missing')
            loc=locations[shot['id']]['location']
            for i in range(*shot['i'],step):
                for oid in props:
                    if roles[oid]['location']==loc:expected.add((str(f),i//step,shot['id'],i,oid))
    rows={};held=[]
    for r in work['rows']:
        k=r['clock'];v=(str(k['rate']),k['frame'],k['shot'],k['i'],k['prop']);need(v in expected and v not in rows and r['job']==PC.digest({x:y for x,y in r.items() if x!='job'}),'foreign/duplicate/edited native prop-render use')
        rows[v]=r['job']
        if r['holds']:held.append(dict(clock=k,reasons=r['holds']))
    need(set(rows)==expected and PC.same(held,work['holds']) and work['all_numeric_orders_known']==(not held),'incomplete native per-location/rate prop render work or hidden holds')
    return dict(tracked_props=sorted(props),fixed_environment_supports=sorted(fixed),rates=sorted(int(x) for x in P['fps']),native_use_count=len(rows),jobs=sorted(rows.values()),unresolved_work_uses=len(held),holds_sha256=PC.digest(held),actual_art_or_raster_approved=False)

def recommend(src,reading,plan,intent,pins,*,source_mode,rates,later=None,optical_owner_review=False,existing_profile=None):
    scope=source_scope(src,reading,plan);intent_shape(intent,pins['plan-2'],scope,source_mode,rates)
    holds=[];props=scope['props'];candidate=None
    if scope['source_unresolved']:holds.append('independent source inventory contains unresolved source interpretation; no absence claim')
    if scope['source_plan_holds']:holds.append('source plan retains review obligations; recommendation is not source approval')
    if later is None:
        if any(p['tracked_physical_role']=='INDEPENDENT_PHYSICAL_PROP_CANDIDATE' for p in props):candidate='ordinary-prop';holds.append('source physical props proposed; native independent finite geometry/owner/location/prop render work still required')
        elif props:holds.append('source prop roles unresolved (fixed/worn/unclassified); no no-prop profile inference')
        elif not scope['source_unresolved']:candidate='bloodshot'
    else:
        need(set(later['tracked_props'])|set(later['fixed_environment_supports'])=={p['id'] for p in props} and later['rates']==rates,'later native tracked prop scope/rate differs from source')
        candidate='ordinary-prop' if later['tracked_props'] else 'bloodshot' if not scope['source_unresolved'] else None
        for p in props:
            p.update(native_id=p['id'],native_role='INDEPENDENT_TRACKED_PHYSICAL_PROP' if p['id'] in later['tracked_props'] else 'EXACT_SOURCE_FIXED_ENVIRONMENT_SUPPORT')
        if later['unresolved_work_uses']:holds.append('actual native prop render work has unresolved geometry/depth/source art uses')
    wanted=intent['requested_render_mode'];recommended=candidate
    if wanted=='optical':
        if optical_owner_review and intent['optical_needs']:recommended='optical'
        else:recommended=None;holds.append('optical requires exact independently grounded source light/depth need and explicit current owner profile opt-in')
    elif wanted!='automatic' and wanted!=candidate:
        recommended=None;holds.append('explicit requested renderer conflicts with current source/native prop scope; no automatic fallback')
    graph=None
    if recommended:
        try:graph=inventory(intent,scope['cast'],recommended)
        except R.ContractError as e:holds.append(str(e))
    if existing_profile is not None and recommended!=existing_profile:holds.append('existing project renderer differs from recommendation; no project or graph modification made')
    return dict(format=RULES,inputs=pins,source_scope=scope,configuration={k:intent[k] for k in ('source_mode','audio_mode','sound_mode','character_mode','rates','requested_render_mode')},
        source_default_candidate=candidate,recommended_profile=recommended,existing_project_profile=existing_profile,compatible_canonical_work_order=graph,
        later_native_prop_scope=later,optical_owner_opt_in_verified=bool(optical_owner_review and wanted=='optical'),holds=holds,
        profile_selected=False,provider_authorized=False,spending_authorized=False,media_authorized=False,production_release=False,authority='SOURCE_PROFILE_WORK_ORDER_ADVICE_ONLY')

def current_prop_work(m,c,rec,id,plan_id):
    """Current separately witnessed prop work, metadata only. No PRW
    worker invocation or media authorization; never substitute a persisted
    unverified verdict. PRW's unresolved pairs remain unresolved.
    """
    from gateset import witness_rows
    from render import prop_render_work as PRW
    a=rec[id][1];need(a['kind']==PRW.KIND and a.get('draft') is False,'exact current registered non-draft prop render work required')
    wait(plan_id in m._upstream(id),'later prop-render work lacks exact selected current source plan ancestry')
    d=SP.CEL.read(rec[id][0])
    r=witness_rows(m,id,a['version'],a['fp'],PRW.KIND,PRW.RULES)
    wait(r and not any(x['verdict']=='FAIL' for x in r),'current independent exact prop-render work witness missing/failed')
    w=[x for x in r if x['rule']=='PRW-01' and x['verdict']=='PASS']
    expect={x['job'] for x in d['rows']} or {'no-props'}
    need(len(w)==1 and set(w[0]['units'])==expect and len(w[0]['units'])==len(expect),'current PRW-01 witness scope differs from exact work')
    roles={'stage':'stage','motion':'motion','layout':'background-layout','tracks':'actor-state-tracks','picture':'picture-plan'}
    ids={};refs={}
    for k,kind in roles.items():
        p=d['inputs'][k];i=p['id'];need(i in rec and i in m._upstream(id) and rec[i][1]['kind']==kind and p==PC.pin(rec[i][1]) and not rec[i][1]['draft'],'foreign/guard-only later prop geometry/track role '+k);ids[k]=i;refs[k]=p
    need(plan_id in m._upstream(ids['stage']) and ids['stage'] in m._upstream(ids['motion']) and ids['motion'] in m._upstream(ids['tracks']),'later native source motion/track ancestry differs')
    out=later_scope(SP.CEL.read(rec[plan_id][0]),*(SP.CEL.read(rec[ids[k]][0]) for k in ('stage','motion','tracks','layout','picture')),d,refs)
    return dict(out,work=PC.pin(a),witness_sha256=PC.digest(r))

def derive(m,c,rec,s,g):
    from gateset import Ctx
    from studio import native_gates as NG,source_normalization as SN
    from studio.art_terminal_verifier import signed
    need(len(s) in (4,5) and [rec[i][1]['kind'] for i in s[:4]]==list(ROLES) and (len(s)==4 or rec[s[-1]][1]['kind']==PROP_WORK_KIND) and all(rec[i][1]['kind']=='code' for i in g),'exact ordered source/reading/plan/profile intent and optional actual prop work')
    si,ri,pi,di=s[:4];need({si,ri}<=set(PC.selected(rec[pi][1])),'foreign independent selected source/reading plan')
    wait(m.source_ok(),'current owner source grant required');PC.approved(c,m,[si,ri,*g])
    for i,fn,rule in ((si,SN.source_gate,'SN-01'),(ri,SN.reading_gate,'SN-02'),(pi,NG.plan,'NAT-PLAN')):
        rows=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i));wait(any(x['rule']==rule and x['verdict']=='PASS' for x in rows) and not any(x['verdict']=='FAIL' for x in rows),'current independent source/plan verification unavailable '+rule)
    a=rec[di][1];orig={q['id']:q for q in m.d['source']['scope']['inputs']}
    need(di in orig and not PC.selected(a) and not PC.guarded(a) and not a['draft'] and all(orig[di][k]==a[k] for k in ('sha256','fp','version')),'profile intent must be exact original authorized source root')
    src,r,p,d=[SP.CEL.read(rec[i][0]) for i in s[:4]]
    mode='chapter-package' if any(rec[i][1]['kind']=='chapter-source-record' for i in m._upstream(si) if i in rec) else 'typed-text'
    rates=R.rates_of(c.project);pins={k:PC.pin(rec[i][1]) for i,k in zip(s[:4],ROLES)}
    intent_shape(d,pins['plan-2'],source_scope(src,r,p),mode,rates)
    owner=False
    if d['requested_render_mode']=='optical':
        v=m.verdict(di,OWNER,OWNER_RULE)
        if v is not None and v['verdict']=='PASS':
            v=signed(m,a,OWNER,OWNER_RULE,'owner')
            need(v['evidence']==optical_decision(d,pins['plan-2']),'foreign exact optical owner opt-in scope')
            owner=True
    later=None
    if len(s)==5:
        later=current_prop_work(m,c,rec,s[-1],pi);pins[PROP_WORK_KIND]=PC.pin(rec[s[-1]][1])
    return recommend(src,r,p,d,pins,source_mode=mode,rates=rates,later=later,optical_owner_review=owner,existing_profile=c.project.get('render_mode'))

def declaration(id):
    need(PC.AD.ident(id),'exact profile recommendation id');return dict(id=id,kind=KIND,path=RO.scoped(id,KIND+'.json'))
def stage_declared(c,a):
    stages=[s for s in c.project.get('stages',[]) if a['id'] in {o['id'] for o in s.get('makes',[])}]
    need(len(stages)==1 and stages[0].get('diagnostic') is True and stages[0].get('run')==['{py}',WORKER,KIND] and stages[0].get('makes')==[declaration(a['id'])],'exact diagnostic source renderer recommendation stage')
    from studio import run as RUN
    need(RUN.coordinator_mode(stages[0])==KIND,'current exact trusted diagnostic renderer advice declaration required')
    return stages[0]
def stage_metadata(m,root,project,s,g,output,declared,*,mode=KIND,code_only=True):
    need(mode==KIND and type(code_only) is bool,'exact recommendation metadata mode')
    if code_only:
        need(output is None,'code-only cannot stage recommendation');return dict(format=RULES,mode=mode,profile_selected=False,production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact recommendation output')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,s,g);st=stage_declared(c,declared);need(st['inputs']==s,'wrong ordered profile source scope')
    d=derive(live,c,rec,s,g);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        now,cc,fresh=CW.selected_tree(live,root,project,s,g);need(fresh==rec and now.source_ok() and now.d['source']==live.d['source'] and W.sha(f.read_bytes())==W.sha(raw),'profile source/recommendation changed')
        need(PC.same(derive(now,cc,fresh,s,g),d),'current profile advice changed during staging')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output={**declared,'sha256':W.sha(raw)},must_register_draft=True,profile_selected=False,production_release=False)

def gate(c):
    def line(rule,v,msg):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact source-derived canonical renderer work order, advisory only',evidence=dict(kind='measured' if v=='PASS' else 'declared',source='exact source/reader/plan and current independently witnessed native prop scope; canonical production contract',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,rec,a,p=SP.assert_live(c,KIND);need(a.get('draft') is True,'renderer profile recommendation must remain diagnostic')
        st=stage_declared(c,a);s=PC.selected(a);g=PC.guarded(a);need(st['inputs']==s,'wrong exact profile scope')
        d=derive(m,c,rec,s,g);need(PC.same(d,SP.CEL.read(p)),'recommendation differs from exact independent source replay');SP.unchanged(c,m,rec)
        return [line('RENDERER-ADVICE-01','PASS','exact source-derived renderer profile advisory work order'),line('RENDERER-ADVICE-02','NEEDS REVIEW',d['holds']+['renderer selection/graph, approvals, art, runtime and media execution remain separate'])]
    except (PC.Hold,SP.Hold) as e:return [line('RENDERER-ADVICE-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [line('RENDERER-ADVICE-01','FAIL',e)]

REGISTRY=[dict(id=i,family='studio',purpose=p,applies_to=['studio'],inputs=[KIND,*ROLES,PROP_WORK_KIND],unit='artifact',tolerance='exact source role and independently witnessed native prop scope, explicit optical opt-in, canonical work roles',tolerance_source='source reader/plan, current native prop work and production_contract supported profile',department='render',severity='blocking',checker=WORKER+':gate',controls=['renderer_profile_advice:test_two_source_recommendations','renderer_profile_advice:test_registered_advice','renderer_profile_advice:test_later_native_prop','renderer_profile_advice:test_ordinary_route_declaration'],faults=['renderer_profile_advice:test_optical_explicit_source_need','renderer_profile_advice:test_later_native_prop','renderer_profile_advice:test_registered_advice','renderer_profile_advice:test_ordinary_route_declaration']) for i,p in [('RENDERER-ADVICE-01','exact source-derived renderer recommendation and canonical work roles'),('RENDERER-ADVICE-02','actual profile selection, media, art and release approval separately held')]]
