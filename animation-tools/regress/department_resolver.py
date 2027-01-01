"""Current registered actual source protocol and fixed metadata declaration.
No provider, generated art/audio/video, lease or release.
"""
import copy,sys,tempfile,unittest,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import department_resolver as D,department_work_roster as DW,department_work_roster_record as DR,reader_work_orders as RO,reader_commit_reveal as RC,reader_attestation as RA,source_normalization as SN,plan_compilation as AP,policy as PL
from plan import story,planner as PP,readings as RD,schema as X
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import gateset as GS,keys
class Tests(unittest.TestCase):
    def setup(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);h=Path(t.name).resolve();self.home=h/'project';self.home.mkdir();self.out=self.home/'out';self.out.mkdir();trust,self.people=keys.make(h/'keys',{'owner':'owner','reader':'reviewer','reader-a':'reader','reader-b':'reader'})
        self.trust=trust;self.m=Manifest(self.out/'manifest.json',project='department-resolver-fixture',trust=trust);self.p=dict(name=self.m.project,source=dict(origin='disposable source'),fps=[24,48,60],stages=[]);self.raw={};self.owner={}
    def source(self,i,v):
        b=v if type(v) is bytes else W.canon(v);f=self.home/(i+('.txt' if i=='source' else '.json'));f.write_bytes(b);a='src:'+f.name
        self.m.register(a,'data',str(f),draft=False);self.raw[a]=str(f);return a
    def raw_stage(self,role,ids):
        self.p['stages'].append(dict(id=role,department='intake',kind='data',files=[self.raw[i] for i in ids],assets={self.raw[i]:dict(sha256=W.sha(self.m.file(i).read_bytes()),**{'is':'exact disposable registered source'}) for i in ids}))
        self.owner.update({i:role for i in ids})
    def artifact(self,i,k,v,parents,mode,worker,department,*,draft=False,path=None):
        path=path or i+'.json';p=self.out/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v if type(v) is bytes else W.canon(v)+b'\n');self.m.register(i,k,path,parents=parents,draft=draft)
        self.p['stages'].append(dict(id=i,department=department,needs=list(dict.fromkeys(self.owner[j] for j in parents)),inputs=parents,run=['{py}',worker,mode],diagnostic=draft,makes=[dict(id=i,kind=k,path=path)]));self.owner[i]=i
        return i
    def ctx(self,i):return Ctx(ROOT,self.p,self.m.file(i),m=self.m,id=i)
    def grant(self):self.m.source(self.p['source']['origin'],True,self.people['owner']);self.assertTrue(self.m.source_ok())
    def witness(self,i):
        from unittest.mock import patch
        import manifest as MF
        with patch.object(MF.SG,'TRUST',Path(self.trust)):q=GS.run_gates(self.m,i,PL.POLICY,self.ctx(i))
        self.assertTrue(q and all(x=='PASS' for x in q.values()),(q,self.m.findings(i,'plan') if 'plan' in q else []))
    def test_actual_current_metadata_declaration(self):
        self.setup();m=self.m;text='In a station, a clerk waits.'
        s=self.source('source',text.encode());self.raw_stage('source',[s]);ro=self.source('reader-roster',dict(format=RO.ROSTER,readers=[dict(principal='reader-a',kind='person'),dict(principal='reader-b',kind='person')]));self.raw_stage('reader-roster',[ro]);self.grant()
        S=SN.derive_source(SN._rows(m,[s]),s);n=self.artifact('story-source','story-source',S,[s],'normalize-source','studio/source_normalization.py','intake');ctx=self.ctx(n)
        order=RO.derive(ctx,m,SN._rows(m,[s,n,ro]),diagnostic=False);o=self.artifact(RO.KIND,RO.KIND,order,[s,n,ro],RO.KIND,'studio/source_normalization.py','intake')
        raws={};commits=[]
        for p,j in zip('ab',order['jobs']):
            r=W.canon(dict(format=RD.FORMAT,reader=j['reader'],kind=j['kind'],recorded_as='live',made_at=RC.now(),source_sha256=W.sha(text.encode()),records=[dict(id=p+'place',type='entity',unit='000_001',quote='a station',what='place',name='station'),dict(id=p+'actor',type='entity',unit='000_001',quote='a clerk',what='person',name='clerk'),dict(id=p+'event',type='event',unit='000_001',quote='waits',actor=p+'actor',verb='wait',places=[['in',p+'place']])]))
            raws[j['id']]=r;commits.append(RC.sign_for_test_or_explicit_reader(RC.signing_commitment(self.ctx(o),m,o,j['id'],W.sha(r)),self.people[j['reader']],'commitment'))
        ci=[self.source('commit-'+str(i),v) for i,v in enumerate(commits)];self.raw_stage('reader-commitment-documents',ci);self.grant()
        accepted=RC.now();pair=RC.commitment_set(self.ctx(o),m,o,ci,accepted_at=accepted,checked_at=RC.now(),ledger=dict(m.ledger()));pi=self.artifact(RC.COMMIT_SET,RC.COMMIT_SET,pair,[o,*ci],RC.COMMIT_SET,'studio/reader_commit_reveal.py','intake');self.witness(pi);m.keep_events()
        reveals=[RC.sign_for_test_or_explicit_reader(RC.signing_reveal(self.ctx(pi),m,pi,j['id']),self.people[j['reader']],'reveal') for j in order['jobs']]
        ri=[self.source('reveal-'+str(i),v) for i,v in enumerate(reveals)];self.raw_stage('reader-reveal-documents',ri)
        ai=[self.source('response-'+str(i),raws[j['id']]) for i,j in enumerate(order['jobs'])]
        self.raw_stage('reader-first',[ai[0]]);self.raw_stage('reader-second',[ai[1]]);self.grant()
        d,reg,C=RC.revealed_pair(self.ctx(pi),m,pi,ri,ai,accepted_at=RC.now(),checked_at=RC.now(),ledger=dict(m.ledger()));rv=self.artifact(RC.REVEAL_SET,RC.REVEAL_SET,d,[pi,*ri,*ai],RC.REVEAL_SET,'studio/reader_commit_reveal.py','intake');self.witness(rv);m.keep_events()
        rg=self.artifact(RC.REGISTER_KIND,RC.REGISTER_KIND,reg,[rv],RC.REGISTER_KIND,'studio/reader_commit_reveal.py','intake');cp=self.artifact(RC.COMPARISON_KIND,RC.COMPARISON_KIND,C,[rv],RC.COMPARISON_KIND,'studio/reader_commit_reveal.py','intake')
        P=PP.make(S,reading=C['reading'],delivery_rates=(24,48,60));review=RD.review(P,self.people['reader'],'exact independent disposable semantic review');rr=self.source('review',review);self.raw_stage('reader-review',[rr]);self.grant()
        binding=RC.binding(self.ctx(o),m,o,rv,rg,cp,ai);att=RA.create(m,s,rg,ai,rr,[self.people['reader-a'],self.people['reader-b']],self.people['reader'],work_order=o,protocol=binding,ctx=self.ctx(o));at=self.source('attest',att);self.raw_stage('reader-attestations',[at]);self.grant()
        ids=[s,n,o,*ai,rr,at,rv,rg,cp];_,R=SN._reading_proof(self.ctx(n),m,SN._rows(m,ids),diagnostic=False);r=self.artifact('story-reading','story-reading',R,ids,'normalize-reading','studio/source_normalization.py','planning')
        plan=AP.derive(self.ctx(r),m,SN._rows(m,[*ids,r]),diagnostic=False);p=self.artifact('plan','plan-2',plan,[*ids,r],'compile-plan','studio/source_normalization.py','planning')
        profile=dict(format=DW.PROFILE,source_sha256=S['sha256'],reading_sha256=X.sha(R),plan_scope_sha256=plan['plan_sha256'],source_mode='typed-text',audio_mode='wordless',character_mode='native-generated',render_mode='bloodshot',sound_mode='procedural',rates=[24,48,60]);pr=self.source('profile',profile);self.raw_stage('work-profile',[pr]);self.grant()
        # Current exact registered work roster using its actual trusted worker.
        made=DR.declaration(DR.KIND);selected=[n,r,p,pr];self.p['stages'].append(dict(id=DR.KIND,department='planning',needs=[self.owner[j] for j in selected],inputs=selected,run=['{py}',DR.WORKER,DR.MODE],diagnostic=True,makes=[made]))
        folder=self.out/'.staging'/('fixture-'+str(os.getpid()))/'roster-1';folder.mkdir(parents=True);DR.stage_metadata(m,ROOT,self.p,selected,[],folder,made,code_only=False)
        f=self.out/made['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((folder/made['path']).read_bytes());m.register(DR.KIND,DR.KIND,made['path'],parents=selected,draft=True)
        for i in [n,o,pi,rv,rg,cp,r,p]:self.witness(i)
        z=D.resolve(self.ctx(DR.KIND),self.home);rows={x['role']:x for x in z['scenes'][0]['roles']}
        for k in ('source','source-normalized','reader-first','reader-second','reader-commitment-set','reader-reveal-set','reading-comparison','plan'):
            self.assertEqual(rows[k]['state'],'CURRENT_COMPATIBLE',rows[k])
        self.assertEqual(rows['source-continuity-requirements']['state'],'METADATA_DECLARATION_ONLY',rows['source-continuity-requirements'])
        self.assertTrue(any(x['role']=='source-continuity-requirements' for x in z['proposed']));self.assertFalse(z['execution_authorized']);self.assertNotIn('source-continuity-requirements',m.d['artifacts'])
        self.assertEqual(z['scenes'][0]['seat_force_scope']['status'],DW.SEAT_NO)
        self.assertTrue(all(rows[k]['state']==DW.SEAT_NO and not rows[k]['missing'] and rows[k]['request'] is None for k in DW.SEAT_ROLES))
        self.assertEqual(z['scenes'][0]['turn_force_scope']['status'],DW.TURN_NO)
        self.assertTrue(all(rows[k]['state']==DW.TURN_NO and not rows[k]['missing'] and rows[k]['request'] is None for k in DW.TURN_ROLES))
        self.assertNotIn(DW.TURN_AUTHORITY,rows['camera']['missing'])
        # A declared authority is not proof and must not be silently dropped
        # on a no-turn source. This invalid declaration is never executed.
        from motion import grounded_turn_force_authority as TF
        bad=copy.deepcopy(self.p);bad['stages'].append(dict(id='foreign-turn-authority',department='motion',needs=[self.owner[p]],inputs=[p],run=['{py}',TF.WORKER,TF.KIND],makes=[TF.declaration(TF.KIND,'foreign-turn-authority')]))
        held=D.resolve(Ctx(ROOT,bad,m.file(DR.KIND),m=m,id=DR.KIND),self.home)
        self.assertEqual(held['scenes'][0]['turn_force_scope']['status'],DW.TURN_FOREIGN)
        force=next(x for x in held['scenes'][0]['roles'] if x['role']==TF.KIND)
        self.assertEqual(force['state'],DW.TURN_FOREIGN);self.assertFalse(force['bindings']);self.assertIsNone(force['request'])
        from motion import seat_cycle_force_work as SF
        bad=copy.deepcopy(self.p);bad['stages'].append(dict(id='foreign-seat-work',department='motion',needs=[self.owner[p]],inputs=[p],run=['{py}',SF.WORKER,SF.KIND],makes=[SF.declaration('foreign-seat-work')],diagnostic=True))
        held=D.resolve(Ctx(ROOT,bad,m.file(DR.KIND),m=m,id=DR.KIND),self.home)
        self.assertEqual(held['scenes'][0]['seat_force_scope']['status'],DW.SEAT_FOREIGN)
        seat=next(x for x in held['scenes'][0]['roles'] if x['role']==SF.KIND)
        self.assertEqual(seat['state'],DW.SEAT_FOREIGN);self.assertFalse(seat['bindings']);self.assertIsNone(seat['request'])

        self.assertEqual(rows['adaptive-kit']['state'],'MISSING_SOURCE_INPUT');self.assertIsNone(rows['adaptive-kit']['request'])
        # A recorded PASS is not a fresh-process witness; no ready
        # declaration with an unwitnessed approval, even if bytes still match.
        from unittest.mock import patch
        with patch.object(GS,'witness',lambda _m:lambda *_:None):
            stale=D.resolve(self.ctx(DR.KIND),self.home)
        pr0=next(x for x in stale['scenes'][0]['roles'] if x['role']=='plan')
        self.assertEqual(pr0['state'],'BOUND_NEEDS_REVIEW')
        self.assertTrue(any('UNVERIFIED' in x for x in pr0['blockers']))
        self.assertFalse(stale['proposed'])
        # Foreign generic data in a layout department cannot become a
        # sufficient adaptive kit by kind or label. No manifest mutation or
        # source authorization was issued for this unregistered declaration.
        foreign=self.home/'foreign-kit.json';foreign.write_text('{}');bad=copy.deepcopy(self.p);bad['stages'].append(dict(id='adaptive-kit-foreign',department='layout',kind='data',files=[str(foreign)],assets={str(foreign):{'sha256':W.sha(foreign.read_bytes()),'is':'unrelated fixture input'}}))
        extra=D.resolve(Ctx(ROOT,bad,m.file(DR.KIND),m=m,id=DR.KIND),self.home)
        row=next(x for x in extra['scenes'][0]['roles'] if x['role']=='adaptive-kit');self.assertFalse(row['bindings']);self.assertIsNone(row['request'])
        # Actual fixed trusted source metadata coordinator accepts generated
        # declaration and current independent plan witness. No media stage.
        from world import continuity_record as CR
        st=next(s for s in z['project']['stages'] if s['id']=='source-continuity-requirements');made=st['makes'][0]
        folder=self.out/'.staging'/('fixture-'+str(os.getpid()))/'requirements-1';folder.mkdir(parents=True)
        CR.stage_metadata(m,ROOT,z['project'],st['inputs'],st.get('guard_inputs',[]),folder,made,mode=CR.SOURCE_REQUIREMENTS,code_only=False)
        self.assertTrue((folder/made['path']).is_file());self.assertNotIn(made['id'],m.d['artifacts'])
        # Foreign duplicate stage declarations with same output ID refuse;
        # changed original source data invalidate entire exact roster.
        bad=copy.deepcopy(self.p);bad['stages'].append(copy.deepcopy(bad['stages'][0]));c=Ctx(ROOT,bad,m.file(DR.KIND),m=m,id=DR.KIND);self.assertRaises(ValueError,D.resolve,c,self.home)
        m.file(s).write_bytes(text.encode()+b' ');self.assertRaises(ValueError,D.resolve,self.ctx(DR.KIND),self.home)
    def test_multiscene_has_no_global_role_adoption(self):
        from regress.typed_story_scene_assembly import B
        self.multiscene(B,False)
    def test_multiscene_source_first_operator(self):
        from regress.typed_story_scene_assembly import A,B
        for text in (A,B):self.multiscene(text,True)
    def multiscene(self,text,authority):
        from regress.typed_story_scene_assembly import pair
        from plan import story_scene_assembly as SA,story_scene_jobs as SJ,story_scene_join as SC,story_scene_record as TA,story_scene_jobs_record as TJ,story_scene_join_record as TC
        from series import scene_asset_source as SAS,original_source_record as OS
        self.setup();m=self.m
        if authority:self.p['source']['origin']=OS.ORIGIN
        S,R,C,files,reg=pair(text);P=PP.make(S,reading=R,delivery_rates=(24,48,60));review=RD.review(P,self.people['reader'],'exact independent disposable source review')
        s=self.source('source',text.encode());self.raw_stage('source',[s]);ai=[self.source('reader-'+str(i),v) for i,v in enumerate(files)];self.raw_stage('reader-first',[ai[0]]);self.raw_stage('reader-second',[ai[1]])
        rg=self.source('register',reg);self.raw_stage('register',[rg]);rr=self.source('review',review);self.raw_stage('review',[rr]);att=RA.create(m,s,rg,ai,rr,[self.people['reader-a'],self.people['reader-b']],self.people['reader']);at=self.source('attestation',att);self.raw_stage('attestation',[at]);self.grant()
        n=self.artifact('story-source','story-source',SN.derive_source(SN._rows(m,[s]),s),[s],'normalize-source','studio/source_normalization.py','intake');ids=[s,n,*ai,rg,rr,at]
        normalized=SN.derive_reading(SN._rows(m,ids),s,n,ai,rg,rr);r=self.artifact('story-reading','story-reading',normalized,ids,'normalize-reading','studio/source_normalization.py','planning')
        a=SA.compile(S,normalized);j=SJ.compile(S,normalized,a);join=SC.compile(S,normalized,a,j)
        pr=self.source('profile',dict(format=DW.PROFILE,source_sha256=S['sha256'],reading_sha256=X.sha(normalized),plan_scope_sha256=join['join_sha256'],source_mode='typed-text',audio_mode='wordless',character_mode='native-generated',render_mode='ordinary-prop',sound_mode='procedural',rates=[24,48,60]));self.raw_stage('work-profile',[pr]);self.grant()
        for module,selected in [(TA,[n,r]),(TJ,[TA.KIND]),(TC,[TJ.KIND]),(DR,[TC.KIND,pr])]:
            made=module.declaration(module.KIND);self.p['stages'].append(dict(id=module.KIND,department='planning',needs=[self.owner[i] for i in selected],inputs=selected,diagnostic=True,run=['{py}',module.WORKER,module.MODE],makes=[made]));folder=self.out/'.staging'/('fixture-'+str(os.getpid()))/(module.KIND+'-1');folder.mkdir(parents=True)
            module.stage_metadata(m,ROOT,self.p,selected,[],folder,made,code_only=False);f=self.out/made['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((folder/made['path']).read_bytes());m.register(module.KIND,module.KIND,made['path'],parents=selected,draft=True);self.owner[module.KIND]=module.KIND
        self.witness(n);self.witness(r)
        before=copy.deepcopy(m.d);z=D.resolve(self.ctx(DR.KIND),self.home);self.assertEqual(len(z['scenes']),2);self.assertTrue(all(r['state']=='SCENE_LOCAL_ADOPTION_REQUIRED' and not r['bindings'] for s in z['scenes'] for r in s['roles']))
        self.assertEqual(before,m.d);global_rows={q['role']:q for q in z['global_scene_source_work']}
        if not authority:
            self.assertFalse(z['proposed']);self.assertTrue(all(x['state']=='EXACT_ORIGINAL_SOURCE_RIGHTS_REQUIRED' for x in global_rows.values()));return
        self.assertEqual(global_rows[SAS.SOURCE]['state'],'METADATA_DECLARATION_ONLY');self.assertEqual(global_rows[SAS.WORK]['state'],'WAIT_CURRENT_SOURCE_AUTHORITY')
        # An already signed exact original source grant can support a proposed
        # project-origin alignment; does not edit project or source grant.
        stale_project=copy.deepcopy(self.p);stale_project['source']['origin']='old generic project source label'
        aligned=D.resolve(Ctx(ROOT,stale_project,m.file(DR.KIND),m=m,id=DR.KIND),self.home)
        self.assertEqual(aligned['project_scope_alignment']['to_origin'],OS.ORIGIN)
        self.assertEqual(aligned['project']['source']['origin'],OS.ORIGIN)
        self.assertEqual([x['role'] for x in aligned['proposed']],[SAS.SOURCE])
        self.assertFalse(aligned['project_scope_alignment']['source_grant_changed']);self.assertEqual(before,m.d)
        self.assertEqual(stale_project['source']['origin'],'old generic project source label')

        self.assertEqual([x['role'] for x in z['proposed']],[SAS.SOURCE]);self.assertFalse(z['execution_authorized']);self.assertNotIn(SAS.SOURCE,m.d['artifacts'])
        from unittest.mock import patch
        with patch.object(GS,'witness',lambda _m:lambda *_:None):
            held=D.resolve(self.ctx(DR.KIND),self.home)
        self.assertFalse(held['proposed']);self.assertEqual(held['global_scene_source_work'][0]['state'],'BOUND_NEEDS_REVIEW')
        # Explicitly adopt the proposed metadata graph in the fixture only;
        # actual source work stage remains independent current gate replay.
        for mode in SAS.MODES:
            self.p=z['project'];st=self.p['stages'][-1];self.assertEqual(st['id'],mode);made=st['makes'][0]
            folder=self.out/'.staging'/('fixture-'+str(os.getpid()))/(mode+'-1');folder.mkdir(parents=True)
            SAS.stage_metadata(m,ROOT,self.p,st['inputs'],[],folder,made,mode=mode,code_only=False)
            f=self.out/made['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((folder/made['path']).read_bytes());m.register(mode,mode,made['path'],parents=st['inputs'],draft=False);self.owner[mode]=mode;self.witness(mode)
            z=D.resolve(self.ctx(DR.KIND),self.home);self.assertEqual(z['global_scene_source_work'][0]['state'],'CURRENT_COMPATIBLE')
            if mode==SAS.SOURCE:self.assertEqual([x['role'] for x in z['proposed']],[SAS.WORK])
            else:
                self.assertFalse(z['proposed']);self.assertEqual(z['global_scene_source_work'][1]['state'],'CURRENT_COMPATIBLE')
                self.assertTrue(all(x['state']=='SCENE_LOCAL_ADOPTION_REQUIRED' for s in z['scenes'] for x in s['roles']))
        # Current non-draft source/work artifacts do not establish any
        # approved actor adoption, rig calibration or physical scene state.
        self.assertFalse(z['execution_authorized']);self.assertTrue(z['production_blocking'])
if __name__=='__main__':unittest.main(verbosity=2)
