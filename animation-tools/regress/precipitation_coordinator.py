"""Actual fixed metadata weather author and source-native factory chain.
No image, audio, renderer, provider, media or signature.
"""
import copy,json,os,sys,tempfile,subprocess,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from world import precipitation_coordinator as C,precipitation_record as PR,precipitation_exposure as PPE,plan_world as PW,wind_adapter as WA,motion3_air as AIR
from studio import project_factory as PF,studio_app as APP
from motion import worker as W
from plan import planner,story,readings as RD
from f5_source_plan_effects import entity,event
import f6_motion as F
import run as RUN,gateset as GS,policy as PL
from manifest import Manifest
from f6_motion_worker import ENV,row,artifact
def raw(x):return W.canon(x,ascii=False)+b'\n'
def fixture(h,k):
    who='guard' if k==0 else 'mason';place='yard' if k==0 else 'terrace';text=f'A {who} waits in a {place}. Rain falls. Rain stops. Water drips.'
    records=[entity(who,1,'A '+who,'person',who),entity(place,1,'a '+place,'place',place),event('waiting',1,'waits','wait',who,places=[['in',place]]),event('rain',2,'Rain falls','rain','world'),event('stop',3,'Rain stops','rain_stop','world'),event('runoff',4,'Water drips','runoff','world')]
    def put(name,b):
        p=h/name;p.write_bytes(b if isinstance(b,bytes) else raw(b));return dict(path=str(p),sha256=W.sha(p.read_bytes()))
    sr=put('story.txt',text.encode());read=[];reg=RD.new_register(text);T='2026-12-31T00:00:00Z'
    for x in ('a','b'):
        r=copy.deepcopy(records)
        for z in r:
            z['id']=x+z['id']
            if 'actor' in z and z['actor']!='world':z['actor']=x+z['actor']
            if 'places' in z:z['places']=[[v,x+i] for v,i in z['places']]
        b=raw(dict(format=RD.FORMAT,reader=x,kind='person',recorded_as='fixture',made_at=T,source_sha256=RD.sha_bytes(text.encode()),records=r));read.append(b);RD.register(reg,b,text,T)
    pair=dict(first=put('reader-a.json',read[0]),second=put('reader-b.json',read[1]),register=put('read-register.json',reg))
    reading=RD.compare(text,read,reg)['reading'];src=story.text_source(text,'typed story');p=planner.make(src,reading=reading,delivery_rates=(24,48,60));pr=put('plan.json',p)
    who=p['characters'][0]['id'];sid=p['places'][0]['surfaces'][0]['id'];rp=Path(F.numeric_skeleton(h,'tall' if k==0 else 'small'));rig=dict(path=str(rp),sha256=W.sha(rp.read_bytes()))
    L=dict(people={who:dict(skeleton='rig',at=[0,0],surface=sid,facing=0)},surfaces={sid:dict(object='platform',friction=dict(value=.8,source='numeric fixture'),local=[[-6,0,-6],[-6,0,6],[6,0,6],[6,0,-6]])},objects=[dict(id='platform',static=True,p=[0,0,0],q=[1,0,0,0])],requests={a['id']:dict(target=dict(point=[0,0,0])) for a in p['actions'] if a['actor']==who})
    layout=put('layout.json',dict(format=W.LAYOUT,basis='rh-yup-m',unit='m',units=W.UNITS,source='explicit numeric source fixture only',plan_sha256=pr['sha256'],plan_semantic_sha256=p['plan_sha256'],layout=L))
    stage=F.ST.from_plan(p,L);m,why=F.S.solve(stage,{'rig':str(rp)});assert m is not None,why
    for v in m['skeletons'].values():v['path']='skeleton.json'
    N=m['samples_n'];a,b=AIR.anchor_rows(AIR.MotionClock.from_motion(m),m,dict(actor=who,joint='head'))[:2];dv=[(b[j]-a[j])*240 for j in range(3)]
    D=dict(format=PW.FORMAT,plan_sha256=pr['sha256'],stage_sha256=W.sha(W.canon(stage)+b'\n'),
        actors={who:[dict(i=[0,N-1],condition='healthy',intent='explicit fixture waiting',attention=dict(kind='point',point_m=[0,1.4,2]),breathing=True,still_reason='waiting',source='synthetic fixture')]},props={},
        air=dict(source='explicit diagnostic air independent of actor response',scope=[dict(id=who+'-hair',kind='hair',mode='tether',anchor=dict(actor=who,joint='head'),source='numeric material fixture',source_sha256='1'*64,fixture=True)],gravity_mps2=[0,-9.81,0],field=dict(source='explicit calm field fixture',samples=[dict(i=i,velocity_mps=[0,0,0]) for i in range(N)]),entities=[dict(id=who+'-hair',kind='hair',mode='tether',anchor=dict(actor=who,joint='head'),material_source='numeric material fixture',mass_kg=.025,drag_kg_s=.1,length_m=.2,rest_world=[0,-1,0],stiffness_N_m=.4,damping_kg_s=.1,initial_tip_offset_m=[0,-.2,0],initial_tip_velocity_mps=dv,exposure=dict(source='numeric exposure',samples=[dict(i=i,factor=1.) for i in range(N)]))],coverage=[dict(id=x['id'],effects=[who+'-hair'] if x['id']==who else [],source='numeric independent effect inventory',fixture=True,none_reason='fixture rigid set') for x in stage['people']+stage['things']+stage['objects']]))
    dref=put('directives.json',D)
    rb=Path(pr['path']).read_bytes();sb=W.canon(stage)+b'\n';mb=F.S.text(m).encode();db=Path(dref['path']).read_bytes()
    world=PW.compile_world(rb,sb,db,{k:W.sha(v) for k,v in zip(('plan','stage','directives','motion'),(rb,sb,db,mb))},motion_bytes=mb,diagnostic=True)
    assert world['status']=='BLOCKED' and world['actor_state_plan'] is None and world['air_spec'] is not None,world['unresolved']
    assert all(q['lane'] in ('actor','air-review') for q in world['unresolved']),world['unresolved']
    assert PW.serialized_outputs(world,'air-roster')
    wind=put('wind-author.json',dict(format='wind-authoring-1',source='explicit numeric independent native field',commit='1'*40,motion_sha256=WA.digest(m),field_sha256=WA.digest(D['air']['field']),events=[],gusts=[],ramps=[]))
    by={x['event']:x for x in p['actions'] if x['role']=='told'};schedule=[dict(event=e['event'],i=p['timing']['actions'][by[e['event']]['id']]['effect']*10,source=e['source'],rate_kg_m2_s=.02 if e['verb']=='rain' else 0.) for e in p['reader']['source_effects']]
    weather=dict(format='precipitation-authoring-1',spec=dict(format='precipitation-spec-1',authority='AUTHOR_INFERRED_CANDIDATE',source_assumption='numeric authored finite collector only',receiver_surface=sid,receiver_model='finite-horizontal-open-column-collector',receiver_material=dict(name='stone',source='numeric engineering author fixture',model='impermeable-retained-water-candidate'),emitter=dict(bounds_xz_m=[2,2,3,3] if k==0 else [-.1,-.1,.1,.1],height_above_receiver_m=2.5,cells_xz=[1,1],emit_every_ticks=10,initial_velocity_mps=[0,-.5,0],source='numeric author fixture'),drop=dict(material='liquid-water',material_source='numeric material fixture',representative_mass_kg=.00001,drag_kg_s=.00005),gravity_mps2=[0,-9.81,0],initial_receiver_kg=0.,schedule=schedule,drain=dict(model='first-order-retained-water-outlet',surface=sid,outlet_m=[0,0,0],rate_s_inv=.6,source='numeric engineering outlet candidate')))
    ar=put('weather-author.json',weather)
    spec=dict(format=PF.FORMAT,name='weather-'+str(k),source=dict(format='typed-text',ref=sr),plan=pr,reader_pair=pair,metric_layout=layout,skeletons={'rig':dict(rig=rig)},world_directives=dref,wind_authoring=wind,precipitation_authoring=ar,fps=[24,48,60])
    return spec,world,weather,stage,m

class Cases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.fixtures=[]
        for k in (0,1):
            h=Path(cls.tmp.name).resolve()/str(k);h.mkdir();s,w,a,_,_=fixture(h,k);cls.fixtures.append((h,s,w,a))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_actual_fixed_modes_and_factory(self):
        for k,(h,s,w,a) in enumerate(self.fixtures):
            report=PF.create(raw(s),W.sha(raw(s)),h);p=report['project'];APP.verify_data_graph(p);self.assertTrue(report['production_blocking'])
            selected={z['id']:z for z in p['stages']}
            self.assertTrue(all(RUN.coordinator_mode(selected[z])==z and selected[z]['diagnostic'] for z in C.MODES))
            # Source actor-reaction intentionally has no realization; camera
            # is not part of this numeric weather-only graph.
            self.assertNotIn('camera',selected);self.assertTrue(any(x['stage']=='precipitation-exposure' for x in report['holds']))
            pf=h/'project.json';pf.write_bytes(raw(p));out=h/'out';r=subprocess.run([sys.executable,str(ROOT/'studio/run.py'),str(pf),'--out',str(out)],cwd=ROOT,env=ENV,capture_output=True,text=True,timeout=1200)
            self.assertTrue((out/'gate-report.json').is_file(),r.stdout[-3000:]+r.stderr[-3000:]);rep=json.loads((out/'gate-report.json').read_bytes());m=json.loads((out/'manifest.json').read_bytes())
            for mode in C.MODES:
                actual=row(rep,mode);self.assertIn(actual['state'],('RAN','CURRENT'),(actual,(out/'logs'/(mode+'.log')).read_text()[-3500:] if (out/'logs'/(mode+'.log')).exists() else r.stderr[-2000:]))
                self.assertTrue(m['artifacts'][mode]['draft'])
            for mode,rule in [(C.AUTH,'PPA-01'),(C.PR.SPEC,'PPT-01'),(C.PR.TRACK,'PPT-02'),(C.PPE.KIND,'PPE-01')]:
                self.assertTrue(any(x['rule']==rule and x['verdict']=='PASS' for v in m['verdicts'] if v['artifact']==mode for x in v['evidence']),mode)
            exp=artifact(out,m,C.PPE.KIND);self.assertEqual(exp['possible_interception_samples']>0,bool(k));self.assertFalse(exp['production_eligible']);self.assertTrue(rep['release']['blocked'])
            live=Manifest(out/'manifest.json',project=p['name']);x=live.d['artifacts'][C.AUTH];parents=[q['id'] for q in x['parents']];raw_id=parents[0]
            live.register(C.AUTH,C.AUTH,x['path'],parents[1:],guard_parents=[raw_id,*[g['id'] for g in x.get('guard_parents',[])]],draft=True)
            self.assertEqual(GS.run_gates(live,C.AUTH,PL.POLICY,GS.Ctx(ROOT,p,live.file(C.AUTH),m=live,id=C.AUTH))['author'],'FAIL')
    def test_foreign_author_and_guard_only(self):
        h,s,w,a=self.fixtures[0];p=Path(s['plan']['path']).read_bytes();src=json.loads(p)['source'];reading=RD.compare(Path(s['source']['ref']['path']).read_text(),[Path(s['reader_pair'][k]['path']).read_bytes() for k in ('first','second')],json.loads(Path(s['reader_pair']['register']['path']).read_bytes()))['reading']
        q=copy.deepcopy(a);q['spec']['schedule'][0]['source']['quote']='invented';P=raw(q)
        with self.assertRaises(ValueError):C.author(raw(src),raw(reading),p,P)
        q=copy.deepcopy(a);q['spec']['parents']={}
        with self.assertRaises(ValueError):C.author(raw(src),raw(reading),p,raw(q))
        self.assertFalse(C.roles(C.AUTH,['story-source','story-reading','plan-2']))
        with self.assertRaises(ValueError):PW.serialized_outputs(w,'bundle')
        with self.assertRaises(ValueError):PW.serialized_outputs(dict(w,unresolved=w['unresolved']+[dict(lane='all')]),'air-roster')
def fixed_fixture(h,k):
    from studio import source_normalization as SN
    from world import wind_worker as WW
    from f_world_record_worker import entries
    s,w,q,stage,mo=fixture(h,k);m=Manifest(h/'manifest.json',project=s['name'])
    def put(i,kind,b,parents=()):
        f=h/('registered-'+i+'.json');f.write_bytes(b if isinstance(b,bytes) else raw(b));m.register(i,kind,f.name,parents,draft=True)
    def b(ref):return Path(ref['path']).read_bytes()
    put('raw','data',b(s['source']['ref']))
    for i in ('first','second','register'):put(i,'data',b(s['reader_pair'][i]))
    src=SN.derive_source(entries(m,['raw']),'raw');put('source','story-source',src,['raw'])
    reading=SN.derive_reading(entries(m,['raw','source','first','second','register']),'raw','source',['first','second'],'register')
    put('reading','story-reading',reading,['raw','source','first','second','register']);put('plan','plan-2',b(s['plan']),['source','reading'])
    put('rig','skeleton',b(s['skeletons']['rig']['rig']));put('stage','stage',stage,['plan','rig']);put('motion','motion',mo,['plan','stage','rig'])
    put('air','air-spec',w['air_spec'],['stage','motion']);put('wind-auth','data',b(s['wind_authoring']),['motion','air'])
    for mode in ('wind-source','wind-contract','wind-pin','wind-field'):
        sel=['motion','air','wind-auth']+[k for k in ('wind-source','wind-contract','wind-pin') if k in m.d['artifacts']]
        _,v=WW.build(entries(m,sel),mode);put(mode,mode,v,sel)
    put('author-raw','data',b(s['precipitation_authoring']))
    return m

class FixedModes(unittest.TestCase):
    def test_current_coordinator_receipts_two_sources(self):
        from studio import lineage
        from f_world_record_worker import entries
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                h=Path(t).resolve();m=fixed_fixture(h,k);project={'name':m.project,'stages':[]}
                base=['source','reading','plan','motion','wind-source','wind-contract','wind-pin','wind-field']
                seq=[(C.AUTH,['author-raw',*base[:3]]),(C.PR.SPEC,[*base,'new-author']),(C.PR.TRACK,[*base,'new-spec']),(C.PPE.KIND,[*base,'new-spec','new-tracks','stage','rig'])]
                targets=['new-author','new-spec','new-tracks','new-exposure']
                for n,(mode,selected) in enumerate(seq):
                    aid=targets[n];o=C.declaration(mode,aid);st=dict(id=aid,run=['{py}',C.WORKER,mode],inputs=selected,diagnostic=True,makes=[o]);self.assertEqual(RUN.coordinator_mode(st),mode)
                    out=h/'.staging'/('proof-'+str(os.getpid()))/(aid+'-1');out.mkdir(parents=True)
                    proof=RUN.coordinator_call(mode,m,project,selected,[],out,declared=o)
                    f=out/o['path'];self.assertTrue(f.is_file());self.assertTrue(lineage.precipitation_matches(st,proof,{o['path']:dict(sha256=W.sha(f.read_bytes()))},[{k:m.d['artifacts'][i][k] for k in ('id','kind','version','fp','sha256')} for i in selected],[]))
                    m.register(aid,mode,str(f.relative_to(h)),selected,draft=True)
                    gates=GS.run_gates(m,aid,PL.POLICY,GS.Ctx(ROOT,project,f,m=m,id=aid));name={C.AUTH:'author',C.PR.SPEC:'spec',C.PR.TRACK:'transport',C.PPE.KIND:'exposure'}[mode]
                    self.assertEqual(gates[name],'NEEDS REVIEW',m.verdict(aid,name)['evidence'])
                    self.assertTrue(any(x['verdict']=='PASS' for x in m.verdict(aid,name)['evidence']))
                evidence=json.loads(m.file('new-exposure').read_bytes());self.assertEqual(evidence['possible_interception_samples']>0,bool(k));self.assertFalse(evidence['production_eligible'])
                old=m.d['artifacts']['new-author'];m.register('bad-author',C.AUTH,old['path'],['source','reading','plan'],guard_parents=['author-raw'],draft=True)
                self.assertEqual(GS.run_gates(m,'bad-author',PL.POLICY,GS.Ctx(ROOT,project,m.file('bad-author'),m=m,id='bad-author'))['author'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
