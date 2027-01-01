"""Original source recommendation controls; no actual media/provider/keys."""
import copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
import render.native_raster_worker
from studio import renderer_profile_advice as A
from regress.f5_source_plan_effects import make,entity,event,ref
H='a'*64

def fixture(k):
    if k==0:
        t='A clerk waits in a room.'
        rs=[entity('clerk',1,'A clerk','person','clerk'),entity('room',1,'a room','place','room'),event('wait',1,'waits','wait','clerk',places=[['in','room']],already=True)]
    elif k==1:
        t='A gardener waits near a pot in a yard. The gardener looks at the pot.'
        rs=[entity('gardener',1,'A gardener','person','gardener'),entity('pot',1,'a pot','thing','pot'),entity('yard',1,'a yard','place','yard'),event('wait',1,'waits','wait','gardener',target='pot',places=[['near','pot'],['in','yard']],already=True),ref('p2',2,'The gardener','gardener'),ref('t2',2,'the pot','pot'),event('look',2,'looks','look','gardener',target='pot',places=[['at','pot']])]
    else:
        t='A clerk waits in a room. The room darkens.'
        rs=[entity('clerk',1,'A clerk','person','clerk'),entity('room',1,'a room','place','room'),event('wait',1,'waits','wait','clerk',places=[['in','room']],already=True),ref('r2',2,'The room','room'),event('dark',2,'darkens','darken','world')]
    r,p=make(t,rs);s=p['source'];pins={x:dict(id=x,kind=x,version=1,fp=H,sha256=H) for x in A.ROLES}
    intent=dict(format=A.INTENT,source_plan=pins['plan-2'],source_mode='typed-text',audio_mode='wordless',sound_mode='procedural',character_mode='native-generated',rates=[24,48,60],requested_render_mode='automatic',optical_needs=[])
    return s,r,p,intent,pins

def recommendation(f,**kw):return A.recommend(*f,source_mode='typed-text',rates=f[3]['rates'],**kw)

class Tests(unittest.TestCase):
    def test_two_source_recommendations(self):
        for k,mode in ((0,'bloodshot'),(1,'ordinary-prop')):
            f=fixture(k);d=recommendation(f)
            self.assertEqual(d['recommended_profile'],mode);self.assertFalse(d['profile_selected']);self.assertFalse(d['spending_authorized'])
            roles=d['compatible_canonical_work_order']['required_roles']
            self.assertEqual('ordinary-prop-ledger' in roles,k==1)
            self.assertEqual('layer-ledger' in roles,k==0)
            print('PROFILE',k,mode,len(roles),flush=True)
    def test_optical_explicit_source_need(self):
        f=fixture(0);f[3]['requested_render_mode']='optical'
        d=recommendation(f,optical_owner_review=True);self.assertIsNone(d['recommended_profile'])
        f=fixture(2);scope=A.source_scope(*f[:3]);self.assertTrue(scope['source_light_depth_needs'])
        f[3].update(requested_render_mode='optical',optical_needs=scope['source_light_depth_needs'])
        self.assertIsNone(recommendation(f)['recommended_profile'])
        d=recommendation(f,optical_owner_review=True);self.assertEqual(d['recommended_profile'],'optical');self.assertFalse(d['media_authorized'])
        bad=copy.deepcopy(f);bad[3]['optical_needs'][0]['event']='foreign'
        with self.assertRaises(ValueError):recommendation(bad,optical_owner_review=True)
        f=fixture(1);f[3]['rates']=[24];d=recommendation(f);self.assertEqual(d['recommended_profile'],'ordinary-prop');self.assertIsNone(d['compatible_canonical_work_order']);self.assertTrue(d['holds'])
    def test_registered_advice(self):
        import tempfile,keys,os
        from unittest.mock import patch
        from manifest import Manifest
        from gateset import Ctx,run_gates,witness_rows
        from studio import source_normalization as SN,run as RUN,policy as POL
        import gateset
        for k,mode in ((0,'bloodshot'),(1,'ordinary-prop'),(2,'optical')):
            src,r,p,intent,_=fixture(k)
            with tempfile.TemporaryDirectory() as t:
                h=Path(t).resolve()/'project';h.mkdir();trust,sign=keys.make(h.parent/'keys',{'fixture-owner':'owner'})
                m=Manifest(h/'manifest.json',project='source-profile-fixture',trust=trust)
                project=dict(name=m.project,fps=[24,48,60],stages=[])
                def put(id,kind,d,parents=(),draft=False):
                    f=h/(id+'.json');f.write_bytes(d if isinstance(d,bytes) else A.W.canon(d)+b'\n');m.register(id,kind,f.name,parents=parents,draft=draft);return Ctx(ROOT,project,f,m=m,id=id)
                put('source','story-source',src);put('reading','story-reading',r,['source']);put('plan','plan-2',p,['source','reading'])
                intent['source_plan']=A.PC.pin(m.d['artifacts']['plan'])
                if k==2:intent.update(requested_render_mode='optical',optical_needs=A.source_scope(src,r,p)['source_light_depth_needs'])
                put('intent','data',intent);m.source('DISPOSABLE original source profile fixture',True,sign['fixture-owner'])
                if k==2:
                    # Exact disposable owner opt-in to advisory profile, not
                    # an actual execution/spend/media permission.
                    m.record('intent',A.OWNER,'PASS',A.optical_decision(intent,intent['source_plan']),A.OWNER_RULE,by=sign['fixture-owner'])
                ids=['source','reading','plan','intent'];o=A.declaration('advice')
                project['stages'].append(dict(id='advice-stage',diagnostic=True,run=['{py}',A.WORKER,A.KIND],inputs=ids,guard_inputs=[],makes=[o]))
                path=h/'.staging'/('fixture-'+str(os.getpid()))/'advice-1';path.mkdir(parents=True)
                # Only independently approved upstream reader/machine
                # standing is simulated. Actual plan, source grant,
                # manifest and stage output/gate replay are ordinary.
                with patch.object(A.PC,'approved'),patch.object(SN,'source_gate',return_value=[dict(rule='SN-01',verdict='PASS')]),patch.object(SN,'reading_gate',return_value=[dict(rule='SN-02',verdict='PASS')]):
                    self.assertEqual(RUN.coordinator_mode(project['stages'][-1]),A.KIND)
                    receipt=RUN.coordinator_call(A.KIND,m,project,ids,[],path,declared=o,approved_media=False);self.assertTrue(receipt['must_register_draft'])
                    raw=(path/o['path']).read_bytes();c=put('advice',A.KIND,raw,ids,draft=True)
                    self.assertEqual([x['verdict'] for x in A.gate(c)],['PASS','NEEDS REVIEW']);d=A.SP.CEL.read(c.file)
                    self.assertEqual(run_gates(m,'advice',POL.POLICY,c)['renderer-advice'],'NEEDS REVIEW')
                    a=m.d['artifacts']['advice'];self.assertEqual([x['verdict'] for x in witness_rows(m,'advice',a['version'],a['fp'],'renderer-advice',A.RULES)],['PASS','NEEDS REVIEW'])
                    self.assertEqual(d['recommended_profile'],mode);self.assertFalse(d['profile_selected'])
                    bad=copy.deepcopy(d);bad['profile_selected']=True
                    c=put('advice',A.KIND,bad,ids,draft=True);self.assertEqual(A.gate(c)[0]['verdict'],'FAIL')
                    c=put('advice',A.KIND,raw,ids,draft=False);self.assertEqual(A.gate(c)[0]['verdict'],'FAIL')
                    c=put('advice',A.KIND,raw,ids,draft=True)
                    intent['rates']=[24];put('intent','data',intent);self.assertFalse(m.source_ok())
                    self.assertNotEqual(A.gate(c)[0]['verdict'],'PASS')
    def test_ordinary_route_declaration(self):
        from studio import run as RUN,department_graph as DG,studio_app as APP,policy as POL
        import gateset,registry
        o=A.declaration('advice');ids=['source','reading','plan','intent']
        st=dict(id='advice-stage',department='render',diagnostic=True,run=['{py}',A.WORKER,A.KIND],inputs=ids,makes=[o])
        self.assertEqual(DG.declaration(A.KIND,'advice-stage',{'output_id':'advice'}),(A.WORKER,'render',[o]))
        self.assertEqual(RUN.coordinator_mode(st),A.KIND);self.assertIn(A.KIND,RUN.CODE_GUARD_MODES)
        self.assertNotIn(A.KIND,RUN.MEDIA_MODES);self.assertFalse(RUN.media_stage(st))
        self.assertNotIn(A.KIND,RUN.PRIVATE_GATE_READ_MODES)
        self.assertTrue(APP.verify_data_graph({'stages':[st]}))
        self.assertEqual(gateset.routed(A.KIND,'renderer-advice')[0],A.gate)
        self.assertEqual(POL.POLICY['gates'][A.KIND],{'renderer-advice':A.RULES})
        for change in (dict(diagnostic=False),dict(guard_inputs=['extra']),dict(inputs=ids[:-1]),dict(inputs=ids+['plan']),dict(cwd='elsewhere'),dict(makes=[dict(o,kind='film')]),dict(run=['{py}',A.WORKER,A.KIND,'--media'])):
            bad=dict(st,**change)
            with self.assertRaises(ValueError):RUN.coordinator_mode(bad)
            with self.assertRaises(ValueError):APP.verify_data_graph({'stages':[bad]})
        for r in A.REGISTRY:
            self.assertFalse(registry.checker_problem(r))
            self.assertTrue(all(not registry.test_exists(ref) for ref in r['controls']+r['faults']))
    def test_code_only(self):
        self.assertFalse(A.stage_metadata(None,None,None,[],[],None,None)['profile_selected'])
        with self.assertRaises(ValueError):A.stage_metadata(None,None,None,[],[],Path('/invalid'),None)
    def test_later_native_prop(self):
        import gateset
        from render import prop_render_work as PRW
        from regress.f_prop_render_work import fixture as pr_fixture
        s,r,p,intent,pins=fixture(1)
        S,M,C,X,P,T,L,_,parents,refs=pr_fixture('pot',dict(kind='box',size=[.2,.3,.2]))
        n=p['timing']['frames']*10+1
        S.update(source=dict(plan_sha256=p['plan_sha256']),objects=[dict(id='wall',static=True,p=[0,0,0],q=[1,0,0,0])],surfaces=[M['surfaces'][-1]],requests=[])
        M['samples_n']=n;M['parents']['stage']=A.W.sha(A.W.canon(S));actor='gardener'
        M['samples']=[dict(i=i,actors={actor:dict(joints={'a':[0,0,6],'b':[0,.2,6]})}) for i in range(n)];M['skeletons']={actor:{}}
        for o in M['objects']:
            if o['id']=='pot':o['static']=True;o['transforms']=[o['transforms'][0]]
        T['samples_n']=n;T['inputs']['motion_sha256']=A.W.sha(A.W.canon(M));T['props'][0]['samples']=[dict(i=i,state=dict(mode='rest',owner=None,attachment=None,source='original synthetic fixture')) for i in range(n)]
        sh=[dict(id=x['id'],i=[q*10 for q in x['f']]) for x in p['shots']]
        cam=copy.deepcopy(C['samples']['shot'][0]);C.update(samples_n=n,parents=dict(stage_sha256=A.W.sha(A.W.canon(S)),motion_sha256=A.W.sha(A.W.canon(M))),shots=sh,samples={x['id']:[dict(cam,i=i) for i in range(*x['i'])] for x in sh})
        P.update(shots=sh,actors={actor:dict(parts=[dict(id=actor+'.head',bone=['a','b'],width=.12)])})
        X.update(shots=sh,drawings={actor:[dict(id='hold-'+x['id'],shot=x['id'],i=x['i'][0],until=x['i'][1]) for x in sh]},rates={})
        for rate in P['fps']:
            X['rates'][str(rate)]=dict(frames=[dict(n=i//(240//rate),i=i,shot=x['id'],show={actor:'hold-'+x['id']}) for x in sh for i in range(*x['i'],240//rate)])
        L['locations'][0]['states']=[dict(i=i,id='day',weather='calm',lighting='day') for i in range(n)];L['shots']=[dict(id=x['id'],location='room') for x in sh]
        refs={k:dict(id=k,kind=k,version=1,fp=H,sha256=H) for k in ('stage','motion','layout','tracks','picture')}
        w=PRW.plan(S,M,C,X,P,T,L,[],parents,refs)
        later=A.later_scope(p,S,M,T,L,P,w,refs);self.assertEqual(later['tracked_props'],['pot']);self.assertGreater(later['unresolved_work_uses'],0)
        d=recommendation((s,r,p,intent,pins),later=later);self.assertEqual(d['recommended_profile'],'ordinary-prop');self.assertTrue(d['holds'])
        print('LATER',later['native_use_count'],later['unresolved_work_uses'],flush=True)
        # Exact later registered metadata witness: PRW's actual media gate
        # is deliberately not invoked. Only its current in-process replay
        # standing is simulated for this original data-only fixture.
        import tempfile,keys
        from manifest import Manifest
        from gateset import Ctx
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()/'project';h.mkdir();trust,sign=keys.make(h.parent/'keys',{'fixture-owner':'owner'})
            m=Manifest(h/'manifest.json',project='later-profile-fixture',trust=trust)
            def put(id,kind,d,parents=()):
                f=h/(id+'.json');f.write_bytes(A.W.canon(d)+b'\n');m.register(id,kind,f.name,parents=parents);return A.PC.pin(m.d['artifacts'][id])
            put('plan','plan-2',p);refs={}
            refs['stage']=put('stage','stage',S,['plan']);refs['motion']=put('motion','motion',M,['stage'])
            refs['tracks']=put('tracks','actor-state-tracks',T,['motion','stage'])
            refs['layout']=put('layout','background-layout',L,['motion'])
            refs['picture']=put('picture','picture-plan',P,['motion'])
            w1=PRW.plan(S,M,C,X,P,T,L,[],parents,refs)
            put('work',PRW.KIND,w1,['stage','motion','tracks','layout','picture']);m.source('DISPOSABLE original native prop work metadata fixture',True,sign['fixture-owner'])
            c=Ctx(ROOT,dict(name=m.project),m.path,m=m,id=None);rec={i:(m.file(i),v) for i,v in m.d['artifacts'].items()}
            with self.assertRaises(A.PC.Hold):A.current_prop_work(m,c,rec,'work','plan')
            witness=[dict(rule='PRW-01',verdict='PASS',units=[r['job'] for r in w1['rows']]),dict(rule='PRW-02',verdict='NEEDS REVIEW')]
            with patch('gateset.witness_rows',return_value=witness):
                now=A.current_prop_work(m,c,rec,'work','plan');self.assertEqual(now['unresolved_work_uses'],later['unresolved_work_uses'])
            wrong=copy.deepcopy(witness);wrong[0]['units'].pop()
            with patch('gateset.witness_rows',return_value=wrong):
                with self.assertRaises(ValueError):A.current_prop_work(m,c,rec,'work','plan')
        for fault in ('row','scope','track','shot','holds'):
            z=copy.deepcopy(w);ss=copy.deepcopy(S);m=copy.deepcopy(M);t=copy.deepcopy(T);pic=copy.deepcopy(P)
            if fault=='row':z['rows'].pop()
            elif fault=='scope':z['inputs']['motion']['version']+=1
            elif fault=='track':t['props'][0]['samples'].pop()
            elif fault=='shot':pic['shots'][0]['i'][1]-=1
            elif fault=='holds':z['holds']=[]
            with self.subTest(fault=fault),self.assertRaises(ValueError):A.later_scope(p,ss,m,t,L,pic,z,refs)
if __name__=='__main__':unittest.main(verbosity=2)
