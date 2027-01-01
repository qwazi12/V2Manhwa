"""Actual factory graph and trusted worker replay, only disposable source data."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.typed_story_scene_assembly import pair,A,B
from plan import story_scene_record as TA,story_scene_jobs_record as TJ,story_scene_join_record as TC,planner as PP,readings as RD
from studio import project_factory as PF,source_normalization as SN,reader_attestation as RA
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import keys
class Tests(unittest.TestCase):
    def test_two_actual_factory_typed_separate_scopes(self):
        for n,text in enumerate((A,B)):
            tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);h=Path(tmp.name).resolve();d=h/'project';d.mkdir();out=d/'output';out.mkdir()
            trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
            S,R,C,files,reg=pair(text);P=PP.make(S,reading=R,delivery_rates=(24,48,60));rv=RD.review(P,people['reviewer'],'disposable exact independent source review')
            m=Manifest(out/'manifest.json',project='typed-factory-'+str(n),trust=trust)
            def ref(label,raw,registered=True):
                f=d/label;raw=raw if type(raw) is bytes else W.canon(raw);f.write_bytes(raw)
                if registered:m.register('src:'+label,'data',os.path.relpath(f,out),draft=False)
                return dict(path=str(f),sha256=W.sha(raw))
            spec=dict(format=PF.FORMAT,name=m.project,source=dict(format='typed-text',ref=ref('source.txt',text.encode())),fps=[24,48,60],derive_plan=True,reader_pair=dict(first=ref('first.json',files[0]),second=ref('second.json',files[1]),register=ref('register.json',reg)),reading_review=ref('review.json',rv))
            draft=PF.create(W.canon(spec),W.sha(W.canon(spec)),d);self.assertTrue(draft['project']['stages'][-3]['diagnostic']);self.assertTrue(next(st for st in draft['project']['stages'] if st['id']=='reading-normalization')['diagnostic'])
            att=RA.create(m,'src:source.txt','src:register.json',['src:first.json','src:second.json'],'src:review.json',[people['reader-a'],people['reader-b']],people['reviewer'])
            spec['reader_attestations']=ref('attest.json',att)
            # Foreign global layout/retime inputs are reported exactly and
            # never opened or treated as scene-local input. No media fixture.
            spec['metric_layout']=dict(path='/not-consumed/foreign.json',sha256='1'*64);spec['retime_narration']=True;spec['narration']=dict(opaque='not bound')
            raw=W.canon(spec);report=PF.create(raw,W.sha(raw),d);project=report['project'];stages={s['id']:s for s in project['stages']}
            self.assertEqual(report['capability']['scene_count'],2);self.assertEqual(set(report['unapplied_inputs']),{'metric_layout','narration','retime_narration'});self.assertEqual(report['unapplied_inputs']['metric_layout']['value'],spec['metric_layout'])
            self.assertFalse({'plan','original-plan','layout','stage','motion','camera'}&set(stages));self.assertEqual(list(stages)[-3:],[TA.KIND,TJ.KIND,TC.KIND])
            self.assertFalse(stages['source-normalization']['diagnostic']);self.assertFalse(stages['reading-normalization']['diagnostic'])
            self.assertTrue(all(stages[k]['diagnostic'] for k in (TA.KIND,TJ.KIND,TC.KIND)))
            supplied=copy.deepcopy(spec);supplied['derive_plan']=False;supplied['plan']=dict(path='/not-consumed/foreign-plan.json',sha256='2'*64)
            raw=W.canon(supplied);held=PF.create(raw,W.sha(raw),d);self.assertEqual(held['unapplied_inputs']['plan']['value'],supplied['plan']);self.assertNotIn('plan',held['stage_ids'])
            path=d/'factory-project.json';path.write_bytes(W.canon(project))
            # Actual ordinary runner project load once trusted routes are merged.
            if all(k in PF.RUN.PL.POLICY['gates'] for k in (TA.KIND,TJ.KIND,TC.KIND)):
                PF.RUN.load(path,out)
            m.source(project['source']['origin'],True,people['owner'])
            for i,module,mode in [('source-normalization',SN,'normalize-source'),('reading-normalization',SN,'normalize-reading'),(TA.KIND,TA,TA.MODE),(TJ.KIND,TJ,TJ.MODE),(TC.KIND,TC,TC.MODE)]:
                st=stages[i];made=st['makes'][0];folder=out/'.staging'/('fixture-'+str(os.getpid()))/(i+'-1');folder.mkdir(parents=True)
                if module==SN:SN.stage(m,ROOT,project,st['inputs'],[],folder,made,mode=mode,diagnostic=st['diagnostic'])
                else:module.stage_metadata(m,ROOT,project,st['inputs'],[],folder,made,mode=mode,diagnostic=True,code_only=False)
                f=out/made['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((folder/made['path']).read_bytes());m.register(made['id'],made['kind'],os.path.relpath(f,out),parents=st['inputs'],draft=st['diagnostic'])
                c=Ctx(ROOT,project,f,m=m,id=made['id'])
                gate=SN.source_gate if i=='source-normalization' else SN.reading_gate if i=='reading-normalization' else module.gate
                self.assertEqual([r['verdict'] for r in gate(c)],['PASS'] if i=='source-normalization' else ['PASS','PASS'] if i=='reading-normalization' else ['PASS','NEEDS REVIEW'],gate(c))
                if module==SN:
                    import gateset as GS,policy as PL
                    findings=GS.run_gates(m,made['id'],PL.POLICY,c)
                    self.assertTrue(findings and all(v=='PASS' for v in findings.values()),findings)
            m.file('src:source.txt').write_text(text+' ');self.assertEqual(TC.gate(c)[0]['verdict'],'FAIL')
    def test_single_world_factory_unchanged(self):
        from source_profile_routes import Tests as Fixture
        f=Fixture();f.setUp();self.addCleanup(f.doCleanups);path,ids=f.source_fixture()
        # Existing single-world independent source/reader with explicit
        # derive-plan follows legacy diagnostic ordinary plan branch.
        refs={s['id']:dict(path=s['files'][0],sha256=s['assets'][s['files'][0]]['sha256']) for s in W.exact_json(path.read_bytes(),'fixture')['stages'] if 'files' in s}
        spec=dict(format=PF.FORMAT,name='single',source=dict(format='typed-text',ref=refs['source']),fps=[24,48,60],derive_plan=True,reader_pair={k:refs[k] for k in ('first','second','register')},reading_review=refs['review'])
        raw=W.canon(spec);r=PF.create(raw,W.sha(raw),f.home);self.assertIn('plan',r['stage_ids']);self.assertNotIn(TA.KIND,r['stage_ids']);self.assertNotIn('unapplied_inputs',r);self.assertTrue(next(s for s in r['project']['stages'] if s['id']=='plan')['diagnostic'])
if __name__=='__main__':unittest.main(verbosity=2)
