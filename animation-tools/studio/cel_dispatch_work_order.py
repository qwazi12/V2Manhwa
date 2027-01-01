"""Manual owner decision for exact native PAINT jobs, before provider request.

This metadata-only workbench does not create a provider request, authorize a
reservation, call a provider, allocate a budget, or approve art. A separately
signed provider budget, independent billing/readiness and actual fresh
ordinary runner gates remain required. No auto-approval or design path.
"""
import argparse,copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from manifest import Manifest,record_fingerprint,dependency_refs
from finish import production_cels as PC,art_dispatch as AD,cel_review_identity as RI,cel_independent_observer as IO
from studio import production_launch as LA,provider_guard as G,provider_executor_preflight as PE,signer as SG
from motion import worker as W
import run as RUN,lineage as LN,gateset as GS,policy as PL
RULES='cel-dispatch-work-order-1'

def need(ok,msg):
    if not ok:raise ValueError(msg)

def live_metadata_closure(m,ids):
    A=m.d['artifacts'];full=set(ids)
    for i in ids:full.update(m._all_upstream(i))
    for i in full:
        a=A[i];need(not a.get('draft') and record_fingerprint(a)==a['fp'],'stale/draft exact scope '+i)
        for r in dependency_refs(a):need(all(r[k]==A[r['id']][k] for k in ('id','version','fp','sha256')),'stale exact selected or guard ancestor '+i)
    return full

def exact_jobset(m,project_path,project_sha,i):
    p,raw=LA.pinned(project_path,project_sha);P,_,out=RUN.load(p,m.root,expected_project_sha=project_sha)
    need(P['name']==m.project and Path(out)==m.root,'foreign exact project/output root')
    owner=RI.source_owner(m);a=RI.current(m,i,PC.JOB_KIND)
    _,_,_,expected,loose=LN.required(p,m.root);e=expected[i];s=e['st']
    need(e['kind']==PC.JOB_KIND and RUN.coordinator_mode(s)=='jobs' and not s.get('diagnostic') and not any(z[0]==s['id'] for z in loose),'foreign exact ordinary native job producer')
    need(set(PC.selected(a))==e['inputs'] and set(PC.guarded(a))==e.get('guards',set()) and LN.proven(m,i,s) and a['note'].endswith('key '+LN.key_of(s,a)),'current immutable work order receipt / selected and guarded parents differ')
    return p,raw,P,a,owner,expected

def technical(m,a,d):
    need(PC.dispatch_policy(PL.POLICY),'exact conditional production owner gate missing')
    v=m.verdict(a['id'],'cel-jobs',PC.RULES);route=GS.routed(PC.JOB_KIND,'cel-jobs')
    need(v and route and route[0] is PC.jobs_gate and v['verdict'] in ('PASS','NEEDS REVIEW') and v['tool']=='cel-jobs@'+GS.ident(route[1]) and v['sha256']==a['sha256'],'current recorded exact technical native job-set gate required')
    rs=v['evidence'];ids=[q['id'] for q in d['jobs']]
    need(ids and len(set(ids))==len(ids) and len(rs)==3 and sorted(r['rule'] for r in rs)==['CELR-01','PCR-01','PCR-06'],'complete exact technical and conditional gate roster required')
    def exact(r):return all(r.get('evidence',{}).get(k)==a[vk] for k,vk in [('artifact','id'),('sha256','sha256'),('version','version'),('fingerprint','fp')])
    need(all(exact(r) and ((r['verdict']=='PASS' and r['evidence']['kind']=='measured') or (r['rule']=='PCR-06' and r['verdict']=='NEEDS REVIEW' and r['evidence']['kind']=='declared')) for r in rs),'technical failure/stale or unrelated review cannot be waived')
    need(all(r['units']==ids for r in rs if r['rule'] in ('PCR-01','CELR-01')),'technical evidence does not cover every current job')
    auth=next(r for r in rs if r['rule']=='PCR-06');paint={q['id'] for q in d['jobs'] if q['disposition']=='PAINT_CANDIDATE'}
    if auth['verdict']=='NEEDS REVIEW':
        need(auth['units']==[] and set(auth.get('missing',auth.get('missing_units',[])))==paint,'conditional owner hold does not cover exact current paint roster')
    else:
        old=PC.dispatch_scope(m,a,d)
        need((old is None and not paint and auth['units']==ids) or (old is not None and auth['units']==old['evidence'][0]['scope']['jobs']),'recorded conditional owner finding no longer holds current exact signed scope')
    return v

def tool_scope(m,proposal,a,expected):
    A=m.d['artifacts'];s=proposal['scope']
    need(type(s) is dict and (s.get('operation'),s.get('project'),s.get('role'),s.get('stage'))==(AD.OPERATION,m.project,AD.ROLE,AD.STAGE),'foreign exact painter provider/project/stage scope')
    ids=[a['id'],*PC.selected(a)]
    need(sorted(r['id'] for r in s['source_refs'])==sorted(ids),'provider scope must be exactly jobset plus current selected source refs; no guard-only or foreign disclosure')
    tools=G.refs(s['execution_refs'],'current tool scope');allids=live_metadata_closure(m,[*ids,*tools]);current={i:AD.ref(A[i]) for i in allids}
    scope_sha=G.check_scope(s,current)
    for i,r in tools.items():
        e=expected[i];b=A[i]
        need(e['kind']==r['kind'],'tool record not declared in current exact project')
        if e['file'] is not None:
            need(not dependency_refs(b) and e.get('asset') and e['asset']['sha256']==b['sha256'] and m.file(i).resolve()==e['file'].resolve(),'tool is not exact independently pinned supplied record')
        else:need(set(PC.selected(b))==e['inputs'] and set(PC.guarded(b))==e.get('guards',set()) and LN.proven(m,i,e['st']),'tool has foreign/stale producing receipt')
    deps=[r['id'] for r in dependency_refs(a)]
    need(not m.problems([*deps,*tools],PL.POLICY),'upstream independent source/art/tool gates not currently accepted')
    # Independent fixed-command/model/tool readback, no executable invocation.
    v=PE.verify(m,s,proposal['adapter'])
    need(v['scope_sha256']==scope_sha and v['verified'] is True and v['may_launch'] is False and v['provider_invoked'] is False,'provider command/tool metadata is not verified')
    return v

def proposal_from_selection(m,project_path,project_sha,i,selection):
    """Build exact proposed provider scope from named approved tool IDs.

    This is a convenience for the operator; all selected tool and source
    authority is independently checked again by request/submit.
    """
    need(type(selection) is dict and set(selection)=={'tools','jobs','max_ceiling_micro','max_attempts','currency'},'exact job selection, tool IDs and owner cost proposal required')
    _,_,_,a,_,_=exact_jobset(m,project_path,project_sha,i)
    d=RI.metadata(m,a);model=RI.metadata(m,RI.current(m,d['painter_model']['id'],'data'))
    ids=selection['tools'];kinds=('provider-executable','provider-config','provider-command','provider-model')
    need(type(ids) is dict and set(ids)==set(kinds) and len(set(ids.values()))==4,'exact distinct four registered provider tool identities required')
    by={k:RI.current(m,ids[k],k) for k in kinds}
    command=RI.metadata(m,by['provider-command']);p=model['provider']
    need(p in G.PROVIDERS,'unsupported nominated painter provider')
    scope=dict(project=m.project,stage=AD.STAGE,role=AD.ROLE,provider=p,operation=AD.OPERATION,model=model['model'],executable=command['executable'],
        executable_sha256=by['provider-executable']['sha256'],executable_version=model['version'],config_sha256=by['provider-config']['sha256'],
        command_sha256=by['provider-command']['sha256'],auth_channel=G.PROVIDERS[p],source_refs=[AD.ref(m.d['artifacts'][j]) for j in sorted([i,*PC.selected(a)])],
        execution_refs=[AD.ref(by[k]) for k in kinds],environment=G.ENV)
    need(command==PE.expected_command(scope),'nominated exact command does not describe the current painter model/source contract')
    return dict(scope=scope,jobs=selection['jobs'],adapter=model['adapter'],max_ceiling_micro=selection['max_ceiling_micro'],max_attempts=selection['max_attempts'],currency=selection['currency'])

def request(m,project_path,project_sha,i,proposal):
    need(type(proposal) is dict and set(proposal)=={'scope','jobs','adapter','max_ceiling_micro','max_attempts','currency'},'complete explicit proposed owner scope, selected jobs and budget required')
    p,raw,P,a,owner,expected=exact_jobset(m,project_path,project_sha,i)
    live_metadata_closure(m,[i]);d=RI.metadata(m,a);need(d.get('format')==PC.JOB_FORMAT and d.get('version')==PC.RULES,'foreign exact current work order')
    need(d==PC.recipe(PC.numeric_view(d),[PC.pin(m.d['artifacts'][j]) for j in PC.selected(a)],[PC.pin(m.d['artifacts'][j]) for j in PC.guarded(a)]),'current jobset numeric recipe or exact source pins differ')
    v=technical(m,a,d);by={q['id']:q for q in d['jobs']};paint={q['id'] for q in d['jobs'] if q['disposition']=='PAINT_CANDIDATE'}
    for q in d['jobs']:
        if q['id'] not in paint:IO.blank_scope(q)
        else:need(q['state'] in ('visible','partial','occluded'),'unknown or transparent state cannot authorize paint')
    need(paint,'all-transparent work owes no provider dispatch; no owner signature for blank jobs')
    ids=proposal['jobs'];need(type(ids) is list and ids and all(type(j) is str for j in ids) and len(set(ids))==len(ids) and set(ids)<=paint,'requested jobs must be exact current nonblank PAINT_CANDIDATE IDs; unknown, duplicate or transparent jobs refused')
    need(proposal['adapter'] not in ('dry_run','not_enrolled'),'actual exact model adapter required; no dry-run approval promotion')
    model=RI.metadata(m,RI.current(m,d['painter_model']['id'],'data'))
    need(d['painter_model']==PC.pin(m.d['artifacts'][d['painter_model']['id']]) and d['painter_model']['id'] in PC.selected(a),'current selected painter model pin differs')
    s=proposal['scope'];need((model['provider'],model['model'],model['version'],model['adapter'])==(s['provider'],s['model'],s['executable_version'],proposal['adapter']),'requested provider/model/version/adapter differs from current painter model')
    t=tool_scope(m,proposal,a,expected)
    ev=AD.authorization_evidence(jobs=ids,provider=s['provider'],model=s['model'],provider_version=s['executable_version'],adapter=proposal['adapter'],scope_sha256=t['scope_sha256'],max_ceiling_micro=proposal['max_ceiling_micro'],max_attempts=proposal['max_attempts'],currency=proposal['currency'])
    need(p.read_bytes()==raw and m.source_ok() and Manifest(m.path,m.project,trust=m.trust).d==m.d,'source/project/manifest changed during work order')
    return dict(format=RULES,authority='UNSIGNED_MANUAL_OWNER_DECISION_REQUEST_ONLY',project=m.project,project_sha256=project_sha,
                job_set=PC.pin(a),owner={'principal':owner[0],'key_id':owner[1]},source_event=m.d['source']['event'],source_scope_sha256=SG.digest(m.source_scope()),
                exact_provider_scope=copy.deepcopy(s),tool_readback=t,technical_evidence_sha256=SG.digest(v),
                proposal=copy.deepcopy(proposal),units=[{k:by[j][k] for k in ('id','actor','side','part','shot','i','uses','disposition')} for j in sorted(ids)],
                evidence=ev,attempt_ceiling_product_micro=proposal['max_ceiling_micro']*proposal['max_attempts'],separate_signed_provider_budget_required=True,runner_fresh_replay_required=True,provider_invoked=False,release_authorized=False)

def decision_for(req):
    """Unsigned template only. The owner must affirm it explicitly."""
    return dict(approved=True,request_sha256=SG.digest(req),job_set=req['job_set'],scope=req['evidence'][0]['scope'])

def submit(m,project_path,project_sha,i,proposal,expected,decision,owner):
    need(isinstance(owner,SG.Signer),'explicit existing enrolled source owner signer required')
    req=request(m,project_path,project_sha,i,proposal)
    need(req==expected and decision==decision_for(req),'stale/foreign request or missing exact explicit owner decision')
    need((owner.principal,owner.id)==(req['owner']['principal'],req['owner']['key_id']),'signer must be exact current source owner principal and key; no alias or other role')
    p,raw,P,a,_,_=exact_jobset(m,project_path,project_sha,i);snap=copy.deepcopy(m.d);e=req['evidence']
    with m._tx():
        need(m.d==snap and p.read_bytes()==raw and m.source_ok(),'current exact project, manifest or source changed before signing')
        m._record(i,AD.AUTH_GATE,'PASS',e,AD.AUTH_RULES,'manual-source-owner-native-paint-dispatch',owner)
        v=m.verdict(i,AD.AUTH_GATE,AD.AUTH_RULES)
        need(not m._signed(v,'owner',action='verdict',i=i,gate=AD.AUTH_GATE,rule_version=AD.AUTH_RULES,finding='',decision='PASS',evidence=e),'actual owner signature refused')
    return dict(format=RULES,status='SIGNED_OWNER_SCOPE_RECORDED_FRESH_RUNNER_AND_PROVIDER_GUARDS_REQUIRED',artifact=PC.pin(a),scope_sha256=e[0]['scope']['scope_sha256'],owner_event=v['event'],decision_sha256=SG.digest(v),provider_invoked=False,spend_reserved=False,release_authorized=False)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);subs=p.add_subparsers(dest='action',required=True)
    for action in ('prepare','request','decision-template','submit'):
        q=subs.add_parser(action)
        for k in ('project','project-sha256','manifest','manifest-sha256','artifact'):q.add_argument('--'+k,required=True)
        if action in ('prepare','request'):
            name='selection' if action=='prepare' else 'proposal'
            for k in (name,name+'-sha256'):q.add_argument('--'+k,required=True)
        else:
            for k in ('request','request-sha256'):q.add_argument('--'+k,required=True)
            if action=='submit':
                for k in ('decision','decision-sha256','owner-principal','owner-key'):q.add_argument('--'+k,required=True)
    n=p.parse_args(argv)
    try:
        pf,raw=LA.pinned(n.project,n.project_sha256);mp,mraw=LA.pinned(n.manifest,n.manifest_sha256);P,_,out=RUN.load(pf,mp.parent,expected_project_sha=n.project_sha256);need(mp==Path(out)/'manifest.json','current ordinary output manifest required')
        m=Manifest(mp,P['name'],trust=SG.PINNED);need(mp.read_bytes()==mraw,'manifest pin changed')
        if n.action in ('prepare','request'):
            if n.action=='prepare':
                selection=W.exact_json(LA.pinned(n.selection,n.selection_sha256,pf.parent)[1],'exact nominated paint jobs and tool IDs');prop=proposal_from_selection(m,pf,n.project_sha256,n.artifact,selection)
            else:prop=W.exact_json(LA.pinned(n.proposal,n.proposal_sha256,pf.parent)[1],'exact proposed owner scope')
            r=request(m,pf,n.project_sha256,n.artifact,prop)
        else:
            req=W.exact_json(LA.pinned(n.request,n.request_sha256,pf.parent)[1],'exact owner work order');prop=req['proposal']
            if n.action=='decision-template':
                need(req==request(m,pf,n.project_sha256,n.artifact,prop),'stale exact owner work order');r=decision_for(req);r['approved']=False
            else:
                dec=W.exact_json(LA.pinned(n.decision,n.decision_sha256,pf.parent)[1],'explicit owner decision')
                r=submit(m,pf,n.project_sha256,n.artifact,prop,req,dec,SG.Signer(n.owner_key,n.owner_principal))
        print(json.dumps(r,indent=1));return 0
    except (Exception,SystemExit) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:350],provider_invoked=False,release_authorized=False)),file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
