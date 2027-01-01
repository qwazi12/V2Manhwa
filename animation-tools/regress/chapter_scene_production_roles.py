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

def fixture(h,label,actor,places,props):
    # Numerical source contexts produced by existing paired, unrelated
    # chapter-reader/schedule/metric controls. Fixture source records do not
    # convey approval; default selector below must fail without witnesses.
    h0=h/'numeric';h0.mkdir();args=list(cases(h0,label,actor,places,props))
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
    work['scope_sha256']=X.sha({k:v for k,v in work.items() if k!='scope_sha256'})
    wp=put('work',CH.MW.KIND,work,['canonical-package','chapter-record','normalized','reading'],worker=CH.MW.WORKER,mode=CH.MW.MODE,o=CH.MW.declaration('work'))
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

def chapter_scope_fixture(h,label,actor,places,props):
    from studio import chapter_global_source_scope as C
    m,P,w=fixture(h,label,actor,places,props);source=S.read(m,'normalized');reading=S.read(m,'reading');q=S.read(m,'canonical-package')['request']
    rows=[];ids=['work']
    for j,x in enumerate(w['scenes']):
        ri,pi,mi=f'runtime-{j}',f'plan-{j}',f'metric-{j}';ids.extend([ri,pi])
        rows.append(dict(scene=x['scene'],runtime=S.read(m,ri),runtime_pin=S.pin(m,ri),metric=S.read(m,mi),metric_pin=S.pin(m,mi),plan=S.read(m,pi),plan_pin=S.pin(m,pi)))
    d=C.scope(q,source,reading,w,S.pin(m,'work'),rows)
    # Inert fixture-only current source receipt shape; actual selector
    # without independent current private scope will refuse it.
    d=C.CN.sealed(dict({k:v for k,v in d.items() if k!='scope_sha256'},current_source_scope_verified=True,source_panel_coverage_verified=True),'scope_sha256')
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
if __name__=='__main__':unittest.main(verbosity=2)
