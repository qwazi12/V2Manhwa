"""Actual two unrelated canonical chapter source-only scope controls."""
import copy,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import chapter_local_audio_intent as A
from regress.chapter_global_source_scope import numeric,G,W
from regress.chapter_global_audio_work import document_pin
from regress.chapter_local_audio_work import narrator_fixture
class Tests(unittest.TestCase):
    def test_wordless_current_and_spoken_natural_hold(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();args=numeric(h,label,who,places,props);q,S,R,metric,mp,rows=args;source=G.scope(*args);sp=document_pin('global',G.KIND,source)
                intent=dict(format='audio-intent-1',narration='wordless',reason='Inert explicit source intent',effects=True);ip=document_pin('intent','audio-intent',intent)
                for row in rows:
                    x=[source,sp,metric,mp,row['plan'],row['plan_pin'],row['runtime'],row['runtime_pin'],intent,ip];d=A.scope(*x)
                    from finish import local_audio_scope as LA,scene_local_effects_master as LM,sound_master as SM,shot_plan as SH
                    self.assertEqual(LA.kind_for(d),A.KIND);self.assertFalse(LA.voice_required(d));self.assertEqual(LA.speech(row['plan'],d,samples=d['local_samples'][1]),d['source_speech_treatment'])
                    n=d['local_samples'][1];stage=dict(format='stage-1',source=dict(plan_sha256=row['plan']['plan_sha256']),shots=[dict(id=q['id'],i=[10*k for k in q['f']]) for q in row['plan']['shots']]);motion=dict(format='motion-3',hz=[240,1],samples_n=n//200+1,samples=[dict(i=j) for j in range(n//200+1)],parents=dict(stage=W.sha(SH.canon(stage))))
                    shots=SH.derive(row['plan'],stage,motion,d);self.assertEqual(shots['local_audio_scope'],LA.marker(d));self.assertFalse(shots['narration']);self.assertRaises(ValueError,SH.derive,row['plan'],stage,motion,d,aligned={})
                    p0=document_pin('local-audio',A.KIND,d);refs={k:dict(id=k,version=1,fingerprint='b'*64,sha256='a'*64) for k in SM.BASE};refs['audio_intent']={k:v for k,v in p0.items() if k not in ('kind','fp')}|{'fingerprint':p0['fp']}
                    D=dict(format=SM.FORMAT,version=SM.VERSION,authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',roles=refs,local_audio_scope=LA.marker(d),global_mix_authorized=False,clock=dict(sample_rate=48000,channels=2,samples_per_channel=n,rates=[24,48,60]),source_voice=None,voice_slots=[],pcm=dict(samples_per_channel=n,protected_samples=0,pcm_sha256=dict(effects='a'*64,mix='a'*64,voice='b'*64),peak=2),cue_scope=[])
                    lm=LM.scope(d,p0,D,refs);self.assertEqual(lm['origin'],'canonical-chapter-panels');self.assertEqual(lm['chapter_scope'],sp);self.assertFalse(lm['global_narrator_added'])
                    self.assertRaises(ValueError,LM.scope,d,dict(p0,kind=LA.KIND),D,refs)
                    self.assertEqual(d['origin'],'canonical-chapter-panels');self.assertFalse(d['actual_sound_approved']);self.assertFalse(d['production_release']);self.assertFalse(d['local_voice_authorized']);self.assertIsNone(d['reviewed_original_narrator'])
                    for f in ('foreign-plan','wrong-source','wrong-runtime','fake-clock','effects','mixed'):
                        z=copy.deepcopy(x);s,p,m,mp0,P,pp,r,rp,i,ap=z
                        if f=='foreign-plan':z[5]=dict(pp,id='foreign')
                        elif f=='wrong-source':s['source_event']='foreign'
                        elif f=='wrong-runtime':z[7]=dict(rp,id='foreign')
                        elif f=='fake-clock':s['narration_timing_verified']=True
                        elif f=='effects':i['effects']=False
                        else:i['mix_requirements']='foreign'
                        s['scope_sha256']=G.X.sha({k:v for k,v in s.items() if k!='scope_sha256'});z[1]=document_pin('global',G.KIND,s);z[-1]=document_pin('intent','audio-intent',i)
                        self.assertRaises(ValueError,A.scope,*z)
                    spoken=dict(intent,narration='spoken');sip=document_pin('intent','audio-intent',spoken);n=narrator_fixture(q,S,R,metric,sip);np=document_pin('reviewed',A.N.NARRATOR,n)
                    self.assertRaises(A.PC.Hold,A.scope,*x[:-2],spoken,sip,n,np)
    def test_current_timed_source_shape_and_live_gate_hold(self):
        # Actual planner/CILM/CRT/CGSS timed numerical chain, with disposable
        # expected narrator metadata. The pure CGSS deliberately does not
        # verify the actual independent narrator. No live approval here.
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();i=dict(format='audio-intent-1',narration='spoken',reason='Inert exact source scope',effects=True);ip=document_pin('intent','audio-intent',i)
                original=A.N.source_scope
                def source_scope(*args,**kw):
                    x=list(args);x[7]=ip;return original(*x,**kw)
                with patch.object(A.N,'source_scope',side_effect=source_scope):args=numeric(h,label,who,places,props,timed=True)
                q,S,R,metric,mp,rows=args;s=G.scope(*args);sp=document_pin('global',G.KIND,s);n=metric['narration_record'];np=metric['narration_timing']
                self.assertFalse(s['original_narrator_clock_verified'])
                for row in rows:
                    x=[s,sp,metric,mp,row['plan'],row['plan_pin'],row['runtime'],row['runtime_pin'],i,ip,n,np]
                    self.assertRaises(A.PC.Hold,A.scope,*x)
                    # Test only the post-independent-gate data shape; this
                    # cannot register, sign, or pass the live source gate.
                    live=copy.deepcopy(s);live['original_narrator_clock_verified']=True;live['scope_sha256']=G.X.sha({k:v for k,v in live.items() if k!='scope_sha256'})
                    z=copy.deepcopy(x);z[0]=live;z[1]=document_pin('global',G.KIND,live);d=A.scope(*z)
                    self.assertEqual(d['reviewed_original_narrator']['narrator'],np);self.assertFalse(d['local_voice_authorized']);self.assertFalse(d['actual_sound_approved'])
                    for f in ('clock','binding','review','local-plan','natural','wordless'):
                        b=copy.deepcopy(z)
                        if f=='clock':b[0]['global_samples'][1]+=200
                        elif f=='binding':b[0]['narration_clock_binding']['timing_sha256']='f'*64
                        elif f=='review':b[0]['original_narrator_clock_verified']=False
                        elif f=='local-plan':b[4]['timing']['frames']+=1
                        elif f=='natural':b[0]['clock']['authority']='NEW_NATURAL_LOCAL_PROPOSAL_NOT_MEASURED_NARRATION'
                        else:b[8]=dict(b[8],narration='wordless');b[9]=document_pin('intent','audio-intent',b[8])
                        b[0]['scope_sha256']=G.X.sha({k:v for k,v in b[0].items() if k!='scope_sha256'});b[1]=document_pin('global',G.KIND,b[0])
                        self.assertRaises((ValueError,A.PC.Hold),A.scope,*b)
    def test_no_scope(self):
        c=NS(m=NS(d={'artifacts':{'x':dict(kind=A.KIND,draft=False,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
        with patch.object(A.MA,'active',side_effect=A.MA.Refused('no separate scope')),patch.object(A,'preflight',side_effect=AssertionError('private source read')) as pre,patch.object(A.TREE,'selected_tree',side_effect=AssertionError('private source read')) as tree:
            self.assertEqual(A.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,A.stage_metadata,None,None,None,[],[],None,{},approved_media=True);pre.assert_not_called();tree.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
