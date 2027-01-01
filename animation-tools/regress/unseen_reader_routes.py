"""Actual sealed reader source planning for unlisted story identities.

Disposable independent signing keys, fixture-authored semantic readings (no
storyboard), no provider, artwork or physical approvals. A complete semantic
plan is not an authorization to invent geometry or unsupported physics.
"""
import json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
import reader_commit_reveal_routes as Base
from studio import reader_commit_reveal as RC,reader_work_orders as RO,project_factory as PF,source_normalization as SN,plan_compilation as AP,obligations as O
from plan import readings as RD,planner as PP,story,schema as X
from motion import worker as W
import keys
T='2027-01-01T06:00:00Z'
TEXT='In a greenhouse, Nia waits. Oren looks at a terrarium. Sol nods.'
UNKNOWN='In an observatory, Imani teleports.'
OPEN='In an observatory, Imani opens an aperture.'

def records(prefix,case=TEXT):
    rows=[]
    def put(i,k,u,q,**kw):rows.append(dict(id=prefix+i,type=k,unit=f'000_{u:03d}',quote=q,**kw))
    if case==TEXT:
        put('place','entity',1,'a greenhouse',what='place',name='greenhouse')
        put('nia','entity',1,'Nia',what='person',name='Nia')
        put('wait','event',1,'waits',actor=prefix+'nia',verb='wait',places=[['in',prefix+'place']])
        put('oren','entity',2,'Oren',what='person',name='Oren')
        put('terrarium','entity',2,'a terrarium',what='thing',name='terrarium')
        put('look','event',2,'looks',actor=prefix+'oren',verb='look',target=prefix+'terrarium',places=[['at',prefix+'terrarium']])
        put('sol','entity',3,'Sol',what='person',name='Sol')
        put('nod','event',3,'nods',actor=prefix+'sol',verb='nod')
    else:
        put('place','entity',1,'an observatory',what='place',name='observatory')
        put('imani','entity',1,'Imani',what='person',name='Imani')
        if case==UNKNOWN:put('unknown','unresolved',1,'teleports',reason='unsupported',why='no such executable source action contract')
        else:
            put('aperture','entity',1,'an aperture',what='thing',name='aperture')
            put('open','event',1,'opens',actor=prefix+'imani',verb='open',target=prefix+'aperture',places=[['in',prefix+'place']])
    # Deliberately different independent record ordering for entity rows; event
    # chronological order remains exact. Different principal/record IDs/bytes.
    if prefix=='b':
        rows=[*reversed([r for r in rows if r['type']=='entity']),*[r for r in rows if r['type']!='entity']]
    return rows

def raw_read(case,prefix,reader,kind='person',t=T):
    return W.canon(dict(format=RD.FORMAT,reader=reader,kind=kind,recorded_as='live',made_at=t,source_sha256=W.sha(case.encode()),records=records(prefix,case)))

def pure_compare(case):
    files=[raw_read(case,p,'reader-'+p) for p in 'ab'];reg=RD.new_register(case)
    for raw in files:RD.register(reg,raw,case,T)
    return RD.compare(case,files,reg)

class Tests(Base.Tests):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);self.h=Path(t.name).resolve();self.trust,self.people=keys.make(self.h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'});self.home=self.h/'project';self.home.mkdir();self.out=self.home/'out';self.path=self.home/'project.json';self.text=TEXT
        source=self.ref('source.txt',self.text.encode());roster=self.ref('roster.json',W.canon(dict(format=RO.ROSTER,readers=[dict(principal='reader-a',kind='person'),dict(principal='reader-b',kind='person')])));spec=dict(format=PF.FORMAT,name='unseen-reader-native-route',source=dict(format='typed-text',ref=source),reader_roster=roster,fps=[24,48,60]);raw=PF.canon(spec);self.P=PF.create(raw,W.sha(raw),self.home)['project'];self.P['stages']=self.P['stages'][:next(i for i,s in enumerate(self.P['stages']) if s['id']==RO.KIND)+1]
        for s in self.P['stages']:s.pop('diagnostic',None)
    def responses(self,order):
        return {j['id']:raw_read(self.text,p,j['reader'],j['kind'],RC.now()) for p,j in zip('ab',order['jobs'])}
    def test_actual_ordinary_protocol(self):
        # Executes real factory+trusted coordinator stage for commit set, reveal
        # set, register/comparison, separately signed review and normalization.
        super().test_actual_ordinary_protocol()
        ns=next(s for s in self.P['stages'] if s['id']=='normalize-reading')
        self.stage('compile-plan',[*ns['needs'],'normalize-reading'],[*ns['inputs'],SN.READING],worker='studio/source_normalization.py',kind='plan-2',output='plan.json')
        self.run_now();plan=self.assert_stage('compile-plan','plan-2',AP.gate)
        self.assertEqual(plan['status'],'COMPLETE');self.assertFalse(plan['unresolved']);self.assertEqual({x['name'] for x in plan['characters']},{'nia','oren','sol'})
        self.assertEqual(plan['places'][0]['name'],'greenhouse');self.assertEqual(plan['places'][0]['kind'],'not stated');self.assertEqual(plan['props'][0]['name'],'terrarium');self.assertEqual(plan['props'][0]['kind'],'not stated')
        self.assertEqual({a['verb'] for a in plan['actions'] if a['role']=='told'},{'wait','look','nod'});self.assertTrue(plan['shots']);self.assertTrue(self.rep['release']['blocked']);self.assertTrue(all(x['prov']['kind']=='source' for x in plan['characters']+plan['props']+plan['places']))
        from policy import POLICY
        verdict=self.m.verdict('plan-2','plan',POLICY['gates']['plan-2']['plan']);self.assertEqual(verdict['verdict'],'PASS',verdict)
    def test_multiword_unseen_name_exact_boundary(self):
        text='In a glass atrium, Nia Maru waits.'
        def pair(name):
            files=[];reg=RD.new_register(text)
            for pre in 'ab':
                rc=[dict(id=pre+'place',type='entity',unit='000_001',quote='a glass atrium',what='place',name='glass atrium'),dict(id=pre+'actor',type='entity',unit='000_001',quote='Nia Maru',what='person',name=name),dict(id=pre+'wait',type='event',unit='000_001',quote='waits',actor=pre+'actor',verb='wait',places=[['in',pre+'place']])]
                raw=W.canon(dict(format=RD.FORMAT,reader='reader-'+pre,kind='person',recorded_as='live',made_at=T,source_sha256=W.sha(text.encode()),records=rc));RD.register(reg,raw,text,T);files.append(raw)
            return RD.compare(text,files,reg)
        C=pair('Nia Maru');self.assertFalse(C['reading']['unresolved'],C);P=AP.compile_semantics(story.text_source(text,'typed story'),C['reading'],dict(fps=[24,48,60]));self.assertEqual(P['characters'][0]['name'],'nia maru');self.assertEqual(P['places'][0]['name'],'glass atrium')
        C=pair('Fake Maru');self.assertTrue(any(z['relation']=='entity' and 'Fake Maru' in z['why'] for z in C['ungrounded']),C);self.assertRaises(ValueError,AP.compile_semantics,story.text_source(text,'typed story'),C['reading'],dict(fps=[24,48,60]))
    def test_unknown_actions_and_unsupported_physics(self):
        R=pure_compare(UNKNOWN);self.assertTrue(R['reading']['unresolved'])
        self.assertRaisesRegex(ValueError,'unresolved',AP.compile_semantics,story.text_source(UNKNOWN,'typed story'),R['reading'],dict(fps=[24,48,60]))
        # 'Open' is a valid semantic action but the current physical engine
        # cannot open an unspecified geometry; truthful HOLD, not a no-op.
        R=pure_compare(OPEN);P=PP.make(story.text_source(OPEN,'typed story'),reading=R['reading'],delivery_rates=(24,48,60));self.assertTrue(P['unresolved']);self.assertNotEqual(P['status'],'COMPLETE');self.assertTrue(any('open' in str(x).lower() for x in P['unresolved']),P['unresolved'])
        self.assertRaises(ValueError,AP.compile_semantics,story.text_source(OPEN,'typed story'),R['reading'],dict(fps=[24,48,60]))
if __name__=='__main__':unittest.main(verbosity=2)
