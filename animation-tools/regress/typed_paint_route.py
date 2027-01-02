"""Data-only routing of oversized job sets. No grant, signing, dispatch or pixels.

The graph, drawing inputs, metadata hashes, witness unit comparison, transparent
declarations and partition sequence are real. Test-only stand-ins isolate the
earlier signed runner context. Nothing here is a private-run acceptance test.
"""
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import typed_cel_provider as F
from studio import typed_cel_returns as R, typed_paint_sequence as S

P,W,T = R.P,R.C.W,F.T


class TestOnlyMetadata:
    """Temporary JSON only. Deliberately has no signing, execution or ledger API."""
    def __init__(self,home,project):
        self.home,self.project = home,project
        self.trust = home/'inert-test-only'
        self.d = dict(artifacts={})

    def file(self,i):
        return self.home/(i+'.json')

    def store(self,pin,doc,parents=(),guards=()):
        def refs(pins):
            return [{k:p[k] for k in ('id','version','fp','sha256')} for p in pins]
        raw = W.canon(doc)+b'\n'
        self.file(pin['id']).write_text(raw.decode('utf-8'),encoding='utf-8')
        a = dict(pin,sha256=W.sha(raw),draft=False,parents=refs(parents),guard_parents=refs(guards))
        a['fp'] = R.RI.record_fingerprint(a)
        self.d['artifacts'][a['id']] = a
        return P.pin(a)


def fixture(home):
    scene,jid,jobs,picture,pin = F.partition_fixture()
    project = dict(name='inert-test',fps=[24,48,60],render_mode='ordinary-prop',stages=[])
    m = TestOnlyMetadata(home,project['name'])
    # Use real bounded RI.metadata and RI.current over two temporary JSON files.
    layer = m.store(jobs['inputs']['plan'],picture)
    numeric = P.numeric_view(jobs)
    numeric['inputs']['plan'] = layer
    selected = [layer if p['id']==layer['id'] else p for p in jobs['selected_inputs']]
    guards = jobs['guard_inputs']
    jobs = P.recipe(numeric,selected,guards)
    pin = m.store(pin,jobs,selected,guards)
    for p in selected+guards:
        i = p['id']
        m.d['artifacts'].setdefault(i,deepcopy(p))
        project['stages'].append(dict(id=i,department='drawing',needs=[],inputs=[],
            run=['{py}','inert-test-only.py'],makes=[dict(id=i,kind=p['kind'],path=i+'.json')]))
    req = dict(id=jid,mode='jobs',needs=[p['id'] for p in selected+guards],
               inputs=[p['id'] for p in selected],params=dict(output_id=jid,scoped=True))
    project = R.DG.extend(project,[req],home)['project']
    graph = R.PC.project_structure(project,R.RUN.PL.POLICY,ROOT,home)
    project,blanks,_ = R.blank_batch(project,home,graph,scene,jid,jobs,picture)
    graph = R.PC.project_structure(project,R.RUN.PL.POLICY,ROOT,home)
    args = (m,project,home,R.PC.digest(project),project['stages'],graph,{},dict(scenes=[scene]),[])
    return args,jobs,picture,pin,blanks


class Tests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.args,self.jobs,self.picture,self.pin,self.blanks = fixture(Path(tmp.name).resolve())
        self.m,self.project = self.args[:2]
        self.scene, = self.args[7]['scenes']
        self.units = [j['id'] for j in self.jobs['jobs']]
        self.paint = sorted(j['id'] for j in self.jobs['jobs'] if j['disposition']==S.C.PAINT)
        self.assertEqual((len(self.units),len(self.paint),len(self.blanks)),(288,284,4))

    def route(self,approved,*,fault=None):
        # Test-local adapters on the continuation only. No live grant,
        # dispatch or provider API may be entered by this test.
        jid = self.pin['id']
        pins = {i:P.pin(a) for i,a in self.m.d['artifacts'].items()}
        seen = []
        def active(mode):
            self.assertEqual(mode,R.A.MODE)
            seen.append('active')
            if fault=='grant' and seen.count('active')>1:
                raise ValueError('test-only expired grant')
        def current(m,project,base_sha,stages,graph,ids):
            self.assertIs(m,self.m)
            self.assertEqual(base_sha,R.PC.digest(project))
            self.assertEqual(set(ids),{jid,*(q['id'] for q in self.blanks)})
            seen.append('pins')
            result = deepcopy(pins)
            if fault=='changed' and seen.count('pins')>1:
                result[jid]['version'] += 1
            if fault=='changed-picture' and seen.count('pins')>1:
                self.m.file(self.jobs['inputs']['plan']['id']).write_text('{}\n',encoding='utf-8')
            return result
        def witness(m,i,gate,rule):
            self.assertEqual((m,i,gate,rule),(self.m,jid,'cel-jobs','PCR-01'))
            return [dict(rule=rule,units=self.units[:-1] if fault=='units' else self.units)]
        def dispatch(m,record,jobs):
            self.assertEqual((m,P.pin(record),jobs),(self.m,self.pin,self.jobs))
            seen.append('dispatch')
            if approved is None:
                raise ValueError('missing test-only roster')
            if fault=='changed-owner' and seen.count('dispatch')>1:
                return dict(evidence=[dict(scope=dict(jobs=approved[:-1]))])
            return dict(evidence=[dict(scope=dict(jobs=approved))])
        a = SimpleNamespace(MODE=R.A.MODE,_current=current,
            D=SimpleNamespace(Manifest=TestOnlyMetadata,Blocked=R.A.D.Blocked),
            MA=SimpleNamespace(active=active,SG=SimpleNamespace(PINNED=self.m.trust)))
        c = SimpleNamespace(KINDS=R.C.KINDS,DS=R.C.DS,batch=lambda *args:(self.project,[],[]))
        p = SimpleNamespace(**dict(vars(P),dispatch_scope=dispatch))
        old = deepcopy(self.project)
        with patch.object(R,'A',a),patch.object(R,'C',c),patch.object(R,'P',p), \
                patch.object(R,'_witness',witness),patch.object(T,'pending',side_effect=AssertionError), \
                patch.object(R,'_painted',side_effect=AssertionError),patch.object(R,'_evidence',side_effect=AssertionError):
            doc,requests,holds = R.after_jobs(*self.args)
        self.assertEqual((doc,self.project,requests),(old,old,[]))
        hold, = holds
        if 'paint_plan' in hold:
            self.assertGreaterEqual(seen.count('active'),2)
            self.assertGreaterEqual(seen.count('pins'),2)
            self.assertGreaterEqual(seen.count('dispatch'),2)
        return hold

    def test_full_and_partial_roster_stay_held(self):
        plan = T.partition_plan(self.scene,self.pin['id'],self.jobs,self.picture,self.pin)
        self.assertEqual(plan['transparent_requests'],self.blanks)
        full = self.route(self.paint)
        self.assertEqual(full['paint_plan'],plan)
        self.assertEqual(plan['status'],'HELD')
        self.assertFalse(any(plan[k] for k in ('execution_authorized','media_authorized',
                         'spend_authorized','provider_authorized','release_authorized','production_release')))
        rows = S.sequence(self.jobs,self.pin,self.paint)
        self.assertEqual(full['request_plan'],rows)
        self.assertEqual(full['missing_originals'],[k+'-input' for k in T.TOOLS])
        self.assertEqual(full['expected_charge_roster'],[
            dict(request_id=r['request_id'],charge_id=S.PBS._ids(S.ROLE,r['request_id'])[S.PBS.CHARGE])
            for r in rows])
        self.assertEqual(len(rows),6)
        self.assertEqual(sorted(i for row in rows for i in row['jobs']),self.paint)
        partial = self.route(rows[0]['jobs'])
        self.assertEqual(partial['paint_plan'],plan)
        self.assertNotIn('request_plan',partial)
        self.assertNotIn('expected_charge_roster',partial)

    def test_unsigned_and_changed_inputs_do_not_propose(self):
        # No adapters here. This object cannot enter a live signed continuation.
        doc,requests,holds = R.after_jobs(*self.args)
        self.assertEqual((doc,requests),(self.project,[]))
        self.assertIn('signed',holds[0]['reason'])
        self.assertNotIn('paint_plan',holds[0])
        self.assertNotIn('request_plan',holds[0])
        for fault in ('units','changed','grant','missing-dispatch','changed-owner','guard','changed-picture','missing-jobs'):
            with self.subTest(fault=fault):
                if fault=='guard':
                    self.m.d['artifacts'][self.jobs['guard_inputs'][0]['id']]['version'] += 1
                if fault=='missing-jobs':
                    self.m.file(self.pin['id']).unlink()
                hold = self.route(None if fault=='missing-dispatch' else self.paint,fault=fault)
                self.assertNotIn('paint_plan',hold)
                self.assertNotIn('request_plan',hold)
                if fault=='guard':
                    self.m.d['artifacts'][self.jobs['guard_inputs'][0]['id']]['version'] -= 1
                if fault=='changed-picture':
                    self.m.file(self.jobs['inputs']['plan']['id']).write_text(W.canon(self.picture).decode('utf-8')+'\n',encoding='utf-8')


class HeldPositions(unittest.TestCase):
    """Unsigned request bodies and in-memory records only. No live store."""
    def setUp(self):
        from regress import typed_reserved_replay as fixture
        from studio import typed_paint_route
        self.route = typed_paint_route
        self.data = fixture.paint_history()
        a = self.data
        self.slots = S.sequence(a['jobs'],a['pins'][a['jid']],a['approved'])

    def check_held(self,held,n):
        self.assertEqual(held['status'],'HELD')
        self.assertEqual(held['proposed_batch'],self.slots[n])
        for key in ('issuable','execution_authorized','provider_authorized','media_authorized',
                    'spend_authorized','release_authorized','art_approved','production_release'):
            self.assertIs(held[key],False)

    def test_exact_successor_requires_every_paid_predecessor(self):
        before = deepcopy(self.data)
        held = self.route.proposed(**self.data)
        self.check_held(held,2)
        self.assertEqual(len(held['proposed_batch']['jobs']),1)
        self.assertEqual(held['request_sha256'],S.G.digest(self.data['requests'][-1][1]['request']))
        self.assertEqual(before,self.data)
        for fault in ('empty','partial','reordered','charges','counter','other-body'):
            with self.subTest(fault=fault):
                a = deepcopy(self.data)
                if fault=='empty':
                    a.update(rows=[],requests=a['requests'][:1],charge_ids=[])
                elif fault=='partial':
                    a['rows'].pop()
                    a['requests'].pop()
                    a['charge_ids'].pop()
                elif fault=='reordered':
                    a['rows'].reverse()
                elif fault=='charges':
                    a['charge_ids'].reverse()
                elif fault=='counter':
                    a['counters']['prior_spent_micro'] += 1
                else:
                    a['requests'][-1] = a['requests'][0]
                with self.assertRaises(ValueError):
                    self.route.proposed(**a)

    def test_before_publication_has_no_target_stage_or_pin(self):
        a = deepcopy(self.data)
        target = a['requests'][-1][0]
        with self.assertRaises(ValueError):
            self.route.before_publication(**a)
        stage = a['project']['stages'].pop()
        self.assertEqual(stage['id'],target)
        with self.assertRaises(ValueError):
            self.route.before_publication(**a)
        pin = a['pins'].pop(target)
        before = deepcopy(a)
        held = self.route.before_publication(**a)
        self.assertEqual(before,a)
        self.check_held(held,2)
        self.assertEqual(held['request_sha256'],pin['sha256'])
        with self.assertRaises(ValueError):
            self.route.proposed(**a)
        a['project']['stages'].append(stage)
        with self.assertRaises(ValueError):
            self.route.before_publication(**a)
        with self.assertRaises(ValueError):
            self.route.proposed(**a)

    def test_prepublication_must_replay_tools_charges_and_complete_journal(self):
        for fault in ('tool','ledger','guard','head','charges','counter','jobs','alias',
                      'settlement','missing-pin','historical-request','prior-stage','approval','hidden'):
            a = deepcopy(self.data)
            stage = a['project']['stages'].pop()
            pin = a['pins'].pop(stage['id'])
            body = a['requests'][-1][1]
            if fault=='tool':
                a['pins'][stage['inputs'][-1]]['version'] += 1
            elif fault=='ledger':
                body['position']['ledger']['rows'].pop()
            elif fault=='guard':
                a['journal']['events'][5]['body']['issued_decision']['counters']['prior_spent_micro'] += 1
            elif fault=='head':
                body['position']['store_head'] = a['requests'][0][1]['position']['store_head']
            elif fault=='charges':
                a['charge_ids'].reverse()
            elif fault=='counter':
                a['counters']['prior_spent_micro'] += 1
            elif fault=='jobs':
                body['jobs'] = a['requests'][0][1]['jobs']
            elif fault=='alias':
                a['pins']['other'] = pin
            elif fault=='hidden':
                a['pins']['other'] = dict(pin,id='other')
            elif fault=='settlement':
                a['rows'][0]['settlement']['terminal_event_sha256'] = S.G.digest('changed')
            elif fault=='missing-pin':
                del a['pins'][a['charge_ids'][0]]
            elif fault=='historical-request':
                a['pins'][a['requests'][0][0]]['sha256'] = pin['sha256']
            elif fault=='prior-stage':
                a['project']['stages'].pop()
            else:
                a['approved'].pop()
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.route.before_publication(**a)

    def test_empty_ledger_cannot_hide_a_paid_job_or_registered_request(self):
        a = self.data
        p = dict(a['project'],stages=a['project']['stages'][:2])
        jid = a['jid']
        pin = a['pins'][jid]
        body = a['requests'][0][1]
        empty = dict(a['journal'],events=[],head=body['position']['store_head'])
        args = dict(project=p,records={jid:pin},jobs=a['jobs'],pin=pin,approved=a['approved'],
                    body=body,journal=empty,scope_sha256=a['scope_sha256'])
        self.check_held(self.route._first(**args),0)
        # Use the current full journal head and an apparently empty ledger
        # on a different budget. The original paid jobs still block.
        changed = deepcopy(body)
        changed['position']['store_head'] = a['journal']['head']
        changed['position']['ledger']['budget_id'] = 'another-budget'
        with self.assertRaisesRegex(ValueError,'paint reservation'):
            self.route._first(**dict(args,body=changed,journal=a['journal']))
        for changes in (dict(project=a['project']),dict(records=a['pins']),
                        dict(scope_sha256=body['source_scope_sha256']),
                        dict(scope_sha256=body['owner_art_sha256']),
                        dict(body=a['requests'][1][1]),dict(approved=a['approved'][1:])):
            with self.assertRaises(ValueError):
                self.route._first(**dict(args,**changes))


if __name__=='__main__':
    unittest.main()
