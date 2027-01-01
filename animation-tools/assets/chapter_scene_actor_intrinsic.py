"""Current chapter-origin actor intrinsic binding; never a metric layout.
A separate exact panel-by-panel independent review is required even for an
already approved prior character. No copied signatures or generic rig reuse.
All private metadata/source lineage reads require future exact owner scope.
"""
from collections import Counter
from pathlib import Path
from assets import scene_actor_intrinsic as A,design_adoption as DA,design_dispatch as DD,chapter_scene_design_dispatch as CSD,component_catalog as CC,character_state_compatibility as ST,design_jobs as DJ,native_character_reuse as NR,historical_character_archive as HA
from series import chapter_scene_asset_source as C
from finish import production_cels as PC,production_cel_worker as CW,cel_review_identity as RI
from studio import media_authority as MA,role_output as RO
from studio.art_terminal_verifier import signed
from world import precipitation_coordinator as TREE
from motion import worker as W
from manifest import Manifest
WORKER='assets/chapter_scene_actor_intrinsic.py'
REVIEW='chapter-scene-actor-intrinsic-review';BIND='approved-chapter-scene-actor-intrinsic-binding';MODES=(REVIEW,BIND)
OWNER='chapter-scene-actor-intrinsic-owner';REVIEWER='chapter-scene-actor-intrinsic-reviewer'
ROLES=A.ROLES
need=PC.need;hold=PC.wait

def rules(mode):return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'exact chapter actor intrinsic identity');return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def roles(mode,ks):
    q=Counter(ks)
    if mode==BIND:return q==Counter({REVIEW:1})
    n=q.pop('skeleton',0);return n>0 and q==Counter({C.WORK:1,**{k:n for k in ROLES.values() if k!='skeleton'}})

def actors(work):
    need(work['format']==C.WORK_RULE and work['jobs']==C.jobs(work['scene_scope']),'foreign exact canonical chapter work')
    rows=[j for j in work['jobs'] if j['subject']['kind']=='character'];by={j['subject']['asset_actor']:j for j in rows}
    need(rows and len(rows)==len(by) and all(a==DA.stable_actor(j['subject']['canonical_entity']) for a,j in by.items()),'duplicate/foreign canonical chapter actor')
    return by

def contract(job,pins,docs,current,prior,asof,recipe,jobs,workpin):
    S,K,P,D,T=(docs[k] for k in ROLES);q=job['subject'];entity=q['canonical_entity'];actor=q['asset_actor'];state=job['source_state_candidate']
    hold(isinstance(state,dict) and state.get('entity')==entity and state.get('state'),'unknown current source character state')
    hold(not set(job['holds'])-{'CURRENT_PANEL_BY_PANEL_WARDROBE_HAIR_PALETTE_REVIEW_REQUIRED','EXACT_INDEPENDENT_CURRENT_SOURCE_DESIGN_AND_ART_APPROVAL_REQUIRED','UNKNOWN_HIDDEN_GEOMETRY_OR_ART_REQUIRES_REVIEW'},'unresolved current chapter actor source state/appearance')
    hold(job['source_panels'] and all(u['panels'] for u in job['scene_uses']),'missing current canonical panel occurrence')
    need(state==ST.source_state(entity,DJ._state_facts(entity,asof),asof),'stale exact current canonical character state facts')
    need(NR.package_contract(S,K,P,D,T,current,prior,dict(pins,skeleton=pins['rig']))==entity and S['character']==actor==DA.stable_actor(entity),'foreign approved chapter C2/C3 package')
    need(not K['fixture'] and K==A.SK.build(S,pins['sheet']['sha256'],K['version']) and all(x['verdict']=='PASS' for x in A.SK.check_build(K,S,pins['sheet']['sha256'])),'foreign actual canonical skeleton geometry')
    ST.compatible(state,P);hold(DJ.palette_matches(asof,entity,state['state'],S['palette']) and DJ.palette_matches(asof,entity,state['state'],DJ.pack_palette(P)),'actual approved source palette differs from current canonical state')
    height=[f for f in asof.get('facts',[]) if f.get('kind')=='fact' and f.get('subject')==entity and f.get('field') in ('height-m','height_m') and f.get('spans')]
    hold(len(height)==1 and height[0]['value']==S['height'] and not any(f.get('subject')==entity and f.get('field') in ('height-m','height_m') for f in asof.get('conflicts',[])),'no independently grounded current exact source metric height')
    need(recipe['format']==DA.RECIPE and recipe['canonical_entity']==entity and recipe['actor']==actor and recipe['state']==state['state'] and not recipe['holds'] and recipe['art_approved'] is False and D['state']==state['state'],'foreign or held current/prior independent C2 recipe')
    need(T['format']==A.AP.FMT and not T['production_release'] and len({x['evidence']['id'] for x in T['poses']})==len(T['poses']),'duplicate independent pose evidence')
    use='CURRENT_NEW_APPROVED' if prior['chapter']==current['chapter'] else 'PRIOR_SAME_SERIES_CURRENT_REVIEW_REQUIRED'
    if use=='CURRENT_NEW_APPROVED':
        need(jobs['authority']=='CHAPTER_SCENE_DESIGN_CANDIDATE_WORK_ORDER_ONLY' and jobs['work_order']==workpin and not jobs['art_approved'] and not jobs['provider_authorized'],'current chapter candidate roster not exact source scene work')
        actual=[r for r in jobs['jobs'] if r['subject']['canonical_entity']==entity];need(actual and all(r['work_job']==job['job_id'] and r['subject']['plan_subject']==q['source_entity'] and r['state']==state['state'] and r['source_spans']==job['source_panels'] for r in actual),'current chapter design artwork role/occurrence differs')
    # Every current panel use must be explicitly compared to this exact asset.
    occurrences=[dict(scene=u['scene'],panel=p['panel'],crop_sha256=p['crop_sha256'],entity=p['entity'],index=p['index'],global_frames=u['global_frames']) for u in job['scene_uses'] for p in u['panels']]
    return dict(source_entity=q['source_entity'],canonical_entity=entity,asset_actor=actor,source_work_job=job['job_id'],state=state['state'],state_evidence=state,height_m=S['height'],height_fact=height[0]['id'],source_geometry_sha256=C.sha(K),pose_count=len(T['poses']),use=use,source_panel_occurrences=occurrences,**pins)

def request(m,c,rec,s,g):
    MA.active(REVIEW);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(REVIEW,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and m.source_ok() and all(not a['draft'] for _,a in rec.values()),'exact non-draft current chapter actor scope');PC.approved(c,m,ids)
    from gateset import Ctx
    from policy import POLICY
    from render import request as RQ
    wi=next(i for i in ids if rec[i][1]['kind']==C.WORK)
    with MA.stage_scope(m,c.project,C.WORK,C.declaration(C.WORK,wi)):
        hold([x['verdict'] for x in C.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi))]==['PASS'],'fresh current chapter scope absent')
    MA.active(REVIEW);read=lambda i:C.read(rec,i);pin=lambda i:PC.pin(rec[i][1]);work=read(wi);need(work['source_event']==m.d['source']['event'],'current source grant changed')
    ci=work['chapter_record']['id'];pi=work['source']['id'];need({ci,pi}<=m._upstream(wi) and work['chapter_record']==pin(ci) and work['source']==pin(pi),'foreign current chapter package scope')
    current=read(ci);asof=read(pi)['request']['chapter_context']['world_reference']['catalog_as_of'];need(current['as_of_sha256']==asof['answer_sha256'],'foreign current as-of source')
    by=actors(work);grouped={k:{} for k in ROLES};docs={}
    for role,kind in ROLES.items():
        for i in ids:
            if rec[i][1]['kind']!=kind:continue
            d=read(i);docs[i]=d;actor=d.get('character') if role in ('sheet','rig') else d.get('actor')
            if role=='articulation':
                sh=d['sheet']['id'];need(sh in ids and d['sheet']==pin(sh) and rec[sh][1]['kind']=='character-sheet','foreign exact articulation sheet');actor=read(sh)['character']
            need(actor in by and actor not in grouped[role],'foreign or duplicate chapter actor package');grouped[role][actor]=i
    need(all(set(rows)==set(by) for rows in grouped.values()),'exact complete source actor roster required')
    out=[];owner=RI.source_owner(m)
    for actor,j in sorted(by.items()):
        hold(isinstance(j['source_state_candidate'],dict) and bool(j['source_state_candidate'].get('state')),'unknown current chapter character state')
        rp={k:v[actor] for k,v in grouped.items()};pins={k:pin(i) for k,i in rp.items()};D={k:docs[i] for k,i in rp.items()};ad=D['adoption'];T=D['articulation']
        for role,gs in dict(sheet=['character-sheet'],rig=['skeleton'],pack=['pack','visual-art'],adoption=['design-adoption'],articulation=['articulation']).items():
            for gate in gs:hold(DA.approved_live(m,rp[role],gate),'missing current independent '+role+'/'+gate)
        hold(not RQ.pack_authority(m,POLICY,rp['pack']),'actual independent visual C3 authority missing')
        cats=[i for i in PC.selected(rec[rp['pack']][1]) if rec[i][1]['kind']=='asset-catalog'];need(len(cats)==1 and D['pack']['catalog']['sha256']==pin(cats[0])['sha256'],'foreign current approved catalog')
        for a in (D['sheet']['approval'],read(cats[0])['approval']):need((a['signer'],a['key_id'])==owner,'foreign exact current source owner for C2/C3')
        def ancestor(ref,parent,kind,gate):
            i=ref['id'];need(i in m._upstream(parent) and i in rec and ref==pin(i) and rec[i][1]['kind']==kind,'foreign/guard-only exact '+kind);hold(DA.approved_live(m,i,gate),'missing current exact '+kind+' gate');return i
        ri=ancestor(ad['recipe'],rp['adoption'],DA.RECIPE_KIND,'design-recipe');R=read(ri);li=ancestor(ad['multiview_pack'],rp['adoption'],CC.LINK_KIND,'approved-multiview-link');L=read(li);cr=ancestor(L['recipe'],li,CC.RECIPE_KIND,'component-catalog-recipe');CR=read(cr)
        priorids=[i for i in m._upstream(rp['sheet']) if rec[i][1]['kind']==C.CSR_KIND];need(len(priorids)==1,'current or prior sheet canonical source lineage ambiguous')
        old=priorids[0];hold(DA.approved_live(m,old,'source-context'),'actual prior authorized source not current');prior=read(old);need(prior['series_id']==current['series_id'] and prior['chapter']<=current['chapter'],'foreign series or future source')
        basisid=ancestor(CR['multiview']['job_set'],cr,DD.JOB_KIND,'design-art-jobs');basis=read(basisid)['component_basis'];need(basis['source_record']==pin(old) and basis['sheet']==pins['sheet'] and basis['skeleton']==pins['rig'] and basis['state']==j['source_state_candidate']['state'],'foreign C3 source/rig/state calibration')
        ji=ancestor(R['job_set'],ri,DD.JOB_KIND,'design-art-jobs');J=read(ji)
        if old==ci:
            requestid=J['intent']['id'];need(requestid in m._upstream(ji) and J['intent']==pin(requestid) and rec[requestid][1]['kind']==CSD.REQUEST and DA.approved_live(m,requestid,'chapter-scene-design-request'),'current generated artwork must bind exact chapter source work and reviewed design intent')
        else:need(prior['chapter']<current['chapter'],'different same-chapter source record is not historical reuse')
        artparent=rp['articulation'];jid=ancestor(T['jobs'],artparent,A.AP.JOBS,'assembly-jobs');AJ=read(jid);direct=set(PC.selected(rec[artparent][1]));need({jid,rp['sheet'],rp['rig']}<=direct and AJ['roles']['sheet']==pins['sheet'] and AJ['roles']['skeleton']==pins['rig'] and AJ['roles']['pack']==pins['pack'] and AJ['roles']['link']==ad['multiview_pack'],'foreign current full pose work scope')
        for pose in T['poses']:need(ancestor(pose['evidence'],artparent,A.AP.EVIDENCE,'pose-evidence') in direct,'guard-only independent pose evidence')
        row=contract(j,pins,D,current,prior,asof,R,J,pin(wi));out.append(dict(row,design_source=pin(old),recipe=pin(ri),component_recipe=pin(cr)))
    return dict(format=rules(REVIEW),source_work=pin(wi),source_authority=work['source_authority'],source=work['source'],chapter_record=work['chapter_record'],source_event=work['source_event'],series=current['series_id'],chapter=current['chapter'],actors=out,authority='CURRENT_CHAPTER_ACTOR_PACKAGE_AND_PANEL_EQUIVALENCE_REVIEW_REQUEST_ONLY',metric_placement=False,physical_state_verified=False,provider_authorized=False,production_release=False)
def owner_evidence(r,p):return [dict(rule=OWNER,verdict='PASS',observed='Owner accepts exact current chapter actor package assignment only; no placement, provider or release',scope=dict(review=p,actor_scope_sha256=C.sha(r['actors'])))]
def reviewer_evidence(r,p):return [dict(rule=REVIEWER,verdict='PASS',observed='Independent reviewer confirms every exact current panel occurrence, actor identity and wardrobe/hair/palette matches exact approved actor asset; no visual scene approval',scope=dict(review=p,actor_scope_sha256=C.sha(r['actors']),panel_occurrences_sha256=C.sha([x['source_panel_occurrences'] for x in r['actors']])))]
def binding(m,c,rec,s,g):
    MA.active(BIND);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(BIND,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'],'exact signed actor intrinsic review required');PC.approved(c,m,ids);i=ids[0];a=rec[i][1];p=PC.pin(a);r=C.read(rec,i)
    with MA.stage_scope(m,c.project,REVIEW,declaration(REVIEW,i)):
        need(r==request(m,c,rec,PC.selected(a),PC.guarded(a)),'stale exact chapter actor package equivalence')
    MA.active(BIND);ov=signed(m,a,OWNER,OWNER+'-1','owner');rv=signed(m,a,REVIEWER,REVIEWER+'-1','reviewer');need((ov['by'],ov['key_id'])==RI.source_owner(m) and ov['evidence']==owner_evidence(r,p),'exact current source owner scoped review required');RI.distinct(m,rv,[RI.source_owner(m)]);need(rv['evidence']==reviewer_evidence(r,p),'independent actual panel/appearance equivalence packet missing')
    return dict(r,format=rules(BIND),review=p,owner_event=ov['event'],reviewer_event=rv['event'],authority='APPROVED_CURRENT_CHAPTER_ACTOR_INTRINSIC_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE')
def stage_metadata(m,root,project,s,g,output,declared,*,mode,approved_media=False):
    need(approved_media is True,'exact separate signed chapter intrinsic read required');MA.active(mode);MA.require(m,project,mode,declared);need(declared==declaration(mode,declared['id']),'exact chapter intrinsic declaration')
    tmp=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);d=(request if mode==REVIEW else binding)(live,c,rec,s,g);raw=W.canon(d)+b'\n';CW.snapshot_same(live,c,rec,s,g);W.atomic_output(tmp,{declared['path']:raw});f=tmp/declared['path']
    try:CW.snapshot_same(live,c,rec,s,g);need(Manifest(live.path,project=live.project,trust=live.trust).d==live.d and f.read_bytes()==raw,'current actor scope changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    from studio import scene_runtime_receipts as REC
    return REC.build(mode,False,declared,raw,rec,s,g)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='CSAI-01' if mode==REVIEW else 'CSAI-02'
    def row(v,why):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:240],expected='exact current canonical chapter actor package and independent appearance equivalence; no metric placement or physical state',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact source, approved C2/C3 and independent pose review',checker=WORKER,checker_version=rules(mode),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in MODES and not a['draft'],'non-draft exact chapter intrinsic record');MA.active(mode);o=HA.require_read_scope(c.m,c.project,c.id,WORKER,mode);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);d=(request if mode==REVIEW else binding)(m,c,rec,PC.selected(a),PC.guarded(a));need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'stale intrinsic actor record');return row('PASS','exact chapter actor intrinsic scope, no placement or production approval')
    except (PC.Hold,MA.Refused,HA.Hold) as e:return row('NEEDS REVIEW',e)
    except Exception as e:return row('FAIL',e)
REGISTRY=[dict(id=i,family='chapter-scene-actor-intrinsic',department='character-design',purpose=p,applies_to=['studio'],checker=WORKER+':gate',inputs=[C.WORK,REVIEW,*ROLES.values()],unit='artifact',tolerance='exact current canonical identity/state/panel/rig and full independent pose coverage',tolerance_source='current authorized source, same-series exact reviewed source identity, C2/C3 and pose evidence',severity='blocking',controls=[],no_control_reason='actual independent approved source artwork and live scoped owner/reviewer enrollment not available; fixture metadata not production proof',faults=['chapter_scene_actor_intrinsic:test_two_current_and_prior_actor_contracts','chapter_scene_actor_intrinsic:test_no_private_read_or_scope']) for i,p in [('CSAI-01','current exact actor/asset mapping review request'),('CSAI-02','exact independent panel-equivalence signed intrinsic actor binding')]]
