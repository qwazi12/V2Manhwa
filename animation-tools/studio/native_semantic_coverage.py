"""Exact current native final semantic obligations, distinct per rate/family.
No synthetic measurement, generic waiver, or final release authorization.
"""
import unicodedata

def need(ok,why):
    if not ok:raise ValueError(why)

def principal(x):return unicodedata.normalize('NFKC',x).strip().casefold()

def live_family(m,project,root,i,rate,family,policy,findings):
    import gateset as GS
    import semantic_on_record as SEM
    from film import semantic_manual_review as MR
    from manifest import Manifest,finding_id
    a=m.d['artifacts'][i];rv=policy['gates']['film'][family]
    need(a['kind']=='film' and not a['draft'] and rv==SEM.RULES and m.source_ok(),'exact current approved source and final film required')
    route=GS.routed('film',family);need(route and route[0] is getattr(SEM,family),'foreign semantic route')
    c=GS.Ctx(m.root,project,m.file(i),m=m,id=i)
    MR.require_producer(c)
    F,decoder=SEM.scope_rows(c,family,MR.RULE[family])
    need(F and decoder and not any(f['verdict']=='FAIL' for f in F+decoder),'unproved current decoded/semantic scope')
    request=MR.request(c,family,F,decoder)
    need(request['rate']==str(rate) and all(q['rate']==str(rate) for q in request['units']) and all(q['rate'] in (None,str(rate)) for q in request['unwaivable']),'foreign exact delivery rate')
    replay=MR.consume(c,family,F,decoder)
    shaped=GS.shaped(replay,dict(artifact=i,version=a['version'],fingerprint=a['fp'],sha256=a['sha256']),route[1][0],rv,allowed_checkers=route[1])
    for q in shaped:
        if q['verdict'] in ('FAIL','NEEDS REVIEW'):q['finding']=finding_id(q)
    raw=GS.witness_rows(m,i,a['version'],a['fp'],family,rv)
    observed=[{k:v for k,v in f.items() if k not in ('gate','not_run')} for f in findings if f.get('gate')==family and f.get('evidence',{}).get('artifact')==i and not f.get('not_run')]
    need(raw==observed==shaped,'current exact independent semantic machine witness/replay differs')
    need(Manifest(m.path,m.project,trust=m.trust).d==m.d,'manifest changed during semantic coverage replay')
    answer={}
    for f in raw:
        if f['verdict']!='PASS':continue
        hr=f['human_review'];v=m.verdict(i,MR.GATES[family],MR.RULES)
        need(hr['review_event']==v['event'] and hr['verdict_sha256']==MR.sha(v) and hr['request_sha256']==MR.sha(request),'foreign current human verdict binding')
        need(not any(principal(v['by'])==principal(x['principal']) or v['key_id']==x['key_id'] for x in request['excluded_owners']),'reviewer aliases a source/production owner')
        need(v['verdict'] in ('PASS','NEEDS REVIEW') and not m._signed(v,'reviewer',action='verdict',i=i,gate=MR.GATES[family],rule_version=MR.RULES,finding='',decision=v['verdict'],evidence=v['evidence']),'actual current independent review missing')
        need(f['evidence']['kind']=='reviewed' and f['semantic_observation']['verdict']=='PASS' and f['units']==[f['entity']] and not f['missing_units'],'semantic unit was not actually and independently reviewed')
        answer[f['entity']]=f
    return F,raw,answer

def current(m,project,root,pack,plan,registry,policy,findings):
    from film import semantic_manual_review as MR
    selection=pack.get('native_role_selection',{})
    if not selection.get('applicable') or not selection.get('rates') or not selection.get('projection_rate'):return plan,{},{}
    out=dict(plan,entities=list(plan['entities']),obligations=list(plan['obligations']));answers={};consumed={}
    # Explicit obligation universe, including every declared delivery rate
    # even if that film is still pending. No first/only-film shortcut.
    for rate,slot in sorted(selection['rates'].items()):
        film=slot.get('film') or {};i=film.get('id')
        for family,rule in MR.RULE.items():
            exact=[]
            try:
                need(film.get('current'),'delivery film not currently exact declared output')
                # Full independently replayed FIN01–04/06 is required in
                # live_family. Separate FIN05/owner playback need not have
                # cleared already to consume the exact semantic observations.
                expected,raw,met=live_family(m,project,root,i,int(rate),family,policy,findings)
                lookup={f['entity']:f for f in raw};need(len(lookup)==len(raw),'duplicate semantic scope')
                for e in expected:
                    who=e['entity'];f=lookup[who]
                    need(f['rule']==rule and e['rule']==rule and e.get('scope_sha256')==f.get('scope_sha256'),'foreign semantic scope')
                    exact.append((who,e,f,met.get(who)))
            except (Exception,SystemExit):
                exact=[]
            if not exact:exact=[('missing-current-family',{},None,None)]
            # Retire only generic legacy SEM obligations, never FIN, RND,
            # source/audio or another checker. Exact scopes replace them.
            out['obligations']=[o for o in out['obligations'] if o.get('native_semantic_scope') or o['rule']!=rule]
            for who,e,f,met in exact:
                name=f'native-semantic/{rate}/{family}/{who}'
                out['entities'].append(dict(id=name,kind='frame',on=set(),why='independent native final semantic review',source='exact-final-semantic'))
                gaps=list(registry.gaps.get(rule,[]))
                if f is None:gaps.append('exact independent current family/rate scope not on record')
                out['obligations'].append(dict(id=f'{rule} @ native-final:{name}',rule=rule,entity=name,kind='frame',unit='semantic-unit',units={who},required=1,applies='exact current native final semantic review',reason='independent actual human semantic judgment; never release permission',picture=True,gaps=gaps,role='film',artifact=i,stamp=registry.stamp(rule),native_semantic_scope=dict(rate=int(rate),family=family,source_scope=e.get('semantic_scope'))))
                if f and f['verdict']!='FAIL':
                    # Retain explicit nonpass including unwaivable geometry
                    # questions. No waiver can settle such an obligation.
                    answers[rule,name]=dict(original_keys=[f['key']],reviewed=bool(met),state='MET' if met else 'NEEDS REVIEW',why=f['observed'])
                    consumed[f['key']]=f
    return out,answers,consumed
