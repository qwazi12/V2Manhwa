"""Registered original source and actual accountable independent comparison.

Disposable source/reader/reviewer keys only; source and reading are ordinary
non-draft normalized metadata. The generated separate local plans are draft.
No media, provider, artwork or actual owner release.
"""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.typed_story_scene_assembly import pair,A,B
from plan import story_scene_join_record as CR,story_scene_join as JOIN,story_scene_jobs_record as JR,story_scene_jobs as J,story_scene_record as SR,story_scene_assembly as SA,planner as PP,readings as RD
from studio import source_normalization as SN,reader_attestation as RA
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import keys
class Tests(unittest.TestCase):
    def test_registered_join_review(self):
        for n,text in enumerate((A,B)):
            tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);h=Path(tmp.name).resolve();d=h/'project';d.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
            src,R,C,files,reg=pair(text);P=PP.make(src,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable independent original scene source review only')
            m=Manifest(d/'manifest.json',project='typed-scene-source-'+str(n),trust=trust);project=dict(name=m.project,source=dict(origin='disposable exact story'),fps=[24,48,60],stages=[])
            def put(i,k,b,parents=(),guards=(),draft=False):
                p=d/(i+('.txt' if i=='source' else '.json'));p.write_bytes(b if type(b) is bytes else W.canon(b)+b'\n');m.register(i,k,p.name,parents=parents,guard_parents=guards,draft=draft);return Ctx(ROOT,project,p,m=m,id=i)
            put('source','data',text.encode());put('reader-a','data',files[0]);put('reader-b','data',files[1]);put('register','data',reg);put('review','data',review)
            att=RA.create(m,'source','register',['reader-a','reader-b'],'review',[people['reader-a'],people['reader-b']],people['reviewer']);put('accountability','data',att);m.source(project['source']['origin'],True,people['owner'])
            c=put('story','story-source',SN.derive_source(SN._rows(m,['source']),'source'),['source']);self.assertEqual(SN.source_gate(c)[0]['verdict'],'PASS')
            ins=['source','story','reader-a','reader-b','register','review','accountability'];normalized=SN.derive_reading(SN._rows(m,ins),'source','story',['reader-a','reader-b'],'register','review')
            c=put('reading','story-reading',normalized,ins);self.assertEqual([q['verdict'] for q in SN.reading_gate(c)],['PASS','PASS'],SN.reading_gate(c))
            made=SR.declaration('assembly');stage=dict(id='assembly-stage',department='planning',run=['{py}',SR.WORKER,SR.MODE],diagnostic=True,inputs=['story','reading'],guard_inputs=[],makes=[made]);project['stages'].append(stage)
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'assembly-1';out.mkdir(parents=True)
            r=SR.stage_metadata(m,ROOT,project,['story','reading'],[],out,made,mode=SR.MODE,diagnostic=True,code_only=False);self.assertFalse(r['production_release'])
            c=put('assembly',SR.KIND,(out/made['path']).read_bytes(),['story','reading'],draft=True);q=SR.gate(c);self.assertEqual([x['verdict'] for x in q],['PASS','NEEDS REVIEW'],q);z=W.exact_json(c.file.read_bytes(),'typed story scene assembly')
            self.assertEqual(z['assembly'],SA.compile(src,normalized));self.assertTrue(z['production_blocking']);self.assertEqual(len(z['assembly']['scenes']),2)
            made=JR.declaration('jobs');project['stages'].append(dict(id='jobs-stage',department='planning',run=['{py}',JR.WORKER,JR.MODE],diagnostic=True,inputs=['assembly'],guard_inputs=[],makes=[made]))
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'jobs-1';out.mkdir(parents=True)
            JR.stage_metadata(m,ROOT,project,['assembly'],[],out,made,mode=JR.MODE,diagnostic=True,code_only=False)
            good=(out/made['path']).read_bytes();c=put('jobs',JR.KIND,good,['assembly'],draft=True)
            self.assertEqual([x['verdict'] for x in JR.gate(c)],['PASS','NEEDS REVIEW'],JR.gate(c))
            made=CR.declaration('join');project['stages'].append(dict(id='join-stage',department='planning',run=['{py}',CR.WORKER,CR.MODE],diagnostic=True,inputs=['jobs'],guard_inputs=[],makes=[made]))
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'join-1';out.mkdir(parents=True)
            CR.stage_metadata(m,ROOT,project,['jobs'],[],out,made,code_only=False)
            b=(out/made['path']).read_bytes();c=put('join',CR.KIND,b,['jobs'],draft=True);self.assertEqual([x['verdict'] for x in CR.gate(c)],['PASS','NEEDS REVIEW'],CR.gate(c))
            z=W.exact_json(b,'join')['join'];review={k:[dict(scope=x,decision='ACKNOWLEDGE_EDITORIAL_DISCONTINUITY_KEEP_PHYSICAL_STATE_UNRESOLVED',observed='Fixture exact editorial boundary observation') for x in z[k]] for k in ('cuts','recurrences')}
            self.assertIsNone(CR.verified_review(c));e=CR.review_row(c,review);m.record('join',CR.REVIEW_GATE,'PASS',[e],rule_version=CR.RULES,by=people['reviewer'])
            self.assertEqual(CR.verified_review(c),e);self.assertEqual([x['verdict'] for x in CR.gate(c)],['PASS','NEEDS REVIEW'])
            bad=copy.deepcopy(review);bad['cuts'][0]['scope']['elapsed']=[1,1];self.assertRaises(ValueError,CR.review_row,c,bad)
            bad=copy.deepcopy(review);bad['cuts'][0]['decision']='PHYSICAL_TELEPORT_APPROVED';self.assertRaises(ValueError,CR.review_row,c,bad)
            m.record('join',CR.REVIEW_GATE,'PASS',[e],rule_version=CR.RULES,by=people['owner']);self.assertRaisesRegex(ValueError,'independent reviewer',CR.verified_review,c)
            m.file('source').write_bytes(text.encode()+b' ');self.assertEqual(CR.gate(c)[0]['verdict'],'FAIL')
    def test_narration_and_transition_scope(self):
        from narration import align as AL
        from fractions import Fraction
        from unittest.mock import patch
        for text in (A,B):
            S,R,*_=pair(text);a=SA.compile(S,R);r=J.compile(S,R,a);c=JOIN.compile(S,R,a,r)
            self.assertEqual(len(c['cuts']),1);self.assertIsNone(c['cuts'][0]['elapsed']);self.assertIsNone(c['cuts'][0]['transport'])
            self.assertEqual(len(c['recurrences']),int(text==B))
            shots=c['narration']['shots'];t=' '.join('word' for x in shots);tokens=AL.lexical(t);audio=b'INERT TEST ONLY NOT PCM'
            duration=Fraction(c['clock']['plan_frames'],24)
            raw=dict(text=t.encode(),audio=audio);words=[];beats=[];silences=[];prev=Fraction(0)
            for i,(s,(lo,hi,w)) in enumerate(zip(shots,tokens)):
                start=Fraction(s['native_range'][0],240)+Fraction(1,8);end=Fraction(s['native_range'][1],240)-Fraction(1,8)
                self.assertGreater(end,start)
                words.append(dict(i=i,chars=[lo,hi],text=w,time=AL.span(start,end)))
                refs=set(s['source_ids'])|(set(shots[i-1]['source_ids']) if i else set());ids=[u for u in c['narration']['source_ids'] if u in refs]
                if start>prev:silences.append(dict(id='gap:'+str(i),time=AL.span(prev,start),kind='hold',intent='Fixture exact measured silence',source_ids=ids))
                prev=end;beats.append(dict(id='beat-'+str(i),source_ids=s['source_ids'],word_range=[i,i+1],shots=[dict(id=s['id'],source_ids=s['source_ids'],word_range=[i,i+1],fixed_silence=None)]))
            silences.append(dict(id='gap:'+str(len(shots)),time=AL.span(prev,duration),kind='hold',intent='Fixture exact measured silence',source_ids=shots[-1]['source_ids']))
            raw['words']=W.canon(dict(format='narration-words-1',version=1,text_sha256=W.sha(raw['text']),audio_sha256=W.sha(audio),audio_duration=AL.rat(duration),words=words));raw['scope']=W.canon(dict(format='narration-source-scope-1',version=1,source_ids=c['narration']['source_ids']))
            q=dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(raw[k]) for k in ('text','audio','words','scope')},beats=beats,silences=silences);raw['plan']=W.canon(q)
            with patch.object(AL,'wav_duration',return_value=duration):
                candidate=JOIN.align_candidate(S,R,a,r,c,raw,{k:W.sha(v) for k,v in raw.items()})
                self.assertFalse(candidate['cut_mismatches']);self.assertTrue(candidate['production_blocking'])
                bad=copy.deepcopy(q);bad['beats'][0]['shots'][0]['id']='foreign';raw['plan']=W.canon(bad)
                self.assertRaisesRegex(ValueError,'shot roster',JOIN.align_candidate,S,R,a,r,c,raw,{k:W.sha(v) for k,v in raw.items()})
            # Real alignment length mismatch stays blocked, not padded or
            # silently retimed, despite internally consistent word metadata.
            later=duration+Fraction(1,12);wr=W.exact_json(raw['words'],'measured words');wr['audio_duration']=AL.rat(later);raw['words']=W.canon(wr)
            q['words_sha256']=W.sha(raw['words']);q['silences'][-1]['time'][1]=AL.rat(later);raw['plan']=W.canon(q)
            with patch.object(AL,'wav_duration',return_value=later):
                candidate=JOIN.align_candidate(S,R,a,r,c,raw,{k:W.sha(v) for k,v in raw.items()})
                self.assertEqual(candidate['status'],'BLOCKED')
                self.assertIn('INDEPENDENT_SCENE_TIMING_RETARGET_REQUIRED_BEFORE_MOTION',candidate['holds'])
                self.assertTrue(candidate['cut_mismatches'])
            bad=copy.deepcopy(c);bad['cuts'][0]['native_tick']+=20
            self.assertRaisesRegex(ValueError,'stale scene join',JOIN.align_candidate,S,R,a,r,bad,raw,{k:W.sha(v) for k,v in raw.items()})
if __name__=='__main__':unittest.main(verbosity=2)
