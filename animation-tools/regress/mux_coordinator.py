"""Actual metadata staging and simulated master boundaries; no media, codec,
provider, renderer or actual process. Test trust keys purely disposable."""
import copy,os,sys,tempfile,unittest,runpy
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'film'),str(R/'studio'),str(R)]
from film import mux_coordinator as C
import mux_worker as MW
from manifest import Manifest
from studio import media_authority as MA
import keys
F=runpy.run_path(str(R/'regress'/'mux_worker.py'))['fixture']
class Fixture:
    def __init__(self,base):
        self.base=base;self.out=base/'out';self.out.mkdir()
        trust,people=keys.make(base/'test-keys',{'owner-test':'owner'})
        self.owner=people['owner-test'];self.m=Manifest(self.out/'manifest.json',project='mux metadata fixture',trust=trust)
        I,M,S,Q,V,A,P,D,B,_=F();docs=dict(motion=M,shots=S,render_request=Q,render_candidate=V,rendered=A,sound_plan=P,sound_report=D,sound_master=B,mix={'fixture':'inert text only, NOT PCM'})
        self.docs=docs;self.roles={k:k for k in MW.ROLES}
        def put(k,d):p=self.out/(k+'.json');p.write_bytes(MW.enc(d));self.m.register(k,MW.ROLES[k],p.name)
        for k,d in docs.items():
            if k not in ('sound_report','sound_master'):put(k,d)
        h=self.m.d['artifacts']['mix']['sha256'];D['stems']['mix']['sha256']=h;put('sound_report',D)
        for k,r in [('motion','motion'),('shots','shots'),('sound_plan','sound_plan'),('report','sound_report'),('mix','mix')]:B['roles'][k]=MW.name(self.m,r)
        B['soundtrack']['mix']['sha256']=h
        for z in B['soundtrack']['files']:z['sha256']=h
        put('sound_master',B)
        self.code=[]
        for rel in (C.COMMAND,'film/mux_worker.py','film/final_on_record.py'):
            i='src:'+rel;self.m.register(i,'code',str((R/rel).resolve()));self.code.append(i)
        p=self.out/'sibling.json';p.write_text('metadata guard only');self.m.register('sibling','data',p.name,parents=['motion'])
        self.guards=['sibling'];self.m.source('synthetic metadata only',True,by=self.owner)
        self.sel=list(self.roles.values())+self.code
        self.intent_decl=dict(id='intent',kind='final-mux-intent',path=C.path_for('intent',24),fps=24)
        self.master_decl=dict(id='master-film',kind='film',path=C.path_for('master',24),fps=24)
        def stage(mode,decl,ids):return dict(id=mode,run=['{py}',C.COMMAND,mode],inputs=ids,makes=[decl],cwd='.')
        self.project=dict(name=self.m.project,fps=[24,48,60],stages=[stage('intent',self.intent_decl,list(self.roles.values())),stage('master',self.master_decl,['intent',*self.roles.values()])])
    def attempt(self,name):
        p=self.out/'.staging'/('synthetictestrun-'+str(os.getpid()))/(name+'-1');p.mkdir(parents=True);return p
    def intent(self,p=None):
        p=p or self.attempt('intent');return C.run_intent(self.m,R,self.project,self.sel,self.guards,p,declared=self.intent_decl,code_only=False)
    def registered_intent(self):
        p=self.attempt('intent');self.intent(p);q=p/self.intent_decl['path'];self.m.register('intent','final-mux-intent',str(q.relative_to(self.out)),parents=self.sel,guard_parents=self.guards)
        return q
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.x=Fixture(Path(self.tmp.name).resolve())
    def test_metadata_gate_default_no_output(self):
        x=self.x;r=C.run_intent(x.m,R,x.project,x.sel,x.guards)
        self.assertFalse(r['release']);p=x.attempt('preview')
        with self.assertRaises(C.Refused):C.run_intent(x.m,R,x.project,x.sel,x.guards,p)
        self.assertFalse(list(p.iterdir()))
    def test_exact_actual_metadata_intent_no_codec(self):
        x=self.x;p=x.attempt('intent')
        # Test-only mock approval seam: all actual metadata cross-validation
        # and exact live Manifest/source/guard bindings still execute.
        with patch.object(C.PC,'approved') as approved:
            r=x.intent(p);approved.assert_called()
        q=p/x.intent_decl['path'];self.assertTrue(q.is_file());self.assertEqual(r['output']['sha256'],MW.sha(q.read_bytes()))
        self.assertEqual(set(MW.ROLES),set(__import__('json').loads(q.read_bytes())['roles']))
        self.assertEqual({a['id'] for a in r['guards']},{'sibling'})
        self.assertFalse(r['release']);self.assertFalse(any(p.rglob('*.mov')))
    def test_actual_unapproved_metadata_refused(self):
        x=self.x;p=x.attempt('blocked')
        with self.assertRaises(ValueError):x.intent(p)
        self.assertFalse(list(p.iterdir()))
    def test_guard_only_missing_role_and_wrong_declaration(self):
        x=self.x;p=x.attempt('wrong')
        with patch.object(C.PC,'approved'):
            with self.assertRaises(C.Refused):C.run_intent(x.m,R,x.project,[i for i in x.sel if i!='sound_master'],[*x.guards,'sound_master'],p,declared=x.intent_decl,code_only=False)
            d=dict(x.intent_decl,path='../wrong.json')
            with self.assertRaises(C.Refused):C.run_intent(x.m,R,x.project,x.sel,x.guards,p,declared=d,code_only=False)
        self.assertFalse(list(p.iterdir()))
    def test_changed_then_reverted_guard_during_generation(self):
        x=self.x;p=x.attempt('stale');real=MW.intent_from_snapshot
        def changed(*a,**kw):
            doc=real(*a,**kw);q=x.m.file('sibling');original=q.read_bytes()
            q.write_bytes(b'changed metadata');x.m.register('sibling','data',q.name,parents=['motion'])
            q.write_bytes(original);x.m.register('sibling','data',q.name,parents=['motion'])
            self.assertTrue(x.m.source_ok());return doc
        with patch.object(C.PC,'approved'),patch.object(MW,'intent_from_snapshot',side_effect=changed):
            with self.assertRaises(ValueError):x.intent(p)
        self.assertFalse(list(p.iterdir()))
    def test_missing_independent_decoder_code_direct_input(self):
        x=self.x;p=x.attempt('nocode');sel=[i for i in x.sel if i!='src:film/final_on_record.py']
        with patch.object(C.PC,'approved') as a:
            with self.assertRaisesRegex(C.Refused,'decoder code'):C.run_intent(x.m,R,x.project,sel,x.guards,p,declared=x.intent_decl,code_only=False)
            a.assert_not_called()
        self.assertFalse(list(p.iterdir()))
    def test_foreign_attempt_and_symlink_blocked(self):
        x=self.x;p=x.base/'not-staging';p.mkdir();q=x.attempt('occupied');(q/'inert.txt').write_text('metadata')
        with patch.object(C.PC,'approved') as a:
            for z in (p,q):
                with self.assertRaises(ValueError):x.intent(z)
            a.assert_not_called()
    def test_approved_media_explicit_before_any_access(self):
        x=self.x
        with patch.object(C,'prepare') as p,patch.object(MW,'execute') as e:
            for flag in (False,None,1,'yes'):
                with self.assertRaises(C.Refused):C.run_master(x.m,R,x.project,[],approved_media=flag)
            with self.assertRaisesRegex(ValueError,'independently authorized current stage'):C.run_master(x.m,R,x.project,[],approved_media=True)
            p.assert_not_called();e.assert_not_called()
    def test_missing_tool_pins_and_selected_rate_mismatch(self):
        x=self.x
        with patch.object(C.PC,'approved'),patch.object(MA,'active'):
            x.registered_intent()
            I=__import__('json').loads(x.m.file('intent').read_bytes());ids={k:MW.name(x.m,i) for k,i in x.roles.items()};D=dict(intent=MW.name(x.m,'intent'),parents=ids)
            p=x.attempt('master')
            with patch.object(MW,'preflight',return_value=(I,[],D)),patch.object(MW,'execute') as e:
                with self.assertRaises(C.Refused):C.run_master(x.m,R,x.project,['intent',*x.sel],x.guards,p,declared=x.master_decl,approved_media=True,tools=None)
                e.assert_not_called()
            wrong=copy.deepcopy(I);wrong['rate']=[48,1]
            with patch.object(MW,'preflight',return_value=(wrong,[],D)),patch.object(MW,'execute') as e:
                with self.assertRaises(C.Refused):C.run_master(x.m,R,x.project,['intent',*x.sel],x.guards,p,declared=x.master_decl,approved_media=True,tools=None)
                e.assert_not_called()
        self.assertFalse(list(p.iterdir()))
    def test_master_mock_missing_output_never_published(self):
        x=self.x
        with patch.object(C.PC,'approved'),patch.object(MA,'active'):
            x.registered_intent()
            I=__import__('json').loads(x.m.file('intent').read_bytes());ids={k:MW.name(x.m,i) for k,i in x.roles.items()};rows=[dict(n=0)]
            D=dict(intent=MW.name(x.m,'intent'),parents=ids,source_sha256='c'*64,pcm_sha256='d'*64,samples_per_channel=4000,guard_closure_sha256='e'*64,guard_parents=x.m.d['artifacts']['intent']['guard_parents'])
            tools={'ffmpeg':dict(path='/not-real/ffmpeg',sha256='a'*64),'ffprobe':dict(path='/not-real/ffprobe',sha256='b'*64)}
            p=x.attempt('master');q=p/x.master_decl['path']
            import final_on_record as FIN
            receipt=dict(format='lossless-mux-execution-2',authority='LOCAL_CANDIDATE_NOT_RELEASE_OR_PLAYBACK_APPROVAL',status='NEEDS REVIEW',tools=tools,registration=dict(required_parents=['intent',*x.roles.values()],gate='final-decoded',rule_version=FIN.RULES),inputs=dict(**D,rate=I['rate'],size=I['size'],frames_sha256=MW.sha(MW.enc(rows))),decode_findings=[dict(rule=k,verdict='PASS') for k in ('FIN-02','FIN-03','FIN-04')]+[dict(rule='FIN-05',verdict='NEEDS REVIEW')],output=dict(path=str(q),sha256='9'*64,bytes=123))
            with patch.object(MW,'preflight',return_value=(I,rows,D)),patch.object(C,'tool_pins',return_value=tools),patch.object(MW,'execute',return_value=receipt) as e:
                with self.assertRaisesRegex(C.Refused,'no exact regular staged output'):C.run_master(x.m,R,x.project,['intent',*x.sel],x.guards,p,declared=x.master_decl,approved_media=True,tools=tools)
                e.assert_called_once();self.assertFalse(q.exists())
            # A fresh attempt with a receipt omitting the ninth role cannot
            # even reach staged byte checks; no media output from mock.
            p2=x.attempt('master-wrong');bad=copy.deepcopy(receipt);bad['registration']['required_parents'].remove('sound_master')
            with patch.object(MW,'preflight',return_value=(I,rows,D)),patch.object(C,'tool_pins',return_value=tools),patch.object(MW,'execute',return_value=bad),patch.object(C,'assert_only') as check:
                with self.assertRaisesRegex(C.Refused,'registration parents'):C.run_master(x.m,R,x.project,['intent',*x.sel],x.guards,p2,declared=x.master_decl,approved_media=True,tools=tools)
                check.assert_not_called()
        self.assertFalse(any(p.rglob('*.mov')))
if __name__=='__main__':unittest.main()
