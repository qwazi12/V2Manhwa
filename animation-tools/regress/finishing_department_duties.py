"""Paired accept/refuse tests for finish/department_duties.py, data only.

Two unrelated invented stories, each planned by the real planner from typed
sentences: a kitchen and a mountain. Records and verdict rows exist only in
memory. No file is written, no picture, sound or movie is made or read, no
checker or outside program is run, and nothing here is an approval.

    python3 regress/finishing_department_duties.py
"""
import copy,hashlib,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for _p in (str(ROOT/'gates'),str(ROOT/'studio'),str(ROOT)):
    if _p not in sys.path:sys.path.insert(0,_p)
from finish import department_duties as DD,department_chain as DC
from plan import story,planner as PP,schema as X
from studio import production_contract as PC
from manifest import fingerprint,gates_for
import policy as PL,gateset as GS

KITCHEN=dict(source_mode='typed-text',audio_mode='wordless',cast=['cook'],rates=[24],sound_mode='procedural',character_mode='supplied',render_mode='bloodshot')
MOUNTAIN=dict(source_mode='chapter-package',audio_mode='spoken',cast=['climber'],rates=[24,48,60],sound_mode='local-sfx',character_mode='native-generated',render_mode='ordinary-prop')
OPTICAL=dict(MOUNTAIN,render_mode='optical')
def plan(text):return PP.make(story.text_source(text,'typed story'))
def h(*x):return hashlib.sha256('\x00'.join(map(str,x)).encode()).hexdigest()
def ref(a):return dict(id=a['id'],version=a['version'],fp=a['fp'],sha256=a['sha256'])
def seal(a):a['fp']=fingerprint(a['kind'],a['sha256'],a['parents'],a.get('shot'),a.get('frames'),a.get('draft'),a.get('draws'),a.get('guard_parents'));return a
def state(r,d):return next(x for x in r['duties'] if x['duty']==d)
def owed(P,d):return next(x for x in DD.derive(P) if x['duty']==d)

class Records:
    """A plan record and, per offered duty, the record the gate is on and the
    record it judges, with in-memory verdict rows. Which role judges which is
    taken from the real contract, not chosen here."""
    def __init__(s,tag,profile):
        s.tag=tag;s.profile=profile;s.A={};s.V=[];s.producer={};s.D=DD.declared(profile)
        s.Q=DC.roles(profile);s.C=DC.closure(s.Q);s.dp=DC.depth(s.Q);s.add('plan','plan-2','plan',[])
    def add(s,i,kind,role,parents,tool='checker@0123456789ab'):
        a=seal(dict(id=i,kind=kind,path=f'{s.tag}/{i}.json',sha256=h(s.tag,i),version=1,parents=[ref(s.A[p]) for p in parents],shot=None,frames=None,draft=False,note=''))
        s.A[i]=a;s.producer[i]=role
        for g,rv in gates_for(PL.POLICY,kind)[0].items():s.V.append(dict(artifact=i,sha256=a['sha256'],fp=a['fp'],version=1,gate=g,verdict='PASS',rule_version=rv,tool=tool,evidence=[dict(rule='T',verdict='PASS',observed='in-memory test row')]))
        return i
    def rec(s,role,parents):
        i='r:'+role
        if i not in s.A:s.add(i,s.Q[role].kinds[0][0],role,parents)
        return i
    def offer(s,duty):
        """One evidence row for a duty from a gate the profile really declares.
        A checker's gate on a delivery record judges that record. A reviewer's
        gate on a delivery role judges the deepest delivery record that role is
        made from. A gate on any other role judges the record of the first
        role its own role is made from."""
        g=s.D['gates'][duty][0];role=g['role'];ends=set(s.D['delivery_roles'])
        up=(sorted(s.C[role]&ends,key=lambda j:(-s.dp[j],j)) if g['signer'] else []) if role in ends else list(DC.deps(s.Q[role]))[:1]
        j=s.rec(up[0],['plan']) if up else None;i=s.rec(role,[j] if j else ['plan'])
        return dict(duty=duty,artifact=i,gate=g['gate'],judged=j or i,fixture=False)
    def report(s,P,ev,**k):return DD.assess(P,s.profile,ev,s.A,s.V,s.producer,'plan',**k)

def terminals(R):
    ends=set(R.D['delivery_roles']);return sorted(t for t in ends if not any(t in R.C[u] for u in ends if u!=t))
def rated(R,duty):
    """Is this duty's gate on a role made once per rate (so one rate can be missing)?"""
    return all(R.Q[g['role']].rate is not None for g in R.D['gates'][duty])
def offers(R,duty,rates=None,shots=(None,),frames=None):
    """Evidence rows for a duty on every gate role the profile declares for it
    (one per rate where the role is per rate), optionally only for some rates,
    and optionally as one shot-scoped record per shot."""
    out=[];seen=set();ends=set(R.D['delivery_roles'])
    for g in R.D['gates'][duty]:
        role=g['role']
        if role in seen or (rates is not None and R.Q[role].rate is not None and R.Q[role].rate not in rates):continue
        seen.add(role)
        up=(sorted(R.C[role]&ends,key=lambda j:(-R.dp[j],j)) if g['signer'] else []) if role in ends else list(DC.deps(R.Q[role]))[:1]
        for sh in shots:
            tag='' if sh is None else '#'+sh
            def rec(r,parents,scoped):
                i='r:'+r+(tag if scoped else '')
                if i not in R.A:
                    R.add(i,R.Q[r].kinds[0][0],r,parents)
                    if scoped and sh is not None:
                        R.A[i].update(shot=sh,frames=frames);seal(R.A[i]);[v.update(fp=R.A[i]['fp']) for v in R.V if v['artifact']==i]
                return i
            j=rec(up[0],['plan'],False) if up else None;i=rec(role,[j] if j else ['plan'],True)
            out.append(dict(duty=duty,artifact=i,gate=g['gate'],judged=j or i,fixture=False))
    return out
def deliver(R,skip=()):
    """The last delivery record of each rate, made from every record on hand
    whose role the real contract puts upstream of it."""
    for t in terminals(R):
        if R.Q[t].rate in skip or any(p==t for p in R.producer.values()):continue
        R.add('r:'+t,R.Q[t].kinds[0][0],t,sorted({'plan'}|{i for i,p in R.producer.items() if p in R.C[t]}))

class Derive(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.still={'kitchen':plan('A cook waits.'),'mountain':plan('A climber waits.')}
        c.windy={'kitchen':plan('A cook waits. The wind rises.'),'mountain':plan('A climber waits. The wind rises.')}
        c.prop={'kitchen':plan('A cook waits at the table.')}
        c.unread={'kitchen':plan('A cook waits. The sky darkens.'),'mountain':plan('A climber waits. A guide waves.')}
    def test_quiet_words_are_the_planners_own(s):
        for P in s.still.values():
            s.assertEqual(P['status'],'COMPLETE');s.assertEqual({k:P['opening']['world'][k] for k in DD.QUIET},DD.QUIET)
        s.assertTrue(all(DD.active_values().values()));s.assertTrue(set(DD.world_verbs().values())<=set(DD.CHANNEL_STATE))
    def test_always_owed_even_when_silent_and_still(s):
        for name,P in s.still.items():
            with s.subTest(story=name):
                for d in DD.ALWAYS:s.assertEqual(owed(P,d)['owed'],DD.OWED)
                s.assertFalse([x for x in P['sounds'] if x['cue']]);s.assertTrue(any('declared silence' in w for w in owed(P,'audiovisual-review')['because']))
                for d in DD.CONDITIONAL:                       # explicitly absent, with the plan fields that say so
                    r=owed(P,d);s.assertEqual(r['owed'],DD.NOT_OWED);s.assertTrue(r['plan_records'])
        for bad in (None,{},[], 'x'):
            for d in DD.ALWAYS:s.assertEqual(owed(bad,d)['owed'],DD.OWED)
    def test_conditional_owed_from_the_plan(s):
        for name,P in s.windy.items():
            with s.subTest(story=name):
                r=owed(P,'effects-weather');s.assertEqual(P['status'],'COMPLETE');s.assertEqual(r['owed'],DD.OWED);s.assertTrue(any('world gust' in x for x in r['plan_records']))
                s.assertEqual(owed(P,'lighting-change')['owed'],DD.NOT_OWED)
        s.assertEqual(owed(s.prop['kitchen'],'occlusion')['owed'],DD.OWED)
        for name,P in s.still.items():
            q=copy.deepcopy(P);q['opening']['world']['light_level']=sorted(DD.active_values()['light_level'])[0];X.seal(q);s.assertEqual(owed(q,'lighting-change')['owed'],DD.OWED)
            q=copy.deepcopy(P);q['shots'].append(dict(q['shots'][0],id='zz',light='a different light'));X.seal(q);s.assertEqual(owed(q,'lighting-change')['owed'],DD.OWED)
            q=copy.deepcopy(P);q['characters'].append(dict(q['characters'][0],id='second'));q['presence']['second']=copy.deepcopy(next(iter(q['presence'].values())));X.seal(q);s.assertEqual(owed(q,'occlusion')['owed'],DD.OWED)
            q=copy.deepcopy(P);q['opening']['world']['surfaces']['counter_top']='place';X.seal(q);s.assertEqual(owed(q,'occlusion')['owed'],DD.OWED)
    def test_unknown_missing_contradictory_or_unreadable_is_held_never_not_owed(s):
        for name,P in s.unread.items():
            with s.subTest(story=name):
                s.assertTrue(P['unresolved']);s.assertNotIn(DD.NOT_OWED,{owed(P,d)['owed'] for d in DD.CONDITIONAL})
        for name,P in s.still.items():
            def held(change,duties=DD.CONDITIONAL,reseal=True):
                q=copy.deepcopy(P);change(q)
                if reseal:X.seal(q)
                for d in duties:s.assertEqual(owed(q,d)['owed'],DD.HELD,(name,d))
            held(lambda q:q['shots'][0].update(light='changed after sealing'),reseal=False)              # edited after it was sealed
            held(lambda q:q.update(status='BLOCKED'))
            held(lambda q:q['unresolved'].append(dict(unit='x',words='y',why='z',kind='unread',reason='unsupported')))
            held(lambda q:q.pop('presence'));held(lambda q:q.update(format='plan-1'));held(lambda q:q['opening'].pop('world'))
            held(lambda q:q['opening']['world'].update(sky='fog'),('effects-weather',))                 # a word the format does not define
            held(lambda q:q['opening']['world'].pop('wind'),('effects-weather',))
            held(lambda q:q['opening']['world'].update(light_level=None),('lighting-change',))
            held(lambda q:q['beats'][0].pop('state'),('lighting-change','effects-weather'))
            held(lambda q:q['actions'].append(dict(id='zz',actor='world',verb='no-such-verb')),('lighting-change','effects-weather'))
            held(lambda q:q['shots'][0].pop('light'),('lighting-change',))
            held(lambda q:q['presence'].update(nobody=[]),('occlusion',));held(lambda q:q['shots'][0].pop('off_camera'),('occlusion',))
            held(lambda q:q['opening']['world'].pop('ground'),('occlusion',))
            # contradictory: quiet opening, a later state that is not, no action recorded for it: owed, not waved away
            q=copy.deepcopy(P);q['beats'][0]['state']['world']['sky']='rain';X.seal(q);s.assertEqual(owed(q,'effects-weather')['owed'],DD.OWED)

class Evidence:
    @classmethod
    def setUpClass(c):c.P=plan(c.TEXT);c.R=Records(c.TAG,c.PROFILE)
    def fresh(s):return copy.deepcopy(s.R)
    def test_nothing_offered_holds_every_owed_duty(s):
        r=s.R.report(s.P,[]);s.assertEqual(r['delivery'],'HELD');s.assertIs(r['production_ready'],False);s.assertFalse(r['duties_have_evidence_on_record'])
        for d in DD.ALWAYS:s.assertEqual(state(r,d)['state'],DD.HELD)
        for d in r['duties']:s.assertEqual(d['state']==DD.NOT_OWED,d['owed']==DD.NOT_OWED)
        s.assertTrue(r['owner_approval_after_build']);s.assertEqual(r['no_gate_declared'],s.R.D['no_gate_declared'])
    def test_no_gate_declared_is_held_whatever_is_offered(s):
        R=s.fresh();missing=[d for d in DD.ALWAYS if not R.D['gates'][d]]
        have=next(d for d in DD.ALWAYS if R.D['gates'][d]);e=R.offer(have)
        r=R.report(s.P,[dict(e,duty=d) for d in missing]+[e])
        for d in missing:s.assertEqual(state(r,d)['state'],DD.HELD);s.assertTrue(state(r,d)['held_because'][0].startswith('NO GATE DECLARED'))
    def test_accept_then_refuse_each_way(s):
        for duty in [d for d in DD.ALWAYS if s.R.D['gates'][d]]:
            with s.subTest(duty=duty):
                R=s.fresh();rows=offers(R,duty);e,rest=rows[0],rows[1:];deliver(R);r=R.report(s.P,rows);row=state(r,duty)   # every rate, and the delivered records
                s.assertEqual(row['evidence'][0]['refused'],[]);s.assertEqual(row['state'],DD.ON_RECORD)          # accepted, and still
                s.assertEqual(r['delivery'],'HELD');s.assertIs(r['production_ready'],False);s.assertIs(r['signatures_verified'],False)   # not approved
                def refused(change,word):
                    Q=copy.deepcopy(R);x=dict(e);change(Q,x);out=state(Q.report(s.P,[x]+rest),duty)
                    s.assertEqual(out['state'],DD.HELD,word);s.assertTrue(any(w.startswith(words(word)) for y in out['evidence'] for w in y['refused']),(word,out['evidence']))
                i=e['artifact'];j=e['judged'];words=lambda w:(w,) if isinstance(w,str) else w
                def redo(Q,i,**k):Q.A[i].update(k);seal(Q.A[i]);[v.update(fp=Q.A[i]['fp']) for v in Q.V if v['artifact']==i]
                refused(lambda Q,x:redo(Q,i,draft=True),'DRAFT')
                refused(lambda Q,x:(Q.A['plan'].update(sha256=h('new'),version=2),seal(Q.A['plan'])),'STALE INPUT')
                refused(lambda Q,x:Q.producer.update({i:next(k for k,v in DC.roles(s.PROFILE).items() if v.mode=='diagnostic')}),'DIAGNOSTIC')
                refused(lambda Q,x:Q.producer.pop(i),'FOREIGN SCOPE')
                refused(lambda Q,x:redo(Q,j,parents=[]),('FOREIGN SCOPE','STALE INPUT'))       # not made from the selected plan
                refused(lambda Q,x:x.pop('fixture'),'FIXTURE');refused(lambda Q,x:x.update(fixture=True),'FIXTURE')
                refused(lambda Q,x:[v.update(tool='synthetic-fixture') for v in Q.V if v['artifact']==i],'FIXTURE')
                refused(lambda Q,x:[v.update(verdict='FAIL') for v in Q.V if v['artifact']==i and v['gate']==x['gate']],'FAIL')
                refused(lambda Q,x:Q.V.__setitem__(slice(None),[v for v in Q.V if not(v['artifact']==i and v['gate']==x['gate'])]),'NO VERDICT')
                refused(lambda Q,x:x.update(as_owner_signature=True),'NOT AN OWNER SIGNATURE')
                refused(lambda Q,x:x.update(artifact='nowhere'),'UNREGISTERED')
                og=next(((a,g) for a in (i,j) for g in R.D['owner_gates'] if g['kind']==R.A[a]['kind']),None)
                if og:refused(lambda Q,x:x.update(artifact=og[0],gate=og[1]['gate']),'OWNER GATE')
                if i!=j:
                    rr=next(k for k,v in DC.roles(s.PROFILE).items() if v.department=='render' and v.workers)
                    refused(lambda Q,x:Q.producer.update({i:rr}),'RENDERER');refused(lambda Q,x:Q.producer.update({i:Q.producer[j]}),'SAME PRODUCER')
                    refused(lambda Q,x:redo(Q,i,parents=[ref(Q.A['plan'])]),'FOREIGN SCOPE')
                else:                                             # the gate's own checker must not be the renderer's or the producer's code
                    k=R.A[i]['kind'];g=e['gate'];fn,files=GS.ROUTES[k][g][0],list(GS.ROUTES[k][g][1]);Q=DC.roles(s.PROFILE)
                    for word,w in (('RENDERER',next(w for v in Q.values() if v.department=='render' for w in v.workers)),('SAME PRODUCER',Q[R.producer[i]].workers[0])):
                        routes={**GS.ROUTES,k:{**GS.ROUTES[k],g:(fn,files+[w])}};out=state(R.report(s.P,rows,routes=routes),duty)
                        s.assertEqual(out['state'],DD.HELD);s.assertTrue(any(x.startswith(word) for x in out['evidence'][0]['refused']),word)
    def test_owner_gates_stay_outstanding_with_everything_on_record(s):
        R=s.fresh();ev=[R.offer(d) for d in DD.ALWAYS if R.D['gates'][d]];r=R.report(s.P,ev)
        s.assertEqual([x for x in r['owner_approval_after_build'] if x['gate']],[dict(g,why=x['why']) for g,x in zip(R.D['owner_gates'],r['owner_approval_after_build'])])
        s.assertTrue(R.D['owner_gates']);s.assertIsNone(r['owner_approval_after_build'][-1]['gate']);s.assertEqual(r['delivery'],'HELD')
        s.assertIn('owner approval of the actual scene and video is outstanding',r['delivery_held_because'])
    def test_not_owed_needs_no_evidence_and_unknown_is_held(s):
        r=s.R.report(s.P,[])
        for d in DD.CONDITIONAL:
            if state(r,d)['owed']==DD.NOT_OWED:s.assertEqual(state(r,d)['held_because'],[])
        q=copy.deepcopy(s.P);q['status']='BLOCKED';X.seal(q);r=s.R.report(q,[])
        for d in DD.CONDITIONAL:
            if owed(q,d)['owed']==DD.HELD:s.assertTrue(state(r,d)['held_because'][0].startswith('UNKNOWN OBLIGATION'));s.assertIn(d,r['held_duties'])
class Kitchen(Evidence,unittest.TestCase):TAG='kitchen';PROFILE=KITCHEN;TEXT='A cook waits.'
class Mountain(Evidence,unittest.TestCase):TAG='mountain';PROFILE=MOUNTAIN;TEXT='A climber waits. The wind rises.'
class MountainOptical(Evidence,unittest.TestCase):TAG='mountain';PROFILE=OPTICAL;TEXT='A climber waits. The wind rises.'

class LegacyAndDefaultProfiles(unittest.TestCase):
    """This module changes nothing about today's contract, policy or routes,
    in the default profile or any other, and does not make any of them pass."""
    def digest(s):
        out={}
        for name,args in (('default',('typed-text','wordless',['cook'],[24])),('legacy-local-sfx',('typed-text','spoken',['cook'],[24],'local-sfx')),
                          ('optical',('chapter-package','spoken',['climber'],[24,48,60],'local-sfx','native-generated','optical')),('ordinary-prop',('chapter-package','spoken',['climber'],[24,48,60],'procedural','native-generated','ordinary-prop'))):
            Q=PC.requirements(*args);out[name]=h(json.dumps({i:[v.department,v.kinds,v.direct,v.ancestors,v.any_direct,v.any_ancestors,v.guard_direct,v.mode,v.optional] for i,v in Q.items()},sort_keys=True,default=str))
        out['policy']=h(json.dumps(PL.POLICY,sort_keys=True,default=str));out['routes']=h(json.dumps({k:{g:[v[0].__module__,v[0].__name__,list(v[1])] for g,v in r.items()} for k,r in GS.ROUTES.items()},sort_keys=True))
        out['owed']=h(json.dumps([DC.owed_qc(p) for p in (KITCHEN,MOUNTAIN,OPTICAL)],sort_keys=True));return out
    def test_positive_contract_policy_and_routes_are_untouched(s):
        before=s.digest();P=plan('A cook waits.')
        for prof in (KITCHEN,MOUNTAIN,OPTICAL):
            R=Records('x',prof);DD.declared(prof);ev=[e for d in DD.ALWAYS if R.D['gates'][d] for e in offers(R,d)];deliver(R);R.report(P,ev)
        s.assertEqual(s.digest(),before)
        s.assertEqual(PC.requirements('typed-text','wordless',['cook'],[24]).keys(),DC.roles(KITCHEN).keys())   # the defaults are the default profile
    def test_negative_default_profile_gaps_are_held_not_passed(s):
        P=plan('A cook waits.')
        for prof in (KITCHEN,MOUNTAIN,OPTICAL):
            with s.subTest(render=prof['render_mode']):
                R=Records('x',prof);ev=[e for d in DD.ALWAYS if R.D['gates'][d] for e in offers(R,d)];deliver(R);r=R.report(P,ev)
                s.assertEqual(r['held_duties'],[d for d in DD.ALWAYS if not R.D['gates'][d]])
                s.assertEqual(r['delivery'],'HELD');s.assertIs(r['production_ready'],False)
        s.assertEqual(DD.declared(KITCHEN)['no_gate_declared'],[])                                             # the finished film answers every duty
        s.assertEqual({(x['kind'],x['gate']) for d in DD.CONDITIONAL for x in DD.declared(KITCHEN)['gates'][d]}&{('film','continuity')},{('film','continuity')})
        for d in DD.DUTIES:
            pol=copy.deepcopy(PL.POLICY)
            for x in DD.declared(KITCHEN)['gates'][d]:pol['gates'][x['kind']].pop(x['gate'],None)
            s.assertIn(d,DD.declared(KITCHEN,policy=pol)['no_gate_declared'])                        # a gate removed from policy is a gap at once
if __name__=='__main__':unittest.main(verbosity=1)
