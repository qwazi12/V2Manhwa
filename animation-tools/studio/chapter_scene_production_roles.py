"""Canonical chapter-origin local role selection; never relabel original SA.

Uses current independent registered chapter context and documentary gate
witnesses. Pure chapter source/clock/panel/role replay reads only registered
metadata, not panel pixels. Actual private producer gates remain mandatory.
"""
from motion import chapter_scene_runtime as RT,chapter_scene_local_metric as LM,worker as W
from plan import chapter_scene_intrinsic_metric_work as MW,chapter_scene_native as CN,planner as PP
from studio import chapter_scene_ordinary as OP,media_authority as MA
from contextlib import nullcontext
from studio import native_role_selection as NRS
need=NRS.need
ORIGIN='canonical-chapter-panels'

def work_scope(m,files,D,wi,wit,require_lineage,project=None):
    need(project is not None or not require_lineage,'canonical chapter private source scope missing')
    with (MA.stage_scope(m,project,MW.MODE,MW.declaration(wi)) if require_lineage else nullcontext()):
        return _work_scope(m,files,D,wi,wit,require_lineage,project)

def _work_scope(m,files,D,wi,wit,require_lineage,project):
    from studio import scene_production_roles as S
    S.scoped_declaration(D,wi,MW.MODE,MW.WORKER,MW.KIND,MW.declaration(wi))
    wp=S.exact_current(m,files,D,wi,wit,'chapter-intrinsic-metric-work',require_lineage)
    d=S.read(m,wi);need(d['format']==MW.RULES and d['origin']==ORIGIN and d['source_event']==m.d['source']['event'] and d['actual_source_coverage_verified'] is True and d['production_release'] is False,'current independently witnessed canonical chapter source coverage required')
    for k,kind,gate in (('source','data',None),('normalized','story-source','normalize-source'),('reading','story-reading','normalize-reading'),('chapter_record','chapter-source-record','source-context')):
        p=d[k];i=p['id'];need(p['kind']==kind and NRS.exact_pin(m,i,files)==p and i in S.actual_ancestors(m,wi),'foreign/guard-only current canonical chapter cohort '+k)
        if gate:S.exact_current(m,files,D,i,wit,gate,require_lineage)
    package=S.read(m,d['source']['id']);q=package['request'];src=S.read(m,d['normalized']['id']);rd=S.read(m,d['reading']['id'])
    need(q['request_sha256']==d['request_sha256'],'foreign exact chapter request')
    from studio import chapter_global_source_scope as C
    p,schedule,narration=C.schedule_scope(q,src,rd,d)
    if narration is not None:
        np=narration['pin'];ni=np['id'];need(np==NRS.exact_pin(m,ni,files) and ni in S.semantic(m,wi),'foreign/guard-only current approved original chapter narrator timing')
        nr=C.NR;S.scoped_declaration(D,ni,nr.NARRATOR,nr.WORKER,nr.NARRATOR,nr.declaration(nr.NARRATOR,ni))
        S.exact_current(m,files,D,ni,wit,'chapter-narration-timing',require_lineage)
        with (MA.stage_scope(m,project,nr.NARRATOR,nr.declaration(nr.NARRATOR,ni)) if require_lineage else nullcontext()):
            need(S.read(m,ni)==d['narration_record'],'foreign exact current chapter narrator clock record')
    want=[x['scene'] for x in schedule['scenes']]
    need(p['plan_sha256']==d['source_plan_sha256'] and schedule['schedule_sha256']==d['schedule_sha256'] and want==[x['scene'] for x in d['scenes']] and len(want)==len(set(want)),'current canonical chapter local source scene schedule omissions/reorder')
    scenes=[]
    for s in want:
        j,l=LM.local_scope(q,src,rd,d,s)
        scenes.append(dict(id=s,location=j['canonical_location'],global_frames=j['global_frames'],window={'native_range':[x*10 for x in j['global_frames']],'local_native_range':j['local_native_range']},source_units=j['source_units'],source_events=j['source_events'],source_panels=j['source_panels'],plan=l['plan']))
    a=dict(origin=ORIGIN,clock=d['clock'],scenes=scenes,schedule_sha256=d['schedule_sha256'])
    return wp,d,src,rd,a,q

def runtime_lane(m,files,D,ri,wit,require_lineage,project=None):
    need(project is not None or not require_lineage,'canonical chapter private source scope missing')
    with (MA.stage_scope(m,project,RT.PLAN,RT.declaration(RT.PLAN,ri)) if require_lineage else nullcontext()):
        return _runtime_lane(m,files,D,ri,wit,require_lineage,project)

def _runtime_lane(m,files,D,ri,wit,require_lineage,project):
    from studio import scene_production_roles as S
    S.scoped_declaration(D,ri,RT.PLAN,RT.WORKER,RT.PLAN,RT.declaration(RT.PLAN,ri))
    rp=S.exact_current(m,files,D,ri,wit,'chapter-runtime-plan',require_lineage);d=S.read(m,ri);r=d['scope'];wi=r['work']['id']
    wp,work,src,rd,a,q=work_scope(m,files,D,wi,wit,require_lineage,project)
    mi=r['metric_return']['id'];S.scoped_declaration(D,mi,LM.RETURN,LM.WORKER,LM.RETURN,LM.declaration(LM.RETURN,mi));mp=S.exact_current(m,files,D,mi,wit,'chapter-local-metric-return',require_lineage)
    need({wi,mi}<=S.actual_ancestors(m,ri) and mp==r['metric_return'] and r['normalized']==work['normalized'] and r['source']==work['source'] and r['reading']==work['reading'] and r['chapter_record']==work['chapter_record'],'foreign chapter-local runtime source or metric selected ancestry')
    with (MA.stage_scope(m,project,LM.RETURN,LM.declaration(LM.RETURN,mi)) if require_lineage else nullcontext()):metric=S.read(m,mi)
    P=OP.plan_scope(q,src,rd,work,wp,metric,mp,d,rp,m.d['source']['event'])
    need(r['source_panel_coverage_verified'] is True,'chapter local panel coverage not independently current')
    return dict(origin=ORIGIN,runtime=rp,metric_work=wp,metric_return=mp,scene=r['scene'],source=work['normalized'],reading=work['reading'],chapter_source=work['source'],chapter_record=work['chapter_record'],source_event=r['source_event'],source_units=r['source_units'],source_panels=r['source_panels'],source_events=r['source_events'],source_action_map=r['source_action_map'],source_panel_roles=r['source_panel_roles'],global_frames=r['global_frames'],global_native_range=[x*10 for x in r['global_frames']],local_native_range=r['local_native_range'],projected_source=r['projection_source'],projected_reading=r['projected_reader'],plan_sha256=P['plan_sha256'],plan_raw_sha256=W.sha(W.canon(P)),clock=a['clock'],**({'narration_clock_binding':r['narration_clock_binding']} if 'narration_clock_binding' in r else {}))

# Closed source-documentary constructors before the ordinary local plan
# exists. Earlier draft chapter inventory remains a separate planner route.
from assets import chapter_scene_actor_intrinsic as A
from world import chapter_scene_prop_intrinsic as P,chapter_environment_intrinsic as E
from series import chapter_scene_asset_source as C
DOCUMENTARY_MODES=(MW.MODE,*LM.MODES,*RT.MODES,*A.MODES,*P.MODES,*E.MODES)
def prelocal_scope(m,files,D,roots,wit,require_lineage,project):
    from studio import scene_production_roles as S
    full=set(roots)
    for i in list(full):full|=S.actual_ancestors(m,i)
    need(not any(m.d['artifacts'][i]['kind'] in ('typed-scene-local-metric-work-orders','approved-typed-scene-runtime-plan','approved-typed-scene-local-metric-return') for i in full),'original typed source ancestor in canonical chapter source constructor')
    mw=[i for i in full if m.d['artifacts'][i]['kind']==MW.KIND]
    if mw:
        i=S.one_exact(mw,'current chapter-local metric work')
        wp,d,_,_,_,_=work_scope(m,files,D,i,wit,require_lineage,project)
        return dict(origin=ORIGIN,metric_work=wp,chapter_source=d['source'],normalized=d['normalized'],reading=d['reading'],chapter_record=d['chapter_record'],source_event=d['source_event'],source_work=d['source_work'])
    wi=S.one_exact([i for i in full if m.d['artifacts'][i]['kind']==C.WORK],'exact current chapter design source work')
    S.scoped_declaration(D,wi,C.WORK,C.WORKER,C.WORK,C.declaration(C.WORK,wi));wp=S.exact_current(m,files,D,wi,wit,'chapter-scene-design-work',require_lineage)
    with (MA.stage_scope(m,project,C.WORK,C.declaration(C.WORK,wi)) if require_lineage else nullcontext()):
        d=S.read(m,wi);need(d['format']==C.WORK_RULE and d['source_event']==m.d['source']['event'] and d['production_release'] is False,'foreign current chapter documentary source work')
        for k,kind,gate in (('source','data',None),('normalized','story-source','normalize-source'),('reading','story-reading','normalize-reading'),('chapter_record','chapter-source-record','source-context'),('source_authority',C.SOURCE,'chapter-scene-source-context')):
            p=d[k];i=p['id'];need(p['kind']==kind and NRS.exact_pin(m,i,files)==p and i in S.actual_ancestors(m,wi),'foreign/guard-only chapter documentary cohort '+k)
            if gate:S.exact_current(m,files,D,i,wit,gate,require_lineage)
        return dict(origin=ORIGIN,source_work=wp,chapter_source=d['source'],normalized=d['normalized'],reading=d['reading'],chapter_record=d['chapter_record'],source_event=d['source_event'])
