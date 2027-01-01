"""Source-bound documentary intrinsic prop geometry/material approval.

No scene metric location, actual art, support/force/pressure or renderer
authority. All numerical and material fields must have distinct independently
reviewed exact selected source documents, not designer hashes alone.
"""
from pathlib import Path
from collections import Counter
from manifest import Manifest
from series import scene_asset_source as SAS,original_source_record as OS
from motion import worker as W,layout as ML,stage as ST,layout_requirements as Q
from plan import story_scene_asset_binding as AB
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
from studio import role_output as RO
from studio.art_terminal_verifier import signed
from studio.reader_attestation import principal_identity

WORKER='world/scene_prop_intrinsic.py';REVIEW='typed-scene-prop-geometry-review';BIND='approved-typed-scene-prop-intrinsic-binding';MODES=(REVIEW,BIND)
REVIEW_RULE=REVIEW+'-1';BIND_RULE=BIND+'-1';OWNER='scene-prop-geometry-owner';REVIEWER='scene-prop-geometry-reviewer'
OWNER_RULE=OWNER+'-1';REVIEWER_RULE=REVIEWER+'-1'
GEOMETRY='scene-prop-geometry-calibration-1';MATERIAL='scene-prop-material-calibration-1'
need=PC.need

def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid exact source intrinsic prop metadata declaration')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))

def roles(mode,kinds):
    q=Counter(kinds)
    if mode==BIND:return q==Counter({REVIEW:1})
    n=q.pop('data',0);return n>=3 and n%2==1 and q==Counter({SAS.WORK:1})

def sha(d):return W.sha(W.canon(d))
def pin(rec,i):return PC.pin(rec[i][1])

def scope(work,geometry,docs):
    need(work['format']==SAS.WORK_RULE and work['art_approved'] is False and work['metric_calibrated'] is False,'exact source design work only')
    jobs={j['subject']['source_entity']:j for j in work['jobs'] if j['subject']['kind']=='prop'};need(jobs,'no source props owed')
    props=AB.prop_scope(geometry,jobs)
    need(len(docs)==2*len(jobs),'exact separate geometry/mass and material source per prop')
    found={}
    for i,(doc,h) in docs.items():
        PC.keys(doc,'format source_sha256 source_entity canonical_entity source_anchor basis units method origin measurements','intrinsic calibration source')
        who=doc['source_entity'];kind=doc['format'];need(who in jobs and kind in (GEOMETRY,MATERIAL) and (who,kind) not in found,'foreign or duplicate source intrinsic calibration')
        j=jobs[who];need(doc['source_sha256']==work['source']['sha256'] and doc['canonical_entity']==j['subject']['canonical_entity'],'foreign current original source/prop calibration identity')
        mentions=[{k:q[k] for k in ('unit','span','quote')} for q in j['source_mentions']]
        need(doc['source_anchor']==j['source_identity'] or doc['source_anchor'] in mentions,'calibration lacks exact independently read source prop word scope')
        need(doc['basis']=='rh-yup-m' and doc['units']==W.UNITS and doc['method'] in ('surveyed-metric','calibrated-reference') and isinstance(doc['origin'],str) and doc['origin'].strip(),'independent documentary metric or calibrated reference required; no assumed geometry')
        p=props[who];need('material' in p,'source intrinsic material calibration required')
        if kind==GEOMETRY:
            need(doc['measurements']=={k:p[k] for k in ('shape','mass','source')},'independent shape/mass/source measurements contradict exact intrinsic geometry')
        else:
            need(doc['measurements']=={k:p['material'][k] for k in ('id','source')} and p['material']['sha256']==h,'independent exact material bytes/identity differ')
        found[(who,kind)]=dict(document=i,sha256=h,method=doc['method'],measurements_sha256=sha(doc['measurements']),source_anchor=doc['source_anchor'])
    need(set(found)=={(i,k) for i in jobs for k in (GEOMETRY,MATERIAL)},'complete independently scoped intrinsic source evidence missing')
    rows=[]
    for i,j in sorted(jobs.items()):
        p=props[i];facts,holds=Q.facts({'traits':j['source_traits']},'prop',j['source_identity'])
        need(not holds,'ambiguous source metric/material facts require independent source resolution '+i)
        values={'material':p['material']['id']}
        if p['shape']['kind']=='box':values.update(zip(('width_m','height_m','depth_m'),p['shape']['size']))
        else:values['height_m']=p['shape']['height']
        for f in facts:
            got=values.get(f['field']);need(got is not None and (abs(got-f['value'])<=1e-6 if f['unit']=='m' else got==f['value']),'intrinsic calibration contradicts explicit source prop fact '+i+'/'+f['field'])
        rows.append(dict(entity=i,canonical_entity=j['subject']['canonical_entity'],source_work_job=j['job_id'],intrinsic_sha256=sha(p),geometry=found[(i,GEOMETRY)],material=found[(i,MATERIAL)],explicit_source_facts=facts))
    return rows

def review(m,c,rec,s,g):
    from gateset import Ctx
    need(m.source_ok() and m.d['source']['origin']==OS.ORIGIN,'exact current owner original source required')
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(not [i for i in g if rec[i][1]['kind']!='code'] and roles(REVIEW,(rec[i][1]['kind'] for i in ids)) and all(not a['draft'] for _,a in rec.values()),'exact non-draft selected work and independent source documents required')
    PC.approved(c,m,ids)
    wi=next(i for i in ids if rec[i][1]['kind']==SAS.WORK);q=SAS.gate(Ctx(c.root,c.project,rec[wi][0],m=m,id=wi));need([x['verdict'] for x in q]==['PASS'],'exact current source design work refused')
    work=W.exact_json(rec[wi][0].read_bytes(),'current source design work');need(work['source_event']==m.d['source']['event'],'foreign source work grant')
    roots={}
    for i in ids:
        if i==wi:continue
        a=rec[i][1];need(not a['parents'] and not PC.guarded(a),'calibration and geometry must be independent source-root data')
        roots[i]=W.exact_json(rec[i][0].read_bytes(),'exact intrinsic source document')
    hit=[i for i,b in roots.items() if b.get('format')=='metric-prop-geometry-1'];need(len(hit)==1,'exact all-source prop intrinsic geometry root required');gi=hit[0]
    rows=scope(work,roots[gi],{i:(b,rec[i][1]['sha256']) for i,b in roots.items() if i!=gi})
    return dict(format=REVIEW_RULE,work=pin(rec,wi),source=work['source'],source_event=m.d['source']['event'],geometry=pin(rec,gi),
                calibration_documents=[pin(rec,i) for i in sorted(roots) if i!=gi],fields=rows,authority='DOCUMENTARY_SOURCE_INTRINSIC_REVIEW_REQUEST_ONLY',
                art_approved=False,metric_approved=False,physical_support_verified=False,production_release=False)

def decision(role,d):
    need(role in (OWNER,REVIEWER) and d['format']==REVIEW_RULE,'wrong source prop reviewer role')
    return [dict(rule=role,verdict='PASS',observed='Exact independent documentary intrinsic shape, mass and material source reviewed for the current original source; no art or physical support approval',scope_sha256=sha(d),fields_sha256=sha(d['fields']),source_event=d['source_event'])]

def verify_reviews(m,a,d):
    o=signed(m,a,OWNER,OWNER_RULE,'owner');r=signed(m,a,REVIEWER,REVIEWER_RULE,'reviewer');grant=m.d['source']
    need(principal_identity(o['by'])==principal_identity(grant['by']) and o['key_id']==grant['key_id'],'intrinsic source owner differs from current original source grant')
    need(principal_identity(o['by'])!=principal_identity(r['by']) and o['key_id']!=r['key_id'] and o['evidence']==decision(OWNER,d) and r['evidence']==decision(REVIEWER,d),'missing distinct exact owner/reviewer intrinsic calibration scope')
    return dict(owner_event=o['event'],review_event=r['event'])

def derive(m,c,rec,s,g,mode):
    if mode==REVIEW:return review(m,c,rec,s,g)
    need(mode==BIND and m.source_ok(),'current exact original source grant required')
    ids=[i for i in s if rec[i][1]['kind']!='code'];need(not [i for i in g if rec[i][1]['kind']!='code'] and roles(BIND,(rec[i][1]['kind'] for i in ids)) and all(not a['draft'] for _,a in rec.values()),'exact non-draft selected current intrinsic source review required')
    i=ids[0];a=rec[i][1];PC.approved(c,m,[i]);d=review(m,c,rec,PC.selected(a),PC.guarded(a));need(W.exact_json(rec[i][0].read_bytes(),'current prop review')==d,'current prop review data differs from exact replay')
    reviews=verify_reviews(m,a,d)
    return dict(format=BIND_RULE,review=pin(rec,i),work=d['work'],source=d['source'],source_event=d['source_event'],geometry=d['geometry'],fields=d['fields'],reviews=reviews,
                authority='CURRENT_SIGNED_DOCUMENTARY_INTRINSIC_PROP_SCOPE_ONLY',art_approved=False,documentary_metric_approved=True,physical_support_verified=False,production_release=False)

def declared_scope(project,o,s,g,rec,mode):
    need(RO.matches(o,declaration(mode,o['id'])),'wrong exact intrinsic source declaration')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft intrinsic source declaration required')
    return hits[0]

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'exact source intrinsic mode required')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_APPROVAL')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec,mode)
    d=derive(live,c,rec,selected,guards,mode);b=W.canon(d)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards,mode)==d,'source geometry calibration or review changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'intrinsic source metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(mode=mode,diagnostic=False,output={**declared,'sha256':W.sha(b)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='TSPI-01' if mode==REVIEW else 'TSPI-02';version=REVIEW_RULE if mode==REVIEW else BIND_RULE
    def row(v,msg):return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current independently reviewed intrinsic prop documentary metric/material source, no art or physical support proof',evidence=dict(kind='measured',source='current registered source work, exact independent calibration docs and current signed review',checker=WORKER,checker_version=version,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(mode in MODES and not a['draft'],'intrinsic source approval is not draft metadata')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale intrinsic source record')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(mode,c.id);st=declared_scope(c.project,o,s,g,rec,mode)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong intrinsic source output path')
        d=derive(m,c,rec,s,g,mode);need(c.file.read_bytes()==W.canon(d)+b'\n','intrinsic source record differs from independent exact replay')
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'intrinsic current source ancestry changed')
        return [row('PASS','current source-specific exact documentary geometry review' if mode==REVIEW else 'exact separately signed current intrinsic documentary scope; art, physical support and release not approved')]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

REGISTRY=[dict(id=i,family='typed-scene-intrinsic-prop',department='layout',purpose=p,applies_to=['studio'],inputs=[SAS.WORK,'data',REVIEW,BIND],unit='artifact',tolerance='exact complete source-bound independent geometry/mass and material documentary fields; no physical certification',tolerance_source='current source authority and separate owner/reviewer signatures over exact calibration records',severity='blocking',checker=WORKER+':gate',controls=['typed_scene_prop_intrinsic:test_two_actual_documentary_source_bindings'],faults=['typed_scene_prop_intrinsic:test_two_actual_documentary_source_bindings']) for i,p in [('TSPI-01','exact independent intrinsic prop geometry and material source review request'),('TSPI-02','distinct current signed owner and reviewer intrinsic documentary binding')]]
