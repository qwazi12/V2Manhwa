"""Current source-reviewed local documentary metric return and actual numeric
layout/stage replay. No global physical plan; no production native motion,
calibrated force, render, cross-scene transit or approval from a fixture.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from motion import layout_approved as LA,layout_requirements as Q,stage as ST,worker as W
from plan import scene_metric_work as M,story_scene_assembly as SA
from studio import media_authority as MA,role_output as RO
from studio.art_terminal_verifier import signed
from studio.reader_attestation import principal_identity
from world import precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
WORKER='motion/scene_local_metric.py'
REVIEW='typed-scene-local-metric-review';RETURN='approved-typed-scene-local-metric-return';MODES=(REVIEW,RETURN)
RR=REVIEW+'-1';AR=RETURN+'-1';OWNER='scene-local-metric-owner';REVIEWER='scene-local-metric-reviewer'
OWNER_RULE=OWNER+'-1';REVIEWER_RULE=REVIEWER+'-1';PACKET='scene-local-metric-input-1'
need=PC.need
def sha(d):return W.sha(W.canon(d))
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid local metric review/return identity')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def roles(mode,kinds):
    q=Counter(kinds)
    if mode==RETURN:return q==Counter({REVIEW:1})
    n=q.pop('data',0);r=q.pop('skeleton',0);a=q.pop('articulation',0)
    return n>=5 and r>=1 and a==r and q==Counter({M.KIND:1})
def intent(work,j):
    # Stable pregrant source semantics, no volatile current source-event,
    # manifest fingerprint or artifact version cycle. Runtime still validates
    # actual full current pins and exact signed source grant.
    return dict(raw_source_sha256=work['raw_source']['sha256'],scene=j['scene'],location=j['source_location'],
        local_plan_sha256=j['source_plan_sha256'],metric_request_sha256=sha(j['metric_request']),
        canonical_location=j['canonical_location'],actor_intrinsics=[dict(entity=a['source_entity'],canonical=a['canonical_entity'],rig_sha256=a['rig']['sha256']) for a in j['actor_intrinsics']],
        prop_intrinsics=[dict(entity=p['source_entity'],canonical=p['canonical_entity'],intrinsic_sha256=p['intrinsic_sha256']) for p in j['prop_intrinsics']])
def numeric(source,reading,work,packet,kit,binding,props,rigs,claims,cals,*,material_document=None):
    hits=[j for j in work['scenes'] if j['scene']==packet['intent']['scene']];need(len(hits)==1,'unknown local scene')
    j=hits[0];need(packet['format']==PACKET and packet['intent']==intent(work,j),'foreign local metric semantic intent')
    a=SA.compile(source,reading);need(a['assembly_sha256']==work['assembly_sha256'],'foreign source scene replay')
    s=next(x for x in a['scenes'] if x['id']==j['scene']);p=s['plan'];sr=W.canon(s['source']);pr=W.canon(p)
    need(p['plan_sha256']==j['source_plan_sha256'],'local source plan drift')
    want=j['actor_intrinsics'];b=LA.LR.bindings(W.canon(binding),rigs)
    need(set(b)=={x['source_entity'] for x in want} and len(set(b.values()))==len(b),'missing/extra/aliased local source rig')
    for x in want:
        i=x['source_entity'];need(W.sha(rigs[b[i]])==x['rig']['sha256'],'foreign local source rig')
        from character import skeleton as SK
        need(abs(SK.Skeleton(W.exact_json(rigs[b[i]],'exact rig')).height-x['height_m'])<=1e-8,'source rig height differs')
    need(set(props['props'])=={x['source_entity'] for x in j['prop_intrinsics']} and all(sha(props['props'][x['source_entity']])==x['intrinsic_sha256'] for x in j['prop_intrinsics']),'wrong local intrinsic prop geometry')
    # Calibration packet itself independently scopes each doc to this
    # exact original source, local scene and same intrinsic assets.
    clean={}
    for i,q in cals.items():
        need(q['scene_intent']==packet['intent'],'foreign local documentary calibration')
        clean[i]={k:v for k,v in q.items() if k!='scene_intent'}
    fields=LA.claim_scope(s['source'],kit,binding,props,claims,clean)
    need(('environment_materials' not in packet and material_document is None) or (material_document is not None and packet.get('environment_materials')==material_document[1]['id']),'exact selected independent material document required')
    proof,C,L=Q.compare_candidate(j['metric_request'],sr,pr,W.canon(kit),W.canon(binding),W.canon(props),rigs,material_document=material_document,scene_intent=packet['intent'])
    materials=proof.get('environment_materials');stage=ST.from_plan(p,L['layout'],environment_surface_materials=materials['surface_materials'] if materials else None);need(not ST.problems(stage),'native local stage refused: '+str(ST.problems(stage)[:2]))
    need(stage['samples_n']==s['window']['native_range'][1]-s['window']['native_range'][0]+1 and stage['source']['plan_sha256']==p['plan_sha256'],'wrong local native clock or source')
    return dict(scene=j['scene'],intent=packet['intent'],fields=fields,constraints=C,layout=L,stage=stage,metric_candidate=proof,source_plan=p,
        authority='EXACT_LOCAL_DOCUMENTARY_NUMERIC_CANDIDATE_ONLY',physical_state_verified=False,physical_support_verified=False,production_release=False)
def stage_materials(proof):
    z=proof['metric_candidate'].get('environment_materials')
    if z is None:return None
    need(z['authority']=='DOCUMENTARY_LITERAL_MATERIAL_IDENTITY_ONLY' and z['physical_verified'] is False and z['visual_verified'] is False and z['production_release'] is False,'invalid local documentary material authority')
    m=z['surface_materials'];need(all(v['sha256']==z['document']['sha256'] for v in m.values()),'foreign local material document bytes')
    return m

def read(rec,i):return W.exact_json(rec[i][0].read_bytes(),'exact local metric source record')
def pin(rec,i):return PC.pin(rec[i][1])
def review(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(REVIEW,RETURN)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(REVIEW,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()),'exact non-draft selected local metric work, source roots and rigs required')
    need(m.source_ok(),'current original source grant required');PC.approved(c,m,ids)
    wi=next(i for i in ids if rec[i][1]['kind']==M.KIND);ds=[o for st in c.project['stages'] if st.get('run')==['{py}',M.WORKER,M.MODE] for o in st.get('makes',[]) if o['id']==wi]
    need(ds==[M.declaration(wi)],'wrong current local metric work producer')
    with MA.stage_scope(m,c.project,M.MODE,ds[0]):
        F=M.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi));PC.wait([x['verdict'] for x in F]==['PASS'],'current local metric work not independently verified')
    MA.active(REVIEW,RETURN)
    work=read(rec,wi);need(work['source_event']==m.d['source']['event'],'foreign current source event')
    roots={i:read(rec,i) for i in ids if rec[i][1]['kind']=='data'}
    need(all(not rec[i][1]['parents'] and not PC.guarded(rec[i][1]) and i in {q['id'] for q in m.source_scope()['inputs']} for i in roots),'all local metric documents must be direct immutable owner-authorized source roots')
    pp=[i for i,d in roots.items() if d.get('format')==PACKET];need(len(pp)==1,'exact one local metric return packet')
    packet=roots[pp[0]];PC.keys(packet,'format intent kit binding claims calibrations'+(' environment_materials' if 'environment_materials' in packet else ''),'local metric return packet')
    docids=[packet['kit'],packet['binding'],packet['claims'],*packet['calibrations']]+([packet['environment_materials']] if 'environment_materials' in packet else [])
    need(len(docids)==len(set(docids)) and set(docids)==set(roots)-set(pp),'exact selected local metric return document roles')
    j=next((j for j in work['scenes'] if j['scene']==packet['intent']['scene']),None);need(j is not None,'foreign work scene')
    rb=roots[packet['binding']];want={a['source_entity']:a for a in j['actor_intrinsics']};rids=[i for i in ids if rec[i][1]['kind']=='skeleton']
    need(set(rids)=={a['rig']['id'] for a in want.values()} and all(pin(rec,a['rig']['id'])==a['rig'] for a in want.values()),'wrong direct selected exact source rigs')
    inf=read(rec,work['intrinsic']['id']);need(pin(rec,work['intrinsic']['id'])==work['intrinsic'],'foreign combined intrinsic binding')
    by={a['source_entity']:a for a in inf['actors']};aids=[i for i in ids if rec[i][1]['kind']=='articulation']
    need(set(aids)=={by[i]['articulation']['id'] for i in want} and all(pin(rec,by[i]['articulation']['id'])==by[i]['articulation'] for i in want),'exact selected current intrinsic articulation per local rig required')
    rigs={rb['bindings'][i]:rec[a['rig']['id']][0].read_bytes() for i,a in want.items()}
    # The current intrinsic documentary prop roster is a selected ancestor,
    # never a fresh arbitrary per-room copy or shape override.
    pr={'format':'metric-prop-geometry-1','props':{}}
    if j['prop_intrinsics']:
        pi=work['prop_binding']['id'];need(pin(rec,pi)==work['prop_binding'],'stale intrinsic prop record')
        gp=read(rec,pi)['geometry'];need(pin(rec,gp['id'])==gp,'foreign intrinsic prop bytes')
        allprops=read(rec,gp['id'])['props'];pr['props']={x['source_entity']:allprops[x['source_entity']] for x in j['prop_intrinsics']}
    source=read(rec,work['source']['id']);reading=read(rec,work['reading']['id'])
    z=numeric(source,reading,work,packet,roots[packet['kit']],rb,pr,rigs,roots[packet['claims']],{i:roots[i] for i in packet['calibrations']},material_document=(rec[packet['environment_materials']][0].read_bytes(),pin(rec,packet['environment_materials'])) if 'environment_materials' in packet else None)
    return dict(format=RR,work=pin(rec,wi),source_event=work['source_event'],documents=[pin(rec,i) for i in sorted(roots)],rigs=[pin(rec,i) for i in sorted(rids)],articulations=[pin(rec,i) for i in sorted(aids)],proof=z,authority='LOCAL_DOCUMENTARY_REVIEW_REQUEST_ONLY',production_release=False)
def decision(role,d):
    need(role in (OWNER,REVIEWER),'invalid local metric reviewer')
    return [dict(rule=role,verdict='PASS',scope_sha256=sha(d),source_event=d['source_event'],observed='Exact local documentary metric inputs and source-bound numeric layout/stage candidate reviewed; no physical support, movement, art or release approval')]
def verify_reviews(m,a,d):
    o=signed(m,a,OWNER,OWNER_RULE,'owner');r=signed(m,a,REVIEWER,REVIEWER_RULE,'reviewer');grant=m.d['source']
    need(principal_identity(o['by'])==principal_identity(grant['by']) and o['key_id']==grant['key_id'] and principal_identity(o['by'])!=principal_identity(r['by']) and o['key_id']!=r['key_id'] and o['evidence']==decision(OWNER,d) and r['evidence']==decision(REVIEWER,d),'missing distinct exact local documentary owner/reviewer scope')
    return dict(owner_event=o['event'],review_event=r['event'])
def derive(m,c,rec,s,g,mode):
    if mode==REVIEW:return review(m,c,rec,s,g)
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(RETURN,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and all(not a['draft'] for _,a in rec.values()),'exact current local metric review only')
    i=ids[0];a=rec[i][1];PC.approved(c,m,[i]);ds=[o for st in c.project['stages'] if st.get('run')==['{py}',WORKER,REVIEW] for o in st.get('makes',[]) if o['id']==i]
    need(ds==[declaration(REVIEW,i)],'exact current metric review declaration required')
    with MA.stage_scope(m,c.project,REVIEW,ds[0]):
        d=review(m,c,rec,PC.selected(a),PC.guarded(a))
    need(d==read(rec,i),'current reviewed local source metric proof differs')
    return dict(format=AR,review=pin(rec,i),source_event=d['source_event'],work=d['work'],proof=d['proof'],reviews=verify_reviews(m,a,d),authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',physical_state_verified=False,physical_support_verified=False,production_release=False)
def declared_scope(project,o,s,g,rec,mode):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong exact local metric declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft local metric declaration required')
    return hits[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'explicit signed private local metric source scope required')
    MA.active(mode);MA.require(m,project,mode,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec,mode)
    d=derive(live,c,rec,selected,guards,mode);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards,mode)==d,'source geometry calibration or review changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'local metric metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(mode=mode,diagnostic=False,output={**declared,'sha256':W.sha(b)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='TSLR-01' if mode==REVIEW else 'TSLR-02';version=RR if mode==REVIEW else AR
    def row(v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current independently reviewed local scene documentary metric inputs, no art or physical support proof',evidence=dict(kind='measured',source='current registered source work, exact independent calibration docs and current signed review',checker=WORKER,checker_version=version,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(mode in MODES and not a['draft'],'local metric approval is not draft metadata')
        MA.active(mode);MA.require(c.m,c.project,mode,declaration(mode,c.id))
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale local metric record')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(mode,c.id);st=declared_scope(c.project,o,s,g,rec,mode)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong local metric output path')
        d=derive(m,c,rec,s,g,mode);need(c.file.read_bytes()==W.canon(d)+b'\n','local metric record differs from independent exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'local metric current source ancestry changed')
        return [row('PASS','current source-specific exact documentary geometry review' if mode==REVIEW else 'exact separately signed current intrinsic documentary scope; art, physical support and release not approved')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

REGISTRY=[dict(id=i,family='typed-scene-local-metric-review',department='layout',purpose=p,applies_to=['studio'],inputs=[M.KIND,REVIEW,RETURN],unit='artifact',tolerance='exact source-local scope, current calibrated documentary fields and independently rederived numeric layout/stage; not physical or visual approval',tolerance_source='current source and signed independent metric scope',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual source approved actor media and independent calibrated source not available; pure numeric fixture cannot verify production gate',faults=['scene_local_metric:test_two_actual_numeric_source_scopes','scene_local_metric:test_private_read_refused','scene_local_metric:test_exact_review_scope_and_roles','original_scene_material_scope:test_two_named_material_current_local_stage']) for i,p in [('TSLR-01','exact local source metric documentary review request'),('TSLR-02','exact distinct current owner/reviewer local documentary metric return')]]
