"""Actual ordinary source scene sound work using disposable source review fixture.
No media, actual credentials, audio generation or renderer."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT)]
from typed_story_scene_assembly import pair,B
from regress.layout_requirements import fixture
from plan import story_scene_record as SR,story_scene_jobs_record as JR,story_scene_join_record as JOIN,story_scene_native_candidate as N,story_scene_asset_binding as AB,story_scene_assembly as SA,story_scene_jobs as J,planner as PP,readings as RD
from studio import source_normalization as SN,reader_attestation as RA,run as RUN,department_graph as DG,policy as PL
from finish import source_scene_sound_record as SS
from narration import scene_narration_record as NR,align as AL
from fractions import Fraction as F
from unittest.mock import patch
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import keys
class Tests(unittest.TestCase):
    def test_registered_narrator_requirements(self):
        with tempfile.TemporaryDirectory() as td:
            h=Path(td).resolve();d=h/'project';d.mkdir()
            trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
            src,R,C,files,reg=pair(B);P=PP.make(src,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable independent source review')
            m=Manifest(d/'manifest.json',project='scene-sound-work-fixture',trust=trust);project=dict(name=m.project,source=dict(origin='disposable original fixture'),fps=[24,48,60],stages=[])
            def put(i,k,b,parents=(),draft=False,path=None):
                f=d/(path or (i+('.txt' if i=='source' else '.json')));f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b if type(b) is bytes else W.canon(b)+b'\n');m.register(i,k,f.relative_to(d).as_posix(),parents=parents,draft=draft);return Ctx(ROOT,project,f,m=m,id=i)
            put('source','data',B.encode());put('reader-a','data',files[0]);put('reader-b','data',files[1]);put('register','data',reg);put('review','data',review)
            att=RA.create(m,'source','register',['reader-a','reader-b'],'review',[people['reader-a'],people['reader-b']],people['reviewer']);put('accountability','data',att)
            ss=SN.derive_source(SN._rows(m,['source']),'source');put('story','story-source',ss,['source'])
            ins=['source','story','reader-a','reader-b','register','review','accountability'];rr=SN.derive_reading(SN._rows(m,ins),'source','story',['reader-a','reader-b'],'register','review');put('reading','story-reading',rr,ins)
            assembly=SA.compile(ss,rr);roster=J.compile(ss,rr,assembly)
            world=[];global_rigs={};global_props={}
            for i,scene in enumerate(assembly['scenes']):
                fdir=h/('fixture-'+str(i));fdir.mkdir();kit,binding,props,rigs=fixture(scene['plan'],fdir);world.append((kit,binding,props,rigs))
                for who,k in binding['bindings'].items():
                    q=W.exact_json(rigs[k],'source rig');q['character']=who;global_rigs.setdefault(who,W.canon(q))
                global_props.update(props['props'])
            global_ids=[]
            for who,b in global_rigs.items():
                rid='source-rig-'+who;put(rid,'skeleton',b,draft=True);global_ids.append(rid)
            put('global-props','data',dict(format='metric-prop-geometry-1',props=global_props))
            per=[]
            for ix,(scene,job,(kit,binding,props,rigs)) in enumerate(zip(assembly['scenes'],roster['scenes'],world)):
                ids={k:'source-rig-'+who for who,k in binding['bindings'].items()}
                for who,k in binding['bindings'].items():binding['rig_sha256'][k]=W.sha(global_rigs[who])
                local='local-input-'+str(ix)
                data=dict(format=N.INPUT,jobs_sha256=roster['roster_sha256'],scene=scene['id'],job_sha256=job['job_sha256'],kit=kit,binding=binding,props=props,rigs=ids,canvas=[160,120]);put(local,'data',data);per.append((local,list(ids.values())))
            m.register('model','data',str(W.MODEL.resolve()),draft=False)
            project['stages'].append(dict(id='segment-model',department='intake',kind='data',files=[str(W.MODEL.resolve())]))
            ai='src:audio-intent.json'
            put(ai,'audio-intent',dict(format='audio-intent-1',narration='spoken',effects=True,reason='disposable no-media local clock control'),path='audio-intent.json')
            project['stages'].append(dict(id='global-intent',department='sound',kind='audio-intent',files=['audio-intent.json']))
            # Exact metadata only, no WAV, no actual independent review.
            join=__import__('plan.story_scene_join',fromlist=['compile']).compile(ss,rr,assembly,roster)
            text='Ivo waits. He looks. Ivo waits. He looks.'
            tok=AL.lexical(text);words=[];beats=[];g=[];prior=F(0)
            for ix,sh in enumerate(join['narration']['shots']):
                a,b=[F(v,240) for v in sh['native_range']];lo=a+F(1,4);hi=b-F(1,4);dt=(hi-lo)/4
                for n in range(4):
                    i=ix*4+n;x,y,t=tok[i];words.append(dict(i=i,chars=[x,y],text=t,time=AL.span(lo+n*dt,lo+(n+1)*dt)))
                refs=sh['source_ids'] if ix==0 else join['narration']['shots'][ix-1]['source_ids']+sh['source_ids']
                g.append(dict(id='gap:'+str(ix*4),time=AL.span(prior,lo),kind='hold',intent='Exact editorial visibility',source_ids=refs))
                prior=hi
                beats.append(dict(id='beat'+str(ix),source_ids=sh['source_ids'],word_range=[ix*4,ix*4+4],shots=[dict(id=sh['id'],source_ids=sh['source_ids'],word_range=[ix*4,ix*4+4],fixed_silence=None)]))
            end=b;g.append(dict(id='gap:'+str(len(words)),time=AL.span(prior,end),kind='hold',intent='Exact editorial visibility',source_ids=sh['source_ids']))
            raw=dict(text=text.encode(),audio=b'INERT NOT AUDIO')
            raw['words']=W.canon(dict(format='narration-words-1',version=1,text_sha256=W.sha(raw['text']),audio_sha256=W.sha(raw['audio']),audio_duration=[end.numerator,end.denominator],words=words))
            raw['scope']=W.canon(dict(format='narration-source-scope-1',version=1,source_ids=join['narration']['source_ids']))
            raw['plan']=W.canon(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(raw[k]) for k in ('text','audio','words','scope')},beats=beats,silences=g))
            with patch.object(AL,'wav_duration',return_value=end):
                al=AL.align(*(raw[k] for k in ('text','audio','words','scope','plan')),{k:W.sha(v) for k,v in raw.items()})
            self.assertEqual(al['verdict'],'PASS')
            nr=NR.SOURCE+':original';source_path=d/'original.json'
            source_ctx=put(nr,NR.SOURCE,dict(format=NR.SOURCE+'-1',text=text,alignment=al),path='original.json')
            project['stages'].append(dict(id='narration-metadata',department='sound',kind=NR.SOURCE,files=[str(source_path)]))
            m.source(project['source']['origin'],True,people['owner'])
            def declare(i,mod,parents,dept):
                made=mod.declaration(i);st=dict(id=i+'-stage',department=dept,run=['{py}',mod.WORKER,mod.MODE],diagnostic=True,inputs=parents,guard_inputs=[],makes=[made]);project['stages'].append(st)
                self.assertEqual(RUN.coordinator_mode(st),mod.MODE);self.assertFalse(RUN.media_stage(st))
                return made
            def stage(i,mod,parents,dept):
                made=declare(i,mod,parents,dept);out=d/'.staging'/('fixture-'+str(os.getpid()))/(i+'-1');out.mkdir(parents=True)
                z=RUN.coordinator_call(mod.MODE,m,project,parents,[],out,declared=made);self.assertFalse(z['production_release'])
                good=(out/made['path']).read_bytes();path=str(Path('.store')/(i+'-stage')/'fixture-generation'/made['path']);return put(i,mod.KIND,good,parents,draft=True,path=path)
            stage('assembly',SR,['story','reading'],'planning');stage('jobs',JR,['assembly'],'planning')
            stage('join',JOIN,['jobs'],'planning');stage('global-assets',AB,['jobs','global-props',*global_ids],'planning')
            ns=[]
            for i,(local,rigids) in enumerate(per):
                nid='native-'+str(i);stage(nid,N,['jobs',local,'model','global-assets',*rigids],'motion');ns.append(nid)
            roles=['join',ai,*ns];made=declare('scene-sound',SS,roles,'sound')
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'scene-sound-1';out.mkdir(parents=True)
            z=RUN.coordinator_call(SS.MODE,m,project,roles,[],out,declared=made);self.assertFalse(z['media_authorized']);self.assertFalse(z['production_release'])
            good=(out/made['path']).read_bytes();path=str(Path('.store')/'scene-sound-stage'/'fixture-generation'/made['path']);ctx=put('scene-sound',SS.KIND,good,roles,draft=True,path=path)
            q=SS.gate(ctx);self.assertEqual([x['verdict'] for x in q],['PASS','NEEDS REVIEW'],q)
            work=W.exact_json(good,'scene sound work')['work'];self.assertEqual(len(work['scenes']),2);self.assertFalse(work['actual_narration_verified']);self.assertFalse(work['production_eligible'])
            self.assertFalse(work['cuts'][0]['prior_bed_reused']);self.assertIsNone(work['cuts'][0]['acoustic_continuity'])
            self.assertIn(SS.KIND,PL.POLICY['internal']);self.assertEqual(PL.POLICY['gates'][SS.KIND][SS.KIND],SS.RULES)
            self.assertEqual([x['verdict'] for x in NR.source_gate(source_ctx)],['PASS','NEEDS REVIEW'])
            nr_roles=['scene-sound',nr];o=declare('scene-narrator',NR,nr_roles,'sound')
            o_dir=d/'.staging'/('fixture-'+str(os.getpid()))/'scene-narrator-1';o_dir.mkdir(parents=True)
            z=RUN.coordinator_call(NR.MODE,m,project,nr_roles,[],o_dir,declared=o);self.assertFalse(z['media_authorized'])
            rr=(o_dir/o['path']).read_bytes();dest=Path('.store')/'scene-narrator-stage'/'fixture-generation'/o['path'];nctx=put('scene-narrator',NR.KIND,rr,nr_roles,draft=True,path=str(dest))
            findings=NR.gate(nctx);self.assertEqual([x['verdict'] for x in findings],['PASS','NEEDS REVIEW'],findings)
            dnr=W.exact_json(rr,'narrator work');self.assertFalse(dnr['projection']['independent_review_verified']);self.assertFalse(dnr['projection']['actual_pcm_verified']);self.assertFalse(dnr['production_release'])
            self.assertEqual([x['original_samples'] for x in dnr['projection']['scenes']],[x['global_sample_scope'] for x in work['scenes']])
            # Same current inputs but unauthorized metadata alteration and
            # draft promotion fail on independently replayed gates.
            altered=copy.deepcopy(dnr);altered['projection']['independent_review_verified']=True
            nctx=put('scene-narrator',NR.KIND,altered,nr_roles,draft=True,path=str(dest));self.assertEqual(NR.gate(nctx)[0]['verdict'],'FAIL')
            nctx=put('scene-narrator',NR.KIND,rr,nr_roles,draft=False,path=str(dest));self.assertEqual(NR.gate(nctx)[0]['verdict'],'FAIL')
            source_path.write_bytes(W.canon({'format':NR.SOURCE+'-1','text':'foreign','alignment':al}));self.assertEqual(NR.source_gate(source_ctx)[0]['verdict'],'FAIL')
    def test_static_mode_refuses_wrong_roles(self):
        self.assertTrue(NR.roles([SS.KIND,NR.SOURCE]));self.assertFalse(NR.roles([NR.SOURCE,SS.KIND]))
        st=dict(run=['{py}',NR.WORKER,NR.MODE],diagnostic=True,inputs=['s','r'],makes=[NR.declaration('work')])
        self.assertEqual(RUN.coordinator_mode(st),NR.MODE);self.assertFalse(RUN.media_stage(st))
        for bad in (dict(st,diagnostic=False),dict(st,guard_inputs=['hidden']),dict(st,inputs=['s','s'])):
            with self.assertRaises(ValueError):RUN.coordinator_mode(bad)
        with tempfile.TemporaryDirectory() as td:
            home=Path(td).resolve();f=home/'original.json';f.write_text('{}')
            project=dict(name='untrusted narration project',fps=[24,48,60],stages=[
                dict(id='sound',department='sound',needs=[],run=['{py}','fixture.py'],makes=[dict(id='s',kind=SS.KIND,path='s.json')]),
                dict(id='original',department='sound',kind=NR.SOURCE,files=[str(f)])])
            req=dict(id='review',mode=NR.MODE,needs=['sound','original'],inputs=['s',NR.SOURCE+':original'],params=dict(output_id='work'))
            with self.assertRaisesRegex(ValueError,'exact trusted narrator metadata'):DG.extend(project,[req],home)
if __name__=='__main__':unittest.main(verbosity=2)
