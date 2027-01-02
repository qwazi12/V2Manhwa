"""Prop-scene metadata and real closed declaration tests. The dependency
prefix is inert. No renderer, authorization, observer, signatures or media.
"""
import copy
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT),str(ROOT/'studio')]
from regress.source_fixture_helpers import pin
from regress import character_setup as F
from studio import chapter_frame_requests as FR, typed_layer_requests as layers
from studio import production_contract as PC, department_graph as DG, run as RUN
from render import ordinary_prop_scene_bridge as SB


def scene(key='local',offset=0,count=2):
    shots = []
    for n in range(count):
        a,b = n*20,(n+1)*20
        exports = {str(r):[(offset+t)//(240//r) for t in (a,b)] for r in PC.RATES}
        shots.append(dict(id=key+str(n),native_range=[a,b],
                          editorial_native_range=[offset+a,offset+b],exports=exports))
    return dict(scene=key,shots=shots,clock=dict(editorial_offset_native=offset,
                native_samples=20*count+1,rates=list(PC.RATES)))


def fixture(home,s):
    """Inert structural parents. Exercise the real render, ledger, candidate,
    independent use and complete-proof declaration schemas without execution.
    """
    stages,pins,requests = [],{},[]
    def parent(i,k):
        stages.append(dict(id=i,department='layout',needs=[],
                      run=['{py}','studio/project_factory.py','fixture'],
                      makes=[dict(id=i,kind=k,path=i+'.json')]))
        pins[i] = pin(i,k)
    def stage(i,mode,inputs,guards=(),**params):
        requests.append(dict(id=i,mode=mode,needs=[*inputs,*guards],inputs=inputs,
                             params=dict(output_id=i,**params)))
        pins[i] = pin(i,'renderrequest' if mode==FR.RP.MODE else mode)
    f = str(home/'observer.json')
    raw = PC.canon(dict(fixture='inert'))
    Path(f).write_text(raw.decode('utf8'),encoding='utf8',newline='')
    if Path(f).read_bytes()!=raw:
        raise ValueError('observer fixture changed')
    source = dict(id='source',department='intake',kind=SB.NRA.CAP,files=[f],
                  assets={f:{'sha256':PC.sha(raw),'is':'inert JSON'}})
    stages.append(source)
    cap = PC.source_outputs(source,home,FR.PL.POLICY,DG.ROOT)[0]['id']
    pins[cap] = pin(cap,SB.NRA.CAP,PC.sha(raw))
    local = dict(prop_count=1,packs=['pack'])
    for name,k in [('motion','motion'),('camera','camera'),('xsheet','xsheet'),('picture','picture-plan')]:
        local[name] = name
        parent(name,k)
    parent('pack','asset-pack')
    for name,k in zip(FR.GUARDS,('prop-continuity-production','approved-native-state-join',
            'source-performance-requirements','source-reaction-scope','native-obligation-intent',
            SB.PC.RETURN_KIND,'background-observation')):
        local[name] = name
        parent(name,k)
    parent('chapter','approved-chapter-global-source-scope')
    stage('request',FR.RP.MODE,['motion','camera','xsheet','picture','pack'],
          [*FR.GUARDS,'chapter'],scoped=True)
    for i,k in [('work',SB.PR.PW.KIND),('layers',SB.PR.PLS.KIND),('base',layers.RASTER),
                ('prop','prop-layer-rgba'),('backend',SB.RT.KIND),('job',SB.OPA.JOB),
                ('capture',SB.OPA.ACQ),('force',SB.OPA.NF.KIND)]:
        parent(i,k)
    stage('raster',SB.PR.KIND,['request','work','layers'])
    stage('ledger',SB.LED.KIND,['request','raster','base','prop'])
    stage('recipe',SB.PP.SCENE,['request','raster','ledger'])
    stage('candidate',SB.PP.CANDIDATE,['request','raster','ledger','recipe','backend'])
    def named(i):
        ref = dict(pins[i])
        ref['fingerprint'] = ref.pop('fp')
        return ref
    inputs = dict(movement=named('motion'),camera=named('camera'),xsheet=named('xsheet'),
                  layerplan=named('picture'),designs=[named('pack')])
    rates = {}
    for r,rows in FR.clocks(s).items():
        rates[r] = dict(fps=[int(r),1],frames_n=len(rows),
                        frames=[dict(n=v['n'],shot=v['shot'],i=v['i']) for v in rows])
    q = dict(format=SB.RQ.FORMAT,version=SB.RQ.VERSION,inputs=inputs,size=[64,48],rates=rates)
    q['id'] = SB.RQ.digest(q)[:24]
    refs = dict(request=pins['request'],work=pins['work'],layer_scope=pins['layers'])
    raster = dict(format=SB.PR.RULES,profile=SB.PR.request_profile(dict(render_mode='ordinary-prop')),production_release=False,
                  provider_authorized=False,inputs=refs,frames=[])
    common = dict(request=pins['request'],prop_requests=pins['raster'],size=q['size'])
    ledger = dict(format=SB.LED.FORMAT,version=SB.LED.RULES,inputs=inputs,
                  rates={},production_release=False,**common)
    candidate = dict(format=SB.PP.RULES,kind=SB.PP.CANDIDATE,ledger=pins['ledger'],
                     scene=pins['recipe'],backend=pins['backend'],rates=SB.PP.native_roster(q),
                     authority=SB.RT.AUTHORITY,**common)
    complete = dict(format=SB.OPA.RULES,kind=SB.OPA.ALL,candidate=pins['candidate'],
                    force_proof=pins['force'],holds=[],production_release=False,units=[])
    proofs = []
    for r,rows in candidate['rates'].items():
        ledger['rates'][r] = []
        for v in rows:
            n = v['n']
            v.update(path=r+'/f'+str(n)+'.png',image_sha256='a'*64,decoded_bgr_sha256='b'*64)
            clock = dict(rate=r,n=n,shot=v['shot'],i=v['i'])
            logical = 'prop.test'
            scope = dict(logical=logical,clock=clock,**refs)
            unit = dict(logical=logical,scope_sha256=SB.PC.digest(scope))
            raster['frames'].append(dict(clock=clock,props=[dict(scope=scope,**unit)]))
            ledger['rates'][r].append(dict(clock=clock))
            i = 'proof-'+r+'-'+str(n)
            stage(i,SB.OPA.PROOF,['job','capture'],clock=clock,logical=logical)
            proofs.append(i)
            complete['units'].append(dict(clock=clock,proof=pins[i],**unit))
    stage('complete',SB.OPA.ALL,['candidate','raster','force',*proofs])
    project = dict(name='inert',fps=list(PC.RATES),render_mode='ordinary-prop',stages=stages)
    doc = DG.extend(project,requests,home)['project']
    row = dict(id=s['scene']+':'+SB.ACQ,role=SB.ACQ,coordinator=SB.ACQ,many=True,applicable=True,
               department='visual-qc',kinds={SB.ACQ:1},order_sha256=PC.digest(s))
    return doc,row,local,pins,cap,[q,raster,ledger,candidate,complete]


class Entry(unittest.TestCase):
    home = F.Tests.home
    prepare = F.Tests.prepare

    def test_real_prepare_order_and_clocks_do_not_imply_prop_evidence(self):
        for story in (F.A,F.B):
            home = self.home()
            spec,_ = F.fixture(home,story)
            factory = spec['factory']
            profile = F.load(factory['typed_scene_design_profile'])
            profile['production'] = dict(audio_mode='wordless',sound_mode='procedural',
                                         character_mode='native-generated',render_mode='ordinary-prop',
                                         environment_mode='native-generated')
            factory['typed_scene_design_profile'] = F.ref(home,'choices-profile.json',profile)
            report,_ = self.prepare(home,spec)
            orders = F.load(report['outputs']['department-orders.json'])
            self.assertEqual(len(orders['scenes']),len(story))
            for s in orders['scenes']:
                FR.DS.contract(s,orders['profile'])
                row, = [r for r in s['orders'] if r['role']==SB.ACQ]
                self.assertEqual(row['coordinator'],SB.ACQ)
                for r,frames in FR.clocks(s).items():
                    self.assertEqual([v['i'] for v in frames],
                                     list(range(0,s['clock']['native_samples']-1,240//int(r))))
                self.assertFalse(s['props'])
                with self.assertRaisesRegex(ValueError,'actual local source props'):
                    FR._parents(({}, {}, {}, {}),dict(prop_count=0),None,None,{}, {})


class ChapterFrames(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name)
        self.load(scene())

    def load(self,s):
        self.s = s
        self.doc,self.row,self.z,self.pins,self.cap,self.docs = fixture(self.home,s)

    def propose(self,doc=None):
        doc = self.doc if doc is None else doc
        graph = FR._graph(doc,self.home)
        records = {i:dict(p,draft=False) for i,p in self.pins.items()}
        ids,stages = FR._parents(graph,self.z,'chapter',self.pins[self.cap],self.pins,records)
        frames = FR._packets(self.s,graph,ids,stages,self.pins,self.docs)
        return FR._declare(doc,self.home,self.row,ids,frames)

    def test_two_shots_exact_cuts_and_resume(self):
        doc,requests,outputs = self.propose()
        self.assertEqual(len(set(outputs)),22)
        clocks = [q['params']['clock'] for q in requests]
        self.assertEqual(clocks,[dict(rate=str(r),shot='local'+str(t//20),i=t,n=t//(240//r))
                                 for r in (24,48,60) for t in range(0,40,240//r)])
        for st in doc['stages'][-22:]:
            self.assertEqual(RUN.coordinator_mode(st),SB.ACQ)
            self.assertEqual(st['guard_inputs'],[])
            self.assertEqual(len(st['inputs']),9)
            self.assertFalse(set(st['inputs']).intersection(FR.GUARDS))
        self.assertEqual(self.propose(doc),(doc,[],outputs))
        del doc['stages'][-15]
        _,missing,recovered = self.propose(doc)
        self.assertEqual(missing,[requests[7]])
        self.assertEqual(outputs,recovered)

    def test_other_scene_uses_local_ticks(self):
        original = self.propose()[2]
        self.load(scene('next',40,1))
        _,requests,outputs = self.propose()
        self.assertTrue(set(outputs).isdisjoint(original))
        self.assertEqual(len(outputs),11)
        self.assertEqual([q['params']['clock']['i'] for q in requests],
                         [0,10,0,5,10,15,0,4,8,12,16])

    def test_swapped_or_missing_data_or_guards(self):
        for kind in ('request','candidate','complete'):
            with self.subTest(kind=kind),self.assertRaises(ValueError):
                doc = copy.deepcopy(self.doc)
                st = next(s for s in doc['stages'] if s['id']==kind)
                if kind=='request':
                    st['needs'].remove('prop_proof')
                    st['guard_inputs'].remove('prop_proof')
                else:
                    st['inputs'].remove('raster')
                    st['guard_inputs'].append('raster')
                self.propose(doc)
        self.pins[self.cap] = dict(self.pins[self.cap],sha256='0'*64)
        with self.assertRaises(ValueError):
            self.propose()

    def test_repeated_or_wrong_resumed_declaration(self):
        doc = self.propose()[0]
        old = doc['stages'][-1]
        for other in (doc['stages'][-2]['makes'][0],dict(old['makes'][0],shot='foreign')):
            changed = copy.deepcopy(doc)
            changed['stages'][-1]['makes'] = [SB.declaration(SB.ACQ,old['id'],SB.clock(other))]
            with self.assertRaises(ValueError):
                self.propose(changed)

    def test_missing_frame_wrong_use_or_foreign_parent(self):
        original = self.docs
        for fault in ('order','rate','tick','time','shot','use','scope','force','candidate','pin'):
            self.docs = copy.deepcopy(original)
            q,r,l,c,a = self.docs
            if fault=='order':r['frames'].reverse()
            if fault=='rate':del c['rates']['48']
            if fault=='tick':l['rates']['24'][0]['clock']=dict(l['rates']['24'][0]['clock'],i=10)
            if fault=='time':c['rates']['60'][0]['t_ns']=1
            if fault=='shot':c['rates']['48'][4]['shot']='local0'
            if fault=='use':a['units'].pop()
            if fault=='scope':a['units'][0]['proof']=a['units'][1]['proof']
            if fault=='force':a['force_proof']=dict(a['force_proof'],version=2)
            if fault=='candidate':a['candidate']=dict(a['candidate'],id='foreign')
            if fault=='pin':q['inputs']['movement']['version']=3
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.propose()

    def test_foreign_cut_or_clock(self):
        for fault in ('offset','gap','duplicate','outside'):
            self.s = scene()
            if fault=='offset':self.s['clock']['editorial_offset_native']=5
            if fault=='gap':self.s['shots'][1]['native_range'][0]=25
            if fault=='duplicate':self.s['shots'][1]['id']='local0'
            if fault=='outside':self.s['shots'][1]['exports']['60'][1]+=1
            with self.subTest(fault=fault),self.assertRaises(ValueError):
                self.propose()


if __name__=='__main__':
    unittest.main(verbosity=2)
