"""Current chapter-origin independent prop intrinsic calibration.

Canonical panel identity and exact source geometry documents, not original
typed-story relabeling. Documentary size/mass/material only. No artwork,
placement, support, grip, transport, collision or native physical approval.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from series import chapter_scene_asset_source as C, source_text
from plan import story_scene_asset_binding as AB, schema as X
from motion import worker as W, layout_requirements as Q
from finish import production_cels as PC, production_cel_worker as CW
from world import precipitation_coordinator as TREE
from studio import media_authority as MA, role_output as RO
from studio.art_terminal_verifier import signed
from studio.reader_attestation import principal_identity

WORKER='world/chapter_scene_prop_intrinsic.py'
REVIEW='chapter-scene-prop-geometry-review';BIND='approved-chapter-scene-prop-intrinsic-binding';MODES=(REVIEW,BIND)
OWNER='chapter-scene-prop-intrinsic-owner';REVIEWER='chapter-scene-prop-intrinsic-reviewer'
GEOMETRY='chapter-scene-prop-geometry-calibration-1';MATERIAL='chapter-scene-prop-material-calibration-1'
need=PC.need

def rules(mode):return mode+'-1'
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'exact chapter prop intrinsic identity')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def roles(mode,kinds):
    c=Counter(kinds)
    if mode==BIND:return c==Counter({REVIEW:1})
    n=c.pop('data',0);return mode==REVIEW and n>=3 and n%2==1 and c==Counter({C.WORK:1})
def sha(x):return W.sha(W.canon(x))

def documentary_facts(q,source,reading,job):
    """Exact reader-entity source mentions and current catalog facts only."""
    who=job['subject']['source_entity'];cid=job['subject']['canonical_entity']
    matches=[e for e in reading['entities'] if e['id']==who]
    need(len(matches)==1,'missing actual chapter prop reader identity')
    e=matches[0];units={u['id']:u['text'] for u in source['units']}
    p=e['prov'];need(p['kind']=='source' and Q.quote(p,{u['id']:u for u in source['units']})=={k:p[k] for k in ('unit','span','quote')},'foreign source prop identity')
    provs=[p]
    for row in reading['account']:
        if row.get('entity')!=who or row.get('how') not in ('actor','named','recipient','target'):continue
        u=row['unit'];a,b=row['span'];need(u in units and type(a) is int and type(b) is int and 0<=a<b<=len(units[u]),'foreign exact source prop mention')
        prov=dict(kind='source',unit=u,span=[a,b],quote=units[u][a:b])
        if prov not in provs:provs.append(prov)
    facts=[]
    for prov in provs:
        found,holds=Q.facts(e,'prop',prov);need(not holds,'ambiguous actual source prop metric/material mention '+who)
        facts.extend(x for x in found if x not in facts)
    ctx=q['chapter_context'];asof=(ctx.get('world_reference') or {}).get('catalog_as_of') or {};alias={'height-m':'height_m','height_m':'height_m','width-m':'width_m','width_m':'width_m','depth-m':'depth_m','depth_m':'depth_m','mass-kg':'mass_kg','mass_kg':'mass_kg','material':'material'}
    need(not any(f.get('subject')==cid and f.get('field') in alias for f in asof.get('conflicts',[])),'unresolved canonical prop metric/material conflict')
    for f in asof.get('facts',[]):
        if f.get('kind')!='fact' or f.get('subject')!=cid or f.get('field') not in alias:continue
        field=alias[f['field']];val=f['value'];need(f.get('spans') and isinstance(f.get('id'),str),'unbound exact canonical prop calibration fact')
        if field=='material':need(isinstance(val,str) and val.strip() and val not in ('unknown','not stated'),'unknown source material')
        else:
            import math
            need(type(val) in (int,float) and math.isfinite(val) and val>0,'unknown or invalid canonical prop metric quantity')
        facts.append(dict(field=field,unit='identity' if field=='material' else 'kg' if field=='mass_kg' else 'm',value=val,source=dict(fact_id=f['id'],spans=f['spans'],as_of_sha256=asof.get('answer_sha256')),scope='current-canonical-as-of'))
    for field in {f['field'] for f in facts}:need(len({f['value'] for f in facts if f['field']==field})==1,'contradictory current source prop value '+field)
    return facts

def source_roster(q,source,reading,scope,jobs):
    need(scope==C.source_scope(q,source,reading) and jobs==C.jobs(scope),'foreign, stale or incomplete canonical chapter prop source work')
    props={j['subject']['source_entity']:j for j in jobs if j['subject']['kind']=='prop'}
    need(props,'no canonical chapter prop inventory owed; do not fabricate prop work')
    need(len(props)==sum(j['subject']['kind']=='prop' for j in jobs),'duplicate source prop identity')
    rows={}
    for i,j in sorted(props.items()):
        cid=j['subject']['canonical_entity'];uses=j['scene_uses'];panels=j['source_panels']
        need(panels and uses and all(u['panels'] and u['state_verified'] is False for u in uses) and all(p['entity']==cid and p['kind']=='prop' and p['chapter']==scope['chapter'] for p in panels),'missing exact current per-occurrence source prop panel reference')
        need(not set(j['holds'])-{'EXACT_INDEPENDENT_CURRENT_SOURCE_DESIGN_AND_ART_APPROVAL_REQUIRED','UNKNOWN_HIDDEN_GEOMETRY_OR_ART_REQUIRES_REVIEW'},'unresolved current source prop identity or condition')
        for field in ('state','condition'):
            need(len({f['value_sha256'] for f in j['source_state_facts'] if f['field']==field})<=1,'multiple source prop states require distinct calibrated intrinsic states')
        rows[i]=dict(job=j,facts=documentary_facts(q,source,reading,j))
    return rows

def source_anchor(scope,j):
    return dict(series_id=scope['series_id'],chapter=scope['chapter'],edition=scope['edition'],variant=scope['variant'],request_sha256=scope['request_sha256'],context_sha256=scope['context_sha256'],as_of_sha256=scope['as_of_sha256'],reading_sha256=scope['reading_sha256'],source_entity=j['subject']['source_entity'],canonical_entity=j['subject']['canonical_entity'],source_work_job=j['job_id'],registry=j['registry'],source_panels=j['source_panels'],scene_occurrences=[u['scene'] for u in j['scene_uses']],source_state_facts=j['source_state_facts'])

def scope(q,source,reading,scene_scope,jobs,geometry,documents):
    roster=source_roster(q,source,reading,scene_scope,jobs)
    props=AB.prop_scope(geometry,roster)
    need(type(documents) is dict and len(documents)==2*len(roster) and len({W.sha(raw) for raw in documents.values()})==len(documents),'exact distinct current geometry and material documentary source per prop')
    found={}
    for ident,raw in documents.items():
        d=W.exact_json(raw,'independent prop intrinsic document');need(type(ident) is str and ident.strip() and type(d) is dict and set(d)=={'format','anchor','basis','units','method','origin','measurements'},'wrong independent chapter prop calibration document')
        who=d['anchor']['source_entity'];kind=d['format'];need(who in roster and kind in (GEOMETRY,MATERIAL) and (who,kind) not in found,'foreign or duplicate canonical prop calibration')
        j=roster[who]['job'];p=props[who];need(d['anchor']==source_anchor(scene_scope,j),'foreign current canonical series/panel/registry/source state calibration')
        need(d['basis']=='rh-yup-m' and d['units']==W.UNITS and d['method'] in ('surveyed-metric','calibrated-reference') and isinstance(d['origin'],str) and d['origin'].strip(),'independent documentary metric/reference calibration required; no derived pixels-as-metres')
        need('material' in p,'exact independent prop material required')
        if kind==GEOMETRY:need(d['measurements']=={k:p[k] for k in ('shape','mass','source')},'independent geometry/mass/source measurement mismatch')
        else:need(d['measurements']=={k:p['material'][k] for k in ('id','source')} and p['material']['sha256']==W.sha(raw),'exact independently observed material identity/source bytes mismatch')
        found[(who,kind)]=dict(document=ident,sha256=W.sha(raw),method=d['method'],measurements_sha256=sha(d['measurements']),anchor_sha256=sha(d['anchor']))
    need(set(found)=={(i,k) for i in roster for k in (GEOMETRY,MATERIAL)},'incomplete canonical prop calibration inventory')
    result=[]
    for i,row in sorted(roster.items()):
        j=row['job'];p=props[i];v=dict(material=p['material']['id'],mass_kg=p['mass']['value'])
        if p['shape']['kind']=='box':v.update(zip(('width_m','height_m','depth_m'),p['shape']['size']))
        else:v['height_m']=p['shape']['height']
        for f in row['facts']:
            value=v.get(f['field']);need(value is not None and (value==f['value'] if f['unit']=='identity' else abs(value-f['value'])<=1e-6),'independent calibration contradicts exact source metric/material '+i+'/'+f['field'])
        result.append(dict(source_entity=i,canonical_entity=j['subject']['canonical_entity'],source_work_job=j['job_id'],source_anchor_sha256=sha(source_anchor(scene_scope,j)),source_panels=j['source_panels'],scene_occurrences=[x['scene'] for x in j['scene_uses']],intrinsic_sha256=sha(p),geometry=found[(i,GEOMETRY)],material=found[(i,MATERIAL)],explicit_source_facts=row['facts'],art_approved=False,physical_support_verified=False,metric_placement=None))
    return result

def producer(c,rec,i,mode,module):
    ds=[o for st in c.project['stages'] if st.get('run')==['{py}',module.WORKER,mode] for o in st.get('makes',[]) if o['id']==i]
    need(ds==[module.declaration(mode,i)] and rec[i][1]['kind']==mode,'exact current chapter private producer required '+i)
    return ds[0]

def review(m,c,rec,s,g):
    from gateset import Ctx
    MA.active(REVIEW);need(m.source_ok(),'current exact authorized canonical chapter source required')
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(REVIEW,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a['draft'] is False for _,a in rec.values()),'exact current non-draft chapter source work and distinct source calibration docs only')
    PC.approved(c,m,ids);wi=next(i for i in ids if rec[i][1]['kind']==C.WORK)
    with MA.stage_scope(m,c.project,C.WORK,producer(c,rec,wi,C.WORK,C)):
        rows=C.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi));PC.wait([x['verdict'] for x in rows]==['PASS'],'current exact independently reviewed chapter source work refused')
    MA.active(REVIEW)
    def read(i):return W.exact_json(rec[i][0].read_bytes(),'exact chapter intrinsic source')
    def pin(i):return PC.pin(rec[i][1])
    work=read(wi);need(work['format']==C.WORK_RULE and work['source_event']==m.d['source']['event'] and work['source_artwork_approved'] is False and work['production_release'] is False,'foreign current chapter source work grant')
    pins={k:work[k] for k in ('source','normalized','reading','chapter_record','research')}
    for k,p in pins.items():need(p['id'] in m._upstream(wi) and p['id'] in rec and pin(p['id'])==p,'foreign chapter source role '+k)
    raw=rec[pins['source']['id']][0].read_bytes();_,q=source_text.source_text(raw,'chapter-package')
    S=read(pins['normalized']['id']);R=read(pins['reading']['id'])
    roots={}
    for i in ids:
        if i==wi:continue
        a=rec[i][1];need(not a['parents'] and not PC.guarded(a),'independent geometry/material calibration must be current exact source-root bytes')
        roots[i]=rec[i][0].read_bytes();need(W.sha(roots[i])==a['sha256'],'source calibration bytes changed')
    hits=[i for i,b in roots.items() if W.exact_json(b,'independent calibration root').get('format')=='metric-prop-geometry-1'];need(len(hits)==1,'exact complete chapter prop geometry root required');gi=hits[0]
    fields=scope(q,S,R,work['scene_scope'],work['jobs'],W.exact_json(roots[gi],'prop intrinsic geometry'),{i:b for i,b in roots.items() if i!=gi})
    return dict(format=rules(REVIEW),source_work=pin(wi),source_authority=work['source_authority'],source=work['source'],chapter_record=work['chapter_record'],source_event=work['source_event'],series=work['scene_scope']['series_id'],chapter=work['scene_scope']['chapter'],geometry=pin(gi),calibration_documents=[pin(i) for i in sorted(roots) if i!=gi],fields=fields,authority='CURRENT_CANONICAL_CHAPTER_PROP_DOCUMENTARY_REVIEW_REQUEST_ONLY',art_approved=False,documentary_metric_approved=False,physical_support_verified=False,metric_placement=False,production_release=False)

def decision(role,d):
    need(role in (OWNER,REVIEWER) and d['format']==rules(REVIEW),'wrong chapter prop intrinsic reviewer role')
    return [dict(rule=role,verdict='PASS',observed='Exact independently documented current canonical chapter prop shape, mass and material reviewed for each source occurrence; no art, placement, physical support or release approval',scope_sha256=sha(d),fields_sha256=sha(d['fields']),source_event=d['source_event'])]
def verify_reviews(m,a,d):
    o=signed(m,a,OWNER,OWNER+'-1','owner');r=signed(m,a,REVIEWER,REVIEWER+'-1','reviewer');grant=m.d['source']
    need(principal_identity(o['by'])==principal_identity(grant['by']) and o['key_id']==grant['key_id'],'chapter prop reviewer owner differs from current source grant')
    need(principal_identity(o['by'])!=principal_identity(r['by']) and o['key_id']!=r['key_id'] and o['evidence']==decision(OWNER,d) and r['evidence']==decision(REVIEWER,d),'distinct exact current chapter prop source documentary approval required')
    return dict(owner_event=o['event'],review_event=r['event'])

def binding(m,c,rec,s,g):
    from gateset import Ctx
    import sys
    MA.active(BIND);need(m.source_ok(),'current exact chapter source grant required')
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(roles(BIND,(rec[i][1]['kind'] for i in ids)) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a['draft'] is False for _,a in rec.values()),'exact current approved chapter prop intrinsic review required')
    i=ids[0];a=rec[i][1];PC.approved(c,m,[i])
    with MA.stage_scope(m,c.project,REVIEW,producer(c,rec,i,REVIEW,sys.modules[__name__])):
        PC.wait([x['verdict'] for x in gate(Ctx(c.root,c.project,rec[i][0],m=m,id=i))]==['PASS'],'current chapter prop intrinsic review replay refused')
        d=review(m,c,rec,PC.selected(a),PC.guarded(a));need(rec[i][0].read_bytes()==W.canon(d)+b'\n','current prop review differs from exact source replay')
    MA.active(BIND);reviews=verify_reviews(m,a,d)
    return dict(format=rules(BIND),review=PC.pin(a),source_work=d['source_work'],source_authority=d['source_authority'],source=d['source'],chapter_record=d['chapter_record'],source_event=d['source_event'],series=d['series'],chapter=d['chapter'],geometry=d['geometry'],calibration_documents=d['calibration_documents'],fields=d['fields'],reviews=reviews,authority='CURRENT_SIGNED_CANONICAL_CHAPTER_PROP_INTRINSIC_DOCUMENTARY_SCOPE_ONLY',documentary_metric_approved=True,art_approved=False,physical_support_verified=False,metric_placement=False,production_release=False)

def declared_scope(project,o,s,g,rec,mode):
    hits=[st for st in project['stages'] if st.get('run')==['{py}',WORKER,mode] and st.get('makes')==[o]]
    need(o==declaration(mode,o['id']) and len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft chapter prop intrinsic declaration')
    return hits[0]

def stage_metadata(m,root,project,s,g,output,declared,*,mode,approved_media=False):
    need(mode in MODES and approved_media is True,'exact private approved canonical chapter prop source scope required')
    MA.active(mode);MA.require(m,project,mode,declared);folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,s,g)
    declared_scope(project,declared,s,g,rec,mode);d=(review if mode==REVIEW else binding)(live,c,rec,s,g);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,s,g);need(re==rec and n.source_ok() and n.d==live.d,'current source, calibration or review changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'chapter intrinsic bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as REC
    return REC.build(mode,False,declared,b,rec,s,g)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='CSPI-01' if mode==REVIEW else 'CSPI-02'
    def row(v,why):return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:300],expected='current independent canonical chapter documentary prop geometry/mass/material only; no placement, physical or art approval',evidence=dict(kind='measured' if v!='NEEDS REVIEW' else 'declared',source='exact current authorized source, panel identity, independent calibration docs and owner/reviewer scope',checker=WORKER,checker_version=rules(mode),artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in MODES and a['draft'] is False,'exact non-draft documentary prop record')
        MA.active(mode);o=declaration(mode,c.id);MA.require(c.m,c.project,mode,o)
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a);st=declared_scope(c.project,o,s,g,rec,mode)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(rec[c.id][1]==a and scoped and not rel.is_absolute() and '..' not in rel.parts and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'foreign exact chapter intrinsic output')
        d=(review if mode==REVIEW else binding)(m,c,{i:r for i,r in rec.items() if i!=c.id},s,g)
        need(c.file.read_bytes()==W.canon(d)+b'\n' and PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'stale current chapter source/prop calibration')
        return row('PASS','exact current chapter documentary scope only, no art or physical/placement authority')
    except (PC.Hold,MA.Refused) as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)

REGISTRY=[dict(id=i,family='chapter-scene-prop-intrinsic',department='layout',purpose=p,applies_to=['studio'],inputs=[C.WORK,'data',REVIEW,BIND],unit='artifact',tolerance='complete current canonical prop/panel/geometry/material/mass and independent documentary source review scope, no placement/physics',tolerance_source='exact current independently reviewed source work and separate source calibration',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='actual independently reviewed current enrolled source and independent documentary calibration not yet available; fixtures are not production evidence',faults=['chapter_scene_prop_intrinsic:test_two_canonical_source_prop_calibration_scopes','chapter_scene_prop_intrinsic:test_no_private_scope']) for i,p in [('CSPI-01','exact current canonical chapter prop calibration request'),('CSPI-02','distinct current independent documentary prop intrinsic binding')]]
