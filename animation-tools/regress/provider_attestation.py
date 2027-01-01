"""Synthetic declarations and pure refusal controls for provider observations.

Only inert temporary JSON, with no signing, trust lookup, accounts, provider
queries, execution, or worker staging. No synthetic record passes a live gate.
"""
import contextlib
from copy import deepcopy
import io
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import provider_request_stage as R
from studio import department_graph as DG, provider_attestation as A, provider_guard as G
from studio import studio_app as APP, run as RUN

ROLE = 'design-provider-request@actor'
NOW = 1_800_000_000_000_000_000


def pin(i,kind):
    return dict(id=i,kind=kind,version=1,fp=G.digest(['pin',i]),sha256=G.digest(['text',i]))


def facts():
    # A minimal in-memory projection for _check only. No request job,
    # signed decision or eligible budget is created.
    source = dict(scope={'project':'synthetic'},event='event-source')
    q = dict(scope=dict(provider='codex',project='synthetic'),attempt_id='attempt-1',
             timeout_ms=1000,credit_units=0,quote_micro=0,quota_units=1)
    pre = dict(issued_ns=NOW-10,expires_ns=NOW+2*G.MAX_AGE_NS,request=q,source_event=source['event'],
               source_scope_sha256=G.digest(source['scope']),quota_unit='requests')
    request = dict(pin('request','provider-request'),sha256=G.digest(q))
    obs = {A.AUTH:dict(auth='verified-subscription',evidence_sha256=G.digest('a')),
           A.BILLING:dict(billing='subscription-no-additional-charge',overage_disabled=True,
                          credits_disabled=True,max_charge_micro=0,evidence_sha256=G.digest('b')),
           A.QUOTA:dict(availability='available',quota_unit='requests',remaining_units=1,
                        remaining_credits=0,evidence_sha256=G.digest('q'))}
    body = dict(format=A.ISSUE_RULES,project='synthetic',source_event=source['event'],
                source_scope_sha256=pre['source_scope_sha256'],request_role=ROLE,request=dict(request),
                scope_sha256=G.digest(q['scope']),attempt_id=q['attempt_id'],provider=q['scope']['provider'],
                issued_ns=NOW,expires_ns=NOW+2*G.MAX_AGE_NS,observations=obs)
    return body,request,ROLE,pre,source


def graph():
    base,request = R.fixture(ROLE)
    project = DG.extend(base,[request],ROOT)['project']
    source = project['stages'][-1]
    return project,[A.proposal(source,k) for k in A.KINDS]


class Tests(unittest.TestCase):
    def refuse(self,project,requests):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder).resolve()
            p,r,out = home/'project.json',home/'requests.json',home/'next.json'
            bundle = dict(format=DG.RULES,requests=requests)
            p.write_text(G.canon(project).decode(),encoding='utf-8')
            r.write_text(G.canon(bundle).decode(),encoding='utf-8')
            stdout,stderr = io.StringIO(),io.StringIO()
            with contextlib.redirect_stdout(stdout),contextlib.redirect_stderr(stderr):
                rc = APP.main(['compose','--project',str(p),'--project-sha256',G.digest(project),
                               '--requests',str(r),'--requests-sha256',G.digest(bundle),'--output',str(out)])
            self.assertEqual(rc,2,stderr.getvalue())
            self.assertEqual(set(home.iterdir()),{p,r})

    def test_distinct_request_declarations(self):
        base,requests = graph()
        response = DG.extend(base,requests,ROOT)
        self.assertEqual(response['status'],'UNEXECUTED_PRODUCTION_DECLARATIONS')
        self.assertFalse(response['media_authorized'] or response['release_authorized'])
        project = response['project']
        current = project['stages'][len(base['stages']):]
        self.assertEqual(len(current),3)
        self.assertEqual([s['makes'][0]['kind'] for s in current],list(A.KINDS))
        self.assertEqual(len({s['makes'][0]['path'] for s in current}),3)
        source = base['stages'][-1]
        for s in current:
            o, = s['makes']
            self.assertEqual(RUN.coordinator_mode(s),A.MODE)
            self.assertEqual(RUN.coordinator_execution(A.MODE),'in-process-metadata')
            self.assertIn(A.MODE,RUN.CODE_GUARD_MODES)
            self.assertFalse(RUN.media_stage(s) or s.get('guard_inputs'))
            self.assertEqual(s['needs'],[source['id']])
            self.assertEqual(s['inputs'],[source['makes'][0]['id']])
            self.assertEqual(o['request_role'],ROLE)
            self.assertTrue(A.validate_inputs(s,project['stages'],s['inputs'],ROOT))
            A._policy(o['kind'])

    def test_bound_order_for_each_request(self):
        from studio import provider_stage_requests as PS,production_contract as PC
        base,requests=graph()
        project=DG.extend(base,requests,ROOT)['project']
        req=PC.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='native-generated')
        g=PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)
        names=['design-tool-'+k for k in A.KINDS]
        scope={ROLE:['request'],**{name:[q['id']] for name,q in zip(names,requests)}}
        self.assertEqual(list(PS.attestation_faults(req,scope,g,ROOT)),[])
        for name in names:
            self.assertEqual(req[name].per_request,(ROLE,))
            self.assertEqual(req[name].workers,(A.WORKER,))
            self.assertEqual(PC.expected_coordinator(name),A.MODE)
            bad=deepcopy(scope)
            bad[name].clear()
            self.assertTrue(list(PS.attestation_faults(req,bad,g,ROOT)))
            other='component-tool-'+name.removeprefix('design-tool-')
            bad[other]=scope[name]
            self.assertTrue(list(PS.attestation_faults(req,bad,g,ROOT)))
        many=PC.requirements('typed-text','wordless',['second','first'],[24],character_mode='native-generated')
        for name in names:
            self.assertEqual(many[name].per_request,('design-provider-request@first','design-provider-request@second'))
        for lane in ('art','environment'):
            for kind in A.KINDS:
                self.assertEqual(many[lane+'-'+kind].per_request,(lane+'-provider-request',))
        with self.assertRaises(ValueError):
            A._distinct(dict(by='One Name',key_id='aa',event='a'),dict(by='one-name',key_id='bb',event='b'))

    def test_wrong_request(self):
        base,requests = graph()
        for role in ('design-provider-request@other','component-provider-request@actor',
                     'environment-provider-request','art-provider-request'):
            wrong = deepcopy(requests[0])
            wrong['params']['request_role'] = role
            with self.subTest(role=role):
                with self.assertRaises(ValueError):
                    DG.extend(base,[wrong],ROOT)
                self.refuse(base,[wrong])
        extra = deepcopy(requests[0])
        extra['params']['output_id'] = extra['id'] = 'extra'
        with self.assertRaisesRegex(ValueError,'duplicate provider attestation'):
            DG.extend(base,[requests[0],extra],ROOT)
        self.refuse(base,[dict(requests[0],inputs=[])])
        with self.assertRaises(ValueError):
            A.proposal(base['stages'][-1],'provider-billing-record')
        with self.assertRaises(ValueError):
            A.dg_declaration(A.MODE,'foreign',dict(requests[0]['params'],observation={}))

    def test_missing_or_stale(self):
        body,request,role,pre,source = facts()
        def check(b,now=NOW):
            A._check(b,request,role,pre,source,now)
        check(body)
        check(body,NOW+G.MAX_AGE_NS)
        self.assertEqual(A.conditional_item(body,request,role,pre,source,NOW),
                         dict(artifact=request,gate=A.ISSUE,rule_version=A.ISSUE_RULES,request_sha256=G.digest(body)))
        with self.assertRaises(ValueError):
            A._check(body,request,role,dict(pre,expires_ns=NOW+1),source,NOW)
        for t in (NOW-1,NOW+G.MAX_AGE_NS+1):
            with self.assertRaises(ValueError):
                check(body,t)
        for delta in (dict(request_role='component-provider-request@actor'),dict(issued_ns=NOW-100),
                      dict(expires_ns=NOW+1),dict(source_event='changed'),
                      dict(scope_sha256=G.digest('changed')),dict(request=dict(request,version=True)),
                      dict(source_scope_sha256=G.digest('other')),dict(attempt_id='attempt-2'),
                      dict(provider='claude-code'),dict(project='other'),dict(extra=True)):
            with self.subTest(delta=delta),self.assertRaises(ValueError):
                check(dict(body,**delta))
        for k in A.KINDS:
            changed = deepcopy(body)
            del changed['observations'][k]
            with self.assertRaises(ValueError):
                check(changed)
        for kind,patch in ((A.AUTH,dict(auth='unknown')),(A.AUTH,dict(evidence_sha256='')),
                           (A.BILLING,dict(overage_disabled=1)),(A.BILLING,dict(credits_disabled=False)),
                           (A.BILLING,dict(max_charge_micro=None)),(A.BILLING,dict(max_charge_micro=1)),
                           (A.QUOTA,dict(availability='cap')),(A.QUOTA,dict(remaining_units=0)),
                           (A.QUOTA,dict(remaining_units=True)),(A.QUOTA,dict(quota_unit='images')),
                           (A.QUOTA,dict(remaining_credits=1)),(A.AUTH,dict(extra='unknown'))):
            changed = deepcopy(body)
            changed['observations'][kind].update(patch)
            with self.subTest(kind=kind,patch=patch),self.assertRaises(ValueError):
                check(changed)

    def test_wrong_signer(self):
        issuer = dict(by='observer',key_id='key-label-a',event='a')
        reviewer = dict(by='reviewer',key_id='key-label-b',event='b')
        A._distinct(issuer,reviewer)
        for k in issuer:
            with self.subTest(k=k),self.assertRaises(ValueError):
                A._distinct(issuer,{**reviewer,k:issuer[k]})
        stamp = G.iso(NOW)[:19]+'Z'
        self.assertEqual(A._signed_time(dict(issuer,time=stamp)),stamp)
        for t in (None,stamp[:-1],stamp+'Z','2027-02-31T00:00:00Z'):
            with self.assertRaises(ValueError):
                A._signed_time(dict(issuer,time=t))
        # Refusal occurs before any signer or trust access.
        absent = SimpleNamespace(verdict=lambda *args:None)
        with self.assertRaisesRegex(ValueError,'missing current independent reviewer signature'):
            A._issued(absent,pin('request','provider-request'),ROLE,{})

    def test_mixed_observations(self):
        body,request,role,pre,source = facts()
        A._check(body,request,role,pre,source,NOW)
        # Pure projections only. No signature or manifest is supplied.
        docs = [A._record(A.declaration(k,role,k),body,dict(event='unsigned-synthetic')) for k in A.KINDS]
        fields = A._observations(request,docs[::-1],NOW,1000)
        self.assertEqual(fields,dict(auth='verified-subscription',billing='subscription-no-additional-charge',
                                     overage_disabled=True,credits_disabled=True,max_charge_micro=0,
                                     quota_unit='requests',availability='available',remaining_units=1,
                                     remaining_credits=0))
        for patch in (dict(issuance_event='other'),dict(issuance_sha256=G.digest('changed')),
                      dict(request=dict(request,version=2)),dict(scope_sha256=G.digest('changed')),
                      dict(request_role='design-provider-request@other'),dict(kind=A.AUTH)):
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                A._observations(request,[*docs[:2],dict(docs[2],**patch)],NOW,1000)
        with self.assertRaises(ValueError):
            A._observations(request,docs[:2],NOW,1000)
        with self.assertRaises(ValueError):
            A._observations(request,docs,NOW+G.MAX_AGE_NS+1,1000)

    def test_wrong_receipt(self):
        base,requests = graph()
        st = DG.extend(base,requests[:1],ROOT)['project']['stages'][-1]
        o, = st['makes']
        inputs = [pin(st['inputs'][0],'provider-request')]
        guards = [pin('src:'+A.WORKER,'code')]
        h = G.digest('metadata')
        files = {o['path']:dict(sha256=h)}
        receipt = A._receipt(o,h,inputs,guards)
        self.assertTrue(A.receipt_matches(st,receipt,files,inputs,guards))
        for patch in (dict(provider_authorized=True),dict(production_release=0),dict(guards=[]),
                      dict(output=dict(o,sha256=G.digest('different'))),dict(mode='foreign')):
            self.assertFalse(A.receipt_matches(st,dict(receipt,**patch),files,inputs,guards))
        self.assertFalse(A.receipt_matches(st,receipt,files,[dict(inputs[0],version=2)],guards))
        self.assertFalse(A.receipt_matches(st,receipt,files,inputs,[]))
        for patch in (dict(diagnostic=True),dict(draft=True),dict(guard_inputs=st['inputs']),
                      dict(run=['{py}',A.WORKER,'other']),dict(makes=st['makes']*2)):
            self.assertFalse(A.receipt_matches(dict(st,**patch),receipt,files,inputs,guards))


if __name__=='__main__':
    unittest.main(verbosity=2)
