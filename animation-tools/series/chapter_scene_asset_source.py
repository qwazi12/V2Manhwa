"""Canonical chapter-origin scene asset authority and design work.

Never relabel a canonical chapter as an original typed story. Exact registered
chapter source replay, independently reviewed chapter reading, canonical
panel/cast occurrences and current as-of research are prerequisites. Scene
and identity work cannot establish actual C2/C3 design, wardrobe continuity,
metric geometry, motion, visual/camera approval or provider authorization.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from series import chapter_source_record as CSR,research_record as RR,source_text
from plan import chapter_intent as CI,chapter_scene_assembly as CS,story,planner,schema as X
from assets import design_jobs as DJ,design_adoption as DA,character_state_compatibility as ST
from studio import source_normalization as SN,media_authority as MA,role_output as RO
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from world import precipitation_coordinator as TREE
WORKER='series/chapter_scene_asset_source.py'
SOURCE='chapter-scene-asset-source-authority';WORK='chapter-scene-design-work-orders';MODES=(SOURCE,WORK)
SOURCE_RULE=SOURCE+'-1';WORK_RULE=WORK+'-1'
need=PC.need

def rules(mode):return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid exact chapter scene asset source/work identity')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def roles(mode,kinds):
    return Counter(kinds)==Counter({'data':1,CSR.KIND:1,RR.KIND:1,SN.SOURCE:1,SN.READING:1} if mode==SOURCE else {SOURCE:1})
def sha(x):return W.sha(W.canon(x))
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact canonical chapter source metadata')

def source_scope(q,S,R):
    """Pure canonical chapter source scope. Fixture reading stays a fixture;
    actual non-draft source gate separately verifies enrolled live review.
    """
    ctx=CI.context(q,q['text']);need(S==story.text_source(q['text'],'typed story') and not R['unresolved'],'foreign or unresolved normalized chapter reading')
    need(len(R.get('readers',[]))==2 and R.get('source_sha256')==S['sha256'],'exact independent chapter reader pair required')
    P=planner.make(S,reading=R,delivery_rates=(24,48,60));need(P['status']=='COMPLETE' and not P['unresolved'],'canonical source semantic plan unresolved')
    _,rows,groups,holds=CI.visual_rows(P,q);need(groups and not [h for h in holds if h['code']!='SEPARATE_CANONICAL_LOCATION_SCENES_REQUIRE_NATIVE_SCENE_ASSEMBLY'],'ambiguous chapter visible actor/panel/location scope')
    mapping=CS.names(P,ctx);reverse={v:k for k,v in mapping.items()};registry=ctx['registry_context'];panels={p['panel']:p for p in ctx['panels']};byrow={p['panel']:p for p in rows}
    need(set(panels)==set(byrow),'missing canonical panel occurrence')
    asof=(ctx.get('world_reference') or {}).get('catalog_as_of') or {};chapter=ctx['chapter'];series=ctx['series_id']
    if asof:
        need(asof.get('series_id',series)==series and asof.get('chapter',chapter)==chapter,'future/foreign chapter state reference')
    scoped={}
    for kind,items in (('character',P['characters']),('prop',P['props']),('location',P['places'])):
        for row in items:
            entity=mapping[row['id']];e=registry[entity]
            need(e['kind']==kind and e['id']==entity and all(x is None or type(x) is int and 0<x<=chapter for x in (e.get('first_seen'),e.get('last_seen'))),'future or foreign canonical entity')
            coverage=DJ.identity_coverage(row,kind,P,ctx,DJ._source_spans(row,P,ctx))
            conflicts=[f for f in asof.get('conflicts',[]) if f.get('subject')==entity]
            facts=DJ._state_facts(entity,asof)
            req=DJ._requirements(kind,row,P,entity,facts);state=None;held=list(coverage['holds'])
            need(coverage['entity']==entity and not coverage['unresolved'],'unknown or inconsistent canonical chapter occurrence identity: '+entity)
            if conflicts:held.append('CANON_CONFLICT')
            if kind=='character':
                try:state=ST.source_state(entity,facts,asof)
                except ST.Hold as ex:held.append(str(ex))
                if req['unresolved_expression_roles']:held.append('UNMAPPED_SOURCE_EXPRESSION_ROLE')
                # As-of fact/state identity does not on its own establish
                # wardrobe continuity at every current panel occurrence.
                held.append('CURRENT_PANEL_BY_PANEL_WARDROBE_HAIR_PALETTE_REVIEW_REQUIRED')
            held+=['EXACT_INDEPENDENT_CURRENT_SOURCE_DESIGN_AND_ART_APPROVAL_REQUIRED','UNKNOWN_HIDDEN_GEOMETRY_OR_ART_REQUIRES_REVIEW']
            scoped[entity]=dict(subject=dict(source_entity=row['id'],canonical_entity=entity,asset_actor=DA.stable_actor(entity) if kind=='character' else None,kind=kind),registry=dict(id=e['id'],sha256=e['sha256'],version=e['version'],evidence=e['evidence'],current_registry_state_claim=e['state']),identity_coverage=coverage,source_state_facts=DJ._refs(facts),source_state_candidate=state,requirements=req,source_panels=[],scene_uses=[],holds=sorted(set(held)),design_approved=False,provider_authorized=False,reuse_authorized=False,production_ready=False)
    scenes=[];cursor=0;covered=[];all_ids={a['id'] for a in P['actions']}
    multi=CS.compile(P,q) if len(groups)>1 else None
    for idx,g in enumerate(groups):
        lo,hi=g['i'];name=f'scene-{idx+1:03d}';need(lo==cursor and hi>lo,'canonical chapter scene chronology gap/overlap');cursor=hi
        if multi:need(multi['scenes'][idx]['id']==name and multi['scenes'][idx]['panel_ids']==g['panels'] and multi['scenes'][idx]['window']['plan_frames']==g['i'],'foreign exact canonical editorial scene')
        ids=[a for a in P['actions'] if a['unit'] in g['units']];covered+= [a['id'] for a in ids]
        views=[];scene_entities=set()
        for pid in g['panels']:
            row=byrow[pid];p=panels[pid]
            need(not row['excluded'] and p['crop_sha256']==row['crop_sha256'] and p['analysis_sha256']==row['analysis_sha256'],'foreign exact current panel evidence')
            observed=[]
            for kind,figs in (('character',p['figures']),('prop',[e for e in p['elements'] if e['kind']=='prop']),('location',[p['location']])):
                seen=set()
                for f in figs:
                    e=f['entity'];need(e in scoped and scoped[e]['subject']['kind']==kind and e in registry,'unknown canonical panel figure/prop/location')
                    need(e not in seen,'duplicate canonical source actor/prop occurrence on same panel');seen.add(e)
                    need(set(f.get('candidates') or [e])=={e},'ambiguous canonical figure or object source binding')
                    scene_entities.add(e);ref=dict(panel=pid,chapter=chapter,crop_sha256=p['crop_sha256'],analysis_sha256=p['analysis_sha256'],entity=e,index=f.get('index'),kind=kind,label=f.get('label'),source_units=row['units'],source_spans=row['source_spans'],source_box=next((x['box'] for x in row['boxes'] if x['entity']==e),None),authority='CANONICAL_PANEL_METADATA_NOT_APPROVED_ART_OR_METRIC')
                    observed.append(ref);scoped[e]['source_panels'].append(ref)
            # Preserve exact visible actors and actual action semantics,
            # without defaulting inferred off-panel actor presence.
            views.append(dict(panel=pid,chapter=chapter,crop_sha256=p['crop_sha256'],analysis_sha256=p['analysis_sha256'],roles=observed,source_units=row['units'],source_action_ids=row['source_action_ids'],effects=row['effects']))
        for action in ids:
            for ident in (action['actor'],action.get('target'),action.get('recipient'),*(action.get('affects') or [])):
                if isinstance(ident,str) and ident in mapping:scene_entities.add(mapping[ident])
        for e in sorted(scene_entities):
            x=scoped[e];uses=[r for r in x['source_panels'] if r['panel'] in g['panels']]
            if not uses:x['holds']=sorted(set(x['holds'])|{'SOURCE_SCENE_ACTION_WITHOUT_EXACT_VISIBLE_PANEL_ROLE_REVIEW'})
            exact_actions=[dict(action=a['id'],event=a.get('event'),unit=a['unit'],verb=a['verb'],expression=a.get('expression'),role=a['role']) for a in ids if x['subject']['source_entity'] in (a['actor'],a.get('target'),a.get('recipient'),*(a.get('affects') or []))]
            x['scene_uses'].append(dict(scene=name,location=g['location'],global_frames=[lo,hi],panels=uses,source_actions=exact_actions,current_state_candidate=x['source_state_candidate'],state_verified=False,appearance_review_required=True,reuse_authorized=False))
        scenes.append(dict(scene=name,source_location=g['location'],global_frames=[lo,hi],panel_ids=g['panels'],source_units=g['units'],source_action_ids=[a['id'] for a in ids],source_events=[a['event'] for a in ids if a['role']=='told'],actor_entities=sorted(e for e in scene_entities if scoped[e]['subject']['kind']=='character'),prop_entities=sorted(e for e in scene_entities if scoped[e]['subject']['kind']=='prop'),panel_roles=views,metric_placement=None,physical_transfer=None,production_ready=False))
    need(cursor==P['timing']['frames'] and len(covered)==len(set(covered)) and set(covered)==all_ids,'missing/duplicate exact chapter scene action inventory')
    need([p for s in scenes for p in s['panel_ids']]==[p['panel'] for p in rows if not p['excluded']],'chapter source panel scene roster differs')
    need(all(x['scene_uses'] for x in scoped.values()),'unmapped canonical scene asset identity')
    return dict(series_id=series,chapter=chapter,edition=ctx['edition'],variant=ctx['variant'],context_sha256=ctx['context_sha256'],request_sha256=q['request_sha256'],manifest_sha256=ctx['manifest_sha256'],registry_sha256=ctx['registry_sha256'],as_of_sha256=asof.get('answer_sha256'),source_sha256=S['sha256'],reading_sha256=X.sha(R),reader_recorded_as=R.get('recorded_as'),semantic_plan_sha256=P['plan_sha256'],scene_assembly_sha256=multi['assembly_sha256'] if multi else None,clock=dict(plan_fps=24,native_hz=240,plan_frames=cursor,exports={str(r):cursor*r//24 for r in (24,48,60)}),scenes=scenes,subjects=[scoped[k] for k in sorted(scoped)],excluded_panels=[p['panel'] for p in rows if p['excluded']],source_artwork_approved=False,metric_calibrated=False,provider_authorized=False,production_release=False)

def jobs(scope):
    rows=[]
    for q in scope['subjects']:
        row=dict(subject=q['subject'],registry=q['registry'],source_panels=q['source_panels'],scene_uses=q['scene_uses'],identity_coverage=q['identity_coverage'],source_state_facts=q['source_state_facts'],source_state_candidate=q['source_state_candidate'],requirements=q['requirements'],holds=q['holds'],canonical_scope={k:scope[k] for k in ('series_id','chapter','edition','variant','manifest_sha256','registry_sha256','context_sha256','as_of_sha256')},design_approved=False,provider_authorized=False,reuse_authorized=False,production_ready=False)
        need(row['holds'] and row['scene_uses'] and row['subject']['canonical_entity'],'unresolved or unaccounted chapter design role')
        rows.append(dict(row,job_id='chapter-scene-design:'+sha(row)))
    need(rows and len({r['job_id'] for r in rows})==len(rows),'missing or duplicate exact chapter design work')
    return rows

def derive(m,c,rec,s,g,mode):
    from gateset import Ctx
    MA.active(mode);ids=[i for i in s if rec[i][1]['kind']!='code'];need(mode in MODES and roles(mode,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and m.source_ok() and all(not a['draft'] for _,a in rec.values()),'exact current independently authorized chapter scene source/reader work')
    PC.approved(c,m,ids);by={rec[i][1]['kind']:i for i in ids}
    if mode==WORK:
        i=by[SOURCE];ds=[o for st in c.project['stages'] if st.get('run')==['{py}',WORKER,SOURCE] for o in st.get('makes',[]) if o['id']==i];need(ds==[declaration(SOURCE,i)],'exact current canonical chapter source authority producer required')
        with MA.stage_scope(m,c.project,SOURCE,ds[0]):
            F=gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait([r['verdict'] for r in F]==['PASS'],'current canonical chapter asset source replay refused')
        MA.active(WORK);a=read(rec,i);need(a['source_event']==m.d['source']['event'],'source grant changed')
        return dict(format=WORK_RULE,source_authority=pin(rec,i),source=a['source'],normalized=a['normalized'],reading=a['reading'],chapter_record=a['chapter_record'],research=a['research'],source_event=a['source_event'],scene_scope=a['scene_scope'],jobs=jobs(a['scene_scope']),authority='CANONICAL_CHAPTER_SCENE_DESIGN_WORK_ONLY_NO_CURRENT_ART_OR_INTRINSIC_APPROVAL',source_artwork_approved=False,provider_authorized=False,reuse_authorized=False,production_release=False)
    pi,ri,qi,si,li=(by[k] for k in ('data',CSR.KIND,RR.KIND,SN.SOURCE,SN.READING))
    need({pi,ri}=={i for i in PC.selected(rec[qi][1]) if rec[i][1]['kind']!='code'} and {pi,ri}<=set(PC.selected(rec[si][1])) and {pi,si}<=set(PC.selected(rec[li][1])) and pi in PC.selected(rec[ri][1]),'foreign/guard-only canonical chapter source context/reader/research ancestry')
    for i,fn in ((ri,CSR.gate),(qi,RR.gate),(si,SN.source_gate),(li,SN.reading_gate)):
        F=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i));PC.wait(F and all(x['verdict']=='PASS' for x in F),'current exact canonical independent chapter gate held '+i)
    raw=rec[pi][0].read_bytes();_,q=source_text.source_text(raw,'chapter-package');r=read(rec,ri);research=read(rec,qi);S=read(rec,si);R=read(rec,li)
    need(r['status']=='SOURCE_REPLAY_MATCH' and research==RR.data(raw,r,pin(rec,ri),pin(rec,pi)) and not research['unresolved'],'current exact authorized chapter research differs')
    scope=source_scope(q,S,R);need(R['recorded_as']=='live' and R.get('review') and W.ishex(scope['as_of_sha256']) and scope['as_of_sha256']==r['as_of_sha256'] and scope['context_sha256']==r['context_sha256'] and scope['series_id']==r['series_id'] and scope['chapter']==r['chapter'] and scope['manifest_sha256']==r['manifest_sha256'],'actual independently reviewed chapter source permission/scope required')
    return dict(format=SOURCE_RULE,source=pin(rec,pi),chapter_record=pin(rec,ri),research=pin(rec,qi),normalized=pin(rec,si),reading=pin(rec,li),source_event=m.d['source']['event'],scene_scope=scope,authority='CANONICAL_CHAPTER_SCENE_SOURCE_IDENTITY_ONLY',source_artwork_approved=False,metric_calibrated=False,provider_authorized=False,production_release=False)

def declared_scope(project,o,s,g,rec,mode):
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,mode] and st.get('makes')==[o]]
    need(o==declaration(mode,o['id']) and len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft canonical chapter source/work declaration')
    return hits[0]
def stage_metadata(m,root,project,s,g,output,declared,*,mode,approved_media=False):
    need(approved_media is True,'exact signed private canonical chapter read scope required');MA.active(mode);MA.require(m,project,mode,declared)
    folder=CW.attempt_folder(m,output);live,ctx,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec,mode);d=derive(live,ctx,rec,s,g,mode);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.source_ok() and n.d==live.d,'current chapter source or review changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'canonical chapter source work bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(format=rules(mode),mode=mode,output={**declared,'sha256':W.sha(b)},selected=[pin(rec,i) for i in s],guards=[pin(rec,i) for i in g],provider_authorized=False,production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='CSAS-01' if mode==SOURCE else 'CSAS-02'
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact canonical chapter panel/cast identity and source work only, no design or art approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current authorized canonical chapter, as-of research and independently reviewed chapter source reading',checker=WORKER,checker_version=rules(mode),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in MODES and not a['draft'],'exact non-draft canonical chapter source authority only');MA.active(mode);o=declaration(mode,c.id);MA.require(c.m,c.project,mode,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec,mode);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign canonical chapter source/work output')
        d=derive(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g,mode);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'stale canonical chapter source/decisions')
        return row('PASS','exact current chapter source identity/work only; wardrobe/art/design/metric approvals remain owed')
    except (PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id=i,family='canonical-chapter-scene-asset-source',department='character-design',purpose=p,applies_to=['studio'],inputs=[CSR.KIND,RR.KIND,SN.SOURCE,SN.READING,SOURCE,WORK],unit='artifact',tolerance='exact current chapter/panel/cast and canonical as-of identity; no state/approval inference',tolerance_source='current independently replayed source permission, reviewed chapter reader, panel evidence and as-of catalog',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual live canonical source authority and independent design approvals unavailable; metadata fixtures are not live production',faults=['chapter_scene_asset_source:test_two_chapter_control_scopes','chapter_scene_asset_source:test_no_private_scope']) for i,p in [('CSAS-01','exact chapter-origin panel/cast and source scene identity'),('CSAS-02','exact source-scene design work with current distinct wardrobe/art holds')]]
