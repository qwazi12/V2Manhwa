"""Pure contract/route metadata tests. No worker, provider, renderer, media or
source authorization. Fixture projects contain declared source/command names,
not executed commands or image/audio bytes."""
import copy,json,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'finish')]
import render
from finish import native_guides
sys.modules['native_guides']=native_guides
import policy as PL,gateset as GS
import production_contract as P
import production_preflight as PF

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.base=Path(self.tmp.name).resolve();self.policy=PL.POLICY;self.routes=GS.ROUTES
        self.req=P.requirements('typed-text','spoken',['hero','friend'],[24,48,60]);self.project,self.scope=self.fixture()
    def tearDown(self):self.tmp.cleanup()
    def fixture(self):
        sound_mode=getattr(self,'sound_mode','procedural');render_mode=getattr(self,'render_mode','bloodshot');rates=getattr(self,'rates',[24,48,60]);cast=getattr(self,'cast',['hero','friend']);source_mode=getattr(self,'source_mode','typed-text');audio_mode=getattr(self,'audio_mode','spoken')
        extra={'optical-actor-coverage':('actor-raster',),'optical-actor-depth':('actor-raster',),'optical-occlusion':('actor-raster','optical-actor-coverage','optical-actor-depth')} if render_mode=='optical' else {}
        if 'ambient-response-request' in self.req:
            for role in ('sound-editorial','sound-procurement','reviewed-sfx-binding'):
                if role in self.req:extra[role]=(*extra.get(role,()),'air-spec','air-tracks','ambient-response-request')
        ids={r:'s-'+r.replace('@','-') for r in self.req};order=[];seen=set()
        def visit(i):
            if i in seen:return
            v=self.req[i]
            for d in v.direct+v.ancestors+v.any_direct+v.any_ancestors+v.guard_direct+extra.get(i,()):visit(d)
            seen.add(i);order.append(i)
        for role in self.req:visit(role)
        from studio import optical_profile as OPT
        stages=[];bindings={};source=P.sha(b'synthetic text');skip={'optical-camera-intent','optical-calibrated-view-job','optical-calibrated-view-delivery','optical-calibrated-view-intent','optical-calibrated-pose-view','optical-calibrated-reference-intent','optical-actor-reference',OPT.SSV.KIND,OPT.SSV.INTENT} if render_mode=='optical' else OPT.SHARED_METRIC_ROLES
        for role in order:
            if role in skip:continue
            v=self.req[role];i=ids[role];bindings[role]=[i]
            st=dict(id=i,department=v.department)
            if v.mode=='source' or (v.mode=='supplied' and v.kinds[0][0] in set(self.policy['raw'])|set(self.policy.get('given',[]))):
                k,n=v.kinds[0];self.assertEqual(n,1)
                suffix='.png' if render_mode=='optical' and role in ('optical-source-delivery','optical-mask-delivery') else '.json'
                f=str(self.base/(i+suffix));st.update(files=[f],kind=k,assets={f:{'sha256':source if role=='source' else 'a'*64,'is':'fixture metadata'}})
            else:
                deps=list(dict.fromkeys([ids[x] for x in v.direct+v.ancestors+v.any_direct+v.any_ancestors+v.guard_direct+extra.get(role,()) if x not in skip]))
                if source_mode=='chapter-package' and role in ('source-normalized','series-research'):
                    # Canonical chapter panels are ancestors through the exact
                    # selected chapter-source-record, not extra direct inputs.
                    deps.remove(ids['chapter-panels'])
                if role=='art-authorization':deps.remove(ids['art-executor-attestation']) # independent attestation is readiness ancestor, not selected seventh role
                cmd=v.workers[0] if v.workers else 'studio/run.py'
                out=[]
                for k,n in v.kinds:
                    for j in range(n):
                        name=['effects.wav','voice.wav','mix.wav'][j] if role=='sound-worker' and k in ('sound-worker-pcm','local-sfx-stem-pcm') else f'{k}-{j}.json'
                        o=dict(id=i+'-'+k+'-'+str(j),kind=k,path=i+'/'+name)
                        if v.rate is not None and k not in P.RAW:o['fps']=v.rate
                        out.append(o)
                st.update(needs=deps,run=['{py}',cmd,'{inputs}','{stage}'],makes=out,diagnostic=v.mode=='diagnostic')
                mode=P.expected_coordinator(role,sound_mode,audio_mode,source_mode=source_mode,render_mode=render_mode)
                if render_mode=='optical':
                    from studio import optical_profile as OPT
                    for x in out:
                        if x['kind'] in OPT.SCOPED:x.update(fps=rates[0],shot='sample',frames=[0,0])
                if mode is not None:
                    st['run']=['{py}',cmd,'plan' if mode=='local-sfx-plan' else 'build' if mode=='reviewed-sfx-binding' else mode];o=st['makes'][0]
                    if render_mode=='optical' and mode in OPT.WORKERS:
                        from studio import department_graph as DG
                        params=dict(output_id=o['id'])
                        if v.rate is not None:params['fps']=v.rate
                        if mode in OPT.SCOPED:
                            params.update(fps=rates[0],shot='sample',i=0)
                            if mode==OPT.O.MASK:params['draws']=dict(actor=cast[0],side='C',part='head',item='f'*64)
                            if mode==OPT.O.PLATE:params['frame']=0
                            if mode in OPT.M.MODES:params['logical']='all' if mode in (OPT.EV.KIND,OPT.N.KIND) else 'part' if mode in (OPT.N.COVER,OPT.N.DEPTH) else '__background__'
                        worker,dept,st['makes']=DG.declaration(mode,i,params)
                    elif mode=='renderer-profile-recommendation':
                        from studio import renderer_profile_advice as RA
                        st['makes']=[RA.declaration(o['id'])]
                    elif mode=='department-work-roster':
                        from studio import department_work_roster_record as DWR
                        st['makes']=[DWR.declaration(o['id'])]
                    elif mode in ('typed-story-scene-assembly','typed-story-scene-jobs','typed-story-scene-join'):
                        from plan import story_scene_record as SR,story_scene_jobs_record as SJ,story_scene_join_record as SC
                        st['makes']=[{'typed-story-scene-assembly':SR,'typed-story-scene-jobs':SJ,'typed-story-scene-join':SC}[mode].declaration(o['id'])]
                    elif mode=='bloodshot-backend':o['path']='bloodshot-backend.json'
                    elif mode=='environment-light-design':o['path']='environment-light-design.json'
                    elif mode in ('precipitation-authoring','precipitation-spec','precipitation-tracks','precipitation-exposure'):
                        from world import precipitation_coordinator as PP
                        st['makes']=[PP.declaration(mode,o['id'])]
                    elif mode=='approved-render-request':o['path']='approved-render-request.json'
                    elif mode=='series-research':
                        from series import research_record as SR
                        o['path']=SR.PATH
                        if role=='prior-series-research':o.update(id='prior-series-research',path='prior-series-research.json')
                    elif mode=='chapter-current-source-replay': o.update(id='prior-chapter-source-record' if role=='prior-chapter-source-context' else o['id'],path='prior-chapter-source-record.json' if role=='prior-chapter-source-context' else 'chapter-source-record.json')
                    elif mode in ('chapter-source-integrity','series-research-continuity'):o['path']=mode+'.json'
                    elif mode in ('historical-environment-source-proof','historical-environment-candidate','historical-environment-readoption'):
                        from assets import environment_reuse_catalog as ER
                        st['makes']=[ER.declaration(mode,o['id'])]
                    elif mode=='approved-chapter-coverage':
                        from series import approved_chapter_coverage as AC
                        st['makes']=[AC.declaration(o['id'])]
                    elif mode in ('normalize-source','normalize-reading','compile-plan'):
                        from studio import source_normalization as SN
                        o['path']=SN.MODES[mode][1]
                    elif mode in ('narration-set','reviewed-narration-timing','reviewed-narration-plan'):

                        from narration import reviewed_coordinator as NRC
                        o['path']=NRC.MODES[mode][1]
                    elif mode in ('jobs','returns'):o['path']='production-cel-'+mode+'.json'
                    elif mode in ('native-render-visible-mask','native-render-amodal-job','native-render-amodal-mask','native-render-empty-plate'):
                        from render import native_render_media_worker as NM
                        sc=dict(candidate={'id':'fixture-render','version':1,'fingerprint':'a'*64,'sha256':'b'*64},rate='24',n=0,i=0,shot='S',logical={'hand':dict(kind='part',actor='hero',side='L',part='hand')})
                        st['makes']=[NM.declaration(mode,o['id'],sc,'empty-plate' if mode==NM.NA.PLATE else 'hand')]
                    elif mode in ('native-cel-picture-observation','native-cel-sequence-observation'):
                        from finish import cel_independent_observer as IO
                        st['makes']=[IO.declaration(mode,o['id'],P.sha(b'fixture-paint') if mode==IO.OBS else None)]
                    elif mode in ('production-cel-raw','production-cel-delivery','production-cel-painted','production-cel-transparent'):
                        from finish import production_cel_delivery as CD
                        job=None if mode==CD.DELIVERY else dict(id=P.sha(('fixture-transparent' if mode==CD.TRANSPARENT else 'fixture-paint').encode()),actor='hero',side='L',part='hand',shot='S',i=0)
                        st['makes']=[CD.declaration(mode,o['id'],job)]
                    elif mode=='raster':
                        o['id']='native-raster-'+P.sha(role.encode());o['path']='rasters/'+o['id']+'.png'
                    elif mode=='ledger':o['path']='native-layer-ledger.json'
                    elif mode=='candidate':o['path']='candidate/render-candidate.json'
                    elif mode=='sound-stems':
                        from finish import sound_coordinator as SC
                        names=iter(('effects.wav','voice.wav','mix.wav'))
                        for a in st['makes']:
                            name=next(names) if a['kind']=='sound-worker-pcm' else 'soundtrack.json' if a['kind']=='soundtrack' else 'sound-worker-report.json'
                            a['path']='sound/worker/'+name
                    elif mode=='sound-master':o['path']='sound/master/sound-master.json'
                    elif mode=='local-sfx-duck-intent':
                        from finish import local_sfx_ducking as D
                        o['path']=D.PATH
                    elif mode=='sound-procurement':o['path']='sound-procurement.json'
                    elif mode=='sound-delivery-credit-work':
                        from finish import sound_delivery_credit as SDC
                        o['path']=SDC.PATH
                    elif mode=='reviewed-sfx-binding':o['path']='sound/reviewed-bindings/reviewed-sfx-binding.json'
                    elif mode=='local-sfx-plan':o['path']='sound/local-mix-plan/local-sfx-mix-plan.json'
                    elif mode=='local-stems':
                        names=iter(('effects.wav','voice.wav','mix.wav'))
                        for a in st['makes']:
                            name=next(names) if a['kind']=='local-sfx-stem-pcm' else 'local-sfx-stem-report.json'
                            a['path']='sound/local-stems/'+name
                    elif mode=='local-master':o['path']='sound/local-master/local-sfx-master.json'
                    elif mode in ('native-render-visible-acquisition','native-render-frame-observation'):
                        o.update(path=mode+'.json',fps=24,shot='S',frames=[0,1])
                    elif mode=='ordinary-auxiliary-recipe':o['path']='ordinary-auxiliary-recipe.json'
                    elif mode=='ordinary-auxiliary-paint':o['path']='ordinary-auxiliary-paint.png'
                    elif mode=='visual-video':o['path']=f'visual-{v.rate}.mov'
                    elif mode=='observed-render':o['path']='observed-render.json'
                    elif mode=='semantic-review-job-set':o['path']=f'semantic-review-{v.rate}.json'
                    elif mode=='intent':o['path']=f'mux-intents/{v.rate}/final-mux-intent.json'
                    elif mode=='master':o['path']=f'masters/{v.rate}/master.mov'
                    if mode not in ('jobs','returns'):
                        allout=[o for d in deps for z in stages if z['id']==d for o in P.source_outputs(z,self.base,self.policy,ROOT)]
                        guardstage={ids[x] for x in v.guard_direct}
                        if mode=='approved-render-request' and 'cel-returns' not in v.guard_direct:guardstage.update(ids[x] for x in v.ancestors if x not in v.direct)
                        guardids={o['id'] for z in stages if z['id'] in guardstage for o in P.source_outputs(z,self.base,self.policy,ROOT)}
                        if mode in ('intent','master'):
                            guardids.update(o['id'] for o in allout if o['kind']=='soundtrack' or (o['kind'] in ('sound-worker-pcm','local-sfx-stem-pcm') and not o['path'].endswith('/mix.wav')))
                        if render_mode=='optical' and mode in OPT.WORKERS:
                            orders={OPT.OP.RAW:['renderrequest','bloodshotlayers',OPT.N.KIND,'world-source-evidence',OPT.OP.DELIVERY],OPT.Q.SOURCE:['renderrequest','bloodshotlayers','plan-2','shot-plan','world-source-evidence',OPT.N.KIND,OPT.L.KIND,OPT.OP.RAW,OPT.OP.INTENT],OPT.Q.EXECUTION:['renderrequest',OPT.Q.SOURCE,'bloodshot-executable',OPT.OP.BACKEND],OPT.Q.REVIEW:OPT.OR.ROLES,OPT.Q.KIND:OPT.Q.ROLES,OPT.OR.ADMISSION:OPT.OR.ADMISSION_ROLES,OPT.O.KIND:OPT.O.BASE_ROLES+[OPT.O.MASK,OPT.O.PLATE,OPT.O.VIDEO],OPT.O.MASK:['renderrequest','bloodshotlayers',OPT.Q.EXECUTION,OPT.O.DELIVERY],OPT.O.PLATE:OPT.A.roles(OPT.O.PLATE),OPT.O.VIDEO:OPT.A.roles(OPT.O.VIDEO),OPT.OM.INTENT:[OPT.OR.ADMISSION, 'local-sfx-master' if sound_mode=='local-sfx' else 'sound-master'],OPT.OM.MASTER:[OPT.OM.INTENT,OPT.OR.ADMISSION,'local-sfx-master' if sound_mode=='local-sfx' else 'sound-master']}
                            if mode==OPT.L.KIND:orders[mode]=OPT.L.BASE+[OPT.CA.REF,OPT.L.INTENT]
                            if mode in OPT.M.MODES:
                                if mode==OPT.ER.KIND:
                                    base=['renderrequest','background-layout','background-plate-catalog','data','panel',OPT.ER.PROP_KIND,OPT.M.INTENT]
                                else:
                                    base={OPT.EV.RAW_KIND:['renderrequest',OPT.ER.KIND],OPT.EV.OBS_KIND:['renderrequest',OPT.ER.KIND,OPT.EV.RAW_KIND,OPT.M.INTENT],OPT.EV.KIND:['renderrequest',OPT.ER.KIND,OPT.EV.RAW_KIND,OPT.EV.OBS_KIND],OPT.N.COVER:['renderrequest','bloodshot-raster','picture-plan',OPT.ER.KIND,OPT.M.INTENT],OPT.N.DEPTH:['renderrequest','bloodshot-raster',OPT.N.COVER,OPT.ER.KIND,OPT.M.INTENT],OPT.N.KIND:['renderrequest',OPT.ER.KIND,OPT.EV.KIND,'bloodshot-raster',OPT.N.COVER,OPT.N.DEPTH]}[mode]
                                orders[mode]=base
                            allout.sort(key=lambda x:orders[mode].index(x['kind']))

                        st['inputs']=[o['id'] for o in allout if o['id'] not in guardids]
                        if guardids:st['guard_inputs']=sorted(guardids)
            stages.append(st)
        project=dict(name='fixture',fps=rates,stages=stages)
        scope=dict(format=P.FORMAT,project='fixture',project_sha256=P.sha(P.canon(project)),source_mode=source_mode,source_sha256=source,audio_mode=audio_mode,cast=cast,rates=rates,bindings=bindings,auxiliary=[])
        if sound_mode!='procedural':scope['sound_mode']=sound_mode
        if render_mode!='bloodshot':
            project['render_mode']=scope['render_mode']=render_mode;scope['project_sha256']=P.sha(P.canon(project))
        return project,scope
    def report(self,policy=None,routes=None):
        b=P.canon(self.project);self.scope['project_sha256']=P.sha(b);s=P.canon(self.scope)
        return P.examine(b,s,P.sha(s),policy=self.policy if policy is None else policy,routes=self.routes if routes is None else routes,root=ROOT,home=self.base)
    def st(self,role):return next(s for s in self.project['stages'] if s['id']==self.scope['bindings'][role][0])
    def has(self,r,code,role=None,held=False):
        self.assertTrue(any(x['code']==code and (role is None or x['role']==role) for x in r['holds' if held else 'structural_faults']),r['holds' if held else 'structural_faults'])
    def test_complete_inventory_is_held_not_production(self):
        r=self.report();self.assertTrue(r['shape_complete'],r['structural_faults']);self.assertFalse(r['production_ready']);self.assertFalse(r['executable_scope_complete'])
        self.assertIsNotNone(r['contract']);self.assertEqual(P.sha(P.canon(r['contract'])),r['contract_sha256'])
        req=PF.contract_rows(P.canon(r['contract']),r['contract_sha256'],r['project_sha256'],self.project['name'])
        self.assertEqual(set(req),{x['id'] for x in self.project['stages']})
        self.assertFalse(any(x['code']=='EXACT_ARTIFACT_PARENT_SCOPE' and x['role'] in ('film@24','mux-intent@60','render-candidate') for x in r['holds']))
        self.has(r,'ISOLATED_RENDER_EXECUTION_UNPROVEN','render-candidate',held=True)
        self.has(r,'FINAL_MUX_EXECUTION_UNPROVEN','film',held=True)
        self.has(r,'LIVE_EXECUTOR_UNPROVEN','art-authorization',held=True)
        self.has(r,'NATIVE_RASTER_MATERIALIZATION_UNPROVEN','native-raster-plan',held=True)
        self.assertTrue({'prop-continuity','background-observation','observed-render','film@48'}<=set(x['id'] for x in r['canonical_roles']))
    def test_editorial_optional_review_not_master_authority(self):
        for mode in ('procedural','local-sfx'):
            r=P.requirements('typed-text','spoken',['hero','friend'],[24,48,60],sound_mode=mode)
            e=r['sound-editorial'];self.assertTrue(e.optional);self.assertEqual(e.mode,'diagnostic')
            self.assertTrue({'source-normalized','reading-comparison','plan','stage','motion','shots','audio-intent','sound-plan','wind-field'}<=set(e.direct))
            self.assertEqual(dict(e.kinds),{'sound-editorial':1})
            self.assertFalse(any('sound-editorial' in x.direct+x.ancestors+x.any_direct+x.any_ancestors+x.guard_direct for x in r.values()))
        self.assertEqual(P.GATE_FLOOR['sound-editorial'],{'editorial','acoustic-review'})
        from finish import acoustic_review as ACR
        self.assertEqual(self.policy['gates']['sound-editorial']['acoustic-review'],ACR.RULES)
        self.assertIs(self.routes['sound-editorial']['acoustic-review'][0],ACR.gate)
    def test_local_sound_roles_never_mixed_with_procedural(self):
        local=P.requirements('typed-text','spoken',['hero','friend'],[24,48,60],sound_mode='local-sfx')
        self.assertEqual(dict(local['sound-worker'].kinds),{'local-sfx-stem-pcm':3,'local-sfx-stem-report':1})
        self.assertEqual(dict(local['sound-master'].kinds),{'local-sfx-master':1})
        for f in (24,48,60):
            for r in (local[f'mux-intent@{f}'],local[f'film@{f}']):
                k=dict(r.exact_parent_kinds)
                self.assertTrue({'local-sfx-master','local-sfx-stem-pcm','local-sfx-stem-report'}<=set(k))
                self.assertFalse({'sound-master','sound-worker-pcm','sound-worker-report'}&set(k))
        self.assertEqual(P.expected_coordinator('sound-worker','local-sfx'),'local-stems')
        self.assertEqual(P.expected_coordinator('sound-master','local-sfx'),'local-master')
        self.assertNotIn('local-sfx-request-review',local);self.assertNotIn('local-sfx-mix-reviews',local);self.assertEqual(local['local-sfx-mix-plan'].direct,('reviewed-sfx-binding',));self.assertTrue(local['sound-procurement'].optional);self.assertNotIn('sound-procurement',local['reviewed-sfx-binding'].direct)
    def test_local_complete_scope_and_mixed_mode_fault(self):
        self.sound_mode='local-sfx'
        self.req=P.requirements('typed-text','spoken',['hero','friend'],[24,48,60],sound_mode=self.sound_mode)
        self.project,self.scope=self.fixture()
        r=self.report();self.assertTrue(r['shape_complete'],r['structural_faults'])
        self.assertFalse(r['production_ready'])
        stage=self.st('sound-worker')
        x=next(x for x in stage['makes'] if x['kind']=='local-sfx-stem-pcm')
        x['kind']='sound-worker-pcm'
        r=self.report();self.assertFalse(r['shape_complete'])
    def test_exact_provider_guard_inventory(self):
        a=self.req['art-authorization'];self.assertEqual(dict(a.exact_parent_kinds),{
            'production-cel-job-set':1,'provider-request':1,'provider-budget':1,'provider-preflight':1,'provider-readiness':1,'provider-ledger':1})
        self.assertNotIn('art-executor-attestation',a.any_direct);self.assertIn('art-executor-attestation',a.any_ancestors)
        r=self.report();self.assertTrue(r['shape_complete'],r['structural_faults'])
        self.assertFalse(any(x['role']=='art-authorization' and x['code']=='EXACT_ARTIFACT_PARENT_SCOPE' for x in r['holds']))
        self.st('art-authorization')['needs'].append(self.st('art-executor-attestation')['id'])
        self.has(self.report(),'EXACT_ARTIFACT_PARENT_SCOPE','art-authorization',held=True)
    def test_provider_scope_and_review_cannot_omit(self):
        self.st('art-authorization')['needs'].remove(self.st('art-ledger')['id'])
        self.has(self.report(),'MISSING_DIRECT_SCOPED_INPUT','art-authorization')
        self.project,self.scope=self.fixture();p=copy.deepcopy(self.policy);p['human'].pop('provider-auth-attestation-review')
        self.has(self.report(policy=p),'REVIEWER_GATE_BYPASS','art-provider-auth-attestation')
        self.project,self.scope=self.fixture();p=copy.deepcopy(self.policy);p['gates']['provider-budget'].pop('document')
        self.has(self.report(policy=p),'KIND_GATE_MISSING','art-budget',held=True)
    def test_live_callable_not_actual_executor(self):
        r=self.report();self.has(r,'LIVE_EXECUTOR_UNPROVEN','art-authorization',held=True)
        self.assertFalse(any(x['role']=='art-authorization' and x['code']=='REQUIRED_GATE_NOT_BUILT' for x in r['holds']))
    def test_exact_coordinator_workers(self):
        r=self.report();self.assertFalse(any(x['role'] in ('cel-jobs','cel-returns') and x['code']=='WORKER_ENTRY_NOT_PROVEN' for x in r['holds']))
        self.st('cel-jobs')['run']=['{py}','finish/production_cel_worker.py','{inputs}','{stage}']
        r=self.report();self.has(r,'COORDINATOR_MODE_INVALID','cel-jobs')
        self.project,self.scope=self.fixture();self.st('cel-returns')['run']=['{py}','finish/production_cels.py','{inputs}','{stage}']
        self.has(self.report(),'COORDINATOR_WORKER_REQUIRED','cel-returns')
    def test_all_fixed_finishing_coordinators(self):
        r=self.report();self.assertTrue(r['shape_complete'],r['structural_faults'])
        roles={k for k in self.req if P.expected_coordinator(k,audio_mode='spoken')}
        self.assertFalse(any(x['role'] in roles and x['code']=='WORKER_ENTRY_NOT_PROVEN' for x in r['holds']))
        self.assertFalse(any(x['role'] in roles and x['code'].startswith('COORDINATOR_') for x in r['structural_faults']))
    def test_backend_guard_only_and_exact_complement(self):
        c=self.st('render-candidate');backend=self.st('renderer-backend')['makes'][0]['id']
        r=self.report();row=next(x for x in r['bound_rows'] if x['role']=='render-candidate')
        self.assertEqual(row['guard_inputs'],[backend]);self.assertNotIn(backend,row['selected_inputs'])
        # An omitted whole dependency is legal only as exact trusted guard.
        c['guard_inputs']=[]
        with self.assertRaises(P.ContractError):self.report()
        self.project,self.scope=self.fixture();c=self.st('render-candidate');c['inputs'].append(backend);c['guard_inputs']=[]
        self.has(self.report(),'EXACT_GUARD_ROLE_REQUIRED','render-candidate')
    def test_render_backend_policy_missing_or_wrong_roles(self):
        p=copy.deepcopy(self.policy);p['gates']['bloodshot-backend']={'backend':'bloodshot-isolated-backend-1','bloodshot-isolation':'bloodshot-isolation-1','bloodshot-execute':'bloodshot-execute-1'}
        p['human']['bloodshot-isolation']='owner';p['human']['bloodshot-execute']='reviewer'
        r=self.report(policy=p);self.has(r,'REVIEWER_GATE_BYPASS','renderer-backend');self.has(r,'OWNER_GATE_BYPASS','renderer-backend')
    def test_stale_finishing_gate_version(self):
        p=copy.deepcopy(self.policy);p['gates']['bloodshot-render-candidate']['bloodshot-render-worker']='obsolete'
        self.has(self.report(policy=p),'STALE_GATE_VERSION','render-candidate',held=True)
    def test_wrong_native_raster_worker_declaration(self):
        st=self.st('actor-raster');st['makes'][0]['path']='rasters/unrelated.png'
        self.has(self.report(),'COORDINATOR_MODE_INVALID','actor-raster')
    def test_finishing_code_moves_to_effective_guard(self):
        st=self.st('actor-raster');source=dict(id='reviewed-helper',department='compositing',kind='code',files=[str(self.base/'helper.py')],assets={str(self.base/'helper.py'):{'sha256':'a'*64,'is':'fixture code reference'}})
        self.project['stages'].insert(self.project['stages'].index(st),source);self.scope['auxiliary'].append(source['id'])
        st['needs'].append(source['id']);st['inputs'].append('src:helper.py')
        r=self.report();row=next(x for x in r['bound_rows'] if x['role']=='actor-raster')
        self.assertTrue(r['shape_complete'],r['structural_faults']);self.assertIn('src:helper.py',row['guard_inputs']);self.assertNotIn('src:helper.py',row['selected_inputs'])
    def test_whole_guard_not_for_arbitrary_cli(self):
        x=self.st('camera');source=self.st('motion')['makes'][0]['id']
        allout=[o['id'] for dep in x['needs'] for st in self.project['stages'] if st['id']==dep for o in st.get('makes',[])]
        x['inputs']=[i for i in allout if i!=source];x['guard_inputs']=[source]
        with self.assertRaises(P.ContractError):self.report()
    def test_missing_role_actor_rate_and_hidden_output(self):
        for role in ('world-source-evidence','prop-continuity-production','art-settlement','actor-visibility','sound-master','film@48','character-sheet@friend','reader-second','background-observation'):
            self.project,self.scope=self.fixture();self.scope['auxiliary']+=self.scope['bindings'].pop(role)
            r=self.report();self.has(r,'MISSING_ROLE',role);self.assertIsNone(r['contract'])
    def test_missing_direct_dependency_and_rate(self):
        self.st('camera')['needs'].remove(self.st('motion')['id']);r=self.report();self.has(r,'MISSING_DIRECT_INPUT','camera');self.assertIsNone(r['contract'])
        self.project,self.scope=self.fixture();self.st('film@48')['makes'][0]['fps']=24
        with self.assertRaises(P.ContractError):self.report()
    def test_reversed_dependency_and_reader_independence(self):
        # Given reader outputs cannot declare dependencies. A generated first
        # reader can be maliciously wired to second; static contract catches.
        a=self.st('reader-first');b=self.st('reader-second');old_reader=P.source_outputs(a,self.base,self.policy,ROOT)[0]['id'];self.project['stages'].remove(a)
        idx=self.project['stages'].index(b)+1;self.project['stages'].insert(idx,a)
        a.pop('files');a.pop('assets');a.pop('kind');a.update(run=['{py}','plan/planner.py','{inputs}'],makes=[dict(id='reader-first-return',kind='data',path='read-a.json')],needs=[b['id']])
        for role in ('plan','original-plan','reading-comparison'):
            self.st(role)['inputs']=['reader-first-return' if x==old_reader else x for x in self.st(role)['inputs']]
        r=self.report();self.has(r,'READER_NOT_INDEPENDENT','plan')
        self.project,self.scope=self.fixture()
        # Upstream jobs depending on downstream actual returns either forms a
        # cycle/forward dependency or fails canonical dependency assertions.
        self.st('cel-jobs')['needs'].append(self.st('cel-returns')['id'])
        with self.assertRaises(P.ContractError):self.report()
    def test_raw_bypass_draft_and_owner_gate(self):
        p=copy.deepcopy(self.policy);p['raw'].append('film')
        r=self.report(policy=p);self.has(r,'RAW_GATE_BYPASS','film@24')
        self.project,self.scope=self.fixture();self.st('motion')['diagnostic']=True;r=self.report()
        self.has(r,'DRAFT_ONLY_STAGE','motion',held=True);self.has(r,'DRAFT_ANCESTRY','film@60',held=True)
        p=copy.deepcopy(self.policy);p['human'].pop('playback',None);r=self.report(policy=p);self.has(r,'OWNER_GATE_BYPASS','film@24')
    def test_route_and_policy_omission(self):
        p=copy.deepcopy(self.policy);p['gates']['film'].pop('sequence')
        r=self.report(policy=p);self.has(r,'REQUIRED_GATE_MISSING','film@24',held=True)
        routes={k:dict(v) for k,v in self.routes.items()};routes.get('film',{}).pop('final-decoded',None)
        r=self.report(routes=routes);self.has(r,'MACHINE_ROUTE_MISSING','film@48',held=True)
    def test_declared_scope_pin_and_wrong_rate(self):
        b=P.canon(self.project);s=P.canon(self.scope)
        with self.assertRaises(P.ContractError):P.examine(b,s,'0'*64,policy=self.policy,routes=self.routes)
        self.scope['rates']=[24]
        with self.assertRaises(P.ContractError):self.report()
    def test_chapter_wordless_roles(self):
        q=P.requirements('chapter-package','wordless',['hero'],[24])
        self.assertTrue({'chapter-panels','series-research','coverage','film@24'}<=set(q));self.assertNotIn('narration',q);self.assertNotIn('film@48',q)
        self.assertEqual(q['film@24'].rate,24)
        for mode in ('wordless','spoken'):
            t=P.requirements('chapter-package',mode,['hero'],[24],character_mode='native-generated')
            self.assertNotIn('coverage',t);self.assertIn('native-obligation-intent',t);self.assertFalse(t['native-obligation-intent'].optional);self.assertIn('native-obligation-intent',t['render-request'].guard_direct);self.assertTrue({'cel-returns','background-observation'}<=set(t['render-request'].guard_direct));self.assertFalse({'cel-returns','background-observation'}&set(t['render-request'].direct));self.assertIn('chapter-coverage',t)
            v=t['chapter-coverage'];self.assertEqual(v.mode,'diagnostic')
            self.assertEqual(set(v.direct),{'source','character-source-context','series-research','original-plan' if mode=='spoken' else 'plan'})
            self.assertEqual(P.expected_coordinator('chapter-coverage',character_mode='native-generated'),'chapter-coverage')

    def test_artifact_selection_direct_guard_and_exact_mux(self):
        def selected(st):
            allout=[o for d in st['needs'] for z in self.project['stages'] if z['id']==d for o in z['makes']]
            st['inputs']=[o['id'] for o in allout if o['kind'] not in ('soundtrack',) and (o['kind']!='sound-worker-pcm' or o['path'].endswith('/mix.wav'))];st['guard_inputs']=[o['id'] for o in allout if o['id'] not in st['inputs']]
        for f in self.scope['rates']:
            for role in (f'mux-intent@{f}',f'film@{f}'):selected(self.st(role))
        r=self.report();self.assertTrue(r['shape_complete'],r['structural_faults'])
        self.assertFalse(any(x['code']=='EXACT_ARTIFACT_PARENT_SCOPE' and (x['role'].startswith('film@') or x['role'].startswith('mux-intent@')) for x in r['holds']))
        self.has(r,'INPUT_SELECTION_RUNNER_PROOF',held=True)
        mix=next(o for o in self.st('sound-worker')['makes'] if o['path'].endswith('/mix.wav'))
        effects=next(o for o in self.st('sound-worker')['makes'] if o['path'].endswith('/effects.wav'))
        st=self.st('film@24');st['inputs']=[effects['id'] if i==mix['id'] else i for i in st['inputs']];st['guard_inputs']=[mix['id'] if i==effects['id'] else i for i in st['guard_inputs']]
        self.has(self.report(),'WRONG_MUX_PCM','film@24')
        st['inputs'].append('foreign-artifact')
        with self.assertRaises(P.ContractError):self.report()
    def test_selecting_receipt_cannot_omit_required_motion_guard(self):
        m=self.st('motion');m['makes'].append(dict(id='motion-receipt',kind='report',path='motion-receipt.json'))
        for st in self.project['stages']:
            if m['id'] in st.get('needs',[]) and 'guard_inputs' in st:st['guard_inputs'].append('motion-receipt')
        c=self.st('camera')
        c['inputs']=[o['id'] for d in c['needs'] for z in self.project['stages'] if z['id']==d for o in z['makes'] if o['kind']!='motion']
        self.has(self.report(),'REQUIRED_ARTIFACT_SELECTION','camera')
        c['inputs'].remove('motion-receipt')
        with self.assertRaises(P.ContractError):self.report()
    def test_production_cels_no_diagnostic_kind_or_missing_settlement(self):
        self.st('cel-jobs')['makes'][0]['kind']='cel-job-set';r=self.report();self.has(r,'WRONG_OUTPUT_KIND','cel-jobs');self.assertIsNone(r['contract'])
        self.project,self.scope=self.fixture();raw=self.st('cel-raw');settled=self.st('art-settlement');raw['needs'].remove(settled['id']);raw['inputs'].remove(settled['makes'][0]['id']);r=self.report();self.has(r,'MISSING_DIRECT_SCOPED_INPUT','cel-raw');self.assertIsNone(r['contract'])
    def test_optional_transparent_cels_and_effect_raster(self):
        for nm in ('cel-transparent','transparent-raster','effect-raster'):
            i=self.scope['bindings'].pop(nm)[0];removed={o['id'] for s in self.project['stages'] if s['id']==i for o in s.get('makes',[])};self.project['stages']=[s for s in self.project['stages'] if s['id']!=i]
            for x in self.project['stages']:
                if i in x.get('needs',[]):x['needs'].remove(i)
                for key in ('inputs','guard_inputs'):
                    if key in x:x[key]=[v for v in x[key] if v not in removed]
        r=self.report();self.assertTrue(r['shape_complete'],r['structural_faults']);self.assertFalse(r['production_ready'])
    def test_orphan_raw_branch_and_guard_only_identity(self):
        st=copy.deepcopy(self.st('cel-raw'));st['id']='unconsumed-raw';st['makes'][0]['id']='orphan-raw';st['makes'][0]['path']='orphan/raw.png';self.project['stages'].insert(self.project['stages'].index(self.st('cel-delivery')),st);self.scope['bindings']['cel-raw'].append(st['id'])
        r=self.report();self.has(r,'UNCONSUMED_PRODUCTION_EVIDENCE','cel-raw');self.assertIsNone(r['contract'])
    def test_source_file_fake_dependency_is_refused(self):
        first=self.st('reader-first');first['needs']=[self.st('source')['id']]
        with self.assertRaises(P.ContractError):self.report()
    def test_source_pin_department_output_and_auxiliary(self):
        self.scope['source_sha256']='0'*64;r=self.report();self.has(r,'SOURCE_PIN_MISMATCH','source')
        self.project,self.scope=self.fixture();self.st('camera')['department']='intake';r=self.report();self.has(r,'WRONG_DEPARTMENT','camera')
        self.project,self.scope=self.fixture();self.st('motion')['makes'][0]['kind']='data';r=self.report();self.has(r,'WRONG_OUTPUT_KIND','motion')
        self.project,self.scope=self.fixture();self.scope['auxiliary'].append(self.st('film@60')['id']);r=self.report();self.has(r,'STAGE_REUSED','auxiliary')
if __name__=='__main__':unittest.main(verbosity=2)
