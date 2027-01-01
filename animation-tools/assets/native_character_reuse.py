"""Current chapter adoption of already present exact approved character lineage.

No historical import, media copy, new signing, provider or pose rendering.
Requires prior C2/C3 and all exact articulation evidence already registered and
independently current, plus current source permission and source-bound DJ reuse.
"""
from pathlib import Path
from assets import design_jobs as DJ, design_adoption as DA,pack as PACK
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from manifest import Manifest
from studio import role_output as RO
RULES='native-character-reuse-2';KIND='native-character-reuse-proof';MODE=KIND
EXPECTED={'plan':'plan-2','source_record':'chapter-source-record','jobs':'design-job-set','sheet':'character-sheet','skeleton':'skeleton','pack':'asset-pack','adoption':'candidate-design-adoption','articulation':'articulation'}
def need(ok,msg):
    if not ok:raise ValueError(msg)

def selection(doc,pack_pin,entity):
    need(doc.get('source_mode')=='chapter-package' and doc.get('source_authorized') is True and doc.get('plan_reviewed') is True,'current source/independent plan approval missing')
    rows=[j for j in doc['jobs'] if j.get('scope',{}).get('kind')=='character' and j['scope'].get('canonical_entity')==entity]
    need(len(rows)==1,'ambiguous or absent current canonical character identity')
    j=rows[0]
    need(j['status']=='REUSE_APPROVED_EXACT_PACK' and j['reusable_pack']==pack_pin and not j['holds'] and j.get('dispatch_authorized') is False,'current authorized state/source does not select this exact approved pack')
    need(j['job_id']=='design:'+W.sha(W.canon({k:v for k,v in j.items() if k!='job_id'})),'current reuse choice checksum differs')
    return j

def package_contract(S,K,P,A,T,current,prior,pins):
    need(S.get('path_scope')=='registered-project-root' and S.get('fixture') is False and 'approval' in S,'no legacy/generic source sheet in native reuse')
    need(S['character']==K['character']==P['actor']==A['actor'],'foreign character across prior pack/sheet/rig')
    need(K['sheet']['sha256']==pins['sheet']['sha256'] and P['sheet']['sha256']==pins['sheet']['sha256'] and P['skeleton']['sha256']==pins['skeleton']['sha256'],'prior pack and rig not from exact current sheet versions')
    need(A.get('authority')=='LINK_ONLY_EXISTING_CURRENT_APPROVED_C2_C3_ASSETS' and A['sheet']==pins['sheet'] and A['skeleton']==pins['skeleton'] and A['asset_pack']==pins['pack'] and A['state']==P['active_state'],'foreign or stale approved C2/C3 adoption')
    need(T.get('format')=='articulation-2' and T['sheet']==pins['sheet'] and T['skeleton']==pins['skeleton'],'legacy or foreign prior articulation scope')
    from studio.native_character_contract import pose_slots
    poses=T['poses'];keys=pose_slots()
    need(len(poses)==len(keys) and {x['item'] for x in poses}==set(keys) and len({x['job'] for x in poses})==len(keys) and len({x['picture']['sha256'] for x in poses})==len(keys),'prior 45 actual pose evidence roster missing, duplicated or foreign')
    need(current.get('status')==prior.get('status')=='SOURCE_REPLAY_MATCH' and current['series_id']==prior['series_id'] and type(current['chapter']) is int and type(prior['chapter']) is int and prior['chapter']<=current['chapter'],'foreign series, future chapter or unresolved original source permissions')
    return A['canonical_entity']

def derive_historical(m,c,rec,selected,guards):
    """Current proof after distinct historical transfer + fresh C2/C3/pose
    gates. Old pack hash only authorizes the source archive, never a current
    pack hash equality or copied owner signature."""
    from assets import historical_character_archive as HCA,historical_character_readoption as HCR,historical_character_observation as HCO,historical_character_roles as HR,component_catalog as CC
    ids=[i for i in selected if rec[i][1]['kind']!='code'];expected=dict(EXPECTED,archive=HCA.ARCHIVE,work=HCR.KIND)
    roles={k:DA._role(rec,ids,v) for k,v in expected.items()};need(set(ids)==set(roles.values()) and len(ids)==len(roles),'wrong exact current historical re-adoption roles')
    need(m.source_ok() and all(not rec[i][1]['draft'] for i in ids),'current signed source scope and non-draft current character required')
    PC.approved(c,m,[*selected,*guards])
    for role,gs in dict(source_record=['source-context'],jobs=['design-jobs'],sheet=['character-sheet'],skeleton=['skeleton'],pack=['pack','visual-art'],adoption=['design-adoption'],articulation=['articulation'],archive=['historical-archive'],work=['historical-readoption-jobs']).items():
        for g in gs:need(DA.approved_live(m,roles[role],g),'current independent '+role+' '+g+' evidence missing')
    p={k:PC.pin(rec[i][1]) for k,i in roles.items()};D={k:DA._read(rec,i) for k,i in roles.items()};A=D['archive'];W0=D['work'];J=D['jobs'];S=D['sheet']
    need(A['current_source']==p['source_record'] and W0['archive']==p['archive'] and W0['current_design_jobs']==p['jobs'] and W0['current_source']==p['source_record'] and J['roles']['source_record']==roles['source_record'] and J['roles']['plan']==roles['plan'],'current source/design/transfer scope differs')
    sourcehistory={i for i in m._upstream(roles['sheet']) if rec[i][1]['kind']=='chapter-source-record'};need(sourcehistory=={roles['source_record']},'re-adopted current sheet must bind only current authorized source')
    # Actual archive gate proved prior same-series historical chapter; the
    # current sheet/rig/pack/adoption/articulation must all be fresh current.
    prior=dict(status='SOURCE_REPLAY_MATCH',series_id=A['series'],chapter=A['historical_chapter'])
    entity=package_contract(S,D['skeleton'],D['pack'],D['adoption'],D['articulation'],D['source_record'],prior,p)
    need(entity==A['entity']==W0['entity'] and S['character']==W0['actor'] and D['pack']['active_state']==A['state']==W0['state'],'foreign current historical actor/state')
    choices=[j for j in J['jobs'] if j['scope']['kind']=='character' and j['scope']['canonical_entity']==entity];need(len(choices)==1 and choices[0]['job_id']==W0['current_design_job'],'wrong exact current design job')
    # No after-the-fact REUSE_APPROVED_EXACT_PACK requirement: design jobs ran
    # before new pack existed; archived prior pack hash and current role
    # mapping, not equality of new root-dependent bytes, prove this choice.
    ad=D['adoption'];ri=ad['recipe']['id'];li=ad['multiview_pack']['id']
    need({ri,li}<=m._upstream(roles['adoption']) and ad['recipe']==PC.pin(rec[ri][1]) and ad['multiview_pack']==PC.pin(rec[li][1]) and DA.approved_live(m,ri,'design-recipe') and DA.approved_live(m,li,'approved-multiview-link'),'current exact fresh C2 recipe and C3 link missing')
    link=DA._read(rec,li);ci=link['recipe']['id'];need(ci in m._upstream(li) and link['recipe']==PC.pin(rec[ci][1]) and DA.approved_live(m,ci,'component-catalog-recipe'),'current independently reviewed C3 recipe missing')
    C2=DA._read(rec,ri);C3=DA._read(rec,ci);gi=C3['multiview']['job_set']['id'];need(gi in m._upstream(ci) and C3['multiview']['job_set']==PC.pin(rec[gi][1]) and DA.approved_live(m,gi,'historical-component-geometry'),'current source geometry not independently checked')
    geom=DA._read(rec,gi);need(geom['component_basis']['sheet']==p['sheet'] and geom['component_basis']['skeleton']==p['skeleton'],'current exact re-adopted C2/rig geometry mismatch')
    mapping=HR.current_recipes(A,p['archive'],W0,p['work'],S['character'],C2,C3,geom,PC.pin(rec[gi][1]))
    for row in mapping['C2']+mapping['C3']:
        raw=row['candidate'];need(raw['id'] in m._upstream(roles['adoption']) and raw==PC.pin(rec[raw['id']][1]) and DA.approved_live(m,raw['id'],'historical-candidate'),'current re-adoption candidate missing exact current live lineage')
    art=D['articulation'];parents={x['id'] for x in rec[roles['articulation']][1]['parents']};job=art['jobs']['id']
    need(job in parents and art['jobs']==PC.pin(rec[job][1]) and DA.approved_live(m,job,'assembly-jobs'),'current fresh pose job roster stale')
    for pose in art['poses']:
        e=pose['evidence']['id'];need(e in parents and pose['evidence']==PC.pin(rec[e][1]) and DA.approved_live(m,e,'pose-evidence'),'current fresh independently observed pose evidence missing')
    return dict(format=RULES,authority='CURRENT_SOURCE_AUTHORIZED_REVALIDATED_HISTORICAL_CHARACTER_REUSE',roles=p,series=A['series'],chapter=A['chapter'],historical_chapter=A['historical_chapter'],actor=S['character'],state=W0['state'],canonical_entity=entity,job=W0['current_design_job'],pose_count=len(art['poses']),prior_pack=A['prior_roles']['pack'],current_pack=p['pack'],current_role_map_sha256=W.sha(W.canon(mapping)),historical_import_performed=True,approval_transferred=False,provider_authorized=False,production_release=False)

def derive(m,c,rec,selected,guards):
    if any(rec[i][1]['kind']=='historical-character-readoption-jobs' for i in selected):return derive_historical(m,c,rec,selected,guards)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];roles={k:DA._role(rec,ids,v) for k,v in EXPECTED.items()}
    need(set(roles.values())==set(ids) and len(ids)==len(roles),'wrong exact selected current character adoption roles')
    allrows=m.d['artifacts'];p={k:PC.pin(rec[i][1]) for k,i in roles.items()}
    need(all(not rec[i][1]['draft'] for i in ids) and m.source_ok(),'draft or current signed exact source rights absent')
    PC.approved(c,m,[*selected,*guards])
    for role,gates in {'source_record':['source-context'],'jobs':['design-jobs'],'sheet':['character-sheet'],'skeleton':['skeleton'],'pack':['pack','visual-art'],'adoption':['design-adoption'],'articulation':['articulation']}.items():
        for gate in gates:need(DA.approved_live(m,roles[role],gate),'current independent '+role+' '+gate+' evidence missing')
    D={k:DA._read(rec,i) for k,i in roles.items()}
    j=D['jobs'];need(j['roles']['source_record']==roles['source_record'] and j['roles']['plan']==roles['plan'],'current design jobs point to different chapter/plan')
    history={i for i in m._upstream(roles['sheet']) if allrows[i]['kind']=='chapter-source-record'}
    need(len(history)==1,'prior root-scoped sheet lacks unique registered historical source authority')
    h=next(iter(history));need(h in rec and DA.approved_live(m,h,'source-context'),'current historical source rights/replay missing')
    old=DA._read(rec,h)
    entity=package_contract(D['sheet'],D['skeleton'],D['pack'],D['adoption'],D['articulation'],D['source_record'],old,p)
    choose=selection(j,DJ.pin(m,roles['pack'])[0],entity)
    art=D['articulation'];parents={x['id'] for x in rec[roles['articulation']][1]['parents']};job=art['jobs']['id']
    need(job in parents and job in rec and art['jobs']==PC.pin(rec[job][1]) and DA.approved_live(m,job,'assembly-jobs'),'prior exact pose job roster stale')
    for pose in art['poses']:
        e=pose['evidence']['id'];need(e in parents and e in rec and pose['evidence']==PC.pin(rec[e][1]) and DA.approved_live(m,e,'pose-evidence'),'prior exact independently observed pose evidence stale')
    return dict(format=RULES,authority='CURRENT_SOURCE_AUTHORIZED_EXACT_PREVIOUS_CHARACTER_REUSE_ONLY',roles=p,prior_source=PC.pin(rec[h][1]),series=D['source_record']['series_id'],chapter=D['source_record']['chapter'],actor=D['adoption']['actor'],state=D['pack']['active_state'],canonical_entity=entity,job=choose['job_id'],pose_count=len(art['poses']),source_permission_sha256=W.sha(W.canon(m.d['source'])),historical_import_performed=False,provider_authorized=False,production_release=False)

def declaration(id):return dict(id=id,kind=KIND,path='native-character-reuse-proof.json')
def historical_source_scope(m,project,selected):
    from assets import historical_character_archive as HCA
    ids=[i for i in selected if m.d['artifacts'].get(i,{}).get('kind')==HCA.ARCHIVE]
    if ids:
        if len(ids)!=1:raise HCA.Hold('exact one current historical archive source scope required')
        HCA.require_read_scope(m,project,ids[0],'assets/historical_character_archive.py',HCA.ARCHIVE)

def stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    if code_only:
        need(output is None,'code-only preview cannot stage');return dict(format=RULES,authority='CODE_ONLY_NO_REUSE_STAGE',production_release=False)
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact reuse proof metadata path')
    historical_source_scope(m,project,selected)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);d=derive(live,c,rec,selected,guards);CW.snapshot_same(live,c,rec,selected,guards);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(W.sha(f.read_bytes())==W.sha(raw),'reuse scope changed while publishing')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,output=dict(declared,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected],guards=[PC.pin(rec[i][1]) for i in guards],production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return [dict(rule='NCR-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='current source-bound exact current approved typed character lineage with all 45 independent pose witnesses',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current authorized source, actual plan reuse choice and exact historical typed gate witnesses',checker='assets/native_character_reuse.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    from assets import historical_character_archive as HCA
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);historical_source_scope(m,c.project,[r['id'] for r in m.d['artifacts'][c.id]['parents']]);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:r for i,r in full.items() if i!=c.id};need(a['kind']==KIND and not a['draft'],'wrong typed current reuse proof')
        d=derive(m,c,rec,[r['id'] for r in a['parents']],[r['id'] for r in a.get('guard_parents',[])])
        need(d==W.exact_json(c.file.read_bytes(),'native character reuse') and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'current reuse record stale or differs')
        return row('PASS','exact current source-selected independently re-adopted historical character lineage; fresh current pose approval, no provider art generation' if d['historical_import_performed'] else 'exact current source-selected prior approved character lineage; no new pose rendering or provider authorization')
    except HCA.Hold as e:return row('NEEDS REVIEW',str(e)[:240])
    except (Exception,SystemExit):return row('FAIL','current source-authorized typed prior character reuse evidence refused')
REGISTRY=[dict(id='NCR-01',family='native-character-reuse',purpose='current authorized same-series character state/pack and exact independent prior C2/C3/45-pose readiness reused without art generation',applies_to=['studio'],inputs=list(EXPECTED.values())+['historical-character-archive','historical-character-readoption-jobs'],unit='item',tolerance='exact source/actor/state/hash and all current pose witnesses',tolerance_source='current registered chapter as-of and prior exact typed character lineage',department='character-design',severity='blocking',checker='assets/native_character_reuse.py:gate',controls=['native_character_reuse:test_exact_pure_choice_and_prior_scope'],faults=['native_character_reuse:test_foreign_future_legacy_and_missing_pose_refused','native_character_reuse:test_actual_missing_registered_scope_refused'],note='Positive pure metadata contract only; real historical archive import and approved current art remain unproved.')]
