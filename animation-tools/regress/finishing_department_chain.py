"""Paired positive/negative data-only tests for finish/department_chain.py.

Two unrelated made-up productions, built in memory from the real production
contract and the real policy: a wordless kitchen scene for two people, and a
spoken mountain scene for one. No file is written, no picture, sound or movie
is made or read, no checker or outside program is run, and every verdict row
here is an unsigned synthetic fixture that exists only inside the test.

    python3 regress/finishing_department_chain.py
"""
import copy,hashlib,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
for _p in (str(ROOT/'gates'),str(ROOT/'studio'),str(ROOT)):
    if _p not in sys.path:sys.path.insert(0,_p)
from finish import department_chain as DC
from manifest import fingerprint,gates_for
import policy as PL,gateset as GS

KITCHEN=dict(source_mode='typed-text',audio_mode='wordless',cast=['cook','guest'],rates=[24],sound_mode='procedural',character_mode='supplied',render_mode='bloodshot')
MOUNTAIN=dict(source_mode='chapter-package',audio_mode='spoken',cast=['climber'],rates=[24,48,60],sound_mode='local-sfx',character_mode='native-generated',render_mode='ordinary-prop')
def h(*x):return hashlib.sha256('\x00'.join(map(str,x)).encode()).hexdigest()
def ref(a):return dict(id=a['id'],version=a['version'],fp=a['fp'],sha256=a['sha256'])
def seal(a):
    a['fp']=fingerprint(a['kind'],a['sha256'],a['parents'],a.get('shot'),a.get('frames'),a.get('draft'),a.get('draws'),a.get('guard_parents'));return a
def rows_for(a,verdict='PASS'):
    out=[]
    for g,rv in gates_for(PL.POLICY,a['kind'])[0].items():
        out.append(dict(artifact=a['id'],sha256=a['sha256'],fp=a['fp'],version=a['version'],gate=g,verdict=verdict,rule_version=rv,tool='synthetic-fixture',
                        evidence=[dict(rule='FIXTURE',verdict=verdict,observed='synthetic row made inside a test')]))
    return out

class Production:
    """Every required role of a profile, bound to one stage, with a record for
    every declared output made from the records of the roles it is declared
    to be made from, and one fixture verdict row for every gate it owes."""
    def __init__(s,tag,profile):
        s.tag=tag;s.profile=profile;s.Q=Q=DC.roles(profile);s.C=DC.closure(Q);D=DC.depth(Q)
        s.stages=[];s.bindings={};s.artifacts={};s.verdicts=[];s.made={}
        for i in sorted(Q,key=lambda i:(D[i],i)):
            if DC.required(Q[i]):s.add(i)
    def add(s,i,parents=None,diagnostic=False):
        v=s.Q[i];sid=f'{s.tag}.{i}';outs=[dict(id=f'{sid}#{k}.{n}',kind=k,path=f'{s.tag}/{i}/{k}-{n}.json') for k,c in v.kinds for n in range(c)]
        st=dict(id=sid,department=v.department,run=['{py}','fixture'],makes=outs,needs=[f'{s.tag}.{j}' for j in DC.deps(v) if j in s.made])
        if diagnostic:st['diagnostic']=True
        s.stages.append(st);s.bindings[i]=[sid];s.made[i]=[]
        sel=[ref(s.artifacts[a]) for j in dict.fromkeys(v.direct+v.ancestors+v.any_direct+v.any_ancestors) if j in s.made and j not in v.guard_direct for a in s.made[j]] if parents is None else parents
        guards=[ref(s.artifacts[a]) for j in v.guard_direct if j in s.made for a in s.made[j]] if parents is None else []
        for o in outs:
            a=seal(dict(id=o['id'],kind=o['kind'],path=o['path'],sha256=h(s.tag,o['id']),version=1,parents=copy.deepcopy(sel),shot=None,frames=None,draft=False,note='',**({'guard_parents':copy.deepcopy(guards)} if guards else {})))
            s.artifacts[a['id']]=a;s.made[i].append(a['id']);s.verdicts+=rows_for(a)
    def copy(s):
        c=copy.copy(s);c.stages=copy.deepcopy(s.stages);c.bindings=copy.deepcopy(s.bindings);c.artifacts=copy.deepcopy(s.artifacts);c.verdicts=copy.deepcopy(s.verdicts);c.made=copy.deepcopy(s.made);return c
    def report(s,policy=None):return DC.assess(s.profile,s.stages,s.bindings,s.artifacts,s.verdicts,policy=policy)
    # helpers that choose roles from the contract, never by a typed name
    def in_link(s,link,want=lambda v:True):return [i for i,v in s.Q.items() if DC.link_of(v)==link and i in s.made and want(v)]
    def delivery(s):return s.in_link('delivery')
    def consumers(s,i):return [j for j in s.made if i in DC.deps(s.Q[j])]
    def remake(s,i,**change):
        """Register role i again as a new version, without touching anything made from it."""
        for a in s.made[i]:
            r=s.artifacts[a];r.update(change);r['sha256']=h(s.tag,a,'again',r['version']);r['version']+=1;seal(r)
    def recheck(s,i):
        for a in s.made[i]:s.verdicts+=rows_for(s.artifacts[a])
    def unbind(s,i):
        sid=s.bindings.pop(i)[0];s.stages=[st for st in s.stages if st['id']!=sid]
        for st in s.stages:st['needs']=[n for n in st['needs'] if n!=sid]

def role(r,i):return next(x for l in r['links'] for x in l['roles'] if x['role']==i)
def link(r,name):return next(l for l in r['links'] if l['link']==name)
def codes(r,i):return {f['code'] for f in role(r,i)['faults']}
def all_faults(r):return [f for l in r['links'] for x in l['roles'] for f in x['faults']]

class Both:
    """Every test below runs in both productions."""
    @classmethod
    def setUpClass(c):c.base=Production(c.TAG,c.PROFILE);c.clean=c.base.report()

    def test_positive_complete_record_has_no_fault_and_is_still_not_approved(s):
        r=s.clean;s.assertEqual(all_faults(r),[]);s.assertEqual(r['project_faults'],[])
        H=PL.POLICY['human'];rv=[x for l in r['links'] for y in l['roles'] for x in y['reviews']]
        s.assertTrue(rv,'this profile owes gates only a person answers');s.assertEqual({x['code'] for x in rv},{'SIGNATURE UNVERIFIED'});s.assertTrue(all(x['gate'] in H for x in rv))
        s.assertEqual(r['verdict'],DC.REVIEW);s.assertIs(r['production_ready'],False);s.assertIs(r['witnessed'],False);s.assertIs(r['signatures_verified'],False)
        for l in r['links']:
            s.assertIn(l['verdict'],(DC.REVIEW,DC.RECORDED,DC.UNDECLARED));s.assertEqual(l['blocked_by'],[])
            if l['verdict']==DC.UNDECLARED:s.assertEqual(l['required_roles'],0)
            if l['verdict']==DC.RECORDED:s.assertTrue(l['required_roles'] and l['bound_roles']>=l['required_roles'])
        s.assertEqual(r['retake']['roots'],[]);s.assertEqual(r['retake']['repeat'],[]);s.assertEqual(set(r['retake']['untouched']),set(s.base.made))
        s.assertNotIn('PASS',{l['verdict'] for l in r['links']}|{r['verdict']})
    def test_negative_unsigned_person_gate_without_any_row_blocks(s):
        p=s.base.copy();H=PL.POLICY['human'];p.verdicts=[v for v in p.verdicts if v['gate'] not in H];r=p.report()
        s.assertEqual(r['verdict'],DC.BLOCKED);s.assertTrue(all_faults(r));s.assertEqual({f['code'] for f in all_faults(r) if f['gate'] in H},{'NO VERDICT'})
    def test_negative_missing_link(s):
        for name in ('exposure','layers','render','sound'):
            with s.subTest(link=name):
                p=s.base.copy();i=p.in_link(name)[0];p.unbind(i);r=p.report()
                s.assertIn('MISSING LINK',codes(r,i));s.assertEqual(link(r,name)['verdict'],DC.BLOCKED);s.assertEqual(r['verdict'],DC.BLOCKED)
                for d in p.delivery():
                    if i in p.C[d]:s.assertEqual(role(r,d)['state'],DC.BLOCKED);s.assertIn(i,role(r,d)['blocked_by'])
                s.assertTrue(any(i in p.C[d] for d in p.delivery()))
    def test_negative_declared_output_never_registered(s):
        p=s.base.copy();i=p.delivery()[0];a=p.made[i][0];del p.artifacts[a];r=p.report()
        s.assertIn('UNREGISTERED',codes(r,i));s.assertEqual(link(r,'delivery')['verdict'],DC.BLOCKED)
    def test_negative_stale_upstream_blocks_downstream_and_retake_is_scoped(s):
        p=s.base.copy();i=p.in_link('camera')[0];p.remake(i);r=p.report()
        s.assertEqual(codes(r,i),{'STALE VERDICT'})                       # changed and not checked again
        for j in p.consumers(i):s.assertIn('STALE INPUT',codes(r,j))
        for d in p.delivery():s.assertEqual(role(r,d)['state'],DC.BLOCKED)
        s.assertEqual(r['retake']['roots'],[i])
        down={j for j in p.made if i in p.C[j]};s.assertEqual(set(r['retake']['repeat']),down|{i})
        s.assertTrue(r['retake']['untouched']);s.assertEqual(set(r['retake']['untouched']),set(p.made)-down-{i})   # nothing unrelated is repeated
        # paired: the same change, checked again, moves the retake to exactly what was made from it
        p.recheck(i);r2=p.report();s.assertEqual(role(r2,i)['faults'],[])
        cons=set(p.consumers(i));s.assertEqual(set(r2['retake']['roots']),{j for j in cons if not cons&p.C[j]});s.assertTrue(all('STALE INPUT' in codes(r2,j) for j in cons));s.assertEqual(set(r2['retake']['repeat']),down);s.assertEqual(r2['verdict'],DC.BLOCKED)
    def test_negative_draft_substituted_for_approved(s):
        p=s.base.copy();i=p.in_link('layers')[0];p.remake(i,draft=True);p.recheck(i);r=p.report()
        s.assertEqual(codes(r,i),{'DRAFT'})
        for j in p.consumers(i):s.assertIn('STALE INPUT',codes(r,j))
        # even when everything directly downstream is made again from the draft, it stays a draft input
        q=s.base.copy();q.remake(i,draft=True);q.recheck(i);new={a:ref(q.artifacts[a]) for a in q.made[i]}
        for j in q.consumers(i):
            for a in q.made[j]:
                x=q.artifacts[a]
                for k in ('parents','guard_parents'):
                    if k in x:x[k]=[new.get(z['id'],z) for z in x[k]]
                seal(x)
            q.recheck(j)
        r=q.report();s.assertTrue(q.consumers(i))
        for j in q.consumers(i):s.assertIn('DRAFT INPUT',codes(r,j))
        s.assertEqual(r['verdict'],DC.BLOCKED)
    def test_negative_diagnostic_substituted_for_approved(s):
        p=s.base.copy();d=p.delivery()[0];x=next(i for i,v in p.Q.items() if v.mode=='diagnostic' and i not in p.made and i not in p.C[d])
        p.add(x,parents=[],diagnostic=True)
        for a in p.made[d]:
            y=p.artifacts[a];y['parents']=y['parents']+[ref(p.artifacts[z]) for z in p.made[x]];seal(y)
        p.recheck(d);r=p.report();s.assertIn('DIAGNOSTIC INPUT',codes(r,d));s.assertEqual(link(r,'delivery')['verdict'],DC.BLOCKED)
        # a stage declared diagnostic cannot fill a production role either
        q=s.base.copy();next(st for st in q.stages if st['id']==q.bindings[d][0])['diagnostic']=True;s.assertIn('DIAGNOSTIC STAGE',codes(q.report(),d))
    def test_negative_input_from_outside_the_declared_chain(s):
        p=s.base.copy();d=p.in_link('exposure')[0];late=p.delivery()[0]
        for a in p.made[d]:
            y=p.artifacts[a];y['parents']=y['parents']+[ref(p.artifacts[z]) for z in p.made[late]];seal(y)
        p.recheck(d);r=p.report();s.assertIn('UNDECLARED INPUT',codes(r,d));s.assertIn('WRONG ORDER',codes(r,late))
    def test_negative_missing_independent_check_before_delivery(s):
        p=s.base.copy();ends=p.delivery()
        qc=[i for i in p.in_link('quality-control',lambda v:v.mode=='production') if any(i in p.C[d] for d in ends)];s.assertTrue(qc)
        i=qc[-1];ids=set(p.made[i]);p.verdicts=[v for v in p.verdicts if v['artifact'] not in ids];r=p.report()
        s.assertEqual(codes(r,i),{'NO VERDICT'});s.assertEqual(link(r,'quality-control')['verdict'],DC.BLOCKED)
        hit=[d for d in ends if i in p.C[d]]
        for d in hit:
            s.assertEqual(role(r,d)['state'],DC.BLOCKED);s.assertIn(i,role(r,d)['independent_checks_owed_first']);s.assertEqual(role(r,d)['faults'],[])
        s.assertEqual(link(r,'delivery')['verdict'],DC.BLOCKED)
        # the check left out of the project altogether
        q=s.base.copy();q.unbind(i);r=q.report();s.assertIn('MISSING LINK',codes(r,i))
        for d in hit:s.assertIn(i,role(r,d)['independent_checks_owed_first'])
    def test_negative_wrong_order(s):
        p=s.base.copy();d=p.delivery()[0];sid=p.bindings[d][0];st=next(x for x in p.stages if x['id']==sid);p.stages.remove(st);p.stages.insert(0,st);r=p.report()
        s.assertIn('WRONG ORDER',codes(r,d));s.assertEqual(r['verdict'],DC.BLOCKED)
        # made without what the contract says it is made from
        q=s.base.copy();j=next(j for j in q.Q[d].direct if j in q.made);drop=set(q.made[j])
        for a in q.made[d]:
            y=q.artifacts[a];y['parents']=[z for z in y['parents'] if z['id'] not in drop];seal(y)
        q.recheck(d);s.assertIn('MISSING PARENT',codes(q.report(),d))
    def test_negative_verdicts_that_are_not_a_pass(s):
        i=s.base.in_link('render',lambda v:v.mode=='production')[0]
        def with_rows(fn):
            p=s.base.copy();ids=set(p.made[i])
            for v in p.verdicts:
                if v['artifact'] in ids and v['gate'] not in PL.POLICY['human']:fn(v)
            return codes(p.report(),i)
        s.assertEqual(with_rows(lambda v:v.update(verdict='FAIL',evidence=[dict(rule='FIXTURE',verdict='FAIL',observed='x')])),{'FAIL'})
        s.assertEqual(with_rows(lambda v:v.update(evidence=[])),{'NO EVIDENCE'})
        s.assertEqual(with_rows(lambda v:v.update(evidence=v['evidence']+[dict(rule='FIXTURE',verdict='NEEDS REVIEW',observed='x')])),{'NO EVIDENCE'})
        s.assertEqual(with_rows(lambda v:v.update(rule_version=v['rule_version']+'-old')),{'STALE VERDICT'})
        s.assertEqual(with_rows(lambda v:v.update(fp=h('other'))),{'STALE VERDICT'})
        s.assertEqual(with_rows(lambda v:v.update(verdict='MAYBE')),{'BAD RECORD'})
        p=s.base.copy();ids=set(p.made[i])
        for v in p.verdicts:
            if v['artifact'] in ids and v['gate'] not in PL.POLICY['human']:v.update(verdict='NOT APPLICABLE')
        x=role(p.report(),i);s.assertEqual(x['faults'],[]);s.assertEqual(x['state'],DC.REVIEW);s.assertIn('NOT APPLICABLE',{y['code'] for y in x['reviews']})
    def test_negative_edited_record_and_wrong_binding(s):
        p=s.base.copy();i=p.in_link('sound')[0];p.artifacts[p.made[i][0]]['draft']=True;s.assertEqual(codes(p.report(),i),{'RECORD CHANGED'})
        q=s.base.copy();q.bindings['no-such-role']=[q.stages[0]['id']];r=q.report();s.assertEqual(r['verdict'],DC.BLOCKED);s.assertEqual(r['project_faults'][0]['code'],'FOREIGN ROLE')
        q=s.base.copy();a,b=q.in_link('drawing')[:2];q.bindings[a]=q.bindings[b];r=q.report();s.assertIn('BAD BINDING',codes(r,a)|codes(r,b))
        q=s.base.copy();st=next(x for x in q.stages if x['id']==q.bindings[i][0]);st['department']='planning';s.assertIn('WRONG DEPARTMENT',codes(q.report(),i))
        q=s.base.copy();st=next(x for x in q.stages if x['id']==q.bindings[i][0]);st['makes'].pop();s.assertIn('WRONG KIND',codes(q.report(),i))
    def test_negative_gate_nothing_answers(s):
        i=s.base.delivery()[0];k=s.base.Q[i].kinds[0][0];pol=copy.deepcopy(PL.POLICY);g=next(iter(pol['gates'][k]));pol['gates'][k][g]='not-built'
        s.assertIn('NOT BUILT',codes(s.base.report(policy=pol),i))
        pol=copy.deepcopy(PL.POLICY);del pol['gates'][k];s.assertIn('UNKNOWN KIND',codes(s.base.report(policy=pol),i))
        g=next(g for g in PL.POLICY['gates'][k] if g not in PL.POLICY['human']);cut=dict(GS.ROUTES[k]);cut.pop(g)
        r=DC.assess(s.base.profile,s.base.stages,s.base.bindings,s.base.artifacts,s.base.verdicts,routes={**GS.ROUTES,k:cut});s.assertIn('NO ROUTE',codes(r,i))
    def test_static_chain_is_the_contract_and_in_order(s):
        c=DC.canonical(s.PROFILE);seen={}
        for l in c['links']:
            for x in l['roles']:seen[x['role']]=x
        Q=s.base.Q;s.assertEqual({i for i in seen if Q[i].department in DC.FINISHING},{i for i,v in Q.items() if v.department in DC.FINISHING})
        D=DC.depth(Q)
        for i,x in seen.items():
            s.assertEqual(x['department'],Q[i].department);s.assertEqual(set(x['made_from']),set(DC.deps(Q[i])));s.assertTrue(all(D[j]<D[i] for j in x['made_from']))
        for l in c['links']:s.assertEqual(l['declared'],any(x['required'] for x in l['roles']));s.assertEqual([x['depth'] for x in l['roles']],sorted(x['depth'] for x in l['roles']))
        s.assertEqual(c['undeclared_links'],[l['link'] for l in c['links'] if not l['required_roles']])
        s.assertTrue(c['delivery_roles']);s.assertTrue(all(not Q[i].optional for i in c['delivery_roles']))
        for x in c['capabilities']:s.assertEqual(x['state'],'REQUIRED' if x['required_roles'] else 'OPTIONAL ONLY' if x['optional_or_diagnostic_roles'] else DC.UNDECLARED)
    def test_static_registration_pairs(s):
        r=DC.registration(s.PROFILE);s.assertEqual(r['complete'],not r['unanswered'])
        for x in r['unanswered']:s.assertIn(x['answered_by'],('NOT BUILT','NO ROUTE','UNKNOWN KIND','NO REQUIREMENTS'))
        s.assertEqual([x for x in r['unanswered'] if DC.required(s.base.Q[x['role']])],[],'a required finishing role owes a gate nothing answers')
        k=s.base.Q[s.base.delivery()[0]].kinds[0][0];pol=copy.deepcopy(PL.POLICY);del pol['gates'][k]
        s.assertFalse(DC.registration(s.PROFILE,policy=pol)['complete'])
    def test_owed_checks_are_derived_and_a_removed_gate_is_a_gap(s):
        q=DC.owed_qc(s.PROFILE);by={x['check']:x for x in q['checks']}
        for x in q['checks']:
            firm=[o for o in x['owed'] if o['role_required'] and o['built']];s.assertEqual(x['state']=='OWED',bool(firm))
            for o in x['owed']:s.assertEqual(PL.POLICY['gates'][o['kind']][o['gate']],o['rule_version'])
        s.assertEqual(q['undeclared'],[x['check'] for x in q['checks'] if x['state']!='OWED'])
        s.assertEqual(by['final frame']['state'],'OWED');pol=copy.deepcopy(PL.POLICY)
        for o in by['final frame']['owed']:pol['gates'][o['kind']].pop(o['gate'],None)
        s.assertIn('final frame',DC.owed_qc(s.PROFILE,policy=pol)['undeclared'])
        r=s.base.report(policy=pol);s.assertIn('final frame',r['undeclared_independent_checks']);s.assertIn('final frame',link(r,'delivery')['undeclared_independent_checks'])

class Kitchen(Both,unittest.TestCase):TAG='kitchen';PROFILE=KITCHEN
class Mountain(Both,unittest.TestCase):TAG='mountain';PROFILE=MOUNTAIN

class Refusals(unittest.TestCase):
    def test_profile_and_inputs(s):
        for bad in ({},dict(KITCHEN,extra=1),dict(KITCHEN,render_mode='unknown'),dict(KITCHEN,cast=[]),dict(KITCHEN,render_mode='ordinary-prop')):
            with s.assertRaises(DC.Refused):DC.canonical(bad)
        with s.assertRaises(DC.Refused):DC.assess(KITCHEN,{},{},{},[])
        with s.assertRaises(DC.Refused):DC.assess(KITCHEN,[dict(id='a'),dict(id='a')],{},{},[])
    def test_nothing_on_record_is_never_clear(s):
        r=DC.assess(KITCHEN,[],{},{},[]);s.assertEqual(r['verdict'],DC.BLOCKED)
        for l in r['links']:s.assertIn(l['verdict'],(DC.BLOCKED,DC.UNDECLARED))
        s.assertEqual(r['retake']['untouched'],[])
    def test_delivery_department_has_one_link_in_every_render_profile(s):
        c=DC.canonical(dict(MOUNTAIN,render_mode='optical'));s.assertTrue(c['delivery_roles']);s.assertNotIn('delivery',c['undeclared_links'])
if __name__=='__main__':unittest.main(verbosity=1)
