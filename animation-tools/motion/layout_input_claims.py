"""Compile exact current documentary role/path claims into the real adaptive
geometry worker's input. No invented measurement, source/material approval or
manual same-value matching. All actual geometry review gates remain mandatory.
"""
from pathlib import Path
from manifest import Manifest
from motion import worker as W,layout_approved as A,layout_requirements as Q
from finish import production_cels as PC,production_cel_worker as CW
from world import precipitation_coordinator as TREE,state_gate as WG
from studio import role_output as RO
ROOT=Path(__file__).resolve().parents[1]
KIND=MODE='adaptive-geometry-claims-generated'
RULES='adaptive-geometry-claims-generated-1';GATE='generated-metric-claims';WORKER='motion/layout_input_claims.py'
need=A.need

def declaration(i):
    need(PC.AD.ident(i),'exact generated geometry claim output identity required')
    return dict(id=i,kind=KIND,path=RO.scoped(i,KIND+'.json'))

def compile(story,kit,bindings,props,calibrations):
    """Existing CAL.values keys must be explicit role+RFC6901 pointer.
    Never infer a field from the fact that some other measurement has the
    same numeric value. Selection is an exact bijection across all values.
    Output is the existing A.CLAIMS schema consumed by both old workers.
    """
    need(isinstance(calibrations,dict) and calibrations,'exact independent calibration document roster required')
    targets={}
    for role,obj in [('kit',kit),('bindings',bindings),('props',props)]:
        for path,v in A.leaves(obj):
            key=role+path;need(key not in targets,'duplicate canonical geometry target');targets[key]=(role,path,v)
    need(targets and len(targets)<=20000,'bounded complete geometry role/path roster required')
    rows={}
    for ident,cal in sorted(calibrations.items()):
        need(isinstance(cal,dict) and cal.get('format')==A.CAL and isinstance(cal.get('values'),dict) and cal['values'],'exact independently authored calibration values required')
        for key,value in cal['values'].items():
            need(key in targets,'unbound calibration measurement role/path '+str(key))
            need(key not in rows,'duplicate independent calibration measurement role/path '+str(key))
            role,path,target=targets[key]
            need(W.canon(value)==W.canon(target),'measured role/path value differs: '+key)
            rows[key]=dict(role=role,path=path,calibration=ident,measurement=key)
    missing=sorted(set(targets)-set(rows))
    if missing:raise PC.Hold('missing explicit independent measurement role/path(s): '+', '.join(missing[:8]))
    out=dict(format=A.CLAIMS,fields=[rows[k] for k in sorted(rows)])
    # Retain the shipped exhaustive source/metric policy; exact source span,
    # calibrated numeric method and original claim coverage still must pass.
    got=A.claim_scope(story,kit,bindings,props,out,calibrations)
    need(len(got)==len(targets),'claim replay did not cover every geometry field')
    return out

def lanes(m,c,rec,selected,guards):
    ids=[i for i in selected if rec[i][1]['kind']!='code']
    need(len(ids)==len(set(ids)) and not [i for i in guards if rec[i][1]['kind']!='code'],'exact selected role scope only; no guard alias')
    p=A.one(rec,ids,'plan-2');s=A.one(rec,ids,'story-source')
    k=A.pick(rec,ids,A.LA.FORMAT);b=A.pick(rec,ids,A.LR.FORMAT);pr=A.pick(rec,ids,'metric-prop-geometry-1')
    cals=[i for i in ids if rec[i][1]['kind']=='data' and rec[i][0].suffix.lower()=='.json' and A.data(rec,i).get('format')==A.CAL]
    need(cals and set(ids)=={p,s,k,b,pr,*cals},'missing/foreign exact source geometry role')
    need(s in m._upstream(p),'current exact selected normalized story ancestry required')
    S,P,U=Q.source_plan(rec[s][0].read_bytes(),rec[p][0].read_bytes())
    need(P.get('status')=='COMPLETE' and not P.get('unresolved') and P.get('reader',{}).get('recorded_as')=='live','complete independently reviewed source plan required')
    # Each measurement is a distinct original current authorized source root,
    # never manufactured by a worker from the target document it corroborates.
    need(m.source_ok(),'current original owner-authorized source scope required')
    roots={x['id']:x for x in m.d['source']['scope']['inputs']}
    for i in cals:
        a=rec[i][1];root=roots.get(i)
        need(root and all(root[v]==a[v] for v in ('version','fp','sha256')) and a['draft'] is False and not a['parents'] and not a.get('guard_parents'),'calibration must be exact independent current owner-scoped original source root')
    A.approved_inputs(m,c,rec,selected,guards)
    return S,A.data(rec,k),A.data(rec,b),A.data(rec,pr),{i:A.data(rec,i) for i in cals}

def derive(m,c,rec,selected,guards):
    return compile(*lanes(m,c,rec,selected,guards))

def verify_consumer(m,c,rec,i,expected):
    a=rec[i][1]
    if a['kind']=='data':return # historical raw path; existing claim review remains
    need(a['kind']==KIND and a['draft'] is False,'typed generated claims must be exact current non-draft metadata')
    s=PC.selected(a);g=PC.guarded(a)
    need({j for j in s if rec[j][1]['kind']!='code'}==set(expected),'generated claim ancestry differs from this exact selected plan/source/geometry/calibration scope')
    # Recheck precisely the claim's own registered source closure, never
    # unrelated diagnostic rig/candidate descendants of the consuming worker.
    live,ctx,own=TREE.selected_tree(m,c.root,c.project,s,g)
    need(all(j in rec and own[j]==rec[j] for j in own),'registered generated claim source scope changed')
    want=derive(live,ctx,own,s,g)
    need(rec[i][0].read_bytes()==W.canon(want)+b'\n','generated claim bytes differ from live exact replay')

def declared_scope(project,declared,selected,guards,rec):
    need(RO.matches(declared,declaration(declared['id'])),'wrong exact generated claim declaration')
    hits=[z for z in project['stages'] if z.get('makes')==[declared] and z.get('run')==['{py}',WORKER,MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is not True,'generated geometry claims are metadata only, exact closed coordinator required')
    need(set(hits[0]['inputs'])=={i for i in selected if rec[i][1]['kind']!='code'} and not [i for i in guards if rec[i][1]['kind']!='code'],'wrong exact declared selected geometry scope')

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode=MODE,code_only=True):
    need(mode==MODE and type(code_only) is bool,'invalid exact generated claim mode')
    if code_only:
        need(output is None,'code-only cannot write claims');return dict(mode=MODE,production_release=False)
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards)
    declared_scope(project,declared,selected,guards,rec);out=derive(live,c,rec,selected,guards);raw=W.canon(out)+b'\n'
    def fresh():
        now,_,r=TREE.selected_tree(live,root,project,selected,guards)
        need(r==rec and now.source_ok() and now.d['source']==live.d['source'],'current generated claim inputs or source authorization changed')
    fresh();W.atomic_output(folder,{declared['path']:raw});f=folder/declared['path']
    try:fresh();need(f.is_file() and not f.is_symlink() and f.read_bytes()==raw,'generated claim bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=MODE,output={**declared,'sha256':W.sha(raw)},measurement_authorized=False,geometry_reviewed=False,production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id]
    def row(v,msg):
        return [dict(rule='AUTO-METRIC-CLAIMS-01',verdict=v,entity=c.id,shot='all',frames=None,unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact source-sealed role/path to original independent calibration mapping; no owner/reviewer geometry authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='live exact plan/source and independent current measurement replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(a['kind']==KIND and a['draft'] is False,'exact generated metadata kind and non-draft scope required')
        m,S=WG.snapshot(c);need(S[c.id][0]==a,'stale generated claim artifact')
        rec=PC.exact(m,c,c.id);s=PC.selected(a);g=PC.guarded(a)
        declared_scope(c.project,declaration(c.id),s,g,rec)
        d=derive(m,c,rec,s,g);need(c.file.read_bytes()==W.canon(d)+b'\n','published generated claim bytes differ from current exact scope')
        fresh=Manifest(m.path,project=m.project,trust=m.trust)
        need(fresh.source_ok() and fresh.d['source']==m.d['source'] and PC.exact(fresh,c,c.id)==rec,'current complete claim scope changed')
        return row('PASS','exact generated adaptive-geometry-claims input; independent geometry and calibration review still required')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id='AUTO-METRIC-CLAIMS-01',family=KIND,department='layout',purpose='derive exact existing actual adaptive geometry field-to-calibration worker input without manual role mapping',applies_to=['studio'],inputs=['plan-2','story-source','set-layout-kit-1','adaptive-rig-bindings-1','metric-prop-geometry-1','metric-geometry-calibration-1',KIND],unit='artifact',tolerance='exact source spans, exact explicit role/path measurement and current hash/lineage; no value-only inference',tolerance_source='independently supplied exact role/path documentary measurements',severity='blocking',checker=WORKER+':gate',controls=['layout_input_claims:test_actual_two_source_geometry_inputs'],faults=['layout_input_claims:test_missing_duplicate_foreign_and_wrong_value_hold','layout_input_claims:test_consumer_exact_registered_scope'])]
if __name__=='__main__':raise SystemExit('Use exact registered metadata coordinator.')
