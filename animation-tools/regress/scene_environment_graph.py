"""Static ordinary load and private-scope refusal tests only. Inert upstream
art declarations are not executed or approved; no media, keys, or provider.
"""
import copy,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import run as RUN,media_authority as MA,studio_app as APP
from series import scene_asset_source as SAS
from plan import scene_metric_work as MW,scene_intrinsic_binding as I
from assets import scene_actor_intrinsic as A
from motion import scene_local_metric as LM,scene_runtime as RT,scene_runtime_motion as N,scene_runtime_camera as C,worker as W
from world import scene_environment_input as E,scene_environment_views as V
from regress.typed_story_scene_assembly import A as TEXT_A,B as TEXT_B

def graph(h,text):
    stages=[];owners={}
    def root(id,b,kind='data',path=None):
        f=path or h/(id+'.json')
        if path is None:f.write_bytes(b)
        q=dict(id=id,kind=kind,files=[str(f)],assets={str(f):{'sha256':W.sha(f.read_bytes()),'is':'inert static declaration fixture only'}})
        stages.append(q);a=RUN.stage_artifact_ids(q,h)[0];owners[a]=id;return a
    def command(id,run,inputs,o,diagnostic=False):
        q=dict(id=id,run=run,needs=list(dict.fromkeys(owners[i] for i in inputs)),inputs=inputs,makes=[o],diagnostic=diagnostic);stages.append(q);owners[o['id']]=id;return o['id']
    def stage(id,module,mode,inputs,diagnostic=False):
        out=module.declaration(mode,id) if module in (SAS,LM,RT) else module.declaration(id)
        return command(id,['{py}',module.WORKER,mode],inputs,out,diagnostic)
    def placeholder(id,kind):
        # Static topology only. These intentionally have no execution or
        # authority; signed runtime gates may never pass these fixtures.
        o=dict(id=id,kind=kind,path=id+'/'+id+'.json');stages.append(dict(id=id,run=['{py}','regress/scene_environment_graph.py'],makes=[o],diagnostic=True,needs=[]));owners[id]=id;return id
    raw=root('raw-story',text.encode());aux=[root('reader-'+str(i),b'{}') for i in range(3)]
    src=command('source',['{py}','studio/source_normalization.py','normalize-source'],[raw],dict(id='source',kind='story-source',path='story-source.json'))
    read=command('reading',['{py}','studio/source_normalization.py','normalize-reading'],[raw,src,*aux],dict(id='reading',kind='story-reading',path='story-reading.json'))
    auth=stage('source-scope',SAS,SAS.SOURCE,[raw,src,read]);work=stage('source-work',SAS,SAS.WORK,[auth]);arts={k:placeholder(k,v) for k,v in A.ROLES.items()};intent=placeholder('design-intent',A.OA.KIND)
    actor=stage('actor-intrinsic',A,A.MODE,[auth,work,intent,*arts.values()]);intrinsic=stage('intrinsic',I,I.MODE,[work,actor]);mw=stage('metric-work',MW,MW.MODE,[intrinsic,src,read]);model=root('segment-model',b'',path=W.MODEL.resolve())
    for n in ('first','other'):
        docs=[root(n+'-metric-doc-'+str(i),b'{}') for i in range(5)]
        review=stage(n+'-metric-review',LM,LM.REVIEW,[mw,*docs,arts['rig'],arts['articulation']]);metric=stage(n+'-metric',LM,LM.RETURN,[review]);r=stage(n+'-runtime-review',RT,RT.REVIEW,[metric]);p=stage(n+'-plan',RT,RT.PLAN,[r]);s=stage(n+'-stage',RT,RT.STAGE,[p,metric]);motion=stage(n+'-native',N,N.MODE,[p,s,arts['rig'],arts['articulation'],model],True);cam=stage(n+'-camera',C,C.MODE,[p,s,motion,arts['rig'],arts['articulation']],True);env=stage(n+'-env',E,E.MODE,[p,s,metric],True);stage(n+'-views',V,V.MODE,[env,cam],True)
    return dict(name='scene-environment-static',stages=stages,fps=[24,48,60])

class Tests(unittest.TestCase):
    def test_two_ordinary_static_source_graphs(self):
        for text in (TEXT_A,TEXT_B):
            with tempfile.TemporaryDirectory() as tmp:
                h=Path(tmp).resolve();P=graph(h,text);path=h/'project.json';out=h/'out'
                def load(doc):path.write_bytes(W.canon(doc));return RUN.load(path,out)
                self.assertEqual(load(P)[0],P)
                def change(stage,f):
                    q=copy.deepcopy(P);d=next(x for x in q['stages'] if x['id']==stage);f(d);return q
                for mode,stage,worker in [(E.MODE,'first-env',E), (V.MODE,'first-views',V)]:
                    bad=change(stage,lambda q:q.update(run=['{py}','regress/scene_environment_graph.py']))
                    with self.subTest(mode=mode,fault='generic producer'),self.assertRaisesRegex(RUN.Invalid,'exact private diagnostic source-local environment'):load(bad)
                    bad=change(stage,lambda q:q.update(diagnostic=False))
                    with self.assertRaises(RUN.Invalid):load(bad)
                    # A current exact stage has no omitted sibling/guard-only role.
                    bad=change(stage,lambda q:q.update(guard_inputs=[q['inputs'][0]],inputs=q['inputs'][1:]))
                    with self.assertRaises(RUN.Invalid):load(bad)
                # Same-kind roles from another exact chain, reorder stages to
                # ensure failures are identity, not merely a dependency loop.
                q=copy.deepcopy(P);st=q['stages'];env=next(x for x in st if x['id']=='first-env');view=next(x for x in st if x['id']=='first-views');st.remove(env);st.remove(view);st.extend([env,view]);env['needs'][2]='other-metric';env['inputs'][2]='other-metric'
                with self.assertRaisesRegex(RUN.Invalid,'foreign plan or metric return'):load(q)
                q=copy.deepcopy(P);st=q['stages'];view=next(x for x in st if x['id']=='first-views');st.remove(view);st.append(view);view['needs'][1]='other-camera';view['inputs'][1]='other-camera'
                with self.assertRaisesRegex(RUN.Invalid,'foreign local camera plan/stage'):load(q)
                q=copy.deepcopy(P);st=q['stages'];env=next(x for x in st if x['id']=='first-env');view=next(x for x in st if x['id']=='first-views');st.remove(env);st.remove(view);st.extend([env,view]);env['needs'][0]='other-plan';env['inputs'][0]='other-plan'
                with self.assertRaisesRegex(RUN.Invalid,'foreign plan or metric return'):load(q)
    def test_no_scope_no_source_read(self):
        for module,ids in ((E,['p','s','m']),(V,['e','c'])):
            q=dict(name='fixture',stages=[dict(id='env',run=['{py}',module.WORKER,module.MODE],inputs=ids,makes=[module.declaration('env')],diagnostic=True)])
            self.assertEqual(MA.roster(q,['env'],RUN.coordinator_mode,RUN.MEDIA_MODES)[0]['mode'],module.MODE)
            with self.assertRaises(APP.Held):APP.verify_data_graph(q)
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/'project.json';path.write_bytes(W.canon(q))
                with patch.object(RUN,'load',side_effect=AssertionError('source accessed')),patch.object(RUN,'_run',side_effect=AssertionError('unauthorized environment work')):
                    r,s=RUN.run(path,quiet=True,approved_media=True);self.assertEqual(s,3);self.assertTrue(r['release']['blocked'])
                # Actual inactive private scope, not a simulated approval or
                # universal graph-level before-read policy for metadata intake.
                with patch.object(module.TREE,'selected_tree',side_effect=AssertionError('private tree accessed')) as tree,patch.object(module.PC,'exact') as read:
                    with self.assertRaises(MA.Refused):module.stage_metadata(None,None,None,[],[],None,{},approved_media=True)
                    from types import SimpleNamespace as NS
                    c=NS(m=NS(d={'artifacts':{'env':dict(kind=module.KIND,draft=True,version=1,sha256='a'*64,fp='b'*64)}}),id='env')
                    self.assertEqual(module.gate(c)[0]['verdict'],'NEEDS REVIEW');tree.assert_not_called();read.assert_not_called()
if __name__=='__main__':unittest.main(verbosity=2)
