"""Independent registered replay of performance obligation/work-order metadata.
No pixel production, provider authority or artistic approval follows from this.
"""
from pathlib import Path
from world import state_gate as WG
from finish.production_cels import Hold as NativeHold
from studio import source_normalization as SN
RULES='performance-record-2'
EXPOSURE='performance-exposure';WORK='performance-native-work-orders'
def need(ok,msg):
    if not ok:raise ValueError(msg)
def selected(a,S):
    return {q['id'] for q in a['parents'] if S[q['id']][0]['kind']!='code'}
def roles(m,d):
    from assets import design_jobs as DJ
    r=d['registered']; base=('source','plan','stage','motion','camera','shots','xsheet')
    need(set(base)|{'packs'}<=set(r)<=set(base)|{'packs','reader_pair','raw_source','reading'},'wrong performance registered roles')
    refs=[r[k] for k in base]+list(r['packs'].values())+list(r.get('reader_pair',[]))+[r[k] for k in ('raw_source','reading') if k in r]
    ids=[ref['id'] for ref in refs]
    need(len(ids)==len(set(ids)),'aliased performance role')
    for ref in refs:
        need(DJ.pin(m,ref['id'])[0]==ref,'stale performance registered ref')
    normalized=r['source']['kind']==SN.SOURCE
    need(normalized==('raw_source' in r),'normalized source must pin its original raw bytes')
    orig=r['raw_source'] if normalized else r['source']
    raw=DJ.pin(m,orig['id'])[1]
    mode=SN.source_mode(raw)
    need(mode==d['source_mode'],'performance source mode differs from actual input')
    readers=tuple(v['id'] for v in r.get('reader_pair',[]));reading=r.get('reading',{}).get('id')
    direct={r[k]['id'] for k in base}|{v['id'] for v in r['packs'].values()}
    # Raw source and raw reader pair are derived evidence; still explicitly
    # require selected (not guard) ancestry and replay their bytes every time.
    if normalized:
        need(orig['id'] in m._upstream(r['source']['id']),'normalized source lost exact selected original')
    if reading:
        direct.add(reading)
        need(set(readers)|{orig['id'],r['source']['id']}<=m._upstream(reading),'normalized reading has detached reader/source')
    else:direct.update(readers)
    need({orig['id'],r['source']['id'],*readers,*([reading] if reading else [])}<=m._upstream(r['plan']['id']),'plan has only guard or missing source provenance')
    return dict(**{k:r[k]['id'] for k in base},packs={a:v['id'] for a,v in r['packs'].items()},source_mode=mode,reader_ids=() if reading else readers,**({'reading_id':reading} if reading else {})),direct

def row(c,rule,v,msg,kind='measured'):
    a=c.m.d['artifacts'][c.id]
    return dict(rule=rule,verdict=v,entity=c.id,shot='all',unit='item',units=[c.id] if v=='PASS' else [],missing_units=[] if v=='PASS' else [c.id],observed=str(msg)[:300],expected='exact independently rederived current performance obligations; actual art/runtime proof separate',evidence=dict(kind=kind,source='actual selected source, native movement, guide and pack lineage',checker='finish/performance_record.py',checker_version=RULES,artifact=c.id,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']))
def exposure(c):
    from finish import performance_exposure as PE
    try:
        from finish import adopted_performance as AP
        AP.require_native_read(c.m,[c.id],'performance-exposure')
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==EXPOSURE and a['draft'],'performance exposure must remain a diagnostic record')
        d=WG.read(c.file);r,ids=roles(m,d);need(selected(a,S)==ids,'performance exposure roles must be exact direct selected inputs, not guards')
        need(PE.verify_registered(m,PE.canon(d),root=c.root,project=c.project,**r),'performance exposure replay mismatch')
        need(d.get('production_blocking') is True and d.get('art_approved') is False and d.get('provider_authorized') is False,'performance candidate cannot claim approval')
        need(WG.snapshot(c)[1]==S,'registered performance inputs changed during replay')
        return [row(c,'PER-REC-01','PASS','exact native face, eye, hand and expression obligation data replayed'),row(c,'PER-REC-03','NEEDS REVIEW','actual independent expression/eye/hand paint and visual evidence missing','declared')]
    except NativeHold as e:return [row(c,'PER-REC-01','NEEDS REVIEW',e,'declared')]
    except (Exception,SystemExit) as e:return [row(c,'PER-REC-01','FAIL',e)]
def work(c):
    from finish import performance_exposure as PE,performance_work_orders as PO
    try:
        from finish import adopted_performance as AP
        AP.require_native_read(c.m,[c.id],'performance-work-orders')
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==WORK and a['draft'],'performance work must remain diagnostic')
        d=WG.read(c.file);ids=selected(a,S);need(set(d['inputs'])==ids,'work-order roles must be exact direct selected inputs')
        p=[i for i in ids if S[i][0]['kind']==EXPOSURE];g=[i for i in ids if S[i][0]['kind']=='native-guides'];n=[i for i in ids if S[i][0]['kind'] in ('cel-job-set','production-cel-job-set')]
        need(len(p)==len(g)==1 and len(n)<=1 and ids==set(p+g+n),'wrong or ambiguous work-order roles')
        pd=WG.read(S[p[0]][1]);r,pids=roles(m,pd)
        need(selected(S[p[0]][0],S)==pids,'performance record omits exact selected inputs')
        need(PO.verify(m,PE.canon(d),p[0],g[0],c.root,c.project,roles=r,numeric_id=n[0] if n else None),'performance work-order replay mismatch')
        need(d.get('provider_authorized') is False and d.get('art_approved') is False and d.get('production_eligible') is False,'work-order candidate cannot claim approval')
        need(WG.snapshot(c)[1]==S,'registered performance inputs changed during replay')
        return [row(c,'PER-REC-02','PASS','exact distinct performance destination roster and native guide replayed'),row(c,'PER-REC-03','NEEDS REVIEW','actual independently reviewed performance-specific paint missing','declared')]
    except NativeHold as e:return [row(c,'PER-REC-02','NEEDS REVIEW',e,'declared')]
    except (Exception,SystemExit) as e:return [row(c,'PER-REC-02','FAIL',e)]
REGISTRY=[dict(id=i,family='performance-record',purpose=p,applies_to=['studio'],inputs=['performance-exposure-1','performance-native-work-orders-1'],unit='item',tolerance='exact selected immutable role and deterministic replay',tolerance_source='source, native movement, guide and current registered pack',department='finishing',severity='blocking',checker='finish/performance_record.py:'+fn,controls=['performance_record:test_actual_numeric_replay'],faults=['performance_record:test_guard_and_tamper']) for i,p,fn in [('PER-REC-01','exact independent source-performance obligation replay','exposure'),('PER-REC-02','exact independent work-order destination replay','work'),('PER-REC-03','actual performance paint is missing; metadata is not approval','exposure')]]

COMMAND='finish/performance_record.py'
MODES={'speech-mouth-work':('speech-mouth-work-draft','speech-mouth-work.json'),'speech-performance':('speech-performance-draft','speech-performance.json'),'performance-exposure':(EXPOSURE,'performance-exposure.json'),'performance-work-orders':(WORK,'performance-work-orders.json')}
def derive_selected(m,root,project,ids,mode):
    """Derive from unique registered typed roles and actual pack actor IDs.
    No caller-supplied mapping, provider, or artistic approval.
    """
    from finish import performance_exposure as PE,performance_work_orders as PO
    from assets import design_jobs as DJ
    from finish import adopted_performance as AP
    AP.require_native_read(m,ids,mode)
    A=m.d['artifacts'];inputs=[i for i in ids if A[i]['kind']!='code']
    def one(types,optional=False):
        q=[i for i in inputs if A[i]['kind'] in types]
        need(len(q)==1 or optional and not q,'missing/ambiguous selected '+str(types));return q[0] if q else None
    if mode=='speech-mouth-work':
        from finish import speech_mouth_work as MW
        return MW.selected(m,root,project,inputs)
    if mode=='speech-performance':
        from finish import speech_performance as SP
        return SP.derive_registered(m,inputs)
    if mode=='performance-exposure':
        r={k:one((kind,)) for k,kind in [('plan','plan-2'),('stage','stage'),('motion','motion'),('camera','camera'),('shots','shot-plan'),('xsheet','xsheet')]}
        source=one((SN.SOURCE,'data'));r['source']=source;reading=one((SN.READING,),True)
        if reading:r['reading_id']=reading
        raw=DJ.pin(m,source)[1]
        if A[source]['kind']==SN.SOURCE:
            z=[q['id'] for q in A[source]['parents'] if A[q['id']]['kind']=='data'];need(len(z)==1,'normalized story has no exact original');raw=DJ.pin(m,z[0])[1]
        r['source_mode']=SN.source_mode(raw);r['packs']={}
        from finish import adopted_performance as AP
        md=WG.read(m.file(r['motion']));identity,_=AP.diagnostic_scope(m,r['motion'],md,root,project)
        for i in inputs:
            if A[i]['kind']!='asset-pack':continue
            d=WG.read(m.file(i));actor=AP.plan_actor(d['actor'],identity,md);need(actor not in r['packs'],'multiple selected packs for same actor');r['packs'][actor]=i
        d=PE.compile_registered(m,root=root,project=project,**r);_,expected=roles(m,d)
        need(set(inputs)==expected,'unused or missing exact selected performance role')
        return d
    need(mode=='performance-work-orders','invalid performance mode')
    p=one((EXPOSURE,));g=one(('native-guides',));n=one(('cel-job-set','production-cel-job-set'),True)
    need(set(inputs)=={p,g,*([n] if n else [])},'unused or missing exact selected performance work role')
    pd=WG.read(m.file(p));r,want=roles(m,pd)
    need({x['id'] for x in A[p]['parents'] if A[x['id']]['kind']!='code'}==want,'performance parent record lacks exact selected roles')
    return PO.prepare(m,p,g,root,project,roles=r,numeric_id=n)
def stage_metadata(m,root,project,selected_ids,guards,output,declared,*,mode,code_only=True):
    """Trusted diagnostic-only coordinator: exact native numeric metadata.
    Pinned actual selected/guard bytes re-read before and after staging;
    no approval requirement is silently waived because output is always draft.
    """
    from finish import production_cel_worker as CW,art_dispatch as AD,production_cels as PC
    from motion import worker as W
    need(type(code_only) is bool and mode in MODES,'invalid performance metadata mode')
    kind,name=MODES[mode]
    if code_only:
        need(output is None,'code-only preview cannot target output')
        return dict(format=RULES,mode=mode,authority='CODE_ONLY_NO_OUTPUT',production_eligible=False,provider_authorized=False)
    need(type(declared) is dict and set(declared)=={'id','kind','path'} and declared['kind']==kind and declared['path']==name and AD.ident(declared['id']),'wrong performance metadata declaration')
    hits=[s for s in project['stages'] if declared['id'] in [o['id'] for o in s.get('makes',[])]]
    need(len(hits)==1 and hits[0].get('run')==['{py}',COMMAND,mode] and hits[0].get('diagnostic') is True and hits[0].get('makes')==[declared],'performance metadata stage must remain diagnostic')
    from finish import adopted_performance as AP
    AP.require_native_read(m,[*selected_ids,*guards],mode)
    p=CW.attempt_folder(m,output);live,c,rec=CW.selected_tree(m,root,project,selected_ids,guards)
    data={i for i in selected_ids if rec[i][1]['kind']!='code'}
    need(data==set(hits[0]['inputs']),'performance stage input roster differs')
    d=derive_selected(live,root,project,selected_ids,mode)
    def fresh():
        again,ctx,rows=CW.selected_tree(live,root,project,selected_ids,guards)
        need(rows==rec,'performance selected/guard ancestry changed')
    fresh();raw=W.canon(d)+b'\n';W.atomic_output(p,{name:raw});f=p/name
    try:
        fresh();need(f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw),'performance metadata changed')
    except Exception:
        if p.resolve()==p and f.is_file() and not f.is_symlink() and W.sha(f.read_bytes())==W.sha(raw):f.unlink()
        raise
    return dict(format=RULES,mode=mode,output=dict(id=declared['id'],kind=kind,path=name,sha256=W.sha(raw)),selected=[PC.pin(rec[i][1]) for i in selected_ids],guards=[PC.pin(rec[i][1]) for i in guards],provider_authorized=False,production_release=False,authority='DIAGNOSTIC_PERFORMANCE_METADATA_ONLY')
