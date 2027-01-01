"""Actual registered metadata witnesses vs legacy art asset ledger.
All sources, identities, signatures and numeric rigs are disposable fixtures.
No images/audio/video/render/provider calls or production approval.
"""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT)]
from regress import layout_input_claims as Fixture
from studio import obligations as O, policy as P, native_asset_coverage as N
from world import continuity_record as CR
import registry as R

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reg=R.Registry()
    def case(self,prop=False):
        fixture=Fixture.Tests();self.addCleanup(fixture.doCleanups)
        z=fixture.setup_case(prop);x=z[0];m=x.m
        x.p['stages'].append(dict(id='continuity-requirements',department='world',needs=['plan'],inputs=['plan'],run=['{py}','world/continuity_record.py',CR.SOURCE_REQUIREMENTS],makes=[dict(id='continuity-requirements',kind=CR.SOURCE_REQUIREMENTS,path=CR.SOURCE_REQUIREMENTS+'.json')]))
        return fixture,x,z[-2]
    def project(self,x,pack=None,findings=None,policy=None,inputs=('plan',),construction=CR.SOURCE_REQUIREMENTS):
        m=x.m;policy=P.POLICY if policy is None else policy
        pack=O.pack_from_run(m,x.p,ROOT) if pack is None else pack
        findings=O.findings_from_run(m,policy) if findings is None else findings
        return N.project(m,x.p,ROOT,policy,pack,findings,self.reg,inputs=inputs,construction=construction)
    def reconcile(self,x,q):
        a=O.generate({k:v for k,v in q['pack'].items() if k!='found'},self.reg);a['problems']+=q['pack']['found']
        return O.reconcile(a,q['findings'],self.reg,x.m.trust,x.m.ledger())
    def test_two_actual_source_plan_scopes(self):
        for prop in (False,True):
            with self.subTest(prop=prop):
                _,x,_=self.case(prop)
                q=self.project(x)
                self.assertEqual(q['pre_art_plan'],'plan')
                self.assertFalse(q['policy_blockers'],q['policy_blockers'])
                ids={f['rule'] for f in q['policy_rows']}
                self.assertTrue({'SN-01','NAT-PLAN','APC-01',*['PLN-%02d'%i for i in range(1,24)]}<=ids,ids)
                r=self.reconcile(x,q)
                self.assertFalse([p for p in r['problems'] if p.get('role')=='plan'])
                owed=[a for a in r['obligations'] if a['role']=='plan' and a['state'] not in ('MET','EXCUSED')]
                self.assertTrue(owed,'legacy semantic work must stay explicit')
                self.assertTrue(all(N.defer(a,q) for a in owed),owed)
                final=self.project(x,inputs=None,construction=None)
                self.assertIsNone(final['pre_art_plan'])
                self.assertFalse(any(N.defer(a,final) for a in owed))
                self.assertFalse(N.defer(dict(owed[0],state='FAIL'),q))
                self.assertFalse(N.defer(dict(owed[0],state='NEEDS REVIEW'),q))
    def test_actual_metadata_claim_not_drawn_asset(self):
        f,x,ids=self.case(True);c=f.run_claim(x,ids);x.witness(c.id)
        p=O.pack_from_run(x.m,x.p,ROOT)
        self.assertIn(dict(id=c.id),p['assets'])
        q=self.project(x,p,inputs=[c.id],construction='adaptive-geometry-review')
        self.assertIn(c.id,q['owned'])
        self.assertEqual(q['policy_blockers'],[])
        self.assertNotIn(dict(id=c.id),q['pack']['assets'])
        self.assertTrue(any(a['id'].startswith('rig-') for a in q['pack']['assets']))
        self.assertIsNone(q['pre_art_plan'])
        p=copy.deepcopy(p);p['assets'].append(dict(id=c.id,kind='explicit-asset'));p['assets'].append(dict(id='story-source'))
        q=self.project(x,p,inputs=[c.id])
        self.assertIn(dict(id=c.id),q['pack']['assets'])
        self.assertIn(dict(id=c.id,kind='explicit-asset'),q['pack']['assets'])
        self.assertIn(dict(id='story-source'),q['pack']['assets'])
        policy=copy.deepcopy(P.POLICY);policy['gates'][x.m.d['artifacts'][c.id]['kind']]={}
        q=self.project(x,p,policy=policy,inputs=[c.id])
        self.assertNotIn(c.id,q['owned'])
        self.assertTrue(any(a.get('artifact')==c.id for a in q['policy_blockers']))
    def test_unwitnessed_or_nonpassing_rows_stay_in_reconciliation(self):
        _,x,_=self.case()
        fs=O.findings_from_run(x.m,P.POLICY)
        original=next(a for a in fs if a.get('rule')=='PLN-02')
        changes=[]
        for what,value in [('verdict','FAIL'),('verdict','NEEDS REVIEW'),('gate','other'),('rule','unknown'),('not_run','stale')]:
            changes.append(dict(original,**{what:value}))
        for what,value in [('checker_sha256','0'*64),('artifact','foreign'),('kind','proxy')]:
            changes.append(dict(original,evidence=dict(original['evidence'],**{what:value})))
        for bad in changes:
            with self.subTest(bad=bad['rule'],gate=bad['gate'],verdict=bad['verdict'],evidence=bad['evidence']['kind']):
                altered=[bad if a is original else a for a in fs]
                q=self.project(x,findings=altered)
                self.assertIn(bad,q['findings'])
        q=self.project(x,findings=fs+[original])
        self.assertEqual(q['findings'].count(original),2)
        self.assertNotIn(original,q['policy_rows'])
        q=self.project(x,findings=fs,construction='film')
        self.assertIsNone(q['pre_art_plan'])
        old=copy.deepcopy(x.p);old['stages']=[s for s in old['stages'] if s['id']!='plan']
        p=O.pack_from_run(x.m,x.p,ROOT)
        q=N.project(x.m,old,ROOT,P.POLICY,p,fs,self.reg,inputs=['plan'],construction=CR.SOURCE_REQUIREMENTS)
        self.assertEqual(q['findings'],fs)
        self.assertEqual(q['pack'],p)
if __name__=='__main__': unittest.main(verbosity=2)
