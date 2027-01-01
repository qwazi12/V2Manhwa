"""Two exact source chapter contexts, inert metadata/review shape only."""
import copy,sys,tempfile,unittest
from pathlib import Path
from fractions import Fraction
from types import SimpleNamespace as NS
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from finish import chapter_local_audio_work as A
from regress.chapter_global_source_scope import numeric,pin,G,W
from regress.chapter_global_audio_work import document_pin
from regress.chapter_scene_timing import aligned

def narrator_fixture(q,S,R,metric,ip):
    N=A.N;T=N.T
    text,al=aligned(q,S,R,width=96);sc=N.C.source_scope(q,S,R);wp=metric['source_work'];src=dict(scene_scope=sc,jobs=N.C.jobs(sc),source_event=metric['source_event'],source=metric['source'],reading=metric['reading'])
    nat,_=T.request(q,S,R);req=N.source_scope(q,S,R,src,wp,dict(format='audio-intent-1',narration='spoken',effects=True),dict(text=text,alignment=al),ip,pin('metadata',N.R.SOURCE),metric['source_event'],'d'*64,dict(source_plan_sha256=nat['source_plan_sha256']))
    Q=req['review_scope'];n=Q['total_samples'];pcm=dict(raw_sha256=al['input_sha256']['audio'],pcm_sha256='e'*64,channels=1,rate=48000,width=2,samples_per_channel=n,duration=T.rat(Fraction(n,48000)))
    rv=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='Inert schema control only') for x in Q['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='Inert schema control only') for x in Q['gaps']],claims=[],source_dispositions=[])
    for i,x in enumerate(Q['words']):rv['claims'].append(dict(word_range=[i,i+1],text=x['word']['text'],decision='NONASSERTIVE_CONNECTIVE',task_ids=[],observed='Inert connective utterance'))
    for x in Q['source_tasks']:
        sh=next(y for y in Q['shots'] if x['unit'] in y['source_ids']);rv['source_dispositions'].append(dict(task_id=x['id'],decision='VISUAL_CARRY_REQUIRED',word_range=None,shot_id=sh['id'],observed='Inert pending visual carry'))
    speaker=dict(decision='INDEPENDENTLY_CONFIRMED_NON_DIEGETIC_NARRATOR_ONLY',observed='Inert reviewer template only');rp=pin('request',N.REQUEST);ap=dict(pin('audio',N.AUDIO),sha256=pcm['raw_sha256']);row=N.reviewer_row(req,rp,ap,text,pcm,rv,speaker)
    # Pure expected proof shape, not an enrolled signer or measured audio.
    return N.proof(req,rp,ap,text,pcm,rv,speaker,dict(event='inert-fixture',by='inert-reviewer',key_id='inert-key',evidence_sha256=W.sha(W.canon(row))))

class Tests(unittest.TestCase):
    def test_two_source_local_narrator_clock(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();args=numeric(h,label,who,places,props);q,S,R,metric,mp,rows=args;s=G.scope(*args);sp=document_pin('global',G.KIND,s);plans=[dict(pin=x['plan_pin'],doc=x['plan']) for x in rows]
                for mode in ('spoken','wordless'):
                    i=dict(format='audio-intent-1',narration=mode,reason='Synthetic source intent only',effects=True);ip=document_pin('intent','audio-intent',i);work=A.G.scope(s,sp,i,ip,plans)
                    n=narrator_fixture(q,S,R,metric,ip) if mode=='spoken' else None;np=document_pin('reviewed',A.N.NARRATOR,n) if n else None
                    for row in rows:
                        pp=row['plan_pin'];x=[s,sp,metric,mp,work,pp,ip,n,np];d=A.scope(*x)
                        self.assertEqual(d['ordinary_plan'],pp);self.assertFalse(d['local_voice_authorized']);self.assertFalse(d['actual_local_audio_verified']);self.assertFalse(d['production_release'])
                        if n:
                            self.assertTrue(d['requires_current_local_refit']);self.assertTrue(d['reviewed_original_narrator']['original_global_voice_once_only']);self.assertFalse(d['reviewed_original_narrator']['local_copy_authorized'])
                            missing=A.scope(*x[:-2]);self.assertIsNone(missing['reviewed_original_narrator']);self.assertIn('CURRENT_INDEPENDENT_ORIGINAL_CHAPTER_NARRATOR_TIMING_REQUIRED',missing['holds'])
                        else:self.assertIsNone(d['reviewed_original_narrator'])
                        for f in ('foreign-plan','foreign-source','foreign-intent','wrong-panel','wrong-words','wrong-clock','fake-review','wrong-work','duplicate-narrator'):
                            z=copy.deepcopy(x);src,cp,m,mt,w,p,ar,nr,nrp=z
                            if f=='foreign-plan':z[5]=dict(p,id='foreign')
                            elif f=='foreign-source':w['source_event']='foreign'
                            elif f=='foreign-intent':z[6]=dict(ar,id='foreign')
                            elif f=='wrong-panel':w['scenes'][0]['source_panels']=[]
                            elif not nr:continue
                            elif f=='wrong-words':nr['timing']['scenes'][0]['original_word_range'][1]+=1
                            elif f=='wrong-clock':nr['original_pcm']['samples_per_channel']-=1
                            elif f=='fake-review':nr['actual_pcm_identity_replayed']=False
                            elif f=='wrong-work':nr['work']=dict(nr['work'],id='foreign')
                            else:nr['timing']['scenes'].append(copy.deepcopy(nr['timing']['scenes'][0]))
                            if nr:
                                nr['timing']['timing_sha256']=G.X.sha({k:v for k,v in nr['timing'].items() if k!='timing_sha256'});z[-1]=document_pin('reviewed',A.N.NARRATOR,nr)
                            with self.subTest(source=label,fault=f,mode=mode):self.assertRaises(ValueError,A.scope,*z)
    def test_no_scope(self):
        c=NS(m=NS(d={'artifacts':{'x':dict(kind=A.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
        with patch.object(A.MA,'active',side_effect=A.MA.Refused('no independently signed private scope')),patch.object(A,'preflight',side_effect=AssertionError('private preflight')) as pre,patch.object(A.TREE,'selected_tree',side_effect=AssertionError('private source access')) as tree:
            self.assertEqual(A.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,A.stage_metadata,None,None,None,[],[],None,{},approved_media=True);pre.assert_not_called();tree.assert_not_called()
        self.assertTrue(A.roles([G.KIND,'plan-2','audio-intent',A.N.NARRATOR]));self.assertFalse(A.roles([G.KIND,'plan-2','audio-intent',A.N.AUDIO]))
if __name__=='__main__':unittest.main(verbosity=2)
