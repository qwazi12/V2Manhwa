"""Bounded source-only lexical weather subject accounting.

A named world actor is not permission to bind arbitrary nearby precipitation
words or a physical location. Require one exact subject and predicate in the
independently quoted positive event clause. This is not meteorology, timing,
material, location inference or an approval of native physical effects.
"""
import re
try:from . import schema as X,story
except ImportError:import schema as X,story
VERSION='weather-source-subject-1'
SUBJECTS={
    'rain':{'rain','rainfall','downpour','precipitation'},
    'snow':{'snow','snowfall'},
    'rain_stop':{'rain','rainfall','downpour','precipitation','snow','snowfall'},
    'runoff':{'water','rainwater','runoff','drops','droplets','puddle'},
}
ARTICLES={'the','a','an'}
AUX={'is','was','has','had','been','were','have'}
# Some explicit modifiers are independently read as manner. Never infer them.
NEG={'no','not','never','neither','nothing','without','cannot',"can't","doesn't","didn't","isn't","wasn't","hasn't","hadn't"}
def exact(line,event):
    """Return exact token spans only for the bounded independent source clause.

    Unknown lexical syntax remains unaccounted rather than accepted by matching
    a rain word anywhere in the sentence. A same-sentence observation of a
    different grammatical subject is deliberately held pending precise reading.
    """
    if type(line) is not str or type(event) is not dict or not isinstance(event.get('id'),str) or not event['id']:return None
    v=event.get('verb');a=event.get('actor');span=event.get('span');quote=event.get('quote')
    if a!='world' or v not in SUBJECTS or type(span) is not list or len(span)!=2 or any(type(i) is not int for i in span) or not 0<=span[0]<span[1]<=len(line) or line[slice(*span)]!=quote:return None
    start,end=span;prefix=line[:start].strip()
    # A source event quoted at a clear clause start; no inferred observation
    # from "the actor stopped the rain" or "he imagined water drips".
    # An omitted article is harmless; an explicit fronted locative is handled
    # independently by the actual reading location grammar, not here.
    if prefix and prefix.casefold() not in ARTICLES and not prefix.endswith(('.', ';','!','?')):return None
    # Reject polarity in the actual same clause even if the reader quote
    # ended before it. Existing ground also independently holds negation.
    remainder=re.split(r'[.!?;,]|\b(?:and|but|then)\b',line[end:],maxsplit=1,flags=re.I)[0]
    if any(t.l in NEG for t in story.tokens(remainder)):return None
    ts=story.tokens(quote,start)
    if not ts or any(t.k!='w' for t in ts):return None
    k=1 if ts[0].l in ARTICLES else 0
    if k>=len(ts) or ts[k].l not in SUBJECTS[v]:return None
    sub=ts[k];k+=1
    how={w.casefold() for w in event.get('how',[]) if isinstance(w,str)}
    while k<len(ts) and ts[k].l in AUX|how and ts[k].l not in NEG:k+=1
    if k>=len(ts) or any(t.l in NEG for t in ts):return None
    # Exact single-word lexical predicate or exact action-library phrase.
    tail=[t.l for t in ts[k:]];first=ts[k]
    n=1 if v in X.VERB_FORMS.get(first.l,()) else 0
    for phrase in X.ACTIONS[v].get('phrases',[]):
        if tail[:len(phrase)]==phrase:n=max(n,len(phrase))
    if not n:return None
    # The independent verb quote may stop before source modifiers/locative,
    # but it cannot cover a second event or an unsupported extra proposition.
    suffix=ts[k+n:]
    if suffix and not all(t.l in how for t in suffix):
        # A declared exact source locative/other physical contextual phrase
        # may be included in the quote. Do not mark its tokens here; original
        # independent named-entity/locative grounding remains mandatory.
        preps=[w.casefold().split() for w,i in event.get('places',[]) if isinstance(w,str)]
        if not any([x.l for x in suffix[:len(p)]]==p and len(suffix)>len(p) for p in preps):return None
        if any(t.l in NEG or t.l in X.VERB_FORMS for t in suffix):return None
    return dict(subject=[sub.s,sub.e],predicate=[[t.s,t.e] for t in ts[k:k+n]],event=event['id'],verb=v,authority='EXACT_SOURCE_WEATHER_CLAUSE_ONLY')
