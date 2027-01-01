"""Exact source leave/reentry clock, independent numerical actor states only."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from f6_actor_state import fixture
from f5_source_continuity import plan,C
from world import actor_state as A,approved_continuity_compile as ACC

CASES=(
('A clerk waits. A guard enters. The guard leaves. The guard enters. The clerk waits.','clerk','guard'),
('A nurse waits. A visitor enters. The visitor leaves. The nurse smiles. The visitor enters. The nurse waits.','nurse','visitor'))

def source_fixture(case,before,after):
    text,lead,back=case;P=plan(text);L=C.derive(P)
    native_per=5; hz=120;end=P['timing']['frames']*native_per
    M,AP=fixture(hz=hz,sec=end/hz);rename={'hero':lead,'back':back}
    # Only actual independently generated source timing and actor identity
    # are adopted. Geometry and medical condition are synthetic author states.
    AP['props']=[];M['objects']=M['objects'][:1]
    AP['cuts']=[s['f'][0]*native_per for s in P['shots']]
    M['presence']={};AP['events']=[]
    for c in AP['cast']:
        who=rename[c['id']];c['id']=who;c['states'][0]['id']=who+'-opening'
        rows=P['presence'][who];life=[];states=[];native=[]
        state=c['states'][0]
        for j,r in enumerate(rows):
            lo,hi=r['f'][0]*native_per,r['f'][1]*native_per-1
            if hi==end-1:hi=end
            present=r['state']=='present';rr=dict(i=[lo,hi],present=present,reason=r['reason'])
            if j:
                kind='enter' if present else 'leave';act=next(q for q in P['actions'] if q['actor']==who and q['verb']==kind and P['timing']['actions'][q['id']]['effect']*native_per==lo)
                rr['event']=act['id'];AP['events'].append(dict(id=act['id'],kind=kind,i=[lo,lo],subjects=[who],source=act['prov']['quote'],reason='source lifecycle transition',responses=[]))
            life.append(rr);native.append(dict(i=rr['i'],state=r['state'],reason=r['reason']))
            for row in M['samples'][lo:hi+1]:
                original='hero' if who==lead else 'back'; actor=row['actors'].pop(original)
                if present:row['actors'][who]=actor
            if present:
                q=copy.deepcopy(state);cond='healthy' if who==lead else before if not j else after
                q.update(i=[lo,hi],id=who+'-state-'+str(j),condition=cond,conscious=cond not in ('dead','unconscious'))
                if not q['conscious']:
                    q.update(breathing=False,attention=dict(kind='none',reason='synthetic inert condition'))
                states.append(q)
        c.update(lifecycle=life,states=states);M['presence'][who]=native
    assert set(M['presence'])==set(L['actors'])
    for who,rows in L['actors'].items():
        for r in rows:
            assert all((who in M['samples'][i]['actors'])==r['present'] for i in range(r['f'][0]*native_per,r['f'][1]*native_per))
    return P,M,AP,back

def checks(case,before,after):
    p,m,a,back=source_fixture(case,before,after);track=A.compile_state(m,a)
    return p,m,a,track,back,A.check(m,a,track)

class Tests(unittest.TestCase):
    def test_condition_persists_or_explicit_hold(self):
        for case in CASES:
            for before,after in [('injured','injured'),('healthy','healthy'),('injured','healthy'),('healthy','injured')]:
                p,m,a,t,back,F=checks(case,before,after)
                # Exact native gap is source-timed, not camera visibility.
                l=next(c['lifecycle'] for c in a['cast'] if c['id']==back)
                self.assertEqual([r['present'] for r in l],[True,False,True])
                gap=[l[0]['i'][1],l[-1]['i'][0]]
                f=[x for x in F if x['rule']=='ACT-05' and x['entity']==back and 'absence' in x['observed']]
                if before==after:self.assertEqual(f,[]);continue
                self.assertEqual(len(f),1,F);self.assertEqual(f[0]['i'],gap);self.assertEqual(f[0]['verdict'],'NEEDS REVIEW')
                scoped=ACC.numeric_review_scope({'world':{'tracks':{'actor_findings':F}}})
                self.assertIn(f[0],scoped['numeric_coverage_holds'])
    def test_dead_cannot_reset_at_reentry(self):
        for case in CASES:
            _,_,_,_,back,F=checks(case,'dead','healthy')
            self.assertTrue(any(x['rule']=='ACT-05' and x['entity']==back and x['verdict']=='FAIL' and 'absence' in x['observed'] for x in F),F)
if __name__=='__main__':unittest.main(verbosity=2)
