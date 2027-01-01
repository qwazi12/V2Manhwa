"""Exact original chapter bytes/grants for diagnostic reading preparation.

Separate from complete chapter-source-record authority: missing approved art
or narration is not missing original source bytes. Only the explicit metadata
conditions below are deferred obligations. All other unresolved source or
catalog claims stay held. No provider dispatch, plan approval or release.
"""
from pathlib import Path
from motion import worker as W
from series import chapter_source_record as CSR
from world import state_gate as WG
RULES='chapter-source-integrity-1';KIND=MODE='chapter-source-integrity';PATH=KIND+'.json'

def need(ok,why):
    if not ok:raise ValueError(why)
def declaration(o):
    need(type(o) is dict and set(o)=={'id','kind','path'} and (o['kind'],o['path'])==(KIND,PATH),'exact draft chapter integrity output required');return o

def classify(ctx):
    """Conservative exact schemas, not a broad code-name exclusion."""
    pending=[];source=[]
    for r in ctx['unresolved']:
        need(type(r) is dict and isinstance(r.get('code'),str),'malformed unresolved source obligation')
        if r['code']=='ASSET_NOT_APPROVED' and set(r)=={'code','entity','asset'}:
            e=ctx['registry_context'].get(r['entity']);need(e and any(a['asset_id']==r['asset'] and a['status']!='approved' for a in e['assets']),'unregistered/mismatched downstream asset obligation')
            pending.append(dict(obligation=r,department='design',disposition='CURRENT_APPROVED_ART_STILL_REQUIRED'))
        elif r=={'code':'NO_NARRATION'}:
            pending.append(dict(obligation=r,department='narration',disposition='NARRATION_AUDIO_TIMING_AND_REVIEW_STILL_REQUIRED'))
        else:source.append(dict(obligation=r,disposition='CURRENT_SOURCE_UNRESOLVED'))
    w=ctx['world_reference'];need(w['format']=='authorized-series-context-1','exact authorized catalog context required')
    a=w['catalog_as_of']
    for field in ('blocked','refused','conflicts'):
        need(type(a[field]) is list,'malformed catalog unresolved inventory')
        for r in a[field]:source.append(dict(obligation=r,disposition='CURRENT_CATALOG_'+field.upper()))
    return source,pending

def derive(rows,spec_id,package_id,*,trust,checked_at):
    # Complete original inventory, raw hashes, original signed owner catalog
    # grants and current permission, including all selected historical inputs.
    replay=CSR.derive(rows,spec_id,package_id,trust=trust,checked_at=checked_at)
    raw=Path(rows[package_id]['path']).read_bytes();need(W.sha(raw)==rows[package_id]['sha256'],'source package changed during integrity replay');p=W.exact_json(raw,'canonical exact chapter package');q=p['request'];ctx=q['chapter_context']
    blockers,deferred=classify(ctx)
    need(replay['unresolved_count']==len(ctx['unresolved']),'integrity counts differ from exact source replay')
    return dict(format=RULES,authority='EXACT_ORIGINAL_SOURCE_INTEGRITY_ONLY_DIAGNOSTIC_READING_PREPARATION',source_replay=replay,source_blockers=blockers,downstream_obligations=deferred,status='SOURCE_REVIEW_REQUIRED' if blockers else 'SOURCE_INTEGRITY_MATCH',reader_preparation_eligible=not blockers,source_semantics_approved=False,history_approved=False,design_approved=False,narration_approved=False,provider_authorized=False,production_release=False)

def rows(m,ids):
    out={}
    for i in ids:
        a=m.d['artifacts'][i];p=m.file(i)
        need(not any(x.is_symlink() for x in (p,*p.parents)),'symbolic source path')
        out[i]=dict(version=a['version'],fingerprint=a['fp'],sha256=a['sha256'],path=str(p.resolve()),kind=a['kind'],draft=a['draft'],draws=a.get('draws'),parents=a['parents'],**({'guard_parents':a['guard_parents']} if a.get('guard_parents') else {}))
    return out

def selected(m,ids):
    need(len(ids)>=3 and len(set(ids))==len(ids),'ordered package, replay-spec and exact complete raw source roster required')
    return derive(rows(m,ids),ids[1],ids[0],trust=m.trust,checked_at=CSR.now())

def stage(m,root,project,selected_ids,guards,output,declared,*,diagnostic=True):
    from finish import production_cel_worker as CW
    need(diagnostic is True,'source integrity is a diagnostic direct-source role only');declaration(declared)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected_ids,guards);need(all(rec[i][1]['kind']=='code' for i in guards),'source integrity guards may contain implementation code only');ids=[i for i in selected_ids if rec[i][1]['kind']!='code'];hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}','series/source_integrity.py',MODE]]
    need(len(hits)==1 and hits[0].get('diagnostic') is True and hits[0].get('inputs')==ids and not hits[0].get('guard_inputs'),'exact diagnostic source integrity declaration required')
    d=selected(live,ids);raw=W.canon(d)+b'\n'
    def fresh():
        m1,_,r1=CW.selected_tree(live,root,project,selected_ids,guards);need(r1==rec and selected(m1,ids)==d,'current source integrity or original permission changed')
    fresh();W.atomic_output(p,{PATH:raw});f=p/PATH
    try:fresh();need(f.is_file() and not f.is_symlink() and f.read_bytes()==raw,'staged integrity record changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=MODE,output=dict(declared,sha256=W.sha(raw)),production_release=False)

def gate(c):
    def row(rule,v,why):
        a=c.m.d['artifacts'][c.id];return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why)[:300],expected='exact current original source-integrity only; design, narration, history, semantics and production still separate',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='live exact independently permission-reviewed original source replay',checker='series/source_integrity.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND and a['draft'] is True and all(S[r['id']][0]['kind']=='code' for r in a.get('guard_parents',[])),'source integrity cannot replace approved source or use guard-only source inputs')
        ids=[r['id'] for r in a['parents'] if S[r['id']][0]['kind']!='code'];d=selected(m,ids)
        need(c.file.read_bytes()==W.canon(d)+b'\n' and WG.snapshot(c)[1]==S,'current exact source integrity replay changed')
        rows1=[row('CSI-01','PASS','complete current exact original bytes, roster, independently verified catalog grant and frozen source package matched; diagnostic only')]
        rows1.extend(row('CSI-02','NEEDS REVIEW',x) for x in d['source_blockers']);return rows1
    except (Exception,SystemExit) as e:return [row('CSI-01','FAIL',e)]
REGISTRY=[dict(id=i,family='chapter-source-integrity',purpose=p,applies_to=['studio'],inputs=[RULES,CSR.SPEC],unit='item',tolerance='exact current original source integrity, independent downstream obligations never promoted',tolerance_source='live signed catalog grants and exact registered original source',department='intake',severity='blocking',checker='series/source_integrity.py:gate',controls=['chapter_integrity_routes:test_actual_integrity_only_reader_preparation','chapter_source_integrity:test_actual_missing_art_and_narration'],faults=['chapter_source_integrity:test_integrity_attacks']) for i,p in [('CSI-01','independent exact original source inventory and current grant replay'),('CSI-02','unresolved source/cast/catalog blockers remain held, only exact downstream art/narration obligations separate')]]
