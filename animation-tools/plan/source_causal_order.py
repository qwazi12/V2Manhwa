"""Narrow explicit adjacent event causal language; not a physical mechanism."""
import re
try:from . import source_elapsed as EL
except ImportError:import source_elapsed as EL
CAUSE=re.compile(r'as a result of that (?P<action>[a-z]{2,30})',re.I)
def prefix(line):
    e=EL.prefix(line);offset=e.end()+re.match(r',\s+',line[e.end():]).end() if e else 0
    m=CAUSE.match(line,offset)
    return m if m and re.match(r',\s+',line[m.end():]) else None
def valid(record,units,events,relations):
    u=record.get('unit');line=units.get(u,'');m=prefix(line)
    if not m or record.get('type')!='cause' or record.get('span')!=list(m.span()) or record.get('quote')!=m.group():return False
    order=list(units);i=order.index(u)
    if not i:return False
    a=[e for e in events if e['unit']==order[i-1]];b=[e for e in events if e['unit']==u]
    if len(a)!=1 or len(b)!=1 or record.get('cause')!=a[0]['id'] or record.get('effect')!=b[0]['id'] or m['action'].casefold()!=a[0].get('read_as',a[0]['verb']):return False
    # A duration prefix is never implicitly supplied by causal wording.
    if EL.prefix(line) and not any(EL.valid(q,units,events,relations) for q in relations if q.get('unit')==u):return False
    return len([q for q in relations if q.get('type')=='cause' and (q.get('unit')==u or q.get('effect')==b[0]['id'])])==1
def chapter_hold(record,chapter_request):
    return chapter_request is not None and record.get('type')=='cause' and bool(CAUSE.fullmatch(record.get('quote','')))
