"""Bounded source population cardinality, not crowd animation or casting.
A quantified source noun identifies distinct anonymous member slots, not
personal names, voices, appearance, or interchangeable poses. Unquantified
collectives/indefinite plurals retain a diagnostic marker, never a body count.
"""
import re

GROUPS={'crowd','group','family','people'}
NUM=dict(zip('one two three four five six seven eight nine ten'.split(),range(1,11)))
TOKEN=re.compile(r"[A-Za-z]+(?:'[A-Za-z]+)?|\d+")

def _noun(name,stem):
    words=[w for w in TOKEN.findall(name.lower()) if not w.isdigit()]
    return stem(words[-1]) if words else ''

def classify(text,span,name,stem,known_people=()):
    """Recognize only contiguous introducing noun phrase with exact head.
    A numeric adjective on another noun is not a population measurement.
    """
    n=_noun(name,stem);lo,hi=span;tokens=list(TOKEN.finditer(text))
    # The exact entity quote must include the head; do not guess from a
    # number elsewhere or from a nearby unrelated person.
    heads=[(i,t) for i,t in enumerate(tokens) if lo<=t.start()<t.end()<=hi and stem(t[0].lower())==n]
    if len(heads)!=1:return None
    i,t=heads[0];head=t[0].lower();plural=head=='people' or head!=n and (not t[0][0].isupper() or n in known_people)
    vague=False
    # Quantity must be in the quote and the NP immediately preceding the
    # head, or immediately before a clipped quote. No crossing punctuation.
    q=None;start=t.start()
    for j in range(i-1,max(-1,i-5),-1):
        z=tokens[j];w=z[0].lower();gap=text[z.end():tokens[j+1].start()]
        if not gap.isspace():break
        if w in NUM or w.isdigit():q=NUM[w] if w in NUM else int(w);start=z.start();break
        if w in ('some','many','several','these','those'):vague=True;break
        if z.start()<lo or w in ('a','an','the','and','of','in','on','at','with','by','to'):break
        # Only tokens inside the exact introducing quote can stand between
        # the number and its noun. If the quote is broad, refuse a verb-like
        # or unrelated prefix instead of borrowing another number.
        if not re.fullmatch(r'[A-Za-z]+',w):break
    # A crowd/group/family noun does not quantify individuals even when a
    # numeral counts groups. `people` with an explicit numeral is a roster.
    if n in GROUPS-{'people'} or q is None and (n=='people' or plural or vague):
        return dict(kind='UNRESOLVED_POPULATION',span=[lo,hi],quote=text[lo:hi],expected=None)
    if q is not None and (q>1 or head!=n or n=='people'):
        return dict(kind='EXACT_QUANTIFIED_MEMBERS' if (head!=n or n=='people') and 1<=q<=8 else 'UNSUPPORTED_POPULATION_COUNT',span=[start,t.end()],quote=text[start:t.end()],expected=q)
    return dict(kind='SINGLE_ACTOR_MENTION',span=[t.start(),t.end()],quote=t[0],expected=1)

def roster(source,actors,stem,*,raw=False,known_people=()):
    units={u['id']:u['text'] for u in source['units']};cohorts={};holds=[]
    for a in actors:
        p=a if raw else a.get('prov',{});u=p.get('unit');s=p.get('span');quote=p.get('quote')
        if u not in units or not isinstance(s,list) or len(s)!=2 or not all(type(x) is int for x in s) or not 0<=s[0]<s[1]<=len(units[u]) or units[u][slice(*s)]!=quote:continue # independent provenance gate
        c=classify(units[u],s,a['name'],stem,known_people)
        if not c:continue
        key=(u,*c['span']);row=cohorts.setdefault(key,dict(**c,unit=u,members=[],counts=[]));row['members'].append(a['id']);row['counts'].append(a.get('count') if not raw else None)
    # Independent zero-member check for a bounded introducing numeral+noun
    # at the start of a clause. Readers cannot make the entire population
    # disappear by failing to return even one matching entity. Existing
    # source reference expressions ('the two guards') are not new cohorts.
    for u,text in units.items():
        tokens=list(TOKEN.finditer(text))
        for i,t in enumerate(tokens[:-1]):
            w=t[0].lower();n=NUM.get(w,int(w) if w.isdigit() else 0);h=tokens[i+1];head=h[0].lower();singular=stem(head)
            if n<2 or not text[t.end():h.start()].isspace() or (singular not in known_people and singular not in GROUPS) or (head==singular and singular!='people'):continue
            if i and tokens[i-1][0].lower() in ('the','these','those','both','their','our','his','her'):continue
            if i and not any(c in ',;.' for c in text[tokens[i-1].end():t.start()]) and tokens[i-1][0].lower()!='and':continue
            span=[t.start(),h.end()];key=(u,*span)
            if key in cohorts:continue
            c=classify(text,span,head,stem,known_people)
            if c:cohorts[key]=dict(**c,unit=u,members=[],counts=[])
    for row in cohorts.values():
        expected=row['expected'];known=row['kind'] in ('EXACT_QUANTIFIED_MEMBERS','SINGLE_ACTOR_MENTION')
        why=None
        if not known:why='population count and distinct individual identities are unresolved; no default crowd size or shared body'
        elif len(row['members'])!=expected:why=f'source population names {expected} member slot(s), reader/plan has {len(row["members"])}; no omitted or duplicate actors'
        elif not raw and any(type(n) is not int or n!=1 for n in row['counts']):why='each exact population member must have one individually distinct body, not a collective count'
        row['status']='HOLD' if why else 'EXACT_SOURCE_MEMBER_ROSTER'
        row['why']=why
        if why:holds.append(dict(unit=row['unit'],words=row['quote'],why=why,kind='unread',reason='ambiguous' if not known else 'unsupported'))
    return list(cohorts.values()),holds

def group_actions(source,population,events,forms,*,raw=False):
    """For an exact clause-leading quantified subject immediately followed
    by a recognized verb, each member owes a distinct source action. This
    is not a physical pose or a voice assignment. Unquantified groups are
    already held and more complex clauses remain independent reader scope.
    """
    units={u['id']:u['text'] for u in source['units']};rows=[];holds=[]
    for g in population:
        if g['kind']!='EXACT_QUANTIFIED_MEMBERS':continue
        text=units[g['unit']];lo,hi=g['span'];prefix=text[:lo].rstrip()
        if prefix and prefix[-1] not in ',;.!?':continue
        m=re.match(r'\s+([A-Za-z]+)',text[hi:]);
        if not m:continue
        word=m[1];verbs=set(forms.get(word.lower(),()))
        if not verbs:continue
        span=[hi+m.start(1),hi+m.end(1)];all_events=[]
        for e in events:
            p=e if raw else e.get('prov',{});s=p.get('span')
            if p.get('unit')!=g['unit'] or not isinstance(s,list) or len(s)!=2 or not s[0]<=span[0]<span[1]<=s[1]:continue
            if e.get('read_as',e.get('verb')) not in verbs or (not raw and e.get('role','told')!='told'):continue
            if e.get('actor') in g['members']:all_events.append(e)
        by={w:[e['id'] for e in all_events if e['actor']==w] for w in g['members']}
        why=None
        if g['status']!='EXACT_SOURCE_MEMBER_ROSTER' or len(g['members'])!=g['expected'] or any(len(ids)!=1 for ids in by.values()) or len({e['id'] for e in all_events})!=len(all_events):why='explicit quantified subject action lacks one distinct exact source event for each member'
        if any(e.get('read_as',e.get('verb')) in ('speak','shout') for e in all_events):why='collective speech does not establish distinct voices, shared choral timing, or individual lip/pose treatment; independent source performance disposition required'
        rows.append(dict(unit=g['unit'],population_span=g['span'],verb_span=span,verb_quote=word,members=by,authority='SOURCE_ACTION_ROSTER_ONLY',individual_pose_voice_approved=False,status='HOLD' if why else 'EXACT_SOURCE_GROUP_ACTION_ROSTER',why=why))
        if why:holds.append(dict(unit=g['unit'],words=text[lo:span[1]],why=why,kind='unread',reason='unsupported'))
    return rows,holds
