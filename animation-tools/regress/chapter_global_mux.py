"""Current chapter source-derived A/V metadata joins; no video/audio or actual review."""
import copy,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from film import scene_global_mux as M,scene_global_visual_admission as V,scene_global_visual_master as VM
from world import chapter_global_state_admission as CS
from regress import chapter_global_visual_admission as F
from regress.chapter_global_audio_production import fixture as audio
from regress.chapter_global_source_scope import numeric,pin

def fixture(h,label,who,places,props,rate):
    args=numeric(h,label,who,places,props)
    with patch.object(F,'numeric',return_value=args):cv,cp,local=F.fixture(h,label,who,places,props)
    x=audio(h,label,who,places,props,args=args)
    for r,s in zip(x[5],local):
        # Independent visual and audio roles must name same actual motion,
        # not merely identical sample count. Inert descriptor shape only.
        r['motion']=s['pins']['motion'];r['master']['master']['roles']['motion']=M.A.oldpin(r['motion'])
        r['master_pin']=F.docpin(r['master_pin']['id'],M.A.LM.KIND,r['master'])
    a=M.A.chapter_source_scope(*x);v=V.chapter_scope(cv,cp,local)
    refs={k:pin(k,M.CHAPTER_STATE if k=='state_admission' else j) for k,j in M.BASE.items()}
    refs['visual_admission']=F.docpin('visual',V.KIND,v);refs['audio_admission']=F.docpin('audio',M.A.KIND,a)
    count=v['rates'][str(rate)]['frames'];N=a['global_samples'][1];dur=Fraction(N,48000);pix=M.expected_pixels(v,rate)
    vm=VM.descriptor(v,refs['visual_admission'],refs['visual_clip'],rate,dict(sha256=refs['visual_clip']['sha256'],bytes=1),{},'a'*64);vm['source_scope_sha256']=a['source_scope_sha256']
    refs['visual_master']=F.docpin('vm',M.V_MASTER,vm)
    common={k:v[k] for k in ('source','reading','source_event','join_sha256','global_native_range','global_samples')}
    cohort={k:v[k] for k in M.CHAPTER_KEYS}
    vr=dict(**common,**cohort,format=M.V_REVIEW+'-1',authority='CURRENT_INDEPENDENT_SOURCE_GLOBAL_VISUAL_REVIEW_ONLY',admission=refs['visual_admission'],clip=refs['visual_clip'],visual_master=refs['visual_master'],source_scope_sha256=a['source_scope_sha256'],source_work=v['source_work'],size=v['canvas'],cut_review_sha256=M.dsha(v['cut_review']),rate=[rate,1],frames_n=count,frames_sha256=vm['frames_sha256'],request_sha256='a'*64,review_sha256='b'*64,unit_roster_sha256='c'*64,review_event='inert',reviewer='inert',reviewer_key_id='inert',reviewed_units=sum((s['rates'][str(rate)]['frame_count']+2*rate-1)//(2*rate) for s in v['scenes'])+len(v['cut_review'])+len(V.chapter_semantic_roster(v,rate)),actual_global_visual_reviewed=True,audio_verified=False,production_release=False)
    am=dict(**common,**cohort,source_work=a['source_work'],assembly_sha256=a['assembly_sha256'],source_scope_sha256=a['source_scope_sha256'],original_narrator=a['original_narrator'],format=M.AM.rules(M.AM.MASTER),authority='CURRENT_APPROVED_GLOBAL_SCENE_PCM_AND_INDEPENDENT_LISTENING_ONLY_NO_MUX_OR_RELEASE',admission=refs['audio_admission'],pcm=refs['audio_pcm'],sample_rate=48000,channels=2,rates=[24,48,60],actual_mix_verified=True,production_release=False,scene_clocks=[dict(scene=s['scene'],global_native_range=s['global_native_range'],global_samples=s['global_samples'],effects_master=s['local_effects_master']) for s in a['scenes']],pcm_measurement=dict(raw_sha256=refs['audio_pcm']['sha256'],pcm_sha256='c'*64,channels=2,rate=48000,width=2,samples_per_channel=N,duration=[dur.numerator,dur.denominator]),transition_review=dict(event='inert',by='inert',key_id='inert',evidence_sha256='d'*64),independent_listening=dict(event='inert',by='inert',key_id='inert',evidence_sha256='e'*64))
    state=dict(format=CS.RULES,origin=v['origin'],authority='EXACT_CURRENT_CHAPTER_LOCAL_NUMERICAL_AND_EDITORIAL_SOURCE_STATE_ONLY',source_work=cp,chapter_metric_work=v['metric_work'],source=v['source'],normalized=v['normalized'],reading=v['reading'],chapter_record=v['chapter_record'],source_event=v['source_event'],join_sha256=v['join_sha256'],canonical_panels=v['canonical_panels'],global_native_range=v['global_native_range'],production_release=False,global_physical_world=None,actual_global_transport_verified=False,actual_diegetic_elapsed_verified=False,physical_verified=False,visual_verified=False,source_panel_coverage_verified=True,status='CURRENT_LOCAL_PHYSICAL_AND_CHAPTER_EDITORIAL_SCOPE_ONLY',holds=[],source_identity_transitions=[],recurring_location_transitions=[],scenes=[],editorial_cuts=[])
    for s in v['scenes']:state['scenes'].append({k:s[k] for k in ('scene','source_units','source_events','source_panels')}|dict(canonical_location=s['location'],global_editorial_i=s['global_native_range'],roles=s['roles'],join=pin('state-'+s['scene'],'approved-native-state-join'),local_review_debts=[],production_release=False,actual_physical_transfer_verified=False))
    for z in cv['cuts']:state['editorial_cuts'].append(dict(source_cut=z,global_editorial_i=z['global_native_i'],physical_elapsed=None,physical_transport=None,shared_metric_world=None,actual_transition_verified=False))
    return [rate,refs,v,vm,vr,state,a,am]
class Tests(unittest.TestCase):
    def test_two_current_source_cohorts(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props,rate in [('elm','Mira',['gallery'],['clock'],24),('cedar','Ivo',['station','yard'],['cup','pail'],60)]:
                h=Path(t).resolve()/label;h.mkdir();q=fixture(h,label,who,places,props,rate);d=M.scope(*q);self.assertFalse(d['production_release']);self.assertEqual(d['source_work'],q[2]['source_work']);self.assertEqual(d['canonical_panels'],q[2]['canonical_panels'])
                for f in ('debt','origin','plan','clock','missing-panel','review-count','foreign-state','wrong-state-slot','narrator'):
                    x=copy.deepcopy(q);v,vm,vr,state,a,am=x[2:]
                    if f=='debt':state['holds']=['unknown']
                    elif f=='origin':a['origin']='original-typed-story'
                    elif f=='plan':a['scenes'][0]['ordinary_plan']=dict(a['scenes'][0]['ordinary_plan'],id='foreign')
                    elif f=='clock':am['global_samples']=[0,1]
                    elif f=='missing-panel':v['canonical_panels']=[]
                    elif f=='review-count':vr['reviewed_units']-=1
                    elif f=='foreign-state':state['source_work']=dict(state['source_work'],id='other')
                    elif f=='wrong-state-slot':x[1]['state_admission']['kind']=M.STATE
                    else:am['original_narrator']={'foreign':True}
                    with self.subTest(f=f):self.assertRaises(ValueError,M.scope,*x)
    def test_static_chapter_mux_exact_current_shared_source(self):
        from studio import run as RUN,department_graph as DG,chapter_global_source_scope as CG
        from film import scene_global_visual_review as VR
        with tempfile.TemporaryDirectory() as t:
            for count in (1,2):
                seed=[dict(id='seed'+str(j),kind='data',path='seed'+str(j)+'.json') for j in range(9*count+1)]
                stages=[dict(id='seed',department='source',run=['{py}','regress/chapter_global_mux.py','fixture'],makes=seed)]
                ids=[p['id'] for p in seed]
                def pre(o,w,m,chosen):
                    ii=o['id'];owners={x['id']:q['id'] for q in stages for x in q.get('makes',[])}
                    stages.append(dict(id=ii,department='final',run=['{py}',w,m],makes=[o],inputs=chosen,needs=list(dict.fromkeys(owners[x] for x in chosen))));return ii
                cs=pre(CG.declaration('chapter'),CG.WORKER,CG.MODE,ids[:2*count+1])
                state=pre(CS.declaration('state'),CS.WORKER,CS.MODE,[cs,*ids[:count]])
                v=pre(V.declaration('visual'),V.WORKER,V.MODE,[cs,*ids[:9*count]])
                vi=pre(VM.declaration(VM.CLIP,'clip',24),VM.WORKER,VM.CLIP,[v,ids[0]])
                vm=pre(VM.declaration(VM.MASTER,'visual-master',24),VM.WORKER,VM.MASTER,[v,vi])
                vr=pre(VR.declaration('visual-review',24),VR.WORKER,VR.MODE,[v,vi,vm])
                a=pre(M.A.declaration('audio'),M.A.WORKER,M.A.MODE,[cs,*ids[:2*count+1]])
                pcm=pre(M.AM.declaration(M.AM.PCM,'pcm'),M.AM.WORKER,M.AM.PCM,[a,ids[0]])
                am=pre(M.AM.declaration(M.AM.MASTER,'audio-master'),M.AM.WORKER,M.AM.MASTER,[a,pcm])
                project=dict(name='inert-chapter',stages=stages)
                inputs=[v,vm,vi,vr,state,a,am,pcm];order=dict(id='mux',mode=M.ADMISSION,needs=inputs,inputs=inputs,params={'output_id':'mux','fps':24})
                d=DG.extend(project,[order],Path(t).resolve())['project'];self.assertEqual(RUN.coordinator_mode(d['stages'][-1]),M.ADMISSION)
                self.assertTrue(RUN.scene_global_mux_inputs(d['stages'][-1],d['stages'],inputs))
                bad=copy.deepcopy(project);next(x for x in bad['stages'] if x['id']==a)['inputs'][0]=ids[-1];self.assertRaises(ValueError,DG.extend,bad,[order],Path(t).resolve())
if __name__=='__main__':unittest.main(verbosity=2)
