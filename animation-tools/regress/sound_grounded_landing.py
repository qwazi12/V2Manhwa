"""Actual two-source numeric grounded hops; fall label fault, no audio."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from f6_grounded_jump import fixture,S
from finish import sound_world_events as W,sound_editorial as E,source_acoustic_coverage as AC
from world import wind_adapter as WA,source_state_effects as SSE
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory();cls.data=[]
        for k in (0,1):
            h=Path(cls.tmp.name).resolve()/str(k);h.mkdir();p,l,st,paths,a=fixture(h,k);m,why=S.solve(st,paths);assert m is not None,why
            sk={actor:json.loads(Path(h/r['path']).read_bytes()) for actor,r in m['skeletons'].items()}
            I=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original numeric source fixture')
            sh=E.SH.derive(p,st,m,I);raw=E.W.canon(dict(format='wind-1',spans=[dict(id='calm',i=[0,m['samples_n']-1],speed=0.,direction=[1,0,0])]))
            pin=dict(id='fixture',version='1',commit='a'*40,sha256=E.W.sha(raw));wc=dict(format=WA.CONTRACT,source=pin,motion_sha256=WA.digest(m),units='m/s',basis='rh-yup-m',hz=m['hz'],samples_n=m['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
            wind=dict(raw=raw,pin=dict(source=pin,contract_sha256=WA.digest(wc)),contract=wc);ms=E.W.sha(E.W.canon(m));sp=E.SP.build(m,sh,wind,sk,ms);ed=E.build_ledger(p['source'],p,None,st,m,sh,I,sp,ms,wind,sk)
            _,events,actions,_=SSE.event_map(p['source'],p,None);cls.data.append((p,st,m,sh,sk,sp,ed,events,actions))
    @classmethod
    def tearDownClass(cls):cls.tmp.cleanup()
    def test_two_actual_source_landings(self):
        for p,st,m,sh,sk,sp,ed,ev,ac in self.data:
            rows=ed['grounded_landings'];self.assertEqual(len(rows),1);x=rows[0];self.assertEqual(len(x['feet']),2);self.assertEqual(x['landing_sample'],x['landing_i']*200)
            self.assertIsNone(x['measured_acoustic_force']);self.assertIsNone(x['actual_audibility']);self.assertFalse(x['production_eligible'])
            cs=[c for c in ed['cues'] if c.get('grounded_landing')==x['id']];self.assertTrue(cs);self.assertTrue(all(c['status']=='HOLD' and c['native_i']==x['landing_i'] for c in cs))
            source=next(e for e in ed['source_events'] if e['id']==x['source_event']);self.assertEqual(source['grounded_landing'],x['id'])
            self.assertEqual(rows,W.grounded_landings(p,st,m,ev,ac,sk))
            units,_,_,_=SSE.event_map(p['source'],p,None);O=SSE.compile_obligations(p['source'],p,None)
            I=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original numeric source fixture')
            D=AC.coverage(ed,dict(plan=p,stage=st,motion=m,shots=sh,intent=I,sound=sp),p['source'],units,ev,ac,O)['scene_sound_coverage']
            g=D['grounded_landing_groups'][0];self.assertEqual(g['native_landing'],x);self.assertEqual(g['cue_tasks'],['cue:'+c['id'] for c in cs]);self.assertTrue(g['no_new_cue_scheduled'])
            print(x['actor'],x['takeoff_i'],x['landing_i'],x['landing_sample'],x['receiver']['material'],len(cs),x['native_provisional_normal_N_range'])
    def test_mutated_pose_contact_receiver_clock(self):
        for p,st,m,sh,sk,sp,ed,ev,ac in self.data:
            x=ed['grounded_landings'][0];i=x['landing_i'];a=x['action']
            for fault in ('foot','pose','receiver','early','source_clock','rig','load'):
                s=copy.deepcopy(st);n=copy.deepcopy(m);r=copy.deepcopy(sk);c=next(q for q in n['contacts'] if q['id']==x['feet'][0]['landing_contact'])
                if fault=='foot':n['contacts'].remove(c)
                elif fault=='pose':n['samples'][i]['actors'][x['actor']]['joints']['Lankle'][1]+=.02
                elif fault=='receiver':next(q for q in n['surfaces'] if q['id']==x['receiver']['surface'])['material']='foreign'
                elif fault=='early':c['i']['acquire']-=1;c['i']['hold'][0]-=1
                elif fault=='source_clock':next(q for q in s['requests'] if q['id']==a)['phases']['flight'][1]+=1
                elif fault=='rig':n['skeletons'][x['actor']]['sha256']='0'*64
                else:n['solver']['grounded_jump_witness'][a]['support_wrench']=[q for q in n['solver']['grounded_jump_witness'][a]['support_wrench'] if q['i']!=i]
                with self.subTest(fault=fault),self.assertRaises(ValueError):W.grounded_landings(p,s,n,ev,ac,r)
    def test_terminal_label_not_bodyfall(self):
        # Native motion from actual source hop; planted unsupported fall
        # event label alone must not manufacture an audible terminal landing.
        for _,_,m,sh,sk,*_ in self.data:
            n=copy.deepcopy(m);end=n['samples_n']-1;actor=next(iter(n['skeletons']));n['events'].append(dict(id='planted-fall-label',kind='fall',actor=actor,i=[end-10,end],reason='unsupported airborne label only'))
            h=E.W.sha(E.W.canon(n));sp=E.SP.build(n,sh,None,sk,h);self.assertFalse(any(c['cause']['id']=='planted-fall-label' for c in sp['cues']));self.assertTrue(any(c['event']=='planted-fall-label' and 'no measured receiver' in c['reason'] for c in sp['unheard']))
            self.assertFalse(any(f['verdict']=='FAIL' for f in E.SP.check(sp,n,sh,None,sk,h)))
            bad=copy.deepcopy(sp);q=dict(bad['cues'][0]);q.update(id='bodyfall:planted-fall-label',kind='bodyfall',event='planted-fall-label',i=end,t=5.,t_exact=[5,1],cause=dict(type='event',id='planted-fall-label',phase='last sample',i=end));bad['cues'].append(q);bad['unheard']=[x for x in bad['unheard'] if x['event']!='planted-fall-label']
            self.assertTrue(any(f['verdict']=='FAIL' for f in E.SP.check(bad,n,sh,None,sk,h)))
if __name__=='__main__':unittest.main()
