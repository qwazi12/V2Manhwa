"""Declaration-only tests. No files except temporary JSON. No signature or worker calls."""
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
from regress import provider_attestation as A, provider_quote_input as Q
from studio import provider_position as P, production_contract as PC
from studio import department_graph as DG, run as RUN, studio_app as APP

class Tests(unittest.TestCase):
    def test_exact_requests(self):
        req=PC.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='native-generated')
        for key in ['design-budget@actor','component-budget@actor','environment-budget','art-budget']:
            kind,lane=P.role(key)
            self.assertIn(lane,req[key].any_direct)
            self.assertEqual(kind,P.BUDGET)
            self.assertEqual(req[key].workers,(P.WORKER,))
            self.assertEqual(PC.expected_coordinator(key),P.MODE)
            self.assertEqual(PC.expected_coordinator(key.replace('budget','ledger')),P.MODE)
        self.assertIn(P.MODE,RUN.CODE_GUARD_MODES)
        self.assertEqual(RUN.coordinator_execution(P.MODE),'in-process-metadata')
        for kind in P.KINDS:
            self.assertEqual(RUN.PL.POLICY['gates'][kind]['document'],P.PDR.RULES)

    def test_front_door_and_receipts(self):
        req=PC.requirements('typed-text','wordless',['actor'],[24,48,60],character_mode='native-generated')
        for key in ['design-budget@actor','component-budget@actor']:
            with self.subTest(key=key),tempfile.TemporaryDirectory() as folder:
                home=Path(folder).resolve()
                k=P.role(key)[1]
                base,q=A.R.fixture(k)
                project=DG.extend(base,[q],ROOT)['project']
                graph=PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)
                bound={k:[q['id']]}
                for role in (key,key.replace('budget','ledger')):
                    batch=P.planned(role,req,bound,graph[0])
                    s,=batch
                    offered=dict(role=role,department=req[role].department)
                    # The automatic metadata planner independently supplies the same batch.
                    from studio import provider_stage_requests as stages
                    profile=P.PS.profile(k)
                    current=dict(bound)
                    current[profile.job]=['job']
                    for n,tool in enumerate(profile.tools):
                        current[tool]=['proof-'+str(n)]
                        current[tool+'-input']=['original-'+str(n)]
                    scope=dict(bindings=current,render_mode=project.get('render_mode'))
                    item,=stages.enrich(project,scope,req,graph,[offered],home=ROOT)
                    self.assertEqual(item['proposals'],batch)
                    self.assertEqual(item['status'],'DECLARATION_SET_READY_NOT_APPROVED')
                    prefix=str(len(bound))
                    p,r,target=(home/(prefix+n+'.json') for n in ('project','requests','next'))
                    bundle=dict(format=DG.RULES,requests=batch)
                    p.write_text(PC.canon(project).decode())
                    r.write_text(PC.canon(bundle).decode())
                    with contextlib.redirect_stdout(io.StringIO()),contextlib.redirect_stderr(io.StringIO()) as err:
                        rc=APP.main(['compose','--project',str(p),'--project-sha256',PC.digest(project),
                                     '--requests',str(r),'--requests-sha256',PC.digest(bundle),'--output',str(target)])
                    self.assertEqual(rc,0,err.getvalue())
                    project=json.loads(target.read_text())
                    stage=project['stages'][-1]
                    P.check(s,stage)
                    self.assertFalse(RUN.media_stage(stage))
                    bound[role]=[s['id']]
                    graph=PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)
                    self.assertEqual(list(P.faults(req,bound,graph,ROOT)),[])
                    self.assertTrue(list(P.faults(req,dict(bound,**{role:[]}),graph,ROOT)))
                    self.assertTrue(list(P.faults(req,dict(bound,**{role:bound[role]*2}),graph,ROOT)))
                    o,=stage['makes']
                    files={o['path']:dict(sha256=PC.digest('metadata'))}
                    guards=[A.pin('src:'+P.WORKER,'code')]
                    pins=[A.pin(i,item['kind']) for i,(_,item) in graph[4][s['id']].items()]
                    proof=P._receipt(o,PC.digest('metadata'),pins,guards)
                    self.assertTrue(P.receipt_matches(stage,proof,files,pins[::-1],guards))
                    self.assertFalse(P.receipt_matches(stage,proof,files,pins,[]))
                    self.assertFalse(P.receipt_matches(stage,dict(proof,provider_authorized=True),files,pins,guards))
                    self.assertFalse(P.stage(None,ROOT,None,[],[],None,o,mode=P.MODE)['provider_authorized'])
                for change in ('omit','swap','rename','role','guard'):
                    doc=deepcopy(project)
                    st=doc['stages'][-1]
                    if change=='omit':st['inputs'].pop()
                    if change=='swap':st['inputs'].reverse()
                    if change=='rename':st['makes'][0]['id']='other'
                    if change=='role':st['makes'][0]['request_role']='art-provider-request'
                    if change=='guard':st['guard_inputs']=[st['inputs'].pop()]
                    with self.assertRaises(ValueError):P.validate_inputs(st,doc['stages'],st['inputs'],ROOT)

    def test_exact_position_only(self):
        data,body,_,_=Q.fixture()
        packet=Q.Q._binding(**data)
        for kind,key in ((P.BUDGET,'budget'),(P.LEDGER,'ledger')):
            self.assertEqual(P.payload(kind,packet,body,Q.NOW),P.G.canon(packet[key]))
            for change in ('job','position','budget','terms','history'):
                other=deepcopy(packet)
                if change=='job':other['job_set']['version']+=1
                if change=='position':other['store_head']=PC.digest('new head')
                if change=='budget':other['budget']['body']['max_total_micro']+=1
                if change=='terms':del other['budget']
                if change=='history':other['ledger']['rows'].append(dict(ordinal=1))
                with self.assertRaises(ValueError):P.payload(kind,other,body,Q.NOW)
            with self.assertRaises(ValueError):P.payload(kind,None,body,Q.NOW)
            with self.assertRaises(ValueError):P.payload(kind,packet,body,packet['expires_ns']+10**10)


if __name__=='__main__':
    unittest.main(verbosity=2)
