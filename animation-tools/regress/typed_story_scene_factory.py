"""Actual factory graph and trusted worker replay, only disposable source data."""
import copy,os,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'regress'),str(ROOT/'studio'),str(ROOT)]
from regress.typed_story_scene_assembly import pair,A,B
from plan import story_scene_record as TA,story_scene_jobs_record as TJ,story_scene_join_record as TC,story_scene_asset_binding as AB,story_scene_assembly as SA,planner as PP,readings as RD
from studio import project_factory as PF,source_normalization as SN,reader_attestation as RA
from motion import worker as W
from manifest import Manifest
from gateset import Ctx
import keys
class Tests(unittest.TestCase):
    def test_two_actual_factory_typed_separate_scopes(self):
        self.factory_cases(False)
    def test_two_actual_factory_scene_asset_binding(self):
        self.factory_cases(True)
    def factory_cases(self,assets):
        from regress.layout_requirements import fixture
        from studio import studio_app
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
            if assets:
                assembly=SA.compile(S,R);rigs={};props={}
                for ix,scene in enumerate(assembly['scenes']):
                    folder=d/('numeric-fixture-'+str(ix));folder.mkdir();_,binding,pr,ss=fixture(scene['plan'],folder)
                    for i,k in binding['bindings'].items():
                        rig=W.exact_json(ss[k],'numeric exact source fixture');rig['character']=i
                        rigs.setdefault(i,W.canon(rig))
                    props.update(pr['props'])
                spec['typed_scene_assets']=dict(rigs={i:ref('rig-'+i+'.json',b) for i,b in rigs.items()},props=ref('intrinsic-props.json',dict(format='metric-prop-geometry-1',props=props)))
                # Missing/foreign source identity is refused at actual
                # factory, instead of a partial or hand-authored hash root.
                bad=copy.deepcopy(spec);bad['typed_scene_assets']['rigs'].pop(next(iter(rigs)))
                with self.assertRaisesRegex(ValueError,'source-identity keyed'):PF.create(W.canon(bad),W.sha(W.canon(bad)),d)

            # Foreign global layout/retime inputs are reported exactly and
            # never opened or treated as scene-local input. No media fixture.
            spec['metric_layout']=dict(path='/not-consumed/foreign.json',sha256='1'*64);spec['retime_narration']=True;spec['narration']=dict(opaque='not bound')
            raw=W.canon(spec);report=PF.create(raw,W.sha(raw),d);project=report['project'];stages={s['id']:s for s in project['stages']}
            self.assertEqual(report['capability']['scene_count'],2);self.assertEqual(set(report['unapplied_inputs']),{'metric_layout','narration','retime_narration'});self.assertEqual(report['unapplied_inputs']['metric_layout']['value'],spec['metric_layout'])
            self.assertFalse({'plan','original-plan','layout','stage','motion','camera'}&set(stages));self.assertEqual([k for k in stages if k in (TA.KIND,TJ.KIND,TC.KIND)],[TA.KIND,TJ.KIND,TC.KIND])
            requirements=report['capability']['source_asset_requirements']
            self.assertEqual({x['entity'] for x in requirements['actors']},{e['id'] for e in R['entities'] if e['kind']=='character'})
            self.assertEqual({x['entity'] for x in requirements['props']},{e['id'] for e in R['entities'] if e['kind']=='prop'})
            self.assertTrue(requirements['production_blocking'])
            if assets:
                self.assertEqual(report['capability']['source_asset_binding_stage'],AB.KIND);self.assertIn(AB.KIND,stages);self.assertTrue(stages[AB.KIND]['diagnostic'])
                studio_app.verify_data_graph(project)
                # Actual typed factory graph + DG local native declaration.
                # Static scope, not current registered metric/art authority.
                from plan import story_scene_native_candidate as NN,story_scene_jobs as SJ
                from studio import department_graph as DG,production_contract as PC
                local=assembly['scenes'][0];j=SJ.compile(S,R,assembly)['scenes'][0];K,B0,P0,ss=fixture(local['plan'],d/'numeric-fixture-0')
                local_rig_ids={k:'scene-rig-'+i for i,k in B0['bindings'].items()}
                for i,k in B0['bindings'].items():B0['rig_sha256'][k]=W.sha(rigs[i])
                packet=d/'local-scene-input.json';packet.write_bytes(W.canon(dict(format=NN.INPUT,jobs_sha256=report['capability']['source_asset_requirements']['jobs_sha256'],scene=j['scene'],job_sha256=j['job_sha256'],kit=K,binding=B0,props=P0,rigs=local_rig_ids,canvas=[160,120])))
                model=str(W.MODEL.resolve());local_src=dict(id='local-scene-data',department='intake',kind='data',files=[str(packet)],assets={str(packet):{'sha256':W.sha(packet.read_bytes()),'is':'diagnostic source fixture local scene packet'}})
                model_src=dict(id='scene-segment-model',department='intake',kind='data',files=[model],assets={model:{'sha256':W.sha(W.MODEL.read_bytes()),'is':'exact shipped model'}})
                base=copy.deepcopy(project);base['stages'] += [local_src,model_src]
                model_id=PF.RUN.stage_artifact_ids(model_src,d)[0];local_id=PF.RUN.stage_artifact_ids(local_src,d)[0]
                needs=[TJ.KIND,AB.KIND,local_src['id'],model_src['id'],*local_rig_ids.values()]
                selected=[TJ.KIND,AB.KIND,local_id,model_id,*local_rig_ids.values()]
                request=dict(id='local-native-stage',mode=NN.MODE,needs=needs,inputs=selected,params={'output_id':'native-scene-local'})
                declared=DG.extend(base,[request],d)['project'];pfile=d/'declared-native-project.json';pfile.write_bytes(W.canon(declared));PF.RUN.load(pfile,out)
                studio_app.verify_data_graph(declared)
                # Even an exact second AB producer with the same intrinsic
                # bytes cannot become a separate per-scene global source.
                alt=copy.deepcopy(stages[AB.KIND]);alt['id']='alias-assets-stage';alt['makes']=[AB.declaration('alias-assets')]
                tampered=copy.deepcopy(declared);tampered['stages'].append(alt)
                altreq=copy.deepcopy(request);altreq['id']='second-native-stage';altreq['needs']=[alt['id'] if x==AB.KIND else x for x in needs];altreq['inputs']=['alias-assets' if x==AB.KIND else x for x in selected];altreq['params']={'output_id':'second-native-scene'}
                with self.assertRaisesRegex(ValueError,'same source jobs and one shared'):DG.extend(tampered,[altreq],d)
                # Same kind but foreign source jobs, independently declared,
                # cannot satisfy the selected AB/current scene relationship.
                altjob=copy.deepcopy(stages[TJ.KIND]);altjob['id']='foreign-jobs-stage';altjob['makes']=[TJ.declaration('foreign-jobs')]
                wrong=copy.deepcopy(base);wrong['stages'].append(altjob)
                q=copy.deepcopy(request);q['needs']=['foreign-jobs-stage' if x==TJ.KIND else x for x in needs];q['inputs']=['foreign-jobs' if x==TJ.KIND else x for x in selected]
                with self.assertRaisesRegex(ValueError,'different source jobs'):DG.extend(wrong,[q],d)
                # Same source rig bytes under another generated artifact ID
                # are not the exact global selected intrinsic asset.
                rig_id=next(iter(local_rig_ids.values()));aliases=copy.deepcopy(stages[rig_id]);aliases['id']='foreign-rig-stage';aliases['makes']=[dict(id='foreign-rig',kind='skeleton',path='foreign-rig/skeleton.json')]
                wrong=copy.deepcopy(base);wrong['stages'].append(aliases)
                q=copy.deepcopy(request);q['needs']=['foreign-rig-stage' if x==rig_id else x for x in needs];q['inputs']=['foreign-rig' if x==rig_id else x for x in selected]
                with self.assertRaisesRegex(ValueError,'foreign rig outside shared'):DG.extend(wrong,[q],d)


            else:
                self.assertIsNone(report['capability']['source_asset_binding_stage']);self.assertNotIn(AB.KIND,stages)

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
            if assets:
                # Actual registered numeric source adoption, then trusted
                # ordinary AB coordinator. No additional source root/regrant.
                original_grant=copy.deepcopy(m.d['source'])
                for i in rigs:
                    rid='scene-rig-'+i;st=stages[rid];made=st['makes'][0];rawid='src:rig-'+i+'.json';raw=m.d['artifacts'][rawid]
                    snap=d/('adopt-'+i+'.json');snap.write_bytes(W.canon({rawid:dict(version=raw['version'],fingerprint=raw['fp'],sha256=raw['sha256'],path=str(m.file(rawid).resolve()),kind=raw['kind'],draft=raw['draft'],draws=raw.get('draws'),parents=raw['parents'])}))
                    folder=out/'.staging'/('fixture-'+str(os.getpid()))/(rid+'-1');folder.mkdir(parents=True)
                    PF.adopt(snap,rawid,raw['sha256'],'skeleton',folder)
                    f=out/made['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes((folder/PF.NAMES['skeleton']).read_bytes())
                    m.register(rid,'skeleton',str(f.relative_to(out)),parents=[rawid],draft=True)
                self.assertEqual(m.d['source'],original_grant);self.assertTrue(m.source_ok())
                st=stages[AB.KIND];made=st['makes'][0];folder=out/'.staging'/('fixture-'+str(os.getpid()))/'global-assets-1';folder.mkdir(parents=True)
                got=PF.RUN.coordinator_call(AB.MODE,m,project,st['inputs'],[],folder,declared=made);self.assertFalse(got['production_release'])
                raw=(folder/made['path']).read_bytes();f=out/made['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(raw);m.register(made['id'],AB.KIND,str(f.relative_to(out)),parents=st['inputs'],draft=True)
                c=Ctx(ROOT,project,f,m=m,id=made['id']);q=AB.gate(c);self.assertEqual([x['verdict'] for x in q],['PASS','NEEDS REVIEW'],q)
                a=W.exact_json(raw,'global binding');self.assertEqual(a['binding']['actors'],{i:W.sha(b) for i,b in rigs.items()})
                self.assertEqual(a['binding']['props'],{i:W.sha(W.canon(b)) for i,b in props.items()})
                self.assertEqual(m.d['source'],original_grant);self.assertTrue(a['production_blocking'])
                # Same source-root rig bytes, but forged binding hash must fail.
                bad=copy.deepcopy(a);bad['binding']['actors'][next(iter(rigs))]='1'*64;f.write_bytes(W.canon(bad)+b'\n');m.register(made['id'],AB.KIND,str(f.relative_to(out)),parents=st['inputs'],draft=True)
                self.assertEqual(AB.gate(c)[0]['verdict'],'FAIL')
                f.write_bytes(raw);m.register(made['id'],AB.KIND,str(f.relative_to(out)),parents=st['inputs'],draft=True)
                m.file('src:intrinsic-props.json').write_text('{}');self.assertEqual(AB.gate(c)[0]['verdict'],'FAIL')
            else:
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
