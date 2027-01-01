"""Ordinary manifest-bound source metric work order / candidate comparison.

The request is a documentary inventory, PASS means exact metadata replay,
including unresolved obligations. Candidate must pass the actual numerical
optimizer and old exhaustive calibration claim scope; non-draft candidates
also use the existing approved adaptive source/rig/design proof (no duplicate
authority or source release). Fresh source changes invalidate derived records.
"""
from manifest import Manifest
from motion import layout_requirements as Q,layout_approved as A,worker as W
from world import precipitation_coordinator as TREE
from finish import production_cels as PC,production_cel_worker as CW,cel_on_record as CEL
from studio import role_output as RO
WORKER='motion/layout_requirements_record.py'; REQUEST='metric-source-work-order'; CANDIDATE='metric-source-candidate'
MODES=(REQUEST,CANDIDATE); RULES='registered-metric-source-requirements-1'
SOURCE_KINDS=A.SOURCE_KINDS
need=PC.need

def declaration(mode,i):
    need(mode in MODES and PC.AD.ident(i),'invalid metric source metadata mode')
    return dict(id=i,kind=mode,path=RO.scoped(i,mode+'.json'))

def pin(rec,i):return PC.pin(rec[i][1])
def raw(rec,i):return rec[i][0].read_bytes()
def one(rec,ids,kind):
    a=[i for i in ids if rec[i][1]['kind']==kind];need(len(a)==1,'exact selected '+kind);return a[0]
def base_roles(m,c,rec,ids,diagnostic):
    p=one(rec,ids,'plan-2');s=one(rec,ids,'story-source')
    sr=[i for i in ids if rec[i][1]['kind'] in SOURCE_KINDS];need(len(sr)<=1 and (diagnostic or len(sr)==1),'exact current source authority record required')
    need(s in m._upstream(p),'plan lacks current selected normalized story')
    need(m.source_ok(),'current exact owner-authorized source scope required even for documentary diagnosis')
    if sr:
        i=sr[0]
        if rec[i][1]['kind']=='original-story-source-record':need({s,p}<=m._upstream(i),'foreign original-story authority')
        else:need(i in m._upstream(s) and i in m._upstream(p),'foreign chapter source authority')
    if not diagnostic:
        need(all(rec[i][1]['draft'] is False for i in [s,p,*sr]),'draft source cannot supply canonical metric work order')
        PC.approved(c,m,[s,p,*sr])
    return p,s,sr

def request(m,c,rec,selected,guards,diagnostic):
    need(all(rec[i][1]['kind']=='code' for i in guards),'guard cannot stand in for source request role')
    ids=[i for i in selected if rec[i][1]['kind']!='code'];p,s,sr=base_roles(m,c,rec,ids,diagnostic)
    need(set(ids)=={p,s,*sr},'unrelated metric procurement source role')
    d=Q.request(raw(rec,s),raw(rec,p))
    return dict(format=REQUEST+'-record-1',version=RULES,mode=REQUEST,diagnostic=diagnostic,
                roles={k:pin(rec,i) for k,i in [('story',s),('plan',p),*([('source',sr[0])] if sr else [])]},
                source_event=m.d['source']['event'],work_order=d,authority='CURRENT_SOURCE_DOCUMENTARY_PROCUREMENT_ONLY',production_eligible=False)

def candidate(m,c,rec,selected,guards,diagnostic):
    ids=[i for i in selected if rec[i][1]['kind']!='code'];j=one(rec,ids,REQUEST);rest=[i for i in selected if i!=j]
    p,s,sr=base_roles(m,c,rec,ids,diagnostic)
    a=rec[j][1];r=CEL.read(rec[j][0]);need(diagnostic or a['draft'] is False,'diagnostic work order cannot authorize native source candidate')
    # Reconstruct request only from its own registered direct/guard roles.
    # Current caller input must be exactly the same selected source/story.
    need(set(i for i in PC.selected(a) if rec[i][1]['kind']!='code')=={p,s,*sr},'foreign metric work order source scope')
    expect=request(m,c,rec,PC.selected(a),PC.guarded(a),bool(a['draft']))
    need(raw(rec,j)==W.canon(expect)+b'\n' and r==expect,'stale or forged registered metric procurement work order')
    k=A.pick(rec,ids,A.LA.FORMAT);b=A.pick(rec,ids,A.LR.FORMAT);pr=A.pick(rec,ids,'metric-prop-geometry-1');cl=A.pick(rec,ids,A.CLAIMS)
    rigs=[i for i in ids if rec[i][1]['kind']=='skeleton'];cals=[]
    for i in ids:
        if rec[i][1]['kind']=='data' and rec[i][0].suffix=='.json' and CEL.read(rec[i][0]).get('format')==A.CAL:cals.append(i)
    need(rigs and cals,'exact independent skeleton/calibration source roster missing')
    for i in cals:need(not ({k,b,pr,cl}&m._all_upstream(i)),'calibration derives from candidate geometry rather than independent documentary source')
    B=CEL.read(rec[b][0]);by={rec[i][1]['sha256']:raw(rec,i) for i in rigs}
    need(len(by)==len(rigs) and set(by)==set(B['rig_sha256'].values()),'foreign or missing exact registered rig bytes')
    ss={i:by[h] for i,h in B['rig_sha256'].items()}
    from motion import layout_input_claims as IC
    IC.verify_consumer(m,c,rec,cl,{p,s,k,b,pr,*cals})
    claims=A.claim_scope(CEL.read(rec[s][0]),CEL.read(rec[k][0]),B,CEL.read(rec[pr][0]),CEL.read(rec[cl][0]),{i:CEL.read(rec[i][0]) for i in cals})
    if diagnostic:
        need(all(rec[i][1]['kind']=='code' for i in guards) and set(ids)=={j,p,s,*sr,k,b,pr,cl,*rigs,*cals},'diagnostic candidate has unrelated source/guard roles')
        reviewed=None
    else:
        # Reuse actual current approved source, independent actor design/rig
        # binding, calibration and articulation guard, not an alternate gate.
        proof,C,L=A.request(m,c,rec,rest,guards);reviewed=Q.sha(proof)
    numerical,C0,L0=Q.compare_candidate(r['work_order'],raw(rec,s),raw(rec,p),raw(rec,k),raw(rec,b),raw(rec,pr),ss)
    if not diagnostic:need(C0==C and L0==L,'candidate differs from approved adaptive geometry replay')
    return dict(format=CANDIDATE+'-record-1',version=RULES,mode=CANDIDATE,diagnostic=diagnostic,source_event=m.d['source']['event'],
                work_order=pin(rec,j),selected=sorted((pin(rec,i) for i in ids),key=lambda a:a['id']),guard_inputs=sorted((pin(rec,i) for i in guards if rec[i][1]['kind']!='code'),key=lambda a:a['id']),
                documentary_claim_scope_sha256=Q.sha(claims),adaptive_review_request_sha256=reviewed,numerical=numerical,
                authority='SOURCE_CONSTRAINED_NUMERICAL_CANDIDATE_ONLY',production_eligible=False,production_release=False)

def derive(m,c,rec,selected,guards,mode,diagnostic):
    need(type(diagnostic) is bool and mode in MODES,'invalid exact metric procurement mode/scope')
    return request(m,c,rec,selected,guards,diagnostic) if mode==REQUEST else candidate(m,c,rec,selected,guards,diagnostic)

def declared_scope(project,declared,mode,selected,guards,diagnostic,rec):
    need(RO.matches(declared,declaration(mode,declared['id'])),'wrong exact metric work order declaration')
    hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}',WORKER,mode]]
    need(len(hits)==1 and bool(hits[0].get('diagnostic'))==diagnostic,'wrong exact diagnostic/production metric coordinator')
    need(set(hits[0]['inputs'])=={i for i in selected if rec[i][1]['kind']!='code'} and set(hits[0].get('guard_inputs',[]))=={i for i in guards if rec[i][1]['kind']!='code'},'declared selected/guard roles differ from current metric scope')

def stage_metadata(m,root,project,selected,guards,output,declared,*,mode,diagnostic=False,code_only=True):
    need(mode in MODES and type(code_only) is bool and type(diagnostic) is bool,'wrong exact metric metadata mode')
    if code_only:need(output is None,'code-only no output');return dict(mode=mode,authority='CODE_ONLY_NO_OUTPUT')
    folder=CW.attempt_folder(m,output);live,c,rec=TREE.selected_tree(m,root,project,selected,guards);declared_scope(project,declared,mode,selected,guards,diagnostic,rec)
    out=derive(live,c,rec,selected,guards,mode,diagnostic);b=W.canon(out)+b'\n'
    def fresh():
        now,_,scope=TREE.selected_tree(live,root,project,selected,guards)
        need(scope==rec and now.source_ok() and now.d['source']['event']==live.d['source']['event'],'current exact source metric scope changed')
    fresh();W.atomic_output(folder,{declared['path']:b})
    f=folder/declared['path']
    try:fresh();need(f.read_bytes()==b,'metric work order staged bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==b:f.unlink()
        raise
    return dict(mode=mode,diagnostic=diagnostic,output={**declared,'sha256':W.sha(b)},production_release=False)

def gate(c):
    a=c.m.d['artifacts'][c.id];mode=a['kind'];rule='MSW-01' if mode==REQUEST else 'MSC-01'
    def row(v,msg):
        return [dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='artifact',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact source-derived documentary inventory or independently replayed numerical candidate, no source/material/art/release approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current registered metric source metadata replay',checker=WORKER,checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))]
    try:
        need(mode in MODES and type(a['draft']) is bool,'wrong exact typed metric work order kind/state')
        m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);rec=PC.exact(m,c,c.id);need(rec[c.id][1]==a,'stale metric work order artifact state')
        s=PC.selected(a);g=PC.guarded(a);d=declaration(mode,c.id);declared_scope(c.project,d,mode,s,g,a['draft'],rec)
        out=derive(m,c,rec,s,g,mode,a['draft']);need(c.file.read_bytes()==W.canon(out)+b'\n','exact source-bound metric replay differs')
        fresh=Manifest(m.path,project=m.project,trust=m.trust);need(fresh.source_ok() and fresh.d['source']['event']==m.d['source']['event'] and PC.exact(fresh,c,c.id)==rec,'current complete metric source scope changed')
        return row('PASS','exact current documentary metadata; unresolved obligations and independent geometry approval remain explicit')
    except PC.Hold as e:return row('NEEDS REVIEW',e)
    except (Exception,SystemExit) as e:return row('FAIL',e)
REGISTRY=[dict(id=i,family='metric-source-procurement',department='layout',purpose=p,applies_to=['studio'],inputs=['story-source','plan-2',REQUEST,CANDIDATE],unit='artifact',tolerance='exact current scope and source values, 1um native dimensional serialization tolerance',tolerance_source='exact source quotations and native metric dimensions',severity='blocking',checker=WORKER+':gate',controls=['layout_requirements_record:test_exact_registered_request_and_candidate'],faults=['layout_requirements_record:test_stale_or_invented_geometry_refused']) for i,p in [('MSW-01','source documentary work-order role and quantitative obligations'),('MSC-01','actual exact source constrained metric candidate and documentary scope')]]
