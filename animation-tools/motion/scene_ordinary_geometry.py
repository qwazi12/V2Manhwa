"""Exact ordinary local metric and source-approved native stage adoption.

No numeric claims rewritten. No diagnostic parent. Ordinary stage only if
the existing approved-native source-action/unknown admission passes; physical
motion, world/material, visual and actual exposure approval remain downstream.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from motion import scene_runtime as RT,scene_local_metric as LM,approved_native as AN,stage as ST,worker as W
from studio import scene_ordinary_plan as OP,media_authority as MA,role_output as RO
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='motion/scene_ordinary_geometry.py'
LAYOUT='approved-scene-ordinary-layout';STAGE='approved-scene-ordinary-stage';MODES=(LAYOUT,STAGE)
need=PC.need
def rules(mode):return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid ordinary source-local geometry ID')
    return dict(id=i,kind='metric-layout' if mode==LAYOUT else 'stage',path=RO.scoped(i,'layout.json' if mode==LAYOUT else 'stage.json'))
def roles(mode,kinds):
    return Counter(kinds)==Counter({'plan-2':1,LM.RETURN:1} if mode==LAYOUT else {'plan-2':1,'metric-layout':1,RT.STAGE:1})
def read(rec,i):return RT.read(rec,i)
def pin(rec,i):return RT.pin(rec,i)

def layout_scope(plan_raw,runtime,runtimepin,metric,metricpin):
    P=W.exact_json(plan_raw,'ordinary exact local plan')
    need(plan_raw==W.canon(P) and P==runtime['scope']['plan'],'ordinary plan bytes differ from exact source-local semantic plan')
    need(runtime['format']==RT.rules(RT.PLAN) and runtime['authority']=='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY' and runtimepin['kind']==RT.PLAN and runtimepin['sha256']==W.sha(W.canon(runtime)+b'\n'),'wrong current runtime source plan scope')
    need(runtime['scope']['metric_return']==metricpin and metricpin['kind']==LM.RETURN and metricpin['sha256']==W.sha(W.canon(metric)+b'\n'),'wrong same-scene metric return pin')
    need(metric['format']==LM.AR and metric['authority']=='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY' and metric['physical_state_verified'] is False and metric['physical_support_verified'] is False and metric['production_release'] is False,'wrong metric proof authority')
    verified_stage=RT.numeric_stage(runtime,runtimepin,metric,metricpin)
    proof=metric['proof'];L=proof['layout'];C=proof['constraints']
    need(L['format']=='metric-layout-1' and L['plan_sha256']==C['plan_sha256']==W.sha(plan_raw) and L['plan_semantic_sha256']==C['plan_semantic_sha256']==P['plan_sha256'],'actual metric plan raw/semantic hash drift')
    need(proof['metric_candidate']['layout_sha256']==LM.Q.sha(L) and proof['metric_candidate']['constraints_sha256']==LM.Q.sha(C),'actual independently reviewed numeric metric layout/constraints byte drift')
    need(ST.from_plan(P,L['layout'],environment_surface_materials=LM.stage_materials(proof))==verified_stage['stage'],'ordinary local layout differs from independently reviewed numerical runtime stage')
    return L

def stage_scope(plan_raw,runtime,runtimepin,metric,metricpin,layout,stage):
    L=layout_scope(plan_raw,runtime,runtimepin,metric,metricpin)
    need(L==layout,'ordinary metric-layout differs from exact current local reviewed layout')
    need(stage==RT.numeric_stage(runtime,runtimepin,metric,metricpin),'foreign exact source-local runtime stage/clock')
    # Existing ordinary source-approved admission refuses generic phases,
    # unsupported eye/gaze or body proxies and undeclared assumptions.
    try:S=AN.stage_scope(W.exact_json(plan_raw,'ordinary exact local plan'),L,environment_surface_materials=LM.stage_materials(metric['proof']))
    except (ValueError,KeyError,TypeError) as e:raise PC.Hold('ordinary native source action/phase authority held: '+str(e)) from e
    need(S==stage['stage'],'ordinary approved native stage differs from exact reviewed local source numeric stage')
    return S

def producer(c,i,mode):
    ds=[(st,o) for st in c.project['stages'] for o in st.get('makes',[]) if o.get('id')==i]
    w=OP.WORKER if mode==OP.MODE else WORKER
    want=OP.declaration(i) if mode==OP.MODE else declaration(mode,i)
    need(len(ds)==1 and ds[0][0].get('run')==['{py}',w,mode] and ds[0][1]==want and not ds[0][0].get('diagnostic'),'exact current approved source-local producer required '+i)
    return ds[0]
def prior(c,m,rec,i,mode):
    from gateset import Ctx
    st,o=producer(c,i,mode)
    with MA.stage_scope(m,c.project,mode,o):
        rows=(OP.gate if mode==OP.MODE else gate)(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
        PC.wait(rows and not any(x['verdict'] in ('FAIL','NEEDS REVIEW') for x in rows),'current source-local ordinary predecessor gate held '+i)
def derive(m,c,rec,s,g,mode):
    MA.active(mode)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(mode in MODES and roles(mode,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a.get('draft') is False for _,a in rec.values()),'exact non-draft selected ordinary local roles only')
    PC.wait(m.source_ok(),'current exact original source authority required');PC.approved(c,m,ids)
    by={rec[i][1]['kind']:i for i in ids};pi=by['plan-2'];prior(c,m,rec,pi,OP.MODE);MA.active(mode)
    ps=[i for i in PC.selected(rec[pi][1]) if rec[i][1]['kind']!='code'];need(len(ps)==1 and rec[ps[0]][1]['kind']==RT.PLAN,'missing exact selected runtime source plan')
    ri=ps[0];rp=read(rec,ri);mi=rp['scope']['metric_return']['id'];need(mi in rec and pin(rec,mi)==rp['scope']['metric_return'],'ordinary plan missing exact current same-scene metric return')
    raw=rec[pi][0].read_bytes()
    if mode==LAYOUT:
        need(by[LM.RETURN]==mi,'foreign direct metric return')
        RT.prior_gate(c,m,rec,mi,LM,LM.RETURN);MA.active(mode)
        return layout_scope(raw,rp,pin(rec,ri),read(rec,mi),pin(rec,mi))
    li,si=by['metric-layout'],by[RT.STAGE]
    need({pi,mi}=={i for i in PC.selected(rec[li][1]) if rec[i][1]['kind']!='code'},'ordinary layout exact selected local plan/metric scope differs')
    need({ri,mi}=={i for i in PC.selected(rec[si][1]) if rec[i][1]['kind']!='code'},'runtime stage belongs to another source-local plan/metric return')
    prior(c,m,rec,li,LAYOUT);RT.prior_gate(c,m,rec,si,RT,RT.STAGE);MA.active(mode)
    return stage_scope(raw,rp,pin(rec,ri),read(rec,mi),pin(rec,mi),read(rec,li),read(rec,si))
def declared_scope(project,o,s,g,rec,mode):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong exact ordinary local geometry output')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft ordinary local geometry declaration required')
    return hits[0]
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'explicit separately authorized private local ordinary geometry scope required')
    MA.active(mode);MA.require(m,project,mode,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec,mode)
    d=derive(live,c,rec,selected,guards,mode);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards,mode)==d,'local source/metric/review changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'ordinary local geometry changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as R
    return R.build(mode,False,declared,b,rec,selected,guards)
def applies(c,mode):
    return any(s.get('run')==['{py}',WORKER,mode] and any(o.get('id')==c.id for o in s.get('makes',[])) for s in c.project.get('stages',[]))
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=LAYOUT if a['kind']=='metric-layout' else STAGE
    def row(v,msg):return dict(rule='TSOG-01' if mode==LAYOUT else 'TSOG-02',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently reviewed current source-local ordinary geometry; no physical/visual approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current independent original source, metric and local plan/phase review',checker=WORKER,checker_version=rules(mode),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind'] in ('metric-layout','stage') and a['draft'] is False and applies(c,mode),'wrong ordinary source-local geometry producer or draft')
        MA.active(mode);MA.require(c.m,c.project,mode,declaration(mode,c.id))
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale ordinary local geometry record')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(mode,c.id);st=declared_scope(c.project,o,s,g,rec,mode)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong canonical ordinary local geometry path')
        d=derive(m,c,rec,s,g,mode);need(c.file.read_bytes()==W.canon(d)+b'\n','ordinary local geometry differs from exact independent replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current source-local geometry changed')
        return [row('PASS','exact source-local ordinary documentary geometry and current reviewed native source scope; physical/visual approval separate')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]
REGISTRY=[dict(id=r,gate=g,family='source-local-ordinary-geometry',department='layout',purpose=p,applies_to=['studio'],inputs=['plan-2',LM.RETURN,RT.STAGE,'metric-layout'],unit='artifact',tolerance='exact same source scene, metric documentary review and existing ordinary native action admission',tolerance_source='current original source and independent current metric and semantic review',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual private source approvals and enrolled review unavailable; pure numerical cases do not confer authority',faults=['scene_ordinary_geometry:test_exact_two_source_geometry_and_stage','scene_ordinary_geometry:test_private_scope_refusal']) for r,g,p in [('TSOG-01','layout','ordinary same-source exact reviewed local layout'),('TSOG-02','stage','ordinary same-source strict reviewed native stage')]]
