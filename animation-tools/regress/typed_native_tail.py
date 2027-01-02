"""Replay unsigned one-scene declarations. No execution, signing or review."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress import typed_single_cels as F
from studio import production_desk as desk, typed_native_tail as N, typed_state_requests as state

sound,graph_for,repin = F.S.S,F.S.graph_for,F.S.W.repin


class Tests(unittest.TestCase):
    def test_one_scene_metadata_only(self):
        home,doc,basis,orders,_ = F.fixture(self)
        row, = basis[sound.TP.FIELD]
        stages = doc['stages']
        def index(sid):
            return next(j for j,s in enumerate(stages) if s['id']==sid)
        start = index(row['stages']['camera'])+1
        # The independent preview fixture appends preview declarations after
        # sound. Restore the order in which after_previews issues the batches.
        first = next(j for j,s in enumerate(stages) if s['id'].startswith('tw-')
                     and s['makes'][0]['kind']=='approved-source-continuity')
        stop = next(j for j,s in enumerate(stages) if s.get('makes')
                    and s['makes'][0]['kind']==sound.ROLE)+1
        project = dict(doc,stages=stages[:first]+stages[stop:]+stages[first:stop])
        boundaries = []
        for extend in (sound.mix_batch,state.batch):
            boundaries.append(len(project['stages']))
            project,requests,held = extend(project,home,graph_for(project,home),repin(project,basis),orders)
            self.assertTrue(requests)
            self.assertFalse(held)
        commands = N._commands(project['stages'][start:])
        self.assertEqual(tuple(commands),N.KINDS)
        # Each native command and all of its imported code must already
        # belong to the original setup. Discovering a new code root after
        # the private reviews would change their signed source identity.
        setup = N.PC.strict((home/'setup-project.json').read_bytes())
        self.assertEqual(project['stages'][:len(setup['stages'])],setup['stages'])
        _,codes,paths,issues = desk.actual_paths(project,home)
        self.assertFalse(issues)
        original = {i for s in setup['stages'] for i in codes.get(s['id'],())}
        by = {s['id']:s for s in project['stages']}
        for kind,sid in commands.items():
            with self.subTest(closure=kind):
                worker = ROOT/by[sid]['run'][1]
                self.assertIn(desk.srcid(worker,home),codes[sid])
                self.assertEqual(set(codes[sid])-original,set())
                self.assertTrue(all(paths[i][1]=='code' for i in codes[sid]))
        for kind,lane in (('actor-state-tracks','actors'),('air-tracks','air')):
            st = by[commands[kind]]
            self.assertEqual(st['run'][1:6],['world/track_worker.py','--inputs','{inputs}','--mode',lane])
            self.assertEqual(Path(st['makes'][0]['path']).name,kind+'.json')
        prior = N.PC.digest(project)
        self.assertIsNone(N.replay(project,home,start,orders))
        self.assertEqual(N.PC.digest(project),prior)

        # The two batches have no direct edge. Both remain topologically
        # valid when swapped, but only the original order follows the runner.
        mix,proof = boundaries
        full = project['stages']
        early = dict(project,stages=full[:mix]+full[proof:]+full[mix:proof])
        self.assertEqual(commands,N._commands(early['stages'][start:]))
        graph_for(early,home)
        with self.assertRaisesRegex(ValueError,'contiguous sound mix'):
            N.replay(early,home,start,orders)

        # Mutating a real, supported worker while retaining its label is
        # still refused. Keep only the first scene batch for these checks.
        end = index(commands['shot-plan'])
        initial = dict(doc,stages=stages[:end])
        self.assertIsNone(N.replay(initial,home,start,orders))
        for fault in ('argument','guard','retry','substitute','alias'):
            changed = deepcopy(initial)
            st = changed['stages'][index(commands['actor-visibility'])]
            if fault=='argument':
                st['run'].append('--foreign')
            elif fault=='guard':
                st['guard_inputs'].clear()
            elif fault=='retry':
                st['retries']=False
            elif fault=='substitute':
                st['run'][1]='studio/project_factory.py'
            else:
                st['makes'][0]['id']='foreign'
            with self.subTest(fault=fault),self.assertRaises((ValueError,N.RUN.Invalid)):
                N.replay(changed,home,start,orders)

    def test_reject_unrecognized_incomplete_and_reordered_commands(self):
        def stage(kind):
            return dict(id=kind,run=['{py}','inert.py'],retries=0,
                        makes=[dict(id=kind,kind=kind,path=kind+'.json')])
        rows = list(map(stage,N.KINDS))
        for bad in ([stage('data')],[stage('report')],rows[:2],rows[1:],rows+rows[-1:],
                    [*rows[:4],rows[5],rows[4]],rows+[stage('unrelated')]):
            with self.assertRaises(ValueError):
                N._commands(bad)


if __name__=='__main__':
    unittest.main()
