"""Unsigned synthetic structures and temporary JSON through real compose.

No approval, private evidence, provider, signatures, live journal, settlement
or worker invocation. A valid shape grants no authority.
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
from regress import provider_terminal_stage as P
from studio import provider_settlement_stage as S, provider_stage_requests as PS
from studio import studio_app as APP, art_terminal_verifier as AT

RUN,PC,DG,G,R = P.RUN,P.PC,P.DG,S.G,P.R
graph = P.graph


def fixture(lane=R.ROLE):
    p,req,bound = P.fixture(lane)
    by = graph(p)[0]
    auth,terminal = [by[bound[lane.replace('provider-request',label,1)][0]]
                     for label in ('authorization','terminal')]
    requests = [S.proposal(auth,terminal,k) for k in S.KINDS]
    p = DG.extend(p,requests,ROOT)['project']
    for key,q in zip(S.roles(lane),requests):
        bound[key] = [q['id']]
    return p,req,bound


def values(provider='gemini-api'):
    # Test the pure projection against metadata only. No executable,
    # credential, private record, runtime or real authority exists here.
    role,rid = 'art-provider-request','request'
    ids = S._ids(role,rid)
    scope = dict(project='test',provider=provider,operation='generate-image')
    source = dict(authorised=True,event='source',scope={'project':'test'})
    cap = 7 if provider=='gemini-api' else 0
    r = dict(attempt_id='attempt',ordinal=1,reserved_micro=cap,quota_units=1,credit_units=0,deadline_ns=10)
    q = dict(format='provider-request-1',scope=scope,attempt_id='attempt',ordinal=1,timeout_ms=1,
             quote_micro=cap,quota_units=1,credit_units=0)
    a = dict(project='test',reservation=r,source_event='source',provider_request_sha256=G.digest(q),
             scope_sha256=G.digest(scope),adapter='inert',issued_ns=1,
             command_sha256=G.digest('absent command'),executable_sha256=G.digest('absent executable'),
             budget=dict(id='budget',version=1,sha256=G.digest('budget')))
    a['authorization_sha256'] = G.digest(a)
    pins = {k:R.pin(i,k) for k,i in ids.items()}
    terminal = dict(format=AT.TERMINAL,outcome='completed',observed_ns=7,group_reaped=True,
                    delivery_evidence=deepcopy(pins[S.CONTENT]),**AT.common(a))
    for k,x in [(S.REQUEST,q),(S.AUTH,a),(S.TERMINAL,terminal)]:
        pins[k]['sha256'] = G.digest(x)
    obs = dict(format=S.OBSERVATION,provider=provider,provider_receipt_id='inert',
               provider_request_sha256=G.digest(q),attempt_id='attempt',currency='USD',
               charged_micro=4 if cap else 0,charge_basis='provider-ledger' if cap else 'observed-subscription-no-paid',
               observed_ns=8,evidence_sha256=G.digest('absent provider record'))
    pins[S.RECORD]['sha256'] = G.digest(obs)
    event,review = G.digest('inert event'),G.digest('inert review')
    body = dict(format=S.ISSUE_RULES,project='test',request_role=role,source_event=source['event'],
                source_scope_sha256=G.digest(source['scope']),authorization=deepcopy(pins[S.AUTH]),
                request=deepcopy(pins[S.REQUEST]),terminal=deepcopy(pins[S.TERMINAL]),
                terminal_review_sha256=review,reservation_event_sha256=event,issued_ns=9,
                observation=obs,observation_sha256=G.digest(obs))
    return body,role,source,a,q,terminal,pins,event,review,11


def settlement():
    body,_,_,a,_,_,pins,event,_,_ = values()
    bill,charge = S._billing(a,body['observation'],pins[S.RECORD],pins[S.TERMINAL])
    pins[S.SOURCE]['sha256'] = G.digest(bill)
    pins[S.CHARGE]['sha256'] = G.digest(charge)
    proof = S._proof(charge,pins[S.CHARGE])
    identity = {'project':'test','scope_id':'no-real-manifest'}
    row = dict(a['reservation'],**{k:proof[k] for k in ('status','charged_micro','charge_basis','charge_evidence')})
    reserved = dict(format='private-art-reservation-record-1',may_launch=False,provider_invoked=False,
                    mode='live',identity=deepcopy(identity),authorization=deepcopy(a),head=G.digest('head'),
                    attempt=deepcopy(row),event_sha256=event)
    settled = dict(deepcopy(reserved),format='private-art-settlement-record-1',proof=dict(proof,budget_key=AT.budget_key(a)),
                   terminal=dict(receipt_sha256=pins[S.TERMINAL]['sha256']),event_sha256=G.digest('other event'))
    return a,pins,charge,reserved,settled,identity


class Tests(unittest.TestCase):
    def test_contract(self):
        _,req,_ = P.fixture()
        self.assertIn(S.MODE,RUN.CODE_GUARD_MODES)
        self.assertEqual(RUN.coordinator_execution(S.MODE),'in-process-metadata')
        self.assertIn(S.ISSUE,PC.REVIEWER_FLOOR)
        for name in R.ROLES:
            for key,kind in zip(S.roles(name),S.KINDS):
                S._policy(kind)
                self.assertTrue(S.matches(key))
                self.assertEqual(PC.expected_coordinator(key),S.MODE)
                rule = req[key]
                self.assertEqual(rule.kinds,((kind,1),))
                self.assertEqual(rule.workers,(S.WORKER,))
                self.assertEqual(dict(rule.exact_parent_kinds),dict.fromkeys(S.PARENTS[kind],1))
                terminal = name.replace('provider-request','terminal',1)
                self.assertEqual(rule.any_ancestors,(terminal,) if kind==S.RECORD else ())
                self.assertFalse(rule.guard_direct)
        for role in ('art-billing-record@actor','design-charge','unknown-settlement','component-charge@'):
            self.assertFalse(S.matches(role))

    def test_compose(self):
        for lane in R.ROLES[:2]:
            p,req,bound = P.fixture(lane)
            for key,kind in zip(S.roles(lane),S.KINDS):
                def offer(manifest):
                    item, = PS.enrich(p,dict(bindings=bound),req,graph(p),[dict(role=key)],home=ROOT,
                                      manifest=manifest)
                    return item
                held = offer(object())
                self.assertEqual(held['status'],'EXACT_DECLARATION_HELD')
                self.assertFalse(held.get('proposals') or held['proposal'])
                item = offer(None)
                self.assertEqual(item['status'],'DECLARATION_SET_READY_NOT_APPROVED')
                self.assertFalse(any(item[k] for k in ('execution_authorized','media_authorized',
                                                      'provider_authorized','production_release')))
                with tempfile.TemporaryDirectory() as folder:
                    path,r,out = [Path(folder).resolve()/(k+'.json') for k in ('project','requests','next')]
                    bundle = dict(format=DG.RULES,requests=item['proposals'])
                    path.write_text(PC.canon(p).decode(),encoding='utf-8')
                    r.write_text(PC.canon(bundle).decode(),encoding='utf-8')
                    with contextlib.redirect_stdout(io.StringIO()) as log,contextlib.redirect_stderr(io.StringIO()) as err:
                        rc = APP.main(['compose','--project',str(path),'--project-sha256',PC.digest(p),
                                       '--requests',str(r),'--requests-sha256',PC.digest(bundle),'--output',str(out)])
                    self.assertEqual(rc,0,err.getvalue())
                    report = json.loads(log.getvalue())
                    self.assertFalse(report['release_authorized'] or report['media_authorized'])
                    p,_,_ = RUN.load(out,None,expected_project_sha=report['project_sha256'])
                st = p['stages'][-1]
                terminal = lane.replace('provider-request','terminal',1)
                self.assertEqual(st['guard_inputs'],bound[terminal] if kind==S.RECORD else [])
                self.assertFalse(RUN.media_stage(st))
                self.assertEqual(RUN.coordinator_mode(st),S.MODE)
                self.assertTrue(S.validate_inputs(st,p['stages'],st['inputs'],ROOT))
                self.assertTrue(list(S.faults(req,bound,graph(p),ROOT)))
                bound[key] = item['binding_stage_ids']
                self.assertFalse(list(S.faults(req,bound,graph(p),ROOT)))
                self.assertEqual(bound[key],[st['id']])

    def test_two_requests(self):
        p,req,bound = P.two_requests()
        name = 'environment-provider-request'
        for key in (*P.T.roles(name),*S.roles(name)):
            item, = PS.enrich(p,dict(bindings=bound),req,graph(p),[dict(role=key)],home=ROOT)
            self.assertEqual(len(item['proposals']),2)
            p = DG.extend(p,item['proposals'],ROOT)['project']
            bound[key] = item['binding_stage_ids']
            if key not in S.roles(name):
                continue
            self.assertFalse(list(S.faults(req,bound,graph(p),ROOT)))
            self.assertTrue(list(S.faults(req,dict(bound,**{key:bound[key][::-1]}),graph(p),ROOT)))
            bad = deepcopy(p)
            first,second = bad['stages'][-2:]
            if key=='environment-billing-record':
                self.assertEqual([first['guard_inputs'][0],second['guard_inputs'][0]],bound['environment-terminal'])
                first['guard_inputs'] = second['guard_inputs']
            else:
                first['inputs'][-1] = second['inputs'][-1]
            first['needs'][-1] = second['needs'][-1]
            with self.assertRaises(ValueError):
                S.validate_inputs(first,bad['stages'],first['inputs'],ROOT)

    def test_wrong_inputs(self):
        p,_,_ = fixture()
        for fault in ('guard','mix','source','charge','delivery','role','retry','draft','command','duplicate','order'):
            bad = deepcopy(p)
            record,source,charge,settled = bad['stages'][-4:]
            if fault=='guard':record['guard_inputs'] = []
            if fault=='mix':record['guard_inputs'],record['inputs'] = record['inputs'],record['guard_inputs']
            if fault=='source':source['needs'][1] = 'wrong-request'
            if fault=='charge':charge['inputs'].reverse()
            if fault=='delivery':settled['inputs'][-1] = charge['inputs'][1]
            if fault=='role':record['makes'][0]['request_role'] = 'art-provider-request'
            if fault=='retry':settled['retries'] = 1
            if fault=='draft':source['diagnostic'] = True
            if fault=='command':charge['run'][1] = 'missing.py'
            if fault=='duplicate':bad['stages'].append(dict(record,id='extra'))
            if fault=='order':settled['needs'].reverse()
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                S.validate_inputs(settled,bad['stages'],settled['inputs'],ROOT)
        o = p['stages'][-1]['makes'][0]
        with self.assertRaises(ValueError):
            S._intake(None,p,o)
        with self.assertRaises(ValueError):
            S.dg_declaration(S.MODE,o['id'],dict(output_id=o['id'],kind=S.SETTLEMENT,
                             request_role=o['request_role'],request_id=o['request_id'],charged_micro=0))

    def test_wrong_evidence(self):
        for provider in ('gemini-api','codex','claude-code'):
            args = values(provider)
            body,_,_,a,_,_,pins,_,_,_ = args
            obs = S._check(*args)
            item = S.conditional_item(*args)
            self.assertEqual(item,dict(artifact=pins[S.TERMINAL],gate=S.ISSUE,rule_version=S.ISSUE_RULES,
                                       request_sha256=G.digest(body)))
            bill,charge = S._billing(a,obs,pins[S.RECORD],pins[S.TERMINAL])
            self.assertEqual(bill['format'],AT.BILL)
            self.assertEqual(bill['raw_billing'],pins[S.RECORD])
            self.assertEqual(charge['charged_micro'],4 if provider=='gemini-api' else 0)
            self.assertEqual(charge['charged_micro'],bill['charged_micro'])
            with self.assertRaises(ValueError):
                S._billing(a,obs,dict(pins[S.RECORD],sha256=G.digest('changed')),pins[S.TERMINAL])
        for key,x in (('charged_micro',True),('charged_micro',-1),('charged_micro',8),
                      ('charged_micro',1.0),('provider','codex'),('charge_basis','unknown'),
                      ('charge_basis','observed-subscription-no-paid'),('currency','unknown'),
                      ('observed_ns',6),('observed_ns',10),('provider_receipt_id',''),
                      ('evidence_sha256',''),('attempt_id','another'),('provider_request_sha256',G.digest(1)),
                      ('extra','unexpected')):
            args = values()
            body = args[0]
            body['observation'][key] = x
            body['observation_sha256'] = G.digest(body['observation'])
            with self.subTest(key=key,x=x),self.assertRaises(ValueError):
                S.conditional_item(*args)
        for fault in ('missing','role','source','expired','amount','terminal','request','scope','hash','event',
                      'issued','review','wrong-pin','wrong-delivery','wrong-owner','foreign','float-version'):
            args = values()
            body,_,src,a,q,t,pins,_,_,_ = args
            if fault=='missing':del body['terminal']
            if fault=='role':body['request_role'] = 'environment-provider-request'
            if fault=='source':src['event'] = 'revoked'
            if fault=='expired':body['issued_ns'] = 12
            if fault=='amount':body['observation']['charged_micro'] = 3
            if fault=='terminal':t['group_reaped'] = False
            if fault=='request':q['attempt_id'] = 'different'
            if fault=='scope':src['scope']['project'] = 'other'
            if fault=='hash':body['observation_sha256'] = G.digest('different')
            if fault=='event':body['reservation_event_sha256'] = G.digest('another')
            if fault=='issued':body['issued_ns'] = 7
            if fault=='review':body['terminal_review_sha256'] = G.digest('new review')
            if fault=='wrong-pin':body['authorization']['fp'] = G.digest('new fingerprint')
            if fault=='wrong-delivery':pins[S.CONTENT]['version'] = 2
            if fault=='wrong-owner':src['authorised'] = False
            if fault=='foreign':body['request']['id'] = 'other'
            if fault=='float-version':body['terminal']['version'] = 1.0
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                S.conditional_item(*args)

    def test_wrong_settlement(self):
        args = settlement()
        result = S._settlement(*args)
        self.assertEqual(result['format'],AT.SETTLEMENT)
        self.assertEqual(result['charge_evidence'],args[1][S.CHARGE])
        self.assertEqual(result['terminal_evidence'],args[1][S.CONTENT])
        self.assertEqual(result['terminal_event_sha256'],args[4]['event_sha256'])
        for fault in ('mode','head','event','actor','status','charge','reservation','pin','identity','terminal',
                      'basis','proof','budget','attempt','stale','version','draft','delivery','launch','format'):
            args = settlement()
            a,pins,charge,reserved,settled,identity = args
            if fault=='mode':settled['mode'] = 'fixture'
            if fault=='head':reserved['head'] = G.digest('old head')
            if fault=='event':settled['event_sha256'] = reserved['event_sha256']
            if fault=='actor':settled['authorization']['project'] = 'other'
            if fault=='status':settled['attempt']['status'] = 'pending'
            if fault=='charge':settled['attempt']['charged_micro'] = 1
            if fault=='reservation':a['reservation']['reserved_micro'] = 3
            if fault=='pin':settled['proof']['charge_evidence']['fingerprint'] = G.digest('stale')
            if fault=='identity':identity['scope_id'] = 'another'
            if fault=='terminal':settled['terminal']['receipt_sha256'] = G.digest('other')
            if fault=='basis':settled['proof']['charge_basis'] = 'unknown'
            if fault=='proof':settled['proof']['charged_micro'] = 4.0
            if fault=='budget':settled['proof']['budget_key'] = G.digest('another')
            if fault=='attempt':settled['proof']['attempt_id'] = 'different'
            if fault=='stale':charge['charged_micro'] = 5
            if fault=='version':pins[S.CHARGE]['version'] = 2
            if fault=='draft':settled['proof']['charge_evidence']['draft'] = True
            if fault=='delivery':pins[S.CONTENT]['kind'] = S.AUTH
            if fault=='launch':reserved['may_launch'] = True
            if fault=='format':settled['format'] = reserved['format']
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                S._settlement(*args)

    def test_wrong_receipt(self):
        p,_,_ = fixture()
        for st in p['stages'][-4:]:
            o, = st['makes']
            selected = [R.pin(i,k) for i,k in zip(st['inputs'],S.PARENTS[o['kind']])]
            guards = [R.pin('src:'+S.WORKER,'code')]+[R.pin(i,S.TERMINAL) for i in st['guard_inputs']]
            h = G.digest('metadata')
            proof = S._receipt(o,h,G.digest('unsigned'),selected,guards)
            files = {o['path']:dict(sha256=h)}
            self.assertTrue(S.receipt_matches(st,proof,files,selected[::-1],guards))
            self.assertFalse(S.receipt_matches(st,proof,files,selected[1:],guards))
            self.assertFalse(S.receipt_matches(st,proof,files,selected,guards[1:]))
            self.assertFalse(S.receipt_matches(st,proof,files,selected,guards[:-1]))
            self.assertFalse(S.receipt_matches(st,proof,files,selected,guards+guards))
            self.assertFalse(S.receipt_matches(st,proof,{o['path']:dict(sha256=G.digest(2))},selected,guards))
            for field,value in (('issuance_sha256',''),('mode','other'),('may_launch',True),
                                ('provider_authorized',True),('provider_invoked',True),('production_release',True)):
                self.assertFalse(S.receipt_matches(st,dict(proof,**{field:value}),files,selected,guards))
            for field,value in (('version',True),('fp',G.digest(1)),('sha256',G.digest(2)),('kind',S.RECORD)):
                wrong = deepcopy(selected)
                wrong[0][field] = value
                self.assertFalse(S.receipt_matches(st,proof,files,wrong,guards))


if __name__=='__main__':
    unittest.main()
