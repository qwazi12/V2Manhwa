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
                        self.assertEqual(z['origin'],CH.ORIGIN);self.assertEqual(z['scene'],j['scene']);self.assertEqual(z['roles']['plan'],f'plan-{n}')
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
if __name__=='__main__':unittest.main(verbosity=2)
