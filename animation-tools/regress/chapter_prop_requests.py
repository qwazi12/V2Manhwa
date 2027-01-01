"""Synthetic chapter metadata only. No trust, signing, pixels or execution."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress.source_fixture_helpers import pin
from studio import chapter_pipeline_requests as CP
from studio import chapter_department_orders as DO, chapter_prop_requests as PRQ
from studio import department_work_roster as DW
from studio import run as RUN, production_contract as PC, department_graph as DG
from world import environment_art_returns as EAR, environment_art_jobs as EJ
from world import native_layout_authoring as NLA
from motion import worker as W

PROFILE = dict(source_mode='chapter-package',audio_mode='wordless',sound_mode='procedural',
               character_mode='native-generated',render_mode='ordinary-prop',rates=list(PC.RATES))


def order(key,offset,count):
    plan = dict(characters=[dict(id='actor')],places=[dict(id='room')],props=[dict(id='object')],
                actions=[],timing=dict(frames=count*2),opening=dict(people={}),reader=dict(events=[]),
                source=dict(units=[dict(id='unit')]),
                shots=[dict(id=key+str(n),f=[2*n,2*n+2],units=['unit'],focus='actor',extra=[])
                       for n in range(count)])
    plan['plan_sha256'] = DW.X.sha(plan)
    return DO._scene(DW.local(plan,PROFILE,key,{},offset=offset),plan,PROFILE)


def fixture(home,scene):
    """Inert dependencies up to the real environment declarations. Distinct
    native uses can share one approved guide, never an output declaration.
    """
    stages,pins = [],{}
    z = dict(scene=scene['scene'],prop_count=1,packs=['pack'],rigs=['rig'],articulations=['joint'])
    def parent(i,k,inputs=()):
        stages.append(dict(id=i,department='layout',needs=list(inputs),makes=[dict(id=i,kind=k,
                           path=i+'.json')],run=['{py}','studio/project_factory.py','fixture']))
        pins[i] = pin(i,k)
        z[i] = i
    for i,k in [('plan','plan-2'),('stage','stage'),('pack','asset-pack'),('rig','skeleton'),
                ('joint','articulation'),('shot_plan','shot-plan'),('sound_plan','sound-plan'),
                ('background_layout_result',NLA.RESULT),
                ('source','panel'),('job_set',EAR.DD.JOB_KIND),('packets',EAR.DR.PACK_KIND),
                ('raw',EAR.DD.RAW_KIND)]:
        parent(i,k)
    parent('chapter','approved-chapter-global-source-scope',['plan'])
    parent('motion','motion',['plan','stage'])
    parent('camera','camera',['plan','stage','motion'])
    parent('actor_tracks','actor-state-tracks',['plan','stage','motion'])
    parent('prop_proof','prop-continuity-production',['plan','stage','motion','camera','actor_tracks'])
    parent('state_join','approved-native-state-join',['plan','stage','motion','camera','actor_tracks','prop_proof'])
    parent('source_performance','source-performance-requirements',['plan'])
    parent('source_reaction','source-reaction-scope',['plan','stage','motion','actor_tracks','source_performance'])
    parent('xsheet','xsheet',['plan','motion','shot_plan'])
    parent('picture','picture-plan',['motion','camera','xsheet','rig','joint'])
    # Exact implicit omitted sibling semantics are tested below using a
    # structural stage that supplies both the skeleton and its guard.
    stages[-1]['needs'].remove('joint')
    stages[-1]['inputs'] = ['motion','camera','xsheet','rig']
    joint = next(s for s in stages if s['id']=='joint')
    stages.remove(joint)
    next(s for s in stages if s['id']=='rig')['makes'].extend(joint['makes'])
    parent('native_obligation_intent','native-obligation-intent',['plan','motion','xsheet','picture','sound_plan'])
    parent('background_layout','background-layout',['motion','camera','picture'])
    parent('background_observation','background-observation',['motion','camera','picture','background_layout'])
    parent('jobs',EAR.PC.JOB_KIND,['motion','camera','xsheet','picture','shot_plan','pack'])
    parent('cel_returns',EAR.PC.RETURN_KIND,['jobs'])
    project = dict(name='declarations',fps=list(PC.RATES),render_mode='ordinary-prop',stages=stages)
    geometry = [z[k] for k in PRQ.ART_INPUTS]
    work_id = 'work'
    z['environment_art_work'] = work_id
    pins[work_id] = pin(work_id,EJ.KIND)
    by,owners,_,_ = PRQ.FR._graph(project,home)
    refs = {owners[i][1]['kind']:pins[i] for i in geometry}
    uses = [dict(rate=r,frame=c['n'],i=c['i'],shot=c['shot'],source_claims_sha256='a'*64)
            for r,rows in PRQ.FR.clocks(scene).items() for c in rows]
    def job(role):
        scope = dict(role=role,location='room',source_refs=[pins['source']],
                     identity='room' if role=='background' else 'object',prop=dict(id='object'))
        row = dict(scope=scope,uses=uses,scope_sha256=W.sha(W.canon(scope)))
        return dict(row,id=W.sha(W.canon(row)))
    guide = job('prop')
    work = dict(format=EJ.FORMAT,version=EJ.RULES,production_release=False,rates=['24','48','60'],
                inputs=refs,uses_n=len(uses)*2,jobs=[job('background'),guide],
                prop_role_roster=[dict(id='object',location='room',uses=len(uses))])
    work['jobs_sha256'] = W.sha(W.canon(work))
    obs = dict(format=EAR.RULES,guide=guide['scope'],job='c'*64,work_orders=pins[work_id],
               raw=pins['raw'],job_set=pins['job_set'],candidate_pack=pins['packets'],
               uses=uses,production_release=False)
    requests = []
    def stage(i,mode,inputs,**params):
        requests.append(dict(id=i,mode=mode,needs=inputs,inputs=inputs,params=dict(output_id=i,**params)))
    stage(work_id,EJ.KIND,geometry)
    stage('observed',EAR.OBS,['job_set','packets','raw',work_id],job=obs['job'])
    pins['observed'] = pin('observed',EAR.OBS)
    for n,use in enumerate(uses):
        i = 'paint-'+str(n)
        stage(i,EAR.PROP,['observed','raw',*geometry[:4],'source'],job=obs['job'],use=use)
        pins[i] = pin(i,EAR.PROP_KIND)
    return DG.extend(project,requests,home)['project'],z,pins,work,dict(observed=obs)


class PropRequests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.load(order('local',0,1))

    def load(self,scene):
        self.scene = scene
        self.project,self.local,self.pins,self.work,self.observations = fixture(self.home,scene)

    def propose(self,doc=None):
        doc = self.project if doc is None else doc
        graph = PRQ.FR._graph(doc,self.home)
        by,owners,selected,guards = graph
        lookup = CP._reuse_lookup(doc,self.home,DG.ROOT,selected,guards)
        pending = []
        def add(scope,suffix,mode,ids,protected,params):
            name = 'pending-'+scope+'-'+suffix
            q = dict(id=name,mode=mode,needs=[owners[i][0] for i in ids+protected],
                     inputs=ids,params=dict(output_id=name,**params))
            worker,_,makes = DG.declaration(mode,name,q['params'])
            old = lookup(q,worker,makes[0],protected)
            if old:
                return old['makes'][0]['id']
            pending.append(q)
            return name
        result = PRQ.extend_local_requests(add,self.local,'chapter',self.scene,PROFILE,doc,
                                           by,owners,selected,guards,pending,{})
        self.assertFalse(result['holds'])
        z = dict(self.local,**result['roles'])
        if pending:
            doc = DG.extend(doc,pending,self.home)['project']
        art = PRQ._artwork(graph,z,self.pins)
        owed = PRQ._roster(self.scene,PRQ.FR.clocks(self.scene),self.work)
        ids = PRQ._match(graph,z,self.pins,self.work,owed,art,self.observations)
        proposed,new,roles = PRQ._chain(doc,self.home,z,'chapter',ids)
        return proposed,pending+new,dict(z,**roles)

    def test_two_local_orders_and_partial_resume(self):
        for scene in (self.scene,order('another',2,2)):
            self.load(scene)
            doc,requests,z = self.propose()
            self.assertEqual([r['mode'] for r in requests],[PRQ.RP.MODE,*PRQ.MODES])
            request,work,layers,raster = doc['stages'][-4:]
            self.assertEqual(request['inputs'],['motion','camera','xsheet','picture','pack'])
            self.assertEqual(set(request['guard_inputs']),set(PRQ.FR.GUARDS)|{'chapter'})
            self.assertEqual(len(work['inputs']),5+11*len(scene['shots']))
            self.assertTrue(all(not st['guard_inputs'] for st in (work,layers,raster)))
            self.assertEqual([RUN.coordinator_mode(st) for st in (work,layers,raster)],list(PRQ.MODES))
            self.assertEqual(raster['inputs'],[z['render_request'],z['prop_render_work'],z['prop_layer_scope']])
            self.assertEqual(self.propose(doc),(doc,[],z))
            partial = dict(doc,stages=doc['stages'][:-2])
            self.assertEqual(self.propose(partial),(doc,requests[-2:],z))

    def test_guard_missing_and_registration_held_before_source_read(self):
        incomplete = dict(self.local)
        del incomplete['background_observation']
        graph = PRQ.FR._graph(self.project,self.home)
        result = PRQ.extend_local_requests(self.fail,incomplete,'chapter',self.scene,PROFILE,
                                           self.project,*graph,[],{})
        self.assertEqual(result['roles'],{})
        self.assertIn('background_observation',result['holds'][0])
        doc,_,z = self.propose()
        st = doc['stages'][-4]
        st['guard_inputs'].remove('prop_proof')
        st['needs'].remove('prop_proof')
        with self.assertRaises(ValueError):
            self.propose(doc)
        plan = dict(project=self.project,can_execute=False,production_release=False,production_profile=PROFILE,
                    scenes=[z],requests=[],department_orders={z['scene']:self.scene},holds=[])
        result = PRQ.registered(None,self.project,plan,self.home,{},self.fail)
        self.assertEqual(result['requests'],[])
        self.assertIn('environment art work',result['holds'][0]['reason'])

    def test_foreign_pending_art_and_duplicate_producer(self):
        self.project['stages'].pop()
        with self.assertRaisesRegex(ValueError,'missing independently approved'):
            self.propose()
        self.load(self.scene)
        doc,_,z = self.propose()
        st = doc['stages'][-3]
        q = dict(id='duplicate',mode=PRQ.PW.MODE,inputs=st['inputs'],needs=st['needs'],
                 params=dict(output_id='duplicate'))
        duplicated = DG.extend(doc,[q],self.home)['project']
        with self.assertRaisesRegex(ValueError,'conflicting or stale'):
            self.propose(duplicated)

    def test_wrong_work_use_source_and_claim(self):
        for fault in ('rate','clock','prop','source','work','raw','observation','background','cut'):
            self.load(order('second',4,2))
            if fault=='rate':self.work['rates'].pop()
            if fault=='clock':self.work['jobs'][1]['uses'][1]['frame']=0
            if fault=='prop':self.work['prop_role_roster'][0]['id']='foreign'
            if fault=='source':self.work['inputs']['motion']=pin('other','motion')
            if fault=='work':self.observations['observed']['work_orders']=pin('other',EJ.KIND)
            if fault=='raw':self.pins['paint-0']=pin('paint-0',EAR.PROP_KIND,'9'*64)
            if fault=='observation':self.observations['observed']['job']='d'*64
            if fault=='background':self.work['jobs'].pop(0)
            if fault=='cut':self.scene['shots'][1]['exports']['48'][0]+=1
            self.work['jobs_sha256'] = W.sha(W.canon({k:v for k,v in self.work.items() if k!='jobs_sha256'}))
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.propose()


if __name__=='__main__':
    unittest.main(verbosity=2)
