"""Current canonical chapter original narrator timing and final panel
playback obligations only. No actual media, narrator acquisition or review."""
import copy,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from film import scene_global_final_review as R
from regress.chapter_global_source_scope import numeric,G
from regress.chapter_global_visual_admission import fixture as visual_fixture,docpin,pin
from world import chapter_global_state_admission as CS
class Test(unittest.TestCase):
    def test_two_exact_chapter_measured_source_clocks_and_original_narrator_duties(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();args=numeric(h,label,who,places,props,timed=True);cg=G.scope(*args);n=args[3]['narration_record']
                # Inert known expected reviewed clock shape from existing
                # numerical tests; never register or issue a live gate.
                cg['original_narrator_clock_verified']=True
                v={k:cg[k] for k in ('origin','narration_timing','narration_clock_binding','original_narrator_clock_verified')}
                a=dict(source_scope_sha256=n['source_scope_sha256'],original_narrator=dict(original_narrator=cg['narration_timing'],source_audio=n['original_audio'],pcm_sha256=n['original_pcm']['pcm_sha256'],once=True,retime=False,source_samples=cg['global_samples'],destination_samples=cg['global_samples']))
                d=R.chapter_narrator_duties(cg,v,a,n);self.assertEqual(d[0]['samples'][0],0);self.assertEqual(d[-1]['samples'][1],cg['global_samples'][1]);self.assertTrue(all(x['samples'][1]==y['samples'][0] for x,y in zip(d,d[1:])));self.assertTrue(all(x['source']['non_diegetic'] and not x['source']['actor_mouth_authorized'] for x in d));self.assertTrue(any(x['kind']=='actual-original-narrator-word' for x in d));self.assertTrue(any(x['kind']=='actual-original-narrator-gap' for x in d))
                for f in ('stale-source','wrong-panel','natural-visual','missing-gap','wrong-clock','retime','wrong-audio','wrong-visual-timing','forged-actual-review'):
                    c,x,y,z=copy.deepcopy((cg,v,a,n))
                    if f=='stale-source':z['source_event']='other'
                    elif f=='wrong-panel':z['timing']['scenes'][0]['source_panels']=[]
                    elif f=='natural-visual':x.pop('narration_timing')
                    elif f=='missing-gap':z['timing']['scenes'][0]['fragments'].pop()
                    elif f=='wrong-clock':z['timing']['global_pcm_samples'][1]+=200
                    elif f=='retime':y['original_narrator']['retime']=True
                    elif f=='wrong-audio':y['original_narrator']['pcm_sha256']='f'*64
                    elif f=='wrong-visual-timing':x['narration_clock_binding']['timing_sha256']='f'*64
                    else:z['actual_pcm_identity_replayed']=False
                    with self.subTest(f=f):self.assertRaises((ValueError,KeyError),R.chapter_narrator_duties,c,x,y,z)
    def test_two_canonical_source_state_visual_and_mixed_review_contracts(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();cg,cp,ls,args=visual_fixture(h,label,who,places,props,details=True)
                # Pure registered-shape fixtures only. Current source/state
                # gate replay below is intentionally represented by a mock;
                # no actual independent portrayal evidence is created.
                cg['current_source_scope_verified']=cg['source_panel_coverage_verified']=True;cg['scope_sha256']=R.V.X.sha({k:v for k,v in cg.items() if k!='scope_sha256'});cp=docpin('chapter-scope',G.KIND,cg);v=R.V.chapter_scope(cg,cp,ls)
                for rate in R.V.RATES:
                    S=cg['global_samples'][1];F=v['rates'][str(rate)]['frames'];duration=Fraction(F,rate);cohort={k:v[k] for k in R.CHAPTER_KEYS};common={k:v[k] for k in ('source','reading','source_event','join_sha256','global_samples','global_native_range')}
                    a=dict(cohort,**common,source_work=cp,scenes=[])
                    state=dict(format=CS.RULES,origin=cg['origin'],source_work=cp,chapter_metric_work=cg['source_work'],join_sha256=cg['scope_sha256'],canonical_panels=cg['canonical_panels'],source_units=cg['source_units'],source_events=cg['source_events'],global_native_range=cg['global_native_range'],**{k:cg[k] for k in ('source','normalized','reading','chapter_record','source_event')},source_panel_coverage_verified=True,global_physical_world=None,actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,production_release=False,scenes=[],source_identity_transitions=[],recurring_location_transitions=[],editorial_cuts=[dict(source_cut=q,physical_elapsed=None,physical_transport=None,shared_metric_world=None) for q in cg['cuts']])
                    for x,y in zip(cg['scenes'],v['scenes']):
                        a['scenes'].append(dict({k:y[k] for k in ('scene','source_units','source_events','location','global_native_range','global_samples')},destination_frames=x['exports'][str(rate)],ordinary_plan=x['plan'],native_motion=y['roles']['motion'],local_effects_master=pin(x['scene']+'audio','approved-scene-local-effects-master')))
                        state['scenes'].append(dict({k:x[k] for k in ('scene','canonical_location','source_panels','source_panel_roles','source_occurrences','source_action_map')},global_editorial_i=x['global_native_range'],roles=y['roles']))
                    # Distinct exact source scope/clock and independently owed
                    # state-qualified reference, not an actual approved mux.
                    d=dict(cohort,**common,source_work=cp,assembly_sha256=cg['scope_sha256'],frames_n=F,samples_per_channel=S,seconds_exact=[duration.numerator,duration.denominator],frames_sha256=v['rates'][str(rate)]['ordered_frame_roster_sha256'],ordered_bgr_sha256=R.V.hashrows(R.MUX.expected_pixels(v,rate)),scenes=a['scenes'],state_admission=pin('state',CS.KIND),state_recurrence_review=None,cut_review=[dict(visual=q,audio=dict(global_sample=q['source']['global_sample'],cut=q['source']['id'])) for q in v['cut_review'] if q['kind']=='source-cut'],source_recurrence_review=[q for q in v['cut_review'] if q['kind']=='source-recurrence'],original_narrator=None,visual_independent_review=pin('review','approved-scene-global-visual-review'),audio_transition_review={'inert':True},audio_independent_listening={'inert':True})
                    d['roles']={'state_admission':d['state_admission']};D=dict(cohort,source_work=cp,assembly_sha256=cg['scope_sha256'],aggregate_review_scope=dict(scenes=d['scenes'],cuts=d['cut_review'],source_recurrences=d['source_recurrence_review'],original_narrator=d['original_narrator'],state_admission=d['state_admission'],state_recurrence_review=None,visual_review=d['visual_independent_review'],audio_transition_review=d['audio_transition_review'],audio_listening=d['audio_independent_listening'],actual_full_mixed_playback_reviewed=False))
                    x=(d,D,None,None,None,v,a,state,args[1],args[2],(cg,cp),rate)
                    with patch.object(R.MUX,'chapter_state_review_scope',create=True,return_value=None): # future actual current state gate required in live stage
                        _,asm,_,join=R.chapter_source_docs(*x);self.assertEqual([r['event'] for r in asm['global_actions']],cg['source_events']);self.assertEqual(len(join['cuts']),len(places)-1)
                        for fault in ('foreign-panel','wrong-clock','foreign-plan','wrong-state','wrong-reader','omitted-event','natural-source'):
                            z=copy.deepcopy(x)
                            if fault=='foreign-panel':z[5]['canonical_panels']=[]
                            elif fault=='wrong-clock':z[0]['frames_n']+=1
                            elif fault=='foreign-plan':z[7]['scenes'][0]['roles']['plan']=dict(z[7]['scenes'][0]['roles']['plan'],id='other')
                            elif fault=='wrong-state':z[7]['source_work']=dict(z[7]['source_work'],id='other')
                            elif fault=='wrong-reader':z[1]['normalized']=dict(z[1]['normalized'],id='foreign')
                            elif fault=='omitted-event':z[7]['source_events']=[]
                            else:z[10][0]['current_source_scope_verified']=False
                            with self.subTest(fault=fault):self.assertRaises((ValueError,KeyError),R.chapter_source_docs,*z)
if __name__=='__main__':unittest.main(verbosity=2)
