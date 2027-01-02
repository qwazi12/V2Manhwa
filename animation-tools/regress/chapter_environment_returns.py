"""Declaration-only controls. No approvers, private files, providers or pixels."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress.source_fixture_helpers import pin
from regress.chapter_prop_requests import PROFILE, order
from assets import design_returns as DR, design_dispatch as DD
from motion import worker as W
from studio import chapter_environment_returns as ER, chapter_prop_requests as PROP
from studio import chapter_frame_requests as FR, production_contract as PC, run as RUN
from world import native_background_coverage as BG, native_environment_intent as NEI
from world import environment_art_jobs as EJ, environment_art_returns as EAR
from world import environment_art_dispatch as ED, native_layout_authoring as NLA


def seal(work):
    for row in work['jobs']:
        row['scope_sha256'] = W.sha(W.canon(row['scope']))
        row['id'] = W.sha(W.canon({k:v for k,v in row.items() if k!='id'}))
    work['jobs_sha256'] = W.sha(W.canon({k:v for k,v in work.items() if k!='jobs_sha256'}))


def fixture(home,scene):
    """Inert role names only for the external evidence slots. No witness,
    consent, authorization, settlement, provider configuration or payload.
    """
    z = dict(scene=scene['scene'],environment_art_work='work')
    stages,pins = [],{}
    def slot(i,k):
        stages.append(dict(id=i,department='layout',needs=[],run=['{py}','studio/project_factory.py',
                           'fixture'],makes=[dict(id=i,kind=k,path=i+'.json')]))
        pins[i] = pin(i,k,PC.digest([i,k]))
        return i
    for i,k in [('background_layout','background-layout'),('motion','motion'),('camera','camera'),
                ('picture','picture-plan'),('stage','stage'),('actor_tracks','actor-state-tracks'),
                ('background_layout_result',NLA.RESULT)]:
        z[i] = slot(i,k)
    sources = [slot('analysis','data'),slot('source','panel')]
    from studio import provider_tool_inputs as PTI
    tools = []
    for kind,key in PTI.environment_roles().items():
        f = str(Path(home).resolve()/(key+'.txt'))
        i = kind+':'+key
        stages.append(dict(id=PTI.ROOTS[key],department=PTI.V.ROLES[key][0],kind=kind,files=[f],
                           assets={f:{'is':'exact caller-pinned '+key+'-input','sha256':PC.digest(i)}}))
        pins[i] = pin(i,kind,PC.digest(i))
        tools.append(i)
    for label,k in DR.EVIDENCE.items():
        if k!=DD.JOB_KIND:
            for part in ('0','1'):slot(label+part,k)
    project = dict(name='local',fps=list(PC.RATES),render_mode='ordinary-prop',stages=stages)
    geo = [z[k] for k in PROP.ART_INPUTS]
    request = dict(id='work',mode=EJ.KIND,inputs=geo,needs=geo,params=dict(output_id='work'))
    doc = ER.DG.extend(project,[request],home)['project']
    pins['work'] = pin('work',EJ.KIND)
    uses = [dict(rate=r,frame=c['n'],i=c['i'],shot=c['shot'],source_claims_sha256=PC.digest(c))
            for r,rows in FR.clocks(scene).items() for c in rows]
    def job(role):
        guide = dict(scene=scene['scene'],location='room',state=dict(id='day'),role=role,
                     identity='object' if role=='prop' else 'room',canvas=[64,48],actor_placeholders=False,
                     transparent_outside_prop=role=='prop',prop=dict(id='object') if role=='prop' else None,
                     source_refs=[pins[i] for i in sources])
        return dict(scope=guide,uses=copy.deepcopy(uses))
    work = dict(format=EJ.FORMAT,version=EJ.RULES,production_release=False,rates=list(FR.clocks(scene)),
                inputs={pins[i]['kind']:pins[i] for i in geo},uses_n=2*len(uses),
                jobs=[job('background'),job('prop')],
                prop_role_roster=[dict(id='object',location='room',uses=len(uses))])
    seal(work)
    return doc,z,pins,work,tools


class EnvironmentReturns(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.load(order('local',0,1))

    def load(self,scene):
        self.scene = scene
        self.doc,self.z,self.pins,self.work,self.tools = fixture(self.home,scene)
        self.wp = self.pins['work']

    def request(self):
        b = ER._Batch(self.doc,self.home)
        req = b.add(NEI.REQUEST,['work',*self.tools])
        return b,req

    def test_intent_requires_all_exact_environment_validation_guards(self):
        from studio import provider_tool_inputs as PTI
        from unittest.mock import patch
        batch,req=self.request()
        p=batch.finish()
        by,owners,selected,guards=FR._graph(p,self.home)
        self.assertEqual(list(selected[req]),['work',*self.tools])
        self.assertEqual(len(guards[req]),4)
        self.assertEqual(ER._Batch(p,self.home).add(NEI.REQUEST,['work',*self.tools]),req)
        docs,records={},{}
        tools={self.pins[i]['kind']:self.pins[i] for i in self.tools}
        for i,(sid,o) in guards[req].items():
            self.assertEqual(RUN.coordinator_mode(by[sid]),PTI.V.MODE)
            src,=selected[sid]
            t=self.pins[src]
            declared,=by[sid]['makes']
            self.assertEqual(o['kind'],PTI.V.KIND)
            self.assertEqual(declared,PTI.V.declaration(i,PTI.environment_roles()[t['kind']]))
            docs[i]=dict(format=PTI.V.RULES,role=declared['role'],tool=t,provider_authorized=False,production_release=False)
            records[i]=(None,dict(kind=PTI.V.KIND,parents=[dict(id=src)]))
        with patch.object(NEI,'data',side_effect=lambda rec,i:docs[i]):
            NEI.require_validations(records,list(docs),tools)
            for i in docs:
                with self.assertRaises(ValueError):
                    NEI.require_validations(records,[k for k in docs if k!=i],tools)
                with patch.dict(docs[i],tool=dict(docs[i]['tool'],version=2)),self.assertRaises(ValueError):
                    NEI.require_validations(records,list(docs),tools)
                with self.assertRaises(ValueError):
                    NEI.require_validations(records,[*docs,i],tools)
        wrong=copy.deepcopy(p)
        intent=next(s for s in wrong['stages'] if s['id']==req)
        intent['needs'].remove(owners[intent['guard_inputs'].pop()][0])
        with self.assertRaises(ValueError):
            ER._Batch(wrong,self.home).add(NEI.REQUEST,['work',*self.tools])

    def prepare(self,split=False):
        b,req = self.request()
        ids = sorted(j['id'] for j in self.work['jobs'])
        groups = [[i] for i in ids] if split else [ids]
        parts = ER._parts(b,'work',req,self.wp,self.work,{NEI.partition_id(self.wp,g):g for g in groups})
        plans = []
        for n,(_,items,ii,ji) in enumerate(parts):
            model = dict(provider='fixture',model='fixture',version='one',adapter='inert',
                         tool='fixture',executable_sha256='c'*64)
            plan = dict(format=ED.INTENT,model=model,work_jobs=items)
            jobs = ED.recipe(self.work,self.wp,plan,pin(ii,NEI.INTENT),
                             [self.pins['analysis'],self.pins['source']])
            inputs = [ji]+[label+str(n) for label in list(DR.EVIDENCE)[1:]]
            pi = ER._transport(b,ji,[(inputs,[DR.draws(j) for j in jobs['jobs']])])
            plans.append((ji,pi,jobs))
        doc = b.finish()
        graph = FR._graph(doc,self.home)
        by,owners,selected,_ = graph
        for i,(_,o) in owners.items():
            self.pins.setdefault(i,pin(i,o['kind'],PC.digest([i,o['kind']])))
        deliveries = {}
        for ji,pi,jobs in plans:
            bi, = [i for i in selected[pi] if i!=ji]
            self.assertEqual(RUN.coordinator_mode(by[bi]),ER.BATCH)
            rows = []
            for j in jobs['jobs']:
                r, = [i for i,(_,o) in selected[bi].items() if o['kind']==DD.RAW_KIND and
                      o['draws']==DR.draws(j)]
                raw = self.pins[r]
                rows.append((j,raw,dict(canvas=j['canvas'],sha256=raw['sha256'],
                                        decoded_pixel_sha256=PC.digest(j['id']))))
            pack = DR.complete_document(self.pins[ji],jobs,[(self.pins[bi],rows)])
            self.packet = (jobs,pack,ji,pi,self.pins,graph)
            deliveries.update(ER._pack(*self.packet))
        self.deliveries,self.base = deliveries,doc
        self.scope = ER._scope(self.scene,self.work)

    def propose(self,doc=None):
        b = ER._Batch(self.base if doc is None else doc,self.home)
        roles = ER._returns(b,self.z,self.scope,self.deliveries)
        return b.finish(),b.pending,roles

    def test_every_prop_and_shared_tick_then_resume(self):
        self.prepare()
        doc,q,roles = self.propose()
        self.assertEqual(len(q),24)
        self.assertEqual(len(roles['environment_observations']),2)
        self.assertEqual([r['mode'] for r in q[-3:]],[EAR.CATALOG,BG.PLAN,BG.OBS])
        self.assertEqual(q[-3]['inputs'],[*(self.z[k] for k in ER.GEO),*roles['background_plates']])
        self.assertEqual(q[-1]['inputs'],[*q[-2]['inputs'],roles['background_requests']])
        plates = [r['params']['use'] for r in q if r['mode']==EAR.PLATE]
        self.assertEqual([u['i'] for u in plates],[0,4,5,8,10,12,15,16])
        self.assertEqual(plates[0]['rate'],'24')
        graph = FR._graph(doc,self.home)
        for i in roles['environment_props']:self.pins[i] = pin(i,EAR.PROP_KIND)
        art = PROP._artwork(graph,self.z,self.pins)
        self.assertEqual(set(art),set(roles['environment_props']))
        self.assertEqual(len(art),11)
        self.assertEqual(len(set(art.values())),1)
        self.assertEqual(self.propose(doc),(doc,[],roles))
        prefix = dict(doc,stages=doc['stages'][:-1])
        self.assertEqual(self.propose(prefix),(doc,q[-1:],roles))

    def test_multiple_shots_and_split_jobs(self):
        self.load(order('other',20,2))
        self.prepare(split=True)
        doc,q,roles = self.propose()
        self.assertEqual(len({x[0] for x in self.deliveries.values()}),2)
        self.assertEqual(len(roles['environment_props']),22)
        self.assertEqual(len(roles['background_plates']),16)
        self.assertEqual({r['params']['use']['shot'] for r in q if r['mode']==EAR.PLATE},
                         {v['id'] for v in self.scene['shots']})
        self.assertEqual(self.propose(doc)[1],[])

    def test_background_only(self):
        self.scene = dict(self.scene,props=[])
        self.work.update(jobs=self.work['jobs'][:1],prop_role_roster=[],uses_n=11)
        seal(self.work)
        self.prepare()
        _,_,roles = self.propose()
        self.assertEqual(roles['environment_props'],[])
        self.assertEqual(len(roles['background_plates']),8)

    def test_missing_repeated_foreign_or_mistimed_use(self):
        for n in (0,1):
            for change in ('missing','duplicate','shot','tick','rate','claim'):
                with self.subTest(n=n,change=change), self.assertRaises(ValueError):
                    work = copy.deepcopy(self.work)
                    uses = work['jobs'][n]['uses']
                    if change=='missing':uses.pop()
                    if change=='duplicate':uses.append(uses[0])
                    if change=='shot':uses[0]['shot']='elsewhere'
                    if change=='tick':uses[0]['i']+=1
                    if change=='rate':uses[0]['rate']='60'
                    if change=='claim':uses[0]['source_claims_sha256']=''
                    work['uses_n'] = sum(len(j['uses']) for j in work['jobs'])
                    seal(work)
                    ER._scope(self.scene,work)

    def test_uncovered_or_overlapping_partition(self):
        ids = sorted(j['id'] for j in self.work['jobs'])
        for groups in ([ids[:1]],[ids[:1],ids],[ids[::-1]]):
            b,req = self.request()
            with self.assertRaises(ValueError):
                ER._parts(b,'work',req,self.wp,self.work,{NEI.partition_id(self.wp,g):g for g in groups})
        b,req = self.request()
        with self.assertRaises(ValueError):
            ER._parts(b,'work',req,self.wp,self.work,{'b'*64:ids})

    def test_changed_batch_raw_pin_or_duplicate_job(self):
        self.prepare()
        jobs,pack,*args = self.packet
        for field in ('batch','raw','job','duplicate'):
            bad = copy.deepcopy(pack)
            first,second = bad['items']
            if field=='duplicate':bad['items'].append(first)
            else:first[field] = second['job'] if field=='job' else dict(first[field],version=2)
            with self.subTest(field=field), self.assertRaises(ValueError):
                ER._pack(jobs,bad,*args)
        missing = dict(self.deliveries)
        missing.pop(next(iter(missing)))
        with self.assertRaises(ValueError):
            ER._returns(ER._Batch(self.base,self.home),self.z,self.scope,missing)
        changed = copy.deepcopy(self.deliveries)
        next(iter(changed.values()))[-1]['guide']['location'] = 'foreign'
        with self.assertRaises(ValueError):
            ER._returns(ER._Batch(self.base,self.home),self.z,self.scope,changed)

    def test_existing_wrong_input_guard_or_extra_plate(self):
        self.prepare()
        doc,_,roles = self.propose()
        for field in ('swap','guard','extra'):
            bad = copy.deepcopy(doc)
            st = next(s for s in bad['stages'] if s['id']==roles['background_plates'][0])
            if field=='swap':st['inputs'][0:2] = st['inputs'][1::-1]
            if field=='guard':
                st['guard_inputs'] = [st['inputs'].pop()]
            if field=='extra':
                other = copy.deepcopy(st)
                other['id'] = 'extra'
                o, = other['makes']
                other['makes'] = [EAR.declaration(EAR.PLATE,'extra',o['job'],dict(o['use'],rate='60'))]
                bad['stages'].append(other)
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.propose(bad)

    def test_procurement_checks_all_jobs_before_transport(self):
        """Unsigned metadata with stand-ins for external consent and private read."""
        from types import SimpleNamespace
        from unittest.mock import patch
        docs = {}
        def add(i,kind,data):
            raw = W.canon(data)
            self.pins[i] = pin(i,kind,W.sha(raw))
            docs[i] = dict(pin=self.pins[i],raw=raw)
        add('work',EJ.KIND,self.work)
        wp = self.pins['work']
        b,ri = self.request()
        tools = {self.pins[i]['kind']:self.pins[i] for i in self.tools}
        model = dict(provider='fixture',model='fixture',version='one',adapter='inert',
                     tool='fixture',executable_sha256='c'*64)
        add(ri,NEI.REQUEST,dict(model=model,source_grant='unsigned'))
        groups = {NEI.partition_id(wp,[j['id']]):[j['id']] for j in self.work['jobs']}
        parts = ER._parts(b,'work',ri,wp,self.work,groups)
        self.assertEqual(len(parts),2)
        consent = dict(owner_event='unsigned-example',reviewer_event='unsigned-example-review')
        for part,items,ii,ji in parts:
            plan = dict(format=ED.INTENT,model=model,work_jobs=items)
            add(ii,NEI.INTENT,dict(format=NEI.INTENT+'-2',tools=tools,source_grant='unsigned',
                provider_authorized=False,production_release=False,partition=part,work_order=wp,
                request=self.pins[ri],intent=plan,**consent))
            add(ji,DD.JOB_KIND,ED.recipe(self.work,wp,plan,self.pins[ii],
                                        [self.pins['analysis'],self.pins['source']]))
        project = b.finish()
        graph = FR._graph(project,self.home)
        m = SimpleNamespace(_upstream=lambda i:{'source','analysis'})
        def envelope(i,kind,mode):
            return docs[i],W.exact_json(docs[i]['raw'],'unsigned metadata')
        def replay(hold,pins):
            batch = ER._Batch(project,self.home)
            result = ER._registered_scene(batch,m,project,graph,self.z,self.scene,pins,
                envelope,tools.get,defer_transport=hold)
            self.assertFalse(batch.pending)
            self.assertIsNone(result)
        with patch.object(FR,'_authorized',return_value=[]), \
             patch.object(ER,'_consent',return_value=(groups,consent)), \
             patch.object(ER,'_transport',side_effect=AssertionError('no transport during procurement')):
            replay(True,self.pins)
            with self.assertRaisesRegex(ER.SP.Missing,'settled design returns'):
                replay(False,self.pins)
            for _,_,ii,ji in parts:
                for i in (ii,ji):
                    stale = dict(self.pins)
                    stale.pop(i)
                    with self.assertRaises(ER.SP.Missing):
                        replay(True,stale)
                    with self.assertRaises(ValueError):
                        replay(True,{**self.pins,i:dict(self.pins[i],version=2)})

    def test_no_current_work_or_live_settlement(self):
        plan = dict(can_execute=False,production_release=False,project=self.doc,requests=[],holds=[],
                    production_profile=dict(PROFILE,environment_mode='native-generated'),
                    scenes=[self.z],department_orders={self.z['scene']:self.scene})
        result = ER.registered(None,self.doc,plan,self.home,{},self.fail,self.fail)
        self.assertEqual(result['requests'],[])
        self.assertFalse(result['can_execute'])
        self.assertFalse(result['production_release'])
        self.assertIn(EJ.KIND,result['holds'][0]['reason'])
        self.prepare()
        jobs,_,ji,_,pins,graph = self.packet
        with self.assertRaisesRegex(ER.SP.Missing,'settled design returns'):
            ER._settled(None,self.base,graph,pins,ji,jobs,self.fail)


if __name__=='__main__':
    unittest.main()
