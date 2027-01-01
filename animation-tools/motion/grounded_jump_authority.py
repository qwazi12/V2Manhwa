"""Exact pre-motion documentary authority for a calibrated stationary jump.

Independent owner/reviewer scope is separate from actual numerical force,
angular inertia, anatomy, visual and production release decisions. No draft
proof can be promoted. No source-root rewriting or signing by this worker.
"""
import math,re
from pathlib import Path
from motion import grounded_jump as J,worker as W,stage as ST,layout_approved as AAG
from character import skeleton as SK
from world import precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW
from studio import role_output as RO
from studio.art_terminal_verifier import signed
from manifest import Manifest
WORKER='motion/grounded_jump_authority.py'
REVIEW='grounded-jump-calibration-review';KIND='grounded-jump-source-authority';MODES=(REVIEW,KIND)
EVIDENCE='grounded-jump-calibration-evidence-1';RULES='grounded-jump-source-authority-1'
RG='grounded-jump-calibration-reviewer';OG='grounded-jump-calibration-owner'
RR='grounded-jump-calibration-reviewer-1';OR='grounded-jump-calibration-owner-1'
SG='source-authority';TECH='calibration-scope'
need=PC.need
def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'exact grounded-jump source authority output')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))
def data(rec,i):return AAG.data(rec,i)
def pin(rec,i):return AAG.pin(rec,i)
def sha(d):return AAG.sha(d)
def scope_rows(P,L,rigs):
    """Exact pure native source, rig and finite support scope; not a measurement."""
    S=ST.from_plan(P,L['layout']);bad=ST.problems(S)
    need(not bad and not S.get('unresolved'),'source metric stage unresolved: '+str(bad[:4]))
    C=ST.clock(S);from grey3d.motion3_clock import rational,exact_index
    per=exact_index(C.hz/rational(P['timing']['hz']),'native ticks per source frame')
    A={a['id']:a for a in P['actions']};want={a['id'] for a in A.values() if a['verb']=='jump'}
    rows={};seen_actors=set()
    for q in S['requests']:
        if q['verb']!='grounded_jump':continue
        aid=q['id'];need(aid in want and aid not in rows,'foreign or duplicate source jump request')
        a=A[aid];d=q['params']['grounded_jump'];who=q['actor'];z=L['layout']['people'][who];key=z['skeleton']
        need(who not in seen_actors and all(v['verb'] in ('wait','breathe','jump') for v in A.values() if v['actor']==who),'current calibrated stationary jump family supports one jump per actor without prior travel or load')
        seen_actors.add(who)
        need(key in rigs and W.sha(rigs[key])==d['rig_sha256'],'exact jump actor rig mismatch')
        K=W.exact_json(rigs[key],key);need(K.get('fixture') is False and not SK.problems(K),'current non-fixture canonical jump rig geometry required')
        sk=SK.Skeleton(K);mass=K.get('mass_kg');need(type(mass) in (int,float) and math.isfinite(mass) and mass>0,'independently calibrated positive rig mass required')
        feet={k:K['parts'][k] for k in ('Lfoot','Ltoes','Rfoot','Rtoes')}
        need(all(x.get('material_envelope_evidence',{}).get('kind')=='calibration' for x in feet.values()),'actual material foot calibration required, not synthetic envelope')
        sole={k:K['patches'][k] for k in ('Lsole','Rsole')}
        ground=next(v for v in S['surfaces'] if v['id']==d['surface'])
        ob=next(v for v in S['objects'] if v['id']==ground['object'])
        need(ob['static'] is True and z['surface']==ground['id'] and z.get('posture')=='standing','stationary source jump requires exact static finite support and standing rig')
        need(type(ground['friction']['value']) in (int,float) and math.isfinite(ground['friction']['value']) and ground['friction']['value']>=0 and ground['friction']['source'],'source ground friction must be explicit')
        f=J.source(P,a,d);native={k:[v*per for v in span] for k,span in f.items()}
        need(q['phases']==native and q['i']==[v*per for v in P['timing']['actions'][aid]['f']],'actual source jump phases differ from exact native window')
        leg=sk.length('Lknee')+sk.length('Lankle');flight=(native['flight'][1]-native['flight'][0])/float(C.hz);trans=(native['takeoff'][1]-native['takeoff'][0])/float(C.hz)
        need(.12<=flight<=.25 and .25<=trans<=.65 and .02*leg<=d['compression_m']<=.12*leg,'source metric jump outside currently implemented physical morphology/time family')
        need(d['evidence']['kind']=='metric-draft','synthetic fixture jump cannot become reviewed production source calibration')
        ev=next(v for v in P['reader']['events'] if v['id']==a['event'])
        rows[aid]=dict(actor=who,rig_key=key,measurement={k:v for k,v in d.items() if k!='evidence'},ground=dict(surface=ground,object=ob,initial_actor={k:z[k] for k in ('at','facing','surface','posture')}),body=dict(mass_kg=mass,material_feet=feet,sole_patches=sole),source=dict(event=ev,provenance=a['prov']),native_phases=native,calibration_sha256=d['evidence']['sha256'])
    need(want and set(rows)==want,'every exact source jump must have one calibrated stationary native request')
    return S,rows
def scope(m,c,rec,selected,guards):
    from motion import approved_native as AN
    AAG.approved_inputs(m,c,rec,selected,guards)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];p=AAG.one(rec,ids,'plan-2');l=AAG.one(rec,ids,'metric-layout')
    rig=[i for i in ids if rec[i][1]['kind']=='skeleton'];raw=[i for i in ids if rec[i][1]['kind']=='data'];need(rig and raw and set(ids)=={p,l,*rig,*raw},'exact selected source plan/layout/rig and original calibration evidence roles')
    L=AN.selected_layout(m,c,rec,p,l);P=data(rec,p);AAG.rig_guard(m,c,rec,rig,guards)
    # Exact current approved layout rig selection. No guard-only or SHA
    # alias substitution from another approved actor/source.
    current={i for i in PC.selected(rec[l][1]) if rec[i][1]['kind']=='skeleton'}
    need(set(rig)==current,'grounded-jump authority must use exact selected current layout rig roster')
    by={rec[i][1]['sha256']:i for i in rig};need(len(by)==len(rig),'ambiguous selected rig bytes')
    ci=AAG.one(rec,PC.selected(rec[l][1]),AAG.CONSTRAINT);mapping={v['skeleton']:by[v['skeleton_sha256']] for v in data(rec,ci)['actors'].values()}
    need(set(mapping.values())==set(rig),'missing exact source actor rig mapping')
    S,rows=scope_rows(P,L,{k:rec[i][0].read_bytes() for k,i in mapping.items()})
    original={v['id']:v for v in m.d['source']['scope']['inputs']};evidence={}
    for i in raw:
        q=pin(rec,i);v=data(rec,i)
        need(i in original and all(original[i][key]==q[key] for key in ('sha256','fp','version')) and not rec[i][1]['parents'] and not rec[i][1].get('guard_parents'),'calibration must be exact original owner-signed source-root bytes')
        PC.keys(v,'format action measurement ground body source method source_ref source_class','grounded jump calibration evidence')
        a=v['action'];need(v['format']==EVIDENCE and a in rows and a not in evidence and v['source_class']=='MEASURED_CALIBRATION','missing/foreign/duplicate or synthetic calibration evidence')
        r=rows[a];need(r['calibration_sha256']==q['sha256'] and all(W.canon(v[k])==W.canon(r[k]) for k in ('measurement','ground','body','source')),'actual selected calibration evidence fails exact source/rig/support/measurement binding')
        need(v['method'] in ('surveyed-metric','calibrated-reference') and isinstance(v['source_ref'],str) and v['source_ref'].strip(),'independent source calibration method/document reference required')
        evidence[a]=dict(pin=q,measurement_sha256=sha(v['measurement']),ground_sha256=sha(v['ground']),body_sha256=sha(v['body']),source_sha256=sha(v['source']),method=v['method'],source_ref=v['source_ref'])
    need(set(evidence)==set(rows),'all source jump calibration documents must be selected exactly once')
    return dict(format=REVIEW+'-1',authority='EXACT_PRE_MOTION_SOURCE_CALIBRATION_REVIEW_REQUEST',source_permission_sha256=sha(m.d['source']),plan=pin(rec,p),layout=pin(rec,l),rigs={k:pin(rec,i) for k,i in sorted(mapping.items())},guards=[pin(rec,i) for i in sorted(guards) if rec[i][1]['kind']!='code'],stage_sha256=sha(S),jumps=rows,evidence=evidence,source_reader_names=[x['name'] for x in P['reader'].get('readers',[])],production_release=False,physical_force_approved=False)
def decision(role,d):
    need(role in (OG,RG),'unknown exact jump calibration signoff role')
    return [dict(rule=role,verdict='PASS',observed='Exact stationary source jump geometry and calibration documents independently reviewed; no force, actual performance, art or release approval',scope_sha256=sha(d),jump_sha256=sha(d['jumps']),evidence_sha256=sha(d['evidence']))]
def verify_reviews(m,a,d):
    o=signed(m,a,OG,OR,'owner');r=signed(m,a,RG,RR,'reviewer')
    norm=lambda x:re.sub(r'\W+','',str(x).casefold())
    need(o['by']!=r['by'] and o['key_id']!=r['key_id'] and norm(r['by']) not in {norm(x) for x in d['source_reader_names']},'distinct independent calibration reviewer and owner required, not source reader')
    need(o['evidence']==decision(OG,d) and r['evidence']==decision(RG,d),'generic or foreign source calibration signoffs refused')
    return dict(owner=sha(o),reviewer=sha(r))
def derive(m,c,rec,selected,guards,mode):
    if mode==REVIEW:return scope(m,c,rec,selected,guards)
    need(mode==KIND,'wrong source calibration worker mode')
    AAG.approved_inputs(m,c,rec,selected,guards)
    ids=[i for i in selected if rec[i][1]['kind']!='code'];ri=AAG.one(rec,ids,REVIEW);base=[i for i in selected if i!=ri]
    a=rec[ri][1];need({i for i in PC.selected(a) if rec[i][1]['kind']!='code'}=={i for i in base if rec[i][1]['kind']!='code'},'review required exact same selected source roles')
    d=scope(m,c,rec,base,guards)
    need(data(rec,ri)==d and {i for i in PC.guarded(a) if rec[i][1]['kind']!='code'}=={i for i in guards if rec[i][1]['kind']!='code'},'source calibration review has stale or different exact scope')
    reviews=verify_reviews(m,a,d)
    return dict(format=KIND+'-1',authority='EXACT_CURRENT_REVIEWED_SOURCE_GEOMETRY_ONLY',review=pin(rec,ri),scope=d,signatures=reviews,physical_force_approved=False,production_release=False)
def current(m,c,rec,i,p,l):
    a=rec[i][1];need(a['kind']==KIND and not a['draft'],'exact non-draft grounded jump source authority required')
    out=derive(m,c,rec,PC.selected(a),PC.guarded(a),KIND)
    need(data(rec,i)==out and out['scope']['plan']==pin(rec,p) and out['scope']['layout']==pin(rec,l),'foreign or stale exact current source jump calibration authority')
    return out
def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,code_only=True):
    need(mode in MODES and type(code_only) is bool,'invalid jump source metadata mode')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong exact grounded jump authority declaration')
    hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and not hits[0].get('diagnostic') and set(hits[0]['inputs'])==set(selected),'exact non-diagnostic grounded-jump source metadata stage required')
    p=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards)
    d=derive(live,c,rec,selected,guards,mode);raw=W.canon(d)+b'\n'
    def fresh():
        _,_,now=TREE.selected_tree(live,root,project,selected,guards);need(now==rec,'current grounded jump source changed');need(W.canon(derive(live,c,rec,selected,guards,mode))+b'\n'==raw,'current independent calibration scope changed')
    fresh();W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:fresh();need(f.read_bytes()==raw,'staged grounded jump authority changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=mode,output={**declared,'sha256':W.sha(raw)},production_release=False)
def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='GJA-01' if mode==REVIEW else 'GJA-02'
    def row(v,msg):
        return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact current independent pre-motion source and calibration scope only; physical force/art/release separate',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='exact selected source geometry and independent signed calibration review replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in MODES and not a['draft'],'foreign or draft source calibration output')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(a==rec[c.id][1],'stale calibration authority')
        d=derive(m,c,rec,PC.selected(a),PC.guarded(a),mode);need(c.file.read_bytes()==W.canon(d)+b'\n','exact current source review/authority replay differs')
        need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,c.id),'source scope changed')
        return row('PASS','exact current calibration review scope' if mode==REVIEW else 'distinct independently signed source geometry calibration; physical force and actual native performance not approved')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id=r,family='grounded-jump-source-authority',purpose=p,applies_to=['studio'],inputs=['plan-2','metric-layout','skeleton',EVIDENCE,REVIEW],unit='artifact',tolerance='exact canonical source/rig/ground/calibration documents and independent signatures',tolerance_source='current signed source permission and separately enrolled owner and reviewer',department='layout',severity='blocking',checker=WORKER+':gate',controls=['grounded_jump_authority:test_two_current_source_calibration_review_and_stage'],faults=['grounded_jump_authority:test_missing_wrong_stale_and_synthetic_scope_refused']) for r,p in [('GJA-01','actual exact independent source calibration review request'),('GJA-02','distinct signed exact current pre-motion source geometry authority')]]
