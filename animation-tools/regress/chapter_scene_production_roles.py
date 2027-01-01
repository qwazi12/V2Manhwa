"""Actual canonical chapter-local numerical source/selector fixtures.

Only the gate/receipt boundary is inert fixture metadata; no actual source
grant, panel media processing, rendering or independent asset approval.
"""
import sys,unittest,tempfile,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'regress')]
from manifest import Manifest
from studio import scene_production_roles as S,chapter_scene_production_roles as CH,obligations as OB,run as RUN,native_asset_coverage as NAC,policy as PL,lineage
from motion import worker as W
from plan import schema as X
from regress.chapter_scene_local_metric import cases

def fixture(h,label,actor,places,props,*,timed=False):
    # Numerical source contexts produced by existing paired, unrelated
    # chapter-reader/schedule/metric controls. Fixture source records do not
    # convey approval; default selector below must fail without witnesses.
    h0=h/'numeric';h0.mkdir();args=list(__import__('regress.chapter_global_source_scope',fromlist=['timed_cases']).timed_cases(h0,label,actor,places,props) if timed else cases(h0,label,actor,places,props))
    q,src,reading,work0=args[0][:4];m=Manifest(h/'manifest.json',project='chapter-fixture')
    P=dict(name=m.project,fps=[24,48,60],stages=[])
    def put(i,k,doc,parents=(),worker=None,mode=None,o=None):
        o=o or dict(id=i,kind=k,path=i+'.json')
        sid='s-'+i;f=h/'.store'/sid/'fixture-attempt'/o['path'];f.parent.mkdir(parents=True,exist_ok=True)
        f.write_bytes(doc if isinstance(doc,bytes) else W.canon(doc)+b'\n')
        m.register(i,k,str(f.relative_to(h)),parents=list(parents),draft=False)
        if worker:P['stages'].append(dict(id=sid,run=['{py}',worker,mode],inputs=list(parents),makes=[o],diagnostic=False))
        return S.pin(m,i)
    pp=put('canonical-package','data',{'request':q})
    cp=put('chapter-record','chapter-source-record',{},['canonical-package'],worker='series/chapter_source_record.py',mode='chapter-current-source-replay')
    sp=put('normalized','story-source',src,['canonical-package','chapter-record'],worker='studio/source_normalization.py',mode='normalize-source')
    rp=put('reading','story-reading',reading,['normalized','canonical-package'],worker='studio/source_normalization.py',mode='normalize-reading')
    work=copy.deepcopy(work0);work.update(source=pp,normalized=sp,reading=rp,chapter_record=cp,actual_source_coverage_verified=True)
    parents=['canonical-package','chapter-record','normalized','reading']
    if timed:
        # Inert original narrator role shape only. No actual PCM identity
        # or enrolled source/reviewer granted by this scope fixture.
        from narration import chapter_scene_narration_record as N
        put('timing-request',N.REQUEST,{},['canonical-package','normalized','reading'],worker=N.WORKER,mode=N.REQUEST,o=N.declaration(N.REQUEST,'timing-request'))
        put('original-narrator',N.AUDIO,{})
        tp=put('timing',N.NARRATOR,work['narration_record'],['timing-request','original-narrator'],worker=N.WORKER,mode=N.NARRATOR,o=N.declaration(N.NARRATOR,'timing'))
        work['narration_timing']=tp;parents.append('timing')
    work['scope_sha256']=X.sha({k:v for k,v in work.items() if k!='scope_sha256'})
    wp=put('work',CH.MW.KIND,work,parents,worker=CH.MW.WORKER,mode=CH.MW.MODE,o=CH.MW.declaration('work'))
    for n,x in enumerate(args):
        x[3]=work
        # Derived numerical bound exact updated fixture package pin.
        j=work['scenes'][n];intent=CH.LM.intent(work,j);x[4]['intent']=intent;x[10]['cal']['scene_intent']=intent
        proof=CH.LM.numeric(*x)
        rv=put(f'metric-review-{n}',CH.LM.REVIEW,{},['work'],worker=CH.LM.WORKER,mode=CH.LM.REVIEW,o=CH.LM.declaration(CH.LM.REVIEW,f'metric-review-{n}'))
        metric=dict(format=CH.LM.AR,work=wp,source_event=work['source_event'],proof=proof,authority='CURRENT_SIGNED_LOCAL_DOCUMENTARY_NUMERIC_SCOPE_ONLY',physical_state_verified=False,physical_support_verified=False,production_release=False)
        mi=f'metric-{n}';mp=put(mi,CH.LM.RETURN,metric,[rv['id']],worker=CH.LM.WORKER,mode=CH.LM.RETURN,o=CH.LM.declaration(CH.LM.RETURN,mi))
        review=CH.RT.source_plan(q,src,reading,work,wp,metric,mp);i=f'review-{n}'
        rvp=put(i,CH.RT.REVIEW,review,[mi],worker=CH.RT.WORKER,mode=CH.RT.REVIEW,o=CH.RT.declaration(CH.RT.REVIEW,i))
        runtime=dict(format=CH.RT.rules(CH.RT.PLAN),review=rvp,scope=review,reviews={},authority='CURRENT_SIGNED_CHAPTER_LOCAL_RUNTIME_PLAN_ONLY',production_release=False,physical_state_verified=False)
        ri=f'runtime-{n}';rt=put(ri,CH.RT.PLAN,runtime,[i],worker=CH.RT.WORKER,mode=CH.RT.PLAN,o=CH.RT.declaration(CH.RT.PLAN,ri))
        pi=f'plan-{n}';put(pi,'plan-2',W.canon(review['plan']),[ri],worker=CH.OP.WORKER,mode=CH.OP.PLAN,o=CH.OP.declaration(CH.OP.PLAN,pi))
        P['stages'].append(dict(id=f'layout-stage-{n}',run=['{py}',CH.OP.WORKER,CH.OP.LAYOUT],inputs=[pi,mi],makes=[CH.OP.declaration(CH.OP.LAYOUT,f'layout-{n}')],diagnostic=False))
    m.d['source']={'event':work['source_event']}
    return m,P,work

def chapter_scope_fixture(h,label,actor,places,props,*,timed=False):
    from studio import chapter_global_source_scope as C
    m,P,w=fixture(h,label,actor,places,props,timed=timed);source=S.read(m,'normalized');reading=S.read(m,'reading');q=S.read(m,'canonical-package')['request']
    rows=[];ids=['work']
    for j,x in enumerate(w['scenes']):
        ri,pi,mi=f'runtime-{j}',f'plan-{j}',f'metric-{j}';ids.extend([ri,pi])
        rows.append(dict(scene=x['scene'],runtime=S.read(m,ri),runtime_pin=S.pin(m,ri),metric=S.read(m,mi),metric_pin=S.pin(m,mi),plan=S.read(m,pi),plan_pin=S.pin(m,pi)))
    d=C.scope(q,source,reading,w,S.pin(m,'work'),rows)
    # Inert fixture-only current source receipt shape; actual selector
    # without independent current private scope will refuse it.
    d=C.CN.sealed(dict({k:v for k,v in d.items() if k!='scope_sha256'},current_source_scope_verified=True,source_panel_coverage_verified=True,**({'original_narrator_clock_verified':True} if timed else {})),'scope_sha256')
    o=C.declaration('cgss');st=dict(id='cgss-stage',run=['{py}',C.WORKER,C.MODE],makes=[o],inputs=ids,diagnostic=False)
    f=h/'.store'/st['id']/'fixture-attempt'/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(W.canon(d)+b'\n');m.register('cgss',C.KIND,str(f.relative_to(h)),parents=ids,draft=False);P['stages'].append(st);m.d['source']={'event':w['source_event']}
    return m,P,w,d

class Tests(unittest.TestCase):
    def test_two_canonical_chapter_sources_and_foreign_local_metric(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();m,P,w=fixture(h,label,who,places,props)
                with patch.object(m,'source_ok',return_value=True):
                    for n,j in enumerate(w['scenes']):
                        s=next(k for k in P['stages'] if k['id']==f'layout-stage-{n}')
                        self.assertEqual(RUN.coordinator_mode(s),CH.OP.LAYOUT)
                        z=S.select(m,P,OB.files_now(m),inputs=s['inputs'],guards=[],construction=CH.OP.LAYOUT,stage_id=s['id'],witness=lambda *x:True)
                        self.assertEqual(z['scope'],'local-construction',z['problems'])
                        self.assertEqual(z['origin'],CH.ORIGIN);self.assertEqual(z['scene'],j['scene']);self.assertEqual(z['roles']['plan'],f'plan-{n}');self.assertEqual(z['local_global_native_range'],[v*10 for v in j['global_frames']])
                        self.assertEqual(z['local_story_authority']['source_panels'],j['source_panels']);self.assertEqual(z['local_story_authority']['chapter_source'],w['source'])
                        self.assertFalse(z['global_composition_verified']);self.assertFalse(z['production_release'])
                        # Existing real gate/receipt path must not adopt
                        # mocked upstream source approval in live selection.
                        held=S.select(m,P,OB.files_now(m),inputs=s['inputs'],guards=[],construction=CH.OP.LAYOUT,stage_id=s['id'])
                        self.assertTrue(held['problems']);self.assertNotEqual(held['scope'],'local-construction')
                    if len(w['scenes'])>1:
                        s=next(k for k in P['stages'] if k['id']=='layout-stage-0');s['inputs']=['plan-0','metric-1']
                        held=S.select(m,P,OB.files_now(m),inputs=s['inputs'],guards=[],construction=CH.OP.LAYOUT,stage_id=s['id'],witness=lambda *x:True)
                        self.assertIsNone(held['scope']);self.assertIn('foreign exact source-local',str(held['problems']))
    def test_exact_prelocal_documentary_identity_without_future_plan_and_no_fake_authority(self):
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();m,P,w=fixture(h,label,who,places,props)
                with patch.object(m,'source_ok',return_value=True):
                    # Exact current approved runtime plan constructor before
                    # the ordinary plan exists (declared local metadata only).
                    pre=copy.deepcopy(P);pre['stages']=[k for k in pre['stages'] if not any(o['kind']=='plan-2' for o in k['makes']) and not k['id'].startswith('layout-stage-')]
                    st=next(k for k in pre['stages'] if k['id']=='s-runtime-0')
                    z=S.select(m,pre,OB.files_now(m),inputs=st['inputs'],guards=[],construction=CH.RT.PLAN,stage_id=st['id'],witness=lambda *x:True)
                    self.assertEqual(z['scope'],'pre-local-construction',z['problems']);self.assertEqual(z['chapter_source_cohort']['chapter_source'],w['source'])
                    self.assertIs(NAC.local_owners(z),NAC.CHAPTER_LOCAL_OWNERS)
                    local=next(k for k in P['stages'] if k['id']=='layout-stage-0')
                    pack=OB.pack_from_run(m,P,ROOT,direct_inputs=local['inputs'],direct_guards=[],construction=CH.OP.LAYOUT,stage_id=local['id'],role_witness=lambda *x:True)
                    scope=pack['native_role_selection'];self.assertEqual(scope['origin'],CH.ORIGIN);self.assertEqual(pack['story'][0],scope['local_story'][0]);self.assertNotIn('approved-typed-scene-runtime-plan',NAC.local_owners(scope))
                    for kind in ('motion','stage','metric-layout','skeleton','asset-pack','articulation','picture-plan','rendered','video','film','xsheet'):
                        self.assertNotIn(kind,NAC.local_owners(scope))
                    # Actual input fixture cannot obtain metadata ownership
                    # without current immutable private source route receipt.
                    with patch.object(lineage,'proven',return_value=False):
                        with self.assertRaisesRegex(ValueError,'receipt'):
                            NAC.declared(m,P,pack['files'],PL.POLICY,'work',local_scope=scope)
                    # Forged missing cohort must not qualify as chapter local.
                    self.assertFalse(NAC.local_owners(dict(origin=CH.ORIGIN,scope='pre-local-construction')))
    def test_common_native_constructor_requires_exact_chapter_binding(self):
        from assets import chapter_scene_ordinary_actor_binding as CAB
        from motion import scene_ordinary_motion as SOM
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();m,P,w=fixture(h,label,who,places,props)
                def staged(i,o,parents,worker,mode,doc,stage=None):
                    st=stage or dict(id='s-'+i,run=['{py}',worker,mode],inputs=parents,makes=[o],diagnostic=False)
                    if stage is None:P['stages'].append(st)
                    f=h/'.store'/st['id']/'fixture-attempt'/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(W.canon(doc)+b'\n')
                    m.register(i,o['kind'],str(f.relative_to(h)),parents=parents,draft=False)
                def data(i,k,doc={}):
                    f=h/(i+'.json');f.write_bytes(W.canon(doc));m.register(i,k,f.name,draft=False)
                # Only inert registered metadata for future independent
                # actor artwork. Do not confer actual gate authority.
                data('rig','skeleton');data('sheet','character-sheet');data('pack','asset-pack');data('adoption',CAB.ROLES['adoption']);data('articulation','articulation');data('model','data')
                data('chapter-intrinsic',CAB.I.BIND)
                for j in range(len(w['scenes'])):
                    pi,mi,ri=f'plan-{j}',f'metric-{j}',f'runtime-{j}';li,si,rs,bi=f'layout-{j}',f'stage-{j}',f'runtime-stage-{j}',f'cab-{j}'
                    lp=next(x for x in P['stages'] if x['id']==f'layout-stage-{j}')
                    mt=S.read(m,mi)
                    staged(li,lp['makes'][0],[pi,mi],CH.OP.WORKER,CH.OP.LAYOUT,mt['proof']['layout'],lp)
                    staged(rs,CH.RT.declaration(CH.RT.STAGE,rs),[ri,mi],CH.RT.WORKER,CH.RT.STAGE,{})
                    staged(si,CH.OP.declaration(CH.OP.STAGE,si),[pi,li,rs],CH.OP.WORKER,CH.OP.STAGE,mt['proof']['stage'])
                    staged(bi,CAB.declaration(bi),[pi,li,si,'chapter-intrinsic','rig','sheet','pack','adoption','articulation'],CAB.WORKER,CAB.MODE,{})
                    P['stages'].append(dict(id=f'motion-stage-{j}',run=['{py}',SOM.WORKER,SOM.MOTION],inputs=[pi,li,si,bi,'rig','sheet','articulation','model'],makes=[SOM.declaration(SOM.MOTION,f'motion-{j}')],diagnostic=False))
                m.d['source']={'event':w['source_event']}
                with patch.object(m,'source_ok',return_value=True):
                    st=next(x for x in P['stages'] if x['id']=='motion-stage-0');self.assertEqual(RUN.coordinator_mode(st),SOM.MOTION)
                    z=S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=SOM.MOTION,stage_id=st['id'],witness=lambda *x:True)
                    self.assertEqual(z['scope'],'local-construction',z['problems']);self.assertEqual(z['source_roles']['actor-binding'],'cab-0');self.assertFalse(z['production_release'])
                    # Inert existing registered motion descriptor only:
                    # the actual master gate/solver is not mocked as proof.
                    staged('motion-0',st['makes'][0],st['inputs'],SOM.WORKER,SOM.MOTION,{},st)
                    m.d['source']={'event':w['source_event']}
                    cam=dict(id='camera-stage-0',run=['{py}',SOM.WORKER,SOM.CAMERA],inputs=['plan-0','stage-0','motion-0','cab-0','rig'],guard_inputs=['articulation'],makes=[SOM.declaration(SOM.CAMERA,'camera-0')],diagnostic=False)
                    P['stages'].append(cam);self.assertEqual(RUN.coordinator_mode(cam),SOM.CAMERA)
                    z=S.select(m,P,OB.files_now(m),inputs=cam['inputs'],guards=cam['guard_inputs'],construction=SOM.CAMERA,stage_id=cam['id'],witness=lambda *x:True)
                    self.assertEqual(z['scope'],'local-construction',z['problems']);self.assertEqual(z['source_roles']['movement'],'motion-0');self.assertFalse(z['global_composition_verified'])
                    if len(w['scenes'])>1:
                        old=st['inputs'];st['inputs']=[i if i!='cab-0' else 'cab-1' for i in old]
                        held=S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=SOM.MOTION,stage_id=st['id'],witness=lambda *x:True);self.assertIsNone(held['scope']);self.assertTrue(held['problems'])
                        st['inputs']=old
                    data('original-actor',SOM.ACTOR);m.d['source']={'event':w['source_event']};st['inputs']=[i if i!='cab-0' else 'original-actor' for i in st['inputs']]
                    held=S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=SOM.MOTION,stage_id=st['id'],witness=lambda *x:True);self.assertIsNone(held['scope']);self.assertIn('original role',str(held['problems']).replace('typed-original','original'))
    def test_current_shared_chapter_source_guard_keeps_local_lane_only(self):
        from render import request_production as RQ
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();m,P,w,d=chapter_scope_fixture(h,label,who,places,props)
                def given(i,k,parents=(),guards=()):
                    f=h/(i+'.json');f.write_bytes(b'{}');m.register(i,k,f.name,parents=list(parents),guard_parents=list(guards),draft=False)
                n=len(w['scenes'])-1;pi=f'plan-{n}'
                for k in ('motion','camera','xsheet','picture-plan','asset-pack'):given(k,k,[pi])
                for k in ('prop-continuity-production','approved-native-state-join'):given(k,k,[pi])
                st=dict(id='request',run=['{py}',RQ.WORKER,RQ.MODE],inputs=['motion','camera','xsheet','picture-plan','asset-pack'],guard_inputs=['prop-continuity-production','approved-native-state-join','cgss'],makes=[dict(id='rq',kind=RQ.KIND,path=RQ.PATH)],diagnostic=False);P['stages'].append(st)
                self.assertEqual(RUN.coordinator_mode(st),RQ.MODE)
                m.d['source']={'event':w['source_event']}
                def select(wit=lambda *x:True):
                    return S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=st['guard_inputs'],construction=RQ.MODE,stage_id=st['id'],witness=wit)
                with patch.object(m,'source_ok',return_value=True):
                    z=select();self.assertEqual(z['scope'],'local-construction',z['problems']);self.assertEqual(z['roles']['plan'],pi);self.assertIn('cgss',z['file_ids']);self.assertFalse(z['production_release'])
                    if n:self.assertNotIn('plan-0',z['file_ids'])
                    self.assertIsNone(select(lambda i,g:i!='cgss')['scope'])
                    self.assertIsNone(select(None)['scope'])
                    # Guard-only blessing cannot hide another local producer
                    # or direct selected whole-source role.
                    if n:
                        given('foreign','data',['plan-0']);m.d['source']={'event':w['source_event']}
                        st['guard_inputs'].append('foreign');self.assertIsNone(select()['scope']);st['guard_inputs'].pop()
                    st['guard_inputs'].remove('cgss');st['inputs'].append('cgss')
                    self.assertIsNone(select()['scope']);st['inputs'].pop();st['guard_inputs'].append('cgss')
                    m.file('cgss').write_bytes(b'{}');self.assertIsNone(select()['scope'])
    def test_exact_chapter_local_audio_selected_shared_source_and_downstream(self):
        from finish import chapter_local_audio_work as D,chapter_local_audio_intent as A
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();m,P,w,d=chapter_scope_fixture(h,label,who,places,props)
                intent=h/'audio-intent.json';doc=dict(format='audio-intent-1',narration='wordless',effects=True,reason='inert source work')
                intent.write_bytes(W.canon(doc));m.register('audio-intent','audio-intent',intent.name,draft=False);m.d['source']={'event':w['source_event']}
                j=len(w['scenes'])-1;pi,ri=f'plan-{j}',f'runtime-{j}'
                with patch.object(m,'source_ok',return_value=True):
                    for u in (D,A):
                        st=dict(id='local-audio',run=['{py}',u.WORKER,u.MODE],makes=[u.declaration('local-audio')],inputs=['cgss',pi,'audio-intent'],diagnostic=u==D);P['stages'].append(st)
                        self.assertEqual(RUN.coordinator_mode(st),u.MODE)
                        def select(wit=lambda *x:True):
                            return S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=st.get('guard_inputs',[]),construction=u.MODE,stage_id=st['id'],witness=wit)
                        z=select();self.assertEqual(z['scope'],'local-diagnostic-construction' if u==D else 'local-construction',z['problems']);self.assertEqual(z['scene'],w['scenes'][j]['scene']);self.assertFalse(z['production_release'])
                        if j:self.assertNotIn('plan-0',z['file_ids'])
                        self.assertIsNone(select(lambda i,g:i!='cgss')['scope']);self.assertIsNone(select(None)['scope'])
                        st['guard_inputs']=['cgss'];st['inputs'].remove('cgss');self.assertIsNone(select()['scope']);st['inputs'].append('cgss');st.pop('guard_inputs')
                        if u==D:P['stages'].pop()
                    # Actual current source-only artifact metadata fixture,
                    # not an approved audio or independent media witness.
                    output=A.scope(d,S.pin(m,'cgss'),w,S.pin(m,'work'),S.read(m,pi),S.pin(m,pi),S.read(m,ri),S.pin(m,ri),doc,S.pin(m,'audio-intent'),intent_raw=intent.read_bytes())
                    f=h/'.store'/'local-audio'/'fixture-attempt'/st['makes'][0]['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(W.canon(output)+b'\n');m.register('local-audio',A.KIND,str(f.relative_to(h)),parents=st['inputs'],draft=False);m.d['source']={'event':w['source_event']}
                    follow=dict(id='sound-scope',run=['{py}','finish/shot_plan.py','native-shots'],makes=[dict(id='shots',kind='shot-plan',path='shots.json')],inputs=[pi,'local-audio'],diagnostic=False);P['stages'].append(follow)
                    z=S.select(m,P,OB.files_now(m),inputs=follow['inputs'],guards=[],stage_id=follow['id'],witness=lambda *x:True)
                    self.assertEqual(z['scope'],'local-construction',z['problems']);self.assertEqual(z['roles']['plan'],pi);self.assertIn('local-audio',z['file_ids'])
                    if j:self.assertNotIn('plan-0',z['file_ids'])
                    z=S.select(m,P,OB.files_now(m),inputs=follow['inputs'],guards=[],stage_id=follow['id'],witness=lambda i,g:i!='local-audio')
                    self.assertIsNone(z['scope'])
    def test_canonical_pre_metric_narrator_source_is_not_typed_scene_partition(self):
        from narration import chapter_scene_narration_record as N
        from series import chapter_scene_asset_source as C
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();m,P,w,d=chapter_scope_fixture(h,label,who,places,props)
                # Prior current source-only typed records. Actual source
                # grant and independent signatures deliberately unavailable.
                def put(i,o,parents,worker,mode,doc):
                    f=h/'.store'/('s-'+i)/'fixture-attempt'/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(W.canon(doc)+b'\n');m.register(i,o['kind'],str(f.relative_to(h)),parents=parents,draft=False);P['stages'].append(dict(id='s-'+i,run=['{py}',worker,mode],inputs=parents,makes=[o],diagnostic=False));return S.pin(m,i)
                src=S.read(m,'normalized');rd=S.read(m,'reading');q=S.read(m,'canonical-package')['request'];scope=C.source_scope(q,src,rd);natural,request=N.T.request(q,src,rd)
                au=put('source-authority',C.declaration(C.SOURCE,'source-authority'),['canonical-package','chapter-record','normalized','reading'],C.WORKER,C.SOURCE,{})
                doc=dict(format=C.WORK_RULE,source_authority=au,source=w['source'],normalized=w['normalized'],reading=w['reading'],chapter_record=w['chapter_record'],source_event=w['source_event'],scene_scope=scope,jobs=C.jobs(scope),production_release=False)
                wp=put('source-work',C.declaration(C.WORK,'source-work'),['source-authority'],C.WORKER,C.WORK,doc)
                for i,k,d0 in [('intent','audio-intent',dict(format='audio-intent-1',narration='spoken',effects=True,reason='inert original narrator scope')),('meta',N.R.SOURCE,{}),('original-audio',N.AUDIO,{})]:
                    f=h/(i+'.json');f.write_bytes(W.canon(d0));m.register(i,k,f.name,draft=False)
                m.d['source']={'event':w['source_event']}
                st=dict(id='narrator-request',run=['{py}',N.WORKER,N.REQUEST],makes=[N.declaration(N.REQUEST,'nr')],inputs=['source-work','intent','meta'],diagnostic=False);P['stages'].append(st)
                def select(st,wit=lambda *x:True):
                    with patch.object(m,'source_ok',return_value=True):return S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=RUN.coordinator_mode(st),stage_id=st['id'],witness=wit)
                # Never call typed-original scene assembly on chapter panel
                # source, even when underlying normalized text could parse.
                with patch.object(S.SA,'compile',side_effect=AssertionError('typed scene partition cannot authorize chapter')) as wrong:
                    z=select(st);self.assertEqual(z['scope'],'whole-source-source-construction',z['problems']);self.assertEqual(z['origin'],CH.ORIGIN);self.assertEqual(z['canonical_scenes'],[x['scene'] for x in natural['scenes']]);self.assertFalse(z['global_constructor']['source']['measured_narration_verified']);wrong.assert_not_called()
                    self.assertNotEqual(select(st,None)['scope'],'whole-source-source-construction');self.assertIsNone(select(st,lambda i,g:i!='source-work')['scope'])
                P['stages'].pop()
                nr=dict(format=N.rules(N.REQUEST),work=wp,source=w['source'],reading=w['reading'],source_event=w['source_event'],global_audio_intent=S.pin(m,'intent'),original_metadata=S.pin(m,'meta'),timing={'request':request},actual_pcm_verified=False,independent_review_verified=False,production_release=False)
                put('nr',N.declaration(N.REQUEST,'nr'),['source-work','intent','meta'],N.WORKER,N.REQUEST,nr);m.d['source']={'event':w['source_event']}
                st=dict(id='narrator-return',run=['{py}',N.WORKER,N.NARRATOR],makes=[N.declaration(N.NARRATOR,'narrator')],inputs=['nr','original-audio'],diagnostic=False);P['stages'].append(st)
                z=select(st);self.assertEqual(z['scope'],'whole-source-source-construction',z['problems']);self.assertFalse(z['global_constructor']['source']['measured_narration_verified']);self.assertIsNone(select(st,lambda i,g:i!='nr')['scope'])
                m.file('nr').write_bytes(b'{}');self.assertIsNone(select(st)['scope'])
    def test_current_chapter_global_audio_mux_and_complete_roles(self):
        from finish import chapter_local_audio_intent as CI,scene_local_effects_master as LM,scene_global_audio_production as G,scene_global_audio_mix as AM
        from film import scene_global_visual_admission as V,scene_global_visual_master as VM,scene_global_visual_review as VR,scene_global_mux as M,scene_global_final_review as F
        from world import chapter_global_state_admission as CS,approved_native_state_join as J
        from studio import signer as SG
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();m,P,w,c=chapter_scope_fixture(h,label,who,places,props);cp=S.pin(m,'cgss')
                def put(i,o,parents,worker,mode,doc):
                    st=dict(id='s-'+i,run=['{py}',worker,mode],inputs=parents,makes=[o],diagnostic=False);P['stages'].append(st)
                    f=h/'.store'/st['id']/'fixture-attempt'/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(W.canon(doc)+b'\n')
                    m.register(i,o['kind'],str(f.relative_to(h)),parents=parents,draft=False);m.d['source']={'event':w['source_event']};return S.pin(m,i)
                a=dict(format='audio-intent-1',narration='wordless',effects=True,reason='inert test-only source document')
                f=h/'audio-intent.json';f.write_bytes(W.canon(a));m.register('intent','audio-intent',f.name,draft=False);m.d['source']={'event':w['source_event']}
                ip=S.pin(m,'intent');common=dict(origin=CH.ORIGIN,source_work=cp,source=c['source'],normalized=c['normalized'],reading=c['reading'],chapter_record=c['chapter_record'],source_event=c['source_event'],chapter_scope_sha256=c['scope_sha256'],join_sha256=c['scope_sha256'],global_native_range=c['global_native_range'],global_samples=c['global_samples'],metric_work=c['source_work'],production_release=False)
                lids=[];pcm=[];tracks=[];vis=[];joins=[]
                for n,r in enumerate(c['scenes']):
                    pi,ri=f'plan-{n}',f'runtime-{n}';li,mi,ei=f'local-intent-{n}',f'local-master-{n}',f'local-effect-{n}'
                    d=CI.scope(c,cp,w,S.pin(m,'work'),S.read(m,pi),S.pin(m,pi),S.read(m,ri),S.pin(m,ri),a,ip,intent_raw=f.read_bytes())
                    lp=put(li,CI.declaration(li),['cgss',pi,'intent'],CI.WORKER,CI.MODE,d)
                    ep=put(ei,dict(id=ei,kind='sound-worker-pcm',path=ei+'.json'),[pi,li],'fixture.py','fixture',{})
                    md=dict(common,chapter_scope=cp,ordinary_plan=S.pin(m,pi),scene=r['scene'])
                    lids.extend([li,mi]);pcm.append(ei);tracks.append(dict(scene=r['scene'],effects=ep,global_samples=r['global_samples'],local_samples=r['local_samples'],local_voice_included=False,tail_imported=False,gain=[1,1],resample=False,fade=False))
                    # These are inert typed declarations only; actual C2/C3,
                    # motion, media and state witnesses do not exist.
                    ji=f'join-{n}';put(ji,dict(id=ji,kind=J.KIND,path=ji+'.json'),[pi],'world/approved_native_state_join.py',J.KIND,{})
                    joins.append(ji)
                    from motion import scene_ordinary_motion as SOM
                    for k in ('motion','camera','shot-plan','native-obligation-intent','rendered'):
                        i=f'{k}-{n}'
                        if k in ('motion','camera'):
                            md=SOM.MOTION if k=='motion' else SOM.CAMERA
                            put(i,SOM.declaration(md,i),[pi],SOM.WORKER,md,{})
                        else:put(i,dict(id=i,kind=k,path=i+'.json'),[pi],'fixture.py','fixture',{})
                        vis.append(i)
                    extra=[]
                    for k in ('sound-plan','sound-worker-report','soundtrack','voice','mix'):
                        i=f'{k}-{n}';put(i,dict(id=i,kind='sound-worker-pcm' if k in ('voice','mix') else k,path=i+'.json'),[pi,li],'fixture.py','fixture',{});extra.append(i)
                    put(mi,LM.declaration(mi),[li,ei,f'motion-{n}',f'shot-plan-{n}',*extra],LM.WORKER,LM.MODE,dict(common,chapter_scope=cp,ordinary_plan=S.pin(m,pi),scene=r['scene']))
                    vis.append(pi)
                    for rate in (24,48,60):
                        i=f'video-{n}-{rate}';put(i,dict(id=i,kind='video',path=i+'.json',fps=rate),[pi],'fixture.py','fixture',{});vis.append(i)
                def choose(st,skip=None):
                    try:mode=RUN.coordinator_mode(st)
                    except ValueError as e:return dict(scope=None,problems=[str(e)])
                    with patch.object(m,'source_ok',return_value=True):return S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=mode,stage_id=st['id'],witness=lambda i,g:i!=skip)
                def pending(mode,worker,o,parents):
                    st=dict(id='pending',run=['{py}',worker,mode],inputs=parents,makes=[o],diagnostic=False);P['stages'].append(st);return st
                def good(st):
                    z=choose(st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertEqual(z['global_constructor']['source']['chapter_scope'],cp);self.assertFalse(z['production_release']);self.assertFalse(z['global_composition_verified']);P['stages'].pop();return z
                parents=['cgss','intent',*lids];st=pending(G.MODE,G.WORKER,G.declaration('ga'),parents)
                z=choose(st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertIsNone(choose(st,skip='local-master-0')['scope'])
                st['inputs']=parents[:-2];self.assertIsNone(choose(st)['scope']);st['inputs']=parents;good(st)
                gd=dict(common,format=G.RULES,authority='CURRENT_APPROVED_WHOLE_SOURCE_EXACT_LOCAL_EFFECTS_AND_ORIGINAL_NARRATOR_ADMISSION_ONLY',actual_mix_verified=False,scenes=tracks,original_narrator=None)
                put('ga',G.declaration('ga'),parents,G.WORKER,G.MODE,gd)
                st=pending(AM.PCM,AM.WORKER,AM.declaration(AM.PCM,'pcm'),['ga',*pcm]);good(st)
                put('pcm',AM.declaration(AM.PCM,'pcm'),['ga',*pcm],AM.WORKER,AM.PCM,{})
                st=pending(AM.MASTER,AM.WORKER,AM.declaration(AM.MASTER,'am'),['ga','pcm']);good(st)
                put('am',AM.declaration(AM.MASTER,'am'),['ga','pcm'],AM.WORKER,AM.MASTER,common)
                put('state',CS.declaration('state'),['cgss',*joins],CS.WORKER,CS.MODE,common)
                put('va',V.declaration('va'),['cgss',*vis],V.WORKER,V.MODE,common)
                reviews=[];roles=dict(state_admission=S.pin(m,'state'),visual_admission=S.pin(m,'va'),audio_admission=S.pin(m,'ga'),audio_master=S.pin(m,'am'),audio_pcm=S.pin(m,'pcm'))
                for rate in (24,48,60):
                    ci,vi,vr,ai,oi,di,fi=[f'{x}-{rate}' for x in ('clip','vm','vr','mux','out','decoded','review')]
                    vids=[i for i in vis if i.startswith('video-') and i.endswith('-'+str(rate))]
                    put(ci,VM.declaration(VM.CLIP,ci,rate),['va',*vids],VM.WORKER,VM.CLIP,{})
                    put(vi,VM.declaration(VM.MASTER,vi,rate),['va',ci],VM.WORKER,VM.MASTER,common)
                    put(vr,VR.declaration(vr,rate),['va',ci,vi],VR.WORKER,VR.MODE,common)
                    base=['va',vi,ci,vr,'state','ga','am','pcm']
                    st=pending(M.ADMISSION,M.WORKER,M.declaration(M.ADMISSION,ai,rate),base);good(st)
                    put(ai,M.declaration(M.ADMISSION,ai,rate),base,M.WORKER,M.ADMISSION,common)
                    st=pending(M.OUTPUT,M.WORKER,M.declaration(M.OUTPUT,oi,rate),base+[ai]);good(st)
                    put(oi,M.declaration(M.OUTPUT,oi,rate),base+[ai],M.WORKER,M.OUTPUT,{})
                    st=pending(M.DECODED,M.WORKER,M.declaration(M.DECODED,di,rate),base+[ai,oi]);good(st)
                    put(di,M.declaration(M.DECODED,di,rate),base+[ai,oi],M.WORKER,M.DECODED,common)
                    st=pending(F.REVIEW,F.WORKER,F.declaration(F.REVIEW,fi,rate),[ai,oi,di]);good(st)
                    fd=dict(common,roles=roles,pcm_sha256='f'*64,actual_full_mixed_playback_reviewed=True,actual_final_aggregate_review=True,owner_release_required=True)
                    reviews.append(fi);put(fi,F.declaration(F.REVIEW,fi,rate),[ai,oi,di],F.WORKER,F.REVIEW,fd)
                st=pending(F.COMPLETE,F.WORKER,F.declaration(F.COMPLETE,'complete'),reviews)
                z=choose(st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertIsNone(choose(st,skip=reviews[-1])['scope']);st['inputs']=reviews[:-1];self.assertIsNone(choose(st)['scope']);st['inputs']=reviews;good(st)
                # Current all-rate exact source metadata is never a user
                # playback/owner release. Actual independently witnessed
                # scope is deliberately unavailable outside this fixture.
                rslots={str(rate):dict(review=S.pin(m,fi),rate=[rate,1],frames_n=w['clock']['exports'][str(rate)]) for rate,fi in zip((24,48,60),reviews)}
                source_scope=dict(fixture='inert current source grant')
                done=dict(common,format=F.rules(F.COMPLETE),authority='CURRENT_ALL_RATE_INDEPENDENT_WHOLE_SOURCE_AV_PLAYBACK_REVIEW_ONLY_NO_RELEASE',all_rates_independently_reviewed=True,owner_release_required=True,source_scope_sha256=SG.digest(source_scope),rates=rslots,common_roles=roles,canonical_panels=c['canonical_panels'],credit_only_panels=c['credit_only_panels'])
                put('complete',F.declaration(F.COMPLETE,'complete'),reviews,F.WORKER,F.COMPLETE,done)
                with patch.object(m,'source_ok',return_value=True),patch.object(m,'source_scope',return_value=source_scope):
                    z=S.select(m,P,OB.files_now(m),witness=lambda *x:True)
                    self.assertEqual(z['scope'],'whole-source',z['problems']);self.assertIn('global_final_playback',z,z['problems']);self.assertFalse(z['roles']);self.assertFalse(z['production_release'])
                    z=S.select(m,P,OB.files_now(m));self.assertNotIn('global_final_playback',z)
                    # Exact signed/current role pin cannot be replaced by
                    # a stale same-shaped review stream.
                    m.file(reviews[-1]).write_bytes(b'{}')
                    z=S.select(m,P,OB.files_now(m),witness=lambda *x:True);self.assertNotIn('global_final_playback',z)

    def test_exact_global_chapter_audio_diagnostic_never_approval(self):
        from finish import chapter_global_audio_work as A
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();m,P,w,d=chapter_scope_fixture(h,label,who,places,props)
                intent=h/'audio-intent.json';intent.write_bytes(W.canon(dict(format='audio-intent-1',narration='wordless' if len(places)==1 else 'spoken',effects=True,reason='inert numerical source scope')));m.register('audio-intent','audio-intent',intent.name,draft=False);m.d['source']={'event':w['source_event']}
                st=dict(id='audio-work',run=['{py}',A.WORKER,A.MODE],makes=[A.declaration('audio-work')],inputs=['cgss','audio-intent'],diagnostic=True);P['stages'].append(st);self.assertEqual(RUN.coordinator_mode(st),A.MODE)
                def select():
                    return S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=A.MODE,stage_id=st['id'],witness=lambda *x:True)
                with patch.object(m,'source_ok',return_value=True):
                    z=select();self.assertEqual(z['scope'],'whole-source-diagnostic-construction',z['problems']);self.assertTrue(z['diagnostic']);self.assertFalse(z['actual_audio_verified']);self.assertFalse(z['roles']);self.assertFalse(z['production_release'])
                    self.assertEqual([s['scene'] for s in z['global_constructor']['scenes']],[s['scene'] for s in w['scenes']]);self.assertFalse(any(s['direct_selected'] for s in z['global_constructor']['scenes']))
                    self.assertFalse(z['global_constructor']['actual_narrator_verified'])
                    st['diagnostic']=False;bad=select();self.assertIsNone(bad['scope']);self.assertTrue(bad['problems']);st['diagnostic']=True
                    held=S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=A.MODE,stage_id=st['id']);self.assertNotEqual(held['scope'],'whole-source-diagnostic-construction')
                    # Exact same bytes cannot replace the unique original
                    # given source intent, and draft output cannot be used.
                    extra=h/'other-intent.json';extra.write_bytes(intent.read_bytes());m.register('other-intent','audio-intent',extra.name,draft=False);m.d['source']={'event':w['source_event']}
                    z=select();self.assertIsNone(z['scope']);self.assertIn('ambiguous original',str(z['problems']))
                    m.file('cgss').write_bytes(b'{"changed":true}')
                    z=select();self.assertIsNone(z['scope']);self.assertIn('not exact current',str(z['problems']))
    def test_exact_chapter_visual_global_source_roles_and_rates_no_typed_relabel(self):
        from film import scene_global_visual_admission as V,scene_global_visual_master as VM,scene_global_visual_review as VR
        from assets import chapter_scene_ordinary_actor_binding as CAB
        from motion import scene_ordinary_motion as SOM
        from studio import native_obligation_intent as NOI
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();m,P,w,d=chapter_scope_fixture(h,label,who,places,props)
                def staged(i,o,parents,worker,mode,doc={},guard=(),stage=None):
                    st=stage or dict(id='s-'+i,run=['{py}',worker,mode],inputs=parents,makes=[o],diagnostic=False,**({'guard_inputs':list(guard)} if guard else {}))
                    if stage is None:P['stages'].append(st)
                    f=h/'.store'/st['id']/'fixture-attempt'/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(W.canon(doc)+b'\n')
                    m.register(i,o['kind'],str(f.relative_to(h)),parents=parents,guard_parents=list(guard),draft=False)
                def given(i,k):
                    f=h/(i+'.json');f.write_bytes(b'{}');m.register(i,k,f.name,draft=False)
                # Structural exact current roles only, actual C2/C3, motion,
                # picture, codec and artwork witnesses remain unavailable.
                for name,k in [('rig','skeleton'),('sheet','character-sheet'),('pack','asset-pack'),('adoption',CAB.ROLES['adoption']),('articulation','articulation'),('model','data'),('chapter-intrinsic',CAB.I.BIND)]:given(name,k)
                ids=['cgss'];vids=[]
                for j in range(len(w['scenes'])):
                    pi,mi,ri=f'plan-{j}',f'metric-{j}',f'runtime-{j}';li,si,rs,bi=f'layout-{j}',f'stage-{j}',f'runtime-stage-{j}',f'cab-{j}'
                    lp=next(x for x in P['stages'] if x['id']==f'layout-stage-{j}');mt=S.read(m,mi)
                    staged(li,lp['makes'][0],[pi,mi],CH.OP.WORKER,CH.OP.LAYOUT,mt['proof']['layout'],stage=lp)
                    staged(rs,CH.RT.declaration(CH.RT.STAGE,rs),[ri,mi],CH.RT.WORKER,CH.RT.STAGE)
                    staged(si,CH.OP.declaration(CH.OP.STAGE,si),[pi,li,rs],CH.OP.WORKER,CH.OP.STAGE,mt['proof']['stage'])
                    staged(bi,CAB.declaration(bi),[pi,li,si,'chapter-intrinsic','rig','sheet','pack','adoption','articulation'],CAB.WORKER,CAB.MODE)
                    mo,ca=f'motion-{j}',f'camera-{j}'
                    staged(mo,SOM.declaration(SOM.MOTION,mo),[pi,li,si,bi,'rig','sheet','articulation','model'],SOM.WORKER,SOM.MOTION)
                    staged(ca,SOM.declaration(SOM.CAMERA,ca),[pi,si,mo,bi,'rig'],SOM.WORKER,SOM.CAMERA,guard=['articulation'])
                    sh,no,re=f'shots-{j}',f'noi-{j}',f'rendered-{j}'
                    staged(sh,dict(id=sh,kind='shot-plan',path=sh+'.json'),[pi,mo,ca],'fixture.py','fixture')
                    staged(no,NOI.declaration(no,scoped=True),[pi,mo],NOI.WORKER,NOI.KIND)
                    staged(re,dict(id=re,kind='rendered',path=re+'.json'),[pi,mo,ca],'render/observed_render.py','observed-render')
                    ids.extend([pi,mo,ca,sh,no,re])
                    for rate in (24,48,60):
                        v=f'video-{j}-{rate}';staged(v,dict(id=v,kind='video',path=v+'.json',fps=rate),[pi,mo,ca],'fixture.py','fixture');ids.append(v)
                        if rate==48:vids.append(v)
                m.d['source']={'event':w['source_event']}
                def select(st):
                    with patch.object(m,'source_ok',return_value=True):return S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=st.get('guard_inputs',[]),construction=RUN.coordinator_mode(st),stage_id=st['id'],witness=lambda *x:True)
                st=dict(id='visual-admission',run=['{py}',V.WORKER,V.MODE],makes=[V.declaration('va')],inputs=ids,diagnostic=False);P['stages'].append(st)
                z=select(st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertEqual(z['global_constructor']['source']['chapter_scope'],S.pin(m,'cgss'));self.assertFalse(z['production_release']);self.assertFalse(z['global_composition_verified'])
                old=st['inputs'];given('typed-metric','typed-scene-local-metric-work-orders');m.d['source']={'event':w['source_event']};st['inputs']=['typed-metric']+old[1:]
                z=select(st);self.assertIsNone(z['scope']);self.assertTrue(z['problems']);st['inputs']=old
                P['stages'].pop();staged('va',V.declaration('va'),ids,V.WORKER,V.MODE);m.d['source']={'event':w['source_event']}
                st=dict(id='visual-clip',run=['{py}',VM.WORKER,VM.CLIP],makes=[VM.declaration(VM.CLIP,'clip',48)],inputs=['va']+vids,diagnostic=False);P['stages'].append(st)
                z=select(st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertEqual([[r['id'] for r in x['direct_selected']] for x in z['global_constructor']['scenes']],[[v] for v in vids])
                st['makes']=[VM.declaration(VM.CLIP,'clip',60)];z=select(st);self.assertIsNone(z['scope']);self.assertIn('requested rate',str(z['problems']))
                st['makes']=[VM.declaration(VM.CLIP,'clip',48)];P['stages'].pop()
                staged('clip',VM.declaration(VM.CLIP,'clip',48),['va']+vids,VM.WORKER,VM.CLIP)
                staged('master',VM.declaration(VM.MASTER,'master',48),['va','clip'],VM.WORKER,VM.MASTER);m.d['source']={'event':w['source_event']}
                st=dict(id='visual-review',run=['{py}',VR.WORKER,VR.MODE],makes=[VR.declaration('review',48)],inputs=['va','clip','master'],diagnostic=False);P['stages'].append(st)
                z=select(st);self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertFalse(any(r['direct_selected'] for r in z['global_constructor']['scenes']));self.assertFalse(z['global_composition_verified'])
    def test_exact_chapter_global_state_one_join_per_canonical_scene(self):
        from world import chapter_global_state_admission as G,approved_native_state_join as J
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('elm','Mira',['gallery'],['clock']),('cedar','Ivo',['station','yard'],['cup','pail'])]:
                h=Path(t).resolve()/label;h.mkdir();m,P,w,d=chapter_scope_fixture(h,label,who,places,props)
                # Inert independently registered local role shapes only.
                # Actual local physical/world gates are not granted here.
                def local_join(i,j):
                    pi=f'plan-{j}';parents=[]
                    for role,k in J.ROLES.items():
                        if role=='plan':rid=pi
                        elif role=='source':rid='normalized'
                        elif role=='reading':rid='reading'
                        else:
                            rid=i+'-'+role;f=h/(rid+'.json');f.write_bytes(b'{}');m.register(rid,k,f.name,parents=[pi],draft=False)
                        parents.append(rid)
                    rig=i+'-rig';f=h/(rig+'.json');f.write_bytes(b'{}');m.register(rig,'skeleton',f.name,draft=False);parents.append(rig)
                    o=J.declaration(i,scoped=True);st=dict(id='s-'+i,run=['{py}',J.WORKER,J.KIND],inputs=parents,makes=[o],diagnostic=False)
                    f=h/'.store'/st['id']/'fixture-attempt'/o['path'];f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b'{}');m.register(i,J.KIND,str(f.relative_to(h)),parents=parents,draft=False);P['stages'].append(st)
                joins=[f'join-{j}' for j in range(len(w['scenes']))]
                for j,i in enumerate(joins):local_join(i,j)
                m.d['source']={'event':w['source_event']}
                st=dict(id='global-state',run=['{py}',G.WORKER,G.MODE],inputs=['cgss']+joins,makes=[G.declaration('chapter-global-state')],diagnostic=False);P['stages'].append(st)
                def select():
                    with patch.object(m,'source_ok',return_value=True):return S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=G.MODE,stage_id=st['id'],witness=lambda *x:True)
                self.assertEqual(RUN.coordinator_mode(st),G.MODE)
                z=select();self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertEqual(z['global_constructor']['source']['chapter_scope'],S.pin(m,'cgss'));self.assertEqual([[r['id'] for r in x['direct_selected']] for x in z['global_constructor']['scenes']],[[j] for j in joins]);self.assertFalse(z['global_composition_verified']);self.assertFalse(z['production_release'])
                if len(joins)>1:
                    local_join('another-join-0',0);m.d['source']={'event':w['source_event']};st['inputs']=['cgss',joins[0],'another-join-0'];z=select();self.assertIsNone(z['scope']);self.assertTrue(z['problems']);st['inputs']=['cgss']+joins
                f=m.file(joins[0]);f.write_bytes(b'{"stale":true}');z=select();self.assertIsNone(z['scope']);self.assertIn('not exact current',str(z['problems']))
    def test_timed_chapter_registered_scope_binds_direct_current_original_editorial_clock(self):
        from studio import chapter_global_source_scope as C
        from finish import chapter_global_audio_work as A
        with tempfile.TemporaryDirectory() as t:
            for label,who,places,props in [('oak','Mira',['shop','yard'],['cup','crate']),('ash','Niko',['hall'],['clock'])]:
                h=Path(t).resolve()/label;h.mkdir();m,P,w,d=chapter_scope_fixture(h,label,who,places,props,timed=True)
                with patch.object(m,'source_ok',return_value=True):
                    st=next(x for x in P['stages'] if x['id']=='cgss-stage')
                    z=S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=C.MODE,stage_id=st['id'],witness=lambda *x:True)
                    self.assertEqual(z['scope'],'whole-source-construction',z['problems']);self.assertEqual(z['global_constructor']['source']['narration_timing'],S.pin(m,'timing'));self.assertFalse(z['production_release']);self.assertFalse(z['global_composition_verified'])
                    self.assertTrue(all(x['narration_clock_binding']['actual_local_audio_verified'] is False for x in z['lanes']))
                    # Wordless/natural diagnostic must not adopt independently
                    # reviewed measured narration clock as a new natural one.
                    intent=h/'audio-intent.json';intent.write_bytes(W.canon(dict(format='audio-intent-1',narration='spoken',effects=True,reason='inert timing scope')));m.register('audio-intent','audio-intent',intent.name,draft=False);m.d['source']={'event':w['source_event']}
                    x=dict(id='audio-work',run=['{py}',A.WORKER,A.MODE],makes=[A.declaration('audio-work')],inputs=['cgss','audio-intent'],diagnostic=True);P['stages'].append(x)
                    z=S.select(m,P,OB.files_now(m),inputs=x['inputs'],guards=[],construction=A.MODE,stage_id=x['id'],witness=lambda *x:True);self.assertIsNone(z['scope']);self.assertIn('natural source clock',str(z['problems']))
                    # No independently replayed current actual source scope
                    # exists in this inert registered fixture.
                    held=S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=C.MODE,stage_id=st['id']);self.assertNotEqual(held['scope'],'whole-source-construction')
                    m.file('timing').write_bytes(b'{"stale":true}')
                    held=S.select(m,P,OB.files_now(m),inputs=st['inputs'],guards=[],construction=C.MODE,stage_id=st['id'],witness=lambda *x:True);self.assertIsNone(held['scope']);self.assertTrue(held['problems'])
if __name__=='__main__':unittest.main(verbosity=2)
