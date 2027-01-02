"""Public refusal checks for the linked one-scene fixture. Not a suite.

Reuse the existing temporary story and its exact declaration history.
There are no signed grants, pose packets, private reads or worker calls.
"""
from pathlib import Path
from unittest.mock import patch

from regress import typed_story_advance as A

T,F = A.T,A.F


def public_checks(test,home,project):
    """Called by typed_resume_scope on the actual prepared actor and scene history."""
    def pin(path):
        return dict(path=str(path),sha256=T.PC.sha(path.read_bytes()))

    entry = pin(home/'spec.json')
    report = pin(home/'setup-entry-report.json')
    base = F.load(report)['project']
    out = home/'public-scene-output'
    out.mkdir()

    def args(ref):
        return ['--report-sha256',report['sha256'],'--project',ref['path'],
                '--project-sha256',ref['sha256'],'--out',str(out)]

    # Recover the exact metadata-only prefix. Resume recomposes it from
    # the saved entry and report and requires byte-identical stored setup.
    stages = project['stages']
    first = next(n for n,s in enumerate(stages) if s['id'].startswith(T.TR.SOURCE+'-'))
    setup = dict(project,stages=stages[:first])
    test.assertTrue(T.TR.applies(setup))
    test.assertFalse(T.MA.ordinary_scene_stages(setup))
    ref = T.CA.store_next(base['path'],setup,base['sha256'])
    held = A.Tests.command(test,entry,*args(ref))
    test.assertIn('owner-signed source manifest',held['reason'])
    test.assertEqual((held['project'],held['report']),(ref,report))
    test.assertIn('CURRENT_SETTLED_DESIGN_REQUIRED',[r['code'] for r in held['holds']])
    test.assertNotIn('continuation',held)

    # Changing the story and rehashing its entry cannot reuse this report.
    changed = F.load(entry)
    changed['source']['ref'] = F.ref(home,'other-story.txt',b'A different unsigned story.')
    other = F.ref(home,'other-story-entry.json',changed)
    denied = A.Tests.command(test,other,*args(ref))
    test.assertIn('another source or entry',denied['reason'])
    test.assertNotIn('project',denied)
    test.assertNotIn('continuation',denied)

    # The fixture carries absent private packet declarations after assembly.
    # They cannot be smuggled into either setup or an append-only successor.
    boundary = next(n for n,s in enumerate(stages) if n>=first and 'files' in s)
    packet = stages[boundary]
    test.assertEqual(packet['kind'],T.RUN.AMODAL_PACKET)
    test.assertFalse(any(Path(path).exists() for path in packet['files']))
    prefix = dict(project,stages=stages[:boundary])
    test.assertTrue(T._append_only(setup,prefix))
    test.assertTrue(T.MA.ordinary_scene_stages(prefix))
    with test.assertRaisesRegex(ValueError,'private material source'):
        A.APP.verify_data_graph(dict(setup,stages=[*setup['stages'],packet]))
    with test.assertRaisesRegex(ValueError,'current typed continuation'):
        T._append_only(setup,dict(project,stages=stages[:boundary+1]))
    with test.assertRaisesRegex(ValueError,'current typed continuation'):
        T._append_only(setup,project)

    private = T.CA.store_next(ref['path'],prefix,ref['sha256'])
    snapshot = F.ref(home,'inert-scene-snapshot.json',A.APP.FACTORY.canon(project))
    unsigned = F.ref(home,'no-scene-grant.json',dict(approved=False))
    auth = ['--authorization',unsigned['path'],'--authorization-sha256',unsigned['sha256']]
    # These sentinels fail on any attempt to get beyond the pre-read fence.
    with patch.object(T,'_entry',side_effect=AssertionError('story read before authority')), \
         patch.object(T.RUN,'load',side_effect=AssertionError('unsigned private graph loaded')):
        for current in (private,snapshot):
            for extra,reason in (([],'Fresh exact owner authorization'),(auth,'separate signed owner scope')):
                refusal = A.Tests.command(test,entry,*args(current),*extra)
                test.assertIn(reason,refusal['reason'])
                test.assertNotIn('project',refusal)
                test.assertNotIn('continuation',refusal)
            stale = dict(current,sha256=ref['sha256'])
            denial = A.Tests.command(test,entry,*args(stale),*auth)
            test.assertIn('pin mismatch',denial['reason'])
            test.assertNotIn('continuation',denial)
    test.assertEqual(list(out.iterdir()),[])
    for item in (entry,report,ref,private,snapshot):
        test.assertEqual(pin(Path(item['path']))['sha256'],item['sha256'])
