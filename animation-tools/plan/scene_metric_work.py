"""Source-first local metric procurement after exact approved intrinsic assets.

Fresh original source and independent reading are recompiled, never promoted
from a fixture AB or draft scene-plan artifact. No placement or motion approved.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from plan import story_scene_assembly as SA,story_scene_jobs as SJ,scene_intrinsic_binding as I
from series import scene_asset_source as S
from studio import source_normalization as SN,role_output as RO,media_authority as MA
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
from motion import worker as W
KIND=MODE='typed-scene-local-metric-work-orders';RULES=KIND+'-1';WORKER='plan/scene_metric_work.py'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid scene local metric work id')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))

def roles(kinds):
    return Counter(kinds)==Counter({I.KIND:1,SN.SOURCE:1,SN.READING:1})

def compile(source,reading,sourcepin,readingpin,work,workpin,intrinsic,intrinsicpin):
    I.pin_shape(sourcepin,SN.SOURCE);I.pin_shape(readingpin,SN.READING);I.pin_shape(workpin,S.WORK);I.pin_shape(intrinsicpin,I.KIND)
    need(work['normalized']==sourcepin and work['reading']==readingpin and intrinsic['format']==I.RULES and intrinsic['source_work']==workpin and intrinsic['source_authority']==work['source_authority'] and intrinsic['source']==work['source'] and intrinsic['source_event']==work['source_event'],'foreign independent source/reading/intrinsic work scope')
    need(intrinsic['asset_identity_authority']=='EXACT_CURRENT_INTRINSIC_SOURCE_BINDINGS_ONLY' and intrinsic['source_actor_intrinsic_scope'] is True and all(intrinsic[k] is False for k in ('metric_placement','physical_state_verified','physical_support_verified','provider_authorized','production_release')),'intrinsic binding cannot imply local physical authority')
    scope=S.source_scope(source,reading,work['source']['sha256'])
    need(work['jobs']==S.design_jobs(scope),'independently compared source work does not match exact source identity')
    assembly=SA.compile(source,reading);roster=SJ.compile(source,reading,assembly)
    jobs={j['subject']['source_entity']:j for j in work['jobs']}
    actors={r['source_entity']:r for r in intrinsic['actors']};props={r['entity']:r for r in intrinsic['props']}
    need(len(actors)==len(intrinsic['actors']) and len(props)==len(intrinsic['props']) and set(actors)=={i for i,j in jobs.items() if j['subject']['kind']=='character'} and set(props)=={i for i,j in jobs.items() if j['subject']['kind']=='prop'},'complete shared source actor and prop scope required')
    for rows in (actors,props):
        for i,r in rows.items():
            j=jobs[i];need(r['canonical_entity']==j['subject']['canonical_entity'] and r['source_work_job']==j['job_id'],'foreign source intrinsic entity')
    out=[]
    for s,j in zip(assembly['scenes'],roster['scenes']):
        need(j['location'] in jobs and jobs[j['location']]['subject']['kind']=='location','exact local source place required')
        loc=jobs[j['location']]
        ac=[dict(source_entity=i,canonical_entity=actors[i]['canonical_entity'],asset_actor=actors[i]['asset_actor'],rig=actors[i]['rig'],source_geometry_sha256=actors[i]['source_geometry_sha256'],height_m=actors[i]['height_m'],source_work_job=actors[i]['source_work_job'],placement=None) for i in j['actor_ids']]
        pr=[dict(source_entity=i,canonical_entity=props[i]['canonical_entity'],intrinsic_sha256=props[i]['intrinsic_sha256'],source_work_job=props[i]['source_work_job'],placement=None) for i in j['prop_ids']]
        out.append(SA.seal(dict(scene=j['scene'],scene_job_sha256=j['job_sha256'],source_location=j['location'],location_design_job=loc['job_id'],canonical_location=loc['subject']['canonical_entity'],local_world_scope='SCENE_LOCAL_ONLY',global_frames=s['global_frames'],native_range=j['window']['native_range'],source_units=j['source_units'],source_events=j['source_events'],source_plan_sha256=j['plan_sha256'],actor_intrinsics=ac,prop_intrinsics=pr,metric_request=j['metric_request'],set_geometry=None,opening_coordinates=None,physical_transfer=None,required=['INDEPENDENT_EXACT_LOCAL_SET_FINITE_GEOMETRY_AND_MATERIAL','INDEPENDENT_EXACT_LOCAL_ACTOR_PROP_PLACEMENT_AND_SUPPORT','CURRENT_LOCAL_METRIC_REVIEW_AND_NATURAL_ACTION_REQUIREMENTS'],holds=j['metric_request']['holds']+['LOCAL_METRIC_AND_PHYSICAL_AUTHORITY_OWED'],production_ready=False),'local_work_sha256'))
    return SA.seal(dict(format=RULES,source_work=workpin,intrinsic=intrinsicpin,actor_binding=intrinsic['actor_binding'],prop_binding=intrinsic['prop_binding'],source=sourcepin,reading=readingpin,raw_source=work['source'],source_event=work['source_event'],assembly_sha256=assembly['assembly_sha256'],clock=assembly['clock'],scenes=out,transitions=assembly['transitions'],cross_scene_source_relations=assembly['cross_scene_source_relations'],authority='EXACT_SOURCE_INTRINSIC_TO_LOCAL_METRIC_PROCUREMENT_ONLY',metric_placement=False,physical_state_verified=False,provider_authorized=False,production_release=False),'work_sha256')

def derive(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(MODE)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()),'exact selected current non-draft source, reading and intrinsic binding required')
    need(m.source_ok(),'current exact owner source scope required')
    by={rec[i][1]['kind']:i for i in ids};ii,si,ri=(by[k] for k in (I.KIND,SN.SOURCE,SN.READING))
    PC.approved(c,m,ids)
    ds=[o for st in c.project['stages'] if st.get('run')==['{py}',I.WORKER,I.MODE] for o in st.get('makes',[]) if o['id']==ii]
    need(ds==[I.declaration(ii)],'exact current combined intrinsic producer required')
    with MA.stage_scope(m,c.project,I.MODE,ds[0]):
        F=I.gate(Ctx(c.root,c.project,rec[ii][0],m=m,id=ii))
        PC.wait([x['verdict'] for x in F]==['PASS'],'current independently proved intrinsic source binding refused')
    MA.active(MODE)
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'exact scene metric work role')
    def pin(i):return PC.pin(rec[i][1])
    z=read(ii);wi=z['source_work']['id'];need(wi in PC.selected(rec[ii][1]) and wi in rec and rec[wi][1]['kind']==S.WORK,'combined intrinsic source work is not directly bound')
    work=read(wi);need(work['source_event']==m.d['source']['event'],'foreign current original source scope')
    for i,fn in ((si,SN.source_gate),(ri,SN.reading_gate)):
        F=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i));need(F and all(x['verdict']=='PASS' for x in F),'independently approved current source/reading required')
    return compile(read(si),read(ri),pin(si),pin(ri),work,pin(wi),z,pin(ii))

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact local metric work asset binding declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft source intrinsic declaration required')
    return hits[0]

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed combined private source metadata read required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n'
    def fresh():
        MA.active(MODE);n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards)==d,'current intrinsic source proof changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'local metric work source metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(mode=MODE,output={**declared,'sha256':W.sha(b)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return dict(rule='TSLM-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact source and independently witnessed intrinsic asset scope to scene-local metric work; no physical approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='independent exact original source and approved intrinsic scope, scene-local procurement replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and not a['draft'],'diagnostic intrinsic binding cannot be approved')
        # Authorization before any private byte hashing or path probe.
        MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local metric work binding record')
        s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign local metric work output path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','local metric work record differs from actual same-source replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'actual local metric work source changed')
        return [row('PASS','exact source-ordered scene-local metric work only; all set, placement, physical and visual approvals remain owed')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

REGISTRY=[dict(id='TSLM-01',family='typed-scene-local-metric',department='planning',purpose='exact current source and intrinsic binding to scene-local metric procurement work only',applies_to=['studio'],inputs=[I.KIND,SN.SOURCE,SN.READING,KIND],unit='artifact',tolerance='exact source scene partition, same shared actor/prop intrinsic scope, no physical placement or calibration',tolerance_source='current independent source and intrinsic actor/prop gate witnesses',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independent approved actor art and private scope not available; pure source replay is diagnostic',faults=['scene_metric_work:test_two_scoped_source_stories','scene_metric_work:test_no_private_scope'])]
