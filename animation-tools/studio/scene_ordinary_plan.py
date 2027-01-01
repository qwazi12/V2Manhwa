"""Current independently signed source-local plan into ordinary plan-2.

Only exact selected approved runtime plan, whose enrolled source/reader and
local semantic review chains are independently replayed. No candidate, draft,
foreign source or invented live local reader. The byte-identical local plan
keeps its explicitly projected reader; the registered producer supplies the
separate source-local provenance required for ordinary plan validation.
"""
from collections import Counter
from pathlib import Path
from manifest import Manifest
from motion import scene_runtime as RT,worker as W
from plan import schema as X,story,story_scene_assembly as SA
from studio import media_authority as MA,role_output as RO
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE
WORKER='studio/scene_ordinary_plan.py'
MODE='approved-scene-ordinary-plan';KIND='plan-2';RULES=MODE+'-1';need=PC.need

def declaration(i):
    need(PC.AD.ident(i),'invalid ordinary source-local plan ID')
    return dict(id=i,kind=KIND,path=RO.scoped(i,'plan.json'))

def roles(kinds):return Counter(kinds)==Counter({RT.PLAN:1})

def scope(doc,pin,source,reading,source_event):
    """Independent numerical/semantic projection; no signature inference."""
    need(doc['format']==RT.rules(RT.PLAN) and doc['authority']=='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY' and doc['production_release'] is False and doc['physical_state_verified'] is False,'wrong approved local runtime plan envelope')
    need(pin['kind']==RT.PLAN and pin['sha256']==W.sha(W.canon(doc)+b'\n'),'stale local runtime plan bytes')
    r=doc['scope'];need(r['format']==RT.rules(RT.REVIEW) and r['source_event']==source_event,'foreign exact current original source grant')
    a=SA.compile(source,reading);hits=[z for z in a['scenes'] if z['id']==r['scene']];need(len(hits)==1,'missing exact canonical source scene')
    s=hits[0];P=s['plan'];need(P==r['plan'] and s['reading']==r['projected_reader'] and s['source']==r['projection_source'] and s['scene_sha256']==r['source_projection_sha256'] and s['global_frames']==r['global_frames'] and s['source_units']==r['source_units'],'actual local plan differs from exact canonical source scene projection')
    need(set(r['source_events'])=={z['event'] for z in P['actions'] if z['role']=='told'} and len(r['source_events'])==len(set(r['source_events'])) and r['global_actions']==[z for z in a['global_actions'] if z['scene']==r['scene']] and r['global_shots']==[z for z in a['global_shots'] if z['scene']==r['scene']],'lost or foreign source scene event/action/shot roster')
    need(r['opening']==s['opening_semantics'] and r['closing']==s['closing_semantics'] and r['source_occurrences']==s['identities'] and r['cross_cut_transitions']==[z for z in a['transitions'] if r['scene'] in (z['from_scene'],z['to_scene'])],'foreign source scene continuity/identity scope')
    need(P['reader']['recorded_as']=='fixture' and P['reader']['review'] is None and story.ledger(s['reading'])==P['reader']['events'],'local reader is an exact projection, not independently authored/live')
    need(P['status']=='COMPLETE' and not P['unresolved'],'actual local source semantic plan remains unresolved')
    from grey3d.motion3_clock import rational,exact_index
    # The metric/runtime artifact declares the editorial global native
    # interval. The ordinary plan has a local zero origin.
    g=r['local_native_range'];need(g==s['window']['native_range'] and g[1]-g[0]==exact_index(P['timing']['frames']*rational(a['clock']['native_hz'])/rational(P['timing']['hz']),'local source native length'),'local source/native clock drift')
    need(not any(x['verdict']=='FAIL' for x in X.check(P)),'ordinary plan numerical/source semantic checks failed')
    return P

def declared_scope(project,o,s,g,rec):
    need(RO.matches(o,declaration(o['id'])),'wrong exact ordinary local plan output')
    hits=[a for a in project['stages'] if a.get('makes')==[o] and a.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])=={i for i in s if rec[i][1]['kind']!='code'} and not hits[0].get('guard_inputs') and not [i for i in g if rec[i][1]['kind']!='code'],'exact non-draft local ordinary plan declaration required')
    return hits[0]

def derive(m,c,rec,s,g):
    MA.active(MODE)
    ids=[i for i in s if rec[i][1]['kind']!='code']
    need(roles(rec[i][1]['kind'] for i in ids) and not [i for i in g if rec[i][1]['kind']!='code'] and all(a.get('draft') is False for _,a in rec.values()),'only exact selected approved runtime plan; no draft or guard-only role')
    PC.wait(m.source_ok(),'current exact original source authority required');PC.approved(c,m,ids)
    i=ids[0];RT.prior_gate(c,m,rec,i,RT,RT.PLAN);MA.active(MODE)
    d=RT.read(rec,i);r=d['scope'];si,ri=r['source']['id'],r['reading']['id']
    need(si in rec and ri in rec and rec[si][1]['kind']=='story-source' and rec[ri][1]['kind']=='story-reading' and RT.pin(rec,si)==r['source'] and RT.pin(rec,ri)==r['reading'],'foreign selected actual original source or independent reading pin')
    return scope(d,RT.pin(rec,i),RT.read(rec,si),RT.read(rec,ri),m.d['source']['event'])

def stage_metadata(m,root,project,selected,guards,output,declared,*,approved_media=False):
    need(approved_media is True,'explicit separately authorized private local ordinary plan scope required')
    MA.active(MODE);MA.require(m,project,MODE,declared)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,selected,guards,rec)
    p=derive(live,c,rec,selected,guards);b=W.canon(p)+b'\n'
    def fresh():
        n,ct,re=TREE.selected_tree(live,root,project,selected,guards);need(re==rec and derive(n,ct,re,selected,guards)==p,'local source/reader/review changed')
    fresh();W.atomic_output(folder,{declared['path']:b});f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'ordinary local plan bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    from studio import scene_runtime_receipts as R
    return R.build(MODE,False,declared,b,rec,selected,guards)

def applies(c):
    """Route only exact declared worker; arbitrary kind alone is not enough."""
    return any(s.get('run')==['{py}',WORKER,MODE] and any(o.get('id')==c.id for o in s.get('makes',[])) for s in c.project.get('stages',[]))

def source_findings(p,review):
    """Preserve every existing schema finding except the single unsigned
    *projected-reader* proxy. Its replacement is current independently
    replayed signed projection authority, not a live local reader claim.
    Other plan lineage failures are never removed."""
    F=X.check(p)
    missing=[x for x in F if x['rule']=='PLN-18' and x['entity']=='reader' and x['verdict']=='NEEDS REVIEW']
    need(len(missing)==1 and p['reader']['recorded_as']=='fixture' and p['reader']['review'] is None and not any(x['rule']=='PLN-18' and x['verdict']=='FAIL' for x in F),'unexpected local projection lineage result')
    x=missing[0];q=dict(x,verdict='PASS',entity='plan',key=x['key'].replace('PLN-18|reader|','PLN-18|plan|',1),units=['library','plan','reader','source'],observed='Exact immutable source, library, reader projection and separately enrolled current source-local semantic review replayed. No independently authored local reader claimed.')
    q['evidence']=dict(x['evidence'],kind='measured',source='registered independently reviewed source-local projection',projection_review=review)
    return [q if f is x else f for f in F]

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):return dict(rule='TSOP-01',verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently reviewed current source-local ordinary plan projection; no physical/visual approval',evidence=dict(kind='measured',source='current original source, independent readers and signed local semantic review',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        need(a['kind']==KIND and a['draft'] is False and applies(c),'wrong ordinary source-local plan declaration or draft')
        MA.active(MODE);MA.require(c.m,c.project,MODE,declaration(c.id))
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale plan record')
        s=PC.selected(a);g=PC.guarded(a);o=declaration(c.id);st=declared_scope(c.project,o,s,g,rec)
        rel=Path(a['path']);want=Path(o['path']);scoped=rel.parts==want.parts or (len(rel.parts)==len(want.parts)+3 and rel.parts[:2]==('.store',st['id']) and rel.parts[3:]==want.parts)
        need(not rel.is_absolute() and '..' not in rel.parts and scoped and rec[c.id][0]==m.root.resolve()/rel and rec[c.id][0]==Path(c.file).resolve(),'wrong canonical ordinary local plan path')
        p=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(p)+b'\n','ordinary local plan differs from exact independent replay')
        i=next(i for i in s if rec[i][1]['kind']==RT.PLAN);d=RT.read(rec,i)
        F=source_findings(p,dict(runtime_plan=RT.pin(rec,i),local_review=d['review'],reviews=d['reviews'],source_event=d['scope']['source_event']))
        need(PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id)==rec,'current source-local authority changed')
        c._c['verified_plan_sha']=X.sha(p)
        return F+[row('PASS','exact current original source-local plan, separate signed review, projected reader and editorial/native clock; ordinary plan only')]
    except (PC.Hold,MA.Refused) as e:return [row('NEEDS REVIEW',e)]
    except (Exception,SystemExit) as e:return [row('FAIL',e)]

REGISTRY=[dict(id='TSOP-01',gate='plan',family='source-local-ordinary-plan',department='planning',purpose='exact current signed source-local plan into ordinary unchanged plan-2',applies_to=['studio'],inputs=[RT.PLAN],unit='artifact',tolerance='exact canonical original source scene/plan bytes, projected reader, current signed local semantic review',tolerance_source='actual current enrolled owner/reader and separately signed local semantic review',severity='blocking',checker=WORKER+':gate',controls=[],no_control_reason='no actual private source approvals or enrolled review available; pure numeric cases do not confer authority',faults=['scene_ordinary_plan:test_source_projection_two_cases','scene_ordinary_plan:test_missing_private_scope'])]
