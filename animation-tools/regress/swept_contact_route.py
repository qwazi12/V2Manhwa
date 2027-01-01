"""Native bearing source guard integration, no production source keys or media."""
import copy,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import approved_native as NativeFixture
from motion import approved_native as N,layout_approved as A,solve as SOLVE
from world import swept_contact_authority as C,swept_body_authority as SBA,swept_world_authority as SWA,swept_clearance_authority as SC,swept_source_intent as SI
import signer as SG
from manifest import Manifest
import gateset as GS,policy as PL,registry as REG
from studio import native_gates as NG
class Tests(unittest.TestCase):
    def test_two_actual_native_coordinator_guard_partitions(self):
        cases=[dict(text='A courier walks along a path.',actors={'courier':('tall',0,0,0)},props={},route=('path',0,.4)),dict(text='A clerk walks along a hallway.',actors={'clerk':('small',0,0,0)},props={},route=('hallway',0,.3))]
        for case in cases:
            # Existing fixture only mocks unrelated upstream art standing,
            # never an actual signed swept bearing source or native guard.
            with patch.object(A.PC,'approved'),patch.object(A,'rig_guard'),patch.object(A,'current_actor_bindings',return_value=[]):
                m,project,put,stage,rigs,sheets,arts=NativeFixture.Tests.fixture(self,case)
                ctx=stage(N,N.STAGE,'stage',['plan','layout'],[]);self.assertEqual(NG.stage(ctx)[0]['verdict'],'PASS',NG.stage(ctx))
                who=next(iter(case['actors']));raw=dict(format=C.PARCEL_SOURCE,capture_class='SYNTHETIC_NUMERIC',actor=who)
                put('bearing-parcel','data',raw);ref=C.PC.pin(m.d['artifacts']['bearing-parcel'])
                d=dict(format=C.PACKET,capture_class='SYNTHETIC_NUMERIC',project_identity=m.source_scope()['identity'],plan=SI.target('plan','plan-2',m.d['artifacts']['plan']['version'],A.CEL.read(m.file('plan'))),stage=SI.target('stage','stage',m.d['artifacts']['stage']['version'],A.CEL.read(m.file('stage'))),motion_commitment='a'*64,world_review_sha256='b'*64,body_review_sha256='c'*64,instrument='disposable fixture only',method='INDEPENDENT_CONTINUOUS_CONTACT_FORCE_PRESSURE_INTERVAL_BOUNDS',contacts={'fixture':dict(kind='sole',actor=who)},body_parcels={who:ref},author='fixture-reviewer',author_statement=None,approval=None)
                put('bearing-packet','data',d)
                # Renew only the disposable fixture's source grant after the
                # raw roots are registered. Never use actual trust or keys.
                owner=SG.Signer(m.root.parent/'keys-temp'/'keys'/'fixture-owner','fixture-owner')
                m.source('disposable fixture owner scope for guard controls only',True,owner);self.assertTrue(m.source_ok())
                direct=['plan','layout','stage',*rigs,*sheets,*arts,'segment-model']
                with patch.object(SOLVE,'solve',side_effect=AssertionError('must refuse BEFORE actual solve')):
                    with self.assertRaisesRegex(Exception,'missing/aliased source body parcel guard role'):
                        stage(N,N.MOTION,'missing-parcel',direct,['bearing-packet'])
                    with self.assertRaisesRegex(Exception,'missing independently documented world/contact role scope'):
                        stage(N,N.MOTION,'missing-world',direct,['bearing-packet','bearing-parcel'])
                    with self.assertRaisesRegex(Exception,'exact current plan/layout/stage'):
                        stage(N,N.MOTION,'guard-as-direct',direct+['bearing-parcel'],['bearing-packet'])
                    # This test-only upstream world/body return reaches the
                    # actual independent contact guard; it must STILL refuse
                    # synthetic/disposable sources before solver. No source
                    # capture or approval is created by the test.
                    with patch.object(SWA,'review_scope',return_value={'expected_motion':'a'*64}),patch.object(SBA,'review_scope',return_value={'expected_motion':'a'*64}):
                        with self.assertRaisesRegex(Exception,'actual independent current bearing source not authorized'):
                            stage(N,N.MOTION,'synthetic-bearing',direct,['bearing-packet','bearing-parcel'])
                    x=dict(d,capture_class='INDEPENDENT_MEASURED');put('bearing-packet','data',x)
                    m.source('disposable fixture relabel control',True,owner)
                    with patch.object(SWA,'review_scope',return_value={'expected_motion':'a'*64}),patch.object(SBA,'review_scope',return_value={'expected_motion':'a'*64}):
                        with self.assertRaisesRegex(Exception,'actual independent current bearing source not authorized'):
                            stage(N,N.MOTION,'relabel-bearing',direct,['bearing-packet','bearing-parcel'])
                for i in ('missing-parcel','missing-world','guard-as-direct','synthetic-bearing','relabel-bearing'):self.assertNotIn(i,m.d['artifacts'])
                self.assertFalse(any(m.root.joinpath('.staging').rglob('motion.json')))
    def test_exact_source_root_grant_circularity_two_native_sources(self):
        from motion import layout_requirements_record as MR
        from motion import worker as W
        for case in (dict(text='A courier walks along a path.',actors={'courier':('tall',0,0,0)},props={},route=('path',0,.4)),dict(text='A clerk walks along a hallway.',actors={'clerk':('small',0,0,0)},props={},route=('hallway',0,.3))):
            with patch.object(A.PC,'approved'),patch.object(A,'rig_guard'),patch.object(A,'current_actor_bindings',return_value=[]):
                m,project,put,stage,rigs,sheets,arts=NativeFixture.Tests.fixture(self,case)
                old=stage(N,N.STAGE,'stage',['plan','layout'],[]);self.assertEqual(NG.stage(old)[0]['verdict'],'PASS')
                prev=copy.deepcopy(C.PC.pin(m.d['artifacts']['stage']));old_raw=old.file.read_bytes();old_event=m.d['source']['event']
                want=copy.deepcopy(C.PC.selected(m.d['artifacts']['review']))
                # Current v2 packet needs the complete stage pin. It is a
                # new source root, so the exact old owner grant cannot stand.
                from character.common import signed
                import uuid
                author=SG.Signer(m.root.parent/'keys-temp'/'keys'/'fixture-author','fixture-author')
                review_signer=SG.Signer(m.root.parent/'keys-temp'/'keys'/'fixture-reviewer','fixture-reviewer')
                intent=dict(format=C.PACKET,capture_class='SYNTHETIC_NUMERIC',project_identity=m.source_scope()['identity'],plan=SI.target('plan','plan-2',m.d['artifacts']['plan']['version'],A.CEL.read(m.file('plan'))),stage=SI.target('stage','stage',prev['version']+1,A.CEL.read(old.file)),motion_commitment='a'*64,world_review_sha256='b'*64,body_review_sha256=None,instrument='disposable structural fixture',method='INDEPENDENT_CONTINUOUS_CONTACT_FORCE_PRESSURE_INTERVAL_BOUNDS',contacts={'fixture':dict(kind='static-prop-base')},body_parcels={},author='fixture-author',author_statement=None,approval=None)
                intent['author_statement']=signed(C.facts(intent,m.project,None,False),author,'2026-12-31T00:00:00Z',uuid.uuid4().hex)
                intent['approval']=signed(C.facts(intent,m.project,None,True),review_signer,'2026-12-31T00:00:00Z',uuid.uuid4().hex)
                put('legacy-bearing-root','data',dict(format='legacy-full-pin-cycle-fixture',stage=prev))
                put('late-bearing-root','data',intent)
                self.assertFalse(m.source_ok())
                owner=SG.Signer(m.root.parent/'keys-temp'/'keys'/'fixture-owner','fixture-owner')
                reviewer=SG.Signer(m.root.parent/'keys-temp'/'keys'/'fixture-reviewer','fixture-reviewer')
                m.source('disposable source regrant cycle control',True,owner);self.assertTrue(m.source_ok());self.assertNotEqual(old_event,m.d['source']['event'])
                self.assertEqual(NG.stage(old)[0]['verdict'],'FAIL')
                # Exact identical source geometry replay under current grant
                # makes a NEW artifact version/fingerprint despite identical
                # numerical stage bytes; old reviewed stage pin is now stale.
                stage(MR,MR.REQUEST,'metric-work',['story','plan','src-record'],[])
                stage(MR,MR.CANDIDATE,'metric-candidate',['metric-work',*want],arts)
                review=stage(A,A.REVIEW,'review',want,arts);d=A.CEL.read(review.file)
                for gate,rule,by in [(A.OWNER,A.OWNER_RULE,owner),(A.REVIEWER,A.SRC_RULE,reviewer)]:m.record('review',gate,'PASS',A.decision(gate,d),rule,by=by)
                stage(A,A.CONSTRAINT,'constraints',['review','plan',*rigs],arts)
                stage(A,A.LAYOUT,'layout',['constraints','plan',*rigs],[*arts,'metric-candidate'])
                now=stage(N,N.STAGE,'stage',['plan','layout'],[]);self.assertEqual(NG.stage(now)[0]['verdict'],'PASS')
                curr=C.PC.pin(m.d['artifacts']['stage']);self.assertEqual(old_raw,now.file.read_bytes());self.assertNotEqual(prev['fp'],curr['fp']);self.assertNotEqual(prev['version'],curr['version'])
                rec={'stage':(now.file,m.d['artifacts']['stage'])}
                with self.assertRaises(ValueError):SBA.current_id(rec,prev,'stage',['stage'])
                self.assertEqual(SBA.current_id(rec,curr,'stage',['stage']),'stage')
                direct=['plan','layout','stage',*rigs,*sheets,*arts,'segment-model'];guards=['late-bearing-root']
                live,c,records=N.TREE.selected_tree(m,ROOT,project,direct,guards)
                bound=SI.bind(live,c,records,direct,guards,'late-bearing-root',expected_format=intent['format'])
                self.assertEqual(bound['actual_stage'],curr);self.assertEqual(bound['semantic_stage_sha256'],intent['stage']['semantic_sha256']);self.assertFalse(bound['production_release'])
                # The separate disposable signatures were made BEFORE
                # the new source grant, and remain bound to the intended
                # content/identity, while the full graph fingerprint differs.
                C.verify_signers(intent,live,m.d['artifacts']['stage'])
                for rid in rigs:
                    ri=m.d['artifacts'][rid];intent_rig=SI.rig_target(rid,ri['version'],m.file(rid).read_bytes())
                    self.assertEqual(SI.current_rig(live,records,direct,intent_rig)[2],C.PC.pin(ri))
                    with self.assertRaises(ValueError):SI.current_rig(live,records,[x for x in direct if x!=rid],intent_rig)
                # Source signatures can be bound to stable expected stage
                # identity and semantic sha, never a fabricated prior fp.
                self.assertNotEqual(SI.signing_target(intent['stage'])['fp'],curr['fp'])
                put('foreign-stage','stage',now.file.read_bytes(),['plan','layout'])
                other=['foreign-stage' if k=='stage' else k for k in direct]
                live,c,records=N.TREE.selected_tree(m,ROOT,project,other,guards)
                with self.assertRaisesRegex(ValueError,'not exact direct selected'):
                    SI.bind(live,c,records,other,guards,'late-bearing-root',expected_format=intent['format'])
                # Exact same current bytes at the wrong version/expected
                # role cannot be matched solely by their digest.
                for fault in ('version','semantic_sha256'):
                    x=dict(intent['stage'],**{fault:99 if fault=='version' else '0'*64})
                    with self.assertRaises(ValueError):SI.current_target(m,{'stage':(now.file,m.d['artifacts']['stage'])},['stage'],x,'stage')
                print('source grant cycle',case['text'],prev['version'],curr['version'],prev['sha256']==curr['sha256'],prev['fp']!=curr['fp'],flush=True)
    def test_actual_registered_routed_sweeps_no_source_cannot_pass(self):
        import tempfile
        from f6_motion import fixture,numeric_skeleton,S
        from motion import worker as W
        from gateset import Ctx
        policy={'gates':{'motion':{g:PL.POLICY['gates']['motion'][g] for g in ('swept-world-support','swept-world-solids')}}}
        for k in (0,1):
            with tempfile.TemporaryDirectory() as t:
                root=Path(t).resolve();paths={v:numeric_skeleton(root,v) for v in ('small','tall')}
                P,L,stage=fixture(k);d,why=S.solve(stage,paths);self.assertIsNotNone(d,why)
                m=Manifest(root/'manifest.json',project='diagnostic-bearing-route')
                rig=next(iter(d['skeletons'].values()));m.register('rig','skeleton',Path(rig['path']).name,draft=True)
                f=root/'motion.json';f.write_bytes(W.canon(d));m.register('motion','motion',f.name,parents=['rig'],draft=True)
                r=GS.run_gates(m,'motion',policy,Ctx(ROOT,{},f,m=m,id='motion'))
                self.assertEqual(set(r.values()),{'NEEDS REVIEW'},r)
                a=m.d['artifacts']['motion']
                for gate,prefix in [('swept-world-support','SWW'),('swept-world-solids','SWO')]:
                    rv=policy['gates']['motion'][gate];rows=GS.witness_rows(m,'motion',a['version'],a['fp'],gate,rv)
                    self.assertEqual({x['rule']:x['verdict'] for x in rows},{prefix+'-01':'PASS',prefix+'-02':'NEEDS REVIEW'})
                    self.assertTrue(next(x for x in rows if x['rule']==prefix+'-02')['missing_units'])
                    self.assertEqual(m.verdict('motion',gate,rv)['tool'],gate+'@'+GS.ident(GS.routed('motion',gate)[1]))
                bad=root/'guard-only.json';bad.write_bytes(f.read_bytes());m.register('guard-only','motion',bad.name,guard_parents=['rig'],draft=True)
                r=GS.run_gates(m,'guard-only',policy,Ctx(ROOT,{},bad,m=m,id='guard-only'))
                self.assertEqual(set(r.values()),{'FAIL'},r)
                GS.reset_witness(m)
    def test_current_rule_versions_and_unique_registry(self):
        rows,bad=REG.collect();self.assertFalse([q for q in bad if 'swept' in q['entity']])
        required={'world/swept_source_intent.py','studio/source_review_identity.py','finish/production_cels.py','character/common.py','world/background_plan.py','world/geometry_roles.py','world/prop_continuity.py','world/rigid_angular.py','motion/supported_posture.py','world/anatomical_segment_model_v1.json','plan/schema.py','plan/actions.json'}
        for kind,gate in [('motion','swept-world-support'),('motion','swept-world-solids'),('motion','bound'),('stage','stage')]:
            self.assertFalse(required-set(GS.ROUTES[kind][gate][1]),(kind,gate,required-set(GS.ROUTES[kind][gate][1])))
        for gate,version,callback,rules in (
            ('swept-world-support',SC.BODY_RULES,SC.body_gate,('SWW-01','SWW-02')),
            ('swept-world-solids',SC.WORLD_RULES,SC.world_gate,('SWO-01','SWO-02'))):
            self.assertEqual(PL.POLICY['gates']['motion'][gate],version)
            fn,files=GS.routed('motion',gate);self.assertIs(fn,callback)
            for name in rules:
                found=[q for q in rows if q['id']==name];self.assertEqual(len(found),1)
                self.assertEqual(REG.checker_problem(found[0]),'')
                for ref in found[0]['controls']+found[0]['faults']:self.assertFalse(REG.test_exists(ref),ref)
if __name__=='__main__':unittest.main(verbosity=2)
