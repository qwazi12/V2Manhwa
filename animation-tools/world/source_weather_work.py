"""Exact source-weather documentary work before native metric/model review.

A BLOCKED plan keeps every physical hold. Located source events and their
authored editorial ticks are useful to obtain independent finite-world/model
evidence; panel observations, locatives and chronology never establish actual
flux, force, wetness, light or a source-to-native timing calibration.
"""
from collections import Counter
from pathlib import Path
from plan import planner as PP,story,schema as X,readings as RD,story_scene_assembly as SA,chapter_intent as CI,chapter_scene_assembly as CS,weather_subject as WS
from motion import worker as W
from grey3d.motion3_clock import MotionClock
from finish import production_cels as PC,production_cel_worker as CW
from studio import media_authority as MA,role_output as RO,scene_runtime_receipts as REC
from world import precipitation_coordinator as TREE
from manifest import Manifest
KIND=MODE='source-weather-work-orders';RULES=KIND+'-2';WORKER='world/source_weather_work.py'
RETURN='source-weather-independent-return-1'
need=PC.need
VERBS=('rain','rain_stop','runoff','snow')
def declaration(i):
    need(PC.AD.ident(i),'invalid source weather work id');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    q=Counter(kinds);p=q.pop('plan-2',0)
    return p<=1 and q in (Counter({'story-source':1,'story-reading':1}),Counter({'story-source':1,'story-reading':1,'chapter-source-record':1,'data':1}))
def weather_subject(source,reading,e):
    u=next(z for z in source['units'] if z['id']==e['unit']);prov=e['prov'];places=[];how=[]
    for k in e['manner']:
        a=k.rsplit(' ',1)
        if len(a)==2 and any(x['id']==a[1] and x['kind']=='place' for x in reading['entities']):places.append(a)
        else:how.extend(k.split())
    row=WS.exact(u['text'],dict(id=e['id'],actor=e['actor'],verb=e['read_as'],span=prov['span'],quote=prov['quote'],places=places,how=how))
    if row is None:return None
    refs=[a for a in reading['account'] if a['event']==e['id'] and a['unit']==e['unit'] and a['how']=='actor' and a['entity']=='world']
    if len(refs)!=1 or refs[0]['span']!=row['subject']:return None
    return dict(row,subject_quote=u['text'][slice(*row['subject'])],source=prov)
def scene_rows(source,reading,plan,request):
    if request is None:
        try:groups,_,_=SA.partition(source,reading)
        except SA.Hold as e:return {},[str(e)]
        result={}
        for n,g in enumerate(groups):
            for eid in g['events']:
                result[eid]=dict(scene=f'typed-scene-{n+1:03d}',location=g['location'],canonical_location=None,location_evidence=[x for x in g['location_evidence'] if x['event']==eid],panel=None)
        return result,[]
    ctx,rows,groups,holds=CI.visual_rows(plan,request);names=CS.names(plan,ctx);by={r['panel']:r for r in rows};panels={r['panel']:r for r in ctx['panels']};result={};bad=[r for r in holds if r['code']!='SEPARATE_CANONICAL_LOCATION_SCENES_REQUIRE_NATIVE_SCENE_ASSEMBLY']
    if bad:return {},bad
    for n,g in enumerate(groups):
        loc=[i for i,z in names.items() if z==g['location']]
        need(len(loc)==1,'chapter location has ambiguous source identity')
        for pid in g['panels']:
            row=by[pid];p=panels[pid]
            need(row['location']==g['location'] and not row['excluded'] and W.ishex(p['crop_sha256']) and W.ishex(p['analysis_sha256']),'canonical chapter panel lacks current locative/crop/analysis')
            for a in plan['actions']:
                if a['role']=='told' and a['id'] in row['source_action_ids']:
                    need(a['event'] not in result,'duplicate source panel event')
                    result[a['event']]=dict(scene=f'scene-{n+1:03d}',location=loc[0],canonical_location=g['location'],location_evidence=dict(authority='EXACT_CANONICAL_PANEL_LOCATION_NOT_METRIC',label=p['location']['label'],entity=g['location']),panel=dict(id=pid,crop_sha256=p['crop_sha256'],analysis_sha256=p['analysis_sha256'],source_units=row['units'],source_actions=row['source_action_ids']))
    return result,[]
def scope(source,reading,plan,request=None):
    """Positive lexical/locative evidence, never a complete production plan."""
    need(source.get('format')=='story-source-1' and source['sha256']==X.sha(source['units']) and reading.get('worker')==RD.WORKER and len(reading.get('readers',[]))>=2 and not reading.get('unresolved') and reading['source_sha256']==source['sha256'] and not story.check_reading(reading,source),'complete independently compared source reading required')
    need(plan['source']==source and plan['status']=='BLOCKED' and plan['plan_sha256']==X.sha({k:v for k,v in plan.items() if k!='plan_sha256'}) and not PP.validate_source_effects(plan,reading),'current exact BLOCKED source plan required; physical HOLD may not be removed')
    # A source-only work packet has no permission to retime. Require actual
    # current natural source authoring clock, not hand-resealed timing.
    need(plan==PP.make(source,reading=reading,delivery_rates=(24,48,60)),'weather work requires exact current natural source plan (measured timing separate)')
    if request is not None:need(source==story.text_source(request['text'],'typed story'),'foreign canonical chapter package')
    scenes,partition_holds=scene_rows(source,reading,plan,request);U={x['id']:x for x in source['units']};entities={x['id']:x for x in reading['entities']}
    events={x['id']:x for x in reading['events']};actions={x['event']:x for x in plan['actions'] if x['role']=='told'}
    effects=[x for x in plan['reader']['source_effects'] if x.get('verb') in VERBS]
    need(effects and len({x['event'] for x in effects})==len(effects),'no exact source-weather event obligations')
    C=MotionClock(240,10*plan['timing']['frames']+1);out=[];state={};last={}
    for x in effects:
        e=events[x['event']];a=actions[x['event']];v=x['verb'];lex=weather_subject(source,reading,e)
        need(x['actor']=='world' and e['actor']=='world' and x['target']==e['target'] and (e['target'] is None or v=='runoff' and e['target'] in entities and entities[e['target']]['kind']=='place') and x['physical_status']=='HOLD' and x['source']==e['prov'],'foreign or non-world source weather event')
        T=plan['timing']['actions'][a['id']];lo,hi=T['f'];f=T['effect'];need(type(f) is int and 0<=lo<=f<hi<=plan['timing']['frames'],'unknown source editorial weather clock')
        z=scenes.get(x['event']);holds=[]
        if not lex:holds.append('EXACT_INDEPENDENT_POSITIVE_WEATHER_SUBJECT_AND_PREDICATE')
        # Original locative evidence must be explicit for this world event,
        # not another actor or the last source location. Chapter panel has
        # the actual agreed canonical location and must not disagree with
        # any explicit source locative for the event.
        if z is not None:
            cues=SA.location_cues([e],reading['account'],U[e['unit']],entities)
            if request is None and not (cues and all(c['entity']==z['location'] for c in cues)):z=None
            elif request is not None and any(c['entity']!=z['location'] for c in cues):z=None
        if z and e['target'] is not None and e['target']!=z['location']:z=None
        if z is None:holds.append('EXACT_WEATHER_EVENT_LOCATION_AND_SCENE_MEMBERSHIP')
        if e['target'] is not None:holds.append('SOURCE_LOCATIVE_TARGET_IS_NOT_A_FINITE_DRAIN_RECEIVER')
        key=z['scene'] if z else None;prior=state.get(key,'UNKNOWN') if key else 'UNKNOWN'
        if key and key in last and f<=last[key]:holds.append('SEPARATE_NONOVERLAPPING_SOURCE_WEATHER_EFFECT_ORDER')
        elif key:last[key]=f
        phase=x['phase'];semantic='UNRESOLVED'
        if lex and z:
            if v=='rain':
                semantic='RAIN_CONTINUING' if phase=='initial/continuing' else 'RAIN_ONSET'
                if phase=='initial/continuing' or prior=='RAIN':holds.append('INDEPENDENT_PREHISTORY_OR_REPEATED_RAIN_TRANSITION_REVIEW')
                state[key]='RAIN'
            elif v=='snow':
                semantic='SNOW_SOURCE_ONLY';holds.append('SEPARATE_SOLID_PRECIPITATION_MODEL');state[key]='SNOW'
            elif v=='rain_stop':
                semantic='PRECIPITATION_CESSATION'
                if prior!='RAIN' or lex['subject_quote'].casefold() in ('snow','snowfall'):
                    holds.append('EXACT_PRECEDING_LIQUID_RAIN_AND_PREHISTORY')
                    state[key]='UNKNOWN'
                else:
                    state[key]='OFF'
            else:
                semantic='RESIDUAL_WATER_MOTION';holds.append('INDEPENDENT_WATER_ORIGIN_RETAINED_MASS_AND_OUTLET')
                if prior not in ('RAIN','OFF'):holds.append('UNKNOWN_RESIDUAL_WATER_PREHISTORY')
        places=[p for p in plan['places'] if z and p['id']==z['location']]
        receiver=[dict(surface=s['id'],literal_source_material=s['material'],finite_polygon=None,material_source=None,metric_verified=False) for p in places for s in p['surfaces']]
        out.append(dict(event=x['event'],action=a['id'],field=x['field'],verb=v,source_target=e['target'],source=x['source'],lexical=lex,location_scope=z,semantic=semantic,source_status='EXACT_LOCATED_SOURCE_WEATHER' if lex and z else 'HOLD_SOURCE_EVENT_LOCATION_OR_WORDS',symbolic_prior=prior,phase=phase,authored_plan_frames=[lo,hi],authored_effect_frame=f,authored_native_window=[10*lo,10*hi],authored_effect_i=10*f,measured_effect_time=None,receiver_candidates=receiver,source_holds=holds,model_required=['INDEPENDENT_SCENE_NATIVE_METRIC_AND_FINITE_RECEIVER_GEOMETRY','CURRENT_INDEPENDENT_MATERIAL_AND_WORLD_STATE','SOURCE_TIMING_OR_APPROVED_AUTHORED_NATIVE_CLOCK','BOUNDED_EMITTER_AND_LIQUID_FLUX_REFERENCE','QUALIFIED_AIR_FIELD_AND_GRAVITY','CURRENT_PM_MODEL_QUALIFICATION_AND_INDEPENDENT_REVIEW'],actual_weather_verified=False,actual_force_verified=False,actual_visual_verified=False))
    return dict(format=RULES,origin='canonical-chapter-panels' if request else 'original-typed-story',source_sha256=source['sha256'],reading_sha256=X.sha(reading),plan_sha256=plan['plan_sha256'],request_sha256=request['request_sha256'] if request else None,clock=dict(plan_frames=plan['timing']['frames'],native_hz=[240,1],native_samples=C.samples_n,authority='EXACT_CURRENT_EDITORIAL_PLAN_CLOCK_NOT_MEASURED_WEATHER'),events=out,scene_partition_holds=partition_holds,unresolved_plan=plan['unresolved'],blocked_source_plan=plan,future_return=dict(format=RETURN,required=['current exact work artifact version/hash/source grant and exact event+scene roster','independently reviewed source timing or explicitly owner-approved authored native clock','exact approved scene-local metric plan/stage/motion and named finite receiver material+geometry','independent bounded model SI coefficients, emitter/flux/prehistory and outlet if owed','current exact approved AIR/wind field, PMQ request and independent reference review','separate physical, wetness, visible layer and acoustic evidence'],automatic_admission=False,requires_new_current_independent_reviews=True),physical_verified=False,production_blocking=True,production_release=False)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and m.source_ok(),'exact independently approved source role and current private scope required')
    by={rec[i][1]['kind']:i for i in ids};si,ri=(by[k] for k in ('story-source','story-reading'));pi=by.get('plan-2')
    need(not rec[si][1]['draft'] and not rec[ri][1]['draft'] and si in PC.selected(rec[ri][1]),'exact current independently compared source ancestry')
    if pi is not None:need(rec[pi][1]['draft'] is True and {si,ri}<=set(PC.selected(rec[pi][1])),'exact optional current draft source-plan ancestry')
    PC.approved(c,m,[si,ri]);request=None
    if 'chapter-source-record' in by:
        from series import chapter_coverage_record as CV
        ci,di=by['chapter-source-record'],by['data']
        need(not rec[ci][1]['draft'] and not rec[di][1]['draft'] and not rec[di][1]['parents'] and not PC.guarded(rec[di][1]) and {ci,di}<=set(PC.selected(rec[si][1])) and (pi is None or {ci,di}<=set(PC.selected(rec[pi][1]))),'exact canonical chapter source cohort required')
        request,_=CV.registered_context(m,c.root,c.project,ci,di)
    else:
        need(not any(a['kind']=='chapter-source-record' for _,a in rec.values()),'chapter cannot use original typed source role alias')
    from studio import source_normalization as SN
    from gateset import Ctx
    for i,fn in ((si,SN.source_gate),(ri,SN.reading_gate)):
        rows=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait(rows and all(x['verdict']=='PASS' for x in rows),'current source/reader independent replay held')
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'exact registered source weather role')
    source,reader=read(si),read(ri);plan=PP.make(source,reading=reader,delivery_rates=(24,48,60)) if pi is None else read(pi)
    return dict(scope(source,reader,plan,request),inputs={k:PC.pin(rec[i][1]) for k,i in by.items()},source_event=m.d['source']['event'])

def declared_scope(project,o,s,g,rec):
    ids=[i for i in s if rec[i][1]['kind']!='code'];hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(o==declaration(o['id']) and len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])==set(ids) and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact private weather diagnostic roles/declaration');return hits[0]
def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'exact signed private source weather metadata scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec);d=derive(live,c,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        MA.active(MODE);MA.require(live,project,MODE,declared);n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.d==live.d and n.source_ok(),'current exact source weather scope changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'source weather work changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return REC.build(MODE,True,declared,b,rec,s,g)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current independently read weather source and authored editorial clock; physical state, force, actual appearance separate',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact source and independent compared reading',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is True,'weather work remains diagnostic');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign exact source weather work output')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'source weather work replay or current inputs differ')
        return [row('SCWW-01','PASS','exact current independently read source weather work'),row('SCWW-02','NEEDS REVIEW','source/metric/model/actual weather, material and visual proof remain held')]
    except (PC.Hold,MA.Refused) as e:return [row('SCWW-02','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('SCWW-01','FAIL',e)]
REGISTRY=[dict(id=i,family='world-source',department='effects',purpose=p,applies_to=['studio'],inputs=['story-source','story-reading','plan-2','chapter-source-record'],unit='artifact',tolerance='exact current independently read source, canonical locative and authored event clock',tolerance_source='current canonical source and independent reader',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved private independent source not available; code-only fixtures do not confer source or physical approval',faults=['source_weather_work:test_two_originals','source_weather_work:test_two_chapters','source_weather_work:test_no_private_scope','source_weather_work:test_closed_runner_and_receipt']) for i,p in [('SCWW-01','exact current diagnostic source weather scope'),('SCWW-02','explicit missing physical and material authority')]]
