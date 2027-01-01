"""Actual ordinary source scene sound work using disposable source review fixture.
No media, actual credentials, audio generation or renderer."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT/'regress'),str(ROOT)]
from typed_story_scene_assembly import pair,B
from regress.layout_requirements import fixture
from plan import story_scene_record as SR,story_scene_jobs_record as JR,story_scene_join_record as JOIN,story_scene_native_candidate as N,story_scene_asset_binding as AB,story_scene_assembly as SA,story_scene_jobs as J,planner as PP,readings as RD
from studio import source_normalization as SN,reader_attestation as RA,run as RUN,department_graph as DG,policy as PL
from finish import source_scene_sound_record as SS
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import keys
class Tests(unittest.TestCase):
    def test_registered_scene_sound_work(self):
        with tempfile.TemporaryDirectory() as td:
            h=Path(td).resolve();d=h/'project';d.mkdir()
            trust,people=keys.make(h/'keys',{'owner':'owner','reader-a':'reader','reader-b':'reader','reviewer':'reviewer'})
            src,R,C,files,reg=pair(B);P=PP.make(src,reading=R,delivery_rates=(24,48,60));review=RD.review(P,people['reviewer'],'disposable independent source review')
            m=Manifest(d/'manifest.json',project='scene-sound-work-fixture',trust=trust);project=dict(name=m.project,source=dict(origin='disposable original fixture'),fps=[24,48,60],stages=[])
            def put(i,k,b,parents=(),draft=False,path=None):
                f=d/(path or (i+('.txt' if i=='source' else '.json')));f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b if type(b) is bytes else W.canon(b)+b'\n');m.register(i,k,f.relative_to(d).as_posix(),parents=parents,draft=draft);return Ctx(ROOT,project,f,m=m,id=i)
            put('source','data',B.encode());put('reader-a','data',files[0]);put('reader-b','data',files[1]);put('register','data',reg);put('review','data',review)
            att=RA.create(m,'source','register',['reader-a','reader-b'],'review',[people['reader-a'],people['reader-b']],people['reviewer']);put('accountability','data',att)
            ss=SN.derive_source(SN._rows(m,['source']),'source');put('story','story-source',ss,['source'])
            ins=['source','story','reader-a','reader-b','register','review','accountability'];rr=SN.derive_reading(SN._rows(m,ins),'source','story',['reader-a','reader-b'],'register','review');put('reading','story-reading',rr,ins)
            assembly=SA.compile(ss,rr);roster=J.compile(ss,rr,assembly)
            world=[];global_rigs={};global_props={}
            for i,scene in enumerate(assembly['scenes']):
                fdir=h/('fixture-'+str(i));fdir.mkdir();kit,binding,props,rigs=fixture(scene['plan'],fdir);world.append((kit,binding,props,rigs))
                for who,k in binding['bindings'].items():
                    q=W.exact_json(rigs[k],'source rig');q['character']=who;global_rigs.setdefault(who,W.canon(q))
                global_props.update(props['props'])
            global_ids=[]
            for who,b in global_rigs.items():
                rid='source-rig-'+who;put(rid,'skeleton',b,draft=True);global_ids.append(rid)
            put('global-props','data',dict(format='metric-prop-geometry-1',props=global_props))
            per=[]
            for ix,(scene,job,(kit,binding,props,rigs)) in enumerate(zip(assembly['scenes'],roster['scenes'],world)):
                ids={k:'source-rig-'+who for who,k in binding['bindings'].items()}
                for who,k in binding['bindings'].items():binding['rig_sha256'][k]=W.sha(global_rigs[who])
                local='local-input-'+str(ix)
                data=dict(format=N.INPUT,jobs_sha256=roster['roster_sha256'],scene=scene['id'],job_sha256=job['job_sha256'],kit=kit,binding=binding,props=props,rigs=ids,canvas=[160,120]);put(local,'data',data);per.append((local,list(ids.values())))
            m.register('model','data',str(W.MODEL.resolve()),draft=False)
            project['stages'].append(dict(id='segment-model',department='intake',kind='data',files=[str(W.MODEL.resolve())]))
            ai='src:audio-intent.json'
            put(ai,'audio-intent',dict(format='audio-intent-1',narration='wordless',effects=True,reason='disposable no-media local clock control'),path='audio-intent.json')
            project['stages'].append(dict(id='global-intent',department='sound',kind='audio-intent',files=['audio-intent.json']))
            m.source(project['source']['origin'],True,people['owner'])
            def declare(i,mod,parents,dept):
                made=mod.declaration(i);st=dict(id=i+'-stage',department=dept,run=['{py}',mod.WORKER,mod.MODE],diagnostic=True,inputs=parents,guard_inputs=[],makes=[made]);project['stages'].append(st)
                self.assertEqual(RUN.coordinator_mode(st),mod.MODE);self.assertFalse(RUN.media_stage(st))
                return made
            def stage(i,mod,parents,dept):
                made=declare(i,mod,parents,dept);out=d/'.staging'/('fixture-'+str(os.getpid()))/(i+'-1');out.mkdir(parents=True)
                z=RUN.coordinator_call(mod.MODE,m,project,parents,[],out,declared=made);self.assertFalse(z['production_release'])
                good=(out/made['path']).read_bytes();path=str(Path('.store')/(i+'-stage')/'fixture-generation'/made['path']);return put(i,mod.KIND,good,parents,draft=True,path=path)
            stage('assembly',SR,['story','reading'],'planning');stage('jobs',JR,['assembly'],'planning')
            stage('join',JOIN,['jobs'],'planning');stage('global-assets',AB,['jobs','global-props',*global_ids],'planning')
            ns=[]
            for i,(local,rigids) in enumerate(per):
                nid='native-'+str(i);stage(nid,N,['jobs',local,'model','global-assets',*rigids],'motion');ns.append(nid)
            roles=['join',ai,*ns];made=declare('scene-sound',SS,roles,'sound')
            out=d/'.staging'/('fixture-'+str(os.getpid()))/'scene-sound-1';out.mkdir(parents=True)
            z=RUN.coordinator_call(SS.MODE,m,project,roles,[],out,declared=made);self.assertFalse(z['media_authorized']);self.assertFalse(z['production_release'])
            good=(out/made['path']).read_bytes();path=str(Path('.store')/'scene-sound-stage'/'fixture-generation'/made['path']);ctx=put('scene-sound',SS.KIND,good,roles,draft=True,path=path)
            q=SS.gate(ctx);self.assertEqual([x['verdict'] for x in q],['PASS','NEEDS REVIEW'],q)
            work=W.exact_json(good,'scene sound work')['work'];self.assertEqual(len(work['scenes']),2);self.assertFalse(work['actual_narration_verified']);self.assertFalse(work['production_eligible'])
            self.assertFalse(work['cuts'][0]['prior_bed_reused']);self.assertIsNone(work['cuts'][0]['acoustic_continuity'])
            self.assertIn(SS.KIND,PL.POLICY['internal']);self.assertEqual(PL.POLICY['gates'][SS.KIND][SS.KIND],SS.RULES)
            # Wrong exact scene order is rejected even if declared and all
            # actual role records individually current.
            old=project['stages'][-1];old['inputs']=['join',ai,*reversed(ns)]
            wrong=d/'.staging'/('fixture-'+str(os.getpid()))/'scene-sound-2';wrong.mkdir(parents=True)
            with self.assertRaisesRegex(ValueError,'foreign local native candidate'):RUN.coordinator_call(SS.MODE,m,project,old['inputs'],[],wrong,declared=made)
            self.assertFalse((wrong/made['path']).exists());old['inputs']=roles
            # Draft output cannot be silently promoted. Actual observer,
            # narration, asset and source sound approvals remain separate.
            bad=put('scene-sound',SS.KIND,good,roles,draft=False,path=path);self.assertEqual(SS.gate(bad)[0]['verdict'],'FAIL')
    def test_static_role_declaration(self):
        self.assertTrue(SS.roles([JOIN.KIND,'audio-intent',N.KIND,N.KIND]))
        self.assertFalse(SS.roles([JOIN.KIND,'audio-intent',N.KIND]))
        self.assertFalse(SS.roles([JOIN.KIND,'audio-intent','audio-intent',N.KIND,N.KIND]))
        declared=dict(run=['{py}',SS.WORKER,SS.MODE],diagnostic=True,inputs=['j','a','n1','n2'],makes=[SS.declaration('work')])
        self.assertEqual(RUN.coordinator_mode(declared),SS.MODE);self.assertFalse(RUN.media_stage(declared))
        for bad in (dict(declared,diagnostic=False),dict(declared,guard_inputs=['hidden']),dict(declared,inputs=['j','a','n1','n1'])):
            with self.assertRaises(ValueError):RUN.coordinator_mode(bad)
        # A kind-shaped fake producer cannot be promoted by the Desk graph.
        with tempfile.TemporaryDirectory() as td:
            home=Path(td).resolve()
            (home/"audio-intent.json").write_text("{}")
            project=dict(name='untrusted scene source graph',fps=[24,48,60],stages=[
                dict(id='join',department='planning',needs=[],run=['{py}','fixture.py'],makes=[dict(id='j',kind=JOIN.KIND,path='j.json')]),
                dict(id='intent',department='sound',kind='audio-intent',files=['audio-intent.json']),
                *[dict(id='native-'+str(i),department='motion',needs=[],run=['{py}','fixture.py'],makes=[dict(id='n'+str(i),kind=N.KIND,path='n'+str(i)+'.json')]) for i in (1,2)]])
            request=dict(id='work',mode=SS.MODE,needs=['join','intent','native-1','native-2'],inputs=['j','src:audio-intent.json','n1','n2'],params=dict(output_id='work'))
            with self.assertRaisesRegex(ValueError,'typed scene.*trusted'):DG.extend(project,[request],home)
if __name__=='__main__':unittest.main(verbosity=2)
