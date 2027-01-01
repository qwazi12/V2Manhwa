"""Actual registered plan/source work-order controls; no media or provider."""
import json,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from assets import design_jobs as D
from plan import planner,story
from studio import manifest as M,project_factory as PF

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.d=Path(self.tmp.name).resolve();self.m= M.Manifest(self.d/'manifest.json',project='design-jobs')
    def give(self,i,kind,raw):
        suffix='.txt' if type(raw) is bytes else '.json';p=self.d/(i+suffix);p.write_bytes(raw if type(raw) is bytes else PF.canon(raw));self.m.register(i,kind,p.name);return p
    def base(self,text):
        self.give('story','data',text.encode())
        P=planner.make(story.text_source(text,'typed story'),delivery_rates=(24,48,60))
        self.give('plan','plan-2',P)
        return P
    def build(self,**kw):return D.build(self.m,'plan','story',source_mode='typed-text',**kw)
    def test_two_sources(self):
        P=self.base('A cook waits in a kitchen.')
        d=self.build();self.assertEqual(len(d['jobs']),len(P['characters'])+len(P['props'])+len(P['places']))
        c=next(x for x in d['jobs'] if x['scope']['kind']=='character');self.assertTrue(c['source_spans']);self.assertEqual(len(c['requirements']['hand_views']),4);self.assertEqual(len(c['requirements']['views']),4);self.assertIn('COSTUME_STATE_UNRESOLVED',c['holds']);self.assertFalse(d['dispatch_authorized'])
        self.assertEqual(d,self.build())
        P=self.base('A guard holds a cup in a room.')
        d=self.build();self.assertEqual(len(d['jobs']),len(P['characters'])+len(P['props'])+len(P['places']))
        self.assertTrue(any(x['scope']['kind']=='prop' for x in d['jobs']))
        self.assertEqual({x['scope']['plan_subject'] for x in d['jobs']},{x['id'] for k in ('characters','props','places') for x in P[k]})
    def test_canonical_source_expression_roles(self):
        from plan import schema as X
        P=self.base('A cook waits in a kitchen.');a=P['characters'][0]
        source_expr=X.LEX['expressions']['relieved'];P['actions'][0]['expression']=source_expr
        req=D._requirements('character',a,P,None,[])
        self.assertIn('relief',req['expressions']);self.assertIn('eyes-open',req['expressions']);self.assertNotIn(source_expr,req['expressions']);self.assertFalse(req['unresolved_expression_roles'])
        P['actions'][0]['expression']='unmapped expressive prose';req=D._requirements('character',a,P,None,[])
        self.assertTrue(req['unresolved_expression_roles']);self.assertNotIn('unmapped expressive prose',req['expressions'])
    def test_intent_no_dispatch(self):
        self.base('A cook waits in a kitchen.')
        self.give('intent','data',dict(format=D.INTENT,departments={k:dict(tool='future-tool',model='explicit-model',tool_sha256='a'*64) for k in ('character','prop','location')}))
        d=self.build(intent_id='intent')
        self.assertTrue(all(x['future_authoring']['model']=='explicit-model' and not x['dispatch_authorized'] for x in d['jobs']))
    def test_stale_and_foreign(self):
        self.base('A cook waits in a kitchen.')
        path=self.give('candidate','asset-pack',dict(format='actor-asset-pack-1',actor='some-other-person',active_state='costume'))
        d=self.build(candidate_ids=['candidate']);self.assertTrue(all(not x['reusable_pack'] for x in d['jobs']))
        path.write_bytes(b'changed')
        with self.assertRaises(ValueError):self.build(candidate_ids=['candidate'])
    def test_missing_subject_refused(self):
        self.base('A cook waits in a kitchen.')
        d=self.build();d['jobs'].pop();p=self.d/'jobs.json';p.write_bytes(PF.canon(d))
        self.m.register('jobs',D.KIND,p.name,parents=['plan','story'],draft=True)
        c=SimpleNamespace(m=self.m,id='jobs',file=p)
        self.assertEqual(D.gate(c)[0]['verdict'],'FAIL')
    def test_actual_registered_gate(self):
        self.base('A cook waits in a kitchen.')
        d=self.build();p=self.d/'jobs.json';p.write_bytes(PF.canon(d))
        self.m.register('jobs',D.KIND,p.name,parents=['plan','story'],draft=True)
        c=SimpleNamespace(m=self.m,id='jobs',file=p)
        self.assertEqual(D.gate(c)[0]['verdict'],'PASS')

    def test_actual_chapter_identity_state_and_missing_live_source(self):
        import f5_scene_assembly_routes as F
        from f5_chapter_intent import envelopes
        from series import reader_bridge as RB,catalog as C
        from studio import chapter_project_entry as E
        from plan import readings as RD,chapter_intent as CI
        # Actual original synthetic chapter fixture, now preserving the exact
        # independently returned pair and adapted source/shot context.
        t=F.Tests();t.setUp()
        try:
            h,r=t.entry('cedar','Mira','walks',['room','room'],['cup','crate']);spec=json.loads(Path(r['outputs']['factory-spec.json']['path']).read_bytes());src=json.loads(Path(spec['chapter_source']['spec']['path']).read_bytes())['source'];cp=Path(src['catalog']['path']);c=json.loads(cp.read_bytes())
            panel=next(x['id'] for x in c['chapters'][0]['items'] if x['kind']=='panel');C.add_fact(c,'costume-current','cedar:mira','costume','blue-coat',[C.span(c,1,panel)]);raw=RB.canon(c);cp.write_bytes(raw);src['catalog']={'path':str(cp),'sha256':RB.sha(raw)}
            package,status,_=E.chapter(src,RB.Files([h]),t.trust,F.T);q=package['request'];files,reg=envelopes(q,'Mira','walks',['room','room'],['cup','crate']);R=RD.compare(q['text'],files,reg,chapter_request=q)['reading'];P=planner.make(story.text_source(q['text'],'typed story'),reading=R,delivery_rates=(24,48,60));P,report=CI.adapt(P,q);self.assertIsNotNone(P,report)
            self.give('package','data',package);self.give('plan','plan-2',P);self.give('reader-a','data',files[0]);self.give('reader-b','data',files[1]);self.give('register','data',reg)
            d=D.build(self.m,'plan','package',source_mode='chapter-package',reader_ids=['reader-a','reader-b','register'])
            actor=next(x for x in d['jobs'] if x['scope']['kind']=='character')
            self.assertEqual(actor['scope']['canonical_entity'],'cedar:mira')
            self.assertEqual(actor['requirements']['costume_variants'][0]['fact_id'],'costume-current')
            self.assertIn('CURRENT_SOURCE_AUTHORITY_NOT_WITNESSED',actor['holds'])
            self.assertFalse(d['source_authorized'])
            self.assertFalse(actor['reusable_pack'])
        finally:t.doCleanups()

    def test_exact_asset_scope_but_no_current_witness(self):
        scope='test:actor';state='blue'
        raw=dict(format='actor-asset-pack-1',actor=scope,active_state=state,source_views={'expressions':{'neutral':{}}})
        p=self.give('candidate','asset-pack',raw)
        catalog={'assets':[dict(entity=scope,kind='asset-pack',state=state,sha256=self.m.d['artifacts']['candidate']['sha256'])]}
        fs=[dict(field='state',value=state)]
        got,why=D._reusable(self.m,['candidate'],scope,fs,catalog,dict(expressions=['neutral']))
        self.assertIsNone(got);self.assertEqual(why,'NO_UNIQUE_CURRENT_APPROVED_PACK')
        self.assertIsNone(D._reusable(self.m,['candidate'],'other',fs,catalog,dict(expressions=['neutral']))[0])

if __name__=='__main__':unittest.main()
