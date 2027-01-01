"""Inert start declarations only. No process, trust, signatures or journal writes."""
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
from regress import provider_eligibility as E
from studio import art_executor_runtime as RT, provider_stage_requests as PS, studio_app as APP

AE,RD,PC,DG,RUN = E.AE,E.RD,E.PC,E.DG,E.RUN
graph,pin = E.P.graph,E.P.R.pin


def fixture(lane=E.LANE):
    project,req,bound = E.fixture(lane)
    by = graph(project)[0]
    aid = bound[lane.replace('-provider-request','-authorization',1)][0]
    eid = bound[RD.roles(lane)[0]][0]
    proposal = RT.proposal(by[aid],by[eid])
    project = DG.extend(project,[proposal],ROOT)['project']
    bound[lane.replace('-provider-request','-started',1)] = [proposal['id']]
    return project,req,bound


class Tests(unittest.TestCase):
    def test_compose(self):
        RT._policy()
        self.assertIn(RT.ISSUE,PC.REVIEWER_FLOOR)
        self.assertEqual(RUN.coordinator_execution(RT.MODE),'in-process-metadata')
        self.assertIn(RT.MODE,RUN.CODE_GUARD_MODES)
        for lane in E.P.R.R.ROLES:
            role = lane.replace('-provider-request','-started',1)
            self.assertEqual(RT.lane(role),lane)
            self.assertEqual(PC.expected_coordinator(role),RT.MODE)
        for lane in E.P.R.R.ROLES[:2]:
            p,req,bound = E.fixture(lane)
            role = lane.replace('-provider-request','-started',1)
            self.assertEqual(dict(req[role].exact_parent_kinds),{AE.KIND:1,RD.EXECUTOR:1})
            row, = PS.enrich(p,dict(bindings=bound),req,graph(p),[dict(role=role)],home=ROOT)
            self.assertEqual(row['status'],'DECLARATION_SET_READY_NOT_APPROVED')
            self.assertFalse(row['provider_authorized'] or row['production_release']
                             or row['execution_authorized'] or row['media_authorized'])
            bundle = dict(format=DG.RULES,requests=row['proposals'])
            with self.subTest(role=role),tempfile.TemporaryDirectory() as folder:
                src,request,out = [Path(folder).resolve()/(k+'.json') for k in ('project','requests','next')]
                src.write_bytes(PC.canon(p))
                request.write_bytes(PC.canon(bundle))
                with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
                    rc = APP.main(['compose','--project',str(src),'--project-sha256',PC.digest(p),
                                   '--requests',str(request),'--requests-sha256',PC.digest(bundle),'--output',str(out)])
                self.assertEqual(rc,0,err.getvalue())
                result = json.loads(out.read_text())
            st = result['stages'][-1]
            self.assertEqual(RUN.coordinator_mode(st),RT.MODE)
            self.assertFalse(RUN.media_stage(st))
            self.assertEqual(st['inputs'],[p['stages'][-1]['id'],bound[RD.roles(lane)[0]][0]])
            self.assertTrue(RT.validate_inputs(st,result['stages'],st['inputs'],ROOT))
            self.assertTrue(list(RT.faults(req,bound,graph(result),ROOT)))
            bound[role] = row['binding_stage_ids']
            self.assertEqual(bound[role],[st['id']])
            self.assertFalse(list(RT.faults(req,bound,graph(result),ROOT)))
            self.assertEqual(RT.enrich(result,dict(bindings=bound),req,bound,graph(result),ROOT,[]),[])

    def test_wrong_inputs(self):
        p,req,bound = fixture()
        st = p['stages'][-1]
        for fault in ('omit','relabel','duplicate','draft','swapped','guard','retry','override','unsigned'):
            changed = deepcopy(st)
            if fault=='omit':changed['inputs'].pop()
            elif fault=='relabel':changed['makes'][0]['request_role']='component-provider-request@actor'
            elif fault=='duplicate':changed['needs'][-1]=changed['needs'][0]
            elif fault=='draft':changed['diagnostic']=True
            elif fault=='swapped':changed['inputs'].reverse()
            elif fault=='guard':changed['guard_inputs']=['request']
            elif fault=='retry':changed['retries']=1
            elif fault=='override':changed['makes'][0]['request_id']='other'
            else:changed['receipt_sha256']=PC.digest('unsigned')
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                RT.validate_inputs(changed,[*p['stages'][:-1],changed],changed['inputs'],ROOT)
        other,_,b = E.fixture('component-provider-request@actor')
        foreign = graph(other)[0][b['component-executor@actor'][0]]
        with self.assertRaises(ValueError):
            RT.proposal(p['stages'][-2],foreign)
        broken = deepcopy(p)
        broken['stages'][-2]['inputs'][2:4] = reversed(broken['stages'][-2]['inputs'][2:4])
        with self.assertRaises(ValueError):
            RT.validate_inputs(st,broken['stages'],st['inputs'],ROOT)
        for role in ('design-authorization@actor','design-executor@actor',E.LANE,'design-started@actor'):
            for bad in ([],['job'],bound[role]*2):
                with self.subTest(role=role):
                    self.assertTrue(list(RT.faults(req,dict(bound,**{role:bad}),graph(p),ROOT)))

    def test_no_witness(self):
        p,req,bound = E.fixture()
        row, = PS.enrich(p,dict(bindings=bound),req,graph(p),[dict(role='design-started@actor')],
                         home=ROOT,manifest=object())
        self.assertEqual(row['status'],'EXACT_DECLARATION_HELD')
        self.assertFalse(row.get('proposals') or row['proposal'] or row['provider_authorized'])
        p,_,_ = fixture()
        st = p['stages'][-1]
        o, = st['makes']
        preview = RT.stage(None,ROOT,p,st['inputs'],[],None,o,mode=RT.MODE)
        self.assertFalse(preview['provider_invoked'] or preview['may_launch']
                         or preview['provider_authorized'] or preview['production_release'])
        with self.assertRaises(ValueError):
            RT.stage(None,ROOT,p,st['inputs'],[],ROOT,o,mode=RT.MODE)
        with self.assertRaises(ValueError):
            RT.stage(None,ROOT,p,st['inputs'],[],None,o,mode=RT.MODE,code_only=False)
        c = SimpleNamespace(id=o['id'],m=SimpleNamespace(d=dict(artifacts={})),root=ROOT)
        verdict, = RT.gate(c)
        self.assertEqual((verdict['verdict'],verdict['missing_units']),('FAIL',[o['id']]))
        for attempts in ({},{'absent':dict(uncertain=True)}):
            with self.assertRaises(ValueError):
                RT._attempt(dict(attempts=attempts),dict(reservation=dict(attempt_id='absent')),
                            {},{},published=True)
        with self.assertRaises(ValueError):
            RT.process_scope({}, {}, {}, 0)

    def test_begin_alone_is_not_started(self):
        # Incomplete lookups only. No process identity, signed authorization,
        # reservation event, backend, real store or receipt is constructed.
        h = PC.digest('inert')
        auth = dict(reservation=dict(attempt_id='absent',deadline_ns=1),
                    provider_request_sha256=h,authorization_sha256=h)
        begin = dict(format=RT.BEGIN,authorization_sha256=h,attempt_id='absent',deadline_ns=1,
                     reservation_event_sha256=h,lease_sha256=h,backend={})
        row = dict(uncertain=False,authorization=auth,request_sha256=h,guard_pins=dict(request=h),
                   reserve_event=h,begin=begin,started=None)
        with self.assertRaisesRegex(ValueError,'durable STARTED'):
            RT._attempt(dict(attempts=dict(absent=row)),auth,dict(request=h),{},published=True)
        for broken in (dict(uncertain=True),dict(guard_pins={}),dict(begin=None)):
            with self.assertRaises(ValueError):
                RT._attempt(dict(attempts=dict(absent=dict(row,**broken))),auth,dict(request=h),{},published=False)

    def test_wrong_receipt(self):
        p,_,_ = fixture()
        st = p['stages'][-1]
        o, = st['makes']
        inputs = [pin(i,k) for i,k in zip(st['inputs'],(AE.KIND,RD.EXECUTOR))]
        guards = [pin('src:'+RT.WORKER,'code')]
        h = PC.digest('inert')
        files = {o['path']:dict(sha256=h)}
        proof = RT._receipt(o,h,PC.digest('input'),inputs,guards)
        self.assertTrue(RT.receipt_matches(st,proof,files,inputs[::-1],guards))
        for patch in (dict(may_launch=True),dict(provider_invoked=True),dict(production_release=0),
                      dict(issuance_sha256=None),dict(selected=inputs[::-1]),dict(guards=[])):
            self.assertFalse(RT.receipt_matches(st,dict(proof,**patch),files,inputs,guards))
        self.assertFalse(RT.receipt_matches(st,proof,files,inputs[:-1],guards))
        self.assertFalse(RT.receipt_matches(st,proof,files,inputs,[]))
        self.assertFalse(RT.receipt_matches(st,proof,files,inputs,guards*2))
        self.assertFalse(RT.receipt_matches(st,proof,dict(files,other={}),inputs,guards))


if __name__=='__main__':
    unittest.main()
