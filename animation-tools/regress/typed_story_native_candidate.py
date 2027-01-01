"""Two unrelated source projects, actual native numerical worker and replay.
Disposable test sources, keys and rig/calibration data only; no media.
"""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.typed_story_scene_assembly import pair,A,B
from regress.layout_requirements import fixture
from plan import story_scene_record as SR,story_scene_jobs_record as JR,story_scene_native_candidate as N,story_scene_assembly as SA,story_scene_jobs as J,planner as PP,readings as RD
from studio import source_normalization as SN,reader_attestation as RA,run as RUN,department_graph as DG,policy as PL
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import keys
class Tests(unittest.TestCase):
    def test_ordinary_local_native_route(self):
        for n,text in enumerate((A,B)):
            tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);h=Path(tmp.name).resolve();d=h/'project';d.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
            src,R,C,files,reg=pair(text);P=PP.make(src,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable independent source review')
            m=Manifest(d/'manifest.json',project='native-test-'+str(n),trust=trust);project=dict(name=m.project,source=dict(origin='disposable story fixture'),fps=[24,48,60],stages=[])
            def put(i,k,b,parents=(),guards=(),draft=False):
                p=d/(i+('.txt' if i=='source' else '.json'));p.write_bytes(b if type(b) is bytes else W.canon(b)+b'\n');m.register(i,k,p.name,parents=parents,guard_parents=guards,draft=draft);return Ctx(ROOT,project,p,m=m,id=i)
            put('source','data',text.encode());put('reader-a','data',files[0]);put('reader-b','data',files[1]);put('register','data',reg);put('review','data',review)
            att=RA.create(m,'source','register',['reader-a','reader-b'],'review',[people['reader-a'],people['reader-b']],people['reviewer']);put('accountability','data',att)
            ss=SN.derive_source(SN._rows(m,['source']),'source');c=put('story','story-source',ss,['source'])
            ins=['source','story','reader-a','reader-b','register','review','accountability'];rr=SN.derive_reading(SN._rows(m,ins),'source','story',['reader-a','reader-b'],'register','review');put('reading','story-reading',rr,ins)
            assembly=SA.compile(ss,rr);roster=J.compile(ss,rr,assembly);s=assembly['scenes'][n];job=roster['scenes'][n];work=h/'fixtures';work.mkdir();kit,binding,props,rigs=fixture(s['plan'],work);rig_ids={k:'local-'+k for k in rigs}
            for k,v in rigs.items():put(rig_ids[k],'skeleton',v,draft=True)
            data=dict(format=N.INPUT,jobs_sha256=roster['roster_sha256'],scene=s['id'],job_sha256=job['job_sha256'],kit=kit,binding=binding,props=props,rigs=rig_ids,canvas=[160,120]);put('local-input','data',data);put('wrong-input','data',dict(data,scene=roster['scenes'][1-n]['scene']))
            put('foreign-model','data',W.MODEL.read_bytes());m.register('model','data',str(W.MODEL.resolve()),draft=False);project['stages'].append(dict(id='segment-model',department='intake',kind='data',files=[str(W.MODEL.resolve())]))
            # Both packet and rig roots exist before fixture grant. No actual
            # owner credentials or source permission are used in these tests.
            m.source(project['source']['origin'],True,people['owner'])
            for i,mod,parents in [('assembly',SR,['story','reading']),('jobs',JR,['assembly']),('native',N,['jobs','local-input','model',*rig_ids.values()])]:
                made=mod.declaration(i);stage=dict(id=i+'-stage',department='motion' if mod==N else 'planning',run=['{py}',mod.WORKER,mod.MODE],diagnostic=True,inputs=parents,guard_inputs=[],makes=[made]);project['stages'].append(stage)
                self.assertEqual(RUN.coordinator_mode(stage),mod.MODE);self.assertFalse(RUN.media_stage(stage))
                out=d/'.staging'/('fixture-'+str(os.getpid()))/(i+'-1');out.mkdir(parents=True)
                r=RUN.coordinator_call(mod.MODE,m,project,parents,[],out,declared=made);self.assertFalse(r['production_release'])
                good=(out/made['path']).read_bytes();path=str(Path('.store')/(i+'-stage')/'fixture-generation'/made['path']) if mod==N else made['path'];f=d/path;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(good);m.register(i,mod.KIND,path,parents=parents,draft=True);c=Ctx(ROOT,project,f,m=m,id=i)
                q=mod.gate(c);self.assertEqual([x['verdict'] for x in q],['PASS','NEEDS REVIEW'],q)
            z=W.exact_json(good,'native candidate');self.assertEqual(z['scene'],job['scene']);self.assertEqual(z['motion']['samples_n'],job['local_native_samples']);self.assertEqual(z['editorial_window'],job['window']);self.assertEqual(set(z['motion']['skeletons']),set(job['actor_ids']));self.assertTrue(z['production_blocking'])
            # Ordinary release policy mapping sees the real gate, not generic
            # data PASS. A false production promotion is directly rejected.
            import gateset as GS
            self.assertIn(N.KIND,PL.POLICY['internal']);self.assertIn(N.KIND,GS.ROUTES[N.KIND]);self.assertEqual(PL.POLICY['gates'][N.KIND][N.KIND],N.RULES)
            # Same actual native output but a wrong current source-local input
            # (before any fixture grant change) must fail for the scene scope.
            md=N.declaration('wrong-native');pd=['jobs','wrong-input','model',*rig_ids.values()]
            project['stages'].append(dict(id='wrong-native-stage',department='motion',run=['{py}',N.WORKER,N.MODE],diagnostic=True,inputs=pd,guard_inputs=[],makes=[md]))
            wrong=d/'.staging'/('fixture-'+str(os.getpid()))/'wrong-native-1';wrong.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError,'local job identity differs'):RUN.coordinator_call(N.MODE,m,project,pd,[],wrong,declared=md)
            self.assertFalse((wrong/md['path']).exists())
            md=N.declaration('foreign-model-native');pd=['jobs','local-input','foreign-model',*rig_ids.values()];project['stages'].append(dict(id='foreign-model-native-stage',department='motion',run=['{py}',N.WORKER,N.MODE],diagnostic=True,inputs=pd,guard_inputs=[],makes=[md]))
            fm=d/'.staging'/('fixture-'+str(os.getpid()))/'foreign-model-1';fm.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError,'exact shipped segment model'):RUN.coordinator_call(N.MODE,m,project,pd,[],fm,declared=md)
            self.assertFalse((fm/md['path']).exists())
            bad=put('native',N.KIND,good,parents,draft=True);self.assertEqual(N.gate(bad)[0]['verdict'],'FAIL')
            bad=put('native',N.KIND,good,parents,draft=False);self.assertEqual(N.gate(bad)[0]['verdict'],'FAIL')
            # Deliberate exact source packet substitution, with freshly scoped
            # fixture grant: still cannot change the selected job identity.
            data['scene']=roster['scenes'][1-n]['scene'];put('local-input','data',data);put('wrong-input','data',dict(data,scene=roster['scenes'][1-n]['scene']));m.source(project['source']['origin'],True,people['owner'])
            # Source grant change invalidates the exact prior job replay. The
            # native output must be refused rather than silently adopting it.
            c=put('native',N.KIND,good,parents,draft=True);self.assertEqual(N.gate(c)[0]['verdict'],'FAIL')
        self.assertFalse(N.roles([JR.KIND,'data','skeleton']))
if __name__=='__main__':unittest.main(verbosity=2)
