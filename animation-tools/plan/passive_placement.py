"""Bounded, source-exact opening passive prop support. No metric geometry,
contact, load, ownership, dynamic placement, or artistic proof is inferred.
"""
import re
# Deliberately no conjunction, uncertainty, pronoun, implicit noun or travel.
PATTERN=re.compile(r"\s*(?:(?P<locprep>in|at|inside)\s+(?:a|an|the)\s+(?P<location>[a-z][a-z-]*)\s*,\s*)?(?P<clause>(?P<ta>a|an|the)\s+(?P<target>[a-z][a-z-]*)\s+(?P<copula>is|was)\s+(?P<prep>on)\s+(?P<sa>a|an|the)\s+(?P<support>[a-z][a-z-]*))\s*\.?\s*",re.I)
def match(text):
    m=PATTERN.fullmatch(text)
    if not m:return None
    result={**{k:m.group(k).casefold() for k in ('ta','target','copula','prep','sa','support')},**{k+'_span':list(m.span(k)) for k in ('clause','target','support','copula','prep','ta','sa')}}
    if m.group('location'):result.update(location=m.group('location').casefold(),locprep_span=list(m.span('locprep')),location_span=list(m.span('location')))
    return result
def relation(unit,text,match_,target):
    a,b=match_['clause_span']
    return dict(type='state',unit=unit,quote=text[a:b],span=[a,b],of=target,about='place',value='on '+match_['support'],when='start')
def candidate(r):
    return r.get('type')=='state' and r.get('about')=='place' and isinstance(r.get('value'),str) and r['value'].casefold().startswith('on ')
def resolve(source,r,props,events):
    """Only one exact source clause and two unique named registered props,
    before any action. Definite article requires a source-established earlier
    identity, never an assumed unseen prop. Returns hold reason otherwise."""
    units={u['id']:u['text'] for u in source['units']};order={u['id']:n for n,u in enumerate(source['units'])}
    text=units.get(r.get('unit'));m=match(text) if text is not None else None
    if not m or r.get('when')!='start' or r.get('span')!=m['clause_span'] or r.get('quote')!=text[slice(*m['clause_span'])] or r.get('value','').casefold()!='on '+m['support']:
        return None,'passive support requires one exact opening copula ON clause and source span'
    at=order[r['unit']]
    if any(order.get(e.get('unit'),-1)<=at for e in events):return None,'passive placement is not a proved opening state; no temporal relocation inferred'
    names=lambda n:[q for q in props if q.get('name','').casefold()==n]
    t,s=names(m['target']),names(m['support'])
    if len(t)!=1 or len(s)!=1 or t[0]['id']==s[0]['id'] or t[0]['id']!=r.get('of') or s[0].get('kind')!='fixed' or t[0].get('kind')=='worn':
        return None,'passive support identities are unknown, ambiguous, incompatible or not the named fixed support'
    for row,art in ((t[0],m['ta']),(s[0],m['sa'])):
        prior=row.get('prov',{}).get('unit')
        if art=='the' and not (prior in order and order[prior]<at):return None,'definite passive object/support has no exact earlier source identity'
        if art!='the' and prior!=r['unit']:return None,'indefinite passive object/support does not have a distinct introduction here'
    return dict(unit=r['unit'],span=m['clause_span'],quote=r['quote'],target=t[0]['id'],support=s[0]['id'],target_span=m['target_span'],support_span=m['support_span'],word_spans=[m['copula_span'],m['prep_span']],authority='OPENING_SOURCE_RELATION_ONLY_NO_METRIC_CONTACT'),None
def collect(source,relations,props,events):
    hits=[];bad=[]
    for r in relations:
        if not candidate(r):continue
        c,why=resolve(source,r,props,events)
        if c:hits.append(c)
        else:bad.append(dict(unit=r['unit'],words=r['quote'],reason='unsupported',kind='unread',why=why))
    for c in hits[:]:
        if sum(x['target']==c['target'] for x in hits)>1 or any(x['target']==c['support'] for x in hits):
            bad.append(dict(unit=c['unit'],words=c['quote'],reason='ambiguous',kind='unread',why='duplicate, conflicting or nested passive support source relations'))
    invalid={q['unit'] for q in bad}
    return [q for q in hits if q['unit'] not in invalid],bad

def missing_named_clause(source,props,claims):
    """Exact passive wording on already named props cannot silently lose its
    state relation on a re-sealed/manual plan. No hypothesis from unknown nouns."""
    names={q.get('name','').casefold() for q in props}
    done={q['unit'] for q in claims}
    return [u['id'] for u in source['units'] if u['id'] not in done and (m:=match(u['text'])) and {m['target'],m['support']}<=names]
