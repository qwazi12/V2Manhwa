"""Two independent original source causal reading and actual native controls;
explicit documentary causality never grants cross-scene physical proof."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress.scene_global_state_admission import G,RD,W,story,entity,event,ref,fixture
from world import source_recurrence_review as Q
from plan import story_scene_assembly as SA,story_scene_jobs as SJ,story_scene_join as JOIN,source_causal_order as CL

def source(i,*,fault=None,wrong_actor_verb=False):
    who,old,new,elapsed=(('Nia','gallery','workshop','5 minutes later'),('Sol','station','courtyard',None))[i]
    prior='walk' if wrong_actor_verb else 'wait';word='walks' if wrong_actor_verb else 'waits'
    cue='as a result of that '+('walk' if fault=='wrong-noun' else prior)
    if fault=='wrong-noun' and prior=='walk':cue='as a result of that wait'
    text=f'In a {old}, {who} {word}. '+(elapsed+', ' if elapsed else '')+cue+', in a '+new+', '+who+' rests.'
    def rows(p):
        r=[entity(p+'room',1,'a '+old,'place',old),entity(p+'actor',1,who,'person',who),event(p+'a',1,word,prior,p+'actor',places=[['in',p+'room']]),entity(p+'room2',2,'a '+new,'place',new),dict(ref(p+'actor2',2,who,p+'actor'),among=[p+'actor']),event(p+'b',2,'rests','wait',p+'actor',places=[['in',p+'room2']])]
        if elapsed:r.append(dict(id=p+'order',type='order',unit='000_002',quote=elapsed,first=p+'a',second=p+'b',relation='before'))
        if fault!='missing':
            q=dict(id=p+'cause',type='cause',unit='000_002',quote=cue,cause=p+'a',effect=p+'b')
            if fault=='reverse' or fault=='disagree' and p=='b':q['cause'],q['effect']=q['effect'],q['cause']
            r.append(q)
        return r
    t='2027-01-01T06:00:00Z';reg=RD.new_register(text);raw=[W.canon(dict(format=RD.FORMAT,reader='fixture-'+p,kind='person',recorded_as='live',made_at=t,source_sha256=W.sha(text.encode()),records=rows(p))) for p in ('a','b')]
    for q in raw:RD.register(reg,q,text,t)
    return text,story.text_source(text,'typed story'),RD.compare(text,raw,reg)['reading']
class Tests(unittest.TestCase):
    def test_two_actual_native_source_causal_holds(self):
        with tempfile.TemporaryDirectory() as t:
            for i in (0,1):
                text,s,r=source(i);self.assertFalse(r['unresolved'],r['unresolved']);a=SA.compile(s,r);j=SJ.compile(s,r,a);z=JOIN.compile(s,r,a,j);c=[q for q in z['cross_scene_source_order'] if q['kind']=='explicit-source-causal-order']
                self.assertEqual(len(c),1);self.assertEqual(c[0]['authority'],'EXACT_SOURCE_EVENT_CAUSAL_STATEMENT_ONLY_NO_PHYSICAL_REALIZATION');self.assertIsNone(c[0]['transport']);self.assertIsNone(c[0]['diegetic_elapsed']);self.assertFalse(CL.chapter_hold(c[0]['source'],None));self.assertTrue(CL.chapter_hold(c[0]['source'],{'fixture':'unqualified chapter scope'}))
                bad=copy.deepcopy(r);q=c[0]['source'];bad['account']=[x for x in bad['account'] if not (x['unit']==q['unit'] and x['span'][0]==q['span'][0] and x['how']=='join')];self.assertRaises(ValueError,JOIN.source_cross_scene_order,s,bad,a,j)
                h=Path(t)/str(i);h.mkdir();args=fixture(h,text,s,r);d=G.scope(*args);w=d['transition_work'];row=[q for q in w['rows'] if q['role']=='causal-event'];self.assertEqual(len(row),1);q=row[0];self.assertFalse(q['actual_physical_cause_verified']);self.assertIsNone(q['source_state_change_cause']);self.assertIsNone(q['actual_transport']);self.assertTrue(q['hold_reasons']);self.assertTrue(any('causal_event' in h for h in d['holds']));self.assertRaises(ValueError,Q.validate_decisions,w,{'rows':[],'observed':'not actual source causal proof'})
                print('actual causal source local numerical scenes',len(d['scenes']),'unmeasured cross-scene physical cause explicitly held',flush=True)
    def test_wrong_source_causes_do_not_compile(self):
        for i in (0,1):
            for f in ('missing','reverse','wrong-noun','disagree'):
                with self.subTest(source=i,fault=f):
                    try:_,s,r=source(i,fault=f)
                    except ValueError:continue
                    self.assertTrue(r['unresolved']);self.assertRaises(ValueError,SA.compile,s,r)
            # A distinct explicitly named prior action is supported at the
            # source/plan/join layer, no claim of native calibration here.
            _,s,r=source(i,wrong_actor_verb=True);self.assertFalse(r['unresolved'],r['unresolved']);a=SA.compile(s,r);j=JOIN.compile(s,r,a,SJ.compile(s,r,a));self.assertTrue(any(q['source']['quote'].endswith('walk') for q in j['cross_scene_source_order'] if q['kind']=='explicit-source-causal-order'))
if __name__=='__main__':unittest.main(verbosity=2)
