"""Registered exact scene world and episode edit-continuity records.
All outputs draft. Native independent authoring and current source replay are
required; no shared world-space physical interpolation or media execution.
"""
import re
from pathlib import Path
from world import chapter_scene_world as SCW
from plan import chapter_native_record as NR
from motion import worker as W
RULES='chapter-scene-world-record-1';WORLD='chapter-native-scene-world';EPISODE='chapter-native-episode-world';MODES=(WORLD,EPISODE)
class Refused(ValueError):pass
def need(x,msg):
    if not x:raise Refused(msg)
def canon(d):return W.canon(d)+b'\n'
def out_id(scene):return scene+'-'+WORLD
def declaration(mode,o):
    need(mode in MODES and type(o) is dict and set(o)=={'id','kind','path'} and o['kind']==mode and o['path']==o['id']+'.json','exact scene world declaration required')
    if mode==WORLD:
        m=re.fullmatch(r'(scene-[0-9]{3})-'+WORLD,o['id']);need(m is not None,'exact scene ID required');return m.group(1)
    need(o['id']==EPISODE,'wrong episode world output');return None

def world_selected(m,root,project,ids,scene):
    from world import continuity_directives as CD
    ids=NR.visible(m,ids);i=NR.typed(m,ids,NR.BUNDLE);need(m.d['artifacts'][i]['draft'] and i==NR.out_id(NR.BUNDLE,scene),'wrong scene-native bundle')
    selected=NR.direct(m,i);one,inputs=NR.bundle_inputs(m,root,project,selected,scene);expected=NR.bundle_selected(m,root,project,selected,scene);NR.exact(m,i,expected)
    author=None;audio=None;alignment=None;seen=set()
    for j in ids:
        if j==i:continue
        need(m.d['artifacts'][j]['kind']=='data','foreign direct world author role');d=NR.read(m,j);f=d.get('format');need(f not in seen,'duplicate world author role');seen.add(f)
        if f==CD.FORMAT:author=d
        elif f=='audio-intent-1':audio=d
        elif f=='narration-aligned-timing-1':alignment=d
        else:raise Refused('foreign scene world author format')
    need(author is not None and (alignment is None or audio is not None),'exact independently authored world state required, alignment requires explicit intent')
    rig_bytes={W.sha(Path(p).read_bytes()):Path(p).read_bytes() for p in inputs['skeleton_paths'].values()}
    d=SCW.compile_scene(one['scene'],expected['bundle'],author,rig_bytes,audio_intent=audio,alignment=alignment)
    return dict(format='chapter-native-scene-world-record-1',schedule_sha256=one['schedule_sha256'],scene=scene,world=d,production_blocking=True)

def world_record(m,root,project,i):
    need(m.d['artifacts'][i]['kind']==WORLD and m.d['artifacts'][i]['draft'],'world record must be diagnostic');scene=declaration(WORLD,dict(id=i,kind=WORLD,path=i+'.json'));d=world_selected(m,root,project,NR.direct(m,i),scene);NR.exact(m,i,d);return d

def episode_selected(m,root,project,ids):
    ids=NR.visible(m,ids);si=NR.typed(m,ids,NR.SCHEDULE);pi=NR.typed(m,ids,NR.PLACEMENT);schedule=NR.schedule_record(m,root,project,si);need(m.d['artifacts'][pi]['draft'] and si in NR.direct(m,pi),'episode placement lacks exact schedule scope')
    # Real placement gate recomputes every separate native solve before using
    # its global edit clock. World records independently match the same
    # registered per-scene bundles and authoring records.
    placement=NR.placement_selected(m,root,project,NR.direct(m,pi));NR.exact(m,pi,placement)
    worlds=[i for i in ids if m.d['artifacts'][i]['kind']==WORLD];want=[out_id(s['scene']) for s in schedule['scenes']];need(set(worlds)==set(want) and len(worlds)==len(want),'episode scope requires exactly one world per current scene')
    other=[i for i in ids if i not in {si,pi,*worlds}];need(len(other)<=1 and all(m.d['artifacts'][i]['kind']=='data' for i in other),'foreign episode continuity author role')
    tr=NR.read(m,other[0]) if other else None;values=[]
    for s,i in zip(schedule['scenes'],want):
        d=world_record(m,root,project,i);need(d['schedule_sha256']==schedule['schedule_sha256'],'world from different source schedule');bundle=NR.out_id(NR.BUNDLE,s['scene']);need(bundle in NR.direct(m,pi) and bundle in NR.direct(m,i),'episode world not from exact native placed scene bundle');values.append(d['world'])
    return SCW.episode(schedule,placement,values,transitions=tr)

def derive(m,root,project,ids,mode,scene=None):return world_selected(m,root,project,ids,scene) if mode==WORLD else episode_selected(m,root,project,ids)
def row(c,rule,v,msg,kind='measured'):
    a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current per-scene native source world and independent authoring; no cross-world coordinate interpolation or production approval',evidence=dict(kind=kind,source='independent registered source, rig, geometry, native world and camera replay',checker='world/chapter_scene_world_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def gate(c):
    from world import state_gate as WG
    rule='CSW-01' if c.m.d['artifacts'][c.id]['kind']==WORLD else 'CSW-02'
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];mode=a['kind'];need(a['draft'],'world/episode record must remain diagnostic');scene=declaration(mode,dict(id=c.id,kind=mode,path=c.id+'.json'));d=derive(m,c.root,c.project,NR.direct(m,c.id),mode,scene);NR.exact(m,c.id,d);need(WG.snapshot(c)[1]==S,'scene world registered ancestry changed')
        rows=[row(c,rule,'PASS','current exact scene world and edit scope independently replayed')]
        # Do not turn genuine measured local world/actor/air faults into a
        # generic review label. The episode retains exact per-world holds.
        if mode==WORLD:
            w=d['world'];f=w['actor_visibility_findings']+w['world']['world']['tracks'].get('actor_findings',[])+w['world']['world']['tracks'].get('air_findings',[])
            rows.extend(row(c,'CSW-03','FAIL',r['rule']+': '+str(r.get('observed',''))) for r in f if r['verdict']=='FAIL')
        else:
            for w in d['world_holds']:
                for h in w['holds']:
                    f=h.get('detail',{});need(isinstance(f,dict),'malformed held finding')
                    if f.get('verdict')=='FAIL':rows.append(row(c,'CSW-03','FAIL',w['scene']+': '+str(f.get('rule'))+': '+str(f.get('observed'))))
        rows.append(row(c,'CSW-04','NEEDS REVIEW','cross-scene transit/elapsed/state and approved material/actual source visual/narration review remain owed','declared'));return rows
    except (Exception,SystemExit) as e:return [row(c,rule,'FAIL',str(e))]
def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,mode,code_only=True):
    from finish import production_cel_worker as CW,production_cels as PC
    scene=declaration(mode,declared)
    if code_only:need(output is None,'code-only cannot write');return dict(format=RULES,production_eligible=False)
    hits=[s for s in project['stages'] if declared in s.get('makes',[])];need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0]['run']==['{py}','world/chapter_scene_world_record.py',mode] and hits[0]['makes']==[declared],'scene world must remain exact draft')
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected_ids,guards);ids=NR.visible(live,selected_ids);need(ids==hits[0]['inputs'],'scene world selected scope differs');d=derive(live,root,project,ids,mode,scene);raw=canon(d)
    def fresh():
        _,_,now=CW.selected_tree(live,root,project,selected_ids,guards);need(now==rec,'scene world selected/guard ancestry changed')
        # Recheck exact live source permission without another full numerical
        # solve at every byte write; gate publishes only after independent
        # numerical/author replay against actual output bytes.
        if mode==WORLD:
            i=NR.typed(live,ids,NR.BUNDLE);NR.bundle_inputs(live,root,project,NR.direct(live,i),scene)
        else:NR.schedule_record(live,root,project,NR.typed(live,ids,NR.SCHEDULE))
    fresh();W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:fresh();need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'staged scene world changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output=dict(declared,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected_ids],guards=[PC.pin(rec[i][1]) for i in guards],production_release=False,production_eligible=False)
REGISTRY=[dict(id=i,family='chapter-scene-world',purpose=p,applies_to=['studio'],inputs=list(MODES),unit='item',tolerance='exact native source world, rig, authoring, shot scope and registered edit replay',tolerance_source='actual local source state and motion/visibility',department='world',severity='blocking',checker='world/chapter_scene_world_record.py:gate',controls=['f5_scene_world_routes:test_actual_scene_world_factory_graph'],faults=['f5_scene_world_routes:test_foreign_scene_world_or_transition_refused']) for i,p in [('CSW-01','exact per-scene independent world and camera visibility replay'),('CSW-02','exact episode-local world and cross-scene state/edit continuity'),('CSW-03','actual measured actor/air failure cannot be overridden'),('CSW-04','elapsed time, transit, narration and visual review remain held')]]
