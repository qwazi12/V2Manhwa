"""Actual validated runner graph and Manager metadata, no stage execution."""
import tempfile,sys,copy,json,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
import production_desk as D
from manifest import Manifest
S=10**9
class Clock:
    def __init__(self):self.n=1700000000000000000
    def __call__(self):return self.n
def write(path,obj):path.write_bytes(D.PC.canon(obj));return D.sha(path.read_bytes())
class Case:
    def __init__(self,base,k=0,*,credits=0,mode='CODE_ONLY',time_est=2*S):
        self.base=base;self.out=base/'out';self.out.mkdir();self.clock=Clock()
        a,b,c=('intake-check','plan-check','world-check') if not k else ('research-check','sound-plan-check','layout-check')
        self.names=(a,b,c);deps=('planning','world') if not k else ('sound','layout')
        src=base/'source.txt';src.write_text('An original guard waits.' if not k else 'An original clerk looks at a clock.')
        tool=base/'metadata_worker.py';tool.write_text('# original inert worker definition, never executed in this test\n')
        def st(i,dep,needs):
            return dict(id=i,department=dep,run=['{py}',str(tool),'{inputs}','{stage}'],needs=needs,makes=[dict(id=i+'-out',kind='data',path=i+'.json')],diagnostic=True,retries=1,timeout=10)
        self.project=dict(name='desk-fixture-'+str(k),fps=24,stages=[dict(id='source',department='intake',kind='data',files=[str(src)],assets={str(src):{'sha256':D.sha(src.read_bytes()),'is':'original source'}}),st(a,'intake',['source']),st(b,deps[0],[a]),st(c,deps[1],['source'])])
        self.pf=base/'project.json';ps=write(self.pf,self.project)
        scope=dict(format=D.PC.FORMAT,project=self.project['name'],project_sha256=ps,source_mode='typed-text',source_sha256=D.sha(src.read_bytes()),audio_mode='wordless',cast=['guard' if not k else 'clerk'],rates=[24],bindings={'source':['source']},auxiliary=[a,b,c])
        self.sf=base/'scope.json';self.ss=write(self.sf,scope)
        self.conf=dict(format=D.FORMAT,project_sha256=ps,scope_sha256=self.ss,budget=dict(cap_micro=0,wall_ns=100*S),departments={'intake':1,deps[0]:1,deps[1]:1},quotas={'workers':2,'cpu':2},workers={'one':dict(departments=['intake',deps[0]],capabilities=['python-data'],slots=1,no_paid=True),'two':dict(departments=[deps[1]],capabilities=['python-data'],slots=1,no_paid=True)},jobs={})
        for i,dep in ((a,'intake'),(b,deps[0]),(c,deps[1])):self.conf['jobs'][i]=dict(department=dep,capabilities=['python-data'],resources={'cpu':1},quote_micro=0,credits_units=credits if i==a else 0,estimated_wall_ns=time_est if i==a else 2*S,priority=90 if i==a else 20,work_mode=mode if i==a else 'CODE_ONLY')
        self.cf=base/'config.json';self.cs=write(self.cf,self.conf)
        self.m=Manifest(self.out/'manifest.json',project=self.project['name'])
        for p,kind in ((src,'data'),(tool,'code')):
            self.m.register(D.srcid(p,base),kind,str(p.relative_to(self.out)) if self.out in p.parents else '../'+p.name)
        self.d=self.open()
    def open(self,head=None):return D.Desk(self.pf,self.out,self.sf,self.ss,self.cf,self.cs,head=head,clock=self.clock)
    def snapshot(self):return self.d.initialize()
class Tests(unittest.TestCase):
    def test_two_unrelated_validated_projects_actual_claim_and_restart(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as tmp:
                x=Case(Path(tmp),k);a,b,c=x.names;st=x.snapshot();r={i['stage']:i for i in st['queue']}
                self.assertEqual(r[a]['state'],'READY_CODE_ONLY');self.assertEqual(r[b]['state'],'BLOCKED');self.assertEqual(r[c]['state'],'READY_CODE_ONLY');self.assertFalse(st['release_ready']);self.assertTrue(st['canonical_inventory']['faults'])
                one=x.d.claim('one',3*S,head=st['head']);self.assertEqual(one['stage'],a);self.assertEqual(one['authority'],'CODE_ONLY_COORDINATION_RESERVATION')
                desk=x.open();st=desk.status();two=desk.claim('two',3*S,head=st['head']);self.assertEqual(two['stage'],c);self.assertNotEqual(one['claim_id'],two['claim_id'])
                self.assertEqual(desk.handoff(one['claim_id'],'one')['snapshot'],one['snapshot'])
                with self.assertRaises(ValueError):desk.claim('one',3*S,head=st['head']) # stale head / occupied
                self.assertEqual(len(desk.manager.load()[1]['claims']),2)
    def test_exact_adapter_binding_does_not_launch_or_reclaim(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(Path(tmp));st=x.snapshot();a=x.d.claim('one',3*S,head=st['head'])
            st=x.d.status();b=x.d.claim('two',3*S,head=st['head'])
            v=x.d.runner_binding([a,b]);self.assertFalse(v['may_execute']);self.assertFalse(v['release'])
            self.assertEqual(v['definition_context'],dict(scope_sha256=x.ss,config_sha256=x.cs))
            self.assertEqual(v['preclaimed'][a['stage']]['claim_id'],a['claim_id']);self.assertEqual(v['preclaimed'][b['stage']]['journal_head'],b['journal_head'])
            self.assertEqual(len(x.d.manager.load()[1]['claims']),2)
            for bad in (dict(a,definition_sha256='0'*64),dict(a,journal_head='0'*64),dict(a,worker='two')):
                with self.assertRaises(ValueError):x.d.runner_binding([bad])
            with self.assertRaises(ValueError):x.d.runner_binding([a,a])
            snap=D.MG.D.Snapshot(tuple(D.MG.D.Ref.from_dict(r) for r in a['snapshot']['refs']),a['snapshot']['policy_key'])
            x.d.manager.begin(a['claim_id'],'one','test-fixture-attempt',snap,a['definition_sha256'],S,prior_head=a['journal_head'])
            with self.assertRaises(ValueError):x.d.runner_binding([a])
    def test_two_original_projects_reassign_unconsumed_checkpoint(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as tmp:
                x=Case(Path(tmp),k);a,b,c=x.names
                x.conf['workers']['backup']=copy.deepcopy(x.conf['workers']['one'])
                x.cs=write(x.cf,x.conf);x.d=x.open();s=x.snapshot()
                first=x.d.claim('one',3*S,stage=a,head=s['head'])
                other=x.d.claim('two',3*S,stage=c,head=first['journal_head'])
                transfer=x.d.reassign(first,'backup',head=other['journal_head'],reason='fixture operator switches available agent')
                self.assertTrue(transfer['same_claim']);self.assertTrue(transfer['no_new_attempt'])
                h=transfer['handoff'];self.assertEqual(h['claim_id'],first['claim_id']);self.assertEqual(h['ordinal'],first['ordinal']);self.assertEqual(h['snapshot'],first['snapshot']);self.assertEqual(h['expires_ns'],first['expires_ns']);self.assertEqual(h['assignment_generation'],1)
                self.assertFalse(transfer['release'])
                with self.assertRaises(ValueError):x.d.runner_binding([first])
                back=x.d.reassign(h,'one',head=h['journal_head'],reason='fixture second handoff')
                v=back['handoff'];self.assertEqual(v['assignment_generation'],2)
                with self.assertRaises(ValueError):x.d.runner_binding([first])
                binding=x.d.runner_binding([v,other]);self.assertEqual(len(binding['preclaimed']),2);self.assertFalse(binding['may_execute'])
                self.assertEqual(len(x.d.manager.load()[1]['claims']),2)
                restarted=x.open();s=restarted.status();self.assertEqual(s['head'],v['journal_head'])
                snap=D.MG.D.Snapshot(tuple(D.MG.D.Ref.from_dict(r) for r in v['snapshot']['refs']),v['snapshot']['policy_key'])
                restarted.manager.begin(v['claim_id'],'one','fixture-current-attempt',snap,v['definition_sha256'],S,prior_head=v['journal_head'])
                with self.assertRaises(ValueError):restarted.reassign(v,'backup',head=restarted.status()['head'],reason='begun cannot transfer')
    def test_media_read_json_stage_cannot_be_reserved_as_code_only(self):
        # Both actual declared output kinds require media scope despite JSON
        # suffix. These are deliberately inert worker declarations: no actual
        # media, code process, or production approval is exercised.
        for k,kind in enumerate(('environment-art-observation','native-render-frame-observation')):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as tmp:
                x=Case(Path(tmp),k);a,b,c=x.names;stage=x.project['stages'][1]
                stage['makes'][0]['kind']=kind
                self.assertTrue(D.safe_metadata(stage['makes'][0]))
                self.assertTrue(D.RUN.media_stage(stage))
                ps=write(x.pf,x.project);scope=json.loads(x.sf.read_text());scope['project_sha256']=ps;x.ss=write(x.sf,scope)
                x.conf.update(project_sha256=ps,scope_sha256=x.ss);x.cs=write(x.cf,x.conf);x.d=x.open()
                st=x.snapshot();rows={r['stage']:r for r in st['queue']}
                self.assertEqual(rows[a]['manager_state'],'READY')
                self.assertEqual(rows[a]['state'],'PRODUCTION_HELD')
                self.assertFalse(rows[a]['eligible_workers'])
                self.assertEqual(rows[c]['state'],'READY_CODE_ONLY')
                with self.assertRaises(ValueError):x.d.claim('one',3*S,stage=a,head=st['head'])
                self.assertEqual(len(x.d.manager.load()[1]['claims']),0)
                # A lower-level legacy Manager reservation is not transferable
                # as a current desk handoff or runner binding.
                q,m=x.d._record();snap=x.d.manager.stage_snapshot(m,q,a)
                legacy=x.d.manager.claim(a,'one',snap,3*S)
                with self.assertRaisesRegex(ValueError,'actual media stage'):
                    x.d.handoff(legacy['claim_id'],'one')
    def test_credit_production_and_time_holds(self):
        for kw,state in (({'credits':1},'PAID_OR_CREDIT_HELD'),({'mode':'PRODUCTION'},'PRODUCTION_HELD'),({'time_est':11*S},'TIME_HELD')):
            with tempfile.TemporaryDirectory() as tmp:
                x=Case(Path(tmp),**kw);st=x.snapshot();r=next(y for y in st['queue'] if y['stage']==x.names[0]);self.assertEqual(r['state'],state)
                with self.assertRaises(ValueError):x.d.claim('one',20*S,head=st['head'])
    def test_current_source_and_code_not_stale(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(Path(tmp));st=x.snapshot();(x.base/'metadata_worker.py').write_text('# changed code')
            r=x.d.status()['queue'];self.assertTrue(all(y['state']!='READY_CODE_ONLY' for y in r))
            with self.assertRaises(ValueError):x.d.claim('one',3*S,head=st['head'])
    def test_config_priority_credit_scope_is_journal_pinned(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(Path(tmp));x.snapshot();x.conf['jobs'][x.names[0]]['priority']=1;x.cs=write(x.cf,x.conf)
            with self.assertRaises(ValueError):x.open().status()
    def test_unwitnessed_typed_input_stops_diagnostic_claim(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(Path(tmp));a=x.names[0]
            # Existing runner accepts given design metadata; its independent
            # sheetdata/owner gates are absent. A diagnostic Manager readiness
            # alone must not turn this into a ready production-desk scope.
            p=x.base/'design.json';p.write_text('{"fixture":true}')
            x.project['stages'].insert(1,dict(id='design-given',kind='design',department='intake',files=[str(p)]))
            x.project['stages'][2]['needs'].append('design-given')
            ps=write(x.pf,x.project);scope=json.loads(x.sf.read_text());scope['project_sha256']=ps;scope['auxiliary'].append('design-given');x.ss=write(x.sf,scope)
            x.conf.update(project_sha256=ps,scope_sha256=x.ss);x.cs=write(x.cf,x.conf)
            x.m.register('design:design','design','../design.json',draft=True);x.d=x.open()
            st=x.snapshot();row=next(y for y in st['queue'] if y['stage']==a)
            self.assertEqual(row['manager_state'],'READY');self.assertEqual(row['state'],'AWAITING_INDEPENDENT_REVIEW')
            self.assertTrue(any('UNVERIFIED' in z or 'NO VERDICT' in z for z in row['reasons']))
            with self.assertRaises(ValueError):x.d.claim('one',3*S,head=st['head'])
    def test_prior_failed_claim_requires_explicit_bounded_repair(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(Path(tmp));s=x.snapshot();h=x.d.claim('one',3*S,head=s['head'])
            # Test-only synthetic *failure* terminal evidence, never a
            # successful/actual worker or fabricated production receipt.
            q=x.out/'terminal-report.json';q.write_text('fixture terminal, no process spawned');x.m.register('terminal','report',q.name)
            x.d.manager.finish(h['claim_id'],'one',error='fixture failed work',terminal_evidence=D.MG.fresh_ref(x.m,'terminal'),verify_terminal=lambda *_:True)
            st=x.d.status();self.assertEqual(next(y for y in st['queue'] if y['stage']==h['stage'])['state'],'REPAIR_REQUIRED')
            with self.assertRaises(ValueError):x.d.claim('one',3*S,head=st['head'])
            retry=x.d.claim('one',3*S,head=st['head'],stage=h['stage'],retry_claim=h['claim_id'],repair_reason='fixture scoped retry of failed metadata attempt')
            self.assertEqual(retry['ordinal'],2)
            q=x.out/'terminal-report2.json';q.write_text('fixture terminal second attempt '+retry['claim_id']);x.m.register('terminal2','report',q.name)
            x.d.manager.finish(retry['claim_id'],'one',error='fixture failed work twice',terminal_evidence=D.MG.fresh_ref(x.m,'terminal2'),verify_terminal=lambda *_:True)
            st=x.d.status();self.assertEqual(next(y for y in st['queue'] if y['stage']==h['stage'])['state'],'FAILED')
            with self.assertRaises(ValueError):x.d.claim('one',3*S,head=st['head'],retry_claim=retry['claim_id'],repair_reason='not an extra attempt')
    def test_two_original_projects_exact_missing_output_retake(self):
        for k in (0,1):
            with tempfile.TemporaryDirectory() as tmp:
                x=Case(Path(tmp),k);a,b,c=x.names;st=x.snapshot();first=x.d.claim('one',3*S,head=st['head'],stage=a)
                x.d.manager.begin(first['claim_id'],'one','fixture-attempt',D.MG.D.Snapshot(tuple(D.MG.D.Ref.from_dict(r) for r in first['snapshot']['refs']),first['snapshot']['policy_key']),first['definition_sha256'],S)
                q=x.out/'terminal.json';q.write_text('fixture exact terminal '+first['claim_id']);x.m.register('terminal','report',q.name)
                x.d.manager.finish(first['claim_id'],'one',error='fixture worker failed before output',terminal_evidence=D.MG.fresh_ref(x.m,'terminal'),verify_terminal=lambda *_:True)
                # Independent sibling may continue; descendant remains blocked.
                st=x.d.status();other=x.d.claim('two',3*S,head=st['head'],stage=c)
                report=x.d.retake_status(stage=a);task=report['execution_tasks'][0]
                self.assertTrue(task['actionable']);self.assertEqual(task['prior_attempt'],'fixture-attempt')
                self.assertIsNone(task['fault_location']);self.assertIsNone(task['outputs'][0]['current_registered'])
                self.assertEqual(task['outputs'][0]['id'],a+'-out');self.assertIn(b,task['impact']['declared_dependent_stages']);self.assertNotIn(c,task['impact']['affected_stages'])
                self.assertFalse(task['impact']['active_affected_stages'])
                with self.assertRaises(ValueError):x.d.claim_execution_retake(a,'0'*64,'one',3*S,head=report['head'])
                retry=x.d.claim_execution_retake(a,task['id'],'one',3*S,head=report['head'])
                self.assertEqual(retry['ordinal'],2);self.assertEqual(retry['execution_retake_scope']['id'],task['id'])
                self.assertEqual(retry['retry_history']['terminal']['id'],'terminal')
                binding=x.d.runner_binding([other,retry]);self.assertEqual(len(binding['preclaimed']),2);self.assertFalse(binding['may_execute'])
                bad=copy.deepcopy(retry);bad['retry_history']['terminal']['sha256']='0'*64
                with self.assertRaises(ValueError):x.d.runner_binding([bad])
                with self.assertRaises(ValueError):x.d.claim_execution_retake(a,task['id'],'one',3*S,head=report['head'])
    def test_stale_terminal_missing_evidence_is_not_retry(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(Path(tmp));st=x.snapshot();a=x.names[0];h=x.d.claim('one',3*S,head=st['head'],stage=a)
            p=x.out/'terminal.json';p.write_text('prior terminal');x.m.register('terminal','report',p.name)
            x.d.manager.finish(h['claim_id'],'one',error='test failure',terminal_evidence=D.MG.fresh_ref(x.m,'terminal'),verify_terminal=lambda *_:True)
            p.write_text('different terminal');x.m.register('terminal','report',p.name)
            report=x.d.retake_status(stage=a);t=report['execution_tasks'][0];self.assertFalse(t['actionable']);self.assertEqual(t['category'],'INDEPENDENT_TERMINAL_REAP_EVIDENCE_REQUIRED')
            with self.assertRaises(ValueError):x.d.claim_execution_retake(a,t['id'],'one',3*S,head=report['head'])
            self.assertEqual(len(x.d.manager.load()[1]['claims']),1)
    def test_expired_worker_not_reassigned_and_handoff_foreign(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(Path(tmp));s=x.snapshot();h=x.d.claim('one',3*S,head=s['head']);x.clock.n+=4*S
            st=x.d.status();r=next(y for y in st['queue'] if y['stage']==h['stage']);self.assertEqual(r['state'],'RECOVERY_REQUIRED')
            with self.assertRaises(ValueError):x.d.handoff(h['claim_id'],'one')
            with self.assertRaises(ValueError):x.d.handoff(h['claim_id'],'two')
            self.assertEqual(len(x.d.manager.load()[1]['claims']),1)
    def test_acoustic_review_refuses_unmanaged_or_wrong_kind(self):
        with tempfile.TemporaryDirectory() as tmp:
            x=Case(Path(tmp));s=x.snapshot()
            with self.assertRaises(ValueError):x.d.acoustic_review_status('foreign')
            source=next(i for i,(_,kind,_) in x.d.paths.items() if kind=='data')
            with self.assertRaisesRegex(ValueError,'editorial draft'):x.d.acoustic_review_status(source)
            self.assertEqual(x.d.status()['head'],s['head'])
if __name__=='__main__':unittest.main()
