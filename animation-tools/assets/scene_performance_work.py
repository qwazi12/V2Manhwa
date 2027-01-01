"""Source-first scene-local performance supplements, never a replacement rig.

Independently reviewed local source/word/phone timing and existing approved
intrinsic C2/C3 are mandatory. No voice/art provider call, no generated
geometry, mouth selection or calibration claim. Multi-scene draft narrator
metadata is not a local approved speech record.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from assets import design_adoption as DA,component_catalog as CC,pack as PACK,historical_character_archive as HA
from plan import scene_intrinsic_binding as I,scene_metric_work as M,schema as X
from finish import production_cels as PC,production_cel_worker as CW,mouth_source_requirements as MS,speech_performance as SP
from narration import source_review as SR
from studio import role_output as RO,media_authority as MA
from world import precipitation_coordinator as TREE
from motion import worker as W

KIND=MODE='typed-scene-performance-asset-work-orders';RULES=KIND+'-1';WORKER='assets/scene_performance_work.py'
ROLES=(I.KIND,M.KIND,'plan-2',MS.KIND,'audio-intent','narration')
need=PC.need;hold=PC.wait

def declaration(i):
    need(PC.AD.ident(i),'invalid scene performance work ID')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):return Counter(kinds)==Counter(ROLES)
def seal(d,key):return dict(d,**{key:W.sha(W.canon(d))})
def pinsame(ref,pin):
    return ref=={k:pin[v] for k,v in [('id','id'),('version','version'),('fingerprint','fp'),('sha256','sha256')]}

def source_scene(intrinsic,work,ip,original,plan):
    need(intrinsic['format']==I.RULES and intrinsic['asset_identity_authority']=='EXACT_CURRENT_INTRINSIC_SOURCE_BINDINGS_ONLY' and intrinsic['source_actor_intrinsic_scope'] is True and all(intrinsic[k] is False for k in ('metric_placement','physical_state_verified','provider_authorized','production_release')),'foreign approved intrinsic source identity')
    need(work['format']==M.RULES and work['intrinsic']==ip and work['source_event']==intrinsic['source_event'] and work['source_work']==intrinsic['source_work'] and work['raw_source']==intrinsic['source'] and work['actor_binding']==intrinsic['actor_binding'] and work['authority']=='EXACT_SOURCE_INTRINSIC_TO_LOCAL_METRIC_PROCUREMENT_ONLY','foreign current local scene/intrinsic source')
    need(work['work_sha256']==X.sha({k:v for k,v in work.items() if k!='work_sha256'}),'changed local metric work seal')
    for p in (original,plan):need(p['format']=='plan-2' and p['plan_sha256']==X.sha({k:v for k,v in p.items() if k!='plan_sha256'}),'stale local source plan')
    hits=[s for s in work['scenes'] if s['source_plan_sha256']==original['plan_sha256']]
    need(len(hits)==1,'reviewed original local plan not exact scene metric source')
    s=hits[0];need(s['local_work_sha256']==X.sha({k:v for k,v in s.items() if k!='local_work_sha256'}),'changed local scene work seal')
    need(original['source']==plan['source'] and original['reader']==plan['reader'] and original['characters']==plan['characters'],'retimed source actor/reading differs')
    need([u['id'] for u in plan['source']['units']]==s['source_units'] and set(s['source_events'])=={x['event'] for x in plan['actions'] if x['role']=='told'},'changed local source events or units')
    local={a['source_entity']:a for a in s['actor_intrinsics']};glob={a['source_entity']:a for a in intrinsic['actors']};ids={a['id'] for a in plan['characters']}
    need(set(local)==ids and len(local)==len(s['actor_intrinsics'])==len(ids)==len(plan['characters']) and len(glob)==len(intrinsic['actors']),'foreign or duplicate local actor roster')
    for id,a in local.items():
        q=glob.get(id);need(q is not None and all(a[k]==q[k] for k in ('source_entity','canonical_entity','asset_actor','rig','source_geometry_sha256','height_m','source_work_job')) and q['asset_actor']==DA.stable_actor(q['canonical_entity']),'foreign local actor/rig source binding')
    return s,{id:glob[id] for id in sorted(ids)}

def timing_requirements(plan,intent,requirements,events,review_sha):
    need(requirements['format']==MS.RULES and requirements['review_sha256']==review_sha and all(requirements[k] is False for k in ('provider_authorized','art_approved','production_release')),'foreign independently reviewed speech source requirements')
    t=SP.treatment(plan,intent);want=MS.requirements(plan,t,events)
    need(want==requirements['requirements'],'source speaker/expression/viseme role differs from independently measured local review')
    # Source-local plan FPS is exact 24, PCM is 48 kHz; no inferred global
    # shift or re-use of narrator words as character speech.
    need(plan['fps']==[24,1],'unsupported exact local speech plan clock')
    for e in events:
        a,z=e['frame_window'];lo,hi=e['samples']
        hold(a*2000<=lo<hi<=z*2000,'measured local speaker voice falls outside exact retimed source action window')
        cursor=lo
        for ph in e['phones']:
            x,y=ph['samples'];need(type(x) is type(y) is int and cursor==x<y<=hi and SP.PHONE.get(ph['phone'].rstrip('012'))==ph['viseme'],'local independently measured phone gap, foreign shape or clock');cursor=y
        need(cursor==hi,'local measured phone tail missing')
    return want

def role_ref(q,space):
    need(type(q) is dict and isinstance(q.get('id'),str) and q['id'].startswith(space+':') and W.ishex(q.get('sha256')),'invalid exact existing approved source role')
    return dict(id=q['id'],sha256=q['sha256'])

def supplements(actor,pack,rig,plan,mouth_rows,*,scope):
    """Only metadata. Existing approved field payloads are replayed by derive."""
    from finish import performance_exposure as PE
    p=pack;aid=actor['source_entity'];stable=actor['asset_actor']
    need(p['format']=='actor-asset-pack-1' and p['actor']==stable==rig['character'] and p['active_state']==actor['state'] and p['sheet']['sha256']==actor['sheet']['sha256'] and p['skeleton']['sha256']==actor['rig']['sha256'] and W.sha(W.canon(rig))==actor['source_geometry_sha256'],'wrong current base actor pack or intrinsic rig')
    sv=p['source_views'];turn=sv['turnarounds'];ex=sv['expressions'];heads={v:role_ref(turn[v],'design') for v in ('front','side','back','threequarter')};base={k:role_ref(q,'design') for k,q in ex.items()}
    need('neutral' in base and len({x['id'] for x in list(heads.values())+list(base.values())})==len(heads)+len(base) and len({x['sha256'] for x in list(heads.values())+list(base.values())})==len(heads)+len(base),'missing neutral or aliased exact source view/expression')
    expected=PE.source_role_keys(plan,aid);expected=sorted(set(expected)|{x['expression'] for x in mouth_rows})
    common=dict(scene_scope=scope,source_entity=aid,canonical_entity=actor['canonical_entity'],asset_actor=stable,state=actor['state'],sheet=actor['sheet'],rig=actor['rig'],base_pack=actor['pack'],adoption=actor['adoption'],head_geometry=rig['parts']['head'],base_geometry_sha256=actor['source_geometry_sha256'])
    jobs=[];faces={}
    for k in expected:
        source_actions=[a['id'] for a in plan['actions'] if a['actor']==aid and (PE.expression_role(a.get('expression'))==k or k=='smile' and a['verb'] in ('smile','laugh') or k=='eyes-closed' and a['verb']=='close_eyes')]
        q=dict(**common,role='expression:'+k,expression=k,source_actions=source_actions,existing_reference=base.get(k),references=[base[k]] if k in base else [base['neutral'],*heads.values()],needs=[],disposition='REUSE_APPROVED_BASE_EXPRESSION_REFERENCE_ONLY' if k in base else 'NEW_INDEPENDENT_EXPRESSION_REFERENCE_REQUIRED',art_approved=False,provider_authorized=False)
        q['reuse_role']=W.sha(W.canon(dict(asset_actor=stable,state=actor['state'],base_pack=actor['pack'],rig=actor['rig'],role=q['role'])));q=seal(q,'job');faces[k]=q;jobs.append(q)
    for x in mouth_rows:
        k=x['expression'];v=x['view'];need(v in MS.VIEWS and x['role']=='mouth:'+v+':'+k+':'+x['viseme'] and x['viseme'] in set(SP.PHONE.values()) and x['events'],'foreign required mouth role')
        face=faces[k];refs=[heads[v]]+([base[k]] if k in base else [])
        q=dict(**common,role=x['role'],expression=k,view=v,view_yaw=turn[v]['yaw'],viseme=x['viseme'],source_events=x['events'],references=refs,needs=[face['job']],disposition='CALIBRATE_OR_ACQUIRE_EXACT_SOURCE_MOUTH_COMPONENT_WITHOUT_REPLACING_BASE_C3',geometry_authority='HEAD_ENVELOPE_ONLY_INDEPENDENT_MOUTH_LOCAL_GEOMETRY_AND_SOURCE_PALETTE_REQUIRED',mouth_geometry=None,art_approved=False,provider_authorized=False)
        q['reuse_role']=W.sha(W.canon(dict(asset_actor=stable,state=actor['state'],base_pack=actor['pack'],rig=actor['rig'],role=q['role'])));jobs.append(seal(q,'job'))
    # Existing independent hands remain immutable; no head/hand duplicate
    # layer or new performance geometry until optional future actual assembly.
    hands=sv['hands'];seen=set();refs=[]
    for h in hands:
        k=(h['side'],h['face'],h['pose']);need(k not in seen and k[0] in ('L','R') and k[1] in ('palm','back') and isinstance(k[2],str) and bool(k[2]),'invalid exact approved hand identity')
        seen.add(k);refs.append(dict(side=k[0],face=k[1],pose=k[2],reference=role_ref(h,'hand')))
    need({(s,f) for s,f,_ in seen}=={(s,f) for s in 'LR' for f in ('palm','back')},'missing exact base hand references')
    return dict(actor=common,base_hand_references=refs,jobs=jobs,base_asset_replacement=False,performance_verified=False)

def prepare(intrinsic,work,original,plan,intent,requirements,events,review_sha,pins,assets):
    s,actors=source_scene(intrinsic,work,pins['intrinsic'],original,plan)
    want=timing_requirements(plan,intent,requirements,events,review_sha)
    need(set(assets)==set(actors)==set(want['actors']),'incomplete exact source actor assets and speech roster')
    scope=dict(scene=s['scene'],scene_job_sha256=s['scene_job_sha256'],original_plan_sha256=original['plan_sha256'],retimed_plan_sha256=plan['plan_sha256'],source_event=intrinsic['source_event'],review_sha256=review_sha)
    rows=[supplements(a,assets[id]['pack'],assets[id]['rig'],plan,want['actors'][id],scope=scope) for id,a in sorted(actors.items())]
    jobs=[j for a in rows for j in a['jobs']]
    need(len({x['job'] for x in jobs})==len(jobs),'duplicate supplemental source role')
    return dict(format=RULES,inputs=pins,scene=s['scene'],scene_job_sha256=s['scene_job_sha256'],source_event=intrinsic['source_event'],original_local_plan_sha256=original['plan_sha256'],retimed_local_plan_sha256=plan['plan_sha256'],review_sha256=review_sha,speech_mode=want['mode'],actors=rows,authority='CURRENT_SOURCE_LOCAL_PERFORMANCE_ASSET_WORK_ONLY_NO_BASE_ASSET_CHANGE_OR_RENDER',base_asset_replacement=False,art_approved=False,provider_authorized=False,performance_verified=False,production_release=False)

def derive(m,c,rec,selected,guards):
    from gateset import Ctx
    MA.active(MODE)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in guards if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()) and m.source_ok(),'exact current non-draft scene/plan and independently reviewed local speech scope')
    by={rec[i][1]['kind']:i for i in ids};ii,wi,pi,si,ai,ni=(by[k] for k in ROLES)
    def pin(i):return PC.pin(rec[i][1])
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'current exact scene performance input')
    PC.approved(c,m,[*selected,*guards])
    need(ii in PC.selected(rec[wi][1]) and DA.approved_live(m,ii,'intrinsic-asset-binding') and DA.approved_live(m,wi,'local-metric-work'),'current exact source-first intrinsic/local work required')
    need({i for i in PC.selected(rec[si][1]) if rec[i][1]['kind']!='code'}=={pi,ai,ni} and DA.approved_live(m,si,'mouth-source-requirements'),'exact current independently reviewed local speech source requirements')
    # Replaying actual speech reviewer is a private source read; enforce the
    # independently separately owner-scoped speech stage, never raw callback.
    decls=[o for st in c.project['stages'] if st.get('run')==['{py}',MS.WORKER,MS.KIND] for o in st.get('makes',[]) if o['id']==si]
    need(len(decls)==1 and MS.declaration(decls[0])==decls[0],'exact prior local speech producer required')
    with MA.stage_scope(m,c.project,MS.KIND,decls[0]):
        F=MS.gate(Ctx(c.root,c.project,rec[si][0],m=m,id=si));hold([f['verdict'] for f in F]==['PASS'],'current independently reviewed speech source gate refused')
        p,proof,timing=SP.reviewed_voice(m,pi,ni);w=proof['witness'];refs=w['scope']['inputs'];oi=refs['original_plan']['id']
        need(oi in m._upstream(pi) and oi in rec and pinsame(refs['original_plan'],pin(oi)),'foreign actual independent reviewed original local plan')
        base,al,*_=SR.scope(m,ni,*(refs[k]['id'] for k in ('original_plan','source','reader')))
        intent=read(ai);t=SP.treatment(p,intent);events=[]
        if t['mode']=='diegetic_dialogue':events=SP.validate_diegetic(w['review'],base,al,p)
        else:
            need(not w['review'].get('diegetic'),'narrator cannot become actor voice')
            if t['mode']=='narrator_only':SP.reviewed_narrator(m,pi,ai,ni)
    MA.active(MODE);intrinsic=read(ii);work=read(wi);original=read(oi);req=read(si);need(p==read(pi) and intrinsic['source_event']==m.d['source']['event'] and all(pinsame(req['inputs'][k],pin(i)) for k,i in [('plan',pi),('intent',ai),('narration',ni)]),'foreign current source event or timing input pins')
    _,actors=source_scene(intrinsic,work,pin(ii),original,p);assets={}
    for id,a in actors.items():
        def exact(ref,kind,gate):
            i=ref['id'];need(i in m._upstream(ii) and i in rec and ref==pin(i) and rec[i][1]['kind']==kind and DA.approved_live(m,i,gate),'foreign or missing current source actor approved '+kind);return read(i)
        pack=exact(a['pack'],'asset-pack','pack');need(DA.approved_live(m,a['pack']['id'],'visual-art'),'current independent base asset visual approval missing')
        rig=exact(a['rig'],'skeleton','skeleton');exact(a['sheet'],'character-sheet','character-sheet');adopt=exact(a['adoption'],DA.ADOPT_KIND,'design-adoption')
        need(adopt['asset_pack']==a['pack'] and adopt['skeleton']==a['rig'] and adopt['sheet']==a['sheet'] and adopt['canonical_entity']==a['canonical_entity'],'foreign approved base C2/C3 adoption')
        assets[id]=dict(pack=pack,rig=rig)
    pins={k:pin(i) for k,i in [('intrinsic',ii),('local_work',wi),('original_plan',oi),('plan',pi),('mouth_requirements',si),('audio_intent',ai),('narration',ni),('reviewed_timing',timing)]}
    return prepare(intrinsic,work,original,p,intent,req,events,W.sha(W.canon(proof)),pins,assets)

def declared_scope(project,o,s,g,rec):
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact trusted non-draft scene performance stage')
    return hits[0]

def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private local speech and approved actor read required')
    MA.active(MODE);MA.require(m,project,MODE,declared);need(declared==declaration(declared['id']),'wrong scoped output')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    d=derive(live,c,rec,selected,guards);b=W.canon(d)+b'\n';CW.snapshot_same(live,c,rec,selected,guards);W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(f.read_bytes()==b,'changed stage output')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(format=RULES,mode=MODE,output=dict(declared,sha256=W.sha(b)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='TSPA-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current source-local reviewed timing and immutable actor base assets; no art or performance approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='independent reviewed local voice and source first intrinsic asset witness',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(a['kind']==KIND and not a['draft'],'diagnostic speech work is not current approved local timing')
        MA.active(MODE);o=HA.require_read_scope(c.m,c.project,c.id,WORKER,MODE);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and o==declaration(c.id) and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign scene performance work path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'stale scene performance asset work')
        return row('PASS','exact source-local independently reviewed timing and source-specific supplemental drawing work; no art, speech synthesis or production approval')
    except (PC.Hold,MA.Refused,HA.Hold) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)

REGISTRY=[dict(id='TSPA-01',family='typed-scene-performance',department='character-design',purpose='source-local independently reviewed speech and exact unchanged intrinsic actor references',applies_to=['studio'],inputs=list(ROLES),unit='artifact',tolerance='no omitted/foreign actor, speaker, event, expression, view or measured phone; no base pack overwrite',tolerance_source='current independent local source voice review and actor C2/C3 witnesses',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved local source plan and reviewed audio/art not acquired; structural metadata tests only',faults=['scene_performance_work:test_two_local_source_contracts','scene_performance_work:test_no_private_scope','scene_performance_work:test_exact_private_runner_and_receipts'])]
