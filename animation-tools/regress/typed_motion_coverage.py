"""Source-only scene declarations and negative motion coverage checks.

No solver, private scope, art, signing, gate replacements or gate execution.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT),str(ROOT/'studio')]
from regress import typed_local_requests as Local
from studio import native_motion_coverage as NM,obligations as OB,policy as PL,scene_production_roles as SR
from motion import scene_ordinary_motion as SOM,approved_native as AN
from manifest import Manifest
import registry


class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp=tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        home=Path(temp.name).resolve()
        project,packet,pins=Local.fixture(home,Local.F.B)
        result=Local.L.continuation(project,home,packet,pins)
        if result['can_execute'] or result['media_authorized']:raise ValueError('unexpected fixture authority')
        cls.project=result['project']
        local,=result['ordinary_scenes']
        cls.mid=local['motion'];cls.camera=local['camera']
        cls.roles=dict(plan=local['plan'],layout=local['layout'],stage=local['stage'],movement=cls.mid)
        cls.roles['actor-binding']=local['actor_binding']
        cls.kinds={i:p['kind'] for i,p in pins.items()}
        cls.kinds.update({o['id']:o['kind'] for st in cls.project['stages'] for o in st.get('makes',[])})

    def test_exact_one_scene_and_substitutions(self):
        for fault in ('none','diagnostic','stage','guard','foreign-worker','path','chapter','alias','missing','duplicate'):
            project=copy.deepcopy(self.project);kinds=dict(self.kinds)
            st=next(s for s in project['stages'] if s['id']==self.mid)
            ids=list(st['inputs']);guards=[]
            if fault=='diagnostic':st['diagnostic']=True
            if fault=='stage':ids[1],ids[2]=ids[2],ids[1];st['inputs']=list(ids)
            if fault=='guard':guards=[ids.pop(4)];st.update(inputs=ids,guard_inputs=guards)
            if fault=='foreign-worker':st['run']=['{py}',AN.WORKER,AN.MOTION]
            if fault=='path':st['makes'][0]['path']='motion.json'
            if fault=='chapter':kinds[ids[3]]=SOM.CHAPTER_ACTOR
            if fault=='alias':ids[4]=ids[3];st['inputs']=ids
            if fault=='missing':ids.pop();st['inputs']=ids
            if fault=='duplicate':project['stages'].append(copy.deepcopy(st))
            args=(project,self.mid,self.roles,ids,guards,kinds)
            with self.subTest(fault=fault):
                if fault=='none':
                    D=NM._typed_roster(*args)
                    self.assertEqual(D[self.mid][1],SOM.declaration(SOM.MOTION,self.mid))
                else:self.assertRaises(ValueError,NM._typed_roster,*args)

    def test_structural_binding_cannot_be_partial_or_review_only(self):
        # Only check the expected roster. Never register these rows or
        # present them to the runner as an independent measurement.
        physical=dict(actors={'actor':{0,1,2}},ticks={0,1,2})
        def row(rule,i,unit,units):
            return dict(rule=rule,key=rule,verdict='PASS',entity=i,unit=unit,units=units,
                        evidence=dict(kind='measured',checker=AN.WORKER,checker_version=AN.RULES))
        raw=[row('ANM-01',self.mid,'artifact',[self.mid]),row('BND-04',self.mid,'item',[self.mid]),
             row('BND-02','actor','sample',[[0,2]]),row('BND-03','actor','sample',[[0,2]])]
        NM._typed_bound(raw,self.mid,physical)
        for i in range(len(raw)):
            self.assertRaises(ValueError,NM._typed_bound,raw[:i]+raw[i+1:],self.mid,physical)
        for fault in ('duplicate','actor','partial','repeated','checker','proxy','hold','failure'):
            rows=copy.deepcopy(raw)
            if fault=='duplicate':rows.append(rows[1])
            if fault=='actor':rows[2]['entity']='other'
            if fault=='partial':rows[2]['units']=[[0,1]]
            if fault=='repeated':rows[3]['units']=[[0,2],2]
            if fault=='checker':rows[0]['evidence']['checker']='other.py'
            if fault=='proxy':rows[1]['evidence']['kind']='declared'
            if fault=='hold':rows[3]['verdict']='NEEDS REVIEW'
            if fault=='failure':rows[2]['verdict']='FAIL'
            with self.subTest(fault=fault):self.assertRaises(ValueError,NM._typed_bound,rows,self.mid,physical)

    def test_runner_holds_unsigned_scene_and_missing_witnesses(self):
        reg=registry.Registry()
        with tempfile.TemporaryDirectory() as tmp:
            home=Path(tmp).resolve()
            m=Manifest(home/'manifest.json',project=self.project['name'])
            # Inert, unproven bytes. No worker or approval of any kind.
            (home/'inert.json').write_text('{}')
            m.register(self.mid,'motion','inert.json')
            # A copied lane label cannot grant access or discharge any debt.
            roles=dict(plan=self.roles['plan'],movement=self.mid)
            pack=dict(artifacts=roles,files=OB.files_now(m),native_role_selection=dict(
                format=SR.RULES,scope='local-construction',origin='typed-original',
                roles=roles,source_roles=self.roles))
            original=dict(problems=[],obligations=[dict(id='still-owed')])
            held,answers,used,absent=NM.current(m,self.project,pack,original,reg,PL.POLICY,[])
            self.assertEqual(held['obligations'],original['obligations'])
            self.assertEqual([p['code'] for p in held['problems']],['LOCAL MOTION HOLD'])
            self.assertFalse(answers or used or absent)
            with self.assertRaisesRegex(ValueError,'witness'):
                NM._typed_findings(m,self.mid,PL.POLICY,[],{})
            for gate in PL.POLICY['gates']['motion']:
                policy=dict(PL.POLICY,gates=dict(PL.POLICY['gates'],motion=dict(PL.POLICY['gates']['motion'])))
                del policy['gates']['motion'][gate]
                with self.subTest(gate=gate),self.assertRaisesRegex(ValueError,'policy'):
                    NM._typed_findings(m,self.mid,policy,[],{})
            st=next(s for s in self.project['stages'] if s['id']==self.camera)
            for draft in (False,True):
                if draft:m.register(self.mid,'motion','inert.json',draft=True)
                issues,result=OB.run_problems(m,self.project,ROOT,PL.POLICY,inputs=[self.mid],
                    direct_inputs=st['inputs'],direct_guards=st['guard_inputs'],stage_id=self.camera,
                    construction=SOM.CAMERA,registry=reg)
                self.assertIsNotNone(result,issues)
                self.assertTrue(any(x['code']=='COVERAGE SCENE SCOPE HOLD' for x in issues),issues)
                self.assertIsNone(result['native_role_selection']['scope'])
                self.assertFalse(result['native_physical_absent_scopes'])
                self.assertFalse(any(o.get('native_motion_scope') for o in result['obligations']))
                self.assertTrue(any(o['artifact']==self.mid and o['state'] not in (OB.MET,OB.EXCUSED)
                                    for o in result['obligations']))


if __name__=='__main__':unittest.main()
