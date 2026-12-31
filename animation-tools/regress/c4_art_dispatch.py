"""Art provider dispatch and returned-work receipts. Made-up records, throwaway keys, temporary folders only.
No provider is called by anything here: the only adapter that plans is the dry run. One line per case; non-zero exit on any failure."""
import ast, copy, json, os, sys, tempfile, unittest
from pathlib import Path
import cv2, numpy as np
R = Path(__file__).resolve().parents[1]
sys.path[:] = [p for p in sys.path if Path(p or '.').resolve() != R / 'regress']      # finish/ must answer `import cel_on_record`, not regress/cel_on_record.py
sys.path[:0] = [str(R), str(R / 'studio'), str(R / 'finish'), str(R / 'gates'), str(R / 'character')]
from finish import art_dispatch as AD, art_receipt as AR, cel_on_record as CEL
import gateset as GS, skeleton as SK
from studio import provider_guard as G, signer as SG
from manifest import Manifest, sha
sys.path.append(str(R / 'regress'))
import c3_pack_gate as C3

NOW = 1_800_000_000_000_000_000
RETRY = dict(max_attempts=3, base_ms=1000, cap_ms=4000, seed=7)
EXEC = ('provider-executable', 'provider-config', 'provider-command', 'provider-model')
PROOF = ('provider-auth-attestation', 'provider-billing-attestation', 'provider-quota-attestation')
PROVIDER = dict(provider='gemini-api', model='fixture-image-model', version='fixture version only', adapter='dry_run')
codes = lambda x: {r['code'] for r in x['reasons']}


class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        C3.Tests.setUpClass(); cls.c = c = C3.Tests('test_exact_catalog_and_pack'); c.setUp(); cls.base = c.base; cls.trust = c.trust; cls.people = C3.Tests.people; cls.name = c.m.d['project']
        c.verify_c2(); assert c.run_gate('catalog')['catalog'] == 'PASS'; pack = c.derive_pack(); a = pack['actor']; cls.args = {}
        cls.m = c.m; put = cls.put
        put('model', 'data', dict(format=CEL.MODEL, **PROVIDER))
        s = SK.load(cls.base / 'skeleton.json'); J = {k: v.tolist() for k, v in s.fk(s.grounded({})).items()}; sk = sha(cls.base / 'skeleton.json'); W, H = 128, 72
        M = dict(format='motion-3', basis='rh-yup-m', hz=240, samples_n=21, skeletons={a: dict(sha256=sk, path='skeleton.json', species='human')},
                 samples=[dict(i=i, actors={a: dict(joints=J, root=dict(p=[0, 0, 0], q=[1, 0, 0, 0]), local={})}) for i in range(21)],
                 objects=[], surfaces=[], contacts=[], presence={a: [dict(i=[0, 20], state='present', reason='original fixture')]})
        put('motion', 'motion', M, ['skeleton'])
        C = dict(format='camera-1', samples={'S': [dict(i=i, matrix=CEL.RD.camera_matrix([0, 1, 4], [0, 1, 0], 50, W, H).tolist()) for i in range(20)]}); put('camera', 'camera', C, ['motion'])
        shots = dict(format='shots-1', shots=[dict(id='S', i=[0, 20])]); put('shots', 'data', shots)
        h = {k: sha(cls.m.file(k)) for k in ('motion', 'camera')}; X = CEL.XS.build(M, shots, motion_sha=h['motion']); put('xsheet', 'xsheet', X, ['motion', 'shots'])
        h['xsheet'] = sha(cls.m.file('xsheet')); h['skeletons'] = {a: sk}
        P = CEL.LP.build(M, C, X, {a: json.loads((cls.base / 'skeleton.json').read_text())}, (W, H), hashes=h); put('plan', 'picture-plan', P, ['motion', 'camera', 'xsheet', 'skeleton'])
        cls.jobparents = ['motion', 'camera', 'xsheet', 'plan', 'shots', 'model', 'pack']
        for k in EXEC + PROOF + ('studio-readiness', 'provider-charge-attestation'): put(k, k, dict(fixture=k, says='made-up record, proves nothing'))
        cls.make_jobs()
        paint = [j for j in cls.jobs['jobs'] if j['disposition'] == 'PAINT_CANDIDATE']; cls.ids = sorted(j['id'] for j in paint[:2]); cls.third = paint[2]['id']
        cls.clear = next((j['id'] for j in cls.jobs['jobs'] if j['disposition'] != 'PAINT_CANDIDATE'), None); cls.canvas = paint[0]['canvas']
        cls.m.source(origin='original synthetic fixture', authorised=True, by=cls.people['owner'], note='test permission, throwaway key')
        cls('test_d01_control').authorise()
    @classmethod
    def tearDownClass(cls): cls.c.tearDown(); C3.Tests.tearDownClass()
    @classmethod
    def put(cls, i, kind, d, parents=(), **kw):
        f = 'c4-' + i + '.json'; (cls.base / f).write_bytes(CEL.canonical(d)); cls.args[i] = (kind, f, list(parents), kw); cls.m.register(i, kind, f, parents=parents, **kw)
    @classmethod
    def make_jobs(cls): cls.jobs = CEL.prepare(cls.m, cls.jobparents, R, {}); cls.put('jobs', 'cel-job-set', cls.jobs, cls.jobparents)
    def rereg(self, i): k, f, p, kw = self.args[i]; self.m.register(i, k, f, parents=p, **kw)

    def setUp(self):
        cls = type(self); self.snap = (self.base / 'manifest.json').read_bytes(); self.saved = {}; self.dirs = []
        self.m = cls.m = cls.c.m = Manifest(self.base / 'manifest.json', project=self.name, trust=self.trust)
    def restore(self):
        cls = type(self)
        for p, b in self.saved.items(): p.write_bytes(b)
        (self.base / 'manifest.json').write_bytes(self.snap); self.m = cls.m = cls.c.m = Manifest(self.base / 'manifest.json', project=self.name, trust=self.trust)
    def tearDown(self):
        self.restore()
        for d in self.dirs: d.cleanup()
    def touch(self, i, extra=b' '):
        p = self.m.file(i); self.saved.setdefault(p, p.read_bytes()); p.write_bytes(p.read_bytes() + extra); return p

    # ---- the made-up provider documents
    def scope(self):
        A = Manifest(self.m.path, project=self.name, trust=self.trust).d['artifacts']
        return dict(project=self.name, stage='art-dispatch', role='painter', provider=PROVIDER['provider'], operation='generate-image', model=PROVIDER['model'], executable='/opt/fixture/approved-gemini-broker',
                    executable_sha256=A[EXEC[0]]['sha256'], executable_version=PROVIDER['version'], config_sha256=A[EXEC[1]]['sha256'], command_sha256=A[EXEC[2]]['sha256'], auth_channel=G.PROVIDERS['gemini-api'],
                    source_refs=[AD.ref(A[i]) for i in sorted(['jobs'] + self.jobparents)], execution_refs=[AD.ref(A[k]) for k in EXEC], environment=G.ENV.copy())
    def authorise(self, by='owner', jobs=None, ceiling=100, attempts=3, verdict='PASS'):
        s = self.scope(); ev = AD.authorization_evidence(jobs=jobs or self.ids + [self.third], provider=PROVIDER['provider'], model=PROVIDER['model'], provider_version=PROVIDER['version'], adapter='dry_run', scope_sha256=G.digest(s), max_ceiling_micro=ceiling, max_attempts=attempts)
        if verdict == 'FAIL': ev = [dict(rule=AD.AUTH_RULE, verdict='FAIL', observed='the owner withdraws the authorisation')]
        self.m.record('jobs', AD.AUTH_GATE, verdict, evidence=ev, rule_version=AD.AUTH_RULES, by=self.people[by])
    def sign(self, kind, body, role):
        k = self.people[role]; event = kind + '-' + G.digest(body)[:16]; F = G.signing_facts(kind, body, k.principal, k.id, event)
        return dict(body=body, signer=k.principal, key_id=k.id, event=event, signature=k.sign(SG.canon(F)))
    def docs(self, jobs=None, attempt=1, now=NOW, quote=100, prior=(), edit=None, budget_role='owner', adapter='dry_run'):
        A = self.m.d['artifacts']; s = self.scope(); sh = G.digest(s); key = AD.key_for(self.m, 'jobs', jobs or self.ids, s, adapter)
        q = dict(format='provider-request-1', scope=s, attempt_id=AD.attempt_id(key, attempt), ordinal=len(prior) + 1, timeout_ms=1000, quote_micro=quote, quota_units=1, credit_units=0)
        doc = lambda fmt, i, **kw: dict(format=fmt, id=i, version=1, project=self.name, issued_ns=now - 10**9, expires_ns=now + 60 * 10**9, **kw)
        b = doc('provider-budget-1', 'budget-fixture', scope=copy.deepcopy(s), currency='USD', max_total_micro=300, max_attempt_micro=100, max_attempts=3, max_parallel=2, max_timeout_ms=10000, quota_unit='images', max_quota_units=3, allow_credits=False, max_credit_units=0)
        p = doc('provider-preflight-1', 'preflight-fixture', scope_sha256=sh, provider=s['provider'], auth='verified-approved-broker', billing='broker-exact-charge-cap', overage_disabled=True, credits_disabled=True, quota_unit='images',
                remaining_units=3, remaining_credits=0, max_charge_micro=quote, availability='available', evidence_refs=[AD.ref(A[k]) for k in PROOF])
        r = doc('provider-readiness-1', 'ready-fixture', scope_sha256=sh, status='ready', evidence_refs=[AD.ref(A['studio-readiness'])])
        if edit: edit(q, b, p, r)
        l = dict(format='provider-ledger-1', project=self.name, budget_id=b['id'], budget_version=b['version'], budget_sha256=G.digest(b), scope_sha256=sh, rows=list(prior))
        raw = [G.canon(x) for x in (q, self.sign('provider-budget', b, budget_role), self.sign('provider-preflight', p, 'reviewer'), self.sign('provider-readiness', r, 'reviewer'), l)]
        names = ('request', 'budget', 'preflight', 'readiness', 'ledger'); return dict(zip(names, raw), pins={k: G.sha(v) for k, v in zip(names, raw)})
    def build(self, jobs=None, attempt=1, guard=None, ledger=None, now=NOW, adapter='dry_run', code_only=False, fixture=True, retry=None, head=None):
        ledger = ledger or AD.new_ledger(self.name); guard = guard if guard is not None else self.docs(jobs, attempt, now=now)
        kw = dict(root=R, project={}, adapter=adapter, attempt=attempt, guard=guard, ledger=ledger, ledger_head=head or ledger['head'], retry=retry or RETRY, who='runner-test', run_id='run-test-1', now_ns=now, code_only=code_only)
        return AD.build_fixture(self.m, 'jobs', jobs or self.ids, test_trust=self.trust, **kw) if fixture else AD.build(self.m, 'jobs', jobs or self.ids, **kw)
    def blocked(self, x, code, only=True):
        self.assertEqual(x['status'], 'BLOCKED', x['reasons']); self.assertIn(code, codes(x), x['reasons'])
        if only: self.assertEqual(codes(x), {code}, x['reasons'])
        self.assertIsNone(x['request']); self.assertIsNone(x['plan']); self.assertEqual(x['audit'], []); self.assertFalse(x['provider_invoked']); self.assertFalse(x['may_dispatch'])
    def planned(self, **kw):
        x = self.build(**kw); self.assertEqual(x['status'], 'DRY_RUN_PLANNED', x['reasons']); return x

    # ---- dispatch
    def test_d01_control(self):
        x = self.planned(); q = x['request']
        self.assertEqual((q['format'], q['attempt'], q['cost'], q['fixture'], q['may_dispatch'], q['provider_invoked']), (AD.REQUEST, 1, dict(currency='USD', ceiling_micro=100), True, False, False))
        self.assertEqual([j['id'] for j in q['jobs']], self.ids); self.assertEqual(AD.digest(q), x['request_sha256'])
        A = self.m.d['artifacts']; self.assertEqual(q['job_set'], AD.pin(A['jobs'])); self.assertEqual({p['id']: p for p in q['inputs']}, {i: AD.pin(A[i]) for i in self.jobparents})
        j = q['jobs'][0]; self.assertEqual(set(j), {'id', 'actor', 'side', 'part', 'layer', 'pose', 'camera_sha256', 'clock', 'canvas', 'state', 'guide_sha256', 'design', 'job_sha256'}); self.assertEqual(j['clock']['hz'], 240)
        self.assertEqual(q['provider'], dict(id='gemini-api', model=PROVIDER['model'], version=PROVIDER['version'], adapter='dry_run', auth_channel=G.PROVIDERS['gemini-api'], scope_sha256=G.digest(self.scope())))
        self.assertEqual(q['approvals']['guard']['status'], 'FIXTURE_ELIGIBLE'); self.assertEqual(q['approvals']['art']['by'], 'owner'); self.assertEqual({d['rule'] for d in q['approvals']['design']}, {'PAC-01', 'PAC-02'})
        self.assertEqual(x['plan']['adapter'], 'dry_run'); self.assertFalse(x['plan']['provider_invoked']); self.assertEqual([s['job'] for s in x['plan']['steps']], self.ids)
        self.assertFalse(x['provider_invoked']); self.assertFalse(x['may_dispatch']); self.assertFalse(x['guard']['may_launch']); self.assertFalse(x['guard']['may_reserve'])
        e, = x['audit']; self.assertEqual((e['action'], e['who'], e['run_id'], e['time_utc']), ('art-dispatch-planned', 'runner-test', 'run-test-1', '2027-01-15T08:00:00.000000000Z'))
        self.assertEqual((e['before']['rows'], e['after']['rows'], e['after']['ledger_head']), (0, 1, x['ledger_head'])); self.assertNotEqual(e['before']['ledger_head'], e['after']['ledger_head'])
        self.assertEqual(AD.check_ledger(x['ledger'], self.name, x['ledger_head'])['rows'][0]['request_sha256'], x['request_sha256'])
    def test_d02_design_not_witnessed(self):
        self.addCleanup(lambda: (self.c.verify_c2(), self.c.run_gate('catalog'))); GS.reset_witness(self.m)
        x = self.build(); self.blocked(x, 'DESIGN_NOT_APPROVED', only=False); self.assertEqual(codes(x), {'DESIGN_NOT_APPROVED', 'JOBS_NOT_CURRENT'})
        self.assertIn('PAC-02', ' '.join(r['detail'] for r in x['reasons']))
    def test_d03_no_authorisation(self):
        d = json.loads(self.snap); d['verdicts'] = [v for v in d['verdicts'] if v['gate'] != AD.AUTH_GATE]; self.m.d = d; self.m.save()
        self.blocked(self.build(), 'ART_NOT_AUTHORISED')
    def test_d03_stale_authorisation(self):
        keep = (self.base / 'c4-jobs.json').read_bytes(); old = self.jobs; self.addCleanup(lambda: ((self.base / 'c4-jobs.json').write_bytes(keep), setattr(type(self), 'jobs', old)))
        p = self.touch('shots'); self.rereg('shots'); p.write_bytes(self.saved[p]); self.rereg('shots')                               # changed and changed back: the same bytes, a new version
        self.rereg('xsheet'); self.rereg('plan'); self.make_jobs()
        x = self.build(); self.blocked(x, 'ART_NOT_AUTHORISED'); self.assertIn('STALE VERDICT', x['reasons'][0]['detail'])
        self.authorise(); self.planned()                                                                                             # a fresh signature for the new version clears exactly that
    def test_d03_reviewer_cannot_authorise(self):
        self.authorise(by='reviewer'); x = self.build(); self.blocked(x, 'ART_NOT_AUTHORISED'); self.assertIn('BAD SIGNATURE', x['reasons'][0]['detail'])
    def test_d03_scope(self):
        self.authorise(jobs=[self.ids[0]]); self.blocked(self.build(), 'ART_SCOPE')                                                # a job the owner did not name
        self.authorise(ceiling=99); self.blocked(self.build(), 'ART_SCOPE')                                                          # a ceiling above the owner's
        self.authorise(verdict='FAIL'); self.blocked(self.build(), 'ART_NOT_AUTHORISED')                                             # the owner said no
    def test_d04_no_source_permission(self):
        self.m.source(origin='original synthetic fixture', authorised=False, note='not asked'); self.blocked(self.build(), 'SOURCE_NOT_PERMITTED')
    def guard_code(self, x, code):
        self.blocked(x, 'PROVIDER_GUARD', only=False); self.assertIn(code, [r.get('guard_code') for r in x['reasons']], x['reasons'])
    def test_d05_guard_unsigned_budget(self):
        self.guard_code(self.build(guard=self.docs(budget_role='reviewer')), 'BAD_SIGNATURE')
    def test_d05_guard_overage(self):
        self.guard_code(self.build(guard=self.docs(edit=lambda q, b, p, r: p.update(overage_disabled=False))), 'BILLING_UNKNOWN')
    def test_d05_guard_spend_cap(self):
        self.guard_code(self.build(guard=self.docs(quote=150)), 'BUDGET_CAP')
    def test_d05_code_only_and_pinned_trust(self):
        self.guard_code(self.build(code_only=True), 'CODE_ONLY')
        x = self.build(fixture=False); self.assertEqual(x['status'], 'BLOCKED'); self.assertIn('PROVIDER_GUARD', codes(x)); self.assertFalse(x['fixture'])      # the shipped registry enrols nobody
    def test_d06_no_budget(self):
        g = self.docs(); g['budget'] = None; self.blocked(self.build(guard=g), 'NO_BUDGET')
    def test_d07_stale_parent(self):
        self.touch('camera'); x = self.build(); self.blocked(x, 'RECORD_STALE', only=False); self.assertIn('camera', ' '.join(r['detail'] for r in x['reasons'] if r['code'] == 'RECORD_STALE'))
    def test_d08_bad_jobs(self):
        self.blocked(self.build(jobs=[self.ids[0], 'f' * 64]), 'BAD_JOBS', only=False)
        self.blocked(self.build(jobs=[self.ids[0], self.ids[0]]), 'BAD_JOBS', only=False)
        if self.clear: self.blocked(self.build(jobs=[self.clear]), 'BAD_JOBS', only=False)
        p = self.touch('jobs', b''); d = json.loads(p.read_text()); d['jobs'][0]['actor'] = 'somebody-else'; p.write_bytes(CEL.canonical(d)); self.rereg('jobs'); self.authorise()
        self.blocked(self.build(), 'JOBS_NOT_CURRENT')                                                                              # a forged job file, registered and even signed for
    def test_d09_idempotent(self):
        a = self.planned(); b = self.planned(); self.assertEqual((a['idempotency_key'], a['request_sha256']), (b['idempotency_key'], b['request_sha256']))      # same inputs, same key and request
        self.assertNotEqual(a['idempotency_key'], self.planned(jobs=[self.ids[0]])['idempotency_key'])
        again = self.build(ledger=a['ledger']); self.assertEqual(again['status'], 'DUPLICATE'); self.assertEqual(codes(again), {'DUPLICATE'})
        self.assertEqual((again['ledger'], again['audit'], again['plan'], again['request']), (a['ledger'], [], None, None)); self.assertEqual(again['duplicate_of']['request_sha256'], a['request_sha256'])
        later = self.build(ledger=a['ledger'], now=NOW + 5 * 10**9, attempt=2); self.assertEqual(later['status'], 'DUPLICATE'); self.assertEqual(len(later['ledger']['rows']), 1)
    def test_d10_retry_control(self):
        a = self.planned(); key = a['idempotency_key']; t1 = NOW + 10**9
        f = AD.fail(a['ledger'], a['ledger_head'], self.name, key, 1, 'delivery-rejected', who='runner-test', run_id='run-test-1', now_ns=t1, retry=RETRY, limit=3)
        rd = f['retry']; self.assertTrue(rd['retry']); self.assertEqual((rd['next_attempt'], rd['not_before_ns']), (2, t1 + rd['delay_ms'] * 10**6)); self.assertTrue(500 <= rd['delay_ms'] <= 1000)
        e, = f['audit']; self.assertEqual((e['action'], e['subject']['outcome'], e['before']['rows'], e['after']['rows'], e['time_utc'][-1]), ('art-attempt-failed', 'delivery-rejected', 1, 2, 'Z'))
        prior = [dict(attempt_id=AD.attempt_id(key, 1), ordinal=1, status='failed', started_ns=NOW, deadline_ns=NOW + 10**9, reserved_micro=100, charged_micro=0, charge_basis='provider-ledger',
                      charge_evidence=AD.ref(self.m.d['artifacts']['provider-charge-attestation']), quota_units=1, credit_units=0)]
        soon = t1 + 10**6; self.blocked(self.build(attempt=2, ledger=f['ledger'], now=soon, guard=self.docs(attempt=2, now=soon, prior=prior)), 'RETRY_TOO_SOON')
        t2 = rd['not_before_ns']; b = self.planned(attempt=2, ledger=f['ledger'], now=t2, guard=self.docs(attempt=2, now=t2, prior=prior))
        self.assertEqual((b['idempotency_key'], b['request']['attempt'], len(b['ledger']['rows'])), (key, 2, 3)); self.assertNotEqual(b['request_sha256'], a['request_sha256'])
        self.assertEqual([AD.backoff_ms(n, key, RETRY) for n in (1, 2, 3, 4)], [AD.backoff_ms(n, key, RETRY) for n in (1, 2, 3, 4)])      # the same under the same seed
        for n, d in ((1, 1000), (2, 2000), (3, 4000), (4, 4000), (5, 4000)): self.assertTrue(d // 2 <= AD.backoff_ms(n, key, RETRY) <= d)  # exponential, inside [d/2, d], capped
        self.assertNotEqual([AD.backoff_ms(n, key, RETRY) for n in (1, 2, 3)], [AD.backoff_ms(n, key, dict(RETRY, seed=8)) for n in (1, 2, 3)])
    def test_d10_retry_refusals(self):
        a = self.planned(); key = a['idempotency_key']; kw = dict(who='runner-test', run_id='run-test-1', retry=RETRY)
        self.blocked(self.build(attempt=2), 'ATTEMPT_ORDER', only=False)                                                             # attempt 2 with no attempt 1 on record
        f = AD.fail(a['ledger'], a['ledger_head'], self.name, key, 1, 'timeout', now_ns=NOW + 1, **kw); self.assertFalse(f['retry']['retry'])
        self.blocked(self.build(attempt=2, ledger=f['ledger'], now=NOW + 30 * 10**9), 'RETRY_HANDOFF', only=False)                    # a timeout is a person's decision
        f = AD.fail(a['ledger'], a['ledger_head'], self.name, key, 1, 'delivery-rejected', now_ns=NOW + 1, retry=dict(RETRY, max_attempts=1), who='runner-test', run_id='run-test-1'); self.assertFalse(f['retry']['retry'])
        self.blocked(self.build(attempt=2, ledger=f['ledger'], now=NOW + 30 * 10**9, retry=dict(RETRY, max_attempts=1)), 'RETRY_EXHAUSTED', only=False)
        with self.assertRaises(AD.Refused): AD.fail(f['ledger'], f['ledger_head'], self.name, key, 1, 'delivery-rejected', now_ns=NOW + 2, **kw)      # an attempt ends once
        with self.assertRaises(AD.Refused): AD.fail(a['ledger'], a['ledger_head'], self.name, key, 1, 'went-fine', now_ns=NOW + 2, **kw)
        for bad in (dict(RETRY, max_attempts=6), dict(RETRY, max_attempts=0), dict(RETRY, base_ms=5000), dict(RETRY, cap_ms=10**8), dict(RETRY, seed=1.5)):
            with self.assertRaises(AD.Refused): AD.retry_policy(**bad)
        self.blocked(self.build(retry=dict(RETRY, max_attempts=9)), 'BAD_RETRY')
    def test_d11_ledger_tamper(self):
        a = self.planned(); L = copy.deepcopy(a['ledger'])
        self.blocked(self.build(ledger=AD.new_ledger(self.name), head=a['ledger_head']), 'LEDGER')                                   # the caller pinned a ledger with a dispatch in it; an empty one is handed in
        L['rows'][0]['attempt'] = 7; self.blocked(self.build(ledger=L), 'LEDGER')                                                     # a row edited
        L = copy.deepcopy(a['ledger']); L['rows'] = []; self.blocked(self.build(ledger=L), 'LEDGER')                                  # a row dropped
        self.blocked(self.build(ledger=AD.new_ledger('another-project')), 'LEDGER')
    def test_d12_adapters(self):
        self.blocked(self.build(adapter='not_enrolled'), 'NOT_ENROLLED', only=False); self.blocked(self.build(adapter='real-provider'), 'UNKNOWN_ADAPTER', only=False)
        self.assertEqual(sorted(AD.ADAPTERS), ['dry_run', 'not_enrolled'])
        with self.assertRaises(AD.Refused) as r: AD.ADAPTERS['not_enrolled'].plan({}, 'x')
        self.assertEqual(r.exception.code, 'NOT_ENROLLED')
    def test_d13_no_real_call(self):
        allowed = {'copy', 'datetime', 'hashlib', 'json', 're', 'sys', 'os', 'stat', 'pathlib', 'numpy', 'cv2', 'manifest', 'studio', 'finish', 'finish.art_dispatch', 'gateset', 'assets'}
        banned = {'system', 'popen', 'fork', 'spawn', 'execv', 'execve', 'startfile', 'write_text', 'write_bytes', 'unlink', 'remove', 'rename', 'replace', 'mkdir', 'rmdir', 'urlopen', 'connect', 'Popen', 'run', 'check_output', 'send', 'launch', 'eval', 'exec', '__import__'}
        for f in ('finish/art_dispatch.py', 'finish/art_receipt.py'):
            T = ast.parse((R / f).read_text())
            mods = {a.name for n in ast.walk(T) if isinstance(n, ast.Import) for a in n.names} | {n.module for n in ast.walk(T) if isinstance(n, ast.ImportFrom)}
            self.assertLessEqual(mods, allowed, f)
            used = {n.attr for n in ast.walk(T) if isinstance(n, ast.Attribute)} | {n.id for n in ast.walk(T) if isinstance(n, ast.Name)} | {n.name for n in ast.walk(T) if isinstance(n, ast.FunctionDef)}
            self.assertEqual(used & banned, set(), f)
            self.assertEqual([n for n in ast.walk(T) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'open'], [], f)
            modes = {a.attr for n in ast.walk(T) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == 'open' for x in n.args[1:] for a in ast.walk(x) if isinstance(a, ast.Attribute)}
            self.assertLessEqual(modes, {'O_RDONLY'}, f)                                                                              # the one os.open is read-only
        for a in AD.ADAPTERS.values(): self.assertEqual({k for k in dir(a) if not k.startswith('_') and callable(getattr(a, k))}, {'plan'})
    def test_d14_registry(self):
        import registry
        ids = [r['id'] for r in AD.REGISTRY + AR.REGISTRY]; self.assertEqual(len(ids), len(set(ids))); self.assertTrue(AD.VERSION and AR.VERSION)
        for r in AD.REGISTRY + AR.REGISTRY:
            self.assertLessEqual(set(registry.FIELDS), set(r), r['id']); self.assertTrue(r['controls'] and r['faults'] and r['checker'], r['id'])
            self.assertTrue(set(r['applies_to']) <= registry.ALL_KINDS | {registry.STUDIO}, r['id'])
            for t in r['controls'] + r['faults']: s, n = t.split(':'); self.assertEqual(s, 'c4_art_dispatch'); self.assertTrue(callable(getattr(self, n, None)), t)

    # ---- returned work
    def deliver(self, jobs=None, size=None, channels=4):
        t = tempfile.TemporaryDirectory(); self.dirs.append(t); d = Path(t.name).resolve(); (d / 'cels').mkdir(); W, H = size or self.canvas; files = []
        for n, j in enumerate(jobs or self.ids):
            im = np.zeros((H, W, channels), np.uint8); im[2:6, 3 + n:9 + n] = [40 + n, 60, 90, 255][:channels]; f = f'cels/{j}.png'; self.assertTrue(cv2.imwrite(str(d / f), im)); files.append(dict(job=j, path=f))
        return d, files
    def receipt(self, x, d, files, cost=60, start=NOW + 10**9, end=NOW + 5 * 10**9, **prov):
        P = x['request']['provider']; return AR.make(x['request'], x['request_sha256'], d, files, provider=dict({k: P[k] for k in ('id', 'model', 'version', 'adapter')}, **prov), wall_start_ns=start, wall_end_ns=end, declared_cost_micro=cost)
    def accept(self, rc, x, d, now=NOW + 10 * 10**9, ledger=None, request=None, pinned=None):
        L = ledger or x['ledger']
        return AR.accept(rc, request or x['request'], pinned or x['request_sha256'], d, L, L['head'], m=self.m, job_set_id='jobs', root=R, project={}, who='runner-test', run_id='run-test-1', now_ns=now)
    def refused(self, y, code, only=True):
        self.assertEqual(y['status'], 'REFUSED', y['reasons']); self.assertIn(code, codes(y), y['reasons'])
        if only: self.assertEqual(codes(y), {code}, y['reasons'])
        self.assertEqual((y['verdict'], y['audit'], y['review']), ('FAIL', [], {})); self.assertEqual([f['verdict'] for f in y['findings']], ['FAIL'])
    def good(self):
        x = self.planned(); d, files = self.deliver(); return x, d, files, self.receipt(x, d, files)
    def test_r01_control(self):
        x, d, files, rc = self.good(); y = self.accept(rc, x, d)
        self.assertEqual((y['status'], y['verdict'], y['reasons']), ('RECEIVED_NEEDS_REVIEW', 'NEEDS REVIEW', [])); self.assertEqual(y['review'], {j: 'NEEDS REVIEW' for j in self.ids})
        self.assertEqual([(f['rule'], f['verdict'], f['evidence']['kind']) for f in y['findings']], [('ARC-01', 'PASS', 'measured')] + [('ARC-05', 'NEEDS REVIEW', 'declared')] * 2)
        self.assertEqual(y['findings'][0]['units'], self.ids); self.assertEqual(rc['statement'], AR.STATEMENT); self.assertIn('does not prove', rc['statement'])
        f = rc['files'][0]; self.assertEqual((f['width'], f['height'], f['channels'], f['alpha']['channel'], f['bytes'], f['sha256']), (*self.canvas, 4, True, (d / f['path']).stat().st_size, sha(d / f['path'])))
        self.assertEqual((rc['provider']['id'], rc['provider']['version'], rc['wall']['elapsed_ns'], rc['cost']['declared_micro']), ('gemini-api', PROVIDER['version'], 4 * 10**9, 60))
        e, = y['audit']; self.assertEqual((e['action'], e['who'], e['run_id'], e['before']['rows'], e['after']['rows'], e['subject']['receipt_sha256']), ('art-receipt-accepted', 'runner-test', 'run-test-1', 1, 2, y['receipt_sha256']))
        self.assertEqual(AR.still_bound(rc, d), []); self.assertEqual(AR.verdict_of(y['findings']), 'NEEDS REVIEW'); self.assertEqual(AR.verdict_of([]), 'FAIL')
    def test_r02_job_not_requested(self):
        x = self.planned(); d, files = self.deliver(self.ids + [self.third]); self.refused(self.accept(self.receipt(x, d, files), x, d), 'JOB_NOT_REQUESTED')
    def test_r03_missing_job(self):
        x = self.planned(); d, files = self.deliver(self.ids[:1]); y = self.accept(self.receipt(x, d, files), x, d); self.refused(y, 'JOB_MISSING'); self.assertEqual(y['suggested_outcome'], 'delivery-rejected')
    def test_r04_duplicate_delivery(self):
        x, d, files, rc = self.good(); twice = self.receipt(x, d, files + files[:1]); self.refused(self.accept(twice, x, d), 'DUPLICATE_DELIVERY')              # one job twice in one receipt
        y = self.accept(rc, x, d); self.assertEqual(y['status'], 'RECEIVED_NEEDS_REVIEW')
        d2, f2 = self.deliver(); self.refused(self.accept(self.receipt(x, d2, f2, cost=50), x, d2, ledger=y['ledger']), 'DUPLICATE_DELIVERY')                    # a second delivery of work already received
        self.blocked(self.build(ledger=y['ledger'], attempt=2, now=NOW + 20 * 10**9), 'ALREADY_DELIVERED', only=False)
    def test_r05_changed_request(self):
        x, d, files, rc = self.good(); q = copy.deepcopy(x['request']); q['cost']['ceiling_micro'] = 10**9
        self.refused(self.accept(rc, x, d, request=q), 'REQUEST_CHANGED', only=False)                                                             # the request edited after dispatch
        rc2 = AR.make(q, AD.digest(q), d, files, provider=rc['provider'], wall_start_ns=NOW + 10**9, wall_end_ns=NOW + 2 * 10**9, declared_cost_micro=60)
        self.refused(self.accept(rc2, x, d, request=q, pinned=AD.digest(q)), 'REQUEST_CHANGED', only=False)                           # and re-pinned by whoever edited it: the ledger still holds the dispatched one
        self.refused(self.accept(rc, x, d, ledger=AD.new_ledger(self.name)), 'NOT_DISPATCHED')
    def test_r06_stale_approval(self):
        x, d, files, rc = self.good()
        self.m.source(origin='original synthetic fixture', authorised=False, note='withdrawn'); y = self.accept(rc, x, d); self.refused(y, 'STALE_APPROVAL'); self.assertIn('SOURCE_NOT_PERMITTED', y['reasons'][0]['detail'])
        self.assertEqual(y['suggested_outcome'], 'stale-approval'); self.restore()
        self.authorise(verdict='FAIL'); y = self.accept(rc, x, d); self.refused(y, 'STALE_APPROVAL'); self.assertIn('ART_NOT_AUTHORISED', y['reasons'][0]['detail']); self.restore()
        self.touch('camera'); y = self.accept(rc, x, d); self.refused(y, 'STALE_APPROVAL'); self.assertIn('RECORD_STALE', ' '.join(r['detail'] for r in y['reasons']))
    def test_r07_cost(self):
        x, d, files, rc = self.good(); self.assertEqual(self.accept(self.receipt(x, d, files, cost=100), x, d)['status'], 'RECEIVED_NEEDS_REVIEW')                # at the ceiling
        y = self.accept(self.receipt(x, d, files, cost=101), x, d); self.refused(y, 'COST_OVER_CEILING'); self.assertEqual(y['suggested_outcome'], 'cost-over-ceiling')
        self.refused(self.accept(self.receipt(x, d, files, cost=None), x, d), 'COST_UNKNOWN'); self.refused(self.accept(self.receipt(x, d, files, cost=60.0), x, d), 'COST_UNKNOWN')
    def test_r08_provider_and_time(self):
        x, d, files, rc = self.good(); self.refused(self.accept(self.receipt(x, d, files, version='another version'), x, d), 'PROVIDER_CHANGED')
        self.refused(self.accept(self.receipt(x, d, files, start=NOW - 1), x, d), 'WALL_TIME')                                        # work that began before it was dispatched
        self.refused(self.accept(self.receipt(x, d, files, end=NOW + 99 * 10**9), x, d), 'WALL_TIME')                                 # or ends in the future
    def test_r09_wrong_size_and_no_alpha(self):
        x = self.planned(); W, H = self.canvas
        d, files = self.deliver(size=(W + 1, H)); y = self.accept(self.receipt(x, d, files), x, d); self.refused(y, 'WRONG_SIZE'); self.assertEqual(y['suggested_outcome'], 'delivery-rejected')
        d, files = self.deliver(channels=3); self.refused(self.accept(self.receipt(x, d, files), x, d), 'NO_ALPHA')
        d, files = self.deliver(); (d / files[0]['path']).write_bytes(b'not a picture at all, only bytes')
        with self.assertRaises(AR.Refused) as r: self.receipt(x, d, files)
        self.assertEqual(r.exception.code, 'NOT_PNG')
    def test_r10_replay(self):
        x, d, files, rc = self.good(); y = self.accept(rc, x, d); self.refused(self.accept(rc, x, d, ledger=y['ledger']), 'REPLAY')                               # the same receipt again
        f = AD.fail(x['ledger'], x['ledger_head'], self.name, x['idempotency_key'], 1, 'delivery-rejected', who='runner-test', run_id='run-test-1', now_ns=NOW + 6 * 10**9, retry=RETRY)
        self.refused(self.accept(rc, x, d, ledger=f['ledger']), 'REPLAY')                                                             # a receipt for an attempt already closed as failed
    def test_r11_file_swapped(self):
        x, d, files, rc = self.good(); p = d / files[0]['path']; im = cv2.imread(str(p), cv2.IMREAD_UNCHANGED); im[10:20, 10:20] = [9, 9, 9, 255]; keep = p.read_bytes(); cv2.imwrite(str(p), im)
        self.refused(self.accept(rc, x, d), 'FILE_CHANGED')                                                                           # swapped between receipt and acceptance: same name, same size, other pixels
        p.write_bytes(keep); y = self.accept(rc, x, d); self.assertEqual(y['status'], 'RECEIVED_NEEDS_REVIEW'); self.assertEqual(AR.still_bound(rc, d), [])
        cv2.imwrite(str(p), im); self.assertEqual([r['code'] for r in AR.still_bound(rc, d)], ['FILE_CHANGED'])                        # swapped after acceptance
        p.unlink(); self.assertEqual([r['code'] for r in AR.still_bound(rc, d)], ['FILE_CHANGED'])
    def test_r12_unsafe_paths(self):
        x, d, files, rc = self.good(); real = d / files[0]['path']; out = d.parent / (d.name + '-outside.png'); out.write_bytes(real.read_bytes()); self.addCleanup(out.unlink)
        for bad in ('../' + out.name, str(real), 'cels/../cels/' + real.name, 'cels\\' + real.name, ''):
            with self.assertRaises(AR.Refused) as r: AR.measure(d, bad)
            self.assertEqual(r.exception.code, 'UNSAFE_PATH', bad)
        keep = real.read_bytes(); real.unlink(); os.symlink(out, real)                                                                 # the same bytes, reached through a link
        y = self.accept(rc, x, d); self.refused(y, 'UNSAFE_PATH'); self.assertEqual([r['code'] for r in AR.still_bound(rc, d)], ['UNSAFE_PATH'])
        real.unlink(); real.write_bytes(keep); (d / 'link').symlink_to(d / 'cels')
        with self.assertRaises(AR.Refused) as r: AR.measure(d, 'link/' + real.name)                                                    # a linked folder on the way
        self.assertEqual(r.exception.code, 'UNSAFE_PATH')
        with self.assertRaises(AR.Refused) as r: AR.measure(d / 'link', real.name)                                                     # or the delivery folder itself a link
        self.assertEqual(r.exception.code, 'UNSAFE_PATH')
    def test_r13_pass_forbidden(self):
        x, d, files, rc = self.good()
        a = copy.deepcopy(rc); a['review'][self.ids[0]] = 'PASS'; self.refused(self.accept(a, x, d), 'PASS_FORBIDDEN')
        a = copy.deepcopy(rc); a['anatomy'] = 'PASS'; self.refused(self.accept(a, x, d), 'BAD_SCHEMA')                                # no field exists for it, and none may be added
        a = copy.deepcopy(rc); a['files'][0]['identity'] = 'PASS'; self.refused(self.accept(a, x, d), 'BAD_SCHEMA')
        a = copy.deepcopy(rc); a['proves'] = 'CORRECT_ART'; self.refused(self.accept(a, x, d), 'PASS_FORBIDDEN')
        a = copy.deepcopy(rc); a['statement'] = 'all cels are approved'; self.refused(self.accept(a, x, d), 'PASS_FORBIDDEN')
        y = self.accept(rc, x, d); self.assertNotIn('PASS', [y['verdict']] + list(y['review'].values()))
        self.assertTrue(all(f['verdict'] != 'PASS' for f in y['findings'] if f['rule'] != 'ARC-01'))


if __name__ == '__main__': unittest.main(verbosity=2)
