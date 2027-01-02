"""Nonrelease technical preview plan over approved numerical guide records.

No renderer is launched here. The actual owner-signed media position, pinned
Blender executable and independent renderer-output alignment acceptance must
be supplied by a separate future stage. Diagnostic BP/PVP remains untouched.
"""
from pathlib import Path
import os
from motion import blender_preview_worker as BP,preview_alignment as PA
from finish import native_guides as NG,native_guide_worker as GW,production_cels as PC,production_cel_worker as CW
from studio import role_output as RO
from motion import worker as W
RULES='native-preview-technical-1';MODE='native-preview-technical-plan';KIND=MODE
COMMAND='motion/preview_technical.py';PATH='native-preview-technical-plan.json'
FORMAT='native-preview-technical-plan-1';BACKEND='native-preview-backend';BACKEND_RULE='native-preview-backend-1'
OWNER='preview-technical-owner';OWNER_RULE='preview-technical-owner-1'
ISOLATION='preview-backend-isolation';ISOLATION_RULE='preview-backend-isolation-2'
ACCEPT='native-preview-acceptance';ACCEPT_RULE='native-preview-acceptance-2'

def need(ok,msg):
    if not ok:raise ValueError(msg)
def declaration(d):
    need(type(d)is dict and type(d.get('fps'))is int and d['fps'] in (24,48,60) and RO.matches(d,dict(id=d.get('id'),kind=KIND,path=PATH,fps=d['fps'])),'wrong exact preview technical output declaration')
    return d

def backend_scope(doc):
    need(type(doc)is dict and set(doc)=={'format','executable','engines','worker_sha256','alignment_sha256'} and doc['format']==BACKEND_RULE and type(doc['executable'])is dict and set(doc['executable'])=={'path','sha256'},'wrong backend descriptor')
    p=Path(doc['executable']['path']);need(p.is_absolute() and p==p.resolve() and p.is_file() and not p.is_symlink() and os.access(p,os.X_OK) and BP.sha(p)==doc['executable']['sha256'],'actual pinned backend bytes not current')
    need(type(doc['engines'])is list and doc['engines'] and len(doc['engines'])==len(set(doc['engines'])) and set(doc['engines'])<=BP.ENGINES,'wrong exact backend engine scope')
    need(doc['worker_sha256']==BP.sha(Path(BP.__file__)) and doc['alignment_sha256']==BP.sha(Path(PA.__file__)),'backend descriptor stale worker/alignment code')
    return doc

def backend_gate(c):
    try:
        m,rec,a=NG.CEL.parent_scope(c,BACKEND);need(not a.get('draft') and not a['parents'] and not a.get('guard_parents'),'backend is exact private source descriptor only')
        d=backend_scope(NG.CEL.read(c.file));NG.CEL.unchanged(c,m,rec)
        return rows(c,'PVT-BACKEND-01','PASS','actual executable identity and immutable Blender/alignment code pins, no launch or isolation attestation',units=[c.id],version=BACKEND_RULE)
    except (Exception,SystemExit) as e:return rows(c,'PVT-BACKEND-01','FAIL',str(e),version=BACKEND_RULE)

def rows(c,rule,verdict,msg,*,units=(),version=RULES,kind='measured'):
    a=c.m.d['artifacts'][c.id]
    return [dict(rule=rule,verdict=verdict,entity=c.id,unit='item',units=list(units) if verdict=='PASS' else [],missing=[] if verdict=='PASS' else list(units or [c.id]),shot='all',frames=None,expected='exact nonrelease technical preview scope only',observed=str(msg)[:400],evidence=dict(kind=kind,source='independent native plan and immutable bytes replay',artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],checker='motion/preview_technical.py',checker_version=version))]

def stage_declared(c,id):
    st=[s for s in c.project.get('stages',[]) if any(o['id']==id for o in s.get('makes',[]))]
    need(len(st)==1,'missing unique technical preview stage');st=st[0]
    need(st.get('run')==['{py}',COMMAND,MODE] and not st.get('diagnostic') and len(st.get('makes',[]))==1,'technical preview stage not exact trusted metadata coordinator')
    declaration(st['makes'][0]);return st

def derive(c,m,rec,a):
    need(not a.get('draft') and all(not r.get('draft') for _,r in rec.values()),'draft cannot become technical preview authority')
    st=stage_declared(c,a['id']);selected=PC.selected(a);guards=PC.guarded(a)
    GW.declared_scope(dict(st,guard_inputs=st.get('guard_inputs',[])),rec,selected,guards)
    gid=NG.CEL.one(a,rec,NG.NUMERICAL_KIND);rid,R=NG.CEL.data_format(a,rec,BP.REQUEST);bid=NG.CEL.one(a,rec,BACKEND)
    need(set(selected)=={gid,rid,bid},'foreign selected preview roles')
    PC.approved(c,m,[*selected,*guards]);B=backend_scope(NG.CEL.read(rec[bid][0]));need(R['engine'] in B['engines'],'unapproved engine scope')
    g=NG.CEL.read(rec[gid][0]);need(g.get('numerical_guide_approved_inputs') is True and g.get('production_eligible') is False,'not qualified numerical guide')
    from gateset import Ctx
    want=NG.make(Ctx(c.root,c.project,rec[gid][0],m=m,id=gid));need(NG.same(g,want),'guide differs from exact independent live replay')
    d=BP.build_scene(g,R,PC.pin(rec[gid][1]),PC.pin(rec[rid][1]),[BP.lineage_pin(v) for i,(_,v) in sorted(rec.items()) if i!=a['id']]);need(d['rate']==st['makes'][0]['fps'],'preview rate differs from exact declaration')
    by={f['i']:f for f in g['frames']};scope=[]
    for f in d['frames']:
        q=by[f['i']];J=PA.expected_joints(q,d['pose']) # exact empty roster permitted for an explicitly absent cast
        scope.append(dict(n=f['n'],i=f['i'],shot=f['shot'],geometry_sha256=BP.digest(f),joint_roster=J,primitive_ids=sorted(x['id'] for x in f['primitives'])))
    return dict(format=FORMAT,version=RULES,authority='NONRELEASE_TECHNICAL_PREVIEW_PLAN_ONLY',scene=d,backend=PC.pin(rec[bid][1]),backend_descriptor=B,alignment_scope=scope,depth_convention='camera-forward-metres',
                output_contract=dict(flattened='PNG',labels='integer object roster, background 0',depth='camera-forward metres, background +infinity',joints='complete named renderer world_to_camera_view projection',requires_independent_execution_and_observation=True),
                provider_authorized=False,production_release=False)

def stage(m,root,project,selected,guards,output,declared,*,code_only=True):
    need(type(code_only)is bool,'invalid code-only mode')
    if code_only:need(output is None,'code-only cannot target output');return dict(mode=MODE,authority='CODE_ONLY_NO_OUTPUT',production_release=False)
    declaration(declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);need(stage_declared(c,declared['id'])['makes']==[declared],'wrong actual preflight declaration')
    a=dict(id=declared['id'],parents=[dict(id=i) for i in selected],guard_parents=[dict(id=i) for i in guards],draft=False)
    d=derive(c,live,rec,a);CW.snapshot_same(live,c,rec,selected,guards);CW.attempt_folder(live,p);raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw})
    f=p/declared['path']
    try:CW.snapshot_same(live,c,rec,selected,guards);need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'technical preview metadata changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=MODE,output=dict(declared,sha256=W.sha(raw)),provider_authorized=False,production_release=False)

def gate(c):
    try:
        m,rec,a=NG.CEL.parent_scope(c,KIND);d=derive(c,m,rec,a);need(NG.same(d,NG.CEL.read(c.file)),'technical plan differs from exact registered replay');NG.CEL.unchanged(c,m,rec)
        return rows(c,'PVT-01','PASS','exact bounded technical scene and independent readback obligation roster; no actual execution/pixels',units=[str(x['n']) for x in d['alignment_scope']])
    except (Exception,SystemExit) as e:return rows(c,'PVT-01','FAIL',str(e))

def owner_scope(c):
    """Unsigned evidence template only. No renderer invocation; separate MA
    authorization and independently enrolled runtime are strictly required."""
    m,rec,a=NG.CEL.parent_scope(c,KIND);d=derive(c,m,rec,a);need(NG.same(d,NG.CEL.read(c.file)),'stale preview plan')
    from gateset import Ctx
    need(Ctx(c.root,c.project,c.file,m=m,id=c.id).found(c.id,'preview-technical-plan')=='PASS','actual current plan witness required before owner review')
    return dict(plan=PC.pin(a),backend=d['backend'],backend_descriptor=d['backend_descriptor'],scene_sha256=BP.digest(d['scene']),scope_sha256=BP.digest(d['alignment_scope']),output_contract=d['output_contract'],
                execution='AWAIT_EXACT_SIGNED_MEDIA_STAGE_AND_INDEPENDENT_BACKEND_ISOLATION',production_release=False)

REGISTRY=[dict(id=i,family='preview-technical',purpose=p,applies_to=['studio'],inputs=[NG.NUMERICAL_KIND,BACKEND,KIND],unit='item',tolerance='exact registered source, backend bytes, code and numerical scope',tolerance_source='native guide projection and immutable backend descriptor',department='layout',severity='blocking',checker='motion/preview_technical.py:'+fn,controls=['preview_technical:test_exact_plan_with_simulated_approved_inputs'] if fn=='gate' else ['preview_technical:test_backend_bytes'],faults=['preview_technical:test_wrong_or_stale_plan_scope'] if fn=='gate' else ['preview_technical:test_backend_bytes'],note='No actual renderer or independent pixel acquisition; nonrelease technical plan only') for i,p,fn in [('PVT-01','exact registered readback work order for approved numerical guide','gate'),('PVT-BACKEND-01','exact renderer executable bytes and required worker code pins','backend_gate')]]

# These are explicit future execution/readback roles, never ordinary raw data.
# Independent actual backend enrollment/source provenance is still missing.
RENDER='native-preview-render-execution';RGBA='native-preview-rgba';LABEL='native-preview-label-map';DEPTH='native-preview-depth-map';JOINTS='native-preview-joint-readback';ALIGN='native-preview-alignment'
ALIGN_RULE='native-preview-alignment-record-2'

def future_media_scope(c):
    """Exact signed owner decision for a future MA-authorized render. Return
    only the closed immutable request; no command execution or fake signature."""
    from manifest import Manifest
    m=Manifest(c.m.path,project=c.m.project,trust=c.m.trust);p=owner_scope(c)
    v=m.verdict(c.id,OWNER,OWNER_RULE)
    need(v and v['verdict']=='PASS' and not m._signed(v,'owner',action='verdict',i=c.id,gate=OWNER,rule_version=OWNER_RULE,finding='',decision='PASS',evidence=v['evidence']),'missing actual owner preview scope signature')
    need(v['evidence']==[dict(rule='PVT-OWNER',verdict='PASS',observed='exact private technical preview work order only',scope=p)],'wrong owner scope, backend or current plan')
    d=NG.CEL.read(c.file);return dict(scope=p,owner_decision_sha256=BP.digest(v),worker=BP.sha(Path(BP.__file__)),alignment_code=BP.sha(Path(PA.__file__)),
        required_outputs=[dict(n=x['n'],i=x['i'],shot=x['shot'],typed_roles=[RGBA,LABEL,DEPTH,JOINTS]) for x in d['alignment_scope']],
        required_execution=RENDER,media_authorization_required=True,execution_enabled=False,production_release=False)

def evidence_stage(c,a,rec,mode):
    hits=[s for s in c.project.get('stages',[]) if any(o['id']==a['id'] for o in s.get('makes',[]))]
    need(len(hits)==1 and hits[0].get('run')==['{py}',COMMAND,mode] and not hits[0].get('diagnostic') and len(hits[0]['makes'])==1,'exact current preview evidence stage declaration absent')
    st=hits[0];output_declaration(mode,st['makes'][0]);GW.declared_scope(dict(st,guard_inputs=st.get('guard_inputs',[])),rec,PC.selected(a),PC.guarded(a));return st

def require_alignment_read(c,m,artifact):
    from studio import media_authority as MA
    hits=[s for s in c.project.get('stages',[]) if s.get('run')==['{py}',COMMAND,ALIGN] and isinstance(s.get('makes'),list) and len(s['makes'])==1 and s['makes'][0].get('id')==artifact and not s.get('diagnostic')]
    if len(hits)!=1:raise PA.Hold('exact registered preview alignment stage missing')
    try:
        MA.active(ALIGN);MA.require(m,c.project,ALIGN,hits[0]['makes'][0])
    except MA.Refused as e:raise PA.Hold('current signed preview read permission required before media access') from e

def check_execution_scope(execution,execution_id,plan,plan_pin):
    """Match receipt metadata after approval. Actual bytes still require readback."""
    from motion import preview_execution as PX
    need(execution.get('format')==PX.RULES and execution.get('execution_id')==execution_id
         and execution.get('production_release') is False
         and BP.canon(execution.get('plan'))==BP.canon(plan_pin)
         and BP.canon(execution.get('backend'))==BP.canon(plan['backend']),
         'execution does not bind current plan, producer or backend')
    fields=('n','i','shot','geometry_sha256')
    expected=[{k:frame[k] for k in fields} for frame in plan['alignment_scope']]
    outputs=execution.get('outputs')
    need(expected and type(outputs) is list and len(outputs)==len(expected)
         and len({r['n'] for r in expected})==len(expected)
         and all(type(r) is dict and set(r)=={*fields,'readbacks'} for r in outputs)
         and BP.canon([{k:r[k] for k in fields} for r in outputs])==BP.canon(expected),
         'execution does not cover the ordered preview plan')


def exact_alignment(c,m,rec,a):
    """Read existing exact typed per-frame renderer output only after current
    actual isolated execution approval. No rendering, decoding code bypass or
    self-asserted observation; output byte/clock binding is independently read."""
    require_alignment_read(c,m,a['id'])
    import numpy as np
    from motion import preview_proof as PRV
    ids={k:NG.CEL.one(a,rec,k) for k in (KIND,RENDER,RGBA,LABEL,DEPTH,JOINTS)}
    need(set(PC.selected(a))==set(ids.values()),'foreign or missing selected alignment role')
    PC.approved(c,m,[*PC.selected(a),*PC.guarded(a)])
    st=evidence_stage(c,a,rec,ALIGN);plan=NG.CEL.read(rec[ids[KIND]][0]);need(st['makes'][0]['fps']==plan['scene']['rate'],'alignment stage rate differs from exact plan');execution=NG.CEL.read(rec[ids[RENDER]][0])
    check_execution_scope(execution,ids[RENDER],plan,PC.pin(rec[ids[KIND]][1]))
    need(ids[KIND] in m._upstream(ids[RENDER]),'render execution lacks exact plan ancestry')
    joint=NG.CEL.read(rec[ids[JOINTS]][0]);need(set(joint)=={'format','plan','n','i','shot','joints','depth_convention','roster'} and joint['format']=='native-preview-joint-readback-1' and joint['plan']==PC.pin(rec[ids[KIND]][1]),'wrong joint readback scope')
    samples=[x for x in plan['alignment_scope'] if x['n']==joint['n']]
    need(len(samples)==1 and samples[0]['i']==joint['i'] and samples[0]['shot']==joint['shot'],'wrong exact preview frame clock');s=samples[0]
    frames=[x for x in plan['scene']['frames'] if x['n']==joint['n']];need(len(frames)==1 and BP.digest(frames[0])==s['geometry_sha256'],'preview geometry changed');f=frames[0];W0,H0=plan['scene']['canvas']
    output_rows=[x for x in execution.get('outputs',[]) if x.get('n')==joint['n']]
    need(len(output_rows)==1 and output_rows[0]==dict(n=joint['n'],i=joint['i'],shot=joint['shot'],geometry_sha256=s['geometry_sha256'],readbacks={k:{j:rec[ids[k]][1][j] for j in ('id','kind','sha256')} for k in (RGBA,LABEL,DEPTH,JOINTS)}),'actual execution receipt does not bind exact frame/readback bytes')
    for k in (RGBA,LABEL,DEPTH,JOINTS):
        b=rec[ids[k]][1];need(not b.get('draft') and {ids[KIND],ids[RENDER]}<={x['id'] for x in b['parents']},'readback missing exact selected render/plan parent')
        need(b.get('shot')==joint['shot'] and b.get('frames')==[joint['n'],joint['n']],'readback typed shot/frame scope differs')
    # Actual PNG decode/readback occurs only in authorized future acceptance,
    # never a test sample. Raw typed arrays are bounded and pickle-disabled.
    PRV.read_png(rec[ids[RGBA]][0],W0,H0)
    def array(k):
        p=rec[ids[k]][0];need(p.stat().st_size<=W0*H0*16+4096,'readback array exceeds bounded expected scope')
        with p.open('rb') as h:
            v=np.lib.format.read_magic(h);need(v in ((1,0),(2,0)),'unsupported bounded NPY header')
            shape,fort,dtype=(np.lib.format.read_array_header_1_0(h) if v==(1,0) else np.lib.format.read_array_header_2_0(h))
            need(shape==(H0,W0) and not fort and not dtype.hasobject and dtype.itemsize<=8 and (np.issubdtype(dtype,np.integer) if k==LABEL else np.issubdtype(dtype,np.floating)),'invalid exact readback header')
            raw=h.read(W0*H0*dtype.itemsize);need(len(raw)==W0*H0*dtype.itemsize and h.read(1)==b'','truncated or trailing array bytes')
        return np.frombuffer(raw,dtype=dtype).reshape(shape)
    result=PA.compare(f,[W0,H0],s['joint_roster'],array(LABEL),array(DEPTH),joint['joints'],roster=joint['roster'],depth_convention=joint['depth_convention'])
    return dict(format='native-preview-alignment-1',plan=PC.pin(rec[ids[KIND]][1]),execution=PC.pin(rec[ids[RENDER]][1]),inputs={k:PC.pin(rec[v][1]) for k,v in ids.items()},scope={k:s[k] for k in ('n','i','shot','geometry_sha256')},measurement=result,production_release=False)

def alignment_gate(c):
    try:
        require_alignment_read(c,c.m,c.id)
        m,rec,a=NG.CEL.parent_scope(c,ALIGN);d=exact_alignment(c,m,rec,a);need(NG.same(d,NG.CEL.read(c.file)),'alignment record differs from exact independent readback');NG.CEL.unchanged(c,m,rec)
        v=d['measurement']['verdict'];return rows(c,'PVT-ALIGN-01',v,'independent integer silhouette, named joint and camera-forward metric-depth alignment: '+v,units=[str(d['scope']['n'])],version=ALIGN_RULE,kind='declared' if v=='NEEDS REVIEW' else 'measured')
    except PA.Hold as e:return rows(c,'PVT-ALIGN-01','NEEDS REVIEW',str(e),version=ALIGN_RULE,kind='declared')
    except (Exception,SystemExit) as e:return rows(c,'PVT-ALIGN-01','FAIL',str(e),version=ALIGN_RULE)

REGISTRY.append(dict(id='PVT-ALIGN-01',family='preview-technical',purpose='compare actual independent renderer readback against finite scene and named joints',applies_to=['studio'],inputs=[KIND,RENDER,RGBA,LABEL,DEPTH,JOINTS,ALIGN],unit='item',tolerance='exact identity outside one-pixel uncertain boundary; depth tolerance max(1mm,0.01%); joint .25px',tolerance_source='independent finite-triangle projection with metric forward depth',department='layout',severity='blocking',checker='motion/preview_technical.py:alignment_gate',controls=[],faults=['preview_technical:test_wrong_or_stale_plan_scope','preview_technical:test_independent_array_alignment'],note='No production enrolled actual Blender readback; pure array tests only'))
REVIEW='preview-scene-review';REVIEW_RULE='independent-preview-scene-review-1'
MODES=(MODE,ALIGN,ACCEPT)
PATHS={MODE:PATH,ALIGN:'native-preview-alignment.json',ACCEPT:'native-preview-acceptance.json'}

def output_declaration(mode,d):
    need(mode in MODES and type(d)is dict and type(d.get('fps'))is int and d['fps'] in (24,48,60) and RO.matches(d,dict(id=d.get('id'),kind=mode,path=PATHS[mode],fps=d['fps'])),'wrong exact preview metadata output')
    return d

def acceptance(c,m,rec,a):
    from motion import preview_visual as PV
    pid=NG.CEL.one(a,rec,KIND);d=NG.CEL.read(rec[pid][0]);st=evidence_stage(c,a,rec,ACCEPT);need(st['makes'][0]['fps']==d['scene']['rate'],'acceptance stage rate differs from exact plan');align=NG.CEL.direct(a,rec,ALIGN);visual=NG.CEL.direct(a,rec,PV.JUDGE)
    need(len(align)==len(visual)==len(d['alignment_scope']) and len(set(align+visual))==len(align+visual) and set(PC.selected(a))=={pid,*align,*visual},'missing or extra exact geometric and independent visual preview frame proof')
    PC.approved(c,m,[*PC.selected(a),*PC.guarded(a)])
    expected={q['n']:q for q in d['alignment_scope']};got={};pictures={}
    for i in align:
        r=NG.CEL.read(rec[i][0]);n=r.get('scope',{}).get('n');need(n in expected and n not in got and r.get('format')=='native-preview-alignment-1' and r.get('plan')==PC.pin(rec[pid][1]) and r.get('measurement',{}).get('verdict')=='PASS' and r.get('scope')=={k:expected[n][k] for k in ('n','i','shot','geometry_sha256')},'foreign or incomplete independent alignment record')
        need(pid in {p['id'] for p in rec[i][1]['parents']},'alignment not directly bound to exact plan');got[n]=PC.pin(rec[i][1]);pictures[n]=r['inputs'][RGBA]
    need(set(got)==set(expected),'incomplete actual frame scope')
    seen={}
    for i in visual:
        q=NG.CEL.read(rec[i][0]);clock=q.get('scope',{});n=clock.get('frame')
        need(n in expected and n not in seen and q.get('format')==PV.JUDGE_RULE and q.get('authority')=='INDEPENDENT_VISUAL_PREVIEW_ONLY' and q.get('plan')==PC.pin(rec[pid][1]) and q.get('guide')==d['scene']['guide'] and q.get('picture')==pictures[n] and q.get('measurement',{}).get('verdict')=='PASS' and clock==dict(shot=expected[n]['shot'],frame=n,i=expected[n]['i'],fps=d['scene']['rate']),'foreign or incomplete independent visual frame proof')
        need(pid in {p['id'] for p in rec[i][1]['parents']},'visual proof not directly bound to exact plan');seen[n]=PC.pin(rec[i][1])
    need(set(seen)==set(expected),'independent visual scope incomplete')
    return dict(format='native-preview-acceptance-1',plan=PC.pin(rec[pid][1]),guide=d['scene']['guide'],rate=d['scene']['rate'],pose=d['scene']['pose'],alignments=[dict(n=n,artifact=got[n]) for n in sorted(got)],visuals=[dict(n=n,artifact=seen[n]) for n in sorted(seen)],
                authority='PRIVATE_MEASURED_PREVIEW_ALIGNMENT_ONLY',production_release=False)

def review_decision(m,i):
    """A latest verdict cannot erase a rejection of the same registered work.

    History can only block. The returned row still needs the exact signed
    reviewer, scope and live measurements checked by acceptance_gate.
    """
    a=m.d['artifacts'][i]
    need(a['kind']==ACCEPT and type(m.d['verdicts']) is list,'missing preview review history')
    for v in m.d['verdicts']:
        if (v['artifact']==i and v['gate']==REVIEW and v['version']==a['version']
                and v.get('fp')==a['fp']):
            need(v['verdict']!='FAIL' and not any(e['verdict']=='FAIL' for e in v['evidence']),
                 'prior preview rejection requires changed work and independent review')
    return m.verdict(i,REVIEW,REVIEW_RULE)

def acceptance_review_scope(c):
    m,rec,a=NG.CEL.parent_scope(c,ACCEPT)
    review_decision(m,c.id)
    d=acceptance(c,m,rec,a);need(NG.same(d,NG.CEL.read(c.file)),'acceptance differs from exact replay')
    return dict(artifact=PC.pin(a),plan=d['plan'],guide=d['guide'],rate=d['rate'],pose=d['pose'],alignment_scope_sha256=BP.digest(d['alignments']),visual_scope_sha256=BP.digest(d['visuals']),frames=[x['n'] for x in d['alignments']],authority=d['authority'],production_release=False)

def acceptance_gate(c):
    try:
        prior=review_decision(c.m,c.id)
        m,rec,a=NG.CEL.parent_scope(c,ACCEPT);d=acceptance(c,m,rec,a);need(NG.same(d,NG.CEL.read(c.file)),'wrong complete independent preview acceptance');NG.CEL.unchanged(c,m,rec)
        F=rows(c,'PVT-ACCEPT-01','PASS','exact complete current frame alignment; no final art or release claim',units=[str(x['n']) for x in d['alignments']],version=ACCEPT_RULE)
        v=review_decision(m,c.id)
        need(NG.same(prior,v),'preview decision changed before verification')
        if not v:return F+rows(c,'PVT-ACCEPT-02','NEEDS REVIEW','independent complete-scene preview reviewer evidence missing',version=ACCEPT_RULE,kind='declared')
        scope=acceptance_review_scope(c)
        need(v['verdict']=='PASS' and not m._signed(v,'reviewer',action='verdict',i=c.id,gate=REVIEW,rule_version=REVIEW_RULE,finding='',decision='PASS',evidence=v['evidence']) and v['evidence']==[dict(rule='PVT-REVIEW',verdict='PASS',observed='exact private technical scene alignment reviewed',scope=scope)],'wrong or stale independent complete-scene review')
        from studio import signer as SG
        signed=m._facts(action='verdict',i=c.id,gate=REVIEW,rule_version=REVIEW_RULE,finding='',decision='PASS',evidence=v['evidence'],who=v['by'],key=v['key_id'],event=v['event'],time=v['time'])
        need(SG.verify(signed,v['sig'],m.trust,'reviewer')=='reviewer','owner cannot substitute independent actual scene reviewer')
        latest=NG.CEL.Manifest(m.path,project=m.project,trust=m.trust)
        need(NG.same(PC.pin(latest.d['artifacts'][c.id]),PC.pin(a)) and NG.same(review_decision(latest,c.id),v),
             'preview decision changed during verification')
        return F+rows(c,'PVT-ACCEPT-02','PASS','actual current exact independent complete-scene review; no art/release approval',units=[str(x['n']) for x in d['alignments']],version=ACCEPT_RULE)
    except (Exception,SystemExit) as e:return rows(c,'PVT-ACCEPT-01','FAIL',str(e),version=ACCEPT_RULE)

def stage_record(m,root,project,selected,guards,output,declared,*,mode,approved_media=False):
    if mode==MODE:return stage(m,root,project,selected,guards,output,declared,code_only=False)
    need(mode in (ALIGN,ACCEPT),'invalid exact preview record mode');output_declaration(mode,declared)
    if mode==ALIGN:
        from studio import media_authority as MA
        need(approved_media is True,'actual readback requires owner signed media scope');MA.active(ALIGN)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}',COMMAND,mode] and not s.get('diagnostic')]
    need(len(hits)==1,'exact registered preview stage declaration required');GW.declared_scope(dict(hits[0],guard_inputs=hits[0].get('guard_inputs',[])),rec,selected,guards)
    a=dict(id=declared['id'],kind=mode,parents=[dict(id=i) for i in selected],guard_parents=[dict(id=i) for i in guards],draft=False)
    d=exact_alignment(c,live,rec,a) if mode==ALIGN else acceptance(c,live,rec,a)
    CW.snapshot_same(live,c,rec,selected,guards);CW.attempt_folder(live,p)
    if mode==ALIGN:MA.active(ALIGN)
    raw=W.canon(d)+b'\n';W.atomic_output(p,{declared['path']:raw});f=p/declared['path']
    try:
        CW.snapshot_same(live,c,rec,selected,guards)
        if mode==ALIGN:MA.active(ALIGN)
        need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'preview evidence changed at publication')
    except Exception:
        if f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(mode=mode,output=dict(declared,sha256=W.sha(raw)),provider_authorized=False,production_release=False)

REGISTRY.extend(dict(id=i,family='preview-technical',purpose=p,applies_to=['studio'],inputs=[KIND,ALIGN,ACCEPT],unit='item',tolerance='complete exact frame alignment roster and independent current review',tolerance_source='registered private preview proof',department='layout',severity='blocking',checker='motion/preview_technical.py:acceptance_gate',controls=[],faults=['preview_technical:test_wrong_or_stale_plan_scope','preview_technical:test_acceptance_requires_actual_alignment'],note='Actual independent renderer and visual witness absent; no production positive until available') for i,p in [('PVT-ACCEPT-01','complete current private preview alignment roster'),('PVT-ACCEPT-02','independent exact private preview review')])

def require_drawing_guard(c,m,rec,a):
    """Runtime guard, not just canonical graph bookkeeping. Native generated
    or re-adopted C2 package cannot enter any production cel job without
    complete independently accepted physical+held-drawing preview scope.
    Historical supplied workflow is unchanged; never promote a draft guide."""
    selected=PC.selected(a);guards=PC.guarded(a);packs=NG.CEL.direct(a,rec,'asset-pack')
    native=any(any(m.d['artifacts'][j]['kind']=='c2-unsigned-package' for j in m._all_upstream(i)) for i in packs)
    candidates=[i for i in guards if rec[i][1]['kind']==ACCEPT]
    numerical=[i for i in rec if rec[i][1]['kind']==NG.NUMERICAL_KIND]
    from finish import scene_ordinary_visual_scope as OVS
    mids=NG.CEL.direct(a,rec,'motion');local=len(mids)==1 and OVS.is_local(rec,mids[0])
    if not (native or candidates or numerical or local):return
    need(len(numerical)==1 and candidates,'native production cel jobs require exact current numerical guide and independent preview acceptance guards')
    gid=numerical[0];g=NG.CEL.read(rec[gid][0]);need(g.get('scope',{}).get('full_export_union') is True,'scoped guide cannot authorize full production drawing without independent segment-union proof')
    roles={k:NG.CEL.one(a,rec,k) for k in ('motion','camera','xsheet','picture-plan')}
    for k,i in roles.items():need(g['inputs']['plan' if k=='picture-plan' else k]==PC.pin(rec[i][1]),'preview guide refers to foreign selected motion/shot/drawing geometry')
    if local:
        q=OVS.geometry_scope(rec,roles['motion'],roles['camera'],roles['xsheet'],roles['picture-plan'])
        expected_scope=dict(actor_binding=PC.pin(rec[q['binding']][1]),plan=PC.pin(rec[q['plan']][1]),stage=PC.pin(rec[q['stage']][1]),shots=PC.pin(rec[q['shots']][1]),motion=PC.pin(rec[roles['motion']][1]),camera=PC.pin(rec[roles['camera']][1]),xsheet=PC.pin(rec[roles['xsheet']][1]),picture_plan=PC.pin(rec[roles['picture-plan']][1]))
        need(g.get('ordinary_scene_scope')==expected_scope,'local preview guide missing exact current approved source actor/scene scope')
    X=NG.CEL.read(rec[roles['xsheet']][0]);rates=c.project.get('fps',24);rates=rates if isinstance(rates,list) else [rates];need(rates and len(rates)==len(set(rates)) and all(type(r)is int and str(r) in X['rates'] for r in rates),'preview project rate roster differs from exposure');expected={(rate,pose) for rate in rates for pose in ('physical','drawing')};got=set()
    for i in candidates:
        d=NG.CEL.read(rec[i][0]);k=(d.get('rate'),d.get('pose'))
        need(d.get('format')=='native-preview-acceptance-1' and d.get('guide')==PC.pin(rec[gid][1]) and k in expected and k not in got,'foreign/duplicate private preview acceptance guard')
        need(gid in m._all_upstream(i) and d.get('authority')=='PRIVATE_MEASURED_PREVIEW_ALIGNMENT_ONLY' and isinstance(d.get('visuals'),list) and d['visuals'] and [v['n'] for v in d['visuals']]==[v['n'] for v in d.get('alignments',[])],'preview acceptance lacks independent qualified guide and actual visual scope');got.add(k)
    need(got==expected,'every actual export rate and physical/held-drawing preview acceptance is required')
