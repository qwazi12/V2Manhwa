"""In-memory native graph declarations. No registered artifacts, files or worker calls."""
from copy import deepcopy
import inspect
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio'),str(ROOT/'character'),str(ROOT/'regress')]
import gateset as GS
from assets import original_authoring as OA, design_adoption as DA
from studio import character_orders as CO, character_stage_requests as CSR
from studio import character_raster_scope as CRS, character_batch_requests as B, character_pose_requests as P
from studio import production_contract as PC, department_graph as DG, run as RUN


def order(source,actor):
    entity = OA.entity(source,actor)
    subject = dict(kind='character',source_entity=actor,canonical_entity=entity,asset_actor=DA.stable_actor(entity))
    return dict(subject=subject,order_sha256=PC.digest(['order',actor]),
                canonical_job='scene-design:'+PC.digest([source,actor]),
                holds=['EXPLICIT_OWNER_ORIGINAL_STYLE_SCALE_PALETTE_REQUIRED',
                       'INDEPENDENT_SOURCE_DESIGN_AND_METRIC_CALIBRATION_REQUIRED'])


def fixture():
    """Use real declaration adapters, inert names for the unrelated predecessors."""
    source = PC.digest('typed source')
    profile = dict(audio_mode='wordless',sound_mode='procedural',character_mode='native-generated',
                   render_mode=inspect.signature(PC.requirements).parameters['render_mode'].default,
                   environment_mode='native-generated')
    cast = ['first','second']
    work = CO._orders('typed-text',[order(source,a) for a in cast],profile,[24])
    rules = work['roles'] | work['prerequisites']
    st = dict(id='source',department='intake',kind='data',files=['source.txt'],
              assets={'source.txt':dict(sha256=source)})
    project = dict(name='metadata',fps=[24],stages=[st],character_order_scope=CSR.bind(work))
    scope = dict(format=PC.FORMAT,project=project['name'],rates=[24],auxiliary=[],
                 source_sha256=source,source_mode='typed-text',cast=cast,bindings={'source':['source']},**profile)
    roster = {'source':('source',PC.source_outputs(st,ROOT,RUN.PL.POLICY,ROOT)[0])}
    linked = {'design-art-jobs','component-art-jobs','assembly-jobs','pose-plan','pose-picture',
              'design-settlement','component-settlement'}

    def supply(key):
        if key in roster:
            return roster[key]
        rule = rules[key]
        stem = key.partition('@')[0]
        parents,protected = [],[]
        if stem in linked:
            parents = [supply(k) for k in rule['direct']+rule['any_direct']]
            protected = [supply(k) for k in rule['guard_direct']]
        sid = 'predecessor-'+str(len(roster))
        from studio import provider_settlement_stage as settlement
        lane = stem.split('-',1)[0]
        if lane in ('design','component') and '@' in key:
            role = lane+'-provider-request@'+key.split('@',1)[1]
            rid = 'request-'+PC.digest(role)[:24]
            kind, = dict(rule['kinds'])
            sid = settlement._ids(role,rid).get(kind,sid)
        if stem in linked and rule['coordinator']:
            args = dict(output_id=sid)
            if stem.endswith('-settlement'):
                args = dict(output_id=sid,request_role=role,request_id=rid,kind=settlement.SETTLEMENT)
            elif stem.startswith('pose-'):
                args['job'] = PC.digest(['pose',rule['pose']])
            else:
                args['scoped'] = True
            worker,_,(o,) = DG.declaration(rule['coordinator'],sid,args)
            command = ['{py}',worker,rule['coordinator']]
        else:
            kind, = dict(rule['kinds'])
            o = dict(id=sid,kind=kind,path=sid+'.json')
            command = ['{py}','plan/schema.py']
        stage = dict(id=sid,department=rule['department'],run=command,makes=[o],
                     needs=[i for i,_ in parents+protected])
        if parents:
            stage['inputs'] = [x['id'] for _,x in parents]
        if stem.endswith('-settlement'):
            stage['guard_inputs'] = []
            settlement.validate_stage(stage)
        if protected:
            stage['guard_inputs'] = [x['id'] for _,x in protected]
        project['stages'].append(stage)
        scope['bindings'][key] = [sid]
        roster[key] = sid,o
        return sid,o

    def append(key,draws):
        rule = rules[key]
        parents = {k:[supply(k)] for k in rule['direct']+rule['any_direct']}
        token = work['actors'][rule['actor']]['order_sha256']
        if rule['pose'] is None:
            rows = {k:{x['id']:(sid,x['kind']) for sid,x in items} for k,items in parents.items()}
            req = B._request(rule,token,rows,{k:list(rows[k]) for k in rule['any_direct']},dict(draws=draws))
        else:
            args = dict(job=draws['item'],actor=draws['actor'],part=draws['part'],side=draws['side'])
            req = P._request(rule,token,parents,{},args)
        stage = DG.extend(project,[req],ROOT)['project']['stages'][-1]
        project['stages'].append(stage)
        scope['bindings'][key] = [stage['id']]
        roster[key] = stage['id'],stage['makes'][0]

    for actor in cast:
        s = work['actors'][actor]['subject']
        for lane,part in (('design','turnaround:front'),('component','component-body:head:front')):
            d = dict(actor=s['canonical_entity'],side='C',part=part,item=PC.digest([lane,actor]))
            for label in ('return-bytes','raw'):
                append(lane+'-'+label+'@'+actor,d)
    supply('component-materialized@second')
    d = dict(actor=work['actors']['first']['subject']['asset_actor'],side='C',part='head',item=PC.digest('group'))
    for label in ('pose-layer','pose-renderer-mask'):
        append(label+'@first:00',d)
    return project,scope


def issues(project,scope,manifest=None):
    by,out,_,_,sel,guards = PC.project_structure(project,RUN.PL.POLICY,ROOT,ROOT)
    return CRS.issues(project,scope,by,out,sel,guards,scope['bindings'],current_manifest=manifest)


def report(project,scope):
    raw = PC.canon(project)
    pin = PC.canon(dict(scope,project_sha256=PC.sha(raw)))
    return PC.examine(raw,pin,PC.sha(pin),policy=RUN.PL.POLICY,routes=GS.ROUTES,root=ROOT,home=ROOT)


class RasterScope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = fixture()

    def setUp(self):
        self.project,self.scope = deepcopy(self.base)
        self.bound = self.scope['bindings']
        self.actors = self.project['character_order_scope']['actors']

    def stage(self,key):
        sid, = self.bound[key]
        return next(s for s in self.project['stages'] if s['id']==sid)

    def blocked(self,key,manifest=None):
        problems = issues(self.project,self.scope,manifest)
        self.assertTrue(any(q['code']=='FOREIGN_CHARACTER_SCOPE' and q['role']==key for q in problems),problems)

    def test_actual_inventory_for_all_four_kinds(self):
        result = report(self.project,self.scope)
        self.assertFalse(result['production_ready'] or result['shape_complete'])
        self.assertTrue(any(x['code']=='MISSING_ROLE' for x in result['structural_faults']))
        self.assertFalse([x for x in result['structural_faults'] if x['code']=='FOREIGN_CHARACTER_SCOPE'])
        self.assertTrue(any(x['code']=='LIVE_CHARACTER_RASTER_UNPROVEN' for x in result['holds']))
        self.assertEqual({x['kind'] for s in self.project['stages'] for x in s.get('makes',[]) if 'draws' in x},
                         CRS.NC.ART_DRAW_KINDS)

    def test_cross_cast_at_contract_entry(self):
        key = 'design-return-bytes@first'
        self.stage(key)['makes'][0]['draws']['actor'] = self.actors['second']['subject']['canonical_entity']
        self.assertTrue(any(x['role']==key and x['code']=='FOREIGN_CHARACTER_SCOPE'
                            for x in report(self.project,self.scope)['structural_faults']))

    def test_identity_is_specific_to_the_producer(self):
        s = self.actors['first']['subject']
        for key,wrong in (('component-return-bytes@first',s['asset_actor']),
                          ('design-raw@first',s['source_entity']),
                          ('pose-layer@first:00',s['canonical_entity']),
                          ('pose-renderer-mask@first:00',self.actors['second']['subject']['asset_actor'])):
            d = self.stage(key)['makes'][0]['draws']
            previous,d['actor'] = d['actor'],wrong
            self.blocked(key)
            d['actor'] = previous

    def test_source_spelling_has_no_special_privilege(self):
        s = dict(source_entity='same',canonical_entity='same',asset_actor=DA.stable_actor('same'))
        self.assertEqual(CRS._actor(s,'design-art-raw'),'same')
        self.assertNotEqual(CRS._actor(s,'articulation-pose-layer'),'same')
        self.assertEqual(CRS._actor(s,'articulation-renderer-mask'),s['asset_actor'])

    def test_stale_pinned_source(self):
        self.stage('source')['assets']['source.txt']['sha256'] = PC.digest('different')
        self.blocked('design-raw@first')

    def test_unbound_or_untrusted_receipts(self):
        self.blocked('pose-layer@first:00',manifest={'approved':True})
        self.bound.pop('design-art-jobs@first')
        self.blocked('design-return-bytes@first')

    def test_missing_order_and_rehashed_stale_order(self):
        self.project.pop('character_order_scope')
        self.blocked('component-raw@first')
        self.actors['first']['order_sha256'] = PC.digest('other work')
        profile = {k:self.scope[k] for k in CO.PROFILE_FIELDS}
        changed = CO._orders('typed-text',list(self.actors.values()),profile,[24])
        self.project['character_order_scope'] = CSR.bind(changed)
        self.blocked('component-raw@first')

    def test_swapped_direct_inputs(self):
        key = 'design-raw@first'
        st = self.stage(key)
        a,b = [self.stage('design-return-bytes@'+k) for k in ('first','second')]
        st['inputs'][st['inputs'].index(a['makes'][0]['id'])] = b['makes'][0]['id']
        st['needs'][st['needs'].index(a['id'])] = b['id']
        # Put the foreign producer first so the graph is acyclic and its
        # selected IDs are legitimate direct predecessors of this stage.
        self.project['stages'].remove(st)
        self.project['stages'].append(st)
        self.blocked(key)

    def test_mixed_component_selection_even_with_new_stage_id(self):
        key = 'pose-layer@first:00'
        mask = 'pose-renderer-mask@first:00'
        d = self.stage(key)['makes'][0]['draws']
        # Remove both consumers of the replaced layer to keep the seeded
        # graph acyclic. The new layer must fail on its mixed cast alone.
        for name in (mask,'pose-picture@first:00',key):
            self.project['stages'].remove(self.stage(name))
            self.bound.pop(name)
        work = CSR._current(self.scope,self.project['character_order_scope'])
        rule = work['roles'][key]
        def row(k):
            s = self.stage(k)
            return s['id'],s['makes'][0]
        parents = {k:[row(k)] for k in rule['direct']+rule['any_direct']}
        parents['component-materialized@first'].append(row('component-materialized@second'))
        args = dict(actor=d['actor'],side=d['side'],part=d['part'],job=d['item'])
        req = P._request(rule,self.actors['first']['order_sha256'],parents,{},args)
        self.project = DG.extend(self.project,[req],ROOT)['project']
        self.bound[key] = [req['id']]
        self.blocked(key)

    def test_mixed_settlement_with_real_direct_artifact(self):
        by,out,_,_,sel,guards = PC.project_structure(self.project,RUN.PL.POLICY,ROOT,ROOT)
        st = self.stage('design-settlement@second')
        a,b = [self.stage('design-terminal@'+k) for k in ('second','first')]
        st['inputs'][st['inputs'].index(a['makes'][0]['id'])] = b['makes'][0]['id']
        st['needs'][st['needs'].index(a['id'])] = b['id']
        with self.assertRaisesRegex(PC.ContractError,'wrong settlement producer'):
            issues(self.project,self.scope)
        # Even a consumer handed the already resolved, substituted edge
        # must reject the mixed actor history independently of the parser.
        sid = st['id']
        sel[sid].pop(a['makes'][0]['id'])
        sel[sid][b['makes'][0]['id']] = (b['id'],out[b['id']][0])
        faults = CRS.issues(self.project,self.scope,by,out,sel,guards,self.bound)
        self.assertTrue(any(f['code']=='FOREIGN_CHARACTER_SCOPE' and
                            f['role']=='design-return-bytes@second' for f in faults),faults)

    def test_adoption_must_be_guard_only(self):
        st = self.stage('assembly-jobs@first')
        st['inputs'].extend(st.pop('guard_inputs'))
        self.blocked('pose-layer@first:00')

    def test_no_unsigned_chapter_alias_even_with_new_work_hash(self):
        jobs = []
        for actor,row in self.actors.items():
            jobs.append(dict(row,canonical_job='chapter-scene-design:'+PC.digest(actor),holds=[]))
        profile = {k:self.scope[k] for k in CO.PROFILE_FIELDS}
        self.scope['source_mode'] = 'chapter-package'
        changed = CO._orders(self.scope['source_mode'],jobs,profile,[24])
        self.project['character_order_scope'] = CSR.bind(changed,self.scope['source_sha256'])
        self.blocked('design-return-bytes@first')

    def test_ambiguous_source_asset_alias(self):
        first = self.actors['first']
        alias = first['subject']['asset_actor']
        impostor = order(self.scope['source_sha256'],alias)
        with self.assertRaises(ValueError):
            CRS._subjects(dict(source_mode='typed-text',actors={'first':first,alias:impostor}))


if __name__=='__main__':
    unittest.main()
