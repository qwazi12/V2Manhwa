"""No media, real disposable manifest and explicitly mocked signed acquisition."""
import sys,copy,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from contextlib import ExitStack
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'studio'),str(R),str(R/'regress')]
from studio import production_contract as G,blank_cel_contract as B,signer as SG
import gateset as GS
from finish import cel_independent_observer as IO,production_cels as PC
from regress import f_cel_transparent_sequence as T
class Tests(unittest.TestCase):
    def setUp(self):
        self.t=T.Tests();self.t.setUp();self.t.blank_fixture();self.m=self.t.m;self.policy=self.t.policy
        w=self.t.work;m=self.m
        # A registered original source metadata root and exact current job
        # descendant, followed by regenerated same-artifact pins.
        w.fx.put('story','data',{'story':'synthetic metadata original source'})
        w.fx.put('jobs',PC.JOB_KIND,self.t.order,['visitor-pack','clerk-pack','story'])
        def published(i):
            a=m.d['artifacts'][i];q=m.root/'.store'/i/'synthetic-version'/(i+'.json');q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(m.file(i).read_bytes())
            m.register(i,a['kind'],q.relative_to(m.root).as_posix(),parents=[p['id'] for p in a['parents']],draws=a.get('draws'),shot=a.get('shot'),frames=a.get('frames'))
        published('jobs')
        for i in self.t.rows:
            a=m.d['artifacts'][i]
            m.register(i,PC.CEL_KIND,m.file(i).relative_to(m.root).as_posix(),parents=['jobs'],draws=a.get('draws'),shot=a.get('shot'),frames=a.get('frames'));published(i)
        ids=['jobs',*self.t.rows];rec={i:(m.file(i),m.d['artifacts'][i]) for i in ids};d=IO.sequence_content(m,rec,ids);w.fx.put(w.i,IO.SEQ,d,ids);published(w.i);m.source('exact disposable independently authorized root',True,w.people['source-owner']);self.d=d
        self.records={i:(m.file(i),m.d['artifacts'][i]) for i in {w.i}|m._all_upstream(w.i)}
        rows=self.t.rows={}
        for b in d['transparent_review_scope']:
            i=b['cel']['id'];j=b['job'];c=NS(m=m,id=i);rows[i]=[T.CVR.finding(c,'CELV-01','PASS','inert stand-in for independently witnessed actual RGBA',j,'measured'),T.CVR.finding(c,'CELV-02','PASS','inert stand-in for independent zero RGBA',j+'/transparent','measured')]
        self.rows=rows
        self.scope={'bindings':{'cel-jobs':['jobs'],'cel-sequence':[w.i],'cel-transparent':list(rows),'source':['story']},'source_sha256':m.d['artifacts']['story']['sha256']}
        self.outs={i:[dict(id=i,kind=m.d['artifacts'][i]['kind'],path=i+'.json')] for i in [w.i,'jobs','story',*rows]}
        self.by={i:{'id':i,'run':['fixture']} for i in self.outs};self.by['story']={'id':'story','files':['story.json']};self.project=dict(name=m.project)
        self.srows=self.t.gate(rows)
        with patch.object(PC,'make_jobs',return_value=self.t.order),patch.object(T.PL,'POLICY',self.policy):
            self.jrows=PC.jobs_gate(NS(m=m,id='jobs',file=m.file('jobs')))
        rows.update({w.i:self.srows,'jobs':self.jrows})
    def tearDown(self):self.t.tearDown()
    def call(self,scope=None,*,private=True,rows=None):
        self.rows_used=self.rows if rows is None else rows
        with ExitStack() as st:
            st.enter_context(patch.object(SG,'PINNED',self.m.trust))
            st.enter_context(patch.object(IO,'read_scope',side_effect=None if private else IO.Hold('no signed private evidence')))
            st.enter_context(patch.object(PC,'approved'));st.enter_context(patch('lineage.proven',return_value=True))
            st.enter_context(patch.object(PC,'exact',return_value=self.records) if private else patch.object(PC,'exact',side_effect=AssertionError('no private reads')))
            st.enter_context(patch.object(GS,'witness_rows',side_effect=lambda m,i,*x:self.rows_used.get(i)))
            return B.proof(self.m,self.project,self.scope if scope is None else scope,self.by,self.outs,R,self.policy)
    def test_current_complete_blank_scope_only(self):
        p=self.call();self.assertEqual(p['authority'],'CURRENT_INDEPENDENT_ZERO_RGBA_SOURCE_SCOPE_ONLY');self.assertEqual(p['cels'],self.d['cels'])
        for mode,cm in (('bloodshot','supplied'),('ordinary-prop','native-generated'),('optical','native-generated')):
            normal=G.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode=cm,render_mode=mode)
            absent=B.adjusted(normal)
            self.assertFalse(normal['cel-painted'].optional);self.assertTrue(absent['cel-painted'].optional)
            self.assertTrue(absent['art-authorization'].optional);self.assertFalse(absent['transparent-raster'].optional);self.assertFalse(absent['cel-transparent'].optional);self.assertFalse(absent['cel-sequence'].optional);self.assertFalse(absent['cel-returns'].optional)
    def test_no_unauthorized_or_stale_missing_witness(self):
        with self.assertRaisesRegex(ValueError,'no signed private'):self.call(private=False)
        for i in self.rows:
            with self.assertRaises(ValueError):self.call(rows={k:r for k,r in self.rows.items() if k!=i})
        o=self.outs['jobs'][0];o['path']='wrong.json'
        with self.assertRaisesRegex(ValueError,'foreign immutable'):self.call()
        o['path']='jobs.json'
        q=copy.deepcopy(self.scope);q['source_sha256']='1'*64
        with self.assertRaisesRegex(ValueError,'source scope'):self.call(q)
    def test_missing_duplicate_foreign_and_paint_roles_fail_closed(self):
        for key,value in [('cel-transparent',['blank0']),('cel-transparent',['blank0','blank0']),('cel-transparent',['blank0','foreign']),('cel-painted',['some-paint']),('art-authorization',['someone-untrusted'])]:
            q=copy.deepcopy(self.scope);q['bindings'][key]=value
            with self.assertRaises(ValueError):self.call(q)
        order=self.t.order
        with patch.object(CEL_READ:=B.CEL,'read',wraps=B.CEL.read) as r:
            # Disposition substitution is rejected by exact sequence replay.
            def read(path):
                if path==self.m.file('jobs'):
                    q=copy.deepcopy(order);q['jobs'][0]['disposition']='PAINT_CANDIDATE';return q
                return original(path)
            original=r._mock_wraps;r.side_effect=read
            with self.assertRaises((ValueError,KeyError)):self.call()
    def test_graph_requires_live_branch_never_a_project_flag(self):
        from regress import production_contract as GF
        f=GF.Tests();f.setUp()
        try:
            project=copy.deepcopy(f.project);scope=copy.deepcopy(f.scope)
            removed={s for k in B.PAINT_ONLY for s in scope['bindings'].pop(k,[])}
            outputs={o['id'] for st in project['stages'] if st['id'] in removed for o in st.get('makes',[])}
            project['stages']=[st for st in project['stages'] if st['id'] not in removed]
            for st in project['stages']:
                if 'needs' in st:st['needs']=[i for i in st['needs'] if i not in removed]
                for k in ('inputs','guard_inputs'):
                    if k in st:st[k]=[i for i in st[k] if i not in outputs]
            raw=G.canon(project);scope['project_sha256']=G.sha(raw);sr=G.canon(scope)
            def report(m=None):return G.examine(raw,sr,G.sha(sr),policy=self.policy,routes=f.routes,root=R,home=f.base,current_manifest=m)
            normal=report();self.assertFalse(normal['shape_complete']);self.assertTrue(any(x['code']=='MISSING_ROLE' and x['role']=='cel-painted' for x in normal['structural_faults']))
            bad=report(self.m);self.assertFalse(bad['shape_complete']);self.assertIsNone(bad['current_blank_cel_scope'])
            # Only this mocked internal verifier stands in for exact live
            # authorized current scope; no caller field reaches this branch.
            p=self.call()
            with patch.object(B,'proof',return_value=p):
                reviewed=report(self.m)
            self.assertEqual(reviewed['current_blank_cel_scope'],p)
            self.assertFalse(any(x['code']=='MISSING_ROLE' and x['role'] in B.PAINT_ONLY for x in reviewed['structural_faults']))
            self.assertFalse(reviewed['production_ready']);self.assertTrue(reviewed['shape_complete'],reviewed['structural_faults'])
            policy=copy.deepcopy(self.policy);policy['human'].pop(IO.SEQ_REVIEW)
            r=G.examine(raw,sr,G.sha(sr),policy=policy,routes=f.routes,root=R,home=f.base)
            self.assertTrue(any(x['code']=='CONDITIONAL_SEQUENCE_POLICY' for x in r['structural_faults']))
        finally:f.tearDown()
if __name__=='__main__':unittest.main(verbosity=2)
