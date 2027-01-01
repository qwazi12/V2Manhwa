"""Ordinary signed chapter narration *metadata* construction controls.
The source fixtures/keys are disposable. The supplied PCM is a nonplayable
inert marker and duration/PCM primitives are explicitly mocked. No audio
generation/decoding/listening, no media render, no real approvals/release.
"""
import copy,json,sys,unittest
from pathlib import Path
from fractions import Fraction
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress import f5_scene_assembly_routes as F
from regress.source_profile_routes import attach_accountability,T
from studio import run as RUN,project_factory as PF,plan_compilation as AP
from series import approved_chapter_coverage as A
from world import continuity_record as CR
from narration import source_review as SR,reviewed_coordinator as C,align as AL
from motion import worker as W
from plan import story,readings as RD,planner as PP,schema as X
from manifest import Manifest
import manifest as MF,keys
from policy import POLICY

def voice_inputs(p,who,verb):
    # Exact original two scene beat cohorts, two spoken words per beat.
    text=f"{who} {verb}. {who} {verb}.";tokens=AL.lexical(text)
    assert len(tokens)==2*len(p['beats'])==4
    b=dict(text=text.encode(),audio=('INERT-ORIGINAL-CHAPTER-PCM-NOT-AUDIO:'+who+':'+verb).encode())
    rows=[];beats=[];ranges=[];t=Fraction(0)
    for i,(beat,shot) in enumerate(zip(p['beats'],p['shots'])):
        assert shot['beats']==[beat['id']] and shot['units']==beat['units']
        u=beat['units'];z=t+Fraction(min(shot['f'][1]-shot['f'][0]+4,PP.SHOT_MAX),24)
        a,bx,w=tokens[2*i];rows.append(dict(i=2*i,chars=[a,bx],text=w,time=AL.span(t+Fraction(1,4),t+Fraction(1,2))))
        a,bx,w=tokens[2*i+1];rows.append(dict(i=2*i+1,chars=[a,bx],text=w,time=AL.span(z-Fraction(1,2),z-Fraction(1,4))))
        ranges.append((t,z,u));beats.append(dict(id=beat['id'],source_ids=u,word_range=[2*i,2*i+2],shots=[dict(id=shot['id'],source_ids=u,word_range=[2*i,2*i+2],fixed_silence=None)]));t=z
    silence=[];prev=Fraction(0)
    for i,r in enumerate(rows+[{'time':[AL.rat(t),AL.rat(t)]}]):
        lo=Fraction(*r['time'][0])
        if lo>prev:
            refs=[uid for a,z,u in ranges if max(prev,a)<min(lo,z) for uid in u]
            silence.append(dict(id='gap:'+str(i),time=AL.span(prev,lo),kind='hold',intent='Maintain exact chapter panel context through narrated pause',source_ids=refs))
        prev=Fraction(*r['time'][1])
    b['words']=W.canon(dict(format='narration-words-1',version=1,text_sha256=W.sha(b['text']),audio_sha256=W.sha(b['audio']),audio_duration=AL.rat(t),words=rows))
    b['scope']=W.canon(dict(format='narration-source-scope-1',version=1,source_ids=[x['id'] for x in p['source']['units']]))
    b['plan']=W.canon(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(b[k]) for k in ('text','audio','words','scope')},beats=beats,silences=silence))
    return b,t,text,tokens

class Tests(unittest.TestCase):
    def run_chapter(self,args):
        f=F.Tests();f.setUp();self.addCleanup(f.doCleanups)
        f.trust,f.people=keys.make(f.home/'accountability-keys',{'owner':'owner','reviewer':'reviewer','reader-a':'reader','reader-b':'reader'})
        h,r=f.entry(*args);fs=json.loads(Path(r['outputs']['factory-spec.json']['path']).read_bytes());q=json.loads(Path(fs['source']['ref']['path']).read_bytes())['request']
        register=RD.new_register(q['text'],q);responses=[]
        def save(name,b):
            p=h/name;p.write_bytes(b);return dict(path=str(p),sha256=W.sha(b))
        for k in ('first','second'):
            d=json.loads(Path(fs['reader_pair'][k]['path']).read_bytes());d['recorded_as']='live';raw=W.canon(d,ascii=False);RD.register(register,raw,q['text'],T,chapter_request=q);responses.append(raw);fs['reader_pair'][k]=save('approved-'+k+'.json',raw)
        fs['reader_pair']['register']=save('approved-register.json',W.canon(register));comp=RD.compare(q['text'],responses,register,chapter_request=q)
        original=PP.make(story.text_source(q['text'],'typed story'),reading=comp['reading'],delivery_rates=(24,48,60))
        review=RD.review(original,f.people['reviewer'],'disposable exact chapter independent comprehension review');fs['reading_review']=save('approved-review.json',W.canon(review));fs.pop('plan',None);fs['derive_plan']=True
        raw=PF.canon(fs);factory=PF.create(raw,W.sha(raw),h);P=factory['project'];P['stages']=P['stages'][:next(i for i,s in enumerate(P['stages']) if s['id']=='plan')+1]
        for st in P['stages']:st.pop('diagnostic',None)
        R=comp['reading'];R['review']=review
        with patch.object(MF.SG,'TRUST',Path(f.trust)):
            predicted=AP.compile_semantics(story.text_source(q['text'],'typed story'),R,{'fps':[24,48,60]},q)
        old=P['stages'][-1];old['id']='original-plan';old['makes'][0]['id']='original-plan'
        sourced=next(s for s in P['stages'] if s['id']=='source-normalization');source=sourced['inputs'][0];source_stage=sourced['needs'][0]
        P['stages'].append(dict(id=A.KIND,department='planning',needs=[source_stage,'chapter-source','series-research','original-plan','series-research-continuity'],inputs=[source,'chapter-source-record','series-research','original-plan','series-research-continuity'],run=['{py}',A.WORKER,A.KIND],makes=[A.declaration(A.KIND)]))
        b,duration,text,tokens=voice_inputs(predicted,args[1],args[2]);voice_stages=[];voice_ids=[]
        for k,v in b.items():
            name='narration-'+k;path=h/(name+('.bin' if k=='audio' else '.json'));path.write_bytes(v)
            kind='narration-source-audio' if k=='audio' else 'data';ident=kind+':'+path.stem if k=='audio' else 'src:'+path.name
            P['stages'].append(dict(id=name,department='sound',kind=kind,files=[str(path)],assets={str(path):dict(sha256=W.sha(v),**{'is':'disposable inert original narration metadata'})}))
            voice_ids.append(ident);voice_stages.append(name)
        apath=h/'audio-intent.json';apath.write_bytes(W.canon(dict(format='audio-intent-1',narration='spoken',reason='disposable exact original chapter narration metadata',effects=True,source_speech='narrator_only')))
        P['stages'].append(dict(id='audio-intent',department='sound',kind='audio-intent',files=[str(apath)],assets={str(apath):dict(sha256=W.sha(apath.read_bytes()),**{'is':'disposable audio intent metadata'})}))
        P['stages']=[s for s in P['stages'] if 'run' not in s]+[s for s in P['stages'] if 'run' in s]
        def make(i,mode,nds,ins,gs=()):
            kind,path=C.MODES[mode];P['stages'].append(dict(id=i,department='sound' if mode=='narration-set' else 'planning',needs=list(dict.fromkeys([*nds,*gs])),inputs=ins,**(dict(guard_inputs=list(gs)) if gs else {}),run=['{py}',C.COMMAND,mode],makes=[dict(id=i,kind=kind,path=path)]))
        make('nset','narration-set',voice_stages,voice_ids)
        # Both A and narration-set are independent after exact original plan.
        # Read current independent narration gate before replaying chapter
        # source coverage; unresolved review remains a real HOLD.
        nset=P['stages'].pop();P['stages'].insert(next(j for j,x in enumerate(P['stages']) if x['id']==A.KIND),nset)
        make('reviewed-narration-timing','reviewed-narration-timing',['nset','original-plan','source-normalization','reading-normalization',*voice_stages],['nset','original-plan','story-source','story-reading',*voice_ids],(A.KIND,))
        make('plan','reviewed-narration-plan',[*old['needs'],'reviewed-narration-timing'],[*old['inputs'],'reviewed-narration-timing'],(A.KIND,))
        P['stages'].append(dict(id=CR.SOURCE_REQUIREMENTS,department='world',needs=['plan',A.KIND],inputs=['plan'],guard_inputs=[A.KIND],run=['{py}','world/continuity_record.py',CR.SOURCE_REQUIREMENTS],makes=[dict(id=CR.SOURCE_REQUIREMENTS,kind=CR.SOURCE_REQUIREMENTS,path=CR.SOURCE_REQUIREMENTS+'.json')]))
        P['stages'].append(dict(id=CR.APPROVED_LEDGER,department='world',needs=['plan',CR.SOURCE_REQUIREMENTS],inputs=['plan',CR.SOURCE_REQUIREMENTS],run=['{py}','world/continuity_record.py',CR.APPROVED_LEDGER],makes=[dict(id=CR.APPROVED_LEDGER,kind=CR.APPROVED_LEDGER,path=CR.APPROVED_LEDGER+'.json')]))
        P['render_mode']='bloodshot';p=h/'chapter-reviewed-narration.json';p.write_bytes(W.canon(P));out=h/'narrated-out'
        pcm=dict(raw_sha256=W.sha(b['audio']),pcm_sha256='9'*64,channels=1,rate=48000,width=2,samples_per_channel=int(duration*48000),duration=AL.rat(duration))
        from gates import voice
        with patch.object(MF.SG,'TRUST',Path(f.trust)),patch.object(AL,'wav_duration',return_value=duration),patch.object(voice.AL,'wav_duration',return_value=duration),patch.object(SR,'pcm_proof',return_value=pcm):
            initial,_=RUN.run(p,out,quiet=True);self.assertNotIn('invalid',initial,initial)
            m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);self.assertNotIn('original-plan',m.d['artifacts'])
            attach_accountability(p,m,f.people);P=json.loads(p.read_bytes());final=next(s for s in P['stages'] if s['id']=='plan')
            final['needs'].append('reader-accountability');final['inputs'].append('src:reader-accountability.json');p.write_bytes(W.canon(P))
            m.source(P['source']['origin'],True,by=f.people['owner'])
            held,_=RUN.run(p,out,quiet=True);self.assertNotIn('invalid',held,held)
            m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);states={s['stage']:s for s in held['stages']}
            self.assertIn('nset',m.d['artifacts'],states.get('nset'))
            self.assertIn('original-plan',m.d['artifacts'],states.get('original-plan'))
            self.assertEqual(m.verdict('nset','narration',POLICY['gates']['narration']['narration'])['verdict'],'NEEDS REVIEW')
            self.assertNotIn('reviewed-narration-timing',m.d['artifacts'])
            args2=('nset','original-plan','story-source','story-reading')
            base,al,shots,ordered,_,*_=SR.scope(m,*args2)
            review=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='Disposable inert source word observation') for x in base['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='Disposable inert source gap observation') for x in base['gaps']],claims=[],source_dispositions=[])
            used={};owner={}
            for i,shot in enumerate(al['shots']):
                a,z=shot['word_range'];units=shot['source_ids'];primary=units[0]
                task=[x['id'] for x in base['source_tasks'] if x['unit']==primary and x['kind'] in ('unit','event')]
                for k in task:used[k]=[a,z]
                for u in units:owner[u]=shot['id']
                review['claims'].append(dict(word_range=[a,z],text=text[tokens[a][0]:tokens[z-1][1]],decision='SUPPORTED_ASSERTION',task_ids=task,observed='Disposable inert exact primary event narration'))
            for x in base['source_tasks']:
                k=x['id'];review['source_dispositions'].append(dict(task_id=k,decision='NARRATED' if k in used else 'VISUAL_CARRY_REQUIRED',word_range=used.get(k),shot_id=None if k in used else owner[x['unit']],observed='Disposable source context disposition fixture'))
            m.record('nset',SR.GATE,'PASS',[SR.row(m,*args2,review)],rule_version=SR.RULES,by=f.people['reviewer'])
            report,_=RUN.run(p,out,quiet=True)
            Path('/tmp/native-chapter-reviewed-phase3-'+args[0]+'.json').write_bytes(W.canon(report))
        m=Manifest(out/'manifest.json',project=P['name'],trust=f.trust);states={s['stage']:s for s in report['stages']}
        for i,k,g in [('original-plan','plan-2','plan'),(A.KIND,A.KIND,A.KIND),('reviewed-narration-timing',SR.KIND,'reviewed-timing'),('plan','plan-2','plan'),(CR.SOURCE_REQUIREMENTS,CR.SOURCE_REQUIREMENTS,'source-obligations'),(CR.APPROVED_LEDGER,CR.APPROVED_LEDGER,CR.APPROVED_LEDGER)]:
            self.assertIn(states[i]['state'],('RAN','CURRENT'),states[i]);self.assertFalse(m.d['artifacts'][i]['draft'])
            self.assertEqual(m.verdict(i,g,POLICY['gates'][k][g])['verdict'],'PASS')
        for i in ('reviewed-narration-timing','plan',CR.SOURCE_REQUIREMENTS):self.assertIn(A.KIND,[r['id'] for r in m.d['artifacts'][i]['guard_parents']])
        from studio import native_chapter_coverage as NC
        proof=W.exact_json(m.file(A.KIND).read_bytes(),'actual approved original chapter coverage');retimed=W.exact_json(m.file('plan').read_bytes(),'reviewed retimed chapter plan')
        self.assertEqual(NC.covered_retime(m,proof,retimed),proof['coverage']['downstream'])
        import gateset as GS,registry as REG
        from studio import obligations as O,native_asset_coverage as N
        st=next(s for s in P['stages'] if s['id']==A.KIND);ins=st['inputs'];guards=st.get('guard_inputs',[])
        actual=GS.witness(m)
        def unwitnessed_own(j,*rest):return None if j==A.KIND else actual(j,*rest)
        with patch.object(MF.SG,'TRUST',Path(f.trust)),patch.object(AL,'wav_duration',return_value=duration),patch.object(voice.AL,'wav_duration',return_value=duration),patch.object(SR,'pcm_proof',return_value=pcm):
            actual_rows=GS.witness_rows
            def hidden_own_rows(man,j,*rest):return None if j==A.KIND else actual_rows(man,j,*rest)
            # Exact independent old own witness temporarily absent only in
            # selector, retaining strict normal immutable lineage checks.
            with patch.object(GS,'witness_rows',side_effect=hidden_own_rows):
                pack=O.pack_from_run(m,P,ROOT,direct_inputs=ins,direct_guards=guards,construction=A.KIND)
            self.assertTrue(pack['native_role_selection']['pre_chapter'],pack['native_role_selection'])
            raw=O.findings_from_run(m,POLICY,unwitnessed_own);reg=REG.Registry()
            q=N.project(m,P,ROOT,POLICY,pack,raw,reg,inputs=ins,construction=A.KIND,witness=unwitnessed_own,direct_inputs=ins,direct_guards=guards)
            own=[r for r in q['future_policy_rows'] if r['authority']=='CURRENT_PRIOR_OWN_CHAPTER_CONSTRUCTOR_REPLAY_NOT_LIVE_WITNESS']
            self.assertEqual(len(own),1,q['policy_blockers']);self.assertIn(own[0]['finding'],q['findings'])
            far=set(ins).union(*[m._all_upstream(j) for j in ins]);kw=(m,P,ROOT,POLICY,pack['files'],q['owned'],far,q['chapter_scope'])
            for v in ('FAIL','NEEDS REVIEW'):
                bad=copy.deepcopy(raw);next(f for f in bad if f.get('entity')==A.KIND)['verdict']=v
                self.assertFalse(N.prior_chapter_rows(*kw,bad,reg,unwitnessed_own,A.KIND,ins,guards))
            self.assertFalse(N.prior_chapter_rows(*kw,[*raw,own[0]['finding']],reg,unwitnessed_own,A.KIND,ins,guards))
            self.assertFalse(N.prior_chapter_rows(*kw,raw,reg,actual,A.KIND,ins,guards))
            from studio import native_chapter_final_coverage as FC
            final_pack=O.pack_from_run(m,P,ROOT);fresh=O.findings_from_run(m,POLICY)
            final_projection=N.project(m,P,ROOT,POLICY,final_pack,fresh,reg)
            legacy=O.generate({k:v for k,v in final_projection['pack'].items() if k!='found'},reg);legacy['problems']+=final_projection['pack']['found']
            FC.live(m,P,ROOT,final_projection['pack'],POLICY,fresh,final_projection)
            p2,ans,used=FC.current(m,P,ROOT,final_projection['pack'],legacy,reg,POLICY,fresh,final_projection)
            self.assertTrue(ans);self.assertTrue(used)
            self.assertTrue(any(x['role']=='film' for x in p2['problems']))
            self.assertTrue(all(x in p2['obligations'] for x in legacy['obligations'] if x['rule'] not in FC.RULES))
            self.assertFalse(p2['native_chapter_source_projection']['rendered_visual_verified'])
            self.assertFalse(p2['native_chapter_source_projection']['narration_verified'])
        self.assertTrue(report['release']['blocked']);self.assertFalse(any(a['kind'] in ('motion','rendered','video','film','soundtrack') for a in m.d['artifacts'].values()))
    def test_actual_inert_narrated_chapter(self):
        self.run_chapter(('cedar','Mira','walks',['garden','garden'],['cup','crate']))
    def test_actual_unrelated_inert_narrated_chapter(self):
        self.run_chapter(('elm','Niko','runs',['orchard','orchard'],['basket','lamp']))
if __name__=='__main__':unittest.main(verbosity=2)
