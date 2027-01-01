"""Exact consecutive source context/state work, never inherited approval.

A current source panel may reassert a prior approved source-context fact,
explicitly supersede it, contradict it or say nothing about it. None of these
outcomes authorizes artwork, physical transition, identity guess or reuse.
The pure comparison accepts sealed caller-pinned requests; registered callers
must independently verify both original source packages and prior research.
"""
import argparse,sys
from pathlib import Path
from series import panel_state_scope as PS
from plan import readings as RD,schema as X
from plan.source_population_work import parse,canon,digest
FORMAT='recurring-source-state-work-1'
class Refused(ValueError):pass
def need(ok,why):
    if not ok:raise Refused(why)
def context(raw):
    q=parse(raw,'chapter request');c=RD.chapter_contract(q,q['text'])
    work=PS.scope(raw)
    w=c.get('world_reference');need(isinstance(w,dict) and w.get('format')=='authorized-series-context-1','exact permission-scoped catalog context needed')
    a=w['catalog_as_of'];hist={};active={}
    for field in ('facts','superseded'):
        for f in a[field]:
            need(f['id'] not in hist,'duplicate historical catalog identity')
            need(f['spans'] and all(type(s['chapter']) is int and 0<s['chapter']<=c['chapter'] and PS.sha(s['sha256']) for s in f['spans']) and f['established']==max(s['chapter'] for s in f['spans']),'malformed/future source span')
            hist[f['id']]=f
            if field=='facts':active[f['id']]=f
    return q,c,work,hist,active,a
def evidence(e):
    return {(x['chapter'],x['panel'],x['kind'],x['sha256']) for x in e['evidence']}
def labels(e):
    return {' '.join(s.casefold().split()) for s in [e.get('name'),*(e.get('aliases') or [])] if isinstance(s,str) and s.strip()}
def source_field(f,e):
    return f['kind']=='fact' and f['subject']==e['id'] and f['field'] in PS.entity_state_fields(e['kind'])
def follow(start,prior,history):
    """Exact current catalog chain rooted in immutable previous fact.
    Does not prove that the change is visible; caller binds current panel.
    Same-value fork or cycles are ambiguous, not resolved by newest file.
    """
    children={}
    for i,z in history.items():
        if z.get('kind')=='fact' and z.get('supersedes') is not None:children.setdefault(z['supersedes'],[]).append(i)
    seen=set();i=start;chain=[]
    while i not in seen and i in history:
        seen.add(i);z=history[i];chain.append(i)
        if i==prior['id']:return chain if z==prior else None
        old=z.get('supersedes')
        if old is None or old not in history or len(children.get(old,[]))!=1:return None
        o=history[old]
        if o.get('kind')!='fact' or (o.get('subject'),o.get('field'))!=(z.get('subject'),z.get('field')) or o['established']>z['established']:return None
        i=old
    return None

def compare(current_raw,previous_raw):
    cq,c,cw,C,A,ca=context(current_raw);pq,p,pw,P,B,pa=context(previous_raw)
    need((c['series_id'],c['edition'],c['variant'])==(p['series_id'],p['edition'],p['variant']),'foreign series, edition or variant')
    need(c['chapter']==p['chapter']+1,'exact immediate preceding chapter required; no gap/same/future context')
    curr=c['registry_context'];prev=p['registry_context'];global_holds=[];entities=[];rows=[]
    def hold(code,**kw):global_holds.append(dict(code=code,**kw))
    for stage,cat in [('previous',pa),('current',ca)]:
        for kind in ('blocked','refused','conflicts'):
            if cat.get(kind):hold('CATALOG_CONTEXT_UNRESOLVED',scope=stage,kind=kind,claims=cat[kind])
    for ident,old in P.items():
        if ident not in C or C[ident]!=old:hold('PREVIOUS_CATALOG_ASSERTION_MISSING_OR_REWRITTEN',fact_id=ident)
    old_occ={}
    for r in pw['occurrences']:
        if r['identity']=='SOURCE_LINKED_CANDIDATE':
            old_occ.setdefault((r['key']['kind'],r['key']['entity']),[]).append(r)
    cur_occ={}
    for r in cw['occurrences']:
        cur_occ.setdefault((r['key']['kind'],r['key']['entity']),[]).append(r)
    for ident,e in sorted(curr.items()):
        kind=e['kind']
        if kind not in PS.FIELDS:continue
        occ=cur_occ.get((kind,ident),[])
        # New labels which collide with a previously known ID are not
        # conclusive continuity or proof of another person/object.
        collisions=sorted(k for k,z in prev.items() if k!=ident and z['kind']==kind and labels(z)&labels(e))
        if collisions and occ:hold('AMBIGUOUS_RECURRING_NAME_OR_ALIAS',entity=ident,other_prior_ids=collisions)
        o=prev.get(ident)
        if not o:
            if occ and e.get('first_seen') not in (None,c['chapter']):hold('UNBOUND_HISTORICAL_IDENTITY',entity=ident)
            continue
        stable=bool(o['kind']==kind and o.get('status')==e.get('status')=='source-confirmed' and o.get('name') and e.get('name') and o.get('first_seen')==e.get('first_seen') and type(o.get('first_seen')) is int and 0<o['first_seen']<=p['chapter'] and evidence(o)<=evidence(e) and not collisions)
        name_changed=o.get('name')!=e.get('name') or set(o.get('aliases') or [])!=set(e.get('aliases') or [])
        if name_changed:stable=False # explicit identity adjudication required, not by aliases alone
        if not stable and occ:hold('RECURRING_IDENTITY_REVIEW_REQUIRED',entity=ident,kind=kind,anonymous=not(o.get('name') and e.get('name')),name_or_alias_changed=name_changed)
        prior=[f for f in B.values() if source_field(f,o)]
        # Previous raw last occurrence is a reference to the actual depicted
        # candidate, not proof of terminal/offscreen physical state.
        reference=old_occ.get((kind,ident),[])
        raw_refs=[dict(panel=r['key']['panel'],source=r['source'],claim=z) for r in reference for z in r['panel_claims']]
        entities.append(dict(entity=ident,kind=kind,identity='EXACT_RECURRING_NAMED_SOURCE_ID' if stable else 'HOLD',previous_registry_sha256=o['sha256'],current_registry_sha256=e['sha256'],prior_active_source_facts=prior,prior_occurrence_references=raw_refs,current_occurrence_keys=[r['key'] for r in occ],prior_approved_state_transferred=False))
        # Absence in the current chapter is not proof of death, healing,
        # removal, or ownership transfer; no occurrence is manufactured.
        fields={f['field'] for f in prior}|{r['claim']['field'] for r in raw_refs}
        for r in occ:
            local=r['panel_claims'];bound=stable and r['identity']=='SOURCE_LINKED_CANDIDATE'
            for field in sorted(fields|{v['field'] for v in local}):
                oldfacts=[f for f in prior if f['field']==field]
                oldrefs=[v for v in raw_refs if v['claim']['field']==field]
                here=[v for v in local if v['field']==field]
                history=[]
                if not bound:status='UNRESOLVED_RECURRING_OCCURRENCE_IDENTITY'
                elif not here:status='CURRENT_STATE_NOT_ESTABLISHED_NO_HISTORICAL_CARRY'
                elif len({X.sha(v['value']) for v in here})!=1 or len({X.sha(v['value']) for v in oldfacts})>1:status='CONFLICTING_SOURCE_STATE_CLAIMS'
                elif not oldfacts:
                    status='PRIOR_VISUAL_CANDIDATE_ONLY_CURRENT_REVIEW_REQUIRED' if oldrefs else 'NEW_CURRENT_SOURCE_STATE_CANDIDATE'
                elif any(C.get(v['id'])!=v for v in oldfacts):status='PRIOR_SOURCE_STATE_HISTORY_CHANGED'
                elif here[0]['value']==oldfacts[0]['value']:
                    # Reassertion is about current evidence scope, not old
                    # state approval. A superseded prior fact cannot be
                    # silently treated as still-current catalog truth.
                    # Same-value source assertion may explicitly supersede an
                    # older source fact; exact chain is still required.
                    for z in here:
                        if z['origin']!='CATALOG_FACT' or z['source']['established']!=c['chapter']:continue
                        for f in oldfacts:
                            chain=follow(z['source']['fact_id'],f,C)
                            if chain and len(chain)>1:history.append(dict(current=z['source']['fact_id'],previous=f['id'],chain=chain))
                    status='CURRENT_SOURCE_REASSERTION_CANDIDATE' if all(v['id'] in A or any(x['previous']==v['id'] for x in history) for v in oldfacts) or any(z['origin']=='CATALOG_FACT' and z['source']['historical_disposition']=='SUPERSEDED' for z in here) else 'CURRENT_REASSERTION_CONFLICTS_WITH_SUPERSEDED_CONTEXT'
                else:
                    candidates=[z for z in here if z['origin']=='CATALOG_FACT' and z['source']['established']==c['chapter']]
                    for z in candidates:
                        for f in oldfacts:
                            chain=follow(z['source']['fact_id'],f,C)
                            if chain and len(chain)>1:history.append(dict(current=z['source']['fact_id'],previous=f['id'],chain=chain))
                    if oldfacts and all(any(x['previous']==v['id'] for x in history) for v in oldfacts):
                        status='EXPLICIT_CURRENT_SOURCE_SUPERSESSION_CANDIDATE'
                    else:status='UNSUPPORTED_OR_CONTRADICTED_STATE_CHANGE_REVIEW'
                rows.append(dict(key=r['key'],field=field,status=status,previous_context_facts=oldfacts,previous_panel_references=oldrefs,current_panel_claims=here,current_source_sha256=r['source']['panel_sha256'],supersession_paths=history,selected_state=None,source_review_needed=True,physical_transition_proven=False,prior_approval_transferred=False))
    for ident,o in sorted(prev.items()):
        if o['kind'] in PS.FIELDS and ident not in curr:hold('PREVIOUS_SOURCE_ENTITY_MISSING_FROM_CURRENT_REGISTRY',entity=ident)
    # Anonymous/unbound figures/props must stay explicit even when no
    # repeated registry ID exists. Do not clone the previous actor.
    for r in cw['occurrences']:
        if r['identity']!='SOURCE_LINKED_CANDIDATE':hold('CURRENT_OCCURRENCE_IDENTITY_UNRESOLVED',key=r['key'])
    return dict(format=FORMAT,series_id=c['series_id'],edition=c['edition'],variant=c['variant'],previous_chapter=p['chapter'],chapter=c['chapter'],current_request_sha256=cq['request_sha256'],previous_request_sha256=pq['request_sha256'],current_bytes_sha256=digest(current_raw),previous_bytes_sha256=digest(previous_raw),status='HOLD' if rows or global_holds else 'NO_BOUNDED_RECURRING_STATE_WORK_FOUND',entities=entities,occurrences=rows,holds=global_holds,authority='EXACT_SOURCE_CONTEXT_COMPARISON_ONLY_NO_PRIOR_APPROVAL_OR_CURRENT_STATE_SELECTED',previous_approval_independently_verified=False,production_eligible=False)
def verify(current,previous,record):
    need(record==canon(compare(current,previous)),'recurring state source replay differs');return True
def main():
    p=argparse.ArgumentParser();p.add_argument('current',type=Path);p.add_argument('previous',type=Path);p.add_argument('--verify',type=Path);a=p.parse_args();c=a.current.read_bytes();b=a.previous.read_bytes()
    if a.verify:verify(c,b,a.verify.read_bytes())
    else:sys.stdout.buffer.write(canon(compare(c,b)))
if __name__=='__main__':main()
