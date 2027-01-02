"""Independent source-authoring admission, not physical/visual approval."""
from fractions import Fraction
from bisect import bisect_right
from pathlib import Path
from studio import signer as SG
from world import continuity_directives as CD,continuity_record as CR,plan_world as PW,actor_state as ACT,state_gate as WG
from plan import continuity_obligations as CO
from motion import stage as ST
from finish import production_cels as PC
RULES='continuity-authority-1'
FORMAT='continuity-author-review-1'
APPROVED_RULES='continuity-authority-2';APPROVED_FORMAT='continuity-author-review-2'
class Hold(ValueError):pass
def need(ok,msg):
    if not ok:raise ValueError(msg)
def wait(ok,msg):
    if not ok:raise Hold(msg)

def coverage(P,S,L,U,pins):
    need(CO.verify(P,CO.canon(L)) and S['source']['plan_sha256']==P['plan_sha256'],'foreign source/stage obligations')
    clock=ST.clock(S);per=Fraction(clock.hz)/Fraction(*P['timing']['hz'])
    need(per.denominator==1 and P['timing']['frames']*per==clock.terminal_i,'exact source/native clock mismatch');per=int(per)
    need(type(U) is dict and set(U)=={'format','plan_sha256','stage_sha256','ledger_sha256','actors','props','air'} and U['format']==CD.FORMAT,'invalid exact authored world envelope')
    need(all(U[k+'_sha256']==pins[k]['sha256'] for k in ('plan','stage','ledger')),'stale authored world source pins')
    cast=set(L['actors']);props=set(L['props'])
    need(cast=={x['id'] for x in S['people']} and props=={x['id'] for x in S['things']},'foreign/missing source actor or prop')
    need(type(U['actors']) is dict and set(U['actors'])<=cast and type(U['props']) is dict and set(U['props'])<=props,'foreign authored identity')
    vals={a:PW.intervals(U['actors'].get(a,[]),clock,'authored '+a) for a in cast}
    starts={a:[r['f'][0] for r in L['actors'][a]] for a in cast}
    def source_actor(a,i):return L['actors'][a][bisect_right(starts[a],i//per)-1]['state']
    checked=0
    for a in sorted(cast):
        for v in U['actors'].get(a,[]):
            need(set(v)<={'i','condition','breathing','source','fallback_attention','idle_intent','still_reason','action_choice'} and v.get('condition') in ACT.CONDITIONS and type(v.get('breathing')) is bool and PW.text(v.get('source')),'invalid authored source assertion')
        for seg in L['actors'][a]:
            lo,hi=[f*per for f in seg['f']]
            for i in range(lo,hi):
                who=seg['state'];v=vals[a][i]
                if not seg['present']:
                    need(v is None,'authored action or state for absent actor')
                    continue
                wait(v is not None,'present actor missing independent authored state at native '+str(i))
                need(who['conscious']==(v['condition'] not in ('dead','unconscious')),'authored source consciousness contradiction')
                wait(not who['conscious'] or v['breathing'] is True,'conscious actor breathing evidence missing')
                if who['conscious'] and who.get('attention') is None:
                    f=v.get('fallback_attention');target=f.get('actor') if isinstance(f,dict) and f.get('kind')=='actor' else None
                    actual={target:source_actor(target,i)} if target in cast else {}
                    att=CD.fallback(v,a,cast,props,{'people':actual},i)
                    wait(att is not None and att.get('kind')!='none','unknown conscious attention has no authored fallback')
                if not seg.get('activity'):
                    wait(PW.text(v.get('idle_intent')) and PW.text(v.get('still_reason')),'source gap needs explicit individual idle intent')
                checked+=1
    return dict(checked_source_native_actor_ticks=checked,scope=[0,clock.terminal_i],authority='EXPLICIT_AUTHORED_SYMBOLIC_STATE_ONLY',force_material_visual_approved=False)

def symbolic_coverage(P,S,L,U,pins):
    """Additional production-symbolic scope: terminal lifecycle, prop owner
    and effect inventories are source obligations, not measured geometry.
    Unknown native material/physics and artistic performance still require
    their existing downstream gates.
    """
    from plan import schema as X
    v=coverage(P,S,L,U,pins);clock=ST.clock(S);end=clock.terminal_i
    per=int(Fraction(clock.hz)/Fraction(*P['timing']['hz']))
    cast=set(L['actors']);props=set(L['props']);objects={r['id'] for r in S['objects']}
    V=X.View(P);terminal=V.state_at(V.N)
    for a in sorted(cast):
        au=PW.intervals(U['actors'].get(a,[]),clock,'authored '+a);d=au[end];p=terminal['people'][a]
        if not p['present']:need(d is None,'authored terminal state for absent actor');continue
        wait(d is not None,'missing terminal actor symbolic state')
        need(p['conscious']==(d['condition'] not in ('dead','unconscious')),'terminal consciousness contradiction')
        wait(not p['conscious'] or d['breathing'] is True,'terminal conscious breathing intent missing')
        if p['attention'] is None:
            att=CD.fallback(d,a,cast,props,terminal,end)
            wait(att is not None and (not p['conscious'] or att.get('kind')!='none'),'missing terminal symbolic attention')
        elif p['attention'] in cast:wait(terminal['people'][p['attention']]['present'],'terminal attention target departed')
        elif p['attention'] not in props:raise Hold('terminal symbolic attention target unsupported')
        active=[q for q in P['actions'] if q['actor']==a and V.T[q['id']]['f'][1]==V.N]
        if not active:wait(PW.text(d.get('idle_intent')) and PW.text(d.get('still_reason')),'terminal individual idle intent missing')
    # Validate each explicit prop handling declaration against persistent
    # source ownership and holding side on every native tick, including cut
    # and terminal state. Metric quantities remain signed author hypotheses.
    wait(set(U['props'])==props,'missing explicit symbolic prop handling scope')
    intervals={}
    for pid,d in U['props'].items():
        need(type(d) is dict and set(d)=={'source','max_speed_mps','attachments'} and PW.text(d['source']) and ST.number(d['max_speed_mps']) and d['max_speed_mps']>0,'invalid authored prop handling declaration')
        for r in d['attachments']:
            need(set(r)=={'i','actor','joint','offset_world_m'} and r['actor'] in cast and PW.text(r['joint']) and ST.vec(r['offset_world_m'],3),'invalid authored attachment')
        intervals[pid]=PW.intervals(d['attachments'],clock,pid+' attachment')
    for pid in sorted(props):
        def check(st,holders,i):
            owner=st.get('held_by');a=intervals[pid][i]
            if owner is None:need(a is None,'attachment without source owner '+pid)
            else:
                wait(a is not None,'missing source owner attachment '+pid)
                need(a['actor']==owner and any(h['actor']==owner and a['joint'] in (h['hand'][0]+'wrist',h['hand'][0]+'hand') for h in holders),'attachment contradicts source owner/holding side '+pid)
        for seg in L['props'][pid]:
            lo,hi=[f*per for f in seg['f']]
            for i in range(lo,hi):check(seg['state'],seg['holders'],i)
        st=terminal['things'][pid];holders=[dict(actor=a,hand=h) for a,x in terminal['people'].items() for h,value in x['hands'].items() if value==pid]
        check(st,holders,end)
    # Explicit air inventory membership and coverage only. Empty inventory
    # is an author claim, not a verified absence of weather/forces/materials.
    air=U['air'];wait(type(air) is dict,'independent symbolic air inventory absent')
    need(set(air)=={'source','scope','entities','coverage','gravity_mps2','field'} and PW.text(air['source']),'invalid exact symbolic air envelope')
    scope=PW.roster(air['scope'],'symbolic effect scope');entities=PW.roster(air['entities'],'symbolic entities');cover=PW.roster(air['coverage'],'symbolic coverage')
    need(set(scope)==set(entities) and set(cover)==cast|props|objects,'symbolic effect inventory/subject coverage differs')
    effect_ids=[]
    for who,r in cover.items():
        need(PW.text(r.get('source')) and type(r.get('effects')) is list and len(set(r['effects']))==len(r['effects']) and (r['effects'] or PW.text(r.get('none_reason'))),'explicit effect subject coverage or none reason required')
        need(r.get('fixture') is not True,'fixture air coverage is not independent source authoring')
        effect_ids.extend(r['effects'])
        for eid in r['effects']:
            need(eid in scope,'foreign symbolic effect entity')
            if scope[eid].get('anchor') is not None:need(scope[eid]['anchor'].get('actor')==who,'symbolic effect attached to another subject')
    need(len(effect_ids)==len(set(effect_ids)) and set(effect_ids)==set(scope),'duplicate or omitted symbolic effect')
    for eid,r in scope.items():
        e=entities[eid]
        need(PW.text(r.get('source')) and PC.hx(r.get('source_sha256')) and all(r.get(k)==e.get(k) for k in ('kind','mode','anchor')) and e.get('material_source')==r['source'] and r.get('fixture') is not True and e.get('fixture') is not True,'foreign exact symbolic effect source/role')
    weather=any(q['actor']=='world' and q['verb'] in ('gust','calm') for q in P['actions'])
    if weather or S.get('wind') is not None:wait(isinstance(S.get('wind'),dict) and S['wind']==air['field'],'source weather/wind declaration missing exact native stage field')
    # No actual field, material, surface, force or particle simulation asserted.
    return {**v,'terminal_lifecycle_checked':True,'prop_native_ticks_checked':len(props)*(end+1),'effect_subjects':sorted(cover),'effect_entities':sorted(scope),'material_physical_visual_owed':True}

def approved_review_subject(m,c,rec,selected):
    """Current exact independently reviewed raw symbolic authoring only.
    Review subject derivation only. Does not authorize copying, enactment or
    registration. Caller proves exact selected live ancestry.
    """
    ids=CR.roles(m,selected,{'plan':'plan-2','stage':'stage','ledger':CR.APPROVED_LEDGER,'raw':'data'})
    need(all(rec[i][1].get('draft') is False for i in selected),'draft source/author/review cannot supply approved symbolic authoring')
    wait(m.source_ok(),'current owner source scope required')
    PC.approved(c,m,[ids['plan'],ids['stage'],ids['ledger']])
    a=rec[ids['ledger']][1];p=ids['plan'];s=ids['stage']
    need(p in PC.selected(rec[s][1]),'foreign stage has no exact selected plan')
    rr=CR.roles(m,PC.selected(a),{'plan':'plan-2','requirements':CR.SOURCE_REQUIREMENTS})
    need(rr['plan']==p,'foreign selected approved source ledger')
    raw_l=CR.approved_ledger(m,c,rec,PC.selected(a),PC.guarded(a))
    need(Path(rec[ids['ledger']][0]).read_bytes()==raw_l,'approved source ledger differs from exact replay')
    P,S,L,U=[WG.read(rec[ids[k]][0]) for k in ('plan','stage','ledger','raw')]
    pins={k:PC.pin(rec[i][1]) for k,i in ids.items()}
    v=symbolic_coverage(P,S,L,U,pins)
    body=dict(format=APPROVED_FORMAT,project_identity=m.source_scope()['identity'],source_event=m.d['source']['event'],roles={**pins,'requirements':PC.pin(rec[rr['requirements']][1])},scope=v)
    return Path(rec[ids['raw']][0]).read_bytes(),body

def approved_author(m,c,rec,selected,guards):
    from studio import typed_continuity_intake as intake
    g=[i for i in guards if rec[i][1]['kind']!='code']
    wait(g,'missing separately signed current author and reviewer packet')
    need(len(g)==1 and rec[g[0]][1]['kind'] in ('data',intake.KIND) and not set(selected)&set(guards),'exact one separate independent author review guard required')
    need(all(rec[i][1].get('draft') is False for i in guards),'draft author review cannot supply approved symbolic authoring')
    raw,body=approved_review_subject(m,c,rec,selected)
    review,=g
    if rec[review][1]['kind']==intake.KIND:
        doc=intake.review(m,c,rec,selected,review,body)
    else:
        need(not PC.selected(rec[review][1]) and not PC.guarded(rec[review][1]),
             'original review must be an independent source')
        doc=WG.read(rec[review][0])
    signatures(doc,body,m.project,m.trust,m.ledger())
    return raw,body
def fact(body,project,stamp,author=None):
    raw=body['roles']['raw']
    return SG.facts(action='author-continuity-source' if author is None else 'review-continuity-source',project=project,artifact=raw['id'],version=raw['version'],fingerprint=raw['fp'],sha256=raw['sha256'],gate='source-authority',rule_version=APPROVED_RULES if body.get('format')==APPROVED_FORMAT else RULES,decision='authored-symbolic-scope' if author is None else 'independent-symbolic-scope-reviewed',evidence=body if author is None else dict(subject=body,author=author),signer=stamp['by'],key_id=stamp['key_id'],event=stamp['event'],time=stamp['time'])
def signatures(doc,body,project,trust,ledger):
    need(type(doc) is dict and set(doc)=={'subject','author','reviewer'} and doc['subject']==body,'review packet does not bind exact current authored source scope')
    a,r=doc['author'],doc['reviewer']
    for s in (a,r):wait(type(s) is dict and set(s)=={'by','key_id','event','time','sig'},'missing actual signed accountable author or reviewer')
    need(a['by']!=r['by'] and a['key_id']!=r['key_id'] and a['event']!=r['event'],'same author/reviewer principal, key or event')
    af,rf=fact(body,project,a),fact(body,project,r,a)
    need(not SG.counts(af,a['sig'],trust,'reviewer',ledger),'author signature rejected')
    need(SG.verify(rf,r['sig'],trust,'reviewer')=='reviewer' and not SG.counts(rf,r['sig'],trust,'reviewer',ledger),'strict independent enrolled reviewer required')
    return True

def approved_gate(c):
    from finish import production_cel_worker as CW
    def line(v,msg):
        r=CR.row(c,'CONT-AUTH-02',v,msg,'measured' if v=='PASS' else 'declared')
        r['expected']='actual current distinct signed symbolic author/reviewer scope; no physical/material/visual or release authority'
        r['evidence'].update(checker='world/continuity_authority.py',checker_version=APPROVED_RULES)
        return [r]
    try:
        from world import source_proof as SP
        SP.require_local_scope(c.m,c.project,[c.id]);m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==CR.APPROVED_AUTHOR and a['draft'] is False,'draft/foreign approved symbolic author')
        ids,guards=PC.selected(a),PC.guarded(a);_,_,rec=CW.selected_tree(m,c.root,c.project,ids,guards)
        raw,_=approved_author(m,c,rec,ids,guards)
        need(raw==c.file.read_bytes(),'approved symbolic authored bytes changed')
        again,rs=WG.snapshot(c);need(rs==S and again.source_ok() and again.d['source']==m.d['source'],'current exact author scope or source grant changed')
        m.keep_events()
        return line('PASS','current independently signed exact symbolic author scope only')
    except (Hold,PC.Hold) as e:return line('NEEDS REVIEW',str(e))
    except (Exception,SystemExit) as e:return line('FAIL',str(e))
def gate(c):
    if c.m.d['artifacts'][c.id]['kind']==CR.APPROVED_AUTHOR:return approved_gate(c)
    def line(v,why):
        r=CR.row(c,'CONT-AUTH-01',v,why,'measured' if v=='PASS' else 'declared')
        r['expected']='independently signed exact authored symbolic world state; actual native physical/material/art remains owed'
        r['evidence'].update(checker='world/continuity_authority.py',checker_version=RULES)
        return [r]
    try:
        m,S=WG.snapshot(c);a=S[c.id][0];need(a['kind']==CR.AUTHOR,'wrong authored continuity artifact')
        ids=CR.roles(m,CR.selected(a,S),{'plan':'plan-2','stage':'stage','ledger':CR.LEDGER,'raw':'data'})
        guards=[x['id'] for x in a.get('guard_parents',[]) if S[x['id']][0]['kind']!='code']
        wait(guards,'missing separately signed current author and reviewer packet')
        need(len(guards)==1 and S[guards[0]][0]['kind']=='data' and S[guards[0]][0].get('draft') is False,'exact one independent current author review guard')
        wait(m.source_ok(),'current owner source scope required')
        need(all(S[ids[x]][0].get('draft') is False for x in ('plan','stage','raw')),'draft source/stage/raw is not approved world authoring')
        PC.approved(c,m,[ids['plan'],ids['stage']])
        from gateset import Ctx
        ledger=ids['ledger'];fs=CR.source(Ctx(c.root,c.project,S[ledger][1],m=m,id=ledger))
        need(any(f['rule']=='CONT-01' and f['verdict']=='PASS' for f in fs) and not any(f['verdict']=='FAIL' for f in fs),'exact symbolic source obligation replay failed')
        # Independent source-approval guard is mandatory, not merely a successful legacy diagnostic.
        wait(any(S[x['id']][0]['kind']==CR.SOURCE_REQUIREMENTS for x in S[ledger][0].get('guard_parents',[])),'legacy source ledger lacks independent approved requirements guard')
        p,s,l,u=[WG.read(S[ids[x]][1]) for x in ('plan','stage','ledger','raw')]
        need(Path(S[ids['raw']][1]).read_bytes()==c.file.read_bytes(),'authored bytes differ from independent raw')
        pins={k:PC.pin(S[i][0]) for k,i in ids.items()};v=coverage(p,s,l,u,pins)
        body=dict(format=FORMAT,project_identity=m.source_scope()['identity'],roles=pins,scope=v)
        signatures(WG.read(S[guards[0]][1]),body,m.project,m.trust,m.ledger())
        need(WG.snapshot(c)[1]==S,'source author review scope changed')
        m.keep_events()
        return line('PASS','exact source-bound authored symbolic scope and distinct cryptographic review; no physical or visual approval')
    except (Hold,PC.Hold) as e:return line('NEEDS REVIEW',str(e))
    except (Exception,SystemExit) as e:return line('FAIL',str(e))
REGISTRY=[dict(id='CONT-AUTH-01',family='continuity-record',purpose='independent source-authored symbolic world authority; physical and visual approval stays separate',applies_to=['studio'],inputs=['continuity-authoring','data','source-continuity-requirements'],unit='item',tolerance='exact current approved symbolic source and distinct signed author/reviewer scope',tolerance_source='current sealed source/plan/stage and explicit independent authored state',department='world',severity='blocking',checker='world/continuity_authority.py:gate',controls=['continuity_authority:test_exact_scope'],faults=['continuity_authority:test_missing_or_wrong_actor','continuity_authority:test_signed_distinct_reviewer'])]

REGISTRY.append(dict(id='CONT-AUTH-02',family='continuity-record',purpose='current exact signed source symbolic author and reviewer; terminal actor, prop ownership and effect inventory',applies_to=['studio'],inputs=[CR.APPROVED_LEDGER,CR.APPROVED_AUTHOR,CR.SOURCE_REQUIREMENTS],unit='item',tolerance='exact current source and distinct author/reviewer packet, no native/material/visual proof',tolerance_source='current source obligations and authored symbolic state',department='world',severity='blocking',checker='world/continuity_authority.py:approved_gate',controls=['approved_symbolic_continuity:test_two_worlds_exact_symbolic'],faults=['approved_symbolic_continuity:test_missing_review_or_wrong_packet','approved_symbolic_continuity:test_wrong_prop_and_effect_scope','approved_symbolic_continuity:test_missing_terminal_actor']))
