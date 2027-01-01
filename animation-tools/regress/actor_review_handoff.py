"""Disposable exact pre-art handoff metadata + actual numeric actor tracks.
Visibility/source-proof witness rows in the positive contract test are MOCK
synthetic metadata only, not real source geometry measurements or approval.
Actual current actors/actor-art gates and disposable reviewer signatures run.
No images, audio, media, external observer or live keys.
"""
import copy,sys,unittest,json
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import native_actor_coverage as fixture_module
from world import actor_review_handoff as AH,actor_performance as AP,state_gate as WG,actor_state as ACT
from motion import worker as W
import gateset as GS,policy as PL,signer as SG
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):fixture_module.Tests.setUpClass()
    def prepare(self,k):
        fixture=fixture_module.Tests();self.addCleanup(fixture.doCleanups);m,project,pack,g,fs,policy,P,S,M,B,T=fixture.prepare(k);a=m.d['artifacts']['actor-tracks'];actors=set(M['skeletons']);n=M['samples_n']
        V=dict(format=ACT.VIS,source='synthetic fully known geometry scope fixture only; no actual independent observer',motion_sha256=ACT.digest(M),actors={w:[dict(i=i,state='visible' if w in M['samples'][i]['actors'] else 'not_present',geometry={'unknown_capsule_names':[]}) for i in range(n)] for w in actors})
        def update(V):
            f=m.root/'synthetic-visibility.json';f.write_bytes(W.canon(V));m.register('visibility','actor-visibility',f.name,parents=['motion']);T=ACT.compile_state(M,B,V);m.file('actor-tracks').write_bytes(W.canon(T));ids=[*project['stages'][0]['inputs']];
            if 'visibility' not in ids:ids.append('visibility')
            project['stages'][0]['inputs']=ids;m.register('actor-tracks','actor-state-tracks',a['path'],parents=ids);return T
        T=update(V);rv=PL.POLICY['gates']['actor-state-plan']['source-proof'];vr=PL.POLICY['gates']['actor-visibility']['visibility'];sp=[dict(rule='WSP-01',entity='actor-plan',verdict='PASS',observed='synthetic source authority metadata fixture only',units=['fixture-field'],missing_units=[],evidence={'kind':'measured'})];vl=[dict(rule='VIS-01',entity='visibility',verdict='PASS',observed='synthetic geometry scope fixture only',units=[[0,n-1]],missing_units=[],evidence={'kind':'measured'})]
        m.record('actor-plan','source-proof','PASS',sp,rv,tool='synthetic test metadata only');m.record('visibility','visibility','PASS',vl,vr,tool='synthetic test metadata only');actual=GS.witness_rows
        def witnesses(man,i,*args):
            if i=='actor-plan' and args[-2]=='source-proof':return sp
            if i=='visibility' and args[-2]=='visibility':return vl
            return actual(man,i,*args)
        policy={'gates':{'actor-state-tracks':{'actors':WG.RULES,'actor-art':AP.RULES}}};c=GS.Ctx(ROOT,project,m.file('actor-tracks'),m=m,id='actor-tracks')
        return m,project,P,S,M,B,T,V,update,policy,c,witnesses
    def test_two_actual_numeric_actor_states_with_exact_synthetic_scope_handoff(self):
        for k in (0,1):
            m,project,P,S,M,B,T,V,update,policy,c,witnesses=self.prepare(k)
            with patch.object(GS,'witness_rows',side_effect=witnesses):
                v=GS.run_gates(m,'actor-tracks',policy,c);self.assertEqual(v['actors'],'PASS',m.verdict('actor-tracks','actors',WG.RULES));self.assertEqual(v['actor-art'],'NEEDS REVIEW')
                a=m.d['artifacts']['actor-tracks'];rows=GS.witness_rows(m,'actor-tracks',a['version'],a['fp'],'actors',WG.RULES);delegated=[q for q in rows if q['verdict']=='NOT APPLICABLE' and q['rule'] in ('WREC-ACTV','ACT-VIS')];self.assertEqual(len(delegated),2);self.assertEqual(delegated[0]['actor_art_successor'],delegated[1]['actor_art_successor']);self.assertEqual(delegated[0]['actor_art_successor']['authority'],'DELEGATED_EXACT_INDEPENDENT_REVIEW_NOT_APPROVED');self.assertTrue(all(q['delegated_from']['verdict']=='NEEDS REVIEW' for q in delegated))
                # Actual current reviewer decisions remain required.
                with self.assertRaisesRegex(ValueError,'reviewer'):AH.reviewed(m,'actor-tracks')
                vr=m.verdict('actor-tracks','actor-art',AP.RULES);reviews=[q for q in vr['evidence'] if q['rule']=='ACT-ART02'];self.assertTrue(reviews);self.assertEqual({q['acting_scope']['id'] for q in reviews},set(delegated[0]['actor_art_successor']['scope_ids']))
                self.assertTrue(all(q['verdict']=='NEEDS REVIEW' for q in reviews))
                from studio import native_actor_coverage as NAC
                import obligations as O
                def coverage():
                    pack=O.pack_from_run(m,project,ROOT);g=O.generate({a:b for a,b in pack.items() if a!='found'},fixture_module.Tests.reg);ff=O.findings_from_run(m,policy);a,b,c=NAC.current(m,project,pack,g,fixture_module.Tests.reg,policy,ff);return a,b,c,ff
                a,b,c,ff=coverage();self.assertTrue(b);self.assertTrue(any(q['rule']=='WREC-ACTV' and q['entity']=='actor-tracks' for q in a['obligations']));self.assertFalse(any(k[0]=='ACT-ART02' for k in b))
                path=m.root.parent/'keys'/'keys';owner=SG.Signer(path/'owner','owner');reviewer=SG.Signer(path/'reviewer','reviewer')
                # Disposable trust only: allow both a normalized alias with a
                # different key and a different principal on owner's same key.
                # Generic signature verification may accept; strict native
                # independent approval must deny both.
                allowed=Path(m.trust)/'allowed_signers';roles=Path(m.trust)/'roles.json';r=json.loads(roles.read_text());r.update(OWNER='reviewer',alias_key='reviewer');roles.write_text(json.dumps(r))
                with allowed.open('a') as f:
                    for principal,key in [('OWNER','reviewer'),('alias_key','owner')]:
                        pub=' '.join((path/(key+'.pub')).read_text().split()[:2]);f.write(f'{principal} namespaces="{SG.NS}" {pub}\n')
                alias=SG.Signer(path/'reviewer','OWNER');same_key=SG.Signer(path/'owner','alias_key')
                for who in (owner,alias,same_key):
                    for f in reviews:m.resolve('actor-tracks','actor-art',f['finding'],who,'disposable review contract test only','synthetic visibility, no actual media',AP.RULES)
                    with self.assertRaisesRegex(ValueError,'reviewer'):AH.reviewed(m,'actor-tracks')
                for f in reviews:m.resolve('actor-tracks','actor-art',f['finding'],reviewer,'disposable independent review contract test only','synthetic visibility, no actual observation',AP.RULES)
                self.assertEqual(len(AH.reviewed(m,'actor-tracks')),len(reviews))
                a,b,c,ff=coverage();self.assertTrue(all(('ACT-ART02','native-acting-review/'+f['acting_scope']['id']) in b for f in reviews));self.assertFalse(any(q['entity']=='actor-tracks' and q['rule'] in ('WREC-ACTV','ACT-VIS') for q in a['obligations']))
                rr=O.reconcile(a,ff,fixture_module.Tests.reg,m.trust,m.ledger(),native_motion=(b,c));self.assertNotEqual(rr['verdict'],'PASS');self.assertTrue(all(q['reviewed']==1 for q in rr['obligations'] if q['rule']=='ACT-ART02' and q['entity'].startswith('native-acting-review/')))
                print('synthetic exact geometry handoff',sorted(M['skeletons']),len(reviews),'disposable reviewer only',flush=True)
    def test_missing_successor_partial_geometry_foreign_and_changed_source_hold(self):
        m,project,P,S,M,B,T,V,update,policy,c,witnesses=self.prepare(0)
        with patch.object(GS,'witness_rows',side_effect=witnesses):
            actual=GS.routed
            with patch.object(GS,'routed',side_effect=lambda k,g: None if k==WG.ACT_KIND and g=='actor-art' else actual(k,g)):
                rows=WG.actors(c);self.assertTrue(any(f['rule']=='WREC-ACTV' and f['verdict']=='NEEDS REVIEW' for f in rows));self.assertFalse(any(f.get('actor_art_successor') for f in rows))
            # Exact current native geometry scope, even one unknown part,
            # cannot manufacture an independent pre-art review handoff.
            vv=copy.deepcopy(V);first=next(iter(vv['actors']));vv['actors'][first][1]['geometry']['unknown_capsule_names']=['foot'];update(vv);c=GS.Ctx(ROOT,project,m.file('actor-tracks'),m=m,id='actor-tracks');rows=WG.actors(c);self.assertFalse(any(f.get('actor_art_successor') for f in rows));self.assertTrue(any(f['rule']=='WREC-ACTV' and f['verdict']=='NEEDS REVIEW' for f in rows))
            update(V);c=GS.Ctx(ROOT,project,m.file('actor-tracks'),m=m,id='actor-tracks');v=GS.run_gates(m,'actor-tracks',policy,c);a=m.d['artifacts']['actor-tracks'];r=GS.witness_rows(m,'actor-tracks',a['version'],a['fp'],'actors',WG.RULES);self.assertTrue(any(f.get('actor_art_successor') for f in r))
            foreign=copy.deepcopy(r);next(f for f in foreign if f.get('actor_art_successor'))['actor_art_successor']['scope_sha256']='0'*64
            with patch.object(GS,'witness_rows',side_effect=lambda man,i,*args:foreign if i=='actor-tracks' and args[-2]=='actors' else witnesses(man,i,*args)):
                self.assertEqual(AP.gate(c)[0]['verdict'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
