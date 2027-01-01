"""Complete source-global reusable actor asset and guide obligation roster.

Deduplicates only exact current source-global C2/C3 appearance; every scene,
shot, native guide and rate use remains separately pinned. Never chooses art,
view, exposure, occlusion, transport, dispatch or production approval.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from assets import scene_actor_drawing_work as D,scene_actor_view_work as V
from plan import scene_metric_work as M,scene_intrinsic_binding as I,schema as PS
from grey3d.motion3_clock import MotionClock,exact_index,rational
from motion import worker as W
from studio import media_authority as MA,role_output as RO
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='assets/scene_actor_global_work.py'
KIND=MODE='typed-scene-global-actor-work-roster';RULES=KIND+'-1'
need=PC.need
def declaration(i):
    need(PC.AD.ident(i),'invalid exact global actor work roster ID')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    q=Counter(kinds);n=q.pop(V.KIND,0);return n>0 and q==Counter({M.KIND:1})
def sha(x):return W.sha(W.canon(x))
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact current source-global actor work input')
def seal(obj,key):return PS.sha({k:v for k,v in obj.items() if k!=key})

def prepare(work,wp,intrinsic,ip,scenes):
    need(work['format']==M.RULES and work['work_sha256']==seal(work,'work_sha256') and work['intrinsic']==ip and intrinsic['format']==I.RULES and work['source_event']==intrinsic['source_event'] and work['source_work']==intrinsic['source_work'] and work['raw_source']==intrinsic['source'] and work['actor_binding']==intrinsic['actor_binding'],'foreign stale global source metric/intrinsic scope')
    need(work['authority']=='EXACT_SOURCE_INTRINSIC_TO_LOCAL_METRIC_PROCUREMENT_ONLY' and intrinsic['asset_identity_authority']=='EXACT_CURRENT_INTRINSIC_SOURCE_BINDINGS_ONLY' and all(work[k] is False for k in ('metric_placement','physical_state_verified','provider_authorized','production_release')),'global source asset metadata cannot confer physical or visual authority')
    sw=D.unique(work['scenes'],'scene');src=D.unique(intrinsic['actors'],'source_entity')
    entries={v['scene']:(vp,v,dp,d) for vp,v,dp,d in scenes}
    need(len(entries)==len(scenes)==len(sw) and set(entries)==set(sw) and len({v['id'] for v,_,_,_ in scenes})==len(scenes) and len({d['id'] for _,_,d,_ in scenes})==len(scenes),'missing, duplicate or foreign source scene view roster')
    clock=work['clock'];need(clock['plan_fps']==24 and clock['native_hz']==240,'wrong global source clock')
    native=MotionClock(clock['native_hz'],clock['native_samples']);need(native.terminal_i==clock['plan_frames']*10 and all(clock['exports'][str(r)]==len(native.full_export(r)) for r in (24,48,60)),'global source duration or rate coverage differs')
    by_actor={};per_scene=[];global_frames={str(r):[] for r in (24,48,60)};cursor=0
    for i,w in sw.items():
        vp,v,dp,d=entries[i];lo,hi=w['global_frames'];need(lo==cursor and hi>lo and w['local_work_sha256']==seal(w,'local_work_sha256') and w['native_range']==[lo*10,hi*10],'source global editorial/native boundary changed')
        cursor=hi
        need(vp['kind']==V.KIND and dp['kind']==D.KIND and v['format']==V.RULES and d['format']==D.RULES and v['authority']=='DIAGNOSTIC_ACTOR_GUIDE_VIEW_AND_EXPOSURE_OBLIGATIONS_ONLY' and d['authority']=='DIAGNOSTIC_SCENE_ACTOR_DRAWING_INPUT_PREPARATION_ONLY' and v['scene']==d['scene']==w['scene'] and v['drawing_work']==dp and d['work']==wp and d['intrinsic']==ip and v['plan']==d['plan'] and v['stage']==d['stage'] and v['native']==d['motion_candidate'],'foreign local actor drawing/view source lineage')
        need(v['source_event']==d['source_event']==work['source_event'] and v['global_frames']==d['global_frames']==w['global_frames'] and v['native_range']==d['native_range']==w['native_range'],'foreign local source event/editorial/native range')
        need(all(v[k] is False for k in ('chosen_exposures','art_approved','provider_authorized','production_ready','production_release')) and all(d[k] is False for k in ('motion_approved','art_approved','provider_authorized','production_ready','production_release')),'diagnostic local work cannot promote view or dispatch')
        A=D.unique(d['actors'],'source_entity');local=D.unique(w['actor_intrinsics'],'source_entity')
        need(set(A)==set(local)==set(v['exposure_review']) and set(A)<=set(src),'local source actor roster missing or foreign')
        shotmap=D.unique(d['shots'],'shot');start=lo
        for sid,q in shotmap.items():
            a,b=q['global_frames'];need(a==start and a<b<=hi and q['native']==[(a-lo)*10,(b-lo)*10] and q['scene']==i,'source shot/local global boundary differs');start=b
        need(start==hi,'source scene shot coverage incomplete')
        # Exact unique union of all actual exported ticks. Each source sample
        # has one scene-qualified camera/pose use; no blank or duplicate.
        rows=v['guide_rows'];native_ticks={r['native']:r for r in rows}
        need(len(native_ticks)==len(rows) and list(native_ticks)==sorted(native_ticks),'duplicate or reordered scene guide ticks')
        expected={};frame_ranges={}
        for r in (24,48,60):
            a,b=(exact_index(rational(f)*r/24,'global exact export boundary') for f in (lo,hi));step=native.export_step(r)
            want=[]
            for frame in range(a,b):
                tick=frame*step-lo*10;shot=next(q['shot'] for q in d['shots'] if q['native'][0]<=tick<q['native'][1])
                expected.setdefault(tick,[]).append(dict(rate=r,frame=frame));want.append(dict(frame=frame,native=tick,global_native=lo*10+tick,shot=shot))
            need(d['clock']['export_frames'][str(r)]==want,'local actor drawing rate map differs from global source clock')
            global_frames[str(r)].extend(range(a,b));frame_ranges[str(r)]=[a,b]
        need(set(native_ticks)==set(expected),'missing/extra global native guide tick')
        actor_uses={j:[] for j in A}
        for tick,row in native_ticks.items():
            shot=shotmap[row['shot']];need(row['global_native']==lo*10+tick and shot['native'][0]<=tick<shot['native'][1] and row['export_uses']==expected[tick] and W.ishex(row['camera_sha256']),'foreign global rate/shot/camera scope')
            aa=D.unique(row['actors'],'source_entity');need(set(aa)==set(A),'foreign or missing actor at scene export tick')
            for j,x in aa.items():
                actor=A[j];need(all(x[k]==actor[k] for k in ('source_entity','canonical_entity','asset_actor','state','appearance_sha256','pack','rig')) and x['pose_sha256']==actor['pose_ticks'][tick]['pose_sha256'] and x['geometry']['chosen_view'] is None and x['geometry']['actual_visibility'] is None and x['geometry']['occlusion_verified'] is False,'wrong exact local actor appearance/pose or invented visibility/view')
                need(set(x['geometry']['body_parts'])==set(actor['asset_scope']['body']) and x['geometry']['source_view_candidates']==actor['asset_scope']['source_views']['turnarounds'],'foreign local actor guide part/view roster')
                actor_uses[j].append(dict(native=tick,global_native=row['global_native'],shot=row['shot'],export_uses=row['export_uses'],guide_sha256=sha(x),pose_sha256=x['pose_sha256'],camera_sha256=row['camera_sha256'],source_view_required=None))
        for j,a in sorted(A.items()):
            q=src[j];l=local[j];need(all(a[k]==q[k] for k in ('source_entity','canonical_entity','asset_actor','state','source_work_job','sheet','rig','pack','adoption','articulation','source_geometry_sha256')) and all(l[k]==q[k] for k in ('source_entity','canonical_entity','asset_actor','source_work_job','rig','source_geometry_sha256')),'foreign global actor design state/source geometry')
            scope=a['asset_scope'];appearance=sha(dict(actor=q,state=q['state'],assets=scope));need(appearance==a['appearance_sha256'],'wrong exact global actor approved appearance')
            info={k:a[k] for k in ('source_entity','canonical_entity','asset_actor','state','source_work_job','sheet','rig','pack','adoption','articulation','source_geometry_sha256','appearance_sha256')}
            identity=dict(**info,asset_scope=scope);key=sha(identity)
            reuse=by_actor.setdefault(j,dict(reuse_key=key,identity=identity,uses=[]))
            need(reuse['reuse_key']==key and reuse['identity']==identity,'same global source actor but foreign or unapproved changed design state')
            ex=v['exposure_review'][j];need(ex['chosen_drawn_ticks'] is None and ex['actual_exposure_holds'] is None and all(r['exposure_decision'] is None and not r['hold_verified'] for r in ex['base_24_grid_review_intervals']),'source view work cannot select or approve exposures')
            reuse['uses'].append(dict(scene=i,source_location=w['source_location'],drawing_work=dp,view_work=vp,source_units=w['source_units'],source_events=w['source_events'],global_frames=[lo,hi],native_range=w['native_range'],export_ranges=frame_ranges,guide_uses=actor_uses[j],exposure_review_sha256=sha(ex),source_expression_roles=a['required_source_expression_roles'],missing_expression_roles=a['missing_expression_roles'],view_selection=None,visibility=None))
        per_scene.append(dict(scene=i,source_location=w['source_location'],view_work=vp,drawing_work=dp,global_frames=[lo,hi],native_range=w['native_range'],export_ranges=frame_ranges,actors=sorted(A),holds=sorted(set(v['holds'])|set(d['holds']))))
    need(cursor==clock['plan_frames'] and set(by_actor)==set(src),'global source actor or scene roster incomplete')
    for r,ff in global_frames.items():need(ff==list(range(clock['exports'][r])),'global output frame gaps or duplicate at '+r)
    return dict(format=RULES,authority='DIAGNOSTIC_SOURCE_GLOBAL_REUSABLE_ACTOR_ASSET_AND_GUIDE_WORK_ONLY',metric_work=wp,intrinsic=ip,source_event=work['source_event'],source=work['source'],reading=work['reading'],source_assembly_sha256=work['assembly_sha256'],clock=clock,scenes=per_scene,assets=[by_actor[j] for j in sorted(by_actor)],holds=sorted({x for r in per_scene for x in r['holds']}|{'ALL_SOURCE_LOCAL_PHYSICAL_AND_CAMERA_QUALIFICATION_OWED','ACTUAL_INDEPENDENT_DIRECTIONAL_ART_AND_EXPOSURE_REVIEW_OWED','CURRENT_OWNER_PROVIDER_DISPATCH_APPROVAL_OWED'}),asset_reuse_authorized=False,view_selection=None,art_approved=False,provider_authorized=False,production_ready=False,production_release=False)

def derive(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and m.source_ok(),'exact current source-global metric and every local view work')
    wi=next(i for i in ids if rec[i][1]['kind']==M.KIND);PC.approved(c,m,[wi]);need(not rec[wi][1]['draft'],'global source work must be current non-draft')
    ds=[o for st in c.project['stages'] if st.get('run')==['{py}',M.WORKER,M.MODE] for o in st.get('makes',[]) if o['id']==wi]
    need(ds==[M.declaration(wi)],'wrong exact current source metric-work producer')
    with MA.stage_scope(m,c.project,M.MODE,ds[0]):
        F=M.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi));PC.wait([r['verdict'] for r in F]==['PASS'],'current source metric work replay refused')
    MA.active(MODE);w=read(rec,wi);ii=w['intrinsic']['id'];need(ii in m._upstream(wi) and rec[ii][1]['kind']==I.KIND and pin(rec,ii)==w['intrinsic'],'foreign exact shared intrinsic source')
    views=[]
    for vi in ids:
        if vi==wi:continue
        need(wi in m._upstream(vi) and ii in m._upstream(vi),'foreign local source work/actor binding')
        V.replay(c,m,rec,vi,V,'actor-view-work',('TSAV-01','TSAV-02'));MA.active(MODE);v=read(rec,vi);di=v['drawing_work']['id']
        need(di in PC.selected(rec[vi][1]) and rec[di][1]['kind']==D.KIND and pin(rec,di)==v['drawing_work'] and rec[di][1]['draft'],'foreign or guard-only local drawing worker')
        views.append((pin(rec,vi),v,pin(rec,di),read(rec,di)))
    return prepare(w,pin(rec,wi),read(rec,ii),pin(rec,ii),views)

def declared_scope(project,o,s,g,rec):
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(o==declaration(o['id']) and len(hits)==1 and hits[0].get('diagnostic') is True and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact draft source-global actor roster declaration')
    return hits[0]
def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'exact signed global source actor work scope required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,ctx,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec);d=derive(live,ctx,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.source_ok() and n.d==live.d,'current global actor source decisions changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'global actor roster changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(format=RULES,mode=MODE,diagnostic=True,output={**declared,'sha256':W.sha(b)},selected=[pin(rec,i) for i in s],guards=[pin(rec,i) for i in g],provider_authorized=False,production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(rule,v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='complete exact original source scenes and actor reuse/guide scope only; no production authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact global original source/metric work and independently replayed local diagnostic actor view scope',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'],'exact diagnostic global actor work roster only');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign global actor roster output')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'stale exact global actor source decisions')
        return [row('TSAG-01','PASS','complete current source-local actor view and all-rate reuse roster'),row('TSAG-02','NEEDS REVIEW',d['holds'])]
    except (PC.Hold,MA.Refused) as e:return [row('TSAG-01','NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('TSAG-01','FAIL',e)]
REGISTRY=[dict(id=i,family='source-global-actor-guide-work',department='character-design',purpose=p,applies_to=['studio'],inputs=[M.KIND,V.KIND,D.KIND,I.KIND],unit='artifact',tolerance='complete exact source scene order, same approved identity/state, every export frame and scoped native guide',tolerance_source='current source metric work, exact approved actor intrinsic and separately replayed diagnostic local actor view/guide',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independently qualified physical/visual source and approved output unavailable',faults=['scene_actor_global_work:test_two_complete_source_contexts','scene_actor_global_work:test_private_scope_refusal']) for i,p in [('TSAG-01','exact complete source-global actor asset reuse and guide roster'),('TSAG-02','current independent visual/physical/owner approval remains owed')]]
