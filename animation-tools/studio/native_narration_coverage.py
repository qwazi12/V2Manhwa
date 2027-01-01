"""Project exact nonvisual narration source/metadata policy evidence.

No PCM decoding, listening or synthetic approval: existing source-audio,
narration and reviewed timing gates supply live independent evidence. A signed
human NRW envelope stays signed metadata (never a measured visual finding).
"""
from pathlib import Path
from studio import native_role_selection as NRS
from motion import worker as W
GENERATED={'narration':(('narration-set',),'narration-set-1',('narration','narration-witness')),
           'reviewed-narration-timing':(('reviewed-narration-timing',),'reviewed-narration-timing-1',('reviewed-timing',))}
GIVEN={'audio-intent':(('source',),'audio-intent-1',('audio-intent',)),
       'narration-source-audio':(('source',),None,('source-audio',))}
NSET_WORKER=('{py}','narration/reviewed_coordinator.py','narration-set')
ROLES={'text','audio','words','scope','plan'}
need=NRS.need

def scope(project):
    return any(tuple(s.get('run') or ()) in (NSET_WORKER,NRS.TIMING_WORKER,NRS.PLAN_WORKERS[1]) and not s.get('diagnostic') for s in project.get('stages',[]) if isinstance(s,dict))

def declared_given(m,project,root,files,policy,i):
    import gateset as GS
    a=m.d['artifacts'][i];kind=a['kind'];_,fmt,gates=GIVEN[kind]
    NRS.exact_pin(m,i,files);need(not a['parents'] and not a.get('guard_parents') and a.get('draws') is None,'audio source must be exact original given non-raster record')
    hits=[];p=m.file(i).resolve()
    for s in project.get('stages',[]):
        if s.get('kind')!=kind or s.get('diagnostic') or set(s)&{'run','makes','inputs','guard_inputs'} or s.get('needs'):continue
        for f in s.get('files',[]):
            if (Path(root)/f).resolve()==p and i==kind+':'+p.stem:hits.append((s,f))
    need(len(hits)==1 and hits[0][0]['files']==[hits[0][1]],'audio source lacks unique exact raw declaration')
    st,f=hits[0];desc=st.get('assets',{}).get(f)
    if desc is not None:need(desc.get('sha256')==a['sha256'] and desc.get('is') and not desc.get('draws'),'audio source declaration bytes/role differ')
    roots=[r for r in m.source_scope()['inputs'] if r['id']==i];need(m.source_ok() and len(roots)==1 and all(roots[0][k]==a[k] for k in ('kind','version','fp','sha256')),'audio source outside exact owner-authorized raw roster')
    q=policy['gates'].get(kind,{});need(set(q)==set(gates) and all(type(v) is str and not v.startswith('not-') and GS.ROUTES.get(kind,{}).get(g) for g,v in q.items()),'wrong exact native audio source gate roster')
    if kind=='audio-intent':
        d=W.exact_json(m.file(i).read_bytes(),'audio intent metadata');need(d.get('format')==fmt and d.get('narration')=='spoken' and sum(1 for s in project.get('stages',[]) if s.get('kind')=='audio-intent' and not s.get('diagnostic'))==1,'wrong exact spoken audio intent metadata')
    else:
        ss=[s for s in project.get('stages',[]) if tuple(s.get('run') or ())==NSET_WORKER and not s.get('diagnostic') and i in s.get('inputs',[])]
        need(len(ss)==1 and len(ss[0]['inputs'])==5 and len(set(ss[0]['inputs']))==5 and len(ss[0].get('makes',[]))==1 and ss[0]['makes'][0]['kind']=='narration' and ss[0]['makes'][0]['path']=='narration-set.json','audio source not selected by exact narration-set constructor')
    return dict(id=i,kind=kind,mode='source',gate_versions=dict(q),version=a['version'],fingerprint=a['fp'],sha256=a['sha256'])

def roster(m,files,nset):
    """Metadata pins only, no audio interpretation; derived PCM verification
    remains with the actual live narration machine witness."""
    A=m.d['artifacts'];ns=NRS.data(m,nset);need(ns.get('format')=='narration-set-1' and set(ns)==ROLES|{'format'},'wrong narration set metadata')
    pp={r['id'] for r in A[nset]['parents']};ref={}
    for k in ROLES:
        hits=[i for i in pp if A[i]['kind']==('narration-source-audio' if k=='audio' else 'data') and A[i]['sha256']==ns[k]]
        need(len(hits)==1,'ambiguous or missing original narration '+k);ref[k]=hits[0];NRS.exact_pin(m,hits[0],files)
    need(len(set(ref.values()))==5 and pp==set(ref.values()),'foreign original narration parent roster');return ref

def human_envelope(m,files,policy,owned,f,witness,root):
    """True only for the exact current signed NRW envelope whose actual live
    narration checker independently confirmed that very witness. Preserve it
    as signed policy evidence, never as a transcribed/listening/visual PASS."""
    try:
        import gateset as GS,observer,signer as SG
        if f.get('gate')!='narration-witness' or f.get('rule')!='NRW-01' or f.get('verdict')!='PASS' or f.get('not_run') or f.get('legacy'):return False
        raw={k:v for k,v in f.items() if k not in ('gate','not_run')};sc=raw['witness']['scope'];refs=sc['inputs'];need(set(refs)==ROLES|{'nset','original_plan','source','reader'},'wrong signed original scope')
        i=refs['nset']['id'];r=owned[i];need(r['kind']=='narration' and m.source_ok() and not m.own(i,policy),'current exact narration signed and machine gates required')
        A=m.d['artifacts'];ids={k:q['id'] for k,q in refs.items()};need(len(set(ids.values()))==9 and all(q==dict(id=j,version=A[j]['version'],fingerprint=A[j]['fp'],sha256=A[j]['sha256']) and NRS.exact_pin(m,j,files) for k,q in refs.items() for j in [q['id']]),'stale signed source pins')
        need(roster(m,files,i)=={k:ids[k] for k in ROLES} and owned[ids['original_plan']]['kind']=='plan-2' and owned[ids['source']]['kind']=='story-source' and owned[ids['reader']]['kind']=='story-reading' and owned[ids['audio']]['kind']=='narration-source-audio','foreign signed narration source roles')
        need(not any(m.own(j,policy) for j in (ids['original_plan'],ids['source'],ids['reader'],ids['audio'])) and not m.unwitnessed([i,ids['original_plan'],ids['source'],ids['reader']],policy,witness),'signed original source machine gates not current')
        need({ids['source'],ids['reader']}<=NRS.parents(m,ids['original_plan']) and sc['source_scope_sha256']==W.sha(W.canon(m.source_scope())),'foreign signed original plan/source grant')
        v=m.verdict(i,'narration-witness',r['gate_versions']['narration-witness']);need(v and v['verdict']=='PASS' and v['evidence']==[raw],'not exact signed current human envelope')
        from studio.reader_attestation import principal_identity
        from studio.source_review_identity import apart
        source=m.d['source'];need(principal_identity(v['by']) and principal_identity(source['by']) and principal_identity(v['by'])!=principal_identity(source['by']),'source owner principal alias cannot substitute for independent narration reviewer')
        apart(v['key_id'],source['key_id'])
        args=dict(action='verdict',i=i,gate='narration-witness',rule_version=v['rule_version'],finding='',decision='PASS',evidence=v['evidence'])
        facts=m._facts(who=v['by'],key=v['key_id'],event=v['event'],time=v['time'],**args);need(not m._signed(v,'reviewer',**args) and SG.verify(facts,v['sig'],m.trust,'reviewer')=='reviewer','not independently enrolled signed reviewer')
        rv=r['gate_versions']['narration'];rows=GS.witness_rows(m,i,r['version'],r['fingerprint'],'narration',rv) or [];need(witness(i,r['version'],r['fingerprint'],'narration',rv)=='PASS' and rows and all(x.get('verdict') in ('PASS','NOT APPLICABLE') for x in rows),'current actual narrative machine witness missing')
        nar=[x for x in rows if x.get('rule')=='NAR-03' and x.get('verdict')=='PASS' and x.get('entity')==i];need(len(nar)==1,'exact independently verified source words/timing witness missing')
        e=nar[0]['evidence'];need(e['kind']=='measured' and e['checker']=='gates/voice.py' and e['checker_sha256']==observer.code_of(Path(root)/'gates/voice.py') and all(e[k]==a for k,a in [('artifact',i),('version',r['version']),('fingerprint',r['fingerprint']),('sha256',r['sha256'])]),'foreign/stale narrative witness')
        return True
    except (ValueError,KeyError,TypeError,OSError,AttributeError,SystemExit):return False

def pre_art_scope(m,project,policy,pack,owned,far,construction,inputs,witness):
    # Recompute exact live constructor marker, not a claimed work-around from
    # a stage. Delegate ONLY known missing legacy pre-art plan metadata.
    pre=pack.get('native_role_selection',{}).get('pre_retime')
    if inputs is None or not pre or pre.get('mode')!=construction:return None
    try:
        need(not {m.d['artifacts'][i]['kind'] for i in far}&{'motion','bake','rendered','video','film','soundtrack','chapter-source-record','panel'},'not source-only')
        need(set(pre['inputs'])<=far,'foreign pre-retime direct scope')
        actual=NRS.select(m,project,pack['files'],inputs=pre['inputs'],guards=pre.get('guards'),construction=construction)
        need(actual['pre_retime']==pre,'not exact independently current constructor')
        p=pre['original_plan'];need(owned[p]['kind']=='plan-2' and not m.own(p,policy) and not m.unwitnessed([p],policy,witness),'original plan gate not current')
        return p
    except (ValueError,KeyError,TypeError,OSError,AttributeError,SystemExit):return None
