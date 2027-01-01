"""Inert metadata only. No signed inputs, trust, runtime, enrollment or workers.

The CLI exercises project composition (temporary JSON only). The lifecycle
values below are unsigned shape checks, never inputs to a live verifier.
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
from finish import art_execution as AE
from regress import provider_start_requests as F, provider_request_stage as R, inert_receipt_inputs as C
from studio import art_executor_runtime as RT, art_terminal_verifier as V, studio_app as APP
from studio import provider_terminal_stage as T, provider_stage_requests as PS
from studio import provider_readiness_stage as RD, provider_position as PP, provider_preflight_stage as PF
from studio import provider_request_stage as PR, provider_attestation as PA

RUN,PC,DG,G = R.RUN,R.PC,R.DG,T.G


def graph(project):
    return PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)


def _request(project,bound,lane,kind):
    by = graph(project)[0]
    return T.proposal(*(by[bound[lane.replace('provider-request',k,1)][0]]
                        for k in ('authorization','started')),kind)


def fixture(lane=R.ROLE):
    project,req,bound = F.fixture(lane)
    for key,kind in zip(T.roles(lane),T.KINDS):
        q = _request(project,bound,lane,kind)
        project = DG.extend(project,[q],ROOT)['project']
        bound[key] = [q['id']]
    return project,req,bound


def two_requests():
    """Two distinct environment jobs sharing one set of original tool declarations.

    Only the outer declarations are exercised. There are no real inputs, job
    bodies, dispatches, production sign-offs or environment assets.
    """
    lane = 'environment-provider-request'
    p = PR.profile(lane)
    doc = dict(name='metadata',fps=[24,48,60],stages=[])
    req = PC.requirements('typed-text','wordless',['actor'],doc['fps'],character_mode='native-generated')
    bound = {}

    def source(i,dept,kind):
        f = 'absent-'+i
        s = dict(id=i,kind=kind,department=dept,files=[f],
                 assets={f:{'sha256':G.digest(i),'is':'absent declaration only'}})
        doc['stages'].append(s)
        return RUN.stage_artifact_ids(s,ROOT)[0]

    def append(key,q):
        nonlocal doc
        doc = DG.extend(doc,[q],ROOT)['project']
        bound.setdefault(key,[]).append(q['id'])
        return doc['stages'][-1]

    roots = ['root-'+str(n) for n in range(5)]
    ids = [source(i,'intake','data') for i in roots]
    for n,key in enumerate(p.tools):
        dept,kind = PR.V.ROLES[key]
        src,sid = 'original-'+str(n),'proof-'+str(n)
        i = source(src,dept,kind)
        doc['stages'].append(dict(id=sid,department=dept,needs=[src],inputs=[i],guard_inputs=[],
                                  makes=[PR.V.declaration(sid,key)],run=['{py}',PR.V.WORKER,PR.V.MODE]))
        bound[key+'-input'],bound[key] = [src],[sid]
    work = 'environment-art-work-orders'
    append(work,dict(id=work,mode=work,needs=roots,inputs=ids,params=dict(output_id=work)))
    for suffix in ('first','second'):
        intent,job = 'intent-'+suffix,'job-'+suffix
        append('environment-art-dispatch-intent',
               dict(id=intent,mode='environment-art-dispatch-intent',needs=[work],inputs=[work],
                    params=dict(output_id=intent,partition=G.digest(suffix))))
        append(p.job,dict(id=job,mode='design-art-jobs',needs=[work,intent,roots[0]],
                          inputs=[work,intent,ids[0]],params=dict(output_id=job,scoped=True)))
        request = append(lane,PR.proposal(lane,req,bound,graph(doc),job_stage=job))
        observations = [append('environment-'+k,PA.proposal(request,k)) for k in PA.KINDS]
        flight = append('environment-preflight',PF.proposal(request,observations))
        budget = append('environment-budget',PP.proposal(request,PP.BUDGET))
        ledger = append('environment-ledger',PP.proposal(request,PP.LEDGER,budget))
        ex,_,ready = [append(key,RD.proposal(request,k)) for key,k in zip(RD.roles(lane),RD.KINDS)]
        auth = append('environment-authorization',AE.proposal(request,[budget,flight,ready,ledger]))
        append('environment-started',RT.proposal(auth,ex))
    return doc,req,bound


def values(kind):
    """An in-memory process description with no real manifest, process or backend."""
    jobs = dict(jobs=[dict(id=G.digest('inert job'),canvas=[16,16])])
    auth,delivery,_ = C.records('metadata',C.pin('jobs','production-cel-job-set'),jobs['jobs'])
    role,rid = 'art-provider-request','request'
    o = T.dg_declaration(T.MODE,T._id(kind,role,rid),
                         dict(kind=kind,request_role=role,request_id=rid))[2][0]
    ar = dict(R.pin('authorization',AE.KIND),sha256=G.digest(auth))
    src = dict(authorised=True,event=auth['source_event'],scope={'project':auth['project']})
    backend = dict(fixture=False,executor_id='inert-description')
    lease = G.digest('unused')
    attempt_id = auth['reservation']['attempt_id']
    common = dict(authorization_sha256=auth['authorization_sha256'],attempt_id=attempt_id,lease_sha256=lease)
    begin = dict(format=RT.BEGIN,reservation_event_sha256=G.digest('reserved'),backend=backend,
                 started_intent_ns=6,deadline_ns=auth['reservation']['deadline_ns'],
                 may_launch=False,provider_invoked=False,**common)
    started = R.pin('start',RT.KIND)
    start = dict(format=RT.START,process_id=1,process_group=1,boot_sha256=G.digest('inert boot'),
                 process_start_ns=7,observed_ns=8,receipt_sha256=started['sha256'],receipt=started,
                 isolation_verified=True,backend_sha256=G.digest(backend),**common)
    attempt = dict(authorization=auth,request_sha256=auth['provider_request_sha256'],
                   reserve_event=begin['reservation_event_sha256'],begin=begin,started=start,
                   terminal=None,uncertain=False)
    parent = started if kind==T.CONTENT else dict(R.pin(T._id(T.CONTENT,role,rid),T.CONTENT),
                                                  sha256=G.digest(delivery))
    terminal = dict(format=V.TERMINAL,backend=backend,lease_sha256=lease,process_sha256=G.digest(start),
                    outcome='completed',observed_ns=9,group_reaped=True,independent_reconciliation=False,
                    delivery_evidence=deepcopy(parent),**V.common(auth))
    prior = G.digest('inert prior')
    body = dict(format=T.ISSUE_RULES,kind=kind,project=auth['project'],request_role=role,request_id=rid,
                authorization=deepcopy(ar),source_event=src['event'],source_scope_sha256=G.digest(src['scope']),
                parent=deepcopy(parent),prior_review_sha256=prior,begin_sha256=G.digest(begin),
                start_sha256=G.digest(start),issued_ns=10,payload=delivery if kind==T.CONTENT else terminal)
    return body,o,auth,jobs,ar,attempt,src,parent,prior,11


class Tests(unittest.TestCase):
    def test_contract(self):
        _,req,_ = F.fixture()
        self.assertIn(T.MODE,RUN.CODE_GUARD_MODES)
        self.assertEqual(RUN.coordinator_execution(T.MODE),'in-process-metadata')
        self.assertIn(T.ISSUE,PC.REVIEWER_FLOOR)
        for name in R.ROLES:
            for key,kind in zip(T.roles(name),T.KINDS):
                T._policy(kind)
                self.assertTrue(T.matches(key))
                self.assertEqual(PC.expected_coordinator(key),T.MODE)
                self.assertEqual(req[key].kinds,((kind,1),))
                self.assertEqual(req[key].workers,(T.WORKER,))
                self.assertEqual(req[key].any_ancestors,(name.replace('provider-request','started'),))
                self.assertFalse(req[key].guard_direct)
        for bad in ('design-terminal','component-terminal-content@','art-terminal@actor','other-terminal'):
            self.assertFalse(T.matches(bad))

    def test_compose(self):
        for lane in R.ROLES[:2]:
            p,req,bound = F.fixture(lane)
            for key,kind in zip(T.roles(lane),T.KINDS):
                def offer(manifest):
                    item, = PS.enrich(p,dict(bindings=bound),req,graph(p),[dict(role=key)],home=ROOT,
                                      manifest=manifest)
                    return item
                held = offer(object())
                self.assertEqual(held['status'],'EXACT_DECLARATION_HELD')
                self.assertFalse(held.get('proposals') or held['proposal'])
                item = offer(None)
                self.assertEqual(item['status'],'DECLARATION_SET_READY_NOT_APPROVED')
                self.assertFalse(item['execution_authorized'] or item['provider_authorized']
                                 or item['media_authorized'] or item['production_release'])
                self.assertEqual(item['proposals'],[_request(p,bound,lane,kind)])
                with tempfile.TemporaryDirectory() as folder:
                    path,r,out = [Path(folder).resolve()/(k+'.json') for k in ('project','requests','next')]
                    bundle = dict(format=DG.RULES,requests=item['proposals'])
                    path.write_bytes(PC.canon(p))
                    r.write_bytes(PC.canon(bundle))
                    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
                        rc = APP.main(['compose','--project',str(path),'--project-sha256',PC.digest(p),
                                       '--requests',str(r),'--requests-sha256',PC.digest(bundle),'--output',str(out)])
                    self.assertEqual(rc,0,err.getvalue())
                    p = json.loads(out.read_text())
                st = p['stages'][-1]
                self.assertEqual(st['guard_inputs'],bound[lane.replace('provider-request','started')])
                self.assertFalse(RUN.media_stage(st))
                self.assertEqual(RUN.coordinator_mode(st),T.MODE)
                self.assertTrue(T.validate_inputs(st,p['stages'],st['inputs'],ROOT))
                self.assertTrue(list(T.faults(req,bound,graph(p),ROOT)))
                bound[key] = [st['id']]
                self.assertFalse(list(T.faults(req,bound,graph(p),ROOT)))

    def test_each_request_has_its_own_start(self):
        p,req,bound = two_requests()
        for key in T.roles('environment-provider-request'):
            item, = PS.enrich(p,dict(bindings=bound),req,graph(p),[dict(role=key)],home=ROOT)
            batch = item['proposals']
            self.assertEqual(len(batch),2)
            p = DG.extend(p,batch,ROOT)['project']
            bound[key] = item['binding_stage_ids']
            self.assertFalse(list(T.faults(req,bound,graph(p),ROOT)))
            first,second = p['stages'][-2:]
            self.assertEqual([first['guard_inputs'][0],second['guard_inputs'][0]],bound['environment-started'])
            self.assertTrue(list(T.faults(req,dict(bound,**{key:bound[key][::-1]}),graph(p),ROOT)))
            bad = deepcopy(p)
            altered = bad['stages'][-2]
            altered['guard_inputs'] = second['guard_inputs']
            altered['needs'][-1] = second['needs'][-1]
            with self.assertRaises(ValueError):
                T.validate_inputs(altered,bad['stages'],altered['inputs'],ROOT)

    def test_wrong_inputs(self):
        p,req,bound = fixture()
        for change in ('omit','swap','relabel','draft','foreign','guard','mixed','duplicate','worker','retry'):
            bad = deepcopy(p)
            content,terminal = bad['stages'][-2:]
            if change=='omit':content['needs'].pop()
            if change=='swap':terminal['inputs'].reverse()
            if change=='relabel':terminal['makes'][0]['request_role']='art-provider-request'
            if change=='draft':content['diagnostic']=True
            if change=='foreign':terminal['makes'][0]['request_id']='foreign'
            if change=='guard':content['guard_inputs']=[]
            if change=='mixed':
                content['inputs'][1],content['guard_inputs'][0] = content['guard_inputs'][0],content['inputs'][1]
            if change=='duplicate':bad['stages'].append(dict(content,id='foreign'))
            if change=='worker':terminal['run'][1]='other.py'
            if change=='retry':terminal['retries']=1
            with self.subTest(change=change),self.assertRaises(ValueError):
                T.validate_inputs(terminal,bad['stages'],terminal['inputs'],ROOT)
        q = _request(p,bound,R.ROLE,T.CONTENT)
        with self.assertRaises(ValueError):
            T.dg_declaration(T.MODE,q['id'],dict(q['params'],approved=True))
        with self.assertRaises(ValueError):
            T._issued(None,p,p['stages'][-1])

    def test_wrong_receipt(self):
        p,_,_ = fixture()
        for st in p['stages'][-2:]:
            o, = st['makes']
            other = PR.profile(R.ROLE).kind if o['kind']==T.CONTENT else T.CONTENT
            inputs = [R.pin(i,k) for i,k in zip(st['inputs'],(AE.KIND,other))]
            guards = [R.pin('src:'+T.WORKER,'code'),R.pin(st['guard_inputs'][0],RT.KIND)]
            h = G.digest('inert')
            files = {o['path']:dict(sha256=h)}
            def matches(ins,gs):
                proof = T._receipt(o,h,G.digest('issuance'),ins,gs)
                return T.receipt_matches(st,proof,files,ins[::-1],gs)
            self.assertTrue(matches(inputs,guards))
            self.assertFalse(matches(inputs,guards[:1]))
            self.assertFalse(matches(inputs,guards[1:]))
            self.assertFalse(matches(inputs,guards+[R.pin('other',RT.KIND)]))
            self.assertFalse(matches(inputs,[guards[0],R.pin('other',RT.KIND)]))
            self.assertFalse(matches(inputs[::-1],guards))

    def test_wrong_delivery(self):
        args = values(T.CONTENT)
        self.assertEqual(T.conditional_item(*args)['request_sha256'],G.digest(args[0]))
        self.assertEqual(T._check(*args),args[0]['payload'])
        for change in ('source','attempt','start','auth','parent','uncertain','missing','draft','role',
                       'prior','future','job','duplicate','canvas','size','status','hash','extra'):
            case = deepcopy(args)
            d,a = case[0],case[5]
            t = d['payload']
            first = t['files'][0]
            if change=='source':d['source_event']='foreign'
            if change=='attempt':t['attempt_id']='foreign'
            if change=='start':d['start_sha256']=G.digest('different process')
            if change=='auth':d['authorization']['version']+=1
            if change=='parent':d['parent']['fp']=G.digest('changed')
            if change=='uncertain':a['uncertain']=True
            if change=='missing':a['started']=None
            if change=='draft':
                a['begin']['backend']['fixture']=True
                d['begin_sha256']=G.digest(a['begin'])
            if change=='role':d['request_role']=R.ROLE
            if change=='prior':d['prior_review_sha256']=G.digest('different')
            if change=='future':d['issued_ns']=12
            if change=='job':first['job']=G.digest('foreign')
            if change=='duplicate':t['files'].append(first)
            if change=='canvas':first['canvas']=[1,1]
            if change=='size':first['bytes']=True
            if change=='status':t['status']='failed'
            if change=='hash':first['sha256']='invalid'
            if change=='extra':t['approved']=True
            with self.subTest(change=change),self.assertRaises(ValueError):
                T._check(*case)

    def test_wrong_terminal(self):
        args = values(T.TERMINAL)
        self.assertEqual(T._check(*args),args[0]['payload'])
        for change in ('backend','lease','process','unreaped','unknown','failed','delivery','past','future',
                       'extra','foreign','superseded'):
            case = deepcopy(args)
            t = case[0]['payload']
            if change=='backend':t['backend']=dict(t['backend'],executor_id='other')
            if change=='lease':t['lease_sha256']=G.digest('different')
            if change=='process':t['process_sha256']=G.digest('wrong process')
            if change=='unreaped':t['group_reaped']=False
            if change=='unknown':t['outcome']='unknown'
            if change=='failed':t['outcome']='failed'
            if change=='delivery':t['delivery_evidence']['version']+=1
            if change=='past':t['observed_ns']=7
            if change=='future':t['observed_ns']=11
            if change=='extra':t['approved']=True
            if change=='foreign':t['authorization_sha256']=G.digest('other')
            if change=='superseded':
                case[5]['terminal'] = dict(format=RT.TERMINAL,authorization_sha256=t['authorization_sha256'],
                            attempt_id=t['attempt_id'],lease_sha256=t['lease_sha256'],
                            backend_sha256=G.digest(t['backend']),process_sha256=t['process_sha256'],
                            outcome='completed',observed_ns=t['observed_ns'],receipt_sha256=G.digest('different'),
                            receipt=None,group_reaped=True,independent_reconciliation=False)
            with self.subTest(change=change),self.assertRaises(ValueError):
                T._check(*case)


if __name__=='__main__':
    unittest.main()
