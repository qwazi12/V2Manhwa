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

def fact(body,project,stamp,author=None):
    raw=body['roles']['raw']
    return SG.facts(action='author-continuity-source' if author is None else 'review-continuity-source',project=project,artifact=raw['id'],version=raw['version'],fingerprint=raw['fp'],sha256=raw['sha256'],gate='source-authority',rule_version=RULES,decision='authored-symbolic-scope' if author is None else 'independent-symbolic-scope-reviewed',evidence=body if author is None else dict(subject=body,author=author),signer=stamp['by'],key_id=stamp['key_id'],event=stamp['event'],time=stamp['time'])
def signatures(doc,body,project,trust,ledger):
    need(type(doc) is dict and set(doc)=={'subject','author','reviewer'} and doc['subject']==body,'review packet does not bind exact current authored source scope')
    a,r=doc['author'],doc['reviewer']
    for s in (a,r):wait(type(s) is dict and set(s)=={'by','key_id','event','time','sig'},'missing actual signed accountable author or reviewer')
    need(a['by']!=r['by'] and a['key_id']!=r['key_id'] and a['event']!=r['event'],'same author/reviewer principal, key or event')
    af,rf=fact(body,project,a),fact(body,project,r,a)
    need(not SG.counts(af,a['sig'],trust,'reviewer',ledger),'author signature rejected')
    need(SG.verify(rf,r['sig'],trust,'reviewer')=='reviewer' and not SG.counts(rf,r['sig'],trust,'reviewer',ledger),'strict independent enrolled reviewer required')
    return True

def gate(c):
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
