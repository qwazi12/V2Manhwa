"""Global current environment artwork partition and cost claim identities.
Same exact source content/view is reusable across registration aliases,
delivery-rate uses, job-set partitions and model/budget changes. No provider
calls or authorization; only current exact metadata and durable journal claims.
"""
from pathlib import Path
import os
from world import environment_art_jobs as EJ,environment_art_dispatch as ED
from assets import design_dispatch as DD
from finish import art_dispatch as AD,production_cels as PC
from motion import worker as W
FORMAT='environment-art-work-claims-1';AUTHORITY='ENVIRONMENT_CANDIDATE_WORK_ORDER_ONLY'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def work_shape(work):
    need(type(work) is dict and work.get('format')==EJ.FORMAT and work.get('jobs_sha256')==W.sha(W.canon({k:v for k,v in work.items() if k!='jobs_sha256'})),'changed exact environment work order')
    rows=work['jobs'];by={j['id']:j for j in rows};need(rows and len(by)==len(rows),'duplicate/empty source work job roster')
    for id,j in by.items():
        need(id==W.sha(W.canon({k:v for k,v in j.items() if k!='id'})) and j['scope_sha256']==W.sha(W.canon(j['scope'])),'changed environment native source work job/geometry')
    return by
def source_view(scope):
    need(type(scope) is dict and scope.get('role') in ('background','prop') and scope.get('source_refs'),'invalid exact environment source view')
    # Stable content identity, not registration alias/version/fingerprint or
    # delivery rate. An unchanged old source restored under a new registration
    # must not authorize a second charge for the exact same artwork.
    refs=scope['source_refs'];need(type(refs) is list and all(type(r) is dict and r.get('kind') in ('data','panel','character-sheet','asset-catalog','story-source') and W.ishex(r.get('sha256')) for r in refs),'invalid exact independent source content pins')
    normalized={**scope,'source_refs':[dict(kind=k,sha256=h) for k,h in sorted({(r['kind'],r['sha256']) for r in refs})]}
    return W.sha(W.canon(dict(format=FORMAT,scope=normalized)))
def rows(work,jobs):
    by=work_shape(work);out=[]
    need(type(jobs) is list and jobs and len({j['id'] for j in jobs})==len(jobs),'duplicate/empty environment dispatch job subset')
    for j in jobs:
        k=j['work_job'];need(k in by,'foreign source work job')
        z=by[k];need(j['id']==AD.digest({n:v for n,v in j.items() if n!='id'}) and j.get('environment_art') is True and j['guide']==z['scope'] and j['uses']==z['uses'] and j['requirements_sha256']==z['scope_sha256'],'candidate job differs from exact independent source work')
        out.append(dict(job=j['id'],work_job=k,source_view_sha256=source_view(z['scope'])))
    out.sort(key=lambda x:x['job'])
    need(len({x['source_view_sha256'] for x in out})==len(out),'duplicate same-source artwork job in partition')
    return out
def shape(claims,jobs):
    need(type(claims) is dict and set(claims)=={'format','work_order','rows'} and claims['format']==FORMAT,'invalid environment art work claim envelope')
    p=claims['work_order'];need(type(p) is dict and set(p)=={'id','kind','version','fp','sha256'} and p['kind']==EJ.KIND and AD.ident(p['id']) and AD.whole(p['version'],1) and W.ishex(p['fp']) and W.ishex(p['sha256']),'invalid exact current environment work order pin')
    rs=claims['rows'];need(type(rs) is list and rs and all(type(r) is dict and set(r)=={'job','work_job','source_view_sha256'} and all(W.ishex(r[k]) for k in r) for r in rs),'invalid environment source-view claims')
    need([r['job'] for r in rs]==sorted(jobs) and len({r['job'] for r in rs})==len(rs) and len({r['source_view_sha256'] for r in rs})==len(rs),'environment work claims do not cover exact unique authorized jobs')
    return claims
def current_json(m,i):
    a=m.d['artifacts'][i];p=Path(os.path.abspath(m.root.resolve()/a['path']))
    from manifest import record_fingerprint
    need(record_fingerprint(a)==a['fp'] and p.is_file() and not p.is_symlink() and p.resolve()==p and p.is_relative_to(m.root.resolve()) and p.stat().st_size<=64*1024*1024,'missing/current environment metadata file identity or resource bound')
    raw=p.read_bytes();need(len(raw)<=64*1024*1024 and W.sha(raw)==a['sha256'],'current environment metadata bytes changed')
    return W.exact_json(raw,'current environment partition')
def exact_set(m,id):
    a=m.d['artifacts'][id];need(a['kind']==DD.JOB_KIND and not a.get('draft'),'wrong exact non-draft environment dispatch partition')
    ws=[r for r in a['parents'] if m.d['artifacts'][r['id']]['kind']==EJ.KIND]
    need(len(ws)==1,'exact one selected environment work source required')
    w=ws[0];wa=m.d['artifacts'][w['id']]
    need(all(w[k]==wa[k] for k in ('id','version','fp','sha256')),'environment partition direct work source stale')
    work=current_json(m,w['id']);d=current_json(m,id)
    need(d['format']==DD.FORMAT and d['version']==DD.RULES and d['authority']==AUTHORITY and d['work_order']==PC.pin(wa) and d['jobs_sha256']==AD.digest({k:v for k,v in d.items() if k!='jobs_sha256'}),'wrong exact current environment candidate partition')
    rr=rows(work,d['jobs']);return PC.pin(wa),rr
def claim_current(m,id,jobs,actual_jobs):
    # Standing already rederived exact current jobset and source approval.
    # This independent scan prevents duplicate planned creative work before
    # any attempt or reserve; no obsolete unrelated design work is read.
    a=m.d['artifacts'][id];wi={p['id'] for p in a['parents'] if m.d['artifacts'][p['id']]['kind']==EJ.KIND}
    if not wi:
        need(not any(j.get('environment_art') for j in actual_jobs),'environment job missing selected exact work source')
        return None
    w,rr=exact_set(m,id);wanted={r['source_view_sha256'] for r in rr}
    for j,z in m.d['artifacts'].items():
        if j==id or z['kind']!=DD.JOB_KIND or z.get('draft'):continue
        if not any(m.d['artifacts'][p['id']]['kind']==EJ.KIND for p in z['parents']):continue
        _,other=exact_set(m,j)
        need(not wanted.intersection(x['source_view_sha256'] for x in other),'duplicate environment source-view art across current job-set partitions')
    hit=[r for r in rr if r['job'] in set(jobs)]
    need(set(j['id'] for j in actual_jobs)==set(jobs),'standing work subset differs')
    return shape(dict(format=FORMAT,work_order=w,rows=hit),jobs)
def check_history_claims(a,attempts,ledgers):
    """Pure durable replay invariant across budget/scope/artifact IDs.
    Retry only same exact partition and independently settled zero-cost
    ordinary failure/refusal (not cap/timeout/unknown). Cross-set replay never."""
    claim=a.get('work_claims')
    if claim is None:return
    shape(claim,a['jobs']);keys={r['source_view_sha256'] for r in claim['rows']}
    for aid,old in attempts.items():
        o=old['authorization'];prior=o.get('work_claims')
        if prior is None:continue
        shape(prior,o['jobs'])
        if not keys.intersection(r['source_view_sha256'] for r in prior['rows']):continue
        row=next(x for x in ledgers[old['key']]['rows'] if x['attempt_id']==aid)
        permitted=(o['job_set']==a['job_set'] and row['status'] in ('failed','refused') and type(row.get('charged_micro')) is int and row['charged_micro']==0 and row.get('charge_basis') in ('provider-ledger','observed-subscription-no-paid') and old.get('terminal') and old['terminal']['outcome'] in ('failed','refused') and not old.get('uncertain'))
        need(permitted,'environment source-view already reserved/charged/completed/uncertain or belongs to another job-set partition')
def check_legacy_history(m,a,attempts):
    if a.get('work_claims') is None:return
    for old in attempts.values():
        auth=old['authorization'];p=auth['job_set']
        if auth.get('work_claims') is not None or p.get('kind')!=DD.JOB_KIND:continue
        # Historical unknown jobset may have been environment work before
        # claim-aware auth. Current exact pinned metadata may prove it was
        # unrelated; otherwise HOLD rather than permit a duplicate charge.
        z=m.d['artifacts'].get(p['id'])
        need(z and PC.pin(z)==p,'legacy design reservation exact historical work identity unavailable; reconcile before environment reservation')
        d=current_json(m,p['id'])
        need(d.get('format')==DD.FORMAT and d.get('version')==DD.RULES and d.get('jobs_sha256')==AD.digest({k:v for k,v in d.items() if k!='jobs_sha256'}) and d.get('authority') in ('DESIGN_CANDIDATE_WORK_ORDER_ONLY','C3_COMPONENT_CANDIDATE_WORK_ORDER_ONLY_NO_PACK_APPROVAL') and not any(x.get('environment_art') for x in d.get('jobs',[])),'legacy environment/unknown design reservation lacks immutable cost claims; reconcile before another reservation')
