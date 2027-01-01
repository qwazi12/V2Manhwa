"""Exact actual global audio/source declarations and canonical local scope.
All registered inputs are inert source/numeric metadata fixtures, no PCM/art,
no enrolled source authority, no generated media. No global approval.
"""
import sys,tempfile,unittest,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from studio import scene_production_roles as Q,obligations as OB,run as RUN
from finish import scene_global_audio_production as A,scene_local_audio_intent as LI,scene_local_effects_master as LM
from narration import global_narrator_production as GN
from film import scene_global_visual_admission as V,scene_global_visual_master as VM,scene_global_visual_review as VR,scene_global_mux as GM,scene_global_final_review as F
from finish import scene_global_audio_mix as AM
from world import scene_global_state_admission as ST,approved_native_state_join as J
from series import scene_asset_source as SAS
from regress.scene_production_roles import fixture_graph
from motion import worker as W

def registration(m,P,i,kind,doc,parents,worker,mode,o):
    sid='fixture-'+i;f=m.root/'.store'/sid/'fixture-attempt'/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(W.canon(doc)+b'\n')
    m.register(i,kind,str(f.relative_to(m.root)),parents=parents,draft=False)
    P['stages'].append(dict(id=sid,run=['{py}',worker,mode],makes=[o],inputs=parents,diagnostic=False))
def local_audio(m,P,w,frontier=False):
    # Original supplied source audio intent (metadata only). No sound bytes.
    p=m.root/'audio-intent.json';p.write_bytes(W.canon(dict(format='audio-intent-1',narration='wordless',effects=True,reason='synthetic source scope only')));m.register('audio-intent','audio-intent',p.name,draft=False)
    for n in range(len(w['scenes'])):
        li=f'local-audio-{n}';lm=f'local-effects-{n}'
        registration(m,P,li,LI.KIND,{},[f'runtime-{n}','audio-intent'],LI.WORKER,LI.MODE,LI.declaration(li))
        parents=[f'plan-{n}',li]
        if frontier:
            # Inert registered source metadata, exact closed declaration
            # cardinality only. Real selected master kinds/gates deliberately
            # not admitted: no sound PCM, observer, or actual approval.
            for j in range(7):
                i=f'dummy-{n}-{j}';q=m.root/(i+'.json');q.write_bytes(W.canon({}));m.register(i,'data',q.name,draft=False);parents.append(i)
        registration(m,P,lm,LM.KIND,{},parents,LM.WORKER,LM.MODE,LM.declaration(lm))
    m.d['source']={'event':w['source_event']}
def select(m,P,st):
    with patch.object(m,'source_ok',return_value=True):
        return Q.select(m,P,OB.files_now(m),witness=lambda i,g:True,inputs=st['inputs'],guards=st.get('guard_inputs',[]),construction=RUN.coordinator_mode(st),stage_id=st['id'])
def admission(w,inputs=None):
    n=len(w['scenes']);ids=['source','reading','audio-intent']+[f'{r}-{i}' for i in range(n) for r in ('local-audio','local-effects')]
    return dict(id='global-audio-admission',run=['{py}',A.WORKER,A.MODE],makes=[A.declaration('audio-admission')],inputs=ids if inputs is None else inputs,diagnostic=False)
def visual_roles(m,P,w):
    vids=[];ids=['work']
    for j in range(len(w['scenes'])):
        pi=f'plan-{j}';ids.append(pi)
        for k in (*V.LOCAL[1:],'video'):
            for r in ((24,48,60) if k=='video' else (None,)):
                i=f'visual-{j}-{k}'+(f'-{r}' if r else '');o=dict(id=i,kind=k,path=i+'.json')
                if r:o['fps']=r
                registration(m,P,i,k,{},[pi], Q.MOTION_WORKER if k in ('motion','camera') else 'fixture.py', Q.MOTION if k=='motion' else Q.CAMERA if k=='camera' else 'fixture',o)
                ids.append(i)
                if r==48:vids.append(i)
    vi='global-visual-admission';registration(m,P,vi,V.KIND,{},ids,V.WORKER,V.MODE,V.declaration(vi))
    return vi,vids

class Tests(unittest.TestCase):
    def test_two_actual_canonical_all_scene_admissions_and_missing_roles(self):
        with tempfile.TemporaryDirectory() as temp:
            for n in (0,1):
                h=Path(temp)/str(n);h.mkdir();m,P,w=fixture_graph(h,n);local_audio(m,P,w);st=admission(w);P['stages'].append(st)
                self.assertEqual(RUN.coordinator_mode(st),A.MODE)
                z=select(m,P,st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertEqual(z['canonical_scenes'],[s['scene'] for s in w['scenes']]);self.assertFalse(z['roles']);self.assertFalse(z['global_composition_verified'])
                q=z['global_constructor'];self.assertEqual(len(q['scenes']),2);self.assertEqual([[r['kind'] for r in s['direct_selected']] for s in q['scenes']],[[LI.KIND,LM.KIND]]*2)
                self.assertEqual([s['global_frames'] for s in q['scenes']],[s['global_frames'] for s in w['scenes']])
                # Global mode valid for genuine single scene, but cannot
                # silently omit another canonical scene in a multi story.
                bad=admission(w,st['inputs'][:-2]);P['stages'][-1]=bad
                z=select(m,P,bad);self.assertIsNone(z['scope']);self.assertTrue(z['problems'])
                # Duplicate same-scene audio with a *distinct* artifact ID,
                # equal count but wrong scene association, must refuse.
                li='duplicate-local-audio-0';registration(m,P,li,LI.KIND,{},['runtime-0','audio-intent'],LI.WORKER,LI.MODE,LI.declaration(li));m.d['source']={'event':w['source_event']}
                bad=admission(w,[i if i!='local-audio-1' else li for i in st['inputs']]);P['stages'][-2]=bad
                z=select(m,P,bad);self.assertIsNone(z['scope']);self.assertIn('same-scene',str(z['problems']))
    def test_exact_global_visual_declared_rates_and_all_scene_scope(self):
        with tempfile.TemporaryDirectory() as temp:
            for n,single in ((0,False),(1,True)):
                h=Path(temp)/str(n);h.mkdir();m,P,w=fixture_graph(h,n,single=single)
                ids=['work']
                for j in range(len(w['scenes'])):
                    pi=f'plan-{j}';ids.append(pi)
                    for k in (*V.LOCAL[1:], 'video'):
                        for r in ((24,48,60) if k=='video' else (None,)):
                            i=f'visual-{j}-{k}'+(f'-{r}' if r else '')
                            o=dict(id=i,kind=k,path=i+'.json')
                            if r:o['fps']=r
                            registration(m,P,i,k,{},[pi], Q.MOTION_WORKER if k in ('motion','camera') else 'fixture.py', Q.MOTION if k=='motion' else Q.CAMERA if k=='camera' else 'fixture',o);ids.append(i)
                m.d['source']={'event':w['source_event']}
                def decl(ids):
                    return dict(id='global-visual',run=['{py}',V.WORKER,V.MODE],makes=[V.declaration('visual-admission')],inputs=ids,diagnostic=False)
                st=decl(ids);P['stages'].append(st)
                self.assertEqual(RUN.coordinator_mode(st),V.MODE)
                z=select(m,P,st);self.assertEqual(z['scope'],'whole-source-construction',z['problems'])
                self.assertFalse(z['roles']);self.assertFalse(z['global_composition_verified'])
                # Same number of videos, but repeat 48fps rather than 60.
                d=next(s['makes'][0] for s in P['stages'] if s['makes'][0]['id']=='visual-0-video-60')
                d['fps']=48
                z=select(m,P,st);self.assertIsNone(z['scope']);self.assertIn('delivery rate',str(z['problems']))
    def test_current_global_visual_clip_master_review_exact_rate_and_shared_admission(self):
        with tempfile.TemporaryDirectory() as temp:
            for n,single in ((0,False),(1,True)):
                h=Path(temp)/str(n);h.mkdir();m,P,w=fixture_graph(h,n,single=single)
                vi,vids=visual_roles(m,P,w)
                m.d['source']={'event':w['source_event']}
                def declare(mode,parents,rate):
                    worker=VR.WORKER if mode==VR.MODE else VM.WORKER
                    o=VR.declaration('future',rate) if mode==VR.MODE else VM.declaration(mode,'future',rate)
                    return dict(id='global-visual-next',run=['{py}',worker,mode],makes=[o],inputs=parents,diagnostic=False)
                st=declare(VM.CLIP,[vi]+vids,48);P['stages'].append(st)
                z=select(m,P,st);self.assertEqual(z['scope'],'whole-source-construction',z['problems'])
                self.assertEqual([[r['id'] for r in row['direct_selected']] for row in z['global_constructor']['scenes']],[[i] for i in vids])
                self.assertEqual([r['id'] for r in z['global_constructor']['shared']],[vi])
                bad=declare(VM.CLIP,[vi]+vids,60);P['stages'][-1]=bad
                z=select(m,P,bad);self.assertIsNone(z['scope']);self.assertIn('requested global rate',str(z['problems']))
                P['stages'].pop()
                # Immutable inert bytes for declared private future clip;
                # no pixels, encoder, or real independent review executed.
                ci='global-clip';registration(m,P,ci,VM.CLIP,{},[vi]+vids,VM.WORKER,VM.CLIP,VM.declaration(VM.CLIP,ci,48))
                m.d['source']={'event':w['source_event']}
                st=declare(VM.MASTER,[vi,ci],48);P['stages'].append(st);z=select(m,P,st)
                self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertFalse(any(row['direct_selected'] for row in z['global_constructor']['scenes']))
                P['stages'].pop();mi='global-master';registration(m,P,mi,VM.MASTER,{},[vi,ci],VM.WORKER,VM.MASTER,VM.declaration(VM.MASTER,mi,48))
                m.d['source']={'event':w['source_event']}
                st=declare(VR.MODE,[vi,ci,mi],48);P['stages'].append(st);z=select(m,P,st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertFalse(z['global_composition_verified'])
                bad=declare(VR.MODE,[vi,ci,mi],60);P['stages'][-1]=bad;z=select(m,P,bad);self.assertIsNone(z['scope']);self.assertIn('visual delivery rate',str(z['problems']))
    def test_whole_source_mux_requires_exact_eight_shared_roles_and_rate(self):
        with tempfile.TemporaryDirectory() as temp:
            for n,single in ((0,False),(1,True)):
                h=Path(temp)/str(n);h.mkdir();m,P,w=fixture_graph(h,n,single=single)
                vi,vids=visual_roles(m,P,w);ci='global-clip';mi='global-master';ri='global-visual-review'
                registration(m,P,ci,VM.CLIP,{},[vi]+vids,VM.WORKER,VM.CLIP,VM.declaration(VM.CLIP,ci,48))
                registration(m,P,mi,VM.MASTER,{},[vi,ci],VM.WORKER,VM.MASTER,VM.declaration(VM.MASTER,mi,48))
                registration(m,P,ri,VR.KIND,{},[vi,ci,mi],VR.WORKER,VR.MODE,VR.declaration(ri,48))
                local_audio(m,P,w,frontier=True)
                ai='global-audio-admission';ap='global-audio-pcm';am='global-audio-master'
                registration(m,P,ai,A.KIND,{},admission(w)['inputs'],A.WORKER,A.MODE,A.declaration(ai))
                pcm=[];joins=[]
                for j in range(len(w['scenes'])):
                    x=f'pcm-{j}';q=f'joined-{j}';pcm.append(x);joins.append(q)
                    registration(m,P,x,'sound-worker-pcm',{},[f'plan-{j}'],'fixture.py','fixture',dict(id=x,kind='sound-worker-pcm',path=x+'.json'))
                    registration(m,P,q,J.KIND,{},[f'plan-{j}'],'world/approved_native_state_join.py',J.KIND,dict(id=q,kind=J.KIND,path=q+'.json'))
                registration(m,P,ap,AM.PCM,{},[ai]+pcm,AM.WORKER,AM.PCM,AM.declaration(AM.PCM,ap))
                registration(m,P,am,AM.MASTER,{},[ai,ap],AM.WORKER,AM.MASTER,AM.declaration(AM.MASTER,am))
                si='state-admission';registration(m,P,si,ST.KIND,{},['work']+joins,ST.WORKER,ST.MODE,ST.declaration(si))
                m.d['source']={'event':w['source_event']}
                base=[vi,ci,mi,ri,ai,ap,am,si]
                def decl(mode,ids,rate=48):return dict(id='whole-mux',run=['{py}',GM.WORKER,mode],inputs=ids,makes=[GM.declaration(mode,'future-mux',rate)],diagnostic=False)
                st=decl(GM.ADMISSION,base);P['stages'].append(st)
                z=select(m,P,st);self.assertEqual(z['scope'],'whole-source-construction',z['problems'])
                self.assertEqual({r['kind'] for r in z['global_constructor']['shared']},set(GM.BASE.values()))
                self.assertFalse(any(r['direct_selected'] for r in z['global_constructor']['scenes']));self.assertFalse(z['global_composition_verified'])
                bad=decl(GM.ADMISSION,base[:-1]);P['stages'][-1]=bad
                with self.assertRaises(ValueError):select(m,P,bad)
                bad=decl(GM.ADMISSION,base,60);P['stages'][-1]=bad
                z=select(m,P,bad);self.assertIsNone(z['scope']);self.assertIn('mux delivery rate',str(z['problems']))
                P['stages'].pop()
                # Same typed state kind with foreign producer cannot satisfy
                # exact whole-source predecessor declaration.
                foreign='foreign-state';registration(m,P,foreign,ST.KIND,{},['work']+joins,'fixture.py','fixture',ST.declaration(foreign))
                m.d['source']={'event':w['source_event']};bad=decl(GM.ADMISSION,base[:-1]+[foreign]);P['stages'].append(bad)
                z=select(m,P,bad);self.assertIsNone(z['scope']);self.assertIn('predecessor declaration',str(z['problems']))
                P['stages'].pop()
                admission_id='mux-admission';output_id='mux-output'
                registration(m,P,admission_id,GM.ADMISSION,{},base,GM.WORKER,GM.ADMISSION,GM.declaration(GM.ADMISSION,admission_id,48))
                m.d['source']={'event':w['source_event']};st=decl(GM.OUTPUT,base+[admission_id]);P['stages'].append(st)
                z=select(m,P,st);self.assertEqual(z['scope'],'whole-source-construction',z['problems'])
                P['stages'].pop();registration(m,P,output_id,GM.OUTPUT,{},base+[admission_id],GM.WORKER,GM.OUTPUT,GM.declaration(GM.OUTPUT,output_id,48))
                m.d['source']={'event':w['source_event']};st=decl(GM.DECODED,base+[admission_id,output_id]);P['stages'].append(st)
                z=select(m,P,st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertFalse(z['production_release'])
                # Exact current registered metadata changed; no codec or
                # actual film bytes are used in this structural fixture.
                m.file(si).write_bytes(b'{"changed":true}')
                z=select(m,P,st);self.assertIsNone(z['scope']);self.assertIn('not exact current',str(z['problems']))
    def test_exact_final_review_complete_three_rates_no_local_feed(self):
        from studio import signer as SG
        with tempfile.TemporaryDirectory() as temp:
            for n,single in ((0,False),(1,True)):
                h=Path(temp)/str(n);h.mkdir();m,P,w=fixture_graph(h,n,single=single)
                vi,_=visual_roles(m,P,w);local_audio(m,P,w,frontier=True)
                ai='global-audio-admission';ap='global-audio-pcm';am='global-audio-master'
                registration(m,P,ai,A.KIND,{},admission(w)['inputs'],A.WORKER,A.MODE,A.declaration(ai))
                pcm=[];joins=[]
                for j in range(len(w['scenes'])):
                    x=f'pcm-{j}';q=f'joined-{j}';pcm.append(x);joins.append(q)
                    registration(m,P,x,'sound-worker-pcm',{},[f'plan-{j}'],'fixture.py','fixture',dict(id=x,kind='sound-worker-pcm',path=x+'.json'))
                    registration(m,P,q,J.KIND,{},[f'plan-{j}'],'world/approved_native_state_join.py',J.KIND,dict(id=q,kind=J.KIND,path=q+'.json'))
                registration(m,P,ap,AM.PCM,{},[ai]+pcm,AM.WORKER,AM.PCM,AM.declaration(AM.PCM,ap));registration(m,P,am,AM.MASTER,{},[ai,ap],AM.WORKER,AM.MASTER,AM.declaration(AM.MASTER,am))
                si='state-admission';registration(m,P,si,ST.KIND,{},['work']+joins,ST.WORKER,ST.MODE,ST.declaration(si))
                reviews={};clock=w['clock'];N=clock['native_samples']-1
                for rate in (24,48,60):
                    vids=[f'visual-{j}-video-{rate}' for j in range(len(w['scenes']))]
                    ci=f'global-clip-{rate}';mi=f'global-master-{rate}';vr=f'global-visual-review-{rate}'
                    registration(m,P,ci,VM.CLIP,{},[vi]+vids,VM.WORKER,VM.CLIP,VM.declaration(VM.CLIP,ci,rate));registration(m,P,mi,VM.MASTER,{},[vi,ci],VM.WORKER,VM.MASTER,VM.declaration(VM.MASTER,mi,rate));registration(m,P,vr,VR.KIND,{},[vi,ci,mi],VR.WORKER,VR.MODE,VR.declaration(vr,rate))
                    base=[vi,ci,mi,vr,ai,ap,am,si];ad=f'mux-admission-{rate}';ou=f'mux-output-{rate}';de=f'mux-decode-{rate}';rv=f'final-review-{rate}'
                    registration(m,P,ad,GM.ADMISSION,{},base,GM.WORKER,GM.ADMISSION,GM.declaration(GM.ADMISSION,ad,rate))
                    registration(m,P,ou,GM.OUTPUT,{},base+[ad],GM.WORKER,GM.OUTPUT,GM.declaration(GM.OUTPUT,ou,rate));registration(m,P,de,GM.DECODED,{},base+[ad,ou],GM.WORKER,GM.DECODED,GM.declaration(GM.DECODED,de,rate))
                    st=dict(id='next-review',run=['{py}',F.WORKER,F.REVIEW],inputs=[ad,ou,de],makes=[F.declaration(F.REVIEW,'review-out',rate)],diagnostic=False);P['stages'].append(st);m.d['source']={'event':w['source_event']}
                    z=select(m,P,st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertFalse(z['roles']);self.assertFalse(z['production_release'])
                    P['stages'].pop();registration(m,P,rv,F.REVIEW,{},[ad,ou,de],F.WORKER,F.REVIEW,F.declaration(F.REVIEW,rv,rate))
                    reviews[str(rate)]=dict(review=Q.pin(m,rv),rate=[rate,1],frames_n=clock['exports'][str(rate)])
                ids=[v['review']['id'] for v in reviews.values()]
                st=dict(id='complete-review',run=['{py}',F.WORKER,F.COMPLETE],inputs=ids,makes=[F.declaration(F.COMPLETE,'complete')],diagnostic=False);P['stages'].append(st);m.d['source']={'event':w['source_event']}
                z=select(m,P,st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertFalse(any(r['direct_selected'] for r in z['global_constructor']['scenes']));self.assertFalse(z['roles'])
                # A declaration or one reviewed rate never substitutes for
                # a current complete independently reviewed all-rate record.
                with patch.object(m,'source_ok',return_value=True):
                    z=Q.select(m,P,OB.files_now(m),witness=lambda *x:True)
                    self.assertIn(F.COMPLETE,z['pending_roles']);self.assertNotIn('film',z['roles']);self.assertFalse(z['global_composition_verified'])
                o=next(x['makes'][0] for x in P['stages'] if x['makes'][0]['id']==ids[-1]);old=o['fps'];o['fps']=48
                z=select(m,P,st);self.assertIsNone(z['scope']);self.assertIn('final delivery rates',str(z['problems']));o['fps']=old
                # A rate-qualified mux predecessor or local video is never
                # an independent final reviewed playback proof.
                bad=dict(st,inputs=[ids[0],ids[1],'mux-decode-60']);P['stages'][-1]=bad
                z=select(m,P,bad);self.assertIsNone(z['scope']);self.assertTrue(z['problems'])
                P['stages'][-1]=st
                # Inert metadata control for the exact reducer only; no
                # actual playback approval enrolled or source media read.
                doc=dict(format=F.rules(F.COMPLETE),authority='CURRENT_ALL_RATE_INDEPENDENT_WHOLE_SOURCE_AV_PLAYBACK_REVIEW_ONLY_NO_RELEASE',source=w['source'],reading=w['reading'],source_event=w['source_event'],source_scope_sha256=SG.digest(m.source_scope()),source_work=Q.pin(m,'work'),global_native_range=[0,N],global_samples=[0,N*200],rates=reviews,all_rates_independently_reviewed=True,owner_release_required=True,production_release=False)
                P['stages'].pop();registration(m,P,'complete',F.COMPLETE,doc,ids,F.WORKER,F.COMPLETE,F.declaration(F.COMPLETE,'complete'));m.d['source']={'event':w['source_event']}
                with patch.object(m,'source_ok',return_value=True):
                    z=Q.select(m,P,OB.files_now(m),witness=lambda *x:True);self.assertIn('global_final_playback',z,z['problems']);self.assertFalse(z['global_composition_verified']);self.assertFalse(z['production_release']);self.assertNotIn('film',z['roles'])
                    held=Q.select(m,P,OB.files_now(m));self.assertNotIn('global_final_playback',held)
                    m.file(ids[0]).write_bytes(b'{"changed":true}')
                    held=Q.select(m,P,OB.files_now(m),witness=lambda *x:True);self.assertNotIn('global_final_playback',held);self.assertTrue(held['problems'])
    def test_exact_global_state_scope_requires_each_local_join(self):
        with tempfile.TemporaryDirectory() as temp:
            for n,single in ((0,False),(1,True)):
                h=Path(temp)/str(n);h.mkdir();m,P,w=fixture_graph(h,n,single=single)
                ids=['work']
                for j in range(len(w['scenes'])):
                    i=f'joined-{j}';o=dict(id=i,kind=J.KIND,path=i+'.json')
                    registration(m,P,i,J.KIND,{},[f'plan-{j}'], 'world/approved_native_state_join.py',J.KIND,o);ids.append(i)
                m.d['source']={'event':w['source_event']}
                def decl(ids):
                    return dict(id='global-state',run=['{py}',ST.WORKER,ST.MODE],makes=[ST.declaration('state-admission')],inputs=ids,diagnostic=False)
                st=decl(ids);P['stages'].append(st)
                self.assertEqual(RUN.coordinator_mode(st),ST.MODE)
                z=select(m,P,st);self.assertEqual(z['scope'],'whole-source-construction',z['problems'])
                self.assertEqual([[r['kind'] for r in v['direct_selected']] for v in z['global_constructor']['scenes']],[[J.KIND]]*len(w['scenes']))
                self.assertFalse(z['roles']);self.assertFalse(z['global_composition_verified'])
                bad=decl(ids[:-1]);P['stages'][-1]=bad
                if single:
                    with self.assertRaisesRegex(ValueError,'whole-source state'):select(m,P,bad)
                else:
                    z=select(m,P,bad);self.assertIsNone(z['scope']);self.assertTrue(z['problems'])
    def test_actual_legacy_reconciliation_executes_each_exact_frontier_not_first(self):
        import registry as REG
        from studio import policy as PL,lineage
        actual=Q.select
        with tempfile.TemporaryDirectory() as temp:
            for n,single in ((0,False),(1,True)):
                h=Path(temp)/str(n);h.mkdir();m,P,w=fixture_graph(h,n,single=single);local_audio(m,P,w,frontier=True)
                st=admission(w);P['stages'].append(st)
                # Inert scope and immutable receipt boundary only; all
                # independent policy/machine evidence remains missing.
                def scope(*a,**k):
                    k['witness']=lambda *x:True
                    return actual(*a,**k)
                with patch.object(m,'source_ok',return_value=True),patch.object(lineage,'proven',return_value=True),patch.object(Q,'select',side_effect=scope):
                    probs,r=OB.run_problems(m,P,ROOT,PL.POLICY,registry=REG.Registry(),witness=lambda *x:None,inputs=st['inputs'],construction=A.MODE,direct_inputs=st['inputs'],direct_guards=[],stage_id=st['id'])
                self.assertIsNotNone(r,probs)
                f=r['native_scene_global_frontier_reconciliation']
                self.assertEqual([x['scene'] for x in f['scenes']],[s['scene'] for s in w['scenes']],f['problems'][-2:])
                self.assertEqual([[x['frontier']['artifact']['id'] for x in row['frontiers']] for row in f['scenes']],[[f'local-effects-{j}'] for j in range(len(w['scenes']))])
                self.assertEqual([x['frontiers'][0]['scope'] for x in f['scenes']],['local-construction']*len(w['scenes']))
                self.assertFalse(f['frontier_complete']);self.assertTrue(f['problems']);self.assertTrue(probs);self.assertFalse(f['global_composition_verified'])
    def test_only_exact_false_singleton_rows_after_complete_frontier(self):
        # Reducer control only: disposable fixture coverage audit stands in
        # for fully observed future media. This does not remotely or locally
        # produce any actual positive gate witness. Actual run negative above.
        from studio import scene_global_frontier as GF,lineage,policy as PL
        import registry as REG
        with tempfile.TemporaryDirectory() as temp:
            for n,single in ((0,False),(1,True)):
                h=Path(temp)/str(n);h.mkdir();m,P,w=fixture_graph(h,n,single=single);local_audio(m,P,w,frontier=True)
                st=admission(w);P['stages'].append(st);z=select(m,P,st);files=OB.files_now(m)
                a=Q.constructor_frontiers(m,P,z,files,require_lineage=False)
                rows=[dict(scene=x['scene'],plan=x['plan'],global_frames=x['global_frames'],global_native_range=x['global_native_range'],frontiers=[dict(frontier=f,scope='local-construction',problems=[]) for f in x['frontiers']]) for x in a]
                complete=dict(constructor=st['id'],scenes=rows,frontier_complete=True,problems=[])
                from studio import obligations as OB2
                p=OB2.problem('NO SHOTS','plan','the plan has no shots')
                q=OB2.problem('NO MOVEMENT','movement','the project has no movement data, so nothing in it can be timed')
                src=Q.read(m,'source');u=src['units'][0];k='beat' if u.get('kind')=='sentence' else 'panel'
                v=OB2.problem('STORY NOT SHOWN',u['id'],f'this {k} is in the story and the plan neither shows it nor says specifically why it is left out')
                unknown=OB2.problem('STORY NOT SHOWN','unknown-source-unit',v['detail'])
                with patch.object(m,'source_ok',return_value=True):
                    x=GF.singleton_rows(m,z,complete,files,[p,q,v,unknown])
                    self.assertEqual([x['raw'] for x in x],[p,v])
                    bad=dict(complete,scenes=rows[:-1]);self.assertFalse(GF.singleton_rows(m,z,bad,files,[p,v]))
                    bad=dict(complete,frontier_complete=False);self.assertFalse(GF.singleton_rows(m,z,bad,files,[p,v]))
                    bad=dict(complete,problems=[{'detail':'real independent receipt missing'}]);self.assertFalse(GF.singleton_rows(m,z,bad,files,[p,v]))
                    stale=copy.deepcopy(files);stale['local-effects-0']['stale']='changed';self.assertFalse(GF.singleton_rows(m,z,complete,stale,[p,v]))
                    with patch.object(lineage,'proven',return_value=False):
                        failed=GF.reconcile(m,P,ROOT,PL.POLICY,z,REG.Registry(),lambda *x:None,[],files)
                    self.assertFalse(failed['frontier_complete']);self.assertIn('lineage receipt',str(failed['problems']));self.assertFalse(GF.singleton_rows(m,z,failed,files,[p,v]))
    def test_single_canonical_source_and_original_narrator_separate(self):
        with tempfile.TemporaryDirectory() as temp:
            m,P,w=fixture_graph(Path(temp),0,single=True);local_audio(m,P,w)
            st=admission(w);P['stages'].append(st);z=select(m,P,st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertEqual(len(z['global_constructor']['scenes']),1);self.assertFalse(z['roles'])
            # Exact source-only narrator request uses original normalized
            # source and independent reading, not a local plan/scene.
            si='original-narration-alignment';p=m.root/'narration-metadata.json';p.write_bytes(W.canon({'format':GN.R.SOURCE+'-1'}));m.register(si,GN.R.SOURCE,p.name,draft=False);m.d['source']={'event':w['source_event']}
            n=dict(id='global-narrator-request',run=['{py}',GN.WORKER,GN.REQUEST],makes=[GN.declaration(GN.REQUEST,'request')],inputs=['source','reading','audio-intent',si],diagnostic=False);P['stages'].append(n)
            self.assertEqual(RUN.coordinator_mode(n),GN.REQUEST)
            z=select(m,P,n);self.assertEqual(z['scope'],'whole-source-source-construction',z['problems']);self.assertFalse(z['roles']);self.assertNotIn('file_ids',z);self.assertFalse(z['production_release'])
            bad=dict(n,inputs=['source','reading','audio-intent','plan-0']);P['stages'][-1]=bad;z=select(m,P,bad);self.assertIsNone(z['scope']);self.assertTrue(z['problems'])
if __name__=='__main__':unittest.main(verbosity=2)
