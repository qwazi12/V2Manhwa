"""Current independent consecutive source research continuity, not inferred canon.
Both episode snapshots must be re-derived from current authorized original
source records. Earlier canon IDs/spans are immutable, source-backed changes
must be explicit supersessions, late discoveries/registry claims are held.
No external fetch, media, scene metric state, design approval or publishing.
"""
from pathlib import Path
from motion import worker as W
from series import catalog as CAT,research_record as SR
from finish import production_cel_worker as CW,production_cels as PC
from world import state_gate as WG
from studio import source_normalization as SN
KIND='series-research-continuity';MODE=KIND;RULES='series-research-continuity-1';PATH=KIND+'.json'
def need(ok,why):
    if not ok:raise ValueError(why)
def declaration(o):
    need(type(o) is dict and set(o)=={'id','kind','path'} and (o['kind'],o['path'])==(KIND,PATH),'exact series research continuity metadata output required');return o

def validate(d):
    need(d.get('format')==SR.RULES and type(d.get('chapter')) is int and d['chapter']>=1 and isinstance(d.get('series_id'),str) and d['series_id'],'exact series research chapter record required')
    w=d.get('world_reference');need(isinstance(w,dict) and w.get('format')=='authorized-series-context-1','exact authorized as-of series context required');a=w.get('catalog_as_of');need(isinstance(a,dict) and a.get('format')==CAT.ASOF and a.get('chapter')==d['chapter'] and a.get('series_id')==d['series_id'],'foreign as-of chapter/series')
    need(a.get('answer_sha256')==CAT.sha_obj({k:v for k,v in a.items() if k!='answer_sha256'}),'as-of context seal changed');need(not a['blocked'] and not a['refused'] and not a['conflicts'] and not d.get('unresolved'),'source as-of conflicts or missing permission/bytes remain unresolved')
    hist={};active={}
    for field in ('facts','superseded'):
        need(type(a[field]) is list,'malformed as-of source roster')
        for f in a[field]:
            i=f.get('id');sp=f.get('spans');need(isinstance(i,str) and i and i not in hist and f.get('kind') in ('fact','event') and type(sp) is list and sp,'duplicate/malformed historical fact or event')
            need(all(type(x.get('chapter')) is int and 0<x['chapter']<=d['chapter'] for x in sp) and f.get('established')==max(x['chapter'] for x in sp),'foreign/future or changed historical fact horizon')
            hist[i]=f
            if field=='facts':active[i]=f
    for i,f in hist.items():
        prior=f.get('supersedes');causes=f.get('causes',[])
        need((prior is None or prior in hist and (hist[prior].get('subject'),hist[prior].get('field'))==(f.get('subject'),f.get('field')) and hist[prior]['established']<=f['established']) and all(x in hist and hist[x]['kind']=='event' and hist[x]['established']<=f['established'] for x in causes),'dangling/foreign supersession or causal source role')
    entities={}
    for e in d['known_entities']:
        i=e['id'];need(i not in entities and all(type(x['chapter']) is int and 0<x['chapter']<=d['chapter'] for x in e['evidence']),'duplicate/future entity evidence');entities[i]=e
    assets={}
    for a1 in a['assets']:
        need(a1['id'] not in assets and all(type(x['chapter']) is int and 0<x['chapter']<=d['chapter'] for x in a1['spans']),'duplicate/future catalog asset evidence');assets[a1['id']]=a1
    return hist,active,entities,assets,w.get('registry_world')
def evidence(e):return {(x['chapter'],x['panel'],x['kind'],x['sha256']) for x in e['evidence']}
def compare(current,previous=None):
    C,Ac,E,A,Wc=validate(current);n=current['chapter'];faults=[];holds=[];updates=[];retained=[];introduced=[];entity_rows=[];asset_rows=[]
    def fault(code,**k):faults.append(dict(code=code,**k))
    def hold(code,**k):holds.append(dict(code=code,**k))
    # Catalog structure and hashes authenticate a source assertion, not its
    # participants or a uniquely ordered relationship change. Keep every
    # unresolved claim visible rather than treating a missing role as canon.
    successors={}
    for i,f in sorted(C.items()):
        prior=f.get('supersedes')
        if prior:successors.setdefault(prior,[]).append(i)
        roles=[('fact_subject',f['subject'],None)] if f['kind']=='fact' else [('event_actor',f['actor'],{'character','effect'})]+([('event_recipient',f['recipient'],None)] if f['recipient'] is not None else [])+[('event_prop',p,{'prop'}) for p in f['props']]
        for role,entity,kinds in roles:
            e=E.get(entity)
            if e is None or e['status']!='source-confirmed' or e['first_seen'] is None or e['first_seen']>f['established'] or kinds is not None and e['kind'] not in kinds:
                hold('UNRESOLVED_EXACT_CATALOG_ENTITY_ROLE',id=i,role=role,entity=entity)
    for i,children in sorted(successors.items()):
        if len(children)>1:hold('AMBIGUOUS_BRANCHING_SOURCE_SUPERSESSION',id=i,successors=children)
    if previous is None:
        need(n==1,'chapter after first requires independently replayed immediate previous research; no invented predecessor')
        return dict(format=RULES,series_id=current['series_id'],edition=current['edition'],variant=current['variant'],chapter=n,previous_chapter=None,status='NEEDS REVIEW' if holds else 'MATCH',retained=[],introduced=[dict(id=i,kind=f['kind'],established=f['established'],spans=f['spans']) for i,f in sorted(C.items())],updates=[],entities=[dict(id=i,disposition='FIRST_CHAPTER_SOURCE_CONTEXT_ONLY') for i in sorted(E)],asset_reuse=[],faults=[],holds=holds,authority='SOURCE_HISTORY_BOOTSTRAP_ONLY_NO_NATIVE_OR_VISUAL_APPROVAL',production_release=False)
    P,Ap,F,B,Wp=validate(previous);p=previous['chapter'];need(previous['series_id']==current['series_id'] and previous['edition']==current['edition'] and previous['variant']==current['variant'],'foreign series, edition or variant cannot continue another episode')
    need(p<n,'future/same-chapter source cannot serve as previous episode');need(p+1==n,'chapter history gap; exact immediate previous authorized source research required')
    for i,f in sorted(P.items()):
        if i not in C:fault('HISTORICAL_FACT_OR_EVENT_REMOVED',id=i);continue
        if C[i]!=f:fault('HISTORICAL_FACT_OR_EVENT_REWRITTEN',id=i);continue
        retained.append(dict(id=i,kind=f['kind'],established=f['established'],spans=f['spans'],current_disposition='ACTIVE' if i in Ac else 'SUPERSEDED'))
        if i in Ap and i not in Ac:
            after=[z for z in C.values() if z.get('supersedes')==i]
            if not after:fault('HISTORICAL_ACTIVE_FACT_SILENTLY_REMOVED',id=i)
            elif not any(z['established']==n for z in after):hold('LATE_HISTORICAL_SUPERSESSION_REQUIRES_REVIEW',id=i,successors=[z['id'] for z in after])
    for i,f in sorted(C.items()):
        if i in P:continue
        if f['established']<=p:
            hold('LATE_HISTORICAL_DISCOVERY_NOT_A_CURRENT_EVENT',id=i,established=f['established']);disposition='HISTORICAL_DISCOVERY_REVIEW_REQUIRED'
        else:disposition='CURRENT_SOURCE_EVENT' if f['kind']=='event' else 'CURRENT_SOURCE_FACT'
        introduced.append(dict(id=i,kind=f['kind'],established=f['established'],spans=f['spans'],disposition=disposition))
        old=f.get('supersedes')
        if old:
            prior=C[old];updates.append(dict(id=i,previous=old,subject=f['subject'],field=f['field'],old_value=prior['value'],new_value=f['value'],source_spans=f['spans'],disposition='EXPLICIT_CURRENT_SOURCE_SUPERSESSION' if f['established']==n else 'HISTORICAL_CHANGE_REVIEW_REQUIRED'))
        elif f['kind']=='fact':
            # A new conflicting value requires explicit supersession, not a
            # dropped prior catalog record or a producer's tie-breaking choice.
            conflict=[x['id'] for x in Ap.values() if x['kind']=='fact' and x['id'] in Ac and (x['subject'],x['field'])==(f['subject'],f['field']) and x['value']!=f['value']]
            if conflict:fault('UNDECLARED_SOURCE_FIELD_REPLACEMENT',id=i,previous=conflict)
    def supported(i,field,value):
        return [f['id'] for f in Ac.values() if f['kind']=='fact' and f['subject']==i and f['field']==field and f['value']==value and f['established']==n]
    for i,old in sorted(F.items()):
        cur=E.get(i)
        if cur is None:fault('HISTORICAL_ENTITY_REMOVED',entity=i);continue
        if old['kind']!=cur['kind'] or old['first_seen']!=cur['first_seen']:fault('HISTORICAL_ENTITY_IDENTITY_REWRITTEN',entity=i)
        if not evidence(old)<=evidence(cur):fault('HISTORICAL_ENTITY_SOURCE_EVIDENCE_REMOVED',entity=i)
        changes=[]
        if old['status']=='source-confirmed' and cur['status']!='source-confirmed':hold('HISTORICAL_SOURCE_CONFIRMATION_DOWNGRADED',entity=i)
        for field in ('name','owner','state','aliases'):
            if old[field]==cur[field]:continue
            support=supported(i,field,cur[field]);changes.append(dict(field=field,source_facts=support,disposition='CURRENT_EXACT_CATALOG_SOURCE' if support else 'REGISTRY_CLAIM_REVIEW_REQUIRED'))
            if not support:hold('UNSUPPORTED_REGISTRY_IDENTITY_OR_STATE_UPDATE',entity=i,field=field)
        oc=old['claims'];cc=cur['claims'];need(type(oc) is dict and type(cc) is dict,'malformed registry descriptors')
        for field in sorted(set(oc)|set(cc)):
            if field in oc and field in cc and oc[field]==cc[field]:continue
            support=supported(i,field,cc[field]) if field in cc else [];changes.append(dict(field='descriptor:'+field,source_facts=support,disposition='CURRENT_EXACT_CATALOG_SOURCE' if support else 'REGISTRY_CLAIM_REVIEW_REQUIRED'))
            if not support:hold('UNSUPPORTED_REGISTRY_DESCRIPTOR_UPDATE',entity=i,field=field)
        entity_rows.append(dict(id=i,disposition='PRESERVED_SOURCE_IDENTITY' if not changes else 'CHANGED_SOURCE_CONTEXT',changes=changes,prior_evidence=len(evidence(old)),current_evidence=len(evidence(cur))))
        old_assets={(x['asset_id'],x.get('state')):x for x in old['reuse_candidates']};new_assets={(x['asset_id'],x.get('state')):x for x in cur['reuse_candidates']}
        for k,a in sorted(old_assets.items(),key=lambda x:str(x[0])):
            b=new_assets.get(k);same=bool(b and a['asset_sha256']==b['asset_sha256'] and a['derived_from']==b['derived_from'] and a['version']==b['version'])
            asset_rows.append(dict(entity=i,asset_id=k[0],state=k[1],disposition='EXACT_REUSABLE_REFERENCE_ONLY_CURRENT_ART_REVIEW_REQUIRED' if same else 'NOT_REUSED_CURRENT_ASSET_REVIEW_REQUIRED'))
    for i in sorted(set(E)-set(F)):
        cur=E[i];entity_rows.append(dict(id=i,disposition='CURRENT_CHAPTER_SOURCE_ENTITY' if cur['first_seen']==n else 'HISTORICAL_ENTITY_DISCOVERY_REVIEW_REQUIRED'))
        if cur['first_seen']!=n:hold('LATE_HISTORICAL_ENTITY_DISCOVERY',entity=i)
    if Wp!=Wc:hold('REGISTRY_WORLD_CONTEXT_CHANGED_REQUIRES_EXACT_SOURCE_FIELD_REVIEW')
    for i,a in sorted(B.items()):
        if i not in A:fault('HISTORICAL_CATALOG_ASSET_REMOVED',id=i)
        elif A[i]!=a:fault('HISTORICAL_CATALOG_ASSET_REWRITTEN',id=i)
    return dict(format=RULES,series_id=current['series_id'],edition=current['edition'],variant=current['variant'],chapter=n,previous_chapter=p,status='BLOCKED' if faults else 'NEEDS REVIEW' if holds else 'MATCH',retained=retained,introduced=introduced,updates=updates,entities=entity_rows,asset_reuse=asset_rows,faults=faults,holds=holds,authority='SOURCE_HISTORY_CONTINUITY_ONLY_NO_NATIVE_OR_VISUAL_APPROVAL',production_release=False)

def derive(c,m,rec,a):
    ids=PC.selected(a);need(len(ids) in (1,2) and len(set(ids))==len(ids) and all(rec[i][1]['kind']==SR.KIND for i in ids),'current plus exact immediate previous research roles only, current first')
    from gateset import Ctx
    docs=[]
    for i in ids:
        p,entry=rec[i];need(a['draft'] or not entry['draft'],'production series continuity cannot use draft historical research')
        F=SR.gate(Ctx(c.root,c.project,Path(p),m=m,id=i));need(F and all(f['verdict']=='PASS' for f in F),'current or previous independently replayed original source research refused')
        docs.append(W.exact_json(Path(p).read_bytes(),'independent series research'))
    if not a['draft']:need(m.source_ok(),'current owner source scope for complete episode history required')
    d=compare(docs[0],docs[1] if len(docs)==2 else None);return dict(d,current_research=PC.pin(rec[ids[0]][1]),previous_research=PC.pin(rec[ids[1]][1]) if len(ids)==2 else None)
def stage(m,root,project,selected,guards,output,declared,*,diagnostic=True):
    declaration(declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards);hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}','series/research_record.py',MODE]];need(len(hits)==1 and bool(hits[0].get('diagnostic'))==diagnostic and list(hits[0]['inputs'])==list(selected),'exact current-first continuity selected roles')
    if not diagnostic:PC.approved(c,live,[*selected,*guards])
    a=dict(parents=[dict(id=i) for i in selected],guard_parents=[dict(id=i) for i in guards],draft=diagnostic);d=derive(c,live,rec,a);raw=W.canon(d)+b'\n'
    def fresh():
        current,ctx,now=CW.selected_tree(live,root,project,selected,guards);need(now==rec and derive(ctx,current,now,a)==d,'current or historical source continuity changed')
        if not diagnostic:PC.approved(ctx,current,[*selected,*guards])
    fresh();W.atomic_output(p,{PATH:raw});f=p/PATH
    try:fresh();need(f.is_file() and not f.is_symlink() and f.read_bytes()==raw,'series continuity staged bytes changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=MODE,output=dict(declared,sha256=W.sha(raw)),production_release=False)
def gate(c):
    def row(rule,v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',frames=None,unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:300],expected='exact current/previous canonical source history continuity, no inferred canon or physical approval',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current exact independently replayed original chapter source history',checker='series/research_continuity.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and type(a['draft']) is bool,'wrong exact continuity kind/draft');rec={i:(p,b) for i,(b,p) in S.items() if i!=c.id};want=derive(c,m,rec,a);need(c.file.read_bytes()==W.canon(want)+b'\n' and WG.snapshot(c)[1]==S,'current/previous research source history replay changed');SN._merge_ledger(c,m)
        rows=[row('SRC-HIST-01','PASS','exact independent current + immediate previous research replay (first episode bootstrap only)')]
        rows.extend(row('SRC-HIST-02','FAIL',x) for x in want['faults']);rows.extend(row('SRC-HIST-03','NEEDS REVIEW',x) for x in want['holds']);return rows
    except (Exception,SystemExit) as e:return [row('SRC-HIST-01','FAIL',e)]
REGISTRY=[dict(id=i,family='series-research-history',purpose=p,applies_to=['studio'],inputs=['series-research-1',RULES],unit='item',tolerance='exact immutable independently current authorized source history, no invented canon',tolerance_source='current original chapter source, canonical catalog facts and registry context',department='intake',severity='blocking',checker='series/research_continuity.py:gate',controls=['series_research_continuity:test_actual_two_chapter_routes'],faults=['series_research_continuity:test_history_faults']) for i,p in [('SRC-HIST-01','current and immediate previous independently replayed source records'),('SRC-HIST-02','historical fact/event/asset/identity source inventory immutable'),('SRC-HIST-03','explicit source-supported supersession or held ambiguous update')]]
