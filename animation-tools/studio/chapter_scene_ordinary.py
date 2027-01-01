"""Current independently reviewed canonical chapter scene into ordinary plan,
layout and native stage. Exact immutable common studio kinds, distinct source
origin and private proof. No reclassification of a chapter as typed prose,
draft promotion, invented source-reader enrollment or physical/art approval.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from motion import chapter_scene_runtime as RT,chapter_scene_local_metric as LM,approved_native as AN,stage as ST,worker as W
from plan import schema as X
from series import chapter_coverage_record as CV
from studio import scene_ordinary_plan as OP,media_authority as MA,role_output as RO
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
VERSION='chapter-scene-ordinary-1';WORKER='studio/chapter_scene_ordinary.py'
PLAN='approved-chapter-scene-ordinary-plan';LAYOUT='approved-chapter-scene-ordinary-layout';STAGE='approved-chapter-scene-ordinary-stage';MODES=(PLAN,LAYOUT,STAGE)
KINDS={PLAN:'plan-2',LAYOUT:'metric-layout',STAGE:'stage'}
need=PC.need
def rules(mode):return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid chapter local ordinary ID')
    return dict(id=i,kind=KINDS[mode],path=RO.scoped(i,{PLAN:'plan.json',LAYOUT:'layout.json',STAGE:'stage.json'}[mode]))
def roles(mode,kinds):
    return mode in MODES and Counter(kinds)==Counter({RT.PLAN:1} if mode==PLAN else {'plan-2':1,LM.RETURN:1} if mode==LAYOUT else {'plan-2':1,'metric-layout':1,RT.STAGE:1})
def read(rec,i):return RT.read(rec,i)
def pin(rec,i):return RT.pin(rec,i)

def plan_scope(q,S,R,work,workpin,metric,metricpin,runtime,runtimepin,source_event):
    need(runtime['format']==RT.rules(RT.PLAN) and runtime['authority']=='CURRENT_SIGNED_CHAPTER_LOCAL_RUNTIME_PLAN_ONLY' and runtime['production_release'] is False and runtime['physical_state_verified'] is False and runtimepin['kind']==RT.PLAN and runtimepin['sha256']==W.sha(W.canon(runtime)+b'\n'),'wrong exact current chapter local runtime plan')
    r=runtime['scope'];need(r['source_event']==source_event and r==RT.source_plan(q,S,R,work,workpin,metric,metricpin),'current canonical chapter source projection differs from independent replay')
    p=r['plan'];need(p['status']=='COMPLETE' and not p['unresolved'] and not any(x['verdict']=='FAIL' for x in X.check(p)),'ordinary chapter source plan remains unresolved')
    return p

def layout_scope(plan_raw,runtime,runtimepin,metric,metricpin,kit):
    p=W.exact_json(plan_raw,'exact ordinary chapter local plan');need(plan_raw==W.canon(p) and p==runtime['scope']['plan'],'ordinary chapter plan bytes differ from current exact source runtime')
    need(runtime['scope']['metric_return']==metricpin and metricpin['kind']==LM.RETURN and metric['format']==LM.AR and metric['physical_support_verified'] is False and metric['physical_state_verified'] is False and metric['production_release'] is False,'wrong same-chapter metric return')
    stage=RT.numeric_stage(runtime,runtimepin,metric,metricpin,kit);proof=metric['proof'];L=proof['layout'];C=proof['constraints']
    need(L['format']=='metric-layout-1' and L['plan_sha256']==C['plan_sha256']==W.sha(plan_raw) and L['plan_semantic_sha256']==C['plan_semantic_sha256']==p['plan_sha256'],'ordinary exact chapter local metric plan semantic/raw hash drift')
    need(proof['metric_candidate']['layout_sha256']==LM.Q.sha(L) and proof['metric_candidate']['constraints_sha256']==LM.Q.sha(C),'actual exact local metric layout/constraints differ')
    need(ST.from_plan(p,L['layout'],environment_surface_materials=proof['environment_material_proof']['environment_surface_materials'])==stage['stage'],'ordinary local metric geometry/source material replay differs')
    return L

def stage_scope(plan_raw,runtime,runtimepin,metric,metricpin,kit,layout,stage):
    L=layout_scope(plan_raw,runtime,runtimepin,metric,metricpin,kit);need(L==layout,'ordinary exact local layout differs')
    need(stage==RT.numeric_stage(runtime,runtimepin,metric,metricpin,kit),'wrong exact chapter source local runtime stage/clock')
    try:d=AN.stage_scope(W.exact_json(plan_raw,'ordinary source plan'),L,environment_surface_materials=metric['proof']['environment_material_proof']['environment_surface_materials'])
    except (ValueError,KeyError,TypeError) as e:raise PC.Hold('ordinary native chapter source action/phase authority held: '+str(e)) from e
    need(d==stage['stage'],'ordinary approved native chapter stage differs from exact independently reviewed local metric/material proof')
    return d

def producer(c,i,mode):
    ds=[(st,o) for st in c.project['stages'] for o in st.get('makes',[]) if o.get('id')==i]
    need(len(ds)==1 and ds[0][0].get('run')==['{py}',WORKER,mode] and ds[0][1]==declaration(mode,i) and not ds[0][0].get('diagnostic'),'exact current approved ordinary chapter-local producer required '+i)
    return ds[0]
def prior(c,m,rec,i,mode):
    from gateset import Ctx
    st,o=producer(c,i,mode)
    with MA.stage_scope(m,c.project,mode,o):
        rows=gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait(rows and not any(x['verdict'] in ('FAIL','NEEDS REVIEW') for x in rows),'current chapter-local ordinary predecessor gate held '+i)
def runtime_metric(rec,ri):
    runtime=read(rec,ri);r=runtime['scope'];mi=r['metric_return']['id'];wi=r['work']['id']
    need(mi in rec and wi in rec and pin(rec,mi)==r['metric_return'] and pin(rec,wi)==r['work'],'foreign exact shared chapter local metric/work pin')
    return runtime,mi,wi
def derive(m,c,rec,s,g,mode):
    MA.active(mode);ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(mode,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a['draft'] is False for _,a in rec.values()),'exact non-draft ordinary chapter local roles only')
    PC.wait(m.source_ok(),'current exact chapter source grant required');PC.approved(c,m,ids);by={rec[i][1]['kind']:i for i in ids}
    if mode==PLAN:
        ri=by[RT.PLAN];RT.prior_gate(c,m,rec,ri,RT,RT.PLAN);MA.active(mode);runtime,mi,wi=runtime_metric(rec,ri);work=read(rec,wi)
        need(work['actual_source_coverage_verified'] is True,'canonical current independently verified source panel coverage required')
        for k in ('source','normalized','reading','chapter_record'):
            z=work[k];need(z['id'] in rec and pin(rec,z['id'])==z and z['id'] in m._upstream(wi),'foreign exact chapter source cohort')
        q,ctx=CV.registered_context(m,c.root,c.project,work['chapter_record']['id'],work['source']['id']);S=read(rec,work['normalized']['id']);R=read(rec,work['reading']['id'])
        return plan_scope(q,S,R,work,pin(rec,wi),read(rec,mi),pin(rec,mi),runtime,pin(rec,ri),m.d['source']['event'])
    pi=by['plan-2'];prior(c,m,rec,pi,PLAN);MA.active(mode)
    ps=[i for i in PC.selected(rec[pi][1]) if rec[i][1]['kind']!='code'];need(len(ps)==1 and rec[ps[0]][1]['kind']==RT.PLAN,'missing exact current chapter runtime source plan')
    ri=ps[0];runtime,mi,wi=runtime_metric(rec,ri);metric=read(rec,mi);kit=RT.kit_for(rec,metric);raw=rec[pi][0].read_bytes()
    if mode==LAYOUT:
        need(by[LM.RETURN]==mi,'foreign direct chapter local metric return');RT.prior_gate(c,m,rec,mi,LM,LM.RETURN);MA.active(mode)
        return layout_scope(raw,runtime,pin(rec,ri),metric,pin(rec,mi),kit)
    li,si=by['metric-layout'],by[RT.STAGE]
    need({pi,mi}=={i for i in PC.selected(rec[li][1]) if rec[i][1]['kind']!='code'} and {ri,mi}=={i for i in PC.selected(rec[si][1]) if rec[i][1]['kind']!='code'},'chapter scene ordinary layout/runtime stage selected source scope differs')
    prior(c,m,rec,li,LAYOUT);RT.prior_gate(c,m,rec,si,RT,RT.STAGE);MA.active(mode)
    return stage_scope(raw,runtime,pin(rec,ri),metric,pin(rec,mi),kit,read(rec,li),read(rec,si))

def declared_scope(project,o,s,g,rec,mode):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong exact chapter ordinary local output')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft chapter ordinary local declaration required')
    return hits[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'explicit separately authorized private chapter ordinary local scope required')
    MA.active(mode);MA.require(m,project,mode,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec,mode)
    d=derive(live,c,rec,selected,guards,mode);b=W.canon(d)+(b'' if mode==PLAN else b'\n')
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards,mode)==d,'current chapter source/metric/review changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'chapter ordinary local bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as R
    return R.build(mode,False,declared,b,rec,selected,guards)

def applies(c,mode):
    return any(s.get('run')==['{py}',WORKER,mode] and any(o.get('id')==c.id for o in s.get('makes',[])) for s in c.project.get('stages',[]))

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=next((k for k,v in KINDS.items() if v==a['kind']),None);rule={PLAN:'CSOP-01',LAYOUT:'CSOG-01',STAGE:'CSOG-02'}[mode]
    def row(v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently signed canonical chapter source-local ordinary projection and geometry; no physical or art approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current canonical chapter panel source, independent local semantic and metric review',checker=WORKER,checker_version=rules(mode),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(mode in MODES and not a['draft'] and applies(c,mode),'wrong chapter ordinary source producer or draft')
        MA.active(mode);MA.require(c.m,c.project,mode,declaration(mode,c.id))
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale chapter ordinary local record')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(mode,c.id);st=declared_scope(c.project,o,s,g,rec,mode)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong canonical chapter ordinary local path')
        d=derive(m,c,rec,s,g,mode);need(c.file.read_bytes()==W.canon(d)+(b'' if mode==PLAN else b'\n'),'chapter ordinary local record differs from independent exact replay')
        F=[]
        if mode==PLAN:
            i=next(i for i in s if rec[i][1]['kind']==RT.PLAN);doc=read(rec,i);r=doc['scope']
            F=OP.source_findings(d,dict(runtime_plan=pin(rec,i),local_review=doc['review'],reviews=doc['reviews'],source_event=r['source_event'],chapter_record=r['chapter_record'],canonical_panel_scope=r['source_panels'],origin=r['origin']))
            c._c['verified_plan_sha']=X.sha(d)
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current chapter ordinary source ancestry changed')
        return F+[row('PASS','current exact independently signed chapter local ordinary source scope; no native motion/physical, narration or visual approval')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

REGISTRY=[dict(id=r,gate=g,family='chapter-source-local-ordinary',department=dept,purpose=p,applies_to=['studio'],inputs=[RT.PLAN,RT.STAGE,LM.RETURN,'plan-2','metric-layout','stage'],unit='artifact',tolerance='exact source panel/reader/scene identity, approved numeric metric and material, native source action admission',tolerance_source='current exact canonical chapter source and separately signed local review',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved current private source and drawing not available; pure numerical controls do not confer source approval',faults=['chapter_scene_ordinary:test_two_chapter_ordinary_scopes','chapter_scene_ordinary:test_private_scope']) for r,g,dept,p in [('CSOP-01','plan','planning','chapter local ordinary plan preserved'),('CSOG-01','layout','layout','chapter local exact approved documentary layout'),('CSOG-02','stage','layout','chapter local exact source stage and documentary material preserved')]]
