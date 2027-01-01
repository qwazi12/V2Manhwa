"""Two complete original source timed recurrence readings and actual native
local numbers; no production source signatures or physical/media approval."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.scene_global_state_admission import G,RD,W,story,entity,event,ref,fixture,docpin
from world import source_recurrence_review as Q
from plan import story_scene_assembly as SA,source_elapsed as EL,story_scene_jobs as SJ,story_scene_join as JOIN

def source(i,*,elapsed=None,fault=None,same=False,unlocated=False):
    who,old,new,phrase=(('Nia','gallery','workshop','5 minutes later'),('Sol','station','courtyard','2 hours later'))[i]
    phrase=phrase if elapsed is None else elapsed
    if same:new=old
    text=f'In a {old}, {who} waits. {phrase}, '+(f'{who} waits.' if unlocated else f'in a {new}, {who} waits.')
    def rows(p):
        r=[entity(p+'room',1,'a '+old,'place',old),entity(p+'actor',1,who,'person',who),event(p+'wait',1,'waits','wait',p+'actor',places=[['in',p+'room']]),entity(p+'room2',2,'a '+new,'place',new),dict(ref(p+'actor2',2,who,p+'actor'),among=[p+'actor']),event(p+'wait2',2,'waits','wait',p+'actor',places=[['in',p+'room2']])]
        if same:r[3]=dict(ref(p+'room2',2,'a '+new,p+'room'),among=[p+'room']);r[5]['places']=[['in',p+'room']]
        if unlocated:r.pop(3);r[4]['places']=[]
        if fault!='missing':
            q=dict(id=p+'order',type='order',unit='000_002',quote=phrase,first=p+'wait',second=p+'wait2',relation='before')
            if fault=='reverse':q['first'],q['second']=q['second'],q['first']
            if fault=='overlap':q['relation']='during'
            if fault=='ambiguous' and p=='b':q['relation']='together'
            r.append(q)
        return r
    t='2027-01-01T06:00:00Z';reg=RD.new_register(text);raw=[W.canon(dict(format=RD.FORMAT,reader='fixture-'+p,kind='person',recorded_as='live',made_at=t,source_sha256=W.sha(text.encode()),records=rows(p))) for p in ('a','b')]
    for q in raw:RD.register(reg,q,text,t)
    return text,story.text_source(text,'typed story'),RD.compare(text,raw,reg)['reading']

class Tests(unittest.TestCase):
    def test_two_actual_source_native_recurrence_work(self):
        with tempfile.TemporaryDirectory() as t:
            for i,seconds in enumerate((300,7200)):
                h=Path(t)/str(i);h.mkdir();text,s,r=source(i);self.assertFalse(r['unresolved'],r['unresolved'])
                asm=SA.compile(s,r);jobs=SJ.compile(s,r,asm);join=JOIN.compile(s,r,asm,jobs)
                timed=[x for x in join['cross_scene_source_order'] if x['kind']=='explicit-source-order'];self.assertEqual(len(timed),1);self.assertFalse(EL.chapter_hold(timed[0]['source'],None));self.assertTrue(EL.chapter_hold(timed[0]['source'],{'fixture':'inert chapter discriminator only'}));self.assertEqual(timed[0]['source_event_elapsed_seconds'],[seconds,1]);self.assertEqual(timed[0]['authority'],'EXACT_SOURCE_EVENT_ELAPSED_ONLY_NOT_PHYSICAL_CUT_DURATION');self.assertIsNone(timed[0]['diegetic_elapsed']);self.assertIsNone(timed[0]['transport'])
                bad=copy.deepcopy(r);q=timed[0]['source'];bad['account']=[x for x in bad['account'] if not(x['unit']==q['unit'] and x['span'][0]==q['span'][0] and x['how']=='join')]
                self.assertRaises(ValueError,JOIN.source_cross_scene_order,s,bad,asm,jobs)
                a=fixture(h,text,s,r);d=G.scope(*a);w=d['transition_work'];self.assertEqual(len(w['rows']),1);q=w['rows'][0]
                self.assertEqual(q['source_elapsed']['seconds'],[seconds,1]);self.assertFalse(q['hold_reasons']);self.assertIsNone(q['actual_boundary_elapsed']);self.assertIsNone(q['actual_transport']);self.assertIsNone(q['source_state_change_cause']);self.assertTrue(w['local_debts']);self.assertFalse(d['actual_global_transport_verified']);self.assertNotEqual(d['global_native_range'][1],seconds*240)
                review=dict(rows=[dict(scope=q,decision='INDEPENDENT_SOURCE_ELAPSED_HARD_CUT_IDENTITY_ONLY',observed='Disposable synthetic schema observation only; no real approval.')],observed='Disposable exact source-time text control.')
                self.assertRaises(ValueError,Q.review_witness,d,docpin('candidate',G.KIND,d),s,r,review)
                # Exact unsigned source-scope shape can be checked without
                # clearing real local debt, manufacturing gate records, or
                # calling the actual current signed witness verifier.
                v=Q.validate_decisions(w,review)
                self.assertFalse(v['actual_global_transport_verified']);self.assertFalse(v['actual_diegetic_elapsed_verified']);self.assertFalse(v['production_release'])
                for f in ('elapsed','transport','scope','missing','wrong-decision'):
                    rv=copy.deepcopy(review)
                    if f=='elapsed':rv['rows'][0]['scope']['source_elapsed']['seconds'][0]+=1
                    elif f=='transport':rv['rows'][0]['scope']['actual_transport']='invented'
                    elif f=='scope':rv['rows'][0]['scope']['local_joins'].reverse()
                    elif f=='missing':rv['rows'].clear()
                    else:rv['rows'][0]['decision']='APPROVED_ACTUAL_TRANSFER'
                    with self.subTest(fault=f):self.assertRaises(ValueError,Q.validate_decisions,w,rv)
                for f in ('wrong-endpoint','physical-change','omitted','foreign-source'):
                    b=copy.deepcopy(d)
                    if f=='wrong-endpoint':b['source_identity_transitions'][0]['before']['posture']='forged'
                    elif f=='physical-change':b['source_identity_transitions'][0]['observed_local_boundary_changes']={'posture':{'previous':'standing','current':'kneeling'}}
                    elif f=='omitted':b['source_identity_transitions'].clear()
                    else:b['source']['sha256']='a'*64
                    with self.subTest(fault=f):self.assertRaises(ValueError,Q.source_work,b,s,r)
                print('actual source recurrence native elapsed',seconds,'seconds; independent local debts remain',len(w['local_debts']),flush=True)
    def test_exact_reader_order_refusal(self):
        for i in (0,1):
            for f in ('missing','reverse','overlap','ambiguous'):
                with self.subTest(source=i,fault=f):
                    try:_,s,r=source(i,fault=f)
                    except ValueError:continue
                    self.assertTrue(r['unresolved']);self.assertRaises(ValueError,SA.compile,s,r)
            for wording in ('about 5 minutes later','0 minutes later','5 minute later','2-3 hours later','some time later','after a while'):
                with self.subTest(source=i,wording=wording):
                    try:_,s,r=source(i,elapsed=wording)
                    except ValueError:continue
                    self.assertTrue(r['unresolved']);self.assertRaises(ValueError,SA.compile,s,r)
        for i in (0,1):
            _,s,r=source(i,same=True);self.assertFalse(r['unresolved'],r['unresolved']);self.assertTrue(SA.requires_scene_assembly(r));a=SA.compile(s,r)
            self.assertEqual(len(a['scenes']),2);self.assertEqual(a['scenes'][0]['location'],a['scenes'][1]['location']);self.assertTrue(a['transitions']);self.assertEqual(a['transitions'][0]['authority'],'SOURCE_IDENTITY_ONLY_NO_TRANSPORT_OR_METRIC_STATE_TRANSFER')
            j=JOIN.compile(s,r,a,SJ.compile(s,r,a));self.assertEqual(len(j['cuts']),1);self.assertTrue(j['recurrences']);self.assertTrue(any('source_event_elapsed_seconds' in x for x in j['cross_scene_source_order']))
            _,s,r=source(i,unlocated=True);self.assertRaises(ValueError,SA.compile,s,r)
        self.assertEqual(EL.duration('1 second later'),[1,1]);self.assertEqual(EL.duration('3 days later'),[259200,1]);self.assertIsNone(EL.duration('1 seconds later'))
if __name__=='__main__':unittest.main(verbosity=2)
