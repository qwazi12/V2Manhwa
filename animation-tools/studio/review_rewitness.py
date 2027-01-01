"""Reconcile a late human review without executing the published worker.
The journal is coordination only. Exact live gate witnesses are process-local;
on restart re-run this read-only metadata gate path, never an output worker.
"""
import json
from pathlib import Path
import manager as M
import gateset as GS,policy as PL,lineage as LN,run as RUN
from manifest import gates_for
FORMAT='metadata-review-rewitness-1'
# Deliberately narrow. Other kinds, media gates, external/provider processes
# and visual/voice generation are not admitted. Existing original PCM header
# verification remains the existing source gate, not a codec or synthesis.
TARGET={'narration','metric-layout'}
SAFE={'code','data','report','panel','narration-source-audio','narration','story-source','story-reading','plan-2','chapter-source-record','original-story-source-record','metric-layout'}
need=M.need
def topological(m,ids):
    A=m.d['artifacts'];seen=set();out=[]
    def go(i):
        if i in seen:return
        seen.add(i)
        for p in M.dependency_refs(A[i]):go(p['id'])
        out.append(i)
    for i in ids:go(i)
    return out
def desk_definition(P,project_path,project_sha,sid,req,pins):
    if pins is None:return M.digest(dict(project=P['name'],stage=next(z for z in P['stages'] if z['id']==sid),requirements=req))
    from studio import production_desk as PD
    M.exact_fields(pins,'scope_path scope_sha256 config_path config_sha256','desk re-witness context')
    for role in ('scope','config'):
        p=Path(pins[role+'_path']);need(p.is_absolute() and p.resolve()==p and p.is_file() and not p.is_symlink(),'unsafe exact desk '+role+' path')
    project_raw=Path(project_path).read_bytes();need(M.AC.sha(project_raw)==project_sha,'desk project changed')
    scope_raw,_=PD.strict_pin(pins['scope_path'],pins['scope_sha256'])
    conf_raw,conf=PD.strict_pin(pins['config_path'],pins['config_sha256'])
    scope=PD.PC.scope_data(scope_raw,pins['scope_sha256'],project_raw,P)
    source_stages=scope['bindings'].get('source')
    need(isinstance(source_stages,list) and len(source_stages)==1,'exact independently declared desk source stage required')
    source=[z for z in P['stages'] if z['id']==source_stages[0] and 'files' in z and z.get('kind')=='data']
    need(len(source)==1 and sum(v.get('sha256')==scope['source_sha256'] for v in source[0].get('assets',{}).values())==1,'desk source scope differs from current project declaration')
    actual,meta=PD.configuration(P,pins['scope_sha256'],project_raw,conf)
    need(actual.get(sid)==req and meta[sid]['quote_micro']==0 and meta[sid]['credits_units']==0,'desk stage requirement/credit mismatch')
    raw=M.digest(dict(project=P['name'],stage=next(z for z in P['stages'] if z['id']==sid),requirements=req))
    return M.digest([raw,pins['config_sha256'],pins['scope_sha256']])
def exact(m,q,sid,r,project_path,project_sha,policy,desk=None):
    need(M.hash_ok(project_sha) and M.digest(policy)==M.digest(PL.POLICY)==q['plan']['policy_sha256'],'current exact shipped policy/project pin required')
    p=Path(project_path);need(p.is_absolute() and p.resolve()==p and p.is_file() and not p.is_symlink() and M.AC.sha(p.read_bytes())==project_sha,'changed or unsafe exact project file')
    try:P,home,out=RUN.load(p,m.root,expected_project_sha=project_sha)
    except RUN.Invalid as e:raise M.ManagerError('current project refused by ordinary runner: '+str(e)) from e
    need(P['name']==m.project==q['plan']['project'] and Path(out).resolve()==m.root.resolve(),'foreign project or output')
    hits=[z for z in P['stages'] if z['id']==sid];need(len(hits)==1,'exact original stage absent')
    z=hits[0];s,row=q['jobs'][sid]
    req=dict(department=row['department'],capabilities=row['capabilities'],resources=dict(s.resources),quote_micro=row['quote_micro'])
    need(s.definition_sha256==desk_definition(P,p,project_sha,sid,req,desk) and not s.diagnostic and not z.get('diagnostic') and row['quote_micro']==0,'wrong stage definition or draft/paid stage')
    need([(o.id,o.path) for o in s.outputs]==[(o['id'],o['path']) for o in z['makes']] and set(row['output_kinds'].values())<=TARGET,'not an eligible metadata review stage')
    need(not RUN.media_stage(z),'no media stage re-witness')
    tree=M.read_tree(m,[x.id for x in r.outputs]+[x.id for x in r.snapshot.refs])
    need(all(tree.get(x.id)==x for x in (*r.outputs,*r.snapshot.refs)),'receipt or ancestors stale')
    A=m.d['artifacts'];need(all(A[i]['kind'] in SAFE and not A[i].get('draft') for i in tree),'unsafe/media/draft ancestor cannot be re-witnessed')
    need(all(A[x.id]['kind']==row['output_kinds'][x.id] for x in r.outputs),'wrong registered output kind')
    need(m.source_ok(),'current signed exact source permission absent')
    # Actual ordinary runner lineage, not a caller boolean or a newly
    # generated receipt. The exact published byte/runner/checker receipt
    # and full selected/guard project role roster must still agree.
    _,_,_,expected,loose=LN.required(p,m.root)
    relevant={expected[i]['stage'] for i in tree if i in expected}
    need(not any(stage in relevant for stage,v,why in loose),'unresolved hidden stage input in lineage')
    for i in tree:
        a=A[i];e=expected.get(i)
        need(e is not None and e['kind']==a['kind'],'foreign or unregistered project role '+i)
        if e['file'] is not None:
            need(m.file(i).resolve()==e['file'].resolve(),'source file path differs '+i)
            need(e.get('asset') or e['kind']=='code','noncode source must have exact project byte pin '+i)
            if e.get('asset'):need(e['asset']['sha256']==a['sha256'],'source byte pin differs '+i)
        else:
            need({v['id'] for v in a['parents']}==e['inputs'] and {v['id'] for v in a.get('guard_parents',[])}==e.get('guards',set()),'selected/guard project roles changed '+i)
            need(LN.proven(m,i,e['st']) and a['note'].endswith('key '+LN.key_of(e['st'],a)),'original immutable runner publication lineage cannot be verified '+i)
    return P,tree,z
def witnesses(m,r,tree,policy):
    A=m.d['artifacts'];human=policy['human'];roles=json.loads((m.trust/'roles.json').read_text())
    rows=[];reviews=[]
    for i in sorted(tree):
        a=A[i]
        for g,rv in sorted(gates_for(policy,a['kind'])[0].items()):
            v=m.verdict(i,g,rv);need(v is not None,'missing exact gate verdict '+i+'/'+g)
            need(v['verdict']=='PASS','only exact positive gate evidence eligible for this narrow re-witness '+i+'/'+g)
            if g in human:
                need(m._signed(v,human[g],action='verdict',i=i,gate=g,rule_version=rv,finding='',decision='PASS',evidence=v['evidence'])=='','invalid current human signature')
                if human[g]=='reviewer':
                    need(roles.get(v.get('by'))=='reviewer','owner cannot substitute independent reviewer')
                    if i in {x.id for x in r.outputs}:reviews.append(dict(artifact=i,gate=g,event=v['event'],sha256=M.digest(v)))
            else:
                need(GS.witness_rows(m,i,a['version'],a['fp'],g,rv) is not None,'missing same-process exact recomputed machine witness '+i+'/'+g)
            rows.append(dict(artifact=i,gate=g,rule_version=rv,verdict_sha256=M.digest(v)))
    need(reviews,'no separately signed independent reviewer decision on this output')
    need(not m.problems([x.id for x in r.outputs],policy) and not m.unwitnessed([x.id for x in r.outputs],policy,GS.witness(m)),'current live source/ancestor gates still blocked')
    return rows,reviews
def derive(m,q,sid,r,project_path,project_sha,policy,*,recompute,desk=None):
    P,tree,z=exact(m,q,sid,r,project_path,project_sha,policy,desk)
    if recompute:
        from finish import sound_worker as SW
        # Gates use only exact registered original input bytes under the
        # explicit no-codec scope; no registered worker, rerun, output or media.
        with SW.ST.no_codec_scope():
            for i in topological(m,[*tree]):
                a=m.d['artifacts'][i]
                if a['kind'] not in policy['raw']:
                    GS.run_gates(m,i,policy,GS.Ctx(RUN.R,P,m.file(i),None,m,i))
        m._load()
        P,tree,z=exact(m,q,sid,r,project_path,project_sha,policy,desk)
    rows,reviews=witnesses(m,r,tree,policy)
    return dict(format=FORMAT,stage=sid,project_path=str(project_path),project_sha256=project_sha,prior_receipt_sha256=M.digest(r.record()),outputs=[M.asdict(x) for x in r.outputs],source_sha256=M.digest(m.d['source']),gates=rows,reviewers=reviews,**({'desk':dict(desk)} if desk is not None else {}))
_LIVE={}
def remember(m,proof):
    if len(_LIVE)>=128:_LIVE.pop(next(iter(_LIVE)))
    _LIVE[(str(m.path.resolve()),proof['stage'])]=M.digest(proof)
def live(m,q,sid,proof,policy):
    try:
        orig=M.D.Receipt.from_dict(q['claims'][q['latest'][sid]]['settlement']['receipt'])
        # Never trust a restored journal as machine evidence. The exact
        # proof must have been derived in this process, then every current
        # selected/guard byte, source grant and gate row is checked again.
        need(_LIVE.get((str(m.path.resolve()),sid))==M.digest(proof),'no same-process re-witness')
        path=Path(proof['project_path']);need(path.resolve()==path and M.AC.sha(path.read_bytes())==proof['project_sha256'],'project changed')
        need(M.digest(policy)==q['plan']['policy_sha256']==M.digest(PL.POLICY) and m.source_ok() and M.digest(m.d['source'])==proof['source_sha256'],'source or policy changed')
        tree=M.read_tree(m,[x.id for x in (*orig.outputs,*orig.snapshot.refs)])
        need(all(tree.get(x.id)==x for x in (*orig.outputs,*orig.snapshot.refs)),'stale receipt')
        P,_,_=RUN.load(path,m.root,expected_project_sha=proof['project_sha256']);stage,row=q['jobs'][sid];req=dict(department=row['department'],capabilities=row['capabilities'],resources=dict(stage.resources),quote_micro=row['quote_micro']);need(stage.definition_sha256==desk_definition(P,path,proof['project_sha256'],sid,req,proof.get('desk')),'desk configuration or stage identity changed');by={o['id']:z for z in P['stages'] for o in z.get('makes',[])}
        for i in tree:
            if i in by:need(LN.proven(m,i,by[i]) and m.d['artifacts'][i]['note'].endswith('key '+LN.key_of(by[i],m.d['artifacts'][i])),'lineage changed')
        rows,reviews=witnesses(m,orig,tree,policy)
        return rows==proof['gates'] and reviews==proof['reviewers'] and proof['prior_receipt_sha256']==M.digest(orig.record()) and proof['outputs']==[M.asdict(x) for x in orig.outputs]
    except (Exception,SystemExit):return False
