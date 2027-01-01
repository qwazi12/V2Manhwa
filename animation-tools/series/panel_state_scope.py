"""Per-occurrence chapter state procurement, not a visual state approval.

The as-of catalog and registry are chapter-bounded evidence inventories, not
a commitment that a current outfit/injury/prop condition applies to every
panel. A previous costume may be a useful reference, but never silently
fills a different occurrence. Both active and superseded facts retain their
historical panel scope (a change later in a chapter need not rewrite earlier
depictions). No new identity, contact, damage, repair or state is invented.
"""
import argparse,sys
from pathlib import Path
from plan import readings as RD,schema as X
from plan.source_population_work import parse,canon,digest
from series import catalog as CAT
FORMAT='chapter-panel-state-work-1'
# No free text semantic inference. Only explicitly named source fields are
# treated as state claims, with exact values, not normalized equivalents.
FIELDS={
 'character':{'costume','clothing','outfit','injury','injuries','condition','state','appearance','health','held_prop','inventory'},
 'prop':{'condition','state','damage','owner','ownership','holder','attachment','color','colour','material','appearance'},
}
class Refused(ValueError):pass
def need(ok,why):
    if not ok:raise Refused(why)
def meaningful(v):
    return v is not None and v!='' and v!=[] and v!={}
def sha(v):
    return isinstance(v,str) and len(v)==64 and all(c in '0123456789abcdef' for c in v)
def entity_state_fields(kind):return FIELDS.get(kind,set())
def scope(request_raw):
    q=parse(request_raw,'chapter request');ctx=RD.chapter_contract(q,q['text'])
    ch=ctx['chapter'];sid=ctx['series_id'];entries=ctx['registry_context']
    need(type(ch) is int and ch>=1 and isinstance(sid,str) and sid,'invalid chapter scope')
    panels={p['panel']:p for p in ctx['panels']}
    def verify_panel_hash(ev,kind):
        p=panels.get(ev['panel']);need(p is not None,'foreign current state panel')
        expected={'crop':p['crop_sha256'],'record':p['description_record_sha256']}[kind]
        need(sha(expected) and ev['sha256']==expected,'stale current state evidence')
    for i,e in entries.items():
        need(e['kind'] in ('character','prop','costume','location','effect'),'unknown registry kind')
        for ev in e['evidence']:
            need(type(ev['chapter']) is int and 0<ev['chapter']<=ch and ev['kind'] in ('crop','record') and sha(ev['sha256']),'future/malformed registry state evidence')
            if ev['chapter']==ch:verify_panel_hash(ev,ev['kind'])
        if e['kind']=='costume':
            need(e.get('owner') in entries and entries[e['owner']]['kind'] in ('character','prop') and meaningful(e.get('state')),'costume identity lacks exact character or prop owner/state')
    facts=[];world=ctx.get('world_reference')
    if isinstance(world,dict) and world.get('format')=='authorized-series-context-1':
        a=world['catalog_as_of']
        need(a['format']==CAT.ASOF and a['series_id']==sid and a['chapter']==ch and a['answer_sha256']==CAT.sha_obj({k:v for k,v in a.items() if k!='answer_sha256'}),'stale or foreign catalog')
        seen=set()
        for disposition,rows in [('ACTIVE',a['facts']),('SUPERSEDED',a['superseded'])]:
            for f in rows:
                need(f['id'] not in seen,'duplicate catalog fact identity');seen.add(f['id'])
                if f['kind']!='fact':continue
                ident=f['subject'];e=entries.get(ident)
                if e is None or f['field'] not in entity_state_fields(e['kind']):continue
                need(f['spans'] and all(type(s['chapter']) is int and 0<s['chapter']<=ch and sha(s['sha256']) for s in f['spans']) and f['established']==max(s['chapter'] for s in f['spans']),'false fact horizon')
                for s in f['spans']:
                    if s['chapter']==ch and s['item'] in panels:
                        p=panels[s['item']]
                        need(s['sha256'] in (p['crop_sha256'],p['description_record_sha256']),'stale catalog panel state span')
                facts.append(dict(fact=f,disposition=disposition))
    rows=[];work=[]
    for p in ctx['panels']:
        if p['credit_only']:continue
        pid=p['panel'];analysis=p.get('analysis') or {}
        for kind,roster,raw_key in [('character',p['figures'],'characters'),('prop',[x for x in p['elements'] if x['kind']=='prop'],'elements')]:
            index=[x['index'] for x in roster];need(len(index)==len(set(index)) and all(type(i) is int and i>=0 for i in index),'duplicate/malformed occurrence indexes')
            counts={}
            for x in roster:
                if x.get('entity') is not None:counts[x['entity']]=counts.get(x['entity'],0)+1
            raw=analysis.get(raw_key) or []
            for x in roster:
                i=x['index'];ident=x.get('entity');e=entries.get(ident)
                valid=bool(e and e['kind']==kind and ident in (x.get('candidates') or []) and counts[ident]==1 and e.get('status')=='source-confirmed' and i<len(raw) and (kind!='character' or raw[i].get('confidence') in ('certain','confirmed')))
                key=dict(series_id=sid,chapter=ch,panel=pid,kind=kind,index=i,entity=ident,context_sha256=ctx['context_sha256'])
                local=[];history=[];gaps=[]
                # Raw panel observation has exact field/value only, no
                # assertion that its wording equals any registry state.
                if i<len(raw):
                    obj=raw[i];need(isinstance(obj,dict),'malformed panel occurrence observation')
                    need(obj.get('who' if kind=='character' else 'name')==x.get('label'),'raw panel state belongs to another occurrence')
                    for field in sorted(entity_state_fields(kind)&set(obj)):
                        if meaningful(obj[field]):
                            need(sha(p['analysis_sha256']),'missing analysis evidence for occurrence state')
                            local.append(dict(field=field,value=obj[field],origin='PANEL_ANALYSIS_FIELD',source=dict(panel=pid,index=i,path=f'{raw_key}[{i}].{field}',analysis_sha256=p['analysis_sha256'],claim_sha256=X.sha(obj))))
                if not valid:
                    gaps.append(dict(code='UNRESOLVED_OCCURRENCE_IDENTITY',candidates=x.get('candidates') or [],required='independent panel occurrence identity/visibility evidence; distinguish anonymous/local identities, repeated depiction and distinct persons/objects'))
                else:
                    if not e.get('name'):gaps.append(dict(code='ANONYMOUS_IDENTITY_REQUIRES_CURRENT_OCCURRENCE_REVIEW',required='verify exact anonymous source identity; do not manufacture a name or merge a later appearance'))
                    for f in facts:
                        a=f['fact']
                        if a['subject']!=ident:continue
                        entry=dict(field=a['field'],value=a['value'],origin='CATALOG_FACT',source=dict(fact_id=a['id'],historical_disposition=f['disposition'],supersedes=a['supersedes'],established=a['established'],spans=a['spans']))
                        if any(s['chapter']==ch and s['item']==pid for s in a['spans']):local.append(entry)
                        else:history.append(entry)
                    for c in entries.values():
                        if c['kind']!='costume' or c['owner']!=ident:continue
                        state=dict(field='costume_registry_state' if kind=='character' else 'prop_registry_state',value=c['state'],origin='REGISTRY_COSTUME',source=dict(entity=c['id'],registry_sha256=c['sha256'],status=c['status'],evidence=c['evidence']))
                        if c['status']=='source-confirmed' and any(z['chapter']==ch and z['panel']==pid for z in c['evidence']):local.append(state)
                        else:history.append(state)
                    # Unscoped descriptors/state values, even on a current
                    # registry entry, are references, not a panel claim.
                    for field,value in sorted((e.get('descriptor') or {}).items()):
                        if field in entity_state_fields(kind) and meaningful(value):history.append(dict(field=field,value=value,origin='REGISTRY_DESCRIPTOR_UNSCOPED',source=dict(entity=ident,registry_sha256=e['sha256'])))
                    if meaningful(e.get('state')):history.append(dict(field='state',value=e['state'],origin='REGISTRY_STATE_UNSCOPED',source=dict(entity=ident,registry_sha256=e['sha256'])))
                    for field in sorted({v['field'] for v in local+history}):
                        here=[v for v in local if v['field']==field];prior=[v for v in history if v['field']==field]
                        if not here:
                            gaps.append(dict(code='PANEL_STATE_NOT_ESTABLISHED',field=field,required='current exact panel state or explicit reviewed continuity, not chapter-wide/default reuse'))
                        elif len({X.sha(v['value']) for v in here})>1:
                            gaps.append(dict(code='COMPETING_SAME_PANEL_STATE_CLAIMS',field=field,required='independent source adjudication; do not select by newest chapter or arbitrary priority'))
                        elif prior and any(v['value']!=here[0]['value'] for v in prior):
                            gaps.append(dict(code='STATE_TRANSITION_OR_DISTINCT_DEPICTION_REVIEW',field=field,required='verify source order, state transition or flashback; no implied damage/healing/change action'))
                if local:
                    gaps.append(dict(code='CURRENT_STATE_CLAIMS_REQUIRE_REVIEW',required='independent current panel state/appearance observation and exact design/prop variant; source claim alone is not visual approval'))
                row=dict(key=key,label=x.get('label'),identity='SOURCE_LINKED_CANDIDATE' if valid else 'UNRESOLVED',source=dict(occurrence_sha256=X.sha(x),panel_sha256=X.sha(p),crop_sha256=p['crop_sha256'],analysis_sha256=p['analysis_sha256'],description_record_sha256=p['description_record_sha256']),panel_claims=local,other_scope_references=history,requirements=gaps,selected_state=None,design_reuse_authorized=False)
                rows.append(row)
    # A raw panel-only state observation may have no catalog fact yet.
    # Expose other actual observations of the same exact bound entity as
    # review references, never copy them into this panel's local state.
    observed={}
    for row in rows:
        if row['identity']!='SOURCE_LINKED_CANDIDATE':continue
        k=row['key']['kind'],row['key']['entity']
        observed.setdefault(k,[]).extend(v for v in row['panel_claims'] if v['origin']=='PANEL_ANALYSIS_FIELD')
    for row in rows:
        if row['identity']=='SOURCE_LINKED_CANDIDATE':
            key=row['key'];others=[dict(v,origin='OTHER_PANEL_ANALYSIS_REFERENCE') for v in observed.get((key['kind'],key['entity']),[]) if v['source']['panel']!=key['panel']]
            row['other_scope_references']+=others
            for field in sorted({v['field'] for v in others}):
                local=[v for v in row['panel_claims'] if v['field']==field]
                old=[v for v in others if v['field']==field]
                code='PANEL_STATE_NOT_ESTABLISHED' if not local else 'STATE_TRANSITION_OR_DISTINCT_DEPICTION_REVIEW' if any(v['value']!=local[0]['value'] for v in old) else None
                if code and not any(g.get('code')==code and g.get('field')==field for g in row['requirements']):
                    row['requirements'].append(dict(code=code,field=field,required='verify exact per-occurrence state or source-authorized continuity; another panel observation is reference only'))
        if row['requirements']:work.append(dict(id=X.sha(row['key']),key=row['key'],requirements=row['requirements']))
    return dict(format=FORMAT,series_id=sid,chapter=ch,request_sha256=q['request_sha256'],request_bytes_sha256=digest(request_raw),context_sha256=ctx['context_sha256'],status='HOLD' if work else 'NO_BOUNDED_STATE_WORK_FOUND',occurrences=rows,work=work,authority='SOURCE_METADATA_WORK_ONLY_NO_STATE_SELECTION_NO_VISUAL_OR_PRODUCTION_APPROVAL',production_eligible=False)
def verify(request_raw,raw):
    need(raw==canon(scope(request_raw)),'panel state scope replay differs');return True
def main():
    p=argparse.ArgumentParser();p.add_argument('request',type=Path);p.add_argument('--verify',type=Path);a=p.parse_args()
    raw=a.request.read_bytes()
    if a.verify:verify(raw,a.verify.read_bytes())
    else:sys.stdout.buffer.write(canon(scope(raw)))
if __name__=='__main__':main()
