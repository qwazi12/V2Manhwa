"""Two unrelated inert receipt fixtures for all 8 private runtime modes.
Actual stage wrappers, receipt builder, writer/readback and immutable files;
private source read/geometry authority is intentionally not exercised.
Only in the synthetic writer fixture mock derive/MA/tree, never the actual
gate or receipt validation. Neither case confers production approval.
"""
import copy,hashlib,json,os,sys,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch
from contextlib import ExitStack
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from studio import scene_runtime_receipts as R,lineage as L,run as RUN
from motion import scene_local_metric as LM
from assets import chapter_scene_actor_intrinsic as CSAI
import gateset as GS
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def kinds(mode,n,chapter=False):
    if chapter and mode=='approved-scene-global-audio-admission':return ['approved-chapter-global-source-scope','audio-intent']+['approved-chapter-local-audio-intent','approved-scene-local-effects-master']*n+(['approved-chapter-scene-narration-timing'] if n>1 else [])
    return {
        'source-weather-work-orders':['story-source','story-reading']+(['chapter-source-record','data','plan-2'] if n>1 else []),
        'chapter-scene-runtime-plan-review':['approved-chapter-scene-local-metric-return'],
        'approved-chapter-scene-runtime-plan':['chapter-scene-runtime-plan-review'],
        'approved-chapter-scene-runtime-stage':['approved-chapter-scene-runtime-plan','approved-chapter-scene-local-metric-return'],
        'approved-chapter-scene-ordinary-plan':['approved-chapter-scene-runtime-plan'],
        'approved-chapter-scene-ordinary-layout':['plan-2','approved-chapter-scene-local-metric-return'],
        'approved-chapter-scene-ordinary-stage':['plan-2','metric-layout','approved-chapter-scene-runtime-stage'],
        'chapter-scene-local-metric-review':['chapter-scene-local-metric-work-orders','approved-chapter-environment-documentary-binding']+['data']*5+['skeleton','articulation']*n,
        'approved-chapter-scene-local-metric-return':['chapter-scene-local-metric-review'],
        'chapter-scene-local-metric-work-orders':['chapter-scene-design-work-orders','approved-chapter-scene-actor-intrinsic-binding','approved-chapter-environment-documentary-binding']+(['approved-chapter-scene-prop-intrinsic-binding','approved-chapter-scene-narration-timing'] if n>1 else []),
        'approved-chapter-scene-ordinary-actor-binding':['plan-2','metric-layout','stage','approved-chapter-scene-actor-intrinsic-binding']+list(R.module('assets/chapter_scene_ordinary_actor_binding.py').ROLES.values())*n,
        'approved-chapter-global-source-scope':['chapter-scene-local-metric-work-orders']+['approved-chapter-scene-runtime-plan']*n+['plan-2']*n,
        'chapter-local-audio-work':['approved-chapter-global-source-scope','plan-2','audio-intent']+(['approved-chapter-scene-narration-timing'] if n>1 else []),
        'approved-chapter-local-audio-intent':['approved-chapter-global-source-scope','plan-2','audio-intent']+(['approved-chapter-scene-narration-timing'] if n>1 else []),
        'chapter-global-audio-work':['approved-chapter-global-source-scope','audio-intent'],
        'approved-scene-ordinary-actor-binding':['plan-2','metric-layout','stage','approved-typed-scene-intrinsic-asset-binding']+list(R.module('assets/scene_ordinary_actor_binding.py').ROLES.values())*n,
        'approved-chapter-global-state-admission':['approved-chapter-global-source-scope']+['approved-native-state-join']*n,
        'approved-scene-global-state-admission':['typed-scene-local-metric-work-orders']+['approved-native-state-join']*n,
        'approved-scene-global-final-playback-review':['approved-scene-global-mux-admission','approved-scene-global-mux-output','approved-scene-global-mux-decoded'],
        'approved-scene-global-final-playback-complete':['approved-scene-global-final-playback-review']*3,
        'approved-scene-global-visual-master':['approved-scene-global-visual-admission','scene-global-visual-clip'],
        'approved-scene-global-visual-review':['approved-scene-global-visual-admission','scene-global-visual-clip','approved-scene-global-visual-master'],
        'approved-scene-global-visual-admission':['typed-scene-local-metric-work-orders']+['plan-2','motion','camera','shot-plan','native-obligation-intent','rendered','video','video','video']*n,
        'approved-scene-ordinary-plan':[R.PLAN],
        'chapter-scene-narration-timing-request':['chapter-scene-design-work-orders','audio-intent','scene-narration-alignment-metadata'],
        'approved-chapter-scene-narration-timing':['chapter-scene-narration-timing-request','narration-source-audio'],
        'approved-global-narrator-request':['story-source','story-reading','audio-intent','scene-narration-alignment-metadata'],
        'approved-global-original-narrator':['approved-global-narrator-request','narration-source-audio'],
        'approved-scene-global-audio-admission':['story-source','story-reading','audio-intent']+['approved-scene-local-audio-intent','approved-scene-local-effects-master']*n,
        'approved-scene-global-audio-pcm':['approved-scene-global-audio-admission']+['sound-worker-pcm']*n,
        'approved-scene-global-audio-master':['approved-scene-global-audio-admission','approved-scene-global-audio-pcm'],
        'typed-scene-global-audio-assembly':['typed-scene-runtime-sound-roster']+['approved-scene-local-audio-intent','approved-scene-local-effects-master']*n,
        'approved-scene-local-effects-master':['approved-scene-local-audio-intent','motion','shot-plan','sound-plan','sound-worker-report','soundtrack','sound-worker-pcm','sound-worker-pcm','sound-worker-pcm'],
        'approved-scene-local-audio-intent':[R.PLAN,'audio-intent'],
        'approved-scene-ordinary-motion':['plan-2','metric-layout','stage','data','approved-scene-ordinary-actor-binding']+['skeleton','character-sheet','articulation']*n,
        'approved-scene-ordinary-camera':['plan-2','stage','motion','approved-scene-ordinary-actor-binding']+['skeleton']*n,
        'approved-scene-ordinary-layout':['plan-2',LM.RETURN],
        'approved-scene-ordinary-stage':['plan-2','metric-layout',R.STAGE],
        'chapter-environment-documentary-review':['chapter-scene-design-work-orders']+['data']*(2*n)+(['approved-chapter-scene-narration-timing'] if n>1 else []),
        'approved-chapter-environment-documentary-binding':['chapter-environment-documentary-review'],
        'chapter-scene-prop-geometry-review':['chapter-scene-design-work-orders']+['data']*(1+2*n),
        'approved-chapter-scene-prop-intrinsic-binding':['chapter-scene-prop-geometry-review'],
        'typed-scene-local-finishing-work':['typed-scene-global-department-join','typed-scene-runtime-department-join'],
        'chapter-local-environment-work':['chapter-scene-design-work-orders','chapter-local-metric-scope'],
        'chapter-local-metric-scope':['chapter-scene-design-work-orders','chapter-native-schedule','chapter-coverage'],
        CSAI.REVIEW:['chapter-scene-design-work-orders']+list(CSAI.ROLES.values())*n,
        CSAI.BIND:[CSAI.REVIEW],
        'chapter-scene-asset-source-authority':['data','chapter-source-record','series-research','story-source','story-reading'],
        'chapter-scene-design-work-orders':['chapter-scene-asset-source-authority'],
        'chapter-scene-design-dispatch-request':['chapter-scene-design-work-orders','provider-executable','provider-config','provider-command','provider-model'],
        'chapter-scene-design-art-jobs':['chapter-scene-design-dispatch-request']+['panel']*n,
        'chapter-scene-actor-intrinsic-review':['chapter-scene-design-work-orders']+list(R.module(R.CHAPTER_INTRINSIC).ROLES.values())*n,
        'approved-chapter-scene-actor-intrinsic-binding':['chapter-scene-actor-intrinsic-review'],
        R.REVIEW:[LM.RETURN],R.PLAN:[R.REVIEW],R.STAGE:[R.PLAN,LM.RETURN],
        R.MOTION:[R.PLAN,R.STAGE,'data']+['skeleton','articulation']*n,
        R.CAMERA:[R.PLAN,R.STAGE,R.MOTION]+['skeleton','articulation']*n,
        R.ENV:[R.PLAN,R.STAGE,LM.RETURN],R.VIEW:[R.ENV,R.CAMERA],R.PHYSICAL:[R.MOTION],
        'typed-story-global-physical-work-roster':['typed-scene-local-metric-work-orders']+[R.PHYSICAL]*n+(['typed-scene-runtime-physical-calibration-candidate'] if n>1 else []),
        'typed-scene-global-department-join':['typed-scene-local-metric-work-orders']+['typed-scene-runtime-department-join']*n+['typed-scene-runtime-sound-roster','typed-scene-runtime-acoustic-work','typed-scene-global-actor-work-roster','typed-scene-local-environment-roster','typed-story-global-physical-work-roster'],
        'typed-scene-runtime-physical-calibration-candidate':[R.PHYSICAL,'data'],
        'typed-scene-local-environment-roster':['typed-scene-local-metric-work-orders']+[R.ENV,R.VIEW]*n,
    }[mode]
class Case:
    def __init__(self,root,mode,story,n,chapter=False):
        self.root=Path(root).resolve();self.mode=mode;self.story=story;worker,draft,draft_roles=R.SPECS[mode];self.u=R.module(worker)
        o=R.declaration(mode,{'id':'out-'+story,**({} if mode=='approved-scene-global-final-playback-complete' else {'fps':24 if n==1 else 60})},self.u);self.o=o
        ks=kinds(mode,n,chapter);inputs=[f'{story}-in-{i:02}' for i in reversed(range(len(ks)))];guards=['src:'+worker,'src:studio/scene_runtime_receipts.py','src:other-code.py']
        semguards=([('calibration-'+story,'data')] if mode=='approved-scene-ordinary-motion' else [('art-'+story+'-'+str(i),'articulation') for i in range(n)] if mode=='approved-scene-ordinary-camera' else [])
        self.st=dict(id='stage-'+story,run=['{py}',worker,mode],inputs=inputs,makes=[o],diagnostic=draft)
        if semguards:self.st['guard_inputs']=[i for i,k in semguards]
        self.P={'name':story,'stages':[self.st]}
        self.A={i:dict(id=i,kind=k,version=1,fp=h(story+i+'fp'),sha256=h(story+i+'data'),draft=k in draft_roles) for i,k in [*zip(inputs,ks),*[(i,'code') for i in guards],*semguards]}
        guards += [i for i,k in semguards]
        # Inert source snapshot only: actual source-scope and signing checks are
        # intentionally not simulated outside this worker-receipt fixture.
        self.m=NS(project=story,root=self.root,d=dict(artifacts=self.A,source=dict(event='synthetic-'+story)),source_ok=lambda:True)
        self.c=NS(root=ROOT,project=self.P,m=self.m,id=None)
        self.rec={i:(self.root/'inert-not-read',a) for i,a in self.A.items()}
        self.dir=self.root/'.store'/self.st['id']/'0123456789abcdef-run1-1';self.dir.mkdir(parents=True)
        self.S=[R.pin(self.A[i]) for i in sorted(inputs)];self.G=[R.pin(self.A[i]) for i in sorted(guards)]
        self.guards=guards
        # Actual worker path, actual exact declaration, fresh replay, bytes,
        # receipt return; inert source fixture only, no authority simulated
        # outside this context and no actual private media or review.
        with ExitStack() as q:
            q.enter_context(patch.object(self.u.MA,'active'));q.enter_context(patch.object(self.u.MA,'require'))
            q.enter_context(patch.object(self.u.TREE,'selected_tree',return_value=(self.m,self.c,self.rec)))
            q.enter_context(patch.object(self.u.CW,'attempt_folder',return_value=self.dir))
            fixture=dict(format='inert-fixture-only',scene=story,count=n,diagnostic=True,release=False)
            if worker in (R.CHAPTER_DESIGN,R.CHAPTER_INTRINSIC):
                method=('request' if mode==self.u.REQUEST else 'dispatch') if worker==R.CHAPTER_DESIGN else ('request' if mode==self.u.REVIEW else 'binding')
                q.enter_context(patch.object(self.u,method,return_value=fixture))
                q.enter_context(patch.object(self.u.CW,'snapshot_same'))
                self.m.path=self.root/'inert-manifest';self.m.trust=None
                q.enter_context(patch.object(self.u,'Manifest',return_value=self.m))
            elif mode in ('approved-scene-global-final-playback-review','approved-scene-global-final-playback-complete'):
                q.enter_context(patch.object(self.u,'derive',return_value=fixture));q.enter_context(patch.object(self.u.CW,'snapshot_same'))
            elif mode=='approved-scene-global-visual-master':
                q.enter_context(patch.object(self.u,'readback',return_value=fixture));q.enter_context(patch.object(self.u.CW,'snapshot_same'))
            elif mode=='approved-scene-global-visual-review':
                q.enter_context(patch.object(self.u,'derive',return_value=fixture));q.enter_context(patch.object(self.u.CW,'snapshot_same'))
            elif worker in (R.CHAPTER_PROP,R.CHAPTER_ENV):q.enter_context(patch.object(self.u,'review' if mode==self.u.REVIEW else 'binding',return_value=fixture))
            elif mode=='chapter-local-metric-scope':q.enter_context(patch.object(self.u,'registered',return_value=fixture))
            else:q.enter_context(patch.object(self.u,'derive',return_value=fixture))
            if mode in RUN.SCENE_ORDINARY_MOTION_MODES:q.enter_context(patch.object(self.u,'refresh_authority')) # inert receipt fixture only, actual source/physical authority deliberately absent
            if mode in ('chapter-local-audio-work','approved-chapter-local-audio-intent','chapter-scene-narration-timing-request','approved-chapter-scene-narration-timing','approved-global-narrator-request','approved-global-original-narrator','approved-scene-global-audio-master'):
                q.enter_context(patch.object(self.u,'preflight'))
            if mode=='approved-scene-global-audio-admission' and chapter:q.enter_context(patch.object(self.u,'chapter_preflight'))
            if mode=='approved-scene-global-audio-master':
                q.enter_context(patch.object(self.u,'derive',return_value=self.u.W.canon(fixture)+b'\n'))
            if mode=='approved-scene-local-effects-master':
                # This matrix tests only metadata receipt writer with inert
                # source pins. Actual before-read/PCM gate remains separately
                # enforced and is deliberately not mocked after publication.
                q.enter_context(patch.object(self.u,'preflight'))
            kw={'mode':mode} if worker in R.MULTI_MODE_WORKERS else {}
            self.w=self.u.stage_metadata(self.m,ROOT,self.P,inputs,guards,self.dir,o,approved_media=True,**kw)
        self.files=L.files_in(self.dir)
    def ok(self,**kw):
        d=dict(st=self.st,w=self.w,files=self.files,inputs=self.S,guards=self.G,artifacts=self.A);d.update(kw);return R.matches(**d)
    def publish(self,w=None,execution=None,command=None,inputs=None,guards=None):
        return L.write_receipt(self.m,self.st,'0123456789abcdef','run1',1,self.st['inputs'] if inputs is None else inputs,self.dir,command or ['in-process',self.st['run'][1],self.mode],'2027-01-01T00:00:00Z',guard_ids=self.guards if guards is None else guards,execution=execution or RUN.coordinator_execution(self.mode),worker_proof=self.w if w is None else w)
    def registered(self,slip):
        o=self.o;i=o['id'];self.A[i]=dict(id=i,kind=o['kind'],version=1,fp=h(i+'out'),sha256=self.files[o['path']]['sha256'],path=os.path.relpath(self.dir/o['path'],self.root),draft=self.st['diagnostic'],note=f"stage {self.st['id']}; receipt {slip}; key 0123456789abcdef",parents=copy.deepcopy(self.S),guard_parents=copy.deepcopy(self.G));self.lock();return i
    def lock(self):
        for p in [self.dir,*self.dir.rglob('*')]:p.chmod(0o555 if p.is_dir() else 0o444)
    def unlock(self):
        for p in [self.dir,*self.dir.rglob('*')]:p.chmod(0o755 if p.is_dir() else 0o644)
    def reseal(self,i,obj):
        self.unlock();f=self.dir/L.RECEIPT;f.write_text(json.dumps(obj,indent=2,sort_keys=True));s=L.sha(f);self.A[i]['note']=f"stage {self.st['id']}; receipt {s}; key 0123456789abcdef";self.lock()

class Tests(unittest.TestCase):
    def setUp(self):
        # Real writer/file hashes/readback; only expensive unchanged gate
        # code fingerprint calculation stubbed as in existing receipt suite.
        p=patch.object(L,'checks_of',return_value={'inert':'test only'});p.start();self.addCleanup(p.stop)
    def each(self):
        for story,n in [('station',1),('orchard',2)]:
            for mode in R.SPECS:
                if mode=='approved-scene-global-audio-pcm':continue # separate in-memory receipt test; no media file created
                with self.subTest(story=story,mode=mode),tempfile.TemporaryDirectory() as t:
                    c=Case(t,mode,story,n)
                    try:yield c
                    finally:c.unlock()
    def test_chapter_global_audio_actual_metadata_receipt(self):
        for label,n in [('chapter-station',1),('chapter-orchard',2)]:
            with tempfile.TemporaryDirectory() as t:
                c=Case(t,'approved-scene-global-audio-admission',label,n,chapter=True)
                try:
                    self.assertTrue(c.ok());self.assertEqual(c.w['selected'],c.S);self.assertEqual(c.w['guards'],c.G)
                    slip=c.publish();i=c.registered(slip)
                    self.assertEqual(L.broken(c.m,i,c.st)[0],'')
                finally:c.unlock()
    def test_actual_worker_receipt_writer_readback(self):
        count=0
        for c in self.each():
            self.assertTrue(c.ok());self.assertEqual(c.w['selected'],c.S);self.assertEqual(c.w['guards'],c.G)
            self.assertEqual(RUN.coordinator_execution(c.mode),R.EXECUTION);self.assertIn(c.mode,RUN.PRIVATE_GATE_READ_MODES);self.assertIn(c.mode,RUN.MEDIA_MODES);self.assertIn(c.mode,RUN.CODE_GUARD_MODES)
            route=GS.ROUTES['motion']['bound'] if c.mode==RUN.SCENE_ORDINARY_MOTION_MODES[0] else next(iter(GS.ROUTES[c.o['kind']].values()));
            if c.mode in ('approved-scene-ordinary-plan','approved-chapter-scene-ordinary-plan'):
                from studio import source_routes as SR
                self.assertIs(route[0],SR.plan_gate);self.assertIn(c.u.WORKER,route[1])
            elif c.mode in RUN.SCENE_ORDINARY_MOTION_MODES:
                self.assertIn(c.u.WORKER,GS.ROUTES[c.o['kind']]['bound' if c.mode==RUN.SCENE_ORDINARY_MOTION_MODES[0] else 'camera'][1])
            elif c.mode in RUN.SCENE_ORDINARY_GEOMETRY_MODES+RUN.CHAPTER_ORDINARY_MODES[1:]:
                import native_gates as NG
                self.assertIs(route[0],NG.layout if c.mode in (RUN.SCENE_ORDINARY_GEOMETRY_MODES[0],RUN.CHAPTER_ORDINARY_MODES[1]) else NG.stage);self.assertIn(c.u.WORKER,route[1])
            elif c.mode!='chapter-scene-design-art-jobs':self.assertIs(route[0],c.u.gate)
            self.assertIn('studio/scene_runtime_receipts.py',route[1])
            i=c.registered(c.publish());self.assertEqual(L.broken(c.m,i,c.st)[0],'',L.broken(c.m,i,c.st))
            # An inert receipt cannot authorize the actual independent gate.
            ctx=NS(root=ROOT,project=c.P,m=c.m,id=i,file=c.dir/c.o['path'])
            if c.mode in RUN.SCENE_ORDINARY_MOTION_MODES:
                with self.assertRaises(ValueError):c.u.rederive(ctx,c.mode)
            else:
                findings=c.u.gate(ctx);self.assertTrue(findings);self.assertTrue(all(f['verdict']!='PASS' for f in findings),findings)
            count+=1
        self.assertEqual(count,2*(len(R.SPECS)-1))
    def test_exact_receipt_faults_rejected(self):
        for c in self.each():
            old={k:c.w[k] for k in ('mode','diagnostic','output','production_release')}
            self.assertFalse(c.ok(w=old));self.assertRaises(ValueError,c.publish,w=old)
            for key in c.w:
                self.assertFalse(c.ok(w={k:v for k,v in c.w.items() if k!=key}))
            for key,value in [('format','legacy'),('diagnostic',int(c.w['diagnostic'])),('production_release',0),('mode','foreign'),('worker','wrong.py'),('rules','foreign')]:
                bad=dict(c.w,**{key:value});self.assertFalse(c.ok(w=bad));self.assertRaises(ValueError,c.publish,w=bad)
            for key,value in [('sha256','f'*64),('bytes',c.w['output']['bytes']+1),('kind','foreign'),('path','wrong.json'),('id','foreign')]:
                bad=dict(c.w,output=dict(c.w['output'],**{key:value}));self.assertFalse(c.ok(w=bad));self.assertRaises(ValueError,c.publish,w=bad)
            for which,outer in [('selected','inputs'),('guards','guards')]:
                bad=copy.deepcopy(c.w);bad[which][0]['sha256']='4'*64
                self.assertFalse(c.ok(w=bad));self.assertRaises(ValueError,c.publish,w=bad)
                bad=copy.deepcopy(c.w);bad[which].append(copy.deepcopy(bad[which][0]));self.assertFalse(c.ok(w=bad,**{outer:bad[which]}))
            s=copy.deepcopy(c.S);s[0]['kind']='foreign';bad=dict(c.w,selected=s);self.assertFalse(c.ok(w=bad,inputs=s))
            g=[x for x in c.G if x['id']!='src:studio/scene_runtime_receipts.py'];self.assertFalse(c.ok(w=dict(c.w,guards=g),guards=g))
            self.assertRaises(ValueError,c.publish,execution='subprocess')
            self.assertRaises(ValueError,c.publish,command=['in-process','foreign.py',c.mode])
            self.assertRaises(ValueError,c.publish,inputs=c.st['inputs']+[c.st['inputs'][0]])
            i=c.registered(c.publish());f=c.dir/L.RECEIPT;doc=json.loads(f.read_bytes())
            # Forge both the outer and inner kind while leaving parent
            # version/hash tuples unchanged; independent actual live kind
            # comparison, not merely note/receipt hash, must refuse.
            bad=copy.deepcopy(doc);bad['inputs'][0]['kind']='foreign';bad['worker_proof']['selected'][0]['kind']='foreign';c.reseal(i,bad);self.assertEqual(L.broken(c.m,i,c.st)[0],'broken')
            c.reseal(i,doc);self.assertEqual(L.broken(c.m,i,c.st)[0],'')
            j=c.S[0]['id'];c.A[j]['draft']=not c.A[j]['draft'];self.assertEqual(L.broken(c.m,i,c.st)[0],'broken');c.A[j]['draft']=not c.A[j]['draft']
            c.A[j]['version']+=1;self.assertEqual(L.broken(c.m,i,c.st)[0],'broken');c.A[j]['version']-=1
            c.A[i]['draft']=not c.A[i]['draft'];self.assertEqual(L.broken(c.m,i,c.st)[0],'broken');c.A[i]['draft']=not c.A[i]['draft']
            bad=copy.deepcopy(doc);bad['worker_proof']=old;c.reseal(i,bad);self.assertEqual(L.broken(c.m,i,c.st)[0],'broken')
            c.reseal(i,doc);self.assertEqual(L.broken(c.m,i,c.st)[0],'')
if __name__=='__main__':unittest.main(verbosity=2)
