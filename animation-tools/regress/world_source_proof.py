"""Numerical source proof controls only; original synthetic story and keys."""
import copy,sys,tempfile,unittest,json,uuid
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'finish'),str(R/'regress'),str(R/'studio'),str(R/'motion')]
from world import source_proof as W,plan_world as PW
from f6_plan_world import data
from manifest import Manifest
sys.path.insert(0,str(R/"finish"))
import gateset as GS,policy as PL,keys
from common import signed

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name).resolve();trust,self.people=keys.make(self.root/'keys',{'owner':'owner','reviewer':'reviewer'})
        self.base=self.root/'project';self.base.mkdir();self.m=Manifest(self.base/'manifest.json',project='original-source-test',trust=trust)
        self.P,self.S,self.D=data(0)
        self.put('story','data',self.P['source'])
        self.put('plan','plan-2',self.P,['story'])
        self.put('stage','stage',self.S,['plan'])
        # Exact raw bytes are encoded as the existing compiler's canonical
        # JSON (Unicode settings match the original fixture).
        self.D['plan_sha256']=self.pin('plan')['sha256'];self.D['stage_sha256']=self.pin('stage')['sha256']
        self.ctxrefs={k:self.pin(k) for k in ('story','plan','stage')}
        self.end=self.S['samples_n']-1;self.unit=self.P['source']['units'][0];self.quote=self.unit['text']
        # These are synthetic original numeric assumptions, not real chapter
        # facts. Fixture flags remain negative in the derived actual compiler.
        if self._testMethodName!='test_derived_diagnostic':
            for row in self.D['air']['scope']+self.D['air']['coverage']:row['fixture']=False
        actor=next(iter(self.D['actors']));self.literal='/actors/'+W.esc(actor)+'/0/intent'
        self.D['actors'][actor][0]['intent']=self.quote
        self.make_ledger()
    def tearDown(self):self.tmp.cleanup()
    def put(self,i,k,d,parents=(),raw=None,draft=False):
        p=self.base/(i+'.json');p.write_bytes(raw if raw is not None else PW.canon(d));self.m.register(i,k,p.name,parents=parents,draft=draft)
    def pin(self,i):return W.pin(self.m.d['artifacts'][i])
    def ctx(self,i):return GS.Ctx(R,{},self.m.file(i),m=self.m,id=i)
    def make_ledger(self):
        slots,_=W.slots(self.D,self.end,{})
        claims=[];assumptions=[]
        for k,v in sorted(slots.items()):
            if k.endswith('/source_sha256') or k==self.literal:continue
            q=dict(id='a-'+W.digest(k)[:16],path=k,scope=v['scope'],value=W.pointer(self.D,k),method='author-choice',units=W.field_units(k,W.pointer(self.D,k)),
                   reason='Explicit original test-world engineering choice, not observed geometry',unit=self.unit['id'],span=[0,len(self.quote)],quote=self.quote)
            assumptions.append(q)
        ass=dict(format=W.ASSUMPTION,story=self.pin('story'),author='independent-fixture-preparer',claims=assumptions)
        self.put('assumption','data',ass,['story'])
        for a in self.D['air']['scope']:a['source_sha256']=self.pin('assumption')['sha256']
        slots,_=W.slots(self.D,self.end,{})
        by={q['path']:q for q in assumptions}
        for k,v in sorted(slots.items()):
            if k==self.literal:
                relation='source-quote';E=dict(artifact=self.pin('story'),unit=self.unit['id'],span=[0,len(self.quote)],quote=self.quote)
            elif k.endswith('/source_sha256'):
                relation='artifact-hash';E=dict(artifact=self.pin('assumption'),unit=self.unit['id'])
            else:
                relation='engineering-assumption';E=dict(artifact=self.pin('assumption'),unit=self.unit['id'],claim=by[k]['id'])
            claims.append(dict(v,relation=relation,evidence=E))
        self.put('raw','data',self.D)
        self.ledger=dict(format=W.FORMAT,raw=self.pin('raw'),context=self.ctxrefs,author='test-source-worker',claims=claims,approval=None)
        self.save_ledger()
    def save_ledger(self,person='owner',sign=True):
        self.ledger['approval']=None
        if sign:
            self.ledger['approval']=signed(W.approval_facts(self.ledger),self.people[person],'2000-01-01T00:00:00Z','TEST-'+uuid.uuid4().hex)
        self.put('ledger',W.KIND,self.ledger,['raw','story','plan','stage','assumption'])
        self.put('directives','world-directives',None,['raw','story','plan','stage','ledger'],raw=self.m.file('raw').read_bytes())
    def gate(self,id):
        kind=self.m.d['artifacts'][id]['kind'];g='source-evidence' if kind==W.KIND else 'source-proof';old=GS.ROUTES.get(kind);pol=PL.POLICY['gates'].get(kind)
        try:
            GS.ROUTES[kind]={g:((W.ledger_gate if kind==W.KIND else W.gate),['world/source_proof.py','assets/pack_gate.py','world/plan_world.py','world/wind_adapter.py'])}
            PL.POLICY['gates'][kind]={g:W.RULES}
            GS.run_gates(self.m,id,PL.POLICY,self.ctx(id));return self.m.verdict(id,g,W.RULES)
        finally:
            if old is None:GS.ROUTES.pop(kind,None)
            else:GS.ROUTES[kind]=old
            if pol is None:PL.POLICY['gates'].pop(kind,None)
            else:PL.POLICY['gates'][kind]=pol
    def test_control(self):
        a=self.gate('ledger');self.assertEqual(a['verdict'],'PASS',a)
        b=self.gate('directives');self.assertEqual(b['verdict'],'PASS',b)
        self.assertEqual(len(b['evidence'][0]['units']),len(W.slots(self.D,self.end,{})[0]))
    def test_missing_claim(self):
        self.ledger['claims'].pop();self.save_ledger()
        a=self.gate('directives');self.assertEqual(a['verdict'],'NEEDS REVIEW',a)
        self.assertEqual(a['evidence'][0]['evidence']['kind'],'declared')
        with self.assertRaises(ValueError):self.m.resolve('directives','source-proof',a['evidence'][0]['finding'],self.people['reviewer'],'try generic waiver','no evidence',rule_version=W.RULES)
    def test_stale_scope(self):
        self.ledger['claims'][0]['scope']=[1,self.end];self.save_ledger();a=self.gate('directives')
        self.assertEqual(a['verdict'],'FAIL');self.assertIn('scope or typed value',a['evidence'][0]['observed'])
    def test_future_source(self):
        self.ledger['claims'][0]['evidence']['unit']='foreign-future-unit';self.save_ledger()
        a=self.gate('directives');self.assertEqual(a['verdict'],'FAIL');self.assertIn('future',a['evidence'][0]['observed'])
    def test_reviewer_cannot_approve_engineering(self):
        self.save_ledger(person='reviewer')
        a=self.gate('directives');self.assertEqual(a['verdict'],'FAIL');self.assertIn('role',a['evidence'][0]['observed'])
    def test_raw_changed(self):
        p=self.m.file('raw');p.write_bytes(p.read_bytes()+b' ')
        a=self.gate('directives');self.assertEqual(a['verdict'],'FAIL')
    def test_target_not_copy(self):
        d=copy.deepcopy(self.D);d['air']['gravity_mps2']=[0,-1,0]
        self.put('directives','world-directives',d,['raw','story','plan','stage','ledger'])
        a=self.gate('directives');self.assertEqual(a['verdict'],'FAIL');self.assertIn('immutable',a['evidence'][0]['observed'])
    def test_wrong_typed_assumption_units(self):
        p=W.CEL.read(self.m.file('assumption'))
        q=next(a for a in p['claims'] if a['path'].endswith('/mass_kg'));q['units']='m'
        self.put('assumption','data',p,['story'])
        # Rebuild all exact outer references including material source hash;
        # an owner re-signing this mistake cannot change the schema's SI unit.
        self.D['air']['scope'][0]['source_sha256']=self.pin('assumption')['sha256']
        self.put('raw','data',self.D);self.ledger['raw']=self.pin('raw')
        for r in self.ledger['claims']:
            if r['evidence']['artifact']['id']=='assumption':r['evidence']['artifact']=self.pin('assumption')
            if r['path'].endswith('/source_sha256'):r['value_sha256']=W.digest(self.pin('assumption')['sha256'])
        self.save_ledger()
        v=self.gate('directives');self.assertEqual(v['verdict'],'FAIL');self.assertIn('assumption not independently scoped',v['evidence'][0]['observed'])
    def test_wrong_literal(self):
        q=next(r for r in self.ledger['claims'] if r['path']==self.literal)
        q['evidence']['quote']=self.quote[:1];q['evidence']['span']=[0,1];self.save_ledger()
        a=self.gate('directives');self.assertEqual(a['verdict'],'FAIL');self.assertIn('literally',a['evidence'][0]['observed'])
    def test_wind_typed_authority_replay(self):
        from f6_wind_adapter import pin,span
        # Wind adapter consumes exact native clock and motion digest, not a
        # physical solve. This is an original minimal numeric motion envelope.
        M=dict(format='motion-3',basis='rh-yup-m',hz=self.S['hz'],samples_n=self.S['samples_n'],
                samples=[dict(i=i) for i in range(self.S['samples_n'])],parents=dict(stage=W.hashlib.sha256(json.dumps(self.S,sort_keys=True,separators=(',',':')).encode()).hexdigest()))
        self.put('motion','motion',M,['stage']);ctx=dict(self.ctxrefs,motion=self.pin('motion'))
        raw,pinrecord,contract=pin(M,dict(format='wind-1',spans=[span('calm',0,self.end,0)]))
        self.put('wind','wind-source',None,['motion'],raw=raw)
        self.put('wind-contract','wind-contract',contract,['motion','wind'])
        self.put('wind-pin','wind-pin',dict(format='wind-adapter-pin-1',pin=pinrecord),['motion','wind','wind-contract'])
        for i,value in (('wind',W.CEL.read(self.m.file('wind'))),('wind-contract',contract)):
            expected,_=W.slots(value,self.end,{})
            ass=[];claims=[]
            for path,v in expected.items():
                ass.append(dict(id='a-'+W.digest(path)[:16],path=path,scope=v['scope'],value=W.pointer(value,path),method='author-choice',units=W.field_units(path,W.pointer(value,path)),reason='Explicit original numeric diagnostic choice',unit=self.unit['id'],span=[0,len(self.quote)],quote=self.quote))
            aid=i+'-assumption';self.put(aid,'data',dict(format=W.ASSUMPTION,story=self.pin('story'),author='test-source-author',claims=ass),['story'])
            for q in ass:claims.append(dict(path=q['path'],scope=q['scope'],value_sha256=W.digest(q['value']),relation='engineering-assumption',evidence=dict(artifact=self.pin(aid),unit=self.unit['id'],claim=q['id'])))
            ledger=dict(format=W.FORMAT,raw=self.pin(i),context=ctx,author='fixture-worker',claims=claims,approval=None)
            ledger['approval']=signed(W.approval_facts(ledger),self.people['owner'],'2000-01-01T00:00:00Z','TEST-'+uuid.uuid4().hex)
            self.put(i+'-ledger',W.KIND,ledger,[i,aid,'story','plan','stage','motion'])
        field=W.WIND.adapt(M,raw,pinrecord,contract)
        parents=['motion','wind','wind-contract','wind-pin','wind-ledger','wind-contract-ledger']
        self.put('field','wind-field',field,parents,draft=True)
        v=self.gate('field');self.assertEqual(v['verdict'],'NEEDS REVIEW',v)
        self.assertEqual([e['verdict'] for e in v['evidence']],['PASS','NEEDS REVIEW'])
        field['samples'][0]['velocity_mps']=[1,0,0];self.put('field','wind-field',field,parents,draft=True)
        self.assertEqual(self.gate('field')['verdict'],'FAIL')
    def independent_assumption_ledger(self,name,value,ctx,kind='data',parents=()):
        self.put(name,kind,value,parents)
        expected,_=W.slots(value,self.end,{})
        ass=[]
        for path,v in expected.items():
            ass.append(dict(id='a-'+W.digest(path)[:16],path=path,scope=v['scope'],value=W.pointer(value,path),method='engineering-model',units=W.field_units(path,W.pointer(value,path)),reason='Original numerical source assumption, not measured physics',unit=self.unit['id'],span=[0,len(self.quote)],quote=self.quote))
        aid=name+'-ass';self.put(aid,'data',dict(format=W.ASSUMPTION,story=self.pin('story'),author='independent-test-author',claims=ass),['story'])
        claims=[dict(path=q['path'],scope=q['scope'],value_sha256=W.digest(q['value']),relation='engineering-assumption',evidence=dict(artifact=self.pin(aid),unit=self.unit['id'],claim=q['id'])) for q in ass]
        ledger=dict(format=W.FORMAT,raw=self.pin(name),context=ctx,author='fixture-ledger-worker',claims=claims,approval=None)
        ledger['approval']=signed(W.approval_facts(ledger),self.people['owner'],'2000-01-01T00:00:00Z','TEST-'+uuid.uuid4().hex)
        lid=name+'-ledger';self.put(lid,W.KIND,ledger,[name,aid,'story','plan','stage']+(['motion'] if 'motion' in ctx else []))
        return lid
    def test_preferred_wind_authoring_and_air_source(self):
        M=dict(format='motion-3',basis='rh-yup-m',hz=self.S['hz'],samples_n=self.S['samples_n'],samples=[dict(i=i) for i in range(self.S['samples_n'])],
               parents=dict(stage=W.hashlib.sha256(json.dumps(self.S,sort_keys=True,separators=(',',':')).encode()).hexdigest()))
        self.put('motion','motion',M,['stage']);ctx=dict(self.ctxrefs,motion=self.pin('motion'))
        air=dict(format='motion3-air-1',gravity_mps2=self.D['air']['gravity_mps2'],field=self.D['air']['field'],entities=self.D['air']['entities'])
        lid=self.independent_assumption_ledger('air-raw',air,ctx)
        self.put('spec','air-spec',None,['air-raw',lid,'plan','stage','motion'],raw=self.m.file('air-raw').read_bytes())
        A=dict(format='wind-authoring-1',source='original authored field',commit='1'*40,motion_sha256=W.WIND.digest(M),field_sha256=W.WIND.digest(air['field']),events=[],gusts=[],ramps=[])
        lid2=self.independent_assumption_ledger('authoring',A,ctx)
        w=dict(format='wind-1',spans=[dict(id=f'wind-0-{self.end}',i=[0,self.end],speed=0.,direction=[1.,0.,0.])])
        self.put('wind','wind-source',w,['motion','spec','authoring'])
        source=dict(id='wind',version=str(self.pin('wind')['version']),sha256=self.pin('wind')['sha256'],commit=A['commit'])
        contract=dict(format=W.WIND.CONTRACT,source=source,motion_sha256=A['motion_sha256'],units='m/s',basis='rh-yup-m',hz=M['hz'],samples_n=M['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
        self.put('wind-contract','wind-contract',contract,['motion','spec','authoring','wind'])
        pinrecord=dict(source=source,contract_sha256=W.WIND.digest(contract))
        self.put('wind-pin','wind-pin',dict(format='wind-adapter-pin-1',pin=pinrecord),['motion','spec','authoring','wind','wind-contract'])
        field=W.WIND.adapt(M,self.m.file('wind').read_bytes(),pinrecord,contract)
        parents=['motion','spec','authoring','wind','wind-contract','wind-pin',lid2]
        self.put('field','wind-field',field,parents,draft=True);v=self.gate('field')
        self.assertEqual(v['verdict'],'NEEDS REVIEW',v)
        self.assertEqual([q['verdict'] for q in v['evidence']],['PASS','NEEDS REVIEW'])
        self.assertTrue(any(x.startswith('transition:') for x in v['evidence'][0]['units']))
        self.assertTrue(any(x.startswith('air:') for x in v['evidence'][0]['units']))
    def test_real_later_source_unit(self):
        from plan import planner,story
        p=planner.make(story.text_source('A guard waits by a stone wall. The guard walks along the corridor. The guard stops.'),seconds=4)
        by={u['id']:u for u in p['source']['units']};first={}
        for q in p['shots']:
            for u in q['units']:first.setdefault(u,q['f'][0]*10)
        unit='000_003';q=by[unit]['text'];self.assertGreater(first[unit],0)
        with self.assertRaisesRegex(ValueError,'future'):W.quote({},first,by,unit,[0,len(q)],q,[0,0])
        W.quote({},first,by,unit,[0,len(q)],q,[first[unit],first[unit]])
    def test_derived_diagnostic(self):
        raw={k:self.m.file(k).read_bytes() for k in ('plan','stage','directives')};pins={k:self.pin(k)['sha256'] for k in raw}
        result=PW.compile_world(raw['plan'],raw['stage'],raw['directives'],pins,diagnostic=True)
        self.assertTrue(result['production_blocking'])
        outputs=PW.serialized_outputs(result)
        self.put('compile','world-compile',None,['plan','stage','directives'],raw=outputs['world-compile.json'],draft=True)
        a=self.gate('compile');self.assertEqual(a['verdict'],'NEEDS REVIEW',a)
        self.assertIn('fixture',a['evidence'][0]['observed'])
        d=copy.deepcopy(result);d['tracks']['bogus']={}
        self.put('compile','world-compile',d,['plan','stage','directives'],draft=True)
        a=self.gate('compile');self.assertEqual(a['verdict'],'FAIL');self.assertIn('differs from current source/compiler',a['evidence'][0]['observed'])
if __name__=='__main__':unittest.main(verbosity=2)
