"""In-memory order shapes, ledger partitions and closed graph declarations only."""
from copy import deepcopy
import inspect
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT/'studio'), str(ROOT/'character'), str(ROOT/'regress')]
from studio import character_orders as CO, character_batch_requests as B, character_stage_requests as CSR
from studio import production_contract as PC, department_graph as DG, run as RUN
from assets import design_jobs as DJ
from series import chapter_scene_asset_source as chapter


def pin(i,kind='data'):
    return dict(id=i,kind=kind,version=1,fp=PC.digest([i,kind]),sha256=PC.digest(i))


def fixture():
    entity = 'synthetic:person'
    s = dict(kind='character',source_entity='person',canonical_entity=entity,asset_actor=B.DA.stable_actor(entity))
    requirements = dict(views=['front','back'],expressions=['neutral','open'],unresolved_expression_roles=[],
                        hand_views=[dict(side='R',face='palm')],foot_views=[dict(side='L',view='sole')],
                        costume_variants=[dict(fact_id='current')])
    panels = [dict(panel='region',crop_sha256=pin('crop')['sha256'])]
    state = dict(state='current')
    q = dict(subject=s,registry={},source_panels=panels,scene_uses=[dict(panels=panels)],
             identity_coverage=dict(unresolved=False),source_state_facts=[],source_state_candidate=state,
             requirements=requirements,holds=['EXACT_INDEPENDENT_CURRENT_SOURCE_DESIGN_AND_ART_APPROVAL_REQUIRED'])
    scope = dict(series_id='series',chapter=1,edition='edition',variant='variant',subjects=[q],
                 manifest_sha256=PC.digest(1),registry_sha256=PC.digest(2),
                 context_sha256=PC.digest(3),as_of_sha256=PC.digest(4))
    source = dict(format=chapter.WORK_RULE,scene_scope=scope,jobs=chapter.jobs(scope))
    roles = ['turnaround:front','turnaround:back','expression:neutral','expression:open','hand:R:palm','foot:L:sole']
    design = dict(subject=s,state=state,source_panels=panels,required_roles=roles,holds=[],
                  canonical_job=source['jobs'][0]['job_id'],candidate_request_count=len(roles),provider_authorized=False)
    tool = dict(tool='fixture',model='metadata',tool_sha256=PC.digest('tool'))
    planned = dict(scope=dict(plan_subject='person',canonical_entity=entity,kind='character'),requirements=requirements,
                   status='NEW_DESIGN_REQUIRED',source_spans=panels,future_authoring=tool,
                   reusable_pack=None,dispatch_authorized=False,holds=[])
    planned['job_id'] = 'design:'+PC.digest(planned)
    plan = dict(format=DJ.FORMAT,version=DJ.RULES,source_authorized=True,plan_reviewed=True,jobs=[planned])
    plan['jobs_sha256'] = PC.digest(plan)
    return source,design,plan


def abstract_inputs(work,rule,stages):
    """Inert graph predecessors. These are never entered as registered artifacts."""
    rows,choices = {},{}
    contracts = work['roles'] | work['prerequisites']
    for key in rule['direct'] + rule['any_direct'] + rule['guard_direct']:
        kind, = dict(contracts[key]['kinds'])
        i = 'input-'+str(len(stages))
        sid = 'producer-'+str(len(stages))
        out = dict(id=i,kind=kind,path=i+'.json')
        stages.append(dict(id=sid,department=contracts[key]['department'],run=['{py}','plan/schema.py'],
                           needs=[],makes=[out]))
        rows[key] = {i:(sid,kind)}
        if key in rule['any_direct']:
            choices[key] = [i]
    return rows,choices


class BatchRequests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source,cls.design,cls.plan = fixture()
        cls.profile = dict(audio_mode='wordless',sound_mode='procedural',character_mode='native-generated',
                           render_mode=inspect.signature(PC.requirements).parameters['render_mode'].default,
                           environment_mode='native-generated')
        cls.work = CO.chapter([cls.design],cls.profile,[24,48,60])
        cls.reuse = CO.chapter([cls.design],dict(cls.profile,character_mode='native-reuse'),[24,48,60])
        cls.order = cls.work['actors']['person']

    def test_chapter_and_plan_tokens_are_distinct(self):
        j,state = B._order(self.order,self.source,self.plan,False)
        self.assertEqual(state,'current')
        self.assertNotEqual(j['job_id'],self.order['canonical_job'])
        for bad in (dict(self.order,canonical_job=j['job_id']),dict(self.order,order_sha256=PC.digest('other')),
                    dict(self.order,holds=['unresolved'])):
            with self.assertRaises(ValueError):
                B._order(bad,self.source,self.plan,False)
        for field in ('source_authorized','plan_reviewed'):
            changed = dict(self.plan,**{field:False})
            changed['jobs_sha256'] = PC.digest({k:v for k,v in changed.items() if k != 'jobs_sha256'})
            with self.assertRaises(ValueError):
                B._order(self.order,self.source,changed,False)

    def test_candidate_roster_from_real_metadata_recipe(self):
        j = self.plan['jobs'][0]
        model = dict(provider='synthetic',model='metadata',version='v1',adapter='fixture',tool='fixture',
                     executable_sha256=PC.digest('tool'))
        intent = dict(format=B.DD.INTENT,model=model,canvas=[96,96],work_jobs=[j['job_id']])
        jobs = B.DD.recipe(self.plan,pin('planned',DJ.KIND),intent,pin('intent'),[pin('crop','panel')])
        args = (self.order['subject'],False,j['job_id'],'current')
        roster = B._jobs(jobs,*args)
        self.assertEqual(len(roster),6)
        self.assertEqual({d['part'] for d in roster.values()},set(self.design['required_roles']))
        self.assertEqual({d['actor'] for d in roster.values()},{self.order['subject']['canonical_entity']})
        bad = deepcopy(jobs)
        bad['jobs'][0]['state'] = 'changed'
        bad['jobs_sha256'] = PC.digest({k:v for k,v in bad.items() if k!='jobs_sha256'})
        for changed in (bad,dict(jobs,provider_authorized=True)):
            with self.assertRaises(ValueError):
                B._jobs(changed,*args)
        with self.assertRaises(ValueError):
            B._jobs(jobs,dict(args[0],canonical_entity='other'),*args[1:])

    def test_settlements_cover_each_job_once(self):
        self.assertEqual(B._partition(['a','b','c'],{'two':['b'],'one':['c','a']}),
                         [('one',['a','c']),('two',['b'])])
        for bad in ({},{'one':['a']},{'one':['a','b'],'two':['b','c']},
                    {'one':['a','b','x']},{'one':['a','b','c'],'two':[]}):
            with self.assertRaises(ValueError):
                B._partition(['a','b','c'],bad)

    def test_references_by_hash_and_current_expression(self):
        roles = self.design['required_roles']
        bindings = [dict(role=r,raw=pin(r)) for r in roles]
        recipe = dict(bindings=bindings)
        normal = B._components(recipe,None)
        mouth = B._components(recipe,[dict(expression='open')])
        self.assertEqual(mouth-normal,{pin('expression:open')['sha256']})
        pins = [pin(r) for r in reversed(roles)]
        self.assertEqual(set(B._matching(pins,mouth)),set(roles))
        for offered in (pins[:-1],pins+pins[:1]):
            with self.assertRaises(ValueError):
                B._matching(offered,mouth)
        with self.assertRaises(ValueError):
            B._components(recipe,[dict(expression='unknown')])

    def test_exact_c2_c3_pins_and_duplicate_materialization(self):
        actor = self.order['subject']['asset_actor']
        role = 'turnaround:front'
        raw = pin('candidate',B.DD.RAW_KIND)
        job = PC.digest(role)
        b = dict(role=role,raw=raw,file=B.DA.viewfile(role),job=job)
        c2 = dict(format=B.DA.RECIPE,actor=actor,state='current',design_set={},character_sheet={},
                  art_approved=False,production_release=False,holds=[],bindings=[b])
        entry = dict(job=job,raw=raw,art=dict(file=B.CC.filename(dict(id=job)),sha256=raw['sha256']))
        c3 = dict(format=B.CC.RECIPE,art_approved=False,production_release=False,
                  multiview=dict(actor=actor,state='current',entries=[entry]))
        for component,recipe,extra in [(False,c2,dict(role=role,scoped=True)),(True,c3,dict(job=job))]:
            args = (recipe,component,actor,'current')
            self.assertEqual(B._members(*args,{'candidate':raw}),[('candidate',extra)])
            for pins in ({},{'candidate':dict(raw,version=2)}):
                with self.assertRaises(ValueError):
                    B._members(*args,pins)
            with self.assertRaises(ValueError):
                B._members(recipe,component,'another','current',{'candidate':raw})
        with self.assertRaises(ValueError):
            B._members(dict(c2,bindings=[b,b]),False,actor,'current',{'candidate':raw})

    def test_historical_roles_do_not_transfer_approval(self):
        rows = []
        for kind in B.HA.SOURCE_KINDS:
            r = dict(source=pin(kind,kind),path=kind,role=dict(kind=kind,role=kind,view='front',side='C'),
                     draws=None,authority='synthetic')
            rows.append(dict(r,item=PC.digest(r)))
        doc = dict(format=B.HA.RULES,entity='entity',state='state',production_release=False,
                   approval_transferred=False,transfer=rows)
        for row in rows:
            args = ('entity','state',row['source']['kind'])
            self.assertEqual(B._transfers(doc,*args),[row['item']])
            for bad in (dict(doc,approval_transferred=True),dict(doc,state='wrong'),dict(doc,transfer=rows+rows)):
                with self.assertRaises(ValueError):
                    B._transfers(bad,*args)

    def test_closed_graph_for_generated_and_historical_roles(self):
        for work,count in [(self.work,16),(self.reuse,13)]:
            stages,pending = [],{}
            for key,rule in work['roles'].items():
                mode = rule['coordinator']
                if mode not in B.MODES:
                    continue
                rows,choices = abstract_inputs(work,rule,stages)
                item = PC.digest(key)
                if mode in RUN.DESIGN_MEDIA:
                    params = dict(draws=dict(actor='synthetic:person',part='turnaround:front',side='C',item=item))
                elif mode == B.DV.KIND:
                    params = dict(role='turnaround:front',scoped=True)
                elif mode in (B.CC.MATERIALIZED_KIND,B.HO.IND):
                    params = dict(job=item)
                elif mode == B.HA.CANDIDATE:
                    params = dict(item=item)
                else:
                    params = dict(scoped=True) if mode in DG.SINGLE else {}
                q = B._request(rule,self.order['order_sha256'],rows,choices,params)
                pending[key] = [q]
                self.assertEqual(len(q['inputs']),len(rule['direct']+rule['any_direct']))
                if choices:
                    with self.assertRaises(ValueError):
                        B._request(rule,self.order['order_sha256'],rows,{},params)
            self.assertEqual(len(pending),count)
            project = dict(name='metadata',fps=work['rates'],stages=stages)
            report = B._proposals(project,ROOT,work['profile'],work['roles'],pending)
            self.assertEqual(set(report),set(pending))
            for k,row in report.items():
                self.assertFalse(row['execution_authorized'] or row['media_authorized'] or row['production_release'])
                self.assertEqual(row['proposals'],pending[k])
                if pending[k][0]['mode'] in RUN.MEDIA_MODES:
                    self.assertEqual(row['status'],'SIGNED_MEDIA_SCOPE_REQUIRED')
                    self.assertIsNone(row['proposal'])

    def test_two_candidate_batches_are_one_unapproved_set(self):
        key = 'component-batch@person'
        rule = self.work['roles'][key]
        stages,requests = [],[]
        for _ in range(2):
            rows,choices = abstract_inputs(self.work,rule,stages)
            requests.append(B._request(rule,self.order['order_sha256'],rows,choices,dict(scoped=True)))
        project = dict(name='metadata',fps=self.work['rates'],stages=stages)
        row = B._proposals(project,ROOT,self.profile,self.work['roles'],{key:requests})[key]
        self.assertEqual(len({q['id'] for q in row['proposals']}),2)
        self.assertEqual(row['status'],'DECLARATION_SET_READY_NOT_APPROVED')
        self.assertIsNone(row['proposal'])
        self.assertFalse(row['execution_authorized'])

    def test_static_enrichment_holds_and_ignores_claims_of_authority(self):
        for work,count in [(self.work,16),(self.reuse,13)]:
            digest = PC.digest('story')
            project = dict(name='metadata',fps=work['rates'],stages=[
                dict(id='source',department='intake',kind='data',files=['source.txt'])],
                character_order_scope=CSR.bind(work,digest),manifest={'approved':True})
            scope = dict(source_mode=work['source_mode'],source_sha256=digest,rates=work['rates'],
                         cast=['person'],bindings={'source':['source']},**work['profile'])
            rows = [dict(role=k) for k,v in work['roles'].items() if v['coordinator'] in B.MODES]
            outsider = dict(role='reader-first',status='untouched')
            report = B.enrich(project,scope,ROOT,rows+[outsider])
            self.assertEqual(report[-1],outsider)
            self.assertEqual(len(report),count+1)
            self.assertTrue(all('plan' in r['missing'] and not r['proposal'] and not r['execution_authorized']
                                for r in report[:-1]))
            corrupted = deepcopy(work)
            corrupted['roles']['design-view@person']['any_direct'] = []
            with self.assertRaises(ValueError):
                B.enrich(project,scope,ROOT,rows,work=corrupted)


if __name__ == '__main__':
    unittest.main()
