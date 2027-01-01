"""Private same-source ordinary motion/camera using existing strict native solver.

Selected source-local plan, approved metric layout/stage and actual current
source-local actor asset binding. No diagnostic candidate, no invented
physiology, physical calibration or visual proof. Ordinary strict F3/BND/
continuous source gates remain mandatory; camera cannot use held motion.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from motion import scene_ordinary_geometry as G,approved_native as AN,worker as W
from studio import media_authority as MA,role_output as RO
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='motion/scene_ordinary_motion.py'
MOTION='approved-scene-ordinary-motion';CAMERA='approved-scene-ordinary-camera';MODES=(MOTION,CAMERA)
ACTOR='approved-scene-ordinary-actor-binding';CHAPTER_ACTOR='approved-chapter-scene-ordinary-actor-binding'
need=PC.need

def rules(mode):return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid exact ordinary local native ID')
    return dict(id=i,kind='motion' if mode==MOTION else 'camera',path=RO.scoped(i,'motion.json' if mode==MOTION else 'camera.json'))
def roles(mode,kinds):
    q=Counter(kinds);r=q.pop('skeleton',0)
    actor=q.pop(ACTOR,0);chapter=q.pop(CHAPTER_ACTOR,0)
    if actor+chapter!=1:return False
    if mode==MOTION:
        h=q.pop('character-sheet',0);a=q.pop('articulation',0)
        return r>=1 and h==a==r and q==Counter({'plan-2':1,'metric-layout':1,'stage':1,'data':1})
    return mode==CAMERA and r>=1 and q==Counter({'plan-2':1,'stage':1,'motion':1})
def guard_roles(mode,kinds,rigs=None):
    q=Counter(kinds)
    if mode==MOTION:return set(q)<= {'data'}
    # Exact source turn qualification (if ever needed) is independently
    # checked by native AN.camera; the current local stage otherwise holds it.
    from motion import grounded_turn_force_authority as GTRF
    return mode==CAMERA and set(q)<= {'articulation',GTRF.KIND} and (rigs is None or rigs>=1 and q['articulation']==rigs) and q[GTRF.KIND]<=1
def read(rec,i):return G.read(rec,i)
def pin(rec,i):return G.pin(rec,i)
def origin(rec,p):
    from motion import chapter_scene_runtime as CRT
    a=rec[p][1];hits=[i for i in PC.selected(a) if rec[i][1]['kind'] in (G.RT.PLAN,CRT.PLAN)]
    need(len(hits)<=1,'mixed chapter/original source-local runtime plan')
    if not hits:return None
    # A local source plan has exactly one direct semantic runtime parent.
    need({i for i in PC.selected(a) if rec[i][1]['kind']!='code'}==set(hits),'foreign semantic role in source local plan')
    return 'chapter' if rec[hits[0]][1]['kind']==CRT.PLAN else 'original'
def local_plan(rec,p):return origin(rec,p) is not None
def actor_kind(rec,p):
    q=origin(rec,p)
    return CHAPTER_ACTOR if q=='chapter' else ACTOR if q=='original' else None
def local_modules(rec,p):
    q=origin(rec,p);need(q is not None,'exact current source-local runtime origin required')
    if q=='chapter':
        from studio import chapter_scene_ordinary as C
        from assets import chapter_scene_ordinary_actor_binding as AB
        return C,C.RT,C.LM,C.PLAN,AB
    from assets import scene_ordinary_actor_binding as AB
    return G,G.RT,G.LM,G.OP.MODE,AB
def local_layout(m,c,rec,p,l):
    MA.active(*MODES)
    F,RT,LM,_,AB=local_modules(rec,p)
    ids=[i for i in PC.selected(rec[l][1]) if rec[i][1]['kind']!='code'];mi=[i for i in ids if rec[i][1]['kind']==LM.RETURN]
    need(len(mi)==1 and set(ids)=={p,mi[0]},'exact same local origin plan and metric return')
    F.prior(c,m,rec,l,F.LAYOUT);MA.active(*MODES)
    rp=[i for i in PC.selected(rec[p][1]) if rec[i][1]['kind']==RT.PLAN];need(len(rp)==1,'exact source runtime plan')
    d=read(rec,rp[0]);need(d['scope']['metric_return']==pin(rec,mi[0]),'foreign local metric return')
    return read(rec,l),read(rec,mi[0])['proof']['constraints'],d,read(rec,mi[0])
def local_stage(m,c,rec,p,l,s):
    MA.active(*MODES);F,RT,LM,_,AB=local_modules(rec,p)
    ids=[i for i in PC.selected(rec[s][1]) if rec[i][1]['kind']!='code'];rs=[i for i in ids if rec[i][1]['kind']==RT.STAGE]
    need(len(rs)==1 and set(ids)=={p,l,rs[0]},'exact same current ordinary local stage source role')
    F.prior(c,m,rec,s,F.STAGE);MA.active(*MODES)
    return read(rec,s)
def actor_scope(m,c,rec,p,l,s,selected,rigs,sheets=None,arts=None):
    MA.active(*MODES);F,RT,LM,_,AB=local_modules(rec,p);kind=actor_kind(rec,p)
    hit=[i for i in selected if rec[i][1]['kind']==kind]
    need(len(hit)==1 and not any(rec[i][1]['kind'] in (ACTOR,CHAPTER_ACTOR) and rec[i][1]['kind']!=kind for i in selected),'exact selected origin-matched local source actor binding required')
    i=hit[0];a=rec[i][1];need(not a['draft'],'draft actor source binding refused')
    L,C,runtime,metric=local_layout(m,c,rec,p,l);r=runtime['scope']
    work=read(rec,r['work']['id']);key='actor_binding' if kind==CHAPTER_ACTOR else 'intrinsic'
    need(pin(rec,work[key]['id'])==work[key],'foreign current source intrinsic')
    j=next(q for q in work['scenes'] if q['scene']==r['scene']);inf=read(rec,work[key]['id'])
    want={q['source_entity']:q for q in j['actor_intrinsics']};current={q['source_entity']:q for q in inf['actors'] if q['source_entity'] in want}
    if kind==CHAPTER_ACTOR:
        _,current=AB.local_actor_scope(work,pin(rec,r['work']['id']),inf,pin(rec,work[key]['id']),r)
    need(set(L['layout']['people'])==set(want)==set(current)==set(C['actors']),'wrong actual source-local actor roster')
    need(set(rigs)=={q['rig']['id'] for q in want.values()} and all(pin(rec,q['rig']['id'])==q['rig']==current[x]['rig'] for x,q in want.items()),'foreign current local selected skeleton')
    if sheets is not None:need(set(sheets)=={q['sheet']['id'] for q in current.values()} and all(pin(rec,q['sheet']['id'])==q['sheet'] for q in current.values()),'foreign exact current local selected character sheet')
    if arts is not None:need(set(arts)=={q['articulation']['id'] for q in current.values()} and all(pin(rec,q['articulation']['id'])==q['articulation'] for q in current.values()),'foreign exact current local selected articulation')
    with MA.stage_scope(m,c.project,AB.MODE,AB.declaration(i)):
        by=AB.motion_scope(c,m,rec,i,p,l,s,rigs,sheets,arts) if sheets is not None else AB.current_binding(c,m,rec,i,p,l,s)
    MA.active(*MODES)
    need(set(by)==set(want) and all(by[x]['rig']==want[x]['rig'] and by[x]['rig_key']==C['actors'][x]['skeleton'] for x in by),'current independently validated actor binding differs from canonical local rig scope')
    mapping={v['skeleton']:want[x]['rig']['id'] for x,v in C['actors'].items()}
    need(len(mapping)==len(rigs) and set(mapping.values())==set(rigs) and all(C['actors'][x]['skeleton_sha256']==q['rig']['sha256'] for x,q in want.items()),'foreign local rig logical mapping')
    return i,mapping
def declared_scope(project,o,s,g,rec,mode):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong exact local native output')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,mode]]
    semantic=[i for i in g if rec[i][1]['kind']!='code']
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and set(hits[0].get('guard_inputs',[]))==set(semantic) and guard_roles(mode,(rec[i][1]['kind'] for i in semantic),rigs=sum(rec[i][1]['kind']=='skeleton' for i in s)),'exact local native source/guard declaration required')
    return hits[0]
def derive(m,c,rec,s,g,mode):
    MA.active(mode)
    ids=[i for i in s if rec[i][1]['kind']!='code'];p=[i for i in ids if rec[i][1]['kind']=='plan-2']
    need(mode in MODES and roles(mode,(rec[i][1]['kind'] for i in ids)) and guard_roles(mode,(rec[i][1]['kind'] for i in g if rec[i][1]['kind']!='code'),rigs=sum(rec[i][1]['kind']=='skeleton' for i in ids)) and all(a.get('draft') is False for _,a in rec.values()) and len(p)==1 and local_plan(rec,p[0]),'exact current selected source-local ordinary role and physical/rig guard scope required')
    need(sum(rec[i][1]['kind']==actor_kind(rec,p[0]) for i in ids)==1,'foreign source-origin ordinary actor binding')
    return AN.derive(m,c,rec,s,g,AN.MOTION if mode==MOTION else AN.CAMERA)

def refresh_authority(n,ct,re,selected,guards,mode,d,result_id):
    AN.AAG.approved_inputs(n,ct,re,selected,guards)
    # Revalidate actual source calibration and all current private source
    # scopes before publication. Independent native gate re-solves motion.
    if mode==MOTION:
        from world import prop_calibration as PCAL,swept_body_authority as SBA,swept_world_authority as SWA,swept_contact_authority as SCA
        br,wr,cr=SBA.guard_roster(re,guards),SWA.guard_roster(re,guards),SCA.guard_roster(re,guards)
        need(not (br&wr or br&cr or wr&cr),'aliased exact source calibration roles')
        bs=SBA.review_scope(n,ct,re,selected,guards,result_id=result_id);ws=SWA.review_scope(n,ct,re,selected,guards,result_id=result_id)
        SCA.review_scope(n,ct,re,selected,guards,ws,body=bs,result_id=result_id,check_body=True)
        PCAL.review_scope(n,re,selected,[i for i in guards if i not in br|wr|cr],result_id=result_id,strict=True)
        if bs is not None:need(SBA.commitment(d)==bs['expected_motion'],'motion differs from current reviewed continuous source path')
        if ws is not None:need(SBA.commitment(d)==ws['expected_motion'],'motion differs from current reviewed world path')
        n.keep_events()

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'explicit separately authorized private ordinary native source scope required')
    MA.active(mode);MA.require(m,project,mode,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec,mode);c.id=declared['id']
    d=derive(live,c,rec,selected,guards,mode);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec,'current local native source changed');ct.id=declared['id'];refresh_authority(n,ct,re,selected,guards,mode,d,declared['id'])
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'ordinary local native output changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as R
    return R.build(mode,False,declared,b,rec,selected,guards)
def applies(c,mode):
    return any(s.get('run')==['{py}',WORKER,mode] and any(o.get('id')==c.id for o in s.get('makes',[])) for s in getattr(c,'project',{}).get('stages',[]))
def local_context(c):
    from motion import chapter_scene_runtime as CRT
    A=c.m.d['artifacts'];return any(A[q['id']]['kind']=='plan-2' and any(A[x['id']]['kind'] in (G.RT.PLAN,CRT.PLAN) for x in A[q['id']]['parents']) for q in A[c.id]['parents'])
def rederive(c,mode):
    a=c.m.d['artifacts'][c.id];need(a['draft'] is False and applies(c,mode),'wrong exact ordinary source-local native producer')
    MA.active(mode);MA.require(c.m,c.project,mode,declaration(mode,c.id))
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale ordinary local native record')
    s=PC.selected(a);g=PC.guarded(a);o=declaration(mode,c.id);st=declared_scope(c.project,o,s,g,rec,mode)
    rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
    need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong canonical ordinary local native path')
    d=derive(m,c,rec,s,g,mode);need(c.file.read_bytes()==W.canon(d)+b'\n','ordinary local native output differs from exact independent replay')
    need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current source-local native scope changed')
    return d
def camera_gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return dict(rule='TSOM-02',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact same-source current native camera numerical replay and independent geometry checks; no visual approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current independently approved source-local motion, source actor/rig and existing camera solver',checker=WORKER,checker_version=rules(CAMERA),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:rederive(c,CAMERA);return [row('PASS','exact approved current source-local motion and camera replay; no actual visual observation')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

REGISTRY=[dict(id='TSOM-02',gate='camera',family='source-local-ordinary-motion',department='camera',purpose='exact current independently approved same-source local native motion and camera numerical solve replay',applies_to=['studio'],inputs=['plan-2','stage','motion','skeleton',ACTOR],unit='artifact',tolerance='exact source-local identity/clock/actor binding, ordinary numerical solve',tolerance_source='current original independent source and existing ordinary native gates',severity='blocking',checker=WORKER+':camera_gate',controls=[],no_control_reason='actual enrolled source/actor/physical art authority unavailable',faults=['scene_ordinary_motion:test_private_scope_refusal','scene_ordinary_motion:test_source_local_role_roster'])]
