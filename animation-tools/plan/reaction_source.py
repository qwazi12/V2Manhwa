"""Source reaction dispositions separate a told event from a told cause.
Timing, actor-matching, and camera focus never establish causal attachment.
The exact source relation ledger is still independently compared upstream;
this module validates the bounded syntax and preserves remaining holds.
"""
import copy,re

DIRECTED={'nod','smile','wave','look','speak','shout','shake_head','laugh'}

class Refused(ValueError):pass

def _span(prov,units):
    u=prov.get('unit');s=prov.get('span');q=prov.get('quote')
    if u not in units or not isinstance(s,list) or len(s)!=2 or any(type(k) is not int for k in s) or not isinstance(q,str) or not q or not 0<=s[0]<s[1]<=len(units[u]) or units[u][slice(*s)]!=q:
        raise Refused('source reaction span differs from exact unit')
    return u,s

def cause_rows(source,relations,actions):
    """Only exact local grounded cause syntax; unsupported syntax retained
    as unresolved source evidence, never silently dropped or promoted.
    """
    units={u['id']:u['text'] for u in source['units']};E={a['event']:a for a in actions if a['role']=='told'};out=[];seen=set()
    for r in relations:
        if r['type']!='cause':continue
        u,s=_span(r,units);pair=(r['cause'],r['effect'])
        if pair in seen or pair[0]==pair[1]:raise Refused('duplicate or self source causal relation')
        seen.add(pair);a,b=[E.get(k) for k in pair];syntax=False
        if a and b:
            ua,sa=_span(a['prov'],units);ub,sb=_span(b['prov'],units)
            if ua==ub==u:
                m=re.search(r'\b(?:because(?: of)?|due to|therefore|consequently|so that|as a result)\b',r['quote'],re.I)
                if m:
                    p=s[0]+m.start();q=s[0]+m.end();c,e=sa[0],sb[0];marker=m.group().lower()
                    syntax=(e<p<=c or (p<=c<e and ',' in units[u][q:e])) if marker.startswith(('because','due to')) else c<p<=e
        out.append(dict(source=copy.deepcopy(r),cause_action=a['id'] if a else None,effect_action=b['id'] if b else None,origin=a['actor'] if a else None,actor=b['actor'] if b else None,authority='EXACT_CAUSAL_SOURCE_ASSERTION' if syntax else 'UNRESOLVED_SOURCE_CAUSE',perception_approved=False,physical_approved=False))
    for b in E.values():
        selected=[q for q in out if q['effect_action']==b['id']]
        if selected and b.get('because_of') is not None and b['because_of'] not in {q['cause_action'] for q in selected}:raise Refused('told action causal link contradicts exact source relation')
    return out

def disposition(a,b,causes):
    """Classify one possible answer. No told cause inferred from time."""
    if b is None:return 'UNRESOLVED'
    if b['role']!='told':
        return 'INFERRED_REVIEW' if b.get('because_of')==a['id'] or any(r['type']=='answers' and r['to']==a['id'] for r in b.get('relations',[])) else 'UNRELATED'
    candidates=[r for r in causes if r['effect_action']==b['id']]
    if candidates:
        exact=[r for r in candidates if r['cause_action']==a['id']]
        if not exact:return 'UNRELATED'
        return 'SOURCE_EXPLICIT_CAUSE' if len(candidates)==len(exact)==1 and exact[0]['authority']=='EXACT_CAUSAL_SOURCE_ASSERTION' else 'UNRESOLVED_SOURCE_CAUSE'
    # A specifically other-directed interpersonal response cannot stand in
    # for an unspecified reflex to the origin simply because times overlap.
    if b['verb'] in DIRECTED and a['actor']!='world' and any(b.get(k) not in (None,a['actor']) for k in ('target','recipient')):return 'UNRELATED'
    if b.get('because_of') not in (None,a['id']):return 'UNRELATED'
    return 'TOLD_ACTION_CAUSAL_LINK_UNRESOLVED'
