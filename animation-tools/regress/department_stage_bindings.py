"""JSON/text only. Exercise APP.prepare and real closed declarations.
The local geometry prefix is inert structural data. No trust, execution,
request for live evidence, private media access or signed approval.
"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from motion import worker as W
from plan import story_scene_assembly as SA, story, readings as RD
from regress import character_setup as F
from regress.source_fixture_helpers import pin
from studio import department_stage_bindings as DB, department_graph as DG
from studio import chapter_visual_requests as VR, production_contract as PC
from studio import policy as PL, run as RUN, studio_app as APP

PROFILE = dict(audio_mode='wordless',sound_mode='procedural',character_mode='native-generated',
               render_mode='ordinary-prop',environment_mode='native-generated')


def envelope(i, kind, d):
    raw = W.canon(d)
    return dict(pin=pin(i,kind,W.sha(raw)),raw=raw)


def metadata(home, profile, scene, P):
    stages, pins = [], {}
    def source(name,kind,d):
        ref = F.ref(home,name+'.json',d)
        path = ref['path']
        st = dict(id='src-'+name,department='intake',kind=kind,files=[path],
                  assets={path:{'sha256':ref['sha256'],'is':'inert metadata only'}})
        stages.append(st)
        i = PC.source_outputs(st,home,PL.POLICY,DG.ROOT)[0]['id']
        doc = envelope(i,kind,d)
        pins[i] = doc['pin']
        return doc
    backend = source('backend',DB.T.BACKEND,dict(fixture='no executable'))['pin']
    capability = source('capability',DB.PV.CAP,dict(fixture='not enrolled'))['pin']
    requests = [source('q'+str(n),'data',q) for n,q in enumerate(
        DB.preview_roster(scene,profile)['source_requests'].values())]
    def parent(i,kind,needs=()):
        # Only ancestor topology and pins are under test. The guide and
        # preview declarations below go through the actual closed graph.
        stages.append(dict(id=i,department='layout',needs=list(needs),
                           run=['{py}','studio/project_factory.py','fixture'],
                           makes=[dict(id=i,path=i+'.json',kind=kind)]))
        pins[i] = pin(i,kind,PC.digest([scene['source_plan_sha256'],i]))
    parent('origin','data')
    mode = RUN.SCENE_ORDINARY_PLAN_MODE
    worker,dept,makes = DG.declaration(mode,'plan',dict(output_id='plan'))
    stages.append(dict(id='plan',department=dept,needs=['origin'],inputs=['origin'],
                       run=['{py}',worker,mode],makes=makes))
    plan = envelope('plan','plan-2',P)
    pins['plan'] = plan['pin']
    parent('stage','stage',['plan'])
    parent('rig','skeleton')
    parent('art','articulation',['rig'])
    parent('actor_binding', DB.OVS.AB.KIND, ['plan','stage','rig'])
    parent('motion','motion',['plan','stage','actor_binding','rig'])
    parent('camera','camera',['plan','stage','motion','actor_binding','rig'])
    parent('shots','shot-plan',['plan','stage','motion'])
    parent('xsheet','xsheet',['plan','motion','shots'])
    parent('picture_plan','picture-plan',['motion','camera','xsheet','rig'])
    project = dict(name='metadata',fps=profile['rates'],render_mode=profile['render_mode'],stages=stages)
    selected = ['stage','motion','camera','xsheet','picture_plan','rig']
    q = dict(id='guide',mode=DB.GW.NUMERICAL_MODE,inputs=selected,needs=selected+['art'],
             params=dict(output_id='guide',scoped=True))
    project = DG.extend(project,[q],home)['project']
    scopes = {k:pins[k] for k in ('plan','stage','motion','camera','xsheet','picture_plan',
                                  'actor_binding','shots')}
    inputs = {k:pins[k] for k in selected[:4]}
    inputs['plan'] = pins['picture_plan']
    samples = scene['clock']['native_samples']
    frames = []
    for i in range(samples-1):
        uses = [dict(rate=str(r),frame=i//(240//r)) for r in profile['rates'] if i%(240//r)==0]
        if uses:
            shot = next(s for s in scene['shots'] if s['native_range'][0]<=i<s['native_range'][1])
            frames.append(dict(i=i,shot=shot['id'],uses=uses))
    pins['code'] = pin('code','code')
    g = dict(format=DB.GW.NG.FORMAT,version=DB.GW.NG.RULES,authority=DB.GW.AUTH,production_eligible=False,
             numerical_guide_approved_inputs=True,scope=dict(full_export_union=True,input=None,
                 ranges=[dict(shot=s['id'],i=s['native_range']) for s in scene['shots']]),
             canvas=[64,64],clock=dict(hz=[240,1],samples_n=samples),frames=frames,
             registered_scope=dict(selected=[pins[k] for k in sorted(selected)],
                                   guards=[pins['art'],pins['code']]),ordinary_scene_scope=scopes,
             inputs=inputs,skeletons={scene['actors'][0]:pins['rig']})
    guide = envelope('guide',DB.GW.NUMERICAL_KIND,g)
    pins['guide'] = guide['pin']
    return dict(project=project,home=home,profile=profile,scene=scene,current_pins=pins,
                plan=plan,guide=guide,request_roots=requests,backend=backend,capability=capability)


class Tests(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare

    def fixture(self, scenes=F.B):
        home = self.home()
        spec,_ = F.fixture(home,scenes)
        factory = spec['factory']
        profile = F.load(factory['typed_scene_design_profile'])
        factory['typed_scene_design_profile'] = F.ref(home,'choices-profile.json',dict(profile,production=PROFILE))
        report,args = self.prepare(home,spec)
        _,_,current = APP.prepared(*args)
        ref = report['outputs']['department-orders.json']
        self.assertEqual(ref['sha256'],current['department_orders_sha256'])
        orders = F.load(ref)
        fs=F.load(report['outputs']['factory-spec.json'])
        expected=DB.preview_roster(orders['scenes'][0],orders['profile'])
        self.assertEqual([F.load(r) for r in fs['preview_requests']],list(expected['source_requests'].values()))
        self.assertEqual(len(fs['preview_requests']),6)
        for entry in report['department_stage_setup']['scenes']:
            self.assertEqual(len(entry['preview']['instances']),66)
            self.assertFalse(entry['preview']['execution_authorized'])
        text = (home/'source.txt').read_text(encoding='utf-8')
        pair = spec['reader_pair']
        raw = [Path(pair[k]['path']).read_bytes() for k in ('first','second')]
        comparison = RD.compare(text,raw,F.load(pair['register']),review=F.load(spec['reading_review']))
        assembly = SA.compile(story.text_source(text,'typed story'),comparison['reading'])
        return metadata(home,orders['profile'],orders['scenes'][0],assembly['scenes'][0]['plan'])

    def test_entry_and_all_repeated_graph_declarations(self):
        results = []
        for story_input in (F.A,F.B):
            args = self.fixture(story_input)
            old = PC.digest(args['project'])
            batch = DB.preview(**args)
            self.assertEqual(old,PC.digest(args['project']))
            self.assertFalse(any(batch[k] for k in ('can_execute','provider_authorized',
                                                     'media_authorized','production_ready','production_release')))
            graph, bound = batch['project'],batch['bindings']
            self.assertEqual((len(bound),batch['repeated_roles']),(66,48))
            expected = 18 + 16*sum(batch['frame_counts'].values())
            self.assertEqual(len(batch['requests']),expected)
            self.assertEqual(batch['declaration_count'],expected)
            stages = {s['id']:s for s in graph['stages']}
            results.append(set(i for ids in bound.values() for i in ids))
            self.assertEqual(len(results[-1]),expected)
            for q in batch['requests']:
                self.assertEqual(RUN.coordinator_mode(stages[q['id']]),q['mode'])
            for rate in (24,48,60):
                frames = batch['frame_counts'][rate]
                self.assertEqual(frames,(args['scene']['clock']['native_samples']-1)//(240//rate))
                for pose in ('physical','drawing'):
                    tag = '@'+str(rate)+':'+pose
                    def ids(name):
                        return bound['preview-'+name+tag]
                    plan,run = ids('technical-plan')[0],ids('render-execution')[0]
                    for n in range(frames):
                        rb = [ids(k)[n] for k in ('rgba','labels','depth','joints')]
                        for i in rb:
                            self.assertEqual(stages[i]['inputs'],[plan,run])
                            self.assertEqual(stages[i]['makes'][0]['frames'],[n,n])
                        align = ids('alignment')[n]
                        self.assertEqual(stages[align]['department'],'visual-qc')
                        self.assertEqual(stages[align]['inputs'],[plan,run,*rb])
                        for mode in ('visual-job','visual-observation','visual-judgement'):
                            st = stages[ids(mode)[n]]
                            self.assertFalse(st['guard_inputs'])
                            self.assertIn(rb[0],st['inputs'])
                            self.assertFalse(set(st['inputs']) & {*rb[1:],align})
                    accept = stages[ids('acceptance')[0]]
                    self.assertEqual(accept['department'],'visual-qc')
                    self.assertEqual(accept['inputs'],[plan,*ids('alignment'),*ids('visual-judgement')])
            _,out,_,_,chosen,_ = PC.project_structure(graph,PL.POLICY,DG.ROOT,args['home'])
            owners = {o['id']:(s,o) for s,outputs in out.items() for o in outputs}
            self.assertEqual(len(batch['acceptance_guard_ids']),6)
            VR.preview_sources(batch['acceptance_guard_ids'],'guide',owners,lambda i:chosen[owners[i][0]])
        self.assertFalse(results[0] & results[1])

    def test_resume_and_malicious_same_guide_declarations(self):
        args = self.fixture()
        batch = DB.preview(**args)
        graph = batch['project']
        resumed = DB.preview(**dict(args,project=graph,request_roots=args['request_roots'][::-1]))
        self.assertEqual(resumed['requests'],[])
        self.assertEqual(resumed['bindings'],batch['bindings'])
        # Prefix replay checks the first multi-use group's exact edges without
        # regenerating or executing any actual preview worker.
        bound = batch['bindings']
        job = bound['preview-visual-job@24:physical'][0]
        prefix = graph['stages'][:next(n for n,s in enumerate(graph['stages']) if s['id']==job)+1]
        def reject(stages):
            bad = dict(graph,stages=stages)
            with self.assertRaises(ValueError):
                DB.preview(**dict(args,project=bad))
        label = bound['preview-labels@24:physical'][0]
        reject([*prefix[:-1],dict(prefix[-1],needs=prefix[-1]['needs']+[label],guard_inputs=[label])])
        swapped = copy.deepcopy(prefix)
        row = next(s for s in swapped if s['id']==bound['preview-rgba@24:physical'][0])
        row['makes'][0]['frames'] = [1,1]
        reject(swapped)
        wrong = copy.deepcopy(prefix)
        wrong[-1]['makes'][0]['fps'] = 48
        reject(wrong)
        changed = copy.deepcopy(prefix)
        a = next(s for s in changed if s['id']==bound['preview-alignment@24:physical'][0])
        for key in ('inputs','needs'):
            a[key][a[key].index(label)] = bound['preview-labels@24:physical'][1]
        reject(changed)
        alias = dict(prefix[-1],id='duplicate')
        alias['makes'] = DG.declaration(DB.PV.JOB,'duplicate',dict(output_id='duplicate',fps=24,
            frame=0,shot=prefix[-1]['makes'][0]['shot']))[2]
        reject([*prefix,alias])

    def test_source_evidence_and_guide_clock_block(self):
        args = self.fixture()
        pins = args['current_pins']
        roots = args['request_roots']
        for change in (dict(backend=None),dict(capability=None),dict(guide=None),dict(plan=None),
                       dict(request_roots=roots[:-1]),dict(request_roots=roots+[roots[0]]),
                       dict(request_roots=[dict(roots[0],raw=roots[0]['raw']+b' '),*roots[1:]]),
                       dict(project=dict(args['project'],fps=[24])),
                       dict(current_pins=dict(pins,code=dict(pins['code'],fp='4'*64))),
                       dict(current_pins=dict(pins,art=dict(pins['art'],version=2)))):
            with self.assertRaises(ValueError):
                DB.preview(**dict(args,**change))
        for fault in ('missing','duplicate','shot','rate','guard','foreign','oversize'):
            g = W.exact_json(args['guide']['raw'],'inert guide')
            if fault=='missing':
                g['frames'].pop()
            elif fault=='duplicate':
                g['frames'].append(g['frames'][0])
            elif fault=='shot':
                g['frames'][0]['shot'] = 'different'
            elif fault=='rate':
                g['frames'][0]['uses'][0]['rate'] = '60'
            elif fault=='guard':
                g['registered_scope']['guards'].pop(0)
            elif fault=='foreign':
                g['ordinary_scene_scope']['motion']['fp'] = '5'*64
            else:
                g['canvas'] = [3840,2160]
            new = envelope('guide',DB.GW.NUMERICAL_KIND,g)
            with self.assertRaises(ValueError):
                DB.preview(**dict(args,guide=new,current_pins=dict(pins,guide=new['pin'])))
        scene = copy.deepcopy(args['scene'])
        next(r for r in scene['orders'] if r['role']=='cel-jobs')['dependencies']['guards'].pop()
        with self.assertRaisesRegex(ValueError,'guards'):
            DB.preview(**dict(args,scene=scene))

    def test_registered_waits_for_real_guide_without_opening_a_source(self):
        args = self.fixture()
        profile = dict(args['profile'],source_mode='chapter-package')
        P = W.exact_json(args['plan']['raw'],'fixture plan')
        key = args['scene']['scene']
        local = DB.DW.local(P,profile,key,{},projected=True)
        orders = DB.DO._scene(local,P,profile,[dict(panel='fixture')])
        continuation = dict(can_execute=False, production_release=False, project=args['project'],
                            production_profile=PROFILE,department_orders={key:orders},
                            scenes=[dict(scene=key,plan='plan',guide='guide')],requests=[],holds=[])
        work = dict(scene_scope=dict(scenes=[dict(scene=key)]))
        def forbidden(*a):
            self.fail('looked up source before current guide exists')
        result = DB.registered(continuation,args['home'],work,dict(plan=args['plan']['pin']),
                               {},{},forbidden,forbidden)
        self.assertEqual(result['requests'],[])
        report = result['preview_stage_setup'][key]
        self.assertEqual(report['status'],'HELD')
        self.assertIn('guide',report['reason'])
        self.assertEqual(report['acceptance_guard_ids'],[])
        self.assertEqual(len(report['roster']['instances']),66)


if __name__=='__main__':
    unittest.main(verbosity=2)
