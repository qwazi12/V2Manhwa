"""Trusted registered per-scene native diagnostic pipeline.
Canonical source, independent readings, approved-side metric constraints and
rig bytes remain exact immutable inputs. Never emits film or shared-world
motion. Local plans/bundles are separate typed roles; all remain draft.
"""
import re
from pathlib import Path
from plan import chapter_scene_native as CN,chapter_scene_record as SR,planner as PP,schema as X,story
from motion import worker as W
RULES='chapter-native-record-1';SCHEDULE='chapter-native-schedule';LOCAL='chapter-native-local-plan';BUNDLE='chapter-native-scene-bundle';PLACEMENT='chapter-native-placement';MODES=(SCHEDULE,LOCAL,BUNDLE,PLACEMENT)
class Refused(ValueError):pass
def need(x,msg):
    if not x:raise Refused(msg)
def canon(d):return W.canon(d)+b'\n'
def out_id(mode,scene=None):return mode if scene is None else scene+'-'+mode
def declaration(mode,o):
    need(mode in MODES and type(o) is dict and set(o)=={'id','kind','path'} and o['kind']==mode and o['path']==o['id']+'.json','exact native scene output required')
    if mode in (LOCAL,BUNDLE):
        m=re.fullmatch(r'(scene-[0-9]{3})-'+mode,o['id']);need(m is not None,'native local scene ID required');return m.group(1)
    need(o['id']==mode,'wrong chapter-level native record ID');return None

def visible(m,ids):return [i for i in ids if m.d['artifacts'][i]['kind']!='code']
def direct(m,i):return visible(m,[r['id'] for r in m.d['artifacts'][i]['parents']])
def typed(m,ids,K):
    if K=='skeleton':return [i for i in ids if m.d['artifacts'][i]['kind']==K]
    hits=[i for i in ids if m.d['artifacts'][i]['kind']==K];need(len(hits)==1,'exact one selected '+K);return hits[0]
def read(m,i):return W.exact_json(m.file(i).read_bytes(),i)
def exact(m,i,d):need(m.file(i).read_bytes()==canon(d),'registered '+i+' differs from current exact independent replay')

def source_selected(m,root,project,ids):
    from studio import source_normalization as SN
    from series import research_record as RR
    from series import chapter_coverage_record as COV
    ids=visible(m,ids);r=SR.classify(m,ids);base={'package','chapter-source-record','story-source','story-reading','series-research'};need(set(r) in (base|{'candidate'},base|{SR.SOURCE,COV.KIND}),'native schedule needs exact canonical source, independent normalized reading and typed research, plus legacy candidate or current source/coverage replay')
    q=SR.package(m,root,project,r);src=r['story-source'];read_id=r['story-reading'];rr=r['series-research']
    need({r['package'],r['chapter-source-record']}==set(direct(m,rr)),'research scope does not match current native schedule source');SR.verified(m,root,project,rr,RR.gate)
    need({r['package'],r['chapter-source-record']}<=set(direct(m,src)) and {src,r['package']}<=set(direct(m,read_id)),'normalized source and independent reader ancestry mismatch');SR.verified(m,root,project,src,SN.source_gate);SR.verified(m,root,project,read_id,SN.reading_gate)
    R=read(m,read_id);S=read(m,src)
    if 'candidate' in r:P=read(m,r['candidate'])
    else:
        i=r[SR.SOURCE];cov=r[COV.KIND];A=m.d['artifacts'];need(A[i]['draft'] and A[cov]['draft'],'chapter source-local scope is draft only')
        need(set(direct(m,i))=={r['package'],r['chapter-source-record'],src,read_id},'exact natural chapter semantic source parent set required')
        source=SR.source_selected(m,root,project,direct(m,i));exact(m,i,source);P=source['plan']
        covids=direct(m,cov);need({r['package'],r['chapter-source-record'],rr,i}<=set(covids) and len(covids)==5,'coverage not from exact chapter source-local scene scope')
        covered=COV.selected(m,root,project,covids);exact(m,cov,covered);need(covered['source_plan_sha256']==P['plan_sha256'] and covered['request_sha256']==q['request_sha256'] and covered['assembly_sha256'] and not any(x['verdict']=='FAIL' for x in covered['coverage']['findings']+covered['semantic_findings']),'source-local chapter panel coverage failed or foreign')
    current={k:X.sha(W.exact_json((Path(X.HERE)/(k+'.json')).read_bytes(),'current '+k+' library')) for k in ('actions','camera','lexicon')};need(current==X.library_sha(),'planner library changed')
    need(S==story.text_source(q['text'],'typed story') and not R['unresolved'],'source not exact independently grounded chapter')
    need(PP.make(S,reading=R,delivery_rates=(24,48,60))==P,'natural source candidate differs from actual independent compared reading')
    out=CN.propose_schedule(P,R,q);need(out['production_blocking'],'native schedule cannot claim production approval');return out

def schedule_record(m,root,project,i):
    a=m.d['artifacts'][i];need(a['kind']==SCHEDULE and a['draft'],'native chapter schedule must be draft');d=source_selected(m,root,project,direct(m,i));exact(m,i,d);need(d['status']=='NEEDS REVIEW' and not d['unresolved'],'native scene scheduling unresolved');return d

def local_selected(m,root,project,ids,scene):
    ids=visible(m,ids);need(len(ids)==1,'native local plan only from selected current schedule');i=typed(m,ids,SCHEDULE);d=schedule_record(m,root,project,i);hits=[s for s in d['scenes'] if s['scene']==scene];need(len(hits)==1,'foreign scene ID');s=hits[0];return dict(format='chapter-native-local-plan-record-1',schedule_sha256=d['schedule_sha256'],scene=s,production_blocking=True)

def local_record(m,root,project,i):
    a=m.d['artifacts'][i];need(a['kind']==LOCAL and a['draft'],'native local plan is draft only');scene=declaration(LOCAL,dict(id=i,kind=LOCAL,path=i+'.json'));d=local_selected(m,root,project,direct(m,i),scene);exact(m,i,d);return d

def bundle_inputs(m,root,project,ids,scene):
    ids=visible(m,ids);i=typed(m,ids,LOCAL);one=local_record(m,root,project,i);need(one['scene']['scene']==scene,'wrong-scene local plan')
    rigs=typed(m,ids,'skeleton');raw=[i for i in ids if m.d['artifacts'][i]['kind']=='data'];need(rigs and len(raw)==1 and set(ids)=={i,*rigs,*raw},'exact local plan, independent metric data and typed rig scope required')
    metric=read(m,raw[0]);need(metric.get('format')=='metric-scene-constraints-1','exact metric scene constraint format required')
    # Existing metric contract's skeleton role uses the caller-approved key
    # and exact hash, not arbitrary artifact names or a guessed rig mapping.
    wanted={}
    for who,d in metric['actors'].items():
        key=d['skeleton'];h=d['skeleton_sha256'];need(key not in wanted or wanted[key]==h,'same rig key with mismatching exact actor skeleton');wanted[key]=h
    paths={}
    for key,h in wanted.items():
        matches=[r for r in rigs if m.d['artifacts'][r]['sha256']==h];need(len(matches)==1,'metric actor rig missing/ambiguous');paths[key]=str(m.file(matches[0]).resolve())
    need({m.d['artifacts'][r]['sha256'] for r in rigs}==set(wanted.values()) and len(rigs)==len(set(wanted.values())),'extra or duplicate selected rig')
    return one,dict(metric=metric,skeleton_paths=paths)

def bundle_selected(m,root,project,ids,scene):
    one,a=bundle_inputs(m,root,project,ids,scene);d=CN.numerical_scene(one['scene'],a['metric'],a['skeleton_paths']);return dict(format='chapter-native-scene-bundle-record-1',schedule_sha256=one['schedule_sha256'],scene=scene,bundle=d,production_blocking=True)

def placement_selected(m,root,project,ids):
    ids=visible(m,ids);i=typed(m,ids,SCHEDULE);schedule=schedule_record(m,root,project,i);bundles=[j for j in ids if m.d['artifacts'][j]['kind']==BUNDLE];need(set(ids)=={i,*bundles},'unexpected selected placement role')
    want=[out_id(BUNDLE,s['scene']) for s in schedule['scenes']];need(set(bundles)==set(want) and len(bundles)==len(want),'missing or duplicate exact scene bundles');values=[];inputs={}
    for s,j in zip(schedule['scenes'],want):
        a=m.d['artifacts'][j];need(a['draft'],'bundle must be draft');scene=declaration(BUNDLE,dict(id=j,kind=BUNDLE,path=j+'.json'));one,auth=bundle_inputs(m,root,project,direct(m,j),scene);need(one['schedule_sha256']==schedule['schedule_sha256'],'bundle from different schedule')
        d=read(m,j);need(set(d)=={'format','schedule_sha256','scene','bundle','production_blocking'} and d['format']=='chapter-native-scene-bundle-record-1' and d['scene']==scene and d['schedule_sha256']==schedule['schedule_sha256'] and d['production_blocking'] is True,'wrong exact scene bundle envelope');values.append(d['bundle']);inputs[scene]=auth
    return CN.join_numerical(schedule,values,inputs)

def selected(m,root,project,ids,mode,scene=None):
    return source_selected(m,root,project,ids) if mode==SCHEDULE else local_selected(m,root,project,ids,scene) if mode==LOCAL else bundle_selected(m,root,project,ids,scene) if mode==BUNDLE else placement_selected(m,root,project,ids)

def row(c,rule,v,msg,kind='measured'):
    a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independent current canonical scene input, native numerical replay, separate world scope; no media approval',evidence=dict(kind=kind,source='actual registered independent source and scene-native replay',checker='plan/chapter_native_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def gate(c):
    from world import state_gate as WG
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule={SCHEDULE:'CNS-01',LOCAL:'CNS-02',BUNDLE:'CNS-03',PLACEMENT:'CNS-04'}[mode]
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['draft'],'chapter-local native record is diagnostic only');scene=declaration(mode,dict(id=c.id,kind=mode,path=c.id+'.json'));d=selected(m,c.root,c.project,direct(m,c.id),mode,scene);exact(m,c.id,d);need(WG.snapshot(c)[1]==S,'native scene source/metric/rig scope changed')
        return [row(c,rule,'PASS','exact independent currently registered native scene replay'),row(c,'CNS-05','NEEDS REVIEW','separate source continuity, world directives, measured narration and rendered visual/audio still required','declared')]
    except (Exception,SystemExit) as e:return [row(c,rule,'FAIL',str(e))]
def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,mode,code_only=True):
    from finish import production_cel_worker as CW,production_cels as PC
    scene=declaration(mode,declared)
    if code_only:need(output is None,'code only cannot write');return dict(format=RULES,production_eligible=False)
    hits=[s for s in project['stages'] if declared in s.get('makes',[])];need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0]['run']==['{py}','plan/chapter_native_record.py',mode] and hits[0]['makes']==[declared],'native scene must remain draft')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected_ids,guards);ids=visible(live,selected_ids);need(ids==hits[0]['inputs'],'native scene selected scope differs');d=selected(live,root,project,ids,mode,scene);raw=canon(d)
    def fresh():
        _,_,now=CW.selected_tree(live,root,project,selected_ids,guards);need(now==rec,'native scene selected/guard ancestry changed')
        # Check current source permission even if the numerical output is large.
        if mode==SCHEDULE:again=source_selected(live,root,project,ids);need(canon(again)==raw,'source schedule changed')
        elif mode==LOCAL:need(canon(local_selected(live,root,project,ids,scene))==raw,'local source changed')
        elif mode==BUNDLE:bundle_inputs(live,root,project,ids,scene)
        else:schedule_record(live,root,project,typed(live,ids,SCHEDULE))
    f=p/declared['path'];fresh();W.atomic_output(p,{declared['path']:raw})
    try:fresh();need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'staged scene record changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output=dict(declared,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected_ids],guards=[PC.pin(rec[i][1]) for i in guards],production_release=False,production_eligible=False)
REGISTRY=[dict(id=i,family='chapter-native-scenes',purpose=p,applies_to=['studio'],inputs=list(MODES),unit='item',tolerance='exact source/metric/rig and local numerical scene replay',tolerance_source='chapter canonical source and actual native solver',department='planning',severity='blocking',checker='plan/chapter_native_record.py:gate',controls=['f5_scene_native_routes:test_actual_registered_native_scenes'],faults=['f5_scene_native_routes:test_swapped_metric_or_foreign_scene_held']) for i,p in [('CNS-01','exact new natural scene schedule from independent canonical source'),('CNS-02','exact source projection and per-scene local plan'),('CNS-03','independent exact per-scene layout, rig, native motion and camera bundle'),('CNS-04','replay and place all local clocks, never stitch unrelated physical worlds'),('CNS-05','cross-world source/metric continuity, narration and rendered checks remain owed')]]
