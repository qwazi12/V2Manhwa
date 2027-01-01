"""Bounded exact explicit numeric elapsed source order, not actual motion time."""
import re
ELAPSED=re.compile(r'(?P<n>[1-9][0-9]{0,5}) (?P<unit>second|seconds|minute|minutes|hour|hours|day|days) later',re.I)
def duration(quote):
    m=ELAPSED.fullmatch(quote.strip()) if type(quote) is str else None
    if not m:return None
    n=int(m['n']);u=m['unit'].lower()
    if (n==1)!=(not u.endswith('s')):return None
    return [n*{'second':1,'minute':60,'hour':3600,'day':86400}[u.rstrip('s')],1]
def prefix(line):
    m=ELAPSED.match(line)
    return m if m and duration(m.group()) is not None and re.match(r',\s+',line[m.end():]) else None
def valid(record,units,events,relations):
    """Only one event in each immediately neighbouring original unit.
    The exact prefix states event-to-event source order; no inferred cause,
    transit, action duration, or physical continuity of the cut."""
    u=record.get('unit');line=units.get(u,'');m=prefix(line)
    if not m or record.get('type')!='order' or record.get('relation')!='before' or record.get('span')!=list(m.span()) or record.get('quote')!=m.group():return False
    us=list(units);at=us.index(u)
    if not at:return False
    a=[e for e in events if e['unit']==us[at-1]];b=[e for e in events if e['unit']==u]
    if len(a)!=1 or len(b)!=1 or record.get('first')!=a[0]['id'] or record.get('second')!=b[0]['id']:return False
    return len([q for q in relations if q.get('type')=='order' and q.get('unit')==u and (duration(q.get('quote')) is not None or q.get('second')==b[0]['id'])])==1

def chapter_hold(record,chapter_request):
    # Chapter chronology has its own canonical panel/scene source scope;
    # typed-story elapsed approval cannot silently authorize it.
    return chapter_request is not None and record.get('type')=='order' and duration(record.get('quote')) is not None
