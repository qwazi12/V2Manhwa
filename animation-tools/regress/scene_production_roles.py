"""Exact two source-local ordinary role graphs; all source trust is inert test-only."""
import sys,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from manifest import Manifest
from studio import scene_production_roles as Q,scene_ordinary_plan as OP,obligations as OB
from motion import scene_runtime as RT,scene_local_metric as LM,scene_ordinary_geometry as G,worker as W
from plan import scene_metric_work as MW,scene_intrinsic_binding as IN,story_scene_assembly as SA
from regress.scene_pipeline_requests import source
from regress.scene_local_metric import case
from regress.scene_intrinsic_binding import fixture,pin
from character import skeleton as SK

def fixture_graph(h,k,single=False,delivery=False):
    text,src,reading=source(k,single);a=SA.compile(src,reading);m=Manifest(h/'manifest.json',project='fixture-local-scenes')
    project=dict(name=m.project,fps=[24,48,60],stages=[])
    def put(i,kind,data,parents=(),*,worker=None,mode=None,decl=None):
        if decl is None:decl={'id':i,'kind':kind,'path':i+'.json'}
        sid='s-'+i;folder=h/'.store'/sid/'fixture-unique-attempt';f=folder/decl['path'];f.parent.mkdir(parents=True)
        f.write_bytes(data if isinstance(data,bytes) else W.canon(data)+b'\n');m.register(i,kind,str(f.relative_to(h)),parents=parents,draft=False)
        project['stages'].append(dict(id=sid,run=['{py}',worker,mode],makes=[decl],inputs=list(parents),needs=[],diagnostic=False))
        return Q.pin(m,i)
    sp=put('source','story-source',src,worker='studio/source_normalization.py',mode='normalize-source')
    rp=put('reading','story-reading',reading,['source'],worker='studio/source_normalization.py',mode='normalize-reading')
    work0,w0p,actors,ap,prop,pp=fixture(text,src,reading);work0.update(normalized=sp,reading=rp)
    saved=[];by={z['source_entity']:z for z in actors['actors']}
    for n,s in enumerate(a['scenes']):
        d=h/f'numeric{n}';d.mkdir();args=case(text,d,scene_index=n,source_pair=(src,reading));saved.append(args)
        for actor,key in args[5]['bindings'].items():
            raw=args[7][key];r=by[actor];r['rig']['sha256']=W.sha(raw);r['source_geometry_sha256']=W.sha(raw);r['height_m']=SK.Skeleton(W.exact_json(raw,'fixture')).height
    ip=pin('intrinsic',IN.KIND)
    intrinsic=IN.combine(work0,w0p,actors,ap,prop,pp)
    wp=put('work',MW.KIND,MW.compile(src,reading,sp,rp,work0,w0p,intrinsic,ip),['source','reading'],worker=MW.WORKER,mode=MW.MODE,decl=MW.declaration('work'))
    work=Q.read(m,'work');m.d['source']={'event':work['source_event']}
    for n,args in enumerate(saved):
        j=work['scenes'][n];args[2]=work;args[3]['intent']=LM.intent(work,j);args[9]['cal']['scene_intent']=args[3]['intent'];z=LM.numeric(*args)
        review=put(f'metric-review-{n}',LM.REVIEW,{},['work'],worker=LM.WORKER,mode=LM.REVIEW,decl=LM.declaration(LM.REVIEW,f'metric-review-{n}'))
        metric=dict(format=LM.AR,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',work=wp,source_event=work['source_event'],proof=z,physical_state_verified=False,physical_support_verified=False,production_release=False)
        mp=put(f'metric-{n}',LM.RETURN,metric,[review['id']],worker=LM.WORKER,mode=LM.RETURN,decl=LM.declaration(LM.RETURN,f'metric-{n}'))
        r=RT.source_plan(src,reading,work,wp,metric,mp)
        rv=put(f'local-review-{n}',RT.REVIEW,r,[mp['id']],worker=RT.WORKER,mode=RT.REVIEW,decl=RT.declaration(RT.REVIEW,f'local-review-{n}'))
        runtime=dict(format=RT.rules(RT.PLAN),authority='CURRENT_SIGNED_SOURCE_LOCAL_RUNTIME_PLAN_ONLY',scope=r,production_release=False,physical_state_verified=False)
        pp=put(f'runtime-{n}',RT.PLAN,runtime,[rv['id']],worker=RT.WORKER,mode=RT.PLAN,decl=RT.declaration(RT.PLAN,f'runtime-{n}'))
        pi=put(f'plan-{n}','plan-2',W.canon(r['plan']),[pp['id']],worker=OP.WORKER,mode=OP.MODE,decl=OP.declaration(f'plan-{n}'))
        # Future current local metric constructor declaration. No actual
        # local signed source/art authority or output approval.
        project['stages'].append(dict(id=f'construct-layout-{n}',run=['{py}',G.WORKER,G.LAYOUT],inputs=[pi['id'],mp['id']],makes=[G.declaration(G.LAYOUT,f'layout-{n}')],diagnostic=False))
        if delivery:
            from studio import native_obligation_intent as NOI
            mo=put(f'motion-{n}','motion',{'format':'inert local numeric metadata only'},[pi['id']],worker=Q.MOTION_WORKER,mode=Q.MOTION)
            ex=put(f'exposure-{n}','xsheet',{'format':'inert local numeric metadata only'},[pi['id'],mo['id']],worker='finish/xsheet.py',mode='build')
            pic=put(f'picture-{n}','picture-plan',{'format':'inert local numeric metadata only'},[pi['id'],mo['id'],ex['id']],worker='finish/layerplan.py',mode='build')
            snd=put(f'sound-{n}','sound-plan',{'format':'inert local numeric metadata only'},[pi['id'],mo['id']],worker='finish/soundplan.py',mode='build')
            rates={str(r):{'fps':r,'frames':(j['global_frames'][1]-j['global_frames'][0])*r//24} for r in (24,48,60)}
            noi=dict(format=NOI.RULES,authority='NATIVE_EXPECTED_OBLIGATIONS_ONLY_NOT_MEASURED_OUTPUT',production_release=False,roles=dict(plan=pi,motion=mo,exposure=ex,picture=pic,sound=snd),rates=rates,coverage={'export':{'fps':60,'frames':rates['60']['frames']}})
            put(f'noi-{n}',NOI.KIND,noi,[q['id'] for q in noi['roles'].values()],worker=NOI.WORKER,mode=NOI.KIND,decl=NOI.declaration(f'noi-{n}'))
    # Source grant intentionally inert fixture, live trust not established.
    m.d['source']={'event':work['source_event']}
    return m,project,work

class Tests(unittest.TestCase):
    def test_two_actual_source_scene_graphs(self):
        with tempfile.TemporaryDirectory() as temp:
            for k in (0,1):
                h=Path(temp)/str(k);h.mkdir();m,project,work=fixture_graph(h,k)
                def current(m,**kw):
                    # Test-only witness override exercises exact registered
                    # scope/producer/bytes; no genuine live source review.
                    with patch.object(m,'source_ok',return_value=True):
                        return Q.select(m,project,OB.files_now(m),witness=lambda i,g:True,**kw)
                full=current(m);self.assertEqual(full['scope'],'whole-source',full['problems']);self.assertEqual(full['canonical_scenes'],[s['scene'] for s in work['scenes']]);self.assertEqual(len(full['lanes']),2);self.assertFalse(full['roles']);self.assertFalse(full['global_composition_verified']);self.assertTrue(any(x['role']=='film' for x in full['problems']))
                for n in (0,1):
                    z=current(m,inputs=[f'plan-{n}',f'metric-{n}'],guards=[],construction=G.LAYOUT)
                    self.assertEqual(z['scope'],'local-construction',z['problems']);self.assertEqual(z['scene'],work['scenes'][n]['scene'])
                    self.assertEqual(z['roles']['plan'],f'plan-{n}');self.assertNotIn(f'plan-{1-n}',z['file_ids']);self.assertEqual(z['local_global_native_range'],work['scenes'][n]['native_range'])
                    self.assertEqual(z['local_story'][0]['units'],Q.read(m,f'plan-{n}')['source']['units']);self.assertFalse(z['production_release'])
                    wrong=current(m,inputs=[f'plan-{n}',f'metric-{1-n}'],guards=[],construction=G.LAYOUT);self.assertIsNone(wrong['scope']);self.assertTrue(wrong['problems'])
                    forged=dict(id='foreign-local-layout',run=['{py}',G.WORKER,G.LAYOUT],inputs=[f'plan-{n}',f'metric-{1-n}'],makes=[G.declaration(G.LAYOUT,'foreign-layout')],diagnostic=False)
                    ix=next(i for i,q in enumerate(project['stages']) if q['id']==f'construct-layout-{n}');orig=project['stages'][ix];project['stages'][ix]=forged
                    wrong=current(m,inputs=forged['inputs'],guards=[],construction=G.LAYOUT,stage_id=forged['id']);self.assertIsNone(wrong['scope']);self.assertIn('foreign exact source-local',str(wrong['problems']))
                    project['stages'][ix]=orig
                # Foreign exact declaration with same runtime source is
                # ambiguous even though bytes are otherwise current.
                q=copy.deepcopy(next(x for x in project['stages'] if x['id']=='s-plan-0'));q['id']='fork-plan';q['makes']=[OP.declaration('fork-plan')];project['stages'].append(q)
                fail=current(m);self.assertIsNone(fail['scope']);self.assertTrue(fail['problems']);project['stages'].pop()
                # Other scene current runtime witness can be absent; its
                # global lane is held and this exact selected scene remains.
                with patch.object(m,'source_ok',return_value=True):
                    z=Q.select(m,project,OB.files_now(m),witness=lambda i,g:i!='runtime-1',inputs=['plan-0','metric-0'],guards=[],construction=G.LAYOUT)
                self.assertEqual(z['scope'],'local-construction',z['problems']);self.assertEqual(z['roles']['plan'],'plan-0')
    def test_exact_local_projection_rate_and_all_other_rates_owed(self):
        with tempfile.TemporaryDirectory() as t:
            m,project,w=fixture_graph(Path(t),1,delivery=True)
            def select():
                with patch.object(m,'source_ok',return_value=True):
                    return Q.select(m,project,OB.files_now(m),witness=lambda i,g:True,inputs=['plan-1','metric-1'],guards=[],construction=G.LAYOUT)
            z=select();self.assertEqual(z['scope'],'local-construction',z['problems']);self.assertEqual(z['projection_rate'],60);self.assertEqual(set(z['rates']),{'24','48','60'});self.assertNotIn('film',z['roles'])
            self.assertEqual(z['source_roles']['native-obligation-intent'],'noi-1');self.assertTrue(all(f'film@{r}' in z['pending_roles'] for r in (24,48,60)))
            self.assertNotIn('noi-0',z['file_ids'])
            # The existing visual-only worker supports deterministic
            # artifact-scoped reusable paths; arbitrary aliases do not.
            from studio import role_output as RO
            i='visual-1-48';o=dict(id=i,kind='video',fps=48,path=RO.scoped(i,'visual-48.mov'))
            st=dict(id='s-'+i,run=list(Q.NRS.VIDEO_WORKER),makes=[o],inputs=['plan-1','motion-1'],diagnostic=False);project['stages'].append(st)
            f=Path(t)/'.store'/st['id']/'fixture-attempt'/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b'inert metadata fixture not media')
            m.register(i,'video',str(f.relative_to(t)),parents=st['inputs'],draft=False);m.d['source']={'event':w['source_event']}
            z=select();self.assertTrue(z['rates']['48']['video']['witnessed'],z['problems']);self.assertFalse(z['production_release'])
            o['path']='arbitrary.mov';z=select();self.assertFalse(z['rates']['48']['video']['witnessed']);self.assertTrue(z['problems']);o['path']=RO.scoped(i,'visual-48.mov')
            i='noi-1';doc=Q.read(m,i);a=m.d['artifacts'][i]
            # Metadata-only forged current file; no final video bytes.
            bad=copy.deepcopy(doc);bad['rates'].pop('60');m.file(i).write_bytes(W.canon(bad)+b'\n');m.register(i,a['kind'],a['path'],parents=[q['id'] for q in a['parents']],draft=False);m.d['source']={'event':w['source_event']}
            z=select();self.assertIsNone(z['projection_rate']);self.assertTrue(z['problems']);self.assertNotIn('native-obligation-intent',z['source_roles'])
    def test_single_canonical_lane_not_final(self):
        with tempfile.TemporaryDirectory() as t:
            m,project,w=fixture_graph(Path(t),0,single=True)
            with patch.object(m,'source_ok',return_value=True):
                z=Q.select(m,project,OB.files_now(m),witness=lambda i,g:True)
            self.assertEqual(z['scope'],'whole-source',z['problems']);self.assertEqual(len(z['lanes']),1);self.assertFalse(z['roles']);self.assertFalse(z['global_composition_verified'])
if __name__=='__main__':unittest.main(verbosity=2)
