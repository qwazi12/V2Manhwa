"""Public two-world setup rejects re-pinned substitutions. Unsigned metadata only."""
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from plan import story_scene_assembly as SA
from regress import typed_story_advance as A
from studio import department_graph as DG


class Tests(unittest.TestCase):
    command = A.Tests.command

    def test_foreign_singleton_and_resealed_scene_orders(self):
        maker = A.P.Tests()
        self.addCleanup(maker.doCleanups)
        home,spec = maker.fixture(A.F.A,sorted(A.P.V.ROLES))
        spec,_ = A.D.entry(home,given=spec)
        entry = A.F.ref(home,'two-scene-entry.json',spec)
        first = self.command(entry)
        self.assertIn('owner-signed',first['reason'])
        local = first['setup_local_plan']
        self.assertEqual(local['status'],'WAIT_LOCAL_PLAN')
        self.assertEqual([h for h in first['holds'] if h['scope']=='plan'],
                         [dict(scope='plan',code=local['status'],reason=local['detail'],missing=local['missing'])])
        p,r = first['project'],first['report']
        doc = A.F.load(p)
        self.assertFalse({'compile-plan','original-source'} &
                         {s['run'][-1] for s in doc['stages'] if 'run' in s})
        out = home/'empty-output'
        out.mkdir()

        def resume(project=p,report=r):
            return self.command(entry,'--report-sha256',report['sha256'],'--project',project['path'],
                                '--project-sha256',project['sha256'],'--out',str(out))

        # The actual normalized reading and every one of its selected
        # inputs still cannot turn one physical world into both local plans.
        reading, = [s for s in doc['stages'] if s['id']=='reading-normalization']
        worker,dept,makes = DG.declaration('compile-plan','auto-plan',dict(output_id='auto-plan'))
        singleton = dict(id='auto-plan',department=dept,needs=[*reading['needs'],reading['id']],
                         inputs=[*reading['inputs'],reading['makes'][0]['id']],guard_inputs=[],
                         run=['{py}',worker,'compile-plan'],makes=makes,retries=0)
        forged = dict(doc,stages=[*doc['stages'],singleton])
        bad = A.F.ref(home,'forged-global.json',A.APP.FACTORY.canon(forged))
        refused = resume(project=bad)
        self.assertIn('typed continuation',refused['reason'])
        self.assertNotIn('project',refused)

        original = Path(r['path']).read_bytes()
        report = A.F.load(r)
        orders = A.F.load(report['outputs']['department-orders.json'])
        orders.pop('orders_sha256')
        left,right = orders['scenes']
        # At this unsigned boundary there are sound work orders, no cues.
        sound = next(o for o in left['orders'] if o['role']=='sound-plan')
        other = next(o for o in right['orders'] if o['role']==sound['role'])
        self.assertNotEqual(sound['id'],other['id'])
        wrong_sound = dict(left,orders=[other if o==sound else o for o in left['orders']])
        wrong_clock = dict(right,clock=dict(right['clock'],editorial_offset_native=0))
        self.assertNotEqual(right['clock'],wrong_clock['clock'])
        variants = dict(missing=[left],swapped=[right,left],repeated=[left,left],
                        overlap=[left,wrong_clock],foreign_sound=[wrong_sound,right])
        for name,scenes in variants.items():
            with self.subTest(attack=name):
                # Recompute both advertised hashes so only independent
                # replay from the original factory can catch the change.
                changed = SA.seal(dict(orders,scenes=scenes),'orders_sha256')
                ref = A.F.ref(home,'different-orders.json',A.APP.FACTORY.canon(changed))
                outputs = {**report['outputs'],'department-orders.json':ref}
                updated = dict(report,outputs=outputs,department_orders_sha256=ref['sha256'])
                try:
                    pin = A.F.ref(home,Path(r['path']).name,A.APP.FACTORY.canon(updated))
                    refused = resume(report=pin)
                    self.assertIn('department work orders differ',refused['reason'])
                    self.assertNotIn('project',refused)
                finally:
                    Path(r['path']).write_text(original.decode('utf-8'),encoding='utf-8',newline='')

        self.assertEqual(resume()['setup_local_plan'],local)
        self.assertEqual(list(out.iterdir()),[])
        self.assertEqual(A.T.PC.sha(Path(p['path']).read_bytes()),p['sha256'])


if __name__=='__main__':
    unittest.main()
