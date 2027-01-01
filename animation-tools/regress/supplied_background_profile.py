"""Independent environment source profile, exact declared graph and held
final-consumer tests. No source picture read, production renderer, signing or
media, and no fabricated actual positive witness."""
import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio')]
from studio import production_contract as PC,native_environment_contract as NEC,profile_gate_inventory as I,optical_profile as OPT,department_graph as DG,run as RUN
import policy as PL,gateset as GS
from world import supplied_background_frame_proof as F,supplied_background_adoption as A,supplied_background_projection as P
from regress import supplied_background_adoption as FX
class Tests(unittest.TestCase):
    def test_two_native_profiles_exact_environment_and_frontier(self):
        for source,characters,render,cast in [('typed-text','native-generated','bloodshot',['courier']),('chapter-package','native-reuse','optical',['vendor','witness'])]:
            with self.subTest(source=source,render=render):
                q=PC.requirements(source,'wordless',cast,[24,48,60],'procedural',characters,render,'supplied-source')
                prod=PC.requirements(source,'wordless',cast,[24,48,60],'procedural',characters,render)
                self.assertEqual(q['background-layout'],prod['background-layout']);self.assertEqual(q['motion'],prod['motion'])
                self.assertTrue(q['environment-provider-request'].optional);self.assertTrue(q['environment-art-observation'].optional)
                self.assertFalse(q['background-plates'].optional);self.assertIn('supplied-background-donor-plate',q['background-catalog'].direct);self.assertFalse(q[F.KIND].optional);self.assertNotIn('background-projection',q)
                self.assertEqual(q['background-requests'].workers,('world/native_background_coverage.py',))
                self.assertEqual(q['background-observation'].workers,q['background-requests'].workers)
                package='native-environment-surface-package' if render=='bloodshot' else 'optical-environment-package'
                self.assertFalse(q[package].optional);self.assertEqual(q[package].workers,('render/native_environment_package.py',))
                for role in ('optical-environment-measurement-intent','optical-actor-coverage-intent','optical-actor-depth-intent','optical-occlusion'):
                    self.assertFalse(q[role].optional)
                self.assertEqual(q['optical-environment-measurement-intent'].kinds,((OPT.MR.KIND,1),))
                self.assertIn(package,q[F.KIND].direct);self.assertEqual(q[F.KIND].direct[-1],'optical-occlusion')
                for rate in (24,48,60):
                    consumer=f'mux-intent@{rate}' if render=='bloodshot' else f'optical-admission@{rate}'
                    self.assertIn(F.KIND,q[consumer].guard_direct)
                    if render=='bloodshot':self.assertIn(F.KIND,q[f'film@{rate}'].guard_direct)
                self.assertEqual(PC.expected_coordinator('background-plates',character_mode=characters,render_mode=render,environment_mode='supplied-source'),(A.PLATE,P.PLATE))
                x=I.inventory(source,'wordless',cast,[24,48,60],'procedural',characters,render,environment='supplied-source')
                self.assertFalse(x['production_ready']);self.assertFalse(x['supplied_projection_successor']['production_eligible']);self.assertFalse(x['source_or_media_opened'])
                self.assertFalse(any(z['kind']==F.KIND and z['state'] in ('MISSING_POLICY','MISSING_MACHINE_ROUTE') for z in x['missing_or_held_roles']))
        old=PC.requirements('typed-text','wordless',['guard'],[24,48,60]);self.assertFalse(old['background-projection'].optional)
        self.assertEqual(PL.POLICY['gates']['background-projection-preflight']['actual-raster'],'not-built')
        for c,r in [('supplied','bloodshot'),('native-generated','ordinary-prop')]:
            with self.assertRaises(ValueError):PC.requirements('typed-text','wordless',['a'],[24,48,60],character_mode=c,render_mode=r,environment_mode='supplied-source')
    def test_declared_scope_and_actual_closed_worker_modes(self):
        for source,render in [('typed-text','bloodshot'),('chapter-package','optical')]:
            with self.subTest(source=source,render=render),tempfile.TemporaryDirectory() as t:
                home=Path(t);f=str(home/'source-data.json');pin='a'*64
                project=dict(name='source_'+render,render_mode=render,environment_mode='supplied-source',fps=[24,48,60],stages=[dict(id='source',department='intake',files=[f],kind='data',assets={f:dict(sha256=pin,is_='metadata only')})])
                scope=dict(format=PC.FORMAT,project=project['name'],project_sha256=PC.sha(PC.canon(project)),source_mode=source,source_sha256=pin,audio_mode='wordless',cast=['a'],rates=[24,48,60],bindings={'source':['source']},auxiliary=[],character_mode='native-generated',render_mode=render,environment_mode='supplied-source')
                def check():
                    raw=PC.canon(project);scope['project_sha256']=PC.sha(raw);s=PC.canon(scope);return PC.examine(raw,s,PC.sha(s),policy=PL.POLICY,routes=GS.ROUTES,root=R,home=home)
                report=check();self.assertFalse(report['production_ready']);self.assertTrue(any(x['code']=='MISSING_ROLE' and x['role']==F.KIND for x in report['structural_faults']))
                scope.pop('environment_mode')
                with self.assertRaises(ValueError):check()
                scope['environment_mode']='supplied-source'
                # Declare the exact typed proof output and actual final
                # frontier worker, but deliberately omit its dependency.
                w,dep,out=DG.declaration(F.KIND,'proof',{'output_id':'proof'})
                project['stages'].append(dict(id='proof',department=dep,run=['{py}',w,F.KIND],inputs=[],makes=out))
                scope['bindings'][F.KIND]=['proof']
                mode='intent' if render=='bloodshot' else OPT.OR.ADMISSION
                w,dep,out=DG.declaration(mode,'frontier',{'output_id':'frontier','fps':24})
                project['stages'].append(dict(id='frontier',department=dep,run=['{py}',w,mode],inputs=[],makes=out))
                frontier='mux-intent@24' if render=='bloodshot' else 'optical-admission@24';scope['bindings'][frontier]=['frontier']
                report=check();self.assertTrue(any(x['code']=='MISSING_DIRECT_INPUT' and x['role']==frontier and 'proof' in x['detail'] for x in report['structural_faults']))
                # Guard-only proof cannot be an extra selected media role.
                project['stages'][-1].update(needs=['proof'],inputs=['proof']);report=check();self.assertTrue(any(x['code']=='EXACT_GUARD_ROLE_REQUIRED' and x['role']==frontier for x in report['structural_faults']))
                for mode,kinds in ((A.PLATE,A.PLATE_ROLES),(P.PLATE,P.PLATE_ROLES),(F.KIND,F.BASE+(F.BS if render=='bloodshot' else F.OPT)+[F.N.KIND])):
                    params=dict(output_id='out');use=dict(rate='24',frame=0,i=0,shot='S',source_claims_sha256='a'*64)
                    if mode!=F.KIND:params.update(job='f'*64,use=use)
                    worker,dep,out=DG.declaration(mode,'out',params);st=dict(id='out',department=dep,run=['{py}',worker,mode],inputs=[str(i) for i in range(len(kinds))],makes=out)
                    self.assertEqual(RUN.coordinator_mode(st),mode);self.assertTrue(RUN.media_stage(st))
                    if mode!=F.KIND:
                        self.assertTrue(NEC.supplied_plate_roles(mode,kinds));self.assertFalse(NEC.supplied_plate_roles(mode,kinds[::-1]))
                    else:self.assertEqual(F.roles(kinds),render)
    def test_optical_admission_lineage_receipt_version_not_review_version(self):
        from studio import lineage as L
        for mode in (OPT.OR.REVIEW,OPT.OR.ADMISSION):
            roles=OPT.OR.ROLES if mode==OPT.OR.REVIEW else OPT.OR.ADMISSION_ROLES
            params={'output_id':'out'} if mode==OPT.OR.REVIEW else {'output_id':'out','fps':24}
            worker,dept,outs=DG.declaration(mode,'stage',params);ids=[str(i) for i in range(len(roles))];st=dict(id='stage',department=dept,run=['{py}',worker,mode],inputs=ids,makes=outs)
            raw=dict(format=OPT.OR.RULES if mode==OPT.OR.REVIEW else OPT.OR.ADMISSION_RULES,mode=mode,production_eligible=False,authority='INDEPENDENT_ACTUAL_PRODUCTION_OPTICAL_REVIEW_ONLY' if mode==OPT.OR.REVIEW else 'APPROVED_OPTICAL_FLATTENED_INPUT_ONLY',selected=[dict(id=i,kind=k) for i,k in zip(ids,roles)],output=outs[0]|{'sha256':'a'*64});files={outs[0]['path']:{'sha256':'a'*64}}
            self.assertTrue(L.environment_matches(st,raw,files)) # shape only, never actual receipt/witness authority
            self.assertFalse(L.environment_matches(st,{**raw,'format':OPT.OR.ADMISSION_RULES if mode==OPT.OR.REVIEW else OPT.OR.RULES},files))
    def test_inert_registered_consumer_guard_refuses_before_pixels(self):
        for k,mode in ((0,'bloodshot'),(1,'optical')):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as t:
                m,put,*_=FX.Tests().fixture(Path(t),k)
                put('adopt',A.ADOPT,{'inert':True},['work']);put('plate','plate',{'inert':True},['adopt']);put('catalog','background-plate-catalog',{'inert':True},['plate'])
                put('request','renderrequest',{'inert':True},['catalog']);parents=['request']
                for i,kind in enumerate(F.BASE[1:]):
                    if kind=='background-plate-catalog':parents.append('catalog');continue
                    ident='base'+str(i);put(ident,kind,{'inert':True},['request']);parents.append(ident)
                renderer=[]
                for i,kind in enumerate(F.BS if mode=='bloodshot' else F.OPT):
                    ident='render'+str(i);put(ident,kind,{'inert':True},['request']);renderer.append(ident)
                put('noc',F.N.KIND,{'inert':True},['request']);put('proof',F.KIND,{'inert':True},[*parents,*renderer,'noc'])
                with patch.object(Path,'read_bytes',side_effect=AssertionError('must not read media or proof JSON')):
                    for guards in ([],['proof']):
                        # Actual registry witness absent, not mocked positive.
                        with self.assertRaises(ValueError):F.consumer_guard(m,'request',renderer,guards,mode)
                    with self.assertRaises(ValueError):F.consumer_guard(m,'request',renderer[::-1],['proof'],mode)
                    with self.assertRaises(ValueError):F.consumer_guard(m,'request',renderer,['proof','proof'],mode)
                    self.assertEqual(F.consumer_guard(m,'work',renderer,[],mode),[])
                    with self.assertRaises(ValueError):F.consumer_guard(m,'work',renderer,[],mode,explicit=True)
if __name__=='__main__':unittest.main(verbosity=2)
