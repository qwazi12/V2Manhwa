"""Actual reviewed narration metadata constructors and coverage bootstrap.
PCM primitive explicitly mocked on inert marker bytes; no audio/WAV creation,
decode, listening, real source approval or release. All keys disposable.
"""
import copy,sys,unittest,json
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from regress import layout_input_claims as F
from studio import obligations as O,native_asset_coverage as N,native_narration_coverage as NC,native_role_selection as NRS,policy as PL,lineage as L,run as RUN
from narration import source_review as SR,reviewed_coordinator as C,align as AL
from motion import worker as W
from plan import schema as X
import registry as REG,gateset as GS,manifest as MF
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.reg=REG.Registry()
    def immutable(self,f,i,raw=None):
        m=f.m;st=next(s for s in f.p['stages'] if any(o['id']==i for o in s.get('makes',[])));o=st['makes'][0];mode=st['run'][2];key=W.sha((i+'-fixture').encode())[:16];rid='inert-metadata';generation=m.root/'.store'/st['id']/(key+'-'+rid+'-1');dst=generation/o['path'];dst.parent.mkdir(parents=True)
        dst.write_bytes(m.file(i).read_bytes() if raw is None else raw)
        receipt=L.write_receipt(m,st,key,rid,1,st['inputs'],generation,['in-process',st['run'][1],mode],'inert fixture',execution=RUN.coordinator_execution(mode));RUN.seal(generation)
        m.register(i,o['kind'],str(dst.relative_to(m.root)),parents=st['inputs'],draft=False,note=f'stage {st["id"]}; receipt {receipt}; key {key}')
        self.assertTrue(L.proven(m,i,st),L.broken(m,i,st));self.addCleanup(lambda:[d.chmod(0o755) for d in [generation,*generation.rglob('*')] if d.is_dir()]);return i
    def given(self,f,kind,name,raw):
        p=f.home/(name+'.bin' if kind=='narration-source-audio' else name+'.json');p.write_bytes(raw);i=kind+':'+p.stem;f.m.register(i,kind,str(p),draft=False)
        f.p['stages'].append(dict(id=name,department='sound',kind=kind,files=[str(p)],assets={str(p):dict(sha256=W.sha(raw),**{'is':'disposable inert original metadata fixture (not audio)'})}));f.owner[i]=name;return i
    def scope(self,f,S,P):
        text=' '.join(u['text'] for u in S['units']);tokens=AL.lexical(text);b=dict(text=text.encode(),audio=b'INERT-ORIGINAL-PCM-NOT-AUDIO')
        rows=[];gaps=[];ranges={};cursor=0;start=Fraction(1,4);shots=[]
        for j,u in enumerate(S['units']):
            n=len(AL.lexical(u['text']));lo=cursor;hi=cursor+n;ranges[u['id']]=[lo,hi]
            if j==0:gaps.append(dict(id='gap:0',time=AL.span(Fraction(0),start),kind='hold',intent='Maintain visual continuity',source_ids=[u['id']]))
            else:
                end=rows[-1]['time'][1];gaps.append(dict(id='gap:'+str(lo),time=AL.span(Fraction(*end),start),kind='hold',intent='Maintain visual continuity',source_ids=[S['units'][j-1]['id'],u['id']]))
            for k in range(lo,hi):
                a,z,w=tokens[k];t=start+Fraction(k-lo,3);rows.append(dict(i=k,chars=[a,z],text=w,time=AL.span(t,t+Fraction(1,3))))
            end=Fraction(*rows[-1]['time'][1]);start=end+1;cursor=hi
            bid=P['beats'][j]['id'];shots.append(dict(id=bid,source_ids=[u['id']],word_range=[lo,hi],shots=[dict(id='take-'+str(j+1),source_ids=[u['id']],word_range=[lo,hi],fixed_silence=None)]))
        duration=int(start)+1;gaps.append(dict(id='gap:'+str(len(tokens)),time=AL.span(end,Fraction(duration)),kind='hold',intent='Maintain visual continuity',source_ids=[S['units'][-1]['id']]))
        b['words']=W.canon(dict(format='narration-words-1',version=1,text_sha256=W.sha(b['text']),audio_sha256=W.sha(b['audio']),audio_duration=duration,words=rows))
        b['scope']=W.canon(dict(format='narration-source-scope-1',version=1,source_ids=list(ranges)))
        b['plan']=W.canon(dict(format='narration-semantic-plan-1',version=1,**{k+'_sha256':W.sha(b[k]) for k in ('text','audio','words','scope')},beats=shots,silences=gaps))
        ids={}
        for k,v in b.items():
            if k=='audio':i=self.given(f,'narration-source-audio','narration-audio',v)
            else:i=f.source('narration-'+k,v);f.raw_stage('narration-'+k,[i])
            ids[k]=i
        self.given(f,'audio-intent','voice-intent',W.canon(dict(format='audio-intent-1',narration='spoken',reason='disposable original source narration metadata',effects=True,source_speech='narrator_only')))
        f.grant();return b,ids,duration,text,tokens,ranges
    def declare(self,f,mode,id,inputs):
        kind,path=C.MODES[mode];f.p['stages'].append(dict(id=id,department='planning' if mode!='narration-set' else 'sound',needs=list(dict.fromkeys(f.owner[j] for j in inputs)),inputs=list(inputs),run=['{py}',C.COMMAND,mode],makes=[dict(id=id,kind=kind,path=path)]));f.owner[id]=id
    def test_two_inert_source_contexts_exact_constructor_hold_and_projection(self):
        for prop in (False,True):
            with self.subTest(prop=prop):
                ff=F.Tests();self.addCleanup(ff.doCleanups);f,S,P,*_=ff.setup_case(prop);m=f.m
                b,ids,duration,text,tokens,ranges=self.scope(f,S,P);self.immutable(f,'plan');f.witness('plan')
                inputs=list(ids.values());self.declare(f,'narration-set','nset',inputs)
                nine=['nset','plan','story-source','story-reading',*inputs];self.declare(f,'reviewed-narration-timing','timing',nine)
                final=[r['id'] for r in m.d['artifacts']['plan']['parents'] if m.d['artifacts'][r['id']]['kind']!='code']+['timing'];self.declare(f,'reviewed-narration-plan','retimed-plan',final);f.p['render_mode']='bloodshot'
                with patch.object(MF.SG,'TRUST',Path(f.trust)),patch.object(AL,'wav_duration',return_value=Fraction(duration)),patch.object(SR,'pcm_proof',return_value=dict(raw_sha256=W.sha(b['audio']),pcm_sha256='9'*64,channels=1,rate=48000,width=2,samples_per_channel=duration*48000,duration=[duration,1])):
                    # Both actual source-audio and narration alignment gates see
                    # inert bytes, with only the PCM primitive mocked.
                    from gates import voice
                    f.witness(ids['audio']);f.witness('audio-intent:voice-intent')
                    issues,_=O.run_problems(m,f.p,ROOT,PL.POLICY,inputs=inputs,direct_inputs=inputs,registry=self.reg,construction='narration-set');self.assertFalse(issues,issues)
                    with patch.object(voice.AL,'wav_duration',return_value=Fraction(duration)):
                        raw=C.document(m,'narration-set',inputs);self.immutable(f,'nset',W.canon(raw)+b'\n')
                        # Missing current signed reviewer must never bootstrap.
                        q=NRS.select(m,f.p,O.files_now(m),inputs=nine,construction='reviewed-narration-timing');self.assertIsNone(q['pre_retime'])
                        args=('nset','plan','story-source','story-reading');base,al,_,_,_,*_=SR.scope(m,*args)
                        review=dict(word_observations=[dict(scope=x,decision='WORDS_AND_TIME_CONFIRMED',observed='Disposable inert metadata word observation') for x in base['words']],gap_observations=[dict(scope=x,decision='NO_UNTRANSCRIBED_SPEECH',observed='Disposable inert metadata gap observation') for x in base['gaps']],claims=[],source_dispositions=[])
                        for unit,(lo,hi) in ranges.items():
                            task=[x['id'] for x in base['source_tasks'] if x['unit']==unit];review['claims'].append(dict(word_range=[lo,hi],text=text[tokens[lo][0]:tokens[hi-1][1]],decision='SUPPORTED_ASSERTION',task_ids=task,observed='Disposable inert metadata source review'))
                        review['source_dispositions']=[dict(task_id=x['id'],decision='NARRATED',word_range=ranges[x['unit']],shot_id=None,observed='Disposable inert metadata source disposition') for x in base['source_tasks']]
                        signed=SR.row(m,*args,review)
                        old=copy.deepcopy(signed);old['witness']['scope']['format']='narration-source-witness-1';m.record('nset',SR.GATE,'PASS',[old],rule_version='narration-source-witness-1',by=f.people['reader']);self.assertIsNone(SR.verify(m,'nset'))
                        oldscope=NRS.select(m,f.p,O.files_now(m),inputs=nine,construction='reviewed-narration-timing');self.assertIsNone(oldscope['pre_retime'])
                        m.record('nset',SR.GATE,'PASS',[signed],rule_version=SR.RULES,by=f.people['reader']);g=GS.run_gates(m,'nset',PL.POLICY,f.ctx('nset'));self.assertEqual(g.get('narration'),'PASS',g);self.assertFalse(m.own('nset',PL.POLICY))
                        q=NRS.select(m,f.p,O.files_now(m),inputs=nine,construction='reviewed-narration-timing');self.assertEqual(q.get('pre_retime',{}).get('original_plan'),'plan',q)
                        pack=O.pack_from_run(m,f.p,ROOT,direct_inputs=nine,construction='reviewed-narration-timing');p=N.project(m,f.p,ROOT,PL.POLICY,pack,O.findings_from_run(m,PL.POLICY),self.reg,inputs=nine,construction='reviewed-narration-timing')
                        self.assertEqual(p['pre_art_plan'],'plan',p['policy_blockers']);self.assertFalse(p['policy_blockers'],p['policy_blockers']);self.assertIn('nset',p['owned']);self.assertIn(ids['audio'],p['owned']);self.assertNotIn(dict(id='nset'),p['pack']['assets']);self.assertNotIn(dict(id=ids['audio']),p['pack']['assets']);self.assertTrue(any(x.get('rule')=='NRW-01' and x.get('gate')=='narration-witness' for x in p['policy_rows']),[x for x in p['findings'] if x.get('rule')=='NRW-01'])
                        # No foreign input, stale raw source declaration, or
                        # repeated/unwitnessed human envelope may qualify.
                        forged=copy.deepcopy(p['pack']);forged['native_role_selection']['pre_retime']['inputs'].pop()
                        self.assertIsNone(NC.pre_art_scope(m,f.p,PL.POLICY,forged,p['owned'],set(nine),'reviewed-narration-timing',nine,GS.witness(m)))
                        foreign=copy.deepcopy(f.p);rawstage=next(s for s in foreign['stages'] if s.get('kind')=='narration-source-audio');rawstage['assets'][rawstage['files'][0]]['sha256']='0'*64
                        with self.assertRaises(ValueError):NC.declared_given(m,foreign,ROOT,O.files_now(m),PL.POLICY,ids['audio'])
                        with patch.object(GS,'witness_rows',return_value=[]):
                            self.assertFalse(NC.human_envelope(m,O.files_now(m),PL.POLICY,p['owned'],dict(signed,gate='narration-witness',not_run=''),GS.witness(m),ROOT))
                        findings=O.findings_from_run(m,PL.POLICY);rw=next(x for x in findings if x.get('rule')=='NRW-01')
                        dup=N.project(m,f.p,ROOT,PL.POLICY,pack,[*findings,copy.deepcopy(rw)],self.reg,inputs=nine,construction='reviewed-narration-timing')
                        self.assertEqual(sum(x.get('rule')=='NRW-01' for x in dup['findings']),2)
                        issues,res=O.run_problems(m,f.p,ROOT,PL.POLICY,inputs=nine,direct_inputs=nine,registry=self.reg,construction='reviewed-narration-timing')
                        self.assertFalse(issues,issues)
                        out=C.document(m,'reviewed-narration-timing',nine);self.immutable(f,'timing',W.canon(out)+b'\n');f.witness('timing')
                        issues,res=O.run_problems(m,f.p,ROOT,PL.POLICY,inputs=final,direct_inputs=final,registry=self.reg,construction='reviewed-narration-plan');self.assertFalse(issues,issues)
                        final_doc=C.document(m,'reviewed-narration-plan',final);self.assertEqual(final_doc,out['plan']);self.immutable(f,'retimed-plan',X.canon(final_doc).encode());f.witness('retimed-plan')
                        allscope=O.run_problems(m,f.p,ROOT,PL.POLICY,registry=self.reg)[0];self.assertTrue(allscope,'metadata fixture must never settle whole-film obligations')
                        bad=copy.deepcopy(p['pack']);bad['native_role_selection']['pre_retime']['inputs'].pop();self.assertIsNone(NC.pre_art_scope(m,f.p,PL.POLICY,bad,p['owned'],set(nine),'reviewed-narration-timing',nine,GS.witness(m)))
                        # A separately enrolled reviewer key does not make a
                        # normalized owner-principal alias independent.
                        from keys import make
                        alias='o-w.n_er';at,people=make(f.home.parent/'alias-keys',{alias:'reviewer'})
                        allowed=m.trust/'allowed_signers';allowed.write_text(allowed.read_text()+(at/'allowed_signers').read_text())
                        roles=m.trust/'roles.json';rr=json.loads(roles.read_text());rr.update(json.loads((at/'roles.json').read_text()));roles.write_text(json.dumps(rr))
                        self.assertNotEqual(people[alias].id,f.people['owner'].id);self.assertTrue(m.source_ok())
                        m.record('nset',SR.GATE,'PASS',[signed],rule_version=SR.RULES,by=people[alias])
                        self.assertIsNone(m._signed(m.verdict('nset',SR.GATE,SR.RULES),'reviewer',action='verdict',i='nset',gate=SR.GATE,rule_version=SR.RULES,finding='',decision='PASS',evidence=[signed]) or None)
                        self.assertFalse(NC.human_envelope(m,O.files_now(m),PL.POLICY,p['owned'],dict(signed,gate='narration-witness',not_run=''),GS.witness(m),ROOT))
                        with self.assertRaisesRegex(ValueError,'source owner principal alias'):SR.verify(m,'nset')
                        m.record('nset',SR.GATE,'PASS',[signed],rule_version=SR.RULES,by=f.people['owner'])
                        self.assertFalse(NC.human_envelope(m,O.files_now(m),PL.POLICY,p['owned'],dict(signed,gate='narration-witness',not_run=''),GS.witness(m),ROOT))
                        badsigned=copy.deepcopy(signed);badsigned['witness']['scope']['inputs']['audio']['sha256']='f'*64;m.record('nset',SR.GATE,'PASS',[badsigned],rule_version=SR.RULES,by=f.people['reader'])
                        self.assertFalse(NC.human_envelope(m,O.files_now(m),PL.POLICY,p['owned'],dict(badsigned,gate='narration-witness',not_run=''),GS.witness(m),ROOT))
                        m.source('revoked inert fixture',False);self.assertFalse(NC.human_envelope(m,O.files_now(m),PL.POLICY,p['owned'],dict(signed,gate='narration-witness',not_run=''),GS.witness(m),ROOT))
if __name__=='__main__':unittest.main(verbosity=2)
