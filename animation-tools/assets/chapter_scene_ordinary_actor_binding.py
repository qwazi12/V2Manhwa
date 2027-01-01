"""Current approved canonical chapter scene ordinary actor/rig/asset binding.

This is an actual metadata successor of the approved ordinary local plan,
layout and stage, with current independent C2/C3/pose gates and exact native
rigs. No diagnostic candidate, new drawing, exposure or motion authority is
created. Downstream ordinary motion and actor-art consumers must select the
same immutable binding. Private source read only under exact signed scope.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from motion import chapter_scene_runtime as RT,chapter_scene_local_metric as LM,worker as W
from studio import chapter_scene_ordinary as G,role_output as RO,media_authority as MA
from plan import chapter_scene_intrinsic_metric_work as M
from assets import chapter_scene_actor_intrinsic as I,scene_actor_intrinsic as A,scene_actor_drawing_work as D,design_adoption as DA
from series import chapter_scene_asset_source as C
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='assets/chapter_scene_ordinary_actor_binding.py'
KIND=MODE='approved-chapter-scene-ordinary-actor-binding';RULES=KIND+'-1'
need=PC.need;hold=PC.wait
BASE=('plan-2','metric-layout','stage',I.BIND)
ROLES=A.ROLES

def declaration(i):
    need(PC.AD.ident(i),'invalid ordinary source-local actor binding ID');return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))
def roles(kinds):
    q=Counter(kinds);n=q.pop('skeleton',0)
    return n>0 and q==Counter({**{k:1 for k in BASE},**{k:n for k in ROLES.values() if k!='skeleton'}})
def pin(rec,i):return PC.pin(rec[i][1])
def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact local ordinary actor scope')
def only(rec,ids,kind):
    q=[i for i in ids if rec[i][1]['kind']==kind];need(len(q)==1,'exact selected '+kind+' required');return q[0]
def uniq(rows,key):
    d={r[key]:r for r in rows};need(len(d)==len(rows),'duplicate exact actor or source identity');return d

def local_actor_scope(work,wp,intrinsic,ip,r):
    need(work['format']==M.RULES and work['origin']==r['origin']=='canonical-chapter-panels' and work['actor_binding']==ip and ip['kind']==I.BIND and intrinsic['format']==I.rules(I.BIND) and intrinsic['authority']=='APPROVED_CURRENT_CHAPTER_ACTOR_INTRINSIC_ONLY_NO_PLACEMENT_OR_PHYSICAL_STATE' and intrinsic['physical_state_verified'] is False and intrinsic['provider_authorized'] is False and intrinsic['production_release'] is False,'foreign chapter source intrinsic binding')
    need(intrinsic['source_work']==work['source_work'] and intrinsic['source']==work['source']==r['source'] and intrinsic['chapter_record']==work['chapter_record']==r['chapter_record'] and intrinsic['series']==work['series']==r['series'] and intrinsic['chapter']==work['chapter']==r['chapter'],'foreign canonical chapter identity cohort')
    from studio.native_character_contract import pose_slots
    by=uniq(work['scenes'],'scene');need(r['scene'] in by,'foreign chapter local scene');j=by[r['scene']]
    need(r['work']==wp and r['source_event']==work['source_event']==intrinsic['source_event'] and r['source_panel_coverage_verified']==work['actual_source_coverage_verified'] and r['source_panels']==j['source_panels'] and r['source_units']==j['source_units'] and r['source_events']==j['source_events'] and r['global_frames']==j['global_frames'] and r['local_native_range']==j['local_native_range'] and r['plan']['plan_sha256']==j['local_plan_sha256'],'foreign chapter local metric/actor/source scope')
    allactors=uniq(intrinsic['actors'],'source_entity');local={}
    for a in j['actor_intrinsics']:
        i=a['source_entity'];need(i in allactors and all(allactors[i][k]==v for k,v in a.items()),'foreign current local source actor intrinsic or panel occurrence')
        src=allactors[i];occ=[x for x in src['source_panel_occurrences'] if x['scene']==r['scene']]
        need(occ and all(x['panel'] in r['source_panels'] and x['entity']==src['canonical_entity'] for x in occ),'missing/foreign current actor canonical visible panel occurrence')
        need(src['pose_count']==len(pose_slots()) and src['state_evidence']['state']==src['state'],'current canonical source state/pose approval missing')
        local[i]=src
    need(set(local)=={x['id'] for x in r['plan']['characters']},'missing/extra canonical chapter source actors')
    return j,local

def scope(P,pp,L,lp,S,sp,runtime,rp,metric,mp,rtstage,rsp,work,wp,intrinsic,ip,assets,kit):
    """Independent exact numerical/source mapping; live signed gates separate."""
    from finish import performance_exposure as PE
    raw=W.canon(P);need(pp['kind']=='plan-2' and pp['sha256']==W.sha(raw) and lp['kind']=='metric-layout' and lp['sha256']==W.sha(W.canon(L)+b'\n') and sp['kind']=='stage' and sp['sha256']==W.sha(W.canon(S)+b'\n'),'wrong ordinary chapter plan/layout/stage exact pins')
    need(rsp['kind']==RT.STAGE and rsp['sha256']==W.sha(W.canon(rtstage)+b'\n') and G.stage_scope(raw,runtime,rp,metric,mp,kit,L,rtstage)==S,'ordinary chapter stage differs from exact reviewed source metric/runtime')
    r=runtime['scope'];need(r['metric_return']==mp,'foreign current chapter local metric return')
    scene,local=local_actor_scope(work,wp,intrinsic,ip,r)
    people=uniq(S['people'],'id');layout=L['layout']['people'];constraints=metric['proof']['constraints']['actors'];need(set(local)==set(assets)==set(people)==set(layout)==set(constraints),'missing/foreign source-local actor, rig or actual ordinary geometry')
    out=[];used=set()
    for who,src in sorted(local.items()):
        a=assets[who];pins=a['pins'];docs=a['docs'];need(set(pins)==set(ROLES)==set(docs) and all(pins[k]==src[k] for k in ROLES),'foreign actual source actor package pin')
        need(all(pins[k]['kind']==v for k,v in ROLES.items()) and not used&{x['id'] for x in pins.values()},'duplicate or foreign selected actor role')
        used|={x['id'] for x in pins.values()};R=docs['rig'];pack=docs['pack'];sheet=docs['sheet'];ad=docs['adoption'];art=docs['articulation'];key=people[who]['skeleton'];cr=constraints[who]
        need(key==layout[who]['skeleton']==cr['skeleton'] and layout[who]['character_id']==cr['character_id']==src['asset_actor'] and cr['skeleton_sha256']==pins['rig']['sha256'],'ordinary local layout/stage rig differs from source actor identity')
        need(sheet['character']==R['character']==src['asset_actor'] and sheet.get('fixture') is False and R.get('fixture') is False and R['sheet']['sha256']==pins['sheet']['sha256'],'foreign canonical actor sheet/rig')
        need(sheet['height']==src['height_m'] and A.SK.Skeleton(R).height==src['height_m'],'source intrinsic height differs from exact native rig')
        need(ad['format']==DA.ADOPT and ad['canonical_entity']==src['canonical_entity'] and ad['actor']==src['asset_actor'] and ad['state']==src['state'] and ad['sheet']==pins['sheet'] and ad['skeleton']==pins['rig'] and ad['asset_pack']==pins['pack'] and ad['authority']=='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS' and ad['production_release'] is False,'foreign exact source adoption/rig/state')
        from studio.native_character_contract import pose_slots
        need(art['format']==A.AP.FMT and art['sheet']==pins['sheet'] and art['skeleton']==pins['rig'] and art['production_release'] is False and len(art['poses'])==len(pose_slots()) and {x['item'] for x in art['poses']}==set(pose_slots()) and len({x['evidence']['id'] for x in art['poses']})==len(art['poses']),'complete independent 45-pose articulation roster required')
        recipe=a['recipe'];source_job=a['source_job'];need(ad['recipe']==recipe==src['recipe'] and source_job['kind'] in ('design-art-job-set','historical-character-readoption-jobs'),'foreign exact source recipe or artwork job')
        q=a['recipe_doc'];need(q['job_set']==source_job and q['canonical_entity']==src['canonical_entity'] and q['actor']==src['asset_actor'] and q['state']==src['state'] and not q['holds'],'foreign exact approved source actor recipe')
        z=D.asset_scope(src,pack,R)
        out.append(dict(plan_actor=who,canonical_entity=src['canonical_entity'],asset_actor=src['asset_actor'],state=src['state'],work_job=src['source_work_job'],rig_key=key,rig=pins['rig'],sheet=pins['sheet'],pack=pins['pack'],adoption=pins['adoption'],articulation=pins['articulation'],recipe=recipe,source_job=source_job,source_geometry_sha256=src['source_geometry_sha256'],appearance_sha256=D.sha(dict(actor=src,state=src['state'],assets=z)),source_expression_roles=PE.source_role_keys(P,who),source_panel_occurrences=[x for x in src['source_panel_occurrences'] if x['scene']==r['scene']],design_source=src['design_source']))
    return dict(format=RULES,origin='canonical-chapter-panels',series=r['series'],chapter=r['chapter'],chapter_record=r['chapter_record'],source_panels=r['source_panels'],plan=pp,layout=lp,stage=sp,runtime_plan=rp,runtime_stage=rsp,metric_return=mp,work=wp,intrinsic=ip,scene=r['scene'],source_event=r['source_event'],source_units=r['source_units'],source_events=r['source_events'],global_frames=r['global_frames'],native_range=r['local_native_range'],actors=out,authority='CURRENT_APPROVED_CHAPTER_ORDINARY_LOCAL_ACTOR_ASSET_IDENTITY_ONLY',motion_approved=False,shot_art_approved=False,exposure_approved=False,provider_authorized=False,production_release=False)

def derive(m,c,rec,s,g):
    MA.active(MODE);ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a.get('draft') is False for _,a in rec.values()) and m.source_ok(),'exact non-draft current source-local ordinary actor package required')
    PC.approved(c,m,ids);pi,li,si,ii=(only(rec,ids,k) for k in BASE)
    for i,mode in ((pi,G.PLAN),(li,G.LAYOUT),(si,G.STAGE)):G.prior(c,m,rec,i,mode)
    MA.active(MODE)
    ps=[i for i in PC.selected(rec[pi][1]) if rec[i][1]['kind']!='code'];ri=only(rec,ps,RT.PLAN);need(len(ps)==1,'foreign ordinary plan runtime predecessor')
    runtime=read(rec,ri);r=runtime['scope'];mi=r['metric_return']['id'];wi=r['work']['id'];ls=[i for i in PC.selected(rec[li][1]) if rec[i][1]['kind']!='code'];ss=[i for i in PC.selected(rec[si][1]) if rec[i][1]['kind']!='code'];rsi=only(rec,ss,RT.STAGE)
    need(set(ls)=={pi,mi} and set(ss)=={pi,li,rsi} and {ri,mi}==set(i for i in PC.selected(rec[rsi][1]) if rec[i][1]['kind']!='code') and wi in m._upstream(ri) and ii in m._upstream(wi) and r['work']==pin(rec,wi) and r['metric_return']==pin(rec,mi),'ordinary scene/metric/asset source ancestry differs')
    work=read(rec,wi);intrinsic=read(rec,ii);need(work['actor_binding']==pin(rec,ii),'foreign combined source intrinsic binding')
    # Re-prove exact approved source-local intrinsic source under prior
    # separately signed stage scope, never a bare old artifact digest.
    from gateset import Ctx
    ds=[o for st in c.project['stages'] if st.get('run')==['{py}',I.WORKER,I.BIND] for o in st.get('makes',[]) if o['id']==ii]
    need(ds==[I.declaration(I.BIND,ii)],'wrong exact combined intrinsic producer')
    with MA.stage_scope(m,c.project,I.BIND,ds[0]):hold([v['verdict'] for v in I.gate(Ctx(c.root,c.project,rec[ii][0],m=m,id=ii))]==['PASS'],'current independent source intrinsic scope held')
    MA.active(MODE);P=read(rec,pi);_,local=local_actor_scope(work,pin(rec,wi),intrinsic,pin(rec,ii),r);assets={};used=set()
    from render import request as RQ
    from policy import POLICY
    for who,x in local.items():
        pp={k:x[k] for k in ROLES};need(all(p['id'] in ids and p==pin(rec,p['id']) for p in pp.values()),'foreign/guard-only exact current source actor package')
        for k,gs in dict(sheet=['character-sheet'],rig=['skeleton'],pack=['pack','visual-art'],adoption=['design-adoption'],articulation=['articulation']).items():
            for gate in gs:hold(DA.approved_live(m,pp[k]['id'],gate),'current independent '+k+'/'+gate+' proof missing')
        hold(not RQ.pack_authority(m,POLICY,pp['pack']['id']),'actual independent approved C2/C3 source visual scope held')
        ds={k:read(rec,p['id']) for k,p in pp.items()};ad=ds['adoption'];re=ad['recipe'];ri0=re['id']
        need(ri0 in m._upstream(pp['adoption']['id']) and re==pin(rec,ri0) and DA.approved_live(m,ri0,'design-recipe'),'current independently observed actor recipe missing');rd=read(rec,ri0);job=rd['job_set'];ji=job['id']
        need(ji in m._upstream(ri0) and job==pin(rec,ji),'foreign/guard-only actual candidate source job')
        assets[who]=dict(pins=pp,docs=ds,recipe=re,recipe_doc=rd,source_job=job);used|={p['id'] for p in pp.values()}
    need(used==set(ids)-{pi,li,si,ii},'unused or foreign actor package input')
    return scope(P,pin(rec,pi),read(rec,li),pin(rec,li),read(rec,si),pin(rec,si),runtime,pin(rec,ri),read(rec,mi),pin(rec,mi),read(rec,rsi),pin(rec,rsi),work,pin(rec,wi),intrinsic,pin(rec,ii),assets,RT.kit_for(rec,read(rec,mi)))

def current_binding(c,m,rec,bi,pi,li,si):
    """Actual consumers use a current registered source-scope witness. No
    new private art read or fake witness here. A missing exact binding holds."""
    need(rec[bi][1]['kind']==KIND and rec[bi][1].get('draft') is False,'exact current non-draft ordinary local actor binding required')
    hold(DA.approved_live(m,bi,'chapter-ordinary-local-actor-binding'),'current independent ordinary local actor binding witness missing')
    PC.approved(c,m,[bi]);d=read(rec,bi)
    need(d['format']==RULES and d['authority']=='CURRENT_APPROVED_CHAPTER_ORDINARY_LOCAL_ACTOR_ASSET_IDENTITY_ONLY' and d['origin']=='canonical-chapter-panels' and d['plan']==pin(rec,pi) and d['layout']==pin(rec,li) and d['stage']==pin(rec,si) and d['source_event']==m.d['source']['event'] and all(d[k] is False for k in ('motion_approved','shot_art_approved','exposure_approved','provider_authorized','production_release')),'foreign/stale ordinary local actor proof')
    direct=set(PC.selected(rec[bi][1]));need({pi,li,si,d['intrinsic']['id']}<=direct,'guard-only ordinary actor source')
    by=uniq(d['actors'],'plan_actor')
    for a in by.values():
        for k in ROLES:need(a[k]['id'] in direct and a[k]==pin(rec,a[k]['id']),'ordinary actor package changed or guard-only')
    return by

def motion_scope(c,m,rec,bi,pi,li,si,rigs,sheets,arts):
    """Motion/camera worker integration: exact same selected canonical body."""
    by=current_binding(c,m,rec,bi,pi,li,si)
    need({a['rig']['id'] for a in by.values()}==set(rigs) and {a['sheet']['id'] for a in by.values()}==set(sheets) and {a['articulation']['id'] for a in by.values()}==set(arts),'ordinary local motion selected actor rig/sheet/articulation differs')
    return by

def consumer_scope(c,m,rec,mid,motion):
    """Shared consumer branch for CEL, guides, performance, raster and QCs."""
    a=rec[mid][1];ids=PC.selected(a);pi=only(rec,ids,'plan-2');li=only(rec,ids,'metric-layout');si=only(rec,ids,'stage');bi=only(rec,ids,KIND)
    by=motion_scope(c,m,rec,bi,pi,li,si,[i for i in ids if rec[i][1]['kind']=='skeleton'],[i for i in ids if rec[i][1]['kind']=='character-sheet'],[i for i in ids if rec[i][1]['kind']=='articulation'])
    need(set(by)==set(motion['skeletons']) and all(motion['skeletons'][i]['sha256']==r['rig']['sha256'] and motion['skeletons'][i].get('character')==r['asset_actor'] for i,r in by.items()),'actual ordinary motion actor/rig differs from approved source')
    return by

def declared_scope(project,o,s,g,rec):
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,MODE] and st.get('makes')==[o]]
    need(o==declaration(o['id']) and len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft ordinary local actor declaration')
    return hits[0]
def stage_metadata(m,root,project,s,g,output,declared,*,approved_media=False):
    need(approved_media is True,'exact separately authorized private ordinary local actor source required');MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g);declared_scope(project,declared,s,g,rec);d=derive(live,c,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.d==live.d and n.source_ok(),'source-local actor scope changed during staging')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'ordinary actor asset metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as REC
    return REC.build(MODE,False,declared,b,rec,s,g)
def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='CSOA-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current local ordinary source actor, asset, pose and rig; no motion or visual approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='actual selected approved source-local geometry and independent C2/C3/pose evidence',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(a['kind']==KIND and a['draft'] is False,'wrong ordinary non-draft actor binding');MA.active(MODE);o=declaration(c.id);MA.require(c.m,c.project,MODE,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec);rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign ordinary local actor output path')
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'stale current actor source proof')
        return row('PASS','current approved local actor/rig/asset identity only; qualified motion, actual exposure and shot art remain separate')
    except (PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except Exception as e:return row('FAIL',e)

REGISTRY=[dict(id='CSOA-01',family='chapter-source-local-ordinary-actor-binding',department='character-design',purpose='exact current local source actor, independently approved rig, pack and articulation identity',applies_to=['studio'],inputs=['plan-2','metric-layout','stage',I.BIND,*ROLES.values()],unit='artifact',tolerance='exact source actor asset identity and current selected lineage',tolerance_source='current independently reviewed source-local geometry and complete current C2/C3 pose evidence',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual approved private character/pose source not enrolled; numeric fixture does not confer approval',faults=['chapter_scene_ordinary_actor_binding:test_actual_two_local_numeric_actor_scopes','chapter_scene_ordinary_actor_binding:test_no_private_source_or_generic_identity_fallback'])]
