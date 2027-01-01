"""Canonical chapter panel environment evidence; not a second native pipeline.

The caller supplies the exact current chapter request, independently compared
reading and canonical chapter source authority scene scope. This pure metadata
adapter does not authenticate those
parents, read pixels, place geometry, calibrate an environment or grant approval.
A future origin-aware local metric job can bind each exact scene occurrence.
"""
import copy
from plan import chapter_intent as CI, chapter_scene_assembly as CS, planner as PP, story, schema as X, readings as RD
from series import chapter_scene_asset_source as C
FORMAT='chapter-environment-source-work-1'
# Explicit structured claims only; no lexical conversion from a setting label,
# effect name or absence in analysis to measured weather/light/material state.
STATE_FIELDS=frozenset(('weather','lighting','light','sky','atmosphere','wind','precipitation','material','condition','state','appearance','color','colour','palette','wetness','temperature'))
WORLD_VERBS=frozenset(('rain','rain_stop','snow','runoff','gust','calm','darken'))
class Refused(ValueError):pass
def need(ok,msg):
    if not ok:raise Refused(msg)
def sha(v):return type(v) is str and len(v)==64 and all(c in '0123456789abcdef' for c in v)
def exact(p,field):
    v=p[field];need(sha(v),'missing exact canonical panel '+field);return v

def claims(obj,p,path):
    return [dict(field=k,value=copy.deepcopy(obj[k]),path=path+k,analysis_sha256=p['analysis_sha256'],authority='EXACT_PANEL_ANALYSIS_CLAIM_NOT_MEASURED_STATE') for k in sorted(STATE_FIELDS&obj.keys()) if obj[k] not in (None,'',[],{})]

def element_claims(p,E):
    a=p['analysis'];exact(p,'analysis_sha256')
    elements=[];raw=a.get('elements') or [];indices=[x['index'] for x in p['elements']]
    need(indices==list(range(len(raw))),'missing, duplicate or reordered current panel element roster')
    for v in p['elements']:
        i=v['index'];x=raw[i];kind={'weapon':'prop','prop':'prop','location':'location','environment':'location'}.get(x.get('kind'),'effect')
        need(v['kind']==kind and v['label']==x.get('name'),'foreign exact panel element claim')
        ident=v.get('entity');need(ident is None or (ident in E and E[ident]['kind']==kind and ident in v['candidates']),'foreign canonical panel element identity')
        elements.append(dict(index=i,kind=kind,raw_kind=x.get('kind'),label=v['label'],canonical_entity=ident,candidates=copy.deepcopy(v['candidates']),element_sha256=X.sha(v),analysis_element_sha256=X.sha(x),claims=claims(x,p,f'elements[{i}].'),selected_material=None,selected_state=None,native_effect=None,actual_geometry=None,authority='PANEL_OCCURRENCE_CANDIDATE_ONLY'))
    return elements

def scope(request,request_sha256,source,reading,scene_scope):
    need(sha(request_sha256) and request['request_sha256']==request_sha256,'foreign exact chapter request identity')
    need(C.source_scope(request,source,reading)==scene_scope,'foreign or stale canonical chapter scene authority scope')
    plan=PP.make(source,reading=reading,delivery_rates=(24,48,60))
    need(plan['plan_sha256']==X.sha({k:v for k,v in plan.items() if k!='plan_sha256'}),'stale exact source plan')
    need(plan['status']=='COMPLETE' and not plan['unresolved'] and not any(r['verdict']=='FAIL' for r in X.check(plan)),'invalid or unresolved current chapter plan')
    need(reading.get('format')=='reading-1' and reading.get('worker')==RD.WORKER and len(reading.get('readers',[]))==2,'exact independently compared chapter reading required')
    need(not reading['unresolved'] and not story.check_reading(reading,plan['source']) and plan['reader']['events']==story.ledger(reading) and plan['reader'].get('relations')==reading.get('relations') and not PP.validate_source_effects(plan,reading),'foreign actual compared source event/reading')
    ctx,rows,groups,holds=CI.visual_rows(plan,request)
    need(groups and not ctx['unresolved'] and not [h for h in holds if h['code']!='SEPARATE_CANONICAL_LOCATION_SCENES_REQUIRE_NATIVE_SCENE_ASSEMBLY'],'unresolved canonical chapter environment panel/location/clock scope')
    # Canonical panel grouping, not typed locatives or assumed shared names.
    P={p['panel']:p for p in ctx['panels']};R={r['panel']:r for r in rows};E=ctx['registry_context'];A={a['id']:a for a in plan['actions']};T=plan['timing']['actions'];names=CS.names(plan,ctx)
    sources=[];cur=0;seen=[]
    need(len(groups)==len(scene_scope['scenes']),'missing canonical source scene work')
    for n,(g,sc) in enumerate(zip(groups,scene_scope['scenes']),1):
        need(sc['scene']==f'scene-{n:03d}' and sc['source_location']==g['location'] and sc['panel_ids']==g['panels'] and sc['source_units']==g['units'] and sc['global_frames']==g['i'],'foreign canonical chapter scene occurrence')
        lo,hi=g['i'];loc=g['location'];need(lo==cur and lo<hi and loc in E and E[loc]['kind']=='location','invalid source scene chronology or canonical location');cur=hi
        need(len([i for i,x in names.items() if x==loc])==1,'canonical location must bind one source entity')
        panels=[]
        for pid in g['panels']:
            p=P[pid];r=R[pid];a=p['analysis'];need(not p['credit_only'] and p['location']['entity']==r['location']==loc and loc in p['location']['candidates'],'foreign panel location or source role');seen.append(pid)
            evidence=dict(panel=pid,panel_sha256=X.sha(p),crop_sha256=exact(p,'crop_sha256'),analysis_sha256=exact(p,'analysis_sha256'),description_record_sha256=exact(p,'description_record_sha256'))
            need(type(a) is dict and a.get('setting')==p['location']['label'],'panel setting differs from exact canonical location claim')
            for sp in p['spans']:
                if sp['source_kind']=='panel-analysis-claim':need(sp['record_sha256']==p['analysis_sha256'],'foreign analysis source-span hash')
            elements=element_claims(p,E)
            ev=[]
            for i in r['source_action_ids']:
                q=A[i]
                if q['verb'] not in WORLD_VERBS:continue
                need(q['actor']=='world' and q['unit'] in r['units'],'foreign source world effect')
                t=T[i];need(lo<=t['effect']<=hi,'source environmental effect lies outside exact scene')
                ev.append(dict(event=q['event'],verb=q['verb'],source=copy.deepcopy(q['prov']),global_effect_frame=t['effect'],local_effect_frame=t['effect']-lo,global_effect_i=10*t['effect'],already=next(e['already'] for e in reading['events'] if e['id']==q['event']),native_effect=None))
            facts=[copy.deepcopy(f) for f in reading['facts'] if f['what'] in ('weather','time of day','place') and f['prov']['unit'] in r['units']]
            panels.append(dict(**evidence,units=r['units'],intent_window=r['intent_window'],location_claim=copy.deepcopy(p['location']),source_spans=r['source_spans'],elements=elements,environment_claims=claims(a,p,''),source_environment_events=ev,source_environment_facts=facts,actual_weather=None,actual_lighting=None,appearance_state=None,material_state=None,metric_geometry=None,visual_verified=False))
        sources.append(dict(scene=sc['scene'],canonical_scene_sha256=X.sha(sc),canonical_location=loc,location_registry_sha256=E[loc]['sha256'],location_source_reference=next(x for x in scene_scope['subjects'] if x['subject']['canonical_entity']==loc)['registry'],source_units=g['units'],global_frames=[lo,hi],global_native_range=[10*lo,10*hi],local_native_interval=[0,10*(hi-lo)],panels=panels,prior_scene_state_reused=False,physical_transport=None,holds=['CURRENT_SOURCE_SCENE_METRIC_GEOMETRY','EXACT_CURRENT_PANEL_APPEARANCE_MATERIAL_LIGHT_STATE_REVIEW','SOURCE_EFFECT_CAUSAL_FIELD_AND_ALL_RATE_CAMERA_PROOF','INDEPENDENT_ACTUAL_SOURCE_AND_RENDERED_VISIBILITY'],production_ready=False))
    need(cur==plan['timing']['frames'] and seen==[r['panel'] for r in rows if not r['excluded']],'missing or reordered canonical chapter scene panel coverage')
    return dict(format=FORMAT,origin='canonical-chapter-panels',series=ctx['series_id'],chapter=ctx['chapter'],edition=ctx.get('edition'),variant=ctx.get('variant'),request_sha256=request_sha256,chapter_context_sha256=ctx['context_sha256'],canonical_scene_scope_sha256=X.sha(scene_scope),as_of_sha256=scene_scope['as_of_sha256'],source_plan_sha256=plan['plan_sha256'],reading_sha256=X.sha(reading),scenes=sources,excluded_credits=[r['panel'] for r in rows if r['excluded']],clock_authority='PROVISIONAL_SOURCE_PLAN_NOT_MEASURED_NARRATION_OR_NATIVE_APPROVAL',actual_visibility_verified=False,physical_verified=False,production_ready=False,production_release=False)

def verify(request,request_sha256,source,reading,scene_scope,result):
    need(scope(request,request_sha256,source,reading,scene_scope)==result,'chapter environment source work differs from exact current source replay');return True
