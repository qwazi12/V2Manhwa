"""Disposable signatures and metadata process declaration tests only.
No Blender launch, no image/array/audio file generation, no actual enrollment.
"""
import base64,copy,datetime,json,os,platform,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
R=Path(__file__).resolve().parents[1];sys.path[:0]=[str(R),str(R/'studio'),str(R/'regress'),str(R/'finish')]
from motion import preview_execution as E,preview_child as C,preview_technical as T,blender_preview_worker as BP
from studio import signer as SG,media_authority as MA,role_output as RO
import keys,run as RUN,policy as PL,gateset as GS,department_graph as DG,lineage as LIN,studio_app as APP
class Controls(unittest.TestCase):
    def fixture(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);root=Path(t.name).resolve();project_root=root/'project';project_root.mkdir();trust,S=keys.make(root/'test-trust',{'owner':'owner','reviewer':'reviewer'})
        app=root/'Blender.app';exe=app/'Contents'/'MacOS'/'Blender';exe.parent.mkdir(parents=True);exe.write_bytes(b'dummy executable never run');exe.chmod(0o700)
        backend=dict(id='backend',kind=T.BACKEND,version=1,fp='a'*64,sha256='b'*64);bd=dict(format=T.BACKEND_RULE,executable=BP.executable(exe),engines=['CYCLES_CPU'],worker_sha256=BP.sha(Path(BP.__file__)),alignment_sha256='c'*64)
        plan=dict(format=T.FORMAT,authority='NONRELEASE_TECHNICAL_PREVIEW_PLAN_ONLY',backend=backend,backend_descriptor=bd,scene=dict(engine='CYCLES_CPU',rate=24,production_eligible=False,frames=[dict(n=0,i=0,shot='wide')]),alignment_scope=[dict(n=0,i=0,shot='wide')],output_contract={},production_release=False)
        pin=dict(id='plan',kind=T.KIND,version=1,fp='d'*64,sha256=MA.sha(BP.canon(plan)+b'\n'));o=DG.declaration(E.MODE,'exec',dict(output_id='exec',fps=24))[2][0]
        st=dict(id='exec',department='layout',run=['{py}',E.COMMAND,E.MODE],inputs=['plan','backend'],makes=[o]);stages=[st]
        for k in C.KINDS:
            name=k+'-0';d=DG.declaration(k,name,dict(output_id=name,fps=24,shot='wide',frame=0))[2][0];stages.append(dict(id=name,department='layout',run=['{py}',E.COMMAND,k],inputs=['plan','exec'],makes=[d]))
        project=dict(name='test-preview',stages=stages,fps=[24]);raw=SG.canon(project);source=dict(identity=dict(root=str(project_root)));issued='2026-12-31T12:00:00Z';expires='2026-12-31T13:00:00Z';p=dict(format=MA.RULES,project=project['name'],project_sha256=MA.sha(raw),graph_sha256=SG.digest(project),source_scope_sha256=SG.digest(source),source_event='test-only',stages=[dict(id='exec',mode=E.MODE,declaration_sha256=SG.digest(st))],tools_sha256=None,issued_at=issued,expires_at=expires)
        doc=dict(payload=p,by='owner',key_id=S['owner'].id,event='ma-event',time=issued);doc['sig']=S['owner'].sign(SG.canon(MA.facts(p,doc)))
        scope=dict(backend=backend,descriptor=bd,host=dict(system=platform.system(),release=platform.release(),machine=platform.machine()),application_root=str(app),application_tree_sha256=E.tree_digest(app),sandbox_sha256='e'*64,openssh_sha256='f'*64,child_sha256=BP.sha(Path(C.__file__)),worker_sha256=BP.sha(Path(BP.__file__)),supervisor_sha256=BP.sha(Path(E.__file__)),checker_sha256='1'*64,motion_package_sha256=BP.sha(R/'motion/__init__.py'),signer_sha256=BP.sha(Path(SG.__file__)),media_scope_sha256=BP.sha(Path(MA.__file__)),checks={k:True for k in E.CHECKS})
        def sign(who,pp,gate,rule,scope,ruleid,observed):
            v=dict(artifact=pp['id'],sha256=pp['sha256'],fp=pp['fp'],version=pp['version'],gate=gate,rule_version=rule,verdict='PASS',evidence=[dict(rule=ruleid,verdict='PASS',observed=observed,scope=scope)],by=who,key_id=S[who].id,event=ruleid+'-event',time=issued)
            v['sig']=S[who].sign(SG.canon(C.signature_facts(project['name'],pp,gate,rule,v)));return v
        owner=sign('owner',pin,T.OWNER,T.OWNER_RULE,C.owner_scope(plan,pin),'PVT-OWNER','exact private technical preview work order only');review=sign('reviewer',backend,T.ISOLATION,T.ISOLATION_RULE,scope,'PVT-ISOLATION','independent exact Blender isolation and readback scope')
        out=project_root/'.staging'/('run-'+str(os.getpid()))/'exec-1'/'readback';out.mkdir(parents=True)
        a=dict(document=doc,project_raw_base64=base64.b64encode(raw).decode(),stage_id='exec',stage_sha256=SG.digest(st),tools=None,source_scope_sha256=SG.digest(source),source_scope=source)
        packet=dict(format=C.CHILD_FORMAT,authorization=a,plan=plan,plan_pin=pin,owner_decision=owner,backend_review=review,isolation_scope=scope,readbacks=E.plan_roster(project,'plan','exec',plan['scene']),output=str(out),parent_pid=os.getpid())
        return root,project,packet,trust,S,sign
    def test_closed_scope_no_media(self):
        root,project,p,trust,S,sign=self.fixture();clock=datetime.datetime(2026,12,31,12,30,tzinfo=datetime.timezone.utc)
        with patch.object(SG,'PINNED',trust):
            C.validate_packet(p,check_parent=False,clock=clock)
            for fn in (lambda q:q['authorization']['document'].update(sig='wrong'),lambda q:q['owner_decision'].update(sig='wrong'),lambda q:q['backend_review'].update(sig='wrong'),lambda q:q['plan']['scene'].update(rate=48),lambda q:q['readbacks'][0].update(id='foreign')):
                q=copy.deepcopy(p);fn(q)
                with self.assertRaises(ValueError):C.validate_packet(q,check_parent=False,clock=clock)
            with self.assertRaises(ValueError):C.validate_packet(p,check_parent=False,clock=clock+datetime.timedelta(hours=2))
            q=copy.deepcopy(p);q['backend_review']=sign('owner',q['plan']['backend'],T.ISOLATION,T.ISOLATION_RULE,q['isolation_scope'],'PVT-ISOLATION','independent exact Blender isolation and readback scope')
            with self.assertRaises(ValueError):C.validate_packet(q,check_parent=False,clock=clock)
        with patch.object(E.subprocess,'Popen',side_effect=AssertionError('no test renderer process')):
            with self.assertRaises(ValueError):E.stage_render(None,R,{},[],[],None,{},approved_media=True)
            with self.assertRaises(ValueError):E.supervise({},None,None,None,[],30)
    def test_roster_and_backend_faults(self):
        root,project,p,trust,S,sign=self.fixture();self.assertEqual(len(E.plan_roster(project,'plan','exec',p['plan']['scene'])),4)
        q=copy.deepcopy(project);q['stages'].pop()
        with self.assertRaises(ValueError):E.plan_roster(q,'plan','exec',p['plan']['scene'])
        for st in project['stages']:
            self.assertIn(RUN.coordinator_mode(st),E.MODES);self.assertTrue(RUN.media_stage(st));self.assertEqual(RUN.coordinator_execution(RUN.coordinator_mode(st)),'in-process-preview-media')
        with self.assertRaises(ValueError):APP.verify_data_graph(project)
        before=E.tree_digest(Path(p['isolation_scope']['application_root']));Path(p['plan']['backend_descriptor']['executable']['path']).write_bytes(b'changed dummy');self.assertNotEqual(before,E.tree_digest(Path(p['isolation_scope']['application_root'])))
        out=Path(p['output']);job=root/'job';runtime=root/'runtime';job.mkdir();runtime.mkdir();prof=E.profile(p['isolation_scope'],job,runtime,out,[x['file'] for x in p['readbacks']]+['child-receipt.json'])
        self.assertIn('(deny network*)',prof);self.assertIn('/usr/bin/ssh-keygen',prof);self.assertIn('(deny default)',prof)
    def test_child_refuses_actual_unsandboxed_read_probe(self):
        # Do not touch the outside path; this exercises only the fixed probe
        # behavior and proves the child cannot accept an allowed read result.
        with patch.object(C.os,'open',return_value=42),patch.object(C.os,'close') as close:
            with self.assertRaises(ValueError):C.sandbox_probe()
            close.assert_called_once_with(42)
        with patch.object(C.os,'open',side_effect=PermissionError):self.assertEqual(C.sandbox_probe(),'OUTSIDE_READ_DENIED')
        with patch.object(C.os,'open',side_effect=FileNotFoundError):
            with self.assertRaises(ValueError):C.sandbox_probe()
    def test_exact_receipt_shape_no_media(self):
        root,project,p,trust,S,sign=self.fixture();st=project['stages'][0];o=st['makes'][0];directory=(Path(o['path']).parent/'readback').as_posix();files={o['path']:dict(sha256='1'*64,bytes=20),directory+'/child-receipt.json':dict(sha256='2'*64,bytes=10)}
        pins={}
        for x in p['readbacks']:
            h='3'*64;files[directory+'/'+x['file']]=dict(sha256=h,bytes=1);pins[x['kind']]=dict(id=x['id'],kind=x['kind'],sha256=h)
        I=[p['plan_pin'],p['plan']['backend']];G=[]
        d=dict(format=E.RULES,execution_id=o['id'],plan=I[0],backend=I[1],media_authorization=p['authorization']['document'],owner_decision_sha256='a'*64,isolation_scope_sha256='b'*64,supervision=dict(exit_code=0,reaped=True),child_receipt_sha256='2'*64,outputs=[dict(n=0,i=0,shot='wide',geometry_sha256='c'*64,readbacks=pins)],measurement_meta=[dict(n=0,roles={k:dict(sha256=x['sha256']) for k,x in pins.items()})],authority='ACTUAL_ISOLATED_BLENDER_GEOMETRY_AND_RGBA_ONLY',production_release=False)
        raw=BP.canon(d);files[o['path']]=dict(sha256=MA.sha(raw),bytes=len(raw));w=dict(format=E.RULES,mode=E.MODE,output=dict(o,**files[o['path']]),selected=I,guards=G,provider_authorized=False,execution_receipt=d,sidecar_directory=directory,production_release=False)
        self.assertTrue(LIN.preview_media_matches(st,w,files,I,G));q=copy.deepcopy(files);q[next(k for k in q if k.endswith('.png'))]['sha256']='4'*64;self.assertFalse(LIN.preview_media_matches(st,w,q,I,G));self.assertFalse(LIN.preview_media_matches(st,w,dict(files,foreign={}),I,G))

if __name__=='__main__':unittest.main(verbosity=2)
