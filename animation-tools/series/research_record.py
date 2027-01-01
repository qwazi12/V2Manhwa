"""Current chapter-bounded, source-linked reusable series research metadata.

The worker reads a canonical chapter package and its exact independently
replayed source record. It never fetches external pages, invents missing
canonical details, certifies art, or authorizes production/release.
"""
from pathlib import Path
from series import source_text
from plan import chapter_intent as CI
from motion import worker as W
from finish import production_cel_worker as CW,production_cels as PC
from world import state_gate as WG
KIND='series-research';MODE=KIND;RULES='series-research-1';PATH='series-research.json'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def declaration(o):
    need(type(o) is dict and set(o)=={'id','kind','path'} and o['kind']==KIND and (o['path']==PATH or (o['id'],o['path'])==('prior-series-research','prior-series-research.json')),'exact series research metadata output required')
    return o
def data(package_raw,src,src_pin,pkg_pin):
    from series import chapter_source_record as CSR
    _,q=source_text.source_text(package_raw,'chapter-package');ctx=CI.context(q,q['text'])
    need(src['format']==CSR.FORMAT and src['status']=='SOURCE_REPLAY_MATCH' and src['context_sha256']==ctx['context_sha256'] and src['request_sha256']==q['request_sha256'],'current independent chapter source replay differs')
    pkg=src['package'];need(pkg['id']==pkg_pin['id'] and pkg['version']==pkg_pin['version'] and pkg['fingerprint']==pkg_pin['fp'] and pkg['sha256']==pkg_pin['sha256']==W.sha(package_raw),'source record package identity differs')
    ch=ctx['chapter'];need(src['chapter']==ch and src['series_id']==ctx['series_id'],'foreign chapter/series scope')
    known=[]
    for entity,e in sorted(ctx['registry_context'].items()):
        need(e['id']==entity and all(x is None or type(x) is int and 0<x<=ch for x in (e.get('first_seen'),e.get('last_seen'))),'future or foreign character/world reference')
        for ev in e['evidence']:need(type(ev['chapter']) is int and 0<ev['chapter']<=ch,'future chapter evidence')
        candidates=[{k:a.get(k) for k in ('asset_id','kind','state','status','asset_sha256','derived_from','version','files')} for a in e['assets']]
        for a in candidates:
            need(all(type(v[0]) is int and 0<v[0]<=ch for v in a['derived_from']),'future asset reference')
            a['authority']='SOURCE_CATALOG_REFERENCE_ONLY_CURRENT_INDEPENDENT_REVIEW_REQUIRED'
        known.append(dict(id=entity,kind=e['kind'],name=e['name'],aliases=e['aliases'],first_seen=e['first_seen'],last_seen=e['last_seen'],level=e['level'],owner=e['owner'],state=e['state'],status=e['status'],claims=e['descriptor'],unknowns=e['unknowns'],evidence=e['evidence'],registry_sha256=e['sha256'],reuse_candidates=candidates))
    noted=[dict(panel=p['panel'],figures=p['figures'],location=p['location'],elements=p['elements']) for p in ctx['panels'] if not p['credit_only']]
    return dict(format=RULES,series_id=ctx['series_id'],chapter=ch,edition=ctx['edition'],variant=ctx['variant'],context_sha256=ctx['context_sha256'],source=src_pin,package=pkg_pin,known_entities=known,chapter_visual_context=noted,world_reference=ctx['world_reference'],unresolved=ctx['unresolved'],authority='SOURCE_RESEARCH_ONLY_NO_CURRENT_ART_PHYSICS_OR_SEMANTIC_APPROVAL',production_release=False)
def derive(c,m,rec,a):
    from series import chapter_source_record as CSR
    ids=PC.selected(a);need(len(ids)==2 and len(set(ids))==2,'exact two direct research source roles')
    rs=[i for i in ids if rec[i][1]['kind']==CSR.KIND];ps=[i for i in ids if rec[i][1]['kind']=='data']
    need(len(rs)==len(ps)==1,'research needs chapter source replay and exact package, not raw invented registry')
    rid,pid=rs[0],ps[0];rp=Path(rec[rid][0])
    from gateset import Ctx
    findings=CSR.gate(Ctx(c.root,c.project,rp,m=m,id=rid));need(len(findings)==1 and findings[0]['verdict']=='PASS','current exact source eligibility replay failed')
    return data(Path(rec[pid][0]).read_bytes(),W.exact_json(rp.read_bytes(),'current chapter source'),PC.pin(rec[rid][1]),PC.pin(rec[pid][1]))
def stage(m,root,project,selected,guards,output,declared,*,diagnostic=True):
    declaration(declared);p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected,guards)
    hits=[s for s in project['stages'] if s.get('makes')==[declared] and s.get('run')==['{py}','series/research_record.py',MODE]]
    need(len(hits)==1 and bool(hits[0].get('diagnostic'))==diagnostic and set(hits[0].get('inputs',[]))==set(selected),'exact ordinary series research selected scope required')
    if not diagnostic:PC.approved(c,live,[*selected,*guards])
    a=dict(parents=[dict(id=i) for i in selected],guard_parents=[dict(id=i) for i in guards],draft=diagnostic)
    out=derive(c,live,rec,a);raw=W.canon(out)+b'\n'
    def fresh_check():
        newer,ctx,now=CW.selected_tree(live,root,project,selected,guards)
        need(now==rec and derive(ctx,newer,now,a)==out,'current chapter source grant or selected research lineage changed')
        if not diagnostic:PC.approved(ctx,newer,[*selected,*guards])
    fresh_check();name=declared['path'];W.atomic_output(p,{name:raw})
    f=p/name
    try:fresh_check();need(f.is_file() and not f.is_symlink() and f.read_bytes()==raw,'series research publication changed')
    except Exception:
        if f.is_file() and not f.is_symlink() and f.read_bytes()==raw:f.unlink()
        raise
    return dict(mode=MODE,output=dict(declared,sha256=W.sha(raw)),production_release=False)
def gate(c):
    def row(v,why):
        a=c.m.d['artifacts'][c.id]
        return dict(rule='SER-RESEARCH-01',verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(why),expected='exact source-authorized chapter-bounded research context, no inferred production authority',evidence=dict(kind='declared' if v=='NEEDS REVIEW' else 'measured',source='current independently replayed canonical chapter',checker='series/research_record.py',checker_version=RULES,artifact=c.id,sha256=a['sha256'],version=a['version'],fingerprint=a['fp']))
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==KIND,'wrong current series research role');rec={i:(f,b) for i,(b,f) in S.items() if i!=c.id}
        want=derive(c,m,rec,a);need(c.file.read_bytes()==W.canon(want)+b'\n' and WG.snapshot(c)[1]==S,'series research exact current replay differs')
        return [row('PASS','exact current source-linked as-of chapter data; current art/semantic approvals separate')]
    except Exception as e:return [row('FAIL',str(e)[:300])]
REGISTRY=[dict(id='SER-RESEARCH-01',family='source-research',purpose='chapter-limited exact reusable series context; current asset evidence not approval',applies_to=['studio'],inputs=['chapter-reader-package-1','chapter-source-record',KIND],unit='item',tolerance='exact current replay and immutable chapter range',tolerance_source='current signed source catalog and independent exact replay',department='intake',severity='blocking',checker='series/research_record.py:gate',controls=['series_research_record:test_exact_authorized_research'],faults=['series_research_record:test_future_source_or_forged_context_refused'])]
