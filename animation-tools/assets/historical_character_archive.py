"""Cross-manifest character archive verification and exact candidate transfer.

The prior manifest remains the authority for its own signatures and witnesses.
The current project independently authorizes exact metadata records and current
as-of catalogue. No old signature, root-relative metadata, pose approval or
gate verdict is imported/rebound. Future copying stages only candidate art;
new current C2/C3 adoption, independent visual review and articulation gates
must still run. No network, provider, codec or signing.
"""
from pathlib import Path
import re
from assets import native_character_reuse as NCR,design_adoption as DA,design_jobs as DJ
from finish import production_cels as PC,production_cel_worker as CW
from motion import worker as W
from studio import signer as SG,media_authority as MA,role_output as RO
from manifest import Manifest
from series import source_text as ST
ROOT=Path(__file__).resolve().parents[1]
ARCHIVE='historical-character-archive';RULES='historical-character-archive-3'
INTENT='historical-character-transfer-intent-1';CANDIDATE='historical-character-asset-candidate';CANDIDATE_RULE='historical-character-asset-candidate-1'
MODES=(ARCHIVE,CANDIDATE)
ROLES={'sheet':'character-sheet','skeleton':'skeleton','catalog':'asset-catalog','pack':'asset-pack','link':'approved-multiview-asset-pack','adoption':'candidate-design-adoption','articulation':'articulation','source':'chapter-source-record'}
GATES={'sheet':('character-sheet',),'skeleton':('skeleton',),'catalog':('catalog',),'pack':('pack','visual-art'),'link':('approved-multiview-link',),'adoption':('design-adoption',),'articulation':('articulation',),'source':('source-context',)}
SOURCE_KINDS={'design-view-materialized':'view-materialized','component-materialized':'component-materialized'}
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def hold(ok,msg):
    if not ok:raise Hold(msg)
def read(p):return W.exact_json(Path(p).read_bytes(),'exact historical metadata')
def pvalid(p):
    return type(p) is dict and set(p)=={'id','kind','version','fp','sha256'} and type(p['version']) is int and p['version']>=1 and W.ishex(p['fp']) and W.ishex(p['sha256']) and type(p['id']) is str and bool(p['id'])

def validate_intent(d):
    need(type(d) is dict and set(d)=={'format','prior_manifest','prior_project','prior_roles','current_source','series','chapter','entity','state'} and d['format']==INTENT,'wrong exact historical transfer intent')
    for key in ('prior_manifest','prior_project','current_source'):need(pvalid(d[key]),'invalid exact transfer source pin')
    need(d['prior_manifest']['kind']==d['prior_project']['kind']=='data' and d['current_source']['kind']=='chapter-source-record','wrong typed transfer input')
    need(type(d['prior_roles']) is dict and set(d['prior_roles'])==set(ROLES),'incomplete historical role roster')
    for k,v in d['prior_roles'].items():need(pvalid(v) and v['kind']==ROLES[k],'wrong historical typed role')
    need(len({v['id'] for v in d['prior_roles'].values()})==len(ROLES),'aliased historical role')
    need(type(d['chapter']) is int and d['chapter']>=1 and all(type(d[k]) is str and d[k] for k in ('series','entity','state')),'invalid explicit chapter/actor/state scope')
    return d

def current_catalog(ctx,intent,pack,pack_doc=None,*,include_scope=False):
    """Prior pack must be exact currently authorized as-of asset, with one
    independently resolved state. A similar role/hash or future scope is not reuse."""
    need(type(ctx) is dict and ctx.get('chapter')==intent['chapter'],'wrong current chapter context')
    world=ctx.get('world_reference') or {};asof=world.get('catalog_as_of') or {}
    statefacts=DJ._state_facts(intent['entity'],asof)
    from assets import character_state_compatibility as CS
    scope=CS.source_state(intent['entity'],statefacts,asof)
    need(scope['state']==intent['state'],'current canonical costume/state unknown or conflicting')
    if scope['hair'] is not None or pack_doc is not None:CS.compatible(scope,pack_doc)
    if DJ.source_palette_constraints(asof,intent['entity'],intent['state']):
        need(pack_doc is not None and DJ.palette_matches(asof,intent['entity'],intent['state'],DJ.pack_palette(pack_doc)),'historical current source palette/lighting differs from exact prior pack')
    assets=[x for x in asof.get('assets',[]) if x.get('entity')==intent['entity'] and x.get('kind')=='asset-pack' and x.get('state')==intent['state'] and x.get('sha256')==pack['sha256']]
    need(len(assets)==1,'historical asset not unique exact currently authorized as-of catalogue pack')
    digest=W.sha(W.canon(assets[0]))
    return (digest,scope) if include_scope else digest

def producer(m,project,artifact,worker,mode):
    """Metadata-only exact current producer declaration; no file/byte read."""
    a=m.d['artifacts'].get(artifact)
    rows=[s for s in project.get('stages',[]) if s.get('run')==['{py}',worker,mode] and isinstance(s.get('makes'),list) and len(s['makes'])==1 and s['makes'][0].get('id')==artifact]
    if not a or a.get('draft') or len(rows)!=1:raise Hold('exact current registered historical producer missing')
    o=rows[0]['makes'][0]
    if o.get('kind')!=a['kind'] or Path(o.get('path','')).name!=Path(a['path']).name:raise Hold('historical producer does not name exact current typed artifact')
    from studio import run as RUN
    if RUN.coordinator_mode(rows[0])!=mode:raise Hold('historical producer is not exact trusted coordinator')
    return o

def require_read_scope(m,project,artifact,worker,mode):
    """Current independently signed owner media scope before private hashes.
    No PC.exact, read, decode or path probing before scope check."""
    o=producer(m,project,artifact,worker,mode)
    try:MA.require(m,project,mode,o)
    except MA.Refused as e:raise Hold('current owner authorized historical source read missing') from e
    return o

def historical_ancestry(m,artifact):
    """Exact registered metadata scan only; no source byte reads."""
    return any(m.d['artifacts'].get(i,{}).get('kind') in (ARCHIVE,CANDIDATE,'historical-character-readoption-jobs','historical-current-component-geometry','historical-character-asset-observation') for i in {artifact}|m._all_upstream(artifact))

def trust_pair(current,old):
    need(current.path.resolve()!=old.path.resolve() and current.root.resolve()!=old.root.resolve(),'not distinct manifest roots')
    need(current.trust.resolve()==old.trust.resolve()==SG.PINNED.resolve(),'historical actual transfer requires pinned enrolled production trust')
    need(current.source_ok() and old.source_ok(),'current or prior exact owner source authorization absent')
    a=current.d['source'];b=old.d['source']
    need((a.get('by'),a.get('key_id'))==(b.get('by'),b.get('key_id')) and a.get('by') and a.get('key_id'),'different source owner; no implicit transfer across owners')
    return W.sha(W.canon(a)),W.sha(W.canon(b))

def relevant_permission_digest(m,records):
    """Stable exact approved source subset, not an old signature transplant.
    Fresh current source_ok is always mandatory. Adding independently authorized
    later observation roots cannot invalidate already immutable candidate pins;
    changes/revocations to these exact relevant roots or owner/key still do."""
    need(m.source_ok(),'fresh current source authorization required')
    scope=m.source_scope();owner=m.d['source']
    rows=[x for x in scope['inputs'] if x['id'] in records]
    ids={x['id'] for x in rows}
    need(all(i in ids for i,(_,a) in records.items() if not a['parents'] or i.startswith('src:') or a['kind']=='panel'),'historical archive relevant source root not actually authorized')
    return W.sha(W.canon(dict(identity=scope['identity'],owner=owner['by'],key_id=owner['key_id'],origin=owner.get('origin'),rights_note=owner.get('note'),inputs=rows)))

def approved_art_refs(old,V,rec,selected_ancestry):
    from assets.design_paths import resolve
    # Exact signed actor package supplies every view incl separately observed
    # foot views, which are not in D.assets. Never all art in shared ancestors.
    dp=resolve(old.root,V['sheet']['design_set']['file']);matches=[i for i in selected_ancestry if rec[i][0]==dp and rec[i][1]['kind']=='c2-design-set' and rec[i][1]['sha256']==V['sheet']['design_set']['sha256']]
    need(len(matches)==1,'prior approved actor design set missing exact typed path');d=DA._read(rec,matches[0])
    pk=[i for i in selected_ancestry if rec[i][1]['kind']=='c2-unsigned-package' and i in old._upstream(V['_sheet_id'])]
    need(len(pk)==1 and DA.approved_live(old,pk[0],'c2-package'),'prior exact current actor C2 package missing');package=DA._read(rec,pk[0])
    need(package['actor']==V['sheet']['character'] and package['state']==V['pack']['active_state'],'prior C2 package actor/state differs')
    mi=V['link']['multiview']['id'];need(mi in selected_ancestry and V['link']['multiview']==PC.pin(rec[mi][1]),'prior directional catalog exact pin missing');multi=DA._read(rec,mi)
    refs={}
    def add(path,h,role):
        resolve(old.root,path);key=(path,h);need(W.ishex(h) and key not in refs,'ambiguous duplicate prior referenced art identity');refs[key]=role
    for v in package['views']:
        i=v['pin']['id'];need(i in selected_ancestry and PC.pin(rec[i][1])==v['pin'] and rec[i][0]==resolve(old.root,v['path']),'prior exact typed C2 view missing')
        add(v['path'],v['pin']['sha256'],dict(kind='design-view-materialized',role=v['role'],view=None,side=None))
    need({(a['file'],a['sha256']) for a in d['assets']+V['sheet']['hands']}<=set(refs),'prior signed design view/hands not covered')
    for e in multi['entries']:
        a=e['art'];add(a['file'],a['sha256'],dict(kind='component-materialized',role=e['role'],view=e['view'],side=e['side']))
    hold(refs,'prior exact actor art refs absent');return refs

def roster_rows(old,rec,selected_ancestry,expected):
    out=[];seen=set();matched=set()
    for i in sorted(selected_ancestry):
        p,a=rec[i]
        if a['kind'] not in SOURCE_KINDS:continue
        if not p.is_relative_to(old.root.resolve()):continue
        key=(p.relative_to(old.root.resolve()).as_posix(),a['sha256'])
        if key not in expected:continue
        need(expected[key]['kind']==a['kind'] and key not in matched,'wrong/duplicate approved art role');matched.add(key)
        need(not a['draft'] and DA.approved_live(old,i,SOURCE_KINDS[a['kind']]),'historical source art lacks current independent materialization witness')
        need(p.is_relative_to(old.root.resolve()) and p.suffix.lower()=='.png','historical transferable source is not exact root-scoped PNG')
        rel=p.relative_to(old.root.resolve()).as_posix()
        need(rel not in seen,'duplicate historical source path');seen.add(rel)
        row=dict(source=PC.pin(a),path=rel,role=expected[key],draws=a.get('draws'),authority='CANDIDATE_BYTES_ONLY_NO_CURRENT_ROLE_OR_VISUAL_APPROVAL')
        row['item']=W.sha(W.canon(row));out.append(row)
    need(matched==set(expected),'one or more signed exact actor art references not current typed materialized sources')
    hold(out and any(x['source']['kind']=='design-view-materialized' for x in out) and any(x['source']['kind']=='component-materialized' for x in out),'complete historical native source art roster absent')
    return out

def archive_scope(m,c,rec,selected,guards):
    from gateset import Ctx
    ids=[i for i in selected if rec[i][1]['kind']!='code'];cur=DA._role(rec,ids,'chapter-source-record')
    data=[i for i in ids if rec[i][1]['kind']=='data'];need(len(data)==3 and set(ids)=={cur,*data},'select exact current source, transfer intent, historical manifest and project')
    # No speculative open of arbitrary files: each selected input is registered
    # and owner-authorized before its content is inspected.
    PC.approved(c,m,[*selected,*guards]);need(DA.approved_live(m,cur,'source-context'),'current chapter source replay not live')
    intents=[]
    for i in data:
        d=DA._read(rec,i)
        if d.get('format')==INTENT:intents.append((i,d))
    need(len(intents)==1,'one exact historical transfer intent required');ti,D=intents[0];validate_intent(D)
    prior_mid=D['prior_manifest']['id'];prior_pid=D['prior_project']['id']
    need(set(data)=={ti,prior_mid,prior_pid} and D['prior_manifest']==PC.pin(rec[prior_mid][1]) and D['prior_project']==PC.pin(rec[prior_pid][1]) and D['current_source']==PC.pin(rec[cur][1]),'intent does not bind exact registered historical metadata/current source')
    for i in (ti,prior_mid,prior_pid):need(not rec[i][1]['draft'] and not rec[i][1]['parents'] and not rec[i][1].get('guard_parents'),'historical archive intent/manifest/project must be exact independently registered source inputs')
    current=DA._read(rec,cur);need(current['status']=='SOURCE_REPLAY_MATCH' and current['series_id']==D['series'] and current['chapter']==D['chapter'],'current source scope differs from transfer intent')
    q=DA._read(rec,prior_pid);need(type(q) is dict and type(q.get('name')) is str and type(q.get('stages')) is list and q['name'],'invalid prior exact production project')
    old=Manifest(rec[prior_mid][0],project=q['name'],trust=m.trust)
    _,prior_own=trust_pair(m,old);own=relevant_permission_digest(m,rec);oldctx=Ctx(c.root,q,old.path,m=old,id=None)
    roles={k:v['id'] for k,v in D['prior_roles'].items()};allrec={}
    for role,i in roles.items():
        a=old.d['artifacts'].get(i);need(a is not None and PC.pin(a)==D['prior_roles'][role] and not a['draft'],'stale/foreign historical registered role')
        allrec.update(PC.exact(old,oldctx,i))
    # Mandatory current-process historical gate replay, never a saved PASS.
    PC.approved(oldctx,old,list(roles.values()))
    for role,gs in GATES.items():
        for g in gs:hold(DA.approved_live(old,roles[role],g),'historical current independent '+role+' '+g+' witness missing')
    V={k:DA._read(allrec,i) for k,i in roles.items()}
    oldsource=V['source'];need(oldsource['status']=='SOURCE_REPLAY_MATCH' and oldsource['series_id']==D['series'] and oldsource['chapter']<=D['chapter'],'historical source outside current same-series as-of scope')
    need({roles['source']}=={i for i in old._upstream(roles['sheet']) if old.d['artifacts'][i]['kind']=='chapter-source-record'},'historical sheet source ancestry ambiguous/foreign')
    entity=NCR.package_contract(V['sheet'],V['skeleton'],V['pack'],V['adoption'],V['articulation'],current,oldsource,D['prior_roles'])
    need(entity==D['entity'] and V['pack']['active_state']==D['state'],'actual prior character/state differs')
    need({roles['catalog'],roles['sheet'],roles['skeleton']}<=old._upstream(roles['pack']) and {roles['pack'],roles['catalog']}<=old._upstream(roles['link']) and roles['link'] in old._upstream(roles['adoption']),'historical typed source pack/adoption lineage incomplete')
    art=V['articulation'];parents={x['id'] for x in allrec[roles['articulation']][1]['parents']}
    jid=art['jobs']['id'];need(jid in parents and jid in allrec and art['jobs']==PC.pin(allrec[jid][1]),'historical pose job roster missing')
    hold(DA.approved_live(old,jid,'assembly-jobs'),'historical live pose job gate missing')
    for pose in art['poses']:
        eid=pose['evidence']['id'];need(eid in parents and eid in allrec and pose['evidence']==PC.pin(allrec[eid][1]),'historical pose evidence version differs')
        hold(DA.approved_live(old,eid,'pose-evidence'),'historical independent pose witness missing')
    cp=current['package']['id'];need(cp in rec and cp in m._upstream(cur) and current['package']['sha256']==rec[cp][1]['sha256'],'current exact source catalogue package missing')
    _,request=ST.source_text(rec[cp][0].read_bytes(),'chapter-package')
    cat,state_scope=current_catalog(request['chapter_context'],D,D['prior_roles']['pack'],V['pack'],include_scope=True)
    selected_old=old._upstream(roles['sheet'])|old._upstream(roles['pack'])|old._upstream(roles['link'])
    items=roster_rows(old,allrec,selected_old,approved_art_refs(old,dict(V,_sheet_id=roles['sheet']),allrec,selected_old))
    prior_graph=[dict(pin=PC.pin(a),parents=a['parents'],guard_parents=a.get('guard_parents',[])) for i,(p,a) in sorted(allrec.items())]
    # Exact prior manifest bytes and every old selected/guard dependency must
    # remain current. No copy/version-reset of source signatures.
    need(W.sha(rec[prior_mid][0].read_bytes())==D['prior_manifest']['sha256'] and Manifest(old.path,project=old.project,trust=old.trust).d==old.d,'historical manifest changed')
    for i in roles.values():
        now=PC.exact(old,oldctx,i);need(now=={j:allrec[j] for j in now},'historical ancestry changed')
    doc=dict(format=RULES,intent=PC.pin(rec[ti][1]),prior_manifest=D['prior_manifest'],prior_project=D['prior_project'],current_source=D['current_source'],prior_roles=D['prior_roles'],series=D['series'],chapter=D['chapter'],historical_chapter=oldsource['chapter'],entity=entity,state=D['state'],catalog_asset_sha256=cat,current_state_compatibility=state_scope,current_permission_sha256=own,prior_permission_sha256=prior_own,prior_closure_sha256=W.sha(W.canon(prior_graph)),transfer=items,authority='CURRENTLY_VERIFIED_PRIOR_ASSET_TRANSFER_CANDIDATES_ONLY',approval_transferred=False,production_release=False)
    return doc,old,allrec

def declaration(mode,id,item=None):
    need(mode in MODES and DA.plain(id),'invalid historical transfer output')
    if mode==ARCHIVE:return dict(id=id,kind=mode,path=RO.scoped(id,'historical-character-archive.json'))
    need(W.ishex(item),'exact historical asset item required');return dict(id=id,kind=mode,path='historical-asset-'+item+'.png')
def candidate_item(doc,item):
    need(doc.get('format')==RULES and doc.get('approval_transferred') is False and doc.get('production_release') is False,'invalid archive authority')
    rows=[r for r in doc['transfer'] if r['item']==item];need(len(rows)==1,'unknown/duplicate historical asset item')
    r=rows[0];need(set(r)=={'source','path','role','draws','authority','item'} and type(r['role']) is dict and set(r['role'])=={'kind','role','view','side'} and r['role']['kind']==r['source']['kind'] and r['source']['kind'] in SOURCE_KINDS and W.sha(W.canon({k:v for k,v in r.items() if k!='item'}))==item,'historical asset role/identity changed')
    return r

def candidate_scope(m,c,rec,selected,guards,o):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ai=DA._role(rec,ids,ARCHIVE);need(set(ids)=={ai},'candidate selects only exact approved archive')
    PC.approved(c,m,[*selected,*guards]);need(DA.approved_live(m,ai,'historical-archive'),'current verified historical archive witness missing')
    a=rec[ai][1];s=[x['id'] for x in a['parents']];g=[x['id'] for x in a.get('guard_parents',[])];D,old,allrec=archive_scope(m,c,rec,s,g)
    need(D==DA._read(rec,ai),'historical archive changed since approval')
    match=re.fullmatch(r'historical-asset-([a-f0-9]{64})\.png',o['path']);need(match is not None and o==declaration(CANDIDATE,o['id'],match.group(1)),'wrong exact historical asset candidate declaration')
    row=candidate_item(D,match.group(1));p,b=allrec[row['source']['id']];need(PC.pin(b)==row['source'] and p.relative_to(old.root.resolve()).as_posix()==row['path'],'historical candidate file differs')
    return p,row

def stage(m,root,project,selected,guards,output,declared,*,mode,approved_media=False,code_only=True):
    need(mode in MODES,'unknown historical archive mode')
    if mode==CANDIDATE:
        need(approved_media is True and code_only is False,'actual historical candidate copy requires exact signed media scope');MA.active(mode)
    elif code_only:
        need(output is None,'preview must not stage');return dict(authority='CODE_ONLY_NO_HISTORICAL_SOURCE_ACCESS',approval_transferred=False)
    else:
        need(approved_media is True,'actual historical archive verification reads prior asset hashes; signed media scope required');MA.active(mode)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    if mode==ARCHIVE:
        need(RO.matches(declared,dict(id=declared['id'],kind=mode,path='historical-character-archive.json')),'wrong scoped archive declaration')
        D,_,_=archive_scope(live,c,rec,selected,guards);raw=W.canon(D)+b'\n'
    else:
        source,row=candidate_scope(live,c,rec,selected,guards,declared);MA.active(mode);raw=source.read_bytes();need(W.sha(raw)==row['source']['sha256'],'historical source bytes changed')
    CW.snapshot_same(live,c,rec,selected,guards)
    MA.active(mode)
    CW.attempt_folder(live,p);W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        CW.snapshot_same(live,c,rec,selected,guards);MA.active(mode)
        if mode==CANDIDATE:
            MA.active(mode);source2,row2=candidate_scope(live,c,rec,selected,guards,declared);need(source2==source and row2==row and W.sha(source2.read_bytes())==W.sha(raw),'historical candidate source changed during stage')
        else:need(archive_scope(live,c,rec,selected,guards)[0]==D,'historical archive source changed during stage')
        need(W.sha(f.read_bytes())==W.sha(raw),'staged historical bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output=dict(declared,sha256=W.sha(raw)),approval_transferred=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rv=RULES if mode==ARCHIVE else CANDIDATE_RULE;rule='HCA-01' if mode==ARCHIVE else 'HCA-02'
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=msg,expected='current owner-authorized prior same-series exact independently witnessed lineage or unchanged candidate bytes only',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='exact historical and current manifest cross-check',checker='assets/historical_character_archive.py',checker_version=rv,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);require_read_scope(m,c.project,c.id,'assets/historical_character_archive.py',mode);full=PC.exact(m,c,c.id);a=full[c.id][1];rec={i:r for i,r in full.items() if i!=c.id};s=[r['id'] for r in a['parents']];g=[r['id'] for r in a.get('guard_parents',[])]
        need(not a['draft'],'draft historical transfer cannot count')
        if mode==ARCHIVE:
            D,_,_=archive_scope(m,c,rec,s,g);need(D==read(c.file),'wrong current historical archive')
        else:
            p,r=candidate_scope(m,c,rec,s,g,dict(id=c.id,kind=mode,path=c.file.name));need(W.sha(c.file.read_bytes())==W.sha(p.read_bytes())==r['source']['sha256'],'historical candidate bytes differ')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==full,'current historical transfer scope changed')
        return row('PASS','exact historically verified source or raw candidate only; no current owner/visual/articulation approval transferred')
    except (Hold,PC.Hold) as e:return row('NEEDS REVIEW',str(e)[:240])
    except Exception:return row('FAIL','invalid current historical character archive or candidate')
REGISTRY=[dict(id=i,family='historical-character-transfer',purpose=p,applies_to=['studio'],inputs=['chapter-source-record','data',ARCHIVE,CANDIDATE],unit='item',tolerance='exact manifests and current source/independent witnesses',tolerance_source='current original and target owner source grants and exact current catalogue as-of',department='character-design',severity='blocking',checker='assets/historical_character_archive.py:gate',controls=[],faults=['f_character_state_compatibility:test_old_named_state_does_not_hide_structured_or_appearance_change','f_character_state_compatibility:test_active_hair_state_and_conflict','f_character_state_compatibility:test_scope_hash_and_missing_or_foreign_current_source','f_historical_character_archive:test_intent','f_historical_character_archive:test_scope'],note='No real approved historical production archive or candidate transfer executed; no approval imported') for i,p in [('HCA-01','exact current historic source archive'),('HCA-02','same historical raw candidate bytes only')]]
