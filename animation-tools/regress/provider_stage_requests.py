"""Text/JSON setup declarations only. No provider files, credentials, witnesses or workers."""
import contextlib
import inspect
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
import gateset as GS
from assets import original_authoring as OA, design_adoption as DA
from studio import character_orders as CO, production_contract as PC, provider_stage_requests as PS
from studio import studio_app as APP, run as RUN

POLICY = RUN.PL.POLICY
PROFILE = dict(audio_mode='wordless',sound_mode='procedural',character_mode='native-generated',
               render_mode=inspect.signature(PC.requirements).parameters['render_mode'].default,
               environment_mode='native-generated')
TOOL = 'design-tool-provider-command'


def declaration(home):
    source = home/'source.txt'
    source.write_text('An actor waits.',encoding='utf-8')
    pin = PC.sha(source.read_bytes())
    stage = dict(id='src-story',department='intake',kind='data',files=[str(source)],
                 assets={str(source):{'is':'typed story','sha256':pin}})
    p = dict(name='metadata',fps=[24],stages=[stage])
    s = dict(format=PC.FORMAT,project=p['name'],project_sha256=PC.digest(p),source_mode='typed-text',
             source_sha256=pin,cast=['first'],rates=p['fps'],bindings={'source':['src-story']},auxiliary=[],**PROFILE)
    return p,s


def add_declaration(p,s,home,sid='tool',department='character-design'):
    # An absent path is enough for the static contract. No provider data is written.
    f = str(home/sid)
    p['stages'].append(dict(id=sid,department=department,kind='provider-command',files=[f],
                            assets={f:{'is':'declaration only','sha256':PC.digest(sid)}}))
    s['auxiliary'].append(sid)
    s['project_sha256'] = PC.digest(p)


class ProviderMetadata(unittest.TestCase):
    def setUp(self):
        space = tempfile.TemporaryDirectory()
        self.addCleanup(space.cleanup)
        self.home = Path(space.name).resolve()
        self.p,self.s = declaration(self.home)
        self.req = PC.requirements('typed-text',cast=self.s['cast'],rates=self.s['rates'],**PROFILE)

    def graph(self):
        return PC.project_structure(self.p,POLICY,ROOT,self.home)

    def assert_held(self,row):
        self.assertEqual(row['status'],'EXACT_DECLARATION_HELD')
        self.assertIsNone(row['proposal'])
        self.assertFalse({'proposals','binding_stage_ids'} & set(row))
        for flag in ('media_authorized','provider_authorized','execution_authorized','production_release'):
            self.assertIs(row[flag],False)

    def test_front_door_reports_missing_inputs_without_creating_stages(self):
        p,s = self.home/'project.json',self.home/'scope.json'
        p.write_text(PC.canon(self.p).decode(),encoding='utf-8')
        s.write_text(PC.canon(self.s).decode(),encoding='utf-8')
        out,err = io.StringIO(),io.StringIO()
        with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
            code = APP.main(['next-metadata','--project',str(p),'--project-sha256',PC.digest(self.p),
                             '--scope',str(s),'--scope-sha256',PC.digest(self.s)])
        self.assertEqual(code,0,err.getvalue())
        report = json.loads(out.getvalue())
        self.assertFalse(report['execution_authorized'] or report['media_authorized'] or report['release_authorized'])
        rows = {x['role']:x for x in report['roles']}
        self.assertEqual(rows[TOOL]['blocker'],'NO_EXECUTABLE_STAGE')
        self.assertEqual(rows[TOOL]['source_state'],'NO_TYPED_DECLARATION')
        self.assertEqual(rows['source-normalized']['status'],'DECLARATION_READY_NOT_APPROVED')
        self.assertIn(TOOL,rows['component-provider-request@first']['missing'])
        self.assertIn('design-provider-request@first',rows['design-budget@first']['missing'])
        for key,kind in PS.role_kinds(self.req).items():
            if not self.req[key].optional:
                self.assert_held(rows[key])
                if kind in PS.HOLDS:
                    self.assertEqual(rows[key]['blocker'],PS.HOLDS[kind][0])
        self.assertEqual(set(x.name for x in self.home.iterdir()),{'source.txt','project.json','scope.json'})

    def test_actual_production_role_rejects_given_tool(self):
        actor = self.s['cast'][0]
        entity = OA.entity(self.s['source_sha256'],actor)
        subject = dict(kind='character',source_entity=actor,canonical_entity=entity,asset_actor=DA.stable_actor(entity))
        binding = dict(subject=subject,canonical_job='scene-design:'+PC.digest(subject))
        order = dict(source_entity=actor)
        work = CO.typed({actor:binding},{actor:dict(order,order_sha256=PC.digest(order))},PROFILE,self.s['rates'])
        rule = work['roles'][TOOL]
        self.assertFalse(work['provider_authorized'] or work['can_execute'])
        self.assertEqual(rule['mode'],'production')
        self.assertEqual(tuple(rule['workers']),(PS.V.WORKER,))
        self.assertEqual(rule['coordinator'],PS.V.MODE)
        self.assertEqual(tuple(rule['direct']),(TOOL+'-input',))
        self.assertEqual(self.req[TOOL+'-input'].mode,'source')
        self.assertTrue(set(PS.PDR.TOOL)<=set(POLICY['given']))
        for k in (*PS.PDR.EVIDENCE,*PS.PDR.DOC,PS.REQUEST):
            self.assertIn(k,POLICY['internal'])
            self.assertNotIn(k,POLICY['given'])
        add_declaration(self.p,self.s,self.home)
        self.s['bindings'][TOOL] = [self.s['auxiliary'].pop()]
        report = PC.examine(PC.canon(self.p),PC.canon(self.s),PC.digest(self.s),policy=POLICY,
                            routes=GS.ROUTES,root=ROOT,home=self.home)
        self.assertIn(('NO_EXECUTABLE_STAGE',TOOL),{(x['code'],x['role']) for x in report['structural_faults']})
        with self.assertRaises(PC.ContractError):
            PS.enrich(self.p,self.s,self.req,self.graph(),[])

    def test_typed_pin_is_neither_evidence_nor_authority(self):
        add_declaration(self.p,self.s,self.home)
        g = self.graph()
        self.assertEqual(PS._candidate(self.s,g,self.req[TOOL],'provider-command'),g[1]['tool'][0])
        self.assertIsNone(PS._candidate(self.s,g,self.req['art-provider-command'],'provider-command'))
        forged = dict(role=TOOL,status='DECLARATION_READY_NOT_APPROVED',proposal={},binding_stage_ids=['tool'])
        for manifest in (None,dict(artifacts={},source={})):
            row, = PS.enrich(self.p,self.s,self.req,g,[forged],manifest=manifest)
            self.assert_held(row)
            self.assertEqual(row['source_state'],'UNVERIFIED_DECLARATION')
        for patch in (dict(diagnostic=True),dict(assets={})):
            wrong = dict(self.p,stages=[self.p['stages'][0],dict(self.p['stages'][1],**patch)])
            with self.assertRaises(PC.ContractError):
                PS._candidate(self.s,PC.project_structure(wrong,POLICY,ROOT,self.home),self.req[TOOL],'provider-command')
        add_declaration(self.p,self.s,self.home,'duplicate')
        with self.assertRaises(PC.ContractError):
            PS._candidate(self.s,self.graph(),self.req[TOOL],'provider-command')
        self.assertFalse((self.home/'tool').exists())

    def test_metadata_proposes_only_validation_with_bound_original(self):
        from studio import department_graph as DG
        add_declaration(self.p,self.s,self.home)
        self.s['bindings'][TOOL+'-input']=[self.s['auxiliary'].pop()]
        def invoke(expected=0):
            p,s = self.home/'project.json',self.home/'scope.json'
            p.write_text(PC.canon(self.p).decode(),encoding='utf-8')
            s.write_text(PC.canon(self.s).decode(),encoding='utf-8')
            out,err = io.StringIO(),io.StringIO()
            with contextlib.redirect_stdout(out),contextlib.redirect_stderr(err):
                code = APP.main(['next-metadata','--project',str(p),'--project-sha256',PC.digest(self.p),
                                  '--scope',str(s),'--scope-sha256',PC.digest(self.s)])
            self.assertEqual(code,expected,err.getvalue())
            if not expected:
                data=json.loads(out.getvalue())
                self.assertFalse(data['execution_authorized'] or data['media_authorized'] or data['release_authorized'])
                return {r['role']:r for r in data['roles']}
        rows=invoke()
        r=rows[TOOL]
        self.assertEqual(r['status'],'DECLARATION_READY_NOT_APPROVED')
        self.assertEqual(r['source_state'],'UNVERIFIED_DECLARATION')
        self.assertFalse(r['provider_authorized'] or r['execution_authorized'])
        q=r['proposal']
        self.assertEqual(q,dict(id='auto-'+TOOL,mode=PS.V.MODE,params=dict(output_id='auto-'+TOOL,role=TOOL),
                                needs=['tool'],inputs=['provider-command:tool']))
        self.p=DG.extend(self.p,[q],self.home)['project']
        APP.verify_data_graph(self.p)
        self.s['bindings'][TOOL]=[q['id']]
        self.s['project_sha256']=PC.digest(self.p)
        after=invoke()
        self.assertNotIn(TOOL,after)
        self.assert_held(after['design-provider-request@first'])
        request=self.req['design-provider-request@first']
        self.assertIn(TOOL,request.guard_direct)
        self.assertIn(TOOL+'-input',request.direct)
        self.assertNotIn(TOOL,request.direct)
        self.assertFalse((self.home/'tool').exists())
        self.s['bindings'][TOOL+'-input']=['src-story']
        invoke(3)
        self.s['bindings'][TOOL+'-input']=['tool']
        self.p['stages'][-1]['makes'][0]['role']='art-provider-command'
        self.s['project_sha256']=PC.digest(self.p)
        invoke(3)

    def test_every_tool_requires_both_an_original_and_validation(self):
        for src in ('typed-text','chapter-package'):
            req=PC.requirements(src,cast=['actor'],rates=[24,48,60],**dict(PROFILE,render_mode='ordinary-prop'))
            for role,(dept,kind) in PS.V.ROLES.items():
                self.assertEqual(req[role].workers,(PS.V.WORKER,))
                self.assertEqual(req[role].direct,(role+'-input',))
                self.assertEqual(req[role+'-input'].kinds,((kind,1),))
                self.assertEqual(req[role+'-input'].department,dept)
                self.assertEqual(req[role+'-input'].mode,'source')
                self.assertEqual(req[role].optional,req[role+'-input'].optional)
            for role,r in req.items():
                if r.kinds not in (((PS.REQUEST,1),),(('environment-art-intent-request',1),)):continue
                proofs={k for k in r.guard_direct if k in PS.V.ROLES}
                self.assertEqual(len(proofs),4)
                self.assertEqual({k+'-input' for k in proofs},{k for k in r.direct if k.endswith('-input')})
                self.assertTrue(proofs.isdisjoint(r.direct))
            self.assertIn('environment-tool-provider-command-input',req['environment-art-intent-request'].direct)
            self.assertNotIn('art-provider-command-input',req['environment-art-intent-request'].direct)

    def test_both_source_profiles_all_lifecycle_holds(self):
        for source in ('typed-text','chapter-package'):
            req = PC.requirements(source,cast=['first','second'],rates=[24,48,60],**PROFILE)
            kinds = PS.role_kinds(req)
            self.assertEqual({k for k,v in kinds.items() if v==PS.REQUEST},
                             {'design-provider-request@first','design-provider-request@second',
                              'component-provider-request@first','component-provider-request@second',
                              'environment-provider-request','art-provider-request'})
            self.assertEqual(set(kinds.values()),set(PS.PDR.TOOL)|set(PS.HOLDS))
            self.assertEqual(sum(k in PS.PDR.TOOL for k in kinds.values()),10)
            self.assertEqual(sum(k in PS.PDR.EVIDENCE[:3] for k in kinds.values()),12)
            rows = PS.enrich(self.p,self.s,req,self.graph(),[dict(role=k) for k in kinds])
            for row in rows:
                self.assert_held(row)
            for key in kinds:
                with self.assertRaises(PC.ContractError):
                    PS.enrich(self.p,dict(self.s,bindings={key:['src-story']}),req,self.graph(),[])
        reused = PC.requirements('chapter-package','wordless',['first'],[24],character_mode='native-reuse')
        self.assertFalse(any(k.startswith(('design-','component-')) for k in PS.role_kinds(reused)))
        supplied = PC.requirements('typed-text',cast=['first'],rates=[24],**dict(PROFILE,environment_mode='supplied-source'))
        self.assertTrue(supplied['environment-provider-request'].optional)


if __name__=='__main__':
    unittest.main()
