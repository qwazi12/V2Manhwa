"""Temporary text and JSON only. Reader markers are deliberately invalid.

The prepared graph and the selection parser are exercised without worker
execution, signing, media, model calls, payments or approval.
"""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'studio')]
from assets import design_job_worker as DJW, design_jobs as DJ, original_authoring as OA
from regress import character_setup as F, reader_stage_requests as R, typed_stage_requests as T
from studio import design_work_inputs as D, production_contract as PC, run as RUN


def entry(home, *, missing=None, pending=False, given=None):
    spec = F.fixture(home,F.B)[0] if given is None else given
    readers, protocol = R.fixture(home, pending=pending, given=spec)
    for k in ('reader_roster','reader_pair','reader_attestations','reading_review'):
        spec[k] = readers[k]
    spec['reader_protocol'] = protocol
    factory = spec['factory']
    profile = F.load(factory['typed_scene_design_profile'])
    profile['production'] = dict(audio_mode='wordless',sound_mode='procedural',
        character_mode='native-generated',render_mode='ordinary-prop',environment_mode='native-generated')
    m = profile['model']
    profile['departments'] = dict(
        character=dict(tool=m['tool'],model=m['model'],tool_sha256=m['executable_sha256']),
        prop=dict(tool='prop-tool',model='explicit-prop',tool_sha256='a'*64),
        location=dict(tool='place-tool',model='explicit-place',tool_sha256='b'*64))
    if missing:
        profile['departments'].pop(missing)
    factory['typed_scene_design_profile'] = F.ref(home,'profile.json',profile)
    return spec, profile


class Tests(unittest.TestCase):
    def test_automatic_exact_design_inputs(self):
        h = F.Tests.home(self)
        spec, profile = entry(h)
        report, args = F.Tests.prepare(self,h,spec)
        _, project, _ = F.APP.prepared(*args)
        output = report['outputs']
        scope = F.load(output['production-scope.json'])
        for role,sid in D.ROOTS.items():
            self.assertEqual(scope['bindings'][role],[sid])
        intent = output[D.INTENT+'.json']
        selection = output[D.SELECT+'.json']
        self.assertEqual(DJ.intent(Path(intent['path']).read_bytes())['departments'],profile['departments'])
        result = T.Tests.compose(self,h,project,scope,4)
        self.assertEqual([r['mode'] for r in result['added']],
                         ['compile-plan','original-source',OA.KIND,DJW.MODE])
        graph, s = result['project'], result['scope']
        def stage(role):
            return R.stage(graph,s['bindings'][role][0])
        st = stage(D.WORK)
        self.assertEqual(st['guard_inputs'],['src:profile.json'])
        self.assertFalse(st.get('diagnostic') or RUN.media_stage(st))
        self.assertEqual([q['id'] for q in graph['stages'] if q.get('run',[None])[-1]=='design-art-jobs'],
                         ['scene-design-art-jobs'])
        role = F.load(selection)['roles']
        self.assertEqual(role, dict(plan=stage('plan')['makes'][0]['id'],source='src:source.txt',
            source_record=stage(D.CONTEXT)['makes'][0]['id'], readers=['src:first.json','src:second.json',
            R.CR.REGISTER_KIND,'src:review.json'], candidates=[], intent='src:'+Path(intent['path']).name,
            original_intent=stage(OA.KIND)['makes'][0]['id']))
        self.assertNotEqual(role['original_intent'],F.SI.MODE)

        # Feed the actual entry files to the worker's selection parser.
        # Computed products are structural descriptors with no registered bytes.
        by,out,_,_,selected,_ = PC.project_structure(graph,RUN.PL.POLICY,PC.ROOT,h)
        rec = {o['id']:(Path(o['path']),dict(kind=o['kind'],draft=False,
               parents=[dict(id=i) for i in selected[sid]])) for sid,rows in out.items() for o in rows}
        sel, parsed = DJW.select(None,st['inputs'],st['guard_inputs'],rec)
        self.assertEqual(sel,'src:'+Path(selection['path']).name)
        self.assertEqual(parsed,F.load(selection))
        with self.assertRaises(ValueError):
            DJW.select(None,[i for i in st['inputs'] if i != R.CR.REGISTER_KIND],[R.CR.REGISTER_KIND],rec)
        with self.assertRaises(ValueError):
            D.verify_report(F.load(output['factory-spec.json']),{D.INTENT+'.json':selection,D.SELECT+'.json':intent})
        with self.assertRaises(ValueError):
            D._one_dispatch(dict(by,again=by['scene-design-art-jobs']))
        with self.assertRaises(ValueError):
            D.verify(graph,s,h,dict(by,**{st['id']:dict(st,guard_inputs=[])}),out)
        with self.assertRaises(ValueError):
            T.Tests.propose(self,h,graph,s,manifest={'approved':True})
        bad = deepcopy(graph)
        sid = D.ROOTS[D.INTENT]
        stage_ref = R.stage(bad,sid)
        changed = F.load(intent)
        changed['departments']['location']['model'] = 'unselected'
        ref = F.ref(h,Path(intent['path']).name,D.PF.canon(changed))
        stage_ref['assets'][ref['path']]['sha256'] = ref['sha256']
        with self.assertRaises(ValueError):
            T.Tests.propose(self,h,bad,s)
        with self.assertRaises(ValueError):
            F.APP.prepared(*args)

    def test_missing_scope_or_unresolved_reader_stays_held(self):
        for kw in (dict(missing='prop'),dict(pending=True)):
            h = F.Tests.home(self)
            spec, _ = entry(h,**kw)
            report, args = F.Tests.prepare(self,h,spec)
            _, project, _ = F.APP.prepared(*args)
            self.assertTrue(any(x['stage']==D.WORK for x in report['holds']))
            self.assertNotIn(D.SELECT+'.json',report['outputs'])
            self.assertNotIn(D.INTENT+'.json',report['outputs'])
            self.assertFalse(set(D.ROOTS.values()).intersection(st['id'] for st in project['stages']))

    def test_wrong_model_and_extra_claim_refused(self):
        h = F.Tests.home(self)
        _, profile = entry(h)
        for change in (dict(model='different'),dict(tool_sha256='f'*64),dict(approved=True)):
            bad = deepcopy(profile)
            bad['departments']['character'].update(change)
            with self.assertRaises(ValueError):
                D.character_profile(bad)


if __name__ == '__main__':
    unittest.main(verbosity=2)
