"""Original independent source scenes and inert approved-descriptor controls.
No audio buffers, actual PCM/keys, provider or media output.
"""
import copy,sys,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import scene_global_audio_production as A,scene_local_audio_intent as I,scene_local_effects_master as LM,local_audio_scope as LA,sound_master as SM
from regress.global_narrator_production import fixture as narrator_fixture,pin
def fixture(k,spoken):
    f=narrator_fixture(k);src,rd,intent=f[3:6];intent=copy.deepcopy(intent)
    if not spoken:intent['narration']='wordless'
    sp,rp,ip=[f[0][x] for x in ('source','reading','global_audio_intent')];event=f[0]['source_event'];scope=f[0]['source_scope_sha256']
    a=A.SA.compile(src,rd);j=A.J.compile(src,rd,a);out=[]
    for n,(s,k) in enumerate(zip(a['scenes'],j['scenes'])):
        r=dict(scene=s['id'],plan=s['plan'],source_projection_sha256=s['scene_sha256'],source_units=k['source_units'],source_events=k['source_events'],location=k['location'],global_frames=s['global_frames'],local_native_range=k['window']['native_range'],source=sp,reading=rp,source_event=event)
        p=dict(format=A.RT.rules(A.RT.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=r,production_release=False,physical_state_verified=False)
        li=I.scope(src,rd,p,pin('rt'+str(n),A.RT.PLAN),intent,ip);lp=pin('local'+str(n),I.KIND);N=li['local_samples'][1]
        refs={v:dict(id=v+str(n),version=1,sha256='a'*64,fingerprint='b'*64) for v in SM.BASE};refs['audio_intent']=A.oldpin(lp)
        ep=pin('effects'+str(n),'sound-worker-pcm');mo=pin('motion'+str(n),'motion');refs['effects']=A.oldpin(ep);refs['motion']=A.oldpin(mo)
        D=dict(format=SM.FORMAT,version=SM.VERSION,authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',roles=refs,local_audio_scope=LA.marker(li),global_mix_authorized=False,clock=dict(sample_rate=48000,channels=2,samples_per_channel=N,rates=[24,48,60]),source_voice=None,voice_slots=[],pcm=dict(samples_per_channel=N,protected_samples=0,pcm_sha256={'effects':'a'*64,'mix':'a'*64,'voice':'c'*64},peak=2),cue_scope=[] if spoken else [dict(id='cue',cause={'type':'contact','id':'test'},samples=[0,1],asset_pcm_sha256='d'*64)])
        d=LM.scope(li,lp,D,refs)
        out.append(dict(intent=li,intent_pin=lp,master=d,master_pin=pin('master'+str(n),LM.KIND),motion=mo,effects=ep,plan=pin('plan'+str(n),'plan-2')))
    return [src,rd,intent,sp,rp,ip,event,scope,out,A.G.proof(*f) if spoken else None,pin('narrator',A.G.NARRATOR) if spoken else None]
class Tests(unittest.TestCase):
    def test_two_sources(self):
        for n in (0,1):
            for spoken in (False,True):
                q=fixture(n,spoken);d=A.source_scope(*q);self.assertEqual(len(d['scenes']),2);self.assertEqual(d['scenes'][0]['global_samples'][1],d['scenes'][1]['global_samples'][0]);self.assertEqual(bool(d['original_narrator']),spoken);self.assertFalse(d['actual_mix_verified']);self.assertFalse(d['production_release'])
                review=dict(cuts=[dict(cut_scope=c,decision='INDEPENDENTLY_APPROVED_HARD_BOUNDARY_NO_CARRY',observed='Synthetic review control only; no actual listening.') for c in d['cuts']],observed='Synthetic independent boundary scope control only.')
                w=A.transition_witness(d,pin('admission',A.KIND),review);self.assertEqual(w['witness']['global_samples'],d['global_samples'])
                bad=copy.deepcopy(review);bad['cuts'][0]['decision']='INVENTED_CARRY';self.assertRaises(ValueError,A.transition_witness,d,pin('admission',A.KIND),bad)
                for f in ('missing','duplicate','order','source','clock','role','voice','cue','narrator','grant'):
                    z=copy.deepcopy(q);r=z[8];x=r[-1]
                    if f=='missing':r.pop()
                    elif f=='duplicate':r[1]=copy.deepcopy(r[0])
                    elif f=='order':r.reverse()
                    elif f=='source':x['intent']['source_event']='foreign'
                    elif f=='clock':x['intent']['global_samples'][0]+=1
                    elif f=='role':x['master_pin']['kind']='sound-master'
                    elif f=='voice':x['master']['master']['source_voice']={'id':'foreign'}
                    elif f=='cue':x['master']['master']['cue_scope']=[dict(id='bad',cause={},samples=[0,x['intent']['local_samples'][1]+1],asset_pcm_sha256='d'*64)]
                    elif f=='grant':z[6]='foreign'
                    elif spoken:z[10]['kind']='scene-narration-reviewed-global'
                    else:z[9]={}
                    with self.subTest(f=f):self.assertRaises(ValueError,A.source_scope,*z)
                if spoken:
                    z=copy.deepcopy(q);z[8][0]['master']['master']['cue_scope']=[dict(id='bad',cause={},samples=[0,1],asset_pcm_sha256='d'*64)];self.assertRaises(ValueError,A.source_scope,*z)
    def test_no_scope(self):
        with patch.object(A.TREE,'selected_tree',side_effect=AssertionError('private input read')) as tree,patch.object(A.PC,'exact',side_effect=AssertionError('private input read')) as exact:
            c=NS(m=NS(d={'artifacts':{'x':dict(kind=A.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x',project={})
            self.assertEqual(A.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,A.stage_metadata,None,None,{},[],[],None,A.declaration('x'),approved_media=True)
            tree.assert_not_called();exact.assert_not_called()
    def test_scalar(self):
        self.assertEqual(A.combine_sample([2,-1],[4]),(6,3));self.assertEqual(A.combine_sample([0,0],[4,5],protected=True),(4,5))
        for e,v,p in (([1,0],[2],True),([32000,0],[2000],False),([True,0],None,False)):self.assertRaises(ValueError,A.combine_sample,e,v,protected=p)
if __name__=='__main__':unittest.main(verbosity=2)
