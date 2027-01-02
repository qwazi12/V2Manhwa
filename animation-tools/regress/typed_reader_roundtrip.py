"""One-scene metadata replay only. Reader stamps are deliberately invalid.

Exercise the public intake and its refusal boundary. The intermediate reader
graphs below are declarations, never registered, signed or executed.
"""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from assets import design_jobs as DJ
from regress import character_setup as F, reader_stage_requests as R, typed_story_advance as S
from studio import design_work_inputs as D, studio_app as APP, typed_story_advance as T
from studio import typed_reader_accountability as A, typed_reader_commitments as C
from studio import typed_reader_reveals as V, typed_reader_expansion as E
from studio import typed_design_requests as TD

class Tests(unittest.TestCase):
    def _reviewed(self, *, tools=True, choices=True):
        home, spec = S.fixture(self)
        if not tools:
            del spec['factory'][TD.PTI.FIELD]
        if not choices:
            del spec['factory']['typed_scene_design_choices']
        original = {k:v for k,v in spec.items() if k not in
                    ('reader_pair','reading_review','reader_attestations','reader_protocol')}
        entry = F.ref(home, 'original-entry.json', original)
        first = S.Tests.command(self, entry)
        self.assertIn('reader work orders', first['reason'], first)
        ref = first['project']
        initial = F.load(ref)
        self.assertEqual(len(initial['stages']), 4)
        report = first['report']
        request = F.load(report)['outputs']['reader-request.json']
        kept = [entry, report, request, ref, original['source']['ref'], original['reader_roster'],
                original['factory']['typed_scene_design_profile'], spec['reader_pair']['register']]

        docs = spec['reader_protocol']
        pair,_ = C._declarations(initial, home, docs['commitments'])
        responses = [V._Pin(**spec['reader_pair'][k]) for k in ('first','second')]
        disclosed,_ = V._declarations(pair, home, [V._Pin(**r) for r in docs['reveals']], responses)
        reviewed,_ = A._declarations(disclosed, home, spec['reading_review'])
        # Match the caller's actual fixture register, retaining the inert stamps.
        att = F.load(spec['reader_attestations'])
        for pin in (att['register'], att['protocol']['register']):
            pin['sha256'] = spec['reader_pair']['register']['sha256']
        bundle = F.ref(home, 'attest.json', att)
        ready,_ = A._declarations(reviewed, home, bundle)
        for graph,n in ((pair,6),(disclosed,12),(reviewed,13),(ready,15)):
            self.assertEqual(len(graph['stages']), n)
            ref = T.CA.store_next(ref['path'], graph, ref['sha256'])
            kept.append(ref)
        prefix = {k:ref[k] for k in ('path','sha256')}
        full = dict(spec, reader_prefix=prefix, reader_attestations=bundle)
        second = F.ref(home, 'reviewed.json', full)
        bad = S.Tests.command(self, second)
        self.assertIn('pinned original entry', bad['reason'], bad)
        self.assertNotIn('project', bad)
        self.assertFalse((home/(spec['name']+'-reviewed-entry-report.json')).exists())
        return home,original,ready,ref,kept,second

    def test_missing_provider_inputs_cannot_offer_registration(self):
        home,_,ready,ref,_,second = self._reviewed(tools=False)
        _,saved,row,base = T._entry(second['path'],second['sha256'],None,reviewed=True)
        project,_,remaining,_,_ = T._setup(home,row,base)
        E._extension(ready,ref,project)
        self.assertFalse(T.TR.applies(project))
        hold = T._setup_hold(project,remaining,dict(project=ref,reviewed_report=saved),row)
        self.assertEqual(hold['status'],'HELD')
        self.assertEqual(hold['project'],ref)
        self.assertNotIn('reader_proposal',hold)
        self.assertNotIn('source_inventory',hold)
        request, = [r for r in hold['holds'] if r['role']==TD.ROLE]
        for k in TD.TOOLS:
            self.assertIn(k+'-input',request['missing'])
            self.assertIn(k,request['missing'])
        self.assertFalse(hold['executed_next_graph'] or hold['provider_authorized'])
        self.assertFalse(list(home.rglob('manifest.json')))

    def test_character_questions_survive_both_setup_holds(self):
        home,spec = S.fixture(self)
        del spec['factory']['typed_scene_design_choices']
        entry = F.ref(home,'no-choices.json',spec)
        first = S.Tests.command(self,entry)
        report = F.load(first['report'])
        questions = report['character_setup']['questions']
        self.assertTrue(questions)
        self.assertEqual(first['questions'],questions)
        self.assertNotIn('character-dispatch.json',report['outputs'])
        self.assertNotIn('source_inventory',first)
        again = S.Tests.command(self,entry,'--report-sha256',first['report']['sha256'],
                                '--project',first['project']['path'],'--project-sha256',first['project']['sha256'])
        self.assertEqual(again,first)
        self.assertFalse(list(home.rglob('manifest.json')))

        home,_,ready,ref,_,second = self._reviewed(choices=False,tools=False)
        _,saved,row,base = T._entry(second['path'],second['sha256'],None,reviewed=True)
        project,_,remaining,_,_ = T._setup(home,row,base)
        E._extension(ready,ref,project)
        self.assertFalse(T.TR.applies(project))
        hold = T._setup_hold(project,remaining,dict(project=ref,reviewed_report=saved),row)
        self.assertEqual(hold['status'],'HELD')
        self.assertEqual(hold['questions'],row['character_setup']['questions'])
        self.assertEqual(hold['questions'],questions)
        self.assertEqual(hold['project'],ref)
        self.assertNotIn('character-dispatch.json',row['outputs'])
        self.assertNotIn('reader_proposal',hold)
        self.assertNotIn('source_inventory',hold)
        self.assertFalse(hold['executed_next_graph'] or hold['provider_authorized'])
        self.assertFalse(list(home.rglob('manifest.json')))

    def test_original_intake_and_reviewed_declarations(self):
        home,original,ready,ref,kept,second = self._reviewed()
        prefix = {k:ref[k] for k in ('path','sha256')}
        args = second['path'], second['sha256']
        with patch.object(APP.RUN, 'run', side_effect=AssertionError('no worker dispatch')), \
             patch.object(T.AE, 'advance', side_effect=AssertionError('no private execution')):
            _,saved,row,base = T._entry(*args, None, reviewed=True)
            result = T._setup(home, row, base)
            project,path,_,scope,local = result
            _,_,again,replayed = T._entry(*args, saved['sha256'], reviewed=True)
            self.assertEqual(T._setup(home, again, replayed, resume=True), result)

        self.assertIsNone(local)
        self.assertIs(row['production_blocking'], True)
        outputs = row['outputs']
        orders = F.load(outputs['department-orders.json'])
        self.assertEqual(len(orders['scenes']), 1)
        self.assertIs(orders['production_blocking'], True)
        for key in ('provider_authorized','execution_authorized','production_release'):
            self.assertIs(orders[key], False)
        for k in ('department_stage_setup','character_setup'):
            self.assertIs(row[k]['provider_authorized'], False)
        profile = F.load(original['factory']['typed_scene_design_profile'])
        intent = outputs[D.INTENT+'.json']
        self.assertEqual(DJ.intent(Path(intent['path']).read_bytes())['departments'],
                         profile['departments'])
        self.assertEqual(scope['source_sha256'], original['source']['ref']['sha256'])
        self.assertEqual(scope['rates'], [24,48,60])
        self.assertEqual(scope['render_mode'], 'ordinary-prop')
        # The shared work order and the per-scene candidate dispatch are distinct.
        sid = 'char-'+T.PC.digest([D.WORK,None])[:32]
        self.assertEqual(scope['bindings'][D.WORK], [sid])
        work = R.stage(project,sid)
        self.assertEqual(T.RUN.coordinator_mode(work),'design-jobs')
        self.assertIn(R.CR.REGISTER_KIND,work['inputs'])
        self.assertNotIn('src-reader-register',work['needs'])
        self.assertEqual([s['id'] for s in project['stages'] if 'run' in s and
                          T.RUN.coordinator_mode(s)=='design-art-jobs'],['scene-design-art-jobs'])
        self.assertEqual(project['reader_prefix'], prefix)
        self.assertEqual(project['stages'][:15], ready['stages'])
        self.assertEqual(project['stages'][:len(base['stages'])], base['stages'])
        self.assertTrue(T.TR.applies(project))
        self.assertIsNone(T._setup_hold(project,result[2],{},row))
        self.assertTrue(APP.verify_data_graph(project))
        self.assertEqual(R.RS.prepared_bindings(project, home)['reading-comparison'], [R.RS.READ])
        read = R.stage(project, R.RS.READ)
        self.assertEqual(read['inputs'][-3:], list(R.CR.BIND_KINDS))
        self.assertNotIn('src-reader-register', read['needs'])
        self.assertIs(path['requires_fresh_exact_scope'], True)
        self.assertEqual(F.load(path), project)
        # Rebuild the exact inert declarations. No signed history is supplied.
        target = home/'reader-output'
        target.mkdir()
        rebuilt,pin,_,holds = E.rebuild(ready,home,ref,target,entry_spec=args[0],
                                        entry_sha256=args[1],report_sha256=saved['sha256'])
        self.assertEqual((rebuilt,pin),(project,path))
        self.assertEqual({h['stage'] for h in holds},
                         {TD.PTI.ROOTS[k] for k in (S.P.EXE,'art-provider-executable')})
        self.assertTrue(all((h['code'],h['rule'])==('INERT_EXECUTABLE_SOURCE','PDR-01')
                            for h in holds))
        self.assertNotIn(str(home),str(holds))
        held = T._finish(home,project,project,dict(tool_holds=holds),3,T.CA.held('Required inputs.'),[])
        self.assertEqual(held['tool_holds'],holds)
        self.assertFalse(held['executed_next_graph'] or held['provider_authorized'])
        bad = S.Tests.command(self, second, '--report-sha256', saved['sha256'])
        self.assertIn('pinned original entry', bad['reason'], bad)
        self.assertNotIn('project', bad)
        for pin in [*kept, second, saved, path]:
            self.assertEqual(T.PC.sha(Path(pin['path']).read_bytes()), pin['sha256'])
        self.assertFalse(list(home.rglob('manifest.json')))


if __name__ == '__main__':
    unittest.main()
