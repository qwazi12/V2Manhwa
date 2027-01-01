"""Registered original source and actual accountable independent comparison.

Disposable source/reader/reviewer keys only; source and reading are ordinary
non-draft normalized metadata. The generated separate local plans are draft.
No media, provider, artwork or actual owner release.
"""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.typed_story_scene_assembly import pair,A,B
from plan import story_scene_jobs_record as JR,story_scene_jobs as J,story_scene_record as SR,story_scene_assembly as SA,planner as PP,readings as RD
from studio import source_normalization as SN,reader_attestation as RA
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import keys
class Tests(unittest.TestCase):
    def test_registered_independent_source_scene_jobs(self):
        for n,text in enumerate((A,B)):
            tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);h=Path(tmp.name).resolve();d=h/'project';d.mkdir();trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
            src,R,C,files,reg=pair(text);P=PP.make(src,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable independent original scene source review only')
            m=Manifest(d/'manifest.json',project='typed-scene-source-'+str(n),trust=trust);project=dict(name=m.project,source=dict(origin='disposable exact story'),fps=[24,48,60],stages=[])
            def put(i,k,b,parents=(),guards=(),draft=False):
                p=d/(i+('.txt' if i=='source' else '.json'));p.write_bytes(b if type(b) is bytes else W.canon(b)+b'\n');m.register(i,k,p.name,parents=parents,guard_parents=guards,draft=draft);return Ctx(ROOT,project,p,m=m,id=i)
            put('source','data',text.encode());put('reader-a','data',files[0]);put('reader-b','data',files[1]);put('register','data',reg);put('review','data',review)
            att=RA.create(m,'source','register',['reader-a','reader-b'],'review',[people['reader-a'],people['reader-b']],people['reviewer']);put('accountability','data',att);m.source(project['source']['origin'],True,people['owner'])
            c=put('story','story-source',SN.derive_source(SN._rows(m,['source']),'source'),['source']);self.assertEqual(SN.source_gate(c)[0]['verdict'],'PASS')
            ins=['source','story','reader-a','reader-b','register','review','accountability'];normalized=SN.derive_reading(SN._rows(m,ins),'source','story',['reader-a','reader-b'],'register','review')
            c=put('reading','story-reading',normalized,ins);self.assertEqual([q['verdict'] for q in SN.reading_gate(c)],['PASS','PASS'],SN.reading_gate(c))
            made=SR.declaration('assembly');stage=dict(id='assembly-stage',department='planning',run=['{py}',SR.WORKER,SR.MODE],diagnostic=True,inputs=['story','reading'],guard_inputs=[],makes=[made]);project['stages'].append(stage)
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'assembly-1';out.mkdir(parents=True)
            r=SR.stage_metadata(m,ROOT,project,['story','reading'],[],out,made,mode=SR.MODE,diagnostic=True,code_only=False);self.assertFalse(r['production_release'])
            c=put('assembly',SR.KIND,(out/made['path']).read_bytes(),['story','reading'],draft=True);q=SR.gate(c);self.assertEqual([x['verdict'] for x in q],['PASS','NEEDS REVIEW'],q);z=W.exact_json(c.file.read_bytes(),'typed story scene assembly')
            self.assertEqual(z['assembly'],SA.compile(src,normalized));self.assertTrue(z['production_blocking']);self.assertEqual(len(z['assembly']['scenes']),2)
            made=JR.declaration('jobs');project['stages'].append(dict(id='jobs-stage',department='planning',run=['{py}',JR.WORKER,JR.MODE],diagnostic=True,inputs=['assembly'],guard_inputs=[],makes=[made]))
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'jobs-1';out.mkdir(parents=True)
            JR.stage_metadata(m,ROOT,project,['assembly'],[],out,made,mode=JR.MODE,diagnostic=True,code_only=False)
            good=(out/made['path']).read_bytes();c=put('jobs',JR.KIND,good,['assembly'],draft=True)
            self.assertEqual([x['verdict'] for x in JR.gate(c)],['PASS','NEEDS REVIEW'],JR.gate(c))
            data=W.exact_json(good,'jobs')
            data['roster']['scenes'][0]['actor_ids'].pop();bad=put('jobs',JR.KIND,data,['assembly'],draft=True);self.assertEqual(JR.gate(bad)[0]['verdict'],'FAIL')
            bad=put('jobs',JR.KIND,good,[],guards=['assembly'],draft=True);self.assertEqual(JR.gate(bad)[0]['verdict'],'FAIL')
            bad=put('jobs',JR.KIND,good,['assembly'],draft=False);self.assertEqual(JR.gate(bad)[0]['verdict'],'FAIL')
            c=put('jobs',JR.KIND,good,['assembly'],draft=True);m.file('source').write_bytes(text.encode()+b' ');self.assertEqual(JR.gate(c)[0]['verdict'],'FAIL')
    def test_local_stage_rosters(self):
        from regress.layout_requirements import fixture
        for text in (A,B):
            S,R,*_=pair(text);a=SA.compile(S,R);r=J.compile(S,R,a)
            self.assertEqual(len(r['scenes']),2)
            for j,s in zip(r['scenes'],a['scenes']):
                with tempfile.TemporaryDirectory() as t:
                    K,B0,P,ss=fixture(s['plan'],Path(t))
                    result=J.stage_candidate(S,R,a,r,s['id'],W.canon(K),W.canon(B0),W.canon(P),ss)
                    self.assertEqual(result['stage']['samples_n'],j['local_native_samples'])
                    bad=copy.deepcopy(result['stage']);bad['people'].pop()
                    self.assertRaisesRegex(ValueError,'local metric replay',J.stage_candidate,S,R,a,r,s['id'],W.canon(K),W.canon(B0),W.canon(P),ss,stage=bad)
                    bad=copy.deepcopy(ss);bad['foreign']=next(iter(ss.values()))
                    self.assertRaisesRegex(ValueError,'skeleton roster',J.stage_candidate,S,R,a,r,s['id'],W.canon(K),W.canon(B0),W.canon(P),bad)
            for key in ('source_units','source_events','actor_ids','prop_ids'):
                bad=copy.deepcopy(r);bad['scenes'][0][key].append('foreign')
                self.assertRaises(ValueError,J.verify,S,R,a,bad)
            self.assertEqual(r['transitions'],a['transitions'])
            self.assertEqual(r['narration'],a['narration'])
if __name__=='__main__':unittest.main(verbosity=2)
