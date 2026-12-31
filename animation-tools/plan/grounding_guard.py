"""Conservative independent lexical/role checks for story-reading-1.

Consumes records already parsed by readings.load; no source rewriting or choice
between readers. Findings are HOLDs in the same shape as readings.ground.
This is not a natural-language semantic oracle. In particular, positive lexical
evidence cannot establish arbitrary reference resolution, attachment or causal
reasoning. Unsupported constructions require independent semantic review.
"""
import re
try:
    from . import schema as X, story
except ImportError:
    import schema as X, story

KIND = {'person': 'character', 'thing': 'prop', 'surface': 'surface', 'place': 'place'}
# Explicit lexical synonyms not yet in the compact action library. These
# denote an action class only, not a manner, quantity or target.
LEXICAL_ALIASES={'guzzle':'drink','guzzles':'drink','guzzled':'drink','guzzling':'drink'}
WORDS = re.compile(r"[\w']+", re.UNICODE)
POINTING = set(story.PRON) | set(story.POSS) | set(story.SELF) | {'one','both','other','another','others'}
CAUSE = re.compile(r'\b(?:because(?: of)?|due to|as a result(?: of)?|therefore|consequently|so that|caused?|made|forced)\b', re.I)
# Directional polarity and action-derived result states, not generic stem overlap.
STATE_ACTION = {'open': ('open','opened'), 'close': ('closed','shut'),
                'stop': ('stopped','still'), 'fall': ('falling','fallen'),
                'sit': ('sitting','seated'), 'rise': ('standing','upright')}
OPPOSITE = {'open': {'closed','shut'}, 'close': {'open','opened'},
            'fall': {'standing','upright'}, 'sit': {'standing','upright'}}
CLAUSE = re.compile(r'[,;.!?]|\b(?:but|while|although|because|whereas|then|before|after)\b', re.I)
def words(s): return [w.lower() for w in WORDS.findall(s)]
def noun(s): return X.stem(words(s)[-1]) if words(s) else ''
def clause_at(line, a, b):
    lo, hi = 0, len(line)
    for m in CLAUSE.finditer(line):
        if m.end() <= a: lo = m.end()
        elif m.start() >= b:
            hi = m.start(); break
    return lo, hi

def evaluate(records, text):
    """Find explicit contradictions and unsupported claimed relations. Pure."""
    units = {u['id']: u['text'] for u in story.text_source(text)['units']}
    entities = {r['id']:r for r in records if r['type']=='entity'}
    events = {r['id']:r for r in records if r['type']=='event'}
    refs = [r for r in records if r['type']=='reference']
    mentions = {u:[] for u in units}
    findings=[]
    def hold(r, rel, why, reason='unsupported'):
        f=dict(unit=r['unit'],span=r['span'],words=r['quote'],relation=rel,why=why,reason=reason,record_id=r['id'])
        if f not in findings: findings.append(f)
    for r in entities.values():
        mentions[r['unit']].append((r['span'],[r['id']]))
    for r in refs:
        mentions[r['unit']].append((r['span'],r['means']))
        w=words(r['quote'])
        if not w or w[-1] in POINTING: continue
        candidates=[i for i,e in entities.items() if noun(e['name'])==noun(r['quote'])
                    and (e['unit'],e['span'][0]) <= (r['unit'],r['span'][0])]
        if len(candidates)==1 and r['means']!=candidates:
            hold(r,'reference',f'explicit noun names {candidates[0]}, not the declared referent')
    for e in events.values():
        line=units[e['unit']]; a,b=e['span']; verb=e['verb']
        library=X.ACTIONS[verb]
        kind='world' if e['actor']=='world' else KIND.get(entities[e['actor']]['what'])
        if kind not in library['actor']:
            hold(e,'actor',f'{kind} cannot be the actor of {verb} in the action contract')
        target=e.get('target')
        if target and KIND.get(entities[target]['what']) not in library['target']:
            hold(e,'target',f'{entities[target]["what"]} is not a target of {verb} in the action contract')
        tokens=[t for t in story.tokens(line) if a<=t.s and t.e<=b]
        matched=[t for t in tokens if verb in X.VERB_FORMS.get(t.l,()) or LEXICAL_ALIASES.get(t.l)==verb]
        # Explicit standing/leaning state as wait is legacy-compatible.
        if verb=='wait' and not matched:
            matched=[t for t in tokens if set(X.VERB_FORMS.get(t.l,())) & {'rise','sit','lie','kneel','crouch','lean'}]
        phrase=any(re.search(r'(?<!\w)'+r'\s+'.join(re.escape(w) for w in (p.split() if isinstance(p,str) else p))+r'(?!\w)',e['quote'],re.I)
                   for p in library.get('phrases',[]) if isinstance(p,(str,list)))
        if not matched and not phrase:
            hold(e,'event',f'quoted span contains no supported lexical action for {verb}')
            continue
        v=matched[0].s if matched else a
        lo,hi=clause_at(line,v,matched[0].e if matched else b)
        # Narrow, explicit subject window. Coordinated subjects are retained
        # when a conjunction directly separates their mention spans.
        before=[(s,ids) for s,ids in mentions[e['unit']] if lo<=s[0] and s[1]<=v]
        before.sort(key=lambda x:x[0][1])
        if kind!='world' and before:
            s,ids=before[-1]
            invalid_refs={f['record_id'] for f in findings if f['relation']=='reference'}
            if any(r['id'] in invalid_refs and r['unit']==e['unit'] and r['span']==s for r in refs):
                hold(e,'actor','pre-verb reference fails independent source identity grounding')
            s,ids=before[-1]; subjects=set(ids)
            for left,leftids in reversed(before[:-1]):
                if left==s or (left[1]<=s[0] and re.fullmatch(r'\s*(?:,\s*)?(?:and|&)\s*',line[left[1]:s[0]],re.I)):
                    subjects.update(leftids); s=left
                else: break
            # Prepositional noun before the verb can be a modifier, not subject.
            # No passive or subordinate-clause resolution by guessing.
            prefix=line[lo:v]
            if re.search(r'\b(?:by|was|were|been|being)\b',prefix,re.I) or re.search(r'\b(?:with|beside|near|under|over|in|on|at|of|from|to)\b',prefix,re.I):
                hold(e,'actor','subject attachment in this clause needs independent resolution','ambiguous')
            elif e['actor'] not in subjects:
                hold(e,'actor',f'explicit pre-verb mention resolves to {", ".join(sorted(subjects))}, not declared actor')
        elif kind!='world':
            hold(e,'actor','no explicit clause-local subject; inherited subject needs independent resolution','ambiguous')
        # Conjoined subject nouns may precede one action, but a conjunction
        # followed by another subject and lexical verb starts another clause.
        # This prevents stealing spatial predicates from the next action.
        for joined in re.finditer(r'\band\b',line[v:hi],re.I):
            j=v+joined.end()
            later=[t for t in story.tokens(line) if j<=t.s<hi and t.l in X.VERB_FORMS]
            if any(j<=s[0] and s[1]<=t.s for t in later for s,_ in mentions[e['unit']]):
                hi=v+joined.start();break
        for prep,ident in e['places']:
            # The actual predicate must occur right before the named local
            # mention; merely appearing anywhere in the sentence is not proof.
            attached=False
            for s,ids in mentions[e['unit']]:
                if ident not in ids or not (lo<=s[0] and s[1]<=hi): continue
                left=line[lo:s[0]]
                if re.search(r'(?<!\w)'+re.escape(prep)+r'\s*(?:the\s+|a\s+|an\s+)?$',left,re.I):
                    attached=True;break
            if not attached:
                hold(e,'place',f'no clause-local "{prep}" predicate attached to {ident}')
    for r in records:
        if r['type']=='state':
            ev=events.get(r['when']); value=' '.join(words(r['value']))
            line=units[r['unit']]; a,b=r['span']; lo,hi=clause_at(line,a,b)
            # Conflating "released X" and "holds nothing" is not evidence.
            if r['about']=='holding' and value in ('nothing','none','empty','empty hands'):
                if not re.search(r'\b(?:empty hands|hands? (?:are|is|were|was) empty|holding nothing|holds nothing)\b',line[lo:hi],re.I):
                    hold(r,'state','release of a specific object does not establish that every hand is empty')
            if ev and r['about'] in ('condition','posture','holding'):
                if r['of'] not in (ev['actor'],ev.get('target'),ev.get('receiver'),ev.get('giver')):
                    hold(r,'state','state entity is unrelated to the linked event')
                if r['about']=='condition' and ev['verb'] in ('open','close'):
                    if r['of']==ev.get('target') and value in OPPOSITE[ev['verb']]:
                        hold(r,'state','claimed result contradicts the linked state-changing action')
                    elif r['of']!=ev.get('target') and value in STATE_ACTION[ev['verb']]:
                        hold(r,'state','state-changing action applies to its target, not this entity')
                if r['unit'] != ev['unit']:
                    hold(r,'state','cross-unit state/event connection needs independent temporal evidence','ambiguous')
            # Adjectival state must attach to the named entity or explicitly
            # derived action, not another object's adjective in same sentence.
            derived=bool(ev and value in STATE_ACTION.get(ev['verb'],()) and
                         r['of']==(ev.get('target') if ev['verb'] in ('open','close') else ev['actor']) and r['unit']==ev['unit'])
            if r['about']=='condition' and not derived:
                vs=list(re.finditer(r'(?<!\w)'+re.escape(value)+r'(?!\w)',line[lo:hi],re.I)) if value else []
                local=[(s,ids) for s,ids in mentions[r['unit']] if lo<=s[0] and s[1]<=hi]
                # Adjacent adjective or simple copula, both bound to exact mention.
                linked=False
                for m in vs:
                    x,y=lo+m.start(),lo+m.end()
                    for s,ids in local:
                        if r['of'] not in ids: continue
                        if s[0]<=x and y<=s[1] or y<=s[0] and re.fullmatch(r'\s*',line[y:s[0]]) or s[1]<=x and re.fullmatch(r'\s+(?:is|was|are|were|remains?|became)\s+',line[s[1]:x],re.I):
                            linked=True
                if not linked:
                    hold(r,'state','condition lacks a source predicate attached to this entity')
        elif r['type']=='cause':
            a,b=events[r['cause']],events[r['effect']]
            if a['id']==b['id']:
                hold(r,'cause','event cannot cause itself')
            # The record quote itself must carry explicit causal evidence.
            # Broader logical inference is not the same as a source claim.
            if not CAUSE.search(r['quote']):
                hold(r,'cause','no explicit causal connective in the cited span; inference must stay unresolved','ambiguous')
            if a['unit']!=b['unit'] or a['unit']!=r['unit']:
                hold(r,'cause','cross-unit causation is not established by local lexical evidence','ambiguous')
            else:
                # Supported direct patterns: X because Y, because Y, X,
                # X therefore Y; no acceptance of reversed causal roles.
                line=units[r['unit']]; m=CAUSE.search(r['quote'])
                if m:
                    p=r['span'][0]+m.start(); q=r['span'][0]+m.end()
                    c,e=a['span'][0],b['span'][0]
                    marker=m.group().lower()
                    if marker.startswith(('because','due to')):
                        valid=(e<p<=c) or (p<=c<e and ',' in line[q:e])
                    elif marker in ('therefore','consequently','so that','as a result'):
                        valid=c<p<=e
                    else:
                        valid=False
                    if not valid:
                        hold(r,'cause','causal direction/attachment not established by supported explicit syntax','ambiguous')
    return findings

def linked_inflection(r, events):
    """Exact action-derived state, not arbitrary morphological similarity."""
    ev=next((e for e in events if e['id']==r['when']),None)
    return bool(ev and r['unit']==ev['unit'] and
        r['of']==(ev.get('target') if ev['verb'] in ('open','close') else ev['actor']) and
        ' '.join(words(r['value'])) in STATE_ACTION.get(ev['verb'],()))

def explicit_unique_reference(r, records):
    w=words(r['quote'])
    if not w or w[-1] in POINTING:return False
    candidates=[e['id'] for e in records if e['type']=='entity' and noun(e['name'])==noun(r['quote'])
                and (e['unit'],e['span'][0]) <= (r['unit'],r['span'][0])]
    return len(candidates)==1 and candidates==r['means']
