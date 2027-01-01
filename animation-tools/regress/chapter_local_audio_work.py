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
    def test_registered_local_route_and_raw_guards(self):
        from studio import run as RUN,department_graph as DG,production_contract as PC,policy as PL,scene_runtime_receipts as RR,studio_app as APP
        import gateset as GS
        with tempfile.TemporaryDirectory() as t:
            h=Path(t).resolve()
            for count,spoken in ((1,False),(2,True)):
                intent=h/f'intent-{count}.json';intent.write_bytes(W.canon(dict(format='audio-intent-1',narration='spoken' if spoken else 'wordless',reason='static source control',effects=True)))
                metadata=h/f'alignment-{count}.json';metadata.write_bytes(b'{}')
                raw=[dict(id='original-intent',department='sound',kind='audio-intent',files=[str(intent)]),dict(id='alignment',department='sound',kind=A.N.R.SOURCE,files=[str(metadata)])]
                # Declaration only. There are NO original audio bytes.
                if spoken:raw.append(dict(id='original-audio',department='sound',kind=A.N.AUDIO,files=[str(h/'no-audio-file.wav')]))
                original=RUN.stage_artifact_ids(raw[0],h)[0];align=RUN.stage_artifact_ids(raw[1],h)[0]
                stages=list(raw);owners={i:r['id'] for r in raw for i in RUN.stage_artifact_ids(r,h)}
                def pre(o,worker,mode,ids):
                    i=o['id'];stages.append(dict(id=i,department='source',run=['{py}',worker,mode],makes=[o],inputs=ids,needs=list(dict.fromkeys(owners[j] for j in ids))));owners[i]=i;return i
                def stub(i,kind):return pre(dict(id=i,kind=kind,path=i+'.json'),'regress/chapter_local_audio_work.py','fixture',[])
                authority=stub('authority','data');src=pre(A.N.C.declaration(A.N.C.WORK,'design-source'),A.N.C.WORKER,A.N.C.WORK,[authority])
                actor=stub('actor','data');env=stub('environment','data');metric=pre(G.M.declaration('metric'),G.M.WORKER,G.M.MODE,[src,actor,env])
                locals=[];ids=[metric]
                for j in range(count):
                    rev=stub('review'+str(j),'data')
                    rt=pre(G.RT.declaration(G.RT.PLAN,'runtime'+str(j)),G.RT.WORKER,G.RT.PLAN,[rev]);p=pre(G.OP.declaration(G.OP.PLAN,'plan'+str(j)),G.OP.WORKER,G.OP.PLAN,[rt])
                    locals.append(p);ids.extend([rt,p])
                cg=pre(G.declaration('chapter'),G.WORKER,G.MODE,ids)
                if spoken:
                    request=pre(A.N.declaration(A.N.REQUEST,'narrator-request'),A.N.WORKER,A.N.REQUEST,[src,original,align])
                    narrator=pre(A.N.declaration(A.N.NARRATOR,'narrator'),A.N.WORKER,A.N.NARRATOR,[request,RUN.stage_artifact_ids(raw[-1],h)[0]])
                project=dict(name='chapter-local-'+str(count),stages=stages)
                q=lambda i,p:dict(id=i,mode=A.MODE,needs=[owners[j] for j in [cg,p,original]+([narrator] if spoken else [])],inputs=[cg,p,original]+([narrator] if spoken else []),params={'output_id':i})
                d=DG.extend(project,[q('audio'+str(j),p) for j,p in enumerate(locals)],h)['project']
                _,_,_,_,S,H=PC.project_structure(d,PL.POLICY,ROOT,h)
                for j,p in enumerate(locals):
                    st=d['stages'][-count+j];o=st['makes'][0];self.assertTrue(st['diagnostic']);self.assertEqual(RUN.coordinator_mode(st),A.MODE);self.assertTrue(RUN.chapter_local_audio_inputs(st,d['stages'],st['inputs'],h))
                    self.assertTrue(A.roles(v[1]['kind'] for v in S[st['id']].values()));self.assertFalse(H[st['id']]);self.assertIs(GS.routed(A.KIND,'chapter-local-audio-work')[0],A.gate)
                    self.assertEqual(A.MA.roster(d,[st['id']],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],A.MODE)
                    self.assertRaises(ValueError,RUN.coordinator_mode,dict(st,diagnostic=False))
                    guards=['src:'+A.WORKER,'src:studio/scene_runtime_receipts.py'];kinds={i:v[1]['kind'] for i,v in S[st['id']].items()};pins=[pin(i,k) for i,k in [*kinds.items(),*[(i,'code') for i in guards]]]
                    rec={z['id']:(None,dict(z,draft=False)) for z in pins};b=b'inert metadata only';r=RR.build(A.MODE,True,o,b,rec,st['inputs'],guards);files={o['path']:dict(sha256=W.sha(b),bytes=len(b))}
                    self.assertTrue(RR.matches(st,r,files,r['selected'],r['guards'],{i:v[1] for i,v in rec.items()}))
                    wrong=copy.deepcopy(project);next(x for x in wrong['stages'] if x['id']==cg)['inputs'].remove(p)
                    self.assertRaises(ValueError,DG.extend,wrong,[q('foreign',p)],h)
                from finish import chapter_local_audio_intent as CI
                # Same graph with distinct source-only approved successor;
                # no selection of the diagnostic work or fabricated review.
                approved=DG.extend(project,[dict(q('approved-audio'+str(j),p),mode=CI.MODE) for j,p in enumerate(locals)],h)['project']
                _,_,_,_,S0,H0=PC.project_structure(approved,PL.POLICY,ROOT,h)
                for q0 in approved['stages'][-count:]:
                    self.assertEqual(RUN.coordinator_mode(q0),CI.MODE);self.assertFalse(q0.get('diagnostic',False));self.assertTrue(CI.roles(v[1]['kind'] for v in S0[q0['id']].values()));self.assertFalse(H0[q0['id']]);self.assertRaises(APP.Held,APP.verify_data_graph,{'stages':[q0]})
                    self.assertRaises(ValueError,RUN.coordinator_mode,dict(q0,diagnostic=True))
                # Exact common chapter global audio admission, direct current
                # CLAI + same scene effects master. No actual PCM/source read.
                from finish import scene_global_audio_production as GA,scene_local_effects_master as LM
                locals0=[x['makes'][0]['id'] for x in approved['stages'][-count:]]
                for j,i0 in enumerate(locals0):
                    owners[i0]=i0
                    refs=[]
                    for k in ('motion','shot-plan','sound-plan','sound-worker-report','soundtrack','sound-worker-pcm','sound-worker-pcm','sound-worker-pcm'):
                        idx='inert-'+str(j)+'-'+str(len(refs));refs.append(idx)
                        approved['stages'].append(dict(id=idx,department='sound',run=['{py}','regress/chapter_local_audio_work.py','fixture'],makes=[dict(id=idx,kind=k,path=idx+'.json')]))
                        owners[idx]=idx
                    mid='effects-master'+str(j);approved['stages'].append(dict(id=mid,department='sound',run=['{py}',LM.WORKER,LM.MODE],makes=[LM.declaration(mid)],needs=[i0,*refs],inputs=[i0,*refs]));owners[mid]=mid
                chosen=[cg,original,*locals0,*['effects-master'+str(i) for i in range(count)]]+([narrator] if spoken else [])
                order=dict(id='global-audio',mode=GA.MODE,needs=[owners[i] for i in chosen],inputs=chosen,params={'output_id':'global-audio'})
                final=DG.extend(approved,[order],h)['project'];nextstage=final['stages'][-1];self.assertEqual(RUN.coordinator_mode(nextstage),GA.MODE);self.assertTrue(RUN.global_audio_admission_inputs(nextstage,final['stages'],chosen,h))
                self.assertRaises(APP.Held,APP.verify_data_graph,{'stages':[nextstage]})
                bad=copy.deepcopy(approved);next(q for q in bad['stages'] if q['id']=='effects-master0')['inputs'][0]='foreign';self.assertRaises(ValueError,DG.extend,bad,[order],h)
                self.assertRaises(APP.Held,APP.verify_data_graph,d);self.assertRaises(APP.Held,APP.verify_data_graph,{'stages':[st]})
                for current in (st,dict(st,run=['{py}','foreign.py'])):
                    f=h/'graph.json';f.write_bytes(W.canon(dict(name='inert',stages=[current])))
                    with patch.object(RUN,'load',side_effect=AssertionError('private source read')) as read:
                        for opts in ({},{'approved_media':True},{'approved_media':True,'media_authorization':{}}):
                            result,status=RUN.run(f,quiet=True,**opts);self.assertEqual(status,3);read.assert_not_called()
    def test_no_scope(self):
        c=NS(m=NS(d={'artifacts':{'x':dict(kind=A.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='x')
        with patch.object(A.MA,'active',side_effect=A.MA.Refused('no independently signed private scope')),patch.object(A,'preflight',side_effect=AssertionError('private preflight')) as pre,patch.object(A.TREE,'selected_tree',side_effect=AssertionError('private source access')) as tree:
            self.assertEqual(A.gate(c)[0]['verdict'],'NEEDS REVIEW');self.assertRaises(ValueError,A.stage_metadata,None,None,None,[],[],None,{},approved_media=True);pre.assert_not_called();tree.assert_not_called()
        self.assertTrue(A.roles([G.KIND,'plan-2','audio-intent',A.N.NARRATOR]));self.assertFalse(A.roles([G.KIND,'plan-2','audio-intent',A.N.AUDIO]))
if __name__=='__main__':unittest.main(verbosity=2)
