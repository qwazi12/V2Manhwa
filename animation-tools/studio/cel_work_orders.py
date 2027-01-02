"""Exact dynamic native art job declarations from immutable current metadata.

No provider launch, no charging, no private pixel read, no render or approval.
A declared blank still requires signed media permission before materialization;
paint batches are bounded work orders, not reservations or execution.
"""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from studio import production_contract as C,department_graph as DG
from finish import production_cels as PC,production_cel_delivery as CD
from motion import worker as W
from manifest import Manifest
RULES='cel-dynamic-work-orders-1'
PAINT='PAINT_CANDIDATE'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def partition(jobset,jobset_id,producer,*,batch_size=12):
    need(type(batch_size) is int and 1<=batch_size<=128,'finite one-to-128 job batch required')
    view=PC.numeric_view(jobset);jobs=view['jobs'];need(jobs and len(set(j['id'] for j in jobs))==len(jobs),'duplicate/empty exact job set')
    proposals=[];groups={};seen=set()
    for j in jobs:
        need(j['id']==PC.digest({k:v for k,v in j.items() if k not in ('id','uses')}),'stale exact current numeric job')
        need(j['disposition'] in ('TRANSPARENT_ONLY',PAINT),'unrecognized current art disposition')
        if j['disposition']=='TRANSPARENT_ONLY':
            need(j['state'] in ('absent','out'),'no implicit blank for visible/occluded actor')
            sid='blank-'+j['id'][:40];need(sid not in seen,'duplicate derived transparent stage');seen.add(sid)
            proposals.append(dict(id=sid,mode=CD.TRANSPARENT,needs=[producer],inputs=[jobset_id],params=dict(output_id=sid,job={k:j[k] for k in ('id','actor','side','part','shot','i')})))
        else:
            groups.setdefault((j['shot'],j['actor']),[]).append(j)
    batches=[]
    for (shot,actor),rows in sorted(groups.items()):
        rows=sorted(rows,key=lambda j:(j['i'],j['side'],j['part'],j['id']))
        for k in range(0,len(rows),batch_size):
            subset=rows[k:k+batch_size];ids=[x['id'] for x in subset]
            q=dict(shot=shot,actor=actor,jobs=ids,job_scope_sha256=PC.digest([dict(id=x['id'],uses=x['uses']) for x in subset]),source_job_set=jobset_id,provider_authorized=False,spend_authorized=False)
            q['work_order']='paint-'+PC.digest(q)[:40];need(q['work_order'] not in seen,'duplicate paint work order');seen.add(q['work_order']);batches.append(q)
    assigned=[x['params']['job']['id'] for x in proposals]+[i for x in batches for i in x['jobs']]
    need(len(assigned)==len(jobs) and set(assigned)=={j['id'] for j in jobs},'job roster missing or duplicated')
    return dict(format=RULES,job_set_id=jobset_id,jobset_canonical_sha256=W.sha(W.canon(jobset)),transparent_requests=proposals,paint_work_orders=batches,total=len(jobs),blank=len(proposals),paint=sum(len(b['jobs']) for b in batches),execution_authorized=False,media_authorized=False,release_authorized=False)
def prepare(project_raw,scope_raw,scope_sha,m,home,jobset_id,jobset_sha,batch_size=12):
    p=C.strict(project_raw);s=C.scope_data(scope_raw,scope_sha,project_raw,p)
    need(p['name']==m.project,'registered job belongs to different project')
    by,out,*_=C.project_structure(p,__import__('policy').POLICY,ROOT,Path(home).resolve())
    b=s['bindings'].get('cel-jobs');need(type(b) is list and len(b)==1 and b[0] in by,'exact scoped single cel job producer required')
    producer=b[0];z=by[producer]
    source=s['bindings'].get('source');need(type(source) is list and len(source)==1 and source[0] in by,'exact scoped raw source binding required')
    src=out[source[0]];need(len(src)==1 and src[0]['source'] and src[0]['kind']=='data' and src[0]['hash']==s['source_sha256'],'declared source scope differs')
    import run as RUN
    need(RUN.coordinator_mode(z)=='jobs' and any(a['id']==jobset_id and a['kind']==PC.JOB_KIND for a in out[producer]),'current project does not declare this exact production cel job output')
    a=m.d['artifacts'].get(jobset_id);need(a and a['kind']==PC.JOB_KIND and a.get('draft') is False and a['sha256']==jobset_sha,'current exact non-draft jobset metadata is missing or different')
    f=m.file(jobset_id);need(f.is_file() and not f.is_symlink() and f.suffix.lower()=='.json' and f.resolve().is_relative_to(Path(m.root).resolve()),'exact current local jobset metadata only')
    raw=f.read_bytes();need(W.sha(raw)==jobset_sha,'jobset current bytes changed')
    jobset=W.exact_json(raw,'current registered native job set');need(PC.same(jobset['selected_inputs'],[PC.pin(m.d['artifacts'][x['id']]) for x in jobset['selected_inputs']]) and PC.same(jobset['guard_inputs'],[PC.pin(m.d['artifacts'][x['id']]) for x in jobset['guard_inputs']]),'jobset direct/guard metadata pins are stale')
    need({x['id'] for x in jobset['selected_inputs']}=={x['id'] for x in a['parents']} and {x['id'] for x in jobset['guard_inputs']}=={x['id'] for x in a.get('guard_parents',[])},'jobset direct/guard metadata differs from actual registered roles')
    need(src[0]['id'] in m._upstream(jobset_id),'jobset lacks current raw source ancestry')
    report=partition(jobset,jobset_id,producer,batch_size=batch_size)
    # Construct the fixed declaration for each new role without repeatedly
    # rebuilding a huge graph. Existing exact declarations are idempotent;
    # different or foreign stage IDs must never be silently reused.
    ready=[];already=[]
    for req in report['transparent_requests']:
        worker,dept,makes=DG.declaration(req['mode'],req['id'],req['params'])
        st=dict(id=req['id'],department=dept,needs=req['needs'],inputs=req['inputs'],guard_inputs=[],run=['{py}',worker,req['mode']],makes=makes,retries=0)
        if req['id'] in by:
            old=by[req['id']]
            need(RUN.coordinator_mode(old)==req['mode'] and all(old.get(k,[] if k=='guard_inputs' else None)==st[k] for k in ('needs','inputs','guard_inputs','makes','department')),'existing derived stage collision')
            already.append(req['id'])
        else:ready.append(req)
        need(RUN.coordinator_mode(st)==req['mode'],'derived transparency declaration is not exact trusted mode')
    report['transparent_requests']=ready;report['existing_transparent_stages']=already
    after=Manifest(m.path,m.project,trust=m.trust)
    need(after.d==m.d and W.sha(f.read_bytes())==jobset_sha,'registered metadata changed during planning')
    return dict(report,format=RULES,project_sha256=C.sha(project_raw),scope_sha256=scope_sha,registered_jobset=PC.pin(a),jobset_sha256=jobset_sha,authority='UNEXECUTED_SOURCE_BOUND_WORK_ORDERS_ONLY')
def main(argv=None):
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('project','project-sha256','scope','scope-sha256','manifest','manifest-sha256','jobset-id','jobset-sha256'):a.add_argument('--'+k,required=True)
    a.add_argument('--batch-size',type=int,default=12);n=a.parse_args(argv)
    try:
        from studio.production_launch import pinned
        p,raw=pinned(n.project,n.project_sha256);_,sraw=pinned(n.scope,n.scope_sha256,p.parent);mp,mraw=pinned(n.manifest,n.manifest_sha256,p.parent)
        m=Manifest(mp,C.strict(raw)['name']);z=prepare(raw,sraw,n.scope_sha256,m,p.parent,n.jobset_id,n.jobset_sha256,n.batch_size)
        need(mp.read_bytes()==mraw,'manifest pin changed')
        print(json.dumps(z,indent=1));return 0
    except (ValueError,KeyError,TypeError,OSError) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:200],execution_authorized=False)),file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
