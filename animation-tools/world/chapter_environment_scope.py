"""Current chapter-origin environment authoring scope on the exact proposed local clock.

The signed canonical source and independently replayed draft metric procurement
scope are mandatory. Panel metadata is not clean artwork or metric geometry;
source clock remapping is not approved narration, weather or native simulation.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from plan import chapter_scene_metric_scope as B,chapter_native_record as NR,schema as X
from series import chapter_scene_asset_source as C,source_text
from world import chapter_environment_work as E,precipitation_coordinator as TREE
from studio import media_authority as MA,role_output as RO,scene_runtime_receipts as REC
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
KIND=MODE='chapter-local-environment-work';RULES=KIND+'-1';WORKER='world/chapter_environment_scope.py'
need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid exact chapter environment work identity');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return Counter(kinds)==Counter({C.WORK:1,B.KIND:1})

def scope(request,source,reading,source_scope,jobs,schedule,metric):
    need(B.compile_scope(request,source,reading,source_scope,jobs,schedule)==metric,'foreign current chapter metric procurement scope')
    e=E.scope(request,request['request_sha256'],source,reading,source_scope);out=[]
    need(len(e['scenes'])==len(metric['scenes']),'missing chapter environment scene')
    for s,m in zip(e['scenes'],metric['scenes']):
        need(s['scene']==m['scene'] and s['canonical_location']==m['canonical_location'] and s['global_frames']==m['original_global_frames'] and s['source_units']==m['source_units'] and [p['panel'] for p in s['panels']]==m['panels'],'foreign chapter panel/location/clock occurrence')
        a,b=m['new_global_frames'];events={x['event']:x for x in m['source_action_map'] if x['event'] is not None};need(set(events)==set(m['source_events']),'foreign local source environmental event roster')
        panels=[]
        for p in s['panels']:
            q=dict(p,local_shot_uses=[dict(local_shot=h['local_shot'],local_frames=h['local_frames'],new_global_frames=h['new_global_frames'],source_units=[u for u in h['source_units'] if u in p['units']],local_exports={str(r):[f*r//24 for f in h['local_frames']] for r in (24,48,60)},global_exports={str(r):[f*r//24 for f in h['new_global_frames']] for r in (24,48,60)},actual_visibility_verified=False) for h in m['shots'] if p['panel'] in h['panels']]);need(q['local_shot_uses'] and set(u for h in q['local_shot_uses'] for u in h['source_units'])==set(p['units']),'local shots lost exact current panel source units')
            effect=[]
            for x in p['source_environment_events']:
                z=events[x['event']];t=z['local_timing']['effect'];need(z['prior_timing']['effect']==x['global_effect_frame'] and 0<=t<=b-a,'foreign local chapter environmental event time')
                effect.append(dict(source_event=x,local_action=z['local_action'],local_effect_frame=t,new_global_effect_frame=a+t,local_effect_i=10*t,new_global_effect_i=10*(a+t),actual_field=None))
            panels.append(dict(q,proposed_local_environment_events=effect))
        out.append(dict(source_scene=s['scene'],canonical_location=s['canonical_location'],canonical_scene_sha256=s['canonical_scene_sha256'],local_metric_scene_sha256=m['scene_scope_sha256'],local_plan_sha256=m['local_plan_sha256'],local_record_sha256=m['local_record_sha256'],source_units=s['source_units'],original_global_frames=m['original_global_frames'],new_global_frames=[a,b],local_native_range=m['local_native_range'],global_native_range=[10*a,10*b],source_panel_uses=panels,location_design_work=next(x for x in m['entities'] if x['kind']=='location'),required=s['holds']+['EXACT_APPROVED_LOCAL_METRIC_RETURN_AND_CAMERA','ALL_RATE_INDEPENDENT_SOURCE_ART_AND_VISIBLE_LAYER_EVIDENCE'],physical_transfer=None,actual_layout=None,actual_materials=None,actual_weather=None,actual_lighting=None,actual_effects=None,production_ready=False))
    return dict(format=RULES,origin='canonical-chapter-panels',request_sha256=e['request_sha256'],context_sha256=e['chapter_context_sha256'],canonical_scene_scope_sha256=e['canonical_scene_scope_sha256'],chapter_environment_source_sha256=X.sha(e),local_metric_scope_sha256=metric['scope_sha256'],schedule_sha256=metric['schedule_sha256'],clock_authority=metric['clock_authority'],exports=metric['exports'],scenes=out,excluded_credits=e['excluded_credits'],physical_verified=False,visual_verified=False,production_blocking=True,production_release=False)

def derive(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and m.source_ok(),'exact current chapter source work and draft local metric scope; no guard-only role')
    by={rec[i][1]['kind']:i for i in ids};wi,mi=by[C.WORK],by[B.KIND];need(rec[wi][1]['draft'] is False and rec[mi][1]['draft'] is True and wi in PC.selected(rec[mi][1]),'wrong source work/metric identity or approval status')
    o=B.declaration(mi);need([q for st in c.project['stages'] if st.get('run')==['{py}',B.WORKER,B.MODE] for q in st.get('makes',[]) if q['id']==mi]==[o],'exact current chapter metric scope producer')
    with MA.stage_scope(m,c.project,B.MODE,o):
        fs=B.gate(Ctx(c.root,c.project,rec[mi][0],m=m,id=mi));PC.wait([z['verdict'] for z in fs]==['PASS','NEEDS REVIEW'],'current exact chapter metric source/coverage proof held')
    MA.active(MODE)
    def pin(i):return PC.pin(rec[i][1])
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'exact chapter environment selected role')
    work,metric=read(wi),read(mi);need(metric['inputs'][C.WORK]==pin(wi) and metric['source_event']==work['source_event']==m.d['source']['event'],'foreign current canonical source work pins or grant')
    for k,p in metric['chapter_source'].items():need(p==work[k]==pin(p['id']),'stale chapter source evidence '+k)
    ni=metric['inputs'][NR.SCHEDULE]['id'];need(metric['inputs'][NR.SCHEDULE]==pin(ni),'stale chapter proposed schedule')
    schedule=NR.schedule_record(m,c.root,c.project,ni);_,q=source_text.source_text(rec[work['source']['id']][0].read_bytes(),'chapter-package')
    d=scope(q,read(work['normalized']['id']),read(work['reading']['id']),work['scene_scope'],work['jobs'],schedule,metric['scope'])
    return dict(d,source_work=pin(wi),metric_scope=pin(mi),source_event=work['source_event'],chapter_source=metric['chapter_source'])

def declared_scope(project,o,s,g,rec):
    ids=[i for i in s if rec[i][1]['kind']!='code'];hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(o==declaration(o['id']) and len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])==set(ids) and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'] and roles(rec[i][1]['kind'] for i in ids),'exact chapter environment diagnostic roles/declaration');return hits[0]

def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'exact signed private chapter environment metadata scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec);d=derive(live,c,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        MA.active(MODE);MA.require(live,project,MODE,declared);n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.d==live.d and n.source_ok(),'current chapter source/environment scope changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'chapter environment work changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return REC.build(MODE,True,declared,b,rec,s,g)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current chapter panel environment source and draft local clock; independent complete physical and visual evidence separate',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact chapter source, independently replayed local metric procurement and canonical panel scope',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is True,'chapter environment work must remain diagnostic');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign exact chapter environment work output')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);fresh=Manifest(m.path,project=m.project,trust=m.trust);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(fresh,c,c.id)==rec and fresh.d==m.d,'stale or altered chapter environment source evidence')
        return [row('CLEW-01','PASS','exact source panel/location/appearance claims and proposed scene clock only'),row('CLEW-02','NEEDS REVIEW','actual independently approved metric, material/light/weather/field, all-rate source art, visibility and physical proof separately owed')]
    except (PC.Hold,MA.Refused) as e:return [row('CLEW-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('CLEW-01','FAIL',e)]

REGISTRY=[dict(id=i,family='chapter-local-environment-work',department='background',purpose=p,applies_to=['studio'],inputs=[C.WORK,B.KIND,KIND],unit='artifact',tolerance='exact current canonical chapter panel scene authority and independently replayed draft local metric clock; unknown physical and appearance values remain held',tolerance_source='current canonical chapter source and local metric scope',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual live independently reviewed chapter source and private scope unavailable; metadata controls are not production approval',faults=['chapter_environment_scope:test_one_and_many_actual_scene_scopes','chapter_environment_scope:test_registered_private_boundary']) for i,p in [('CLEW-01','chapter environment source claims and proposed local scene clock'),('CLEW-02','actual material, weather, lighting, geometry and source art owed')]]
