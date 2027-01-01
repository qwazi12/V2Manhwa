"""Current numeric chapter source and inert local effects descriptors; no media."""
import copy,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import scene_global_audio_production as A,chapter_local_audio_intent as CI,scene_local_effects_master as LM,local_audio_scope as LA,sound_master as SM
from regress.chapter_global_source_scope import numeric,G,W,pin
from regress.chapter_global_audio_work import document_pin

def fixture(h,label,who,places,props):
    args=numeric(h,label,who,places,props);q,S,R,m,mp,rows=args;cg=G.scope(*args);cp=document_pin('chapter',G.KIND,cg)
    intent=dict(format='audio-intent-1',narration='wordless',effects=True,reason='Inert chapter proof shape');ip=document_pin('intent','audio-intent',intent);records=[]
    for n,row in enumerate(rows):
        d=CI.scope(cg,cp,m,mp,row['plan'],row['plan_pin'],row['runtime'],row['runtime_pin'],intent,ip);lp=document_pin('local'+str(n),CI.KIND,d);N=d['local_samples'][1]
        refs={k:dict(id=k+str(n),version=1,sha256='a'*64,fingerprint='b'*64) for k in SM.BASE};refs['audio_intent']=A.oldpin(lp)
        ep=pin('effects'+str(n),'sound-worker-pcm');mo=pin('motion'+str(n),'motion');refs['effects']=A.oldpin(ep);refs['motion']=A.oldpin(mo)
        D=dict(format=SM.FORMAT,version=SM.VERSION,authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',roles=refs,local_audio_scope=LA.marker(d),global_mix_authorized=False,clock=dict(sample_rate=48000,channels=2,samples_per_channel=N,rates=[24,48,60]),source_voice=None,voice_slots=[],pcm=dict(samples_per_channel=N,protected_samples=0,pcm_sha256={'effects':'a'*64,'mix':'a'*64,'voice':'c'*64},peak=2),cue_scope=[])
        lm=LM.scope(d,lp,D,refs);records.append(dict(intent=d,intent_pin=lp,master=lm,master_pin=document_pin('master'+str(n),LM.KIND,lm),motion=mo,effects=ep,plan=row['plan_pin']))
    return [cg,cp,intent,ip,'d'*64,records]
class Tests(unittest.TestCase):
    def test_two_current_source_contexts(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();q=fixture(h,label,who,places,props);d=A.chapter_source_scope(*q)
                self.assertEqual(d['canonical_panels'],q[0]['canonical_panels']);self.assertEqual(d['global_samples'],q[0]['global_samples']);self.assertIsNone(d['original_narrator']);self.assertFalse(d['production_release'])
                self.assertTrue(A.roles([G.KIND,'audio-intent']+[CI.KIND]*len(q[-1])+[LM.KIND]*len(q[-1])))
                for fault in ('scene','role','source','plan','master','local-voice','wrong-clock'):
                    x=copy.deepcopy(q);r=x[-1][0]
                    if fault=='scene':x[-1].pop()
                    elif fault=='role':r['intent_pin']['kind']=A.I.KIND
                    elif fault=='source':r['intent']['source_event']='foreign'
                    elif fault=='plan':r['plan']['id']='foreign'
                    elif fault=='master':r['master']['chapter_scope']['id']='foreign'
                    elif fault=='local-voice':r['master']['master']['source_voice']={'id':'foreign'}
                    else:r['intent']['global_samples'][0]+=1
                    with self.subTest(fault=fault):self.assertRaises(ValueError,A.chapter_source_scope,*x)
if __name__=='__main__':unittest.main(verbosity=2)
