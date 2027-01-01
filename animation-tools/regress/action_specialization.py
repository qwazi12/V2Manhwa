"""Exact source/stage diagnostic specialization, no actual motion/media/approval."""
import copy,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress')]
from motion import action_envelope as AE,stage as ST
from plan import story
from f6_elevated_step import fixture as elevated
from f6_seat_cycle import fixture as seated
from f6_grounded_turn import fixture as turn
from f5_prop_handoff import plan as prop_plan,layout as prop_layout,GIVE,OFFER,TAKE
from studio import capability_preflight as CP

def row(P,S,a):
    return next(x for x in AE.roster(P,story.OfflineReader().read(P['source']),S)['actions'] if x['action']==a['id'])

class Tests(unittest.TestCase):
    def exact(self,P,S,a,lane):
        q=row(P,S,a);self.assertEqual(q['ordinary_status'],'BLOCKED_SPECIALIZED_SOURCE_AUTHORITY',q);self.assertIsNone(q['ordinary_family'])
        d=q['specialized_source_diagnostic'];self.assertEqual(d['lane'],lane);self.assertEqual(d['binding_status'],'EXACT_DIAGNOSTIC_STAGE_BINDING',d)
        self.assertFalse(d['ordinary_authority']);self.assertFalse(d['physical_motion_verified']);self.assertFalse(d['source_calibration_verified']);self.assertFalse(d['production_ready']);return d
    def test_two_actual_elevated_source_stage_bindings_and_false_proxy(self):
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                root=Path(t)/str(k);root.mkdir();P,L,rig,a=elevated(root,k);S=ST.from_plan(P,L);self.assertFalse(ST.problems(S),ST.problems(S));d=self.exact(P,S,a,'elevated-step')
                self.assertEqual(d['expected_handler'],'elevated_step');self.assertEqual(d['scope']['surface'],a['target'])
                self.assertEqual(d['source_binding']['native_effect'],P['timing']['actions'][a['id']]['effect']*10)
                raw=' '.join(x['text'] for x in P['source']['units']).encode();pr=CP.canonical(P);sr=CP.canonical(S)
                report=CP.probe(raw,CP.sha(raw),'typed-text',plan_raw=pr,plan_sha256=CP.sha(pr),stage_raw=sr,stage_sha256=CP.sha(sr))
                q=next(x for x in report['ordinary_action_envelope']['actions'] if x['action']==a['id']);self.assertEqual(q['specialized_source_diagnostic']['binding_status'],'EXACT_DIAGNOSTIC_STAGE_BINDING')
                self.assertFalse(any(x['feature']=='native-action-missing-or-substituted' and x['action']==a['id'] for x in report['demands']))
                self.assertFalse(report['production_ready'])
                for fault in ('generic-plant','foreign-surface','source-clock'):
                    bad=copy.deepcopy(S);r=next(x for x in bad['requests'] if x['id']==a['id'])
                    if fault=='generic-plant':r['verb']='plant'
                    elif fault=='foreign-surface':r['params']['elevated_step']['destination_surface']='other'
                    else:r['phases']['swing'][1]-=1
                    q=row(P,bad,a);self.assertEqual(q['specialized_source_diagnostic']['binding_status'],'INVALID_EXACT_STAGE_BINDING',(fault,q));self.assertFalse(q['specialized_source_diagnostic']['production_ready'])
    def test_two_actual_seat_cycle_source_stages_and_foreign_binding(self):
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                root=Path(t)/str(k);root.mkdir();P,L,rig,a,rise=seated(root,k);S=ST.from_plan(P,L);self.assertFalse(ST.problems(S),ST.problems(S));d=self.exact(P,S,a,'supported-seat');self.assertEqual(d['source_binding']['mode'],'stand_sit_stand')
                q=self.exact(P,S,rise,'supported-seat');self.assertEqual(q['source_binding']['phases']['rise_end_i'],P['timing']['actions'][rise['id']]['effect']*10)
                waits=[x for x in P['actions'] if x['verb']=='wait' and P['timing']['actions'][a['id']]['effect']<=P['timing']['actions'][x['id']]['f'][0]<P['timing']['actions'][rise['id']]['f'][0]]
                self.assertTrue(waits)
                for x in waits:self.exact(P,S,x,'supported-seat')
                bad=copy.deepcopy(S);bad['supported_posture']['binding']['chair']='foreign';q=row(P,bad,a);self.assertNotEqual(q['specialized_source_diagnostic']['binding_status'],'EXACT_DIAGNOSTIC_STAGE_BINDING')
    def test_initial_seated_source_not_standing_idle_proxy(self):
        from source_supported_posture import Tests as Fixture
        helper=Fixture();self.addCleanup(helper.doCleanups)
        for k in (0,1):
            P,L,rig=helper.fixture(k,'seated_idle');S=ST.from_plan(P,L);self.assertFalse(ST.problems(S),ST.problems(S));a=next(x for x in P['actions'] if x['verb']=='wait')
            d=self.exact(P,S,a,'supported-seat');self.assertEqual(d['scope']['opening_posture'],'sitting');self.assertEqual(d['source_binding']['mode'],'seated_idle')
            bad=copy.deepcopy(S);bad.pop('supported_posture');q=row(P,bad,a);self.assertEqual(q['specialized_source_diagnostic']['binding_status'],'INVALID_EXACT_STAGE_BINDING')
    def test_two_actual_named_turn_stage_bindings_not_force_authority(self):
        with tempfile.TemporaryDirectory() as t:
            for k in (0,1):
                root=Path(t)/str(k);root.mkdir();P,L,S,rigs,a=turn(root,k);self.assertFalse(ST.problems(S),ST.problems(S));d=self.exact(P,S,a,'grounded-target-turn')
                self.assertEqual(d['source_binding']['turn_i'][1],P['timing']['actions'][a['id']]['effect']*10)
                bad=copy.deepcopy(S);r=next(x for x in bad['requests'] if x['id']==a['id']);r['params']['grounded_target_turn']['target']='foreign'
                self.assertEqual(row(P,bad,a)['specialized_source_diagnostic']['binding_status'],'INVALID_EXACT_STAGE_BINDING')
    def test_offer_is_not_handoff_two_source_worlds(self):
        for k in (0,1):
            for text,v in ((GIVE,'give'),(OFFER,'offer'),(TAKE,'take')):
                if k:text=text.replace('shop','kitchen').replace('clerk','cook').replace('cup','box').replace('guard','clerk')
                P=prop_plan(text);a=next(x for x in P['actions'] if x['verb']==v);S=ST.from_plan(P,prop_layout(P));q=row(P,S,a);d=q['specialized_source_diagnostic'];self.assertFalse(d['production_ready']);self.assertFalse(d['scope']['hand_slots_are_physical_proof'])
                if v=='offer':
                    self.assertEqual(d['lane'],'offer-or-refusal');self.assertEqual(d['scope']['initial_owner'],d['scope']['final_owner']);self.assertEqual(d['binding_status'],'SEMANTIC_ONLY')
                else:
                    self.assertEqual(d['lane'],'completed-handoff');self.assertNotEqual(d['scope']['initial_owner'],d['scope']['final_owner']);self.assertEqual(d['binding_status'],'PHYSICAL_HANDOFF_NOT_IMPLEMENTED')
                    # A planted offer/give request must never authorize the transfer.
                    S['requests'].append(dict(id=a['id'],actor=a['actor'],verb='give',i=[0,10],target={'thing':a['target']},params={}))
                    self.assertEqual(row(P,S,a)['specialized_source_diagnostic']['binding_status'],'INVALID_EXACT_STAGE_BINDING')
    def test_exact_source_handoff_both_cast_and_rig_control(self):
        from motion import handoff_source as HS
        from plan import schema as PS
        from f6_motion import numeric_skeleton
        from f5_prop_handoff import REFUSE
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);rigs={n:numeric_skeleton(root,n) for n in ('small','tall')}
            self.assertNotEqual(Path(rigs['small']).read_bytes(),Path(rigs['tall']).read_bytes())
            for k in (0,1):
                for text,v in ((GIVE,'give'),(OFFER,'offer'),(TAKE,'take'),(REFUSE,'refuse')):
                    if k:text=text.replace('shop','kitchen').replace('clerk','cook').replace('cup','box').replace('guard','clerk').replace('right hand','left hand')
                    P=prop_plan(text);L=prop_layout(P)
                    for n,who in enumerate(L['people']):L['people'][who]['skeleton']=('small','tall')[(n+k)%2]
                    S=ST.from_plan(P,L);a=next(x for x in P['actions'] if x['verb']==v);R=story.OfflineReader().read(P['source']);q=HS.derive(P,R,a,S)
                    self.assertEqual(set(q['stage']['actors'].values()),{'small','tall'})
                    self.assertNotEqual(q['giver'],q['recipient'])
                    self.assertEqual(q['source_holder_side'],('right','left')[k])
                    self.assertEqual(q['native_effect_i'],P['timing']['actions'][a['id']]['effect']*10)
                    self.assertEqual(q['completed_source_transfer'],v in ('give','take'))
                    self.assertEqual(q['semantic_holder_after'],q['recipient'] if v in ('give','take') else q['giver'])
                    self.assertEqual(q['contact_overlap'],'REQUIRED_UNMEASURED' if v in ('give','take') else 'NOT_SOURCE_TRANSFER')
                    self.assertFalse(q['physical_contact_verified']);self.assertFalse(q['physical_force_verified']);self.assertFalse(q['source_material_verified'])
                    for fault in ('foreign-stage-cast','wrong-holder-side','foreign-source-reading'):
                        bad=copy.deepcopy(S);reading=copy.deepcopy(R)
                        if fault=='foreign-stage-cast':bad['people']=[x for x in bad['people'] if x['id']!=q['recipient']]
                        elif fault=='wrong-holder-side':bad['things'][0]['at']['hand']='L' if not k else 'R'
                        else:reading['events'][-1]['actor']=q['giver'] if a['actor']!=q['giver'] else q['recipient']
                        with self.assertRaises((ValueError,KeyError)):HS.derive(P,reading,a,bad)
                    if v=='offer':
                        bad=copy.deepcopy(S);r=next(x for x in bad['requests'] if x['id']==a['id']);r['recipient']=q['giver']
                        with self.assertRaises(ValueError):HS.derive(P,R,a,bad)
                    if v=='give':
                        bad=copy.deepcopy(P);changed=next(x for x in bad['actions'] if x['id']==a['id']);changed['recipient']=q['giver'];PS.seal(bad)
                        with self.assertRaises(ValueError):HS.derive(bad,R,changed,None)
    def test_actual_registered_specialized_report_replays_and_rejects_false_authority(self):
        from manifest import Manifest
        from studio import capability_record as C
        from motion import worker as W
        from f_world_record_worker import entries
        import gateset as GS,policy as PL
        with tempfile.TemporaryDirectory() as t:
            root=Path(t).resolve();P,L,rig,a=elevated(root,0);S=ST.from_plan(P,L);m=Manifest(root/'manifest.json','diagnostic elevated stage')
            f=root/'source.txt';f.write_text(' '.join(x['text'] for x in P['source']['units']));m.register('source','data',f.name)
            for i,k,d,parents in [('plan','plan-2',P,['source']),('stage','stage',S,['plan'])]:
                q=root/(i+'.json');q.write_bytes(W.canon(d));m.register(i,k,q.name,parents=parents,draft=True)
            ids=['source','plan','stage'];d=C.derive(entries(m,ids),'source','typed-text','plan','stage')
            row=next(x for x in d['report']['ordinary_action_envelope']['actions'] if x['action']==a['id']);self.assertEqual(row['specialized_source_diagnostic']['binding_status'],'EXACT_DIAGNOSTIC_STAGE_BINDING')
            p=root/'cap.json';p.write_bytes(W.canon(d));m.register('cap',C.KIND,p.name,parents=ids,draft=True);ctx=GS.Ctx(R,{},p,m=m,id='cap')
            self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,ctx)['inventory'],'NEEDS REVIEW')
            row['specialized_source_diagnostic']['source_calibration_verified']=True;p.write_bytes(W.canon(d));m.register('cap',C.KIND,p.name,parents=ids,draft=True)
            self.assertEqual(GS.run_gates(m,'cap',PL.POLICY,ctx)['inventory'],'FAIL')
if __name__=='__main__':unittest.main(verbosity=2)
