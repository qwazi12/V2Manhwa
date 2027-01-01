"""Ordinary diagnostic typed scene sound work; no audio file or renderer."""
from pathlib import Path
from manifest import Manifest
from plan import story_scene_join_record as J,story_scene_native_candidate as N
from finish import source_scene_sound_join as S,production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import role_output as RO
from world import precipitation_coordinator as TREE
from gates import voice
WORKER='finish/source_scene_sound_record.py'
KIND=MODE='typed-story-scene-sound-work'
RULES=KIND+'-1'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid scene sound work identity')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))

def roles(kinds):
    k=list(kinds);return len(k)>=4 and k[:2]==[J.KIND,'audio-intent'] and all(x==N.KIND for x in k[2:])

def doc(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact selected scene sound metadata')
def pin(rec,i):return PC.pin(rec[i][1])
def gate_rows(c,m,rec,i,fn,rules):
    from gateset import Ctx
    rows=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i))
    need([(x['rule'],x['verdict']) for x in rows]==rules,'exact independent existing scene gate replay refused: '+i)

def derive(m,c,rec,selected,guards):
    need(m.source_ok(),'current owner source authorization required')
    ids=[i for i in selected if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and len(ids)==len(set(ids)) and not [i for i in guards if rec[i][1]['kind']!='code'],'exact joined scene/global audio intent/current local candidate roster required')
    ji,ai,*nn=ids
    need([i for i,a in m.d['artifacts'].items() if a['kind']=='audio-intent']==[ai] and not rec[ai][1].get('draft'),'one exact current global audio-intent required; no per-scene override')
    need(not PC.selected(rec[ai][1]) and not PC.guarded(rec[ai][1]),'global audio intent must be exact explicit original root')
    gate_rows(c,m,rec,ji,J.gate,[('TSC-01','PASS'),('TSC-02','NEEDS REVIEW')])
    from gateset import Ctx
    vr=voice.intent(Ctx(c.root,c.project,rec[ai][0],m=m,id=ai));need(vr and vr[0]['rule']=='NAR-01' and vr[0]['verdict']=='PASS','global audio-intent review refused')
    intent=doc(rec,ai)
    need('mix_requirements' not in intent,'global mix requirements need exact independently supplied scene projection; no silent omission or retime')
    link=doc(rec,ji);need(rec[ji][1]['draft'] and link['format']==J.RULES and link['source_event']==m.d['source']['event'],'stale exact source join authority')
    jobs=doc(rec,link['jobs']['id']);assembly=doc(rec,link['assembly']['id'])
    src=doc(rec,link['source']['id']);reading=doc(rec,link['reading']['id'])
    need(all(link[k]==pin(rec,link[k]['id']) for k in ('jobs','assembly','source','reading')),'stale exact scene/source ancestor')
    A=assembly['assembly'];roster=jobs['roster'];join=link['join']
    need(len(nn)==len(roster['scenes']),'missing or foreign current native scene result')
    inputs=[];pins=[]
    for i,job in zip(nn,roster['scenes']):
        gate_rows(c,m,rec,i,N.gate,[('TSN-01','PASS'),('TSN-02','NEEDS REVIEW')])
        native=doc(rec,i)
        need(rec[i][1]['draft'] and native['format']==N.RULES and native['production_blocking'] is True and native['source_event']==link['source_event'] and all(native[k]==link[k] for k in ('source','reading','jobs')) and native['scene']==job['scene'] and native['job_sha256']==job['job_sha256'] and native['editorial_window']==job['window'],'foreign local native candidate or source scene job')
        direct=set(PC.selected(rec[i][1]));rigs={}
        for actor in native['stage']['people']:
            who=actor['id'];r=native['rigs'][actor['skeleton']];rid=r['id']
            need(rid in direct and rec[rid][1]['kind']=='skeleton' and r==pin(rec,rid),'foreign exact scene-local native rig role')
            rigs[who]=rec[rid][0].read_bytes()
        # Global explicit narrator/wordless intent carries into each local
        # scene only as a work request. No independent local wind field exists
        # for the embedded native candidate: None is unknown, never calm.
        inputs.append(dict(scene=job['scene'],job_sha256=job['job_sha256'],stage=native['stage'],motion=native['motion'],camera=native['camera'],rigs=rigs,audio_intent=intent,wind=None))
        pins.append(dict(scene=job['scene'],native=pin(rec,i),job_sha256=job['job_sha256']))
    work=S.derive(src,reading,A,roster,join,inputs)
    return dict(format=RULES,source_event=link['source_event'],join=pin(rec,ji),global_audio_intent=pin(rec,ai),
        native_scenes=pins,source=link['source'],reading=link['reading'],jobs=link['jobs'],
        work=work,holds=['INDEPENDENT_SCENE_LOCAL_WIND_AND_ACOUSTIC_MATERIAL_AUTHORITY','GLOBAL_ORIGINAL_NARRATION_ALIGNMENT_AND_SOURCE_MEANING','SCENE_LOCAL_SOURCE_ASSET_RIGHTS_AND_INDEPENDENT_LISTENING','INDEPENDENT_CROSS_CUT_ACOUSTIC_BRIDGE_NO_INFERRED_GLOBAL_WORLD'],production_blocking=True,production_release=False)

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact scene sound work declaration')
    hit=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    ids=[i for i in s if rec[i][1]['kind']!='code']
    need(len(hit)==1 and hit[0].get('diagnostic') is True and hit[0]['inputs']==ids and not hit[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact ordered local scene sound declaration required')
    need(roles(rec[i][1]['kind'] for i in ids),'wrong exact declared scene sound roles')
    from studio import run as RUN
    for i,mode in [(ids[0],J.MODE),*[(x,N.MODE) for x in ids[2:]]]:
        owners=[z for z in project['stages'] if i in [v['id'] for v in z.get('makes',[])]]
        need(len(owners)==1 and RUN.coordinator_mode(owners[0])==mode,'typed scene sound requires exact trusted scene join/native producer')
    ai=ids[1];intent_stages=[z for z in project['stages'] if z.get('kind')=='audio-intent' and 'run' not in z]
    need(len(intent_stages)==1 and len(intent_stages[0].get('files',[]))==1,'explicit one global audio intent source declaration required')
    p=Path(intent_stages[0]['files'][0]);need(p==Path(rec[ai][1]['path']) or p==rec[ai][0],'foreign global audio intent source declaration')
    return hit[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=MODE,diagnostic=True,code_only=True):
    need(mode==MODE and diagnostic is True and type(code_only) is bool,'only diagnostic scene sound metadata allowed')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and n.source_ok() and n.d['source']==live.d['source'],'exact local scene sound input/source grant changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'scene sound metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(format=RULES,mode=mode,diagnostic=True,output=dict(**declared,sha256=W.sha(b)),media_authorized=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):
        return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact source-local sound work and editorial offset only; no acoustic or release authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='independent source join, native scene and local sound metadata replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is True,'distinct scene sound draft required')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale sound work record')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(c.id);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);want=Path(o['path']);actual=rec[c.id][0];scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and actual==m.root.resolve()/rel and actual==Path(c.file).resolve(),'stale or foreign scene sound output path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','registered scene sound work differs from exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'scene sound inputs changed')
        return [row('TSSW-01','PASS','exact independent local sound roles and global editorial offsets'),row('TSSW-02','NEEDS REVIEW','actual wind, narration, acoustic source/material/rights/listening and cross-scene acoustic bridge still owed')]
    except (Exception,SystemExit) as e:return [row('TSSW-01','FAIL',e)]

REGISTRY=[dict(id=i,family='typed-source-scenes',department='sound',purpose=p,applies_to=['studio'],inputs=[J.KIND,'audio-intent',N.KIND],unit='artifact',tolerance='exact independently replayed current scene-local source/native roles and 48k editorial offset',tolerance_source='typed scene join and exact current native/sound source metadata',severity='blocking',checker=WORKER+':gate',controls=['source_scene_sound_record:test_registered_scene_sound_work'],faults=['source_scene_sound_record:test_registered_scene_sound_work']) for i,p in [('TSSW-01','exact registered scene sound work'),('TSSW-02','unverified local source/acoustic/narrator and cross-cut media holds')]]
