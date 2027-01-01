"""Data-only lossless master command and exact source contract tests.
No FFmpeg calls or new media, no owner/production approval.
"""
import copy,sys,tempfile,unittest
from fractions import Fraction
from pathlib import Path
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R/'film'));import mux_worker as MW

def fixture():
    M=dict(format='motion-3',hz=240,samples_n=21,samples=[dict(i=i) for i in range(21)]);S=dict(format='shots-1',shots=[dict(id='s',i=[0,20])]);I=dict(format=MW.FORMAT,master=MW.MASTER,rate=[24,1],size=[320,180]);Q=dict(format='render-1',size=I['size'],rates={});C=dict(format='bloodshot-render-candidate-1',authority='CANDIDATE_ONLY_NO_ART_OBSERVER_OR_RELEASE',complete_three_rates=True,size=I['size'],rates={});V=dict(format='rendered-2',rates={})
    for fps in (24,48,60):
        r=str(fps);F=[dict(n=n,i=n*(240//fps),shot='s') for n in range(fps//12)];Q['rates'][r]=dict(fps=[fps,1],frames_n=len(F),frames=F);C['rates'][r]=[dict(f,time=[Fraction(f['n'],fps).numerator,Fraction(f['n'],fps).denominator],t_ns=f['n']*10**9//fps,width=320,height=180,path=f'{r}/f{f["n"]}.png',image_sha256='a'*64,decoded_bgr_sha256='b'*64) for f in F];V['rates'][r]=dict(video={'path':'already-reviewed-visual.mov','sha256':'e'*64},frames=[dict(format='parts-2',frame=f['n'],i=f['i'],shot='s',fps=[fps,1],image=dict(path='reviewed-'+str(f['n'])+'.png',sha256='a'*64,width=320,height=180)) for f in F])
    P=dict(format='sound-plan-2',sample_rate=48000,seconds_exact=[1,12],rates=[24,48,60]);D=dict(format='sound-worker-report-1',authority='DRAFT_PROCEDURAL_EFFECTS_NO_MUSIC_NO_SPEECH_GENERATION_NO_RELEASE',status='NEEDS REVIEW',unresolved=[],soundtrack_findings=[dict(verdict='NEEDS REVIEW')],samples_per_channel=4000,sample_rate=48000,channels=2,rates=[24,48,60],plan_sha256=MW.sha(MW.enc(P)),stems={k:dict(path=k+'.wav',sha256='c'*64 if k=='mix' else 'e'*64,pcm_sha256='d'*64 if k=='mix' else 'f'*64) for k in ('effects','voice','mix')},cues=[],voice_slots=[],source_voice=None)
    refs={k:dict(id=k,version=1,fingerprint='a'*64,sha256='c'*64 if k=='mix' else 'b'*64) for k in MW.ROLES};I['roles']=refs
    mr={k:refs[{'report':'sound_report'}.get(k,k)] if {'report':'sound_report'}.get(k,k) in refs else dict(id=k,version=1,fingerprint='a'*64,sha256='e'*64) for k in MW.SM.BASE}
    B=dict(format=MW.SM.FORMAT,version=MW.SM.VERSION,authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',roles=mr,clock=dict(sample_rate=48000,channels=2,samples_per_channel=4000,rates=[24,48,60],seconds_exact=[1,12]),pcm=dict(samples_per_channel=4000,pcm_sha256={k:D['stems'][k]['pcm_sha256'] for k in ('effects','voice','mix')}),source_voice=None,voice_slots=[],cue_scope=[],soundtrack_ref=mr['soundtrack'],soundtrack=dict(format='soundtrack-1',mix=dict(path='mix.wav',sha256='c'*64),files=[dict(rate=r,path='mix.wav',sha256='c'*64) for r in (24,48,60)]))
    return I,M,S,Q,C,V,P,D,B,'c'*64
class Cases(unittest.TestCase):
    def test_controls(self):
        A=list(fixture());rows,n,h=MW.expected_rows(*A);self.assertEqual(len(rows),2);self.assertEqual(n,4000);self.assertEqual(h,'d'*64)
        for fps,N in ((48,4),(60,5)):A[0]['rate']=[fps,1];self.assertEqual(len(MW.expected_rows(*A)[0]),N)
        # Only command generation, with a harmless verified local executable as
        # placeholder; it is never called, and no files/media are created.
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'master.mov';exe=Path('/usr/bin/false');cmd=MW.command(A[0],'/not/rendered/60','/not/rendered/mix.wav',p,exe,MW.sha(exe.read_bytes()));self.assertIn('libx264rgb',cmd);self.assertIn('pcm_s16le',cmd);self.assertNotIn('-shortest',cmd);self.assertNotIn('-r',cmd);self.assertNotIn('-ar',cmd);self.assertNotIn('-ac',cmd);self.assertFalse(p.exists())
    def test_native_scope_preserves_exact_candidate_location(self):
        A=list(fixture());C,V=A[4:6]
        root=Path('/tmp/studio-root').resolve();candidate=root/'candidate'/'candidate.json';observed=root/'observations'/'observed.json'
        self.assertEqual(MW.observation_base(root,candidate,observed,C,V),observed.parent)
        from render.native_render_assets import SCOPE
        V['path_scope']=SCOPE
        for r,rows in V['rates'].items():
            for n,f in enumerate(rows['frames']):f['image']['path']=f'candidate/{r}/f{n}.png'
        self.assertEqual(MW.observation_base(root,candidate,observed,C,V),root)
        for r in ('24','48','60'):
            old=V['rates'][r]['frames'][0]['image']['path']
            for wrong in (f'other/{r}/f0.png',f'candidate/{r}/f1.png','../escape.png'):
                V['rates'][r]['frames'][0]['image']['path']=wrong
                self.assertRaises(MW.Refused,MW.observation_base,root,candidate,observed,C,V)
            V['rates'][r]['frames'][0]['image']['path']=old
        self.assertRaises(MW.Refused,MW.observation_base,root,Path('/tmp/foreign/candidate.json'),observed,C,V)
        for bad in ('legacy-copy',None):
            V['path_scope']=bad;self.assertRaises(MW.Refused,MW.observation_base,root,candidate,observed,C,V)
    def test_faults(self):
        changes=[lambda A:A[0].update(rate=[25,1]),lambda A:A[2]['shots'][0].update(i=[1,20]),lambda A:A[4]['rates']['24'][1].update(t_ns=0),lambda A:A[5]['rates']['24']['frames'][0]['image'].update(sha256='0'*64),lambda A:A[5]['rates']['24'].pop('video'),lambda A:A[7]['unresolved'].append({'id':'missing footstep'}),lambda A:A[7].update(samples_per_channel=3999),lambda A:A[7]['stems']['mix'].update(sha256='f'*64),lambda A:A[4].update(complete_three_rates=False),lambda A:A[6].update(sample_rate=44100)]
        for change in changes:
            A=list(fixture());change(A);self.assertRaises(MW.Refused,MW.expected_rows,*A)
    def test_sound_master_faults(self):
        for mutate in [lambda A:A[0].update(format='final-mux-intent-1'),lambda A:A[0]['roles'].pop('sound_master'),lambda A:A[8].update(version='sound-master-1'),lambda A:A[8].update(authority='fake')]:
            A=list(fixture());mutate(A);self.assertRaises(MW.Refused,MW.expected_rows,*A)
        for mutate in [lambda B:B['roles'].update(report=dict(B['roles']['report'],id='foreign-report')),lambda B:B['roles'].update(mix=dict(B['roles']['mix'],sha256='0'*64)),lambda B:B['clock'].update(samples_per_channel=3999),lambda B:B['pcm']['pcm_sha256'].update(mix='0'*64),lambda B:B.update(source_voice={'set':'other'}),lambda B:B['soundtrack']['files'].pop(),lambda B:B['cue_scope'].append({'id':'phantom'}),lambda B:B['roles'].pop('effects')]:
            A=list(fixture());A[8]=copy.deepcopy(A[8]);mutate(A[8]);self.assertRaises(MW.Refused,MW.expected_rows,*A)
    def test_metadata_intent(self):
        I,M,S,Q,C,V,P,D,B,_=fixture();roles=dict(motion=M,shots=S,render_request=Q,render_candidate=C,rendered=V,sound_plan=P,sound_report=D,sound_master=B,mix={'fixture':'metadata only, no PCM'})
        with tempfile.TemporaryDirectory() as d:
            b=Path(d);snap={};ids={}
            def put(r,x):
                p=b/(r+'.json');p.write_bytes(MW.enc(x));ids[r]=r;snap[r]=dict(kind=MW.ROLES[r],path=str(p),sha256=MW.sha(p.read_bytes()),version=1,fingerprint='f'*64)
            for r,x in roles.items():
                if r not in ('sound_report','sound_master'):put(r,x)
            mix_sha=snap['mix']['sha256'];D['stems']['mix']['sha256']=mix_sha;put('sound_report',D)
            for k,r in [('motion','motion'),('shots','shots'),('sound_plan','sound_plan'),('report','sound_report'),('mix','mix')]:B['roles'][k]=dict(id=r,version=1,fingerprint='f'*64,sha256=snap[r]['sha256'])
            B['soundtrack']['mix']['sha256']=mix_sha
            for z in B['soundtrack']['files']:z['sha256']=mix_sha
            put('sound_master',B)
            a=MW.intent_from_snapshot(snap,ids,24);self.assertEqual(a['rate'],[24,1]);self.assertEqual(set(a['roles']),set(MW.ROLES));self.assertEqual(a['master'],MW.MASTER);foreign=copy.deepcopy(B);foreign['roles']['mix']['sha256']='0'*64;put('sound_master',foreign);self.assertRaises(MW.Refused,MW.intent_from_snapshot,snap,ids,24);put('sound_master',B);(b/'motion.json').write_text('{}');self.assertRaises(MW.Refused,MW.intent_from_snapshot,snap,ids,24)
    def test_live_listening_no_waiver(self):
        """Actual shipped GS shaping and Manifest resolution, using only
        mock readback metadata and disposable test keys. No PCM/media created."""
        from unittest.mock import patch
        import gateset as GS,policy as PL,keys
        from manifest import Manifest
        policy=copy.deepcopy(PL.POLICY);policy['gates']['sound-master']={'sound-master':MW.SM.RULES};policy['gates']['sound-worker-report']={'listening':MW.SM.LISTEN_RULES}
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp).resolve();project=base/'project';project.mkdir();trust,people=keys.make(base/'keys-only',{'owner-test':'owner','reviewer-test':'reviewer'});m=Manifest(project/'manifest.json',project='mock PCM scope metadata only',trust=trust)
            report=project/'report.json';report.write_text('{}');m.register('report','sound-worker-report',report.name);m.source('synthetic metadata',True,by=people['owner-test'],note='test fixture only')
            D=dict(format=MW.SM.FORMAT,version=MW.SM.VERSION,roles={'report':MW.SM.pin('report',m.d['artifacts']['report'])},clock=dict(samples_per_channel=48000),pcm=dict(pcm_sha256={'mix':'a'*64,'voice':'b'*64,'effects':'c'*64}),cue_scope=[dict(id='step')],voice_slots=[])
            master=project/'master.json';master.write_bytes(MW.enc(D));m.register('master','sound-master',master.name,parents=['report'])
            def run(i):return GS.run_gates(m,i,policy,GS.Ctx(project,{},m.file(i),m=m,id=i))
            with patch.object(PL,'POLICY',policy),patch.object(MW.SM,'_listening_ids',return_value=({'report':'report'},{})),patch.object(MW.SM,'from_snapshot',return_value=D) as mock_pcm:
                self.assertEqual(run('report')['listening'],'NEEDS REVIEW');old=m.verdict('report','listening',MW.SM.LISTEN_RULES);f=old['evidence'][1];self.assertEqual(f['sample_scope'],[0,48000]);self.assertEqual(f['units'],[[0,47999]]);self.assertEqual(f['missing_units'],[]);self.assertEqual(f['evidence']['kind'],'proxy');self.assertFalse(f.get('legacy'));self.assertEqual(f['entity'],'report');ar=m.d['artifacts']['report'];self.assertEqual(GS.witness_rows(m,'report',ar['version'],ar['fp'],'listening',MW.SM.LISTEN_RULES),old['evidence'])
                self.assertRaises(MW.Refused,MW.live_master,m,policy,'master','report')
                m.resolve('report','listening',f['finding'],people['reviewer-test'],'mock fixture scope only','mock data-only exact sample and cue scope',rule_version=MW.SM.LISTEN_RULES)
                # The inert PCM adapter still must return the exact report
                # identity. Empty/foreign role maps are not valid even if
                # independent listening results and mocked PCM match.
                for claimed in ({},{'report':'foreign'}):
                    with patch.object(MW.SM,'_listening_ids',return_value=(claimed,{})):
                        fault=MW.SM.master_findings(m,policy,'master')[0]
                        self.assertEqual(fault['verdict'],'FAIL')
                        self.assertIn('exact independently rederived source report roles',fault['observed'])
                self.assertEqual(run('master')['sound-master'],'PASS',m.verdict('master','sound-master',MW.SM.RULES));a,F=MW.live_master(m,policy,'master','report');self.assertEqual(a,m.verdict('master','sound-master',MW.SM.RULES)['evidence']);self.assertEqual(F,old['evidence']);self.assertEqual(F[1]['units'],[[0,47999]]);am=m.d['artifacts']['master'];self.assertEqual(GS.witness_rows(m,'master',am['version'],am['fp'],'sound-master',MW.SM.RULES),a)
                # Scoped reviewer approval cannot survive changed readback.
                changed=copy.deepcopy(D);changed['pcm']['pcm_sha256']['mix']='f'*64;mock_pcm.return_value=changed;self.assertRaises(MW.Refused,MW.live_master,m,policy,'master','report');mock_pcm.return_value=D
                shifted=copy.deepcopy(D);shifted['clock']['samples_per_channel']=47999;mock_pcm.side_effect=lambda snap,ids: shifted if not snap else D
                with self.assertRaises(MW.Refused) as err:MW.live_master(m,policy,'master','report')
                self.assertIn('listening',str(err.exception));mock_pcm.side_effect=None
                # A fabricated whole machine PASS drops the mandatory review.
                m.record('report','listening','PASS',[old['evidence'][0]],rule_version=MW.SM.LISTEN_RULES,tool=old['tool']);self.assertRaises(MW.Refused,MW.live_master,m,policy,'master','report')
                # A missing scope cannot be settled by a generic signature.
                invalid=copy.deepcopy(f);invalid['units']=[];invalid['missing_units']=['scope'];m.record('report','listening','NEEDS REVIEW',[old['evidence'][0],invalid],rule_version=MW.SM.LISTEN_RULES,tool=old['tool']);g=m.findings('report','listening',rule_version=MW.SM.LISTEN_RULES)[0];self.assertRaises(ValueError,m.resolve,'report','listening',g['finding'],people['reviewer-test'],'mock','mock scope missing',MW.SM.LISTEN_RULES)
                self.assertRaises(MW.Refused,MW.live_master,m,policy,'master','report')
    def test_live_guard_only_change_and_revert(self):
        from unittest.mock import patch
        import gateset as GS,policy as PL,keys
        from manifest import Manifest
        policy=copy.deepcopy(PL.POLICY);policy['gates']['sound-master']={'sound-master':MW.SM.RULES};policy['gates']['sound-worker-report']={'listening':MW.SM.LISTEN_RULES}
        with tempfile.TemporaryDirectory() as t:
            b=Path(t).resolve();d=b/'p';d.mkdir();trust,people=keys.make(b/'keys',{'owner':'owner','reviewer':'reviewer'});m=Manifest(d/'manifest.json',project='guard metadata fixture',trust=trust)
            def put(i,kind,value,parents=(),guards=()):
                p=d/(i+'.json');p.write_bytes(MW.enc(value));return m.register(i,kind,p.name,parents=parents,guard_parents=guards)
            put('original','data',{'text':'source metadata'})
            put('omitted','data',{'guard':'original'},['original'])
            put('report','sound-worker-report',{},['original'],['omitted'])
            D=dict(format=MW.SM.FORMAT,version=MW.SM.VERSION,roles={'report':MW.SM.pin('report',m.d['artifacts']['report'])},clock=dict(samples_per_channel=48000),pcm=dict(pcm_sha256={'mix':'a'*64,'voice':'b'*64,'effects':'c'*64}),cue_scope=[dict(id='step')],voice_slots=[])
            put('master','sound-master',D,['report']);m.source('synthetic exact source',True,by=people['owner'])
            def run(i):return GS.run_gates(m,i,policy,GS.Ctx(d,{},m.file(i),m=m,id=i))
            with patch.object(PL,'POLICY',policy),patch.object(MW.SM,'_listening_ids',return_value=({'report':'report'},{})),patch.object(MW.SM,'from_snapshot',return_value=D):
                self.assertEqual(run('report')['listening'],'NEEDS REVIEW');f=m.findings('report','listening',rule_version=MW.SM.LISTEN_RULES)[0]
                m.resolve('report','listening',f['finding'],people['reviewer'],'mock scope only','mock registered exact cue scope',rule_version=MW.SM.LISTEN_RULES)
                self.assertEqual(run('master')['sound-master'],'PASS',m.verdict('master','sound-master',MW.SM.RULES));MW.live_master(m,policy,'master','report')
                put('omitted','data',{'guard':'changed'},['original']);put('omitted','data',{'guard':'original'},['original'])
                self.assertTrue(m.source_ok()) # derived sibling, not a new source root
                self.assertEqual(m.d['artifacts']['omitted']['version'],3)
                self.assertRaises(MW.Refused,MW.live_master,m,policy,'master','report')
                self.assertEqual(MW.SM.master_findings(m,policy,'master')[0]['verdict'],'FAIL')
                # A guard-only report cannot substitute for selected direct role.
                put('report','sound-worker-report',{},['original'],['omitted'])
                put('master','sound-master',D,['original'],['report'])
                self.assertTrue(m.source_ok())
                f=MW.SM.master_findings(m,policy,'master')[0]
                self.assertEqual(f['verdict'],'FAIL');self.assertIn('missing exact direct registered roles',f['observed'])
    def test_no_source_approval(self):
        class M:
            def source_ok(self):return False
        self.assertRaises(MW.Refused,MW.preflight,M(),{},'intent')
if __name__=='__main__':unittest.main(verbosity=2)
