"""Source-first authority and design work for original source-local stories.

This is an independent non-draft source metadata route, not an approved
physical global plan or any artistic/metric approval. No draft scene plan
ancestry, no prior source substitute, no implied physical path or asset reuse.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from plan import story_scene_assembly as SA,source_location_state as LS,schema as X
from studio import source_normalization as SN,role_output as RO
from series import original_source_record as OS
from assets import original_authoring as OA,design_adoption as DA
from character import sheet as SH,skeleton as SK
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W,layout_requirements as Q
from world import precipitation_coordinator as TREE

WORKER='series/scene_asset_source.py';SOURCE='typed-scene-asset-source-authority';WORK='typed-scene-design-work-orders';MODES=(SOURCE,WORK)
SOURCE_RULE='typed-scene-asset-source-authority-1';WORK_RULE='typed-scene-design-work-orders-1'
need=PC.need

def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid exact typed scene source metadata declaration')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))

def roles(mode,kinds):
    q=Counter(kinds)
    return q==Counter({'data':1,SN.SOURCE:1,SN.READING:1} if mode==SOURCE else {SOURCE:1})

def source_scope(S,R,raw_sha):
    U,E,T=SA.classify_source(S,R)
    need(R.get('recorded_as')=='live' and len(R.get('readers',[]))==2,'exact independent live source reading required')
    # Source identity has no location, body dimensions, ownership, transfer
    # or costume authority beyond the exact read source assertion.
    entities=[]
    for i,e in sorted(E.items()):
        need(e['kind'] in ('character','prop','place'),'unsupported source entity kind')
        identity=Q.quote(e['prov'],U);mentions=[];events=[]
        for q in R['account']:
            if q.get('entity')!=i:continue
            lo,hi=q['span'];u=q['unit'];need(u in U and type(lo) is int and type(hi) is int and 0<=lo<hi<=len(U[u]['text']),'source entity mention span invalid')
            mentions.append(dict(unit=u,span=[lo,hi],quote=U[u]['text'][lo:hi],role=q['how'],event=q.get('event')))
        need(mentions,'source identity lacks exact source account '+i)
        for z in R['events']:
            if i in SA.participants(z,E):
                p=Q.quote(z['prov'],U);events.append(dict(event=z['id'],source=p,actor=z['actor'],target=z.get('target'),recipient=z.get('recipient'),verb=z['read_as'],expression=z.get('expression'),manner=z['manner']))
        entity=OA.entity(raw_sha,i);entities.append(dict(source_entity=i,canonical_entity=entity,asset_actor=DA.stable_actor(entity) if e['kind']=='character' else None,kind='location' if e['kind']=='place' else e['kind'],
                source_identity=identity,source_mentions=mentions,source_events=events,source_state_assertions=[r for r in R.get('relations',[]) if r['type']=='state' and r.get('of')==i],
                source_traits=e['traits'],source_marks=e['marks'],authority='EXACT_TYPED_SOURCE_IDENTITY_ONLY'))
    location=LS.derive(S,R)
    return dict(source_sha256=S['sha256'],reading_sha256=X.sha(R),entities=entities,source_location_scope=location,metric_geometry=None,physical_transport_verified=False)

def design_jobs(scope):
    from finish import performance_exposure as PE
    jobs=[]
    for e in scope['entities']:
        kind=e['kind'];events=e['source_events'];holds=['EXPLICIT_OWNER_ORIGINAL_STYLE_SCALE_PALETTE_REQUIRED','INDEPENDENT_SOURCE_DESIGN_AND_METRIC_CALIBRATION_REQUIRED']
        if kind=='character':
            expr={'neutral','head-turn','head-tilt','eyes-open'};unknown=[]
            for x in events:
                if x['actor']!=e['source_entity']:continue
                role=PE.expression_role(x['expression'])
                if role:expr.add(role)
                elif x['expression'] is not None:unknown.append(x['event'])
                if x['verb'] in ('smile','laugh'):expr.add('smile')
                if x['verb']=='close_eyes':expr.add('eyes-closed')
            if unknown:holds.append('UNMAPPED_SOURCE_EXPRESSION_ROLE')
            req=dict(views=list(SH.VIEWS),expressions=sorted(expr),unmapped_source_expression_events=unknown,
                     canonical_joint_ids=list(SK.JOINTS),width_roles=list(SK.WIDTHS),
                     hand_views=[dict(side=s,face=f,landmarks=list(SH.HAND_MARKS)) for s in 'LR' for f in ('palm','back')],
                     foot_views=[dict(side=s,view=v) for s in 'LR' for v in ('sole','profile')],
                     required=['OWNER_AUTHORED_HAIR_COSTUME_PALETTE_AND_METRIC_INTENT','INDEPENDENT_C2_C3_ANATOMY_AND_ARTICULATION','EXACT_CURRENT_SOURCE_ACTOR_RIG_BINDING'])
        elif kind=='prop':
            req=dict(views=['front','side','back','threequarter'],required=['OWNER_AUTHORED_SOURCE_PROP_PALETTE_AND_STYLE','INDEPENDENT_INTRINSIC_SHAPE_MASS_MATERIAL','EXACT_SOURCE_CONTACT_AND_ATTACHMENT_EVIDENCE'])
        else:req=dict(views=['establishing','reverse','side','detail'],required=['OWNER_AUTHORED_SOURCE_LOCATION_STYLE_PALETTE','INDEPENDENT_FINITE_METRIC_SET_AND_MATERIAL','EXACT_SOURCE_DEPTH_AND_UNSEEN_VIEW_REVIEW'])
        row=dict(subject={k:e[k] for k in ('source_entity','canonical_entity','asset_actor','kind')},
                 source_identity=e['source_identity'],source_mentions=e['source_mentions'],source_events=events,source_state_assertions=e['source_state_assertions'],source_traits=e['source_traits'],source_marks=e['source_marks'],
                 requirements=req,holds=holds,design_approved=False,provider_authorized=False,production_ready=False)
        jobs.append(dict(row,job_id='scene-design:'+W.sha(W.canon(row))))
    need(jobs and len({j['job_id'] for j in jobs})==len(jobs),'empty or repeated exact scene source design work')
    return jobs

def selected_ids(rec,s,g,mode):
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(not [i for i in g if rec[i][1]['kind']!='code'] and roles(mode, (rec[i][1]['kind'] for i in ids)),'exact selected source authority roles, no guard-only substitute')
    need(all(not a['draft'] for _,a in rec.values()),'draft ancestry cannot authorize source design work')
    return {rec[i][1]['kind']:i for i in ids}

def derive(m,c,rec,s,g,mode):
    from gateset import Ctx
    need(mode in MODES and m.source_ok() and m.d['source']['origin']==OS.ORIGIN,'current exact owner-signed original typed story rights required')
    ids=selected_ids(rec,s,g,mode)
    if mode==SOURCE:
        raw,si,ri=(ids[k] for k in ('data',SN.SOURCE,SN.READING))
        need(not rec[raw][1]['parents'] and not PC.guarded(rec[raw][1]),'exact original source root required')
        need(raw in {q['id'] for q in m.source_scope()['inputs']},'original typed source absent from exact signed source roster')
        need(set(SN._direct(m,si))=={raw} and {raw,si}<=set(SN._direct(m,ri)),'foreign or guard-only normalized source / independent reading')
        need(SN.source_mode(rec[raw][0].read_bytes())=='typed-text','chapter cannot substitute original typed source')
        for i,fn in ((si,SN.source_gate),(ri,SN.reading_gate)):
            F=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i));need(F and all(x['verdict']=='PASS' for x in F),'current independently reviewed source scope failed '+i)
        PC.approved(c,m,list(ids.values()))
        S=W.exact_json(rec[si][0].read_bytes(),'exact normalized original source');R=W.exact_json(rec[ri][0].read_bytes(),'exact independent original source reading')
        return dict(format=SOURCE_RULE,source=PC.pin(rec[raw][1]),normalized=PC.pin(rec[si][1]),reading=PC.pin(rec[ri][1]),source_event=m.d['source']['event'],
                    source_scope=source_scope(S,R,rec[raw][1]['sha256']),authority=('ORIGINAL_TYPED_MULTISCENE_SOURCE_IDENTITY_AUTHORITY_ONLY' if SA.requires_scene_assembly(R) else 'ORIGINAL_TYPED_SINGLE_SCENE_SOURCE_IDENTITY_AUTHORITY_ONLY'),
                    source_artwork=False,provider_authorized=False,art_approved=False,metric_calibrated=False,production_release=False)
    i=ids[SOURCE];c0=Ctx(c.root,c.project,rec[i][0],m=m,id=i)
    F=gate(c0);need([x['verdict'] for x in F]==['PASS'],'exact current source asset authority replay failed')
    PC.approved(c,m,[i]);a=W.exact_json(rec[i][0].read_bytes(),'exact approved source-only authority')
    return dict(format=WORK_RULE,source_authority=PC.pin(rec[i][1]),source=a['source'],normalized=a['normalized'],reading=a['reading'],source_event=m.d['source']['event'],
                jobs=design_jobs(a['source_scope']),authority='SOURCE_BOUND_DESIGN_WORK_ORDERS_ONLY_NO_CURRENT_ART_OR_INTRINSIC_CALIBRATION',
                source_artwork=False,provider_authorized=False,art_approved=False,metric_calibrated=False,production_release=False)

def declared_scope(project,o,s,g,rec,mode):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong source design work declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and hits[0].get('diagnostic',False) is False and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft source design work declaration required')
    return hits[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'exact source design metadata mode required')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_SOURCE_AUTHORITY')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec,mode)
    d=derive(live,c,rec,selected,guards,mode);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards,mode)==d,'current approved source design scope changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'source design metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(mode=mode,diagnostic=False,output={**declared,'sha256':W.sha(b)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='TSAS-01' if mode==SOURCE else 'TSDW-01';version=SOURCE_RULE if mode==SOURCE else WORK_RULE
    def row(v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently approved source identity and source design work only; no art/media/metric authority',evidence=dict(kind='measured',source='actual current signed original source, independent reader witnesses, exact source identity replay',checker=WORKER,checker_version=version,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(mode in MODES and a['draft'] is False,'source authority is not a draft artifact')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale source authority record')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(mode,c.id);st=declared_scope(c.project,o,s,g,rec,mode)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong exact source design authority output path')
        d=derive(m,c,rec,s,g,mode);need(c.file.read_bytes()==W.canon(d)+b'\n','source design work differs from exact current replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current source authority ancestry changed')
        return [row('PASS','exact original source entity authority and independently reviewed source metadata; art, calibrated geometry and production release explicitly not approved')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

REGISTRY=[dict(id=i,family='typed-scene-source-authority',department='planning',purpose=p,applies_to=['studio'],inputs=[SN.SOURCE,SN.READING,SOURCE,WORK],unit='artifact',tolerance='exact selected independently reviewed original typed source and identity; no inferred art or geometry',tolerance_source='current owner-signed original source scope and current independently witnessed source reader',severity='blocking',checker=WORKER+':gate',controls=['typed_scene_asset_source:test_two_current_independent_source_authorities'],faults=['typed_scene_asset_source:test_two_current_independent_source_authorities']) for i,p in [('TSAS-01','exact current original multiscene source actor prop and location identity'),('TSDW-01','source-only canonical design work requirements without physical global plan')]]
