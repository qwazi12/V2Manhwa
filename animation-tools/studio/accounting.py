"""Deterministic production run accounting. No provider calls or spend actions.

Four exact UTF-8 JSON artifacts must be externally validated and independently
SHA-256 pinned: plan, attempt log, attempt-receipt index, charge ledger.
A valid report is structural accounting, not proof of source authenticity,
actual provider billing, human labor, artistic quality, or release approval.
Retain signed/verified receipts and ledger outside this helper; a forged
*entire* trusted input set cannot be detected here.

PLAN {"format":"accounting-plan-1","version":1,"run_id","currency":"USD",
      "owner_cap_micro":int,"providers":{id:{"paid":bool,"no_paid":bool}},
      "end_to_end":bool,"workload":{"kind":"frames"|"shots"|"chapters",
                                    "measured_units":int,"chapter_units":int},
      "stages":[{"id","needs":[ids],"inputs":{artifact:sha},
                  "outputs":{artifact:sha}}],
      "cache":[{"id","origin_run_id","origin_attempt_id","receipt_sha256",
                "inputs":{artifact:sha},"outputs":{artifact:sha}}]}
Plan stage inputs are exact (must include all direct dependency outputs).
Output hashes are expected/current authoritative manifest versions.
LOG {"format":"accounting-attempt-log-1","version":1,"run_id",
     "plan_sha256","complete":bool,"clock_id",
     "start_ns","end_ns","wall_start_utc_ns","wall_end_utc_ns",
     "attempts":[{"id","stage","ordinal","work_id","status",
                  "start_ns","end_ns","duration_ns","wall_start_utc_ns",
                  "wall_end_utc_ns","compute_ns":int|null,"labor_ns":int|null,
                  "inputs":{artifact:sha},"outputs":{artifact:sha},
                  "cache_id":id|null,"receipt_sha256"}]}
Statuses success/failed/cached. Each physical invocation has unique attempt
and work ID. Retries count actual work once each. A cache hit references
external independently validated prior work; original cost/compute is not
counted again, only actual retrieval overhead and current provider charges.
All native attempt times use one monotonic domain. Wall times are explicit
UTC nanoseconds; wall elapsed and monotonic elapsed are both reported.

RECEIPTS {"format":"accounting-receipt-index-1","version":1,"run_id",
          "log_sha256","receipts":{attempt_id:sha}}
A receipt digest is SHA-256(canonical attempt excluding receipt_sha256).
The externally validated index must match every attempt; it cannot prove
a process really ran, and a raw index editable by the same untrusted actor
is not independent validation.
LEDGER {"format":"accounting-charge-ledger-1","version":1,"run_id",
        "log_sha256","currency","complete":bool,"charges":[
         {"id","attempt_id","provider","state":"measured"|"estimated"|"unknown",
          "micro":int|null,"basis":"provider-ledger"|"observed-no-paid"|"quote"|"unknown",
          "evidence_sha256":sha|null}]}
Measured zero requires observed-no-paid or provider-ledger evidence and an
authorized no-paid provider. Every current attempt has >=1 charge evidence
row in a complete ledger, and unknown/incomplete ledger never implies zero.
Only currency-denominated integer millionths, no FX or floating point.
"""
import argparse
import hashlib
import hmac
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

VERSION='f4-accounting-1'
ID=re.compile(r'[A-Za-z0-9][A-Za-z0-9_.:/-]{0,127}\Z')
SHA=re.compile(r'[a-f0-9]{64}\Z')
CCY=re.compile(r'[A-Z]{3}\Z')
NS_DAY=86400*10**9


class AccountingError(ValueError):pass


def need(ok,msg):
    if not ok:raise AccountingError(msg)


def canonical(obj):
    return json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('utf-8')


def sha(raw):
    need(isinstance(raw,bytes),'exact bytes required')
    return hashlib.sha256(raw).hexdigest()


def valid_sha(v,label):
    need(isinstance(v,str) and SHA.fullmatch(v),f'{label}: SHA-256 required')
    return v


def ident(v,label):
    need(isinstance(v,str) and ID.fullmatch(v),f'{label}: stable ID required')
    return v


def number(v,label,minimum=0):
    need(type(v) is int and v>=minimum,f'{label}: integer >= {minimum} required')
    return v


def boolean(v,label):
    need(type(v) is bool,f'{label}: boolean required')
    return v


def shape(obj,fields,label):
    need(type(obj) is dict and set(obj)==set(fields.split()),f'{label}: exact fields required: {fields}')


def pairs(rows):
    d={}
    for k,v in rows:
        need(k not in d,f'duplicate JSON field {k}')
        d[k]=v
    return d


def invalid_constant(v):raise AccountingError(f'invalid JSON constant {v}')


def parse(raw,expected,label):
    valid_sha(expected,label+' trusted pin')
    need(hmac.compare_digest(sha(raw),expected),f'{label}: stale or mismatched exact bytes')
    try:return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=invalid_constant)
    except (ValueError,UnicodeError,RecursionError) as exc:raise AccountingError(f'{label}: malformed JSON: {exc}') from exc


def header(o,fmt,rid=None):
    need(o.get('format')==fmt and type(o.get('version')) is int and o['version']==1,f'expected {fmt} version 1')
    ident(o.get('run_id'),fmt+' run_id')
    if rid is not None:need(o['run_id']==rid,f'{fmt}: wrong run identity')


def hash_map(d,label,nonempty=False):
    need(type(d) is dict and (bool(d) or not nonempty),f'{label}: hash map required')
    for k,v in d.items():ident(k,label);valid_sha(v,label)
    return d


def id_list(xs,label):
    need(type(xs) is list,f'{label}: ID list required')
    for x in xs:ident(x,label)
    need(len(set(xs))==len(xs),f'{label}: duplicate ID')
    return xs


def currency(v):
    need(isinstance(v,str) and CCY.fullmatch(v),'currency must be an explicit uppercase ISO-style code')
    return v


def _plan(p):
    shape(p,'format version run_id currency owner_cap_micro providers end_to_end workload stages cache','plan')
    header(p,'accounting-plan-1');currency(p['currency']);number(p['owner_cap_micro'],'owner cap');boolean(p['end_to_end'],'end-to-end scope')
    w=p['workload'];shape(w,'kind measured_units chapter_units','workload')
    need(isinstance(w['kind'],str) and w['kind'] in ('frames','shots','chapters'),'unsupported workload unit')
    number(w['measured_units'],'measured units',1);number(w['chapter_units'],'chapter units',1)
    providers=p['providers'];need(type(providers) is dict and bool(providers),'authorized provider roster required')
    for key,auth in providers.items():
        ident(key,'provider');shape(auth,'paid no_paid','provider permission')
        boolean(auth['paid'],'paid permission');boolean(auth['no_paid'],'no-paid permission')
    need(type(p['stages']) is list and bool(p['stages']),'nonempty stage DAG required')
    stages={}
    for row in p['stages']:
        shape(row,'id needs inputs outputs','stage');sid=ident(row['id'],'stage')
        need(sid not in stages,'duplicate stage ID')
        id_list(row['needs'],sid+' dependencies');hash_map(row['inputs'],sid+' inputs');hash_map(row['outputs'],sid+' outputs',True)
        stages[sid]=row
    for sid,row in stages.items():
        for dep in row['needs']:
            need(dep in stages and dep!=sid,f'{sid}: invalid dependency {dep}')
            for key,h in stages[dep]['outputs'].items():
                need(row['inputs'].get(key)==h,f'{sid}: missing or stale dependency output {key}')
    # Deterministic topological order, independent from supplied row order.
    order=[];remaining=set(stages)
    while remaining:
        ready=sorted(s for s in remaining if all(d in order for d in stages[s]['needs']))
        need(bool(ready),'stage dependency cycle')
        order.extend(ready);remaining.difference_update(ready)
    cache={};need(type(p['cache']) is list,'cache origin roster required (may be empty)')
    origins=set()
    for entry in p['cache']:
        shape(entry,'id origin_run_id origin_attempt_id receipt_sha256 inputs outputs','cache origin')
        cid=ident(entry['id'],'cache ID');origin=(ident(entry['origin_run_id'],'cache run'),ident(entry['origin_attempt_id'],'cache attempt'))
        need(cid not in cache and origin not in origins and origin[0]!=p['run_id'],'duplicate or same-run cache origin; use registered external origin only')
        origins.add(origin);valid_sha(entry['receipt_sha256'],'cached receipt')
        hash_map(entry['inputs'],'cache inputs');hash_map(entry['outputs'],'cache outputs',True);cache[cid]=entry
    return stages,order,cache


def _interval(a,label):
    s=number(a['start_ns'],label+' start');e=number(a['end_ns'],label+' end')
    ws=number(a['wall_start_utc_ns'],label+' wall start');we=number(a['wall_end_utc_ns'],label+' wall end')
    need(s<=e and ws<=we,label+': monotonic or wall clock rollback')
    return s,e,ws,we


def attempt_receipt(row):
    """Canonical content digest of one attempt, excluding its digest field."""
    return sha(canonical({k:v for k,v in row.items() if k!='receipt_sha256'}))


def _log(log,idx,p,stages,order,cache,pins):
    shape(log,'format version run_id plan_sha256 complete clock_id start_ns end_ns wall_start_utc_ns wall_end_utc_ns attempts','log')
    header(log,'accounting-attempt-log-1',p['run_id'])
    need(log['plan_sha256']==pins['plan'],'attempt log binds stale plan')
    boolean(log['complete'],'log complete');ident(log['clock_id'],'monotonic clock domain')
    lo,hi,wl,wh=_interval(log,'run');need(hi>lo,'run duration must be positive')
    shape(idx,'format version run_id log_sha256 receipts','receipt index')
    header(idx,'accounting-receipt-index-1',p['run_id']);need(idx['log_sha256']==pins['log'],'receipt index binds stale log')
    hash_map(idx['receipts'],'independent attempt receipt index')
    rows=log['attempts'];need(type(rows) is list,'attempt log rows required')
    by_id={};work=set();by_stage={sid:[] for sid in stages};cached_uses={}
    for row in rows:
        shape(row,'id stage ordinal work_id status start_ns end_ns duration_ns wall_start_utc_ns wall_end_utc_ns compute_ns labor_ns inputs outputs cache_id receipt_sha256','attempt')
        aid=ident(row['id'],'attempt');sid=ident(row['stage'],'attempt stage');wid=ident(row['work_id'],'physical work')
        need(aid not in by_id and wid not in work,'duplicate attempt or physical work ID')
        need(sid in stages,'attempt has unknown stage')
        work.add(wid);number(row['ordinal'],'attempt ordinal',1)
        need(isinstance(row['status'],str) and row['status'] in ('success','failed','cached'),'unknown attempt status')
        s,e,ws,we=_interval(row,aid)
        need(lo<=s<=e<=hi and wl<=ws<=we<=wh,aid+': attempt outside run interval')
        need(number(row['duration_ns'],aid+' duration')==e-s,aid+': inconsistent monotonic duration')
        for field in ('labor_ns','compute_ns'):
            if row[field] is not None:number(row[field],aid+' '+field)
        hash_map(row['inputs'],aid+' inputs');hash_map(row['outputs'],aid+' outputs')
        need(row['inputs']==stages[sid]['inputs'],aid+': stale or incomplete input hashes')
        if row['status']=='failed':need(not row['outputs'],aid+': failed attempt must not publish outputs')
        else:need(row['outputs']==stages[sid]['outputs'],aid+': stale or incomplete output hashes')
        if row['status']=='cached':
            cid=ident(row['cache_id'],aid+' cache')
            need(cid in cache and cache[cid]['inputs']==row['inputs'] and cache[cid]['outputs']==row['outputs'],aid+': stale/unknown cached work')
            cached_uses.setdefault(cid,[]).append(aid)
        else:need(row['cache_id'] is None,aid+': cache reference on non-cache attempt')
        digest=valid_sha(row['receipt_sha256'],aid+' receipt')
        need(digest==attempt_receipt(row)==idx['receipts'].get(aid),aid+': receipt hash not bound to exact attempt and independent index')
        by_id[aid]=row;by_stage[sid].append(row)
    need(set(idx['receipts'])==set(by_id),'missing/extra independent attempt receipts')
    # All attempts claim one native monotonic domain. Parallel events do not
    # need to be recorded in chronological list order, but explicit wall time
    # may not move backwards when that monotonic domain advances.
    events=[(lo,wl),(hi,wh)]
    for row in by_id.values():
        events.extend(((row['start_ns'],row['wall_start_utc_ns']),(row['end_ns'],row['wall_end_utc_ns'])))
    ordered=sorted(events)
    need(all(a[1]<=b[1] for a,b in zip(ordered,ordered[1:])),
         'wall clock rollback across concurrent attempt events')
    successful={};missing=[]
    for sid in order:
        seq=sorted(by_stage[sid],key=lambda r:r['ordinal']);by_stage[sid]=seq
        if not seq:missing.append(sid);continue
        need([r['ordinal'] for r in seq]==list(range(1,len(seq)+1)),sid+': missing/duplicate/reordered attempt ordinal')
        for prev,cur in zip(seq,seq[1:]):
            need(prev['status']=='failed' and prev['end_ns']<=cur['start_ns'] and prev['wall_end_utc_ns']<=cur['wall_start_utc_ns'],sid+': overlapping retry, wall rollback or retry after completion')
        for row in seq:
            for dep in stages[sid]['needs']:
                got=successful.get(dep)
                need(got is not None and got['end_ns']<=row['start_ns'] and got['wall_end_utc_ns']<=row['wall_start_utc_ns'],sid+': dependency not completed before attempt')
        if seq[-1]['status'] in ('success','cached'):successful[sid]=seq[-1]
    unfinished=sorted(set(stages)-set(successful))
    if log['complete']:need(not unfinished,'completed log omits or has failed stage(s): '+', '.join(unfinished))
    return by_id,by_stage,successful,missing,unfinished,cached_uses


def _ledger(l,p,log,pins,attempts):
    shape(l,'format version run_id log_sha256 currency complete charges','charge ledger')
    header(l,'accounting-charge-ledger-1',p['run_id'])
    need(l['log_sha256']==pins['log'],'charge ledger binds stale attempt log')
    need(currency(l['currency'])==p['currency'],'currency mismatch; FX conversion not authorized')
    boolean(l['complete'],'ledger completeness')
    need(type(l['charges']) is list,'charge entries required')
    seen=set();covered=set();measured=estimated=0;unknown=[];measured_count=0;est_count=0;findings=[]
    for row in l['charges']:
        shape(row,'id attempt_id provider state micro basis evidence_sha256','charge')
        cid=ident(row['id'],'charge ID');aid=ident(row['attempt_id'],'charged attempt');provider=ident(row['provider'],'provider')
        need(cid not in seen and aid in attempts,'duplicate charge or unknown physical attempt')
        seen.add(cid);covered.add(aid)
        auth=p['providers'].get(provider)
        need(auth is not None,'provider outside authorized roster')
        state,amount,basis=row['state'],row['micro'],row['basis']
        if state=='unknown':
            need(amount is None and basis=='unknown','unknown charge cannot be assigned zero or any amount')
            if row['evidence_sha256'] is not None:valid_sha(row['evidence_sha256'],'unknown charge evidence')
            unknown.append(cid);continue
        need(state in ('measured','estimated'),'unknown charge state')
        number(amount,'charge integer micro-units');valid_sha(row['evidence_sha256'],'charge evidence')
        if state=='measured':
            need(basis in ('provider-ledger','observed-no-paid'),'measured charge requires observed ledger/no-paid evidence')
            need(basis!='observed-no-paid' or amount==0,'no-paid observation contradicts positive amount')
            measured+=amount;measured_count+=1
        else:
            need(basis=='quote','estimated charge requires quote evidence')
            estimated+=amount;est_count+=1
        if amount>0 and not auth['paid']:
            findings.append(dict(rule='ACC-PAID',verdict='FAIL' if state=='measured' else 'NEEDS REVIEW',charge=cid,reason='paid operation not authorized for provider'))
        if state=='measured' and amount==0 and not auth['no_paid']:
            findings.append(dict(rule='ACC-NO-PAID',verdict='NEEDS REVIEW',charge=cid,reason='zero amount lacks authorized no-paid provider scope'))
    missing=sorted(set(attempts)-covered)
    if l['complete']:need(not missing,'complete ledger lacks current attempt charge evidence')
    # No total is represented as zero when estimates/unknowns/incomplete evidence exist.
    authorized_zero=not any(f['rule']=='ACC-NO-PAID' for f in findings)
    all_measured=(log['complete'] and l['complete'] and not missing and not unknown and not est_count and bool(attempts) and authorized_zero)
    cap=p['owner_cap_micro']
    if measured>cap:findings.append(dict(rule='ACC-CAP',verdict='FAIL',reason='observed paid charges exceed owner cap'))
    elif not all_measured:findings.append(dict(rule='ACC-CAP',verdict='NEEDS REVIEW',reason='cannot prove cap from complete measured authorized charges; quote subtotal may exceed cap' if measured+estimated>cap else 'cannot prove cap from complete measured authorized charges'))
    elif measured<=cap:findings.append(dict(rule='ACC-CAP',verdict='PASS',reason='complete measured current-run charges within owner cap'))
    return dict(currency=p['currency'],unit='micro_currency_unit',owner_cap_micro=cap,
                measured_subtotal_micro=measured if measured_count else None,estimated_subtotal_micro=estimated if est_count else None,
                exact_total_micro=measured if all_measured else None,unknown_charge_ids=sorted(unknown),uncovered_attempt_ids=missing,
                ledger_complete=l['complete'],all_current_charges_measured=all_measured,observed_zero_spend=all_measured and measured==0,
                findings=findings)


def _union(intervals):
    total=0;end=None
    for a,b in sorted(intervals):
        if end is None or a>=end:total+=b-a;end=b
        elif b>end:total+=b-end;end=b
    return total


def _resource(rows,key):
    known=[r[key] for r in rows if r[key] is not None];missing=sorted(r['id'] for r in rows if r[key] is None)
    return dict(known_subtotal_ns=sum(known) if known else None,exact_total_ns=sum(known) if rows and not missing else None,unknown_attempt_ids=missing)


def _timing(log,p,stages,order,by_id,by_stage,unfinished,cached_uses):
    rows=list(by_id.values());total=sum(r['duration_ns'] for r in rows)
    union=_union((r['start_ns'],r['end_ns']) for r in rows)
    active={s:sum(r['duration_ns'] for r in by_stage[s]) for s in stages}
    paths={}
    for sid in order:paths[sid]=active[sid]+max((paths[d] for d in stages[sid]['needs']),default=0)
    elapsed=log['end_ns']-log['start_ns'];wall=log['wall_end_utc_ns']-log['wall_start_utc_ns']
    observed=dict(monotonic_elapsed_ns=elapsed,wall_elapsed_ns=wall,wall_minus_monotonic_ns=wall-elapsed,
                  total_attempt_elapsed_ns=total,union_active_elapsed_ns=union,concurrent_overlap_ns=total-union,
                  outside_attempt_intervals_ns=elapsed-union,critical_path_active_ns=max(paths.values(),default=0),
                  critical_path_scope='DAG active-attempt-duration lower bound; excludes retry/queue/idle gaps',
                  compute=_resource(rows,'compute_ns'),labor=_resource(rows,'labor_ns'),
                  cache_origin_uses={k:sorted(v) for k,v in sorted(cached_uses.items())},
                  stages=[dict(id=s,attempt_ids=[r['id'] for r in by_stage[s]],active_elapsed_ns=active[s],
                               retries=max(0,len(by_stage[s])-1),critical_path_to_stage_ns=paths[s],
                               complete=s not in unfinished) for s in order])
    if log['complete'] and not unfinished and p['end_to_end']:
        w=p['workload'];estimate=Fraction(elapsed*w['chapter_units'],w['measured_units'])
        throughput=Fraction(NS_DAY,1)/estimate
        ratio=lambda q:[q.numerator,q.denominator]
        projected=dict(status='ESTIMATE',workload_kind=w['kind'],measured_units=w['measured_units'],chapter_units=w['chapter_units'],
                       chapter_elapsed_ns=ratio(estimate),chapters_per_24h=ratio(throughput),
                       assumptions=['same workload complexity/hardware/agent concurrency','same cache hit/retry mix','linear scale from this single externally scoped end-to-end run','no production deadline or artistic quality guarantee'])
    else:projected=dict(status='UNAVAILABLE',reason='no measured completed end-to-end run')
    return observed,projected


def account(plan_bytes,log_bytes,receipts_bytes,ledger_bytes,expected_hashes):
    """Externally pinned four artifacts -> deterministic structural report."""
    need(type(expected_hashes) is dict and set(expected_hashes)=={'plan','log','receipts','ledger'},'independent exact input pin ledger required')
    values=dict(plan=plan_bytes,log=log_bytes,receipts=receipts_bytes,ledger=ledger_bytes)
    p,l,r,c=(parse(values[k],expected_hashes[k],k) for k in ('plan','log','receipts','ledger'))
    stages,order,cache=_plan(p)
    by_id,by_stage,success,missing,unfinished,uses=_log(l,r,p,stages,order,cache,expected_hashes)
    costs=_ledger(c,p,l,expected_hashes,by_id)
    timing,estimate=_timing(l,p,stages,order,by_id,by_stage,unfinished,uses)
    if estimate['status']=='ESTIMATE':
        current=costs['exact_total_micro']
        if current is None:
            estimate['chapter_cost_micro']=None
            estimate['cost_reason']='incomplete measured current-run charge evidence'
        else:
            w=p['workload'];projected=Fraction(current*w['chapter_units'],w['measured_units'])
            estimate['chapter_cost_micro']=[projected.numerator,projected.denominator]
            estimate['currency']=p['currency']
            estimate['cost_assumptions']='same current-run paid work/cache/retry mix; excludes historic reused work and any unmeasured external expenses'
    findings=list(costs['findings'])
    if not l['complete']:findings.append(dict(rule='ACC-SCOPE',verdict='NEEDS REVIEW',reason='run log incomplete; totals are observed subtotal only'))
    if timing['compute']['unknown_attempt_ids'] or timing['labor']['unknown_attempt_ids']:
        findings.append(dict(rule='ACC-RESOURCE',verdict='NEEDS REVIEW',reason='unknown resource totals'))
    verdict='FAIL' if any(f['verdict']=='FAIL' for f in findings) else 'NEEDS REVIEW' if any(f['verdict']=='NEEDS REVIEW' for f in findings) else 'PASS'
    return dict(format='accounting-report-1',version=1,rule_version=VERSION,run_id=p['run_id'],input_sha256=dict(expected_hashes),
                authority='structural-accounting-only-no-billing-or-release-attestation',verdict=verdict,blocking=verdict!='PASS',
                scope_complete=l['complete'] and not unfinished,attempts=len(by_id),completed_stages=sorted(success),missing_stages=missing,unfinished_stages=unfinished,
                timing=timing,cost=costs,chapter_throughput=estimate,findings=findings)


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('plan','log','receipts','ledger'):
        p.add_argument('--'+k,required=True,type=Path);p.add_argument('--'+k+'-sha256',required=True)
    a=p.parse_args(argv)
    try:
        keys=('plan','log','receipts','ledger')
        out=account(*(getattr(a,k).read_bytes() for k in keys),{k:getattr(a,k+'_sha256') for k in keys})
        sys.stdout.buffer.write(canonical(out)+b'\n')
        return 0 if out['verdict']=='PASS' else 1 if out['verdict']=='FAIL' else 3
    except (AccountingError,OSError) as exc:
        sys.stderr.write('BLOCKED: '+str(exc)+'\n');return 2


if __name__=='__main__':raise SystemExit(main())
