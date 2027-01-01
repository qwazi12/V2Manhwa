"""Current source-first intrinsic actor equivalence, never a metric scene
layout or rendered actor claim. Actual independently approved C2/C3/rig and
all articulation evidence required. Metadata replay of private ancestry only
inside a separately signed exact media read scope; no media materialization.
"""
from collections import Counter
from pathlib import Path
from assets import design_adoption as DA,design_dispatch as DD,original_authoring as OA,component_catalog as CC,articulation_pipeline as AP,historical_character_archive as HA
from character import skeleton as SK
from finish import production_cels as PC,production_cel_worker as CW,cel_review_identity as RI
from motion import worker as W
from studio import role_output as RO,media_authority as MA
from series import scene_asset_source as S
from world import precipitation_coordinator as TREE
from manifest import Manifest
KIND=MODE='approved-typed-scene-actor-intrinsic-binding';RULES=KIND+'-1';WORKER='assets/scene_actor_intrinsic.py'
need=PC.need;hold=PC.wait
ROLES={'sheet':'character-sheet','rig':'skeleton','pack':'asset-pack','adoption':DA.ADOPT_KIND,'articulation':AP.FINAL}

def declaration(i):
    need(PC.AD.ident(i),'invalid actor intrinsic binding ID');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    q=Counter(kinds);n=q.pop('skeleton',0)
    return n>0 and q==Counter({S.SOURCE:1,S.WORK:1,OA.KIND:1,'character-sheet':n,'asset-pack':n,DA.ADOPT_KIND:n,AP.FINAL:n})
def auth(p):return dict(id=p['id'],kind=p['kind'],version=p['version'],fingerprint=p['fp'],sha256=p['sha256'])
def source_actors(work,author):
    by={j['subject']['source_entity']:j for j in work['jobs'] if j['subject']['kind']=='character'};need(by and len(by)==sum(j['subject']['kind']=='character' for j in work['jobs']),'duplicate or missing source actor work roster')
    au={a['plan_subject']:a for a in author['subjects'] if a['kind']=='character'};need(set(au)==set(by),'exact source actor author intent roster differs')
    for k,j in by.items():
        s=j['subject'];need(j['job_id']=='scene-design:'+W.sha(W.canon({z:v for z,v in j.items() if z!='job_id'})) and s['canonical_entity']==au[k]['canonical_entity'] and s['asset_actor']==DA.stable_actor(s['canonical_entity']) and not j['design_approved'] and not j['provider_authorized'],'foreign exact source actor work identity')
    need(len({j['subject']['asset_actor'] for j in by.values()})==len(by),'two source actors alias one asset identity');return by,au

def contract(job,author,pins,docs,source,record,intent,workpin,recipe,jobset):
    """Pure current source/geometry roster contract, not an approval issuer.
    Actual independent gate replay and owner identity verified by derive()."""
    S0,K,P,A,T=(docs[k] for k in ROLES);q=job['subject'];entity=q['canonical_entity'];actor=q['asset_actor'];state=author['state']
    need(actor==DA.stable_actor(entity)==S0['character']==K['character']==P['actor']==A['actor'] and A['canonical_entity']==entity and A['state']==P['active_state']==state and not S0['fixture'] and not K['fixture'] and S0.get('path_scope')=='registered-project-root','foreign or diagnostic source actor/rig identity')
    need(S0['height']==author['metric']['height_m'] and S0['palette']['neutral']==author['palette'],'actual source rig height/palette differs from exact owner-authored intent')
    need(K['sheet']['sha256']==pins['sheet']['sha256'] and P['sheet']['sha256']==pins['sheet']['sha256'] and P['skeleton']['sha256']==pins['rig']['sha256'] and K==SK.build(S0,pins['sheet']['sha256'],K['version']) and all(x['verdict']=='PASS' for x in SK.check_build(K,S0,pins['sheet']['sha256'])),'wrong source-approved C2 rig/pack or native geometry')
    need(A['authority']=='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS' and A['sheet']==pins['sheet'] and A['skeleton']==pins['rig'] and A['asset_pack']==pins['pack'] and not A['renderer_multiview_verified'] and not A['provider_authorized'] and not A['production_release'],'foreign actual adopted actor pack lineage')
    need(recipe['format']==DA.RECIPE and recipe['canonical_entity']==entity and recipe['actor']==actor and recipe['state']==state and not recipe['holds'] and recipe['art_approved'] is False,'foreign or held independently observed C2 recipe')
    authored=recipe['design_set']['assets']+recipe['character_sheet']['hands'];need(authored and all(x.get('authored',{}).get('source_record')==auth(record) and x['authored']['source']==auth(source) and x['authored']['intent']==auth(intent) and x['authored']['canonical_entity']==entity and not x['sources'] and x['inferred'] is False for x in authored),'wrong exact source-first C2 candidate role provenance')
    need(jobset['work_order']==workpin and source in jobset['references'] and intent in jobset['references'] and jobset['authority']=='DESIGN_CANDIDATE_WORK_ORDER_ONLY' and not jobset['provider_authorized'] and not jobset['art_approved'] and not jobset['production_release'],'foreign source-first C2 candidate work scope')
    actual=[x for x in jobset['jobs'] if x['subject']['canonical_entity']==entity];need(actual and all(x['work_job']==job['job_id'] and x['subject']['plan_subject']==q['source_entity'] and x['subject']['kind']=='character' and x['state']==state for x in actual),'foreign exact source character work job')
    need(T['format']==AP.FMT and T['sheet']==pins['sheet'] and T['skeleton']==pins['rig'] and not T['production_release'],'foreign or legacy actual articulation')
    from studio.native_character_contract import pose_slots
    ps=T['poses'];slots=set(pose_slots());need(len(ps)==len(slots) and {x['item'] for x in ps}==slots and len({x['job'] for x in ps})==len(slots) and len({x['picture']['sha256'] for x in ps})==len(slots) and len({x['evidence']['id'] for x in ps})==len(slots),'missing/duplicate exact independent actor articulation poses')
    return dict(source_entity=q['source_entity'],canonical_entity=entity,asset_actor=actor,source_work_job=job['job_id'],state=state,height_m=author['metric']['height_m'],source_geometry_sha256=W.sha(W.canon(K)),pose_count=len(ps),**pins)

def derive(m,c,rec,selected,guards):
    MA.active(MODE)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in guards if rec[i][1]['kind']!='code'],'exact selected source-first intrinsic actor roles required')
    need(m.source_ok() and all(not a['draft'] for _,a in rec.values()),'current exact signed original source and non-draft current artifacts required')
    PC.approved(c,m,[*selected,*guards])
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'current exact intrinsic actor metadata')
    def one(kind):return next(i for i in ids if rec[i][1]['kind']==kind)
    def pin(i):return PC.pin(rec[i][1])
    si,wi,ai=(one(k) for k in (S.SOURCE,S.WORK,OA.KIND));source,work,author=(read(i) for i in (si,wi,ai));sp=source['source'];pi=sp['id'];need(sp==pin(pi) and work['source']==sp and work['source_authority']==pin(si) and source['source_event']==work['source_event']==m.d['source']['event'] and not source['source_artwork'] and not source['metric_calibrated'] and DA.approved_live(m,si,'source-context') and DA.approved_live(m,wi,'source-design-work') and OA.authorized(m,ai),'current exact source/owner creative authority absent')
    need(author['format']==OA.SCENE_FORMAT and author['work_order']==auth(pin(wi)) and author['source_record']==auth(pin(si)) and author['source']==auth(sp),'foreign current exact source-first owner intent');by,au=source_actors(work,author)
    grouped={k:{} for k in ROLES};docs={}
    for role,kind in ROLES.items():
        for i in ids:
            if rec[i][1]['kind']!=kind:continue
            d=read(i);docs[i]=d;actor=d.get('character') if role in ('sheet','rig') else d.get('actor') if role in ('pack','adoption') else None
            if role=='articulation':
                sh=d['sheet']['id'];need(sh in ids and d['sheet']==pin(sh) and rec[sh][1]['kind']=='character-sheet','foreign exact articulation sheet');actor=read(sh)['character']
            need(isinstance(actor,str) and actor not in grouped[role],'duplicate or invalid actor intrinsic package role');grouped[role][actor]=i
    roster={j['subject']['asset_actor'] for j in by.values()};need(all(set(rows)==roster for rows in grouped.values()),'exact every source actor package/rig/articulation required')
    out=[];src_owner=RI.source_owner(m)
    for eid,j in sorted(by.items()):
        actor=j['subject']['asset_actor'];rp={k:v[actor] for k,v in grouped.items()};pins={k:pin(i) for k,i in rp.items()};D={k:docs[i] for k,i in rp.items()};A=D['adoption'];T=D['articulation']
        for role,gs in dict(sheet=['character-sheet'],rig=['skeleton'],pack=['pack','visual-art'],adoption=['design-adoption'],articulation=['articulation']).items():
            for g in gs:hold(DA.approved_live(m,rp[role],g),'actual current independently witnessed '+role+'/'+g+' required')
        # No same-name asset matching, or merely archived signature.
        sh=D['sheet']['approval'];need((sh.get('signer'),sh.get('key_id'))==src_owner,'current C2 sheet signed by foreign source owner')
        cat=D['pack']['catalog']
        cats=[i for i in PC.selected(rec[rp['pack']][1]) if rec[i][1]['kind']=='asset-catalog'];need(len(cats)==1 and rec[cats[0]][1]['sha256']==cat['sha256'],'foreign actual approved C3 catalog')
        ca=read(cats[0])['approval'];need((ca.get('signer'),ca.get('key_id'))==src_owner,'foreign C3 catalog source owner')
        def exact_ancestor(ref,parent,kind,gate):
            k=ref['id'];need(k in m._upstream(parent) and k in rec and ref==pin(k) and rec[k][1]['kind']==kind,'missing exact selected '+kind+' lineage');hold(DA.approved_live(m,k,gate),'current actual '+kind+' gate not witnessed');return k
        ri=exact_ancestor(A['recipe'],rp['adoption'],DA.RECIPE_KIND,'design-recipe');R=read(ri);ji=exact_ancestor(R['job_set'],ri,DD.JOB_KIND,'design-art-jobs');jobs=read(ji);li=exact_ancestor(A['multiview_pack'],rp['adoption'],CC.LINK_KIND,'approved-multiview-link');L=read(li);ci=exact_ancestor(L['recipe'],li,CC.RECIPE_KIND,'component-catalog-recipe');C=read(ci);cj=exact_ancestor(C['multiview']['job_set'],ci,DD.JOB_KIND,'design-art-jobs');CJ=read(cj)
        basis=CJ['component_basis'];need(basis['source_record']==pin(si) and basis['sheet']==pins['sheet'] and basis['skeleton']==pins['rig'] and basis['state']==au[eid]['state'],'foreign current source-first C3 component calibration')
        artparent=rp['articulation'];jid=exact_ancestor(T['jobs'],artparent,AP.JOBS,'assembly-jobs');J=read(jid);need(jid in PC.selected(rec[artparent][1]) and rp['sheet'] in PC.selected(rec[artparent][1]) and rp['rig'] in PC.selected(rec[artparent][1]) and J['roles']['sheet']==pins['sheet'] and J['roles']['skeleton']==pins['rig'] and J['roles']['pack']==pins['pack'] and J['roles']['link']==A['multiview_pack'],'foreign current actual articulation selected source/approved C3 pack')
        for pose in T['poses']:
            e=exact_ancestor(pose['evidence'],artparent,AP.EVIDENCE,'pose-evidence');need(e in PC.selected(rec[artparent][1]),'guard-only pose evidence')
        row=contract(j,au[eid],pins,D,sp,pin(si),pin(ai),pin(wi),R,jobs);out.append(row)
    return dict(format=RULES,source_work=pin(wi),source_authority=pin(si),source=sp,source_event=m.d['source']['event'],owner_intent=pin(ai),actors=out,authority='APPROVED_CURRENT_SOURCE_ACTOR_INTRINSIC_IDENTITY_AND_RIG_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE',metric_placement=False,physical_state_verified=False,provider_authorized=False,production_release=False)

def declared_scope(project,o,rec,s,g):
    hits=[st for st in project.get('stages',[]) if st.get('makes')==[o] and st.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact ordinary intrinsic actor binding producer scope');return hits[0]
def stage(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit signed private actor ancestry metadata read required');MA.active(MODE);MA.require(m,project,MODE,declared)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact intrinsic actor output')
    p=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,rec,selected,guards);d=derive(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(f.read_bytes()==raw,'actual intrinsic actor binding changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(format=RULES,mode=MODE,output={**declared,'sha256':W.sha(raw)},selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],authority=d['authority'],production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='TSAI-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='actual current source-first all actor C2/C3/rig and independent articulation proof; intrinsic only, no metric placement/physical state',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='exact current source and independent typed actor approval witnesses',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(a['kind']==KIND and not a['draft'],'diagnostic actor intrinsic record refused');MA.active(MODE);o=HA.require_read_scope(c.m,c.project,c.id,WORKER,MODE);m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,rec,s,g);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts);need(rec[c.id][1]==a and RO.matches(o,declaration(c.id)) and not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign intrinsic actor record');d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'stale actual intrinsic actor binding')
        return row('PASS','exact current source actor identity, validated C2/C3, independent canonical rig and articulation; no scene placement or media approval')
    except (PC.Hold,MA.Refused,HA.Hold) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='TSAI-01',family='typed-scene-actor-intrinsic',department='character-design',purpose='actual independently approved exact current source-first actor C2/C3 rig articulation lineage, intrinsic only',applies_to=['studio'],inputs=[S.SOURCE,S.WORK,OA.KIND,*ROLES.values()],unit='artifact',tolerance='exact current source actor identity, owner and complete independent pose scope',tolerance_source='actual source-first rights/work and current independent approved actor design/rig/articulation',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='real independently approved C2/C3/pose media not enrolled or authorized',faults=['scene_actor_intrinsic:test_two_source_actor_contracts','scene_actor_intrinsic:test_no_private_read_without_scope','scene_actor_intrinsic:test_registered_private_actor_route'])]
