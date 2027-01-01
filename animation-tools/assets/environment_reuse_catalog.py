"""Historical source-reference metadata for recurring locations and props.

This is not a historical pixel transfer or geometry approval. Only an exact
JSON reference asset currently present in the independently authorized series
catalog/registry may qualify. Prior source metadata receives distinct enrolled
owner/reviewer approvals; a fresh current context and new approvals are owed.
No media asset bytes are opened by this worker; existing authorized original
chapter source replay remains mandatory. Never match by similar name.
"""
from pathlib import Path
import math
from manifest import Manifest
from assets import historical_character_archive as HCA
from series import research_record as SR,research_continuity as SH,registry as REG
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from motion import worker as W
from world import precipitation_coordinator as TREE
from studio import role_output as RO
from studio.art_terminal_verifier import signed
WORKER='assets/environment_reuse_catalog.py'
FORMAT='historical-environment-reference-1'
PRIOR='historical-environment-source-proof';CANDIDATE='historical-environment-candidate';ADOPTION='historical-environment-readoption'
MODES=(PRIOR,CANDIDATE,ADOPTION);RULES='historical-environment-source-2'
PO='historical-env-prior-owner';PR='historical-env-prior-reviewer';CO='historical-env-current-owner';CR='historical-env-current-reviewer'
SIG_RULE='historical-environment-metadata-scope-1'
KINDS={'location':'location-reference-metadata','prop':'prop-reference-metadata'}
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def hold(ok,msg):
    if not ok:raise Hold(msg)
def sha(d):return W.sha(W.canon(d))
def text(s):return type(s) is str and bool(s.strip()) and s.lower() not in ('unknown','not stated','unresolved','unspecified')
def scale(v):return type(v) is list and len(v)==3 and all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in v)
def pin(rec,i):return PC.pin(rec[i][1])
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'wrong historical environment mode/id')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))

def reference(raw):
    d=W.exact_json(raw,'exact historical source reference metadata')
    need(type(d) is dict and set(d)=={'format','series_id','edition','variant','chapter','entity','entity_kind','asset_id','version','state','material','scale_m','location'} and d['format']==FORMAT,'invalid historical metadata reference schema')
    need(all(text(d[k]) for k in ('series_id','entity','asset_id','state','material','location')) and all(d[k] is None or text(d[k]) for k in ('edition','variant')) and d['entity_kind'] in KINDS and type(d['chapter']) is int and d['chapter']>0 and type(d['version']) is int and d['version']>0 and scale(d['scale_m']),'historical metadata identity/state/material/metric basis unresolved')
    need(d['entity_kind']=='prop' or d['location']==d['entity'],'location reference must identify its exact own canonical place')
    return d

def panel_scope(d,e):
    occurrences=[]
    for p in d['chapter_visual_context']:
        loc=p.get('location') or {}
        if e['kind']=='location':
            if loc.get('entity')!=e['id']:continue
            hold(loc.get('candidates')==[e['id']],'current location panel identity is ambiguous')
            occurrences.append(dict(panel=p['panel'],role='location',index=None,location=e['id']))
        else:
            for q in p.get('elements',[]):
                if q.get('entity')!=e['id']:continue
                hold(q['kind']=='prop' and q.get('candidates')==[e['id']],'prop occurrence has wrong/ambiguous role')
                hold(text(loc.get('entity')) and loc.get('candidates')==[loc['entity']],'prop current location identity unresolved')
                occurrences.append(dict(panel=p['panel'],role='prop',index=q['index'],location=loc['entity']))
    hold(occurrences,'canonical entity has no exact current panel occurrence')
    hold(len({(x['panel'],x['role'],x['index']) for x in occurrences})==len(occurrences),'duplicated current source occurrence')
    ev={(x['panel'],x['kind']) for x in e['evidence'] if x['chapter']==d['chapter']}
    hold(all((x['panel'],'crop') in ev and (x['panel'],'record') in ev for x in occurrences),'current exact canonical occurrence lacks both crop and analysis evidence')
    return occurrences

def state_compatibility(hist,active,entity,origin):
    """Independent source metadata comparison at exact asset origin.
    Reference metadata describes only a narrow state/material/scale/location
    tuple. A newly introduced or superseded additional physical/appearance
    claim must not be treated as an unchanged reference. Exact equal-value
    restatements are safe to retain as evidence, not fresh geometry approval.
    """
    old={i:f for i,f in hist.items() if f['kind']=='fact' and f['subject']==entity and f['established']<=origin}
    replaced={f['supersedes'] for f in old.values() if f.get('supersedes')}
    hold(replaced<=set(old),'source origin fact history incomplete')
    orig=[f for i,f in old.items() if i not in replaced]
    now=[f for f in active.values() if f['kind']=='fact' and f['subject']==entity]
    def groups(rows):
        g={}
        for f in rows:
            hold(text(f['field']) and f.get('spans'),'source reference field lacks exact origin/current evidence')
            key=f['field'];g.setdefault(key,{})
            value=sha(f['value']);g[key].setdefault(value,[]).append(dict(id=f['id'],established=f['established'],spans=f['spans']))
        return g
    p,c=groups(orig),groups(now);hold(p and c,'source origin/current canonical entity context missing')
    hold(set(p)==set(c),'source reference field roster changed since originating chapter: '+', '.join(sorted(set(c)^set(p))))
    rows=[]
    for k in sorted(p):
        hold(len(p[k])==len(c[k])==1,'source reference field conflicting at origin/current: '+k)
        hold(set(p[k])==set(c[k]),'source reference field changed since originating chapter: '+k)
        v=next(iter(p[k]));rows.append(dict(field=k,value_sha256=v,origin_facts=sorted(p[k][v],key=lambda x:x['id']),current_facts=sorted(c[k][v],key=lambda x:x['id'])))
    d=dict(format='environment-source-state-compatibility-1',entity=entity,origin_chapter=origin,fields=rows,authority='SOURCE_REFERENCE_CONTEXT_ONLY_NO_ART_OR_GEOMETRY_APPROVAL')
    d['sha256']=sha(d);return d

def scope(research,raw):
    d=reference(raw);hist,active,entities,assets,_=SH.validate(research)
    need(all(d[k]==research[k] for k in ('series_id','edition','variant')) and d['chapter']<=research['chapter'],'foreign/future historical source metadata')
    entity=d['entity'];hold(entity in entities,'source entity missing from current authorized chapter')
    e=entities[entity];hold(e['kind']==d['entity_kind'] and e['status']=='source-confirmed' and type(e['first_seen']) is int and e['first_seen']<=d['chapter'],'foreign or unconfirmed source entity')
    hold(not e.get('unknowns'),'source entity identity/context unknown')
    occurrences=panel_scope(research,e)
    hold({r['location'] for r in occurrences}=={d['location']},'historical location/context differs from current exact occurrence')
    loc=entities.get(d['location'])
    hold(loc and loc['kind']=='location' and loc['status']=='source-confirmed','current canonical location unconfirmed')
    fields={'state':d['state'],'material':d['material'],'scale_m':d['scale_m']}
    if d['entity_kind']=='prop':fields['location']=d['location']
    values={}
    for field,value in fields.items():
        rows=[f for f in active.values() if f['kind']=='fact' and f['subject']==entity and f['field']==field]
        hold(rows and all(W.canon(x['value'])==W.canon(value) for x in rows),'source '+field+' missing or changed; independent current reference redesign/review required')
        if field in e['claims']:hold(W.canon(e['claims'][field])==W.canon(value),'registry source descriptor conflicts with exact catalog '+field)
        values[field]=sorted(rows,key=lambda x:x['id'])
    if e.get('state') is not None:hold(e['state']==d['state'],'registry current state differs')
    compatibility=state_compatibility(hist,active,entity,d['chapter'])
    registry_context=dict(owner=e.get('owner'),additional_claims={k:v for k,v in e['claims'].items() if k not in fields})
    candidates=[a for a in e['reuse_candidates'] if a.get('asset_id')==d['asset_id'] and a.get('state')==d['state']]
    hold(len(candidates)==1,'no unique exact current registry reference asset')
    a=candidates[0];kind=KINDS[d['entity_kind']]
    hold(a['kind']==kind and a['status']=='approved' and a['version']==d['version'],'historical registry asset kind/state/version changed or not catalogued')
    # This is JSON metadata only. No private asset path, sprite, painting or
    # actual media bytes accepted by this worker or output.
    files=a['files'];need(type(files) is list and len(files)==1 and files[0]==dict(role='reference-metadata',sha256=W.sha(raw)) and REG.asset_sha(files)==a['asset_sha256'],'registry reference metadata byte/version binding differs')
    prov=[list(x) for x in a['derived_from']]
    hold(prov and all(type(x[0]) is int and x[0]<=d['chapter'] and (x[0],x[1],x[2],x[3]) in SH.evidence(e) for x in prov),'registry reference evidence changed or future')
    cat=assets.get(d['asset_id'])
    hold(cat and cat['entity']==entity and cat['state']==d['state'] and cat['kind']==kind and cat['sha256']==W.sha(raw) and cat['spans'] and max(x['chapter'] for x in cat['spans'])<=d['chapter'],'no exact currently authorized catalog metadata asset')
    return dict(reference=d,reference_sha256=W.sha(raw),entity_id=entity,source_kind=e['kind'],registry_entity_sha256=e['registry_sha256'],registry_asset_sha256=a['asset_sha256'],registry_version=a['version'],derived_from=prov,
        catalog_asset_sha256=sha(cat),catalog_asset_id=cat['id'],source_facts=values,source_state_compatibility=compatibility,unrepresented_registry_context=registry_context,occurrences=occurrences,location=d['location'])

def prior(prior_research,metadata_raw):
    d=reference(metadata_raw);need(d['chapter']<=prior_research['chapter'],'prior reference originated after approved source context')
    out=scope(prior_research,metadata_raw)
    return dict(format=PRIOR+'-1',version=RULES,approved_context_chapter=prior_research['chapter'],scope=out,authority='PRIOR_SOURCE_REFERENCE_METADATA_ONLY_NO_VISUAL_OR_GEOMETRY_APPROVAL',art_approved=False,geometry_approved=False,production_release=False)

def candidate(old,current,history,metadata_raw):
    need(history==SH.compare(current,old),'historical continuity differs from independent replay')
    hold(history['status']=='MATCH','current source continuity has unresolved changes')
    before=prior(old,metadata_raw)['scope'];after=scope(current,metadata_raw)
    need(current['chapter']==old['chapter']+1,'exact preceding chapter required')
    for k in ('reference_sha256','entity_id','source_kind','registry_asset_sha256','registry_version','derived_from','catalog_asset_sha256','catalog_asset_id','location'):
        hold(before[k]==after[k],'historical reference '+k+' changed')
    hold(before['unrepresented_registry_context']==after['unrepresented_registry_context'],'historical reference unrepresented owner/descriptor context changed; independent current reference review required')
    rows=[r for r in history['asset_reuse'] if r['entity']==after['entity_id'] and r['asset_id']==after['catalog_asset_id'] and r['state']==after['reference']['state']]
    hold(len(rows)==1 and rows[0]['disposition']=='EXACT_REUSABLE_REFERENCE_ONLY_CURRENT_ART_REVIEW_REQUIRED','source history cannot preserve exact reference asset')
    return dict(format=CANDIDATE+'-1',version=RULES,prior_scope=before,current_scope=after,status='CURRENT_INDEPENDENT_REFERENCE_REVIEW_REQUIRED',
        owed=['current panel identity and state review','current material/palette and actual physical scale calibration','current independent visual observation before any use of prior art','current role-specific source permission and full geometry/art gates'],
        approval_transferred=False,art_approved=False,geometry_approved=False,production_release=False,media_read_authorized=False)

def permission(m,rec,ids):
    # Exact authorized relevant root subset survives an independent later
    # chapter grant extension, not a source byte/owner/key/rights change.
    selected=set(ids)
    for i in ids:selected|=m._all_upstream(i)
    return HCA.relevant_permission_digest(m,{i:rec[i] for i in selected})

def review_evidence(role,d):
    need(role in (PO,PR,CO,CR),'wrong historical metadata review role')
    scope=sha(d)
    return [dict(rule=role,verdict='PASS',observed='Exact chapter source-reference metadata and current scope reviewed; no approval of pixels, metric geometry or release',scope_sha256=scope)]
def verify_reviews(m,a,d,roles):
    owner=signed(m,a,roles[0],SIG_RULE,'owner');review=signed(m,a,roles[1],SIG_RULE,'reviewer')
    need(owner['by']==m.d['source']['by'] and owner['key_id']==m.d['source']['key_id'] and owner['by']!=review['by'] and owner['key_id']!=review['key_id'] and all(x['evidence']==review_evidence(k,d) for k,x in zip(roles,(owner,review))),'historical source metadata review owner/reviewer exact scope differs')
    return dict(owner_event=owner['event'],reviewer_event=review['event'],owner=owner['by'],reviewer=review['by'])

def noncode(rec,ids):return [i for i in ids if rec[i][1]['kind']!='code']
def raw(rec,i):return rec[i][0].read_bytes()
def one(rec,ids,kind):
    a=[i for i in ids if rec[i][1]['kind']==kind];need(len(a)==1,'exact selected '+kind);return a[0]
def independently(c,m,rec,i,fn):
    from gateset import Ctx
    f=fn(Ctx(c.root,c.project,rec[i][0],m=m,id=i));need(f and all(x['verdict']=='PASS' for x in f),'independent current source replay refused '+i)
def prior_record(m,c,rec,s,g,diagnostic):
    need(m.source_ok(),'current owner source authorization required before prior reference replay')
    ids=noncode(rec,s);need(not noncode(rec,g),'source metadata cannot be guard-only')
    ri=one(rec,ids,SR.KIND);mi=one(rec,ids,'data');need(set(ids)=={ri,mi},'exact historical source research and reference data')
    need(rec[mi][0].suffix.lower()=='.json','historical reference metadata JSON required')
    independently(c,m,rec,ri,SR.gate)
    if not diagnostic:
        need(all(not rec[x][1]['draft'] for x in ids),'draft prior source metadata cannot confer production reference')
        PC.approved(c,m,s+g)
    z=prior(CEL.read(rec[ri][0]),raw(rec,mi))
    # Catalog metadata must also be the exact registered original authorized
    # raw artifact, not an identical later root.
    need(mi in m._upstream(ri),'historical reference metadata not exact authorized prior source ancestor')
    return dict(z,diagnostic=diagnostic,prior_research=pin(rec,ri),reference=pin(rec,mi),permission_sha256=permission(m,rec,[ri,mi]))

def candidate_record(m,c,rec,s,g,diagnostic):
    need(m.source_ok(),'current owner source authorization required before candidate replay')
    ids=noncode(rec,s);need(not noncode(rec,g),'historical current source cannot be guard-only')
    pi=one(rec,ids,PRIOR);hi=one(rec,ids,SH.KIND);rs=[i for i in ids if rec[i][1]['kind']==SR.KIND];need(len(rs)==2 and set(ids)=={pi,hi,*rs},'exact prior proof, current and prior research, continuity roles')
    if not diagnostic:
        need(all(not rec[x][1]['draft'] for x in ids),'draft prior/current source proof cannot confer production reference')
        PC.approved(c,m,s+g)
    pa=rec[pi][1];p=prior_record(m,c,rec,PC.selected(pa),PC.guarded(pa),bool(pa['draft']))
    need(raw(rec,pi)==W.canon(p)+b'\n','stale/forged prior source proof');old=p['prior_research']['id'];current=next(i for i in rs if i!=old) if old in rs else None
    need(current and old in rs and set(PC.selected(rec[hi][1]))-{i for i in PC.selected(rec[hi][1]) if rec[i][1]['kind']=='code'}=={old,current},'current/prior continuity selected source scope differs')
    independently(c,m,rec,current,SR.gate);independently(c,m,rec,hi,SH.gate)
    aps=verify_reviews(m,pa,p,(PO,PR));h=CEL.read(rec[hi][0]);c0=CEL.read(rec[current][0]);o0=CEL.read(rec[old][0])
    semantic=SH.compare(c0,o0);need({k:v for k,v in h.items() if k not in ('current_research','previous_research')}==semantic and h['current_research']==pin(rec,current) and h['previous_research']==pin(rec,old),'registered source continuity scope differs')
    mi=p['reference']['id'];need(mi in m._upstream(current),'current authorized chapter does not retain exact prior metadata bytes')
    z=candidate(o0,c0,semantic,raw(rec,mi))
    return dict(z,diagnostic=diagnostic,prior_proof=pin(rec,pi),prior_reviews=aps,current_research=pin(rec,current),prior_research=pin(rec,old),continuity=pin(rec,hi),reference=pin(rec,mi),permission_sha256=permission(m,rec,[current,old,mi]))

def adoption_record(m,c,rec,s,g,diagnostic):
    need(m.source_ok(),'current owner source authorization required before readoption replay')
    ids=noncode(rec,s);need(len(ids)==1 and not noncode(rec,g),'exact current metric reference candidate role only')
    i=one(rec,ids,CANDIDATE);a=rec[i][1]
    if not diagnostic:need(not a['draft'],'draft reference cannot confer canonical readoption');PC.approved(c,m,s+g)
    d=candidate_record(m,c,rec,PC.selected(a),PC.guarded(a),bool(a['draft']));need(raw(rec,i)==W.canon(d)+b'\n','stale/forged current source candidate')
    r=verify_reviews(m,a,d,(CO,CR));old=d['prior_reviews']
    need(len({r['owner_event'],r['reviewer_event'],old['owner_event'],old['reviewer_event']})==4,'current source review cannot reuse prior approval events')
    return dict(format=ADOPTION+'-1',version=RULES,diagnostic=diagnostic,candidate=pin(rec,i),current_reviews=r,reference=d['reference'],current_source=d['current_research'],
        current_context=d['current_scope'],status='CURRENT_REFERENCE_METADATA_READOPTED_ONLY',approval_transferred=False,geometry_approved=False,art_approved=False,media_read_authorized=False,production_release=False,
        still_required=d['owed'])

def derive(m,c,rec,s,g,mode,diagnostic):
    need(type(diagnostic) is bool and mode in MODES,'wrong exact source metadata mode')
    return {PRIOR:prior_record,CANDIDATE:candidate_record,ADOPTION:adoption_record}[mode](m,c,rec,s,g,diagnostic)

def stage_scope(project,o,mode,s,g,rec,diagnostic):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong exact historical metadata declaration')
    hits=[z for z in project['stages'] if z.get('makes')==[o] and z.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and bool(hits[0].get('diagnostic'))==diagnostic and set(hits[0]['inputs'])==set(noncode(rec,s)) and set(hits[0].get('guard_inputs',[]))==set(noncode(rec,g)),'wrong historical source selected/guard coordinator scope')

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,diagnostic=True,code_only=True):
    need(mode in MODES and type(diagnostic) is bool and type(code_only) is bool,'wrong exact historical metadata mode')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    need(m.source_ok(),'current owner source authorization required before source metadata selection')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);stage_scope(project,declared,mode,selected,guards,rec,diagnostic)
    d=derive(live,c,rec,selected,guards,mode,diagnostic);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards)
        need(rec==re and derive(n,ct,re,selected,guards,mode,diagnostic)==d,'historical source metadata or current approval changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'historical source metadata staged bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(mode=mode,diagnostic=diagnostic,output={**declared,'sha256':W.sha(b)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule={PRIOR:'HER-01',CANDIDATE:'HER-02',ADOPTION:'HER-03'}.get(mode,'HER-00')
    def row(v,msg):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact authorized recurring location/prop source metadata and independent current review, no media/assets transfer',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='live authorized current/prior source metadata replays and independent scoped reviews',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in MODES and type(a['draft']) is bool,'wrong exact historical metadata kind/state')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);need(m.source_ok(),'current owner source authorization required');rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale current historical metadata record')
        s=PC.selected(a);g=PC.guarded(a);stage_scope(c.project,declaration(mode,c.id),mode,s,g,rec,a['draft'])
        d=derive(m,c,rec,s,g,mode,a['draft']);need(raw(rec,c.id)==W.canon(d)+b'\n','current exact historical source metadata replay differs')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current historical source changed')
        return row('PASS','exact metadata only; no past approval transferred or current art/geometry approved')
    except (Hold,PC.Hold,HCA.Hold) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id=i,family='historical-environment-reference',department='layout',purpose=p,applies_to=['studio'],inputs=['series-research','series-research-continuity',PRIOR,CANDIDATE,ADOPTION],unit='artifact',tolerance='exact immutable source entity/asset/state/material/scale/occurrence and all current source fact values relative to reference origin, plus independent review scope',tolerance_source='currently authorized source chapter catalog and registered permission',severity='blocking',checker=WORKER+':gate',controls=['environment_reuse_catalog:test_two_authorized_series_location_and_prop'],faults=['environment_reuse_catalog:test_stale_wrong_entity_or_changed_context']+(['f_environment_state_compatibility:test_two_unrelated_current_context_and_changed_shape','f_environment_state_compatibility:test_new_unrepresented_source_field_holds','f_environment_state_compatibility:test_current_context_not_retroactive_asset_origin','f_environment_state_compatibility:test_current_unrepresented_registry_descriptor_change'] if i in ('HER-01','HER-02') else [])) for i,p in [('HER-01','prior source metadata and exact asset version provenance'),('HER-02','current exact source candidate selection and prior scoped approvals'),('HER-03','fresh current source-reference metadata re-adoption only')]]
