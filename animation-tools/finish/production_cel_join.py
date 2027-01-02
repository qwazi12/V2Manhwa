"""Current production joint measurements and separately signed seam review.

Called inside the existing return gate after native measurement. No files
are produced and no signature or visual observation is created here.
"""
import math
import re

from finish import production_cels as P, cel_independent_observer as IO
from finish import production_cel_delivery as CD
from finish import cel_picture_observation as CO, cel_review_identity as RI

GATE = 'cel-join-review'
RULES = 'cel-join-review-1'
need = P.need


def absent_pairs(prep,rows,rates,q):
    """Identify owed canonical pairs. This metadata alone never passes a join."""
    shot,tick = q['shot'],q['i']
    need(q['version']==P.CJ.VERSION and q['coverage_complete'] is True
         and q['missing_job_ids']==[] and q['findings']==[]
         and all(type(q[k]) is int and q[k]==0 for k in ('required_join_count','measured_join_count'))
         and rates and rates==sorted(set(rates),key=int) and q['rates']==rates[:1]
         and q['jobset_sha256']==prep['jobset_digest'],'incomplete native frame measurement')
    group = prep['frames'][rates[0],shot,tick]
    need(all(j['id'] in rows for j in group.values()),'missing returned blank layer')
    need(set(rates)<={'24','48','60'} and type(tick) is int and tick>=0
         and group and set(group)=={(actor,name) for actor,parts in prep['roster'].items() for name in parts}
         and all(group==prep['frames'][rate,shot,tick] for rate in rates),'foreign absent frame group')
    for (actor,part),job in group.items():
        j,a,measure,_ = rows[job['id']]
        IO.blank_scope(j)
        role = CD.declaration(CD.TRANSPARENT,a['id'],j)
        need(j==job and j['id']==P.digest({k:v for k,v in j.items() if k not in ('id','uses')})
             and all(a[k]==role[k] for k in ('kind','shot','frames','draws'))
             and all(type(u['frame']) is int and u['frame']*240==tick*int(u['rate']) for u in j['uses'])
             and (actor,part,shot,tick)==(j['actor'],j['part'],j['shot'],j['i'])
             and j['state']=='absent' and sorted((u['rate'] for u in j['uses']),key=int)==rates
             and a['draft'] is False
             and type(measure['visible_pixels']) is int and measure['visible_pixels']==0
             and measure['bbox'] is None and P.hx(measure['decoded_bgra_sha256']),
             'actual measured source absence required for each missing joint')
    need(len({rows[j['id']][2]['decoded_bgra_sha256'] for j in group.values()})==1,
         'different decoded bytes in blank layers on the same canvas')
    pairs = []
    need(set(prep['adjacency'])=={a for a,_ in group},'foreign absent actor roster')
    for actor,edges in prep['adjacency'].items():
        need(edges and P.hx(prep['skeleton_sha'][actor]),'empty canonical joint roster')
        for e in edges:
            u,v = e['child'],e['parent']
            need(v and v!=u and e['joint'] and e['kind'] in ('shared-native-joint','ancestor-frame-attachment')
                 and (actor,u) in group and (actor,v) in group,'unresolved absent joint')
            ids = [group[actor,n]['id'] for n in (u,v)]
            scope = dict(edge=e,actor=actor,shot=shot,i=tick,skeleton_sha256=prep['skeleton_sha'][actor],
                         jobs=ids,cels=[P.pin(rows[i][1]) for i in ids],
                         decoded_bgra_sha256=[rows[i][2]['decoded_bgra_sha256'] for i in ids])
            pairs.append((':'.join((actor,u,v,e['joint'])),scope))
    need(pairs and len({name for name,_ in pairs})==len(pairs),'missing or repeated absent joint')
    return pairs


def absent_frame(m,prep,rows,rates,q):
    """A zero-count frame still owes real joint pairs and all-channel witnesses."""
    if any(r['verdict']=='FAIL' for r in q['findings']):
        return q
    if q.get('required_join_count') or q.get('findings'):
        need(q['coverage_complete'] is True and q['missing_job_ids']==[]
             and q['measured_join_count']==sum(bool(r.get('metrics')) for r in q['findings'])
             and q['required_join_count']==len(q['findings']),'incomplete native join accounting')
        return q
    pairs = absent_pairs(prep,rows,rates,q)
    need(m is not None,'current manifest required for actual blank witnesses')
    for j in prep['frames'][rates[0],q['shot'],q['i']].values():
        job,a,_,_ = rows[j['id']]
        need(RI.current(m,a['id'],P.CEL_KIND)==a,'stale absent cel')
        IO.witnessed_blank(m,a,job)
    findings = [P.CJ.issue('PASS',name,'both canonical layers independently witnessed absent and zero RGBA',
                           scope=scope) for name,scope in pairs]
    return dict(q,required_join_count=len(pairs),witnessed_absence_count=len(pairs),findings=findings)


def _finite(x):
    return type(x) in (int,float) and math.isfinite(x)


def _nonnegative(x):
    return _finite(x) and x>=0


def review_scope(row,jobset):
    """Only measured, finite two-layer findings may be sent for seam review."""
    scope = row['visual_scope']
    join = scope['join']
    exact,metrics = join['exact'],join['metrics']
    edge = exact['edge']
    need(scope['rates'] and scope['rates']==sorted(set(scope['rates']),key=int)
         and set(scope['rates'])<={'24','48','60'}
         and type(exact['i']) is int and exact['i']>=0 and type(exact['drawn_i']) is int and exact['drawn_i']>=0
         and all(exact['i']*int(rate)%240==0 for rate in scope['rates'])
         and edge['child']!=edge['parent'] and edge['parent'] and edge['joint']
         and join['entity']==':'.join((exact['actor'],edge['child'],edge['parent'],edge['joint']))
         and _finite(exact['joint_depth_m']) and exact['joint_depth_m']>.05
         and all(len(exact[k])==n and all(_finite(x) for x in exact[k])
                 for k,n in (('joint_world_m',3),('joint_pixel',2))),
         'unresolved joint projection or frame')
    unit = '{}/{}/{}/{}'.format(scope['shot'],scope['native_tick'],','.join(scope['rates']),join['entity'])
    need(row['rule']=='CELV-05' and row['unit_id']==unit and row['evidence']['kind']=='proxy'
         and (row['units'],row['missing_units']) in (([unit],[]),([],[unit]))
         and P.same(scope['jobset'],jobset) and P.digest(scope)==row['visual_scope_sha256']
         and join['rule']=='CJQ-02' and join['verdict']=='NEEDS REVIEW'
         and scope['shot']==exact['shot'] and scope['native_tick']==exact['i']
         and exact['edge']['parent'] and exact['edge']['kind'] in
         ('shared-native-joint','ancestor-frame-attachment')
         and len(exact['jobs'])==len(set(exact['jobs']))==len(exact['alpha_sha256'])==2
         and all(P.hx(h) for h in [*exact['jobs'],*exact['alpha_sha256'],exact['skeleton_sha256']]),
         'missing or changed exact join scope')
    need(all(_nonnegative(metrics[k]) for k in ('gap_px','strong_gap_px','expected_gap_px',
             'actual_overlap_px','expected_overlap_px','uncovered_expected_bridge_share',
             'third_part_bridge_pixels','local_a_pixels','local_b_pixels','gap_limit_px'))
         and all(len(metrics[k])==2 and all(_nonnegative(x) for x in metrics[k])
                 for k in ('expected_joint_nearest_px','actual_joint_nearest_px'))
         and min(metrics['local_a_pixels'],metrics['local_b_pixels'])>0
         and type(metrics['eligible_geometric_failure']) is bool and metrics['gap_limit_px']>=4
         and metrics['uncovered_expected_bridge_share']<=1
         and metrics['both_connector_centres_lost'] is False
         and not (metrics['eligible_geometric_failure'] and metrics['expected_overlap_px']>=12
                  and metrics['uncovered_expected_bridge_share']>=.8 and metrics['gap_px']>metrics['gap_limit_px']),
         'unmeasured or uncertain joint remains blocked')


def evidence(rows,jobset,observations):
    """Canonical unsigned review content only. It is never acceptance."""
    need(rows and all(r['verdict']=='NEEDS REVIEW' for r in rows),'exact pending joins required')
    for row in rows:
        review_scope(row,jobset)
    answers = CO.evidence(rows,observations)
    need(all(not re.search(r'\b(unsure|uncertain|unknown|indeterminate)\b',r['observed'],re.I)
             for r in answers),'uncertain joint review')
    return [dict(r,rule=GATE) for r in answers]


def _signed(m,a,jobset,rows):
    from policy import POLICY
    need(all(r['units']==[r['unit_id']] and r['missing_units']==[] for r in rows),
         'missing exact native measurement')
    need(m is not None and a['kind']==P.RETURN_KIND and RI.current(m,a['id'],P.RETURN_KIND)==a
         and P.pin(RI.only(m,a,P.JOB_KIND))==jobset and POLICY['human'].get(GATE)=='reviewer',
         'current production drawing return and independent review policy required')
    verdict = RI.review(m,a,GATE,RULES,job_set=jobset)
    need(verdict.get('event'),'missing signed seam event')
    supplied = [{k:r[k] for k in ('unit','scope_sha256','verdict','observed')} for r in verdict['evidence']]
    need(P.same(evidence(rows,jobset,supplied),verdict['evidence']),'stale or incomplete signed seam review')
    return verdict['event'],{r['unit']:r for r in supplied}


def independent(c,m,a,jobset,findings,count):
    """Retain measured faults. Only a separate signed review answers measured seams."""
    if any(r['verdict']=='FAIL' for r in findings):
        return findings
    need(len(findings)==len({r['unit_id'] for r in findings})==count>0,
         'incomplete, extra or duplicate native joint findings')
    pending = [r for r in findings if r['verdict']!='PASS']
    if not pending:
        return findings
    try:
        # Consume the decision on the runner's actual manifest so its event
        # ledger persists, not on the gate's separate read-only snapshot.
        need(c is not None and m is not None and c.m.d==m.d and c.id==a['id'],
             'changed return manifest during seam review')
        event,answers = _signed(c.m,a,jobset,pending)
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OSError):
        # Missing exact independent observations cannot be resolved by a
        # generic finding waiver. Keep the original measured scope for review.
        return [r if r['verdict']=='PASS' else dict(r,units=[],missing_units=[r['unit_id']])
                for r in findings]
    result = []
    for row in findings:
        if row['verdict']=='PASS':
            result.append(row)
            continue
        answer = answers[row['unit_id']]
        signed = P.CVR.finding(c,'CELV-05',answer['verdict'],answer['observed'],answer['unit'],'proxy',
                               dict(scope_sha256=answer['scope_sha256'],exact=row['visual_scope']))
        result.append(dict(signed,review_event=event,review_scope_sha256=answer['scope_sha256']))
    return result


def replay(m,a,jobset,jobs,findings):
    """At the consumer, recheck review identity and current complete signed scope."""
    need(findings and len({r['unit_id'] for r in findings})==len(findings)
         and all(r['rule']=='CELV-05' and r['verdict']=='PASS' and r['entity']==a['id']
                 and r['visual_scope']['jobset']==jobset
                 and P.digest(r['visual_scope'])==r['visual_scope_sha256'] for r in findings),
         'missing or stale joint PASS')
    need(m is not None and RI.current(m,a['id'],P.RETURN_KIND)==a
         and P.pin(RI.only(m,a,P.JOB_KIND))==jobset,'stale joint return or job set')
    by = {j['id']:j for j in jobs['jobs']}
    reviewed = []
    for r in findings:
        scope = r['visual_scope']
        join = scope['join']
        exact = join['exact']
        edge = exact['edge']
        ids = exact['jobs']
        need(len(ids)==len(set(ids))==2 and join['verdict'] in ('PASS','NEEDS REVIEW')
             and edge['parent'] and edge['child']!=edge['parent']
             and edge['kind'] in ('shared-native-joint','ancestor-frame-attachment')
             and join['entity']==':'.join((exact['actor'],edge['child'],edge['parent'],edge['joint']))
             and r['unit_id']=='{}/{}/{}/{}'.format(scope['shot'],scope['native_tick'],','.join(scope['rates']),join['entity'])
             and r['units']==[r['unit_id']] and not r['missing_units'],'invalid joint pair or finding')
        for key,part in zip(ids,(edge['child'],edge['parent'])):
            j = by[key]
            need(j['actor']==exact['actor'] and j['part']==part and j['shot']==scope['shot']==exact['shot']
                 and j['i']==scope['native_tick']==exact['i']
                 and sorted((u['rate'] for u in j['uses']),key=int)==scope['rates'],
                 'foreign joint layer or frame')
            if r['evidence']['kind']=='measured':
                # _evidence has already required the current all-channel witnesses.
                IO.blank_scope(j)
        if r['evidence']['kind']!='measured':
            reviewed.append(r)
    if reviewed:
        event,answers = _signed(m,a,jobset,[dict(r,verdict='NEEDS REVIEW') for r in reviewed])
        need(all(r['review_event']==event and r['review_scope_sha256']==r['visual_scope_sha256']
                 and answers[r['unit_id']]['observed']==r['observed'] for r in reviewed),
             'changed independent seam review')
