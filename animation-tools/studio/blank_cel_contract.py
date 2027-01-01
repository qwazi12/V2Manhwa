"""Live second-phase inventory evidence, never a caller-supplied blank flag.

No pixels are decoded here. The existing ordinary signed acquisition gates
must already have run in THIS process and proven all-channel zero RGBA.
The graph's declared output/role roster and exact source are rechecked;
the independently authorized current sequence replay checks fresh bytes.
"""
from pathlib import Path
from dataclasses import replace
from finish import production_cels as PC,cel_independent_observer as IO,cel_on_record as CEL

PAINT_ONLY=frozenset({'actor-raster','cel-raw','cel-delivery','cel-painted','cel-observed','cel-observer-capability','art-provider-request','art-executor-attestation','art-studio-readiness','art-budget','art-preflight','art-readiness','art-ledger','art-authorization','art-started','art-terminal-content','art-terminal','art-billing-record','art-billing-source','art-charge','art-settlement','art-provider-executable','art-provider-config','art-provider-command','art-provider-model','art-provider-auth-attestation','art-provider-billing-attestation','art-provider-quota-attestation'})

PAINT_ONLY |= frozenset('art-provider-'+k+'-input' for k in ('executable','config','command','model'))

def need(ok,msg):
    if not ok:raise ValueError(msg)

def adjusted(req):
    """Only invoke on successful live replay, never from project fields."""
    need(PAINT_ONLY<=set(req),'unrecognized canonical paint role inventory')
    return {k:replace(v,optional=k in PAINT_ONLY or (v.optional and k not in ('cel-transparent','transparent-raster'))) for k,v in req.items()}

def proof(m,project,scope,by,outs,root,policy):
    import gateset as GS
    from studio import signer as SG
    from manifest import Manifest
    need(Path(m.trust).resolve()==Path(SG.PINNED).resolve(),'conditional branch requires actual enrolled production manifest')
    m=Manifest(m.path,project=m.project,trust=m.trust)
    need(m.project==project['name'],'foreign production manifest')
    B=scope['bindings'];A=m.d['artifacts'];producers={}
    def role(k,kind,*,many=False):
        ids=B.get(k,[])
        need(type(ids) is list and ids and len(ids)==len(set(ids)) and (many or len(ids)==1),'missing exact current '+k+' stage roster')
        out=[]
        for i in ids:
            need(i in by and i in outs and len(outs[i])==1,'unknown or ambiguous '+k+' output stage')
            o=outs[i][0];a=A.get(o['id'])
            need(o['kind']==kind and a and a['kind']==kind and not a.get('draft') and a['id']==o['id'],'foreign/draft '+k+' registered artifact')
            if 'run' in by[i]:
                path=Path(a['path']).parts
                need(len(path)>=4 and path[:2]==('.store',i) and Path(*path[3:])==Path(o['path']),'foreign immutable stage output path for '+k)
                producers[o['id']]=by[i]

            out.append(o['id'])
        return out
    seq=role('cel-sequence',IO.SEQ)[0];jobs=role('cel-jobs',PC.JOB_KIND)[0]
    blanks=role('cel-transparent',PC.CEL_KIND,many=True)
    source=role('source','data')[0]
    # Independent current exact media grant must precede ANY deep closure or
    # private source/image lookup. The ordinary scope also binds this project.
    c=GS.Ctx(root,project,m.file(seq),m=m,id=seq);IO.read_scope(c,IO.SEQ)
    import lineage
    need(all(lineage.proven(m,i,st) for i,st in producers.items()),'current exact immutable runner lineage receipt missing')
    need(m.source_ok() and A[source]['sha256']==scope['source_sha256'] and source in m._all_upstream(jobs),'missing current exact source scope')
    need(PC.dispatch_policy(policy) and policy['gates'].get(IO.SEQ,{}).get('cel-sequence-observation')==IO.SEQ_RULE and IO.SEQ_REVIEW not in policy['gates'][IO.SEQ] and policy['human'].get(IO.SEQ_REVIEW)=='reviewer','conditional owner/reviewer policy is not installed')
    # All upstream complete machine witnesses, actual current bytes and exact
    # live source scope remain mandatory. Never use persisted pass-only rows.
    PC.approved(c,m,[seq])
    rec=PC.exact(m,c,seq);a=rec[seq][1];d=CEL.read(rec[seq][0])
    need(d['job_set']==PC.pin(rec[jobs][1]) and {r['id'] for r in d['cels']}==set(blanks),'foreign/missing complete transparent cel roster')
    src={i:r for i,r in rec.items() if i!=seq}
    need(d==IO.sequence(m,c,src,PC.selected(a),PC.guarded(a)),'current independent sequence changed on replay')
    rows=IO.all_blank(d)
    need(IO.sequence_review(m,a,d),'fresh complete blank-only sequence witness required')
    j=rec[jobs][1];order=CEL.read(rec[jobs][0]);need(PC.dispatch_scope(m,j,order) is None,'paint job requires owner signed scope, never blank exception')
    need({x['job'] for x in rows}=={q['id'] for q in order['jobs']} and all(q['disposition']=='TRANSPARENT_ONLY' for q in order['jobs']),'paint/unknown/omitted declared work')
    rv=GS.witness_rows(m,jobs,j['version'],j['fp'],'cel-jobs',PC.RULES)
    need(rv and all(r['verdict']=='PASS' for r in rv) and any(r['rule']=='PCR-06' and r['evidence']['kind']=='measured' and r['units']==[q['id'] for q in order['jobs']] for r in rv),'missing current measured no-paint scope witness')
    need(rec==PC.exact(Manifest(m.path,project=m.project,trust=m.trust),c,seq),'current registered scope changed')
    need(not any(B.get(k) for k in PAINT_ONLY),'paint-only/provider roles cannot be declared in a proven blank-only branch')
    return dict(authority='CURRENT_INDEPENDENT_ZERO_RGBA_SOURCE_SCOPE_ONLY',job_set=PC.pin(j),sequence=PC.pin(a),cels=d['cels'])

def frontier(project_raw,scope_raw,scope_sha,project,root,home,policy,routes,grant):
    """Exact bounded replay frontier. No new work/permission can arise here.

    All missing nonpaint roles are structural failures. The one permissible
    incomplete branch cannot become production-ready without actual proof.
    """
    from studio import production_contract as G
    import run as R
    s=G.scope_data(scope_raw,scope_sha,project_raw,project)
    report=G.examine(project_raw,scope_raw,scope_sha,policy=policy,routes=routes,root=root,home=home)
    faults=report['structural_faults'];B=s['bindings']
    need(faults and all(f['code']=='MISSING_ROLE' and f['role'] in PAINT_ONLY for f in faults),'only unproven paint-role omissions are permitted before blank proof replay')
    need(not any(B.get(k) for k in PAINT_ONLY),'blank replay cannot include any paint/provider execution branch')
    need(B.get('cel-jobs') and B.get('cel-transparent') and B.get('transparent-raster') and len(B.get('cel-sequence',[]))==1,'complete declared blank candidate, sequence and raster roster required')
    by={r['id']:r for r in project['stages']};end=B['cel-sequence'][0];selected=set()
    def visit(i):
        if i in selected:return
        selected.add(i)
        for d in by[i].get('needs',[]):visit(d)
    visit(end)
    need(set(B['cel-jobs']+B['cel-transparent'])<=selected,'blank evidence must be actual direct sequence ancestry')
    need(R.coordinator_mode(by[end])==IO.SEQ,'missing exact canonical private sequence producer')
    # This is an explicitly restricted signed request; even a separately
    # valid broader grant is not used to access downstream work here.
    owed={i for i in selected if 'run' in by[i] and R.coordinator_mode(by[i]) in R.MEDIA_MODES}
    need({x['id'] for x in grant['stages']}==owed,'exact signed media stage roster must equal the replay frontier; no downstream or missing grant')
    return frozenset(selected)
