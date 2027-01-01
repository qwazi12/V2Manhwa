"""Helper for setup_standstill, not a suite. Temporary text and JSON only."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
from unittest.mock import patch

from studio import manifest as M, production_contract as PC, production_launch as launch, studio_app as app


def assert_refused(test, home, project, scope, standin):
    """Use an offered metadata result as both alleged authority and proposed delivery.

    The ordinary launch checks graph completeness before authority. The replay
    entry checks the same signed authority first, so a missing department alone
    cannot make this negative control pass. Neither path may reach the runner.
    """
    home = Path(home).resolve()
    test.assertEqual(standin['format'],'setup-standin-1')
    test.assertTrue(PC.hash_ok(standin['sha256']))
    test.assertNotEqual(standin['kind'],'film')
    matches = [o for st in project['stages'] if st['id']==standin['stage']
               for o in st.get('makes',[]) if o['kind']==standin['kind']]
    test.assertEqual(len(matches),1,'choose one actual, uniquely declared metadata output')
    artifact = matches[0]['id']
    # Keep the original source resolution base. Re-pin the canonical JSON
    # serialization without modifying a stage, a binding, or either caller object.
    raw = PC.canon(project)
    sraw = PC.canon(dict(scope,project_sha256=PC.sha(raw)))
    PC.scope_data(sraw,PC.sha(sraw),raw,project)
    with tempfile.TemporaryDirectory(dir=home) as folder, tempfile.NamedTemporaryFile(
            dir=home,mode='w',encoding='utf-8',suffix='.json') as pf:
        pf.write(raw.decode())
        pf.flush()
        root = Path(folder)
        out = root/'output'
        out.mkdir()
        sf = root/'scope.json'
        sf.write_text(sraw.decode(),encoding='utf-8')
        candidate = out/'standin.json'
        document = PC.canon(standin)
        candidate.write_text(document.decode(),encoding='utf-8')
        m = M.Manifest(out/'manifest.json',project=project['name'])
        # Even registration of the actual JSON bytes under the offered ID and
        # kind, without a draft flag, confers neither a gate nor approval.
        m.register(artifact,standin['kind'],candidate.name)
        test.assertEqual(m.d['artifacts'][artifact]['sha256'],PC.sha(document))
        test.assertFalse(m.d['verdicts'] or m.d['releases'] or m.d['source']['authorised'])
        before = {p.name:p.read_text(encoding='utf-8') for p in out.iterdir()}
        argv = ['run-production','--project',pf.name,'--project-sha256',PC.sha(raw),
                '--scope',str(sf),'--scope-sha256',PC.sha(sraw),'--out',str(out),
                '--authorization',str(candidate),'--authorization-sha256',PC.sha(document)]
        authority = 'explicit separate signed media authorization required'
        # Fail loudly at the side-effect boundary. The entry point, loader,
        # contract, authorization verifier and release checks all stay real.
        with patch.object(launch.R,'run',side_effect=AssertionError('stand-in reached execution')) as run:
            for option in ([],['--blank-inventory-replay']):
                stdout,stderr = io.StringIO(),io.StringIO()
                with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
                    status = app.main(argv+option)
                run.assert_not_called()
                test.assertEqual(status,3,stderr.getvalue())
                test.assertEqual(stdout.getvalue(),'')
                result = json.loads(stderr.getvalue())
                test.assertEqual(result['status'],'BLOCKED')
                test.assertIs(result['production_ready'],False)
                test.assertIs(result['release_authorized'],False)
                if option:
                    test.assertEqual(result['reason'],authority)
                else:
                    test.assertIn(result['reason'],(authority,'only current native character evidence can be replayed',
                                  'incomplete canonical production inventory; inspect production contract first'))
        policy = launch.PL.POLICY
        destination = root/'delivery.json'
        for problem in (launch.R.release_target(project,(artifact,destination),policy),
                        launch.R.release_registered(m,artifact,policy,destination)):
            test.assertIsNotNone(problem)
            test.assertEqual((problem['code'],problem['artifact'],problem['gate']),('NOT FINAL FILM',artifact,'playback'))
        with test.assertRaises(M.Blocked) as refused:
            M.guard(m,[artifact],policy,'release',witness=launch.GS.witness(m))
        faults = {(x['code'],x['artifact'],x['gate']) for x in refused.exception.problems}
        test.assertIn(('NOT AUTHORISED','source',None),faults)
        gates = policy['gates'][standin['kind']]
        test.assertTrue(gates,'choose a checked metadata output')
        for gate,rule in gates.items():
            missing = 'NOT BUILT' if rule.startswith('not-') else 'NO VERDICT'
            test.assertIn((missing,artifact,gate),faults)
            if gate not in policy['human'] and missing=='NO VERDICT':
                test.assertIn(('UNVERIFIED',artifact,gate),faults)
        test.assertFalse(destination.exists())
        test.assertEqual({p.name:p.read_text(encoding='utf-8') for p in out.iterdir()},before)
