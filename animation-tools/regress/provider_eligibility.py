"""Guarded eligibility declarations only. Inert JSON, no approvals or execution."""
import contextlib
from copy import deepcopy
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
from finish import art_execution as AE
from regress import provider_preflight_stage as P
from studio import provider_position as PP, provider_readiness_stage as RD
from studio import provider_stage_requests as PS, studio_app as APP

PC,DG,RUN=P.PC,P.DG,P.RUN
LANE='design-provider-request@actor'


def fixture(lane=LANE,*,eligible=True):
    def key(k):
        return lane.replace('provider-request',k,1)
    project,flight,req,bound=P.fixture(key('preflight'))
    request=next(s for s in project['stages'] if s['id']==bound[lane][0])
    def append(p,role,q):
        out=DG.extend(p,[q],ROOT)['project']
        bound[role]=[q['id']]
        return out
    project=append(project,key('preflight'),flight)
    project=append(project,key('budget'),PP.proposal(request,PP.BUDGET))
    project=append(project,key('ledger'),PP.proposal(request,PP.LEDGER,project['stages'][-1]))
    for k,kind in zip(RD.roles(lane),RD.KINDS):
        project=append(project,k,RD.proposal(request,kind))
    if eligible:
        by=P.graph(project)[0]
        docs=[by[bound[key(k)][0]] for k in ('budget','preflight','readiness','ledger')]
        project=append(project,key('authorization'),AE.proposal(request,docs))
    return project,req,bound


class Tests(unittest.TestCase):
    def test_compose(self):
        for key in ('design-authorization@actor','component-authorization@actor',
                    'art-authorization','environment-authorization'):
            self.assertEqual(PC.expected_coordinator(key),AE.MODE)
            self.assertEqual(AE.lane(key),key.replace('authorization','provider-request'))
        self.assertEqual(RUN.coordinator_execution(AE.MODE),'in-process-metadata')
        self.assertIn(AE.MODE,RUN.CODE_GUARD_MODES)
        for lane in P.R.R.ROLES[:2]:
            project,req,bound=fixture(lane,eligible=False)
            key=lane.replace('provider-request','authorization')
            row=dict(role=key,department=req[key].department)
            item,=PS.enrich(project,dict(bindings=bound),req,P.graph(project),[row],home=ROOT)
            self.assertEqual(item['status'],'DECLARATION_SET_READY_NOT_APPROVED')
            self.assertFalse(item['provider_authorized'] or item['execution_authorized'])
            with tempfile.TemporaryDirectory() as folder:
                p,r,o=[Path(folder).resolve()/(k+'.json') for k in ('project','requests','output')]
                bundle=dict(format=DG.RULES,requests=item['proposals'])
                p.write_bytes(PC.canon(project))
                r.write_bytes(PC.canon(bundle))
                with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
                    rc=APP.main(['compose','--project',str(p),'--project-sha256',PC.digest(project),
                                 '--requests',str(r),'--requests-sha256',PC.digest(bundle),'--output',str(o)])
                self.assertEqual(rc,0,err.getvalue())
                result=json.loads(o.read_text())
            st=result['stages'][-1]
            self.assertFalse(RUN.media_stage(st))
            self.assertEqual(RUN.coordinator_mode(st),AE.MODE)
            self.assertTrue(AE.validate_inputs(st,result['stages'],st['inputs'],ROOT))
            self.assertTrue(list(AE.faults(req,bound,P.graph(result),ROOT)))
            bound[key]=item['binding_stage_ids']
            self.assertFalse(list(AE.faults(req,bound,P.graph(result),ROOT)))
            self.assertEqual(st['inputs'],['job','request',*[bound[key.replace('authorization',k)][0]
                                           for k in ('budget','preflight','readiness','ledger')]])

    def test_cannot_issue_without_live_evidence(self):
        p,req,bound=fixture(eligible=False)
        key='design-authorization@actor'
        row,=PS.enrich(p,dict(bindings=bound),req,P.graph(p),[dict(role=key)],home=ROOT,manifest=object())
        self.assertEqual(row['status'],'EXACT_DECLARATION_HELD')
        self.assertFalse(row.get('proposals') or row['proposal'] or row['provider_authorized'])
        for k in ('budget','preflight','readiness','ledger'):
            broken=dict(bound)
            del broken['design-'+k+'@actor']
            self.assertTrue(list(AE.faults(req,broken,P.graph(fixture()[0]),ROOT)))

    def test_substitution(self):
        p,req,bound=fixture()
        st=p['stages'][-1]
        for fault in ('omit','swap','repeat','draft','guard','relabel','wrong-request','job'):
            altered=deepcopy(st)
            if fault=='omit':altered['inputs'].pop()
            elif fault=='swap':altered['inputs'][2:4]=reversed(st['inputs'][2:4])
            elif fault=='repeat':altered['needs'][-1]=st['needs'][2]
            elif fault=='draft':altered['diagnostic']=True
            elif fault=='guard':altered['guard_inputs']=[st['inputs'][3]]
            elif fault=='relabel':altered['makes'][0]['request_role']='art-provider-request'
            elif fault=='wrong-request':altered['makes'][0]['request_id']='other'
            else:altered['inputs'][0]='foreign-job'
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                AE.validate_inputs(altered,[*p['stages'][:-1],altered],altered['inputs'],ROOT)
        swapped=deepcopy(p)
        swapped['stages'][-2]['inputs'].reverse()
        with self.assertRaises(ValueError):
            AE.validate_inputs(st,swapped['stages'],st['inputs'],ROOT)
        self.assertTrue(list(AE.faults(req,dict(bound,**{'design-budget@actor':['job']}),P.graph(p),ROOT)))
        self.assertTrue(list(AE.faults(req,dict(bound,**{LANE:['job']}),P.graph(p),ROOT)))

    def test_receipt(self):
        project,_,_=fixture()
        st=project['stages'][-1]
        o,=st['makes']
        inputs=[P.R.pin(i,k) for i,k in zip(st['inputs'],('design-art-job-set',*AE.GUARD_KINDS.values()))]
        guards=[P.R.pin('src:'+AE.WORKER,'code')]
        h=PC.digest('inert')
        files={o['path']:dict(sha256=h)}
        proof=AE._receipt(o,h,inputs,guards)
        self.assertTrue(AE.receipt_matches(st,proof,files,inputs[::-1],guards))
        for patch in (dict(may_launch=True),dict(provider_invoked=True),dict(production_release=0),
                      dict(selected=inputs[::-1]),dict(guards=[])):
            self.assertFalse(AE.receipt_matches(st,dict(proof,**patch),files,inputs,guards))
        self.assertFalse(AE.receipt_matches(st,proof,files,inputs[:-1],guards))
        self.assertFalse(AE.receipt_matches(st,proof,files,inputs,[]))


if __name__=='__main__':
    unittest.main()
