"""Read-only production preflight supplement to manager doctor/status.

This metadata inventory does not run a project, execute a gate, claim a job,
make media, contact a provider, or release anything. It reads the actual policy
and gate route table, hashes checker source and (when explicitly given a project
output) registered file bytes without decoding media. Existing manager doctor
and readiness logic remain the scheduling authority; their journal is replayed
without opening its write lock. Ownership is an exact current lease only when
an independently pinned journal head and current snapshot agree. Never infer
an owner from a stage name, branch, test count, or author statement.

Without an independently pinned required-stage contract, completeness beyond
the declared project/manager roster is UNKNOWN. Legacy unused gates appear in
the global inventory, not as required project failures unless used. Recorded
machine verdicts are historical—even current code/input bindings cannot be
treated as this process's live runner witness. The preflight is ALWAYS
production_blocking and never emits a studio-readiness approval/signature.
"""
import argparse
import hashlib
import inspect
import json
import sys
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'studio'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
import policy as PL,gateset as GS,run as RUN,manager as MG,observer as OB
from manifest import Manifest,gates_for,reviewable,dependency_refs

VERSION='production-preflight-1'
REVIEW={'NEEDS REVIEW','UNSIGNED','BAD SIGNATURE'}
class PreflightError(ValueError):pass

def need(ok,msg):
    if not ok:raise PreflightError(msg)
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=True).encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def digest(o):return sha(canon(o))
def strict(raw):return MG.strict(raw)
def pin(raw,h,label):need(type(raw) is bytes and MG.hash_ok(h) and sha(raw)==h,label+' exact independent byte pin differs');return strict(raw)
def inside(p,r):return p==r or r in p.parents
def read(path):return Path(path).read_bytes()

def route_inventory(policy=None,routes=None,root=ROOT):
    """Exact routing structure. No check is called; no test receipt says PASS."""
    P=PL.POLICY if policy is None else policy;T=GS.ROUTES if routes is None else routes
    root=Path(root).resolve();rows=[];gaps=[];hashes={};closures={};graph={};raw_hash={}
    from studio.code_closure import imports
    def closure_digest(rel):
        # Exactly OB.code_digest's closure algorithm, memoized import graph and
        # raw bytes per file instead of rescanning the same dependency graph
        # once for every one of the many policy gates.
        todo=[(root/rel).resolve()];seen=set()
        while todo:
            q=todo.pop()
            if q in seen or q.suffix!='.py' or not q.is_file():continue
            seen.add(q);need(inside(q,root),'checker closure outside tools')
            if q not in graph:
                raw_hash[q]=sha(q.read_bytes());graph[q]=imports(q,root,OB.SKIP)
            todo.extend(graph[q])
        need(bool(seen),'empty checker closure')
        return OB.digest(sorted([str(q.relative_to(root)),raw_hash[q]] for q in seen))
    def h(rel):
        q=(root/rel).resolve();need(isinstance(rel,str) and not Path(rel).is_absolute() and inside(q,root) and q.is_file(),'missing/foreign route dependency '+str(rel))
        if rel not in hashes:hashes[rel]=sha(q.read_bytes())
        return hashes[rel]
    for kind in sorted(set(P['gates'])|set(P['raw'])):
        gates,bad=gates_for(P,kind)
        if bad:
            gaps.append(dict(kind=kind,gate=None,state='MISSING_REQUIREMENTS',detail=bad[1]));continue
        if kind in P['raw']:
            rows.append(dict(kind=kind,gate=None,state='RAW_NO_GATE',required=False));continue
        for gate,rv in sorted(gates.items()):
            route=T.get(kind,{}).get(gate);role=P.get('human',{}).get(gate)
            row=dict(kind=kind,gate=gate,rule_version=rv,human_role=role,required=True)
            if str(rv).startswith('not-'):
                row.update(state='NOT_BUILT',detail='policy explicitly blocks this required gate',route_present=route is not None)
            elif role:
                row.update(state='HUMAN_APPROVAL' if route is None else 'ROUTE_CONFLICT',detail='signed '+role+' decision required' if route is None else 'human-only gate has machine route')
                if role not in ('owner','reviewer'):row.update(state='ROUTE_CONFLICT',detail='unknown signer role')
            elif route is None:row.update(state='MISSING_ROUTE',detail='policy requires machine gate but runner has no route')
            else:
                try:
                    need(isinstance(route,(tuple,list)) and len(route)==2,'malformed route')
                    fn,files=route;need(callable(fn) and isinstance(files,(tuple,list)) and bool(files),'route needs callable checker and bound code files')
                    inspect.signature(fn).bind(object())
                    source=Path(inspect.getsourcefile(fn) or '').resolve();need(source.is_file() and inside(source,root),'checker callback is outside tools')
                    rel=str(source.relative_to(root));ordered=[dict(path=x,sha256=h(x)) for x in files]
                    # gateset.ident hashes concatenated bytes in actual declared order.
                    tool=gate+'@'+hashlib.sha256(b''.join((root/x).read_bytes() for x in files)).hexdigest()[:12]
                    for x in files:
                        if x not in closures:
                            if (root/x).suffix=='.py':closures[x]=closure_digest(x)
                            else:closures[x]=OB.dependency_fingerprint(root/x,root=root)
                    row.update(state='CONNECTED',callback=rel+':'+getattr(fn,'__qualname__',getattr(fn,'__name__','?')),
                               callback_source_sha256=h(rel),tool=tool,files=ordered,checker_closure_sha256={x:closures[x] for x in files if isinstance(closures[x],str)},
                               static_dependency_fingerprints={x:closures[x] for x in files if not isinstance(closures[x],str)},
                               detail='callable route + current source hashes; not executed')
                except (ValueError,TypeError,AttributeError,OSError,RuntimeError,SyntaxError) as e:row.update(state='INVALID_ROUTE',detail=str(e)[:250])
            rows.append(row)
            if row['state'] not in ('CONNECTED','HUMAN_APPROVAL'):gaps.append({k:row[k] for k in ('kind','gate','state','detail')})
    for kind,G in sorted(T.items()):
        for gate in sorted(G):
            if kind in P.get('raw',[]) or gate not in P.get('gates',{}).get(kind,{}):
                gaps.append(dict(kind=kind,gate=gate,state='ORPHAN_ROUTE',detail='runtime route has no applicable policy requirement'))
    return dict(policy_sha256=digest(P),routes_sha256=digest(rows),rows=rows,gaps=gaps,
                counts=count(rows,'state'),scope='actual policy + route callback/file hashes; no gate executed')

def count(rows,key):
    return {v:sum(r.get(key)==v for r in rows) for v in sorted({r.get(key) for r in rows if r.get(key) is not None})}

def source_outputs(st,home,policy,root=ROOT):
    """Mirror actual runner's source/given ID convention, without registration."""
    out=[]
    if 'files' not in st:return [dict(id=o['id'],kind=o['kind'],path=o['path']) for o in st['makes']]
    k=st.get('kind','code')
    for f in st['files']:
        p=(root/f).resolve()
        if k in policy.get('given',[]):ident=f'{k}:{p.stem}';kind=k
        else:
            ident='src:'+__import__('os').path.relpath(p,root if inside(p,root) else home)
            kind=k if k in ('panel','data','report') else 'code' if p.suffix=='.py' else 'data'
        out.append(dict(id=ident,kind=kind,path=str(p),source=True))
    return out

def contract_rows(raw,pin_sha,project_sha,name):
    c=pin(raw,pin_sha,'production contract')
    MG.exact_fields(c,'format project project_sha256 required_stages','production contract')
    need(c['format']=='production-readiness-contract-1' and c['project']==name and c['project_sha256']==project_sha,'contract is not bound to exact current project')
    need(type(c['required_stages']) is list and c['required_stages'],'explicit nonempty required stage inventory missing')
    result={}
    for r in c['required_stages']:
        MG.exact_fields(r,'id department outputs needs','required stage')
        need(isinstance(r['id'],str) and r['id'] and r['id'] not in result and isinstance(r['department'],str) and r['department'],'invalid/duplicate required stage')
        need(type(r['outputs']) is dict and bool(r['outputs']) and all(isinstance(i,str) and i and isinstance(k,str) and k for i,k in r['outputs'].items()),'required outputs id/kind roster required')
        need(type(r['needs']) is list and len(set(r['needs']))==len(r['needs']) and all(isinstance(x,str) and x for x in r['needs']),'duplicate/invalid contract predecessors')
        result[r['id']]=r
    need(all(set(r['needs'])<=set(result) and r['id'] not in r['needs'] for r in result.values()),'contract dependency missing or self-loop')
    active=set();done=set()
    def visit(i):
        need(i not in active,'required stage contract dependency cycle')
        if i in done:return
        active.add(i)
        for p in result[i]['needs']:visit(p)
        active.remove(i);done.add(i)
    for i in result:visit(i)
    return result

def safe_artifact(m,i,declared,home,out,seen=None):
    """Narrow read scope before current-byte verification. Do not follow arbitrary
    record paths outside the actual project/output/tool source scope."""
    seen=set() if seen is None else seen
    if i in seen:return
    seen.add(i);a=m.d['artifacts'].get(i)
    if a is None:return
    p=m.file(i);q=p.resolve()
    need(not p.is_symlink(),'registered artifact path is symlink')
    need(inside(q,out) or q in declared or inside(q,ROOT) and a['kind']=='code' and q.suffix=='.py','registered artifact outside declared source/output or code scope: '+i)
    for x in dependency_refs(a):safe_artifact(m,x['id'],declared,home,out,seen)

def current_record(m,i,o,route_by,policy,declared,home,out,stage_id):
    a=m.d['artifacts'].get(i)
    if a is None:return dict(state='NOT_REGISTERED',artifact=i,kind=o['kind'],gates=[],problems=[])
    row=dict(state='BLOCKED',artifact=i,kind=o['kind'],registered_kind=a['kind'],version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],draft=a.get('draft'),gates=[],problems=[])
    if a['kind']!=o['kind']:
        row['problems'].append(dict(code='WRONG KIND',artifact=i,detail='registered output differs from declared kind'));return row
    try:
        if o.get('source'):need(m.file(i).resolve()==Path(o['path']).resolve(),'registered source is not exact declared path')
        else:
            pp=Path(a['path']).parts;want=Path(o['path']).parts
            need(pp[:2]==('.store',stage_id) and len(pp)>=4 and pp[3:]==want,'output is not the runner-owned exact stage/version/path')
        safe_artifact(m,i,declared,home,out);MG.read_tree(m,[i]);P=m.problems([i],policy)
    except (ValueError,TypeError,KeyError,OSError) as e:
        row['problems'].append(dict(code='STALE_OR_UNSAFE',artifact=i,detail=str(e)));return row
    row['problems']=P
    for g,rv in gates_for(policy,a['kind'])[0].items():
        route=route_by.get((a['kind'],g),{});gate=dict(gate=g,rule_version=rv,route_state=route.get('state','MISSING_ROUTE'))
        v=m.verdict(i,g,rv);issues=[x for x in P if x.get('artifact')==i and x.get('gate')==g]
        gate['recorded_verdict']=v['verdict'] if v else None
        if route.get('state') not in ('CONNECTED','HUMAN_APPROVAL'):gate.update(state='BLOCKED_ROUTE')
        elif issues:
            can_review=not (v and v['verdict']=='NEEDS REVIEW' and any(not reviewable(x) for x in m.findings(i,g,rule_version=rv)))
            gate.update(state='PENDING_REVIEW' if can_review and all(x['code'] in REVIEW or (x['code']=='NO VERDICT' and route['state']=='HUMAN_APPROVAL') for x in issues) else 'BLOCKED',issues=issues)
        elif route['state']=='HUMAN_APPROVAL':
            gate.update(state='SIGNED_CURRENT_ON_RECORD' if v else 'PENDING_REVIEW')
        elif not v:gate.update(state='NOT_RUN')
        else:
            e=v.get('evidence') or [];expected=route.get('checker_closure_sha256',{})
            good=v.get('tool')==route.get('tool') and bool(e)
            for finding in e:
                ev=finding.get('evidence') if isinstance(finding,dict) else None
                good=good and isinstance(ev,dict) and all(ev.get(k)==want for k,want in [('artifact',i),('version',a['version']),('fingerprint',a['fp']),('sha256',a['sha256'])]) and ev.get('checker') in expected and ev.get('checker_sha256')==expected.get(ev.get('checker'))
            if not good:gate.update(state='STALE_OR_UNBOUND_RECORD',detail='record tool/evidence does not bind current route and exact artifact')
            else:gate.update(state='CURRENT_RECORD_UNWITNESSED',detail='not a live gate run; release still requires runner witness')
        row['gates'].append(gate)
    states={g['state'] for g in row['gates']}
    hard=[x for x in P if not (x['code'] in REVIEW or (x['code']=='NO VERDICT' and policy.get('human',{}).get(x.get('gate'))))]
    if hard or states&{'BLOCKED','BLOCKED_ROUTE','STALE_OR_UNBOUND_RECORD'}:row['state']='BLOCKED'
    elif P or 'PENDING_REVIEW' in states:row['state']='PENDING_REVIEW'
    elif 'NOT_RUN' in states:row['state']='NOT_RUN'
    elif 'CURRENT_RECORD_UNWITNESSED' in states:row['state']='CURRENT_RECORD_UNWITNESSED'
    else:row['state']='CURRENT_RECORD'
    return row

def project_preflight(project,out=None,*,contract_bytes=None,contract_sha256=None,journal=None,journal_head=None,now_ns=None):
    """Read-only actual current runner project/manifest + optional manager claims.
    A pinned contract describes required stage/output inventory, not approval."""
    policy=PL.POLICY;routes=GS.ROUTES;inventory=route_inventory(policy,routes)
    route_by={(r['kind'],r['gate']):r for r in inventory['rows']}
    project=Path(project).resolve();raw=read(project);project_sha=sha(raw);strict(raw)
    try:P,home,out=RUN.load(project,out)
    except RUN.Invalid as e:return dict(format=VERSION,production_blocking=True,release_ready=False,status='INVALID_PROJECT',invalid=e.args[0],routing=inventory)
    required=contract_rows(contract_bytes,contract_sha256,project_sha,P['name']) if contract_bytes is not None or contract_sha256 is not None else {}
    mpath=out/'manifest.json';m=None;mraw=None
    if mpath.is_file():
        need(not mpath.is_symlink(),'manifest path is symlink');mraw=read(mpath);strict(mraw);m=Manifest(mpath,project=P['name']);need(m.d==strict(mraw),'manifest changed during initial read');need(m.d.get('project')==P['name'],'manifest is for another project')
    declared={Path(o['path']).resolve() for st in P['stages'] for o in source_outputs(st,home,policy) if o.get('source')}
    for k in ('plan','coverage'):
        if isinstance(P.get(k),str):declared.add((ROOT/P[k]).resolve())
    now=time.time_ns() if now_ns is None else now_ns;need(type(now) is int and now>=0,'trusted integer current time required')
    q=None;manager=None;manager_info=dict(state='ABSENT',authority='no declared current stage ownership')
    jraw=None
    if journal is not None:
        jp=Path(journal).resolve();need(jp.parent==out.resolve() and jp.is_file(),'manager journal must be actual file beside manifest')
        jraw=read(jp);q=MG.replay(strict(jraw));need(q['plan']['project']==P['name'],'manager journal project differs')
        if journal_head is not None:need(journal_head==q['head'],'independent manager head pin differs')
        manager=MG.Manager(jp,mpath,policy,clock=lambda:now,trusted_head=journal_head)
        manager_info=dict(state='HEAD_PINNED' if journal_head is not None else 'UNPINNED',head=q['head'],sha256=sha(jraw),doctor=manager.doctor_plan(q,routes),
                          declared_required_stages=q['plan']['required_stages'],authority='current lease only if independent head pin + matching project/snapshot; not proof worker process alive')
    rows=[];known={st['id']:st for st in P['stages']};contract_ok=bool(required)
    required_ids=set(required)|set(q['plan']['required_stages'] if q else ())
    for sid in sorted(required_ids-set(known)):
        rows.append(dict(stage=sid,department=required.get(sid,{}).get('department'),required=True,structural='MISSING_STAGE',execution='BLOCKED',ownership=dict(state='UNASSIGNED'),problems=['required stage not declared in runner project'],outputs=[]))
    for st in P['stages']:
        sid=st['id'];outputs=source_outputs(st,home,policy);dep=st.get('department')
        issues=[];gaps=[];req=required.get(sid)
        expected={o['id']:o['kind'] for o in outputs}
        if req and (req['outputs']!=expected or req['needs']!=st.get('needs',[]) or req['department']!=dep):
            issues.append('required-stage contract department/outputs/predecessors differ from executable project')
        for o in outputs:
            gaps+=[dict(artifact=o['id'],kind=o['kind'],gate=x['gate'],state=x['state'],detail=x['detail']) for x in inventory['gaps'] if x['kind']==o['kind']]
        artifact_records=[current_record(m,o['id'],o,route_by,policy,declared,home,out,sid) if m else dict(artifact=o['id'],kind=o['kind'],state='NOT_REGISTERED',gates=[],problems=[]) for o in outputs]
        # Actual stage output path/file kind and stage ID must match manager
        # configuration; declared capability is not executable performance.
        own=dict(state='UNASSIGNED',worker=None,detail='no verified current claim')
        managed=None
        if q is not None and sid in q['jobs']:
            S,row=q['jobs'][sid];managed=dict(department=row['department'],eligible_declared_workers=manager.capability(q,sid))
            requirements=dict(department=row['department'],capabilities=row['capabilities'],resources=dict(S.resources),quote_micro=row['quote_micro'])
            expected_definition=MG.digest(dict(project=P['name'],stage=st,requirements=requirements))
            manager_actual=(S.definition_sha256==expected_definition and S.max_attempts==1+st.get('retries',1) and S.timeout==st.get('timeout',3600) and row['output_kinds']==expected and {x.id:x.path for x in S.outputs}=={o['id']:o['path'] for o in outputs} and set(S.needs)=={n for n in st.get('needs',[]) if 'run' in known[n]} and S.diagnostic==bool(st.get('diagnostic')) and (dep is None or row['department']==dep))
            if not manager_actual:issues.append('manager job output/department/dependency/mode differs from runner stage')
            if not managed['eligible_declared_workers']:issues.append('no declared authorized no-paid worker capability')
            latest=q['claims'].get(q['latest'].get(sid))
            if latest:
                own=dict(state='RECORDED_UNVERIFIED',worker=latest['worker'],claim_id=latest['claim_id'],expires_ns=latest['expires_ns'],detail='historical journal claim, not a confirmed current lease')
            if m and manager_actual:
                try:
                    # Do not let manager inspection traverse unscoped paths.
                    candidates=set(row['inputs'])|set(expected)
                    if latest:candidates.update(x['id'] for x in latest['snapshot']['refs'])
                    for n in q['closure'].get(sid,()):
                        rec=q['receipts'].get(n)
                        if rec:candidates.update(x.id for x in (*rec.outputs,*rec.snapshot.refs))
                    for x in candidates:safe_artifact(m,x,declared,home,out)
                    state,reasons=manager.readiness(m,q,sid);managed.update(state=state,reasons=reasons)
                    if latest and journal_head is not None and state=='CLAIMED':own.update(state='CURRENT_PINNED_LEASE',detail='current matching lease/snapshot; process liveness not established')
                    elif latest and state=='RECOVERY_REQUIRED':own.update(state='RECONCILE_REQUIRED',detail='expired or changed lease; no reassignment authority')
                    elif latest and latest['status']!='CLAIMED':own.update(state='HISTORICAL_SETTLED',detail='last claim settled, not current ownership')
                except (ValueError,TypeError,KeyError,OSError) as e:managed.update(state='BLOCKED',reasons=[str(e)])
        elif q is not None and 'run' in st and sid in required_ids:issues.append('required runner stage has no manager job/owner assignment')
        if 'files' in st and any(not Path(o['path']).is_file() for o in outputs):issues.append('declared source file missing')
        if 'run' in st:
            scripts=[]
            for arg in st['run'][1:]:
                if arg.endswith('.py') and '{out}' not in arg and '{stage}' not in arg:
                    path=(ROOT/st.get('cwd','.')/arg.replace('{root}',str(ROOT))).resolve()
                    scripts.append(path)
            if not scripts or any(not p.is_file() or not (inside(p,ROOT) or inside(p,home)) for p in scripts):
                issues.append('no current pinned executable Python script declared; runner command needs production wiring')
        states={x['state'] for x in artifact_records}
        if issues or gaps:structural='BLOCKED_ROUTE_OR_SCOPE'
        else:structural='CONNECTED' if 'run' in st else 'SOURCE_DECLARED'
        if issues or gaps or 'BLOCKED' in states or (managed and managed.get('state') in ('BLOCKED','FAILED','STALE','RECOVERY_REQUIRED')):execution='BLOCKED'
        elif 'PENDING_REVIEW' in states or (managed and managed.get('state')=='REVIEW'):execution='PENDING_REVIEW'
        elif own['state']=='CURRENT_PINNED_LEASE':execution='IN_PROGRESS'
        elif 'NOT_REGISTERED' in states or 'NOT_RUN' in states:execution='NOT_RUN'
        elif 'CURRENT_RECORD_UNWITNESSED' in states:execution='CURRENT_RECORD_UNWITNESSED'
        else:execution='CURRENT_RECORD'
        if bool(st.get('diagnostic')) and execution=='CURRENT_RECORD':execution='DIAGNOSTIC_ONLY'
        rows.append(dict(stage=sid,department=dep,required=sid in required_ids,structural=structural,execution=execution,diagnostic=bool(st.get('diagnostic')),ownership=own,
                         needs=list(st.get('needs',[])),outputs=artifact_records,gate_gaps=gaps,problems=issues,manager=managed))
    # Current report is historical metadata only, never a live witness.
    report_path=out/'gate-report.json';historical=None
    if report_path.is_file():
        raw_report=read(report_path);H=strict(raw_report);exact=bool(m and H.get('project')==P['name'] and H.get('manifest_rev')==m.d.get('rev'))
        historical=dict(sha256=sha(raw_report),run_id=H.get('runId'),manifest_rev=H.get('manifest_rev'),matches_manifest_revision=exact,release=H.get('release'),authority='historical report only; not this process witness')
        if exact:
            stage_reports={x['stage']:x for x in H.get('stages',[]) if isinstance(x,dict) and 'stage' in x}
            for row in rows:
                old=stage_reports.get(row['stage'])
                if old:
                    row['historical_run']=dict(state=old.get('state'),why=old.get('why'),draft=old.get('draft'),attempts=old.get('attempts'))
                    if old.get('state') in ('BLOCKED','FAILED'):row['execution']='BLOCKED'
    if m is not None:need(read(mpath)==mraw,'manifest changed during preflight; rerun')
    if q is not None:need(read(jp)==jraw,'manager journal changed during preflight; rerun')
    need(read(project)==raw,'project changed during preflight; rerun')
    # No required profile means we cannot know what departments/outputs are
    # missing just by looking at a project that can omit them.
    required_rows=[r for r in rows if r['required']]
    structural_complete=bool(contract_ok and required_rows and all(r['structural'] in ('CONNECTED','SOURCE_DECLARED') for r in required_rows))
    declared_ids={o['id'] for st in P['stages'] for o in source_outputs(st,home,policy)}
    extras=[dict(id=i,kind=a['kind'],version=a['version']) for i,a in sorted(m.d['artifacts'].items()) if i not in declared_ids and not i.startswith('src:')] if m else []
    auth=m.source_ok() if m else False
    human_pending=[dict(stage=row['stage'],artifact=o['artifact'],gate=g['gate'],role=policy['human'][g['gate']]) for row in rows for o in row['outputs'] for g in o['gates'] if g['gate'] in policy.get('human',{}) and g['state']=='PENDING_REVIEW']
    if not auth:human_pending.append(dict(stage=None,artifact='source',gate='source-release',role='owner'))
    return dict(format=VERSION,project=P['name'],project_sha256=project_sha,manifest_sha256=sha(mraw) if mraw else None,manifest_revision=m.d.get('rev') if m else None,
                production_blocking=True,release_ready=False,status='BLOCKED' if any(r['execution']=='BLOCKED' for r in rows) else 'NEEDS REVIEW',
                scope_complete_known=contract_ok,contract_sha256=contract_sha256 if contract_ok else None,required_structural_complete=structural_complete,
                scope_note='exact independently pinned required inventory' if contract_ok else 'required completeness UNKNOWN beyond declared project/manager roster',
                stage_counts=count(rows,'execution'),structural_counts=count(rows,'structural'),ownership_counts=count([r['ownership'] for r in rows],'state'),
                stages=rows,routing=inventory,manager=manager_info,historical_run=historical,
                source_release_permission=auth,pending_human_decisions=human_pending,extra_registered_artifacts=extras,authority='read-only; no runner gate re-execution, provider invocation, approval or release')

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--project',type=Path);p.add_argument('--out',type=Path)
    p.add_argument('--contract',type=Path);p.add_argument('--contract-sha256');p.add_argument('--manager-journal',type=Path);p.add_argument('--manager-head')
    a=p.parse_args(argv)
    try:
        if a.project is None:
            need(not any((a.out,a.contract,a.contract_sha256,a.manager_journal,a.manager_head)),'project required for project evidence')
            result=dict(format=VERSION,production_blocking=True,release_ready=False,status='ROUTE_INVENTORY_ONLY',routing=route_inventory())
        else:result=project_preflight(a.project,a.out,contract_bytes=read(a.contract) if a.contract else None,contract_sha256=a.contract_sha256,journal=a.manager_journal,journal_head=a.manager_head)
        sys.stdout.buffer.write(canon(result)+b'\n')
        return 2 if result['status']=='INVALID_PROJECT' else 1 if result['status']=='BLOCKED' else 3
    except (ValueError,TypeError,KeyError,OSError,SystemExit) as e:print('BLOCKED: '+str(e),file=sys.stderr);return 2
if __name__=='__main__':raise SystemExit(main())
