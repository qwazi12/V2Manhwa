"""Manual exact current native C2/C3 owner approval workbench.

No image opening/decoding, generation, provider, automatic signature or
approval of independent visual findings. The owner decides using the current
already reviewed metadata and its materialized view/component roster. The
normal ordinary runner must independently replay technical gates afterwards.
"""
import argparse,copy,json,sys,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from manifest import Manifest,dependency_refs,record_fingerprint,now
from studio import production_launch as LA,signer as SG
from finish import production_cels as PC,cel_review_identity as RI
from assets import c2_package as C2,c2_metadata as M,component_catalog as CC,pack as PK,rig_successors as RS
from character import sheet as SH,common as CM
from assets.design_review_identity import source_owner
from design import provenance as PV
from motion import worker as W
import run as RUN,lineage as LN,gateset as GS,policy as PL
RULES='native-design-owner-work-order-1'
MULTI_OWNER='multiview-component-owner';MULTI_OWNER_RULE='owner-multiview-component-1'
ROLES={M.DRAFT:('c2-metadata',M.RULES,'C2M-01',M.OWNER_D,M.OWNER_D_RULE),
       M.SHEET:('c2-metadata',M.RULES,'C2M-01',M.OWNER_S,M.OWNER_S_RULE),
       CC.MULTI_KIND:('multiview-component-data',CC.MULTI,'CCM-01',MULTI_OWNER,MULTI_OWNER_RULE)}

def need(ok,msg):
    if not ok:raise ValueError(msg)

def exact_scope(m,project_path,project_sha,i):
    p,raw=LA.pinned(project_path,project_sha);P,_,out=RUN.load(p,m.root,expected_project_sha=project_sha)
    need(P['name']==m.project and Path(out)==m.root,'foreign exact project/output root')
    owner=RI.source_owner(m);a=m.d['artifacts'].get(i);need(a and a['kind'] in ROLES,'only exact native unsigned design, sheet or directional component catalog')
    a=RI.current(m,i,a['kind']);_,_,_,expected,loose=LN.required(p,m.root);e=expected[i];st=e['st']
    need(e['kind']==a['kind'] and RUN.coordinator_mode(st)==a['kind'] and not st.get('diagnostic') and not any(z[0]==st['id'] for z in loose),'wrong exact ordinary design metadata producer')
    need(set(PC.selected(a))==e['inputs'] and set(PC.guarded(a))==e.get('guards',set()) and LN.proven(m,i,st) and a['note'].endswith('key '+LN.key_of(st,a)),'current exact immutable design metadata receipt / selected guarded parents differ')
    return p,raw,P,a,owner,st

def checked_metadata(m,a):
    machine,version,rule,gate,human=ROLES[a['kind']]
    need(PL.POLICY['gates'][a['kind']]=={machine:version,gate:human} and PL.POLICY['human'].get(gate)=='owner','exact owner and independent technical design policy required')
    rv=m.verdict(a['id'],machine,version);route=GS.routed(a['kind'],machine)
    expected=GS.CSR.component_multiview_gate if a['kind']==CC.MULTI_KIND else GS.CSR.c2_metadata_gate
    # In current gate routing, source route wrappers are used by GS.
    need(rv and rv['verdict']=='PASS' and route and route[0] is expected and rv['tool']==machine+'@'+GS.ident(route[1]) and rv['sha256']==a['sha256'],'current independently measured native design/work order evidence missing')
    rows=rv['evidence'];need(len(rows)==1 and rows[0]['rule']==rule and rows[0]['units']==[a['id']] and rows[0]['verdict']=='PASS' and rows[0]['evidence']['kind']=='measured' and all(rows[0]['evidence'].get(k)==a[vk] for k,vk in [('artifact','id'),('sha256','sha256'),('version','version'),('fingerprint','fp')]),'technical observation missing, stale or not exact scope')
    return rv

def scope_current(m,a):
    A=m.d['artifacts'];up={a['id']}|m._all_upstream(a['id'])
    for i in up:
        r=A[i];need(not r.get('draft') and record_fingerprint(r)==r['fp'],'draft or stale design ancestor')
        for p in dependency_refs(r):need(all(p[k]==A[p['id']][k] for k in ('id','version','fp','sha256')),'stale design source/guard ancestor')
    deps=[r['id'] for r in dependency_refs(a)]
    # Actual source bytes are subject to current ordinary approval checks;
    # this command never decodes or opens art as visual evidence.
    need(deps and not m.problems(deps,PL.POLICY),'current independent design observation/source/materialization ancestry not accepted')
    return A

def source_pin(m,a,kind,*,direct=True):
    ids=PC.selected(a) if direct else m._upstream(a['id']);hits=[i for i in ids if m.d['artifacts'][i]['kind']==kind]
    need(len(hits)==1,'exact one current selected '+kind+' artifact required')
    b=RI.current(m,hits[0],kind);return b,RI.metadata(m,b)

def exact_subject(m,a,d):
    """Rebind unsigned metadata to exact current selected records, not pixels."""
    A=m.d['artifacts'];s={i for i in PC.selected(a) if A[i]['kind']!='code'};k=a['kind']
    if k in (M.DRAFT,M.SHEET):
        pb,pack=source_pin(m,a,C2.KIND);need(pack['format']==C2.RULES and pack['art_approved'] is False and pack['production_release'] is False,'exact independently reviewed unsigned C2 package required')
        need('approval' not in d,'owner work order cannot contain a prior approval')
        if k==M.DRAFT:
            need(s=={pb['id']} and d==pack['design_set'],'draft differs from exact C2 package')
            return dict(actor=pack['actor'],state=pack['state'],canonical_entity=pack['canonical_entity'],units=pack['views'],package=PC.pin(pb),design_metadata=d),None
        db,D=source_pin(m,a,M.DESIGN);mb,model=source_pin(m,a,M.MODEL)
        need(s=={pb['id'],db['id'],mb['id']} and {x:y for x,y in D.items() if x!='approval'}==pack['design_set'] and model==pack['model_sheet'],'unsigned sheet has foreign design/model package')
        need(pb['id'] in PC.selected(db) and pb['id'] in PC.selected(mb),'design/model are not actual current selected package successors')
        du,draft=source_pin(m,db,M.DRAFT);v=source_owner(m,du,M.OWNER_D,M.OWNER_D_RULE)
        need(D==M.owner_design(draft,v),'actual prior source-owner design decision differs')
        expect=C2.bind_sheet(pack,m.root,dict(path=C2.root_path(m.root,m.file(db['id'])),sha256=db['sha256']),dict(path=C2.root_path(m.root,m.file(mb['id'])),sha256=mb['sha256']))
        need(d==expect and not SH.shape_problems(d),'unsigned C2 sheet differs from current canonical reviewed design/model or invalid anatomy contract')
        return dict(actor=pack['actor'],state=pack['state'],canonical_entity=pack['canonical_entity'],units=pack['views'],package=PC.pin(pb),design=PC.pin(db),model=PC.pin(mb),sheet_metadata=d,model_metadata=model),SH.approval_facts(d)
    rb,r=source_pin(m,a,CC.RECIPE_KIND);cat=d['materialized_base_catalog']
    need(r['format']==CC.RECIPE and r['art_approved'] is False and d['format']==CC.MULTI and d['art_approved'] is False and d['production_release'] is False and 'approval' not in cat,'current unsigned directional C3 candidate metadata only')
    need(PK.digest(cat)==d['base_catalog_digest'] and cat['actor']==d['actor'] and cat['active_state']==d['state'] and cat['sheet_sha256']==d['sheet']['sha256'] and cat['skeleton_sha256']==d['skeleton']['sha256'],'foreign directional catalog actor/state/rig or unsigned base digest')
    for pin in (d['sheet'],d['skeleton']):
        need(pin==PC.pin(A[pin['id']]) and pin['id'] in m._upstream(rb['id']),'foreign current selected C2 sheet or skeleton ancestry')
    need(d['sheet']==r['multiview']['sheet'] and d['skeleton']==r['multiview']['skeleton'] and d['job_set']==r['multiview']['job_set'] and d['candidate_pack']==r['multiview']['candidate_pack'],'directional roster source/candidate differs')
    # Reconstruct exact path mapping only: pixel identity and anchors were
    # separately checked by the already-current materialization and recipe
    # gates. The owner cannot cure missing/wrong/foreign materialization.
    others=s-{rb['id']};entries=r['multiview']['entries'];need(len(others)==len(entries),'incomplete exact directional part roster')
    moved={}
    for e in entries:
        matches=[i for i in others if A[i]['kind']==CC.MATERIALIZED_KIND and A[i]['sha256']==e['art']['sha256'] and e['raw']['id'] in m._upstream(i)]
        need(len(matches)==1,'missing/duplicate exact candidate-derived materialized part')
        i=matches[0];path=C2.root_path(m.root,m.file(i));moved[e['art']['file']]=path;others.remove(i)
    need(not others and len(moved)==len(entries),'unexpected materialized part aliases')
    expected=copy.deepcopy(r['base_catalog']);multi=copy.deepcopy(r['multiview'])
    def bind(z):z['file']=moved[z['file']]
    for x in expected['body']+expected['feet']+expected['props']:bind(x['art'])
    for state in expected['states']:
        for x in state['costume']:bind(x['art'])
        if state['hair']['art'] is not None:bind(state['hair']['art'])
    for e in multi['entries']:bind(e['art'])
    multi.update(base_catalog_digest=PK.digest(expected),materialized_base_catalog=expected,catalog_root_policy='exact registered project-root component paths; actual signed base catalog derives from current owner-approved directional record')
    need(d==multi,'directional metadata does not exactly replay independent current component recipe')
    return dict(actor=d['actor'],state=d['state'],units=d['entries'],recipe=PC.pin(rb),sheet=d['sheet'],skeleton=d['skeleton'],base_catalog=cat),PK.approval_facts(cat)

def request(m,project_path,project_sha,i):
    p,raw,P,a,owner,st=exact_scope(m,project_path,project_sha,i);scope_current(m,a);rv=checked_metadata(m,a);d=RI.metadata(m,a);subject,facts=exact_subject(m,a,d)
    need(p.read_bytes()==raw and m.source_ok() and Manifest(m.path,m.project,trust=m.trust).d==m.d,'current source/project/manifest changed during owner request')
    machine,version,rule,gate,human=ROLES[a['kind']]
    return dict(format=RULES,authority='UNSIGNED_MANUAL_SOURCE_OWNER_DECISION_ONLY_INDEPENDENT_VISUAL_PROOF_REQUIRED',project=m.project,project_sha256=project_sha,
        artifact=PC.pin(a),stage=st['id'],stage_sha256=SG.digest(st),source_owner=dict(principal=owner[0],key_id=owner[1]),source_event=m.d['source']['event'],source_scope_sha256=SG.digest(m.source_scope()),closure_sha256=PC.closure_digest(m,i),
        technical_evidence_sha256=SG.digest(rv),gate=gate,rule_version=human,subject=subject,detached_signature_facts=facts,runner_fresh_replay_required=True,provider_invoked=False,art_approved=False,release_authorized=False)

def decision_for(req):
    return dict(approved=True,request_sha256=SG.digest(req),artifact=req['artifact'],gate=req['gate'],source_event=req['source_event'],subject_sha256=SG.digest(req['subject']))

def submit(m,project_path,project_sha,i,expected,decision,owner):
    need(isinstance(owner,SG.Signer),'explicit existing enrolled source owner signer required')
    req=request(m,project_path,project_sha,i);need(req==expected and decision==decision_for(req),'stale/foreign request or missing exact explicit source-owner decision')
    need((owner.principal,owner.id)==(req['source_owner']['principal'],req['source_owner']['key_id']),'exact current source owner principal/key required, not alias')
    p,raw,P,a,_,_=exact_scope(m,project_path,project_sha,i);snap=copy.deepcopy(m.d);d=RI.metadata(m,a)
    ev=dict(rule=req['gate'],verdict='PASS',observed='Manual source owner approves exact previously independently observed design metadata; no artistic witness or release implied',request_sha256=decision['request_sha256'],subject_sha256=decision['subject_sha256'])
    if req['detached_signature_facts'] is not None:
        detached=CM.signed(req['detached_signature_facts'],owner,now(),'native-design-detached-'+uuid.uuid4().hex)
        ev['sheet_approval' if a['kind']==M.SHEET else 'catalog_approval']=detached
    with m._tx():
        need(m.d==snap and p.read_bytes()==raw and m.source_ok(),'current design project/source/manifest changed before signature')
        m._record(i,req['gate'],'PASS',[ev],req['rule_version'],'manual-source-owner-design-approval',owner)
        v=source_owner(m,a,req['gate'],req['rule_version'])
        if a['kind']==M.SHEET:
            db,D=source_pin(m,a,M.DESIGN);need(M.detached(d,D,v,m.trust,m.ledger())==ev['sheet_approval'],'detached sheet signature refused')
        if a['kind']==CC.MULTI_KIND:
            need(RS.catalog_signature(d['materialized_base_catalog'],v,m.trust,m.ledger())['approval']==ev['catalog_approval'],'detached catalog signature refused')
    return dict(format=RULES,status='EXACT_MANUAL_OWNER_DECISION_RECORDED_FRESH_RUNNER_REPLAY_REQUIRED',artifact=PC.pin(a),gate=req['gate'],owner_event=v['event'],approval_sha256=SG.digest(v),independent_visual_approval_created=False,provider_invoked=False,release_authorized=False)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    for act in ('request','decision-template','submit'):
        q=sub.add_parser(act)
        for k in ('project','project-sha256','manifest','manifest-sha256','artifact'):q.add_argument('--'+k,required=True)
        if act!='request':
            for k in ('request','request-sha256'):q.add_argument('--'+k,required=True)
            if act=='submit':
                for k in ('decision','decision-sha256','owner-principal','owner-key'):q.add_argument('--'+k,required=True)
    n=p.parse_args(argv)
    try:
        pf,raw=LA.pinned(n.project,n.project_sha256);mp,mraw=LA.pinned(n.manifest,n.manifest_sha256);P,_,out=RUN.load(pf,mp.parent,expected_project_sha=n.project_sha256);need(mp==Path(out)/'manifest.json','ordinary manifest required')
        m=Manifest(mp,P['name'],trust=SG.PINNED);need(mp.read_bytes()==mraw,'manifest pin changed')
        if n.action=='request':r=request(m,pf,n.project_sha256,n.artifact)
        else:
            req=W.exact_json(LA.pinned(n.request,n.request_sha256,pf.parent)[1],'exact owner work order')
            if n.action=='decision-template':
                need(req==request(m,pf,n.project_sha256,n.artifact),'stale exact work order');r=decision_for(req);r['approved']=False
            else:
                d=W.exact_json(LA.pinned(n.decision,n.decision_sha256,pf.parent)[1],'explicit owner decision')
                r=submit(m,pf,n.project_sha256,n.artifact,req,d,SG.Signer(n.owner_key,n.owner_principal))
        print(json.dumps(r,indent=1));return 0
    except (Exception,SystemExit) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:350],provider_invoked=False,release_authorized=False)),file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
