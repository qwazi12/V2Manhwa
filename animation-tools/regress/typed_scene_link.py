"""One original scene's public refusal and independent review boundaries.

The linked declaration suite calls review_checks with its prepared project.
Only the unrelated short record, unsigned observations and answers are
fixtures here. They never authorize a private worker, review or release.
"""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT/'character')]
from regress import typed_single_record as C, typed_sound_record as S
from regress import typed_single_review as H, typed_story_advance as A
from studio import typed_global_visual_requests as G

T,PC = H.T,H.T.PC


def _mock(test,project,q,worker,selection,frames):
    """Retarget the two inert observations to this rate's declared frame roster."""
    _,metric,visual,ids = selection
    case = H.IR.Tests()
    try:
        case.setUp()
        case.m.project = project['name']
        case.exam()
        H.synthetic(case,project,q,worker,metric,visual,ids)
        rate = q['params']['fps']
        # IR.scope has a fixed eight-frame example. Preserve its synthetic
        # questions, using the actual declaration clock for both answers.
        test.assertGreaterEqual(len(frames),2)
        mid = len(frames)//2
        case.req['frames_n'] = len(frames)
        for unit,answer,part in zip(case.req['units'],case.answers,
                                    (frames[:mid],frames[mid:]),strict=True):
            interval = [part[0],part[-1]+1]
            scope = unit['scope']
            scope.update(frame_ids=part,frames=interval)
            if worker is T.F:
                scope['samples'] = [i*(48000//rate) for i in interval]
            fields = dict(frames=interval,scope_sha256=H.IR.digest(scope),
                          frame_ids_sha256=H.IR.digest(part))
            unit.update(fields)
            answer['frame'] = part[0]
            answer['observation'].update(fields)
        case.assign()
        packet = T.R.review_request(case.m,case.req,case.proof)
        test.assertEqual((packet['rate'],packet['work']['id'],packet['approved_plan']['id']),
                         (rate,ids[1],metric))
        test.assertEqual([i for unit in packet['units'] for i in unit['frame_ids']],frames)
        if worker is T.F:
            test.assertEqual(packet['units'][-1]['samples'][1],len(frames)*(48000//rate))
        test.assertNotIn('omitted',str(packet))
        reply = case.reply()
        result = T.R.check_answer(case.m,case.req,case.proof,reply)
        test.assertEqual(result['status'],'GATE_REPLAY_REQUIRED')
        test.assertFalse(result['approved'] or result['release'] or result['provider_authorized'])
        test.assertEqual(case.m.d['verdicts'],[])
        case.answers.pop()
        with test.assertRaises(ValueError):
            T.R.check_answer(case.m,case.req,case.proof,case.reply())
        return dict(proof=case.proof,reply=reply)
    finally:
        # Restore all synthetic identities and witnesses before using the CLI.
        case.doCleanups()


def _short_record(test):
    """An independently valid short declaration and a deliberately truncated clock."""
    with tempfile.TemporaryDirectory() as tmp:
        home = Path(tmp).resolve()
        doc,scene,ids,frames,outputs,graph,visual,args = C.fixture(home)
        same,pending,held = C.T.after_rendered(None,doc,home,PC.digest(doc),[],graph,
                                                None,None,None,None,ids,frames,outputs)
        test.assertEqual((same,pending,held[0]['scope']),(doc,[],'typed-scene-record'))
        order,record = C.T._request(*args)
        test.assertEqual(record['scene_completion'],order['id'])
        test.assertEqual(record['clips'],visual['clips'])
        pins = {i:C.pin(i,o['kind'],PC.digest(i)) for i,(_,o) in args[0].items()}
        payload,_,short,pins,source,clock,reviews = C.unsigned_record(record,pins)
        C.T._record(payload,record,short,pins,source,clock,reviews)
        for rate in G.CV.RATES:
            test.assertEqual(clock['exports'][str(rate)][1],
                             sum(int(f['rate'])==rate for f in frames))
        shortened = deepcopy(clock)
        shortened['global_native_range'][-1] -= 1
        with test.assertRaises(ValueError):
            C.T._record(payload,record,short,pins,source,shortened,reviews)
        return payload,record,pins,source,clock,reviews


def review_checks(test,home,p,row,local,sound):
    """Consume typed_scene_record_link.fixture once, with its exact record and source."""
    graph = PC.project_structure(p,T.TF.RUN.PL.POLICY,ROOT,home)
    proposals,visual = G.orders_for(graph,row,local)
    doc = T.TF.DG.extend(p,proposals,home)['project']
    planned = PC.project_structure(doc,T.TF.RUN.PL.POLICY,ROOT,home)
    payload,foreign,pins,source,clock,reviews = _short_record(test)
    with test.assertRaises(ValueError):
        C.T._record(payload,foreign,row,pins,source,clock,reviews)
    # A clip receipt cannot substitute for the missing local completion.
    with test.assertRaisesRegex(ValueError,'missing exact scene record'):
        G.orders_for(graph,row,dict(local,scene_completion=local['rendered']))
    with test.assertRaises(ValueError):
        T.TF.batch(doc,home,planned,row,foreign,sound,visual)

    selected,admission,master = S.unsigned_clocks(graph,sound,row)
    S.S._check_clocks(sound,row,selected,admission,master)
    test.assertEqual(master['global_samples'],[0,row['native_range'][1]*200])
    for delta in (-1,1):
        shifted = deepcopy(master)
        shifted['global_samples'][-1] += delta
        with test.assertRaises(ValueError):
            S.S._check_clocks(sound,row,selected,admission,shifted)

    film,requests,ordered,bound,existing = T.TF.batch(doc,home,planned,row,local,sound,visual)
    test.assertEqual(bound,T.TF.PUB.declaration_scope(film))
    test.assertFalse(bound['production_release'])
    test.assertTrue(bound['owner_release_required'])
    test.assertEqual(list(ordered),[24,48,60])
    spec_path = home/'spec.json'
    entry = dict(path=str(spec_path),sha256=PC.sha(spec_path.read_bytes()))
    report = PC.sha((home/'setup-entry-report.json').read_bytes())
    out = home/'unsigned-output'
    out.mkdir()
    unsigned = A.F.ref(home,'unsigned.json',dict(format='test-only-no-grant'))
    stages = film['stages']
    positions = {s['id']:n for n,s in enumerate(stages)}
    rendered, = [s['id'] for s in stages if any(o['id']==local['rendered'] for o in s.get('makes',()))]
    inputs = graph[4][rendered]
    for rate in G.CV.RATES:
        proofs = [graph[0][sid]['makes'][0] for sid,o in inputs.values()
                  if o['kind']==C.T.SB.FRAME and o['fps']==rate]
        frames = [o['frame'] for o in proofs]
        test.assertEqual(frames,list(range(len(frames))))
        test.assertEqual([o['frames'][0] for o in proofs],list(range(*row['native_range'],240//rate)))
        test.assertEqual(len(frames)*(48000//rate),master['global_samples'][1])
        picture = visual['rates'][str(rate)]
        mixed = bound['rates'][rate]
        base = dict(zip(T.M.BASE,ordered[rate],strict=True))
        test.assertEqual(base['visual_review'],picture['review'])
        test.assertEqual(base['audio_master'],sound['global_roles']['audio_master'])
        test.assertEqual(base['audio_pcm'],sound['global_roles']['audio_pcm'])
        for worker,roles in ((T.VR,picture),(T.F,mixed)):
            sid = roles['review']
            prefix = dict(film,stages=stages[:positions[sid]+1])
            declared,q,hold = T._last(prefix,home)
            test.assertEqual((declared['fps'],hold['stage'],hold['gate']),(rate,sid,worker.HUMAN))
            test.assertEqual(T.stage(None,prefix,home,q),hold)
            test.assertFalse(hold['approved'] or hold['release'])
            test.assertIn(q,requests if worker is T.F else proposals)
            selection = T._selection(prefix,home,q)
            test.assertEqual(selection[1:3],(row['metric_work'],visual['visual_admission']))
            packet = _mock(test,prefix,q,worker,selection,frames)
            review = A.F.ref(home,'mock-observations.json',packet)
            test.assertEqual(A.T._review(review['path'],review['sha256'],home),packet)
            ref = A.F.ref(home,'pending.json',A.APP.FACTORY.canon(prefix))
            args = ['--report-sha256',report,'--project',ref['path'],
                    '--project-sha256',ref['sha256'],'--out',str(out),
                    '--authorization',unsigned['path'],'--authorization-sha256',unsigned['sha256'],
                    '--review-request',review['path'],'--review-request-sha256',review['sha256']]
            refusal = A.Tests.command(test,entry,*args)
            test.assertIn('separate signed owner scope',refusal['reason'])
            test.assertNotIn('continuation',refusal)
            test.assertEqual(list(out.iterdir()),[])
    test.assertEqual(requests[-1]['inputs'],[bound['rates'][r]['review'] for r in G.CV.RATES])
    return proposals,visual,requests,ordered,bound,existing


class Tests(unittest.TestCase):
    def test_unsigned_entry_and_short_clock(self):
        # The linked suite exercises review_checks with its single expensive
        # prepared graph. Keep this public setup and short control standalone.
        h,spec = A.fixture(self)
        entry = A.F.ref(h,'story-entry.json',spec)
        row = A.Tests.command(self,entry)
        self.assertIn('CURRENT_SETTLED_DESIGN_REQUIRED',[r['code'] for r in row['holds']])
        _short_record(self)


if __name__=='__main__':
    unittest.main(verbosity=2)
