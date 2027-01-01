"""Inert preflight declarations, terms and refusal cases.

Only temporary JSON and synthetic in-memory labels. No signatures, accounts,
trust lookups, live manifests, execution, media, journal writes or reservation.
"""
import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import provider_attestation as R, provider_quote_input as QF
from studio import production_contract as PC, provider_preflight_stage as T
from studio import provider_stage_requests as PR, receipt_binding as RB

DG,RUN,G,PA = R.DG,R.RUN,R.G,R.A
DESIGN = 'design-preflight@actor'


def fixture(key=DESIGN):
    role = T.request_role(key)
    profile = T.PS.profile(role)
    base,q = R.R.fixture(role)
    req = PC.requirements('typed-text','wordless',['actor'],base['fps'],character_mode='native-generated')
    request = DG.extend(base,[q],ROOT)['project']
    src = request['stages'][-1]
    obs = [PA.proposal(src,k) for k in PA.KINDS]
    project = DG.extend(request,obs,ROOT)['project']
    bound = {role:[q['id']],profile.job:['job']}
    for n,tool in enumerate(profile.tools):
        bound[tool],bound[tool+'-input'] = ['proof-'+str(n)],['original-'+str(n)]
    for kind,o in zip(PA.KINDS,obs):
        bound[key.split('-')[0]+'-tool-'+kind] = [o['id']]
    return project,T.proposal(src,project['stages'][-3:]),req,bound


def graph(project):
    return PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)


class Tests(unittest.TestCase):
    def test_declarations(self):
        T._policy()
        self.assertIn(T.ISSUE,PC.REVIEWER_FLOOR)
        self.assertIn(T.MODE,RUN.CODE_GUARD_MODES)
        self.assertEqual(RUN.coordinator_execution(T.MODE),'in-process-metadata')
        req = PC.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='native-generated')
        for key in (DESIGN,'component-preflight@actor','art-preflight','environment-preflight'):
            rule = req[key]
            self.assertEqual(rule.workers,(T.WORKER,))
            self.assertEqual(rule.per_request,(T.request_role(key),))
            self.assertEqual(PC.expected_coordinator(key),T.MODE)
            self.assertEqual(dict(rule.exact_parent_kinds),dict.fromkeys(T.KINDS,1))

    def test_ordinary_setup(self):
        for key in (DESIGN,'component-preflight@actor'):
            project,q,req,bound = fixture(key)
            scope = dict(bindings=bound)
            row = dict(role=key,department=req[key].department)
            item, = PR.enrich(project,scope,req,graph(project),[row],home=ROOT)
            self.assertEqual(item['status'],'DECLARATION_SET_READY_NOT_APPROVED')
            self.assertEqual(item['proposals'],[q])
            self.assertEqual(item['binding_stage_ids'],[q['id']])
            self.assertFalse(item['provider_authorized'] or item['execution_authorized']
                             or item['media_authorized'] or item['production_release'])
            with self.subTest(key=key),tempfile.TemporaryDirectory() as folder:
                p,r,out = (Path(folder).resolve()/(name+'.json') for name in ('project','requests','next'))
                bundle = dict(format=DG.RULES,requests=item['proposals'])
                p.write_bytes(G.canon(project))
                r.write_bytes(G.canon(bundle))
                with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
                    rc = R.APP.main(['compose','--project',str(p),'--project-sha256',G.digest(project),
                                     '--requests',str(r),'--requests-sha256',G.digest(bundle),'--output',str(out)])
                self.assertEqual(rc,0,err.getvalue())
                proposed = json.loads(out.read_text())
            st = proposed['stages'][-1]
            self.assertEqual(RUN.coordinator_mode(st),T.MODE)
            self.assertFalse(RUN.media_stage(st))
            self.assertTrue(T.validate_inputs(st,proposed['stages'],q['inputs'],ROOT))
            current = graph(proposed)
            self.assertTrue(list(T.faults(req,bound,current,ROOT)))
            bound[key] = item['binding_stage_ids']
            self.assertFalse(list(T.faults(req,bound,current,ROOT)))
            for bad in ([],bound[key]*2,['request']):
                self.assertTrue(list(T.faults(req,{**bound,key:bad},current,ROOT)))

    def test_reject_wrong_request(self):
        project,q,req,bound = fixture()
        for patch in (dict(inputs=q['inputs'][:-1]),dict(inputs=q['inputs'][::-1]),
                      dict(needs=q['needs'][::-1]),dict(inputs=[q['inputs'][0]]*4),
                      dict(params=dict(q['params'],request_role='design-provider-request@other')),
                      dict(params=dict(q['params'],approved=True))):
            bad = dict(q,**patch)
            with self.subTest(patch=patch),self.assertRaises(ValueError):
                DG.extend(project,[bad],ROOT)
            R.Tests.refuse(self,project,[bad])
        doc = DG.extend(project,[q],ROOT)['project']
        st = doc['stages'][-1]
        bound[DESIGN] = [q['id']]
        for k in PA.KINDS:
            bad = {**bound,'design-tool-'+k:[]}
            self.assertTrue(list(T.faults(req,bad,graph(doc),ROOT)))
        with self.assertRaises(ValueError):
            T.validate_inputs(st,doc['stages'],q['inputs'][::-1],ROOT)
        with self.assertRaises(ValueError):
            T.validate_inputs(dict(st,guard_inputs=q['inputs'][-1:]),doc['stages'],q['inputs'],ROOT)

    def test_reject_terms(self):
        data,pre,_,_ = QF.fixture()
        early,late,quote,obs = QF.current()
        body = late['body']
        refs = body['evidence_refs']
        facts = {k:body[k] for k in ('auth','billing','overage_disabled','credits_disabled','max_charge_micro',
                                     'availability','quota_unit','remaining_units','remaining_credits')}
        def check(b,observed=QF.NOW):
            T._terms(b,body['id'],pre,facts,refs,observed,QF.NOW)
        check(body)
        QF.Q._match(early,late,quote,obs,QF.NOW)
        for delta in (dict(max_charge_micro=2),dict(max_charge_micro=4),dict(remaining_credits=True),
                      dict(remaining_units=3),dict(auth='unknown'),dict(overage_disabled=1),
                      dict(provider='other'),dict(scope_sha256=G.digest('other')),dict(project='foreign'),
                      dict(issued_ns=QF.NOW-1),dict(expires_ns=QF.NOW+1),dict(version=True),
                      dict(id='other'),dict(extra=True),dict(evidence_refs=refs[:-1]),
                      dict(evidence_refs=early['body']['evidence_refs']),
                      dict(evidence_refs=[*refs[:2],dict(refs[2],version=2)]),
                      dict(evidence_refs=[*refs[:2],dict(refs[2],draft=True)])):
            with self.subTest(delta=delta),self.assertRaises(ValueError):
                check(dict(body,**delta))
        with self.assertRaises(ValueError):
            check(body,pre['issued_ns']-1)
        for delta in (dict(max_charge_micro=4),dict(remaining_units=3),dict(credits_disabled=True)):
            with self.assertRaises(ValueError):
                QF.Q._match(early,dict(late,body=dict(body,**delta)),quote,obs,QF.NOW)
        reviews = [dict(obs,event='review-'+k) for k in PA.KINDS]
        T._independent(late,data['source'],quote,obs,reviews)
        for v in (data['source'],quote,obs):
            for patch in (dict(signer=v['by']),dict(key_id=v['key_id']),dict(event=v['event'])):
                with self.assertRaises(ValueError):
                    T._independent(dict(late,**patch),data['source'],quote,obs,reviews)
        with self.assertRaises(ValueError):
            T._independent(late,data['source'],quote,obs,reviews[:2])
        reviews[0]['time'] = QF.E._stamp(QF.NOW+10**9)
        with self.assertRaises(ValueError):
            T._independent(late,data['source'],quote,obs,reviews)

    def test_reject_unsigned(self):
        project,q,req,bound = fixture()
        st = DG.extend(project,[q],ROOT)['project']['stages'][-1]
        record = R.pin('request','provider-request')
        m = SimpleNamespace(d=dict(artifacts={'request':record}),verdict=lambda *args:None)
        with self.assertRaisesRegex(ValueError,'missing current independent reviewer signature'):
            T._issued(m,project,st)
        item, = PR.enrich(project,dict(bindings=bound),req,graph(project),[dict(role=DESIGN)],
                          manifest=m,home=ROOT)
        self.assertEqual(item['status'],'EXACT_DECLARATION_HELD')
        self.assertFalse(item.get('proposals') or item.get('proposal') or item['provider_authorized'])
        with self.assertRaises(ValueError):
            T._snapshot(m,ROOT,project,st['inputs'],[],st['makes'][0],published=False)

    def test_reject_receipt(self):
        project,q,_,_ = fixture()
        st = DG.extend(project,[q],ROOT)['project']['stages'][-1]
        o, = st['makes']
        inputs = [R.pin(i,k) for i,k in zip(st['inputs'],T.KINDS)]
        guards = [R.pin('src:'+T.WORKER,'code')]
        h = G.digest('inert')
        files = {o['path']:dict(sha256=h)}
        receipt = T._receipt(o,h,inputs,guards)
        stored = sorted(inputs,key=lambda x:x['id'])
        self.assertTrue(RB.floor(st,receipt,files,stored,guards))
        self.assertTrue(T.receipt_matches(st,receipt,files,stored,guards))
        for patch in (dict(provider_authorized=True),dict(production_release=0),dict(guards=[]),
                      dict(selected=inputs[::-1]),dict(output=dict(o,sha256=G.digest('changed')))):
            self.assertFalse(T.receipt_matches(st,dict(receipt,**patch),files,stored,guards))
        for pins in (inputs[:-1],inputs*2,[dict(inputs[0],version=2),*inputs[1:]]):
            self.assertFalse(T.receipt_matches(st,receipt,files,pins,guards))
        self.assertFalse(T.receipt_matches(st,receipt,files,inputs,[]))
        for patch in (dict(diagnostic=True),dict(draft=True),dict(guard_inputs=st['inputs']),
                      dict(run=['{py}',T.WORKER,'other']),dict(makes=[])):
            self.assertFalse(T.receipt_matches(dict(st,**patch),receipt,files,stored,guards))


if __name__=='__main__':
    unittest.main(verbosity=2)
