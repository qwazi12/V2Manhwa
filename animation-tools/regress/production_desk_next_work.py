"""Actual read-only Desk department recommendations, disposable data only."""
import contextlib,copy,io,json,os,sys,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from studio import production_desk as DESK,department_work_roster_record as DR,department_work_roster as DW,source_normalization as SN,reader_attestation as RA,plan_compilation as AP
from regress import department_resolver as FIX
from regress.department_work_roster import pair,profile
from plan import planner as PP,readings as RD
from motion import worker as W
import manifest as MF
class Tests(unittest.TestCase):
    def desk(self,f):
        m=f.m;d=f.home;P=f.p;z=W.exact_json(m.file(DR.KIND).read_bytes(),'exact department roster')['roster'];profile=z['profile']
        P['source'].setdefault('note','data-only disposable fixture');P['render_mode']=profile['render_mode']
        source=z['known_context']['source-normalized']['id'];src=[i for i in SN._direct(m,source) if m.d['artifacts'][i]['kind']=='data'][0]
        p=d/'project.json';p.write_bytes(W.canon(P));ps=W.sha(p.read_bytes())
        scope=dict(format=DESK.PC.FORMAT,project=P['name'],project_sha256=ps,source_mode=profile['source_mode'],source_sha256=m.d['artifacts'][src]['sha256'],audio_mode=profile['audio_mode'],character_mode=profile['character_mode'],render_mode=profile['render_mode'],sound_mode=profile['sound_mode'],cast=sorted({i for s in z['scenes'] for i in s['actors']}),rates=profile['rates'],bindings={'source':[f.owner[src]],'typed-scene-department-roster' if len(z['scenes'])>1 else 'department-work-roster':[DR.KIND]},auxiliary=[])
        sp=d/'scope.json';sp.write_bytes(W.canon(scope));ss=W.sha(sp.read_bytes())
        jobs={st['id']:dict(department=st['department'],capabilities=['metadata-review'],resources={'cpu':1},quote_micro=0,credits_units=0,estimated_wall_ns=10**9,priority=50,work_mode='CODE_ONLY') for st in P['stages'] if 'run' in st};departments={v['department']:1 for v in jobs.values()}
        conf=dict(format=DESK.FORMAT,project_sha256=ps,scope_sha256=ss,budget=dict(cap_micro=0,wall_ns=10**12),departments=departments,workers={'reviewer':dict(departments=sorted(departments),capabilities=['metadata-review'],slots=1,no_paid=True)},quotas={'workers':1,'cpu':1},jobs=jobs)
        cp=d/'desk-config.json';cp.write_bytes(W.canon(conf));cs=W.sha(cp.read_bytes());desk=DESK.Desk(p,f.out,sp,ss,cp,cs);desk.manager.initialize(desk.plan)
        return desk,[str(p),str(f.out),str(sp),ss,str(cp),cs]
    def read(self,desk,*,cli=None):
        paths=[desk.project_file,desk.scope_path,desk.config_path,desk.journal,desk.manifest_path];before={p:p.read_bytes() for p in paths}
        if cli:
            p,out,s,ss,c,cs=cli;stdout=io.StringIO()
            with contextlib.redirect_stdout(stdout):
                result=DESK.main(['--project',p,'--out',out,'--scope',s,'--scope-sha256',ss,'--config',c,'--config-sha256',cs,'next-work','--artifact',DR.KIND])
            self.assertEqual(result,0);r=json.loads(stdout.getvalue())
        else:r=desk.next_work_status(DR.KIND)
        self.assertEqual(before,{p:p.read_bytes() for p in paths});self.assertFalse(r['execution_authorized']);self.assertFalse(r['lease_created']);self.assertFalse(r['release'])
        self.assertEqual(r['authority'],'READ_ONLY_NEXT_WORK_RECOMMENDATIONS_NO_PROJECT_OR_MANAGER_MUTATION')
        self.assertRaises(ValueError,desk.next_work_status,'foreign-artifact')
        return r
    def rebuild_roster(self,f):
        m=f.m;s=next(st for st in f.p['stages'] if st['id']==DR.KIND);made=s['makes'][0];folder=f.out/'.staging'/('fixture-'+str(os.getpid()))/'desk-rebuild-1';folder.mkdir(parents=True)
        DR.stage_metadata(m,ROOT,f.p,s['inputs'],[],folder,made,code_only=False);p=f.out/made['path'];p.write_bytes((folder/made['path']).read_bytes());m.register(DR.KIND,DR.KIND,made['path'],parents=s['inputs'],draft=True)
    def test_actual_witnessed_ordinary_recommendation(self):
        f=FIX.Tests();self.addCleanup(f.doCleanups);f.test_actual_current_metadata_declaration()
        # Previous adversarial fixture intentionally changed only the source
        # file. Restore exact bytes and reauthorize full disposable scope;
        # rebuild current roster rather than pretending old scope still valid.
        f.m.file('src:source.txt').write_bytes(b'In a station, a clerk waits.');f.grant();self.rebuild_roster(f)
        with patch.object(MF.SG,'TRUST',Path(f.trust)):
            desk,args=self.desk(f);z=self.read(desk);self.assertTrue(any(x['role']=='source-continuity-requirements' for x in z['recommendations']),z['state'])
            self.assertNotIn('source-continuity-requirements',{s['id'] for s in desk.P['stages']})
            # Fresh-process witness semantics: exact existing approval record
            # alone cannot create a recommendation. Exercise explicit CLI.
            import gateset as GS
            with patch.object(GS,'witness',lambda _m:lambda *_:None):
                z=self.read(desk,cli=args);self.assertFalse(z['recommendations'])
    def test_unrelated_prop_and_projected_multilocation(self):
        f=FIX.Tests();self.addCleanup(f.doCleanups);f.setup();m=f.m;text,S,R,files,reg=pair(True);P=PP.make(S,reading=R,delivery_rates=(24,48,60));review=RD.review(P,f.people['reader'],'disposable exact independent review')
        s=f.source('source',text.encode());f.raw_stage('source',[s]);ai=[f.source('reader-'+str(i),v) for i,v in enumerate(files)];f.raw_stage('reader-first',[ai[0]]);f.raw_stage('reader-second',[ai[1]])
        rg=f.source('register',reg);f.raw_stage('register',[rg]);rr=f.source('review',review);f.raw_stage('review',[rr]);att=RA.create(m,s,rg,ai,rr,[f.people['reader-a'],f.people['reader-b']],f.people['reader']);at=f.source('attest',att);f.raw_stage('attest',[at]);f.grant()
        n=f.artifact('story-source','story-source',SN.derive_source(SN._rows(m,[s]),s),[s],'normalize-source','studio/source_normalization.py','intake');ids=[s,n,*ai,rg,rr,at]
        normalized=SN.derive_reading(SN._rows(m,ids),s,n,ai,rg,rr);r=f.artifact('story-reading','story-reading',normalized,ids,'normalize-reading','studio/source_normalization.py','planning');plan=AP.compile_semantics(S,normalized,f.p);p=f.artifact('plan','plan-2',plan,[*ids,r],'compile-plan','studio/source_normalization.py','planning',draft=True)
        pr=f.source('profile',profile(S,normalized,plan['plan_sha256'],True));f.raw_stage('work-profile',[pr]);f.grant()
        made=DR.declaration(DR.KIND);selected=[n,r,p,pr];f.p['stages'].append(dict(id=DR.KIND,department='planning',needs=[f.owner[j] for j in selected],inputs=selected,run=['{py}',DR.WORKER,DR.MODE],diagnostic=True,makes=[made]))
        folder=f.out/'.staging'/('fixture-'+str(os.getpid()))/'initial-roster-1';folder.mkdir(parents=True);DR.stage_metadata(m,ROOT,f.p,selected,[],folder,made,code_only=False);file=f.out/made['path'];file.parent.mkdir(parents=True,exist_ok=True);file.write_bytes((folder/made['path']).read_bytes());m.register(DR.KIND,DR.KIND,made['path'],parents=selected,draft=True)
        with patch.object(MF.SG,'TRUST',Path(f.trust)):
            desk,_=self.desk(f);z=self.read(desk);self.assertFalse(z['recommendations']);roles={x['role']:x for x in z['scenes'][0]['roles']};self.assertIn('ordinary-prop-render-candidate',roles);self.assertNotEqual(roles['plan']['state'],'CURRENT_COMPATIBLE')
        f=FIX.Tests();self.addCleanup(f.doCleanups);f.test_multiscene_has_no_global_role_adoption()
        with patch.object(MF.SG,'TRUST',Path(f.trust)):
            desk,_=self.desk(f);z=self.read(desk);self.assertFalse(z['recommendations']);self.assertEqual(len(z['scenes']),2);self.assertTrue(all(r['state']=='SCENE_LOCAL_ADOPTION_REQUIRED' for s in z['scenes'] for r in s['roles']))
if __name__=='__main__':unittest.main(verbosity=2)
