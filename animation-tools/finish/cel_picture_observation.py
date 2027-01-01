"""Independent reviewer picture observation on exact current native cel pixels.

Reviewer metadata is signed on existing artifact, not a new source root. No
image/model invocation, no owner or reviewer signature creation, no copied
renderer labels. Uncertain or missing reviewer observations remain blocking.
"""
from finish import cel_visual_review as CVR,cel_on_record as CEL
from finish import cel_review_identity as RI
from motion import worker as W
GATE='cel-picture-review';RULES='cel-picture-review-2'
class Held(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def roster(rows):
    selected=[r for r in rows if r['verdict']=='NEEDS REVIEW' and r['evidence']['kind']=='proxy']
    out=[dict(unit=r['unit_id'],scope_sha256=r['visual_scope_sha256']) for r in selected]
    need(len({r['unit'] for r in out})==len(out),'duplicate visual scope unit');return sorted(out,key=lambda r:r['unit'])
def evidence(rows,observations):
    """Unsigned template for independent human reviewer only; no authority."""
    required=roster(rows)
    need(type(observations) is list and len(observations)==len(required),'complete independent observed unit roster required')
    out=[]
    for x in observations:
        need(type(x) is dict and set(x)=={'unit','scope_sha256','verdict','observed'} and x['verdict']=='PASS' and type(x['observed']) is str and 8<=len(x['observed'].strip())<=1000,'each actual visual observation must explicitly pass, not unknown')
        out.append(dict(rule=GATE,verdict='PASS',observed=x['observed'],unit=x['unit'],scope_sha256=x['scope_sha256']))
    out.sort(key=lambda r:r['unit'])
    need([dict(unit=x['unit'],scope_sha256=x['scope_sha256']) for x in out]==required,'wrong exact image/source/pose scope or incomplete reviewer units')
    return out
def apply(c,j,a,measure,rows):
    """Review current actual decoded unit scopes. Never waive measured FAIL."""
    wanted=roster(rows)
    if not wanted:return rows
    try:
        need(a.get('kind')==RI.PC.CEL_KIND,'wrong current production picture review artifact')
        v=RI.review(c.m,a,GATE,RULES,job=j)
        supplied=[{k:e[k] for k in ('unit','scope_sha256','verdict','observed')} for e in v['evidence']]
        need(v['evidence']==evidence(rows,supplied),'malformed current exact independent reviewer evidence')
    except Exception:
        return rows+[CVR.finding(c,'CELV-07','NEEDS REVIEW','current independent cel picture observations missing or ambiguous; generic reviewer waiver is not sufficient',j['id']+'/independent-picture','declared')]
    by={e['unit']:e for e in v['evidence']};out=[]
    for r in rows:
        if r['verdict']=='NEEDS REVIEW' and r['unit_id'] in by and r['evidence']['kind']=='proxy':
            e=by[r['unit_id']]
            out.append({**r,'verdict':'PASS','observed':e['observed'],'review_event':v['event'],'review_scope_sha256':e['scope_sha256']})
        else:out.append(r)
    out.append(CVR.finding(c,'CELV-07','PASS','complete current independently signed picture observations on exact decoded pixels and source scope; not a renderer self-report',j['id']+'/independent-picture','proxy'))
    return out
