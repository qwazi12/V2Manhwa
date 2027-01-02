"""Compare unsigned actor references with the ordinary scene's actual C2 edges.

These symbolic pins describe declared outputs only. They are never submitted
to a manifest, used as signed evidence or passed into the production audit.
"""
import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import character_setup as entry, typed_full_scene_scope as F
from regress.source_fixture_helpers import pin
from studio import design_work_inputs as DWI, typed_actor_inputs as AI, typed_actor_projection as actors
from studio import typed_actor_view_roles as R, typed_component_returns as C3

PC,TD,TR = R.PC,R.TD,R.TR


def references(project,home,scope,rules,graph):
    """Use this story's own actor, jobs and output IDs for the pure mapping check."""
    who, = scope['cast']
    mapped,_ = R.PBS._groups(rules,scope['bindings'],graph,scope)
    R.declarations(project,home,scope,rules,graph,mapped)
    out = graph[1]
    pins = {}
    for key in R._lane():
        for sid in mapped[key]:
            item, = out[sid]
            pins[sid] = pin(sid,item['kind'],PC.digest(['TEST_ONLY',sid]))
    for source,raw in zip(mapped[TR.SOURCE],mapped[TR.RAW],strict=True):
        pins[source]['sha256'] = pins[raw]['sha256']
    view = dict(format=R.V.FORMAT,source_entity=who,shared_job_set=pins[TD.JOB],
                batch=pins[TR.BATCH],shared_pack=pins[TR.PACK],
                jobs=[out[i][0]['draws']['item'] for i in mapped[TR.RAW]],
                raw=[pins[i] for i in mapped[TR.RAW]],
                execution_authorized=False,provider_authorized=False,production_release=False)
    return R._inventory({who:view},scope['cast'],rules,mapped,pins)


class Tests(unittest.TestCase):
    def _public_audit(self,home,project,scope,who,refs):
        """Run the unsigned public closure and audit. Observe both decisions unchanged."""
        from gateset import ROUTES
        p = entry.ref(home,'unsigned-actor-project.json',PC.canon(project))
        s = entry.ref(home,'unsigned-actor-scope.json',PC.canon(scope))
        self.assertEqual(p['sha256'],scope['project_sha256'])
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            code = entry.APP.main(['next-metadata','--project',p['path'],'--project-sha256',p['sha256'],
                                   '--scope',s['path'],'--scope-sha256',s['sha256'],'--compose-ready'])
        self.assertEqual(code,0,err.getvalue())
        result = json.loads(out.getvalue())
        current,updated = result['project'],result['scope']
        self.assertEqual((result['prior_project_sha256'],result['prior_scope_sha256']),
                         (p['sha256'],s['sha256']))
        self.assertEqual((result['project_sha256'],result['scope_sha256']),
                         (PC.digest(current),PC.digest(updated)))
        self.assertFalse(result['execution_authorized'] or result['media_authorized']
                         or result['release_authorized'] or result['limit_reached'])
        self.assertEqual(PC.digest(current['stages'][:len(project['stages'])]),PC.digest(project['stages']))
        DWI._one_dispatch({st['id']:st for st in current['stages']})
        targets = {'design-observation@'+who,'design-recipe@'+who}
        self.assertFalse((targets|refs.keys()) & updated['bindings'].keys())
        for role in targets:
            row, = [item for item in result['remaining'] if item['role']==role]
            self.assertEqual(row['status'],'WAIT_DEPENDENCIES')
            self.assertTrue(refs.keys()<=set(row['missing']))
            self.assertIsNone(row['proposal'])

        # Capture the real checker inputs. Never replace an approval, change
        # the verdict or submit the symbolic comparison to the live audit.
        check = PC._missing_inputs
        calls = {}
        def observe(role,rule,req,scope,character_mode,edges,ids):
            missing = check(role,rule,req,scope,character_mode,edges,ids)
            if role in targets:
                self.assertNotIn(role,calls)
                parents = {k:ids(k) for k in rule.direct+rule.guard_direct}
                calls[role] = (rule,req,scope,character_mode,edges,parents,missing.copy())
            return missing

        with patch.object(PC,'_missing_inputs',new=observe):
            audit = PC.examine(PC.canon(current),PC.canon(updated),result['scope_sha256'],
                               policy=F.R.RUN.PL.POLICY,routes=ROUTES,root=ROOT,home=home)
        self.assertEqual(calls.keys(),targets)
        self.assertIsNone(audit['current_actor_design_scope'])
        self.assertIsNone(audit['contract'])
        self.assertFalse(audit['shape_complete'] or audit['production_ready'])
        self.assertTrue(refs.keys()<={f['role'] for f in audit['structural_faults']
                                     if f['code']=='MISSING_ROLE'})
        for role,(rule,req,basis,mode,edges,parents,missing) in calls.items():
            self.assertEqual(missing,set(refs))
            fault, = [f for f in audit['structural_faults'] if f['role']==role
                      and f['code']=='MISSING_DIRECT_INPUT']
            self.assertEqual(fault['detail'],'missing direct required stages: '+', '.join(sorted(refs)))
            self.assertTrue(all(not parents[k] for k in refs))
            # Only after the failed audit, repeat its exact edge comparison
            # with the two inert declaration references added in memory.
            self.assertEqual(check(role,rule,req,basis,mode,edges,{**parents,**refs}.__getitem__),set())

    def test_direct_actor_inputs(self):
        home,p,s,_,_ = F.fixture(self)
        graph = F.R.graph_for(p,home)
        by,out,edges,_,selected,guards = graph
        req = PC.requirements(**{k:s[k] for k in (
            'cast','rates','character_mode','render_mode','environment_mode',
            'sound_mode','audio_mode','source_mode')})
        rules,audit = actors.project(p,s,home,graph,req)
        who, = audit['cast']
        bound = audit['bindings']
        original = deepcopy(bound)
        report = references(p,home,audit,rules,graph)
        self.assertEqual(bound,original)
        self.assertFalse(report['execution_authorized'] or report['provider_authorized']
                         or report['production_release'])
        with self.assertRaises(ValueError):
            R.checked(None,p,home,audit,rules)
        parents = {'design-art-jobs@'+who:TD.JOB,'design-pack@'+who:TR.PACK}
        job, = bound['component-art-jobs@'+who]
        other = {TD.JOB:job,TR.PACK:C3.pack_id(who,job)}
        self.assertFalse(parents.keys() & bound.keys())
        refs = {k:R.evidence_ids(report,k) for k in parents}
        self.assertEqual(refs,{k:{i} for k,i in parents.items()})
        self._public_audit(home,p,s,who,refs)

        for stem in ('design-observation','design-recipe'):
            role = stem+'@'+who
            sid, = bound[role]
            self.assertEqual(list(selected[sid])[:2],[TD.JOB,TR.PACK])
            self.assertFalse(guards[sid])

            def missing(views):
                def ids(k):
                    return views[k] if k in views else set(bound.get(k,()))
                return PC._missing_inputs(role,rules[role],rules,audit,audit['character_mode'],
                                          edges[sid],ids)

            self.assertEqual(missing({}),set(parents))
            self.assertEqual(missing(refs),set())
            for key,producer in parents.items():
                with self.subTest(role=role,parent=key):
                    self.assertEqual(missing({k:v for k,v in refs.items() if k!=key}),{key})
                    # C3 produces the same kinds, but never supplies these C2 inputs.
                    foreign = other[producer]
                    self.assertEqual(out[foreign][0]['kind'],out[producer][0]['kind'])
                    self.assertNotIn(foreign,edges[sid])
                    self.assertEqual(missing({**refs,key:{foreign}}),{foreign})
                    # Keeping needs intact is insufficient. Replay the exact
                    # parent selection used by project_structure before projection.
                    changed = deepcopy(by[sid])
                    changed['inputs'].remove(producer)
                    changed['guard_inputs'] = [producer]
                    self.assertEqual(set(changed['needs']),edges[sid])
                    doc = dict(p,stages=[changed if st['id']==sid else st for st in p['stages']])
                    with self.assertRaises(ValueError):
                        AI.validate_project(doc)


if __name__=='__main__':
    unittest.main(verbosity=2)
