"""Actual two source turn force-model diagnostics and analytic measured math.

No real measurement, production source permission, media or provider.
The independently executed grounded-turn-record gate is replayed on actual
registered numeric fixtures; only the parent runner owns shared policy wiring.
"""
import copy,json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from regress.f6_grounded_turn_record import registered
from regress.f6_native_loaded_turn import body_model
from regress.f6_terminal_route import ctx,write
from motion import grounded_turn_force as F,grounded_turn_force_authority as A,grounded_turn_record as G,worker as W
from character import skeleton as SK
from manifest import Manifest
from keys import make
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(c):
        c.tmp=tempfile.TemporaryDirectory();c.root=Path(c.tmp.name).resolve();c.results=[]
        for k in (0,1):
            h=c.root/str(k);h.mkdir();m,ids,proof,a=registered(h,k);ids=[i for i in ids if m.d['artifacts'][i]['kind']!='code']+['proof']
            actual=G.gate(ctx(m,'proof'));assert actual[0]['verdict']=='PASS',actual
            # Only diagnostic work-order helper exercised independent of root
            # policy registration; no synthetic approval or live force gate.
            observed=dict(gate='grounded-turn',rule_version=G.RULES,evidence_sha256=F.sha(actual),tool='DISPOSABLE exact executed diagnostic callback')
            with patch.object(A.N,'live',return_value=observed):work=A.diagnostic_work_payload(m,ids)
            order=work['scope']['recipe'];q=order['turns'][a['id']];p=json.loads(m.file('plan').read_bytes());S=json.loads(m.file('stage').read_bytes());M=json.loads(m.file('motion').read_bytes());rig=m.file('rig');sk=SK.load(rig);body=body_model(sk,q['actor'],rig)
            cal=dict(format=F.FORMAT,source_kind='SYNTHETIC_NUMERIC',recipe_sha256=F.sha(order),actor=q['actor'],action=q['action'],rig_sha256=q['rig_sha256'],body_parcels=body,sole_pressure_Pa={'L':250000.,'R':250000.},normal_capacity_N={'L':sk.data['mass_kg']*20.,'R':sk.data['mass_kg']*20.},ground_friction=.65,sole_contact_m={s:dict(max_gap_m=.006,max_compression_m=.001) for s in 'LR'},ground_material=q['ground_material'])
            file=write(h/'force-work.json',work);m.register('force-work',A.DIAG_WORK,str(file),parents=ids,draft=True)
            numeric=F.numeric(S,M,order,{q['action']:cal},h);print('actual source calibrated parcel force diagnostic',k,len(numeric['turns'][q['action']]['rows']),len(numeric['failures']),numeric['failures'][:2],flush=True)
            c.results.append((m,ids,observed,work,cal,S,M,numeric,sk))
    @classmethod
    def tearDownClass(c):c.tmp.cleanup()
    def test_actual_two_native_force_work_and_model_scopes(self):
        for k,(m,ids,observed,w,cal,S,M,r,sk) in enumerate(self.results):
            self.assertFalse(w['production_eligible']);self.assertTrue(r['full_numeric_coverage']);self.assertFalse(r['measurements_verified']);self.assertFalse(r['production_eligible'])
            q=r['turns'][cal['action']];self.assertEqual([x['i'] for x in q['rows']],list(range(1201)));self.assertEqual(q['source_effect_i'],390)
            self.assertTrue(all(x>0 for x in q['principal_inertia_min_kg_m2']))
            self.assertFalse(q['observed_trace_compatible']);self.assertFalse(F.qualified_result(r,w['scope']['recipe']))
            # These numeric fixture body parcels expose previously unproved
            # single-support turning torque, not asserted human measurements.
            self.assertFalse(r['model_feasible']);self.assertGreater(len(r['failures']),0)
            self.assertTrue(A.production_hold(m,['motion'],[]))
            roster=F.trace_roster(M,w['scope']['recipe']['turns'][cal['action']]);self.assertEqual(len(roster),1201);self.assertTrue(all(roster.values()))
    def test_wrong_fixture_and_foreign_measurement_refuse(self):
        m,ids,observed,w,cal,S,M,r,sk=self.results[0];order=w['scope']['recipe']
        for field,value in (('rig_sha256','0'*64),('recipe_sha256','1'*64),('action','foreign'),('ground_friction',2.),('ground_material',{}),('sole_contact_m',{'L':{'max_gap_m':.02,'max_compression_m':.001},'R':{'max_gap_m':.02,'max_compression_m':.001}})):
            bad=dict(cal,**{field:value})
            with self.assertRaises(ValueError,msg=field):F.validate(bad,order,sk)
        with self.assertRaises(ValueError):F.validate(cal,order,sk,measured=True)
        # Even disposable enrolled owner signing all exact original fixture
        # roots cannot turn a synthetic plan/rig into actual measurement.
        trust,sign=make(self.root/'disposable-keys',{'fixture-owner':'owner','fixture-reviewer':'reviewer'});m=Manifest(m.path,project=m.project,trust=trust)
        raw=write(m.root/'claimed-measured.json',dict(cal,source_kind='INDEPENDENT_MEASURED'));m.register('claimed-measured','data',str(raw))
        m.source('DISPOSABLE synthetic force fixture, not actual source',True,sign['fixture-owner']);self.assertTrue(m.source_ok())
        with patch.object(A.N,'live',return_value=observed),self.assertRaises(ValueError):A.review_payload(m,['force-work','claimed-measured'])
        # Fabricated authority label alone, even in a signed source graph,
        # never clears because exact current independent authority gate and
        # actual measured result/parents do not exist.
        forged=dict(format=A.KIND+'-1',status='SIGNED_EXACT_MEASURED_GROUNDED_TURN_FORCE_SCOPE',source_authority='MEASURED_GROUNDED_TURN_FORCE_SCOPE_VERIFIED',clears_grounded_turn_force_hold_only=True,measurement_scope_verified=True,production_eligible=False,motion=A.N.pin(m,'motion'),work=A.N.pin(m,'force-work'),source_permission_sha256=F.sha(m.d['source']),report=r)
        f=write(m.root/'false-authority.json',forged);m.register('false-authority',A.KIND,str(f),parents=['force-work','motion'],draft=True)
        self.assertTrue(A.production_hold(m,['motion','false-authority'],[]))
        # Diagnostic draft work/proof cannot become non-draft authority
        # ancestry. A source owner signing a fixture is not real source.
        semantic=[i for i in ids if i!='proof']
        with self.assertRaisesRegex(ValueError,'draft'):A.work_payload(m,semantic)
        held=dict(code='GROUNDED TURN FORCE SOURCE HOLD',gate=A.SG,artifact='motion')
        decl=A.declaration(A.WORK,'actual-work')
        self.assertFalse(A.permits_prequalification_hold(m,semantic,A.WORK,decl,held))
        self.assertFalse(A.permits_prequalification_hold(m,semantic,A.WORK,decl,dict(held,code='UNRELATED FAIL')))
        self.assertFalse(A.permits_prequalification_hold(m,semantic,A.DIAG_WORK,A.declaration(A.DIAG_WORK,'diag'),held))
        with patch.object(A.N,'live',return_value=observed),self.assertRaises(ValueError):A.diagnostic_work_payload(m,[i for i in ids if i!='rig'])
    def test_acyclic_non_draft_numeric_source_roles_no_diagnostic_parent(self):
        # Actual replay of exact numeric data under non-draft metadata flags,
        # deliberately still synthetic source. No source standing mocked.
        src,ids,observed,w,cal,S,M,r,sk=self.results[0]
        h=self.root/'acyclic-structural';h.mkdir();trust,keys=make(self.root/'acyclic-fixture-keys',{'fixture-owner':'owner','fixture-reviewer':'reviewer'});m=Manifest(h/'manifest.json',project='acyclic-disposable',trust=trust)
        for id,kind,parents in (('plan','plan-2',()),('layout','metric-layout',('plan',)),('stage','stage',('plan','layout')),('rig','skeleton',()),('model','data',()),('motion','motion',('plan','layout','stage','rig','model'))):
            m.register(id,kind,str(src.file(id)),parents=list(parents),draft=False)
        code=list(A.required_code(A.WORK))
        cids=['src:'+x for x in code];m.register_source_batch([(i,'code',str(R/v)) for i,v in zip(cids,code)])
        sem=['plan','layout','stage','rig','model','motion'];selected=sem+cids
        scope,_,_,_=A.replay_non_draft_source_roles(m,selected)
        self.assertEqual(set(scope['parents']),set(sem));self.assertEqual(scope['proof']['authority'],'INDEPENDENT_NUMERIC_TARGET_TURN_CHECK_ONLY')
        self.assertNotIn('proof',scope['parents']);self.assertTrue(all(not m.d['artifacts'][i]['draft'] for i in sem))
        m.source('DISPOSABLE numeric fixture, not real source authorization',True,keys['fixture-owner']);self.assertTrue(m.source_ok())
        with self.assertRaisesRegex(ValueError,'fixture'):A.work_payload(m,selected)
        blocker=dict(code='GROUNDED TURN FORCE SOURCE HOLD',gate=A.SG,artifact='motion')
        self.assertFalse(A.permits_prequalification_hold(m,selected,A.WORK,A.declaration(A.WORK,'work'),blocker))
        self.assertFalse(A.permits_prequalification_hold(m,selected,A.WORK,A.declaration(A.WORK,'work'),dict(blocker,code='UNRELATED FAIL')))
        # A draft dependency is not admissible even if its raw bytes match.
        m.register('rig','skeleton',str(src.file('rig')),draft=True)
        with self.assertRaisesRegex(ValueError,'draft'):A.replay_non_draft_source_roles(m,selected)
    def test_measurement_recipe_stable_only_for_identical_rebuilt_content(self):
        # Model real source renewal and regenerated layout review metadata
        # without any actual source authority (fixture keys/rig only).
        src,_,_,w,cal,S,M,_,_=self.results[0]
        h=self.root/'reapproval-fixture';h.mkdir()
        trust,keys=make(self.root/'reapproval-disposable-keys',{'fixture-owner':'owner'})
        m=Manifest(h/'manifest.json',project='reapproval-disposable',trust=trust)
        for i,kind,parents in (('plan','plan-2',()),('rig','skeleton',()),('model','data',())):
            m.register(i,kind,str(src.file(i)),parents=list(parents),draft=False)
        code=list(A.required_code(A.WORK));cids=['src:'+x for x in code];m.register_source_batch([(i,'code',str(R/v)) for i,v in zip(cids,code)])
        def regenerate():
            # Existing live approved layout route embeds source event in
            # documentary review receipt, while numeric layout bytes stay.
            r=write(h/'review.json',{'source_event':m.d['source']['event'],'fixture':True})
            m.register('layout-review','report',str(r),parents=['plan'],draft=False)
            for i,kind,parents in (('layout','metric-layout',('plan','layout-review')),('stage','stage',('plan','layout')),('motion','motion',('plan','layout','stage','rig','model'))):
                m.register(i,kind,str(src.file(i)),parents=list(parents),draft=False)
            ids=['plan','layout','stage','rig','model','motion',*cids]
            q=G.build(A.entries(m,ids,[]),diagnostic=True)
            p=json.loads(m.file('plan').read_bytes());order=F.recipe(p,S,M,q)
            return q,order
        m.source('DISPOSABLE original story and metric roots only',True,keys['fixture-owner']);self.assertTrue(m.source_ok())
        first_scope=F.sha(m.d['source']);first,old=regenerate()
        raw=write(h/'measured-root.json',{'format':'disposable-measurement-binding','recipe_sha256':F.sha(old)})
        m.register('measurement','data',str(raw));self.assertFalse(m.source_ok())
        m.source('DISPOSABLE renewed source includes independently obtained root',True,keys['fixture-owner']);self.assertTrue(m.source_ok())
        self.assertNotEqual(F.sha(m.d['source']),first_scope)
        second,new=regenerate()
        self.assertNotEqual(first['parents']['layout'],second['parents']['layout'])
        self.assertNotEqual(first['parents']['motion'],second['parents']['motion'])
        self.assertEqual(old,new)
        self.assertEqual(F.sha(old),json.loads(m.file('measurement').read_bytes())['recipe_sha256'])
        # Current metadata, exact pin identities remain distinct; stable
        # physical measurement commitment must never transplant an approval.
        with self.assertRaisesRegex(ValueError,'fixture'):A.work_payload(m,['plan','layout','stage','rig','model','motion',*cids])
        for role in ('layout','rig','model'):
            q=copy.deepcopy(second);q['parents'][role]['sha256']='a'*64
            self.assertNotEqual(F.sha(F.semantic_proof(q)),F.sha(F.semantic_proof(first)))
        q=copy.deepcopy(second);q['targets'][next(iter(q['targets']))]['position_m'][0]+=.001
        self.assertNotEqual(F.sha(F.semantic_proof(q)),F.sha(F.semantic_proof(first)))
        q=copy.deepcopy(second);q['parents']['motion']['sha256']='b'*64
        with self.assertRaises(ValueError):F.semantic_proof(q)
        q=copy.deepcopy(second);q['parents']['layout']['version']=True
        with self.assertRaises(ValueError):F.semantic_proof(q)
class MixedCastControls(unittest.TestCase):
    def test_real_mixed_cast_recheck_all_rigs_calibrate_turn_only(self):
        from regress.f6_grounded_turn import fixture
        from regress.f6_foot_roll import fixture as foot
        import f6_motion as M0
        from motion import stage as ST,solve as SOL,grounded_turn as GT
        from regress.f6_motion_worker import layout_doc
        with tempfile.TemporaryDirectory() as td:
            h=Path(td);_,L,_,rigs,a=fixture(h,0)
            P=M0.planner.make(M0.story.text_source('In a shop, a clerk waits near a clock. A guard waits. The clerk turns toward the clock.'),seconds=5,delivery_rates=(24,48,60))
            prior=a['id'];a=next(v for v in P['actions'] if v['verb']=='turn')
            q=L['requests'].pop(prior);q['params'][GT.PARAM]['plan_sha256']=P['plan_sha256'];q['params'][GT.PARAM]['action']=a['id'];L['requests'][a['id']]=q
            _,r=foot(h,1);rigs['small']=str(r);L['people']['guard']=dict(skeleton='small',at=[-2.,1.],surface='shop_ground',facing=155.)
            S=ST.from_plan(P,L);M,why=SOL.solve(S,rigs);self.assertIsNotNone(M,why);self.assertEqual(M['solver']['independent_native_checks']['failed'],0);self.assertEqual(set(M['skeletons']),{'clerk','guard'})
            m=Manifest(h/'manifest.json',project='mixed-cast-diagnostic')
            pp=write(h/'plan.json',P);lp=write(h/'layout.json',layout_doc(P,pp.read_bytes(),L));sp=write(h/'stage.json',S);mp=write(h/'motion.json',M)
            sem=['plan','layout','stage','clerk-rig','guard-rig','model','motion']
            for i,k,f,parents in (('plan','plan-2',pp,()),('layout','metric-layout',lp,('plan',)),('stage','stage',sp,('plan','layout')),('clerk-rig','skeleton',Path(rigs['tall']),()),('guard-rig','skeleton',Path(rigs['small']),()),('model','data',W.MODEL,()),('motion','motion',mp,tuple(sem[:-1]))):
                m.register(i,k,str(f),parents=list(parents),draft=False)
            code=list(A.required_code(A.WORK));cids=['src:'+x for x in code];m.register_source_batch([(i,'code',str(R/v)) for i,v in zip(cids,code)]);ids=sem+cids
            scope,_,_,_=A.replay_non_draft_source_roles(m,ids)
            self.assertEqual(set(scope['scene_rigs']),{'clerk','guard'});self.assertEqual(set(scope['rigs']),{a['id']});self.assertEqual(scope['rigs'][a['id']],scope['scene_rigs']['clerk'])
            self.assertEqual(set(scope['parents']),set(sem))
            self.assertEqual(set(scope['recipe']['turns']),{a['id']})
            q=G.build(A.entries(m,ids,[]),diagnostic=True);f=write(h/'proof.json',q);m.register('proof',G.KIND,str(f),parents=ids,draft=True)
            live=G.gate(ctx(m,'proof'));self.assertEqual(live[0]['verdict'],'PASS',live)
            with patch.object(A.N,'live',return_value=dict(disposable_actual_callback=F.sha(live))):
                d=A.diagnostic_work_payload(m,sem+['proof'])
            self.assertEqual(d['scope']['scene_rigs'],scope['scene_rigs']);self.assertEqual(d['scope']['rigs'],scope['rigs'])
            self.assertEqual(d['scope']['recipe'],scope['recipe'])
            rig=Path(rigs['tall']);sk=SK.load(rig);order=scope['recipe'];actor=order['turns'][a['id']];body=body_model(sk,'clerk',rig)
            cal=dict(format=F.FORMAT,source_kind='SYNTHETIC_NUMERIC',recipe_sha256=F.sha(order),actor='clerk',action=a['id'],rig_sha256=actor['rig_sha256'],body_parcels=body,sole_pressure_Pa={'L':250000.,'R':250000.},normal_capacity_N={'L':sk.data['mass_kg']*20.,'R':sk.data['mass_kg']*20.},ground_friction=.65,sole_contact_m={s:dict(max_gap_m=.006,max_compression_m=.001) for s in 'LR'},ground_material=actor['ground_material'])
            numeric=F.numeric(S,M,order,{a['id']:cal},h);self.assertEqual(set(numeric['turns']),{a['id']});self.assertTrue(numeric['full_numeric_coverage']);self.assertFalse(numeric['production_eligible'])
            self.assertTrue(A.production_hold(m,['motion'],[]))
            with self.assertRaises(ValueError):F.numeric(S,M,order,{a['id']:cal,'idle-guard':cal},h)
            with self.assertRaisesRegex(ValueError,'scene rig'):A.replay_non_draft_source_roles(m,[i for i in ids if i!='guard-rig'])
            with self.assertRaisesRegex(ValueError,'actor roster'):A.scene_rig_roles(m,sem,S,dict(M,skeletons={'clerk':M['skeletons']['clerk']}),'motion')
            # No foreign extra rig or same-byte aliased role; current source
            # actual motion must directly select both exact rig artifacts.
            foreign=write(h/'foreign-rig.json',{'fixture':True});m.register('foreign-rig','skeleton',str(foreign),draft=False)
            with self.assertRaisesRegex(ValueError,'foreign or missing'):A.replay_non_draft_source_roles(m,ids+['foreign-rig'])
            m.register('motion','motion',str(mp),parents=[i for i in sem[:-1] if i!='guard-rig'],guard_parents=['guard-rig'],draft=False)
            with self.assertRaisesRegex(ValueError,'direct native motion input'):A.replay_non_draft_source_roles(m,ids)
            print('mixed cast full native F3',M['solver']['independent_native_checks']['failed'],'actors',sorted(scope['scene_rigs']),'calibration actions',list(numeric['turns']),'held numeric ticks',len(numeric['failures']),flush=True)
    def test_diagnostic_force_worker_exact_native_receipts_only(self):
        import gateset as GS,policy as PL
        src,_,_,_,_,_,_,_,_=self.results[0]
        h=self.root/'turn-receipt-sibling';h.mkdir();m=Manifest(h/'manifest.json',project='turn-report-disposable')
        for i,k,p in (('plan','plan-2',()),('layout','metric-layout',('plan',)),('rig','skeleton',()),('model','data',())):m.register(i,k,str(src.file(i)),parents=list(p),draft=True)
        for i,kind,parents in (('stage','stage',['plan','layout']),('motion','motion',['plan','layout','stage','rig','model'])):
            d=h/'.store'/i/'version1'/i;d.mkdir(parents=True);f=d/(i+'.json');f.write_bytes(src.file(i).read_bytes());r=write(d/'receipt.json',dict(fixture=i))
            m.register(i,kind,str(f.relative_to(h)),parents=parents,draft=True);m.register(i+'-report','report',str(r.relative_to(h)),parents=parents,draft=True)
        reports=['stage-report','motion-report'];sem=['plan','layout','stage','rig','model','motion'];code=list(A.required_code(A.DIAG_WORK));cids=['src:'+x for x in code];m.register_source_batch([(i,'code',str(R/v)) for i,v in zip(cids,code)])
        q=G.build(A.entries(m,sem+cids,[]),diagnostic=True);f=write(h/'proof.json',q);m.register('proof',G.KIND,str(f),parents=sem+cids,guard_parents=reports,draft=True)
        ids=sem+['proof'];guards=cids+reports;live=GS.run_gates(m,'proof',PL.POLICY,ctx(m,'proof'));self.assertEqual(live['grounded-turn'],'PASS',live)
        work=A.diagnostic_work_payload(m,ids,guards);self.assertEqual(set(work['scope']['nonsemantic_report_siblings']['selected']),set(reports));self.assertEqual(set(work['scope']['nonsemantic_report_siblings']['proof']),set(reports));self.assertFalse(work['production_eligible'])
        decl=A.declaration(A.DIAG_WORK,'diag-work');out=h/'work';A.stage_metadata(m,R,{},ids,guards,out,decl,mode=A.DIAG_WORK)
        m.register('diag-work',A.DIAG_WORK,str(out/decl['path']),parents=ids,guard_parents=guards,draft=True)
        self.assertEqual(A.diagnostic_work_gate(ctx(m,'diag-work'))[0]['verdict'],'PASS')
        bad=write(h/'foreign.json',{});m.register('foreign','report',str(bad),parents=['plan'],draft=True)
        with self.assertRaisesRegex(ValueError,'sibling report'):A.diagnostic_work_payload(m,ids,guards+['foreign'])
        for mode in (A.WORK,A.REVIEW,A.KIND):
            with self.assertRaises(ValueError):A.articulation_guards(m,ids,reports,mode)
        with self.assertRaises(ValueError):A.diagnostic_work_payload(m,[i for i in ids if i!='rig'],guards+['rig'])
class GuardControls(unittest.TestCase):
    def test_explicit_guard_scope_and_work_articulation_roster(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);h=Path(temp.name)
        m=Manifest(h/'manifest.json',project='guard-scope-disposable')
        for i,kind,parents in (('plan','plan-2',()),('layout','metric-layout',('plan',)),('stage','stage',('plan','layout')),('rig','skeleton',()),('model','data',()),('motion','motion',('plan','layout','stage','rig','model'))):
            f=write(h/(i+'.json'),{'requests':[{'params':{'grounded_target_turn':{}}}]} if i=='stage' else {'fixture':i});m.register(i,kind,str(f),parents=list(parents),draft=False)
        art=write(h/'art.json',dict(format='articulation-2',skeleton=A.N.pin(m,'rig')))
        m.register('art','articulation',str(art),parents=['rig'],draft=False)
        self.assertRaises(ValueError,A.articulation_guards,m,['rig'],[],A.WORK)
        self.assertRaises(ValueError,A.articulation_guards,m,['rig'],['art'],A.REVIEW)
        self.assertRaises(ValueError,A.articulation_guards,m,['rig'],['art','art'],A.WORK)
        self.assertRaises(ValueError,A.articulation_guards,m,['rig'],['model'],A.WORK)
        # Scope-only mock verifies the callback seam, not actual articulation
        # or live measured source authority. Exact actual unapproved art refuses.
        with self.assertRaises(ValueError):A.articulation_guards(m,['rig'],['art'],A.WORK)
        from gates import bodies as B
        with patch.object(B,'guarded_articulation',return_value=True):
            self.assertEqual(A.articulation_guards(m,['rig'],['art'],A.WORK),{'rig':'art'})
            self.assertRaises(ValueError,A.articulation_guards,m,[],['art'],A.WORK)
        forged=write(h/'forged.json',dict(motion=A.N.pin(m,'motion')))
        m.register('authority',A.KIND,str(forged),parents=['motion'],draft=False)
        self.assertTrue(A.production_hold(m,['motion'],[],qualification_scope=['authority']))
        self.assertRaises(ValueError,A.verified_qualification_guards,m,['motion'],['authority'])
        self.assertRaises(ValueError,A.verified_qualification_guards,m,['rig'],['authority'])
        # Scope routing only: mocked verifier never implies actual clearance.
        with patch.object(A,'verified_authority',return_value=True) as verify:
            self.assertTrue(A.production_hold(m,['motion'],[],qualification_scope=[]))
            verify.assert_not_called()
            self.assertEqual(A.production_hold(m,['motion'],[],qualification_scope=['authority']),[])
            self.assertEqual(A.verified_qualification_guards(m,['motion'],['authority']),('authority',))
            self.assertRaises(ValueError,A.verified_qualification_guards,m,['rig'],['authority'])
            self.assertRaises(ValueError,A.verified_qualification_guards,m,['motion'],['authority','authority'])
            indirect=write(h/'indirect.json',{'format':'guard-only-fixture'})
            m.register('indirect','data',str(indirect),parents=['rig'],guard_parents=['motion'],draft=False)
            self.assertRaises(ValueError,A.verified_qualification_guards,m,['indirect'],['authority'])
    def test_articulation_scope_includes_nonturning_scene_rig(self):
        from gates import bodies as B
        with tempfile.TemporaryDirectory() as td:
            h=Path(td);m=Manifest(h/'manifest.json',project='mixed-art-guard-roles')
            for i in ('clerk','guard'):
                f=write(h/(i+'.json'),{'fixture':i});m.register(i,'skeleton',str(f),draft=False)
                f=write(h/(i+'-art.json'),dict(format='articulation-2',skeleton=A.N.pin(m,i)));m.register(i+'-art','articulation',str(f),parents=[i],draft=False)
            # The real source/articulation gate stays unavailable on this
            # fixture; mock only tests exact guard role and cardinality.
            with patch.object(B,'guarded_articulation',return_value=True):
                self.assertRaises(ValueError,A.articulation_guards,m,['clerk','guard'],['clerk-art'],A.WORK)
                self.assertEqual(A.articulation_guards(m,['clerk','guard'],['clerk-art','guard-art'],A.WORK),{'clerk':'clerk-art','guard':'guard-art'})
            self.assertRaises(ValueError,A.articulation_guards,m,['clerk','guard'],['clerk-art','guard-art'],A.WORK)
class MathControls(unittest.TestCase):
    def test_paired_math_contact_wrench_and_observed_trace(self):
        # Nonzero yaw torque from actual mathematically defined bilateral
        # uniform pressure patches. Disposable known synthetic control.
        patches={};trace={};C=np.array([0.,1.,0.])
        for side,x,fz in (('L',.15,10.),('R',-.15,-10.)):
            center=np.array([x,0.,0.]);vertices=np.array([[-.1,0.,-.1],[-.1,0.,.1],[.1,0.,.1],[.1,0.,-.1]])+center
            patches[side]=dict(group=side,vertices=vertices,normal=np.array([0.,1.,0.]),capacity_N=600.,pressure_Pa=100000.,mu=.65)
            trace[side]=dict(contact_id=side,reference_world_m=center.tolist(),force_world_N=[0.,350.,fz],moment_at_reference_Nm=[0.,0.,0.],peak_pressure_Pa=10000.)
        force=np.array([0.,700.,0.]);moment=np.array([0.,-3.,0.]);u=dict(force_N=0.,moment_Nm=0.,peak_pressure_Pa=0.)
        self.assertIsNotNone(F.PC.distributed_wrench(list(patches.values()),force,moment,C));result=F.measured_tick(patches,trace,force,moment,C,u);self.assertIsNotNone(result);self.assertAlmostEqual(result['moment_residual_Nm'],0.)
        for op in ('wrong_torque','pressure','foreign','distant_reference'):
            q=copy.deepcopy(trace);target=moment.copy()
            if op=='wrong_torque':target[1]*=-1
            elif op=='pressure':q['L']['peak_pressure_Pa']=1.
            elif op=='foreign':q['L']['contact_id']='R'
            else:q['L']['reference_world_m'][0]=1000.
            self.assertIsNone(F.measured_tick(patches,q,force,target,C,u))
    def test_dynamic_trace_source_and_exact_tick_roster(self):
        order=dict(turns={'a':dict(actor='x',action='a',rig_sha256='f'*64,native_i=[0,7])})
        cal=dict(actor='x',action='a',rig_sha256='f'*64,sole_pressure_Pa={'L':100000.,'R':100000.})
        active={k:{'L':dict(group='left'), 'R':dict(group='right')} for k in range(8)}
        row={s:dict(contact_id=g['group'],reference_world_m=[-.15,0.,-.1],force_world_N=[0.,350.,-10.],moment_at_reference_Nm=[0.,-.5,0.],peak_pressure_Pa=10000.) for s,g in active[0].items()}
        trace=dict(format=F.OBS,source_class='SYNTHETIC_NUMERIC',recipe_sha256=F.sha(order),calibration_sha256=F.sha(cal),actor='x',action='a',rig_sha256='f'*64,instrument='disposable mathematical control',source_identity='fixture',uncertainty=dict(force_N=0.,moment_Nm=0.,peak_pressure_Pa=0.),rows=[dict(i=k,contacts=copy.deepcopy(row)) for k in range(8)])
        self.assertEqual(len(F.trace_validate(trace,cal,order,active,70.,1.7,measured=False)[0]),8)
        with self.assertRaises(ValueError):F.trace_validate(trace,cal,order,active,70.,1.7,measured=True)
        for op in ('missing','bool_tick','foreign_contact','excess_uncertainty','stale_rig'):
            q=copy.deepcopy(trace)
            if op=='missing':q['rows'].pop()
            elif op=='bool_tick':q['rows'][0]['i']=False
            elif op=='foreign_contact':q['rows'][0]['contacts']['L']['contact_id']='right'
            elif op=='excess_uncertainty':q['uncertainty']['moment_Nm']=1000.
            else:q['rig_sha256']='0'*64
            with self.assertRaises(ValueError):F.trace_validate(q,cal,order,active,70.,1.7,measured=False)
    def test_exact_qualification_algebra_only_not_source_approval(self):
        # Positive branch of technical sufficiency, with disposable metadata.
        # This does NOT pass the independent source signature/fixture gates.
        order=dict(turns={'a':dict(actor='x',native_i=[0,7],source_effect_i=4)})
        report=dict(format=F.RESULT,recipe_sha256=F.sha(order),calibration_kinds={'a':'INDEPENDENT_MEASURED'},trace_sha256={'a':'a'*64},turns={'a':dict(actor='x',native_i=[0,7],source_effect_i=4,model_feasible=True,observed_trace_compatible=True,rows=[dict(i=k,model_feasible=True,measured_feasible=True) for k in range(8)],failures=[])},full_numeric_coverage=True,model_feasible=True,observed_trace_compatible=True,measurements_verified=False,production_eligible=False,failures=[])
        self.assertTrue(F.qualified_result(report,order));self.assertFalse(report['production_eligible'])
        for op in ('synthetic','missing_tick','wrong_tick','no_trace'):
            q=copy.deepcopy(report)
            if op=='synthetic':q['calibration_kinds']['a']='SYNTHETIC_NUMERIC'
            elif op=='missing_tick':q['turns']['a']['rows'].pop()
            elif op=='wrong_tick':q['turns']['a']['rows'][0]['i']=True
            else:q['trace_sha256']=None
            self.assertFalse(F.qualified_result(q,order))
if __name__=='__main__':unittest.main(verbosity=2)
