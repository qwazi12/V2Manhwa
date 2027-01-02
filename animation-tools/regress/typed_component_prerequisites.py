"""Check the rig prerequisites in the actual one-scene declaration graph.

The manifest stand-in contains only declared kinds. There is no articulation
witness, no approval and no execution of the stages being inspected.
"""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import typed_single_catalog as fixture
from studio import typed_actor_requests as TA

RUN,entry = TA.RUN,fixture.F.entry


def through_assembly(test):
    home,_,_,_,_,_,result,_ = fixture.fixture(test)
    base = result['project']
    scope = TA.runtime_scope(base,home)
    work = TA.CSR._current(scope,base['character_order_scope'])
    who, = scope['cast']
    out = TA.TR._graph(base,home)[1]
    rows = {k:[(i,out[i][0]) for i in ids] for k,ids in result['actor_stages'].items()
            if k.endswith('@'+who)}
    requests = TA._adoption_requests(work,who,rows)
    a = entry.ref(home,'catalog.json',base)
    b = entry.ref(home,'adoption-requests.json',dict(format=TA.DG.RULES,requests=requests))
    target = home/'through-assembly.json'
    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
        rc = entry.APP.main(['compose','--project',a['path'],'--project-sha256',a['sha256'],
             '--requests',b['path'],'--requests-sha256',b['sha256'],'--output',str(target)])
    test.assertEqual(rc,0,err.getvalue())
    project,_,_ = RUN.load(target,None,expected_project_sha=TA.PC.sha(target.read_bytes()))
    return home,project,who,{k.split('@')[0]:v[0][0] for k,v in rows.items() if len(v)==1}


class Tests(unittest.TestCase):
    home = fixture.Tests.home
    prepare = fixture.Tests.prepare
    next_metadata = fixture.Tests.next_metadata
    compose = fixture.Tests.compose
    prepared = fixture.Tests.prepared

    def test_only_exact_component_prerequisites(self):
        home,project,who,roles = through_assembly(self)
        by,out,_,anc,selected,guards = TA.TR._graph(project,home)
        rig = roles['skeleton']
        assembly = roles['assembly-jobs']
        adoption = roles['design-adoption']
        self.assertEqual(set(guards[assembly]),{adoption})
        self.assertNotIn(adoption,selected[assembly])
        records = {o['id']:dict(kind=o['kind']) for items in out.values() for o in items}
        self.assertNotIn('articulation',{r['kind'] for r in records.values()})
        m = SimpleNamespace(d=dict(artifacts=records))

        def problems(st,construction,outputs=None):
            kinds = [o['kind'] for o in st['makes']] if outputs is None else outputs
            return RUN.bodies.not_ready(m,st['inputs'],kinds,lambda *_:None,
                trusted_construction=construction,guards=st['guard_inputs'],
                guarded_worker=RUN.articulation_guard_worker(st))

        targets = {roles[k] for k in ('component-provider-request','component-observation','design-adoption')}
        direct = {sid for sid in anc[assembly]|{assembly} if rig in selected[sid]}
        self.assertTrue(targets<=direct)
        for sid in direct:
            st = by[sid]
            with self.subTest(stage=sid):
                trusted = RUN.articulation_construction(project,home,st)
                self.assertEqual(problems(st,trusted),[])
                if sid not in targets:
                    self.assertEqual(trusted,RUN.coordinator_mode(st))
                    continue
                self.assertTrue(problems(st,None))
                self.assertTrue(problems(st,trusted,['motion']))
                self.assertTrue(problems(st,trusted,[st['makes'][0]['kind'],'drawings']))

        for sid in targets:
            for fault in ('diagnostic','worker','extra-output','guard-only-sheet','foreign-role'):
                if fault=='foreign-role' and sid!=roles['component-provider-request']:
                    continue
                bad = deepcopy(project)
                st, = [row for row in bad['stages'] if row['id']==sid]
                if fault=='diagnostic':
                    st['diagnostic'] = True
                elif fault=='worker':
                    st['run'][1] = 'untrusted.py'
                elif fault=='extra-output':
                    st['makes'].append(dict(id='extra',kind='motion',path='extra.json'))
                elif fault=='guard-only-sheet':
                    sheet = roles['character-sheet']
                    st['inputs'].remove(sheet)
                    st['guard_inputs'].append(sheet)
                else:
                    st['makes'][0]['role'] = 'design-provider-request@'+who
                with self.subTest(stage=sid,fault=fault):
                    try:
                        trusted = RUN.articulation_construction(bad,home,st)
                    except ValueError:
                        continue
                    self.assertIsNone(trusted)
                    self.assertTrue(problems(st,trusted))
        self.assertFalse(list(home.rglob('*.png')))


if __name__=='__main__':
    unittest.main()
