"""Data-only metadata and mock sound boundary tests. No WAV/audio/codec,
sound synthesis, provider or process invocation (except disposable test keys).
"""
import copy,os,sys,tempfile,unittest,time,subprocess,json
from contextlib import nullcontext
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'regress'),str(R/'studio'),str(R)]
from finish import sound_coordinator as C
from manifest import Manifest
import keys
from world import wind_adapter as W
class Fixture:
    def __init__(self,b):
        self.base=b;self.out=b/'out';self.out.mkdir();trust,people=keys.make(b/'test-keys',{'owner-test':'owner'});self.m=Manifest(self.out/'manifest.json',project='sound metadata fixture',trust=trust)
        # Previously this fixture supplied an anonymous native motion with
        # no source or reader. The current production boundary rejects that.
        # Use the original native guard-walk source, preserving independent
        # exact selected/guard checks (test-only signing as before).
        from f6_motion import fixture,numeric_skeleton,S as Solver
        from plan import story
        from finish import sound_editorial as E
        P0,_,stage=fixture(0);path=numeric_skeleton(b,'tall')
        M,why=Solver.solve(stage,{'tall':path});assert M is not None,why
        A=dict(format='audio-intent-1',narration='wordless',effects=True,reason='original numeric fixture')
        S=E.SH.derive(P0,stage,M,A)
        wind=dict(format='wind-1',spans=[dict(id='calm',i=[0,M['samples_n']-1],speed=0.,direction=[1,0,0])])
        def put(i,k,o,parents=(),guards=(),raw=None):
            f=self.out/(i+'.json');f.write_bytes(C.SW.enc(o) if raw is None else raw);return self.m.register(i,k,f.name,parents=parents,guard_parents=guards)
        self.put=put
        put('source','story-source',P0['source']);put('reading','story-reading',story.OfflineReader().read(P0['source']),['source']);put('plan','plan-2',P0,['source','reading']);put('stage','stage',stage,['plan'])
        sk=put('skeleton','skeleton',None,raw=Path(path).read_bytes());mm=put('motion','motion',M,['stage','skeleton']);put('audio-intent','audio-intent',A);put('shots','shot-plan',S,['plan','stage','motion','audio-intent'])
        w=put('wind-source','wind-source',wind,['motion']);source=dict(id='wind-source',version=str(w['version']),commit='a'*40,sha256=w['sha256'])
        C0=dict(format=W.CONTRACT,source=source,motion_sha256=W.digest(M),units='m/s',basis='rh-yup-m',hz=M['hz'],samples_n=M['samples_n'],span_convention='inclusive-native-partition',between_samples='linear-native-explicit',events=[],gusts=[],ramps=[])
        put('wind-contract','wind-contract',C0,['wind-source','motion']);pin=dict(format='wind-adapter-pin-1',pin=dict(source=source,contract_sha256=W.digest(C0)));put('wind-pin','wind-pin',pin,['wind-contract','wind-source','motion'])
        field=W.adapt(M,C.SW.enc(wind),pin['pin'],C0);put('wind-field','wind-field',field,['wind-source','wind-contract','wind-pin','motion'])
        inputs=['motion','shots','wind-source','wind-contract','wind-pin','wind-field','skeleton']
        P=C.SW.SP.build(M,S,dict(raw=C.SW.enc(wind),pin=pin['pin'],contract=C0),{P0['characters'][0]['id']:json.loads(Path(path).read_bytes())},mm['sha256'])
        self.P=P;self.M=M
        self.noncode=[*inputs,'sound-plan','audio-intent','source','reading','plan','stage'];self.code=[]
        for p in (C.COMMAND,'finish/sound_worker.py','finish/sound_master.py','finish/narrator_inputs.py','gates/soundtrack.py','finish/procedural_sound_source.py','finish/sound_editorial.py'):
            i='src:'+p;self.m.register(i,'code',str((R/p).resolve()));self.code.append(i)
        put('sound-plan','sound-plan',P,[*inputs,self.code[1]])
        put('guard','data',{'fixture':'original guard'},['motion']);self.guards=['guard'];self.sel=self.noncode+self.code
        self.m.source('fixture only independent source scope',True,by=people['owner-test'])
        self.worker_decl=[dict(id='out-'+Path(p).stem,kind=k,path=p) for p,k in C.STEMS.items()]
        self.master_decl=dict(id='sound-master-output',kind='sound-master',path=C.MASTER)
        def stage(mode,decl,ins):return dict(id=mode,run=['{py}',C.COMMAND,mode],inputs=ins,makes=decl,cwd='.')
        self.project=dict(name=self.m.project,stages=[stage('sound-stems',self.worker_decl,self.noncode),stage('sound-master',[self.master_decl],['motion','shots','sound-plan','audio-intent','report','soundtrack','effects','voice','mix'])])
    def attempt(self,name):
        p=self.out/'.staging'/('synthetic-'+str(os.getpid()))/(name+'-1');p.mkdir(parents=True);return p
    def master_mock(self):
        # Mock existing *approved* media identities; no actual WAV file even
        # an inert fake is written. Pure metadata descriptor callback only.
        rec={i:(self.m.file(i),a) for i,a in self.m.d['artifacts'].items()}
        parents=[dict(id=i,version=rec[i][1]['version'],fp=rec[i][1]['fp'],sha256=rec[i][1]['sha256']) for i in self.sel]
        guard=[dict(id='guard',version=rec['guard'][1]['version'],fp=rec['guard'][1]['fp'],sha256=rec['guard'][1]['sha256'])]
        base=self.out/'not-real-archive'
        for i,k,name in [('report','sound-worker-report','sound-worker-report.json'),('soundtrack','soundtrack','soundtrack.json'),('effects','sound-worker-pcm','effects.wav'),('voice','sound-worker-pcm','voice.wav'),('mix','sound-worker-pcm','mix.wav')]:
            rec[i]=(base/name,dict(id=i,kind=k,version=1,fp='a'*64,sha256='b'*64,parents=parents,guard_parents=guard))
        ids={**{r:i for r,i in [('motion','motion'),('shots','shots'),('sound_plan','sound-plan'),('audio_intent','audio-intent'),('report','report'),('soundtrack','soundtrack'),('effects','effects'),('voice','voice'),('mix','mix')]}}
        d=dict(format=C.SM.FORMAT,version=C.SM.VERSION,authority='EXACT_EXISTING_SOUND_MASTER_INPUT_ONLY_NO_FILM_OR_RELEASE',roles={k:C.SM.pin(i,rec[i][1]) for k,i in ids.items()},clock=dict(samples_per_channel=C.SM.at(C.SM.MotionClock.from_motion(self.M).duration)))
        sel=list(ids.values())+self.code
        return rec,ids,d,sel
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.x=Fixture(Path(self.tmp.name).resolve())
    def test_stems_hold_before_access_and_master_preview(self):
        x=self.x
        with patch.object(C,'prepare') as p,patch.object(C.SW,'write') as w:
            for flag in (False,None,1,'yes'):
                with self.assertRaises(C.Refused):C.run_stems(x.m,R,x.project,x.sel,approved_media=flag)
            p.assert_not_called();w.assert_not_called()
        self.assertFalse(C.run_master(x.m,R,x.project,[])['release'])
    def test_true_boolean_cannot_enter_actual_stems_or_direct_write(self):
        x=self.x
        with patch.object(C,'prepare') as p,patch.object(C.CW,'attempt_folder') as folder,patch.object(C.SW,'from_inputs') as compute:
            with self.assertRaisesRegex(ValueError,'independently authorized current stage'):C.run_stems(None,None,None,[],approved_media=True)
            with self.assertRaisesRegex(ValueError,'independently authorized current stage'):C.SW.write(None,None)
            p.assert_not_called();folder.assert_not_called();compute.assert_not_called()
    def test_actual_selected_native_sound_metadata(self):
        x=self.x
        with patch.object(C.PC,'approved'):
            live,ctx,rec,ids,P,M,L,s=C.prepare(x.m,R,x.project,x.sel,x.guards,x.worker_decl,'sound-stems')
        self.assertEqual(set(ids),set(C.BASE));self.assertEqual(P,x.P);self.assertEqual(M,x.M);self.assertEqual(len(L),5)
    def test_unapproved_source_plan_and_no_tools_refuse_before_synthesis(self):
        x=self.x;p=x.attempt('stems')
        with patch.object(C.SW,'write') as w:
            with self.assertRaises(ValueError):C.run_stems(x.m,R,x.project,x.sel,x.guards,p,declared=x.worker_decl,approved_media=True,tools=None)
            w.assert_not_called()
        with patch.object(C.PC,'approved'),patch.object(C.SW,'write') as w:
            with self.assertRaises(ValueError):C.run_stems(x.m,R,x.project,x.sel,x.guards,p,declared=x.worker_decl,approved_media=True,tools=None)
            w.assert_not_called()
        self.assertFalse(list(p.iterdir()))
    def test_guard_only_wind_or_missing_exact_decoder_refused(self):
        x=self.x;p=x.attempt('wrong')
        with patch.object(C.PC,'approved') as a:
            with self.assertRaises(C.Refused):C.prepare(x.m,R,x.project,[i for i in x.sel if i!='wind-field'],[*x.guards,'wind-field'],x.worker_decl,'sound-stems')
            with self.assertRaises(C.Refused):C.prepare(x.m,R,x.project,[i for i in x.sel if i!='src:gates/soundtrack.py'],x.guards,x.worker_decl,'sound-stems')
            a.assert_not_called()
        self.assertFalse(list(p.iterdir()))
    def test_no_fake_stems_receipt_without_actual_files(self):
        x=self.x;p=x.attempt('mock-stems');tools={}
        with patch.object(C.MA,'active'),patch.object(C.PC,'approved'),patch.object(C.MC,'tool_pins',return_value=tools),patch.object(C.SW.ST,'codec_scope',return_value=nullcontext()),patch.object(C.SW,'write',return_value={'status':'NEEDS REVIEW'}) as w:
            with self.assertRaisesRegex(C.Refused,'staged sound package'):C.run_stems(x.m,R,x.project,x.sel,x.guards,p,declared=x.worker_decl,approved_media=True,tools=tools)
            w.assert_called_once()
        self.assertFalse(any(p.rglob('*.wav')))
    def test_guarded_plan_code_exact_worker_snapshot(self):
        x=self.x;guard=[*x.guards,*x.code]
        with patch.object(C.PC,'approved'):
            live,ctx,rec,ids,P,M,L,s=C.prepare(x.m,R,x.project,x.noncode,guard,x.worker_decl,'sound-stems')
        o=x.out/'report.json';o.write_text('{}');x.m.register('report','sound-worker-report',o.name,parents=x.noncode,guard_parents=guard)
        snap=C.SW._snapshot(SimpleNamespace(m=x.m,id='report'))
        self.assertEqual(set(snap),set(x.noncode)|{x.code[1]})
        p=x.attempt('guarded-code')
        with patch.object(C.MA,'active'),patch.object(C.PC,'approved'),patch.object(C.MC,'tool_pins',return_value={}),patch.object(C.SW.ST,'codec_scope',return_value=nullcontext()),patch.object(C.SW,'write',return_value={}) as w:
            with self.assertRaisesRegex(C.Refused,'staged sound package'):C.run_stems(x.m,R,x.project,x.noncode,guard,p,declared=x.worker_decl,approved_media=True,tools={})
            self.assertEqual(set(w.call_args.args[0]),set(snap))
    def test_pinned_codec_paths_deadline_and_timeout(self):
        ST=C.SW.ST;pins={}
        # Inert executable-marked text, NEVER invoked (subprocess mocked).
        for name in ('ffmpeg','ffprobe'):
            p=self.x.base/(name+'-fixture');p.write_text('inert '+name);p.chmod(0o700);pins[name]=dict(path=str(p),sha256=ST.sha(p))
        with patch.object(ST.subprocess,'run',return_value=SimpleNamespace(returncode=0,stdout=b'ok',stderr='')) as proc:
            with ST.codec_scope(pins,time.monotonic()+3):
                ST._codec('ffmpeg',['-version'])
                self.assertEqual(proc.call_args.args[0][0],pins['ffmpeg']['path']);self.assertGreater(proc.call_args.kwargs['timeout'],0);self.assertLessEqual(proc.call_args.kwargs['timeout'],3)
                with ST.codec_scope(pins,time.monotonic()+1):
                    ST._codec('ffprobe',['-version']);self.assertEqual(proc.call_args.args[0][0],pins['ffprobe']['path']);self.assertLessEqual(proc.call_args.kwargs['timeout'],1)
                with patch.object(ST.subprocess,'run',side_effect=subprocess.TimeoutExpired('fake',1)):
                    with self.assertRaisesRegex(ST.Bad,'timeout'):ST._codec('ffmpeg',[])
                self.assertEqual(ST._CODEC.get()[0],pins)
                Path(pins['ffmpeg']['path']).write_text('tampered')
                with self.assertRaisesRegex(ST.Bad,'changed'):ST._codec('ffmpeg',[])
            self.assertIsNone(ST._CODEC.get());ST._codec('ffprobe',[]);self.assertEqual(proc.call_args.args[0][0],'ffprobe');self.assertEqual(proc.call_args.kwargs['timeout'],ST.LEGACY_TIMEOUT)
        with self.assertRaises(ST.Bad):
            with ST.codec_scope(pins,time.monotonic()+1):pass
    def test_codec_scope_no_expired_or_changed_binary_result(self):
        ST=C.SW.ST; pins={}
        for name in ('ffmpeg','ffprobe'):
            p=self.x.base/(name+'-inert');p.write_text(name);p.chmod(0o700);pins[name]=dict(path=str(p),sha256=ST.sha(p))
        with patch.object(ST.subprocess,'run') as proc:
            with self.assertRaises(ST.Bad):
                with ST.codec_scope(pins,time.monotonic()-1):pass
            proc.assert_not_called()
        with ST.codec_scope(pins,time.monotonic()+2):
            def mutate(*a,**k):
                Path(pins['ffprobe']['path']).write_text('changed after call')
                return SimpleNamespace(returncode=0,stdout=b'not accepted',stderr='')
            with patch.object(ST.subprocess,'run',side_effect=mutate):
                with self.assertRaisesRegex(ST.Bad,'changed'):ST._codec('ffprobe',[])
        self.assertIsNone(ST._CODEC.get())
    def test_mock_existing_master_metadata_only(self):
        x=self.x;p=x.attempt('master');rec,ids,d,sel=x.master_mock()
        with patch.object(C.CW,'selected_tree',return_value=(x.m,None,rec)),patch.object(C.PC,'approved'),patch.object(C.CW,'snapshot_same'),patch.object(C.SM,'_listening_ids',return_value=(ids,{})),patch.object(C.SM,'from_snapshot',return_value=d),patch.object(C.SW,'write') as w:
            got=C.run_master(x.m,R,x.project,sel,x.guards,p,declared=x.master_decl,code_only=False);w.assert_not_called()
        q=p/C.MASTER;self.assertTrue(q.is_file());self.assertEqual(q.read_bytes(),C.SM.enc(d));self.assertFalse(got['production_approved']);self.assertFalse(got['release']);self.assertFalse(any(p.rglob('*.wav')))
    def test_master_foreign_same_generation_or_listener_refused(self):
        x=self.x;p=x.attempt('bad-master');rec,ids,d,sel=x.master_mock();rec['voice'][1]['guard_parents']=[]
        with patch.object(C.CW,'selected_tree',return_value=(x.m,None,rec)),patch.object(C.PC,'approved'),patch.object(C.SM,'from_snapshot') as a:
            with self.assertRaisesRegex(C.Refused,'same exact registered generation'):C.run_master(x.m,R,x.project,sel,x.guards,p,declared=x.master_decl,code_only=False)
            a.assert_not_called()
        rec,ids,d,sel=x.master_mock();wrong=dict(ids,mix='foreign')
        with patch.object(C.CW,'selected_tree',return_value=(x.m,None,rec)),patch.object(C.PC,'approved'),patch.object(C.SM,'_listening_ids',return_value=(wrong,{})),patch.object(C.SM,'from_snapshot') as a:
            with self.assertRaisesRegex(C.Refused,'listening scope'):C.run_master(x.m,R,x.project,sel,x.guards,p,declared=x.master_decl,code_only=False)
            a.assert_not_called()
        self.assertFalse(list(p.iterdir()))
    def test_exact_spoken_archive_roles_without_audio_synthesis(self):
        x=self.x;rec={}
        for k in C.NARR_KEYS:
            p=x.out/('archive-'+k+'.txt');p.write_text('original inert '+k+' fixture metadata');rec[k]=(p,x.m.register(k,'narration-source-audio' if k=='audio' else 'data',p.name))
        n=x.out/'narration.json';n.write_bytes(C.SM.enc(dict(format='narration-set-1',**{k:a['sha256'] for k,(_,a) in rec.items()})))
        rec['narration']=(n,x.m.register('narration','narration',n.name,parents=list(rec)))
        a=x.out/'spoken-intent.json';a.write_bytes(C.SM.enc(dict(format='audio-intent-1',narration='spoken')));rec['intent']=(a,x.m.register('intent','audio-intent',a.name))
        selected=list(rec)
        ids=C.narration_roles(rec,selected,'intent');self.assertEqual(len(ids),6);self.assertEqual(ids['narration_audio'],'audio')
        with self.assertRaisesRegex(C.Refused,'archive audio'):C.narration_roles(rec,[i for i in selected if i!='audio'],'intent')
    def test_reviewed_original_narrator_and_foreign_source_rejected(self):
        # Actual disposable signed original source + word/meaning review,
        # inert supplied PCM placeholder (no voice decode or synthesis).
        import importlib.util
        spec=importlib.util.spec_from_file_location('speech_source_fixture',R/'regress/speech_performance.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);Source=module.Tests;Source.setUpClass();f=Source('test_narrator_only');f.setUp()
        try:
            f.build(f.review,'narrator_only');m=f.m
            rec={i:(m.file(i),a) for i,a in m.d['artifacts'].items()};selected=['nset','text','audio','words','scope','plan','intent']
            roles=C.narration_roles(rec,selected,'intent');self.assertEqual(roles['narration_audio'],'audio');self.assertEqual(rec['audio'][1]['kind'],'narration-source-audio')
            q=C.read_doc(rec,'nset');parents=rec['nset'][1]['parents'];records={i:a for i,(_,a) in rec.items()};self.assertEqual(C.NI.select(q,parents,records,selected,need=C.need),{k:k for k in C.NARR_KEYS})
            for kind in ('data','local-sfx-source','sound-worker-pcm'):
                bad=dict(records);bad['audio']=dict(bad['audio'],kind=kind)
                with self.assertRaises(C.Refused):C.NI.select(q,parents,bad,selected,need=C.need)
            for bad in (dict(records['audio'],draft=True),dict(records['audio'],parents=[parents[0]]),dict(records['audio'],guard_parents=[parents[0]]),dict(records['audio'],version=999)):
                with self.assertRaises(C.Refused):C.NI.select(q,parents,dict(records,audio=bad),selected,need=C.need)
            with self.assertRaises(C.Refused):C.NI.select(q,parents,records,[i for i in selected if i!='audio'],need=C.need)
            self.assertEqual(C.SM.NARR['narration_audio'],'narration-source-audio')
            intent=C.read_doc(rec,'intent');intent['source_speech']='diegetic_dialogue'
            with patch.object(C,'read_doc',side_effect=lambda r,i:intent if i=='intent' else q):
                with self.assertRaisesRegex(C.Refused,'dialogue'):C.narration_roles(rec,selected,'intent')
        finally:f.doCleanups();Source.tearDownClass()
    def test_stale_guard_version_refuses_actual_source_prepare(self):
        x=self.x;m=Manifest(x.m.path,project=x.m.project,trust=x.m.trust);p=m.file('guard');orig=p.read_bytes()
        p.write_text('changed metadata');m.register('guard','data',p.name,parents=['motion'])
        p.write_bytes(orig);m.register('guard','data',p.name,parents=['motion'])
        self.assertTrue(m.source_ok())
        with patch.object(C.PC,'approved') as a:
            with self.assertRaises(ValueError):C.prepare(x.m,R,x.project,x.sel,x.guards,x.worker_decl,'sound-stems')
            a.assert_not_called()
    def test_spoken_without_exact_archive_and_scope_path(self):
        x=self.x;rec={i:(x.m.file(i),a) for i,a in x.m.d['artifacts'].items()}
        with patch.object(C,'read_doc',return_value={'format':'audio-intent-1','narration':'spoken'}):
            with self.assertRaisesRegex(C.Refused,'requires exact approved original narrator'):C.narration_roles(rec,x.sel,'audio-intent')
        wrong=copy.deepcopy(x.worker_decl);wrong[0]['path']='elsewhere.wav'
        with self.assertRaises(C.Refused):C.declaration('sound-stems',x.project,wrong)
if __name__=='__main__':unittest.main()
