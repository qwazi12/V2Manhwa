"""Source-only population work controls, no actual media, model or keys.
Canonical chapter contracts are synthetic exact metadata packets (no actual
images/visual approval) and exercise the existing enriched reader protocol.
"""
import copy,sys,unittest,tempfile,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from plan import source_population_work as Q,story,readings as RD,schema as X

def fixture(text):
    s=story.text_source(text);r=story.OfflineReader().read(s);return Q.canon(s),Q.canon(r)

def chapter(series,chapter,place,collective,actor,panel_id):
    # Same exact source claim may occur in two separately hashed panel
    # records. Preserve both without turning them into duplicate populations.
    chunks=[f'A {place}.',f'{collective} waits.',f'{collective}: waiting',f'{actor} waits.']
    text='\n\n'.join(chunks);req=RD.request(text);u=story.text_source(text)['units'];h1='a'*64;h2='b'*64
    def span(n,field,h,kind):return dict(panel=panel_id,at=u[n]['at'],field=field,record_sha256=h,source_kind=kind,text=u[n]['text'])
    spans=[span(0,'setting',h1,'panel-analysis-claim'),span(1,'summary',h1,'panel-analysis-claim'),span(1,'visual_description',h2,'source-description-claim'),span(2,'characters[0].who + action_now',h1,'panel-analysis-claim'),span(3,'characters[1].who + action_now',h1,'panel-analysis-claim')]
    # Last synthetic line is not a figure claim; keep exact source provenance.
    spans[-1]['field']='additional-observation'
    p=dict(panel=panel_id,short=panel_id[-7:],order=0,role='art',dimensions=[400,300],description_record_sha256=h2,crop_sha256='c'*64,analysis_sha256=h1,description={'visual_description':chunks[1]},analysis={'summary':chunks[1]},figures=[dict(index=0,label=collective,entity=None,candidates=[],authority='source-label claim only')],elements=[],location={'label':place},spans=spans,credit_only=False)
    mapping=[dict(unit=z['id'],at=z['at'],panel=panel_id,spans=[q['at'] for q in spans if q['at'][0]<z['at'][1] and z['at'][0]<q['at'][1]]) for z in u]
    ctx=dict(format='chapter-reading-context-1',series_id=series,chapter=chapter,variant=None,edition=None,source_sha256=req['source_sha256'],input_sha256={'manifest':'d'*64,'registry':'e'*64,'scope':'f'*64},manifest_sha256='d'*64,registry_sha256='e'*64,ordered_panels=[panel_id],panels=[p],reader_unit_map=mapping,registry_context={},world_reference=None,world_authority='registry context only',narration={'script':[],'segments':[]},unresolved=[dict(code='AMBIGUOUS_OR_UNKNOWN_CAST',panel=panel_id,figure=0,candidates=[])],authority='synthetic exact textual panel source context only',reader_guidance='No actual source visual evidence or authorization in fixture.')
    ctx['response_contract']=dict(format='chapter-reading-coverage-1',required=RD.chapter_requirements(ctx),instruction='Echo request_sha256 and chapter_context_sha256. Return chapter_coverage with exact kind/id/sha256 and status for every required row. Read spans need substantive exact records; unresolved source/context stays blocked. Context-only acknowledges evidence, not verified visual facts.')
    ctx['context_sha256']=X.sha(ctx);req['chapter_context']=ctx;req['request_sha256']=X.sha({k:v for k,v in req.items() if k!='request_sha256'});selfcheck=RD.chapter_contract(req,text);assert selfcheck==ctx
    return Q.canon(story.text_source(text)),Q.canon(req)

class Tests(unittest.TestCase):
    def test_two_typed_unknown_source_work_orders_without_or_with_reader(self):
        for t,span in [('A crowd waits in a museum. A guard looks at a clock.','A crowd'),('Some workers wait in a station. A clerk nods.','Some workers')]:
            s,r=fixture(t)
            for rr in (None,r):
                d=Q.derive(s,rr);self.assertEqual(d['status'],'HOLD');self.assertFalse(d['production_eligible']);self.assertFalse(d['model_provider_authorized']);self.assertEqual(len(d['jobs']),1);j=d['jobs'][0];self.assertEqual(j['anchor']['quote'],span);self.assertEqual(j['anchor']['document_span'],[0,len(span)]);self.assertIsNone(j['expected_count']);self.assertFalse(j['person_count_authorized']);self.assertFalse(j['source_or_visual_approval']);self.assertEqual(j['reader_candidate_counts'],[] if rr is None else [0]);self.assertTrue(j['job_is_source_mention_not_distinct_population']);self.assertTrue(Q.verify(s,rr,None,Q.canon(d)))
                req={q['kind']:q for q in j['requirements']};self.assertTrue({'population_count','individual_membership','member_action_scope','individual_performance_scope'}<=set(req));self.assertFalse(req['optional_authored_population']['required']);self.assertIn('NOT AN AUTOMATIC RESOLUTION',req['optional_authored_population']['required_authority'])
    def test_known_count_without_reader_or_dropped_member_and_collective_voice(self):
        for t,n in [('Three people wait in a museum. A guard waits.',3),('Two workers wait in a station. A clerk waits.',2)]:
            s,r=fixture(t);d=Q.derive(s,r);self.assertEqual(d['status'],'NO_BOUNDED_POPULATION_HOLD_FOUND');self.assertFalse(d['jobs']);self.assertEqual(d['known_textual_rosters'][0]['expected_count'],n);self.assertFalse(d['known_textual_rosters'][0]['individual_native_approved']);q=Q.derive(s);self.assertEqual(q['jobs'][0]['expected_count'],n);self.assertFalse(q['jobs'][0]['person_count_authorized'])
            # Existing reading with an exact cardinality but incomplete action
            # is not rewritten into additional inferred actors/actions.
            p=Q.parse(r,'test reading')
            # Remove the last simultaneous member event rather than forging
            # a join; isolate the source work order from structural validity.
            victim=p['entities'][n-1]['id'];event=next(x for x in p['events'] if x['actor']==victim);p['events'].remove(event);p['account']=[x for x in p['account'] if x['event']!=event['id']]
            q=Q.derive(s,Q.canon(p));self.assertTrue(any('member_action_scope' in {x['kind'] for x in j['requirements']} for j in q['jobs']));self.assertEqual(q['jobs'][0]['expected_count'],n)
        s,r=fixture('Two guards shout "Stop" to a clerk in a station.');d=Q.derive(s,r);self.assertEqual(d['jobs'][0]['expected_count'],2);self.assertIn('collective_voice_disposition',{q['kind'] for q in d['jobs'][0]['requirements']});self.assertFalse(d['visual_source_reviewed'])
    def test_two_canonical_panel_metadata_contexts_and_legacy_panel_label(self):
        for args in [('cerulean',7,'market','A crowd','A vendor','page002_panel_003'),('amber',2,'station','Some workers','A clerk','page001_panel_002')]:
            s,q=chapter(*args);d=Q.derive(s,None,q);self.assertEqual(d['source_kind'],'canonical-chapter-context');self.assertEqual(len(d['jobs']),2);self.assertEqual(d['status'],'HOLD');self.assertTrue(all(j['expected_count'] is None and j['job_is_source_mention_not_distinct_population'] for j in d['jobs']))
            first=d['jobs'][0];self.assertEqual(first['anchor']['canonical_panel']['panel'],args[-1]);self.assertEqual(first['anchor']['canonical_panel']['series_id'],args[0]);self.assertEqual(first['anchor']['canonical_panel']['chapter'],args[1]);self.assertEqual({v['record_sha256'] for v in first['anchor']['source_evidence']},{'a'*64,'b'*64});self.assertIn('panel_member_observation',{r['kind'] for r in first['requirements']});self.assertFalse(d['visual_source_reviewed']);self.assertTrue(Q.verify(s,None,q,Q.canon(d)))
        label='crowd';text='A hall.\n'+label+': waiting';u=dict(id='002_001',kind='panel',role='art',text=text,record_sha256='a'*64,figures=[dict(who=label,at=8)],elements=[],lines=[]);s=Q.canon(story._source('chapter','legacy synthetic metadata',[u]));d=Q.derive(s);self.assertEqual(d['jobs'][0]['anchor']['canonical_panel']['authority'],'LEGACY_PANEL_RECORD_POINTER_ONLY');self.assertIsNone(d['jobs'][0]['expected_count'])
    def test_ordinary_source_artifact_adapter_before_approved_plan(self):
        from regress.f5_passive_placement import fixture as read_fixture
        text='A crowd waits in a museum. A guard waits.';raw=text.encode();norm=Q.canon(story.text_source(text,'typed story'));docs=[read_fixture(text,'fixture-a'),read_fixture(text,'fixture-b')];reg=RD.new_register(text)
        for v in docs:RD.register(reg,v,text,'2026-12-31T12:00:00Z')
        comp=Q.canon(RD.compare(text,docs,reg));d=Q.from_source_artifacts(raw,norm,comp);self.assertEqual(d['status'],'HOLD');self.assertTrue(d['source_reading_present']);self.assertEqual(d['ordinary_source_inputs']['comparison_sha256'],Q.digest(comp));self.assertTrue(Q.verify_artifacts(raw,norm,comp,Q.canon(d)))
        # Bytes not just normalized semantics identify the work order.
        changed=raw+b'\n';self.assertEqual(story.text_source(changed.decode(),'typed story'),story.text_source(text,'typed story'));q=Q.from_source_artifacts(changed,norm);self.assertNotEqual(q['jobs'][0]['id'],d['jobs'][0]['id']);self.assertFalse(q['source_reading_present'])
        with self.assertRaises(Q.Refused):Q.verify_artifacts(raw,norm,None,Q.canon(d))
        with self.assertRaises(Q.Refused):Q.from_source_artifacts(raw,norm,Q.canon(dict(format='readings-compared-1',source_sha256='b'*64,reading={})))
        for args in [('blue',1,'hall','A crowd','A guard','page001_panel_001'),('rose',4,'station','Some workers','A clerk','page002_panel_002')]:
            _,q=chapter(*args);req=Q.parse(q,'chapter request');n=Q.canon(story.text_source(req['text'],'typed story'));original=Q.canon(dict(format='chapter-reader-package-1',request=req,request_sha256=req['request_sha256'],source_sha256=req['source_sha256']));o=Q.from_source_artifacts(original,n);self.assertEqual(o['source_kind'],'canonical-chapter-context');self.assertTrue(Q.verify_artifacts(original,n,None,Q.canon(o)));self.assertEqual(o['jobs'][0]['anchor']['canonical_panel']['panel'],args[-1])
    def test_stale_foreign_forged_output_and_actual_cli(self):
        s,r=fixture('A crowd waits in a museum. A guard waits.');d=Q.derive(s,r);raw=Q.canon(d)
        for f in (lambda x:x['jobs'][0].update(expected_count=3),lambda x:x['jobs'][0]['requirements'].pop(),lambda x:x['jobs'].clear(),lambda x:x['jobs'][0]['anchor'].update(span=[0,1]),lambda x:x['jobs'][0].update(source_or_visual_approval=True)):
            x=copy.deepcopy(d);f(x)
            with self.assertRaises(Q.Refused):Q.verify(s,r,None,Q.canon(x))
        src=Q.parse(s,'test');src['units'][0]['text']='A crowd disappears in a museum.'
        with self.assertRaises(Q.Refused):Q.derive(Q.canon(src),r)
        a,q=chapter('clay',1,'yard','A crowd','A guard','page001_panel_001');b,other=chapter('ash',3,'room','Some workers','A clerk','page001_panel_001')
        with self.assertRaises(Q.Refused):Q.derive(a,None,other)
        with self.assertRaises(Q.Refused):Q.verify(a,None,q,Q.canon(Q.derive(b,None,other)))
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'source.json').write_bytes(s);(p/'reading.json').write_bytes(r);out=subprocess.run([sys.executable,str(ROOT/'plan/source_population_work.py'),'--source',str(p/'source.json'),'--reading',str(p/'reading.json')],check=True,capture_output=True);self.assertEqual(out.stdout,raw)
if __name__=='__main__':unittest.main(verbosity=2)
