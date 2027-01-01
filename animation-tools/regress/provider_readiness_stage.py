"""Only synthetic JSON and structural checks, using the ordinary compose entry.

No approvals, signer, trust files, enrolled backend, actual tools, measurement,
transport, workers, provider calls or journal access are used.
"""
import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from regress import provider_attestation as A
from studio import provider_readiness_stage as RD, provider_stage_requests as PS
from studio import provider_request_stage as PRQ, production_contract as PC
from studio import department_graph as DG, run as RUN, studio_app as APP

G,NOW = RD.G,A.NOW


def profile():
    return PC.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='native-generated')


def base(lane):
    initial,q = A.R.fixture(lane)
    project = DG.extend(initial,[q],ROOT)['project']
    p = PRQ.profile(lane)
    bound = {lane:[q['id']],p.job:['job']}
    for n,key in enumerate(p.tools):
        bound[key] = ['proof-'+str(n)]
        bound[key+'-input'] = ['original-'+str(n)]
    return project,bound


def synthetic(kind):
    _,request,role,pre,source = A.facts()
    source['authorised'] = True
    pre.update(adapter='synthetic-adapter',project='synthetic')
    q = pre['request']
    q['scope'].update(executable_sha256=G.digest('exe'),command_sha256=G.digest('command'))
    request['sha256'] = G.digest(q)
    def name(k):
        return RD._id(role,request['id'],k)
    o = RD.declaration(name(kind),role,request['id'],kind)
    prior = G.digest('independent review')
    previous = RD.PARENTS[kind][-1]
    parent = A.pin(name(previous),previous)
    expires = NOW+G.MAX_AGE_NS
    if kind==RD.EXECUTOR:
        prior,parent = None,request
        payload = dict(format='art-isolated-transport-attestation-2',adapter=pre['adapter'],
                       executor_id='inert',code_sha256=G.digest('backend'),
                       executable_sha256=q['scope']['executable_sha256'],
                       command_sha256=q['scope']['command_sha256'],isolation_sha256=G.digest('isolation'),
                       verifier_code_sha256=G.digest('separate verifier'),
                       selected_packager_sha256=G.digest('packager'),selected_verifier_sha256=G.digest('verifier'),
                       supervisor_sha256=G.digest('supervisor'),verification_scope='INDEPENDENT_SEALED_INPUT_AND_OS_ISOLATION')
    elif kind==RD.STUDIO:
        payload = dict(status='ready',measurement_sha256=G.digest('inert observation'))
    else:
        ref = dict(id=parent['id'],kind=previous,sha256=parent['sha256'],fingerprint=parent['fp'],
                   version=parent['version'],draft=False)
        value = dict(format=RD.READY+'-1',project='synthetic',id=o['id'],version=1,
                     scope_sha256=G.digest(q['scope']),status='ready',evidence_refs=[ref],
                     issued_ns=NOW,expires_ns=expires)
        payload = dict(body=value,signer='placeholder',event='placeholder',
                       key_id='unverifiable-marker',signature='not-a-signature')
    body = dict(format=RD.ISSUE_RULES,project='synthetic',kind=kind,request_role=role,
                request=deepcopy(request),parent=deepcopy(parent),prior_review_sha256=prior,
                source_event=source['event'],source_scope_sha256=pre['source_scope_sha256'],
                scope_sha256=G.digest(q['scope']),attempt_id=q['attempt_id'],adapter=pre['adapter'],
                issued_ns=NOW,expires_ns=expires,payload=payload)
    return body,o,pre,source,request,parent,prior,NOW


class Tests(unittest.TestCase):
    def test_contract(self):
        req = profile()
        for role in A.R.ROLES:
            for key,kind in zip(RD.roles(role),RD.KINDS):
                self.assertEqual(req[key].workers,(RD.WORKER,))
                self.assertEqual(req[key].kinds,((kind,1),))
                self.assertEqual(dict(req[key].exact_parent_kinds),{k:1 for k in RD.PARENTS[kind]})
                self.assertEqual(PC.expected_coordinator(key),RD.MODE)
                self.assertTrue(RD.matches(key))
                RD._policy(kind)
        self.assertIn(RD.MODE,RUN.CODE_GUARD_MODES)
        self.assertEqual(RUN.coordinator_execution(RD.MODE),'in-process-metadata')
        for key in ('design-executor','art-executor','component-readiness@','art-readiness@actor'):
            self.assertFalse(RD.matches(key))

    def test_ordinary_batches(self):
        req = profile()
        for lane in A.R.ROLES[:2]:
            project,bound = base(lane)
            req_stage = project['stages'][-1]
            for key,kind in zip(RD.roles(lane),RD.KINDS):
                with self.subTest(key=key),tempfile.TemporaryDirectory() as folder:
                    graph = PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)
                    q = RD.proposal(req_stage,kind)
                    scope = dict(bindings=bound,render_mode=project.get('render_mode'))
                    row = dict(role=key,department=req[key].department)
                    item, = PS.enrich(project,scope,req,graph,[row],home=ROOT)
                    self.assertEqual(item['status'],'DECLARATION_SET_READY_NOT_APPROVED')
                    self.assertEqual(item['proposals'],[q])
                    self.assertFalse(item['execution_authorized'] or item['provider_authorized'])
                    h = Path(folder).resolve()
                    p,r,out = h/'project.json',h/'requests.json',h/'next.json'
                    bundle = dict(format=DG.RULES,requests=[q])
                    p.write_text(PC.canon(project).decode())
                    r.write_text(PC.canon(bundle).decode())
                    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as error:
                        rc = APP.main(['compose','--project',str(p),'--project-sha256',PC.digest(project),
                                       '--requests',str(r),'--requests-sha256',PC.digest(bundle),'--output',str(out)])
                    self.assertEqual(rc,0,error.getvalue())
                    project = json.loads(out.read_text())
                    st = project['stages'][-1]
                    self.assertEqual(RUN.coordinator_mode(st),RD.MODE)
                    self.assertFalse(RUN.media_stage(st) or st['guard_inputs'])
                    self.assertTrue(RD.validate_inputs(st,project['stages'],st['inputs'],ROOT))
                    graph = PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)
                    self.assertTrue(list(RD.faults(req,bound,graph,ROOT)))
                    bound[key] = [st['id']]
                    self.assertFalse(list(RD.faults(req,bound,graph,ROOT)))
                    self.assertTrue(list(RD.faults(req,dict(bound,**{key:bound[key]*2}),graph,ROOT)))
                    self.assertTrue(list(RD.faults(req,dict(bound,**{lane:[]}),graph,ROOT)))

    def test_wrong_inputs(self):
        project,bound = base(A.ROLE)
        req = profile()
        request = project['stages'][-1]
        batch = [RD.proposal(request,k) for k in RD.KINDS]
        with self.assertRaises(ValueError):
            DG.extend(project,[batch[2]],ROOT)
        with self.assertRaises(ValueError):
            DG.extend(project,[batch[0],batch[0]],ROOT)
        with self.assertRaises(ValueError):
            RD.dg_declaration(RD.MODE,batch[0]['id'],dict(batch[0]['params'],approved=True))
        for change in ('wrong-family','reordered','wrong-source','guard','missing','extra','draft','forged-output'):
            p = DG.extend(project,batch,ROOT)['project']
            st = p['stages'][-1]
            if change=='wrong-family':
                st['makes'][0]['request_role'] = 'environment-provider-request'
            elif change=='reordered':
                st['inputs'].reverse()
            elif change=='wrong-source':
                p['stages'][-2]['inputs'] = [request['id']]
            elif change=='guard':
                st['guard_inputs'] = [st['inputs'].pop()]
            elif change=='missing':
                st['needs'].pop()
            elif change=='extra':
                st['inputs'].append('extra')
            elif change=='draft':
                p['stages'][-3]['diagnostic'] = True
            else:
                st['makes'][0]['request_id'] = 'unrelated'
            with self.subTest(change=change),self.assertRaises(ValueError):
                RD.validate_inputs(st,p['stages'],st['inputs'],ROOT)
        graph = PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)
        rows = [dict(role=k,department=req[k].department) for k in RD.roles(A.ROLE)]
        offered = RD.enrich(project,{},req,bound,graph,ROOT,rows)
        self.assertEqual([r['status'] for r in offered],
                         ['DECLARATION_SET_READY_NOT_APPROVED','EXACT_DECLARATION_HELD','EXACT_DECLARATION_HELD'])
        for item,kind in zip(offered[1:],RD.KINDS[1:]):
            self.assertEqual(item['blocker'],PS.HOLDS[kind][0])
            self.assertIn(RD.roles(A.ROLE)[0],item['missing'])
        # A fabricated object cannot provide production evidence.
        held = RD.enrich(project,{},req,bound,graph,ROOT,rows,manifest=object())
        self.assertEqual(held[0]['status'],'EXACT_DECLARATION_HELD')
        self.assertFalse(any(r.get('proposals') for r in held))

    def test_wrong_evidence(self):
        for kind in RD.KINDS:
            body,*args = synthetic(kind)
            self.assertEqual(RD._check(body,*args),body['payload'])
            self.assertEqual(RD.conditional_item(body,*args)['artifact'],body['parent'])
            for patch in (dict(project='another'),dict(kind='other'),dict(source_event='changed'),
                          dict(source_scope_sha256=G.digest('foreign')),dict(scope_sha256=G.digest('stale')),
                          dict(adapter='other'),dict(request_role='component-provider-request@actor'),
                          dict(attempt_id='other'),dict(issued_ns=NOW-100),dict(expires_ns=NOW+1),
                          dict(parent=dict(body['parent'],version=True)),dict(request=dict(body['request'],version=2)),
                          dict(prior_review_sha256=G.digest('swapped')),dict(extra=True)):
                with self.subTest(kind=kind,patch=patch),self.assertRaises(ValueError):
                    RD._check(dict(body,**patch),*args)
            with self.assertRaises(ValueError):
                RD._check(body,*args[:-1],NOW+G.MAX_AGE_NS+1)
        body,*args = synthetic(RD.STUDIO)
        for change in (dict(status='blocked'),dict(measurement_sha256='')):
            with self.assertRaises(ValueError):
                RD._check(dict(body,payload=dict(body['payload'],**change)),*args)
        body,*args = synthetic(RD.READY)
        doc = body['payload']['body']
        ref, = doc['evidence_refs']
        with self.assertRaises(ValueError):
            RD._check(dict(body,payload=dict(body['payload'],signature='')),*args)
        for patch in (dict(status='not-ready'),dict(id='other'),dict(evidence_refs=[]),
                      dict(evidence_refs=[ref,ref]),dict(evidence_refs=[dict(ref,draft=True)]),
                      dict(evidence_refs=[dict(ref,version=2)]),dict(scope_sha256=G.digest('different'))):
            payload = dict(body['payload'],body=dict(doc,**patch))
            with self.assertRaises(ValueError):
                RD._check(dict(body,payload=payload),*args)

    def test_wrong_isolation(self):
        body,o,pre,*_ = synthetic(RD.EXECUTOR)
        value = body['payload']
        ref = dict(id=o['id'],kind=RD.EXECUTOR,version=1,sha256=G.digest(value),
                   fingerprint=G.digest('fixture'),draft=False)
        pins = {k:value[k] for k in ('selected_packager_sha256','selected_verifier_sha256','supervisor_sha256')}
        b = {k:value[k] for k in ('adapter','executor_id','code_sha256','executable_sha256',
                                    'command_sha256','isolation_sha256')}
        b.update(format='art-executor-backend-1',fixture=False,attestation=ref)
        # Structural comparison only, no registry assignment or runtime calls.
        RD._isolation(value,b,pre,pins,o['id'])
        for patch in (dict(fixture=True),dict(attestation=dict(ref,draft=True)),
                      dict(command_sha256=G.digest('swapped')),dict(isolation_sha256=''),
                      dict(attestation=dict(ref,id='other')),dict(adapter='wrong')):
            with self.assertRaises(ValueError):
                RD._isolation(value,dict(b,**patch),pre,pins,o['id'])
        for patch in (dict(verifier_code_sha256=b['code_sha256']),dict(verification_scope='unknown'),
                      dict(selected_verifier_sha256=G.digest('changed')),dict(extra=True)):
            changed = dict(value,**patch)
            enrolled = dict(b,attestation=dict(ref,sha256=G.digest(changed)))
            with self.assertRaises(ValueError):
                RD._isolation(changed,enrolled,pre,pins,o['id'])

    def test_wrong_receipt(self):
        p,_ = base(A.ROLE)
        graph = DG.extend(p,[RD.proposal(p['stages'][-1],k) for k in RD.KINDS],ROOT)['project']
        for st in graph['stages'][-3:]:
            o, = st['makes']
            inputs = [A.pin(i,k) for i,k in zip(st['inputs'],RD.PARENTS[o['kind']])]
            guards = [A.pin('src:'+RD.WORKER,'code')]
            files = {o['path']:dict(sha256=G.digest('record'))}
            proof = RD._receipt(o,G.digest('record'),G.digest('issuer'),inputs,guards)
            self.assertTrue(RD.receipt_matches(st,proof,files,inputs[::-1],guards))
            self.assertFalse(RD.receipt_matches(st,proof,files,inputs,[]))
            self.assertFalse(RD.receipt_matches(st,proof,files,inputs[:-1],guards))
            for patch in (dict(issuance_sha256=''),dict(provider_authorized=True),dict(guards=[])):
                self.assertFalse(RD.receipt_matches(st,dict(proof,**patch),files,inputs,guards))


if __name__=='__main__':
    unittest.main()
